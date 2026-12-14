"""The routine: one program's parse, from binding to commit (BLS Reqs 8, 10, 14; S2.2b C4, C5).

`parse(root, program, selection)` is the one routine `backfill`, `reparse`, `ingest` and `sweep`
run. It takes a program's `observed` vintages: its `pending` ones, its `failed` ones, or one by
id (`SELECTIONS`).
1. **Guards,** before any write. A program with no `seed` event is `unseeded`, and a halted one
   (`native.commit.check_halt`) `halted`; every selected vintage stays as it is.
2. **Binding.** It binds every vintage of the program up to the latest one selected, in
   `sequence` order (`native.bind.bind`), and persists each new binding before any commit: it
   puts the event (`put_event`) and sets the vintage's `release_event_id`, its state unchanged.
3. **Each selected vintage,** in `sequence` order, by its binding's form: a data vintage is
   diffed, classified (`native.classify`: its event declared at its first data vintage, and its
   counters; merge stage S2.3 C9) and committed under its event; a catalog goes through
   `commit_catalog`; an announcement or a revisions CSV is marked `skipped`, with its event or
   none. A vintage already `parsed` or `skipped` is left as it is: re-diffing an unchanged vintage
   after a later commit of its scope would raise `ChainOrderError` (S2.2's I3).
4. **Fail-stop.** A data vintage is `held` while an earlier vintage of its artifact is neither
   `parsed` nor `skipped`, so no later print commits before an earlier one.
5. **Exceptions.** Any exception but `ProgramHalted` marks the vintage `failed`, with its event and
   the exception's class and message. `ProgramHalted`, which an N6 break in the run raises at the
   next vintage, stops the program: its remaining vintages stay `pending`, bound, and `halted`.

One vintage is handled at a time, and each diff is released before the next (V2).

**`seed(root, program)`** (C5) puts the program's `seed` event (`native.bind.seed_of`), then runs
the routine over the seed's `pending` vintages, which bind to it. Membership is `bind`'s, so a seed
interrupted mid-way finishes under a second `seed`, or under `parse(..., "pending")` once its event
exists. `seeded` is `backfill`'s test for a program to leave alone.

**`parse_pending(root, programs)`** (C7) is the daily cycle's parse: `ingest` and `sweep` run
the routine over each covered program's `pending` vintages after capturing.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

import polars as pl

from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import read_table
from bls_stats.native.bind import BindError, Binding, bind, seed_of, stored_events
from bls_stats.native.catalog import commit_catalog
from bls_stats.native.classify import classify
from bls_stats.native.commit import ProgramHalted, check_halt, commit, mark_vintage
from bls_stats.native.diff import diff_vintage
from bls_stats.native.events import ReleaseEvent, put_event
from bls_stats.registry import REGISTRY

OUTCOMES: tuple[str, ...] = ("parsed", "skipped", "failed", "held", "halted", "unseeded")
"""A selected vintage's outcomes (C4)."""

SELECTIONS: tuple[str, ...] = ("pending", "failed")
"""The selections `parse` takes by state; any other is one vintage's id."""

_FINISHED = ("parsed", "skipped")
_COUNTED = ("parsed", "skipped", "failed", "held", "halted")


@dataclass(frozen=True)
class Outcome:
    """What the routine did with one selected vintage (C4).

    Attributes:
        outcome: One of `OUTCOMES`.
        file_vintage_id: The vintage.
        artifact_key: Its artifact.
        release_event_id: The event it is bound to; `None` when it has none.
        detail: The error of a `failed` vintage and the halt of a `halted` one; else `None`.
    """

    outcome: str
    file_vintage_id: str
    artifact_key: str
    release_event_id: str | None
    detail: str | None = None


@dataclass(frozen=True)
class ProgramRun:
    """One program's parse (C4).

    Attributes:
        program: The program.
        outcomes: One per selected vintage, in `sequence` order.
        stop: `unseeded` or `halted` when a guard stopped the program before any vintage ran;
            else `None`.
    """

    program: str
    outcomes: tuple[Outcome, ...]
    stop: str | None = None

    def count(self, outcome: str) -> int:
        """The number of selected vintages with one outcome."""
        return sum(1 for o in self.outcomes if o.outcome == outcome)

    @property
    def failing(self) -> bool:
        """Whether an outcome is `failed`, `held` or `halted` (the cycle's and `backfill`'s 1)."""
        return any(o.outcome in ("failed", "held", "halted") for o in self.outcomes)

    @property
    def exit_code(self) -> int:
        """The exit code of AB §12.7, `reparse`'s (C4, C6).

        Returns:
            `2` when a guard stopped the program or every outcome is `failed`; `0` when every
            outcome is `parsed` or `skipped`, or there is none; else `1`.
        """
        kinds = {o.outcome for o in self.outcomes}
        if self.stop is not None or kinds == {"failed"}:
            return 2
        return 0 if kinds <= set(_FINISHED) else 1

    def lines(self) -> list[str]:
        """The run's summary line, then a line per vintage that is `failed`, `held` or `halted`."""
        if self.stop == "unseeded":
            return [f"{self.program}: not seeded: its vintages stay pending"]
        counts = ", ".join(f"{name} {self.count(name)}" for name in _COUNTED)
        lines = [f"{self.program}: {counts}"]
        for o in self.outcomes:
            if o.outcome in ("failed", "held", "halted"):
                detail = f": {o.detail}" if o.detail else ""
                lines.append(f"  {o.outcome} {o.artifact_key} {o.file_vintage_id}{detail}")
        return lines


