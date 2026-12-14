"""The release trigger (stage S1.3b C8, C9) and its ledger, on `tmp_path` roots.

`ingest` runs for real against `capture_doubles.FakeBLS`, over a calendar that `calendar
refresh` builds from a `bls.ics` of the test's events.
"""

import gzip
import hashlib
import json
import logging
import tempfile
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import httpx
import polars as pl
import pytest
from bls_stats.capture.artifacts import Artifact, labstat_reference_artifacts
from bls_stats.capture.ingest import (
    INGEST_COLUMNS,
    append_ingest_rows,
    ingest_ledger_uri,
    ingest_row,
    read_ingest_ledger,
    release_statuses,
    run_ingest,
)
from bls_stats.capture.ledger import Ledger
from bls_stats.capture.sweep import run_sweep
from bls_stats.registry import REGISTRY
from capture_doubles import FakeBLS, FakeClock, refresh_calendar, serve_feed, settings_for
from deltalake import DeltaTable

T = datetime(2026, 10, 2, 15, 0, tzinfo=UTC)


def _event(status: str, at: datetime, reason: str | None = None, **fields) -> dict:
    return ingest_row(
        program=fields.get("program", "ces"),
        release_date=fields.get("release_date", date(2026, 10, 2)),
        ref_date=fields.get("ref_date", date(2026, 9, 12)),
        status=status,
        reason=reason,
        scheduled_at=fields.get("scheduled_at"),
        run_id=at.strftime("%Y%m%dT%H%M%S.%fZ-ingest"),
        recorded_at=at,
    )


def test_the_ingest_ledger_reads_back_with_its_declared_schema(tmp_path) -> None:
    root = str(tmp_path / "store")
    assert read_ingest_ledger(root) is None
    append_ingest_rows(root, [_event("deferred", T, "no calendar time")])
    fields = json.loads(DeltaTable(ingest_ledger_uri(root)).schema().to_json())["fields"]
    assert [(f["name"], f["type"], f["nullable"]) for f in fields] == list(INGEST_COLUMNS)
    assert DeltaTable(ingest_ledger_uri(root)).metadata().partition_columns == []
    back = read_ingest_ledger(root)
    assert back.schema["release_date"] == pl.Date and back.schema["scheduled_at"] == pl.Datetime(
        "us", "UTC"
    )


def test_a_releases_status_is_its_latest_row(tmp_path) -> None:
    root = str(tmp_path / "store")
    day = timedelta(days=1)
    june = {"release_date": date(2026, 7, 2), "ref_date": date(2026, 6, 12)}
    append_ingest_rows(root, [_event("deferred", T, "no Last-Modified")])
    append_ingest_rows(root, [_event("deferred", T + day, "no Last-Modified")])
    append_ingest_rows(
        root,
        [_event("captured", T + 2 * day), _event("missed", T, "back-dated by 2026-10-02", **june)],
    )
    statuses = release_statuses(read_ingest_ledger(root))
    assert statuses[("ces", date(2026, 10, 2))].status == "captured"
    assert statuses[("ces", date(2026, 7, 2))].status == "missed"
    assert release_statuses(None) == {}


def test_a_row_needs_a_known_status_and_a_reason_unless_captured() -> None:
    with pytest.raises(ValueError, match="status"):
        _event("ingested", T)
    with pytest.raises(ValueError, match="reason"):
        _event("deferred", T)
    with pytest.raises(ValueError, match="reason"):
        _event("captured", T, "fresh")


OCT_2 = date(2026, 10, 2)
SEP_4 = date(2026, 9, 4)
RELEASE_DAY = datetime(2026, 10, 2, 15, 0, tzinfo=UTC)  # 11:00 EDT, after the 08:30 release
ES = ("Employment Situation", datetime(2026, 10, 2, 8, 30))  # a bls.ics event, US Eastern
ES_AT = datetime(2026, 10, 2, 12, 30, tzinfo=UTC)
TS = "https://download.bls.gov/pub/time.series"
CES_DATA = Artifact("ces", f"{TS}/ce/ce.data.0.AllCESSeries")
JOLTS_DATA = Artifact("jolts", f"{TS}/jt/jt.data.1.AllItems")
QCEW = "https://data.bls.gov/cew/data/files"
QCEW_DUE = [
    Artifact("qcew", f"{QCEW}/{y}/csv/{y}_{name}.zip")
    for y in (2025, 2026)
    for name in ("qtrly_singlefile", "q1_by_size")
]
REVISIONS = Artifact("qcew", "https://www.bls.gov/cew/revisions/qcew-revisions.csv")


