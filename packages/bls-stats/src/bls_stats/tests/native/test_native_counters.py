"""The counters (merge stage S2.3 C5): each of C5's examples, on rows without a store."""

from dataclasses import replace
from datetime import UTC, datetime

import polars as pl
import pytest
from bls_stats.core.periods import Period, ref_date
from bls_stats.native.counters import counters
from bls_stats.native.events import ReleaseEvent
from bls_stats.native.footprint import annual_period, footprint, period_code


def _event(
    program: str,
    kind: str,
    at: datetime,
    t_max: Period,
    kinds: tuple[str, ...] = (),
    family: str | None = None,
) -> ReleaseEvent:
    """A declared event: its `t_max_*`, and a `routine` event's kinds and expected footprint."""
    source = {"seed": "seed", "routine": "scheduled", "out_of_cycle": "observed"}[kind]
    return ReleaseEvent(
        program,
        kind,
        at,
        source,
        secondary_kinds=kinds,
        geography_family=family,
        t_max_period_code=period_code(program, t_max),
        t_max_ref_date=ref_date(program, *t_max),
        expected_footprint=footprint(program, kinds, t_max, family) if kind == "routine" else None,
    )


CES_SEED = _event("ces", "seed", datetime(2026, 9, 23, 22, 46, tzinfo=UTC), (2026, 8))
CPI_DAY = _event("ces", "out_of_cycle", datetime(2026, 10, 15, 12, 30, tzinfo=UTC), (2026, 9))
BED_Q1 = _event(
    "bed", "routine", datetime(2026, 10, 28, 14, 0, tzinfo=UTC), (2026, 1), ("benchmark",)
)
FEB_2027 = _event(
    "ces", "routine", datetime(2027, 2, 5, 13, 30, tzinfo=UTC), (2027, 1), ("benchmark",)
)
FEB_2028 = _event(
    "ces", "routine", datetime(2028, 2, 4, 13, 30, tzinfo=UTC), (2028, 1), ("benchmark",)
)
QCEW_Q1 = _event("qcew", "routine", datetime(2027, 9, 8, 14, 0, tzinfo=UTC), (2027, 1))


def _counted(
    event: ReleaseEvent,
    events: list[ReleaseEvent],
    cells: list[tuple[str, Period]],
    *,
    geography: str = "national",
    state_rule: str = "interim",
) -> list[tuple[int, int]]:
    """Each cell's (`revision`, `benchmark`) on a row the event writes."""
    program = event.program
    rows = pl.DataFrame(
        {
            "program": [program] * len(cells),
            "geographic_type": [geography] * len(cells),
            "seasonality": [seasonality for seasonality, _ in cells],
            "ref_date": [ref_date(program, *period) for _, period in cells],
        }
    )
    applied = counters(event, events, state_rule=state_rule).apply(rows)
    assert applied.schema["revision"] == applied.schema["benchmark"] == pl.Int16
    return applied.select("revision", "benchmark").rows()


EXAMPLES = {
    "a CES seed at Aug 2026": (
        CES_SEED,
        [],
        {
            ("U", (2026, 9)): (0, 0),  # newer than t_max
            ("U", (2026, 8)): (0, 0),
            ("U", (2026, 7)): (1, 0),
            ("S", (2026, 6)): (2, 0),
            ("S", (2019, 3)): (2, 0),
        },
    ),
    "a CES out-of-cycle event on CPI day, Sep 2026 in force": (
        CPI_DAY,
        [CES_SEED],
        {("S", (2026, 9)): (0, 0), ("S", (2026, 8)): (1, 0)},
    ),
    "BED's Q1 2026 benchmark": (
        BED_Q1,
        [],
        {
            ("U", (2026, 1)): (0, 0),
            ("U", (2025, 1)): (0, 1),
            ("U", (2025, 4)): (0, 1),
            ("U", (2024, 4)): (0, 0),
            ("S", (2021, 1)): (0, 1),
            ("S", (2025, 4)): (0, 1),
            ("S", (2020, 4)): (0, 0),
        },
    ),
    "CES's Jan 2027 benchmark": (
        FEB_2027,
        [CES_SEED],
        {
            ("U", (2027, 1)): (0, 0),
            ("S", (2026, 12)): (1, 0),
            ("U", (2026, 11)): (2, 0),
            ("U", (2026, 10)): (2, 1),
            ("S", (2026, 10)): (2, 1),
            ("U", (2025, 3)): (2, 0),  # outside the NSA window: a divergence warn if changed
            ("S", (2025, 3)): (2, 1),
        },
    ),
    "CES's Jan 2028 benchmark": (
        FEB_2028,
        [CES_SEED, FEB_2027],
        {("U", (2026, 12)): (2, 1), ("U", (2026, 10)): (2, 2), ("S", (2026, 10)): (2, 2)},
    ),
    "QCEW's Q1 2027 release": (
        QCEW_Q1,
        [],
        {
            ("U", (2027, 1)): (0, 0),
            ("U", (2026, 4)): (1, 0),
            ("U", (2026, 3)): (2, 0),
            ("U", (2026, 2)): (3, 0),
            ("U", (2026, 1)): (4, 0),
            ("U", (2025, 4)): (1, 0),  # beyond the reach: each at its quarter's terminal revision
            ("U", (2025, 3)): (2, 0),
            ("U", (2025, 2)): (3, 0),
            ("U", (2025, 1)): (4, 0),
        },
    ),
}