def parse(root: str, program: str, selection: str) -> ProgramRun:
    """Parse one program's selected vintages (C4).

    Args:
        root: The store root.
        program: A registry program.
        selection: `pending` or `failed` for the program's `observed` vintages in that state, or
            one `observed` vintage's `file_vintage_id`.

    Returns:
        The run: one outcome per selected vintage.

    Raises:
        ValueError: The program is not a registry program, or the id names no `observed`
            vintage of it. Nothing is written.
        BindError: A vintage cannot be bound (`native.bind.bind`). Nothing is written.
    """
    if program not in REGISTRY:
        raise ValueError(f"{program!r} is not a registry program")
    vintages = observed_vintages(root, program)
    if selection in SELECTIONS:
        chosen = [v for v in vintages if v["parse_state"] == selection]
    else:
        chosen = [v for v in vintages if v["file_vintage_id"] == selection]
        if not chosen:
            raise ValueError(f"{selection} names no observed {program} vintage")
    return run_selected(root, program, chosen)


def seed(root: str, program: str) -> ProgramRun:
    """Seed one program (C5): put its `seed` event, then parse the seed's `pending` vintages.

    Args:
        root: The store root.
        program: A registry program.

    Returns:
        The run over the seed's `pending` vintages; no outcome when none is.

    Raises:
        BindError: The program has no capture, so no seed. Nothing is written.
    """
    found = seed_of(root, program)
    if found is None:
        raise BindError(f"{program} has no capture, so no seed")
    if found.event.release_event_id not in stored_events(root, program):
        put_event(root, found.event)
    chosen = [
        v
        for v in observed_vintages(root, program)
        if v["file_vintage_id"] in found.members and v["parse_state"] == "pending"
    ]
    return run_selected(root, program, chosen)


def seeded(root: str, program: str) -> bool:
    """Whether `backfill` leaves a program alone (C5).

    Args:
        root: The store root.
        program: A registry program.

    Returns:
        Whether its `seed` event exists and every seed vintage is `parsed` or `skipped`: none
        `pending` and none `failed`.
    """
    found = seed_of(root, program)
    if found is None or found.event.release_event_id not in stored_events(root, program):
        return False
    return not any(
        v["file_vintage_id"] in found.members and v["parse_state"] in ("pending", "failed")
        for v in observed_vintages(root, program)
    )


def failed_seed_vintages(root: str, program: str) -> list[dict[str, Any]]:
    """The program's seed-member vintages left `failed` (C5): what a `backfill` rerun reports.

    Args:
        root: The store root.
        program: A registry program.

    Returns:
        Their `file_vintage` rows, in `sequence` order; none when the program has no seed or no
        member is `failed`.
    """
    found = seed_of(root, program)
    if found is None:
        return []
    return [
        v
        for v in observed_vintages(root, program)
        if v["file_vintage_id"] in found.members and v["parse_state"] == "failed"
    ]


def parse_pending(root: str, programs: Sequence[str]) -> tuple[list[str], int]:
    """The daily cycle's parse (C7): each program's `pending` vintages, in the order given.

    The selection is every `pending` vintage, not only a run's captures, so a vintage an earlier
    run left `pending` catches up. A program whose parse raises (`BindError`, or a store read or
    write failure) is reported in place and skipped, so it never stops a later program's.

    Args:
        root: The store root.
        programs: The programs the run covers, in registry order.

    Returns:
        Each program's lines (`ProgramRun.lines`), a `not seeded` line for a program with no
        `seed` event, a `cannot parse` line for one whose parse raised, and the parse's exit
        code: `1` when an outcome is `failed`, `held` or `halted`, or a program could not parse,
        else `0`.
    """
    lines: list[str] = []
    code = 0
    for program in programs:
        try:
            run = parse(root, program, "pending")
        except Exception as exc:
            lines.append(f"{program}: cannot parse: {type(exc).__name__}: {exc}")
            code = 1
            continue
        lines += run.lines()
        code = max(code, int(run.failing))
    return lines, code


def observed_vintages(root: str, program: str) -> list[dict[str, Any]]:
    """A program's `observed` vintages in `sequence` order.

    Args:
        root: The store root.
        program: A registry program.

    Returns:
        Their `file_vintage` rows; none when the table does not exist.
    """
    vintages = read_table(location(root, FILE_VINTAGE))
    if vintages is None:
        return []
    mine = vintages.filter(
        (pl.col("program") == program) & (pl.col("artifact_class") == "observed")
    )
    return mine.sort("sequence").to_dicts()


