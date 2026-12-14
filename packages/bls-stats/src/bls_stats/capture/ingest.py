"""The release trigger, `ingest`, and its ledger (BLS Req 9; merge stage S1.3b C8, C9).

`run_ingest` polls the release feeds and, for each release they announce, oldest first:
1. skips it when the ledger holds it `captured`, `missed` or `skipped` (the anti-join);
2. records it `skipped`, with no request, when the calendar lists rows for its program on its
   day and none of a data series (`capture.calendar.DATA_SERIES`): a `prebmk` or `jltst` release
   publishes no data file (merge stage S2.2b C8);
3. records it `missed`, with no request, when it is back-dated: a newer release of its program
   is in the same poll, or a later one is `captured` (AB §7.4). A release skipped at step 2
   back-dates none, since the data file still holds the older release (plan 29's review, M1);
4. for `ces`, `jolts` and `bed`, gates it: a HEAD of the program's data file must show a
   `Last-Modified` at or after the release's `scheduled_at` in the calendar, else it is
   `deferred` (AB §12.2). `qcew` is not gated;
5. captures its files through the shared check (`capture.check`): its due set by GET,
   ignoring validators, unless GET since the release's instant or, for a gated release, unless
   the last GET recorded a `Last-Modified` at or after the one its gate read (BLS's clock on
   both sides); a LABSTAT program's series and mapping files, or QCEW's revisions CSV, by the
   ordinary check;
6. for a gated release, defers it when a due file's latest GET recorded a `Last-Modified`
   before the one its gate read: a stale copy, retried next run (merge stage S2.2b C9);
7. records it `captured` when every check completes, and its program's older `deferred`
   releases `missed` (AB §7.5). A check that ends in `error` records nothing, so the next
   run retries the release.

The feed GETs and the gate's HEAD are the trigger's requests, not captures: they go through the
run's pacer and are logged, and write no `fetch_log` row. After capturing, `ingest` parses every
`pending` vintage of each program it polled that is seeded (`native.driver.parse_pending`;
merge stage S2.2b C7); a run whose every feed failed stops before the parse.

`ledger/ingest_ledger` records what the trigger did: one row per status event of a release,
keyed on (`program`, `release_date`), the date in the entry's archive link (AB §7.2). A
release's status is its latest row by `recorded_at`: `captured`, `missed` and `skipped` are
final, and `deferred` is retried every run (AB §7.3). It records what the trigger did, never
when BLS published: no `knowledge_time` comes from it.
"""

from __future__ import annotations

import logging
import time
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

import httpx
import polars as pl

from bls_stats.capture.archive import PINNED_HEADERS, response_validators
from bls_stats.capture.artifacts import (
    QCEW_REVISIONS_CSV_URL,
    Artifact,
    due_artifacts,
    labstat_reference_artifacts,
)
from bls_stats.capture.calendar import DATA_SERIES, day_series, release_instant, resolved_calendar
from bls_stats.capture.check import (
    ArtifactOutcome,
    CaptureRun,
    capture_run,
    check_artifact,
    open_ledger,
    utcnow,
)
from bls_stats.capture.layout import INGEST_LEDGER, location
from bls_stats.capture.ledger import Columns, create_table, read_table, write_table
from bls_stats.core.config import Settings
from bls_stats.core.http import get
from bls_stats.core.periods import ref_date
from bls_stats.native.driver import parse_pending
from bls_stats.registry import REGISTRY
from bls_stats.releases.feeds import FeedPoll, Release, poll_feeds

log = logging.getLogger(__name__)

INGEST_COLUMNS: Columns = (
    ("program", "string", False),
    ("release_date", "date", False),
    ("ref_date", "date", False),
    ("status", "string", False),
    ("reason", "string", True),
    ("scheduled_at", "timestamp", True),
    ("run_id", "string", False),
    ("recorded_at", "timestamp", False),
)
"""`ingest_ledger`'s declared columns (C8), in order: name, Delta primitive type, nullable."""

STATUSES: tuple[str, ...] = ("captured", "deferred", "missed", "skipped")
"""A release's statuses (C8; `skipped`, merge stage S2.2b C8)."""

