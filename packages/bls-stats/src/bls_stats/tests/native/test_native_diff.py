"""The scopes and the differ (merge stage S2.2 C7): change kinds, order, N4 and the QCEW scopes.

The scope fence (merge stage S2.2b C14) runs on a fixture and, read-only, on the live root (C18).
"""

from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import polars as pl
import pytest
from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import read_table
from bls_stats.findings.rules import rule
from bls_stats.native import diff as differ
from bls_stats.native.diff import (
    ChainOrderError,
    Scope,
    VintageDiff,
    authoritative_scope,
    diff_vintage,
)
from bls_stats.native.events import EventError, ReleaseEvent
from bls_stats.native.parse import NativeParseError, parse_vintage
from bls_stats.native.rows import PROVENANCE_BY_KIND, type_rows
from bls_stats.native.tables import append_log, log_version, scan_state
from native_doubles import archived_store, live_root
from store_doubles import Edit, by_key, derive_vintage, labstat, qcew

CES = "ces/ce.data.0.AllCESSeries"
SINGLEFILE = "qcew/2025_qtrly_singlefile.zip"
BY_SIZE = "qcew/2025_q1_by_size.zip"
T0 = datetime(2026, 9, 23, 23, 0, tzinfo=UTC)
T1 = datetime(2026, 10, 2, 12, 30, tzinfo=UTC)
T2 = datetime(2026, 10, 9, 12, 30, tzinfo=UTC)
SEED = ReleaseEvent("ces", "seed", T0, "seed")
R1 = ReleaseEvent("ces", "routine", T1, "scheduled")
R2 = ReleaseEvent("ces", "routine", T2, "scheduled")
# Four of the CES fixture's 89 series, each with M07 and M08.
A, B, C, D = "CES0500000017", "CES0800000057", "CES1011330030", "CES2000000010"
SIZE_LEVELS = ("21", "22", "23", "24", "25", "26", "61", "62", "63", "64")
UNIT = ("area_fips", "own_code", "industry_code", "agglvl_code", "size_code")


def _revisions(*, suppress: bool, discontinue: bool) -> Edit:
    """A's M08 revised and its M09 added, C's M07 footnote cleared; B's M08 `-`, D dropped."""

    def change(record: dict[str, str]) -> Any:
        cell = (record["series_id"], record["period"])
        if record["series_id"] == D and discontinue:
            return None
        if cell == (A, "M08"):
            return [{**record, "value": "212.0"}, {**record, "period": "M09", "value": "213.0"}]
        if cell == (B, "M08") and suppress:
            return {**record, "value": "-"}
        if cell == (C, "M07"):
            return {**record, "footnote_codes": ""}
        return record

    return labstat(change)


def _append(root: str, diff: VintageDiff) -> None:
    """Append a diff's rows to the log as `commit` does, leaving `current_state` to lag.

    The next `diff_vintage` rolls it forward first (C7 step 2).
    """
    assert not [f for f in diff.findings if rule(f.rule_id).severity == "block"]
    vintage, event = diff.vintage, diff.event
    metadata = {
        "file_vintage_id": vintage["file_vintage_id"],
        "release_event_id": event.release_event_id,
        "program": vintage["program"],
        "provenance": PROVENANCE_BY_KIND[event.release_kind],
    }
    append_log(root, diff.rows, app_id=vintage["file_vintage_id"], metadata=metadata)


def _kinds(diff: VintageDiff) -> dict[str, int]:
    return dict(diff.rows.group_by("change_kind").len().rows())


def _changes(diff: VintageDiff) -> dict[tuple[str, str], tuple[str, float | None, float | None]]:
    rows = diff.rows.select("unit_key", "period_code", "change_kind", "value", "prev_value")
    return {(unit, period): tuple(rest) for unit, period, *rest in rows.rows()}


def _values(diff: VintageDiff) -> dict[tuple[str, str], float]:
    rows = diff.rows.select("unit_key", "period_code", "value").rows()
    return {(unit, period): value for unit, period, value in rows}


