"""The sweep (stage S1.3 C8, C9), scripted day by day over one `tmp_path` store.

Only the boundaries are doubled, by `capture_doubles`: BLS by `FakeBLS`, and the clock and the
sleep by `FakeClock`. The archive, the ledger and the sweep run for real.
"""

import gzip
import hashlib
import itertools
import logging
import tempfile
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import httpx
import polars as pl
import pytest
from bls_stats.capture.artifacts import Artifact, sweep_artifacts
from bls_stats.capture.layout import blob_key
from bls_stats.capture.ledger import Ledger
from bls_stats.capture.sweep import run_sweep
from bls_stats.core.config import Settings
from bls_stats.native.driver import seed
from bls_stats.registry import REGISTRY
from capture_doubles import (
    CALENDAR_FIXTURES,
    DAY_1,
    LM_2,
    FakeBLS,
    FakeClock,
    Served,
    refresh_calendar,
    serve_feed,
    settings_for,
)

TS = "https://download.bls.gov/pub/time.series"
LABSTAT = Artifact("jolts", f"{TS}/jt/jt.series")
LABSTAT_2 = Artifact("jolts", f"{TS}/jt/jt.area")
BY_SIZE = Artifact("qcew", "https://data.bls.gov/cew/data/files/2025/csv/2025_q1_by_size.zip")
REVISIONS = Artifact("qcew", "https://www.bls.gov/cew/revisions/qcew-revisions.csv")
PREBMK = Artifact("ces", "https://www.bls.gov/news.release/prebmk.htm")
JOLTS_DATA = Artifact("jolts", f"{TS}/jt/jt.data.1.AllItems")
JOLTS_FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "archive" / "jolts"


def _world(tmp_path: Path, *artifacts: Artifact) -> tuple[Path, FakeClock, FakeBLS]:
    clock = FakeClock(DAY_1)
    bls = FakeBLS(clock)
    bls.serve(*artifacts)
    return tmp_path / "store", clock, bls


def _sweep(root: Path, clock: FakeClock, bls: FakeBLS, artifacts=None, **kwargs) -> int:
    return run_sweep(
        Settings(store_uri=str(root), contact_email="me@example.org"),
        clock=clock,
        sleep=clock.sleep,
        transport=bls.transport(),
        www_transport=bls.www_transport(),
        artifacts=artifacts,
        **kwargs,
    )


def _last_run(root: Path) -> pl.DataFrame:
    log = Ledger(str(root)).read_fetch_log().sort("fetched_at")
    return log.filter(pl.col("run_id") == log["run_id"].max())


def _steps(root: Path, key: str | None = None) -> list[tuple[str, str]]:
    """The last run's `(method, outcome)` per row, for one artifact when `key` is given."""
    run = _last_run(root)
    if key is not None:
        run = run.filter(pl.col("artifact_key") == key)
    return list(zip(run["method"], run["outcome"], strict=True))


def _vintages(root: Path) -> pl.DataFrame:
    return Ledger(str(root)).read_file_vintage().sort("program", "sequence")


def _blobs(root: Path) -> list[str]:
    return sorted(str(p.relative_to(root)) for p in (root / "raw").rglob("*") if p.is_file())


def test_a_first_sweep_heads_then_gets_every_artifact(tmp_path) -> None:
    root, clock, bls = _world(tmp_path, LABSTAT, BY_SIZE, REVISIONS)
    assert _sweep(root, clock, bls, [LABSTAT, BY_SIZE, REVISIONS]) == 0
    run = _last_run(root)
    assert list(zip(run["artifact_key"], run["method"], run["outcome"], strict=True)) == [
        (LABSTAT.key, "HEAD", "changed"),  # no baseline yet
        (LABSTAT.key, "GET", "new_bytes"),
        (BY_SIZE.key, "HEAD", "changed"),
        (BY_SIZE.key, "GET", "new_bytes"),
        (REVISIONS.key, "GET", "new_bytes"),  # www.bls.gov: never HEADed (P12)
    ]
    vintages = _vintages(root)
    assert list(zip(vintages["artifact_key"], vintages["sequence"], strict=True)) == [
        (LABSTAT.key, 1),
        (BY_SIZE.key, 1),
        (REVISIONS.key, 2),  # sequence counts within a program
    ]
    for row in vintages.iter_rows(named=True):
        blob = root / row["blob_key"]
        assert hashlib.sha256(blob.read_bytes()).hexdigest() == blob.name == row["wire_sha256"]
        assert (row["artifact_class"], row["parse_state"]) == ("observed", "pending")
    assert {seen.accept_encoding for seen in bls.seen} == {"gzip"}  # Req 8's pin


