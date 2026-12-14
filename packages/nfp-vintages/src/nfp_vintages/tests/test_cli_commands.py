"""The nfp-vintages command set after stage S0 (specs/bls-stats-merge.md M3)."""

from __future__ import annotations

import pytest
from nfp_vintages.__main__ import app
from typer.testing import CliRunner

runner = CliRunner()


def test_help_lists_the_consumer_commands():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    for command in ("snapshot", "status", "indicators"):
        assert command in result.output


@pytest.mark.parametrize("retired", ["update", "watch"])
def test_forward_capture_commands_are_gone(retired):
    assert runner.invoke(app, [retired]).exit_code == 2


def test_indicators_refreshes_the_fred_store(monkeypatch):
    calls = []

    def fake_download_indicators():
        calls.append(True)
        return {"claims": 3, "jolts": 4}

    monkeypatch.setattr("nfp_ingest.indicators.download_indicators", fake_download_indicators)
    result = runner.invoke(app, ["indicators"])
    assert result.exit_code == 0
    assert calls == [True]
    assert "7 rows across 2 series" in result.output


def test_indicators_failure_exits_one(monkeypatch):
    def boom():
        raise RuntimeError("FRED unavailable")

    monkeypatch.setattr("nfp_ingest.indicators.download_indicators", boom)
    assert runner.invoke(app, ["indicators"]).exit_code == 1


def test_indicators_takes_no_options():
    assert runner.invoke(app, ["indicators", "--only", "claims"]).exit_code == 2


def test_status_defaults_to_the_bridge_named_in_the_repository_env(monkeypatch, tmp_path):
    """The entry callback loads <NFP_BASE_DIR>/.env; status then reads that bridge."""
    from nfp_ingest.vintage_store import append_to_vintage_store
    from nfp_vintages.tests._fixtures import make_ces_rows

    bridge = tmp_path / "bridge"
    append_to_vintage_store(
        make_ces_rows(ref_month="2025-09-01", vintage="2025-11-20"), store_path=bridge
    )
    (tmp_path / ".env").write_text(f"NFP_LEGACY_STORE_URI={bridge}\n")
    monkeypatch.setenv("NFP_BASE_DIR", str(tmp_path))
    # setenv first so monkeypatch records the prior state: delenv on an absent variable records
    # nothing, and the callback's load_dotenv would then leak the bridge into later tests.
    monkeypatch.setenv("NFP_LEGACY_STORE_URI", "")
    monkeypatch.delenv("NFP_LEGACY_STORE_URI")
    result = runner.invoke(app, ["status", "--as-of", "2026-01-12"])
    assert result.exit_code == 0, result.output
    assert f"store: {bridge}" in result.output
