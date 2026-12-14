"""Reads of the native change log (merge stage S2.2 C11): the as-of property, per mode.

One module-scoped store holds `exact` and `retrospective` archive rows, a seed, and two routine
commits with a `deleted` and later `reinstated` series. `as_of` is checked against a plain-Python
argmax over the log at instants drawn from a seeded generator (the dev group has no
`hypothesis`).
"""

import random
from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import polars as pl
import pytest
from bls_stats.native.commit import commit, commit_archive
from bls_stats.native.counters import Counters
from bls_stats.native.diff import diff_vintage
from bls_stats.native.events import ReleaseEvent
from bls_stats.native.parse import parse_vintage
from bls_stats.native.reads import as_of, latest, prints
from bls_stats.native.rows import type_rows
from bls_stats.native.tables import OBSERVATION_NAMES, STATE_KEY, scan_log
from native_doubles import archived_store
from store_doubles import Edit, by_key, derive_vintage, labstat

CES = "ces/ce.data.0.AllCESSeries"
FETCHED = datetime(2026, 9, 23, 12, 0, tzinfo=UTC)
T0 = datetime(2026, 9, 23, 23, 0, tzinfo=UTC)
SEED = ReleaseEvent("ces", "seed", T0, "seed")
# R1 is 22:00 on 2026-10-01 in New York, 02:00 on the 2nd in UTC.
R1 = ReleaseEvent("ces", "routine", datetime(2026, 10, 2, 2, 0, tzinfo=UTC), "scheduled")
R2 = ReleaseEvent("ces", "routine", datetime(2026, 10, 9, 12, 30, tzinfo=UTC), "scheduled")
E1, E2, E3 = (
    ReleaseEvent("ces", "archive", datetime(2026, 9, day, 12, 30, tzinfo=UTC), "archive")
    for day in (4, 11, 18)
)
A, B, D = "CES0500000017", "CES0800000057", "CES2000000010"
DRAWS = 200


def _revisions(*, discontinue: bool) -> Edit:
    """A's M08 revised and B's M08 `-`, with D dropped; or A's revision alone, D back."""

    def change(record: dict[str, str]) -> Any:
        cell = (record["series_id"], record["period"])
        if record["series_id"] == D and discontinue:
            return None
        if cell == (A, "M08"):
            return {**record, "value": "212.0"}
        if cell == (B, "M08") and discontinue:
            return {**record, "value": "-"}
        return record

    return labstat(change)


def _counted(revision: int) -> Counters:
    return Counters(revision=pl.lit(revision), benchmark=pl.lit(2026))


@pytest.fixture(scope="module")
def store(tmp_path_factory) -> tuple[str, list[dict[str, Any]]]:
    """The store's root, and its log as plain dicts."""
    path = tmp_path_factory.mktemp("reads")
    root = str(path)
    base = by_key(archived_store(path), CES)
    source = derive_vintage(
        path, {**base, "artifact_class": "seed_input"}, lambda text: text, observed_at=FETCHED
    )
    typed = type_rows(parse_vintage(root, source).rows, "ces")
    history = typed.filter(pl.col("unit_key").is_in([A, B]))
    counters = {"revision": pl.lit(0), "benchmark": pl.lit(2025)}
    for event, quality, shift in (
        (E1, "exact", 2.0),
        (E2, "exact", 1.0),
        (E3, "retrospective", 0.5),
    ):
        rows = history.with_columns(value=pl.col("value") - shift, **counters)
        commit_archive(root, source, event, rows, quality)
    commit(root, diff_vintage(root, base, SEED))
    for event, discontinue, revision in ((R1, True, 1), (R2, False, 2)):
        edit = _revisions(discontinue=discontinue)
        vintage = derive_vintage(path, base, edit, observed_at=event.knowledge_time)
        diff = diff_vintage(root, vintage, event)
        commit(root, diff, counters=_counted(revision))
    return root, scan_log(root).collect().to_dicts()


def _oracle(log: list[dict[str, Any]], bound: datetime, strict: bool) -> set[tuple]:
    """Req 14's argmax in plain Python: each key's latest admitted row at `bound`, live."""
    best: dict[tuple, dict[str, Any]] = {}
    for row in log:
        if row["knowledge_time"] > bound or (strict and row["vintage_quality"] != "exact"):
            continue
        key = tuple(row[name] for name in STATE_KEY)
        if key not in best or row["knowledge_time"] > best[key]["knowledge_time"]:
            best[key] = row
    return {_tuple(row) for row in best.values() if row["change_kind"] != "deleted"}


