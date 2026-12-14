"""The native log and its state (merge stage S2.2 C2, C8): appends, merges and the roll-forward."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import polars as pl
import pytest
from bls_stats.capture.layout import CURRENT_STATE, OBSERVATION, location
from bls_stats.capture.ledger import polars_schema
from bls_stats.native.events import ReleaseEvent
from bls_stats.native.parse import parse_vintage
from bls_stats.native.rows import stamp, type_rows
from bls_stats.native.tables import (
    OBSERVATION_COLUMNS,
    STATE_KEY,
    append_log,
    held_keys,
    log_commits,
    log_version,
    merge_state,
    recorded,
    roll_forward,
    scan_log,
    scan_state,
    state_version,
)
from deltalake import DeltaTable
from native_doubles import archived_store
from store_doubles import by_key, derive_vintage, first_prints, labstat

CES = "ces/ce.data.0.AllCESSeries"
T0 = datetime(2026, 9, 23, 23, 0, tzinfo=UTC)
SEED = ReleaseEvent("ces", "seed", T0, "seed")


def _meta(vintage: dict[str, Any], event: ReleaseEvent, provenance: str) -> dict[str, str]:
    return {
        "file_vintage_id": vintage["file_vintage_id"],
        "release_event_id": event.release_event_id,
        "program": vintage["program"],
        "provenance": provenance,
    }


@pytest.fixture
def ces(tmp_path) -> tuple[str, dict[str, Any]]:
    """A fixture store's root, and its CES data vintage."""
    return str(tmp_path), by_key(archived_store(tmp_path), CES)


def test_append_log_writes_once_under_its_transaction(ces) -> None:
    root, vintage = ces
    seeded = first_prints(Path(root), vintage, SEED)
    app_id, meta = vintage["file_vintage_id"], _meta(vintage, SEED, "seed")
    assert not recorded(root, app_id)
    assert append_log(root, seeded, app_id=app_id, metadata=meta)
    assert recorded(root, app_id)
    assert not append_log(root, seeded, app_id=app_id, metadata=meta)  # Delta would not refuse it
    log = scan_log(root).collect()
    assert log.height == seeded.height == 149
    assert log.schema == polars_schema(OBSERVATION_COLUMNS)
    uri = location(root, OBSERVATION)
    assert DeltaTable(uri).metadata().partition_columns == ["program", "ref_year"]
    (entry,) = [e for e in log_commits(root, None) if "file_vintage_id" in e]
    assert {key: entry[key] for key in meta} == meta
    assert held_keys(root, "ces", T0).equals(seeded.select(STATE_KEY))
    assert held_keys(root, "ces", T0 + timedelta(microseconds=1)).height == 0
    assert held_keys(root, "jolts", T0).height == 0


def test_before_the_first_write_both_tables_read_empty(tmp_path) -> None:
    root = str(tmp_path)
    for scan in (scan_log, scan_state):
        frame = scan(root).collect()
        assert frame.height == 0 and frame.schema == polars_schema(OBSERVATION_COLUMNS)
    assert (log_version(root), state_version(root), log_commits(root, None)) == (None, None, [])
    assert not recorded(root, "a" * 64)
    assert not roll_forward(root)
    assert not (tmp_path / "store").exists()


def test_merge_state_keeps_each_keys_latest_row_and_records_the_version(ces) -> None:
    root, vintage = ces
    seeded = first_prints(Path(root), vintage, SEED)
    merge_state(root, seeded, version=1)
    assert state_version(root) == 1
    later = ReleaseEvent("ces", "routine", T0 + timedelta(days=9), "scheduled")
    earlier = replace(SEED, knowledge_time=T0 - timedelta(days=1))
    newer = first_prints(Path(root), vintage, later).head(3).with_columns(value=pl.lit(-1.0))
    older = first_prints(Path(root), vintage, earlier).slice(3, 2).with_columns(value=pl.lit(-2.0))
    merge_state(root, pl.concat([newer, older]), version=2)
    state = scan_state(root).collect()
    assert state.height == seeded.height and state_version(root) == 2
    values = dict(zip(state.select(STATE_KEY).rows(), state["value"], strict=True))
    assert [values[key] for key in newer.select(STATE_KEY).rows()] == [-1.0] * 3
    assert [values[key] for key in older.select(STATE_KEY).rows()] == seeded.slice(3, 2)[
        "value"
    ].to_list()
    merge_state(root, older, version=3)  # nothing to merge: an empty commit records the version
    assert state_version(root) == 3 and scan_state(root).collect().equals(state)


