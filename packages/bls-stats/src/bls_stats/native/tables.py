"""The native store's tables: `store/observation` and `store/current_state` (BLS Req 11; S2.2 C2).

`store/observation` is Req 11's append-only change log, with P3's `vintage_quality`: one row
per changed cell of a native key, `KEY`, at a `knowledge_time`. `store/current_state` holds,
per key less `knowledge_time` (`STATE_KEY`), the latest `observed` or `seed` row; a `deleted`
row stays there as a tombstone. Both have `OBSERVATION_COLUMNS`, both are partitioned by
`program` and `ref_year` (`PARTITION`), and neither exists until its first write.

- `unit_key` is the `series_id` for `ces`, `jolts` and `bed`, and QCEW's five unit columns joined
  by `|`: `area_fips|own_code|industry_code|agglvl_code|size_code`.
- A layout's `prefix` is not stored, and `industry_code` is stored once, as the tag.
- `TYPED_COLUMNS` are a typed row's columns (C5): the log's, less those a commit stamps.

**I/O.** Every function takes the store root, or a table's location under it: none reads
`NFP_STORE_URI`.
- `append_once` appends rows to a table under a Delta application transaction, which it checks
  first: Delta records a transaction id but does not refuse a second append under it.
  `append_log` is its use on the log. Each log commit's metadata names its `file_vintage_id`,
  `release_event_id`, `program` and `provenance`, so the roll-forward can find a commit's rows,
  and pass over a `reconstructed` commit, without reading them.
- `merge_state` merges rows into `current_state` by `STATE_KEY`, the later `knowledge_time`
  winning, and records in the commit's metadata the log version it has absorbed
  (`state_version`); with no row to merge, an empty commit records it. The merge reads only the
  partitions its rows touch, so its memory follows the rows, not the store (S2.2b C13).
- `roll_forward` brings `current_state` up to the log when it lags, before any diff (C8). The
  `history()` entries of the log's commits after the absorbed version name their
  `file_vintage_id`s; a compaction names none, and a `reconstructed` commit is passed over.
  Those vintages' `observed` and `seed` rows are merged, and the merge records the log's version.
  The argmax needs no `file_vintage.sequence`: `key_uniqueness` holds across provenances, so a
  key has at most one row per instant. It lives here rather than in `native.commit` with the
  rest of C8 because the differ runs it, and `native.commit` imports the differ.
- `scan_log` and `scan_state` read a table lazily, as an empty frame before its first write.
"""

from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from typing import Any

import polars as pl
from deltalake import CommitProperties, DeltaTable, Transaction

from bls_stats.capture.layout import CURRENT_STATE, OBSERVATION, location
from bls_stats.capture.ledger import Columns, create_table, empty_table, polars_schema
from bls_stats.native.tags import TAGS

KEY: tuple[str, ...] = (
    "program",
    "unit_key",
    "measure_code",
    "ref_date",
    "period_code",
    "knowledge_time",
)
"""Req 11's key of `store/observation`: one row per key."""

STATE_KEY: tuple[str, ...] = KEY[:-1]
"""`store/current_state`'s key: Req 11's less `knowledge_time` (Stage 5's third question)."""

PARTITION: tuple[str, ...] = ("program", "ref_year")
"""Both tables' partition columns, in order (Req 7d)."""

CHANGE_KINDS: tuple[str, ...] = (
    "first_print",
    "revised",
    "footnote_only",
    "suppressed",
    "unsuppressed",
    "deleted",
    "reinstated",
)
"""Req 11's seven values of `change_kind`."""

PROVENANCES: tuple[str, ...] = ("observed", "seed", "reconstructed")
"""`provenance`'s values (Req 11)."""

VINTAGE_QUALITIES: tuple[str, ...] = ("exact", "retrospective")
"""`vintage_quality`'s values (P3)."""

