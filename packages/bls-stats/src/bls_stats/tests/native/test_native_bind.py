"""Binding each observed vintage to its release event (merge stage S2.2b C2, C3).

The rule's cases run on `bind_vintages`, the pure core, over in-memory vintages and a resolved
calendar: each scenario is a `World`. Times are US Eastern wall-clock times (`_et`). The seed's
selection and a persisted binding run on a fixture root, and the real seed on the live root
(C18).
"""

import hashlib
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import polars as pl
import pytest
from bls_stats.capture.calendar import RESOLVED_SCHEMA
from bls_stats.capture.ledger import Ledger, file_vintage_row
from bls_stats.native.bind import (
    REVISIONS_CSV_KEY,
    BindError,
    Binding,
    Seed,
    bind,
    bind_vintages,
    seed_of,
)
from bls_stats.native.events import ReleaseEvent, put_event
from bls_stats.registry import REGISTRY
from native_doubles import archived_store, live_root
from seed_doubles import RUN, log_run

EASTERN = ZoneInfo("America/New_York")
TOLERANCE = timedelta(hours=6)
CES_DATA, CES_SERIES = "ces/ce.data.0.AllCESSeries", "ces/ce.series"
CES_INDUSTRY, PREBMK = "ces/ce.industry", "ces/prebmk.htm"
JOLTS_DATA = "jolts/jt.data.1.AllItems"
QCEW_2025, QCEW_2026 = "qcew/2025_qtrly_singlefile.zip", "qcew/2026_qtrly_singlefile.zip"


def _et(month: int, day: int, hour: int, minute: int = 0, year: int = 2026) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=EASTERN).astimezone(UTC)


T0 = _et(9, 23, 18, 55)  # the seed's T₀, on the evening of 2026-09-23


def _vintage(key: str, sequence: int, at: datetime) -> dict:
    return {
        "file_vintage_id": hashlib.sha256(f"{key}|{sequence}".encode()).hexdigest(),
        "program": key.split("/")[0],
        "artifact_key": key,
        "artifact_class": "observed",
        "sequence": sequence,
        "first_observed_at": at,
        "http_last_modified": None,
        "release_event_id": None,
        "parse_state": "pending",
        "parse_error": None,
    }


def _calendar(*releases: tuple[str, str, datetime | date]) -> pl.DataFrame:
    """Resolved rows of (program, series, instant), a date standing for a row with no time."""
    rows = []
    for program, series, at in releases:
        timed = isinstance(at, datetime)
        rows.append(
            {
                "program": program,
                "series": series,
                "release_date": at.astimezone(EASTERN).date() if timed else at,
                "ref_date": None,
                "scheduled_at": at if timed else None,
                "full_data_available_date": None,
                "sources": ["bls_ics"],
            }
        )
    return pl.DataFrame(rows, schema=RESOLVED_SCHEMA)


@dataclass(frozen=True)
class World:
    """One case: the vintages to bind, the calendar, and the seed's vintages before them."""

    vintages: tuple[dict, ...]
    calendar: pl.DataFrame | None
    seeded: tuple[dict, ...] = ()

    def bind(self, events: dict[str, ReleaseEvent] | None = None, cut: int = 0) -> list[Binding]:
        """Bind the case; with `cut`, after its first `cut` bindings were persisted."""
        members = frozenset(v["file_vintage_id"] for v in self.seeded)
        vintages = [*self.seeded, *self.vintages]
        stored = dict(events or {})
        if cut:
            first = bind_vintages(
                vintages,
                seed=self._seed(members),
                calendar=self.calendar,
                events=stored,
                tolerance=TOLERANCE,
            )[:cut]
            for n, binding in enumerate(first):
                event = binding.event
                vintages[n] = {**vintages[n], "release_event_id": event and event.release_event_id}
                if event is not None:
                    stored[event.release_event_id] = event
        bound = bind_vintages(
            vintages,
            seed=self._seed(members),
            calendar=self.calendar,
            events=stored,
            tolerance=TOLERANCE,
        )
        return bound[len(self.seeded) :]

    def _seed(self, members: frozenset[str]) -> Seed:
        program = (self.seeded or self.vintages)[0]["program"]
        return Seed(program, RUN, members, T0)


def _shape(binding: Binding) -> tuple:
    event = binding.event
    return (
        event.release_kind,
        event.knowledge_time,
        event.knowledge_time_source,
        event.knowledge_time_flags,
    )


EMPSIT = _calendar(("ces", "empsit", _et(10, 2, 8, 30)))


def on_time() -> World:
    return World((_vintage(CES_DATA, 20, _et(10, 2, 11, 2)),), EMPSIT)


