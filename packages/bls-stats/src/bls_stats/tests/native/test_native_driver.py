"""The routine (merge stage S2.2b C4, C5): the guards, the binding prefix, each form's calls, the
fail-stop, the exceptions and the seed, on a seeded fixture store (`seed_doubles.seeded_store`).

Times are US Eastern wall-clock times (`_et`); the fixtures' `T₀`s are on the evening of
2026-09-23, and the calendar's `empsit` releases are on 2026-10-02 and 2026-11-06 at 08:30.
"""

from dataclasses import replace
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import polars as pl
import pytest
from bls_stats.capture.artifacts import PREBMK_URL, QCEW_REVISIONS_CSV_URL
from bls_stats.capture.layout import (
    FILE_VINTAGE,
    RELEASE_EVENT,
    SERIES_CATALOG_VINTAGE,
    location,
)
from bls_stats.capture.ledger import Ledger, file_vintage_row, read_table
from bls_stats.findings.ledger import read_findings, record
from bls_stats.native import driver
from bls_stats.native.bind import (
    ANNOUNCEMENT_SERIES,
    REVISIONS_CSV_KEY,
    BindError,
    seed_of,
    stored_events,
)
from bls_stats.native.commit import ProgramHalted, StaleDiff, mark_vintage
from bls_stats.native.diff import ChainOrderError
from bls_stats.native.driver import Outcome, ProgramRun, parse, seed
from bls_stats.native.events import ReleaseEvent, put_event
from bls_stats.native.rows import make_finding
from bls_stats.native.tables import log_version, scan_log
from bls_stats.registry import REGISTRY
from deltalake import DeltaTable
from native_doubles import archived_store
from seed_doubles import log_run, seeded_store
from store_doubles import Edit, by_key, derive_vintage, labstat

EASTERN = ZoneInfo("America/New_York")
CES_DATA, CES_SERIES = "ces/ce.data.0.AllCESSeries", "ces/ce.series"
SINGLEFILE, BY_SIZE = "qcew/2025_qtrly_singlefile.zip", "qcew/2025_q1_by_size.zip"
PREBMK = next(iter(ANNOUNCEMENT_SERIES))
A = "CES0500000017"


