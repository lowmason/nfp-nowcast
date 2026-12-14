"""The four programs as data (Req 1; ARCH §3): specs, source URLs, layouts and thresholds."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from enum import StrEnum


class Frequency(StrEnum):
    """Cadence of a program's reference periods, driving `core.periods` period math."""

    MONTHLY = "monthly"
    QUARTERLY = "quarterly"


class RefDateRule(StrEnum):
    """How `core.periods.ref_date` maps a `(year, period)` pair to a canonical `ref_date`."""

    DAY_12 = "day_12"
    LAST_BUSINESS_DAY = "last_business_day"
    QUARTER_END_12 = "quarter_end_12"


@dataclass(frozen=True)
class ProgramSpec:
    """Everything the pipeline needs to know about one of the four BLS programs (Req 1).

    Programs are data, not subclasses (ARCH §3): an engine reads a `ProgramSpec` to know which
    URLs to fetch, how to derive `ref_date`, and which columns identify a unit within the
    program's observations table.

    Attributes:
        name: Registry key, e.g. `"ces"`; matches the dict key in `REGISTRY`.
        frequency: Reference-period cadence; selects the period-math branch in `core.periods`.
        ref_date_rule: Rule mapping `(year, period)` to the canonical `ref_date`.
        series_prefix: Two-letter series-ID prefix (key into `SERIES_LAYOUTS`), or `None` for
            programs with no LABSTAT-style series ID (`qcew`).
        unit_columns: Column(s) identifying a unit within this program's observations table
            (ARCH §4.3) — `("series_id",)` for the LABSTAT programs, or the QCEW
            establishment key.
        backfill_url: Stage-1 full-history source (ARCH §6.2), possibly a `str.format`
            template (QCEW's takes `{year}`).
        increment_url: Stage-2 routine-fetch source; often the same file as `backfill_url`
            when the program has no `.Current` variant.
        benchmark_url: Source for a benchmark-window re-snapshot (ARCH §2.2), or `None` for
            programs with no benchmark event.
        feed_url: Atom feed URL polled for release detection (ARCH §5.1).
        archive_url: Archive page scraped for historical release dates (ARCH §5.4), or `None`.
        schedule_url: Schedule page scraped for upcoming release dates, or `None` when absent
            or unreliable (QCEW's 404s — tolerated per ARCH §5.4). A release's time comes from
            the release calendar, never from the registry (BLS Req 10; merge stage S1.3b C7).
        row_band: Sanity-check tolerance (ARCH §7.3): a fetched frame's row count must fall
            within this fraction of its comparator's row count.
        null_rate_max: Sanity-check ceiling (ARCH §7.3) on the `value` column's null rate.
        freshness_checked: Whether the ARCH §5.3 stale-file gate applies to this program's
            LABSTAT bulk file (`True` for the LABSTAT programs); `False` for qcew, whose
            source doesn't serve a LABSTAT-style `Last-Modified` the probe understands.
        tolerance: How long after a release's `scheduled_at` its first observation may come and
            still take that instant (BLS Req 10; merge stage S2.2b C3): 6 hours for every
            program (owner decision #2). `native.bind` reads it.
        benchmark_shape: `benchmark_reference_period`'s threshold (BLS Req 15; merge stage S2.3
            C7): the share of a family's live series whose annual-window history a non-annual
            release may revise before it blocks. 0.5 for every program until V13.
        mass_change: `mass_change_breaker`'s threshold (BLS Req 16; merge stage S2.3 C7): the
            share of a family's live cells outside a routine release's footprint that the
            release may revise before the breaker warns. 0.5 for every program until V13.
    """

    name: str
    frequency: Frequency
    ref_date_rule: RefDateRule
    series_prefix: str | None
    unit_columns: tuple[str, ...]
    backfill_url: str | None
    increment_url: str | None
    benchmark_url: str | None
    feed_url: str
    archive_url: str | None
    schedule_url: str | None
    row_band: float = 0.20  # ARCH §7.3 sanity band
    null_rate_max: float = 0.05
    freshness_checked: bool = False  # ARCH §5.3 stale-file gate applies (LABSTAT bulk files)
    tolerance: timedelta = timedelta(hours=6)  # Req 10's tolerance (S2.2b owner decision #2)
    benchmark_shape: float = 0.5  # until V13 calibrates it (S2.3 C7)
    mass_change: float = 0.5  # until V13 calibrates it (S2.3 C7)


