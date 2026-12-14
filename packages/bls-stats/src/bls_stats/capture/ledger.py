"""The capture ledger (BLS Req 8; merge stage S1.3 C5, C6): `file_vintage` and `fetch_log`.

Both are Delta tables under the store root's `ledger/` (Req 7d):

- `file_vintage`, partitioned by `program`: one row per distinct content of an artifact, in
  capture order. `sequence` is dense from 1 within each program. Stage S1.3 only appends, and
  every vintage stays `pending` until stage S2.2 parses it.
- `fetch_log`, partitioned by `dt`: one row per request as the sweep issues it. Retries under
  Req 27's policy are counted in `attempts`, not written as rows.

Each table is created from its declared schema and written in that schema, never from
inference, so a batch whose optional columns are all null reads back with the declared types.
pyarrow is not installed, so a schema is a `deltalake.Schema`. Stage S1.3b's two tables,
`release_calendar` and `ingest_ledger`, and stage S2.1's `finding` and `finding_policy` are
written through the same functions (`create_table`, `write_table`, `read_table`). Stage S2.2's
native tables are declared the same way, with four more types, a list of strings among them,
and a partition by two columns (`bls_stats.native`). Stage S2.3 adds a list of structs
(`StructArray`), for `ledger/release_event`'s footprints.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

import polars as pl
from deltalake import DeltaTable, Field, Schema
from deltalake.exceptions import TableNotFoundError
from deltalake.schema import ArrayType, PrimitiveType, StructType

from bls_stats.capture.layout import FETCH_LOG, FILE_VINTAGE, blob_key, location


@dataclass(frozen=True)
class StructArray:
    """`array<struct<…>>`: a list of structs, declared with its fields (merge stage S2.3 C6).

    Its elements are declared nullable in Delta, though no writer writes a null one: a polars
    list's elements are always nullable, and deltalake 1.6.5 cannot cast a list of such structs
    to non-null ones on an append.

    Attributes:
        fields: The struct's fields, declared as a table's columns are: name, Delta primitive
            type, nullable.
    """

    fields: Columns


Columns = tuple[tuple[str, str | StructArray, bool], ...]
"""A table's declared columns: `(name, Delta type, nullable)` for each column. The type is a Delta
primitive type's name; `array<string>`, a list of non-null strings (merge stage S2.2); or a
`StructArray`, a list of structs (merge stage S2.3)."""

FILE_VINTAGE_COLUMNS: Columns = (
    ("file_vintage_id", "string", False),
    ("program", "string", False),
    ("artifact_key", "string", False),
    ("url", "string", False),
    ("artifact_class", "string", False),
    ("wire_sha256", "string", False),
    ("content_sha256", "string", False),
    ("blob_key", "string", False),
    ("byte_size", "long", False),
    ("content_encoding", "string", True),
    ("http_last_modified", "timestamp", True),
    ("etag", "string", True),
    ("sequence", "long", False),
    ("first_observed_at", "timestamp", False),
    ("release_event_id", "string", True),
    ("parse_state", "string", False),
    ("parse_error", "string", True),
)
"""`file_vintage`'s declared columns (C5), in order: name, Delta primitive type, nullable."""

FETCH_LOG_COLUMNS: Columns = (
    ("run_id", "string", False),
    ("fetched_at", "timestamp", False),
    ("dt", "string", False),
    ("program", "string", False),
    ("artifact_key", "string", False),
    ("url", "string", False),
    ("method", "string", False),
    ("status", "short", True),
    ("attempts", "short", False),
    ("http_last_modified", "timestamp", True),
    ("etag", "string", True),
    ("content_length", "long", True),
    ("content_encoding", "string", True),
    ("wire_sha256", "string", True),
    ("content_sha256", "string", True),
    ("byte_size", "long", True),
    ("file_vintage_id", "string", True),
    ("outcome", "string", False),
    ("error", "string", True),
)
"""`fetch_log`'s declared columns (C6), in order: name, Delta primitive type, nullable."""

OUTCOMES: tuple[str, ...] = (
    "unchanged",
    "changed",
    "restamp_only",
    "new_bytes",
    "absent",
    "error",
)
"""`fetch_log.outcome`'s six values (C6); each row's describes its own request."""

