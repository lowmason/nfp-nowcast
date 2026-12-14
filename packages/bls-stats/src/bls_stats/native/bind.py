"""Binding: each observed vintage to its release event (BLS Req 10; merge stage S2.2b C2, C3).

`bind` gives each `observed` vintage of a program a role and the event it is committed under.
It reads `ledger/file_vintage`, `ledger/fetch_log`, the resolved calendar and
`ledger/release_event`, and writes nothing: the routine (`native.driver`) persists each binding
before it commits anything.

**Roles** (C2), the seed's first (`ROLES`):
- `seed`: a vintage of the program's first capture run (`seed_of`). It binds to the program's
  `seed` event, but for the revisions CSV, which binds to none (P2);
- `data`: a native parse input (`native.parse.native_parser`);
- `catalog`: one of the program's `<prefix>.series` and mapping files;
- `announcement`: `ces/prebmk.htm` (P8);
- `revisions_csv`: QCEW's revisions CSV.

`_calendar` vintages have no role here, and `seed_input` vintages are never bound (P2).

**Release series.** An announcement matches `prebmk`; every other artifact matches its program's
series (`PROGRAM_SERIES`): `empsit` for CES, `jolts` and `jltst` for JOLTS, `cewbd` for BED, and
`cewqtr` and `cewqtr_full` for QCEW. A match to `prebmk` is an `announcement`, any other a
`routine` release.

**The rule** runs over a program's observed vintages in `sequence` order and never skips one.
For a vintage `v` of artifact `A`, first observed at `f`, where `kt_prev(A)` is the
`knowledge_time` of the event bound to `A`'s latest bound vintage, or `T₀`:
1. **Match.** `r` is the latest release of `A`'s series with a `scheduled_at` such that
   `kt_prev(A) < scheduled_at ≤ f`. There is no look-ahead (owner decision #7).
2. **Join.** `v` joins `r`'s event, the program's event of `r`'s kind with `r`'s `scheduled_at`,
   when `knowledge_time ≤ f ≤ knowledge_time + tolerance`.
3. **Create.** If `r` has no event, `v` creates it: at `scheduled_at`, with source `scheduled`,
   when `f ≤ scheduled_at + tolerance`; otherwise at `f`, with source `observed` and the flag
   `late_artifact`.
4. **Out of cycle.** With no `r`, or an event `v` cannot join, `v` joins the latest
   `out_of_cycle` event of the program whose `knowledge_time` is within tolerance before `f`, is
   not before `kt_prev(A)`, and holds no vintage of `A`. Otherwise it creates one at
   `max(f, kt_prev(A))`, with source `observed`. An announcement creates its own `announcement`
   event there instead.

A vintage whose `release_event_id` is set keeps it (Req 8), and the events that earlier vintages
of the same call create count as existing, so every call gives a vintage the same event. An
event's clocks are those of the vintage that created it. `geography_family` is `state` for a
JOLTS event matched to `jltst` and `national` for any other JOLTS event, the seed's included.
`t_max_*`, `secondary_kinds` and the footprints are `native.classify`'s to set (merge stage S2.3
C4).
"""

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

import polars as pl

from bls_stats.capture.artifacts import PREBMK_URL, QCEW_REVISIONS_CSV_URL, Artifact
from bls_stats.capture.calendar import resolved_calendar
from bls_stats.capture.layout import FETCH_LOG, FILE_VINTAGE, location
from bls_stats.capture.ledger import read_table
from bls_stats.native.catalog import CATALOG_PROGRAMS, catalog_keys
from bls_stats.native.events import ReleaseEvent, release_events
from bls_stats.native.parse import native_parser
from bls_stats.registry import REGISTRY

ROLES: tuple[str, ...] = ("seed", "data", "catalog", "announcement", "revisions_csv")
"""A vintage's roles (C2), the seed's first: it takes precedence over the others."""

PROGRAM_SERIES: dict[str, tuple[str, ...]] = {
    "ces": ("empsit",),
    "jolts": ("jolts", "jltst"),
    "bed": ("cewbd",),
    "qcew": ("cewqtr", "cewqtr_full"),
}
"""The calendar series each program's data, catalog and revisions-CSV artifacts match (C2)."""

ANNOUNCEMENT_SERIES: dict[str, str] = {Artifact("ces", PREBMK_URL).key: "prebmk"}
"""Each announcement artifact's calendar series (P8)."""

REVISIONS_CSV_KEY = Artifact("qcew", QCEW_REVISIONS_CSV_URL).key
"""The QCEW revisions CSV's `artifact_key`."""


class BindError(ValueError):
    """A vintage `bind` cannot bind: no role, no seed, or an event id the table does not hold."""


