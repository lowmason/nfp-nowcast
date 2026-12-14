"""`classify`: each data vintage between the diff and the commit (BLS Reqs 10, 13; merge stage
S2.3 C4, C5, C9).

`classify(root, diff)` runs for each data vintage of a `seed`, `routine` or `out_of_cycle`
event, after `diff_vintage` and before `commit`, which upserts the event it returns. It reads
`ledger/release_event`, `ledger/file_vintage`, the resolved calendar and the diff, and writes
nothing.

**Declaring** (C4). An event is declared once, at its first data vintage, and every later vintage
and re-parse reuses the declaration: an event whose `t_max_*` is set is declared, and a calendar
that has changed since is never read for it again.
- A `routine` event's `t_max_*` is its matched release's calendar `ref_date`, as a native period:
  the release of the program's data series (`jolts` for the national family, `jltst` for the
  state family) whose `scheduled_at` is the event's. A release with no `ref_date` falls back to
  the vintage's newest period in the event's family.
- The `seed` event's is the program's latest data release with a `ref_date` at or before `T₀`,
  the seed's `knowledge_time`. With none, the vintage fails (`DeclarationError`).
- An `out_of_cycle` event's is the `t_max` in force, the newest `t_max_*` among the program's
  other `seed`, `routine` and `out_of_cycle` events of its family at or before its
  `knowledge_time`. At each of its vintages it is advanced to the vintage's newest period when
  that is newer (an early posting).
- A `routine` event takes `benchmark` when its `t_max_*` is its family's annual period, and its
  `expected_footprint` is `footprint`'s. A JOLTS national event's also holds the state family's
  cells, since the state rows ride its vintage: under the interim rule, `t_max` alone at each
  seasonality's newest state period; under the national rule, national's stages (C10).
- Only the columns Req 10 lets `classify` set change: `t_max_*`, `secondary_kinds` and the
  footprints. `release_kind`, an input to the event's id, never does.

**The counters** (C5) are `native.counters.counters` over the declared event and the program's
stored events.

**The observed footprint** (C6). For each data vintage of a `routine` or `out_of_cycle` event,
`classify` records what its diff changed, per (family, seasonality, period): its `first_print`
rows and its revisions of existing cells (`REVISIONS`), one `ObservedCell` per cell. A re-run of
a vintage replaces its own entries, and a replay, which re-diffs nothing, keeps them. A `routine`
event's `footprint_divergence` holds the entries whose revisions fall outside its expected
footprint and JOLTS's SA tolerance (`footprint.tolerated`); it is empty when there are none.

**The rules** (C7) run after declaring, and their findings join the diff's, so a block aborts the
commit. Each is raised under the vintage's event at its registry stage, so its id is the same at
every re-run. A clause raised once per event runs at the event's first data vintage, the one no
data vintage bound to the event precedes in `sequence`: a re-run of it, after a commit that died
past the declaration, raises the clause again. The seed runs N2 and N3 only; an `out_of_cycle`
event runs N2, N3 and `schedule_divergence`; a `routine` event runs every rule.
- `n2_knowledge_time_bound` (block): the event's `knowledge_time` is later than the vintage's
  `first_observed_at` plus the program's tolerance. No event carries `early_artifact`, since
  binding has no look-ahead.
- `n3_no_feed_knowledge_time` (block): the instant is not its source's recorded clock: a
  `scheduled` event's own `scheduled_at`; an `observed` event's `first_observed_at`, or another
  event's `knowledge_time` (Req 10's `max(f, kt_prev(A))`); the seed's `T₀` as `seed_of` derives
  it from `ledger/fetch_log`. Only persisted fields are read, never the live calendar.
- `schedule_divergence` (warn): (a) at the event's first data vintage, it carries
  `late_artifact`; (b) the vintage carries a period newer than the event's declared `t_max`, or,
  for an `out_of_cycle` event, than the `t_max` in force (an early posting); (c) a CES, JOLTS or
  BED vintage's newest period is older than its routine event's declared `t_max`.
- `routine_cardinality` (warn): at a routine event's first data vintage, its declared `t_max` is
  not one period after the `t_max` in force: a skipped or combined release.
- `benchmark_reference_period` (block; CES, the JOLTS national family, BED): (a) the declared
  `t_max` is not the annual period, and, in some seasonality (for JOLTS, NSA only), more than the
  program's `benchmark_shape` share of the family's live series revise a cell older than the
  routine reach and inside the annual window of `t_max`'s year; (b) exactly one of the declared
  `t_max` and the vintage's newest period (the diff's `t_max`) is the annual period.
- `qcew_final_label` (block; QCEW): a quarter the vintage writes at its terminal revision has had
  fewer prints before the event than that revision. Its prints are its seed prints (the seed
  stage plus one inside the seed's footprint, the print count beyond it, 0 after the seed's
  `t_max`) and the stored `routine` events earlier by `knowledge_time` whose
  `expected_footprint` holds it. A resolved finding of either block no longer blocks
  (`findings.rules.RELEASED_BY_RESOLVE`; C8).
- `jolts_state_prior_period_change` (warn; JOLTS): the vintage revises a state cell outside the
  state family's reach (C10), under the interim rule any state period but its newest.
- `footprint_divergence` (warn, at the differ stage): the vintage has divergence entries.

`mass_change_breaker` runs at native commit (`native.commit`).
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace

import polars as pl

from bls_stats.capture.calendar import DATA_SERIES, resolved_calendar
from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import read_table
from bls_stats.core.periods import Period, ref_date, shift
from bls_stats.findings.ledger import Finding
from bls_stats.native.bind import seed_of, stored_events
from bls_stats.native.counters import Counters, counters
from bls_stats.native.diff import DIFF_KINDS, VintageDiff
from bls_stats.native.events import ObservedCell, ReleaseEvent
from bls_stats.native.footprint import (
    FAMILY,
    JOLTS_STATE_RULE,
    SEASONALITIES,
    Cell,
    annual_period,
    footprint,
    native_period,
    period_code,
    terminal,
    tolerated,
)
from bls_stats.native.parse import native_parser
from bls_stats.native.rows import make_finding
from bls_stats.registry import REGISTRY

REVISIONS: tuple[str, ...] = ("revised", "reinstated", "suppressed", "unsuppressed")
"""The change kinds that revise an existing cell (C6): `footnote_only` and `deleted` do not."""


class DeclarationError(ValueError):
    """An event `classify` cannot declare (C4): a seed with no calendar release at or before
    `T₀`, or an event with no period to take."""


@dataclass(frozen=True)
class Classification:
    """What `classify` gives `commit` for one data vintage (C9).

    Attributes:
        event: The vintage's event, declared (C4).
        findings: The diff's findings, then the rules' (C7).
        counters: The counter expressions for the vintage's rows (C5).
    """

    event: ReleaseEvent
    findings: tuple[Finding, ...]
    counters: Counters


def classify(root: str, diff: VintageDiff, *, state_rule: str = JOLTS_STATE_RULE) -> Classification:
    """Classify one data vintage's diff (C9): declare its event, run the rules, give the counters.

    Args:
        root: The store root.
        diff: `diff_vintage`'s result, under a `seed`, `routine` or `out_of_cycle` event.
        state_rule: The JOLTS state family's rule (`footprint.STATE_RULES`).

    Returns:
        The classification. Nothing is written.

    Raises:
        DeclarationError: The event's `t_max` cannot be declared.
    """
    events = stored_events(root, diff.event.program)
    event = _observe(diff, _declare(root, diff, events, state_rule), state_rule)
    findings = (*diff.findings, *_rules(root, diff, event, events))
    return Classification(event, findings, counters(event, events.values(), state_rule=state_rule))


def _rules(
    root: str, diff: VintageDiff, event: ReleaseEvent, events: Mapping[str, ReleaseEvent]
) -> list[Finding]:
    """C7's rules for the event's kind: the seed runs N2 and N3 only."""
    first = _first(root, diff)
    findings = [*_n2(diff, event), *_n3(root, diff, event, events)]
    if event.release_kind in ("routine", "out_of_cycle"):
        findings += _schedule_divergence(diff, event, events, first)
    if event.release_kind == "routine":
        findings += _routine_cardinality(diff, event, events, first)
        findings += _benchmark_reference_period(diff, event)
        findings += _qcew_final_label(diff, event, events)
        findings += _divergence_rules(diff, event)
    return findings


def _first(root: str, diff: VintageDiff) -> bool:
    """Whether the vintage is its event's first data vintage (C7): no data vintage bound to the
    event has an earlier `sequence`. The routine persists every binding before any commit, so a
    re-run of the first, after a commit that died past the declaration, is still the first."""
    vintages = read_table(location(root, FILE_VINTAGE))
    if vintages is None:
        return True
    earlier = vintages.filter(
        (pl.col("release_event_id") == diff.event.release_event_id)
        & (pl.col("sequence") < diff.vintage["sequence"])
    )
    return not any(native_parser(vintage) is not None for vintage in earlier.iter_rows(named=True))


def _n2(diff: VintageDiff, event: ReleaseEvent) -> list[Finding]:
    """`n2_knowledge_time_bound`: the instant is later than the vintage's clock allows."""
    observed = diff.vintage["first_observed_at"]
    tolerance = REGISTRY[event.program].tolerance
    if event.knowledge_time <= observed + tolerance:
        return []
    detail = (
        f"knowledge_time {event.knowledge_time.isoformat()} is later than the vintage's "
        f"first_observed_at {observed.isoformat()} plus the tolerance {tolerance}"
    )
    return [_finding("n2_knowledge_time_bound", diff, event, "knowledge_time bound", detail)]