def _tuple(row: dict[str, Any]) -> tuple:
    return tuple(row[name] for name in OBSERVATION_NAMES)


def _read(frame: pl.LazyFrame) -> set[tuple]:
    return {_tuple(row) for row in frame.collect().to_dicts()}


def _draws(log: list[dict[str, Any]]) -> list[datetime]:
    """Every instant in the log, a microsecond either side, and `DRAWS` seeded instants."""
    instants = sorted({row["knowledge_time"] for row in log})
    rng = random.Random(20260924)
    start, span = instants[0] - timedelta(days=3), instants[-1] - instants[0] + timedelta(days=6)
    drawn = [start + span * rng.random() for _ in range(DRAWS)]
    edges = [t + timedelta(microseconds=d) for t in instants for d in (-1, 0, 1)]
    return edges + drawn


def test_the_store_holds_every_chain_and_kind(store) -> None:
    _, log = store
    assert {(r["provenance"], r["vintage_quality"]) for r in log} == {
        ("reconstructed", "exact"),
        ("reconstructed", "retrospective"),
        ("seed", "exact"),
        ("observed", "exact"),
    }
    kinds = {r["change_kind"] for r in log}
    assert {"first_print", "revised", "suppressed", "deleted", "reinstated"} <= kinds


@pytest.mark.parametrize("strict", [True, False])
def test_as_of_is_the_argmax_over_the_log(store, strict) -> None:
    root, log = store
    for when in _draws(log):
        assert _read(as_of(root, when, "ces", strict=strict)) == _oracle(log, when, strict), when


def test_a_strict_read_never_returns_a_retrospective_row(store) -> None:
    root, log = store
    for when in _draws(log):
        read = as_of(root, when, "ces", strict=True).collect()
        assert "retrospective" not in set(read["vintage_quality"])


def test_the_strict_trap_every_seed_key_reads_its_seed_row(store) -> None:
    root, log = store
    seeded = {
        tuple(row[name] for name in STATE_KEY): row for row in log if row["provenance"] == "seed"
    }
    read = as_of(root, T0 + timedelta(microseconds=1), "ces", strict=True).collect()
    assert read.height >= len(seeded)
    by_key_read = {tuple(row[name] for name in STATE_KEY): row for row in read.to_dicts()}
    assert all(by_key_read[key] == row for key, row in seeded.items())


def test_each_form_of_d(store) -> None:
    root, _ = store
    first = _read(as_of(root, date(2026, 10, 1), "ces"))  # its New York day ends after R1
    assert first == _read(as_of(root, datetime(2026, 10, 2, 3, 59, 59, 999999, tzinfo=UTC), "ces"))
    assert first != _read(as_of(root, datetime(2026, 10, 1, 23, 59, 59, 999999, tzinfo=UTC), "ces"))
    eastern = datetime(2026, 10, 1, 22, 0, tzinfo=ZoneInfo("America/New_York"))
    assert _read(as_of(root, eastern, "ces")) == _read(as_of(root, R1.knowledge_time, "ces"))
    with pytest.raises(ValueError, match="timezone-aware"):
        as_of(root, datetime(2026, 10, 2, 2, 0), "ces")


def test_latest_is_as_of_with_no_upper_bound(store) -> None:
    root, _ = store
    far = datetime(2100, 1, 1, tzinfo=UTC)
    for strict in (True, False):
        assert _read(latest(root, "ces", strict=strict)) == _read(
            as_of(root, far, "ces", strict=strict)
        )


def test_prints_match_counters_by_plain_equality(store) -> None:
    root, log = store
    first = prints(root, "ces", revision=1, benchmark=2026).collect()
    keys = set(first.select("unit_key", "period_code").rows())
    assert (A, "M08") in keys and (D, "M07") in keys  # a revision and a deletion
    assert (A, "M07") not in keys  # republished unchanged at R1: no row
    assert set(first["release_event_id"]) == {R1.release_event_id}
    assert prints(root, "ces", benchmark=2026).collect().height == first.height + len(
        [r for r in log if r["release_event_id"] == R2.release_event_id]
    )
    everything = prints(root, "ces", strict=False).collect()
    assert everything.height == len(log)
    assert prints(root, "ces", revision=0).collect()["vintage_quality"].unique().to_list() == [
        "exact"
    ]  # strict: E3's retrospective rows, also revision 0, are not admitted
    assert not prints(root, "ces", revision=0).collect()["provenance"].is_in(["seed"]).any()
