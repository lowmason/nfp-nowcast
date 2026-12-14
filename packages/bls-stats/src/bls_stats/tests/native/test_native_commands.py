"""The native store's commands (merge stage S2.2b C5, C6, C11, C12): `backfill`, `reparse`,
`gaps` and `store info|query|maintain`.

Each runs through the CLI on a fixture capture root: `archived_store`'s fixtures, created by
plan 25's seed run (`seed_doubles.log_run`), with a calendar where a test needs one.
"""

from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import polars as pl
import pytest
from bls_stats.capture.ingest import append_ingest_rows, ingest_row
from bls_stats.capture.layout import FILE_VINTAGE, OBSERVATION, RELEASE_EVENT, location
from bls_stats.capture.ledger import Ledger, file_vintage_row, read_table
from bls_stats.cli import app
from bls_stats.native import driver
from bls_stats.native.bind import seed_of, stored_events
from bls_stats.native.driver import parse, seed
from bls_stats.native.events import ReleaseEvent, put_event
from bls_stats.registry import REGISTRY
from deltalake import DeltaTable
from native_doubles import archived_store
from seed_doubles import SEED_RELEASES, log_run, seeded_store, write_releases
from store_doubles import Edit, by_key, derive_vintage, labstat
from typer.testing import CliRunner

runner = CliRunner()
EASTERN = ZoneInfo("America/New_York")
CES_DATA = "ces/ce.data.0.AllCESSeries"
A = "CES0500000017"
SEEDED = {
    "ces": "ces: parsed 3, skipped 0, failed 0, held 0, halted 0",
    "jolts": "jolts: parsed 5, skipped 0, failed 0, held 0, halted 0",
    "bed": "bed: parsed 5, skipped 0, failed 0, held 0, halted 0",
    "qcew": "qcew: parsed 2, skipped 0, failed 0, held 0, halted 0",
}


