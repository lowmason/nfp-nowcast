"""Req 13's footprint and its structural inverse (BLS Req 13; merge stage S2.3 C2, C3).

Pure: it reads no store and no clock. A period is a `core.periods` pair, `(year, month)` or
`(year, quarter)`, and a cell is one (`geography_family`, `seasonality`, period) of a program.

**`footprint(program, kinds, t_max, family)`** is what a `routine` release stages: each cell with
its `revision`, counted back from `t_max`, and a `window` flag.
- **The routine stages** are `t_max` and the periods before it down to the reach: CES `t_max−2`,
  JOLTS's national family `t_max−1`, BED `t_max` alone, and QCEW the year to date, which its Q1
  release extends back to the prior year's Q1. The JOLTS state family's reach is the rule V11's
  probe sets (C10): `national` takes national's stages, and `interim` stages `t_max` alone.
- **The terminal revision** is the last routine stage: CES 2, JOLTS 1 (0 for the state family
  under `interim`), BED 0, and QCEW per quarter, Q1 4, Q2 3, Q3 2 and Q4 1. "Final" means the
  terminal revision (invariant 16).
- **An annual event** (`benchmark` among its kinds, at the family's annual period: M01, or Q1
  for BED) also stages its window, each cell at the terminal revision with `window` set. The
  window starts where the routine stages end, so a routine slot keeps its stage. QCEW and the
  JOLTS state family declare no annual event.
- **JOLTS's concurrent adjustment** may move SA cells older than `t_max−1` at a routine national
  release. `tolerated` says which: they are not staged, since a JOLTS release does not carry
  them (P1), and no rule counts them.

Every reach is a lower bound (Req 13): a change outside a footprint is a warn, never a block.

**`prints_of(program, family, seasonality, period)`** is the inverse: every release that stages a
cell, computed by its own arithmetic rather than by searching `footprint`. The duality property
(Req 28) is that the two agree.
"""

from dataclasses import dataclass
from datetime import date

import polars as pl

from bls_stats.core.periods import Period, ref_date, shift
from bls_stats.registry import REGISTRY, Frequency

STATE_RULES: tuple[str, ...] = ("interim", "national")
"""The JOLTS state family's rules (C10): Req 13's interim rule, which stages `t_max` alone, or
national's routine stages and SA tolerance."""

JOLTS_STATE_RULE: str = "interim"
"""The JOLTS state family's rule, which V11's probe set (C10; its record is the BLS spec's V11):
Req 13's interim rule."""

SEASONALITIES: dict[str, tuple[str, ...]] = {
    "ces": ("S", "U"),
    "jolts": ("S", "U"),
    "bed": ("S", "U"),
    "qcew": ("U",),
}
"""Each program's seasonalities: a row's `seasonality`, `S` or `U`; QCEW's rows are all `U`."""

FAMILIES: dict[str, tuple[str | None, ...]] = {
    "ces": (None,),
    "jolts": ("national", "state"),
    "bed": (None,),
    "qcew": (None,),
}
"""Each program's geography families: JOLTS's two, and none for the other programs."""

FAMILY: pl.Expr = (
    pl.when(pl.col("program") != "jolts")
    .then(pl.lit(None, pl.String))
    .when(pl.col("geographic_type") == "state")
    .then(pl.lit("state"))
    .otherwise(pl.lit("national"))
)
"""A native row's geography family: `state` for a JOLTS row whose `geographic_type` is `state`,
`national` for any other JOLTS row, and null for the other programs."""

_ROUTINE = {("ces", None): 3, ("jolts", "national"): 2, ("bed", None): 1}
_ANNUAL = {("ces", None), ("jolts", "national"), ("bed", None)}
# Each annual window's first and last period, as offsets from the annual release's `t_max`.
_WINDOWS = {
    ("ces", None, "U"): (-21, -3),
    ("ces", None, "S"): (-60, -3),
    ("jolts", "national", "U"): (-60, -2),
    ("jolts", "national", "S"): (-60, -2),
    ("bed", None, "U"): (-4, -1),
    ("bed", None, "S"): (-20, -1),
}