def test_each_hosts_encoding_lands_in_its_column(tmp_path) -> None:
    root, clock, bls = _world(tmp_path, LABSTAT, BY_SIZE, REVISIONS)
    _sweep(root, clock, bls, [LABSTAT, BY_SIZE, REVISIONS])
    vintage = {row["artifact_key"]: row for row in _vintages(root).iter_rows(named=True)}
    gets = _last_run(root).filter(pl.col("method") == "GET")
    get = {row["artifact_key"]: row for row in gets.iter_rows(named=True)}
    # download.bls.gov: gzip on the wire, kept in the blob for a parse to undo
    labstat = vintage[LABSTAT.key]
    assert labstat["content_encoding"] == get[LABSTAT.key]["content_encoding"] == "gzip"
    content = hashlib.sha256(bls.files[LABSTAT.url].body).hexdigest()
    assert labstat["wire_sha256"] != labstat["content_sha256"] == content
    # data.bls.gov: the ZIP comes unencoded
    by_size = vintage[BY_SIZE.key]
    assert by_size["content_encoding"] is None and get[BY_SIZE.key]["content_encoding"] is None
    assert by_size["wire_sha256"] == by_size["content_sha256"]
    # www.bls.gov: curl's decoded body; fetch_log takes the wire encoding and length
    csv = vintage[REVISIONS.key]
    assert csv["content_encoding"] is None and csv["wire_sha256"] == csv["content_sha256"]
    wire = gzip.compress(bls.files[REVISIONS.url].body, mtime=0)
    csv_get = get[REVISIONS.key]
    assert (csv_get["content_encoding"], csv_get["content_length"]) == ("gzip", len(wire))


def test_first_observed_at_is_the_capture_instant_not_last_modified(tmp_path) -> None:
    """Stage S1.1 findings §6: `Last-Modified` is no release instant, so it never dates one."""
    root, clock, bls = _world(tmp_path, LABSTAT)
    bls.files[LABSTAT.url].last_modified = "Thu, 17 Sep 2026 15:00:00 GMT"  # a week earlier
    _sweep(root, clock, bls, [LABSTAT])
    (get,) = bls.requests("GET")
    vintage = _vintages(root).row(0, named=True)
    assert vintage["first_observed_at"] == get.at  # the GET's start on the injected clock
    assert vintage["http_last_modified"] == datetime(2026, 9, 17, 15, tzinfo=UTC)
    assert vintage["first_observed_at"] - vintage["http_last_modified"] >= timedelta(days=7)


def test_a_day_without_change_heads_and_gets_only_the_www_artifact(tmp_path) -> None:
    root, clock, bls = _world(tmp_path, LABSTAT, REVISIONS)
    _sweep(root, clock, bls, [LABSTAT, REVISIONS])
    clock.next_day()
    bls.seen.clear()
    assert _sweep(root, clock, bls, [LABSTAT, REVISIONS]) == 0
    assert _steps(root) == [("HEAD", "unchanged"), ("GET", "unchanged")]
    assert [seen.url for seen in bls.requests("GET")] == [REVISIONS.url]
    assert _vintages(root).height == 2


def test_a_restamp_is_restamp_only_and_settles_the_next_day(tmp_path) -> None:
    root, clock, bls = _world(tmp_path, LABSTAT)
    _sweep(root, clock, bls, [LABSTAT])
    blobs = _blobs(root)
    clock.next_day()
    bls.files[LABSTAT.url].last_modified = LM_2  # rewritten: new validators, same bytes
    bls.files[LABSTAT.url].etag = '"0e52b54f952ee2:0"'
    assert _sweep(root, clock, bls, [LABSTAT]) == 0
    assert _steps(root) == [("HEAD", "changed"), ("GET", "restamp_only")]
    assert _vintages(root).height == 1 and _blobs(root) == blobs  # no vintage, no blob
    clock.next_day()
    bls.seen.clear()
    _sweep(root, clock, bls, [LABSTAT])
    assert _steps(root) == [("HEAD", "unchanged")]
    assert bls.requests("GET") == []