NATIVE_CODES: tuple[str, ...] = (
    "series_id",
    "data_type_code",
    "state_code",
    "area_code",
    "msa_code",
    "county_code",
    "unitanalysis_code",
    "dataelement_code",
    "sizeclass_code",
    "dataclass_code",
    "ratelevel_code",
    "periodicity_code",
    "ownership_code",
    "area_fips",
    "own_code",
    "agglvl_code",
    "size_code",
)
"""The native code columns: `series_id`; the CE, JT and BD layouts' fields less `prefix`,
`industry_code` and `seasonal`; and QCEW's unit columns less `industry_code`. Each is null where
a program has no such field."""

OBSERVATION_COLUMNS: Columns = (
    ("program", "string", False),
    ("unit_key", "string", False),
    ("measure_code", "string", False),
    ("ref_date", "date", False),
    ("period_code", "string", False),
    ("knowledge_time", "timestamp", False),
    *((name, "string", True) for name in NATIVE_CODES),
    *((name, "string", False) for name in TAGS),
    ("seasonality", "string", False),
    ("value", "double", True),
    ("footnote_codes", "string", True),
    ("disclosure_code", "string", True),
    ("suppressed", "boolean", False),
    ("change_kind", "string", False),
    ("prev_value", "double", True),
    ("release_date", "date", False),
    ("revision", "short", True),
    ("benchmark", "short", True),
    ("file_vintage_id", "string", False),
    ("release_event_id", "string", False),
    ("provenance", "string", False),
    ("vintage_quality", "string", False),
    ("ref_year", "integer", False),
)
"""Both tables' declared columns (C2), in order: the key, the native codes, the tags, the value,
the change and the vintage."""

STAMPED: tuple[str, ...] = (
    "knowledge_time",
    "change_kind",
    "prev_value",
    "release_date",
    "revision",
    "benchmark",
    "file_vintage_id",
    "release_event_id",
    "provenance",
    "vintage_quality",
)
"""The columns a commit gives a typed row: the event's, the change and the counters."""

TYPED_COLUMNS: tuple[str, ...] = tuple(
    name for name, _, _ in OBSERVATION_COLUMNS if name not in STAMPED
)
"""A typed row's columns (C5), in the log's order."""

OBSERVATION_NAMES: tuple[str, ...] = tuple(name for name, _, _ in OBSERVATION_COLUMNS)
"""`OBSERVATION_COLUMNS`' names, in order."""

LOG_METADATA: tuple[str, ...] = ("file_vintage_id", "release_event_id", "program", "provenance")
"""The keys each `store/observation` commit's metadata holds (C2, C8)."""

ABSORBED = "observation_version"
"""The `current_state` commit-metadata key that records the log version it has absorbed (C8)."""

_STATE_PROVENANCES = ("observed", "seed")


def scan_log(root: str) -> pl.LazyFrame:
    """`store/observation`, lazily: `OBSERVATION_COLUMNS`, with no row before its first write.

    Args:
        root: The store root.

    Returns:
        The log's rows.
    """
    return _scan(location(root, OBSERVATION))


def scan_state(root: str) -> pl.LazyFrame:
    """`store/current_state`, lazily: `OBSERVATION_COLUMNS`, with no row before its first write.

    Args:
        root: The store root.

    Returns:
        The state's rows.
    """
    return _scan(location(root, CURRENT_STATE))


def log_version(root: str) -> int | None:
    """`store/observation`'s current Delta version.

    Args:
        root: The store root.

    Returns:
        The version, or `None` before the log's first write.
    """
    uri = location(root, OBSERVATION)
    return DeltaTable(uri).version() if DeltaTable.is_deltatable(uri) else None


def state_version(root: str) -> int | None:
    """The `store/observation` version `store/current_state` has absorbed (C8).

    It is the latest `current_state` commit whose metadata records one; a compaction commit
    records none. The history is read newest first, in a window that starts at one commit and
    doubles past commits that record none, so its cost does not grow with the table's age.

    Args:
        root: The store root.

    Returns:
        The version, or `None` when `current_state` does not exist: it has absorbed nothing.
    """
    uri = location(root, CURRENT_STATE)
    if not DeltaTable.is_deltatable(uri):
        return None
    table, limit = DeltaTable(uri), 1
    while True:
        entries = table.history(limit)  # newest first
        for entry in entries:
            if ABSORBED in entry:
                return int(entry[ABSORBED])
        if len(entries) < limit:
            return None
        limit *= 2