@dataclass(frozen=True)
class Cell:
    """One cell a release stages (C2), as `expected_footprint` stores it.

    Attributes:
        geography_family: `national` or `state` for JOLTS; `None` for the other programs.
        seasonality: `S` or `U`.
        period_code: The native period, such as `M08` or `Q01`.
        ref_date: The period's `ref_date`.
        revision: Its stage at the release: 0 at `t_max`, counting back.
        window: Whether it is an annual event's window cell rather than a routine stage.
    """

    geography_family: str | None
    seasonality: str
    period_code: str
    ref_date: date
    revision: int
    window: bool


@dataclass(frozen=True)
class Print:
    """One release that stages a cell (C3).

    Attributes:
        t_max: The release's `t_max`.
        kinds: Its secondary kinds: none, or `benchmark`.
        revision: The cell's stage there.
        window: Whether the cell is one of its window cells.
    """

    t_max: Period
    kinds: tuple[str, ...]
    revision: int
    window: bool


def footprint(
    program: str,
    kinds: tuple[str, ...],
    t_max: Period,
    family: str | None,
    *,
    state_rule: str = JOLTS_STATE_RULE,
) -> tuple[Cell, ...]:
    """The cells a `routine` release of one family stages (C2).

    Args:
        program: A registry program.
        kinds: The release's secondary kinds. Its window is staged when they hold `benchmark`
            and `t_max` is the family's annual period.
        t_max: The release's `t_max`.
        family: A family of the program (`FAMILIES`).
        state_rule: The JOLTS state family's rule (`STATE_RULES`).

    Returns:
        Each seasonality's cells, by seasonality and then `ref_date`.

    Raises:
        ValueError: The state rule is not one of `STATE_RULES`.
    """
    cells = []
    annual = "benchmark" in kinds and t_max[1] == annual_period(program, family)
    last = terminal(program, family, t_max, state_rule=state_rule)
    for seasonality in SEASONALITIES[program]:
        for stage in range(_stages(program, family, t_max, state_rule)):
            period = shift(program, *t_max, -stage)
            cells.append(_cell(program, family, seasonality, period, stage, False))
        if annual:
            first, final = _WINDOWS[(program, family, seasonality)]
            for offset in range(first, final + 1):
                period = shift(program, *t_max, offset)
                cells.append(_cell(program, family, seasonality, period, last, True))
    return tuple(sorted(cells, key=lambda cell: (cell.seasonality, cell.ref_date)))


def prints_of(
    program: str,
    family: str | None,
    seasonality: str,
    period: Period,
    *,
    state_rule: str = JOLTS_STATE_RULE,
) -> tuple[Print, ...]:
    """Every release that stages one cell, by `footprint`'s inverse arithmetic (C3).

    A routine release stages the cell at each `t_max` from its period to its terminal revision.
    At the family's annual period that release is listed twice, with and without `benchmark`.
    An annual release also stages it in each window that holds it.

    Args:
        program: A registry program.
        family: A family of the program.
        seasonality: `S` or `U`.
        period: The cell's period.
        state_rule: The JOLTS state family's rule.

    Returns:
        The releases, by `t_max`, then kinds.

    Raises:
        ValueError: The state rule is not one of `STATE_RULES`.
    """
    last = terminal(program, family, period, state_rule=state_rule)
    annual = annual_period(program, family)
    prints = []
    for stage in range(last + 1):
        t_max = shift(program, *period, stage)
        prints.append(Print(t_max, (), stage, False))
        if t_max[1] == annual:
            prints.append(Print(t_max, ("benchmark",), stage, False))
    if annual is not None:
        first, final = _WINDOWS[(program, family, seasonality)]
        # The cell lies in the window of `t` when t + first ≤ period ≤ t + final.
        low, high = shift(program, *period, -final), shift(program, *period, -first)
        for year in range(low[0], high[0] + 1):
            if low <= (year, annual) <= high:
                prints.append(Print((year, annual), ("benchmark",), last, True))
    return tuple(sorted(prints, key=lambda release: (release.t_max, release.kinds)))