@pytest.fixture
def ces(tmp_path) -> tuple[str, dict[str, Any]]:
    """A fixture store's root, and its CES data vintage."""
    return str(tmp_path), by_key(archived_store(tmp_path), CES)


def test_each_data_artifact_declares_its_scope(tmp_path) -> None:
    rows = archived_store(tmp_path)
    for program, key in (
        ("ces", CES),
        ("jolts", "jolts/jt.data.1.AllItems"),
        ("bed", "bed/bd.data.1.AllItems"),
    ):
        assert authoritative_scope(by_key(rows, key)) == Scope(program)
    all_sizes = ("10", "11", "12", "13", "14", "15", "16", "50", "51", "52", "53", "54", "55", "56")
    assert authoritative_scope(by_key(rows, SINGLEFILE)) == Scope("qcew", 2025, all_sizes)
    by_size = Scope("qcew", 2025, SIZE_LEVELS, ("5",), "Q01")
    assert authoritative_scope(by_key(rows, BY_SIZE)) == by_size
    assert authoritative_scope(by_key(rows, "ces/ce.series")) is None


def test_a_seed_diff_is_all_first_prints_and_writes_nothing(ces) -> None:
    root, base = ces
    ledger = read_table(location(root, FILE_VINTAGE))
    seeded = diff_vintage(root, base, SEED)
    assert _kinds(seeded) == {"first_print": 149}
    assert seeded.rows["prev_value"].null_count() == 149
    assert set(seeded.rows["knowledge_time"]) == {T0}
    assert set(seeded.rows["provenance"]) == {"seed"}
    assert set(seeded.rows["file_vintage_id"]) == {base["file_vintage_id"]}
    assert seeded.t_max == ("M08", date(2026, 8, 12))
    assert seeded.cells["cells"].to_list() == [89, 60]
    assert (seeded.replay, seeded.observation_version, seeded.findings) == (False, None, ())
    root_dir = Path(root)
    assert not (root_dir / "store").exists()
    assert not (root_dir / "ledger" / "release_event").exists()
    assert not (root_dir / "ledger" / "finding").exists()
    assert read_table(location(root, FILE_VINTAGE)).equals(ledger)


def test_each_change_kind_and_its_prev_value(ces) -> None:
    root, base = ces
    seeded = diff_vintage(root, base, SEED)
    _append(root, seeded)
    before = _values(seeded)
    first = diff_vintage(
        root,
        derive_vintage(
            Path(root), base, _revisions(suppress=True, discontinue=True), observed_at=T1
        ),
        R1,
    )
    assert first.observation_version == log_version(root)  # the roll-forward wrote no log row
    assert _changes(first) == {
        (A, "M08"): ("revised", 212.0, before[A, "M08"]),
        (A, "M09"): ("first_print", 213.0, None),
        (B, "M08"): ("suppressed", None, before[B, "M08"]),
        (C, "M07"): ("footnote_only", before[C, "M07"], before[C, "M07"]),
        (D, "M07"): ("deleted", None, before[D, "M07"]),
        (D, "M08"): ("deleted", None, before[D, "M08"]),
    }
    assert first.t_max == ("M09", date(2026, 9, 12))
    suppressed = first.rows.filter(pl.col("change_kind") == "suppressed").row(0, named=True)
    assert (suppressed["suppressed"], suppressed["footnote_codes"]) == (True, "P")
    tombstones = first.rows.filter(pl.col("change_kind") == "deleted")
    assert set(tombstones["industry_code"]) == {"20000000"}  # the state row's codes and tags
    assert set(tombstones["footnote_codes"]) == {"P"}
    assert set(tombstones["knowledge_time"]) == {T1}
    _append(root, first)
    second = diff_vintage(
        root,
        derive_vintage(
            Path(root), base, _revisions(suppress=False, discontinue=False), observed_at=T2
        ),
        R2,
    )
    assert _changes(second) == {
        (B, "M08"): ("unsuppressed", before[B, "M08"], None),
        (D, "M07"): ("reinstated", before[D, "M07"], None),
        (D, "M08"): ("reinstated", before[D, "M08"], None),
    }


