"""ALFRED real-time vintages of national CES series (`specs/bls-stats-merge.md` M1, M8).

ALFRED is FRED's real-time archive: every vintage of a series as it was published. The seed
path's ALFRED source (M8, stage S3) reads it for national CES series from the release after the
last `cesvinall` vintage to the next benchmark. This module is the transport side: series
resolution and the fetch primitives. The extraction rule (ordinals 0 to 2, the 70-day
first-appearance bound) lands with the seed path.

**Resolution is alias-first and title-verified (M8)**, keyed by the producer's own BLS series
IDs (owner decision, 2026-09-23; M7 keeps the consumer's 2-digit industry codes out of the
producer). ALFRED has no systematic `CES…01` archive for the seasonally adjusted aggregates, so
they resolve to FRED's aliases (`PAYEMS`, `USPRIV`, `MANEMP`, …). The not seasonally adjusted
series resolve to their own `CEU…01` IDs, except total nonfarm (`PAYNSA`). A resolved series is
accepted only when FRED's `/series` metadata matches its seasonal adjustment and its title names
the expected concept. That guard caught a `USSERV` (other services) mis-map to domain 08 when
the tables were designed; the IDs were verified live on 2026-06-27/28
(`specs/completed/alfred_ces_vintages.md`).
"""

from __future__ import annotations

import httpx
import polars as pl

from bls_stats.core.fred import fred_json
from bls_stats.core.series_id import decode

EXPECTED_TITLE_SUBSTR: dict[str, str] = {
    "00000000": "Total Nonfarm",
    "05000000": "Total Private",
    "06000000": "Goods-Producing",
    "08000000": "Private Service-Providing",
    "10000000": "Mining and Logging",
    "20000000": "Construction",
    "30000000": "Manufacturing",
    "40000000": "Trade, Transportation",
    "50000000": "Information",
    "55000000": "Financial Activities",
    "60000000": "Professional and Business",
    "65000000": "Education and Health",
    "70000000": "Leisure and Hospitality",
    "80000000": "Other Services",
    "10210000": "Mining",
    "44220000": "Utilities",
    "31000000": "Durable Goods",
    "32000000": "Nondurable Goods",
    "41420000": "Wholesale Trade",
    "42000000": "Retail Trade",
    "43000000": "Transportation and Warehousing",
    "55520000": "Finance and Insurance",
    "55530000": "Real Estate",
    "60540000": "Professional, Scientific",
    "60550000": "Management of Companies",
    "60560000": "Administrative",
    "65610000": "Educational Services",
    "65620000": "Health Care",
    "70710000": "Arts, Entertainment",
    "70720000": "Accommodation and Food",
}
"""CES industry code (8 digits: supersector then industry) → a substring FRED's `/series`
title must contain. Its keys are the 30 national industries ALFRED resolution covers."""

ALFRED_ALIASES: dict[str, str] = {
    "CES0000000001": "PAYEMS",
    "CES0500000001": "USPRIV",
    "CES0600000001": "USGOOD",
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
    "CES3100000001": "DMANEMP",
    "CES3200000001": "NDMANEMP",
    "CES4142000001": "USWTRADE",
    "CES4200000001": "USTRADE",
    "CEU0000000001": "PAYNSA",
}
"""BLS series ID → the FRED alias ALFRED archives it under. Every other covered series is
archived under its own BLS ID."""

COVERED_SERIES: frozenset[str] = frozenset(
    f"CE{seasonal}{code}01" for code in EXPECTED_TITLE_SUBSTR for seasonal in "SU"
)
"""The 60 BLS series IDs ALFRED resolution covers: the all-employee level (data type `01`),
seasonally adjusted (`S`) and not (`U`), of each industry in `EXPECTED_TITLE_SUBSTR`."""

VINTAGE_MATRIX_SCHEMA: dict[str, pl.DataType] = {
    "ref_date": pl.Date,
    "vintage_date": pl.Date,
    "value": pl.Float64,
}
"""Schema of `fetch_vintage_matrix`'s long frame: one row per (reference month, vintage)."""


def resolve_series_id(series_id: str) -> str:
    """The ALFRED series ID for a covered BLS series ID: its alias, else the ID itself.

    Args:
        series_id: A BLS CES series ID, e.g. `"CES0000000001"`.

    Returns:
        The ALFRED ID, e.g. `"PAYEMS"`, or `series_id` itself when ALFRED archives it so.

    Raises:
        KeyError: `series_id` is not in `COVERED_SERIES`.
    """
    if series_id not in COVERED_SERIES:
        raise KeyError(series_id)
    return ALFRED_ALIASES.get(series_id, series_id)


