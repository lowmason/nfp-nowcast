"""Typed native rows and the row checks at native commit (BLS Reqs 11, 15; S2.2 C5, C6).

**Typing** (`type_rows`) turns one vintage's parsed rows (`native.parse`), every column a string,
into typed rows (`native.tables.TYPED_COLUMNS`) sorted by the key. It depends only on the rows
and their program:

- The annual periods `M13`, `Q05` and `A01` are dropped (Req 11; AB §17.1).
- `period_code` is LABSTAT's `period` as published, and `Q0n` for QCEW's quarter n. `ref_date`
  follows AB §4.2 through `core.periods.ref_date`; a period it cannot date leaves it null, for
  the key check to block.
- `measure_code` is `value` for a LABSTAT row. A QCEW row melts into one row per level-block
  measure (`QCEW_MEASURES`); the location quotients (`lq_*`) and the over-the-year changes
  (`oty_*`) are dropped with their disclosure codes (owner decision #4).
- `value` is Float64. A LABSTAT `-` and a QCEW row disclosed `N` are null, with `suppressed`
  true. QCEW rows disclosed `''` or `-` keep their number, and any other token that does not
  parse is null, with `suppressed` false.
- `footnote_codes` and `disclosure_code` are stored as published, `''` included. QCEW has no
  footnote column and LABSTAT no disclosure code, so each is null there.
- `seasonality` is the layout's `seasonal`, and `U` for QCEW.

**The checks** (C6) are rules of `findings.rules`, raised at the native-commit stage under the
release event the commit runs under. Each raises one finding per vintage, with the count and the
first keys in its `detail`, except `closed_vocabulary`'s key half, which raises one per key
column:

- `closed_vocabulary`'s key half: a key column holding a null;
- `key_uniqueness`: a key twice in the rows, or one the log already holds at the event's
  instant (invariant 4);
- `temporal_order`: a reference period that ends after the vintage's `first_observed_at`, a
  period ending at the end of its last day in `America/New_York` (invariant 1);
- `n1_knowledge_time_source`: the event's kind, its source and the rows' provenance disagree;
- `row_count_band`: on a `routine` or `out_of_cycle` commit, the in-scope cells against
  `current_state`'s live cells over the periods both carry, outside the registry's `row_band`;
  and, on every commit, the share of cells whose value is null and not suppressed, above its
  `null_rate_max`.
"""

from collections.abc import Mapping
from dataclasses import replace
from datetime import UTC, date
from typing import Any
from zoneinfo import ZoneInfo

import polars as pl

from bls_stats.capture.ledger import polars_schema
from bls_stats.core.periods import ref_date
from bls_stats.findings.ledger import Finding
from bls_stats.native.events import ReleaseEvent
from bls_stats.native.tables import (
    NATIVE_CODES,
    OBSERVATION_COLUMNS,
    OBSERVATION_NAMES,
    STATE_KEY,
    TYPED_COLUMNS,
)
from bls_stats.registry import REGISTRY

ANNUAL_PERIODS: tuple[str, ...] = ("M13", "Q05", "A01")
"""The annual periods typing drops (Req 11; AB §17.1)."""

QCEW_MEASURES: tuple[str, ...] = (
    "qtrly_estabs",
    "month1_emplvl",
    "month2_emplvl",
    "month3_emplvl",
    "total_qtrly_wages",
    "taxable_qtrly_wages",
    "qtrly_contributions",
    "avg_wkly_wage",
)
"""QCEW's level block: the measures a QCEW row melts into, each a function of the cell's own
published levels in the same period (owner decision #4)."""

PROVENANCE_BY_KIND: dict[str, str] = {
    "seed": "seed",
    "routine": "observed",
    "out_of_cycle": "observed",
    "archive": "reconstructed",
}
"""The provenance a commit writes under each kind of event (Req 8's binding rule; P1)."""

N1_SOURCES: dict[str, tuple[str, ...]] = {
    "seed": ("seed",),
    "routine": ("scheduled", "observed"),
    "out_of_cycle": ("scheduled", "observed"),
    "archive": ("archive", "full_data_schedule", "scheduled"),
}
"""The `knowledge_time_source`s each committing kind of event takes (N1): a seed's is `seed`
(Req 14), an observed release's is the calendar's or its capture's (Req 10), and an archive
event's is P1's."""

BAND_KINDS: tuple[str, ...] = ("routine", "out_of_cycle")
"""The kinds of event whose commits `row_count_band`'s band checks (C6)."""

_EASTERN = ZoneInfo("America/New_York")
_STAGE = "native commit"
_SHOWN = 5


