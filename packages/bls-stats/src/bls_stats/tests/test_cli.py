import pytest
from bls_stats.cli import app
from typer.testing import CliRunner

runner = CliRunner()


def test_help_lists_all_commands() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    commands = ("sweep", "backfill", "reparse", "ingest", "calendar", "gaps", "store", "findings")
    for cmd in (*commands, "doctor"):
        assert cmd in result.output
    assert "metadata" not in result.output  # Req 26: removed (Req 2)


def test_ingest_exit_code_propagates(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("NFP_STORE_URI", str(tmp_path / "store"))
    monkeypatch.setattr("bls_stats.capture.ingest.run_ingest", lambda settings, programs: 1)
    result = runner.invoke(app, ["ingest"])
    assert result.exit_code == 1


def test_ingest_takes_no_dry_run() -> None:  # stage S1.3b C9, C12 (owner #7)
    result = runner.invoke(app, ["ingest", "--dry-run"])
    assert result.exit_code == 2
    assert "No such option" in result.output


def test_ingest_runs_at_a_capture_root_and_program_narrows_the_poll(monkeypatch, tmp_path) -> None:
    """Stage S1.3b C11, C12: the capture root is ingest's now; `--program` narrows the poll."""
    root = tmp_path / "store"
    (root / "ledger").mkdir(parents=True)
    monkeypatch.setenv("NFP_STORE_URI", str(root))
    seen = []
    monkeypatch.setattr(
        "bls_stats.capture.ingest.run_ingest",
        lambda settings, programs: seen.append((settings.store_uri, programs)) or 0,
    )
    assert runner.invoke(app, ["ingest", "--program", "jolts"]).exit_code == 0
    assert runner.invoke(app, ["ingest"]).exit_code == 0
    assert seen == [(str(root), ["jolts"]), (str(root), None)]


def test_bad_log_level_falls_back_to_info(monkeypatch, tmp_path) -> None:  # C-23
    import logging

    from bls_stats.cli import _setup

    monkeypatch.setenv("NFP_STORE_URI", str(tmp_path / "store"))
    monkeypatch.setenv("BLS_LOG_LEVEL", "verbose")  # not a real level
    logging.getLogger().handlers.clear()
    logging.getLogger().setLevel(logging.WARNING)  # a distinct starting level
    _setup()
    assert logging.getLogger().level == logging.INFO  # fell back to INFO, not left at WARNING


def test_gaps_unknown_program_exits_two(monkeypatch, tmp_path) -> None:  # C-1 (whole-branch review)
    monkeypatch.setenv("NFP_STORE_URI", str(tmp_path / "store"))
    result = runner.invoke(app, ["gaps", "--program", "CES"])  # uppercase typo
    assert result.exit_code == 2
    assert "unknown program" in result.output


def test_gaps_bad_as_of_date_exits_two(monkeypatch, tmp_path) -> None:  # C-8 (gaps --as-of-date)
    monkeypatch.setenv("NFP_STORE_URI", str(tmp_path / "store"))
    result = runner.invoke(app, ["gaps", "--program", "ces", "--as-of-date", "2026-3-12"])
    assert result.exit_code == 2
    assert "invalid date" in result.output


def test_ingest_unknown_program_exits_two(monkeypatch, tmp_path) -> None:  # C-4
    monkeypatch.setenv("NFP_STORE_URI", str(tmp_path / "store"))
    result = runner.invoke(app, ["ingest", "--program", "CES"])  # uppercase typo
    assert result.exit_code == 2
    assert "unknown program" in result.output


def test_programs_matches_registry() -> None:  # C-9
    from bls_stats.cli import PROGRAMS
    from bls_stats.registry import REGISTRY

    assert PROGRAMS == list(REGISTRY)


def test_store_query_bad_ref_date_exits_two(monkeypatch, tmp_path) -> None:  # C-8
    monkeypatch.setenv("NFP_STORE_URI", str(tmp_path / "store"))
    result = runner.invoke(app, ["store", "query", "--program", "ces", "--ref-date", "2026-3-12"])
    assert result.exit_code == 2
    assert "invalid date" in result.output


def test_doctor_exits_zero_on_warnings_only(monkeypatch, tmp_path) -> None:  # C-6
    from bls_stats.storage.doctor import CheckResult

    monkeypatch.setenv("NFP_STORE_URI", str(tmp_path / "store"))  # local: warn, not fail
    monkeypatch.setattr(
        "bls_stats.storage.doctor.check_conditional_put",
        lambda s: CheckResult("conditional_put", True, "skipped: local store"),
    )
    monkeypatch.setattr(
        "bls_stats.storage.doctor.check_bls",
        lambda s: CheckResult("bls", True, "HTTP 200"),
    )
    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 0  # only warnings, no hard failures


def test_metadata_command_is_removed() -> None:  # Req 2; Req 26 (Removed)
    result = runner.invoke(app, ["metadata", "--help"])
    assert result.exit_code == 2
    assert "No such command" in result.output


def test_entry_callback_loads_the_repository_env(monkeypatch, tmp_path) -> None:
    """P10: the CLI callback loads <NFP_BASE_DIR>/.env once; settings then read os.environ."""
    (tmp_path / ".env").write_text(f"NFP_STORE_URI={tmp_path / 'from-env-file'}\n")
    monkeypatch.setenv("NFP_BASE_DIR", str(tmp_path))
    monkeypatch.delenv("NFP_STORE_URI", raising=False)  # teardown restores the prior state
    seen = {}

    def fake_run_ingest(settings, programs):
        seen["store_uri"] = settings.store_uri
        return 0

    monkeypatch.setattr("bls_stats.capture.ingest.run_ingest", fake_run_ingest)
    result = runner.invoke(app, ["ingest"])
    assert result.exit_code == 0
    assert seen["store_uri"] == str(tmp_path / "from-env-file")


def test_doctor_marks_a_failed_check_with_a_cross(monkeypatch, tmp_path) -> None:  # S1.3 C11
    from bls_stats.storage.doctor import CheckResult

    monkeypatch.setenv("NFP_STORE_URI", str(tmp_path / "store"))
    monkeypatch.setattr(
        "bls_stats.storage.doctor.check_bls",
        lambda s: CheckResult("bls", False, "HTTP 503", warn=True),  # failed, and flagged
    )
    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 1
    assert "✗ bls: HTTP 503" in result.stdout


def test_calendar_show_prints_the_resolved_rows_in_eastern_time(monkeypatch, tmp_path) -> None:
    """Stage S1.3b C12: the resolved calendar, `scheduled_at` in ET, with its sources."""
    import hashlib
    from datetime import UTC, date, datetime

    from bls_stats.capture.calendar import calendar_rows, write_calendar
    from bls_stats.capture.ledger import Ledger, file_vintage_row
    from bls_stats.releases.calendar import CalendarRow

    root = str(tmp_path / "store")
    at = datetime(2026, 9, 24, 15, 0, tzinfo=UTC)
    vintage = file_vintage_row(
        program="_calendar",
        artifact_key="_calendar/schedule/news_release/empsit.htm",
        url="https://www.bls.gov/schedule/news_release/empsit.htm",
        wire_sha256=hashlib.sha256(b"page").hexdigest(),
        content_sha256=hashlib.sha256(b"page").hexdigest(),
        byte_size=4,
        content_encoding=None,
        http_last_modified=None,
        etag=None,
        sequence=1,
        first_observed_at=at,
    )
    Ledger(root).append_file_vintage(vintage)
    released = datetime(2026, 10, 2, 12, 30, tzinfo=UTC)
    rows = [
        CalendarRow("ces", "empsit", date(2026, 9, 12), date(2026, 10, 2), released),
        CalendarRow("jolts", "jolts", date(2026, 8, 31), date(2026, 9, 29), None),
    ]
    write_calendar(
        root,
        calendar_rows(
            rows,
            source="schedule",
            artifact_key=vintage["artifact_key"],
            file_vintage_id=vintage["file_vintage_id"],
            first_observed_at=at,
        ),
    )
    monkeypatch.setenv("NFP_STORE_URI", root)
    result = runner.invoke(app, ["calendar", "show", "--program", "ces"])
    assert result.exit_code == 0
    assert result.stdout.splitlines()[1:] == [
        "2026-10-02    empsit       2026-09-12  2026-10-02 08:30 EDT  -           schedule"
    ]


def test_calendar_show_exits_1_with_no_table(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("NFP_STORE_URI", str(tmp_path / "store"))
    result = runner.invoke(app, ["calendar", "show", "--program", "ces"])
    assert result.exit_code == 1
    assert "no calendar" in result.stderr


@pytest.mark.parametrize("mode", ["build", "refresh"])
def test_the_calendar_commands_run_at_a_capture_root(monkeypatch, tmp_path, mode) -> None:
    """Stage S1.3b C11: the capture root is now theirs, and each exits with its run's code."""
    root = tmp_path / "store"
    (root / "ledger").mkdir(parents=True)
    monkeypatch.setenv("NFP_STORE_URI", str(root))
    seen = []

    def run_calendar(settings, run_mode) -> int:
        seen.append((settings.store_uri, run_mode))
        return 1

    monkeypatch.setattr("bls_stats.capture.calendar.run_calendar", run_calendar)
    result = runner.invoke(app, ["calendar", mode])
    assert result.exit_code == 1 and seen == [(str(root), mode)]