def _n3(
    root: str, diff: VintageDiff, event: ReleaseEvent, events: Mapping[str, ReleaseEvent]
) -> list[Finding]:
    """`n3_no_feed_knowledge_time`: the instant is not its source's recorded clock."""
    source = event.knowledge_time_source
    if source == "scheduled":
        clocks = {event.scheduled_at}
    elif source == "observed":
        others = [e for e in events.values() if e.release_event_id != event.release_event_id]
        clocks = {event.first_observed_at, *(other.knowledge_time for other in others)}
    elif source == "seed":
        seed = seed_of(root, event.program)
        clocks = {None if seed is None else seed.t0}
    else:
        clocks = set()
    if event.knowledge_time in clocks:
        return []
    detail = (
        f"a {source} knowledge_time {event.knowledge_time.isoformat()} is none of its source's "
        "recorded clocks"
    )
    return [_finding("n3_no_feed_knowledge_time", diff, event, "knowledge_time source", detail)]


def _schedule_divergence(
    diff: VintageDiff, event: ReleaseEvent, events: Mapping[str, ReleaseEvent], first: bool
) -> list[Finding]:
    """`schedule_divergence`'s three clauses (C7)."""
    findings = []
    if first and "late_artifact" in event.knowledge_time_flags:
        detail = f"the event binds late, at {event.knowledge_time.isoformat()}"
        findings.append(_finding("schedule_divergence", diff, event, "late artifact", detail))
    newest, t_max = _newest(diff, event.geography_family), _period(event)
    if newest is None:
        return findings
    program, routine = event.program, event.release_kind == "routine"
    bound = t_max if routine else _in_force(event, events.values())
    if bound is not None and newest > bound:
        detail = (
            f"the vintage carries {_label(program, newest)}, after the "
            f"{'declared' if routine else 'in-force'} t_max {_label(program, bound)}"
        )
        findings.append(_finding("schedule_divergence", diff, event, "period after t_max", detail))
    if routine and program != "qcew" and newest < t_max:
        detail = (
            f"the vintage's newest period {_label(program, newest)} is before the declared "
            f"t_max {_label(program, t_max)}"
        )
        findings.append(_finding("schedule_divergence", diff, event, "period before t_max", detail))
    return findings