def catalog_first() -> World:
    series = _vintage(CES_SERIES, 20, _et(10, 2, 11, 1))
    return World((series, _vintage(CES_DATA, 21, _et(10, 2, 11, 2))), EMPSIT)


def cpi_day() -> World:
    first = _vintage(CES_DATA, 20, _et(10, 2, 11, 2))
    return World((first, _vintage(CES_DATA, 21, _et(10, 14, 11, 3))), EMPSIT)


def after_a_sleep() -> World:
    return World((_vintage(CES_DATA, 20, _et(10, 4, 11, 0)),), EMPSIT)


def next_run() -> World:
    first = _vintage(QCEW_2026, 60, _et(12, 2, 11, 5))
    second = _vintage(QCEW_2025, 61, _et(12, 3, 11, 5))
    return World((first, second), _calendar(("qcew", "cewqtr", _et(12, 2, 10, 0))))


def before_release() -> World:
    early = _vintage(CES_DATA, 20, _et(10, 2, 7, 0))
    return World((early, _vintage(CES_DATA, 21, _et(10, 2, 11, 0))), EMPSIT)


def catalog_only() -> World:
    due = _vintage(CES_INDUSTRY, 20, _et(10, 2, 11, 1))
    return World((due, _vintage(CES_INDUSTRY, 21, _et(10, 20, 11, 1))), EMPSIT)


def one_run() -> World:
    due = (
        _vintage(CES_INDUSTRY, 20, _et(10, 2, 11, 1)),
        _vintage(CES_SERIES, 21, _et(10, 2, 11, 2)),
    )
    industry = _vintage(CES_INDUSTRY, 22, _et(10, 20, 11, 1))
    series = _vintage(CES_SERIES, 23, _et(10, 20, 11, 2))
    again = _vintage(CES_INDUSTRY, 24, _et(10, 20, 11, 5))
    return World((*due, industry, series, again), EMPSIT)


def announcements() -> World:
    industry = _vintage(CES_INDUSTRY, 20, _et(8, 27, 11, 0, year=2027))
    matched = _vintage(PREBMK, 21, _et(8, 27, 11, 1, year=2027))
    unmatched = _vintage(PREBMK, 22, _et(9, 3, 11, 1, year=2027))
    prebmk = _calendar(("ces", "prebmk", _et(8, 27, 10, 0, year=2027)))
    return World((industry, matched, unmatched), prebmk)


def jolts_families() -> World:
    calendar = _calendar(
        ("jolts", "jltst", _et(10, 21, 10, 0)), ("jolts", "jolts", _et(11, 3, 10, 0))
    )
    state = _vintage(JOLTS_DATA, 30, _et(10, 21, 11, 2))
    national = _vintage(JOLTS_DATA, 31, _et(11, 3, 11, 2))
    return World((state, national, _vintage(JOLTS_DATA, 32, _et(11, 10, 11, 2))), calendar)


def t0_floor() -> World:
    seeded = _vintage(REVISIONS_CSV_KEY, 49, T0)
    later = _vintage(REVISIONS_CSV_KEY, 50, _et(9, 24, 13, 31))
    return World((later,), _calendar(("qcew", "cewqtr", _et(8, 28, 10, 0))), (seeded,))


def untimed() -> World:
    calendar = _calendar(("ces", "empsit", date(2026, 10, 2)))
    return World((_vintage(CES_DATA, 20, _et(10, 2, 11, 0)),), calendar)


SCENARIOS = (
    on_time,
    catalog_first,
    cpi_day,
    after_a_sleep,
    next_run,
    before_release,
    catalog_only,
    one_run,
    announcements,
    jolts_families,
    t0_floor,
    untimed,
)


def test_a_release_captured_on_time_binds_at_its_scheduled_instant() -> None:
    (binding,) = on_time().bind()
    assert (binding.role, binding.form, binding.new) == ("data", "data", True)
    assert _shape(binding) == ("routine", _et(10, 2, 8, 30), "scheduled", ())
    event = binding.event
    assert (event.scheduled_at, event.first_observed_at) == (_et(10, 2, 8, 30), _et(10, 2, 11, 2))
    assert (event.geography_family, event.t_max_period_code, event.secondary_kinds) == (
        None,
        None,
        (),
    )


def test_the_catalog_creates_the_event_and_the_data_file_joins_it() -> None:
    series, data = catalog_first().bind()
    assert (series.form, data.form) == ("catalog", "data")
    assert series.event == data.event
    assert _shape(data) == ("routine", _et(10, 2, 8, 30), "scheduled", ())
    assert data.event.first_observed_at == _et(10, 2, 11, 1)  # the creator's clock


