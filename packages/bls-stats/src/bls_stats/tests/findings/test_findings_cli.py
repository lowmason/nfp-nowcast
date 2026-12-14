"""`bls-stats findings list|ack|resolve` (BLS Req 26; merge stages S2.1, S2.2b C10), at a
temporary store root."""

from datetime import UTC, datetime

import pytest
from bls_stats.cli import app
from bls_stats.findings.ledger import Finding, read_findings, record
from typer.testing import CliRunner

runner = CliRunner()
NOW = datetime(2026, 9, 24, 16, 0, tzinfo=UTC)


def _finding(program: str, subject: str) -> Finding:
    rule_id = "unknown_qcew_own_code" if program == "qcew" else "closed_vocabulary"
    return Finding(rule_id, "native commit", program, subject, f"{subject}: 1 row", NOW, "a" * 64)


@pytest.fixture
def root(monkeypatch, tmp_path) -> str:
    monkeypatch.setenv("NFP_STORE_URI", str(tmp_path / "store"))
    return str(tmp_path / "store")


def test_list_on_an_empty_root_prints_no_findings_and_creates_nothing(root, tmp_path) -> None:
    result = runner.invoke(app, ["findings", "list"])
    assert (result.exit_code, result.output) == (0, "no findings\n")
    assert list(tmp_path.iterdir()) == []


def test_list_filters_by_program_and_state(root) -> None:
    record(root, [_finding("qcew", "agglvl 11 own_code 4"), _finding("bed", "industry_code 1")])
    result = runner.invoke(app, ["findings", "list", "--program", "qcew", "--state", "open"])
    assert result.exit_code == 0
    header, line = result.output.splitlines()
    assert header.startswith("finding_id\tstate\t")
    assert line.split("\t")[1:5] == ["open", "warn", "unknown_qcew_own_code", "qcew"]
    empty = runner.invoke(app, ["findings", "list", "--state", "resolved"])
    assert (empty.exit_code, empty.output) == (0, "no findings\n")


def test_list_takes_the_global_program(root) -> None:  # a finding program, not a registry one
    finding = Finding("errata_fetch_failure", "scheduled", "_global", "errata feed", "failed", NOW)
    record(root, [finding])
    result = runner.invoke(app, ["findings", "list", "--program", "_global"])
    assert result.exit_code == 0
    assert result.output.splitlines()[1].split("\t")[3:5] == ["errata_fetch_failure", "_global"]


@pytest.mark.parametrize("option", [["--program", "nope"], ["--state", "closed"]])
def test_list_refuses_an_unknown_program_or_state(root, option) -> None:
    result = runner.invoke(app, ["findings", "list", *option])
    assert result.exit_code == 2
    assert "unknown" in result.output


def test_ack_changes_the_state_that_list_shows(root) -> None:
    finding = _finding("qcew", "agglvl 11 own_code 4")
    record(root, [finding])
    result = runner.invoke(app, ["findings", "ack", finding.finding_id, "--reason", "V8 pending"])
    assert (result.exit_code, result.output) == (0, f"acknowledged {finding.finding_id}\n")
    listed = runner.invoke(app, ["findings", "list", "--state", "acknowledged"])
    assert finding.finding_id in listed.output
    assert read_findings(root)["state_reason"].to_list() == ["V8 pending"]


@pytest.mark.parametrize(
    ("finding_id", "reason", "code"),
    [
        ("x' OR '1'='1", "why", 2),  # never reaches a Delta predicate
        ("abc", "why", 2),
        (None, " ", 2),
        ("b" * 64, "why", 1),  # well formed, but no such finding
    ],
)
def test_ack_refuses_and_writes_nothing(root, finding_id, reason, code) -> None:
    finding = _finding("qcew", "agglvl 11 own_code 4")
    record(root, [finding])
    result = runner.invoke(
        app, ["findings", "ack", finding_id or finding.finding_id, "--reason", reason]
    )
    assert result.exit_code == code
    assert read_findings(root)["state"].to_list() == ["open"]


def test_ack_on_an_empty_root_exits_1_and_creates_nothing(root, tmp_path) -> None:
    result = runner.invoke(app, ["findings", "ack", "c" * 64, "--reason", "why"])
    assert result.exit_code == 1
    assert list(tmp_path.iterdir()) == []


def test_ack_takes_a_reason_with_an_apostrophe(root) -> None:
    finding = _finding("qcew", "agglvl 11 own_code 4")
    record(root, [finding])
    result = runner.invoke(app, ["findings", "ack", finding.finding_id, "--reason", "BLS's fix"])
    assert result.exit_code == 0
    assert read_findings(root)["state_reason"].to_list() == ["BLS's fix"]


def test_resolve_moves_an_acknowledged_finding_and_ack_refuses_it_after(root) -> None:
    finding = _finding("qcew", "agglvl 11 own_code 4")
    record(root, [finding])
    acked = runner.invoke(app, ["findings", "ack", finding.finding_id, "--reason", "seen"])
    again = runner.invoke(app, ["findings", "ack", finding.finding_id, "--reason", "seen"])
    assert (acked.exit_code, again.exit_code) == (0, 1)  # a refused change exits 1
    assert "is acknowledged: only open becomes acknowledged" in again.stderr
    result = runner.invoke(app, ["findings", "resolve", finding.finding_id, "--reason", "fixed"])
    assert (result.exit_code, result.output) == (0, f"resolved {finding.finding_id}\n")
    assert read_findings(root)[["state", "state_reason"]].row(0) == ("resolved", "fixed")
    final = runner.invoke(app, ["findings", "resolve", finding.finding_id, "--reason", "again"])
    assert final.exit_code == 1
    assert read_findings(root)["state_reason"].to_list() == ["fixed"]


@pytest.mark.parametrize(
    ("finding_id", "reason", "code"),
    [("abc", "why", 2), (None, " ", 2), ("b" * 64, "why", 1)],
)
def test_resolve_refuses_and_writes_nothing(root, finding_id, reason, code) -> None:
    finding = _finding("qcew", "agglvl 11 own_code 4")
    record(root, [finding])
    result = runner.invoke(
        app, ["findings", "resolve", finding_id or finding.finding_id, "--reason", reason]
    )
    assert result.exit_code == code
    assert read_findings(root)["state"].to_list() == ["open"]
