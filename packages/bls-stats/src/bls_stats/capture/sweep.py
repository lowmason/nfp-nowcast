"""The daily sweep (BLS Req 9's sweep, as amended by merge stages S1.3 C7–C9 and S1.3b C10).

`run_sweep` checks every artifact of `capture.artifacts.sweep_artifacts`, in order, through the
shared check (`capture.check.check_artifact`): a HEAD on every host but `www.bls.gov`, a GET
after `changed` and at every sweep for a `www.bls.gov` artifact, then the writes in order. It
then parses every `pending` vintage of each seeded program (`native.driver.parse_pending`;
merge stage S2.2b C7).

**The due-date GET** (Req 9 step 4). For each program, the sweep takes the calendar's latest
release scheduled at or before the run's start, over every series but the preliminary
benchmark's, whose page is GET at every sweep. Each artifact of that release's due set with no
GET since that instant is GET ignoring validators, with no HEAD (`due_date_gets`). So the first
sweep after a release, a day late included, GETs its files unless `ingest` already has.

Before any request the run refuses, with exit 2, a root that is a URI rather than a local
path, a root that holds as-built tables (BLS F3), and a system temporary directory on another
filesystem than the root; a ledger table that does not read stops it too
(`capture.check.open_ledger`). It logs a line per artifact, and writes a line per program,
then a total, then the parse's lines, to `echo`.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Sequence
from datetime import UTC, datetime

import httpx
import polars as pl

from bls_stats.capture.artifacts import Artifact, due_artifacts, sweep_artifacts
from bls_stats.capture.calendar import calendar_or_warning
from bls_stats.capture.check import (
    ArtifactOutcome,
    capture_run,
    check_artifact,
    open_ledger,
    summary_line,
    utcnow,
)
from bls_stats.capture.ledger import LedgerState
from bls_stats.core.config import Settings
from bls_stats.native.driver import parse_pending
from bls_stats.registry import REGISTRY

log = logging.getLogger(__name__)


def run_sweep(
    settings: Settings,
    *,
    clock: Callable[[], datetime] | None = None,
    sleep: Callable[[float], None] = time.sleep,
    transport: httpx.BaseTransport | None = None,
    www_transport: httpx.BaseTransport | None = None,
    artifacts: Sequence[Artifact] | None = None,
    echo: Callable[[str], None] = print,
) -> int:
    """Run one sweep over the local store root `settings.store_uri` (S1.3 C9).

    The refusals come first, before any request (`capture.check.open_ledger`). The ledger and
    the calendar are then each read once, the ledger kept current in memory: the store has a
    single writer (Req 7a). The calendar decides the due-date GET (`due_date_gets`). One client
    serves the run and is closed when it ends (`capture.check.capture_run`).

    Args:
        settings: Resolved settings; `store_uri` is the store root.
        clock: Injected UTC clock; `datetime.now(UTC)` when `None`.
        sleep: Injected sleep, for the pacing and the retry backoff.
        transport: Transport for every host but `www.bls.gov`; `None` uses httpx's own.
        www_transport: Transport for `www.bls.gov`; `None` uses the impersonating session.
        artifacts: The artifacts to check, in order; `None` checks `sweep_artifacts` for the
            clock's UTC year.
        echo: Where the summary lines go (`summary_lines`), then the parse's; stdout by
            default.

    Returns:
        The higher of the capture's exit code (`exit_code`) and the parse's
        (`native.driver.parse_pending`), or `2` when the run cannot start.
    """
    now = clock or utcnow
    opened = open_ledger(settings.store_uri, "sweep", log)
    if opened is None:
        return 2
    ledger, state = opened
    start = now()
    year = start.astimezone(UTC).year
    to_check = list(artifacts) if artifacts is not None else sweep_artifacts(year)
    due = due_date_gets(calendar_or_warning(settings.store_uri), state, start)
    with capture_run(
        settings,
        ledger,
        state,
        start=start,
        log=log,
        clock=now,
        sleep=sleep,
        transport=transport,
        www_transport=www_transport,
    ) as run:
        outcomes = [
            check_artifact(
                run,
                artifact,
                force_get=artifact.key in due,
                note="due-date GET" if artifact.key in due else "",
            )
            for artifact in to_check
        ]
    parsed, parse_code = parse_pending(ledger.root, list(REGISTRY))
    for line in [*summary_lines(outcomes), *parsed]:
        echo(line)
    return max(exit_code(outcomes), parse_code)


def due_date_gets(calendar: pl.DataFrame | None, state: LedgerState, start: datetime) -> set[str]:
    """The artifacts this sweep GETs ignoring validators: Req 9 step 4's due-date GET (C10).

    Args:
        calendar: The resolved calendar, or `None` when there is none.
        state: The ledger state the run starts from; its `last_get` dates each artifact's
            latest completed GET.
        start: The run's start.

    Returns:
        The keys of the artifacts in each program's due set (`due_artifacts`) for its latest
        release scheduled at or before `start`, over every series but `prebmk`, that have no
        GET since that release's instant.
    """
    if calendar is None:
        return set()
    past = calendar.filter(
        (pl.col("series") != "prebmk")
        & pl.col("scheduled_at").is_not_null()
        & (pl.col("scheduled_at") <= start)
    )
    due: set[str] = set()
    for program in REGISTRY:
        releases = past.filter(pl.col("program") == program).sort("scheduled_at")
        if releases.is_empty():
            continue
        latest = releases.row(-1, named=True)
        for artifact in due_artifacts(program, latest["release_date"]):
            got = state.last_get.get(artifact.key)
            if got is None or got < latest["scheduled_at"]:
                due.add(artifact.key)
    return due


def exit_code(outcomes: Sequence[ArtifactOutcome]) -> int:
    """The sweep's exit code (S1.3 C9, in AB §12.7's shape).

    Args:
        outcomes: Every artifact's outcome in the run.

    Returns:
        `0` when no check ends in `error` (`absent` is not an error), `1` when some but not
        all do, and `2` when all do.
    """
    errors = sum(outcome.outcome == "error" for outcome in outcomes)
    if errors == 0:
        return 0
    return 2 if errors == len(outcomes) else 1


def summary_lines(outcomes: Sequence[ArtifactOutcome]) -> list[str]:
    """The run's summary (S1.3 C9): a line per program, in sweep order, then a total.

    Each line gives the counts by final outcome, the bytes fetched and the new vintages, as
    `ces: new_bytes 8 | 1,024 bytes fetched | new vintages 8` (`capture.check.summary_line`).

    Args:
        outcomes: Every artifact's outcome in the run.

    Returns:
        The lines, without newlines.
    """
    programs: dict[str, list[ArtifactOutcome]] = {}
    for outcome in outcomes:
        programs.setdefault(outcome.artifact.program, []).append(outcome)
    groups = [*programs.items(), ("total", list(outcomes))]
    return [summary_line(label, group) for label, group in groups]