def _world(tmp_path: Path, *events: tuple[str, datetime]) -> tuple[Path, FakeClock, FakeBLS]:
    """A root whose calendar holds `events` (the Employment Situation of Oct. 2, 08:30 ET, by
    default), and a BLS serving CES's files, fresh since 08:30."""
    clock = FakeClock(RELEASE_DAY)
    bls = FakeBLS(clock)
    root = tmp_path / "store"
    assert refresh_calendar(root, clock, bls, *(events or (ES,))) == 0
    bls.serve(CES_DATA, *labstat_reference_artifacts("ces"))
    bls.files[CES_DATA.url].last_modified = "Fri, 02 Oct 2026 12:30:00 GMT"  # 08:30 EDT
    serve_feed(bls, "ces", (OCT_2, "September"))
    bls.seen.clear()
    return root, clock, bls


def _ingest(root: Path, clock: FakeClock, bls: FakeBLS, programs=("ces",), echo=None) -> int:
    return run_ingest(
        settings_for(root),
        list(programs),
        clock=clock,
        sleep=clock.sleep,
        transport=bls.transport(),
        www_transport=bls.www_transport(),
        echo=echo or (lambda line: None),
    )


def _status(root: Path, program: str = "ces", day: date = OCT_2) -> tuple[str, str | None]:
    rows = read_ingest_ledger(str(root)).filter(
        (pl.col("program") == program) & (pl.col("release_date") == day)
    )
    last = rows.sort("recorded_at").row(-1, named=True)
    return last["status"], last["reason"]


def _ingest_rows(root: Path) -> pl.DataFrame:
    log = Ledger(str(root)).read_fetch_log()
    return log.filter(pl.col("run_id").str.ends_with("-ingest"))


def test_a_fresh_release_is_captured_through_the_archive(tmp_path) -> None:
    """The Exit's fixture: a due CES release's files archived, and no observation row."""
    root, clock, bls = _world(tmp_path)
    assert _ingest(root, clock, bls) == 0
    assert _status(root) == ("captured", None)
    rows = _ingest_rows(root)
    assert rows.filter(pl.col("artifact_key") == CES_DATA.key)["method"].to_list() == ["GET"]
    assert set(rows["artifact_key"]) == {CES_DATA.key} | {
        a.key for a in labstat_reference_artifacts("ces")
    }
    run_ids = set(rows["run_id"])
    vintages = Ledger(str(root)).read_file_vintage().filter(pl.col("program") == "ces")
    assert vintages.height == 8 and set(vintages["parse_state"]) == {"pending"}
    assert set(vintages["artifact_class"]) == {"observed"}
    for key in vintages["blob_key"]:
        blob = root / key
        assert hashlib.sha256(blob.read_bytes()).hexdigest() == blob.name
    created = rows.filter(pl.col("outcome") == "new_bytes")
    assert set(created["file_vintage_id"]) == set(vintages["file_vintage_id"])
    assert len(run_ids) == 1 and next(iter(run_ids)).endswith("-ingest")
    assert sorted(p.name for p in root.iterdir()) == ["ledger", "raw"]  # no state/, no observations
    assert sorted(p.name for p in (root / "ledger").iterdir()) == [
        "fetch_log",
        "file_vintage",
        "ingest_ledger",
        "release_calendar",
    ]