@dataclass(frozen=True)
class Seed:
    """A program's seed (C5): the vintages its first capture run created, and `T₀`.

    Attributes:
        program: The program.
        run_id: The run of the program's earliest `new_bytes` row in `ledger/fetch_log`.
        members: The ids of the observed vintages that run created.
        t0: `T₀`, the latest `first_observed_at` among them.
    """

    program: str
    run_id: str
    members: frozenset[str]
    t0: datetime

    @property
    def event(self) -> ReleaseEvent:
        """The program's `seed` event: at `T₀`, with source `seed` and no calendar time."""
        return ReleaseEvent(
            self.program,
            "seed",
            self.t0,
            "seed",
            geography_family="national" if self.program == "jolts" else None,
            first_observed_at=self.t0,
        )


@dataclass(frozen=True)
class Binding:
    """One observed vintage's role and release event (C2, C3).

    Attributes:
        vintage: The vintage's `file_vintage` row.
        role: One of `ROLES`.
        form: How the routine handles it: `data`, `catalog`, `announcement` or `revisions_csv`.
            It is the role, but for a seed vintage, whose form is the role it would otherwise
            have.
        event: The event it binds to; `None` for the seed's revisions CSV (P2).
        new: Whether this call made the binding, so the routine persists it; `False` for a
            vintage whose `release_event_id` is already set, and for one with no event.
    """

    vintage: Mapping[str, Any]
    role: str
    form: str
    event: ReleaseEvent | None
    new: bool


def seed_of(root: str, program: str) -> Seed | None:
    """A program's seed: the observed vintages its first capture run created (C5).

    Args:
        root: The store root.
        program: A registry program.

    Returns:
        The seed, from the run of the program's earliest `new_bytes` row in `ledger/fetch_log` by
        `fetched_at`; `None` when the program has none.
    """
    log = read_table(location(root, FETCH_LOG))
    vintages = read_table(location(root, FILE_VINTAGE))
    if log is None or vintages is None:
        return None
    created = log.filter((pl.col("program") == program) & (pl.col("outcome") == "new_bytes"))
    if created.is_empty():
        return None
    run_id = created.sort("fetched_at").row(0, named=True)["run_id"]
    ids = created.filter(pl.col("run_id") == run_id)["file_vintage_id"]
    members = vintages.filter(
        (pl.col("program") == program)
        & (pl.col("artifact_class") == "observed")
        & pl.col("file_vintage_id").is_in(ids.to_list())
    )
    if members.is_empty():
        return None
    t0 = members["first_observed_at"].max()
    return Seed(program, run_id, frozenset(members["file_vintage_id"]), t0)


def stored_events(root: str, program: str) -> dict[str, ReleaseEvent]:
    """A program's events in `ledger/release_event`, as `ReleaseEvent`s by id.

    Args:
        root: The store root.
        program: A registry program.

    Returns:
        Each event as stored (`ReleaseEvent.from_row`): its clocks, flags, `t_max_*` and
        footprints as `put_event` last wrote them.
    """
    events = {}
    for row in release_events(root, program).iter_rows(named=True):
        event = ReleaseEvent.from_row(row)
        events[event.release_event_id] = event
    return events


def bind(root: str, program: str, through: int | None = None) -> list[Binding]:
    """Bind a program's observed vintages, in `sequence` order, up to one (C3).

    Args:
        root: The store root.
        program: A registry program.
        through: The last `sequence` to bind; `None` binds every observed vintage.

    Returns:
        One binding per observed vintage of the program up to `through`, in `sequence` order.
        Nothing is written.

    Raises:
        BindError: The program has no seed, a vintage has no role, or a vintage's
            `release_event_id` names no stored event.
    """
    seed = seed_of(root, program)
    if seed is None:
        raise BindError(f"{program} has no capture, so no seed")
    vintages = read_table(location(root, FILE_VINTAGE))
    mine = vintages.filter(
        (pl.col("program") == program) & (pl.col("artifact_class") == "observed")
    ).sort("sequence")
    if through is not None:
        mine = mine.filter(pl.col("sequence") <= through)
    return bind_vintages(
        mine.to_dicts(),
        seed=seed,
        calendar=resolved_calendar(root),
        events=stored_events(root, program),
        tolerance=REGISTRY[program].tolerance,
    )


