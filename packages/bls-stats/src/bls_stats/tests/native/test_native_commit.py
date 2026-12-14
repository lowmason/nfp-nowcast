"""The native commit (merge stage S2.2 C8): its order, blocks, refusals, counters and replay."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import polars as pl
import pytest
from bls_stats.capture.layout import FILE_VINTAGE, OBSERVATION, location
from bls_stats.capture.ledger import read_table
from bls_stats.findings.ledger import read_findings
from bls_stats.native import commit as committer
from bls_stats.native.commit import (
    CommitOutcome,
    StaleDiff,
    VintageStateError,
    commit,
    mark_vintage,
)
from bls_stats.native.counters import Counters
from bls_stats.native.diff import diff_vintage
from bls_stats.native.events import EventError, ReleaseEvent, release_events
from bls_stats.native.rows import make_finding
from bls_stats.native.tables import log_version, recorded, scan_log, scan_state, state_version
from deltalake import DeltaTable
from native_doubles import archived_store
from store_doubles import Edit, by_key, derive_vintage, labstat

CES = "ces/ce.data.0.AllCESSeries"
T0 = datetime(2026, 9, 23, 23, 0, tzinfo=UTC)
T1 = datetime(2026, 10, 2, 12, 30, tzinfo=UTC)
T2 = datetime(2026, 10, 9, 12, 30, tzinfo=UTC)
SEED = ReleaseEvent("ces", "seed", T0, "seed")
R1 = ReleaseEvent("ces", "routine", T1, "scheduled")
R2 = ReleaseEvent("ces", "routine", T2, "scheduled")
A = "CES0500000017"
STEPS = ("put_event", "append_log", "roll_forward", "record", "mark_vintage")


class Crash(Exception):
    """A run dying at one step of a commit."""


def _crash(*args: Any, **kwargs: Any) -> None:
    raise Crash


def _revise(value: str) -> Edit:
    """A's M08 set to `value`."""
    return labstat(
        lambda record: (
            {**record, "value": value}
            if (record["series_id"], record["period"]) == (A, "M08")
            else record
        )
    )


def _vintage_row(root: str, file_vintage_id: str) -> dict[str, Any]:
    ledger = read_table(location(root, FILE_VINTAGE))
    (row,) = ledger.filter(pl.col("file_vintage_id") == file_vintage_id).to_dicts()
    return row


@pytest.fixture
def ces(tmp_path) -> tuple[str, dict[str, Any]]:
    """A fixture store's root, and its CES data vintage."""
    return str(tmp_path), by_key(archived_store(tmp_path), CES)


def test_a_seed_commit_writes_the_rows_the_state_the_event_and_the_vintage(ces) -> None:
    root, base = ces
    fvid = base["file_vintage_id"]
    outcome = commit(root, diff_vintage(root, base, SEED))
    assert outcome == CommitOutcome(
        fvid, SEED.release_event_id, "parsed", False, {"first_print": 149}, ()
    )
    assert scan_log(root).collect().height == scan_state(root).collect().height == 149
    assert state_version(root) == log_version(root)
    assert DeltaTable(location(root, OBSERVATION)).transaction_version(fvid) == 1
    assert release_events(root, "ces")["release_event_id"].to_list() == [SEED.release_event_id]
    row = _vintage_row(root, fvid)
    assert (row["parse_state"], row["parse_error"]) == ("parsed", None)
    assert row["release_event_id"] == SEED.release_event_id


@pytest.mark.parametrize("crash_at", [*STEPS, None])
def test_a_commit_writes_in_its_order(ces, monkeypatch, crash_at) -> None:
    root, base = ces
    fvid = base["file_vintage_id"]
    warn = make_finding("row_count_band", base, SEED, subject="null rate", detail="injected")
    diff = replace(diff_vintage(root, base, SEED), findings=(warn,))
    if crash_at is None:
        commit(root, diff)
    else:
        monkeypatch.setattr(committer, crash_at, _crash)
        with pytest.raises(Crash):
            commit(root, diff)
    done = (
        release_events(root, "ces").height == 1,
        recorded(root, fvid),
        state_version(root) is not None and state_version(root) == log_version(root),
        read_findings(root).height == 1,
        _vintage_row(root, fvid)["parse_state"] == "parsed",
    )
    reached = len(STEPS) if crash_at is None else STEPS.index(crash_at)
    assert done == tuple(step < reached for step in range(len(STEPS)))


