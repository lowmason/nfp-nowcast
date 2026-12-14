"""The producer's ALFRED client (merge spec M1, M8), offline through `httpx.MockTransport`."""

import datetime as dt

import httpx
import polars as pl
import pytest
from bls_stats.core.alfred import (
    COVERED_SERIES,
    _matrix_from_observations,
    fetch_vintage_matrix,
    get_vintage_dates,
    resolve_series_id,
    verify_ces_series,
)
from bls_stats.core.config import Settings, load_settings
from bls_stats.core.http import build_client

# The 60 series nfp_download.alfred resolved, re-keyed by BLS series ID (verified in Task 6).
EXPECTED_ALFRED_IDS = {
    "CES0000000001": "PAYEMS",
    "CES0500000001": "USPRIV",
    "CES0600000001": "USGOOD",
    "CES0800000001": "CES0800000001",
    "CES1000000001": "USMINE",
    "CES2000000001": "USCONS",
    "CES3000000001": "MANEMP",
    "CES4000000001": "USTPU",
    "CES5000000001": "USINFO",
    "CES5500000001": "USFIRE",
    "CES6000000001": "USPBS",
    "CES6500000001": "USEHS",
    "CES7000000001": "USLAH",
    "CES8000000001": "USSERV",
    "CES1021000001": "CES1021000001",
    "CES4422000001": "CES4422000001",
    "CES3100000001": "DMANEMP",
    "CES3200000001": "NDMANEMP",
    "CES4142000001": "USWTRADE",
    "CES4200000001": "USTRADE",
    "CES4300000001": "CES4300000001",
    "CES5552000001": "CES5552000001",
    "CES5553000001": "CES5553000001",
    "CES6054000001": "CES6054000001",
    "CES6055000001": "CES6055000001",
    "CES6056000001": "CES6056000001",
    "CES6561000001": "CES6561000001",
    "CES6562000001": "CES6562000001",
    "CES7071000001": "CES7071000001",
    "CES7072000001": "CES7072000001",
    "CEU0000000001": "PAYNSA",
    "CEU0500000001": "CEU0500000001",
    "CEU0600000001": "CEU0600000001",
    "CEU0800000001": "CEU0800000001",
    "CEU1000000001": "CEU1000000001",
    "CEU2000000001": "CEU2000000001",
    "CEU3000000001": "CEU3000000001",
    "CEU4000000001": "CEU4000000001",
    "CEU5000000001": "CEU5000000001",
    "CEU5500000001": "CEU5500000001",
    "CEU6000000001": "CEU6000000001",
    "CEU6500000001": "CEU6500000001",
    "CEU7000000001": "CEU7000000001",
    "CEU8000000001": "CEU8000000001",
    "CEU1021000001": "CEU1021000001",
    "CEU4422000001": "CEU4422000001",
    "CEU3100000001": "CEU3100000001",
    "CEU3200000001": "CEU3200000001",
    "CEU4142000001": "CEU4142000001",
    "CEU4200000001": "CEU4200000001",
    "CEU4300000001": "CEU4300000001",
    "CEU5552000001": "CEU5552000001",
    "CEU5553000001": "CEU5553000001",
    "CEU6054000001": "CEU6054000001",
    "CEU6055000001": "CEU6055000001",
    "CEU6056000001": "CEU6056000001",
    "CEU6561000001": "CEU6561000001",
    "CEU6562000001": "CEU6562000001",
    "CEU7071000001": "CEU7071000001",
    "CEU7072000001": "CEU7072000001",
}


def _alfred(handler) -> httpx.Client:
    return build_client(Settings(), transport=httpx.MockTransport(handler))


def test_resolution_covers_the_60_national_series_alias_first() -> None:
    assert len(EXPECTED_ALFRED_IDS) == 60
    assert COVERED_SERIES == set(EXPECTED_ALFRED_IDS)
    assert {sid: resolve_series_id(sid) for sid in COVERED_SERIES} == EXPECTED_ALFRED_IDS


def test_wholesale_and_retail_keep_their_ces_codes() -> None:
    """M7's clash: in the consumer's codes 42 is wholesale; in CES, 42000000 is retail."""
    assert resolve_series_id("CES4142000001") == "USWTRADE"
    assert resolve_series_id("CES4200000001") == "USTRADE"


