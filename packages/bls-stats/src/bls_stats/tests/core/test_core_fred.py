"""The producer's FRED client (merge spec M1), offline through `httpx.MockTransport`."""

import logging
from datetime import date

import httpx
import polars as pl
import pytest
from bls_stats.core.config import Settings, load_settings
from bls_stats.core.fred import FRED_BASE, fetch_fred_series, fred_json
from bls_stats.core.http import build_client

PAYLOAD = {
    "observations": [
        {"date": "2024-02-01", "value": "101.2"},
        {"date": "2024-01-01", "value": "100.5"},
        {"date": "2024-03-01", "value": "."},  # FRED's missing-value sentinel
        {"date": "2024-04-01", "value": "102.0"},
        {"date": "2024-05-01", "value": "invalid"},
    ]
}


def _fred(handler) -> httpx.Client:
    return build_client(
        Settings(contact_email="me@example.org"), transport=httpx.MockTransport(handler)
    )


def _empty(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json={"observations": []})


def test_fetch_parses_sorts_and_drops_missing_values() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=PAYLOAD)

    df = fetch_fred_series(
        "ICNSA", start_date="2024-01-01", api_key="fred-test-key", client=_fred(handler)
    )
    assert df.schema == {"ref_date": pl.Date, "value": pl.Float64}
    assert df["ref_date"].to_list() == [date(2024, 1, 1), date(2024, 2, 1), date(2024, 4, 1)]
    assert df["value"].to_list() == [100.5, 101.2, 102.0]
    request = seen[0]
    assert str(request.url).startswith(f"{FRED_BASE}/series/observations?")
    assert dict(request.url.params) == {
        "series_id": "ICNSA",
        "observation_start": "2024-01-01",
        "api_key": "fred-test-key",
        "file_type": "json",
    }
    assert request.headers["User-Agent"] == "bls-stats/0.1.0 (me@example.org)"  # httpx host


def test_no_observations_give_an_empty_frame() -> None:
    df = fetch_fred_series("EMPTY", api_key="k", client=_fred(_empty))
    assert df.height == 0
    assert df.schema == {"ref_date": pl.Date, "value": pl.Float64}


def test_the_key_falls_back_to_the_settings(monkeypatch) -> None:
    monkeypatch.setenv("FRED_API_KEY", "from-the-environment")
    keys: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        keys.append(request.url.params["api_key"])
        return _empty(request)

    fetch_fred_series("X", client=_fred(handler))
    assert keys == ["from-the-environment"]


def test_a_missing_key_raises(monkeypatch) -> None:
    monkeypatch.delenv("FRED_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="FRED_API_KEY"):
        fetch_fred_series("X", client=_fred(_empty))


def test_429_fails_fast_under_req_27() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(429)

    with pytest.raises(httpx.HTTPStatusError):
        fred_json(_fred(handler), "series", {"series_id": "X"}, api_key="k", sleep=lambda _s: None)
    assert len(calls) == 1


def test_5xx_retries_then_succeeds() -> None:
    calls: list[int] = []
    slept: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(503 if len(calls) < 3 else 200, json={"ok": True})

    payload = fred_json(
        _fred(handler), "series", {"series_id": "X"}, api_key="k", sleep=slept.append
    )
    assert payload == {"ok": True}
    assert slept == [2.0, 4.0]


def test_the_key_never_reaches_the_error_message() -> None:
    with pytest.raises(httpx.HTTPStatusError) as excinfo:
        fetch_fred_series(
            "X", api_key="fred-secret", client=_fred(lambda request: httpx.Response(400))
        )
    assert "fred-secret" not in str(excinfo.value)


def test_the_key_never_reaches_a_log(caplog) -> None:
    with caplog.at_level(logging.DEBUG):
        fetch_fred_series("X", api_key="fred-secret", client=_fred(_empty))
    assert "HTTP Request: GET" in caplog.text  # httpx's own line was captured
    assert "fred-secret" not in caplog.text


def test_an_own_client_is_built_and_closed(monkeypatch) -> None:
    built: list[httpx.Client] = []

    def fake_build_client(settings: Settings) -> httpx.Client:
        built.append(build_client(settings, transport=httpx.MockTransport(_empty)))
        return built[-1]

    monkeypatch.setattr("bls_stats.core.fred.build_client", fake_build_client)
    fetch_fred_series("X", api_key="k")
    assert len(built) == 1 and built[0].is_closed


@pytest.mark.network
def test_live_fred_series() -> None:
    if not load_settings().fred_api_key:
        pytest.skip("FRED_API_KEY not set")
    df = fetch_fred_series("JTSJOL", start_date="2024-01-01")
    assert df.height > 0