def log_commits(root: str, after: int | None) -> list[dict[str, Any]]:
    """The `store/observation` commits after a version, oldest first.

    Args:
        root: The store root.
        after: A log version; `None` for every commit.

    Returns:
        Each commit's `history()` entry: its `version`, and the `LOG_METADATA` keys when the
        commit appended rows. A compaction commit names no vintage. After a version, only the
        commits after it are read.
    """
    uri = location(root, OBSERVATION)
    if not DeltaTable.is_deltatable(uri):
        return []
    table, floor = DeltaTable(uri), -1 if after is None else after
    version = table.version()
    if floor >= version:
        return []
    window = None if after is None else version - floor
    entries = [entry for entry in table.history(window) if entry["version"] > floor]
    return sorted(entries, key=lambda entry: entry["version"])


def held_keys(root: str, program: str, knowledge_time: datetime) -> pl.DataFrame:
    """The keys `store/observation` holds for a program at one instant (C6, C10).

    Args:
        root: The store root.
        program: The program.
        knowledge_time: The instant, timezone-aware.

    Returns:
        The `STATE_KEY` of each row of `program` at `knowledge_time`, of any provenance.
    """
    at = (pl.col("program") == program) & (
        pl.col("knowledge_time") == knowledge_time.astimezone(UTC)
    )
    return scan_log(root).filter(at).select(STATE_KEY).collect()


def recorded(root: str, app_id: str) -> bool:
    """Whether `store/observation` records a Delta application transaction.

    Args:
        root: The store root.
        app_id: The transaction's id.

    Returns:
        `True` once an append under `app_id` has committed.
    """
    uri = location(root, OBSERVATION)
    return DeltaTable.is_deltatable(uri) and DeltaTable(uri).transaction_version(app_id) is not None


def append_once(
    uri: str,
    columns: Columns,
    partition: Sequence[str],
    rows: pl.DataFrame,
    *,
    app_id: str,
    metadata: Mapping[str, str],
) -> bool:
    """Append rows to a Delta table as one commit, under a Delta application transaction.

    Delta records a transaction id but does not refuse a second append under it, so the id is
    checked first.

    Args:
        uri: The table's location; it is created with `columns` and `partition` if absent.
        columns: The table's declared columns, which `rows` are cast to.
        partition: The table's partition columns.
        rows: The rows.
        app_id: The transaction's id, recorded at version 1.
        metadata: The commit's metadata.

    Returns:
        `True` when the rows were appended; `False` when `app_id` was already recorded, so
        nothing was written.
    """
    create_table(uri, columns, partition)
    if DeltaTable(uri).transaction_version(app_id) is not None:
        return False
    properties = CommitProperties(
        custom_metadata=dict(metadata), app_transactions=[Transaction(app_id, 1)]
    )
    typed = rows.select(name for name, _, _ in columns).cast(polars_schema(columns))
    typed.write_delta(uri, mode="append", delta_write_options={"commit_properties": properties})
    return True


def append_log(root: str, rows: pl.DataFrame, *, app_id: str, metadata: Mapping[str, str]) -> bool:
    """Append one commit's rows to `store/observation`, under its transaction (`append_once`).

    Args:
        root: The store root.
        rows: Rows with `OBSERVATION_COLUMNS`.
        app_id: The transaction's id.
        metadata: The commit's metadata: `LOG_METADATA`'s keys.

    Returns:
        `True` when the rows were appended; `False` when `app_id` was already recorded.
    """
    uri = location(root, OBSERVATION)
    return append_once(uri, OBSERVATION_COLUMNS, PARTITION, rows, app_id=app_id, metadata=metadata)