def test_a_merge_reads_only_the_partitions_its_rows_touch(ces) -> None:
    """A merge scans its rows' partitions of `current_state` alone (merge stage S2.2b C13).

    A streamed merge scans every file of the table, so its memory grew with the store: on a
    clone of the real root, QCEW's backfill after the other three programs' peaked at 16.38 GiB,
    and at 6.30 GiB unstreamed (plan 29).
    """
    root, vintage = ces
    seeded = first_prints(Path(root), vintage, SEED)
    merge_state(root, pl.concat([seeded, seeded.with_columns(program=pl.lit("jolts"))]), version=1)
    later = ReleaseEvent("ces", "routine", T0 + timedelta(days=9), "scheduled")
    revised = first_prints(Path(root), vintage, later).head(3).with_columns(value=pl.lit(-1.0))
    merge_state(root, revised, version=2)
    metrics = DeltaTable(location(root, CURRENT_STATE)).history(1)[0]["operationMetrics"]
    assert metrics["num_target_rows_updated"] == 3
    assert metrics["num_target_files_scanned"] == 1  # CES's partition
    assert metrics["num_target_files_skipped_during_scan"] == 1  # JOLTS's, never read


def test_roll_forward_absorbs_a_lag_across_a_compaction(ces) -> None:
    root, base = ces
    append_log(
        root,
        first_prints(Path(root), base, SEED),
        app_id=base["file_vintage_id"],
        metadata=_meta(base, SEED, "seed"),
    )
    assert roll_forward(root) and state_version(root) == log_version(root)
    assert not roll_forward(root)  # already current
    typed = type_rows(parse_vintage(root, base).rows, "ces")

    def append_revision(n: int, rows: pl.DataFrame) -> None:
        vintage = {**base, "file_vintage_id": str(n) * 64}
        event = ReleaseEvent("ces", "routine", T0 + timedelta(days=7 * n), "scheduled")
        changed = rows.with_columns(
            change_kind=pl.lit("revised"), prev_value=pl.col("value"), value=pl.col("value") + n
        )
        append_log(
            root,
            stamp(changed, vintage, event),
            app_id=vintage["file_vintage_id"],
            metadata=_meta(vintage, event, "observed"),
        )

    append_revision(1, typed.head(2))
    DeltaTable(location(root, OBSERVATION)).optimize.compact()
    append_revision(2, typed.slice(1, 2))
    assert state_version(root) < log_version(root)
    assert [e.get("file_vintage_id") for e in log_commits(root, state_version(root))] == [
        "1" * 64,
        None,  # the compaction names no vintage
        "2" * 64,
    ]
    assert roll_forward(root) and state_version(root) == log_version(root)
    state = scan_state(root).collect()
    values = dict(zip(state.select(STATE_KEY).rows(), state["value"], strict=True))
    keys, seeded = typed.head(3).select(STATE_KEY).rows(), typed.head(3)["value"].to_list()
    assert [values[key] for key in keys] == [seeded[0] + 1, seeded[1] + 2, seeded[2] + 2]
    assert state.height == typed.height


def test_roll_forward_merges_the_callers_commit_as_it_holds_it(ces, monkeypatch) -> None:
    """The caller's commit, when it alone lags, merges from memory (merge stage S2.2b C13).

    Read back, BED's full-history commit held its 4.56 million rows twice: V2 peaked at
    13.5-15.0 GiB on the workstation, and at 11.3-11.5 GiB merged as held (plan 29).
    """
    root, base = ces
    reads: list[str] = []
    scan = scan_log

    def spy(at: str) -> pl.LazyFrame:
        reads.append(at)
        return scan(at)

    monkeypatch.setattr("bls_stats.native.tables.scan_log", spy)

    def append(n: int) -> tuple[str, pl.DataFrame]:
        vintage = {**base, "file_vintage_id": str(n) * 64}
        event = ReleaseEvent("ces", "routine", T0 + timedelta(days=n), "scheduled")
        rows = first_prints(Path(root), vintage, event).with_columns(value=pl.lit(float(n)))
        meta = _meta(vintage, event, "observed")
        append_log(root, rows, app_id=vintage["file_vintage_id"], metadata=meta)
        return vintage["file_vintage_id"], rows

    assert roll_forward(root, written=append(1)) and reads == []
    assert scan_state(root).collect()["value"].unique().to_list() == [1.0]
    append(2)  # a commit the caller does not hold lags beside its own, so the log is read
    assert roll_forward(root, written=append(3)) and reads == [root]
    assert state_version(root) == log_version(root)
    assert scan_state(root).collect()["value"].unique().to_list() == [3.0]