@pytest.mark.parametrize("series_id", ["CES0000000003", "CES1011330001", "JTS000000000000000JOL"])
def test_an_uncovered_series_raises(series_id) -> None:
    with pytest.raises(KeyError):
        resolve_series_id(series_id)


def test_the_matrix_parses_wide_vintage_columns() -> None:
    observations = [
        {"date": "2026-02-01", "PAYEMS_20260306": "159000", "PAYEMS_20260403": "159050"},
        {"date": "2026-03-01", "PAYEMS_20260306": ".", "PAYEMS_20260403": "159200"},
    ]
    long = _matrix_from_observations(observations)
    assert long.columns == ["ref_date", "vintage_date", "value"]
    assert long.height == 3  # the "." cell is dropped
    feb = long.filter(pl.col("ref_date") == pl.date(2026, 2, 1)).sort("vintage_date")
    assert feb["vintage_date"].to_list() == [dt.date(2026, 3, 6), dt.date(2026, 4, 3)]
    assert feb["value"].to_list() == [159000.0, 159050.0]


def test_vintage_dates_are_filtered_from_start() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(
            200, json={"vintage_dates": ["2025-12-05", "2026-01-09", "2026-02-06"]}
        )

    dates = get_vintage_dates(_alfred(handler), "PAYEMS", api_key="k", start="2026-01-01")
    assert dates == ["2026-01-09", "2026-02-06"]
    assert seen[0].url.path == "/fred/series/vintagedates"
    assert seen[0].url.params["series_id"] == "PAYEMS"


def test_the_vintage_matrix_is_fetched_in_chunks() -> None:
    requested: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["output_type"] == "2"
        dates = request.url.params["vintage_dates"].split(",")
        requested.append(request.url.params["vintage_dates"])
        row = {"date": "2026-01-01"} | {f"PAYEMS_{d.replace('-', '')}": "158900" for d in dates}
        return httpx.Response(200, json={"observations": [row]})

    matrix = fetch_vintage_matrix(
        _alfred(handler),
        "PAYEMS",
        api_key="k",
        vintage_dates=["2026-02-06", "2026-03-06", "2026-04-03"],
        observation_start="2026-01-01",
        chunk_size=2,
    )
    assert requested == ["2026-02-06,2026-03-06", "2026-04-03"]
    assert matrix.height == 3
    assert matrix["vintage_date"].to_list() == [
        dt.date(2026, 2, 6),
        dt.date(2026, 3, 6),
        dt.date(2026, 4, 3),
    ]


def test_a_vintage_matrix_with_no_observations_is_empty() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"observations": []})

    matrix = fetch_vintage_matrix(
        _alfred(handler),
        "PAYEMS",
        api_key="k",
        vintage_dates=["2026-02-06"],
        observation_start="2026-01-01",
    )
    assert matrix.height == 0
    assert matrix.schema == {"ref_date": pl.Date, "vintage_date": pl.Date, "value": pl.Float64}


def test_verify_ces_series_checks_seasonality_and_concept() -> None:
    metadata = {
        "PAYEMS": ("All Employees, Total Nonfarm", "SA"),
        "CES0800000001": ("All Employees, Other Services", "SA"),  # the USSERV mis-map
        "PAYNSA": ("All Employees, Total Nonfarm", "SA"),  # the wrong seasonal adjustment
    }

    def handler(request: httpx.Request) -> httpx.Response:
        title, seasonal = metadata[request.url.params["series_id"]]
        return httpx.Response(
            200, json={"seriess": [{"title": title, "seasonal_adjustment_short": seasonal}]}
        )

    client = _alfred(handler)
    assert verify_ces_series(client, "CES0000000001", api_key="k") == (
        "All Employees, Total Nonfarm",
        True,
    )
    assert verify_ces_series(client, "CES0800000001", api_key="k")[1] is False
    assert verify_ces_series(client, "CEU0000000001", api_key="k")[1] is False


@pytest.mark.network
def test_live_payems_resolves_and_fetches() -> None:
    key = load_settings().fred_api_key
    if not key:
        pytest.skip("FRED_API_KEY not set")
    client = build_client(load_settings())
    try:
        title, ok = verify_ces_series(client, "CES0000000001", api_key=key)
        assert ok and "Total Nonfarm" in title
        dates = get_vintage_dates(client, "PAYEMS", api_key=key, start="2026-01-01")
        assert dates and all(d >= "2026-01-01" for d in dates)
    finally:
        client.close()