def _et(month: int, day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(2026, month, day, hour, minute, tzinfo=EASTERN).astimezone(UTC)


def _repeat() -> Edit:
    """A's M07 twice: a `key_uniqueness` block."""
    return labstat(
        lambda record: (
            [record, record] if (record["series_id"], record["period"]) == (A, "M07") else record
        )
    )


def _captured(root: Path) -> list[dict[str, Any]]:
    """A capture root holding the fixtures, created by the seed run, with the calendar's releases
    before each `T₀` (`SEED_RELEASES`) and no event yet."""
    rows = archived_store(root)
    log_run(str(root), rows)
    write_releases(str(root), SEED_RELEASES)
    return rows


def _versions(root: Path) -> list[int | None]:
    """The Delta versions of the tables a parse writes; `None` for one that does not exist."""
    tables = (FILE_VINTAGE, RELEASE_EVENT, OBSERVATION)
    return [
        DeltaTable(location(str(root), t)).version() if (root / t).exists() else None
        for t in tables
    ]


def _states(root: Path, program: str) -> list[tuple[str, str | None]]:
    ledger = read_table(location(str(root), FILE_VINTAGE))
    mine = ledger.filter(pl.col("program") == program).sort("sequence")
    return list(mine.select("parse_state", "release_event_id").iter_rows())


@pytest.fixture
def cli_root(tmp_path, monkeypatch) -> Path:
    """The capture root the commands run at."""
    monkeypatch.setenv("NFP_STORE_URI", str(tmp_path))
    return tmp_path


def test_backfill_seeds_each_named_program_once(cli_root) -> None:
    rows = _captured(cli_root)
    base = by_key(rows, CES_DATA)
    derive_vintage(
        cli_root, base, lambda text: text, observed_at=_et(10, 2, 11, 2)
    )  # a later run's
    first = runner.invoke(app, ["backfill", "--program", "jolts"])
    assert (first.exit_code, first.output.splitlines()) == (0, [SEEDED["jolts"]])
    assert set(stored_events(str(cli_root), "ces")) == set()
    second = runner.invoke(app, ["backfill"])
    assert second.exit_code == 0
    assert second.output.splitlines() == [
        SEEDED["ces"],
        "jolts: already seeded",
        SEEDED["bed"],
        SEEDED["qcew"],
    ]
    for program in REGISTRY:
        (event,) = stored_events(str(cli_root), program).values()
        assert event.release_kind == "seed"
        states = _states(cli_root, program)
        if program == "ces":
            assert states.pop() == ("pending", None)  # backfill commits the seed alone
        assert set(states) == {("parsed", event.release_event_id)}
    versions = _versions(cli_root)
    third = runner.invoke(app, ["backfill"])
    assert (third.exit_code, third.output.splitlines()) == (
        0,
        [f"{program}: already seeded" for program in REGISTRY],
    )
    assert _versions(cli_root) == versions  # a second run writes nothing


@pytest.mark.parametrize(
    "command", [["backfill", "--program", "ces"], ["reparse", "--program", "ces", "--pending"]]
)
def test_an_interrupted_seed_finishes_under_backfill_or_reparse(cli_root, monkeypatch, command):
    _captured(cli_root)

    def interrupted(*args: Any, **kwargs: Any) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(driver, "commit", interrupted)
    with pytest.raises(KeyboardInterrupt):
        seed(str(cli_root), "ces")
    monkeypatch.undo()
    monkeypatch.setenv("NFP_STORE_URI", str(cli_root))
    (event,) = stored_events(str(cli_root), "ces").values()
    assert _states(cli_root, "ces") == [
        ("parsed", event.release_event_id),  # ce.series
        ("parsed", event.release_event_id),  # ce.industry
        ("pending", event.release_event_id),  # the data file, bound before the crash
    ]
    result = runner.invoke(app, command)
    assert result.exit_code == 0
    assert result.output.splitlines() == ["ces: parsed 1, skipped 0, failed 0, held 0, halted 0"]
    assert _states(cli_root, "ces") == [("parsed", event.release_event_id)] * 3


def test_backfill_exits_1_when_a_seed_vintage_fails(cli_root, monkeypatch) -> None:
    rows = _captured(cli_root)

    def raising(*args: Any, **kwargs: Any) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(driver, "diff_vintage", raising)
    result = runner.invoke(app, ["backfill", "--program", "ces"])
    fvid = by_key(rows, CES_DATA)["file_vintage_id"]
    assert (result.exit_code, result.output.splitlines()) == (
        1,
        [
            "ces: parsed 2, skipped 0, failed 1, held 0, halted 0",
            f"  failed {CES_DATA} {fvid}: OSError: disk full",
        ],
    )


def test_backfill_reports_a_failed_seed_vintage_on_rerun_without_retrying_it(
    cli_root, monkeypatch
) -> None:
    rows = _captured(cli_root)

    def raising(*args: Any, **kwargs: Any) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(driver, "diff_vintage", raising)
    first = runner.invoke(app, ["backfill", "--program", "ces"])
    assert first.exit_code == 1
    fvid = by_key(rows, CES_DATA)["file_vintage_id"]
    versions = _versions(cli_root)
    second = runner.invoke(app, ["backfill", "--program", "ces"])
    assert (second.exit_code, second.output.splitlines()) == (
        1,
        [
            f"  failed {CES_DATA} {fvid}: OSError: disk full",
            "ces: seed failed; run reparse --program ces --failed",
        ],
    )
    assert _versions(cli_root) == versions  # the rerun retries nothing


def test_backfill_finishes_an_interrupted_seeds_pending_vintage_and_still_reports_a_failure(
    cli_root, monkeypatch
) -> None:
    _captured(cli_root)
    calls: list[str] = []

    def raising(root: str, vintage: Any, event: Any) -> Any:
        calls.append(vintage["file_vintage_id"])
        if len(calls) == 1:
            raise OSError("disk full")
        raise KeyboardInterrupt

    monkeypatch.setattr(driver, "diff_vintage", raising)
    with pytest.raises(KeyboardInterrupt):
        seed(str(cli_root), "qcew")
    monkeypatch.undo()
    monkeypatch.setenv("NFP_STORE_URI", str(cli_root))
    vintages = driver.observed_vintages(str(cli_root), "qcew")
    (failed,) = [v for v in vintages if v["parse_state"] == "failed"]
    (pending,) = [v for v in vintages if v["parse_state"] == "pending"]
    result = runner.invoke(app, ["backfill", "--program", "qcew"])
    assert (result.exit_code, result.output.splitlines()) == (
        1,
        [
            "qcew: parsed 1, skipped 0, failed 0, held 0, halted 0",
            f"  failed {failed['artifact_key']} {failed['file_vintage_id']}: OSError: disk full",
            "qcew: seed failed; run reparse --program qcew --failed",
        ],
    )
    vintages = driver.observed_vintages(str(cli_root), "qcew")
    assert {v["file_vintage_id"]: v["parse_state"] for v in vintages} == {
        failed["file_vintage_id"]: "failed",
        pending["file_vintage_id"]: "parsed",
    }


def test_backfill_cannot_start_at_a_root_with_no_capture_of_a_named_program(cli_root) -> None:
    rows = archived_store(cli_root)
    log_run(str(cli_root), [row for row in rows if row["program"] == "ces"])
    versions = _versions(cli_root)
    result = runner.invoke(app, ["backfill"])
    assert result.exit_code == 2
    assert "backfill: no capture of jolts, bed, qcew, so no seed" in result.stderr
    assert _versions(cli_root) == versions


def test_the_commands_cannot_start_at_a_root_that_is_not_a_capture_root(cli_root) -> None:
    for args in (["backfill"], ["reparse", "--program", "ces", "--pending"], ["gaps"]):
        result = runner.invoke(app, args)
        assert result.exit_code == 2
        assert f"{cli_root} is not a capture root" in result.stderr
    assert list(cli_root.iterdir()) == []


def test_reparse_parses_each_selection_with_its_exit_code(cli_root) -> None:
    rows = seeded_store(cli_root, [("ces", "empsit", _et(10, 2, 8, 30))])
    base = by_key(rows, CES_DATA)
    seeded = runner.invoke(app, ["reparse", "--program", "ces", "--pending"])
    assert (seeded.exit_code, seeded.output.splitlines()) == (0, [SEEDED["ces"]])
    again = runner.invoke(app, ["reparse", "--file-vintage", base["file_vintage_id"]])
    assert (again.exit_code, again.output.splitlines()) == (0, [SEEDED["ces"].replace("3", "1")])
    failing = derive_vintage(cli_root, base, _repeat(), observed_at=_et(10, 2, 11, 2))
    later = derive_vintage(cli_root, base, lambda text: text, observed_at=_et(10, 3, 11, 2))
    held = runner.invoke(app, ["reparse", "--program", "ces", "--pending"])
    assert (held.exit_code, held.output.splitlines()) == (
        1,
        [
            "ces: parsed 0, skipped 0, failed 1, held 1, halted 0",
            f"  failed {CES_DATA} {failing['file_vintage_id']}: key_uniqueness",
            f"  held {CES_DATA} {later['file_vintage_id']}",
        ],
    )
    all_failed = runner.invoke(app, ["reparse", "--program", "ces", "--failed"])
    assert all_failed.exit_code == 2  # its one selected vintage failed again
    assert all_failed.output.splitlines()[0] == (
        "ces: parsed 0, skipped 0, failed 1, held 0, halted 0"
    )
    assert [state for state, _ in _states(cli_root, "ces")[-2:]] == ["failed", "pending"]


@pytest.mark.parametrize(
    ("args", "message"),
    [
        ([], "give --file-vintage ID, or --program P with --pending or --failed"),
        (["--pending"], "give --file-vintage ID"),
        (["--program", "ces"], "give --file-vintage ID"),
        (["--program", "ces", "--pending", "--failed"], "give --file-vintage ID"),
        (["--program", "ces", "--file-vintage", "f" * 64], "give --file-vintage ID"),
        (["--program", "CES", "--pending"], "unknown program 'CES'"),
        (["--file-vintage", "f" * 64], f"no vintage {'f' * 64}"),
        (["--file-vintage", "calendar"], "vintage: calendar build|refresh parse those"),
        (["--file-vintage", "seed_input"], "is seed_input: bls-stats seed commits it"),
    ],
)
def test_reparse_refuses_before_any_write(cli_root, args, message) -> None:
    seeded_store(cli_root, [("ces", "empsit", _et(10, 2, 8, 30))])
    ledger = read_table(location(str(cli_root), FILE_VINTAGE))
    calendar = ledger.filter(pl.col("program") == "_calendar")["file_vintage_id"].item()
    archive = file_vintage_row(
        program="ces",
        artifact_key="ces/archive/ce.data.0.AllCESSeries.2019",
        url="https://example.invalid/ce.data.2019",
        wire_sha256="1" * 64,
        content_sha256="1" * 64,
        byte_size=1,
        content_encoding=None,
        http_last_modified=None,
        etag=None,
        sequence=9,
        first_observed_at=_et(9, 24, 12),
    )
    Ledger(str(cli_root)).append_file_vintage({**archive, "artifact_class": "seed_input"})
    named = {"calendar": calendar, "seed_input": archive["file_vintage_id"]}
    versions = _versions(cli_root)
    result = runner.invoke(app, ["reparse", *(named.get(arg, arg) for arg in args)])
    assert result.exit_code == 2
    assert message in result.stderr
    assert _versions(cli_root) == versions


def test_reparse_exits_2_for_a_program_with_no_seed_event(cli_root) -> None:
    _captured(cli_root)
    result = runner.invoke(app, ["reparse", "--program", "ces", "--pending"])
    assert (result.exit_code, result.output.splitlines()) == (
        2,
        ["ces: not seeded: its vintages stay pending"],
    )
    assert {state for state, _ in _states(cli_root, "ces")} == {"pending"}


def _status(program: str, day: date, status: str) -> dict[str, Any]:
    """An ingest-ledger row: `program`'s release of `day` with `status`."""
    reason = None if status == "captured" else f"{status} in the fixture"
    return ingest_row(
        program=program,
        release_date=day,
        ref_date=date(2026, 9, 12),
        status=status,
        reason=reason,
        scheduled_at=None,
        run_id="fixture",
        recorded_at=datetime(2026, 11, 20, tzinfo=UTC),
    )


def test_gaps_audits_the_releases_after_t0_against_the_events(cli_root) -> None:
    root = str(cli_root)
    log_run(root, archived_store(cli_root))
    write_releases(
        root,
        [
            ("ces", "empsit", _et(9, 4, 8, 30)),  # before T₀: not expected
            ("ces", "empsit", _et(10, 2, 8, 30)),  # covered
            ("ces", "empsit", _et(11, 6, 8, 30)),  # covered, bound late
            ("ces", "prebmk", _et(10, 9, 10)),
            ("jolts", "jolts", _et(10, 6, 10)),
            ("jolts", "jltst", _et(10, 20, 10)),  # never expected
            ("bed", "cewbd", _et(10, 21, 10)),
            ("bed", "cewbd", date(2026, 11, 18)),  # no time: never covered
            ("bed", "cewbd", _et(12, 2, 10)),  # after the audit instant
        ],
    )
    for program in ("ces", "jolts", "bed"):  # qcew has no seed event
        put_event(root, seed_of(root, program).event)
    on_time, late = _et(10, 2, 8, 30), _et(11, 8, 11)
    put_event(root, ReleaseEvent("ces", "routine", on_time, "scheduled", scheduled_at=on_time))
    put_event(
        root,
        ReleaseEvent(
            "ces",
            "routine",
            late,
            "observed",
            knowledge_time_flags=("late_artifact",),
            scheduled_at=_et(11, 6, 8, 30),
        ),
    )
    append_ingest_rows(
        root,
        [
            _status("ces", date(2026, 10, 9), "skipped"),
            _status("jolts", date(2026, 10, 6), "captured"),
            _status("bed", date(2026, 10, 21), "deferred"),
        ],
    )
    result = runner.invoke(app, ["gaps", "--as-of-date", "2026-11-30"])
    assert result.exit_code == 1  # jolts' captured release, and bed's with no status
    assert result.output.splitlines() == [
        "ces: expected 3, covered 2",
        "  uncovered prebmk 2026-10-09 (2026-10-09 10:00 EDT): skipped",
        "jolts: expected 1, covered 0",
        "  uncovered jolts 2026-10-06 (2026-10-06 10:00 EDT): captured",
        "bed: expected 2, covered 0",
        "  uncovered cewbd 2026-10-21 (2026-10-21 10:00 EDT): deferred",
        "  uncovered cewbd 2026-11-18 (no time): none",
        "qcew: not seeded",
    ]
    ces = ["gaps", "--program", "ces", "--as-of-date", "2026-11-30"]
    assert runner.invoke(app, ces).exit_code == 0  # its one uncovered release was skipped
    assert runner.invoke(app, [*ces, "--strict"]).exit_code == 1
    jolts = ["gaps", "--program", "jolts", "--as-of-date", "2026-11-30"]
    assert runner.invoke(app, jolts).exit_code == 1  # captured, yet no event covers it
    earlier = runner.invoke(app, ["gaps", "--program", "ces", "--as-of-date", "2026-10-02"])
    assert earlier.output.splitlines() == ["ces: expected 1, covered 1"]


@pytest.mark.parametrize(
    ("status", "code"),
    [("captured", 1), ("deferred", 0), ("missed", 0), ("skipped", 0), (None, 1)],  # STATUSES
)
def test_an_uncovered_release_fails_gaps_only_when_captured_or_unrecorded(
    cli_root, status, code
) -> None:
    root = str(cli_root)
    log_run(root, archived_store(cli_root))
    write_releases(root, [("jolts", "jolts", _et(10, 6, 10))])
    put_event(root, seed_of(root, "jolts").event)
    if status is not None:
        append_ingest_rows(root, [_status("jolts", date(2026, 10, 6), status)])
    audit = ["gaps", "--program", "jolts", "--as-of-date", "2026-10-31"]
    result = runner.invoke(app, audit)
    assert result.output.splitlines() == [
        "jolts: expected 1, covered 0",
        f"  uncovered jolts 2026-10-06 (2026-10-06 10:00 EDT): {status or 'none'}",
    ]
    assert result.exit_code == code
    assert runner.invoke(app, [*audit, "--strict"]).exit_code == 1  # any uncovered release


def test_gaps_exits_1_with_no_calendar_and_2_when_a_table_does_not_read(cli_root) -> None:
    root = str(cli_root)
    log_run(root, archived_store(cli_root))
    none = runner.invoke(app, ["gaps"])
    assert (none.exit_code, "no calendar" in none.stderr) == (1, True)
    write_releases(root, [("ces", "empsit", _et(10, 2, 8, 30))])
    log = cli_root / "ledger" / "release_event" / "_delta_log"
    log.mkdir(parents=True)
    (log / "00000000000000000000.json").write_text("not a delta log\n")
    broken = runner.invoke(app, ["gaps"])
    assert (broken.exit_code, "does not read" in broken.stderr) == (2, True)


def _revise(value: str) -> Edit:
    """A's M08 set to `value`, and A's M07 dropped, which the full-history file deletes."""

    def change(record: dict) -> dict | None:
        if record["series_id"] != A:
            return record
        if record["period"] == "M07":
            return None
        return {**record, "value": value} if record["period"] == "M08" else record

    return labstat(change)


@pytest.fixture
def revised(cli_root) -> Path:
    """A store with CES's seed parsed, then A's M08 revised and M07 deleted on 2026-10-02."""
    rows = seeded_store(cli_root, [("ces", "empsit", _et(10, 2, 8, 30))])
    assert parse(str(cli_root), "ces", "pending").exit_code == 0
    base = by_key(rows, CES_DATA)
    derive_vintage(cli_root, base, _revise("212.0"), observed_at=_et(10, 2, 11, 2))
    assert parse(str(cli_root), "ces", "pending").exit_code == 0
    return cli_root


def test_store_info_summarizes_each_program(cli_root) -> None:
    empty = runner.invoke(app, ["store", "info"])
    assert (empty.exit_code, empty.output.splitlines()) == (
        0,
        [f"{program}: (empty)" for program in REGISTRY],
    )


def test_store_info_counts_the_rows_keys_events_and_vintages(revised) -> None:
    result = runner.invoke(app, ["store", "info", "--program", "ces"])
    assert (result.exit_code, result.output.splitlines()) == (
        0,
        [
            "ces: 151 observation rows, 148 live keys",  # M07's tombstone is not live
            "  seed events 1: 2026-09-23 18:46 EDT to 2026-09-23 18:46 EDT",
            "  routine events 1: 2026-10-02 08:30 EDT to 2026-10-02 08:30 EDT",
            "  vintages: parsed 4",
        ],
    )
    jolts = runner.invoke(app, ["store", "info", "--program", "jolts"])
    assert jolts.output.splitlines() == [
        "jolts: 0 observation rows, 0 live keys",
        "  seed events 1: 2026-09-23 18:47 EDT to 2026-09-23 18:47 EDT",
        "  vintages: pending 5",
    ]


def test_store_query_reads_latest_as_of_and_every_print(revised, monkeypatch) -> None:
    monkeypatch.setenv("POLARS_FMT_MAX_ROWS", "-1")  # every row and column printed
    monkeypatch.setenv("POLARS_FMT_MAX_COLS", "-1")
    monkeypatch.setenv("POLARS_TABLE_WIDTH", "65535")
    query = ["store", "query", "--program", "ces", "--ref-date", "2026-08-12"]
    latest = runner.invoke(app, query)
    before = runner.invoke(app, [*query, "--as-of", "2026-10-01"])
    early = runner.invoke(app, [*query, "--as-of", "2026-09-01"])  # before T₀
    every = runner.invoke(app, [*query, "--all-vintages"])
    assert {r.exit_code for r in (latest, before, early, every)} == {0}
    assert [r.output.splitlines()[0][:11] for r in (latest, before, early, every)] == [
        "shape: (60,",
        "shape: (60,",
        "shape: (0, ",
        "shape: (61,",
    ]
    assert "212.0" in latest.output and "212.0" not in before.output
    same_day = runner.invoke(app, [*query, "--as-of", "2026-10-02"])  # read to the day's end
    assert "212.0" in same_day.output
    assert every.output.index(" first_print ") < every.output.index(" revised ")


@pytest.mark.parametrize(
    ("args", "code"),
    [
        (["--program", "jolts", "--ref-date", "2026-07-12"], 1),  # no log row
        (["--program", "ces", "--ref-date", "2026-8-12"], 2),
        (["--program", "ces", "--ref-date", "2026-08-12", "--as-of", "2026-10-1"], 2),
        (
            [
                "--program",
                "ces",
                "--ref-date",
                "2026-08-12",
                "--as-of",
                "2026-10-01",
                "--all-vintages",
            ],
            2,
        ),
    ],
)
def test_store_query_refuses_with_its_exit_codes(revised, args, code) -> None:
    assert runner.invoke(app, ["store", "query", *args]).exit_code == code


def test_store_maintain_compacts_every_table_and_vacuums_none(revised) -> None:
    root = revised
    held = sorted(log.parent.relative_to(root).as_posix() for log in root.rglob("_delta_log"))
    rows = {key: read_table(location(str(root), key)) for key in held}
    files = {key: set((root / key).rglob("*.parquet")) for key in held}
    result = runner.invoke(app, ["store", "maintain"])
    assert result.exit_code == 0
    assert sorted(result.output.splitlines()) == [f"{key}: compacted" for key in held]
    for key in held:
        table = read_table(location(str(root), key))
        assert table.sort(table.columns).equals(rows[key].sort(table.columns)), key
        assert set((root / key).rglob("*.parquet")) >= files[key], key  # nothing vacuumed
    partitions = read_table(location(str(root), FILE_VINTAGE))["program"].n_unique()
    assert len(DeltaTable(location(str(root), FILE_VINTAGE)).file_uris()) == partitions


def test_store_maintain_reports_a_table_that_fails_and_goes_on(revised) -> None:
    log = revised / "ledger" / "ingest_ledger" / "_delta_log"
    log.mkdir(parents=True)
    (log / "00000000000000000000.json").write_text("not a delta log\n")
    result = runner.invoke(app, ["store", "maintain"])
    assert result.exit_code == 1
    assert "ledger/ingest_ledger: failed: " in result.stderr
    assert "ledger/release_calendar: compacted" in result.stdout  # the next table still ran