def test_the_version_reads_take_a_bounded_window_of_history(ces, monkeypatch) -> None:
    root, base = ces
    seeded = first_prints(Path(root), base, SEED)
    for n in (1, 2, 3):  # the log's versions 1 to 3, after its creation at 0
        vintage = {**base, "file_vintage_id": str(n) * 64}
        meta = _meta(vintage, SEED, "seed")
        append_log(root, seeded, app_id=vintage["file_vintage_id"], metadata=meta)
    merge_state(root, seeded.gather_every(2), version=1)
    merge_state(root, seeded.gather_every(2, offset=1), version=2)  # a second file per partition
    DeltaTable(location(root, CURRENT_STATE)).optimize.compact()  # a commit that records none
    limits = []
    history = DeltaTable.history

    def spy(self: DeltaTable, limit: int | None = None) -> list[dict[str, Any]]:
        limits.append(limit)
        return history(self, limit)

    monkeypatch.setattr(DeltaTable, "history", spy)
    assert state_version(root) == 2
    assert [e["file_vintage_id"] for e in log_commits(root, 1)] == ["2" * 64, "3" * 64]
    assert limits == [1, 2, 2]  # the state's window widens past the compaction; the log's is exact
    assert len(log_commits(root, None)) == 4 and limits[-1] is None


def test_roll_forward_passes_over_reconstructed_commits(ces) -> None:
    root, base = ces
    archive = ReleaseEvent("ces", "archive", T0 - timedelta(days=30), "archive")
    rows = first_prints(Path(root), base, archive)
    assert set(rows["provenance"]) == {"reconstructed"}
    app_id = f"{base['file_vintage_id']}|{archive.release_event_id}"
    append_log(root, rows, app_id=app_id, metadata=_meta(base, archive, "reconstructed"))
    assert roll_forward(root)
    assert scan_state(root).collect().height == 0
    assert state_version(root) == log_version(root)


def test_a_derived_vintage_repeats_byte_for_byte_and_parses(tmp_path) -> None:
    fixtures = archived_store(tmp_path)
    base = by_key(fixtures, CES)
    target = ("CES0500000017", "M08")

    def revise(record: dict[str, str]) -> dict[str, str]:
        return (
            {**record, "value": "1.5"}
            if (record["series_id"], record["period"]) == target
            else record
        )

    one = derive_vintage(tmp_path, base, labstat(revise), observed_at=T0)
    two = derive_vintage(tmp_path, base, labstat(revise), observed_at=T0 + timedelta(hours=1))
    assert one["wire_sha256"] == two["wire_sha256"] != base["wire_sha256"]
    assert one["file_vintage_id"] != two["file_vintage_id"]
    assert (one["sequence"], two["sequence"]) == (9, 10)  # after the fixtures' 1, 4 and 8
    rows = parse_vintage(str(tmp_path), one).rows
    edited = rows.filter((pl.col("series_id") == target[0]) & (pl.col("period") == target[1]))
    assert edited["value"].to_list() == ["1.5"]
    copied = derive_vintage(tmp_path, base, lambda text: text, observed_at=T0)
    assert copied["content_sha256"] == base["content_sha256"]
    singlefile = by_key(fixtures, "qcew/2025_qtrly_singlefile.zip")
    zipped = derive_vintage(tmp_path, singlefile, lambda text: text, observed_at=T0)
    assert parse_vintage(str(tmp_path), zipped).rows.height == 340