def test_a_change_is_a_vintage_at_the_programs_next_sequence(tmp_path) -> None:
    root, clock, bls = _world(tmp_path, LABSTAT, LABSTAT_2)
    _sweep(root, clock, bls, [LABSTAT, LABSTAT_2])
    clock.next_day()
    bls.files[LABSTAT.url] = Served(b"jolts/jt.series v2\n" * 40, last_modified=LM_2)
    _sweep(root, clock, bls, [LABSTAT, LABSTAT_2])
    assert _steps(root, LABSTAT.key) == [("HEAD", "changed"), ("GET", "new_bytes")]
    assert _steps(root, LABSTAT_2.key) == [("HEAD", "unchanged")]
    vintages = _vintages(root)
    assert list(zip(vintages["artifact_key"], vintages["sequence"], strict=True)) == [
        (LABSTAT.key, 1),
        (LABSTAT_2.key, 2),
        (LABSTAT.key, 3),  # the program's next sequence, not the artifact's
    ]


def test_a_revert_is_a_third_vintage_naming_the_first_blob(tmp_path) -> None:
    root, clock, bls = _world(tmp_path, LABSTAT)
    body_a = bls.files[LABSTAT.url].body
    _sweep(root, clock, bls, [LABSTAT])  # A
    clock.next_day()
    bls.files[LABSTAT.url] = Served(b"jolts/jt.series B\n" * 40, last_modified=LM_2)
    _sweep(root, clock, bls, [LABSTAT])  # B
    clock.next_day()
    bls.files[LABSTAT.url] = Served(body_a, last_modified="Fri, 25 Sep 2026 12:30:00 GMT")
    _sweep(root, clock, bls, [LABSTAT])  # A again
    assert _steps(root) == [("HEAD", "changed"), ("GET", "new_bytes")]
    keys = _vintages(root)["blob_key"].to_list()
    assert len(keys) == 3 and keys[2] == keys[0] != keys[1]
    assert len(_blobs(root)) == 2


def test_a_head_with_neither_validator_is_changed(tmp_path) -> None:
    root, clock, bls = _world(tmp_path, LABSTAT)
    _sweep(root, clock, bls, [LABSTAT])
    clock.next_day()
    bls.files[LABSTAT.url].last_modified = None
    bls.files[LABSTAT.url].etag = None
    _sweep(root, clock, bls, [LABSTAT])
    assert _steps(root) == [("HEAD", "changed"), ("GET", "restamp_only")]
    assert _vintages(root).height == 1


def test_a_failed_get_is_repeated_the_next_day(tmp_path) -> None:
    root, clock, bls = _world(tmp_path, LABSTAT)
    _sweep(root, clock, bls, [LABSTAT])
    clock.next_day()
    bls.files[LABSTAT.url] = Served(b"jolts/jt.series v2\n" * 40, last_modified=LM_2)
    bls.fault("GET", LABSTAT.url, 503, 503, 503, 503)
    assert _sweep(root, clock, bls, [LABSTAT]) == 2  # its only artifact errored
    assert _steps(root) == [("HEAD", "changed"), ("GET", "error")]
    get = _last_run(root).row(1, named=True)
    assert (get["status"], get["attempts"]) == (503, 4)  # the policy's three retries, plus one
    assert "503" in get["error"]
    assert _vintages(root).height == 1
    clock.next_day()
    assert _sweep(root, clock, bls, [LABSTAT]) == 0
    assert _steps(root) == [("HEAD", "changed"), ("GET", "new_bytes")]  # no baseline was set


def test_a_404_with_no_vintage_is_absent_until_the_file_appears(tmp_path) -> None:
    next_year = Artifact("qcew", "https://data.bls.gov/cew/data/files/2027/csv/2027_q1_by_size.zip")
    root, clock, bls = _world(tmp_path)  # BLS has not published it yet
    assert _sweep(root, clock, bls, [next_year]) == 0  # absent is not an error
    head = _last_run(root).row(0, named=True)
    assert (head["method"], head["outcome"], head["status"], head["attempts"]) == (
        "HEAD",
        "absent",
        404,
        1,
    )
    assert head["error"] is None
    clock.next_day()
    bls.serve(next_year)
    assert _sweep(root, clock, bls, [next_year]) == 0
    assert _steps(root) == [("HEAD", "changed"), ("GET", "new_bytes")]


