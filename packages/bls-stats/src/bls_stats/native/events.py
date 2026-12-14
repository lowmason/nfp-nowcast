"""`ledger/release_event`: the events a commit runs under (BLS Req 10; merge stage S2.2 C3).

Each row is one release event: its primary kind (P1's `archive` and P8's `announcement`
included) and secondary kinds, its instant `knowledge_time` with that instant's source and
flags, and its clocks. The table is partitioned by `program`.

Its three footprint columns (merge stage S2.3 C2, C6) are lists of structs, created with the
table:
- `expected_footprint`: the cells a `routine` event stages (`native.footprint.Cell`);
- `observed_footprint`: what each data vintage of a `routine` or `out_of_cycle` event changed,
  per cell (`ObservedCell`);
- `footprint_divergence`: the observed cells a `routine` event revised outside its footprint.

Each is null on the kinds that carry none, and a `routine` event's divergence is empty, not
null, when it has none.

- **The id** is the hex SHA-256 of `program|release_kind|knowledge_time`, with the instant in
  ISO 8601 UTC with microseconds, as `file_vintage_id` writes it. For an `archive` event that is
  P1's (`program`, `knowledge_time`) pair, and for an archived `announcement` P8's triple.
- **`put_event`** upserts one event by its id, through a Delta merge. A row that already holds
  the id keeps its `knowledge_time_source`: a different one raises `EventConflict`. Every other
  column takes the new value, so an event's clocks, kinds and footprints may change as more
  inputs bind to it (P1) and as its data vintages are classified (merge stage S2.3 C4, C6).
- **`release_events`** reads one program's events in `knowledge_time` order (M4), and
  `ReleaseEvent.from_row` turns a row back into an event.

Binding a vintage to an event, and deciding the event's kind and instant, is
`bls_stats.native.bind`'s: this module writes the events its callers give it.
"""

import hashlib
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime
from typing import Any
from zoneinfo import ZoneInfo

import polars as pl
from deltalake import DeltaTable

from bls_stats.capture.layout import RELEASE_EVENT, location
from bls_stats.capture.ledger import (
    Columns,
    StructArray,
    create_table,
    empty_table,
    polars_schema,
    read_table,
)
from bls_stats.native.footprint import Cell
from bls_stats.registry import REGISTRY

RELEASE_KINDS: tuple[str, ...] = ("seed", "routine", "out_of_cycle", "archive", "announcement")
"""`release_kind`'s values: Req 10's three, P1's `archive` and P8's `announcement`."""

SECONDARY_KINDS: tuple[str, ...] = ("benchmark", "annual_revision", "correction")
"""The values `secondary_kinds` holds a subset of (Req 10)."""

KNOWLEDGE_TIME_SOURCES: tuple[str, ...] = (
    "scheduled",
    "full_data_schedule",
    "observed",
    "seed",
    "archive",
)
"""`knowledge_time_source`'s values: Req 10's four and P1's `archive`."""

KNOWLEDGE_TIME_FLAGS: tuple[str, ...] = ("early_artifact", "late_artifact", "calendar_fallback")
"""The values `knowledge_time_flags` holds a subset of: Req 10's two and P1's
`calendar_fallback`."""

GEOGRAPHY_FAMILIES: tuple[str, ...] = ("national", "state")
"""`geography_family`'s values, which only a `jolts` event carries (Req 10)."""

FOOTPRINT_CELL = StructArray(
    (
        ("geography_family", "string", True),
        ("seasonality", "string", False),
        ("period_code", "string", False),
        ("ref_date", "date", False),
        ("revision", "short", False),
        ("window", "boolean", False),
    )
)
"""`expected_footprint`'s element: one cell a release stages (merge stage S2.3 C2)."""

OBSERVED_CELL = StructArray(
    (
        ("file_vintage_id", "string", False),
        ("geography_family", "string", True),
        ("seasonality", "string", False),
        ("period_code", "string", False),
        ("ref_date", "date", False),
        ("first_prints", "long", False),
        ("revisions", "long", False),
    )
)
"""The element of `observed_footprint` and `footprint_divergence`: one data vintage's changes to
one cell (merge stage S2.3 C6)."""

FOOTPRINT_KINDS: dict[str, tuple[str, ...]] = {
    "expected_footprint": ("routine",),
    "observed_footprint": ("routine", "out_of_cycle"),
    "footprint_divergence": ("routine",),
}
"""The kinds of event that carry each footprint column; every other kind's is null (S2.3 C2, C6)."""