BASELINE_OUTCOMES: frozenset[str] = frozenset({"unchanged", "restamp_only", "new_bytes"})
"""The outcomes of a check that completed. An artifact's baseline is its latest such row (C6);
a `changed`, `absent` or `error` row never is."""

_POLARS: dict[str, pl.DataType] = {
    "string": pl.String(),
    "timestamp": pl.Datetime("us", "UTC"),
    "date": pl.Date(),
    "boolean": pl.Boolean(),
    "short": pl.Int16(),
    "integer": pl.Int32(),
    "long": pl.Int64(),
    "double": pl.Float64(),
    "array<string>": pl.List(pl.String()),
}


@dataclass(frozen=True)
class LatestVintage:
    """An artifact's latest vintage: the one with its highest `sequence` (C5).

    Attributes:
        file_vintage_id: The vintage's id.
        content_sha256: The content hash that change detection compares.
        sequence: The vintage's `sequence` within its program.
    """

    file_vintage_id: str
    content_sha256: str
    sequence: int


@dataclass(frozen=True)
class Baseline:
    """An artifact's baseline: the validators of its last completed check (C6).

    Attributes:
        http_last_modified: That check's `Last-Modified`, or `None`.
        etag: That check's `ETag`, or `None`.
    """

    http_last_modified: datetime | None
    etag: str | None


def validators_equal(
    http_last_modified: datetime | None, etag: str | None, baseline: Baseline | None
) -> bool:
    """Whether a response's validators equal an artifact's baseline (C6).

    Both must equal the baseline's, null matching null, and at least one of them must be
    present. An artifact with no baseline never matches.

    Args:
        http_last_modified: The response's `Last-Modified`, or `None`.
        etag: The response's `ETag`, or `None`.
        baseline: The artifact's baseline, or `None` when it has none.

    Returns:
        `True` when the validators are equal.
    """
    if baseline is None or (http_last_modified is None and etag is None):
        return False
    return http_last_modified == baseline.http_last_modified and etag == baseline.etag


def file_vintage_id(artifact_key: str, content_sha256: str, first_observed_at: datetime) -> str:
    """A vintage's id (C5): the hex SHA-256 of `artifact_key|content_sha256|first_observed_at`.

    The instant is written in ISO 8601 UTC with microseconds, `YYYY-MM-DDTHH:MM:SS.ffffffZ`,
    so the id can be recomputed from the row.

    Args:
        artifact_key: The artifact's key.
        content_sha256: The vintage's content hash.
        first_observed_at: The start of the capturing GET, timezone-aware.

    Returns:
        The id, 64 lowercase hex digits.
    """
    instant = first_observed_at.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    return hashlib.sha256(f"{artifact_key}|{content_sha256}|{instant}".encode()).hexdigest()


def file_vintage_row(
    *,
    program: str,
    artifact_key: str,
    url: str,
    wire_sha256: str,
    content_sha256: str,
    byte_size: int,
    content_encoding: str | None,
    http_last_modified: datetime | None,
    etag: str | None,
    sequence: int,
    first_observed_at: datetime,
) -> dict[str, Any]:
    """A new `file_vintage` row (C5): `observed` (P2), `pending`, with no release event yet.

    Args:
        program: The artifact's program, the partition.
        artifact_key: The artifact's key.
        url: The URL requested.
        wire_sha256: The hash of the bytes as received; it names the blob.
        content_sha256: The hash after the blob's `content_encoding` is undone.
        byte_size: The blob's size.
        content_encoding: The encoding of the blob's bytes, or `None` for identity and for
            `www.bls.gov` blobs.
        http_last_modified: The capturing GET's `Last-Modified`, or `None`.
        etag: The capturing GET's `ETag`, or `None`.
        sequence: The program's next `sequence` (`LedgerState.next_sequence`).
        first_observed_at: The start of the capturing GET, from the injected clock; never
            `Last-Modified`.

    Returns:
        The row, keyed by `FILE_VINTAGE_COLUMNS`' names.
    """
    return {
        "file_vintage_id": file_vintage_id(artifact_key, content_sha256, first_observed_at),
        "program": program,
        "artifact_key": artifact_key,
        "url": url,
        "artifact_class": "observed",
        "wire_sha256": wire_sha256,
        "content_sha256": content_sha256,
        "blob_key": blob_key(wire_sha256),
        "byte_size": byte_size,
        "content_encoding": content_encoding,
        "http_last_modified": http_last_modified,
        "etag": etag,
        "sequence": sequence,
        "first_observed_at": first_observed_at,
        "release_event_id": None,
        "parse_state": "pending",
        "parse_error": None,
    }