def test_a_404_on_a_vintaged_artifact_a_403_and_a_transport_failure_are_errors(
    tmp_path,
) -> None:
    root, clock, bls = _world(tmp_path, LABSTAT, LABSTAT_2, BY_SIZE)
    _sweep(root, clock, bls, [LABSTAT])  # LABSTAT gets a vintage
    clock.next_day()
    del bls.files[LABSTAT.url]  # ... and then 404s
    bls.fault("HEAD", LABSTAT_2.url, 403)
    bls.fault("HEAD", BY_SIZE.url, *[httpx.ConnectError("connection refused")] * 4)
    assert _sweep(root, clock, bls, [LABSTAT, LABSTAT_2, BY_SIZE]) == 2
    row = {r["artifact_key"]: r for r in _last_run(root).iter_rows(named=True)}
    assert [
        (row[a.key]["outcome"], row[a.key]["status"], row[a.key]["attempts"])
        for a in (
            LABSTAT,
            LABSTAT_2,
            BY_SIZE,
        )
    ] == [
        ("error", 404, 1),  # a 4xx fails fast
        ("error", 403, 1),
        ("error", None, 4),  # a transport failure has no status, and was retried
    ]
    assert row[BY_SIZE.key]["error"].startswith("ConnectError")


def test_consecutive_requests_start_at_least_two_seconds_apart(tmp_path) -> None:
    root, clock, bls = _world(tmp_path, LABSTAT, LABSTAT_2, REVISIONS)
    bls.fault("HEAD", LABSTAT.url, 503, 503)  # two retries inside the run
    _sweep(root, clock, bls, [LABSTAT, LABSTAT_2, REVISIONS])
    starts = [seen.at for seen in bls.seen]
    assert len(starts) == 7  # three HEADs and a GET, a HEAD and a GET, the CSV's GET
    gaps = [(later - earlier).total_seconds() for earlier, later in itertools.pairwise(starts)]
    assert min(gaps) >= 2.0
    assert _last_run(root).row(0, named=True)["attempts"] == 3


def test_a_fault_between_the_two_appends_neither_loses_nor_duplicates_a_vintage(
    tmp_path, monkeypatch
) -> None:
    root, clock, bls = _world(tmp_path, LABSTAT)
    append_fetch_log = Ledger.append_fetch_log

    def fail_once(self, rows):
        monkeypatch.setattr(Ledger, "append_fetch_log", append_fetch_log)
        raise OSError("disk full")

    monkeypatch.setattr(Ledger, "append_fetch_log", fail_once)
    with pytest.raises(OSError, match="disk full"):
        _sweep(root, clock, bls, [LABSTAT])  # the vintage is written, its fetch_log rows not
    assert _vintages(root).height == 1
    assert Ledger(str(root)).read_fetch_log() is None
    clock.next_day()
    assert _sweep(root, clock, bls, [LABSTAT]) == 0
    assert _vintages(root).height == 1  # neither lost nor duplicated
    assert _steps(root) == [("HEAD", "changed"), ("GET", "restamp_only")]  # fetched, matched


def _get_row(root: Path, artifact: Artifact) -> dict:
    """The last run's GET row for `artifact`."""
    rows = _last_run(root).filter(
        (pl.col("artifact_key") == artifact.key) & (pl.col("method") == "GET")
    )
    return rows.row(0, named=True)


def test_a_body_that_does_not_archive_keeps_the_servers_status(tmp_path) -> None:
    """C6: a local archiving failure (C3) is `error`; only a transport failure has no status."""
    root, clock, bls = _world(tmp_path, LABSTAT, LABSTAT_2)
    brotli = httpx.Response(
        200, headers={"Content-Encoding": "br"}, stream=httpx.ByteStream(b"\x8b\x00")
    )
    bls.fault("GET", LABSTAT.url, brotli)  # an encoding the pin refuses (Planned departure 4)
    assert _sweep(root, clock, bls, [LABSTAT, LABSTAT_2]) == 1
    assert _steps(root, LABSTAT.key) == [("HEAD", "changed"), ("GET", "error")]
    get = _get_row(root, LABSTAT)
    assert (get["status"], get["attempts"], get["content_encoding"]) == (200, 1, "br")
    assert get["error"].startswith("ArchiveError")
    assert _vintages(root)["artifact_key"].to_list() == [LABSTAT_2.key]  # the sweep moved on


class _CutOff(httpx.SyncByteStream):
    """A 200 body that drops the connection after its first bytes."""

    def __iter__(self):
        yield b"series_id"
        raise httpx.ReadError("connection reset")