def _routine_cardinality(
    diff: VintageDiff, event: ReleaseEvent, events: Mapping[str, ReleaseEvent], first: bool
) -> list[Finding]:
    """`routine_cardinality`: the declared `t_max` is not one period after the one in force."""
    held = _in_force(event, events.values())
    t_max = _period(event)
    if not first or held is None or t_max == shift(event.program, *held, 1):
        return []
    detail = (
        f"the declared t_max {_label(event.program, t_max)} is not one period after the t_max "
        f"in force, {_label(event.program, held)}"
    )
    return [_finding("routine_cardinality", diff, event, "routine cardinality", detail)]


def _benchmark_reference_period(diff: VintageDiff, event: ReleaseEvent) -> list[Finding]:
    """`benchmark_reference_period`'s two cases (C7), for a family with an annual event."""
    program, family = event.program, event.geography_family
    annual, t_max = annual_period(program, family), _period(event)
    if annual is None:
        return []
    findings = []
    if t_max[1] != annual:
        shares = _benchmark_shares(diff, event, (t_max[0], annual))
        if shares:
            detail = (
                f"a release at {_label(program, t_max)} revises the annual window of "
                f"{t_max[0]} in " + "; ".join(shares)
            )
            findings.append(
                _finding("benchmark_reference_period", diff, event, "benchmark shape", detail)
            )
    newest = None if diff.t_max is None else native_period(program, diff.t_max[1])
    if newest is not None and (t_max[1] == annual) != (newest[1] == annual):
        detail = (
            f"of the declared t_max {_label(program, t_max)} and the vintage's newest period "
            f"{_label(program, newest)}, exactly one is the annual period"
        )
        findings.append(
            _finding("benchmark_reference_period", diff, event, "annual period", detail)
        )
    return findings


