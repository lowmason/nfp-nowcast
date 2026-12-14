"""The footprint and its inverse (merge stage S2.3 C2, C3): each program's routine and annual
stages, the JOLTS SA tolerance, and the duality property over 2015–2030 (Req 28).

The sweep is bounded and exhaustive, since the dev group has no property-testing library: every
`t_max` in the span with each of its kinds, against `prints_of` over every period in the span.
"""

from collections import Counter
from datetime import date

import pytest
from bls_stats.core.periods import Period, shift
from bls_stats.native.footprint import (
    SEASONALITIES,
    STATE_RULES,
    Cell,
    Print,
    annual_period,
    footprint,
    native_period,
    period_code,
    prints_of,
    terminal,
    tolerated,
)

FAMILIES = [
    ("ces", None, "interim"),
    ("jolts", "national", "interim"),
    ("jolts", "state", "interim"),
    ("jolts", "state", "national"),
    ("bed", None, "interim"),
    ("qcew", None, "interim"),
]
"""Every (program, family), with the JOLTS state family under each of V11's rules."""


def _stages(cells: tuple[Cell, ...], seasonality: str) -> list[tuple[str, int, int, bool]]:
    """One seasonality's cells as (period, year, revision, window), oldest first."""
    return [
        (c.period_code, c.ref_date.year, c.revision, c.window)
        for c in cells
        if c.seasonality == seasonality
    ]


def _months(first: Period, last: Period, revision: int) -> list[tuple[str, int, int, bool]]:
    """A run of window cells of a monthly program, from `first` to `last` inclusive."""
    out, period = [], first
    while period <= last:
        out.append((f"M{period[1]:02d}", period[0], revision, True))
        period = shift("ces", *period, 1)
    return out


def test_ces_stages_three_months_and_its_m01_release_its_benchmark_window() -> None:
    routine = footprint("ces", (), (2026, 8), None)
    assert {c.geography_family for c in routine} == {None}
    for seasonality in ("S", "U"):
        assert _stages(routine, seasonality) == [
            ("M06", 2026, 2, False),
            ("M07", 2026, 1, False),
            ("M08", 2026, 0, False),
        ]
    annual = footprint("ces", ("benchmark",), (2027, 1), None)
    tail = [("M11", 2026, 2, False), ("M12", 2026, 1, False), ("M01", 2027, 0, False)]
    assert _stages(annual, "U") == _months((2025, 4), (2026, 10), 2) + tail
    assert _stages(annual, "S") == _months((2022, 1), (2026, 10), 2) + tail
    assert footprint("ces", (), (2027, 1), None) == tuple(c for c in annual if not c.window)


def test_jolts_national_stages_two_months_and_its_m01_release_its_window() -> None:
    routine = footprint("jolts", (), (2026, 8), "national")
    for seasonality in ("S", "U"):
        assert _stages(routine, seasonality) == [("M07", 2026, 1, False), ("M08", 2026, 0, False)]
    assert routine[-1].ref_date == date(2026, 8, 31)  # JOLTS's last business day
    annual = footprint("jolts", ("benchmark",), (2027, 1), "national")
    tail = [("M12", 2026, 1, False), ("M01", 2027, 0, False)]
    for seasonality in ("S", "U"):
        assert _stages(annual, seasonality) == _months((2022, 1), (2026, 11), 1) + tail


@pytest.mark.parametrize(
    ("rule", "stages"),
    [
        ("interim", [("M08", 2026, 0, False)]),
        ("national", [("M07", 2026, 1, False), ("M08", 2026, 0, False)]),
    ],
)
def test_the_jolts_state_family_follows_the_rule_v11_sets(rule, stages) -> None:
    for kinds, t_max in (((), (2026, 8)), (("benchmark",), (2027, 1))):
        cells = footprint("jolts", kinds, t_max, "state", state_rule=rule)
        assert not any(c.window for c in cells)  # no state annual event yet
        assert {c.geography_family for c in cells} == {"state"}
    cells = footprint("jolts", (), (2026, 8), "state", state_rule=rule)
    assert _stages(cells, "S") == _stages(cells, "U") == stages
    assert terminal("jolts", "state", (2026, 8), state_rule=rule) == len(stages) - 1
    with pytest.raises(ValueError, match="state rule 'provisional'"):
        footprint("jolts", (), (2026, 8), "state", state_rule="provisional")


def test_bed_stages_its_quarter_and_its_q1_release_its_benchmark_window() -> None:
    assert _stages(footprint("bed", (), (2026, 3), None), "U") == [("Q03", 2026, 0, False)]
    annual = footprint("bed", ("benchmark",), (2026, 1), None)
    quarters = [(f"Q0{q}", 2025, 0, True) for q in (1, 2, 3, 4)]
    assert _stages(annual, "U") == [*quarters, ("Q01", 2026, 0, False)]
    older = [(f"Q0{q}", year, 0, True) for year in range(2021, 2025) for q in (1, 2, 3, 4)]
    assert _stages(annual, "S") == [*older, *quarters, ("Q01", 2026, 0, False)]
    assert annual[-1].ref_date == date(2026, 3, 12)