def test_a_block_fails_the_vintage_with_its_event_and_writes_nothing_to_the_store(ces) -> None:
    root, base = ces
    repeated = labstat(
        lambda record: (
            [record, record] if (record["series_id"], record["period"]) == (A, "M07") else record
        )
    )
    early = datetime(2026, 8, 20, 12, tzinfo=UTC)  # before M08 ends
    vintage = derive_vintage(Path(root), base, repeated, observed_at=early)
    outcome = commit(root, diff_vintage(root, vintage, SEED))
    assert (outcome.parse_state, outcome.replayed, outcome.written) == ("failed", False, {})
    row = _vintage_row(root, vintage["file_vintage_id"])
    assert (row["parse_state"], row["parse_error"]) == ("failed", "key_uniqueness, temporal_order")
    assert row["release_event_id"] == SEED.release_event_id  # a re-parse reuses it (Req 8)
    assert sorted(read_findings(root)["rule_id"]) == ["key_uniqueness", "temporal_order"]
    assert release_events(root, "ces").height == 1
    assert not (Path(root) / "store").exists()


def test_a_stale_diff_is_refused_before_any_write(tmp_path) -> None:
    root, fixtures = str(tmp_path), archived_store(tmp_path)
    base, jolts = by_key(fixtures, CES), by_key(fixtures, "jolts/jt.data.1.AllItems")
    stale = diff_vintage(root, base, SEED)
    other = commit(root, diff_vintage(root, jolts, ReleaseEvent("jolts", "seed", T0, "seed")))
    assert other.parse_state == "parsed"
    with pytest.raises(StaleDiff, match="read store/observation version None, and the log is at 1"):
        commit(root, stale)
    assert release_events(root, "ces").height == 0
    assert scan_log(root).filter(pl.col("program") == "ces").collect().height == 0
    assert _vintage_row(root, base["file_vintage_id"])["parse_state"] == "pending"


def test_the_event_argument_replaces_the_diffs_under_the_same_id(ces) -> None:
    root, base = ces
    seeded = diff_vintage(root, base, SEED)
    moved = replace(SEED, knowledge_time=T0 + timedelta(seconds=1))
    with pytest.raises(EventError, match="is not the diff's"):
        commit(root, seeded, event=moved)
    with pytest.raises(EventError, match="knowledge_time_source 'observed' is not the diff's"):
        commit(root, seeded, event=replace(SEED, knowledge_time_source="observed"))
    assert not (Path(root) / "ledger" / "release_event").exists()
    commit(root, seeded, event=replace(SEED, secondary_kinds=("benchmark",)))
    assert release_events(root, "ces")["secondary_kinds"].to_list() == [["benchmark"]]


def test_counters_are_written_when_given_and_null_otherwise(ces) -> None:
    root, base = ces
    counters = Counters(revision=pl.col("ref_date").dt.month(), benchmark=pl.lit(1))
    commit(root, diff_vintage(root, base, SEED), counters=counters)
    log = scan_log(root).collect()
    assert log["revision"].to_list() == log["ref_date"].dt.month().to_list()  # per row
    assert log["benchmark"].unique().to_list() == [1]
    revised = derive_vintage(Path(root), base, _revise("212.0"), observed_at=T1)
    commit(root, diff_vintage(root, revised, R1))
    row = scan_log(root).filter(pl.col("release_event_id") == R1.release_event_id).collect()
    assert row.select("revision", "benchmark").rows() == [(None, None)]


def test_an_unchanged_vintage_appends_nothing_and_records_no_transaction(ces) -> None:
    root, base = ces
    commit(root, diff_vintage(root, base, SEED))
    copy = derive_vintage(Path(root), base, lambda text: text, observed_at=T1)
    version = log_version(root)
    outcome = commit(root, diff_vintage(root, copy, R1))
    assert (outcome.parse_state, outcome.replayed, outcome.written) == ("parsed", False, {})
    assert log_version(root) == version
    assert not recorded(root, copy["file_vintage_id"])
    assert _vintage_row(root, copy["file_vintage_id"])["release_event_id"] == R1.release_event_id