def _benchmark_shares(diff: VintageDiff, event: ReleaseEvent, annual: Period) -> list[str]:
    """Each seasonality in which more than `benchmark_shape` of the live series revise the
    annual window's cells older than the routine reach, as `S: 34 of 48 series`."""
    program, family = event.program, event.geography_family
    reach = min(cell.ref_date for cell in footprint(program, (), _period(event), family))
    window = [cell for cell in footprint(program, ("benchmark",), annual, family) if cell.window]
    revised = diff.rows.filter(
        pl.col("change_kind").is_in(REVISIONS) & FAMILY.eq_missing(pl.lit(family, pl.String))
    )
    shares = []
    for seasonality in ("U",) if program == "jolts" else SEASONALITIES[program]:
        days = [c.ref_date for c in window if c.seasonality == seasonality and c.ref_date < reach]
        live = diff.live_series.get((family, seasonality), 0)
        if not days or not live:
            continue
        held = (pl.col("seasonality") == seasonality) & pl.col("ref_date").is_between(
            min(days), max(days)
        )
        series = revised.filter(held)["unit_key"].n_unique()
        if series / live > REGISTRY[program].benchmark_shape:
            shares.append(f"{seasonality}: {series} of {live} series")
    return shares


def _qcew_final_label(
    diff: VintageDiff, event: ReleaseEvent, events: Mapping[str, ReleaseEvent]
) -> list[Finding]:
    """`qcew_final_label`: a quarter written final before its print count (C7)."""
    if event.program != "qcew" or not diff.rows.height:
        return []
    t_max = _period(event)
    seed = next((e for e in events.values() if e.release_kind == "seed"), None)
    earlier = [
        e.expected_footprint
        for e in events.values()
        if e.release_kind == "routine"
        and e.knowledge_time < event.knowledge_time
        and e.expected_footprint is not None
    ]
    short = []
    for day in sorted(diff.rows["ref_date"].unique().drop_nulls()):
        period = native_period("qcew", day)
        last = terminal("qcew", None, period)
        if (t_max[0] - period[0]) * 4 + t_max[1] - period[1] < last:
            continue  # not written at its terminal revision
        held = sum(any(cell.ref_date == day for cell in cells) for cells in earlier)
        prints = _seed_prints(seed, period) + held
        if prints < last:
            short.append(f"{_label('qcew', period)} after {prints} of its {last + 1} prints")
    if not short:
        return []
    detail = "written at the terminal revision " + "; ".join(short)
    return [_finding("qcew_final_label", diff, event, "final label", detail)]


def _seed_prints(seed: ReleaseEvent | None, period: Period) -> int:
    """A QCEW quarter's prints at the seed: its stage plus one inside the seed's footprint, its
    print count beyond it, and none after the seed's `t_max`."""
    held = None if seed is None else _period(seed)
    if held is None or period > held:
        return 0
    staged = {cell.ref_date: cell.revision for cell in footprint("qcew", (), held, None)}
    day = ref_date("qcew", *period)
    return staged[day] + 1 if day in staged else terminal("qcew", None, period) + 1