def test_a_second_print_before_the_next_release_is_out_of_cycle() -> None:
    first, rewrite = cpi_day().bind()
    assert _shape(first) == ("routine", _et(10, 2, 8, 30), "scheduled", ())
    assert _shape(rewrite) == ("out_of_cycle", _et(10, 14, 11, 3), "observed", ())
    assert rewrite.event.scheduled_at is None


def test_a_release_first_captured_after_a_two_day_sleep_is_late() -> None:
    (binding,) = after_a_sleep().bind()
    assert _shape(binding) == ("routine", _et(10, 4, 11, 0), "observed", ("late_artifact",))
    assert binding.event.scheduled_at == _et(10, 2, 8, 30)


def test_a_later_runs_file_of_the_same_release_is_out_of_cycle_never_dated_back() -> None:
    first, second = next_run().bind()
    assert _shape(first) == ("routine", _et(12, 2, 10, 0), "scheduled", ())
    assert _shape(second) == ("out_of_cycle", _et(12, 3, 11, 5), "observed", ())


def test_a_capture_before_its_release_is_out_of_cycle_and_the_next_binds_on_time() -> None:
    early, due = before_release().bind()
    assert _shape(early) == ("out_of_cycle", _et(10, 2, 7, 0), "observed", ())
    assert _shape(due) == ("routine", _et(10, 2, 8, 30), "scheduled", ())


def test_a_catalog_only_change_is_out_of_cycle() -> None:
    due, change = catalog_only().bind()
    assert (due.form, change.form) == ("catalog", "catalog")
    assert _shape(due) == ("routine", _et(10, 2, 8, 30), "scheduled", ())
    assert _shape(change) == ("out_of_cycle", _et(10, 20, 11, 1), "observed", ())


def test_out_of_cycle_vintages_of_one_run_share_an_event_but_never_a_print() -> None:
    *_, industry, series, again = one_run().bind()
    assert _shape(industry) == ("out_of_cycle", _et(10, 20, 11, 1), "observed", ())
    assert series.event == industry.event
    assert _shape(again) == ("out_of_cycle", _et(10, 20, 11, 5), "observed", ())


def test_an_announcement_binds_its_own_event_matched_or_not() -> None:
    industry, matched, unmatched = announcements().bind()
    assert matched.form == unmatched.form == "announcement"
    assert _shape(industry)[0] == "out_of_cycle"  # an announcement never joins it
    assert _shape(matched) == ("announcement", _et(8, 27, 10, 0, year=2027), "scheduled", ())
    assert _shape(unmatched) == ("announcement", _et(9, 3, 11, 1, year=2027), "observed", ())


def test_a_jltst_match_is_state_and_every_other_jolts_event_national() -> None:
    state, national, rewrite = jolts_families().bind()
    families = [b.event.geography_family for b in (state, national, rewrite)]
    assert families == ["state", "national", "national"]
    assert _shape(rewrite)[0] == "out_of_cycle"
    assert Seed("jolts", RUN, frozenset(), T0).event.geography_family == "national"


def test_the_revisions_csv_after_the_seed_matches_no_release_before_t0() -> None:
    (later,) = t0_floor().bind()
    assert later.form == "revisions_csv"
    assert _shape(later) == ("out_of_cycle", _et(9, 24, 13, 31), "observed", ())


def test_a_release_with_no_scheduled_at_matches_no_vintage() -> None:
    (binding,) = untimed().bind()
    assert _shape(binding) == ("out_of_cycle", _et(10, 2, 11, 0), "observed", ())


def test_a_seed_vintage_binds_to_the_seed_event_and_its_revisions_csv_to_none() -> None:
    data, csv = _vintage(QCEW_2025, 45, T0), _vintage(REVISIONS_CSV_KEY, 49, T0)
    seed = Seed("qcew", RUN, frozenset({data["file_vintage_id"], csv["file_vintage_id"]}), T0)
    bound = bind_vintages([data, csv], seed=seed, calendar=None, events={}, tolerance=TOLERANCE)
    assert [(b.role, b.form, b.new) for b in bound] == [
        ("seed", "data", True),
        ("seed", "revisions_csv", False),
    ]
    assert (bound[0].event, bound[1].event) == (seed.event, None)
    assert _shape(bound[0]) == ("seed", T0, "seed", ())
    assert (seed.event.scheduled_at, seed.event.first_observed_at) == (None, T0)


