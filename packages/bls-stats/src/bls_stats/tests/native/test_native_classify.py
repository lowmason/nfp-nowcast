"""`classify` (merge stage S2.3 C4–C9): declaring events, the counters the seam commits, the
observed footprint, the rules, the breaker and the way out.

On a seeded fixture store (`seed_doubles.seeded_store`), whose calendar lists each program's
release before `T₀` with its `ref_date` (`SEED_RELEASES`). Times are US Eastern wall-clock times
(`_et`) in 2026.
"""

import re
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import polars as pl
import pytest
from bls_stats.capture.artifacts import PREBMK_URL
from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import Ledger, file_vintage_row, read_table
from bls_stats.findings.ledger import read_findings, resolve
from bls_stats.native import commit as committer
from bls_stats.native.bind import ANNOUNCEMENT_SERIES, seed_of, stored_events
from bls_stats.native.classify import classify
from bls_stats.native.commit import mark_vintage
from bls_stats.native.diff import diff_vintage
from bls_stats.native.driver import parse
from bls_stats.native.events import ReleaseEvent, put_event
from bls_stats.native.footprint import footprint
from bls_stats.native.tables import scan_log
from bls_stats.registry import REGISTRY
from native_doubles import archived_store
from seed_doubles import SEED_RELEASES, log_run, seeded_store, write_releases
from store_doubles import Edit, by_key, derive_vintage, labstat, qcew

EASTERN = ZoneInfo("America/New_York")
CES_DATA, JOLTS_DATA = "ces/ce.data.0.AllCESSeries", "jolts/jt.data.1.AllItems"
SINGLEFILE, BY_SIZE = "qcew/2025_qtrly_singlefile.zip", "qcew/2025_q1_by_size.zip"
PREBMK = next(iter(ANNOUNCEMENT_SERIES))
A = "CES0500000017"