def test_a_body_cut_off_mid_stream_has_no_status(tmp_path) -> None:
    """C6: a transport failure's status is null, even after a 200 response began."""
    root, clock, bls = _world(tmp_path, LABSTAT)
    bls.fault("GET", LABSTAT.url, *[httpx.Response(200, stream=_CutOff()) for _ in range(4)])
    assert _sweep(root, clock, bls, [LABSTAT]) == 2
    get = _get_row(root, LABSTAT)
    assert (get["outcome"], get["status"], get["attempts"]) == ("error", None, 4)
    assert get["error"].startswith("ReadError")
    assert Ledger(str(root)).read_file_vintage() is None


def test_a_blob_key_holding_other_bytes_fails_the_artifact(tmp_path) -> None:
    """C3: a stored blob whose bytes differ stays untouched, and the GET row keeps the hashes."""
    root, clock, bls = _world(tmp_path, BY_SIZE, LABSTAT)
    body = bls.files[BY_SIZE.url].body  # data.bls.gov: identity, so the key hashes the body
    stored = root / blob_key(hashlib.sha256(body).hexdigest())
    stored.parent.mkdir(parents=True)
    stored.write_bytes(b"not these bytes")
    assert _sweep(root, clock, bls, [BY_SIZE, LABSTAT]) == 1
    get = _get_row(root, BY_SIZE)
    assert (get["outcome"], get["status"], get["wire_sha256"]) == ("error", 200, stored.name)
    assert "other bytes" in get["error"]
    assert stored.read_bytes() == b"not these bytes"
    assert _vintages(root)["artifact_key"].to_list() == [LABSTAT.key]


def _layout(root: Path) -> tuple[list[str], list[str]]:
    """What the root holds, and what its `ledger/` holds."""
    return sorted(p.name for p in root.iterdir()), sorted(
        p.name for p in (root / "ledger").iterdir()
    )


def test_day_1_and_day_2_over_the_full_list(tmp_path) -> None:
    artifacts = sweep_artifacts(2026)
    root, clock, bls = _world(tmp_path, *artifacts)
    assert _sweep(root, clock, bls) == 0  # artifacts=None: the clock's year, 2026
    day_1 = _last_run(root)
    heads = day_1.filter(pl.col("method") == "HEAD")
    gets = day_1.filter(pl.col("method") == "GET")
    assert heads.height == 82 and set(heads["outcome"]) == {"changed"}
    assert gets.height == 84 and set(gets["outcome"]) == {"new_bytes"}
    assert {REVISIONS.key, PREBMK.key}.isdisjoint(heads["artifact_key"])  # one GET each, no HEAD
    assert _vintages(root).height == 84
    assert _layout(root) == (["ledger", "raw"], ["fetch_log", "file_vintage"])
    clock.next_day()
    assert _sweep(root, clock, bls) == 0
    day_2 = _last_run(root)
    heads = day_2.filter(pl.col("method") == "HEAD")
    assert heads.height == 82 and set(heads["outcome"]) == {"unchanged"}
    assert _steps(root, REVISIONS.key) == [("GET", "unchanged")]
    assert _steps(root, PREBMK.key) == [("GET", "unchanged")]  # GET at every sweep (S1.3b C10)
    assert day_2.filter(pl.col("method") == "GET").height == 2
    assert _vintages(root).height == 84
    assert _layout(root) == (["ledger", "raw"], ["fetch_log", "file_vintage"])


def test_one_artifact_erroring_leaves_the_rest_captured(tmp_path) -> None:
    root, clock, bls = _world(tmp_path, LABSTAT, LABSTAT_2, REVISIONS)
    bls.fault("HEAD", LABSTAT.url, 403)
    assert _sweep(root, clock, bls, [LABSTAT, LABSTAT_2, REVISIONS]) == 1
    assert _vintages(root)["artifact_key"].to_list() == [LABSTAT_2.key, REVISIONS.key]


@pytest.mark.parametrize("table", ["state", "ces/observations"])
def test_sweep_refuses_a_root_holding_as_built_tables(tmp_path, caplog, table) -> None:
    root, clock, bls = _world(tmp_path, LABSTAT)
    (root / table).mkdir(parents=True)
    assert _sweep(root, clock, bls, [LABSTAT]) == 2
    assert bls.seen == []  # before any request
    assert table in caplog.text and "BLS F3" in caplog.text
    assert sorted(p.name for p in root.iterdir()) == [table.split("/")[0]]  # nothing written