def test_a_discontinued_series_is_deleted_once(ces) -> None:
    root, base = ces
    _append(root, diff_vintage(root, base, SEED))
    edit = _revisions(suppress=True, discontinue=True)
    first = diff_vintage(root, derive_vintage(Path(root), base, edit, observed_at=T1), R1)
    _append(root, first)
    again = derive_vintage(Path(root), base, edit, observed_at=T2)  # the same bytes, later
    assert diff_vintage(root, again, R2).rows.height == 0  # D's tombstones stay as they are


def test_an_event_behind_the_scopes_state_is_refused_before_parsing(ces, monkeypatch) -> None:
    root, base = ces
    _append(root, diff_vintage(root, base, SEED))
    later = derive_vintage(
        Path(root), base, _revisions(suppress=True, discontinue=True), observed_at=T1
    )
    version = log_version(root)

    def unparsed(*args: Any) -> None:
        raise AssertionError("the vintage was parsed")

    monkeypatch.setattr(differ, "parse_vintage", unparsed)
    early = ReleaseEvent("ces", "routine", T0 - timedelta(seconds=1), "scheduled")
    with pytest.raises(ChainOrderError, match="later than the event's knowledge_time"):
        diff_vintage(root, later, early)
    assert log_version(root) == version


def test_an_event_at_the_states_own_instant_is_left_to_key_uniqueness(ces) -> None:
    root, base = ces
    _append(root, diff_vintage(root, base, SEED))
    later = derive_vintage(
        Path(root), base, _revisions(suppress=True, discontinue=True), observed_at=T1
    )
    same = diff_vintage(root, later, SEED)  # not refused
    (finding,) = [f for f in same.findings if f.rule_id == "key_uniqueness"]
    held = "5 rows to write carry a key the log holds at 2026-09-23T23:00:00+00:00"
    assert finding.detail.startswith(held)  # A's M09 is the sixth row, and new


def test_a_deleted_row_outside_the_scope_blocks(ces, monkeypatch) -> None:
    root, base = ces
    _append(root, diff_vintage(root, base, SEED))
    later = derive_vintage(
        Path(root), base, _revisions(suppress=True, discontinue=True), observed_at=T1
    )
    deleted_rows = differ._deleted_rows

    def with_a_stray(*args: Any) -> pl.DataFrame:
        rows = deleted_rows(*args)
        stray = rows.head(1).with_columns(
            ref_date=pl.lit(date(2020, 1, 12)),
            period_code=pl.lit("M01"),
            ref_year=pl.lit(2020, pl.Int32),
        )
        return pl.concat([rows, stray])

    monkeypatch.setattr(differ, "_deleted_rows", with_a_stray)
    result = diff_vintage(root, later, R1)
    (finding,) = [f for f in result.findings if f.rule_id == "n4_deleted_outside_scope"]
    assert (rule(finding.rule_id).severity, finding.stage) == ("block", "differ")
    assert finding.detail == (
        f"1 deleted rows fall outside {CES}'s authoritative_scope: {D} value 2020-01-12 M01"
    )


def test_an_undeclared_scope_warns_and_deletes_nothing(ces, monkeypatch) -> None:
    root, base = ces
    _append(root, diff_vintage(root, base, SEED))
    later = derive_vintage(
        Path(root), base, _revisions(suppress=True, discontinue=True), observed_at=T1
    )
    monkeypatch.setattr(differ, "authoritative_scope", lambda vintage: None)
    result = diff_vintage(root, later, R1)
    (finding,) = [f for f in result.findings if f.rule_id == "n4_undeclared_scope"]
    assert (rule(finding.rule_id).severity, finding.stage) == ("warn", "differ")
    assert _kinds(result) == {"revised": 1, "first_print": 1, "suppressed": 1, "footnote_only": 1}