def test_the_trigger_requests_write_no_fetch_log_row(tmp_path) -> None:
    root, clock, bls = _world(tmp_path)
    _ingest(root, clock, bls)
    feed = REGISTRY["ces"].feed_url
    assert [s.method for s in bls.seen if s.url == feed] == ["GET"]
    assert [s.method for s in bls.seen if s.url == CES_DATA.url] == ["HEAD", "GET"]  # gate, GET
    rows = _ingest_rows(root)
    assert feed not in set(rows["url"])
    assert rows.filter(pl.col("artifact_key") == CES_DATA.key)["method"].to_list() == ["GET"]


@pytest.mark.parametrize(
    ("last_modified", "reason"),
    [
        (
            "Fri, 02 Oct 2026 12:29:00 GMT",
            "not fresh: Last-Modified 2026-10-02T12:29:00+00:00 "
            "before 2026-10-02T12:30:00+00:00",
        ),
        (None, "no Last-Modified"),
    ],
)
def test_a_file_older_than_the_release_or_undated_defers_it(
    tmp_path, last_modified, reason
) -> None:
    root, clock, bls = _world(tmp_path)
    bls.files[CES_DATA.url].last_modified = last_modified
    bls.files[CES_DATA.url].etag = None
    assert _ingest(root, clock, bls) == 0  # a deferral is no failure
    assert _status(root) == ("deferred", reason)
    assert [s.method for s in bls.seen if s.url == CES_DATA.url] == ["HEAD"]
    assert _ingest_rows(root).is_empty()
    row = read_ingest_ledger(str(root)).row(0, named=True)
    assert row["scheduled_at"] == ES_AT  # the instant the run used


def test_a_release_the_calendar_does_not_time_is_deferred_with_a_warning(tmp_path, caplog) -> None:
    root, clock, bls = _world(tmp_path, ("Employment Situation", datetime(2026, 11, 6, 8, 30)))
    with caplog.at_level(logging.WARNING, logger="bls_stats.capture.ingest"):
        assert _ingest(root, clock, bls) == 0
    assert _status(root) == ("deferred", "no calendar time")
    assert "no time" in caplog.text
    assert [s.url for s in bls.seen] == [REGISTRY["ces"].feed_url]  # no gate, no capture


@pytest.mark.parametrize(
    ("program", "event", "series"),
    [
        ("jolts", ("State Job Openings and Labor Turnover", datetime(2026, 7, 22, 10)), "jltst"),
        (
            "ces",
            (
                "Current Employment Statistics Preliminary Benchmark (National)",
                datetime(2026, 8, 28, 10),
            ),
            "prebmk",
        ),
    ],
)
def test_an_entry_that_publishes_no_data_file_is_skipped_with_no_request(
    tmp_path, program, event, series
) -> None:
    """Merge stage S2.2b C8: a `jltst` or `prebmk` entry is `skipped`; nothing gates on it."""
    day = event[1].date()
    root, clock, bls = _world(tmp_path, event)
    serve_feed(bls, program, (day, "June"))
    lines: list[str] = []
    assert _ingest(root, clock, bls, programs=(program,), echo=lines.append) == 0
    assert _status(root, program, day) == ("skipped", f"publishes no data file: {series}")
    feed = REGISTRY[program].feed_url
    assert [s.url for s in bls.seen if s.url != feed] == []  # no HEAD, no GET
    assert lines[0] == f"{program}: skipped 1 | 0 bytes fetched | new vintages 0"
    rows = read_ingest_ledger(str(root)).height
    assert _ingest(root, clock, bls, programs=(program,)) == 0
    assert read_ingest_ledger(str(root)).height == rows  # final: the anti-join passes it