def test_a_set_release_event_id_is_kept() -> None:
    kept = ReleaseEvent("ces", "out_of_cycle", _et(10, 2, 7, 0), "observed")
    vintage = {**on_time().vintages[0], "release_event_id": kept.release_event_id}
    world = World((vintage,), EMPSIT)
    (binding,) = world.bind({kept.release_event_id: kept})
    assert (binding.event, binding.new) == (kept, False)  # the rule alone would give 08:30
    with pytest.raises(BindError, match="names no stored event"):
        world.bind()


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s.__name__)
def test_binding_twice_or_after_a_persisted_prefix_gives_the_same_events(scenario) -> None:
    world = scenario()
    events = [b.event for b in world.bind()]
    assert [b.event for b in world.bind()] == events
    for cut in range(1, len(world.seeded) + len(world.vintages)):
        assert [b.event for b in world.bind(cut=cut)] == events


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s.__name__)
def test_every_instant_is_a_schedule_an_observation_or_t0_within_tolerance(scenario) -> None:
    """N3's sources and N2's window, over every case: `early_artifact` is unreachable."""
    bound = scenario().bind()
    observed = {b.vintage["first_observed_at"] for b in bound}
    for binding in bound:
        event, f = binding.event, binding.vintage["first_observed_at"]
        if event is None or event.release_kind == "seed":
            continue
        assert event.knowledge_time in {event.scheduled_at, *observed, T0}
        assert f - TOLERANCE <= event.knowledge_time <= f
        assert "early_artifact" not in event.knowledge_time_flags


def test_the_seed_is_the_first_capture_runs_vintages_at_t0(tmp_path) -> None:
    root = str(tmp_path)
    rows = archived_store(tmp_path)
    log_run(root, rows)
    later = file_vintage_row(
        program="ces",
        artifact_key=CES_INDUSTRY,
        url="https://download.bls.gov/pub/time.series/ce/ce.industry",
        wire_sha256="a" * 64,
        content_sha256="b" * 64,
        byte_size=1,
        content_encoding=None,
        http_last_modified=None,
        etag=None,
        sequence=9,
        first_observed_at=_et(9, 24, 11, 2),
    )
    Ledger(root).append_file_vintage(later)
    log_run(root, [later], "20260924T150000.000000Z")
    seed = seed_of(root, "ces")
    ces = [row for row in rows if row["program"] == "ces"]
    assert seed.run_id == RUN
    assert seed.members == {row["file_vintage_id"] for row in ces}
    assert seed.t0 == max(row["first_observed_at"] for row in ces)
    assert seed_of(root, "jolts").t0 == datetime(2026, 9, 23, 22, 47, 43, 397748, tzinfo=UTC)
    put_event(root, seed.event)
    bound = bind(root, "ces")
    assert [(b.role, b.vintage["sequence"]) for b in bound] == [
        ("seed", 1),
        ("seed", 4),
        ("seed", 8),
        ("catalog", 9),
    ]
    assert {b.event for b in bound[:3]} == {seed.event}
    assert _shape(bound[3])[0] == "out_of_cycle"
    assert [b.vintage["sequence"] for b in bind(root, "ces", through=4)] == [1, 4]


def test_a_program_with_no_capture_has_no_seed(tmp_path) -> None:
    root = str(tmp_path)
    assert seed_of(root, "ces") is None
    archived_store(tmp_path)
    assert seed_of(root, "ces") is None  # vintages, but no fetch_log
    with pytest.raises(BindError, match="no seed"):
        bind(root, "ces")


def test_every_program_binds_within_six_hours() -> None:
    assert {spec.tolerance for spec in REGISTRY.values()} == {timedelta(hours=6)}


PLAN_25_T0 = {
    "ces": datetime(2026, 9, 23, 22, 46, 59, 324222, tzinfo=UTC),
    "jolts": datetime(2026, 9, 23, 22, 47, 43, 397748, tzinfo=UTC),
    "bed": datetime(2026, 9, 23, 22, 48, 43, 487450, tzinfo=UTC),
    "qcew": datetime(2026, 9, 23, 22, 55, 15, 669427, tzinfo=UTC),
}


@pytest.mark.real_store
def test_the_real_seed_is_plan_25s_run() -> None:
    """C18's seed check: the real root's seed is plan 25's run, 83 vintages, at its T₀s."""
    root = live_root()
    seeds = {program: seed_of(root, program) for program in REGISTRY}
    assert {seed.run_id for seed in seeds.values()} == {RUN}
    assert {program: len(seed.members) for program, seed in seeds.items()} == {
        "ces": 8,
        "jolts": 11,
        "bed": 15,
        "qcew": 49,
    }
    assert {program: seed.t0 for program, seed in seeds.items()} == PLAN_25_T0