def test_a_labstat_file_deletes_across_its_span_only(ces) -> None:
    root, base = ces

    def with_june(record: dict[str, str]) -> Any:
        return [record, {**record, "period": "M06"}] if record["period"] == "M07" else record

    june = derive_vintage(Path(root), base, labstat(with_june), observed_at=T0)
    _append(root, diff_vintage(root, june, SEED))

    def withdrawn(record: dict[str, str]) -> Any:
        if record["period"] == "M06" or record["series_id"] == D:
            return None  # June leaves the span; D is discontinued
        return None if (record["series_id"], record["period"]) == (A, "M07") else record

    later = derive_vintage(Path(root), june, labstat(withdrawn), observed_at=T1)
    result = diff_vintage(root, later, R1)
    assert set(_changes(result)) == {(A, "M07"), (D, "M07"), (D, "M08")}
    assert _kinds(result) == {"deleted": 3}  # no June row: the file no longer spans it


def test_a_singlefile_leaves_the_by_size_keys_and_its_uncarried_quarters(tmp_path) -> None:
    root, fixtures = str(tmp_path), archived_store(tmp_path)
    seed = ReleaseEvent("qcew", "seed", T0, "seed")
    for key in (SINGLEFILE, BY_SIZE):
        _append(root, diff_vintage(root, by_key(fixtures, key), seed))
    national = ("US000", "0", "10", "10", "0")

    def second_quarter(record: dict[str, str]) -> Any:
        if tuple(record[column] for column in UNIT) == national:
            return None
        return [record, {**record, "qtr": "2"}]

    both = derive_vintage(
        tmp_path, by_key(fixtures, SINGLEFILE), qcew(second_quarter), observed_at=T1
    )
    first = diff_vintage(root, both, ReleaseEvent("qcew", "routine", T1, "scheduled"))
    assert _kinds(first) == {"first_print": 2712, "deleted": 8}
    tombstones = first.rows.filter(pl.col("change_kind") == "deleted")
    assert set(tombstones.select("unit_key", "period_code").rows()) == {("US000|0|10|10|0", "Q01")}
    assert not first.rows.filter(pl.col("agglvl_code").is_in(SIZE_LEVELS)).height
    assert first.t_max == ("Q02", date(2025, 6, 12))
    _append(root, first)

    def second_only(record: dict[str, str]) -> Any:
        return record if record["qtr"] == "2" else None

    later = derive_vintage(tmp_path, both, qcew(second_only), observed_at=T2)
    second = diff_vintage(root, later, ReleaseEvent("qcew", "routine", T2, "scheduled"))
    assert second.rows.height == 0  # Q1 is not carried, so it is untouched
    state = scan_state(root).collect()
    sizes = state.filter(pl.col("agglvl_code").is_in(SIZE_LEVELS))
    assert (sizes.height, set(sizes["change_kind"])) == (5112, {"first_print"})
    assert state.filter(pl.col("period_code") == "Q01").height == 2720 + 5112


def test_a_by_size_file_leaves_the_singlefile_keys(tmp_path) -> None:
    root, fixtures = str(tmp_path), archived_store(tmp_path)
    seed = ReleaseEvent("qcew", "seed", T0, "seed")
    for key in (SINGLEFILE, BY_SIZE):
        _append(root, diff_vintage(root, by_key(fixtures, key), seed))
    kept: list[dict[str, str]] = []

    def first_only(record: dict[str, str]) -> Any:
        if kept:
            return None
        kept.append(record)
        return record

    later = derive_vintage(tmp_path, by_key(fixtures, BY_SIZE), qcew(first_only), observed_at=T1)
    diff = diff_vintage(root, later, ReleaseEvent("qcew", "routine", T1, "scheduled"))
    assert _kinds(diff) == {"deleted": 5112 - 8}  # every size key but the kept record's eight
    assert set(diff.rows["agglvl_code"]) <= set(SIZE_LEVELS)  # no singlefile key is deleted
    assert (set(diff.rows["own_code"]), set(diff.rows["period_code"])) == ({"5"}, {"Q01"})