def merge_state(root: str, rows: pl.DataFrame, *, version: int) -> None:
    """Merge rows into `store/current_state` by key, and record the log version absorbed (C8).

    A key takes its latest row by `knowledge_time`, and a stored row gives way only to a row at
    the same or a later instant (Req 14's argmax). The rows are in memory already, so the merge
    is not streamed: delta-rs then derives from them a predicate on `PARTITION` and scans only
    the partitions they touch. Streamed, the deltalake default, it scans every file of the
    table (merge stage S2.2b C13).

    Args:
        root: The store root.
        rows: `observed` or `seed` rows with `OBSERVATION_COLUMNS`; none to record `version`
            alone.
        version: The `store/observation` version they bring `current_state` up to.
    """
    uri = location(root, CURRENT_STATE)
    properties = CommitProperties(custom_metadata={ABSORBED: str(version)})
    latest = _typed(rows)
    if latest.select(STATE_KEY).is_duplicated().any():  # only a lag spanning commits repeats a key
        latest = latest.sort("knowledge_time").unique(subset=list(STATE_KEY), keep="last")
    if DeltaTable.is_deltatable(uri) and latest.height:
        on = " AND ".join(f"t.{column} = s.{column}" for column in (*PARTITION, *STATE_KEY[1:]))
        merge = DeltaTable(uri).merge(
            latest,
            on,
            source_alias="s",
            target_alias="t",
            streamed_exec=False,
            commit_properties=properties,
        )
        merge = merge.when_matched_update_all(predicate="s.knowledge_time >= t.knowledge_time")
        metrics = merge.when_not_matched_insert_all().execute()
        if metrics["num_target_rows_updated"] or metrics["num_target_rows_inserted"]:
            return
        latest = latest.clear()  # nothing merged, so an empty commit records the version
    create_table(uri, OBSERVATION_COLUMNS, PARTITION)
    latest.write_delta(uri, mode="append", delta_write_options={"commit_properties": properties})


def roll_forward(root: str, *, written: tuple[str, pl.DataFrame] | None = None) -> bool:
    """Bring `store/current_state` up to `store/observation`, when it lags (C8).

    Args:
        root: The store root.
        written: A log commit the caller has just made and still holds: its `file_vintage_id`
            and the rows it appended. When that commit is the only one to absorb, its rows are
            merged as they are rather than read back from the log, so a large vintage is not
            held twice (merge stage S2.2b C13).

    Returns:
        `True` when `current_state` was written; `False` when it was already current, or no log
        exists.
    """
    version = log_version(root)
    absorbed = state_version(root)
    if version is None or absorbed == version:
        return False
    commits = [
        entry
        for entry in log_commits(root, absorbed)
        if "file_vintage_id" in entry and entry.get("provenance") in _STATE_PROVENANCES
    ]
    rows = empty_table(OBSERVATION_COLUMNS)
    if written is not None and [entry["file_vintage_id"] for entry in commits] == [written[0]]:
        rows = written[1]
        state = pl.col("provenance").is_in(_STATE_PROVENANCES)
        if not rows.select(state.all()).item():  # a filter copies every row, so only when needed
            rows = rows.filter(state)
    elif commits:
        rows = scan_log(root).filter(
            pl.col("program").is_in(sorted({entry["program"] for entry in commits}))
            & pl.col("file_vintage_id").is_in(
                sorted({entry["file_vintage_id"] for entry in commits})
            )
            & pl.col("provenance").is_in(_STATE_PROVENANCES)
        )
        rows = rows.collect()
    merge_state(root, rows, version=version)
    return True


def _typed(rows: pl.DataFrame) -> pl.DataFrame:
    return rows.select(OBSERVATION_NAMES).cast(polars_schema(OBSERVATION_COLUMNS))


def _scan(uri: str) -> pl.LazyFrame:
    if not DeltaTable.is_deltatable(uri):
        return empty_table(OBSERVATION_COLUMNS).lazy()
    return pl.scan_delta(uri).select(OBSERVATION_NAMES)