def _et(month: int, day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(2026, month, day, hour, minute, tzinfo=EASTERN).astimezone(UTC)


EMPSIT = (("ces", "empsit", _et(10, 2, 8, 30)), ("ces", "empsit", _et(11, 6, 8, 30)))


def _revise(value: str) -> Edit:
    """A's M08 set to `value`."""
    return labstat(
        lambda record: (
            {**record, "value": value}
            if (record["series_id"], record["period"]) == (A, "M08")
            else record
        )
    )


def _repeat() -> Edit:
    """A's M07 twice: a `key_uniqueness` block."""
    return labstat(
        lambda record: (
            [record, record] if (record["series_id"], record["period"]) == (A, "M07") else record
        )
    )


def _vintage(root: str, file_vintage_id: str) -> dict[str, Any]:
    ledger = read_table(location(root, FILE_VINTAGE))
    (row,) = ledger.filter(pl.col("file_vintage_id") == file_vintage_id).to_dicts()
    return row


def _fixture(root: str, key: str) -> dict[str, Any]:
    """An artifact's one vintage, as the ledger holds it now."""
    return by_key(read_table(location(root, FILE_VINTAGE)).to_dicts(), key)


def _page(root: str, key: str, url: str, sequence: int, at: datetime) -> dict[str, Any]:
    """A vintage with no blob, for a form the routine never opens: an announcement or a CSV."""
    row = file_vintage_row(
        program=key.split("/")[0],
        artifact_key=key,
        url=url,
        wire_sha256=f"{sequence:064x}",
        content_sha256=f"{sequence:064x}",
        byte_size=1,
        content_encoding=None,
        http_last_modified=None,
        etag=None,
        sequence=sequence,
        first_observed_at=at,
    )
    Ledger(root).append_file_vintage(row)
    return row


@pytest.fixture
def store(tmp_path) -> tuple[str, list[dict[str, Any]]]:
    """A seeded fixture store: its root and the fixtures' rows."""
    return str(tmp_path), seeded_store(tmp_path, EMPSIT)


@pytest.fixture
def ces(store) -> tuple[str, dict[str, Any]]:
    """The store with CES's seed parsed: its root and the seed's data vintage."""
    root, rows = store
    assert parse(root, "ces", "pending").exit_code == 0
    return root, by_key(rows, CES_DATA)


def test_the_seed_parses_each_form_under_the_seed_event(store) -> None:
    root, rows = store
    csv = _page(root, REVISIONS_CSV_KEY, QCEW_REVISIONS_CSV_URL, 47, _et(9, 23, 18, 50))
    log_run(root, [csv])  # a vintage of the seed run: T₀ stays the ZIPs'
    runs = {program: parse(root, program, "pending") for program in REGISTRY}
    assert {program: run.exit_code for program, run in runs.items()} == dict.fromkeys(REGISTRY, 0)
    assert [(o.artifact_key, o.outcome) for o in runs["qcew"].outcomes] == [
        (SINGLEFILE, "parsed"),
        (BY_SIZE, "parsed"),
        (REVISIONS_CSV_KEY, "skipped"),
    ]
    seeds = {
        p: next(e for e in stored_events(root, p).values() if e.release_kind == "seed")
        for p in REGISTRY
    }
    expected = {row["artifact_key"]: ("parsed", seeds[row["program"]]) for row in rows}
    expected[REVISIONS_CSV_KEY] = ("skipped", None)  # P2: the first cycle's CSV takes no event
    stored = {
        row["artifact_key"]: (row["parse_state"], row["release_event_id"])
        for row in read_table(location(root, FILE_VINTAGE)).to_dicts()
        if row["program"] in REGISTRY
    }
    assert stored == {
        key: (state, event and event.release_event_id) for key, (state, event) in expected.items()
    }
    catalogs = pl.read_delta(location(root, SERIES_CATALOG_VINTAGE))
    assert catalogs["file_vintage_id"].n_unique() == 10  # CES 2, JOLTS 4, BED 4
    assert (seeds["ces"].t_max_period_code, seeds["ces"].t_max_ref_date) == (
        "M08",
        date(2026, 8, 12),
    )
    assert seeds["qcew"].t_max_period_code == "Q01"


def test_later_vintages_of_each_form_bind_and_parse(ces) -> None:
    root, base = ces
    data = derive_vintage(Path(root), base, _revise("212.0"), observed_at=_et(10, 2, 11, 2))
    prebmk = _page(root, PREBMK, PREBMK_URL, data["sequence"] + 1, _et(10, 2, 11, 3))
    run = parse(root, "ces", "pending")
    assert [(o.artifact_key, o.outcome) for o in run.outcomes] == [
        (CES_DATA, "parsed"),
        (PREBMK, "skipped"),
    ]
    events = stored_events(root, "ces")
    routine = events[_vintage(root, data["file_vintage_id"])["release_event_id"]]
    assert (routine.release_kind, routine.knowledge_time) == ("routine", _et(10, 2, 8, 30))
    assert routine.t_max_period_code == "M08"
    announcement = events[_vintage(root, prebmk["file_vintage_id"])["release_event_id"]]
    assert (announcement.release_kind, announcement.knowledge_time) == (
        "announcement",
        _et(10, 2, 11, 3),
    )
    assert _vintage(root, prebmk["file_vintage_id"])["parse_state"] == "skipped"
    logged = scan_log(root).select("file_vintage_id").collect()["file_vintage_id"].to_list()
    assert data["file_vintage_id"] in logged and prebmk["file_vintage_id"] not in logged  # P8


def test_a_seed_input_vintage_is_never_selected(ces) -> None:
    """The routine selects `observed` vintages only (P2): a `seed_input` one stays as it is."""
    root, _ = ces
    row = file_vintage_row(
        program="ces",
        artifact_key="ces/archive/ce.data.0.AllCESSeries.2019",
        url="https://example.invalid/ce.data.2019",
        wire_sha256="1" * 64,
        content_sha256="1" * 64,
        byte_size=1,
        content_encoding=None,
        http_last_modified=None,
        etag=None,
        sequence=50,
        first_observed_at=_et(10, 2, 12),
    )
    Ledger(root).append_file_vintage({**row, "artifact_class": "seed_input"})
    assert parse(root, "ces", "pending").outcomes == ()
    kept = _vintage(root, row["file_vintage_id"])
    assert (kept["parse_state"], kept["release_event_id"]) == ("pending", None)


def test_an_out_of_cycle_events_t_max_is_the_one_in_force_advanced_by_a_newer_period(ces) -> None:
    """Merge stage S2.3 C4: the seed's M08 is in force, and an early posting of M09 advances it."""
    root, base = ces
    september = labstat(lambda r: [r, {**r, "period": "M09"}] if r["period"] == "M08" else r)
    early = derive_vintage(Path(root), base, september, observed_at=_et(10, 1, 11, 2))
    assert parse(root, "ces", "pending").exit_code == 0
    event = stored_events(root, "ces")[_vintage(root, early["file_vintage_id"])["release_event_id"]]
    assert (event.release_kind, event.t_max_period_code, event.t_max_ref_date) == (
        "out_of_cycle",
        "M09",
        date(2026, 9, 12),
    )
    assert (event.secondary_kinds, event.expected_footprint) == ((), None)
    written = scan_log(root).filter(pl.col("release_event_id") == event.release_event_id)
    counted = written.select("period_code", "revision", "benchmark").collect()
    assert set(counted.rows()) == {("M09", 0, 0)}
    warned = read_findings(root, "ces").filter(pl.col("rule_id") == "schedule_divergence")
    assert warned["subject"].to_list() == ["period after t_max"]  # an early posting


def test_a_failed_data_vintage_holds_its_artifacts_later_vintages_and_the_others_go_on(ces) -> None:
    root, base = ces
    failed = derive_vintage(Path(root), base, _repeat(), observed_at=_et(9, 25, 11, 2))
    series = _fixture(root, CES_SERIES)
    catalog = derive_vintage(Path(root), series, lambda text: text, observed_at=_et(10, 2, 11, 1))
    later = derive_vintage(Path(root), base, _revise("212.0"), observed_at=_et(10, 2, 11, 2))
    run = parse(root, "ces", "pending")
    assert [(o.file_vintage_id, o.outcome) for o in run.outcomes] == [
        (failed["file_vintage_id"], "failed"),
        (catalog["file_vintage_id"], "parsed"),
        (later["file_vintage_id"], "held"),
    ]
    assert run.outcomes[0].detail == "key_uniqueness"
    assert run.exit_code == 1
    held = _vintage(root, later["file_vintage_id"])
    assert (held["parse_state"], held["release_event_id"]) == (
        "pending",
        run.outcomes[2].release_event_id,
    )
    assert run.outcomes[2].release_event_id is not None  # bound before the hold


def test_a_late_vintage_held_behind_a_failed_one_keeps_its_binding_beside_a_later_capture(
    ces,
) -> None:
    root, base = ces
    failed = derive_vintage(Path(root), base, _repeat(), observed_at=_et(9, 25, 11, 2))
    late = derive_vintage(Path(root), base, _revise("212.0"), observed_at=_et(10, 4, 9))
    series = _fixture(root, CES_SERIES)
    catalog = derive_vintage(Path(root), series, lambda text: text, observed_at=_et(10, 4, 16))
    run = parse(root, "ces", "pending")
    assert [(o.file_vintage_id, o.outcome) for o in run.outcomes] == [
        (failed["file_vintage_id"], "failed"),
        (late["file_vintage_id"], "held"),
        (catalog["file_vintage_id"], "parsed"),
    ]
    events = stored_events(root, "ces")
    bound = events[_vintage(root, late["file_vintage_id"])["release_event_id"]]
    assert (bound.release_kind, bound.knowledge_time, bound.knowledge_time_flags) == (
        "routine",
        _et(10, 4, 9),
        ("late_artifact",),
    )
    other = events[_vintage(root, catalog["file_vintage_id"])["release_event_id"]]
    assert (other.release_kind, other.knowledge_time) == ("out_of_cycle", _et(10, 4, 16))
    assert parse(root, "ces", late["file_vintage_id"]).outcomes[0].release_event_id == (
        bound.release_event_id
    )  # the persisted binding stands


def test_a_selected_vintage_behind_an_earlier_pending_one_is_held_and_nothing_is_committed(
    ces,
) -> None:
    root, base = ces
    first = derive_vintage(Path(root), base, _revise("212.0"), observed_at=_et(10, 2, 11, 2))
    second = derive_vintage(Path(root), base, _revise("213.5"), observed_at=_et(11, 6, 11, 2))
    version = log_version(root)
    run = parse(root, "ces", second["file_vintage_id"])
    assert [(o.file_vintage_id, o.outcome) for o in run.outcomes] == [
        (second["file_vintage_id"], "held")
    ]
    assert log_version(root) == version
    earlier = _vintage(root, first["file_vintage_id"])
    assert (earlier["parse_state"], earlier["release_event_id"] is not None) == ("pending", True)


def test_a_parsed_vintage_selected_again_is_left_as_it_is(ces) -> None:
    root, base = ces
    unchanged = derive_vintage(Path(root), base, lambda text: text, observed_at=_et(10, 2, 11, 2))
    parse(root, "ces", "pending")  # no row changes, so no transaction is recorded
    derive_vintage(Path(root), base, _revise("212.0"), observed_at=_et(11, 6, 11, 2))
    parse(root, "ces", "pending")
    run = parse(root, "ces", unchanged["file_vintage_id"])  # re-diffing it would raise (I3)
    assert [o.outcome for o in run.outcomes] == ["parsed"]
    assert _vintage(root, unchanged["file_vintage_id"])["parse_state"] == "parsed"


def test_an_unseeded_program_is_not_parsed_and_nothing_is_written(tmp_path) -> None:
    root, rows = str(tmp_path), archived_store(tmp_path)
    log_run(root, rows)  # captured, but no seed event
    run = parse(root, "ces", "pending")
    assert (run.stop, run.exit_code) == ("unseeded", 2)
    assert {o.outcome for o in run.outcomes} == {"unseeded"}
    assert run.lines() == ["ces: not seeded: its vintages stay pending"]
    assert set(read_table(location(root, FILE_VINTAGE))["parse_state"]) == {"pending"}
    assert not (tmp_path / "ledger" / "release_event").exists()
    assert not (tmp_path / "store").exists()


def test_a_halted_program_is_not_parsed_and_nothing_is_written(store) -> None:
    root, rows = store
    base = by_key(rows, CES_DATA)
    seed = next(e for e in stored_events(root, "ces").values() if e.release_kind == "seed")
    finding = make_finding(
        "n6_prev_value_chain",
        base,
        seed,
        subject="prev_value chain",
        detail="a break",
        stage="post-commit",
    )
    record(root, [finding])
    tables = (FILE_VINTAGE, RELEASE_EVENT)
    versions = [DeltaTable(location(root, table)).version() for table in tables]
    run = parse(root, "ces", "pending")
    assert (run.stop, run.exit_code) == ("halted", 2)
    assert {o.outcome for o in run.outcomes} == {"halted"}
    assert all(finding.finding_id in o.detail for o in run.outcomes)
    assert [DeltaTable(location(root, table)).version() for table in tables] == versions
    assert not (Path(root) / "store").exists()


def test_a_break_mid_run_halts_the_programs_remaining_vintages(ces, monkeypatch) -> None:
    root, base = ces
    broken = derive_vintage(Path(root), base, _revise("212.0"), observed_at=_et(10, 2, 11, 2))
    prebmk = _page(root, PREBMK, PREBMK_URL, broken["sequence"] + 1, _et(10, 2, 11, 3))
    series = _fixture(root, CES_SERIES)
    catalog = derive_vintage(Path(root), series, lambda text: text, observed_at=_et(10, 2, 11, 4))
    later = derive_vintage(Path(root), base, _revise("213.5"), observed_at=_et(11, 6, 11, 2))
    real = driver.diff_vintage

    def tampered(root: str, vintage: dict, event: ReleaseEvent):  # the break N6 finds
        diff = real(root, vintage, event)
        if vintage["file_vintage_id"] != broken["file_vintage_id"]:
            return diff
        return replace(diff, rows=diff.rows.with_columns(prev_value=pl.lit(1.0)))

    monkeypatch.setattr(driver, "diff_vintage", tampered)
    run = parse(root, "ces", "pending")
    assert [o.outcome for o in run.outcomes] == ["failed", "halted", "halted", "halted"]
    assert (run.stop, run.exit_code) == (None, 1)
    assert run.outcomes[0].detail == "n6_prev_value_chain"
    for row in (prebmk, catalog, later):  # every form stops, the announcement's included
        stored = _vintage(root, row["file_vintage_id"])
        assert (stored["parse_state"], stored["release_event_id"] is not None) == ("pending", True)
    blocks = read_findings(root, "ces").filter(pl.col("severity") == "block")
    assert blocks["rule_id"].to_list() == ["n6_prev_value_chain"]


@pytest.mark.parametrize(
    "error", [StaleDiff("the log moved"), ChainOrderError("a later row"), OSError("disk full")]
)
def test_a_caught_exception_marks_the_vintage_failed_with_its_event(
    store, monkeypatch, error
) -> None:
    root, rows = store

    def raising(*args: Any, **kwargs: Any) -> None:
        raise error

    monkeypatch.setattr(driver, "diff_vintage", raising)
    run = parse(root, "ces", "pending")
    assert [o.outcome for o in run.outcomes] == ["parsed", "parsed", "failed"]  # the catalogs go on
    seed = next(e for e in stored_events(root, "ces").values() if e.release_kind == "seed")
    stored = _vintage(root, by_key(rows, CES_DATA)["file_vintage_id"])
    assert (stored["parse_state"], stored["release_event_id"]) == ("failed", seed.release_event_id)
    assert stored["parse_error"] == f"{type(error).__name__}: {error}"
    assert run.exit_code == 1


def test_program_halted_from_a_commit_halts_the_vintage_rather_than_failing_it(
    store, monkeypatch
) -> None:
    root, rows = store

    def halting(*args: Any, **kwargs: Any) -> None:
        raise ProgramHalted("ces is halted")

    monkeypatch.setattr(driver, "commit", halting)
    run = parse(root, "ces", "pending")
    assert [o.outcome for o in run.outcomes] == ["parsed", "parsed", "halted"]
    assert _vintage(root, by_key(rows, CES_DATA)["file_vintage_id"])["parse_state"] == "pending"


def test_parse_refuses_an_id_that_names_no_observed_vintage_and_a_non_registry_program(
    store,
) -> None:
    root, _ = store
    with pytest.raises(ValueError, match="names no observed ces vintage"):
        parse(root, "ces", "f" * 64)
    with pytest.raises(ValueError, match="not a registry program"):
        parse(root, "_calendar", "pending")


def test_parse_pendings_exception_on_one_program_is_reported_and_the_rest_still_run(
    store, monkeypatch
) -> None:
    root, _ = store
    real_parse = driver.parse

    def raising(root: str, program: str, selection: str) -> ProgramRun:
        if program == "ces":
            raise BindError("boom")
        return real_parse(root, program, selection)

    monkeypatch.setattr(driver, "parse", raising)
    lines, code = driver.parse_pending(root, list(REGISTRY))
    assert lines[0] == "ces: cannot parse: BindError: boom"
    assert lines[1:] == [
        "jolts: parsed 5, skipped 0, failed 0, held 0, halted 0",
        "bed: parsed 5, skipped 0, failed 0, held 0, halted 0",
        "qcew: parsed 2, skipped 0, failed 0, held 0, halted 0",
    ]
    assert code == 1


@pytest.mark.parametrize(
    ("outcomes", "stop", "code", "failing"),
    [
        ((), None, 0, False),
        (("parsed", "skipped"), None, 0, False),
        (("parsed", "failed"), None, 1, True),
        (("held",), None, 1, True),
        (("failed", "failed"), None, 2, True),
        (("halted",), "halted", 2, True),
        (("unseeded",), "unseeded", 2, False),
    ],
)
def test_the_exit_code_follows_ab_12_7(outcomes, stop, code, failing) -> None:
    run = ProgramRun("ces", tuple(Outcome(o, "0" * 64, CES_DATA, None) for o in outcomes), stop)
    assert (run.exit_code, run.failing) == (code, failing)


def test_the_summary_counts_each_outcome_and_names_what_did_not_finish() -> None:
    outcomes = (
        Outcome("parsed", "1" * 64, CES_SERIES, None),
        Outcome("failed", "2" * 64, CES_DATA, None, "key_uniqueness"),
        Outcome("held", "3" * 64, CES_DATA, None),
    )
    assert ProgramRun("ces", outcomes).lines() == [
        "ces: parsed 1, skipped 0, failed 1, held 1, halted 0",
        f"  failed {CES_DATA} {'2' * 64}: key_uniqueness",
        f"  held {CES_DATA} {'3' * 64}",
    ]


def test_a_second_seed_keeps_the_stored_seed_event(tmp_path) -> None:
    root, rows = str(tmp_path), archived_store(tmp_path)
    with pytest.raises(BindError, match="ces has no capture"):
        seed(root, "ces")
    log_run(root, rows)
    event = replace(
        seed_of(root, "ces").event, t_max_period_code="M08", t_max_ref_date=date(2026, 8, 12)
    )
    put_event(root, event)  # a first seed's, stopped after its data file committed
    fvid = by_key(rows, CES_DATA)["file_vintage_id"]
    mark_vintage(root, fvid, state="parsed", release_event_id=event.release_event_id)
    run = seed(root, "ces")
    assert [(o.artifact_key, o.outcome) for o in run.outcomes] == [
        (CES_SERIES, "parsed"),
        ("ces/ce.industry", "parsed"),
    ]
    assert stored_events(root, "ces") == {event.release_event_id: event}