def fetch_log_row(
    *,
    run_id: str,
    fetched_at: datetime,
    program: str,
    artifact_key: str,
    url: str,
    method: str,
    status: int | None,
    attempts: int,
    outcome: str,
    http_last_modified: datetime | None = None,
    etag: str | None = None,
    content_length: int | None = None,
    content_encoding: str | None = None,
    wire_sha256: str | None = None,
    content_sha256: str | None = None,
    byte_size: int | None = None,
    file_vintage_id: str | None = None,
    error: str | None = None,
) -> dict[str, Any]:
    """One `fetch_log` row (C6): one request as the sweep issued it.

    Args:
        run_id: The sweep's id, unique per run.
        fetched_at: The request's start (its first send), timezone-aware; `dt` is its UTC date.
        program: The artifact's program.
        artifact_key: The artifact's key.
        url: The URL requested.
        method: `"HEAD"` or `"GET"`.
        status: The final HTTP status, or `None` after a transport failure.
        attempts: The requests sent under Req 27's retry policy.
        outcome: One of `OUTCOMES`.
        http_last_modified: The response's `Last-Modified`, or `None`.
        etag: The response's `ETag`, or `None`.
        content_length: The wire `Content-Length`, or `None`.
        content_encoding: The wire `Content-Encoding`, or `None`.
        wire_sha256: A GET's wire hash.
        content_sha256: A GET's content hash.
        byte_size: A GET's wire bytes received.
        file_vintage_id: The vintage a GET created (`new_bytes`) or matched.
        error: What failed, credentials redacted; set only when `outcome` is `error`.

    Returns:
        The row, keyed by `FETCH_LOG_COLUMNS`' names.

    Raises:
        ValueError: `method` or `outcome` is not one of the table's values.
    """
    if method not in ("HEAD", "GET"):
        raise ValueError(f"fetch_log method must be HEAD or GET, not {method!r}")
    if outcome not in OUTCOMES:
        raise ValueError(f"fetch_log outcome must be one of {OUTCOMES}, not {outcome!r}")
    return {
        "run_id": run_id,
        "fetched_at": fetched_at,
        "dt": fetched_at.astimezone(UTC).date().isoformat(),
        "program": program,
        "artifact_key": artifact_key,
        "url": url,
        "method": method,
        "status": status,
        "attempts": attempts,
        "http_last_modified": http_last_modified,
        "etag": etag,
        "content_length": content_length,
        "content_encoding": content_encoding,
        "wire_sha256": wire_sha256,
        "content_sha256": content_sha256,
        "byte_size": byte_size,
        "file_vintage_id": file_vintage_id,
        "outcome": outcome,
        "error": error,
    }


@dataclass
class LedgerState:
    """What a capture run needs of the ledger, read once at its start and kept current (C9).

    Attributes:
        latest: Each artifact's latest vintage, by `artifact_key`.
        baselines: Each artifact's baseline, by `artifact_key`.
        sequences: Each program's highest `sequence`.
        last_get: Each artifact's latest GET whose outcome is not `error`, by `artifact_key`:
            its `fetched_at` (merge stage S1.3b C3). An `absent` GET counts, since its check
            completed.
        last_get_modified: The same GET's recorded `http_last_modified`, BLS's clock, by
            `artifact_key`; `None` when its response carried none. A stale copy carries the old
            one (plan 26's re-review, item a).
    """

    latest: dict[str, LatestVintage] = field(default_factory=dict)
    baselines: dict[str, Baseline] = field(default_factory=dict)
    sequences: dict[str, int] = field(default_factory=dict)
    last_get: dict[str, datetime] = field(default_factory=dict)
    last_get_modified: dict[str, datetime | None] = field(default_factory=dict)

    def next_sequence(self, program: str) -> int:
        """The `sequence` a new vintage of `program` takes: its highest plus one, from 1.

        Args:
            program: The vintage's program.

        Returns:
            The next `sequence`; `record` makes it the highest.
        """
        return self.sequences.get(program, 0) + 1

    def record(self, rows: Sequence[Mapping[str, Any]], vintage: Mapping[str, Any] | None) -> None:
        """Fold one artifact's written rows into the state.

        Args:
            rows: The artifact's `fetch_log` rows, in request order.
            vintage: The `file_vintage` row its check created, or `None`.
        """
        if vintage is not None:
            self.latest[vintage["artifact_key"]] = LatestVintage(
                vintage["file_vintage_id"], vintage["content_sha256"], vintage["sequence"]
            )
            top = self.sequences.get(vintage["program"], 0)
            self.sequences[vintage["program"]] = max(top, vintage["sequence"])
        for row in rows:
            if row["outcome"] in BASELINE_OUTCOMES:
                self.baselines[row["artifact_key"]] = Baseline(
                    row["http_last_modified"], row["etag"]
                )
            if row["method"] == "GET" and row["outcome"] != "error":
                self.last_get[row["artifact_key"]] = row["fetched_at"]
                self.last_get_modified[row["artifact_key"]] = row["http_last_modified"]