RELEASE_EVENT_COLUMNS: Columns = (
    ("release_event_id", "string", False),
    ("program", "string", False),
    ("release_kind", "string", False),
    ("secondary_kinds", "array<string>", False),
    ("geography_family", "string", True),
    ("t_max_period_code", "string", True),
    ("t_max_ref_date", "date", True),
    ("knowledge_time", "timestamp", False),
    ("knowledge_time_source", "string", False),
    ("knowledge_time_flags", "array<string>", False),
    ("scheduled_at", "timestamp", True),
    ("first_observed_at", "timestamp", True),
    ("http_last_modified", "timestamp", True),
    ("expected_footprint", FOOTPRINT_CELL, True),
    ("observed_footprint", OBSERVED_CELL, True),
    ("footprint_divergence", OBSERVED_CELL, True),
)
"""`ledger/release_event`'s declared columns (C3; S2.3 C2, C6), in order: name, Delta type,
nullable."""

_EASTERN = ZoneInfo("America/New_York")
_CLOCKS = ("scheduled_at", "first_observed_at", "http_last_modified")
_MERGE_ON = "t.program = s.program AND t.release_event_id = s.release_event_id"


class EventError(ValueError):
    """An event whose values or types are not the table's, or one a call does not take."""


class EventConflict(ValueError):
    """An event whose id the table holds with a different `knowledge_time_source` (C3)."""


def release_event_id(program: str, release_kind: str, knowledge_time: datetime) -> str:
    """An event's id (C3): the hex SHA-256 of `program|release_kind|knowledge_time`.

    Args:
        program: The event's program.
        release_kind: Its primary kind.
        knowledge_time: Its instant, timezone-aware. It is written in ISO 8601 UTC with
            microseconds, `YYYY-MM-DDTHH:MM:SS.ffffffZ`, as `file_vintage_id` writes one.

    Returns:
        The id, 64 lowercase hex digits.
    """
    instant = knowledge_time.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    return hashlib.sha256(f"{program}|{release_kind}|{instant}".encode()).hexdigest()


@dataclass(frozen=True)
class ObservedCell:
    """What one data vintage changed in one cell (merge stage S2.3 C6).

    Attributes:
        file_vintage_id: The vintage.
        geography_family: The cell's family: `national` or `state` for JOLTS, else `None`.
        seasonality: `S` or `U`.
        period_code: The cell's native period, such as `M08`.
        ref_date: That period's `ref_date`.
        first_prints: Its `first_print` rows.
        revisions: Its revisions of existing cells: its `revised`, `reinstated`, `suppressed`
            and `unsuppressed` rows.
    """

    file_vintage_id: str
    geography_family: str | None
    seasonality: str
    period_code: str
    ref_date: date
    first_prints: int
    revisions: int