SUMMARY_ORDER: tuple[str, ...] = ("captured", "deferred", "missed", "skipped", "failed")
"""What a run did with a release, in the order its summary counts them: a status, or `failed`
for a release whose capture, or whose gate's HEAD, ended in `error` and recorded nothing."""

FINAL_STATUSES: frozenset[str] = frozenset({"captured", "missed", "skipped"})
"""The statuses a release keeps: the trigger skips it for good (AB §7.3)."""


@dataclass(frozen=True)
class ReleaseStatus:
    """A release's latest row in the ingest ledger.

    Attributes:
        status: One of `STATUSES`.
        ref_date: The release's reference period.
        recorded_at: When the trigger recorded it.
    """

    status: str
    ref_date: date
    recorded_at: datetime


@dataclass
class ReleaseOutcome:
    """What one run did with one release.

    Attributes:
        release: The release, as the feed announced it.
        done: `captured`, `deferred`, `missed` or `skipped`, as recorded; or `failed`,
            recorded nowhere.
        outcomes: The checks its capture ran, in order; none unless it reached the capture.
    """

    release: Release
    done: str
    outcomes: list[ArtifactOutcome] = field(default_factory=list)


def run_ingest(
    settings: Settings,
    programs: Sequence[str] | None = None,
    *,
    clock: Callable[[], datetime] | None = None,
    sleep: Callable[[float], None] = time.sleep,
    transport: httpx.BaseTransport | None = None,
    www_transport: httpx.BaseTransport | None = None,
    poll: Callable[..., FeedPoll] = poll_feeds,
    echo: Callable[[str], None] = print,
) -> int:
    """Run the release trigger once over the local store root (C9).

    The refusals come first, before any request (`capture.check.open_ledger`). The ledger
    state, the ingest ledger and the resolved calendar are each read once; a table that does
    not read stops the run. The feeds are then polled through the run's client, and each
    release they announce is handled oldest first.

    Args:
        settings: Resolved settings; `store_uri` is the store root.
        programs: The programs to poll; `None` polls all four.
        clock: Injected UTC clock; `datetime.now(UTC)` when `None`.
        sleep: Injected sleep, for the pacing and the retry backoff.
        transport: Transport for every host but `www.bls.gov`; `None` uses httpx's own.
        www_transport: Transport for `www.bls.gov`; `None` uses the impersonating session.
        poll: The feed poll, `releases.feeds.poll_feeds` by default.
        echo: Where the summary lines go, then the parse's; stdout by default.

    Returns:
        The higher of the capture's exit code (`ingest_exit_code`) and the parse's
        (`native.driver.parse_pending`); `2` when every feed failed or the run cannot start.
    """
    targets = list(programs) if programs else list(REGISTRY)
    now = clock or utcnow
    opened = open_ledger(settings.store_uri, "ingest", log)
    if opened is None:
        return 2
    ledger, state = opened
    try:
        statuses = release_statuses(read_ingest_ledger(ledger.root))
        calendar = resolved_calendar(ledger.root)
    except Exception as exc:  # a table that does not read: the run cannot start
        log.error(
            "ingest cannot start: a ledger table under %s does not read: %s", ledger.root, exc
        )
        return 2
    with capture_run(
        settings,
        ledger,
        state,
        start=now(),
        log=log,
        suffix="-ingest",
        clock=now,
        sleep=sleep,
        transport=transport,
        www_transport=www_transport,
    ) as run:
        polled = poll(run.client, targets, sleep=run.sleep)
        asked = {REGISTRY[program].feed_url for program in targets}
        if asked <= set(polled.failed):
            log.error("ingest: every feed failed; nothing to trigger")
            return 2
        results = _Trigger(run, statuses, calendar).handle(polled.releases)
    parsed, parse_code = parse_pending(ledger.root, targets)
    for line in [*ingest_summary_lines(results, targets), *parsed]:
        echo(line)
    return max(ingest_exit_code(results), parse_code)


def ingest_exit_code(results: Sequence[ReleaseOutcome]) -> int:
    """`ingest`'s exit code (C9, in AB §12.7's shape).

    Args:
        results: What the run did with each release.

    Returns:
        `0` when no release failed, a run with nothing new or only deferrals included; `1`
        when some failed; `2` when every release the run tried to capture failed. A `skipped`
        release counts with those that did not fail.
    """
    tried = [result for result in results if result.done in ("captured", "skipped", "failed")]
    failed = sum(result.done == "failed" for result in tried)
    if failed == 0:
        return 0
    return 2 if failed == len(tried) else 1


