"""FRED API client (`specs/bls-stats-merge.md` M1): one series' observations as a frame.

The producer's HTTP core hosts the FRED and ALFRED clients (M1, P12). The FRED API is not
`www.bls.gov`, so its requests take httpx's own transport with the descriptive User-Agent,
under the package-wide retry policy (Req 27): a 4xx, 429 included, fails fast, and a 5xx or a
transport error retries with backoff. The key travels as FRED's `api_key` query parameter,
which `core.http` redacts from its own log lines and error messages and from httpx's request
log line.

`nfp-ingest`'s indicator refresh imports `fetch_fred_series` from here at stage S5.6, when the
`nfp-download` copy retires; until then that copy stays in use.
"""

from __future__ import annotations

import logging
import time as _time
from collections.abc import Callable, Mapping
from typing import Any

import httpx
import polars as pl

from bls_stats.core.config import load_settings
from bls_stats.core.http import build_client, get

log = logging.getLogger(__name__)

FRED_BASE = "https://api.stlouisfed.org/fred"
"""Root of the FRED API. ALFRED's real-time endpoints live under it too."""

SERIES_SCHEMA: dict[str, pl.DataType] = {"ref_date": pl.Date, "value": pl.Float64}
"""Schema of `fetch_fred_series`'s frame."""


def fred_json(
    client: httpx.Client,
    path: str,
    params: Mapping[str, str | int],
    *,
    api_key: str,
    sleep: Callable[[float], None] = _time.sleep,
) -> dict[str, Any]:
    """GET one FRED JSON endpoint under the package retry policy.

    Args:
        client: The shared client (`core.http.build_client`).
        path: Endpoint path under `FRED_BASE`, e.g. `"series/observations"`.
        params: Query parameters. `api_key` and `file_type=json` are added.
        api_key: FRED API key.
        sleep: Injected sleep for the retry backoff.

    Returns:
        The decoded JSON payload.

    Raises:
        httpx.HTTPStatusError: A 4xx (429 included) at once, or a 5xx that outlasted the
            retries; its message names the URL with `api_key` redacted.
        httpx.TransportError: A transport failure that outlasted the retries.
    """
    resp = get(
        client,
        f"{FRED_BASE}/{path}",
        params={**params, "api_key": api_key, "file_type": "json"},
        sleep=sleep,
    )
    return resp.json()


def fetch_fred_series(
    series_id: str,
    *,
    start_date: str = "2000-01-01",
    api_key: str | None = None,
    client: httpx.Client | None = None,
) -> pl.DataFrame:
    """Fetch one FRED series as `(ref_date, value)`.

    Args:
        series_id: FRED series identifier, e.g. `"ICNSA"` or `"JTSJOL"`.
        start_date: First observation date, `YYYY-MM-DD`.
        api_key: FRED API key. `None` reads `FRED_API_KEY` through `load_settings`.
        client: A shared client. `None` builds one with `build_client` and closes it after.

    Returns:
        `SERIES_SCHEMA` rows sorted by date. FRED's `"."` missing sentinel and unparseable
        values are dropped, and no observations give an empty frame.

    Raises:
        RuntimeError: No key was passed and `FRED_API_KEY` is unset.
        httpx.HTTPError: The request failed (see `fred_json`).
    """
    settings = load_settings()
    key = api_key or settings.fred_api_key
    if not key:
        raise RuntimeError("FRED_API_KEY is required. Set it in the environment or pass api_key=.")
    http = client if client is not None else build_client(settings)
    try:
        payload = fred_json(
            http,
            "series/observations",
            {"series_id": series_id, "observation_start": start_date},
            api_key=key,
        )
    finally:
        if client is None:
            http.close()
    observations = payload.get("observations", [])
    if not observations:
        log.warning("no observations returned for %s", series_id)
    return _observations_frame(observations)


def _observations_frame(observations: list[dict[str, Any]]) -> pl.DataFrame:
    """FRED observations as `SERIES_SCHEMA` rows, the `"."` sentinel and junk values dropped."""
    rows = []
    for obs in observations:
        raw = obs.get("value", ".")
        if raw == ".":
            continue
        try:
            value = float(raw)
        except (TypeError, ValueError):
            continue
        rows.append({"ref_date": obs["date"], "value": value})
    if not rows:
        return pl.DataFrame(schema=SERIES_SCHEMA)
    return (
        pl.DataFrame(rows).with_columns(pl.col("ref_date").str.to_date("%Y-%m-%d")).sort("ref_date")
    )