@pytest.mark.parametrize(
    "events", [(("County Employment and Wages", datetime(2026, 12, 2, 10, 0)),), ()]
)
def test_qcew_is_captured_with_no_gate(tmp_path, events) -> None:
    """QCEW's due set is its year's and the year before's ZIPs; with no calendar row, it is
    always GET, since there is no instant to compare a last GET with."""
    root, clock, bls = _world(tmp_path, *events)  # none: the calendar times no QCEW release
    clock.now = datetime(2026, 12, 2, 16, 0, tzinfo=UTC)
    bls.serve(*QCEW_DUE, REVISIONS)
    serve_feed(bls, "qcew", (date(2026, 12, 2), "Second Quarter 2026"))
    assert _ingest(root, clock, bls, programs=("qcew",)) == 0
    assert _status(root, "qcew", date(2026, 12, 2)) == ("captured", None)
    assert not any(s.method == "HEAD" for s in bls.seen if s.url.startswith(QCEW))  # no gate
    rows = _ingest_rows(root)
    assert sorted(rows.filter(pl.col("method") == "GET")["artifact_key"]) == sorted(
        [a.key for a in QCEW_DUE] + [REVISIONS.key]
    )


def test_a_deferred_release_is_retried_and_a_final_one_sends_no_request(tmp_path) -> None:
    root, clock, bls = _world(tmp_path)
    bls.files[CES_DATA.url].last_modified = "Thu, 01 Oct 2026 12:30:00 GMT"  # yesterday's file
    _ingest(root, clock, bls)
    assert _status(root)[0] == "deferred"
    clock.next_day()
    bls.files[CES_DATA.url].last_modified = "Fri, 02 Oct 2026 12:31:00 GMT"
    assert _ingest(root, clock, bls) == 0
    assert _status(root) == ("captured", None)
    clock.next_day()
    bls.seen.clear()
    assert _ingest(root, clock, bls) == 0  # captured is final
    assert [s.url for s in bls.seen] == [REGISTRY["ces"].feed_url]


def test_a_back_dated_release_is_missed_with_no_request(tmp_path) -> None:
    root, clock, bls = _world(tmp_path)
    serve_feed(bls, "ces", (OCT_2, "September"), (SEP_4, "August"))  # the feed lists both
    assert _ingest(root, clock, bls) == 0
    assert _status(root, day=SEP_4) == ("missed", "back-dated by 2026-10-02")  # in the batch
    assert _status(root) == ("captured", None)
    clock.next_day()
    older = date(2026, 8, 7)
    serve_feed(bls, "ces", (older, "July"))  # an entry the ledger has not seen
    bls.seen.clear()
    assert _ingest(root, clock, bls) == 0
    assert _status(root, day=older) == ("missed", "back-dated by 2026-10-02")  # by the ledger
    assert [s.url for s in bls.seen] == [REGISTRY["ces"].feed_url]


def test_an_entry_that_publishes_no_data_file_back_dates_nothing(tmp_path) -> None:
    """Plan 29's M1: a newer `prebmk` entry, in the poll or already `skipped`, leaves an older
    data release to its gate, since the data file still holds that release."""
    aug_7, aug_28 = date(2026, 8, 7), date(2026, 8, 28)
    es = ("Employment Situation", datetime(2026, 8, 7, 8, 30))
    prebmk = (
        "Current Employment Statistics Preliminary Benchmark (National)",
        datetime(2026, 8, 28, 10),
    )
    root, clock, bls = _world(tmp_path, es, prebmk)
    clock.now = datetime(2026, 8, 28, 15, 0, tzinfo=UTC)
    serve_feed(bls, "ces", (aug_28, "March"), (aug_7, "July"))
    bls.files[CES_DATA.url].last_modified = "Thu, 06 Aug 2026 12:30:00 GMT"  # not swapped yet
    assert _ingest(root, clock, bls) == 0
    assert _status(root, day=aug_28) == ("skipped", "publishes no data file: prebmk")
    assert _status(root, day=aug_7) == (  # in the poll
        "deferred",
        "not fresh: Last-Modified 2026-08-06T12:30:00+00:00 before 2026-08-07T12:30:00+00:00",
    )
    clock.next_day()
    bls.files[CES_DATA.url].last_modified = "Fri, 28 Aug 2026 16:00:00 GMT"
    assert _ingest(root, clock, bls) == 0
    assert _status(root, day=aug_7) == ("captured", None)  # the skipped entry, from the ledger