def run_selected(root: str, program: str, chosen: list[Mapping[str, Any]]) -> ProgramRun:
    """Run the routine over chosen `observed` vintages of one program (C4 steps 1–5).

    Args:
        root: The store root.
        program: A registry program.
        chosen: The vintages to parse, each an `observed` `file_vintage` row of the program.

    Returns:
        The run: one outcome per chosen vintage, in `sequence` order.

    Raises:
        BindError: A vintage cannot be bound. Nothing is written.
    """
    events = stored_events(root, program)
    if not any(event.release_kind == "seed" for event in events.values()):
        return ProgramRun(program, tuple(_skip(v, "unseeded") for v in chosen), "unseeded")
    if not chosen:
        return ProgramRun(program, ())
    try:
        check_halt(root, program)
    except ProgramHalted as halt:
        return ProgramRun(program, tuple(_skip(v, "halted", str(halt)) for v in chosen), "halted")
    bindings = bind(root, program, through=max(v["sequence"] for v in chosen))
    for binding in bindings:
        _persist(root, binding, events)
    selected = {v["file_vintage_id"] for v in chosen}
    states = {b.vintage["file_vintage_id"]: b.vintage["parse_state"] for b in bindings}
    unfinished: set[str] = set()  # the data artifacts with a vintage neither parsed nor skipped
    halt: str | None = None
    outcomes = []
    for binding in bindings:
        vintage_id, key = binding.vintage["file_vintage_id"], binding.vintage["artifact_key"]
        if vintage_id in selected:
            state = states[vintage_id]
            if state in _FINISHED:
                outcome = _outcome(binding, state)
            elif halt is not None:
                outcome = _outcome(binding, "halted", halt)
            elif binding.form == "data" and key in unfinished:
                outcome = _outcome(binding, "held")
            else:
                try:
                    check_halt(root, program)
                    outcome = _handle(root, binding, events)
                except ProgramHalted as error:
                    halt = str(error)
                    outcome = _outcome(binding, "halted", halt)
            outcomes.append(outcome)
            if outcome.outcome in (*_FINISHED, "failed"):
                states[vintage_id] = outcome.outcome
        if binding.form == "data" and states[vintage_id] not in _FINISHED:
            unfinished.add(key)
    return ProgramRun(program, tuple(outcomes))


def _persist(root: str, binding: Binding, events: dict[str, ReleaseEvent]) -> None:
    """Persist one new binding: its event, if not stored, then the vintage's `release_event_id`."""
    if not binding.new:
        return
    event, vintage = binding.event, binding.vintage
    if event.release_event_id not in events:
        put_event(root, event)
        events[event.release_event_id] = event
    mark_vintage(
        root,
        vintage["file_vintage_id"],
        state=vintage["parse_state"],
        error=vintage["parse_error"],
        release_event_id=event.release_event_id,
    )


def _handle(root: str, binding: Binding, events: dict[str, ReleaseEvent]) -> Outcome:
    """Dispatch one vintage by its form (C4); any exception but `ProgramHalted` fails it."""
    vintage, event_id = binding.vintage, _event_id(binding)
    vintage_id = vintage["file_vintage_id"]
    try:
        if binding.form == "data":
            diff = diff_vintage(root, vintage, events[event_id])
            classified = classify(root, diff)
            diff = replace(diff, findings=classified.findings)
            done = commit(root, diff, classified.event, classified.counters)
            events[event_id] = classified.event
        elif binding.form == "catalog":
            done = commit_catalog(root, vintage, events[event_id])
        else:
            mark_vintage(root, vintage_id, state="skipped", release_event_id=event_id)
            return _outcome(binding, "skipped")
    except ProgramHalted:
        raise
    except Exception as exc:  # the vintage fails, with its event (C4)
        error = f"{type(exc).__name__}: {exc}"
        mark_vintage(root, vintage_id, state="failed", error=error, release_event_id=event_id)
        events.update(stored_events(root, vintage["program"]))
        return _outcome(binding, "failed", error)
    if done.parse_state == "failed":
        return _outcome(binding, "failed", _parse_error(root, vintage_id))
    return _outcome(binding, "parsed")


def _event_id(binding: Binding) -> str | None:
    return None if binding.event is None else binding.event.release_event_id


def _outcome(binding: Binding, outcome: str, detail: str | None = None) -> Outcome:
    vintage = binding.vintage
    return Outcome(
        outcome, vintage["file_vintage_id"], vintage["artifact_key"], _event_id(binding), detail
    )


def _skip(vintage: Mapping[str, Any], outcome: str, detail: str | None = None) -> Outcome:
    """The outcome of a vintage a guard stopped, as it stands."""
    return Outcome(
        outcome,
        vintage["file_vintage_id"],
        vintage["artifact_key"],
        vintage["release_event_id"],
        detail,
    )


def _parse_error(root: str, file_vintage_id: str) -> str | None:
    """The `parse_error` a commit wrote for one vintage."""
    vintages = read_table(location(root, FILE_VINTAGE))
    return vintages.filter(pl.col("file_vintage_id") == file_vintage_id)["parse_error"].item()