def _divergence_rules(diff: VintageDiff, event: ReleaseEvent) -> list[Finding]:
    """`footprint_divergence`, and for JOLTS `jolts_state_prior_period_change`, over the
    vintage's divergence entries (C6, C7)."""
    fvid = diff.vintage["file_vintage_id"]
    mine = [cell for cell in event.footprint_divergence if cell.file_vintage_id == fvid]
    if not mine:
        return []
    detail = f"{len(mine)} cells revised outside the footprint: {_cells(event.program, mine)}"
    findings = [
        _finding("footprint_divergence", diff, event, "footprint divergence", detail, "differ")
    ]
    state = [cell for cell in mine if cell.geography_family == "state"]
    if state:
        detail = (
            f"{len(state)} state cells revised beyond the state reach: {_cells('jolts', state)}"
        )
        subject = "state prior-period change"
        findings.append(_finding("jolts_state_prior_period_change", diff, event, subject, detail))
    return findings


def _cells(program: str, cells: list[ObservedCell]) -> str:
    """Up to five observed cells, as a finding shows them."""
    shown = [
        f"{cell.geography_family + ' ' if cell.geography_family else ''}{cell.seasonality} "
        f"{_label(program, native_period(program, cell.ref_date))} ({cell.revisions})"
        for cell in cells[:5]
    ]
    return ", ".join(shown) + (", …" if len(cells) > 5 else "")


def _finding(
    rule_id: str,
    diff: VintageDiff,
    event: ReleaseEvent,
    subject: str,
    detail: str,
    stage: str = "classify",
) -> Finding:
    return make_finding(rule_id, diff.vintage, event, subject=subject, detail=detail, stage=stage)


def _declare(
    root: str, diff: VintageDiff, events: Mapping[str, ReleaseEvent], state_rule: str
) -> ReleaseEvent:
    """The diff's event, declared (C4): as stored when it is, but for an early posting."""
    event = diff.event
    held, newest = _period(event), _newest(diff, event.geography_family)
    if event.release_kind == "out_of_cycle":
        base = held if held is not None else _in_force(event, events.values())
        t_max = max((p for p in (base, newest) if p is not None), default=None)
        if t_max is not None and t_max == held:
            return event
    elif held is not None:
        return event
    elif event.release_kind == "seed":
        t_max = _seed_t_max(root, event)
    else:
        t_max = _release_t_max(root, event) or newest
    if t_max is None:
        raise DeclarationError(
            f"{event.program}: the {event.release_kind} event at "
            f"{event.knowledge_time.isoformat()} has no period to declare: no calendar "
            "ref_date, no t_max in force and no dated row"
        )
    return _declared(event, t_max, diff, state_rule)


def _declared(
    event: ReleaseEvent, t_max: Period, diff: VintageDiff, state_rule: str
) -> ReleaseEvent:
    """The event with its `t_max_*`, and a `routine` event's kinds and expected footprint."""
    program, family = event.program, event.geography_family
    code, day = period_code(program, t_max), ref_date(program, *t_max)
    if event.release_kind != "routine":
        return replace(event, t_max_period_code=code, t_max_ref_date=day)
    kinds = ("benchmark",) if t_max[1] == annual_period(program, family) else ()
    cells = footprint(program, kinds, t_max, family, state_rule=state_rule)
    if program == "jolts" and family == "national":
        cells += _state_cells(diff, t_max, state_rule)
    return replace(
        event,
        secondary_kinds=kinds,
        t_max_period_code=code,
        t_max_ref_date=day,
        expected_footprint=cells,
    )


def _state_cells(diff: VintageDiff, t_max: Period, state_rule: str) -> tuple[Cell, ...]:
    """The state family's cells on a JOLTS national event (C10)."""
    if state_rule == "national":
        return footprint("jolts", (), t_max, "state", state_rule=state_rule)
    cells: list[Cell] = []
    for seasonality in SEASONALITIES["jolts"]:
        day = diff.newest.get(("state", seasonality))
        if day is not None:
            period = native_period("jolts", day)
            staged = footprint("jolts", (), period, "state", state_rule=state_rule)
            cells += [cell for cell in staged if cell.seasonality == seasonality]
    return tuple(cells)


