"""The release calendar (stage S1.3b C5, C6), on `tmp_path` roots.

`calendar build` and `calendar refresh` run for real against `capture_doubles.FakeBLS`, which
serves each calendar source from its trimmed live fixture.
"""

import hashlib
import json
import logging
import tempfile
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import polars as pl
import pytest
from bls_stats.capture.artifacts import Artifact, calendar_artifacts
from bls_stats.capture.calendar import (
    CALENDAR_COLUMNS,
    calendar_uri,
    day_series,
    release_instant,
    resolve,
    resolved_calendar,
    run_calendar,
    write_calendar,
)
from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import Ledger, file_vintage_row
from bls_stats.capture.sweep import run_sweep
from bls_stats.core.config import Settings
from capture_doubles import CALENDAR_PAGES, DAY_1, WWW, FakeBLS, FakeClock, Served, serve_calendar
from deltalake import DeltaTable

T = datetime(2026, 9, 24, 15, 0, tzinfo=UTC)
SCHEDULE = "_calendar/schedule/news_release/empsit.htm"
ICS = "_calendar/schedule/news_release/bls.ics"
ARCHIVE = "_calendar/bls/news-release/empsit.htm"
QCEW_PAGE = "_calendar/cew/release-calendar.htm"


def _row(
    source: str,
    artifact: str,
    sequence: int,
    release: date,
    *,
    program: str = "ces",
    series: str = "empsit",
    ref: date | None = None,
    at: datetime | None = None,
    full: date | None = None,
) -> dict:
    """A table row with its vintage's `sequence`, as `resolve` takes it."""
    return {
        "program": program,
        "series": series,
        "ref_date": ref,
        "release_date": release,
        "scheduled_at": at,
        "zone": "America/New_York",
        "full_data_available_date": full,
        "source": source,
        "artifact_key": artifact,
        "file_vintage_id": f"{artifact}#{sequence}",
        "first_observed_at": T + timedelta(days=sequence),
        "sequence": sequence,
    }


def _stored(row: dict) -> dict:
    return {key: value for key, value in row.items() if key != "sequence"}


def test_the_table_reads_back_with_its_declared_schema(tmp_path) -> None:
    root = str(tmp_path / "store")
    assert write_calendar(root, [_stored(_row("bls_ics", ICS, 1, date(2026, 10, 2), at=T))])
    fields = json.loads(DeltaTable(calendar_uri(root)).schema().to_json())["fields"]
    assert [(f["name"], f["type"], f["nullable"]) for f in fields] == list(CALENDAR_COLUMNS)
    assert DeltaTable(calendar_uri(root)).metadata().partition_columns == []


def test_an_equal_write_makes_no_new_table_version(tmp_path) -> None:
    root = str(tmp_path / "store")
    assert not write_calendar(root, [])  # nothing derived, no table: nothing written
    assert not (tmp_path / "store").exists()
    rows = [_stored(_row("schedule", SCHEDULE, 1, date(2026, 10, d), at=T)) for d in (2, 6)]
    assert write_calendar(root, rows)
    version = DeltaTable(calendar_uri(root)).version()
    assert not write_calendar(root, rows[::-1])  # the same rows, in another order
    assert DeltaTable(calendar_uri(root)).version() == version
    assert write_calendar(root, rows[:1])  # a release went: one overwrite
    assert DeltaTable(calendar_uri(root)).version() == version + 1


def test_bls_ics_scheduled_at_wins_and_ref_date_comes_from_the_pages() -> None:
    oct_2 = date(2026, 10, 2)
    ics_at, page_at = T, T + timedelta(minutes=1)
    (row,) = resolve(
        [
            _row("bls_ics", ICS, 1, oct_2, at=ics_at),
            _row("schedule", SCHEDULE, 2, oct_2, ref=date(2026, 9, 12), at=page_at),
            _row("archive", ARCHIVE, 3, oct_2, ref=date(2026, 9, 1)),
        ]
    ).iter_rows(named=True)
    assert (row["scheduled_at"], row["ref_date"]) == (ics_at, date(2026, 9, 12))
    assert row["sources"] == ["bls_ics", "schedule", "archive"]


def test_a_page_stands_in_where_bls_ics_gives_no_time() -> None:
    oct_2 = date(2026, 10, 2)
    (row,) = resolve(
        [
            _row("bls_ics", ICS, 1, oct_2),  # a date-only event
            _row("schedule", SCHEDULE, 2, oct_2, at=T),
            _row("archive", ARCHIVE, 3, oct_2, ref=date(2026, 9, 12)),
        ]
    ).iter_rows(named=True)
    assert (row["scheduled_at"], row["ref_date"]) == (T, date(2026, 9, 12))