def bind_vintages(
    vintages: Sequence[Mapping[str, Any]],
    *,
    seed: Seed,
    calendar: pl.DataFrame | None,
    events: Mapping[str, ReleaseEvent],
    tolerance: timedelta,
) -> list[Binding]:
    """The rule over one program's observed vintages, in the order given (C3).

    Args:
        vintages: The program's observed `file_vintage` rows in `sequence` order, with no gap
            before the last one to bind.
        seed: The program's seed.
        calendar: The resolved calendar (`capture.calendar.resolved_calendar`), or `None`.
        events: The program's stored events by id (`stored_events`).
        tolerance: The program's tolerance (`ProgramSpec.tolerance`).

    Returns:
        One binding per vintage, in order.

    Raises:
        BindError: A vintage has no role, or its `release_event_id` names no event in `events`.
    """
    known = {seed.event.release_event_id: seed.event, **events}  # a stored event wins
    releases = _releases(calendar, seed.program)
    held: dict[str, set[str]] = defaultdict(set)  # event id -> the artifacts bound to it
    latest: dict[str, datetime] = {}  # artifact -> the knowledge_time of its latest event
    bindings = []
    for vintage in vintages:
        role, form = _role(vintage, seed)
        key, bound = vintage["artifact_key"], vintage["release_event_id"]
        if bound is not None:
            if bound not in known:
                raise BindError(f"{key}: release_event_id {bound} names no stored event")
            event, new = known[bound], False
        elif role == "seed":
            event = None if form == "revisions_csv" else seed.event
            new = event is not None
        else:
            prior = latest.get(key, seed.t0)
            event = _event(vintage, form, prior, releases, known, held, tolerance)
            known.setdefault(event.release_event_id, event)
            new = True
        if event is not None:
            held[event.release_event_id].add(key)
            latest[key] = event.knowledge_time
        bindings.append(Binding(vintage, role, form, event, new))
    return bindings


def _role(vintage: Mapping[str, Any], seed: Seed) -> tuple[str, str]:
    """A vintage's role and form (C2)."""
    program, key = vintage["program"], vintage["artifact_key"]
    if native_parser(vintage) is not None:
        form = "data"
    elif program in CATALOG_PROGRAMS and key in catalog_keys(program):
        form = "catalog"
    elif key in ANNOUNCEMENT_SERIES:
        form = "announcement"
    elif key == REVISIONS_CSV_KEY:
        form = "revisions_csv"
    else:
        raise BindError(f"{key} has no role: it is no data, catalog, announcement or revisions CSV")
    return ("seed" if vintage["file_vintage_id"] in seed.members else form), form


def _releases(calendar: pl.DataFrame | None, program: str) -> list[dict[str, Any]]:
    """A program's timed releases, oldest first: a row with no `scheduled_at` matches nothing."""
    if calendar is None:
        return []
    series = (*PROGRAM_SERIES[program], *ANNOUNCEMENT_SERIES.values())
    timed = calendar.filter(
        (pl.col("program") == program)
        & pl.col("series").is_in(series)
        & pl.col("scheduled_at").is_not_null()
    )
    return timed.sort("scheduled_at", "series").to_dicts()


def _event(
    vintage: Mapping[str, Any],
    form: str,
    prior: datetime,
    releases: list[dict[str, Any]],
    known: Mapping[str, ReleaseEvent],
    held: Mapping[str, set[str]],
    tolerance: timedelta,
) -> ReleaseEvent:
    """The event the rule binds one vintage to (C3 steps 1–4), existing or new."""
    program, key, f = vintage["program"], vintage["artifact_key"], vintage["first_observed_at"]
    series = (ANNOUNCEMENT_SERIES[key],) if form == "announcement" else PROGRAM_SERIES[program]
    matched = [r for r in releases if r["series"] in series and prior < r["scheduled_at"] <= f]
    if matched:
        release = matched[-1]
        at = release["scheduled_at"]
        kind = "announcement" if form == "announcement" else "routine"
        existing = [e for e in known.values() if e.release_kind == kind and e.scheduled_at == at]
        if not existing:
            late = f > at + tolerance
            return _new(
                vintage,
                kind,
                f if late else at,
                "observed" if late else "scheduled",
                flags=("late_artifact",) if late else (),
                scheduled_at=at,
                family=_family(program, release["series"]),
            )
        (event,) = existing
        if event.knowledge_time <= f <= event.knowledge_time + tolerance:
            return event
    at = max(f, prior)
    if form == "announcement":
        return _new(vintage, "announcement", at, "observed")
    joinable = [
        e
        for e in known.values()
        if e.release_kind == "out_of_cycle"
        and f - tolerance <= e.knowledge_time <= f
        and e.knowledge_time >= prior
        and key not in held.get(e.release_event_id, set())
    ]
    if joinable:
        return max(joinable, key=lambda e: (e.knowledge_time, e.release_event_id))
    return _new(vintage, "out_of_cycle", at, "observed", family=_family(program, None))


def _new(
    vintage: Mapping[str, Any],
    kind: str,
    at: datetime,
    source: str,
    *,
    flags: tuple[str, ...] = (),
    scheduled_at: datetime | None = None,
    family: str | None = None,
) -> ReleaseEvent:
    """An event the vintage creates, with its clocks."""
    return ReleaseEvent(
        vintage["program"],
        kind,
        at,
        source,
        geography_family=family,
        knowledge_time_flags=flags,
        scheduled_at=scheduled_at,
        first_observed_at=vintage["first_observed_at"],
        http_last_modified=vintage["http_last_modified"],
    )


def _family(program: str, series: str | None) -> str | None:
    """`geography_family`: `state` for a `jltst` match, `national` for any other JOLTS event."""
    if program != "jolts":
        return None
    return "state" if series == "jltst" else "national"