def _observe(diff: VintageDiff, event: ReleaseEvent, state_rule: str) -> ReleaseEvent:
    """The event with the vintage's observed footprint, and a routine event's divergence (C6)."""
    if event.release_kind not in ("routine", "out_of_cycle"):
        return event
    fvid, stored = diff.vintage["file_vintage_id"], event.observed_footprint or ()
    if diff.replay:  # the rows were appended and re-diff to nothing: the entries stand
        observed = stored
    else:
        observed = (*(c for c in stored if c.file_vintage_id != fvid), *_entries(diff))
    if event.release_kind != "routine":
        return replace(event, observed_footprint=observed)
    program, t_max = event.program, _period(event)
    staged = {(c.geography_family, c.seasonality, c.ref_date) for c in event.expected_footprint}

    def outside(cell: ObservedCell) -> bool:
        family, seasonality = cell.geography_family, cell.seasonality
        period = native_period(program, cell.ref_date)
        return (family, seasonality, cell.ref_date) not in staged and not tolerated(
            program, family, seasonality, period, t_max, state_rule=state_rule
        )

    divergence = tuple(cell for cell in observed if cell.revisions and outside(cell))
    return replace(event, observed_footprint=observed, footprint_divergence=divergence)


def _entries(diff: VintageDiff) -> tuple[ObservedCell, ...]:
    """What the vintage's diff changed per cell: its first prints and its revisions."""
    kind = pl.col("change_kind")
    changed = diff.rows.filter(kind.is_in(("first_print", *REVISIONS)))
    cells = changed.group_by(FAMILY.alias("family"), "seasonality", "period_code", "ref_date")
    counted = cells.agg(
        first_prints=(kind == "first_print").sum(), revisions=kind.is_in(REVISIONS).sum()
    )
    fvid = diff.vintage["file_vintage_id"]
    return tuple(
        ObservedCell(
            fvid,
            row["family"],
            row["seasonality"],
            row["period_code"],
            row["ref_date"],
            row["first_prints"],
            row["revisions"],
        )
        for row in counted.sort("seasonality", "ref_date", "family").iter_rows(named=True)
    )


def _in_force(event: ReleaseEvent, events: Iterable[ReleaseEvent]) -> Period | None:
    """The `t_max` in force at an event (C4)."""
    periods = [
        _period(other)
        for other in events
        if other.release_event_id != event.release_event_id
        and other.release_kind in DIFF_KINDS
        and other.geography_family == event.geography_family
        and other.knowledge_time <= event.knowledge_time
        and other.t_max_ref_date is not None
    ]
    return max(periods, default=None)


def _seed_t_max(root: str, event: ReleaseEvent) -> Period:
    """The seed's `t_max`: the latest data release with a `ref_date` at or before `T₀`."""
    calendar = resolved_calendar(root)
    dated = (
        None
        if calendar is None
        else calendar.filter(
            (pl.col("program") == event.program)
            & pl.col("series").is_in(DATA_SERIES[event.program])
            & pl.col("ref_date").is_not_null()
            & (pl.col("scheduled_at") <= event.knowledge_time)
        )
    )
    if dated is None or not dated.height:
        raise DeclarationError(
            f"{event.program}: the calendar declares no release at or before T₀ "
            f"({event.knowledge_time.isoformat()}), so the seed's t_max cannot be declared"
        )
    return native_period(event.program, dated.sort("scheduled_at")["ref_date"][-1])


def _release_t_max(root: str, event: ReleaseEvent) -> Period | None:
    """A `routine` event's matched release's `ref_date`, as a native period; `None` without."""
    calendar = resolved_calendar(root)
    if calendar is None:
        return None
    series = ("jltst",) if event.geography_family == "state" else DATA_SERIES[event.program]
    matched = calendar.filter(
        (pl.col("program") == event.program)
        & pl.col("series").is_in(series)
        & (pl.col("scheduled_at") == event.scheduled_at)
    )["ref_date"].drop_nulls()
    return native_period(event.program, matched[0]) if len(matched) else None


def _newest(diff: VintageDiff, family: str | None) -> Period | None:
    """The vintage's newest period among its rows of one family."""
    days = [day for (held, _), day in diff.newest.items() if held == family]
    return native_period(diff.event.program, max(days)) if days else None


def _period(event: ReleaseEvent) -> Period | None:
    """An event's declared `t_max_*` as a native period; `None` when it is not declared."""
    if event.t_max_ref_date is None:
        return None
    return native_period(event.program, event.t_max_ref_date)


def _label(program: str, period: Period) -> str:
    """A period as a finding shows it, such as `2026 M09`."""
    return f"{period[0]} {period_code(program, period)}"