class Ledger:
    """The two ledger tables under one local store root.

    Each table is created from its declared schema on its first append in this process, so a
    root that no sweep has written stays absent until its first row (C2).

    Attributes:
        root: The store root, `Settings.store_uri`, without a trailing slash.
    """

    def __init__(self, root: str) -> None:
        self.root = root.rstrip("/")
        self._ready: set[str] = set()

    @property
    def file_vintage_uri(self) -> str:
        """The `file_vintage` table's location."""
        return location(self.root, FILE_VINTAGE)

    @property
    def fetch_log_uri(self) -> str:
        """The `fetch_log` table's location."""
        return location(self.root, FETCH_LOG)

    def append_file_vintage(self, row: Mapping[str, Any]) -> None:
        """Append one `file_vintage` row as one Delta commit.

        Args:
            row: A row from `file_vintage_row`.

        Raises:
            ValueError: The row's columns differ from the declared ones.
        """
        self._append(self.file_vintage_uri, FILE_VINTAGE_COLUMNS, "program", [row])

    def append_fetch_log(self, rows: Sequence[Mapping[str, Any]]) -> None:
        """Append an artifact's `fetch_log` rows as one Delta commit.

        Args:
            rows: Rows from `fetch_log_row`, in request order.

        Raises:
            ValueError: A row's columns differ from the declared ones.
        """
        self._append(self.fetch_log_uri, FETCH_LOG_COLUMNS, "dt", rows)

    def read_file_vintage(self) -> pl.DataFrame | None:
        """The whole `file_vintage` table, or `None` if it has never been written."""
        return read_table(self.file_vintage_uri)

    def read_fetch_log(self) -> pl.DataFrame | None:
        """The whole `fetch_log` table, or `None` if it has never been written."""
        return read_table(self.fetch_log_uri)

    def read_state(self) -> LedgerState:
        """Read both tables into the state a capture run starts from.

        Returns:
            Each artifact's latest vintage (its highest `sequence`), baseline (its latest row
            with an outcome in `BASELINE_OUTCOMES`) and last GET (its latest GET row whose
            outcome is not `error`, with the `Last-Modified` it recorded), and each program's
            highest `sequence`. Absent tables give an empty state.
        """
        state = LedgerState()
        vintages = self.read_file_vintage()
        if vintages is not None and vintages.height:
            latest = vintages.sort("sequence").unique(subset="artifact_key", keep="last")
            for row in latest.iter_rows(named=True):
                state.latest[row["artifact_key"]] = LatestVintage(
                    row["file_vintage_id"], row["content_sha256"], row["sequence"]
                )
            tops = vintages.group_by("program").agg(pl.col("sequence").max())
            for program, top in tops.iter_rows():
                state.sequences[program] = top
        log = self.read_fetch_log()
        if log is not None and log.height:
            completed = (
                log.filter(pl.col("outcome").is_in(sorted(BASELINE_OUTCOMES)))
                .sort("fetched_at")
                .unique(subset="artifact_key", keep="last")
            )
            for row in completed.iter_rows(named=True):
                state.baselines[row["artifact_key"]] = Baseline(
                    row["http_last_modified"], row["etag"]
                )
            gets = log.filter((pl.col("method") == "GET") & (pl.col("outcome") != "error"))
            last = gets.sort("fetched_at").unique(subset="artifact_key", keep="last")
            for row in last.iter_rows(named=True):
                state.last_get[row["artifact_key"]] = row["fetched_at"]
                state.last_get_modified[row["artifact_key"]] = row["http_last_modified"]
        return state

    def _append(
        self, uri: str, columns: Columns, partition: str, rows: Sequence[Mapping[str, Any]]
    ) -> None:
        check_columns(uri, columns, rows)
        if uri not in self._ready:
            create_table(uri, columns, partition)
            self._ready.add(uri)
        write_table(uri, columns, rows)