def test_a_capture_turns_its_programs_older_deferred_releases_missed(tmp_path) -> None:
    root, clock, bls = _world(tmp_path, ("Employment Situation", datetime(2026, 9, 4, 8, 30)), ES)
    clock.now = datetime(2026, 9, 4, 15, 0, tzinfo=UTC)
    serve_feed(bls, "ces", (SEP_4, "August"))
    bls.files[CES_DATA.url].last_modified = "Thu, 03 Sep 2026 12:30:00 GMT"
    _ingest(root, clock, bls)
    assert _status(root, day=SEP_4)[0] == "deferred"
    clock.now = RELEASE_DAY
    serve_feed(bls, "ces", (OCT_2, "September"))  # August's entry has left the feed
    bls.files[CES_DATA.url].last_modified = "Fri, 02 Oct 2026 12:30:00 GMT"
    assert _ingest(root, clock, bls) == 0
    assert _status(root, day=SEP_4) == ("missed", "superseded by 2026-10-02")


def test_a_failed_capture_records_nothing_and_exits_by_how_many_failed(tmp_path) -> None:
    root, clock, bls = _world(tmp_path)
    bls.fault("GET", CES_DATA.url, 503, 503, 503, 503)
    assert _ingest(root, clock, bls) == 2  # its one release failed
    assert read_ingest_ledger(str(root)) is None  # retried next run
    clock.next_day()
    bls.fault("GET", CES_DATA.url, 503, 503, 503, 503)
    bls.serve(JOLTS_DATA, *labstat_reference_artifacts("jolts"))
    bls.files[JOLTS_DATA.url].last_modified = "Tue, 29 Sep 2026 14:00:00 GMT"
    serve_feed(bls, "jolts", (date(2026, 9, 29), "August"))
    refresh_calendar(
        root,
        clock,
        bls,
        ES,
        ("Job Openings and Labor Turnover Survey", datetime(2026, 9, 29, 10, 0)),
    )
    assert _ingest(root, clock, bls, programs=("ces", "jolts")) == 1  # one of two failed
    assert _status(root, "jolts", date(2026, 9, 29)) == ("captured", None)


def test_a_failed_gate_head_fails_its_release_and_records_nothing(tmp_path) -> None:
    """Planned departure 8 (owner, 2026-09-23): no row, no capture, and the next run retries."""
    root, clock, bls = _world(tmp_path)
    bls.fault("HEAD", CES_DATA.url, 503, 503, 503, 503)
    assert _ingest(root, clock, bls) == 2  # its one release failed
    assert read_ingest_ledger(str(root)) is None
    assert CES_DATA.url not in {seen.url for seen in bls.requests("GET")}
    assert _ingest_rows(root).is_empty()  # the gate's HEAD is a trigger request
    clock.next_day()
    assert _ingest(root, clock, bls) == 0
    assert _status(root) == ("captured", None)


def test_every_feed_failing_exits_2(tmp_path) -> None:
    root, clock, bls = _world(tmp_path)
    for program in REGISTRY:
        bls.fault("GET", REGISTRY[program].feed_url, 403)
    assert _ingest(root, clock, bls, programs=list(REGISTRY)) == 2
    assert read_ingest_ledger(str(root)) is None


def test_a_file_got_since_the_release_is_not_got_again(tmp_path) -> None:
    """The sweep's GET after the release's instant stands for ingest's (S1.3b C9, C10)."""
    root, clock, bls = _world(tmp_path)
    run_sweep(
        settings_for(root),
        clock=clock,
        sleep=clock.sleep,
        transport=bls.transport(),
        www_transport=bls.www_transport(),
        artifacts=[CES_DATA],
        echo=lambda line: None,
    )
    bls.seen.clear()
    assert _ingest(root, clock, bls) == 0
    assert _status(root) == ("captured", None)
    assert [s.method for s in bls.seen if s.url == CES_DATA.url] == ["HEAD"]  # the gate's only


