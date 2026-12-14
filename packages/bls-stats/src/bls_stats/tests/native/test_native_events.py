"""`ledger/release_event` (merge stage S2.2 C3; S2.3 C2, C6) on a `tmp_path` root."""

import hashlib
import json
from dataclasses import replace
from datetime import UTC, date, datetime

import polars as pl
import pytest
from bls_stats.capture.layout import RELEASE_EVENT, location
from bls_stats.capture.ledger import StructArray
from bls_stats.native.events import (
    RELEASE_EVENT_COLUMNS,
    EventConflict,
    EventError,
    ObservedCell,
    ReleaseEvent,
    put_event,
    release_events,
)
from bls_stats.native.footprint import footprint
from deltalake import DeltaTable

T = datetime(2026, 10, 2, 12, 30, tzinfo=UTC)  # 08:30 in New York
ROUTINE = ReleaseEvent(
    program="ces",
    release_kind="routine",
    knowledge_time=T,
    knowledge_time_source="scheduled",
    t_max_period_code="M09",
    t_max_ref_date=date(2026, 9, 12),
    scheduled_at=T,
    first_observed_at=datetime(2026, 10, 2, 12, 31, 5, 250000, tzinfo=UTC),
)


def _declared(uri: str) -> list[tuple[str, object, bool]]:
    """A Delta table's schema as its log holds it, each type in its declared form."""
    fields = json.loads(DeltaTable(uri).schema().to_json())["fields"]
    return [(f["name"], _kind(f["type"]), f["nullable"]) for f in fields]


def _kind(kind: str | dict) -> object:
    """A field's type: a primitive's name, `array<string>`, or a `StructArray`."""
    if isinstance(kind, str):
        return kind
    element = kind["elementType"]
    if isinstance(element, str):
        return f"array<{element}>"
    return StructArray(tuple((f["name"], f["type"], f["nullable"]) for f in element["fields"]))


def test_the_table_reads_back_in_its_declared_schema(tmp_path) -> None:
    root = str(tmp_path)
    put_event(root, ROUTINE)
    uri = location(root, RELEASE_EVENT)
    assert _declared(uri) == list(RELEASE_EVENT_COLUMNS)
    element = json.loads(DeltaTable(uri).schema().to_json())["fields"][3]["type"]
    assert element == {"type": "array", "elementType": "string", "containsNull": False}
    assert DeltaTable(uri).metadata().partition_columns == ["program"]
    assert release_events(root, "ces").to_dicts() == [ROUTINE.row()]


def test_the_id_hashes_the_program_the_kind_and_the_instant() -> None:
    assert (
        ROUTINE.release_event_id
        == hashlib.sha256(b"ces|routine|2026-10-02T12:30:00.000000Z").hexdigest()
    )
    assert ROUTINE.release_date == date(2026, 10, 2)
    later = replace(ROUTINE, knowledge_time=datetime(2026, 10, 2, 12, 30, 0, 1, tzinfo=UTC))
    assert later.release_event_id != ROUTINE.release_event_id
    # P1's archive event and P8's announcement at the same instant are other events
    archive = ReleaseEvent("ces", "archive", T, "archive")
    announcement = ReleaseEvent("ces", "announcement", T, "archive")
    ids = {ROUTINE.release_event_id, archive.release_event_id, announcement.release_event_id}
    assert len(ids) == 3


def test_an_upsert_updates_clocks_and_kinds_in_one_row(tmp_path) -> None:
    root = str(tmp_path)
    put_event(root, ROUTINE)
    updated = replace(
        ROUTINE,
        secondary_kinds=("benchmark", "annual_revision"),
        knowledge_time_flags=("late_artifact",),
        first_observed_at=datetime(2026, 10, 2, 14, 0, tzinfo=UTC),
        http_last_modified=datetime(2026, 10, 2, 12, 29, tzinfo=UTC),
    )
    put_event(root, updated)
    assert release_events(root, "ces").to_dicts() == [updated.row()]


def test_another_source_under_one_id_is_a_conflict(tmp_path) -> None:
    root = str(tmp_path)
    put_event(root, ROUTINE)
    with pytest.raises(EventConflict, match="'scheduled', not 'observed'"):
        put_event(root, replace(ROUTINE, knowledge_time_source="observed"))
    assert release_events(root, "ces").to_dicts() == [ROUTINE.row()]


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"program": "nope"}, "program 'nope'"),
        ({"release_kind": "benchmark"}, "release_kind 'benchmark'"),
        ({"knowledge_time_source": "feed"}, "knowledge_time_source 'feed'"),
        ({"secondary_kinds": ("revision",)}, "secondary_kinds"),
        ({"secondary_kinds": ["benchmark"]}, "secondary_kinds is a tuple"),
        ({"knowledge_time_flags": ("early",)}, "knowledge_time_flags"),
        ({"knowledge_time": datetime(2026, 10, 2, 8, 30)}, "knowledge_time is a timezone-aware"),
        ({"scheduled_at": "2026-10-02T12:30Z"}, "scheduled_at is a timezone-aware"),
        ({"geography_family": "national"}, "on jolts only"),
        ({"t_max_ref_date": None}, "both set or both null"),
        ({"t_max_ref_date": T}, "t_max_ref_date a date"),
    ],
)
def test_put_event_refuses_an_event_the_table_cannot_hold(tmp_path, change, message) -> None:
    with pytest.raises(EventError, match=message):
        put_event(str(tmp_path), replace(ROUTINE, **change))
    assert not (tmp_path / "ledger").exists()