def check_columns(uri: str, columns: Columns, rows: Sequence[Mapping[str, Any]]) -> None:
    """Refuse rows whose columns differ from a table's declared ones.

    Args:
        uri: The table's location, named in the error.
        columns: The table's declared columns.
        rows: The rows about to be written.

    Raises:
        ValueError: A row's columns differ from the declared ones.
    """
    names = {name for name, _, _ in columns}
    for row in rows:
        if set(row) != names:
            stray = sorted(set(row) ^ names)
            raise ValueError(f"row columns differ from {uri}'s declared schema: {stray}")


def create_table(uri: str, columns: Columns, partition: str | Sequence[str] | None = None) -> None:
    """Create a Delta table from its declared columns, unless it already exists.

    Args:
        uri: The table's location.
        columns: Its declared columns.
        partition: Its partition column, or its partition columns in order; `None` for an
            unpartitioned table.
    """
    schema = Schema([Field(n, _delta_type(t), nullable=null) for n, t, null in columns])
    if partition is None:
        partition_by = None
    else:
        partition_by = [partition] if isinstance(partition, str) else list(partition)
    DeltaTable.create(uri, schema=schema, partition_by=partition_by, mode="ignore")


def write_table(
    uri: str, columns: Columns, rows: Sequence[Mapping[str, Any]], *, mode: str = "append"
) -> None:
    """Write rows to a table created by `create_table`, in its declared types, as one commit.

    Args:
        uri: The table's location.
        columns: Its declared columns.
        rows: The rows, keyed by the declared names.
        mode: `"append"`, or `"overwrite"` to replace every row.

    Raises:
        ValueError: A row's columns differ from the declared ones.
    """
    check_columns(uri, columns, rows)
    pl.DataFrame(list(rows), schema=polars_schema(columns)).write_delta(uri, mode=mode)


def polars_schema(columns: Columns) -> pl.Schema:
    """A table's declared columns as polars types, for a frame written to it (merge stage S2.2).

    Args:
        columns: The table's declared columns.

    Returns:
        Each column's polars type, in order: a timestamp is microseconds in UTC,
        `array<string>` a list of strings, and a `StructArray` a list of structs.
    """
    return pl.Schema({name: _polars_type(kind) for name, kind, _ in columns})


def empty_table(columns: Columns) -> pl.DataFrame:
    """A table with no rows, in its declared types.

    Args:
        columns: The table's declared columns.

    Returns:
        An empty frame with those columns.
    """
    return pl.DataFrame(schema=polars_schema(columns))


def read_table(uri: str) -> pl.DataFrame | None:
    """A whole Delta table.

    Args:
        uri: The table's location.

    Returns:
        Its rows, or `None` if it has never been written.
    """
    try:
        return pl.read_delta(uri)
    except (TableNotFoundError, FileNotFoundError):
        return None


def _polars_type(kind: str | StructArray) -> pl.DataType:
    """A declared type's polars type."""
    if isinstance(kind, StructArray):
        return pl.List(pl.Struct({name: _POLARS[field] for name, field, _ in kind.fields}))
    return _POLARS[kind]


def _delta_type(kind: str | StructArray) -> PrimitiveType | ArrayType:
    """A declared type's Delta type: an `array<string>` holds no null element, and a
    `StructArray`'s elements are declared nullable (see `StructArray`)."""
    if isinstance(kind, StructArray):
        fields = [Field(n, PrimitiveType(t), nullable=null) for n, t, null in kind.fields]
        return ArrayType(StructType(fields), contains_null=True)
    if kind == "array<string>":
        return ArrayType(PrimitiveType("string"), contains_null=False)
    return PrimitiveType(kind)