def type_rows(rows: pl.DataFrame, program: str) -> pl.DataFrame:
    """One vintage's parsed rows as typed native rows, sorted by the key (C5).

    Args:
        rows: A vintage's parsed rows (`native.parse.ParsedVintage.rows`), every column a
            string.
        program: The vintage's program.

    Returns:
        `TYPED_COLUMNS`, in their declared types, sorted by `STATE_KEY` with nulls last.
    """
    typed = _qcew(rows) if program == "qcew" else _labstat(rows, program)
    missing = [pl.lit(None, pl.String).alias(name) for name in NATIVE_CODES if name not in typed]
    typed = _dated(typed.with_columns(missing), program).select(TYPED_COLUMNS)
    # Sorting the narrow key and gathering once costs about half a wide sort's memory (V2).
    order = typed.select(STATE_KEY).with_row_index("_row").sort(STATE_KEY, nulls_last=True)
    return typed[order["_row"]]


def stamp(
    rows: pl.DataFrame,
    vintage: Mapping[str, Any],
    event: ReleaseEvent,
    *,
    quality: str = "exact",
) -> pl.DataFrame:
    """Typed rows with their change, as log rows under an event (C8, C10).

    Args:
        rows: Typed rows with `change_kind` and `prev_value`, and optionally `revision` and
            `benchmark`.
        vintage: The `file_vintage` row they come from.
        event: The event they are written under.
        quality: Their `vintage_quality`: `exact`, or `retrospective` for an archive commit.

    Returns:
        `OBSERVATION_COLUMNS` in their declared types: the event's `knowledge_time`,
        `release_date` and id, the provenance its kind writes (`PROVENANCE_BY_KIND`), `quality`
        and the vintage's id. A counter the rows lack is null.
    """
    missing = [name for name in ("revision", "benchmark") if name not in rows]
    stamped = rows.with_columns(
        *(pl.lit(None, pl.Int16).alias(name) for name in missing),
        knowledge_time=pl.lit(event.knowledge_time.astimezone(UTC)),
        release_date=pl.lit(event.release_date),
        release_event_id=pl.lit(event.release_event_id),
        provenance=pl.lit(PROVENANCE_BY_KIND[event.release_kind]),
        vintage_quality=pl.lit(quality),
        file_vintage_id=pl.lit(vintage["file_vintage_id"]),
    )
    return stamped.select(OBSERVATION_NAMES).cast(polars_schema(OBSERVATION_COLUMNS))


def per_period(rows: pl.DataFrame, name: str) -> pl.DataFrame:
    """Rows counted per period, for `row_count_band`'s band.

    Args:
        rows: Typed or stored rows.
        name: The count column's name.

    Returns:
        `ref_date`, `period_code` and the count, by `ref_date`.
    """
    counts = rows.group_by("ref_date", "period_code").len(name)
    return counts.sort("ref_date", "period_code")


def closed_vocabulary_keys(
    rows: pl.DataFrame, vintage: Mapping[str, Any], event: ReleaseEvent
) -> list[Finding]:
    """`closed_vocabulary`'s key half: a block for each key column that holds a null (C6).

    Args:
        rows: Typed rows.
        vintage: Their `file_vintage` row.
        event: The event the commit runs under.

    Returns:
        One finding per key column (`STATE_KEY`) with a null.
    """
    findings = []
    for column in STATE_KEY:
        nulls = rows.filter(pl.col(column).is_null())
        if nulls.height:
            detail = f"{nulls.height} rows carry a null {column}, a key column: {shown_keys(nulls)}"
            findings.append(
                make_finding(
                    "closed_vocabulary", vintage, event, subject=f"null {column}", detail=detail
                )
            )
    return findings


def key_uniqueness(
    rows: pl.DataFrame,
    vintage: Mapping[str, Any],
    event: ReleaseEvent,
    *,
    written: pl.DataFrame | None = None,
    held: pl.DataFrame | None = None,
) -> list[Finding]:
    """`key_uniqueness` (invariant 4): a key twice in `rows`, or a written key the log holds.

    Args:
        rows: A vintage's typed rows.
        vintage: Their `file_vintage` row.
        event: The event the commit runs under.
        written: The rows the commit will write; `None` for `rows` themselves.
        held: The `STATE_KEY`s the log holds at the event's `knowledge_time`; `None` to check
            `rows` alone.

    Returns:
        One block, or none.
    """
    problems = []
    repeated = rows.filter(rows.select(STATE_KEY).is_duplicated())
    if repeated.height:
        problems.append(f"{repeated.height} rows repeat a key: {shown_keys(repeated)}")
    if held is not None:
        target = rows if written is None else written
        clashing = target.join(held.select(STATE_KEY), on=list(STATE_KEY), how="semi")
        if clashing.height:
            instant = event.knowledge_time.isoformat()
            problems.append(
                f"{clashing.height} rows to write carry a key the log holds at {instant}: "
                f"{shown_keys(clashing)}"
            )
    if not problems:
        return []
    detail = "; ".join(problems)
    return [make_finding("key_uniqueness", vintage, event, subject="keys", detail=detail)]


