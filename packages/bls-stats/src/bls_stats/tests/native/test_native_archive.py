"""Archive commits (merge stage S2.2 C10): first written wins, the chains, order and the pair."""

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import polars as pl
import pytest
from bls_stats.capture.layout import FILE_VINTAGE, OBSERVATION, location
from bls_stats.capture.ledger import read_table
from bls_stats.findings.ledger import record
from bls_stats.native.commit import (
    ArchiveInputError,
    ProgramHalted,
    commit_archive,
)
from bls_stats.native.diff import ChainOrderError
from bls_stats.native.events import EventError, ReleaseEvent, release_events
from bls_stats.native.parse import parse_vintage
from bls_stats.native.rows import make_finding, type_rows
from bls_stats.native.tables import log_version, scan_log
from deltalake import DeltaTable
from native_doubles import archived_store
from store_doubles import by_key, derive_vintage

CES = "ces/ce.data.0.AllCESSeries"
FETCHED = datetime(2026, 9, 24, 12, 0, tzinfo=UTC)  # when S3 fetched the archive's sources
A, B, C = "CES0500000017", "CES0800000057", "CES1011330030"  # C has no M08


def _event(day: int) -> ReleaseEvent:
    """A `ces` archive event on day `day` of September 2026."""
    return ReleaseEvent("ces", "archive", datetime(2026, 9, day, 12, 30, tzinfo=UTC), "archive")


E1, E2, E3, E4, E5 = (_event(day) for day in (4, 11, 18, 19, 20))


def _vintage_row(root: str, file_vintage_id: str) -> dict[str, Any]:
    ledger = read_table(location(root, FILE_VINTAGE))
    (row,) = ledger.filter(pl.col("file_vintage_id") == file_vintage_id).to_dicts()
    return row


def _m08(rows: pl.DataFrame, unit: str, value: float) -> pl.DataFrame:
    """`unit`'s M08 row, at `value`."""
    cell = (pl.col("unit_key") == unit) & (pl.col("period_code") == "M08")
    return rows.filter(cell).with_columns(value=pl.lit(value))


def _logged(root: str) -> list[tuple[str, str, str, float | None, float | None]]:
    """The log's (event day, quality, change_kind, value, prev_value), in instant order."""
    log = scan_log(root).collect().sort("knowledge_time", "vintage_quality")
    return [
        (kt.day, quality, kind, value, prev)
        for kt, quality, kind, value, prev in log.select(
            "knowledge_time", "vintage_quality", "change_kind", "value", "prev_value"
        ).rows()
    ]


@pytest.fixture
def source(tmp_path) -> tuple[str, dict[str, Any], pl.DataFrame]:
    """A store root, a `seed_input` copy of the CES data file, and its typed rows of A, B and C."""
    base = by_key(archived_store(tmp_path), CES)
    vintage = derive_vintage(
        tmp_path, {**base, "artifact_class": "seed_input"}, lambda text: text, observed_at=FETCHED
    )
    typed = type_rows(parse_vintage(str(tmp_path), vintage).rows, "ces")
    return str(tmp_path), vintage, typed.filter(pl.col("unit_key").is_in([A, B, C]))


def test_reconstructed_rows_land_at_the_events_own_instant(source) -> None:
    root, vintage, typed = source
    rows = typed.filter(pl.col("unit_key").is_in([A, B]))
    outcome = commit_archive(root, vintage, E1, rows, "exact")
    assert (outcome.parse_state, outcome.replayed, outcome.written) == (
        "pending",
        False,
        {"first_print": 4},
    )
    log = scan_log(root).collect()
    assert set(log["knowledge_time"]) == {E1.knowledge_time}
    assert set(log.select("provenance", "vintage_quality").rows()) == {("reconstructed", "exact")}
    assert set(log["release_event_id"]) == {E1.release_event_id}
    assert log["revision"].null_count() == log["benchmark"].null_count() == 4
    assert not (Path(root) / "store" / "current_state").exists()
    row = _vintage_row(root, vintage["file_vintage_id"])
    assert (row["parse_state"], row["release_event_id"]) == ("pending", None)
    pair = f"{vintage['file_vintage_id']}|{E1.release_event_id}"
    assert DeltaTable(location(root, OBSERVATION)).transaction_version(pair) == 1
    assert release_events(root, "ces")["release_event_id"].to_list() == [E1.release_event_id]


def test_first_written_wins_across_two_sources_of_one_event(source, tmp_path) -> None:
    root, first, typed = source
    second = derive_vintage(
        tmp_path, first, lambda text: text, observed_at=FETCHED + timedelta(hours=1)
    )
    commit_archive(root, first, E1, typed.filter(pl.col("unit_key").is_in([A, B])), "exact")
    rows = pl.concat([_m08(typed, A, 999.0), typed.filter(pl.col("unit_key") == C)])
    outcome = commit_archive(root, second, E1, rows, "exact")
    assert outcome.written == {"first_print": 1}  # C's one row: A's M08 was written first
    values = scan_log(root).filter(pl.col("unit_key") == A).collect()["value"]
    assert 999.0 not in values.to_list()