def terminal(
    program: str, family: str | None, period: Period, *, state_rule: str = JOLTS_STATE_RULE
) -> int:
    """A cell's terminal revision: its last routine stage (C2).

    Args:
        program: A registry program.
        family: A family of the program.
        period: The cell's period: QCEW's terminal revision depends on its quarter.
        state_rule: The JOLTS state family's rule.

    Returns:
        CES 2, JOLTS 1 (the state family 0 under `interim`), BED 0, and QCEW `5 − quarter`.

    Raises:
        ValueError: The state rule is not one of `STATE_RULES`.
    """
    _check(state_rule)
    if program == "qcew":
        return 5 - period[1]
    if family == "state" and state_rule == "interim":
        return 0
    return _ROUTINE[(program, "national" if family == "state" else family)] - 1


def annual_period(program: str, family: str | None) -> int | None:
    """The period number of a family's annual event, M01 or Q1 (C4); `None` when it has none.

    Args:
        program: A registry program.
        family: A family of the program.

    Returns:
        1 for CES, the JOLTS national family and BED; `None` for QCEW and the JOLTS state family.
    """
    return 1 if (program, family) in _ANNUAL else None


def tolerated(
    program: str,
    family: str | None,
    seasonality: str,
    period: Period,
    t_max: Period,
    *,
    state_rule: str = JOLTS_STATE_RULE,
) -> bool:
    """Whether JOLTS's concurrent adjustment may move a cell at a routine national release (C2).

    Args:
        program: A registry program.
        family: The cell's family.
        seasonality: The cell's seasonality.
        period: The cell's period.
        t_max: The release's `t_max`.
        state_rule: The JOLTS state family's rule: the state family shares national's tolerance
            only under `national`.

    Returns:
        Whether the cell is a JOLTS SA cell older than `t_max−1`, of the national family or of
        the state family under `national`.

    Raises:
        ValueError: The state rule is not one of `STATE_RULES`.
    """
    _check(state_rule)
    if program != "jolts" or seasonality != "S":
        return False
    if family == "state" and state_rule == "interim":
        return False
    return period < shift(program, *t_max, -1)


def native_period(program: str, day: date) -> Period:
    """The native period a `ref_date` falls in: its month, or its quarter.

    Args:
        program: A registry program.
        day: A `ref_date`, such as a calendar release's or an event's `t_max_ref_date`.

    Returns:
        `(year, month)` for a monthly program, `(year, quarter)` for a quarterly one.
    """
    if REGISTRY[program].frequency == Frequency.MONTHLY:
        return day.year, day.month
    return day.year, (day.month - 1) // 3 + 1


def period_code(program: str, period: Period) -> str:
    """A period's native `period_code`: `M01`–`M12`, or `Q01`–`Q04`.

    Args:
        program: A registry program.
        period: The period.

    Returns:
        The code.
    """
    letter = "M" if REGISTRY[program].frequency == Frequency.MONTHLY else "Q"
    return f"{letter}{period[1]:02d}"


def _stages(program: str, family: str | None, t_max: Period, state_rule: str) -> int:
    """How many routine stages a release of `t_max` has: QCEW's depend on its quarter."""
    if program == "qcew":
        return 5 if t_max[1] == 1 else t_max[1]
    return terminal(program, family, t_max, state_rule=state_rule) + 1


def _cell(
    program: str,
    family: str | None,
    seasonality: str,
    period: Period,
    revision: int,
    window: bool,
) -> Cell:
    code, day = period_code(program, period), ref_date(program, *period)
    return Cell(family, seasonality, code, day, revision, window)


def _check(state_rule: str) -> None:
    if state_rule not in STATE_RULES:
        raise ValueError(f"state rule {state_rule!r} is not one of {STATE_RULES}")