def test_a_row_outside_the_fence_is_neither_diffed_nor_written_and_warns(tmp_path) -> None:
    root, fixtures = str(tmp_path), archived_store(tmp_path)
    moved: list[dict[str, str]] = []
    dated: list[dict[str, str]] = []

    def out_of_scope(record: dict[str, str]) -> Any:
        """One record copied to `own_code` 1; a second copied with `qtr` corrupted to `9`."""
        if not moved:
            moved.append(record)
            return [record, {**record, "own_code": "1"}]
        if not dated:
            dated.append(record)
            return [record, {**record, "qtr": "9"}]
        return record

    later = derive_vintage(tmp_path, by_key(fixtures, BY_SIZE), qcew(out_of_scope), observed_at=T1)
    diff = diff_vintage(root, later, ReleaseEvent("qcew", "seed", T0, "seed"))
    assert (diff.rows.height, set(diff.rows["own_code"])) == (5112, {"5"})
    (warned,) = [f for f in diff.findings if f.rule_id == "unknown_qcew_own_code"]
    assert warned.subject == f"agglvl {moved[0]['agglvl_code']} own_code 1"
    (blocked,) = [f for f in diff.findings if f.rule_id == "closed_vocabulary"]
    assert blocked.subject == "null ref_date"


@pytest.mark.real_store
def test_the_real_by_size_vintages_hold_no_row_outside_their_fence() -> None:
    """C18's fence check (C14): no real by-size row falls outside its artifact's scope."""
    root = live_root()
    ledger = read_table(location(root, FILE_VINTAGE))
    by_size = ledger.filter(
        pl.col("artifact_key").str.ends_with("_q1_by_size.zip")
        & (pl.col("artifact_class") == "observed")
    )
    assert by_size.height
    outside = {}
    for vintage in by_size.iter_rows(named=True):
        typed = type_rows(parse_vintage(root, vintage).rows, "qcew")
        outside[vintage["artifact_key"]] = typed.filter(~authoritative_scope(vintage).keys()).height
    assert set(outside.values()) == {0}, outside


def test_a_replay_after_a_later_commit_writes_nothing_and_is_not_refused(ces) -> None:
    root, base = ces
    seeded = diff_vintage(root, base, SEED)
    _append(root, seeded)
    later = derive_vintage(
        Path(root), base, _revisions(suppress=True, discontinue=True), observed_at=T1
    )
    _append(root, diff_vintage(root, later, R1))
    again = diff_vintage(root, base, SEED)  # current_state now holds R1's later rows
    assert (again.replay, again.rows.height) == (True, 0)
    assert again.t_max == seeded.t_max and again.cells.equals(seeded.cells)
    assert again.observation_version == log_version(root)
    assert not [f for f in again.findings if f.rule_id == "key_uniqueness"]


def test_a_vintage_or_an_event_the_differ_does_not_take_is_refused(tmp_path) -> None:
    root, fixtures = str(tmp_path), archived_store(tmp_path)
    base = by_key(fixtures, CES)
    with pytest.raises(NativeParseError, match="ces/ce.series is not a native parse input"):
        diff_vintage(root, by_key(fixtures, "ces/ce.series"), SEED)
    seed_input = derive_vintage(
        tmp_path, {**base, "artifact_class": "seed_input"}, lambda text: text, observed_at=T1
    )
    with pytest.raises(NativeParseError, match="is seed_input, not observed: commit_archive"):
        diff_vintage(root, seed_input, SEED)
    archive = ReleaseEvent("ces", "archive", T0, "archive")
    with pytest.raises(EventError, match="not 'archive'"):
        diff_vintage(root, base, archive)
    with pytest.raises(EventError, match="a jolts event cannot take the ces vintage"):
        diff_vintage(root, base, ReleaseEvent("jolts", "seed", T0, "seed"))
    with pytest.raises(EventError, match="knowledge_time_source"):
        diff_vintage(root, base, ReleaseEvent("ces", "seed", T0, "guessed"))
    assert not (tmp_path / "store").exists()
