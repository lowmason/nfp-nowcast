"""The shared check and its run (stage S1.3b C3), over one `tmp_path` store."""

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

import polars as pl
from bls_stats.capture.artifacts import Artifact
from bls_stats.capture.check import CaptureRun, capture_run, check_artifact, open_ledger, run_id
from bls_stats.capture.ledger import Ledger
from bls_stats.core.config import Settings
from capture_doubles import DAY_1, LM_2, FakeBLS, FakeClock

TS = "https://download.bls.gov/pub/time.series"
DATA = Artifact("jolts", f"{TS}/jt/jt.data.1.AllItems")
LOG = logging.getLogger("bls_stats.tests.capture.check")


@contextmanager
def _run(root: Path, clock: FakeClock, bls: FakeBLS, suffix: str = "") -> Iterator[CaptureRun]:
    """A capture run over `root`, as a command opens one."""
    settings = Settings(store_uri=str(root), contact_email="me@example.org")
    ledger, state = open_ledger(settings.store_uri, "test", LOG)
    with capture_run(
        settings,
        ledger,
        state,
        start=clock(),
        log=LOG,
        suffix=suffix,
        clock=clock,
        sleep=clock.sleep,
        transport=bls.transport(),
        www_transport=bls.www_transport(),
    ) as run:
        yield run


def _world(tmp_path: Path) -> tuple[Path, FakeClock, FakeBLS]:
    clock = FakeClock(DAY_1)
    bls = FakeBLS(clock)
    bls.serve(DATA)
    root = tmp_path / "store"
    with _run(root, clock, bls) as run:
        check_artifact(run, DATA)  # day 1: a vintage and a baseline
    clock.next_day()
    bls.seen.clear()
    return root, clock, bls


def _last_rows(root: Path) -> list[tuple[str, str]]:
    log = Ledger(str(root)).read_fetch_log().sort("fetched_at")
    last = log.filter(pl.col("run_id") == log["run_id"].max())
    return list(zip(last["method"], last["outcome"], strict=True))


def test_a_forced_get_sends_no_head_and_reads_unchanged_content(tmp_path) -> None:
    root, clock, bls = _world(tmp_path)
    with _run(root, clock, bls) as run:
        outcome = check_artifact(run, DATA, force_get=True)
    assert [seen.method for seen in bls.seen] == ["GET"]
    assert outcome.outcome == "unchanged" and _last_rows(root) == [("GET", "unchanged")]


def test_a_forced_get_finds_a_replacement_that_kept_its_validators(tmp_path) -> None:
    """The case the due-date GET exists for (BLS F8): new bytes under the old validators."""
    root, clock, bls = _world(tmp_path)
    bls.files[DATA.url].body = b"jolts/jt.data.1.AllItems v2\n" * 40  # same LM and ETag
    with _run(root, clock, bls) as run:
        assert check_artifact(run, DATA).outcome == "unchanged"  # the HEAD sees nothing
        assert check_artifact(run, DATA, force_get=True).outcome == "new_bytes"
    assert Ledger(str(root)).read_file_vintage().height == 2


def test_a_forced_get_follows_c6_for_restamps_404s_and_failures(tmp_path) -> None:
    root, clock, bls = _world(tmp_path)
    bls.files[DATA.url].last_modified = LM_2  # new validators, same bytes
    new_file = Artifact("jolts", f"{TS}/jt/jt.new")  # never served: a 404 with no vintage
    with _run(root, clock, bls) as run:
        assert check_artifact(run, DATA, force_get=True).outcome == "restamp_only"
        assert check_artifact(run, new_file, force_get=True).outcome == "absent"
        bls.fault("GET", DATA.url, 503, 503, 503, 503)
        assert check_artifact(run, DATA, force_get=True).outcome == "error"
    assert [seen.method for seen in bls.seen] == ["GET"] * 6  # 1 + 1 + 4 attempts, no HEAD


def test_last_get_is_kept_current_and_skips_errors(tmp_path) -> None:
    root, clock, bls = _world(tmp_path)
    first = Ledger(str(root)).read_state().last_get[DATA.key]
    assert first < clock()  # day 1's GET
    with _run(root, clock, bls) as run:
        check_artifact(run, DATA, force_get=True)
        forced = run.state.last_get[DATA.key]
        assert forced > first
        bls.fault("GET", DATA.url, 503, 503, 503, 503)
        check_artifact(run, DATA, force_get=True)
        assert run.state.last_get[DATA.key] == forced  # an error is no completed GET
    assert Ledger(str(root)).read_state().last_get[DATA.key] == forced  # as the next run reads


def test_a_runs_id_carries_its_commands_suffix(tmp_path) -> None:
    start = datetime(2026, 9, 24, 15, 0, 0, 123456, tzinfo=UTC)
    assert run_id(start) == "20260924T150000.123456Z"  # sweep's, as at S1.3
    assert run_id(start, "-calendar-refresh") == "20260924T150000.123456Z-calendar-refresh"
    root, clock, bls = _world(tmp_path)
    day_2 = clock()
    with _run(root, clock, bls, suffix="-ingest") as run:
        check_artifact(run, DATA, force_get=True)
    log = Ledger(str(root)).read_fetch_log()
    assert run_id(day_2, "-ingest") in set(log["run_id"])


def test_a_check_logs_through_its_commands_logger(tmp_path, caplog) -> None:
    root, clock, bls = _world(tmp_path)
    with caplog.at_level(logging.INFO, logger=LOG.name), _run(root, clock, bls) as run:
        check_artifact(run, DATA, force_get=True, note="due-date GET")
    (line,) = [r.getMessage() for r in caplog.records if r.name == LOG.name]
    assert line.startswith(f"{DATA.key}: due-date GET, unchanged, ")


def test_a_directory_that_does_not_sync_is_an_error_the_next_run_heals(
    tmp_path, monkeypatch
) -> None:
    """A directory that does not sync after the move records `error` and no vintage, leaving the
    blob in place; the next run finds the blob, syncs each directory from its shard up to the
    root, and writes the vintage (plan 26's review of its fixes)."""
    import bls_stats.capture.archive as archive

    clock = FakeClock(DAY_1)
    bls = FakeBLS(clock)
    bls.serve(DATA)
    root = tmp_path / "store"
    real_sync = archive._sync_directory

    def fail(path: Path) -> None:
        raise OSError(5, "Input/output error", str(path))

    monkeypatch.setattr(archive, "_sync_directory", fail)
    with _run(root, clock, bls) as run:
        assert check_artifact(run, DATA).outcome == "error"
    assert Ledger(str(root)).read_file_vintage() is None
    (blob,) = [p for p in (root / "raw").rglob("*") if p.is_file()]  # in place, named by no row
    synced: list[str] = []

    def spy(path: Path) -> None:
        synced.append(path.relative_to(root).as_posix())
        real_sync(path)

    monkeypatch.setattr(archive, "_sync_directory", spy)
    clock.next_day()
    with _run(root, clock, bls) as run:
        assert check_artifact(run, DATA).outcome == "new_bytes"
    vintages = Ledger(str(root)).read_file_vintage()
    assert vintages["blob_key"].to_list() == [blob.relative_to(root).as_posix()]
    shard = blob.relative_to(root).parent
    assert synced == [directory.as_posix() for directory in (shard, *shard.parents)]