@dataclass(frozen=True)
class ReleaseEvent:
    """One release event, before `put_event` writes it (Req 10, as P1 and P8 amend it).

    Attributes:
        program: A registry program.
        release_kind: One of `RELEASE_KINDS`.
        knowledge_time: The event's instant, timezone-aware.
        knowledge_time_source: One of `KNOWLEDGE_TIME_SOURCES`: where the instant came from.
        secondary_kinds: A subset of `SECONDARY_KINDS`.
        geography_family: One of `GEOGRAPHY_FAMILIES` on a `jolts` event, else `None`.
        t_max_period_code: The newest period the event carries, such as `M09`; `None` with
            `t_max_ref_date`.
        t_max_ref_date: That period's `ref_date`; `None` with `t_max_period_code`.
        knowledge_time_flags: A subset of `KNOWLEDGE_TIME_FLAGS`.
        scheduled_at: The calendar's instant, if one supplied `knowledge_time`.
        first_observed_at: The capture instant of the event's input vintage.
        http_last_modified: That vintage's `Last-Modified`.
        expected_footprint: The cells a `routine` event stages; `None` on the other kinds.
        observed_footprint: What each data vintage of a `routine` or `out_of_cycle` event
            changed, per cell; `None` on the other kinds.
        footprint_divergence: The observed cells a `routine` event revised outside its
            footprint; `None` on the other kinds.
    """

    program: str
    release_kind: str
    knowledge_time: datetime
    knowledge_time_source: str
    secondary_kinds: tuple[str, ...] = ()
    geography_family: str | None = None
    t_max_period_code: str | None = None
    t_max_ref_date: date | None = None
    knowledge_time_flags: tuple[str, ...] = ()
    scheduled_at: datetime | None = None
    first_observed_at: datetime | None = None
    http_last_modified: datetime | None = None
    expected_footprint: tuple[Cell, ...] | None = None
    observed_footprint: tuple[ObservedCell, ...] | None = None
    footprint_divergence: tuple[ObservedCell, ...] | None = None

    @property
    def release_event_id(self) -> str:
        """The event's id: the hex SHA-256 of `program|release_kind|knowledge_time`."""
        return release_event_id(self.program, self.release_kind, self.knowledge_time)

    @property
    def release_date(self) -> date:
        """The `America/New_York` date of `knowledge_time`: its rows' `release_date` (M7)."""
        return self.knowledge_time.astimezone(_EASTERN).date()

    def row(self) -> dict[str, Any]:
        """The event as a `ledger/release_event` row, keyed by `RELEASE_EVENT_COLUMNS`' names."""
        return {
            "release_event_id": self.release_event_id,
            "program": self.program,
            "release_kind": self.release_kind,
            "secondary_kinds": list(self.secondary_kinds),
            "geography_family": self.geography_family,
            "t_max_period_code": self.t_max_period_code,
            "t_max_ref_date": self.t_max_ref_date,
            "knowledge_time": self.knowledge_time,
            "knowledge_time_source": self.knowledge_time_source,
            "knowledge_time_flags": list(self.knowledge_time_flags),
            "scheduled_at": self.scheduled_at,
            "first_observed_at": self.first_observed_at,
            "http_last_modified": self.http_last_modified,
            "expected_footprint": _structs(self.expected_footprint),
            "observed_footprint": _structs(self.observed_footprint),
            "footprint_divergence": _structs(self.footprint_divergence),
        }

    @classmethod
    def from_row(cls, row: Mapping[str, Any]) -> "ReleaseEvent":
        """An event from a `ledger/release_event` row, the inverse of `row`.

        Args:
            row: A row keyed by `RELEASE_EVENT_COLUMNS`' names.

        Returns:
            The event as stored: its clocks, flags, `t_max_*` and footprints as `put_event`
            last wrote them.
        """
        return cls(
            program=row["program"],
            release_kind=row["release_kind"],
            knowledge_time=row["knowledge_time"],
            knowledge_time_source=row["knowledge_time_source"],
            secondary_kinds=tuple(row["secondary_kinds"]),
            geography_family=row["geography_family"],
            t_max_period_code=row["t_max_period_code"],
            t_max_ref_date=row["t_max_ref_date"],
            knowledge_time_flags=tuple(row["knowledge_time_flags"]),
            scheduled_at=row["scheduled_at"],
            first_observed_at=row["first_observed_at"],
            http_last_modified=row["http_last_modified"],
            expected_footprint=_cells(Cell, row["expected_footprint"]),
            observed_footprint=_cells(ObservedCell, row["observed_footprint"]),
            footprint_divergence=_cells(ObservedCell, row["footprint_divergence"]),
        )


def check_event(event: ReleaseEvent) -> None:
    """Refuse an event whose values or types are not `ledger/release_event`'s (C3).

    Args:
        event: The event.

    Raises:
        EventError: An unknown program, kind, source, secondary kind or flag; a geography
            family off a `jolts` event; half a `t_max` pair; a naive or non-datetime instant;
            an `archive` event carrying `correction` (P2); an `announcement` with a `t_max`
            or a secondary kind (P8); or a footprint column set on a kind that carries none
            (`FOOTPRINT_KINDS`). The message names every problem found.
    """
    problems = [
        *_member("program", event.program, tuple(REGISTRY)),
        *_member("release_kind", event.release_kind, RELEASE_KINDS),
        *_member("knowledge_time_source", event.knowledge_time_source, KNOWLEDGE_TIME_SOURCES),
        *_subset("secondary_kinds", event.secondary_kinds, SECONDARY_KINDS),
        *_subset("knowledge_time_flags", event.knowledge_time_flags, KNOWLEDGE_TIME_FLAGS),
        *_instant("knowledge_time", event.knowledge_time, required=True),
        *(p for clock in _CLOCKS for p in _instant(clock, getattr(event, clock), required=False)),
    ]
    family = event.geography_family
    if family is not None and (event.program != "jolts" or family not in GEOGRAPHY_FAMILIES):
        problems.append(f"geography_family {family!r}: one of {GEOGRAPHY_FAMILIES}, on jolts only")
    code, ref = event.t_max_period_code, event.t_max_ref_date
    if (code is None) != (ref is None):
        problems.append("t_max_period_code and t_max_ref_date are both set or both null")
    elif code is not None and not (
        isinstance(code, str) and isinstance(ref, date) and not isinstance(ref, datetime)
    ):
        problems.append("t_max_period_code is a string and t_max_ref_date a date")
    if event.release_kind == "archive" and "correction" in event.secondary_kinds:
        problems.append("an archive event never carries correction (P2)")
    if event.release_kind == "announcement" and (code is not None or event.secondary_kinds):
        problems.append("an announcement carries no t_max and no secondary kind (P8)")
    for column, kinds in FOOTPRINT_KINDS.items():
        if getattr(event, column) is not None and event.release_kind not in kinds:
            problems.append(f"{column} is null on a {event.release_kind} event")
    if problems:
        raise EventError(
            f"release event ({event.program}, {event.release_kind}): " + "; ".join(problems)
        )