def temporal_order(
    rows: pl.DataFrame, vintage: Mapping[str, Any], event: ReleaseEvent
) -> list[Finding]:
    """`temporal_order`'s native half: a period that ends after `first_observed_at` (C6).

    A period ends at the end of its last calendar day in `America/New_York`, so a row fails when
    that day is on or after the New York date of the vintage's `first_observed_at`.

    Args:
        rows: Typed rows.
        vintage: Their `file_vintage` row.
        event: The event the commit runs under.

    Returns:
        One block, or none.
    """
    observed = vintage["first_observed_at"]
    late = rows.filter(pl.col("ref_date").dt.month_end() >= observed.astimezone(_EASTERN).date())
    if not late.height:
        return []
    detail = (
        f"{late.height} rows have a reference period that ends after the vintage's "
        f"first_observed_at {observed.isoformat()}: {shown_keys(late)}"
    )
    return [
        make_finding("temporal_order", vintage, event, subject="reference periods", detail=detail)
    ]


def n1_knowledge_time_source(
    vintage: Mapping[str, Any], event: ReleaseEvent, provenance: str
) -> list[Finding]:
    """`n1_knowledge_time_source`: the event's kind, its source and the provenance disagree.

    Args:
        vintage: The vintage the commit writes.
        event: The event the commit runs under.
        provenance: The provenance the commit gives its rows.

    Returns:
        One block, or none: a kind takes the sources in `N1_SOURCES` and writes the provenance
        in `PROVENANCE_BY_KIND`.
    """
    sources = N1_SOURCES.get(event.release_kind, ())
    expected = PROVENANCE_BY_KIND.get(event.release_kind)
    if event.knowledge_time_source in sources and provenance == expected:
        return []
    detail = (
        f"a {event.release_kind} event with knowledge_time_source "
        f"{event.knowledge_time_source!r} writing {provenance} rows; the kind takes a source "
        f"in {sources} and writes {expected} rows"
    )
    return [
        make_finding(
            "n1_knowledge_time_source",
            vintage,
            event,
            subject="knowledge_time source",
            detail=detail,
        )
    ]


def row_count_band(
    cells: pl.DataFrame, live: pl.DataFrame, vintage: Mapping[str, Any], event: ReleaseEvent
) -> list[Finding]:
    """`row_count_band`'s band: in-scope cells against `current_state`'s live cells (C6).

    Both are counted over the periods both carry. The band is skipped unless the event is
    `routine` or `out_of_cycle`, and when the scope has no live cell in those periods, as at the
    seed.

    Args:
        cells: The vintage's in-scope cells per period (`per_period`, counted as `cells`).
        live: `current_state`'s live cells in the same scope per period (counted as `live`).
        vintage: The vintage's `file_vintage` row.
        event: The event the commit runs under.

    Returns:
        One warn, or none.
    """
    if event.release_kind not in BAND_KINDS:
        return []
    both = cells.join(live, on=["ref_date", "period_code"], how="inner")
    new, old = both["cells"].sum(), both["live"].sum()
    band = REGISTRY[vintage["program"]].row_band
    if not old or abs(new - old) <= band * old:
        return []
    detail = (
        f"{new} in-scope cells against current_state's {old} live cells over the {both.height} "
        f"periods both carry, outside ±{band:.0%}"
    )
    return [make_finding("row_count_band", vintage, event, subject="row-count band", detail=detail)]


def null_rate(rows: pl.DataFrame, vintage: Mapping[str, Any], event: ReleaseEvent) -> list[Finding]:
    """`row_count_band`'s null rate: cells whose value is null and not suppressed (C6).

    Args:
        rows: Typed rows.
        vintage: Their `file_vintage` row.
        event: The event the commit runs under.

    Returns:
        One warn when their share is above the registry's `null_rate_max`, or none.
    """
    unexplained = rows.filter(pl.col("value").is_null() & ~pl.col("suppressed"))
    ceiling = REGISTRY[vintage["program"]].null_rate_max
    if not rows.height or unexplained.height <= ceiling * rows.height:
        return []
    detail = (
        f"{unexplained.height} of {rows.height} cells have a null value that is not suppressed, "
        f"above {ceiling:.0%}: {shown_keys(unexplained)}"
    )
    return [make_finding("row_count_band", vintage, event, subject="null rate", detail=detail)]