def test_the_qcew_page_gives_the_full_data_date() -> None:
    feb_19 = date(2025, 2, 19)
    q3 = date(2024, 9, 12)
    rows = resolve(
        [
            _row(
                "qcew_full_data",
                QCEW_PAGE,
                1,
                feb_19,
                program="qcew",
                series="cewqtr",
                ref=q3,
                at=T,
                full=date(2025, 3, 5),
            ),
            _row(
                "archive",
                "_calendar/bls/news-release/cewqtr.htm",
                2,
                feb_19,
                program="qcew",
                series="cewqtr",
                ref=q3,
            ),
        ]
    )
    (row,) = rows.iter_rows(named=True)
    assert (row["scheduled_at"], row["full_data_available_date"]) == (T, date(2025, 3, 5))
    assert row["sources"] == ["archive", "qcew_full_data"]


def test_a_release_a_later_vintage_drops_from_inside_its_range_is_gone() -> None:
    days = [date(2026, 10, 2), date(2026, 11, 6), date(2026, 12, 4)]
    rows = [_row("schedule", SCHEDULE, 1, d, at=T) for d in days]
    rows += [_row("schedule", SCHEDULE, 2, d, at=T) for d in (days[0], days[2])]  # Nov. 6 cancelled
    assert resolve(rows)["release_date"].to_list() == [days[0], days[2]]


def test_a_release_outside_a_later_vintages_range_persists() -> None:
    old = [date(2025, 1, 10), date(2025, 2, 7)]
    new = [date(2026, 10, 2), date(2026, 11, 6)]
    rows = [_row("bls_ics", ICS, 1, d, at=T) for d in old + new]
    rows += [_row("bls_ics", ICS, 2, d, at=T) for d in new]  # the file has rolled into 2026
    assert resolve(rows)["release_date"].to_list() == old + new


def test_resolved_calendar_orders_vintages_by_sequence(tmp_path) -> None:
    """The later `sequence` decides, even with an earlier `first_observed_at` (a clock step)."""
    root = str(tmp_path / "store")
    assert resolved_calendar(root) is None  # no table
    days = [date(2026, 10, 2), date(2026, 11, 6), date(2026, 12, 4)]
    ledger, rows = Ledger(root), []
    for sequence, at, held in ((1, T + timedelta(days=2), days), (2, T, [days[0], days[2]])):
        vintage = file_vintage_row(
            program="_calendar",
            artifact_key=SCHEDULE,
            url="https://www.bls.gov/schedule/news_release/empsit.htm",
            wire_sha256=hashlib.sha256(str(sequence).encode()).hexdigest(),
            content_sha256=hashlib.sha256(str(sequence).encode()).hexdigest(),
            byte_size=1,
            content_encoding=None,
            http_last_modified=None,
            etag=None,
            sequence=sequence,
            first_observed_at=at,
        )
        ledger.append_file_vintage(vintage)
        for d in held:
            row = _stored(_row("schedule", SCHEDULE, sequence, d, at=T))
            rows.append(
                {**row, "file_vintage_id": vintage["file_vintage_id"], "first_observed_at": at}
            )
    write_calendar(root, rows)
    resolved = resolved_calendar(root)
    assert resolved["release_date"].to_list() == [days[0], days[2]]
    assert resolved.schema["sources"] == pl.List(pl.String())


JOLTS_SCHEDULE = f"{WWW}/schedule/news_release/jolts.htm"
RELAID_OUT = Served(b"<html><body><p>This page has moved.</p></body></html>", None, None)


def _world(tmp_path: Path) -> tuple[Path, FakeClock, FakeBLS]:
    clock = FakeClock(DAY_1)
    bls = FakeBLS(clock)
    serve_calendar(bls)
    return tmp_path / "store", clock, bls


def _settings(root: Path) -> Settings:
    return Settings(store_uri=str(root), contact_email="me@example.org")


def _calendar(root: Path, clock: FakeClock, bls: FakeBLS, mode: str, echo=None) -> int:
    return run_calendar(
        _settings(root),
        mode,
        clock=clock,
        sleep=clock.sleep,
        transport=bls.transport(),
        www_transport=bls.www_transport(),
        echo=echo or (lambda line: None),
    )


def _last_run(root: Path) -> pl.DataFrame:
    log = Ledger(str(root)).read_fetch_log().sort("fetched_at")
    return log.filter(pl.col("run_id") == log["run_id"].max())