def put_event(root: str, event: ReleaseEvent) -> None:
    """Upsert one event into `ledger/release_event` by its id, through a Delta merge (C3).

    Args:
        root: The store root.
        event: The event. A row with its id takes every new value but `knowledge_time_source`,
            which must be the row's.

    Raises:
        EventError: The table cannot hold the event (`check_event`). Nothing is written.
        EventConflict: The table holds the id with a different `knowledge_time_source`.
            Nothing is written.
    """
    check_event(event)
    uri = location(root, RELEASE_EVENT)
    held = _read(uri).filter(pl.col("release_event_id") == event.release_event_id)
    if held.height and held["knowledge_time_source"][0] != event.knowledge_time_source:
        raise EventConflict(
            f"release event {event.release_event_id} has knowledge_time_source "
            f"{held['knowledge_time_source'][0]!r}, not {event.knowledge_time_source!r}"
        )
    create_table(uri, RELEASE_EVENT_COLUMNS, "program")
    source = pl.DataFrame([event.row()], schema=polars_schema(RELEASE_EVENT_COLUMNS))
    merge = DeltaTable(uri).merge(source, _MERGE_ON, source_alias="s", target_alias="t")
    merge.when_matched_update_all().when_not_matched_insert_all().execute()


def release_events(root: str, program: str) -> pl.DataFrame:
    """One program's release events in `knowledge_time` order (M4's read).

    Args:
        root: The store root.
        program: A registry program.

    Returns:
        `RELEASE_EVENT_COLUMNS`' rows, by `knowledge_time` then `release_event_id`; none when
        the table does not exist.
    """
    events = _read(location(root, RELEASE_EVENT)).filter(pl.col("program") == program)
    return events.sort("knowledge_time", "release_event_id")


def _read(uri: str) -> pl.DataFrame:
    table = read_table(uri)
    if table is None:
        return empty_table(RELEASE_EVENT_COLUMNS)
    return table.select(name for name, _, _ in RELEASE_EVENT_COLUMNS)


def _structs(cells: tuple[Cell | ObservedCell, ...] | None) -> list[dict[str, Any]] | None:
    return None if cells is None else [asdict(cell) for cell in cells]


def _cells(kind: type, values: list[dict[str, Any]] | None) -> tuple | None:
    return None if values is None else tuple(kind(**value) for value in values)


def _member(name: str, value: object, allowed: tuple[str, ...]) -> list[str]:
    return [] if value in allowed else [f"{name} {value!r} is not one of {allowed}"]


def _subset(name: str, values: object, allowed: tuple[str, ...]) -> list[str]:
    if not isinstance(values, tuple) or not all(isinstance(v, str) for v in values):
        return [f"{name} is a tuple of strings, not {values!r}"]
    if len(set(values)) != len(values) or not set(values) <= set(allowed):
        return [f"{name} {values!r} is not a subset of {allowed} without repeats"]
    return []


def _instant(name: str, value: object, *, required: bool) -> Sequence[str]:
    if value is None and not required:
        return []
    if not isinstance(value, datetime) or value.utcoffset() is None:
        return [f"{name} is a timezone-aware datetime, not {value!r}"]
    return []