def test_a_file_swapped_after_its_last_get_is_got_again(tmp_path) -> None:
    """A late swap: the sweep's due-date GET after the instant took the old bytes, and the gate's
    `Last-Modified` is later than that GET, so ingest GETs the file again rather than record a
    capture of bytes it does not hold (plan 26's review, finding 2)."""
    root, clock, bls = _world(tmp_path)
    bls.files[CES_DATA.url].last_modified = "Thu, 03 Sep 2026 12:30:00 GMT"  # not swapped yet
    assert _ingest(root, clock, bls) == 0
    assert _status(root)[0] == "deferred"
    run_sweep(
        settings_for(root),
        clock=clock,
        sleep=clock.sleep,
        transport=bls.transport(),
        www_transport=bls.www_transport(),
        artifacts=[CES_DATA],
        echo=lambda line: None,
    )  # the due-date GET, after the instant: the old bytes
    bls.serve(CES_DATA, version="v2")
    bls.files[CES_DATA.url].last_modified = "Fri, 02 Oct 2026 18:00:00 GMT"  # swapped at 14:00 EDT
    clock.next_day()
    bls.seen.clear()
    assert _ingest(root, clock, bls) == 0
    assert _status(root) == ("captured", None)
    assert [s.method for s in bls.seen if s.url == CES_DATA.url] == ["HEAD", "GET"]
    got = _ingest_rows(root).filter(pl.col("artifact_key") == CES_DATA.key)
    assert got.select("method", "outcome").rows() == [("GET", "new_bytes")]


def test_a_get_that_received_a_stale_copy_does_not_stand_for_the_release(tmp_path) -> None:
    """The skip compares within BLS's clock (plan 26's re-review, item a): the sweep's GET after
    the swap received a stale copy, which carries the old `Last-Modified`, so ingest GETs again
    although that GET's own time is later than the `Last-Modified` its gate read."""
    root, clock, bls = _world(tmp_path)
    bls.files[CES_DATA.url].last_modified = "Thu, 03 Sep 2026 12:30:00 GMT"  # the stale copy's
    run_sweep(
        settings_for(root),
        clock=clock,
        sleep=clock.sleep,
        transport=bls.transport(),
        www_transport=bls.www_transport(),
        artifacts=[CES_DATA],
        echo=lambda line: None,
    )  # at 15:00Z, after the swap at 12:30Z: the old bytes
    bls.serve(CES_DATA, version="v2")
    bls.files[CES_DATA.url].last_modified = "Fri, 02 Oct 2026 12:30:00 GMT"  # the swap, 08:30 EDT
    bls.seen.clear()
    assert _ingest(root, clock, bls) == 0
    assert _status(root) == ("captured", None)
    assert [s.method for s in bls.seen if s.url == CES_DATA.url] == ["HEAD", "GET"]
    got = _ingest_rows(root).filter(pl.col("artifact_key") == CES_DATA.key)
    assert got.select("method", "outcome").rows() == [("GET", "new_bytes")]


@pytest.mark.parametrize("table", ["state", "ces/observations"])
def test_a_root_holding_as_built_tables_is_refused(tmp_path, caplog, table) -> None:
    root, clock, bls = _world(tmp_path)
    (root / table).mkdir(parents=True)
    assert _ingest(root, clock, bls) == 2
    assert bls.seen == [] and "BLS F3" in caplog.text