@pytest.mark.parametrize(("mode", "count"), [("build", 8), ("refresh", 5)])
def test_each_mode_gets_its_sources_under_calendar(tmp_path, mode, count) -> None:
    root, clock, bls = _world(tmp_path)
    assert _calendar(root, clock, bls, mode) == 0
    run = _last_run(root)
    assert run["artifact_key"].to_list() == [a.key for a in calendar_artifacts(mode)]
    assert run.height == count and set(run["method"]) == {"GET"}  # www.bls.gov: GET-only
    assert set(run["outcome"]) == {"new_bytes"} and set(run["program"]) == {"_calendar"}
    assert run["run_id"][0].endswith(f"-calendar-{mode}")
    vintages = Ledger(str(root)).read_file_vintage().sort("sequence")
    assert vintages["sequence"].to_list() == list(range(1, count + 1))  # dense in _calendar


def test_the_calendar_takes_no_registry_programs_sequence(tmp_path) -> None:
    root, clock, bls = _world(tmp_path)
    series = Artifact("ces", "https://download.bls.gov/pub/time.series/ce/ce.series")
    bls.serve(series)
    run_sweep(
        _settings(root),
        clock=clock,
        sleep=clock.sleep,
        transport=bls.transport(),
        www_transport=bls.www_transport(),
        artifacts=[series],
        echo=lambda line: None,
    )
    _calendar(root, clock, bls, "build")
    vintages = Ledger(str(root)).read_file_vintage()
    assert vintages.filter(pl.col("program") == "ces").select(
        "artifact_key", "sequence"
    ).rows() == [("ces/ce.series", 1)]


def test_refresh_derives_a_calendar_that_resolves_bls_ics_and_the_pages(tmp_path) -> None:
    root, clock, bls = _world(tmp_path)
    assert _calendar(root, clock, bls, "refresh") == 0
    resolved = resolved_calendar(str(root))
    october = resolved.filter(
        (pl.col("series") == "empsit") & (pl.col("release_date") == date(2026, 10, 2))
    ).row(0, named=True)
    assert october["scheduled_at"] == datetime(2026, 10, 2, 12, 30, tzinfo=UTC)
    assert (october["ref_date"], october["sources"]) == (date(2026, 9, 12), ["bls_ics", "schedule"])


def test_a_second_run_with_nothing_new_writes_no_table_version(tmp_path) -> None:
    root, clock, bls = _world(tmp_path)
    _calendar(root, clock, bls, "refresh")
    version = DeltaTable(calendar_uri(str(root))).version()
    clock.next_day()
    assert _calendar(root, clock, bls, "refresh") == 0
    assert DeltaTable(calendar_uri(str(root))).version() == version
    outcome = dict(zip(*_last_run(root).select("artifact_key", "outcome"), strict=True))
    assert outcome["_calendar/schedule/news_release/bls.ics"] == "unchanged"  # it has validators
    pages = {o for key, o in outcome.items() if key.endswith(".htm")}
    assert pages == {"restamp_only"}  # the HTML pages carry none, so no GET reads `unchanged`


def test_a_latest_vintage_that_fails_to_parse_exits_1_and_falls_back(tmp_path, caplog) -> None:
    root, clock, bls = _world(tmp_path)
    _calendar(root, clock, bls, "refresh")
    clock.next_day()
    bls.files[JOLTS_SCHEDULE] = RELAID_OUT
    with caplog.at_level(logging.WARNING, logger="bls_stats.capture.calendar"):
        assert _calendar(root, clock, bls, "refresh") == 1
    assert "_calendar/schedule/news_release/jolts.htm: vintage " in caplog.text
    assert "does not parse" in caplog.text
    resolved = resolved_calendar(str(root))
    from_page = resolved.filter(
        (pl.col("program") == "jolts") & pl.col("sources").list.contains("schedule")
    )
    assert from_page.height == 13  # the page's previous vintage still stands


def test_a_superseded_vintage_that_fails_leaves_the_exit_alone(tmp_path, caplog) -> None:
    root, clock, bls = _world(tmp_path)
    bls.files[JOLTS_SCHEDULE] = RELAID_OUT
    assert _calendar(root, clock, bls, "refresh") == 1
    clock.next_day()
    serve_calendar(bls)  # the page is readable again
    with caplog.at_level(logging.WARNING, logger="bls_stats.capture.calendar"):
        assert _calendar(root, clock, bls, "refresh") == 0
    assert "does not parse" in caplog.text  # the old vintage still warns, and never fails a run


def test_a_failed_check_exits_1_and_every_check_failing_exits_2(tmp_path) -> None:
    root, clock, bls = _world(tmp_path)
    bls.fault("GET", JOLTS_SCHEDULE, 403)
    assert _calendar(root, clock, bls, "refresh") == 1
    other = tmp_path / "other"
    for url in CALENDAR_PAGES:
        bls.fault("GET", url, 403)
    assert _calendar(other, clock, bls, "refresh") == 2
    assert not (other / "ledger" / "release_calendar").exists()  # nothing derived, no table