def test_each_chain_diffs_against_its_own_predecessor(source) -> None:
    root, vintage, typed = source
    for event, quality, value in (
        (E1, "exact", 211.6),
        (E2, "exact", 212.0),
        (E3, "retrospective", 212.5),  # the first retrospective carriage takes E2's exact row
        (E4, "retrospective", 212.5),  # its own chain's E3: unchanged
        (E5, "exact", 212.0),  # its own chain's E2: unchanged
    ):
        outcome = commit_archive(root, vintage, event, _m08(typed, A, value), quality)
        assert outcome.parse_state == "pending"  # N6 found no break
    assert _logged(root) == [
        (4, "exact", "first_print", 211.6, None),
        (11, "exact", "revised", 212.0, 211.6),
        (18, "retrospective", "revised", 212.5, 212.0),
    ]


def test_a_later_row_in_the_chain_refuses_an_earlier_commit(source) -> None:
    root, vintage, typed = source
    commit_archive(root, vintage, E2, _m08(typed, A, 212.0), "exact")
    version = log_version(root)
    with pytest.raises(ChainOrderError, match="the exact chain holds 1 rows later than"):
        commit_archive(root, vintage, E1, _m08(typed, A, 211.6), "exact")
    assert log_version(root) == version
    assert release_events(root, "ces")["release_event_id"].to_list() == [E2.release_event_id]
    outcome = commit_archive(root, vintage, E1, _m08(typed, A, 211.6), "retrospective")
    assert outcome.written == {"first_print": 1}  # the retrospective chain holds nothing later


def test_the_transaction_pair_replays_and_counters_ride_on_the_rows(source) -> None:
    root, vintage, typed = source
    rows = _m08(typed, A, 211.6).with_columns(revision=pl.lit(0), benchmark=pl.lit(2025))
    commit_archive(root, vintage, E1, rows, "exact")
    version = log_version(root)
    again = commit_archive(root, vintage, E1, rows, "exact")
    assert (again.replayed, again.written, log_version(root)) == (True, {}, version)
    later = commit_archive(root, vintage, E2, _m08(typed, A, 212.0), "exact")
    assert later.written == {"revised": 1}  # the same source under another event
    log = scan_log(root).collect().sort("knowledge_time")
    assert log.select("revision", "benchmark").rows() == [(0, 2025), (None, None)]


def test_a_block_fails_the_source_and_writes_nothing_to_the_store(source) -> None:
    root, vintage, typed = source
    rows = pl.concat([_m08(typed, A, 211.6), _m08(typed, A, 211.6)])
    outcome = commit_archive(root, vintage, E1, rows, "exact")
    assert (outcome.parse_state, outcome.written) == ("failed", {})
    row = _vintage_row(root, vintage["file_vintage_id"])
    assert (row["parse_state"], row["parse_error"]) == ("failed", "key_uniqueness")
    assert row["release_event_id"] is None
    assert not (Path(root) / "store").exists()


def test_an_input_it_does_not_take_is_refused(source) -> None:
    root, vintage, typed = source
    ledger = read_table(location(root, FILE_VINTAGE))
    (observed,) = ledger.filter(
        (pl.col("artifact_key") == CES) & (pl.col("artifact_class") == "observed")
    ).to_dicts()
    with pytest.raises(ArchiveInputError, match="is observed, not seed_input"):
        commit_archive(root, observed, E1, typed, "exact")
    with pytest.raises(ArchiveInputError, match="vintage_quality 'final'"):
        commit_archive(root, vintage, E1, typed, "final")
    with pytest.raises(ArchiveInputError, match="lack typed columns: ref_year"):
        commit_archive(root, vintage, E1, typed.drop("ref_year"), "exact")
    with pytest.raises(ArchiveInputError, match="rows are not ces's"):
        commit_archive(root, vintage, E1, typed.with_columns(program=pl.lit("jolts")), "exact")
    unseasoned = typed.with_columns(seasonality=pl.lit(None, pl.String))
    with pytest.raises(ArchiveInputError, match="nulls in non-null columns: seasonality"):
        commit_archive(root, vintage, E1, unseasoned, "exact")
    routine = ReleaseEvent("ces", "routine", E1.knowledge_time, "scheduled")
    with pytest.raises(EventError, match="not a ces 'routine' one"):
        commit_archive(root, vintage, routine, typed, "exact")
    n6 = make_finding(
        "n6_prev_value_chain",
        vintage,
        E1,
        subject="prev_value chain",
        detail="injected",
        stage="post-commit",
    )
    record(root, [n6])
    with pytest.raises(ProgramHalted, match="ces is halted"):
        commit_archive(root, vintage, E1, typed, "exact")
    assert not (Path(root) / "store").exists()
    assert release_events(root, "ces").height == 0  # each refusal comes before put_event