# Fixed-width series-ID layouts (BEH §2.1 table), each field named for its `<prefix>.series`
# column (merge stage S2.1 for CE and JT).
SERIES_LAYOUTS: dict[str, tuple[tuple[str, int], ...]] = {
    "CE": (("prefix", 2), ("seasonal", 1), ("industry_code", 8), ("data_type_code", 2)),
    # bd.series column names (Req 6); firm-size and establishment series differ by
    # sizeclass_code, never unitanalysis_code.
    "BD": (
        ("prefix", 2),
        ("seasonal", 1),
        ("msa_code", 5),
        ("state_code", 2),
        ("county_code", 3),
        ("industry_code", 6),
        ("unitanalysis_code", 1),
        ("dataelement_code", 1),
        ("sizeclass_code", 2),
        ("dataclass_code", 2),
        ("ratelevel_code", 1),
        ("periodicity_code", 1),
        ("ownership_code", 1),
    ),
    "JT": (
        ("prefix", 2),
        ("seasonal", 1),
        ("industry_code", 6),
        ("state_code", 2),
        ("area_code", 5),
        ("sizeclass_code", 2),
        ("dataelement_code", 2),
        ("ratelevel_code", 1),
    ),
}

_TS = "https://download.bls.gov/pub/time.series"

REGISTRY: dict[str, ProgramSpec] = {
    "ces": ProgramSpec(
        name="ces",
        frequency=Frequency.MONTHLY,
        ref_date_rule=RefDateRule.DAY_12,
        series_prefix="CE",
        unit_columns=("series_id",),
        backfill_url=f"{_TS}/ce/ce.data.0.AllCESSeries",
        increment_url=f"{_TS}/ce/ce.data.0.AllCESSeries",  # no .Current exists (ARCH §6.2)
        benchmark_url=f"{_TS}/ce/ce.data.0.AllCESSeries",
        feed_url="https://www.bls.gov/feed/empsit.rss",
        archive_url="https://www.bls.gov/bls/news-release/empsit.htm",
        schedule_url="https://www.bls.gov/schedule/news_release/empsit.htm",
        freshness_checked=True,
    ),
    "jolts": ProgramSpec(
        name="jolts",
        frequency=Frequency.MONTHLY,
        ref_date_rule=RefDateRule.LAST_BUSINESS_DAY,
        series_prefix="JT",
        unit_columns=("series_id",),
        backfill_url=f"{_TS}/jt/jt.data.1.AllItems",
        increment_url=f"{_TS}/jt/jt.data.0.Current",
        benchmark_url=f"{_TS}/jt/jt.data.0.Current",
        feed_url="https://www.bls.gov/feed/jolts.rss",
        archive_url="https://www.bls.gov/bls/news-release/jolts.htm",
        schedule_url="https://www.bls.gov/schedule/news_release/jolts.htm",
        freshness_checked=True,
    ),
    "bed": ProgramSpec(
        name="bed",
        frequency=Frequency.QUARTERLY,
        ref_date_rule=RefDateRule.QUARTER_END_12,
        series_prefix="BD",
        unit_columns=("series_id",),
        backfill_url=f"{_TS}/bd/bd.data.1.AllItems",
        increment_url=f"{_TS}/bd/bd.data.0.Current",
        benchmark_url=f"{_TS}/bd/bd.data.0.Current",
        feed_url="https://www.bls.gov/feed/cewbd.rss",
        archive_url="https://www.bls.gov/bls/news-release/cewbd.htm",
        schedule_url="https://www.bls.gov/schedule/news_release/cewbd.htm",
        freshness_checked=True,
    ),
    "qcew": ProgramSpec(
        name="qcew",
        frequency=Frequency.QUARTERLY,
        ref_date_rule=RefDateRule.QUARTER_END_12,
        series_prefix=None,
        unit_columns=("area_fips", "own_code", "industry_code", "agglvl_code", "size_code"),
        backfill_url="https://data.bls.gov/cew/data/files/{year}/csv/{year}_qtrly_singlefile.zip",
        increment_url="https://data.bls.gov/cew/data/files/{year}/csv/{year}_qtrly_singlefile.zip",
        benchmark_url="https://data.bls.gov/cew/data/files/{year}/csv/{year}_qtrly_singlefile.zip",
        feed_url="https://www.bls.gov/feed/cewqtr.rss",
        archive_url="https://www.bls.gov/bls/news-release/cewqtr.htm",
        schedule_url=None,  # 404s (BEH §5) — tolerated per ARCH §5.4
    ),
}