@pytest.mark.parametrize("table", ["state", "ces/observations"])
def test_a_root_holding_as_built_tables_is_refused(tmp_path, caplog, table) -> None:
    root, clock, bls = _world(tmp_path)
    (root / table).mkdir(parents=True)
    assert _calendar(root, clock, bls, "build") == 2
    assert bls.seen == [] and "BLS F3" in caplog.text


def test_a_uri_root_is_refused(tmp_path, caplog, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)  # without the refusal, blobs would land under `s3:/...` here
    _, clock, bls = _world(tmp_path)
    assert _calendar("s3://bucket/store", clock, bls, "refresh") == 2
    assert bls.seen == [] and "stage S6.2" in caplog.text


def test_a_temporary_directory_on_another_filesystem_is_refused(tmp_path, monkeypatch) -> None:
    from bls_stats.capture import check

    root, clock, bls = _world(tmp_path)
    temp = Path(tempfile.gettempdir())
    monkeypatch.setattr(check, "_device", lambda path: 1 if Path(path) == temp else 2)
    assert _calendar(root, clock, bls, "refresh") == 2
    assert bls.seen == []


def test_a_calendar_table_that_does_not_read_stops_the_run(tmp_path, caplog) -> None:
    root, clock, bls = _world(tmp_path)
    delta_log = root / "ledger" / "release_calendar" / "_delta_log"
    delta_log.mkdir(parents=True)
    (delta_log / "00000000000000000000.json").write_text("not a delta log\n")
    assert _calendar(root, clock, bls, "refresh") == 2
    assert bls.seen == [] and "does not read" in caplog.text


def test_the_run_reports_its_capture_and_each_programs_releases(tmp_path, caplog) -> None:
    root, clock, bls = _world(tmp_path)
    lines: list[str] = []
    with caplog.at_level(logging.INFO, logger="bls_stats.capture.calendar"):
        assert _calendar(root, clock, bls, "refresh", echo=lines.append) == 0
    fetched = sum(_last_run(root)["byte_size"])
    assert lines == [
        f"capture: new_bytes 5 | {fetched:,} bytes fetched | new vintages 5",
        "ces: 15 releases, 15 with scheduled_at",
        "jolts: 14 releases, 14 with scheduled_at",
        "bed: 5 releases, 5 with scheduled_at",
        "qcew: 59 releases, 59 with scheduled_at",
    ]
    info = [r.getMessage() for r in caplog.records if r.levelno == logging.INFO]
    assert [m.split(":")[0] for m in info if m.startswith("_calendar/")] == [
        a.key for a in calendar_artifacts("refresh")
    ]


def test_each_calendar_vintage_is_marked_parsed_or_failed_writing_only_changes(tmp_path) -> None:
    """Merge stage S2.2b C7: `parse_state` from `derive_calendar`, with no release event."""
    root, clock, bls = _world(tmp_path)
    _calendar(root, clock, bls, "refresh")
    clock.next_day()
    bls.files[JOLTS_SCHEDULE] = RELAID_OUT
    assert _calendar(root, clock, bls, "refresh") == 1
    vintages = Ledger(str(root)).read_file_vintage().sort("sequence")
    relaid = vintages.row(-1, named=True)
    assert relaid["artifact_key"] == "_calendar/schedule/news_release/jolts.htm"
    assert relaid["parse_state"] == "failed"
    assert relaid["parse_error"].startswith("CalendarParseError: ")
    others = vintages.head(-1)
    assert set(others["parse_state"]) == {"parsed"}
    assert others["parse_error"].null_count() == others.height
    assert vintages["release_event_id"].null_count() == vintages.height
    version = DeltaTable(location(str(root), FILE_VINTAGE)).version()
    clock.next_day()
    assert _calendar(root, clock, bls, "refresh") == 1  # nothing new, so no state changes
    assert DeltaTable(location(str(root), FILE_VINTAGE)).version() == version


def test_a_releases_instant_takes_only_its_programs_data_series() -> None:
    """Merge stage S2.2b C8: a `jltst` row on a `jolts` day does not move the gate's instant."""
    day = date(2026, 9, 29)
    early, late = datetime(2026, 9, 29, 12, tzinfo=UTC), datetime(2026, 9, 29, 14, tzinfo=UTC)
    resolved = resolve(
        [
            _row("bls_ics", ICS, 1, day, program="jolts", series="jltst", at=early),
            _row("bls_ics", ICS, 1, day, program="jolts", series="jolts", at=late),
        ]
    )
    assert release_instant(resolved, "jolts", day) == late
    assert day_series(resolved, "jolts", day) == ("jltst", "jolts")
    assert (release_instant(None, "jolts", day), day_series(None, "jolts", day)) == (None, ())