def restamp(findings: list[Finding] | tuple[Finding, ...], event: ReleaseEvent) -> list[Finding]:
    """Findings raised before a commit, S2.1's parse findings among them, under its event (C6).

    Args:
        findings: The findings.
        event: The event the commit runs under.

    Returns:
        The findings with the event's `release_event_id`, so each id is the same at every run.
    """
    return [replace(finding, release_event_id=event.release_event_id) for finding in findings]


def make_finding(
    rule_id: str,
    vintage: Mapping[str, Any],
    event: ReleaseEvent,
    *,
    subject: str,
    detail: str,
    stage: str = _STAGE,
) -> Finding:
    """A finding about one vintage, under the event its commit runs under.

    Args:
        rule_id: The rule's id.
        vintage: The vintage's `file_vintage` row.
        event: The event the commit runs under.
        subject: What it is about, stable across runs.
        detail: What was found.
        stage: The stage that raised it: `native commit` by default.

    Returns:
        The finding, observed at the vintage's `first_observed_at`.
    """
    return Finding(
        rule_id=rule_id,
        stage=stage,
        program=vintage["program"],
        subject=subject,
        detail=detail,
        observed_at=vintage["first_observed_at"],
        file_vintage_id=vintage["file_vintage_id"],
        release_event_id=event.release_event_id,
    )


def _labstat(rows: pl.DataFrame, program: str) -> pl.DataFrame:
    token = pl.col("value")
    dash = (token == "-").fill_null(False)
    return rows.filter(~pl.col("period").is_in(ANNUAL_PERIODS)).with_columns(
        program=pl.lit(program),
        unit_key=pl.col("series_id"),
        measure_code=pl.lit("value"),
        period_code=pl.col("period"),
        _year=pl.col("year").cast(pl.Int32, strict=False),
        _number=pl.col("period").str.slice(1).cast(pl.Int32, strict=False),
        seasonality=pl.col("seasonal"),
        value=pl.when(dash).then(None).otherwise(token.cast(pl.Float64, strict=False)),
        suppressed=dash,
        disclosure_code=pl.lit(None, pl.String),
    )


def _qcew(rows: pl.DataFrame) -> pl.DataFrame:
    index = [
        c for c in rows.columns if c not in QCEW_MEASURES and not c.startswith(("lq_", "oty_"))
    ]
    melted = rows.unpivot(
        on=list(QCEW_MEASURES), index=index, variable_name="measure_code", value_name="_token"
    )
    withheld = (pl.col("disclosure_code") == "N").fill_null(False)
    return melted.with_columns(
        program=pl.lit("qcew"),
        unit_key=pl.concat_str(list(REGISTRY["qcew"].unit_columns), separator="|"),
        period_code=pl.concat_str([pl.lit("Q0"), pl.col("qtr")]),
        _year=pl.col("year").cast(pl.Int32, strict=False),
        _number=pl.col("qtr").cast(pl.Int32, strict=False),
        seasonality=pl.lit("U"),
        value=pl.when(withheld)
        .then(None)
        .otherwise(pl.col("_token").cast(pl.Float64, strict=False)),
        suppressed=withheld,
        footnote_codes=pl.lit(None, pl.String),
    )


def _dated(typed: pl.DataFrame, program: str) -> pl.DataFrame:
    """Add `ref_date` and `ref_year` from each distinct (year, period number).

    A lookup rather than a join, so the frame's other columns are not copied.
    """
    pairs = typed.select("_year", "_number").unique().drop_nulls().rows()
    code = pl.col("_year") * 100 + pl.col("_number")
    dated = code.replace_strict(
        [year * 100 + number for year, number in pairs],
        [_ref_date(program, year, number) for year, number in pairs],
        default=None,
        return_dtype=pl.Date,
    )
    return typed.with_columns(ref_date=dated).with_columns(ref_year=pl.col("ref_date").dt.year())


def _ref_date(program: str, year: int, number: int) -> date | None:
    try:
        return ref_date(program, year, number)
    except (ValueError, KeyError):  # a month past 12, or a quarter past 4
        return None


def shown_keys(frame: pl.DataFrame) -> str:
    """The first keys of `frame`, for a finding's detail.

    Args:
        frame: Rows with `STATE_KEY`.

    Returns:
        Up to five keys less `program`, each as `unit_key measure_code ref_date period_code`,
        joined by `; `, with `; …` when there are more.
    """
    shown = [
        " ".join(str(value) for value in key)
        for key in frame.head(_SHOWN).select(STATE_KEY[1:]).iter_rows()
    ]
    return "; ".join(shown) + ("; …" if frame.height > _SHOWN else "")