def test_sweep_refuses_an_s3_root(tmp_path, caplog, monkeypatch) -> None:
    # C2: no S3 write before S6.2. Without the refusal, the archive writes its blob to
    # `s3:/bucket/store/raw/...` relative to the cwd (Planned departure 1), so run in tmp_path.
    monkeypatch.chdir(tmp_path)
    _, clock, bls = _world(tmp_path, LABSTAT)
    settings = Settings(store_uri="s3://bucket/store", contact_email="me@example.org")
    code = run_sweep(
        settings,
        clock=clock,
        sleep=clock.sleep,
        transport=bls.transport(),
        www_transport=bls.www_transport(),
        artifacts=[LABSTAT],
    )
    assert code == 2 and bls.seen == []
    assert "stage S6.2" in caplog.text


def test_sweep_refuses_any_other_uri_root(tmp_path, caplog, monkeypatch) -> None:  # C2
    monkeypatch.chdir(tmp_path)  # without the refusal, blobs land under `file:/...` here
    _, clock, bls = _world(tmp_path, LABSTAT)
    settings = Settings(store_uri=f"file://{tmp_path}/store", contact_email="me@example.org")
    code = run_sweep(
        settings,
        clock=clock,
        sleep=clock.sleep,
        transport=bls.transport(),
        www_transport=bls.www_transport(),
        artifacts=[LABSTAT],
    )
    assert code == 2 and bls.seen == []
    assert "not a local path" in caplog.text
    assert list(tmp_path.iterdir()) == []  # nothing written, here or at the root


@pytest.mark.parametrize("exists", [True, False])
def test_sweep_refuses_a_temporary_directory_on_another_filesystem(
    tmp_path, monkeypatch, exists
) -> None:
    from bls_stats.capture import check

    root, clock, bls = _world(tmp_path, LABSTAT)
    if exists:
        root.mkdir()
    temp = Path(tempfile.gettempdir())
    asked: list[Path] = []

    def device(path) -> int:
        asked.append(Path(path))
        return 1 if Path(path) == temp else 2

    monkeypatch.setattr(check, "_device", device)
    assert _sweep(root, clock, bls, [LABSTAT]) == 2
    assert bls.seen == []
    assert asked == [temp, root if exists else tmp_path]  # the root, or its nearest ancestor
    assert root.exists() is exists  # the refusal creates nothing


def test_an_unreadable_ledger_stops_the_run_before_any_request(tmp_path, caplog) -> None:
    root, clock, bls = _world(tmp_path, LABSTAT)
    delta_log = root / "ledger" / "fetch_log" / "_delta_log"
    delta_log.mkdir(parents=True)
    (delta_log / "00000000000000000000.json").write_text("not a delta log\n")
    assert _sweep(root, clock, bls, [LABSTAT]) == 2
    assert bls.seen == []
    assert "does not read" in caplog.text


def test_the_run_reports_each_artifact_and_each_program(tmp_path, caplog) -> None:
    four = [Artifact("ces", f"{TS}/ce/ce.series"), LABSTAT, Artifact("bed", f"{TS}/bd/bd.series")]
    four.append(REVISIONS)
    root, clock, bls = _world(tmp_path, *four)
    bls.fault("GET", REVISIONS.url, 403)
    lines: list[str] = []
    with caplog.at_level(logging.INFO, logger="bls_stats.capture.sweep"):
        assert _sweep(root, clock, bls, four, echo=lines.append) == 1
    new = _last_run(root).filter(pl.col("outcome") == "new_bytes")
    size = dict(zip(new["artifact_key"], new["byte_size"], strict=True))
    ces, jolts, bed = size["ces/ce.series"], size[LABSTAT.key], size["bed/bd.series"]
    assert lines == [
        f"ces: new_bytes 1 | {ces:,} bytes fetched | new vintages 1",
        f"jolts: new_bytes 1 | {jolts:,} bytes fetched | new vintages 1",
        f"bed: new_bytes 1 | {bed:,} bytes fetched | new vintages 1",
        "qcew: error 1 | 0 bytes fetched | new vintages 0",
        f"total: new_bytes 3, error 1 | {ces + jolts + bed:,} bytes fetched | new vintages 3",
        *(f"{program}: not seeded: its vintages stay pending" for program in REGISTRY),
    ]
    records = [r for r in caplog.records if r.name == "bls_stats.capture.sweep"]
    info = [r.getMessage() for r in records if r.levelno == logging.INFO]
    assert [message.split(":")[0] for message in info] == [a.key for a in four]
    warnings = [r.getMessage() for r in records if r.levelno == logging.WARNING]
    assert len(warnings) == 1 and warnings[0].startswith(f"{REVISIONS.key}: error")