@pytest.mark.parametrize(
    ("t_max", "stages"),
    [
        (
            (2027, 1),
            [
                ("Q01", 2026, 4),
                ("Q02", 2026, 3),
                ("Q03", 2026, 2),
                ("Q04", 2026, 1),
                ("Q01", 2027, 0),
            ],
        ),
        ((2026, 2), [("Q01", 2026, 1), ("Q02", 2026, 0)]),
        ((2026, 3), [("Q01", 2026, 2), ("Q02", 2026, 1), ("Q03", 2026, 0)]),
        ((2026, 4), [("Q01", 2026, 3), ("Q02", 2026, 2), ("Q03", 2026, 1), ("Q04", 2026, 0)]),
    ],
)
def test_qcew_stages_its_year_to_date_and_its_q1_release_the_prior_year(t_max, stages) -> None:
    cells = footprint("qcew", ("benchmark",), t_max, None)  # QCEW declares no annual event
    assert SEASONALITIES["qcew"] == ("U",)
    assert [(c.period_code, c.ref_date.year, c.revision) for c in cells] == stages
    assert not any(c.window for c in cells)


def test_each_terminal_revision_and_annual_period() -> None:
    assert [terminal("qcew", None, (2026, q)) for q in (1, 2, 3, 4)] == [4, 3, 2, 1]
    assert terminal("ces", None, (2026, 5)) == 2
    assert terminal("jolts", "national", (2026, 5)) == 1
    assert terminal("bed", None, (2026, 2)) == 0
    assert annual_period("ces", None) == annual_period("jolts", "national") == 1
    assert annual_period("bed", None) == 1
    assert annual_period("qcew", None) is None
    assert annual_period("jolts", "state") is None


def test_the_jolts_sa_tolerance_is_a_rule_the_stored_footprint_leaves_out() -> None:
    t_max = (2026, 8)
    staged = {(c.seasonality, c.period_code) for c in footprint("jolts", (), t_max, "national")}
    assert ("S", "M06") not in staged
    assert tolerated("jolts", "national", "S", (2026, 6), t_max)
    assert tolerated("jolts", "national", "S", (2019, 1), t_max)
    assert not tolerated("jolts", "national", "S", (2026, 7), t_max)  # staged, not tolerated
    assert not tolerated("jolts", "national", "U", (2026, 6), t_max)  # NSA is not adjusted
    assert not tolerated("ces", None, "S", (2026, 5), t_max)
    assert not tolerated("jolts", "state", "S", (2026, 6), t_max, state_rule="interim")
    assert tolerated("jolts", "state", "S", (2026, 6), t_max, state_rule="national")


def test_calendar_ref_dates_convert_to_native_periods() -> None:
    assert native_period("ces", date(2026, 8, 12)) == (2026, 8)
    assert native_period("jolts", date(2026, 8, 31)) == (2026, 8)
    assert native_period("bed", date(2025, 12, 12)) == (2025, 4)
    assert native_period("qcew", date(2026, 3, 12)) == (2026, 1)
    assert period_code("ces", (2026, 8)) == "M08"
    assert period_code("qcew", (2026, 1)) == "Q01"


def test_prints_of_lists_a_cells_routine_and_benchmark_prints() -> None:
    assert prints_of("ces", None, "U", (2025, 3)) == (
        Print((2025, 3), (), 0, False),
        Print((2025, 4), (), 1, False),
        Print((2025, 5), (), 2, False),
        Print((2026, 1), ("benchmark",), 2, True),
    )
    assert prints_of("ces", None, "S", (2026, 11)) == (
        Print((2026, 11), (), 0, False),
        Print((2026, 12), (), 1, False),
        Print((2027, 1), (), 2, False),
        Print((2027, 1), ("benchmark",), 2, False),  # a routine slot keeps its stage
        *(Print((year, 1), ("benchmark",), 2, True) for year in range(2028, 2032)),
    )
    assert prints_of("qcew", None, "U", (2026, 2)) == tuple(
        Print(t_max, (), revision, False)
        for revision, t_max in enumerate([(2026, 2), (2026, 3), (2026, 4), (2027, 1)])
    )


def _span(program: str) -> list[Period]:
    """Every period from 2015's first to 2030's last."""
    per_year = 12 if program in ("ces", "jolts") else 4
    return [(year, number) for year in range(2015, 2031) for number in range(1, per_year + 1)]


def _kinds(program: str, family: str | None, t_max: Period) -> list[tuple[str, ...]]:
    """A `t_max`'s kinds: routine alone, and routine plus benchmark at the annual period."""
    if t_max[1] == annual_period(program, family):
        return [(), ("benchmark",)]
    return [()]


@pytest.mark.parametrize(("program", "family", "rule"), FAMILIES)
def test_footprint_and_prints_of_are_dual_over_2015_to_2030(program, family, rule) -> None:
    assert rule in STATE_RULES
    periods = _span(program)
    inside = set(periods)
    staged, printed = Counter(), Counter()  # counted, so a duplicate on either side fails
    for t_max in periods:
        for kinds in _kinds(program, family, t_max):
            for cell in footprint(program, kinds, t_max, family, state_rule=rule):
                assert cell.geography_family == family
                period = native_period(program, cell.ref_date)
                if period in inside:
                    cell_key = (cell.seasonality, period)
                    staged[(t_max, kinds, cell_key, cell.revision, cell.window)] += 1
    for seasonality in SEASONALITIES[program]:
        for period in periods:
            for release in prints_of(program, family, seasonality, period, state_rule=rule):
                if release.t_max in inside:
                    cell_key = (seasonality, period)
                    printed[
                        (release.t_max, release.kinds, cell_key, release.revision, release.window)
                    ] += 1
    assert staged == printed
    assert set(staged.values()) == {1}
    assert len(staged) > len(periods)