def ingest_summary_lines(results: Sequence[ReleaseOutcome], programs: Sequence[str]) -> list[str]:
    """`ingest`'s summary: a line per polled program, then a total (C9).

    Args:
        results: What the run did with each release.
        programs: The programs polled, in order.

    Returns:
        Lines such as `ces: captured 1, missed 3 | 1,024 bytes fetched | new vintages 1`, with
        `nothing new` for a program the run did nothing with.
    """
    groups = [(p, [r for r in results if r.release.program == p]) for p in programs]
    lines = []
    for label, group in [*groups, ("total", list(results))]:
        counts = Counter(result.done for result in group)
        tally = ", ".join(f"{s} {counts[s]}" for s in SUMMARY_ORDER if counts[s]) or "nothing new"
        checks = [outcome for result in group for outcome in result.outcomes]
        fetched = sum(outcome.byte_size for outcome in checks)
        new = sum(outcome.new_vintage for outcome in checks)
        lines.append(f"{label}: {tally} | {fetched:,} bytes fetched | new vintages {new}")
    return lines


def ingest_ledger_uri(root: str) -> str:
    """The `ingest_ledger` table's location under `root`.

    Args:
        root: The store root.

    Returns:
        `<root>/ledger/ingest_ledger`.
    """
    return location(root, INGEST_LEDGER)


def ingest_row(
    *,
    program: str,
    release_date: date,
    ref_date: date,
    status: str,
    reason: str | None,
    scheduled_at: datetime | None,
    run_id: str,
    recorded_at: datetime,
) -> dict[str, Any]:
    """One status event of a release (C8).

    Args:
        program: The feed's program.
        release_date: The date in the entry's archive link.
        ref_date: The entry's reference period.
        status: One of `STATUSES`.
        reason: Why it is `deferred`, `missed` or `skipped`, such as `no calendar time` or
            `publishes no data file: jltst`; `None` for `captured`.
        scheduled_at: The calendar instant the run used, or `None` when there was none.
        run_id: The `ingest` run's id, as in `fetch_log`.
        recorded_at: The run's clock.

    Returns:
        The row, keyed by `INGEST_COLUMNS`' names.

    Raises:
        ValueError: `status` is not one of `STATUSES`, or `reason` is missing for a `deferred`
            or `missed` release, or given for a `captured` one.
    """
    if status not in STATUSES:
        raise ValueError(f"ingest_ledger status must be one of {STATUSES}, not {status!r}")
    if (reason is None) != (status == "captured"):
        raise ValueError(f"a {status} release takes {'no' if status == 'captured' else 'a'} reason")
    return {
        "program": program,
        "release_date": release_date,
        "ref_date": ref_date,
        "status": status,
        "reason": reason,
        "scheduled_at": scheduled_at,
        "run_id": run_id,
        "recorded_at": recorded_at,
    }


def read_ingest_ledger(root: str) -> pl.DataFrame | None:
    """The whole `ingest_ledger` table under `root`.

    Args:
        root: The store root.

    Returns:
        Its rows, or `None` if it has never been written.
    """
    return read_table(ingest_ledger_uri(root))


def append_ingest_rows(root: str, rows: Sequence[Mapping[str, Any]]) -> None:
    """Append rows to `ingest_ledger` as one Delta commit, creating it on first use.

    Args:
        root: The store root.
        rows: Rows from `ingest_row`.

    Raises:
        ValueError: A row's columns differ from the declared ones.
    """
    if not rows:
        return
    uri = ingest_ledger_uri(root)
    create_table(uri, INGEST_COLUMNS)
    write_table(uri, INGEST_COLUMNS, rows)