@pytest.mark.parametrize(
    ("event", "message"),
    [
        (ReleaseEvent("ces", "archive", T, "archive", secondary_kinds=("correction",)), "P2"),
        (
            ReleaseEvent(
                "ces",
                "announcement",
                T,
                "scheduled",
                t_max_period_code="M03",
                t_max_ref_date=date(2026, 3, 12),
            ),
            "P8",
        ),
        (ReleaseEvent("ces", "announcement", T, "archive", secondary_kinds=("benchmark",)), "P8"),
        (ReleaseEvent("jolts", "routine", T, "observed", geography_family="regional"), "jolts"),
    ],
)
def test_put_event_refuses_what_p2_and_p8_rule_out(tmp_path, event, message) -> None:
    with pytest.raises(EventError, match=message):
        put_event(str(tmp_path), event)
    assert not (tmp_path / "ledger").exists()


def test_the_footprint_columns_round_trip_their_types_and_a_null_apart_from_empty(
    tmp_path,
) -> None:
    root = str(tmp_path)
    observed = ObservedCell("a" * 64, None, "S", "M09", date(2026, 9, 12), 149, 0)
    event = replace(
        ROUTINE,
        expected_footprint=footprint("ces", (), (2026, 9), None),
        observed_footprint=(
            observed,
            replace(observed, period_code="M08", ref_date=date(2026, 8, 12)),
        ),
        footprint_divergence=(),
    )
    seed = ReleaseEvent("ces", "seed", datetime(2026, 9, 23, 22, 46, tzinfo=UTC), "seed")
    for each in (event, event, seed):  # a re-merge of the same event changes nothing
        put_event(root, each)
    stored = release_events(root, "ces")
    assert stored["release_event_id"].to_list() == [seed.release_event_id, event.release_event_id]
    assert [ReleaseEvent.from_row(row) for row in stored.iter_rows(named=True)] == [seed, event]
    assert stored["footprint_divergence"].to_list() == [None, []]  # null for a seed, empty here
    cell = stored.schema["expected_footprint"].inner
    assert (cell.to_schema()["revision"], cell.to_schema()["ref_date"]) == (pl.Int16, pl.Date)
    assert cell.to_schema()["window"] == pl.Boolean
    assert stored.schema["observed_footprint"].inner.to_schema()["revisions"] == pl.Int64


@pytest.mark.parametrize(
    ("kind", "column"),
    [
        ("seed", "expected_footprint"),
        ("seed", "observed_footprint"),
        ("out_of_cycle", "expected_footprint"),
        ("out_of_cycle", "footprint_divergence"),
        ("announcement", "observed_footprint"),
    ],
)
def test_only_the_kinds_that_carry_a_footprint_column_may_set_it(tmp_path, kind, column) -> None:
    event = ReleaseEvent("ces", kind, T, "scheduled", **{column: ()})
    with pytest.raises(EventError, match=f"{column} is null on a {kind} event"):
        put_event(str(tmp_path), event)
    assert not (tmp_path / "ledger").exists()
    if kind == "out_of_cycle":  # its data vintages' changes are recorded
        put_event(str(tmp_path), replace(event, **{column: None}, observed_footprint=()))


def test_release_events_reads_one_program_in_knowledge_time_order(tmp_path) -> None:
    root = str(tmp_path)
    seed = ReleaseEvent("ces", "seed", datetime(2026, 9, 23, 22, 46, tzinfo=UTC), "seed")
    later = replace(ROUTINE, knowledge_time=datetime(2026, 11, 6, 13, 30, tzinfo=UTC))
    jolts = ReleaseEvent("jolts", "routine", T, "observed", geography_family="national")
    for event in (later, jolts, ROUTINE, seed):
        put_event(root, event)
    ids = release_events(root, "ces")["release_event_id"].to_list()
    assert ids == [seed.release_event_id, ROUTINE.release_event_id, later.release_event_id]
    assert release_events(root, "jolts")["release_event_id"].to_list() == [jolts.release_event_id]
    empty = release_events(str(tmp_path / "other"), "bed")
    assert empty.height == 0 and empty.columns == [name for name, _, _ in RELEASE_EVENT_COLUMNS]
