"""The counters on the rows a commit writes (BLS Req 13; merge stage S2.3 C5).

A row written under event `e` carries two counters:
- **`revision`** is the row's (family, seasonality, period) stage in the routine footprint at
  `e`'s `t_max_*`. A `routine` event uses its own footprint; the `seed` event and an
  `out_of_cycle` event use the routine footprint at their `t_max_*`. A period older than the
  reach, JOLTS's tolerated SA cells included, takes the terminal revision, and a period newer
  than `t_max_*` takes 0.
- **`benchmark`** is the number of the program's `routine` events `b` with `benchmark` among
  their kinds, at or before `e` by `knowledge_time`, whose `expected_footprint` marks the row's
  cell `window`. `e` counts when it is one. Seed and archive events never count, so a seed row is
  0, and a routine slot of a benchmark release keeps its count (AB §6.3).

Both are column expressions over `ref_date`, `seasonality` and the family (`FAMILY`):
`revision` is period arithmetic against `t_max_*`, clamped at the terminal revision (per quarter
for QCEW), and `benchmark` a sum of range tests, one per counted event's window per (family,
seasonality). `Counters.apply` adds them as two `Int16` columns, with no join and no copy of the
rows (C12).
"""

from collections.abc import Iterable
from dataclasses import dataclass

import polars as pl

from bls_stats.native.events import ReleaseEvent
from bls_stats.native.footprint import FAMILY, JOLTS_STATE_RULE, native_period, terminal
from bls_stats.registry import REGISTRY, Frequency


@dataclass(frozen=True)
class Counters:
    """The two counter expressions one commit applies to its rows (C5).

    Attributes:
        revision: The rows' `revision`.
        benchmark: The rows' `benchmark`.
    """

    revision: pl.Expr
    benchmark: pl.Expr

    def apply(self, rows: pl.DataFrame) -> pl.DataFrame:
        """The rows with their counters set.

        Args:
            rows: Rows with `ref_date`, `seasonality`, `program` and `geographic_type`.

        Returns:
            The rows, with `revision` and `benchmark` set as `Int16`, in place where the rows
            hold them.
        """
        return rows.with_columns(
            revision=self.revision.cast(pl.Int16), benchmark=self.benchmark.cast(pl.Int16)
        )


def counters(
    event: ReleaseEvent, events: Iterable[ReleaseEvent], *, state_rule: str = JOLTS_STATE_RULE
) -> Counters:
    """The counters for the rows a declared event writes (C5).

    Args:
        event: The declared event `e`: its `t_max_*`, and a `routine` event's kinds and
            `expected_footprint`, are set.
        events: The program's stored events. A stored copy of `e` is replaced by `event`.
        state_rule: The JOLTS state family's rule (`STATE_RULES`).

    Returns:
        The two expressions.

    Raises:
        ValueError: The state rule is not one of `STATE_RULES`.
    """
    held = {other.release_event_id: other for other in events}
    held[event.release_event_id] = event
    counted = [
        other
        for other in held.values()
        if other.release_kind == "routine"
        and "benchmark" in other.secondary_kinds
        and other.knowledge_time <= event.knowledge_time
    ]
    return Counters(_revision(event, state_rule), _benchmark(counted))


def _revision(event: ReleaseEvent, state_rule: str) -> pl.Expr:
    """`revision`: the periods back from `t_max_*`, from 0 up to the row's terminal revision."""
    program = event.program
    year, number = native_period(program, event.t_max_ref_date)
    day = pl.col("ref_date")
    if REGISTRY[program].frequency == Frequency.MONTHLY:
        per_year, period = 12, day.dt.month().cast(pl.Int32)
    else:
        per_year, period = 4, (day.dt.month().cast(pl.Int32) - 1) // 3 + 1
    back = (year * per_year + number) - (day.dt.year().cast(pl.Int32) * per_year + period)
    t_max = (year, number)
    if program == "qcew":
        last = period.replace_strict(
            {q: terminal(program, None, (year, q), state_rule=state_rule) for q in range(1, 5)}
        )
    elif program == "jolts":
        state = terminal(program, "state", t_max, state_rule=state_rule)
        national = terminal(program, "national", t_max, state_rule=state_rule)
        last = pl.when(FAMILY == "state").then(state).otherwise(national)
    else:
        last = pl.lit(terminal(program, None, t_max, state_rule=state_rule))
    return back.clip(0, last)


def _benchmark(counted: list[ReleaseEvent]) -> pl.Expr:
    """`benchmark`: one range test per counted event's window per (family, seasonality)."""
    tests = [pl.lit(0, pl.Int16)]
    for other in counted:
        windows: dict[tuple[str | None, str], list] = {}
        for cell in other.expected_footprint or ():
            if cell.window:
                key = (cell.geography_family, cell.seasonality)
                windows.setdefault(key, []).append(cell.ref_date)
        for (family, seasonality), days in windows.items():
            held = (
                FAMILY.eq_missing(pl.lit(family, pl.String))
                & (pl.col("seasonality") == seasonality)
                & pl.col("ref_date").is_between(min(days), max(days))
            )
            tests.append(held.cast(pl.Int16))
    return pl.sum_horizontal(tests)