def _et(month: int, day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(2026, month, day, hour, minute, tzinfo=EASTERN).astimezone(UTC)


OCTOBER = ("ces", "empsit", _et(10, 2, 8, 30), date(2026, 9, 12))


def _september() -> Edit:
    """September's CES release: every M08 series gains M09, A's M08 and M07 are revised, and A
    gains an M06, a first print older than the reach."""

    def change(record: dict[str, str]) -> Any:
        if record["period"] == "M08":
            kept = {**record, "value": "999.5"} if record["series_id"] == A else record
            return [kept, {**record, "period": "M09"}]
        if (record["series_id"], record["period"]) == (A, "M07"):
            return [{**record, "period": "M06", "value": "997.5"}, {**record, "value": "998.5"}]
        return record

    return labstat(change)


def _counted(root: str, event_id: str) -> dict[tuple[str, str, str], tuple[int, int]]:
    """Each row an event wrote: (`unit_key`, `period_code`, `change_kind`) to its counters."""
    rows = scan_log(root).filter(pl.col("release_event_id") == event_id).collect()
    return {
        (row["unit_key"], row["period_code"], row["change_kind"]): (
            row["revision"],
            row["benchmark"],
        )
        for row in rows.iter_rows(named=True)
    }


def _vintage(root: str, file_vintage_id: str) -> dict[str, Any]:
    ledger = read_table(location(root, FILE_VINTAGE))
    (row,) = ledger.filter(pl.col("file_vintage_id") == file_vintage_id).to_dicts()
    return row


def _event_of(root: str, program: str, vintage: dict[str, Any]) -> ReleaseEvent:
    bound = _vintage(root, vintage["file_vintage_id"])["release_event_id"]
    return stored_events(root, program)[bound]


def test_the_seed_declares_its_t_max_from_the_calendar_and_counts_its_rows(tmp_path) -> None:
    root, rows = str(tmp_path), seeded_store(tmp_path)
    assert parse(root, "ces", "pending").exit_code == 0
    seed = _event_of(root, "ces", by_key(rows, CES_DATA))
    assert (seed.release_kind, seed.t_max_period_code, seed.t_max_ref_date) == (
        "seed",
        "M08",
        date(2026, 8, 12),
    )
    assert (seed.secondary_kinds, seed.expected_footprint, seed.observed_footprint) == (
        (),
        None,
        None,
    )
    counted = {
        (period, counters)
        for (_, period, _), counters in _counted(root, seed.release_event_id).items()
    }
    assert counted == {("M08", (0, 0)), ("M07", (1, 0))}


def test_a_routine_event_declares_its_releases_ref_date_and_counts_its_rows(tmp_path) -> None:
    root, rows = str(tmp_path), seeded_store(tmp_path, [OCTOBER])
    parse(root, "ces", "pending")
    vintage = derive_vintage(
        tmp_path, by_key(rows, CES_DATA), _september(), observed_at=_et(10, 2, 8, 31)
    )
    assert parse(root, "ces", "pending").exit_code == 0
    event = _event_of(root, "ces", vintage)
    assert (event.release_kind, event.t_max_period_code, event.t_max_ref_date) == (
        "routine",
        "M09",
        date(2026, 9, 12),
    )
    assert event.secondary_kinds == ()
    assert event.expected_footprint == footprint("ces", (), (2026, 9), None)
    counted = _counted(root, event.release_event_id)
    assert counted[(A, "M09", "first_print")] == (0, 0)
    assert counted[(A, "M08", "revised")] == (1, 0)
    assert counted[(A, "M07", "revised")] == (2, 0)
    assert counted[(A, "M06", "first_print")] == (2, 0)  # older than the reach: its terminal


def test_a_declaration_is_reused_after_the_calendar_changes_the_release(
    tmp_path, monkeypatch
) -> None:
    root, rows = str(tmp_path), seeded_store(tmp_path, [OCTOBER])
    parse(root, "ces", "pending")
    vintage = derive_vintage(
        tmp_path, by_key(rows, CES_DATA), _september(), observed_at=_et(10, 2, 8, 31)
    )

    def dies(*args: Any, **kwargs: Any) -> None:
        raise OSError("disk full")

    with monkeypatch.context() as patch:  # not undo(), which would lift the store isolation too
        patch.setattr(committer, "append_log", dies)  # the commit dies after put_event
        assert [o.outcome for o in parse(root, "ces", "pending").outcomes] == ["failed"]
    declared = _event_of(root, "ces", vintage)
    assert declared.t_max_ref_date == date(2026, 9, 12)
    moved = (*OCTOBER[:3], date(2026, 8, 12))  # a later calendar vintage moves its ref_date
    write_releases(root, [*SEED_RELEASES, moved], observed=_et(10, 3, 9), sequence=2)
    assert [o.outcome for o in parse(root, "ces", "failed").outcomes] == ["parsed"]
    assert _event_of(root, "ces", vintage) == declared
    assert _counted(root, declared.release_event_id)[(A, "M08", "revised")] == (1, 0)


def test_qcews_two_file_event_and_its_seed_count_the_same_in_either_order(
    tmp_path_factory,
) -> None:
    release = ("qcew", "cewqtr", _et(12, 2, 10), date(2026, 6, 12))
    second_quarter = qcew(
        lambda r: [r, {**r, "qtr": "2"}] if (r["agglvl_code"], r["own_code"]) == ("10", "0") else r
    )
    wages = qcew(lambda r: {**r, "total_qtrly_wages": str(int(r["total_qtrly_wages"]) + 1)})
    edits = {SINGLEFILE: second_quarter, BY_SIZE: wages}
    stores = {}
    for order in ((SINGLEFILE, BY_SIZE), (BY_SIZE, SINGLEFILE)):
        path = tmp_path_factory.mktemp("qcew")
        root, rows = str(path), seeded_store(path, [release])
        parse(root, "qcew", by_key(rows, order[0])["file_vintage_id"])  # the seed, in this order
        parse(root, "qcew", "pending")
        for minute, key in enumerate(order, start=5):
            derive_vintage(path, by_key(rows, key), edits[key], observed_at=_et(12, 2, 10, minute))
        assert parse(root, "qcew", "pending").exit_code == 0
        log = scan_log(root).collect()
        stores[order] = log.select(
            "release_event_id",
            "unit_key",
            "measure_code",
            "period_code",
            "change_kind",
            "revision",
            "benchmark",
        ).sort(pl.all())
    first, second = stores.values()
    assert first.equals(second)
    events = {e.release_kind: e for e in stored_events(root, "qcew").values()}
    assert (events["routine"].t_max_period_code, events["routine"].t_max_ref_date) == (
        "Q02",
        date(2026, 6, 12),
    )
    assert set(first.filter(pl.col("period_code") == "Q02")["revision"]) == {3}


def test_the_seed_fails_naming_its_program_without_a_release_before_t0(tmp_path) -> None:
    root, rows = str(tmp_path), archived_store(tmp_path)
    log_run(root, rows)
    write_releases(root, [OCTOBER])  # after T₀ only
    put_event(root, seed_of(root, "ces").event)
    run = parse(root, "ces", "pending")
    (failed,) = [o for o in run.outcomes if o.outcome == "failed"]
    assert failed.artifact_key == CES_DATA
    assert failed.detail.startswith("DeclarationError: ces: the calendar declares no release")
    assert scan_log(root).collect().height == 0


def test_a_jolts_national_event_stages_the_state_rows_by_the_state_rule(tmp_path) -> None:
    at = datetime(2026, 9, 29, 14, 0, tzinfo=UTC)
    root, rows = str(tmp_path), seeded_store(tmp_path, [("jolts", "jolts", at, date(2026, 8, 31))])
    parse(root, "jolts", "pending")

    def change(record: dict[str, str]) -> Any:  # national gains M08; its California copy does not
        series = record["series_id"]
        extra = [{**record, "period": "M08"}] if record["period"] == "M07" else []
        if series[9:11] == "00":  # a national series, whose state code is 00
            extra.append({**record, "series_id": series[:9] + "06" + series[11:]})
        return [record, *extra]

    vintage = derive_vintage(tmp_path, by_key(rows, JOLTS_DATA), labstat(change), observed_at=at)
    event = ReleaseEvent(
        "jolts", "routine", at, "scheduled", geography_family="national", scheduled_at=at
    )
    diff = diff_vintage(root, vintage, event)
    national = footprint("jolts", (), (2026, 8), "national")
    interim = classify(root, diff, state_rule="interim").event
    assert interim.expected_footprint == national + footprint(
        "jolts", (), (2026, 7), "state", state_rule="interim"
    )
    rule = classify(root, diff, state_rule="national").event
    assert rule.expected_footprint == national + footprint(
        "jolts", (), (2026, 8), "state", state_rule="national"
    )


def test_an_announcement_bypasses_declaring_and_the_rules(tmp_path) -> None:
    """P8: an announcement's vintage is `skipped`, and its event gets no kinds, no `t_max`, no
    footprint and no finding."""
    root = str(tmp_path)
    seeded_store(tmp_path)
    parse(root, "ces", "pending")
    page = file_vintage_row(
        program="ces",
        artifact_key=PREBMK,
        url=PREBMK_URL,
        wire_sha256="1" * 64,
        content_sha256="1" * 64,
        byte_size=1,
        content_encoding=None,
        http_last_modified=None,
        etag=None,
        sequence=50,
        first_observed_at=_et(10, 2, 11, 3),
    )
    Ledger(root).append_file_vintage(page)
    assert [o.outcome for o in parse(root, "ces", "pending").outcomes] == ["skipped"]
    event = _event_of(root, "ces", page)
    assert (event.release_kind, event.secondary_kinds, event.t_max_ref_date) == (
        "announcement",
        (),
        None,
    )
    footprints = (event.expected_footprint, event.observed_footprint, event.footprint_divergence)
    assert footprints == (None, None, None)
    findings = read_findings(root, "ces")
    assert findings.filter(pl.col("release_event_id") == event.release_event_id).height == 0


@pytest.mark.parametrize(
    ("hours", "scheduled", "rule"),
    [
        (7, 7, "n2_knowledge_time_bound"),  # 7 hours after its vintage: past the tolerance
        (-1, -2, "n3_no_feed_knowledge_time"),  # an hour before its vintage, not its schedule
    ],
)
def test_an_event_that_breaks_n2_or_n3_blocks_its_vintage(tmp_path, hours, scheduled, rule) -> None:
    root, rows = str(tmp_path), seeded_store(tmp_path)
    parse(root, "ces", "pending")
    observed = _et(10, 2, 8, 31)
    vintage = derive_vintage(tmp_path, by_key(rows, CES_DATA), _september(), observed_at=observed)
    event = ReleaseEvent(
        "ces",
        "routine",
        observed + timedelta(hours=hours),
        "scheduled",
        scheduled_at=observed + timedelta(hours=scheduled),
    )
    put_event(root, event)  # a binding the routine never makes, persisted as if it had
    fvid = vintage["file_vintage_id"]
    mark_vintage(root, fvid, state="pending", release_event_id=event.release_event_id)
    (outcome,) = parse(root, "ces", "pending").outcomes
    assert (outcome.outcome, outcome.detail) == ("failed", rule)
    assert read_findings(root, "ces").filter(pl.col("rule_id") == rule)[
        "file_vintage_id"
    ].to_list() == [fvid]
    assert scan_log(root).filter(pl.col("file_vintage_id") == fvid).collect().height == 0


def _august_only() -> Edit:
    """A CES vintage whose newest period is still M08: A's M08 revised."""
    return labstat(
        lambda r: {**r, "value": "999.5"} if (r["series_id"], r["period"]) == (A, "M08") else r
    )


@pytest.mark.parametrize(
    ("ref", "edit", "hour", "subjects"),
    [
        (date(2026, 9, 12), _september, 8, set()),  # on time, carrying its declared M09
        (date(2026, 9, 12), _september, 15, {"late artifact"}),  # seven hours late
        (date(2026, 8, 12), _september, 8, {"period after t_max"}),  # M09 past a declared M08
        (date(2026, 9, 12), _august_only, 8, {"period before t_max"}),  # M08 short of M09
    ],
)
def test_schedule_divergence_warns_on_each_clause_and_not_on_time(
    tmp_path, ref, edit, hour, subjects
) -> None:
    root, rows = str(tmp_path), seeded_store(tmp_path, [(*OCTOBER[:3], ref)])
    parse(root, "ces", "pending")
    derive_vintage(tmp_path, by_key(rows, CES_DATA), edit(), observed_at=_et(10, 2, hour, 31))
    assert parse(root, "ces", "pending").exit_code == 0  # a warn never fails the vintage
    warned = read_findings(root, "ces").filter(pl.col("rule_id") == "schedule_divergence")
    assert set(warned["subject"]) == subjects


@pytest.mark.parametrize(("ref", "fires"), [(date(2026, 9, 12), False), (date(2026, 10, 12), True)])
def test_routine_cardinality_warns_on_a_release_that_skips_a_period(tmp_path, ref, fires) -> None:
    root, rows = str(tmp_path), seeded_store(tmp_path, [(*OCTOBER[:3], ref)])
    parse(root, "ces", "pending")
    derive_vintage(tmp_path, by_key(rows, CES_DATA), _september(), observed_at=_et(10, 2, 8, 31))
    assert parse(root, "ces", "pending").exit_code == 0
    assert ("routine_cardinality" in set(read_findings(root, "ces")["rule_id"])) is fires


def test_a_crash_after_the_declaration_keeps_the_first_vintages_warns(
    tmp_path, monkeypatch
) -> None:
    """A commit that dies after declaring its event has recorded its findings: the re-parse
    finds the event declared and raises no first-vintage warn again, so `routine_cardinality`
    stands, once (C7)."""
    root, rows = str(tmp_path), seeded_store(tmp_path, [(*OCTOBER[:3], date(2026, 10, 12))])
    parse(root, "ces", "pending")
    derive_vintage(tmp_path, by_key(rows, CES_DATA), _september(), observed_at=_et(10, 2, 8, 31))

    def dies(*args: Any, **kwargs: Any) -> None:
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(committer, "append_log", dies)  # the commit dies after put_event
        assert [o.outcome for o in parse(root, "ces", "pending").outcomes] == ["failed"]
    assert [o.outcome for o in parse(root, "ces", "failed").outcomes] == ["parsed"]
    assert _subjects(root, "ces", "routine_cardinality") == ["routine cardinality"]


def test_a_later_data_vintage_of_an_event_raises_no_first_vintage_warn(tmp_path) -> None:
    """QCEW's two-file event, at a release that skips a quarter: the singlefile, bound first, is
    its first data vintage and raises `routine_cardinality`; the by-size file raises none."""
    release = ("qcew", "cewqtr", _et(12, 2, 10), date(2026, 9, 12))  # Q3, with Q1 in force
    root, rows = str(tmp_path), seeded_store(tmp_path, [release])
    parse(root, "qcew", "pending")
    second_quarter = qcew(
        lambda r: [r, {**r, "qtr": "2"}] if (r["agglvl_code"], r["own_code"]) == ("10", "0") else r
    )
    wages = qcew(lambda r: {**r, "total_qtrly_wages": str(int(r["total_qtrly_wages"]) + 1)})
    first = derive_vintage(
        tmp_path, by_key(rows, SINGLEFILE), second_quarter, observed_at=_et(12, 2, 10, 5)
    )
    derive_vintage(tmp_path, by_key(rows, BY_SIZE), wages, observed_at=_et(12, 2, 10, 6))
    assert parse(root, "qcew", "pending").exit_code == 0
    warned = read_findings(root, "qcew").filter(pl.col("rule_id") == "routine_cardinality")
    assert warned["file_vintage_id"].to_list() == [first["file_vintage_id"]]


def _bumped(record: dict[str, str]) -> dict[str, str]:
    """A record with its value one higher; a `-` stays as it is."""
    try:
        return {**record, "value": str(float(record["value"]) + 1)}
    except ValueError:
        return record


def _subjects(root: str, program: str, rule: str) -> list[str]:
    """The subjects of one rule's findings."""
    return read_findings(root, program).filter(pl.col("rule_id") == rule)["subject"].to_list()


@pytest.mark.parametrize(("revised", "blocks"), [("every", True), ("one", False)])
def test_a_ces_benchmark_shaped_revision_at_m03_blocks_and_a_correction_does_not(
    tmp_path, revised, blocks
) -> None:
    at = datetime(2027, 4, 2, 12, 30, tzinfo=UTC)
    root, rows = str(tmp_path), seeded_store(tmp_path, [("ces", "empsit", at, date(2027, 3, 12))])
    parse(root, "ces", "pending")
    edit = labstat(lambda r: _bumped(r) if revised == "every" or r["series_id"] == A else r)
    vintage = derive_vintage(tmp_path, by_key(rows, CES_DATA), edit, observed_at=at)
    (outcome,) = parse(root, "ces", "pending").outcomes
    assert (outcome.outcome == "failed") is blocks
    assert _subjects(root, "ces", "benchmark_reference_period") == (
        ["benchmark shape"] if blocks else []
    )
    assert _subjects(root, "ces", "footprint_divergence") == ["footprint divergence"]  # a warn
    assert _event_of(root, "ces", vintage).t_max_period_code == "M03"


def test_a_bed_q3_release_revising_every_sa_series_history_blocks(tmp_path) -> None:
    at = datetime(2027, 1, 27, 15, 0, tzinfo=UTC)
    root, rows = str(tmp_path), seeded_store(tmp_path, [("bed", "cewbd", at, date(2026, 9, 12))])
    parse(root, "bed", "pending")
    edit = labstat(lambda r: _bumped(r) if r["series_id"][2] == "S" else r)
    derive_vintage(tmp_path, by_key(rows, "bed/bd.data.1.AllItems"), edit, observed_at=at)
    (outcome,) = parse(root, "bed", "pending").outcomes
    assert (outcome.outcome, outcome.detail) == ("failed", "benchmark_reference_period")


@pytest.mark.parametrize(("seasonal", "blocks"), [("S", False), ("U", True)])
def test_jolts_counts_only_nsa_cells_toward_a_benchmark_shape(tmp_path, seasonal, blocks) -> None:
    """A concurrent adjustment revises every SA series' history at a routine release, and does
    not block; the same revision of every NSA series does."""
    at = datetime(2027, 5, 4, 14, 0, tzinfo=UTC)
    release = ("jolts", "jolts", at, date(2027, 3, 31))
    root, rows = str(tmp_path), seeded_store(tmp_path, [release])
    parse(root, "jolts", "pending")
    edit = labstat(lambda r: _bumped(r) if r["series_id"][2] == seasonal else r)
    derive_vintage(tmp_path, by_key(rows, JOLTS_DATA), edit, observed_at=at)
    (outcome,) = parse(root, "jolts", "pending").outcomes
    assert (outcome.outcome == "failed") is blocks
    assert bool(_subjects(root, "jolts", "benchmark_reference_period")) is blocks


@pytest.mark.parametrize(("newest", "blocks"), [((2026, 12), True), ((2027, 1), False)])
def test_a_declared_m01_blocks_against_a_vintage_whose_newest_period_is_not(
    tmp_path, newest, blocks
) -> None:
    at = datetime(2027, 2, 5, 13, 30, tzinfo=UTC)
    root, rows = str(tmp_path), seeded_store(tmp_path, [("ces", "empsit", at, date(2027, 1, 12))])
    parse(root, "ces", "pending")
    year, month = newest
    added = {"year": str(year), "period": f"M{month:02d}"}
    edit = labstat(lambda r: [r, {**r, **added}] if r["period"] == "M08" else r)
    vintage = derive_vintage(tmp_path, by_key(rows, CES_DATA), edit, observed_at=at)
    (outcome,) = parse(root, "ces", "pending").outcomes
    assert (outcome.outcome == "failed") is blocks
    assert _subjects(root, "ces", "benchmark_reference_period") == (
        ["annual period"] if blocks else []
    )
    event = _event_of(root, "ces", vintage)
    assert (event.t_max_period_code, event.secondary_kinds) == ("M01", ("benchmark",))


@pytest.mark.parametrize(("skipped", "blocks"), [(False, False), (True, True)])
def test_qcew_final_label_blocks_a_quarter_final_before_its_print_count(
    tmp_path, skipped, blocks
) -> None:
    """The seed is at Q2 2025; the Q3 and Q4 2025 releases stage Q3; the Q1 2026 release writes
    Q3 at its terminal revision, its third print, or its second with the Q3 release skipped."""
    root, rows = str(tmp_path), archived_store(tmp_path)
    log_run(root, rows)
    seeded = ("qcew", "cewqtr", datetime(2025, 12, 3, 15, 0, tzinfo=UTC), date(2025, 6, 12))
    write_releases(root, [seeded, ("qcew", "cewqtr", _et(10, 7, 10), date(2026, 3, 12))])
    put_event(root, seed_of(root, "qcew").event)
    parse(root, "qcew", "pending")
    for quarter, day in ((3, 5), (4, 6)):  # the releases between, as stored events
        if skipped and quarter == 3:
            continue
        kt = _et(10, day, 10)
        put_event(
            root,
            ReleaseEvent(
                "qcew",
                "routine",
                kt,
                "scheduled",
                scheduled_at=kt,
                t_max_period_code=f"Q0{quarter}",
                t_max_ref_date=date(2025, 3 * quarter, 12),
                expected_footprint=footprint("qcew", (), (2025, quarter), None),
            ),
        )
    third = qcew(
        lambda r: [r, {**r, "qtr": "3"}] if (r["agglvl_code"], r["own_code"]) == ("10", "0") else r
    )
    derive_vintage(tmp_path, by_key(rows, SINGLEFILE), third, observed_at=_et(10, 7, 10, 5))
    (outcome,) = parse(root, "qcew", "pending").outcomes
    assert (outcome.outcome == "failed") is blocks
    assert _subjects(root, "qcew", "qcew_final_label") == (["final label"] if blocks else [])


def test_the_seed_runs_no_rule_but_n2_and_n3(tmp_path) -> None:
    """A QCEW seed writes final years, and raises no `qcew_final_label`: its prints would be
    the seed's own."""
    root = str(tmp_path)
    seeded_store(tmp_path)
    assert parse(root, "qcew", "pending").exit_code == 0
    assert read_findings(root, "qcew").height == 0


def test_a_resolved_req_13_block_reparses_to_parsed_as_classified(
    tmp_path,
) -> None:
    at = datetime(2027, 2, 5, 13, 30, tzinfo=UTC)
    root, rows = str(tmp_path), seeded_store(tmp_path, [("ces", "empsit", at, date(2027, 1, 12))])
    parse(root, "ces", "pending")
    december = labstat(lambda r: [r, {**r, "period": "M12"}] if r["period"] == "M08" else r)
    vintage = derive_vintage(tmp_path, by_key(rows, CES_DATA), december, observed_at=at)
    fvid = vintage["file_vintage_id"]
    assert parse(root, "ces", fvid).outcomes[0].outcome == "failed"
    (finding_id,) = read_findings(root, "ces").filter(
        pl.col("rule_id") == "benchmark_reference_period"
    )["finding_id"]
    resolve(root, finding_id, "a delayed benchmark, judged real")
    assert parse(root, "ces", fvid).outcomes[0].outcome == "parsed"
    held = read_findings(root, "ces").filter(pl.col("finding_id") == finding_id)
    assert held["state"].to_list() == ["resolved"]  # the same id, still on record
    written = scan_log(root).filter(pl.col("file_vintage_id") == fvid).collect()
    assert set(written["period_code"]) == {"M12"} and set(written["benchmark"]) == {0}


def test_a_resolved_n2_still_blocks(tmp_path) -> None:
    root, rows = str(tmp_path), seeded_store(tmp_path)
    parse(root, "ces", "pending")
    observed = _et(10, 2, 8, 31)
    vintage = derive_vintage(tmp_path, by_key(rows, CES_DATA), _september(), observed_at=observed)
    late = observed + timedelta(hours=7)
    event = ReleaseEvent("ces", "routine", late, "scheduled", scheduled_at=late)
    put_event(root, event)
    fvid = vintage["file_vintage_id"]
    mark_vintage(root, fvid, state="pending", release_event_id=event.release_event_id)
    assert parse(root, "ces", fvid).outcomes[0].outcome == "failed"
    (finding_id,) = read_findings(root, "ces")["finding_id"]
    resolve(root, finding_id, "judged harmless")
    assert (
        parse(root, "ces", fvid).outcomes[0].outcome == "failed"
    )  # binding broke: code, then reparse


def test_the_observed_footprint_records_each_cells_first_prints_and_revisions(tmp_path) -> None:
    root, rows = str(tmp_path), seeded_store(tmp_path, [OCTOBER])
    parse(root, "ces", "pending")
    vintage = derive_vintage(
        tmp_path, by_key(rows, CES_DATA), _september(), observed_at=_et(10, 2, 8, 31)
    )
    assert parse(root, "ces", "pending").exit_code == 0
    event = _event_of(root, "ces", vintage)
    assert {cell.file_vintage_id for cell in event.observed_footprint} == {
        vintage["file_vintage_id"]
    }
    observed = {
        (c.geography_family, c.seasonality, c.period_code, c.first_prints, c.revisions)
        for c in event.observed_footprint
    }
    assert observed == {
        (None, "S", "M06", 1, 0),  # A's first print, older than the reach
        (None, "S", "M07", 0, 1),
        (None, "S", "M08", 0, 1),
        (None, "S", "M09", 36, 0),
        (None, "U", "M09", 24, 0),
    }
    assert event.footprint_divergence == ()


def test_a_blocked_vintage_keeps_its_entries_and_a_re_run_replaces_them(tmp_path) -> None:
    at = datetime(2027, 4, 2, 12, 30, tzinfo=UTC)
    root, rows = str(tmp_path), seeded_store(tmp_path, [("ces", "empsit", at, date(2027, 3, 12))])
    parse(root, "ces", "pending")
    vintage = derive_vintage(tmp_path, by_key(rows, CES_DATA), labstat(_bumped), observed_at=at)
    fvid = vintage["file_vintage_id"]
    assert parse(root, "ces", fvid).outcomes[0].outcome == "failed"  # a benchmark shape at M03
    blocked = _event_of(root, "ces", vintage).observed_footprint
    assert blocked and {cell.file_vintage_id for cell in blocked} == {fvid}
    (finding_id,) = read_findings(root, "ces").filter(
        pl.col("rule_id") == "benchmark_reference_period"
    )["finding_id"]
    resolve(root, finding_id, "a delayed benchmark, judged real")
    assert parse(root, "ces", fvid).outcomes[0].outcome == "parsed"
    assert _event_of(root, "ces", vintage).observed_footprint == blocked


NOVEMBER = ("ces", "empsit", _et(11, 6, 8, 30), date(2026, 10, 12))


def _october() -> Edit:
    """October's CES release: every M08 series gains M09 and M10, and A's M07, outside the
    footprint, is revised."""

    def change(record: dict[str, str]) -> Any:
        if record["period"] == "M08":
            return [record, {**record, "period": "M09"}, {**record, "period": "M10"}]
        if (record["series_id"], record["period"]) == (A, "M07"):
            return {**record, "value": "998.5"}
        return record

    return labstat(change)


@pytest.mark.parametrize(
    ("release", "edit", "fires"), [(OCTOBER, _september, False), (NOVEMBER, _october, True)]
)
def test_footprint_divergence_warns_on_a_revision_outside_the_footprint(
    tmp_path, release, edit, fires
) -> None:
    root, rows = str(tmp_path), seeded_store(tmp_path, [release])
    parse(root, "ces", "pending")
    observed = release[2] + timedelta(minutes=1)
    vintage = derive_vintage(tmp_path, by_key(rows, CES_DATA), edit(), observed_at=observed)
    assert parse(root, "ces", "pending").exit_code == 0
    divergence = _event_of(root, "ces", vintage).footprint_divergence
    assert [(c.seasonality, c.period_code, c.revisions) for c in divergence] == (
        [("S", "M07", 1)] if fires else []
    )
    assert _subjects(root, "ces", "footprint_divergence") == (
        ["footprint divergence"] if fires else []
    )


CALIFORNIA = "JTU100000060000001JOR"  # a national NSA series' California copy


@pytest.mark.parametrize(("period", "fires"), [("M06", True), ("M07", False)])
def test_jolts_warns_on_a_state_change_beyond_the_state_reach(tmp_path, period, fires) -> None:
    """A national event stages the state family's reach: its newest period alone under the
    interim rule, national's stages under the national one. California's NSA M06 is beyond it
    under either, and its M07 is not."""
    at = datetime(2026, 9, 29, 14, 0, tzinfo=UTC)
    root, rows = str(tmp_path), seeded_store(tmp_path, [("jolts", "jolts", at, date(2026, 8, 31))])
    parse(root, "jolts", "pending")

    def california(record: dict[str, str]) -> Any:  # every national series gains a copy
        series = record["series_id"]
        if series[9:11] != "00":
            return record
        return [record, {**record, "series_id": series[:9] + "06" + series[11:]}]

    early = datetime(2026, 9, 25, 15, 0, tzinfo=UTC)
    first = derive_vintage(
        tmp_path, by_key(rows, JOLTS_DATA), labstat(california), observed_at=early
    )
    assert parse(root, "jolts", "pending").exit_code == 0  # an out-of-cycle vintage

    def august(record: dict[str, str]) -> Any:  # national gains M08; California revises `period`
        if (record["series_id"], record["period"]) == (CALIFORNIA, period):
            return _bumped(record)
        if record["period"] == "M07" and record["series_id"][9:11] == "00":
            return [record, {**record, "period": "M08"}]
        return record

    derive_vintage(tmp_path, first, labstat(august), observed_at=at + timedelta(minutes=1))
    assert parse(root, "jolts", "pending").exit_code == 0
    assert _subjects(root, "jolts", "jolts_state_prior_period_change") == (
        ["state prior-period change"] if fires else []
    )


DECEMBER = ("ces", "empsit", _et(12, 4, 8, 30), date(2026, 11, 12))
BENCHMARK = ("ces", "empsit", datetime(2027, 2, 5, 13, 30, tzinfo=UTC), date(2027, 1, 12))


def _rescaled(record: dict[str, str]) -> dict[str, str]:
    """A record with its value in other units, as a precision change gives it; a `-` stays."""
    try:
        return {**record, "value": str(float(record["value"]) * 1000)}
    except ValueError:
        return record


def _precision() -> Edit:
    """Every value rescaled."""
    return labstat(_rescaled)


def _benchmark() -> Edit:
    """A benchmark release: every value rescaled, inside the benchmark's window, and every M08
    series gains M01 2027."""
    return labstat(
        lambda r: (
            [_rescaled(r), {**r, "year": "2027", "period": "M01"}]
            if r["period"] == "M08"
            else _rescaled(r)
        )
    )


@pytest.mark.parametrize(
    ("release", "edit", "trips"),
    [
        (DECEMBER, _precision, True),  # every cell outside the footprint moves
        (NOVEMBER, _october, False),  # one cell outside the footprint moves
        (BENCHMARK, _benchmark, False),  # every cell moves, inside the benchmark's window
    ],
)
def test_the_breaker_warns_on_a_precision_change_and_not_on_a_release(
    tmp_path, release, edit, trips
) -> None:
    root, rows = str(tmp_path), seeded_store(tmp_path, [release])
    parse(root, "ces", "pending")
    observed = release[2] + timedelta(minutes=1)
    derive_vintage(tmp_path, by_key(rows, CES_DATA), edit(), observed_at=observed)
    assert parse(root, "ces", "pending").exit_code == 0  # a warn until V13
    assert _subjects(root, "ces", "mass_change_breaker") == (["mass change"] if trips else [])


def _window_only() -> Edit:
    """A benchmark release over older history: its window rescaled, the 2021 history as it was,
    and every M08 series gains M01 2027."""

    def change(record: dict[str, str]) -> Any:
        if record["year"] == "2021":
            return record
        if record["period"] == "M08":
            return [_rescaled(record), {**record, "year": "2027", "period": "M01"}]
        return _rescaled(record)

    return labstat(change)


def test_a_benchmark_release_scores_zero_over_the_live_cells_beyond_its_window(
    tmp_path, monkeypatch
) -> None:
    """A benchmark release revises its window, which the breaker does not count (A4). With 2021
    history live, beyond both of CES's windows, the family is evaluated, at 0 revisions: a
    `mass_change` of -1 records any evaluation."""
    monkeypatch.setitem(REGISTRY, "ces", replace(REGISTRY["ces"], mass_change=-1.0))
    root, rows = str(tmp_path), seeded_store(tmp_path, [BENCHMARK])
    parse(root, "ces", "pending")
    older = labstat(lambda r: [r, {**r, "year": "2021"}] if r["year"] == "2026" else r)
    history = derive_vintage(tmp_path, by_key(rows, CES_DATA), older, observed_at=_et(10, 20, 12))
    assert parse(root, "ces", "pending").exit_code == 0  # an out-of-cycle vintage
    observed = BENCHMARK[2] + timedelta(minutes=1)
    derive_vintage(tmp_path, history, _window_only(), observed_at=observed)
    assert parse(root, "ces", "pending").exit_code == 0
    breaker = read_findings(root, "ces").filter(pl.col("rule_id") == "mass_change_breaker")
    (detail,) = breaker["detail"]
    scored = re.search(r"ces: (\d+) revisions over (\d+) live cells", detail)
    assert scored is not None
    revisions, live = map(int, scored.groups())
    assert revisions == 0 and live > 0