def release_statuses(ledger: pl.DataFrame | None) -> dict[tuple[str, date], ReleaseStatus]:
    """Each release's status: its latest row by `recorded_at` (C8).

    Args:
        ledger: The ingest ledger (`read_ingest_ledger`), or `None`.

    Returns:
        The status of each (`program`, `release_date`) the ledger holds.
    """
    if ledger is None or ledger.is_empty():
        return {}
    latest = ledger.sort("recorded_at").unique(["program", "release_date"], keep="last")
    return {
        (row["program"], row["release_date"]): ReleaseStatus(
            row["status"], row["ref_date"], row["recorded_at"]
        )
        for row in latest.iter_rows(named=True)
    }


class _Trigger:
    """One run's handling of the releases a poll announced (C9 steps 4–8)."""

    def __init__(
        self,
        run: CaptureRun,
        statuses: dict[tuple[str, date], ReleaseStatus],
        calendar: pl.DataFrame | None,
    ) -> None:
        self.run, self.statuses, self.calendar = run, statuses, calendar

    def handle(self, releases: Sequence[Release]) -> list[ReleaseOutcome]:
        newest: dict[str, date] = {}
        for release in releases:
            if self._non_data_series(release):
                continue  # it back-dates nothing, final or not (plan 29's review, M1)
            newest[release.program] = max(
                release.release_date, newest.get(release.program, release.release_date)
            )
        results = []
        for release in sorted(releases, key=lambda r: r.release_date):
            status = self.statuses.get((release.program, release.release_date))
            if status is not None and status.status in FINAL_STATUSES:
                continue  # the anti-join: no request
            results.append(self._handle(release, newest))
        return results

    def _handle(self, release: Release, newest: Mapping[str, date]) -> ReleaseOutcome:
        program, day = release.program, release.release_date
        if listed := self._non_data_series(release):
            reason = f"publishes no data file: {', '.join(listed)}"
            return self._record(release, "skipped", reason, None)
        later = max(newest[program], self._latest_captured(program) or day)
        if later > day:
            return self._record(release, "missed", f"back-dated by {later}", None)
        at = release_instant(self.calendar, program, day)
        modified = None
        if REGISTRY[program].freshness_checked:
            if at is None:
                log.warning("%s release %s: the calendar gives no time; deferred", program, day)
                return self._record(release, "deferred", "no calendar time", None)
            verdict, modified = self._gate(release, at)
            if verdict == "failed":
                return ReleaseOutcome(release, "failed")
            if verdict is not None:
                return self._record(release, "deferred", verdict, at)
        outcomes = self._capture(release, at, modified)
        if any(outcome.outcome == "error" for outcome in outcomes):
            log.warning("%s release %s: a check ended in error; retried next run", program, day)
            return ReleaseOutcome(release, "failed", outcomes)
        stale = None if modified is None else self._stale(release, modified)
        if stale is not None:
            result = self._record(release, "deferred", stale, at)
            result.outcomes = outcomes
            return result
        result = self._record(release, "captured", None, at)
        result.outcomes = outcomes
        self._supersede(release)
        return result

    def _non_data_series(self, release: Release) -> tuple[str, ...]:
        """Step 2: the series the calendar lists on the release's day when none of them publishes
        its program's data file (merge stage S2.2b C8), else none."""
        listed = day_series(self.calendar, release.program, release.release_date)
        return () if set(listed) & set(DATA_SERIES[release.program]) else listed

    def _latest_captured(self, program: str) -> date | None:
        days = [
            day for (p, day), s in self.statuses.items() if p == program and s.status == "captured"
        ]
        return max(days, default=None)

    def _gate(self, release: Release, at: datetime) -> tuple[str | None, datetime | None]:
        """The freshness gate (AB §12.2): its verdict, and the data file's `Last-Modified`.

        The verdict is `None` when fresh, a deferral's reason, or `failed`. A fresh file's
        `Last-Modified` is at or after `at`.
        """
        (data,) = due_artifacts(release.program, release.release_date)
        try:
            response = get(
                self.run.client,
                data.url,
                method="HEAD",
                headers=PINNED_HEADERS,
                sleep=self.run.sleep,
            )
        except httpx.HTTPError as exc:
            log.warning("%s release %s: the gate's HEAD failed: %s", *self._label(release), exc)
            return "failed", None
        last_modified, _ = response_validators(response)
        log.info(
            "%s release %s: gate HEAD %s, Last-Modified %s, scheduled %s",
            *self._label(release),
            data.key,
            last_modified.isoformat() if last_modified else None,
            at.isoformat(),
        )
        if last_modified is None:
            return "no Last-Modified", None
        if last_modified < at:
            reason = f"not fresh: Last-Modified {last_modified.isoformat()} before {at.isoformat()}"
            return reason, last_modified
        return None, last_modified

    def _stale(self, release: Release, modified: datetime) -> str | None:
        """Step 6: a deferral's reason when a due file's latest GET holds a copy older than the
        gate's (merge stage S2.2b C9), else `None`. BLS's clock is on both sides."""
        for artifact in due_artifacts(release.program, release.release_date):
            got = self.run.state.last_get_modified.get(artifact.key)
            if got is None or got < modified:
                shown = got.isoformat() if got is not None else "none"
                return f"stale copy: Last-Modified {shown} before the gate's {modified.isoformat()}"
        return None

    def _capture(
        self, release: Release, at: datetime | None, modified: datetime | None
    ) -> list[ArtifactOutcome]:
        """Step 7: the due set by GET, except a file GET since the release, then the ordinary checks.

        A due file's last completed GET stands for the release when it was since the release's
        instant, `at`. For a gated release it must be since the `Last-Modified` its gate read,
        `modified`, which is later: a file swapped after an earlier GET is GET again (plan 26's
        review, finding 2). That comparison stays within BLS's clock: the GET's recorded
        `Last-Modified`, not the time it was sent, so a GET that received a stale copy, which
        carries the old one, is repeated (plan 26's re-review, item a). `at` `None`, a QCEW
        release the calendar does not time, GETs them all.
        """
        note = "{} release {}".format(*self._label(release))
        state, outcomes = self.run.state, []
        for artifact in due_artifacts(release.program, release.release_date):
            if modified is None:
                got, since = state.last_get.get(artifact.key), at
            else:  # BLS's clock on both sides
                got, since = state.last_get_modified.get(artifact.key), modified
            if since is not None and got is not None and got >= since:
                log.info("%s: %s, got %s, since %s; not repeated", artifact.key, note, got, since)
                continue
            outcomes.append(check_artifact(self.run, artifact, force_get=True, note=note))
        for artifact in _reference_artifacts(release.program):
            outcomes.append(check_artifact(self.run, artifact, note=note))
        return outcomes

    def _record(
        self, release: Release, status: str, reason: str | None, at: datetime | None
    ) -> ReleaseOutcome:
        program, day = release.program, release.release_date
        reference = ref_date(program, release.ref_year, release.ref_period)
        self._append(program, day, reference, status, reason, at)
        log.info("%s release %s: %s%s", program, day, status, f" ({reason})" if reason else "")
        return ReleaseOutcome(release, status)

    def _supersede(self, release: Release) -> None:
        """AB §7.5: the program's older `deferred` releases become `missed`."""
        for (program, day), status in list(self.statuses.items()):
            if (
                program == release.program
                and day < release.release_date
                and status.status == "deferred"
            ):
                reason = f"superseded by {release.release_date}"
                self._append(program, day, status.ref_date, "missed", reason, None)
                log.info("%s release %s: missed (%s)", program, day, reason)

    def _append(
        self,
        program: str,
        day: date,
        reference: date,
        status: str,
        reason: str | None,
        at: datetime | None,
    ) -> None:
        recorded_at = self.run.clock()
        row = ingest_row(
            program=program,
            release_date=day,
            ref_date=reference,
            status=status,
            reason=reason,
            scheduled_at=at,
            run_id=self.run.run_id,
            recorded_at=recorded_at,
        )
        append_ingest_rows(self.run.root, [row])
        self.statuses[(program, day)] = ReleaseStatus(status, reference, recorded_at)

    @staticmethod
    def _label(release: Release) -> tuple[str, date]:
        return release.program, release.release_date


def _reference_artifacts(program: str) -> list[Artifact]:
    """What a release captures by the ordinary check: a LABSTAT program's series and mapping
    files, or QCEW's revisions CSV (Req 26)."""
    if REGISTRY[program].series_prefix is None:
        return [Artifact(program, QCEW_REVISIONS_CSV_URL)]
    return labstat_reference_artifacts(program)