def test_the_cli_exits_with_the_runs_code_and_prints_its_summary(tmp_path, monkeypatch) -> None:
    from bls_stats.capture import sweep
    from bls_stats.cli import app
    from typer.testing import CliRunner

    root, clock, bls = _world(tmp_path, LABSTAT, REVISIONS)
    bls.fault("GET", REVISIONS.url, 403)
    real_run_sweep = sweep.run_sweep

    def injected(settings: Settings) -> int:
        return real_run_sweep(
            settings,
            clock=clock,
            sleep=clock.sleep,
            transport=bls.transport(),
            www_transport=bls.www_transport(),
            artifacts=[LABSTAT, REVISIONS],
        )

    monkeypatch.setattr(sweep, "run_sweep", injected)
    monkeypatch.setenv("NFP_STORE_URI", str(root))
    result = CliRunner().invoke(app, ["sweep"])
    assert result.exit_code == 1  # one of its two artifacts errored
    lines = result.stdout.splitlines()
    assert [line.split(":")[0] for line in lines] == ["jolts", "qcew", "total", *REGISTRY]
    assert lines[2].startswith("total: new_bytes 1, error 1 | ")


CES_DATA = Artifact("ces", f"{TS}/ce/ce.data.0.AllCESSeries")
ES = ("Employment Situation", datetime(2026, 10, 2, 8, 30))  # 12:30 UTC
AFTER_ES = datetime(2026, 10, 2, 15, 0, tzinfo=UTC)  # the day's scheduled sweep, 11:00 EDT


def _due_world(tmp_path: Path, *events) -> tuple[Path, FakeClock, FakeBLS]:
    """CES's data file swept on Oct. 1, and a calendar holding `events` (the Oct. 2 ES)."""
    root, clock, bls = _world(tmp_path, CES_DATA)
    clock.now = datetime(2026, 10, 1, 15, 0, tzinfo=UTC)
    _sweep(root, clock, bls, [CES_DATA])  # a HEAD and a GET: its last GET is on Oct. 1
    refresh_calendar(root, clock, bls, *(events or (ES,)))
    clock.now = AFTER_ES
    return root, clock, bls


def test_the_first_sweep_after_a_release_gets_its_due_set_with_no_head(tmp_path, caplog) -> None:
    root, clock, bls = _due_world(tmp_path)
    with caplog.at_level(logging.INFO, logger="bls_stats.capture.sweep"):
        assert _sweep(root, clock, bls, [CES_DATA]) == 0
    assert _steps(root) == [("GET", "unchanged")]  # a replacement's bytes would read new_bytes
    info = [r.getMessage() for r in caplog.records if r.name == "bls_stats.capture.sweep"]
    assert info[0].startswith(f"{CES_DATA.key}: due-date GET, unchanged")
    clock.next_day()
    _sweep(root, clock, bls, [CES_DATA])
    assert _steps(root) == [("HEAD", "unchanged")]  # its GET came after the release


def test_after_ingests_get_the_sweep_does_not_get_again(tmp_path) -> None:
    from bls_stats.capture.artifacts import labstat_reference_artifacts
    from bls_stats.capture.ingest import run_ingest

    root, clock, bls = _due_world(tmp_path)
    bls.serve(*labstat_reference_artifacts("ces"))
    bls.files[CES_DATA.url].last_modified = "Fri, 02 Oct 2026 12:30:00 GMT"
    serve_feed(bls, "ces", (date(2026, 10, 2), "September"))
    clock.now = datetime(2026, 10, 2, 14, 0, tzinfo=UTC)
    run_ingest(
        settings_for(root),
        ["ces"],
        clock=clock,
        sleep=clock.sleep,
        transport=bls.transport(),
        www_transport=bls.www_transport(),
        echo=lambda line: None,
    )
    clock.now = AFTER_ES
    _sweep(root, clock, bls, [CES_DATA])
    assert _steps(root) == [("HEAD", "unchanged")]  # ingest's GET set the baseline: no forced GET


def test_a_failed_due_date_get_is_repeated_the_next_sweep(tmp_path) -> None:
    root, clock, bls = _due_world(tmp_path)
    bls.fault("GET", CES_DATA.url, 503, 503, 503, 503)
    assert _sweep(root, clock, bls, [CES_DATA]) == 2
    assert _steps(root) == [("GET", "error")]
    clock.next_day()
    assert _sweep(root, clock, bls, [CES_DATA]) == 0
    assert _steps(root) == [("GET", "unchanged")]  # forced again: the error was no GET