def get_vintage_dates(
    client: httpx.Client, alfred_id: str, *, api_key: str, start: str | None = None
) -> list[str]:
    """ALFRED's vintage dates for one series, optionally from `start` on.

    Args:
        client: The shared client (`core.http.build_client`).
        alfred_id: An ALFRED series ID, e.g. from `resolve_series_id`.
        api_key: FRED API key.
        start: If given, keep vintage dates on or after it (`YYYY-MM-DD`).

    Returns:
        Vintage dates as `YYYY-MM-DD` strings, in ALFRED's order.
    """
    payload = fred_json(client, "series/vintagedates", {"series_id": alfred_id}, api_key=api_key)
    return [v for v in payload.get("vintage_dates", []) if start is None or v >= start]


def fetch_vintage_matrix(
    client: httpx.Client,
    alfred_id: str,
    *,
    api_key: str,
    vintage_dates: list[str],
    observation_start: str,
    chunk_size: int = 100,
) -> pl.DataFrame:
    """Every requested vintage of one series, as a long frame.

    Requests `output_type=2` observations `chunk_size` vintage dates at a time (the API caps a
    request's size) and concatenates the chunks.

    Args:
        client: The shared client (`core.http.build_client`).
        alfred_id: An ALFRED series ID.
        api_key: FRED API key.
        vintage_dates: The vintage dates to request, `YYYY-MM-DD`.
        observation_start: The earliest reference date, `YYYY-MM-DD`.
        chunk_size: Vintage dates per request.

    Returns:
        `VINTAGE_MATRIX_SCHEMA` rows; empty when no vintage holds an observation.
    """
    frames: list[pl.DataFrame] = []
    for i in range(0, len(vintage_dates), chunk_size):
        payload = fred_json(
            client,
            "series/observations",
            {
                "series_id": alfred_id,
                "output_type": 2,
                "vintage_dates": ",".join(vintage_dates[i : i + chunk_size]),
                "observation_start": observation_start,
            },
            api_key=api_key,
        )
        observations = payload.get("observations", [])
        if observations:
            frames.append(_matrix_from_observations(observations))
    if not frames:
        return pl.DataFrame(schema=VINTAGE_MATRIX_SCHEMA)
    return pl.concat(frames, how="vertical")


def verify_series_concept(
    client: httpx.Client, alfred_id: str, *, api_key: str, sa: bool
) -> tuple[str, bool]:
    """FRED's `/series` title for one series, and whether its seasonal adjustment matches.

    Args:
        client: The shared client (`core.http.build_client`).
        alfred_id: An ALFRED series ID.
        api_key: FRED API key.
        sa: The seasonal adjustment expected: `True` for SA, `False` for NSA.

    Returns:
        `(title, seasonal_ok)`. The caller checks the title against the expected concept.
    """
    payload = fred_json(client, "series", {"series_id": alfred_id}, api_key=api_key)
    meta = payload["seriess"][0]
    return meta["title"], meta["seasonal_adjustment_short"] == ("SA" if sa else "NSA")


def verify_ces_series(client: httpx.Client, series_id: str, *, api_key: str) -> tuple[str, bool]:
    """Title-verify the ALFRED series a BLS series ID resolves to (M8's guard).

    The seasonal adjustment comes from the series ID's seasonal code, and the expected concept
    from its industry code.

    Args:
        client: The shared client (`core.http.build_client`).
        series_id: A covered BLS CES series ID, e.g. `"CEU4142000001"`.
        api_key: FRED API key.

    Returns:
        `(title, ok)`: `ok` is `True` only when the seasonal adjustment matches and the title
        contains `EXPECTED_TITLE_SUBSTR` for the industry.

    Raises:
        KeyError: `series_id` is not in `COVERED_SERIES`.
    """
    alfred_id = resolve_series_id(series_id)
    fields = decode(series_id)
    sa = fields["seasonal"] == "S"
    title, seasonal_ok = verify_series_concept(client, alfred_id, api_key=api_key, sa=sa)
    expected = EXPECTED_TITLE_SUBSTR[fields["industry_code"]]
    return title, seasonal_ok and expected in title


def _matrix_from_observations(observations: list[dict[str, str]]) -> pl.DataFrame:
    """Reshape `output_type=2` wide observations to `VINTAGE_MATRIX_SCHEMA` rows.

    Wide columns are named `{SERIES_ID}_{YYYYMMDD}`. The `"."` sentinel, empty strings and
    nulls are dropped: a reference month is absent from the vintages before its first release.
    """
    if not observations:
        return pl.DataFrame(schema=VINTAGE_MATRIX_SCHEMA)
    wide = pl.from_dicts(observations)
    vintage_columns = [c for c in wide.columns if c != "date"]
    return (
        wide.unpivot(index="date", on=vintage_columns, variable_name="vcol", value_name="value")
        .with_columns(pl.col("value").cast(pl.Utf8).str.strip_chars())
        .filter((pl.col("value") != ".") & (pl.col("value") != "") & pl.col("value").is_not_null())
        .with_columns(
            pl.col("date").str.to_date().alias("ref_date"),
            pl.col("vcol").str.extract(r"(\d{8})$").str.to_date("%Y%m%d").alias("vintage_date"),
            pl.col("value").cast(pl.Float64),
        )
        .select("ref_date", "vintage_date", "value")
    )