def test_a_crash_after_the_append_replays_after_a_later_commit(ces, monkeypatch) -> None:
    root, base = ces
    commit(root, diff_vintage(root, base, SEED))
    first = derive_vintage(Path(root), base, _revise("212.0"), observed_at=T1)
    monkeypatch.setattr(committer, "roll_forward", _crash)
    with pytest.raises(Crash):  # dies after the append
        commit(root, diff_vintage(root, first, R1))
    monkeypatch.undo()
    uri = location(root, OBSERVATION)
    assert DeltaTable(uri).transaction_version(first["file_vintage_id"]) == 1
    assert _vintage_row(root, first["file_vintage_id"])["parse_state"] == "pending"
    DeltaTable(uri).optimize.compact()  # a compaction commit inside the lag
    assert state_version(root) < log_version(root) - 1
    second = derive_vintage(Path(root), base, _revise("213.5"), observed_at=T2)
    later = commit(root, diff_vintage(root, second, R2))  # its diff rolls the lag forward
    assert later.written == {"revised": 1}
    prev = scan_log(root).filter(pl.col("release_event_id") == R2.release_event_id).collect()
    assert prev["prev_value"].to_list() == [212.0]  # R1's row was absorbed across the compaction
    again = diff_vintage(root, first, R1)  # current_state holds R2's later row: no refusal
    assert (again.replay, again.rows.height) == (True, 0)
    version = log_version(root)
    outcome = commit(root, again)
    assert (outcome.parse_state, outcome.replayed, outcome.written) == ("parsed", True, {})
    assert log_version(root) == version
    assert _vintage_row(root, first["file_vintage_id"])["release_event_id"] == R1.release_event_id


def test_a_replay_under_another_event_is_refused_naming_the_recorded_one(ces, monkeypatch) -> None:
    root, base = ces
    commit(root, diff_vintage(root, base, SEED))
    first = derive_vintage(Path(root), base, _revise("212.0"), observed_at=T1)
    monkeypatch.setattr(committer, "roll_forward", _crash)
    with pytest.raises(Crash):  # dies after the append, the vintage's event still unset
        commit(root, diff_vintage(root, first, R1))
    monkeypatch.undo()
    rebound = replace(R1, knowledge_time=T1 + timedelta(minutes=5))  # its binding moved
    with pytest.raises(EventError, match=f"carry release event {R1.release_event_id}, not"):
        diff_vintage(root, first, rebound)
    row = _vintage_row(root, first["file_vintage_id"])
    assert (row["parse_state"], row["release_event_id"]) == ("pending", None)
    assert rebound.release_event_id not in release_events(root, "ces")["release_event_id"]
    outcome = commit(root, diff_vintage(root, first, R1))  # bound to the recorded event
    assert (outcome.parse_state, outcome.replayed) == ("parsed", True)


def test_a_replayed_commit_checks_the_chains_of_the_rows_it_wrote(ces, monkeypatch) -> None:
    root, base = ces
    commit(root, diff_vintage(root, base, SEED))
    first = derive_vintage(Path(root), base, _revise("212.0"), observed_at=T1)
    diff = diff_vintage(root, first, R1)
    broken = replace(diff, rows=diff.rows.with_columns(prev_value=pl.lit(999.0)))
    monkeypatch.setattr(committer, "roll_forward", _crash)
    with pytest.raises(Crash):  # dies after appending a row that breaks its chain
        commit(root, broken)
    monkeypatch.undo()
    outcome = commit(root, diff_vintage(root, first, R1))
    assert (outcome.parse_state, outcome.replayed) == ("failed", True)
    assert "n6_prev_value_chain" in [finding.rule_id for finding in outcome.findings]
    assert _vintage_row(root, first["file_vintage_id"])["parse_error"] == "n6_prev_value_chain"


def test_mark_vintage_sets_one_row_and_refuses_an_unknown_id(ces) -> None:
    root, base = ces
    fvid = base["file_vintage_id"]
    others = read_table(location(root, FILE_VINTAGE)).filter(pl.col("file_vintage_id") != fvid)
    event_id = SEED.release_event_id
    mark_vintage(root, fvid, state="failed", error="it can't parse", release_event_id=event_id)
    row = _vintage_row(root, fvid)
    assert (row["parse_state"], row["parse_error"], row["release_event_id"]) == (
        "failed",
        "it can't parse",
        event_id,
    )
    mark_vintage(root, fvid, state="pending")
    row = _vintage_row(root, fvid)
    assert (row["parse_state"], row["parse_error"], row["release_event_id"]) == (
        "pending",
        None,
        None,
    )
    ledger = read_table(location(root, FILE_VINTAGE))
    assert (
        ledger.filter(pl.col("file_vintage_id") != fvid)
        .sort("file_vintage_id")
        .equals(others.sort("file_vintage_id"))
    )
    with pytest.raises(VintageStateError, match="no file_vintage f{64}"):
        mark_vintage(root, "f" * 64, state="parsed")
    with pytest.raises(VintageStateError, match="is not a sha256"):
        mark_vintage(root, "x' OR '1'='1", state="parsed")
    with pytest.raises(VintageStateError, match="parse_state 'done'"):
        mark_vintage(root, fvid, state="done")