def test_a_sweep_a_day_late_still_gets_the_due_set(tmp_path) -> None:
    """A Mac asleep through the release day gets the GET at its first run after it wakes."""
    root, clock, bls = _due_world(tmp_path)
    clock.now = datetime(2026, 10, 3, 15, 0, tzinfo=UTC)
    _sweep(root, clock, bls, [CES_DATA])
    assert _steps(root) == [("GET", "unchanged")]


def test_qcews_due_set_is_two_years_zips(tmp_path) -> None:
    zips = [
        Artifact("qcew", f"https://data.bls.gov/cew/data/files/{y}/csv/{y}_{name}.zip")
        for y in (2024, 2025, 2026)
        for name in ("qtrly_singlefile", "q1_by_size")
    ]
    root, clock, bls = _world(tmp_path, *zips)
    clock.now = datetime(2026, 12, 1, 16, 0, tzinfo=UTC)
    _sweep(root, clock, bls, zips)
    refresh_calendar(
        root, clock, bls, ("County Employment and Wages", datetime(2026, 12, 2, 10, 0))
    )
    clock.now = datetime(2026, 12, 2, 16, 0, tzinfo=UTC)
    _sweep(root, clock, bls, zips)
    forced = {
        key
        for key, method in zip(*_last_run(root).select("artifact_key", "method"), strict=True)
        if method == "GET"
    }
    assert forced == {a.key for a in zips[2:]}  # 2025's and 2026's ZIPs; 2024's are HEADed


def test_with_no_calendar_there_is_no_forced_get_and_one_warning(tmp_path, caplog) -> None:
    root, clock, bls = _world(tmp_path, CES_DATA)
    clock.now = datetime(2026, 10, 1, 15, 0, tzinfo=UTC)
    _sweep(root, clock, bls, [CES_DATA])
    clock.now = AFTER_ES
    caplog.clear()
    with caplog.at_level(logging.WARNING):
        assert _sweep(root, clock, bls, [CES_DATA]) == 0  # the same exit code
    assert _steps(root) == [("HEAD", "unchanged")]
    warnings = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert len(warnings) == 1 and "no due-date GET" in warnings[0]


def _jolts_body(value: bytes = b"1.1") -> bytes:
    """The JOLTS data fixture, its first record's value set to `value`."""
    text = gzip.decompress((JOLTS_FIXTURE / "jt.data.1.AllItems.gz").read_bytes())
    header, first, rest = text.split(b"\r\n", 2)
    fields = first.split(b"\t")
    fields[3] = fields[3].replace(b"1.1", value)
    return b"\r\n".join([header, b"\t".join(fields), rest])


def test_the_sweep_parses_each_seeded_programs_pending_vintages(tmp_path) -> None:
    """Merge stage S2.2b C7: after capturing, the sweep parses; its code is the higher."""
    root, clock, bls = _world(tmp_path)
    bls.files[JOLTS_DATA.url] = Served(_jolts_body())
    lines: list[str] = []
    assert _sweep(root, clock, bls, [JOLTS_DATA], echo=lines.append) == 0
    assert lines[2:] == [
        f"{program}: not seeded: its vintages stay pending" for program in REGISTRY
    ]
    schedule = (CALENDAR_FIXTURES / "jolts_schedule.html").read_bytes()
    bls.files[REGISTRY["jolts"].schedule_url] = Served(schedule)  # dates the seed's release
    refresh_calendar(root, clock, bls)
    assert seed(str(root), "jolts").exit_code == 0  # backfill's seed commit
    clock.next_day()
    bls.files[JOLTS_DATA.url] = Served(_jolts_body(b"1.2"), last_modified=LM_2)
    lines.clear()
    assert _sweep(root, clock, bls, [JOLTS_DATA], echo=lines.append) == 0
    assert lines[3] == "jolts: parsed 1, skipped 0, failed 0, held 0, halted 0"
    clock.next_day()
    bls.files[JOLTS_DATA.url] = Served(
        b"not a data file\n", last_modified="Sat, 26 Sep 2026 12:00:00 GMT"
    )
    lines.clear()
    assert _sweep(root, clock, bls, [JOLTS_DATA], echo=lines.append) == 1  # capture 0, parse 1
    assert lines[3] == "jolts: parsed 0, skipped 0, failed 1, held 0, halted 0"
    assert set(_vintages(root)["parse_state"]) == {"parsed", "failed"}