@pytest.mark.parametrize("name", EXAMPLES)
def test_each_of_c5s_examples(name) -> None:
    event, events, expected = EXAMPLES[name]
    assert _counted(event, events, list(expected)) == list(expected.values())


def test_the_count_takes_only_benchmark_events_up_to_the_rows_event() -> None:
    june = [("U", (2026, 6))]  # in the NSA windows of both CES benchmarks
    assert _counted(FEB_2027, [FEB_2027, FEB_2028], june) == [(2, 1)]  # a later one never counts
    assert _counted(FEB_2027, [FEB_2027], june) == [(2, 1)]  # its stored copy counts once
    assert _counted(CPI_DAY, [FEB_2027], june) == [(2, 0)]  # CPI day precedes the benchmark
    march = _event("ces", "out_of_cycle", datetime(2027, 3, 1, tzinfo=UTC), (2027, 1))
    assert _counted(march, [CES_SEED, FEB_2027], june) == [(2, 1)]  # an out-of-cycle row counts


def test_the_declared_event_replaces_the_undeclared_copy_the_routine_stored() -> None:
    """The routine stores a vintage's event undeclared before it classifies (S2.2b C4), so at a
    benchmark's first vintage the stored copy has no kinds and no footprint: the declared event's
    window counts."""
    undeclared = replace(
        FEB_2027,
        secondary_kinds=(),
        t_max_period_code=None,
        t_max_ref_date=None,
        expected_footprint=None,
    )
    assert undeclared.release_event_id == FEB_2027.release_event_id  # one event, two copies
    cells = [("U", (2026, 6)), ("U", (2026, 10))]  # inside the NSA window
    assert _counted(FEB_2027, [CES_SEED, undeclared], cells) == [(2, 1), (2, 1)]


def test_jolts_counts_each_family_by_its_own_rule() -> None:
    event = _event(
        "jolts",
        "routine",
        datetime(2027, 3, 10, 14, 0, tzinfo=UTC),
        (2027, 1),
        ("benchmark",),
        "national",
    )
    cells = [("S", (2027, 1)), ("S", (2026, 12)), ("S", (2026, 11)), ("U", (2021, 12))]
    assert _counted(event, [], cells) == [(0, 0), (1, 0), (1, 1), (1, 0)]
    state = _counted(event, [], cells, geography="state")
    assert state == [(0, 0), (0, 0), (0, 0), (0, 0)]  # interim: t_max alone, and no window
    national_rule = _counted(event, [], cells, geography="state", state_rule="national")
    assert national_rule == [(0, 0), (1, 0), (1, 0), (1, 0)]


@pytest.mark.parametrize("event", [CES_SEED, BED_Q1, QCEW_Q1], ids=["ces", "bed", "qcew"])
def test_the_counters_refuse_an_unknown_state_rule(event) -> None:
    with pytest.raises(ValueError, match="state rule"):
        counters(event, [], state_rule="bogus")


@pytest.mark.parametrize(
    ("program", "family", "state_rule"),
    [
        ("ces", None, "interim"),
        ("jolts", "national", "interim"),
        ("jolts", "state", "interim"),
        ("jolts", "state", "national"),
        ("bed", None, "interim"),
        ("qcew", None, "interim"),
    ],
)
def test_each_staged_cells_counters_are_its_stage_and_its_window(
    program, family, state_rule
) -> None:
    """`revision` and `footprint` are computed apart: each staged cell's agree, 2025–2026."""
    per_year = 4 if program in ("bed", "qcew") else 12
    for t_max in [(year, number) for year in (2025, 2026) for number in range(1, per_year + 1)]:
        kinds = ("benchmark",) if t_max[1] == annual_period(program, family) else ()
        event = _event(program, "routine", datetime(2027, 1, 1, tzinfo=UTC), t_max, kinds, family)
        cells = footprint(program, kinds, t_max, family, state_rule=state_rule)
        rows = pl.DataFrame(
            {
                "program": [program] * len(cells),
                "geographic_type": ["state" if family == "state" else "national"] * len(cells),
                "seasonality": [cell.seasonality for cell in cells],
                "ref_date": [cell.ref_date for cell in cells],
            }
        )
        applied = counters(event, [], state_rule=state_rule).apply(rows)
        assert applied["revision"].to_list() == [cell.revision for cell in cells], t_max
        assert applied["benchmark"].to_list() == [int(cell.window) for cell in cells], t_max