def test_a_uri_root_is_refused(tmp_path, caplog, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    _, clock, bls = _world(tmp_path)
    assert _ingest("s3://bucket/store", clock, bls) == 2
    assert bls.seen == [] and "stage S6.2" in caplog.text


def test_a_temporary_directory_on_another_filesystem_is_refused(tmp_path, monkeypatch) -> None:
    from bls_stats.capture import check

    root, clock, bls = _world(tmp_path)
    temp = Path(tempfile.gettempdir())
    monkeypatch.setattr(check, "_device", lambda path: 1 if Path(path) == temp else 2)
    assert _ingest(root, clock, bls) == 2
    assert bls.seen == []


def test_an_ingest_ledger_that_does_not_read_stops_the_run(tmp_path, caplog) -> None:
    root, clock, bls = _world(tmp_path)
    delta_log = root / "ledger" / "ingest_ledger" / "_delta_log"
    delta_log.mkdir(parents=True)
    (delta_log / "00000000000000000000.json").write_text("not a delta log\n")
    assert _ingest(root, clock, bls) == 2
    assert bls.seen == [] and "does not read" in caplog.text


def test_the_run_reports_each_program_and_a_total(tmp_path) -> None:
    root, clock, bls = _world(tmp_path)
    serve_feed(bls, "ces", (OCT_2, "September"), (SEP_4, "August"))
    serve_feed(bls, "jolts")  # no entry
    lines: list[str] = []
    assert _ingest(root, clock, bls, programs=("ces", "jolts"), echo=lines.append) == 0
    fetched = sum(_ingest_rows(root)["byte_size"].fill_null(0))
    assert lines == [
        f"ces: captured 1, missed 1 | {fetched:,} bytes fetched | new vintages 8",
        "jolts: nothing new | 0 bytes fetched | new vintages 0",
        f"total: captured 1, missed 1 | {fetched:,} bytes fetched | new vintages 8",
        "ces: not seeded: its vintages stay pending",  # the parse covers the polled programs
        "jolts: not seeded: its vintages stay pending",
    ]


def test_the_exit_code_is_the_higher_of_the_capture_and_the_parse(tmp_path, monkeypatch) -> None:
    """Merge stage S2.2b C7: a failed, held or halted outcome makes the code at least 1."""
    from bls_stats.capture import ingest

    root, clock, bls = _world(tmp_path)
    seen = []

    def parsed(root: str, programs: list[str]) -> tuple[list[str], int]:
        seen.append(programs)
        return ["ces: parsed 0, skipped 0, failed 1, held 0, halted 0"], 1

    monkeypatch.setattr(ingest, "parse_pending", parsed)
    lines: list[str] = []
    assert _ingest(root, clock, bls, echo=lines.append) == 1
    assert _status(root) == ("captured", None)  # the capture alone exits 0
    assert (seen, lines[-1]) == ([["ces"]], "ces: parsed 0, skipped 0, failed 1, held 0, halted 0")


def test_a_forced_get_that_receives_a_stale_copy_defers_the_release(tmp_path) -> None:
    """Merge stage S2.2b C9: `captured` holds a copy at least as new as the gate's."""
    root, clock, bls = _world(tmp_path)
    stale = gzip.compress(b"ces/ce.data.0.AllCESSeries v0\n" * 40, mtime=0)
    headers = {"Last-Modified": "Thu, 03 Sep 2026 12:30:00 GMT", "Content-Encoding": "gzip"}
    bls.fault(
        "GET", CES_DATA.url, httpx.Response(200, headers=headers, stream=httpx.ByteStream(stale))
    )
    assert _ingest(root, clock, bls) == 0
    assert _status(root) == (
        "deferred",
        "stale copy: Last-Modified 2026-09-03T12:30:00+00:00 before the gate's "
        "2026-10-02T12:30:00+00:00",
    )
    got = _ingest_rows(root).filter(pl.col("artifact_key") == CES_DATA.key)
    assert got.select("method", "outcome").rows() == [("GET", "new_bytes")]  # archived all the same
    clock.next_day()
    bls.seen.clear()
    assert _ingest(root, clock, bls) == 0
    assert _status(root) == ("captured", None)
    assert [s.method for s in bls.seen if s.url == CES_DATA.url] == ["HEAD", "GET"]  # repeated


def test_a_skipped_release_counts_with_those_that_did_not_fail(tmp_path) -> None:
    """Merge stage S2.2b C8: a failed release beside a skipped one exits 1, not 2."""
    state = ("State Job Openings and Labor Turnover", datetime(2026, 9, 29, 10))
    root, clock, bls = _world(tmp_path, ES, state)
    bls.fault("GET", CES_DATA.url, 503, 503, 503, 503)
    serve_feed(bls, "jolts", (date(2026, 9, 29), "July"))
    assert _ingest(root, clock, bls, programs=("ces", "jolts")) == 1
    assert _status(root, "jolts", date(2026, 9, 29))[0] == "skipped"
