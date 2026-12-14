"""The release calendar, derived from the archive (BLS Req 10; merge stage S1.3b C5, C6).

`ledger/release_calendar` holds the rows of every parsed `_calendar` vintage: one row per
release per vintage, with the vintage's `artifact_key`, `file_vintage_id` and
`first_observed_at`. It is unpartitioned, written from a declared schema, and overwritten in
one Delta commit only when its derived rows change (`write_calendar`).

The resolved read (`resolved_calendar`) is the calendar's current view, keyed on (`program`,
`series`, `release_date`):
1. **Within one source artifact**, its vintages ordered by `sequence`, the latest vintage
   whose date range covers a release decides whether it stands. A release a later vintage
   drops from inside its own range is gone, as a cancellation is; one the file has rolled past
   persists from the older vintage.
2. **Across sources**, `scheduled_at` comes from `bls_ics`, else `schedule`, else
   `qcew_full_data`; `ref_date` from `schedule`, else `qcew_full_data`, else `archive`; and
   `full_data_available_date` from `qcew_full_data`. Each resolved row lists the sources that
   hold it.

`run_calendar` is `calendar build` and `calendar refresh` (C6): it checks the mode's sources
through the shared check (`capture.check`), GET-only under `_calendar`, then rebuilds the table
from every archived `_calendar` vintage. A vintage that fails to parse logs a WARNING and
contributes no row, so the resolved read falls back to that artifact's previous parsed vintage.
It then marks each `_calendar` vintage `parsed`, or `failed` with its error, writing only the
vintages whose state changes, and no `release_event_id` (merge stage S2.2b C7).
"""

from __future__ import annotations

import gzip
import logging
import time
from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from datetime import date, datetime
from functools import partial
from pathlib import Path
from typing import Any

import httpx
import polars as pl

from bls_stats.capture.artifacts import (
    BLS_ICS_URL,
    CALENDAR_PROGRAM,
    QCEW_FULL_DATA_URL,
    calendar_artifact,
    calendar_artifacts,
)
from bls_stats.capture.check import (
    ArtifactOutcome,
    capture_run,
    check_artifact,
    open_ledger,
    summary_line,
    utcnow,
)
from bls_stats.capture.layout import RELEASE_CALENDAR, location
from bls_stats.capture.ledger import (
    Columns,
    Ledger,
    LedgerState,
    create_table,
    read_table,
    write_table,
)
from bls_stats.core.config import Settings
from bls_stats.native.commit import mark_vintage
from bls_stats.registry import REGISTRY
from bls_stats.releases.calendar import (
    EASTERN,
    EASTERN_ZONE,
    CalendarRow,
    scrape_archive,
    scrape_qcew_full_data,
    scrape_schedule,
)
from bls_stats.releases.ics import parse_ics

log = logging.getLogger(__name__)

CALENDAR_COLUMNS: Columns = (
    ("program", "string", False),
    ("series", "string", False),
    ("ref_date", "date", True),
    ("release_date", "date", False),
    ("scheduled_at", "timestamp", True),
    ("zone", "string", False),
    ("full_data_available_date", "date", True),
    ("source", "string", False),
    ("artifact_key", "string", False),
    ("file_vintage_id", "string", False),
    ("first_observed_at", "timestamp", False),
)
"""`release_calendar`'s declared columns (C5), in order: name, Delta primitive type, nullable."""

SOURCES: tuple[str, ...] = ("bls_ics", "schedule", "archive", "qcew_full_data")
"""The calendar's sources, in the order a resolved row lists them."""

RESOLVED_SCHEMA: dict[str, pl.DataType] = {
    "program": pl.String(),
    "series": pl.String(),
    "release_date": pl.Date(),
    "ref_date": pl.Date(),
    "scheduled_at": pl.Datetime("us", "UTC"),
    "full_data_available_date": pl.Date(),
    "sources": pl.List(pl.String()),
}
"""The resolved calendar's columns (`resolve`)."""

_SCHEDULED_AT = ("bls_ics", "schedule", "qcew_full_data")
_REF_DATE = ("schedule", "qcew_full_data", "archive")
_FULL_DATA = ("qcew_full_data",)
_POLARS = {"string": pl.String(), "date": pl.Date(), "timestamp": pl.Datetime("us", "UTC")}

Key = tuple[str, str, date]
"""A release's key: (`program`, `series`, `release_date`)."""

DATA_SERIES: dict[str, tuple[str, ...]] = {
    "ces": ("empsit",),
    "jolts": ("jolts",),
    "bed": ("cewbd",),
    "qcew": ("cewqtr", "cewqtr_full"),
}
"""Each program's calendar series whose releases publish its data file (merge stage S2.2b C8).

A `prebmk` or `jltst` release publishes none: `ingest` records its entry `skipped`."""


Parser = Callable[[bytes], list[CalendarRow]]
"""A calendar source's parser: a body's bytes to its releases."""


def run_calendar(
    settings: Settings,
    mode: str,
    *,
    clock: Callable[[], datetime] | None = None,
    sleep: Callable[[float], None] = time.sleep,
    transport: httpx.BaseTransport | None = None,
    www_transport: httpx.BaseTransport | None = None,
    echo: Callable[[str], None] = print,
) -> int:
    """Run `calendar build` or `calendar refresh` over the local store root (C6).

    1. The refusals run before any request (`capture.check.open_ledger`), and so does a read
       of the stored calendar.
    2. The mode's sources are checked in order under one `run_id` (`calendar_artifacts`).
    3. The table is rebuilt from every `_calendar` vintage (`derive_calendar`) and written
       when its rows change (`write_calendar`).
    4. Each `_calendar` vintage is marked `parsed`, or `failed` with its error, where its state
       changes (merge stage S2.2b C7).

    Args:
        settings: Resolved settings; `store_uri` is the store root.
        mode: `"build"` or `"refresh"`.
        clock: Injected UTC clock; `datetime.now(UTC)` when `None`.
        sleep: Injected sleep, for the pacing and the retry backoff.
        transport: Transport for every host but `www.bls.gov`; `None` uses httpx's own.
        www_transport: Transport for `www.bls.gov`; `None` uses the impersonating session.
        echo: Where the summary lines go; stdout by default.

    Returns:
        The exit code (`calendar_exit_code`), or `2` when the run cannot start.

    Raises:
        ValueError: `mode` is not `"build"` or `"refresh"`.
    """
    artifacts = calendar_artifacts(mode)
    command, now = f"calendar {mode}", clock or utcnow
    opened = open_ledger(settings.store_uri, command, log)
    if opened is None:
        return 2
    ledger, state = opened
    try:
        read_calendar(settings.store_uri)
    except Exception as exc:  # a table that does not read: the run cannot start
        log.error("%s cannot start: %s does not read: %s", command, calendar_uri(ledger.root), exc)
        return 2
    with capture_run(
        settings,
        ledger,
        state,
        start=now(),
        log=log,
        suffix=f"-calendar-{mode}",
        clock=now,
        sleep=sleep,
        transport=transport,
        www_transport=www_transport,
    ) as run:
        outcomes = [check_artifact(run, artifact) for artifact in artifacts]
    rows, failed = derive_calendar(ledger)
    write_calendar(ledger.root, rows)
    _mark_parsed(ledger, failed)
    code = calendar_exit_code(outcomes, state, failed)
    resolved = resolved_calendar(ledger.root)
    for line in [summary_line("capture", outcomes), *release_lines(resolved)]:
        echo(line)
    return code


def calendar_parsers() -> dict[str, tuple[str, Parser]]:
    """Each calendar source's source name and parser, by artifact key (C4, C5).

    Returns:
        `bls_ics` for `bls.ics`, `schedule` and `archive` for each program's pages, and
        `qcew_full_data` for the QCEW full-data page.
    """
    parsers: dict[str, tuple[str, Parser]] = {
        calendar_artifact(BLS_ICS_URL).key: ("bls_ics", parse_ics),
        calendar_artifact(QCEW_FULL_DATA_URL).key: ("qcew_full_data", scrape_qcew_full_data),
    }
    for program, spec in REGISTRY.items():
        if spec.schedule_url is not None:
            parse = partial(scrape_schedule, program=program)
            parsers[calendar_artifact(spec.schedule_url).key] = ("schedule", parse)
        if spec.archive_url is not None:
            parse = partial(scrape_archive, program=program)
            parsers[calendar_artifact(spec.archive_url).key] = ("archive", parse)
    return parsers


def derive_calendar(ledger: Ledger) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """The table's rows, from every archived `_calendar` vintage (C6 step 4).

    Each vintage is read from its blob, its `content_encoding` undone, and its artifact's
    parser run on it. A vintage that fails, however it fails, logs a WARNING naming its
    artifact, its vintage and the error, and contributes no row.

    Args:
        ledger: The ledger under the store root.

    Returns:
        The rows (`calendar_rows`), and each vintage that failed to parse, by id, with its
        error: the exception's class and message.
    """
    vintages = ledger.read_file_vintage()
    if vintages is None:
        return [], {}
    parsers = calendar_parsers()
    rows: list[dict[str, Any]] = []
    failed: dict[str, str] = {}
    ours = vintages.filter(pl.col("program") == CALENDAR_PROGRAM).sort("sequence")
    for vintage in ours.iter_rows(named=True):
        key, vintage_id = vintage["artifact_key"], vintage["file_vintage_id"]
        try:
            source, parse = parsers[key]
            body = (Path(ledger.root) / vintage["blob_key"]).read_bytes()
            if vintage["content_encoding"] == "gzip":
                body = gzip.decompress(body)
            parsed = parse(body)
        except Exception as exc:  # a vintage that does not parse contributes no row (C6)
            log.warning(
                "%s: vintage %s does not parse: %s: %s", key, vintage_id, type(exc).__name__, exc
            )
            failed[vintage_id] = f"{type(exc).__name__}: {exc}"
            continue
        rows.extend(
            calendar_rows(
                parsed,
                source=source,
                artifact_key=key,
                file_vintage_id=vintage_id,
                first_observed_at=vintage["first_observed_at"],
            )
        )
    return rows, failed


def calendar_exit_code(
    outcomes: Sequence[ArtifactOutcome], state: LedgerState, failed: Mapping[str, str]
) -> int:
    """A calendar command's exit code (C6).

    Args:
        outcomes: The mode's checks, in order.
        state: The run's ledger state, current after its checks.
        failed: The vintages that failed to parse, by id (`derive_calendar`).

    Returns:
        `0` when no check ends in `error` and the latest vintage of each checked artifact
        parses; `1` when a check ends in `error`, or such a latest vintage does not parse, so
        the calendar runs on an older vintage of it; `2` when every check ends in `error`.
        Any other vintage that fails to parse leaves the code alone.
    """
    errors = sum(outcome.outcome == "error" for outcome in outcomes)
    if errors and errors == len(outcomes):
        return 2
    stale = []
    for outcome in outcomes:
        latest = state.latest.get(outcome.artifact.key)
        if latest is not None and latest.file_vintage_id in failed:
            stale.append(outcome.artifact.key)
    for key in stale:
        log.warning("%s: the latest vintage does not parse; the calendar keeps older ones", key)
    return 1 if errors or stale else 0


def release_lines(resolved: pl.DataFrame | None) -> list[str]:
    """A line per registry program: its resolved releases, and how many have a time (C6).

    Args:
        resolved: The resolved calendar, or `None` when there is no table.

    Returns:
        Lines such as `ces: 228 releases, 25 with scheduled_at`.
    """
    lines = []
    for program in REGISTRY:
        mine = resolved.filter(pl.col("program") == program) if resolved is not None else None
        count = mine.height if mine is not None else 0
        timed = mine["scheduled_at"].is_not_null().sum() if mine is not None else 0
        lines.append(f"{program}: {count} releases, {timed} with scheduled_at")
    return lines


def calendar_uri(root: str) -> str:
    """The `release_calendar` table's location under `root`.

    Args:
        root: The store root.

    Returns:
        `<root>/ledger/release_calendar`.
    """
    return location(root, RELEASE_CALENDAR)


def calendar_rows(
    rows: Iterable[CalendarRow],
    *,
    source: str,
    artifact_key: str,
    file_vintage_id: str,
    first_observed_at: datetime,
) -> list[dict[str, Any]]:
    """One parsed vintage's rows, as the table holds them.

    Args:
        rows: The vintage's parsed releases.
        source: The parser's source, one of `SOURCES`.
        artifact_key: The parsed artifact.
        file_vintage_id: The parsed vintage.
        first_observed_at: That vintage's first observation.

    Returns:
        The rows, keyed by `CALENDAR_COLUMNS`' names, each in zone `America/New_York`.
    """
    return [
        {
            "program": row.program,
            "series": row.series,
            "ref_date": row.ref_date,
            "release_date": row.release_date,
            "scheduled_at": row.scheduled_at,
            "zone": EASTERN_ZONE,
            "full_data_available_date": row.full_data_available_date,
            "source": source,
            "artifact_key": artifact_key,
            "file_vintage_id": file_vintage_id,
            "first_observed_at": first_observed_at,
        }
        for row in rows
    ]


def read_calendar(root: str) -> pl.DataFrame | None:
    """The whole `release_calendar` table under `root`.

    Args:
        root: The store root.

    Returns:
        Its rows, or `None` if it has never been written.
    """
    return read_table(calendar_uri(root))


def write_calendar(root: str, rows: Sequence[Mapping[str, Any]]) -> bool:
    """Overwrite `release_calendar` with `rows` in one Delta commit, unless they are its rows.

    Args:
        root: The store root.
        rows: Every parsed vintage's rows (`calendar_rows`).

    Returns:
        Whether the table was written: `False` when `rows` equal the stored rows, in any order,
        and when both are empty.
    """
    uri = calendar_uri(root)
    derived = pl.DataFrame(list(rows), schema={n: _POLARS[t] for n, t, _ in CALENDAR_COLUMNS})
    stored = read_table(uri)
    if _sorted(derived).equals(_sorted(stored if stored is not None else derived.clear())):
        return False
    create_table(uri, CALENDAR_COLUMNS)
    write_table(uri, CALENDAR_COLUMNS, rows, mode="overwrite")
    return True


def resolved_calendar(root: str) -> pl.DataFrame | None:
    """The calendar's current view under `root` (C5), each row's vintage ordered by `sequence`.

    Args:
        root: The store root.

    Returns:
        `resolve` over the stored rows, or `None` when the table has never been written.
    """
    table = read_calendar(root)
    if table is None:
        return None
    vintages = Ledger(root).read_file_vintage()
    sequences = (
        vintages.filter(pl.col("program") == CALENDAR_PROGRAM).select("file_vintage_id", "sequence")
        if vintages is not None
        else pl.DataFrame(schema={"file_vintage_id": pl.String(), "sequence": pl.Int64()})
    )
    return resolve(table.join(sequences, on="file_vintage_id").iter_rows(named=True))


def resolve(rows: Iterable[Mapping[str, Any]]) -> pl.DataFrame:
    """Resolve calendar rows, each with its vintage's `sequence`, into one row per release (C5).

    Args:
        rows: Rows of the table, each with a `sequence` column added.

    Returns:
        One row per (`program`, `series`, `release_date`) that stands, sorted by that key, in
        `RESOLVED_SCHEMA`.
    """
    by_artifact: dict[str, dict[int, list[Mapping[str, Any]]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for row in rows:
        by_artifact[row["artifact_key"]][row["sequence"]].append(row)
    standing: dict[Key, list[Mapping[str, Any]]] = defaultdict(list)
    for vintages in by_artifact.values():
        for key, row in _standing(vintages).items():
            standing[key].append(row)
    resolved = [_resolved(key, standing[key]) for key in sorted(standing)]
    return pl.DataFrame(resolved, schema=RESOLVED_SCHEMA)


def calendar_or_warning(root: str) -> pl.DataFrame | None:
    """The resolved calendar for a sweep's due-date GET (C10), or `None` after one WARNING.

    An absent or unreadable calendar gives no forced GET, and never changes the sweep's exit
    code.

    Args:
        root: The store root.

    Returns:
        `resolved_calendar(root)`, or `None` when there is no table or it does not read.
    """
    try:
        resolved = resolved_calendar(root)
    except Exception as exc:  # a calendar that does not read gives no forced GET
        log.warning("the calendar under %s does not read (%s); no due-date GET", root, exc)
        return None
    if resolved is None:
        log.warning("no calendar under %s; no due-date GET", root)
    return resolved


def release_instant(resolved: pl.DataFrame | None, program: str, day: date) -> datetime | None:
    """A release's instant: the resolved calendar's `scheduled_at` for `program` on `day` (C9).

    Only the program's data series count (`DATA_SERIES`; merge stage S2.2b C8), and the earliest
    wins.

    Args:
        resolved: The resolved calendar (`resolved_calendar`), or `None` when there is none.
        program: A registry program.
        day: The release's date.

    Returns:
        The earliest such instant in UTC, or `None` when the calendar gives none.
    """
    rows = _on_day(resolved, program, day)
    return rows.filter(pl.col("series").is_in(DATA_SERIES[program]))["scheduled_at"].min()


def day_series(resolved: pl.DataFrame | None, program: str, day: date) -> tuple[str, ...]:
    """The series the resolved calendar lists for `program` on `day` (merge stage S2.2b C8).

    Args:
        resolved: The resolved calendar (`resolved_calendar`), or `None` when there is none.
        program: A registry program.
        day: A release's date.

    Returns:
        The series, sorted; none when the calendar lists no row that day.
    """
    return tuple(sorted(set(_on_day(resolved, program, day)["series"])))


def _on_day(resolved: pl.DataFrame | None, program: str, day: date) -> pl.DataFrame:
    """The resolved rows of `program` on `day`; none with no calendar."""
    if resolved is None:
        return pl.DataFrame(schema=RESOLVED_SCHEMA)
    return resolved.filter((pl.col("program") == program) & (pl.col("release_date") == day))


def show_lines(resolved: pl.DataFrame, program: str) -> list[str]:
    """`calendar show`'s lines: a header, then `program`'s releases in `release_date` order.

    Args:
        resolved: The resolved calendar (`resolved_calendar`).
        program: A registry program.

    Returns:
        One line per release, `scheduled_at` shown in US Eastern time, `-` for a null.
    """
    lines = ["release_date  series       ref_date    scheduled (ET)        full_data   sources"]
    for row in (
        resolved.filter(pl.col("program") == program).sort("release_date").iter_rows(named=True)
    ):
        at = row["scheduled_at"]
        eastern = at.astimezone(EASTERN).strftime("%Y-%m-%d %H:%M %Z") if at else "-"
        lines.append(
            f"{row['release_date']}    {row['series']:<11}  {_text(row['ref_date']):<10}  "
            f"{eastern:<20}  {_text(row['full_data_available_date']):<10}  "
            f"{', '.join(row['sources'])}"
        )
    return lines


def _mark_parsed(ledger: Ledger, failed: Mapping[str, str]) -> None:
    """Mark each `_calendar` vintage `parsed`, or `failed` with its error, where that changes."""
    vintages = ledger.read_file_vintage()
    if vintages is None:
        return
    ours = vintages.filter(pl.col("program") == CALENDAR_PROGRAM)
    for vintage in ours.iter_rows(named=True):
        vintage_id = vintage["file_vintage_id"]
        state = ("failed", failed[vintage_id]) if vintage_id in failed else ("parsed", None)
        if (vintage["parse_state"], vintage["parse_error"]) != state:
            mark_vintage(ledger.root, vintage_id, state=state[0], error=state[1])


def _standing(vintages: Mapping[int, list[Mapping[str, Any]]]) -> dict[Key, Mapping[str, Any]]:
    """One artifact's releases that stand: each decided by the latest vintage covering it."""
    order = sorted(vintages)
    held = {seq: {_key(row): row for row in vintages[seq]} for seq in order}
    spans = {seq: (min(k[2] for k in held[seq]), max(k[2] for k in held[seq])) for seq in order}
    standing: dict[Key, Mapping[str, Any]] = {}
    for key in {key for seq in order for key in held[seq]}:
        decider = next(s for s in reversed(order) if spans[s][0] <= key[2] <= spans[s][1])
        if key in held[decider]:
            standing[key] = held[decider][key]
    return standing


def _resolved(key: Key, rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    """A release's resolved row, each column from its sources in order of precedence."""
    by_source: dict[str, Mapping[str, Any]] = {}
    for row in sorted(rows, key=lambda r: r["first_observed_at"]):  # the latest observed wins
        by_source[row["source"]] = row
    return {
        "program": key[0],
        "series": key[1],
        "release_date": key[2],
        "ref_date": _first(by_source, _REF_DATE, "ref_date"),
        "scheduled_at": _first(by_source, _SCHEDULED_AT, "scheduled_at"),
        "full_data_available_date": _first(by_source, _FULL_DATA, "full_data_available_date"),
        "sources": [source for source in SOURCES if source in by_source],
    }


def _first(by_source: Mapping[str, Mapping[str, Any]], order: Sequence[str], column: str) -> Any:
    for source in order:
        row = by_source.get(source)
        if row is not None and row[column] is not None:
            return row[column]
    return None


def _key(row: Mapping[str, Any]) -> Key:
    return row["program"], row["series"], row["release_date"]


def _sorted(frame: pl.DataFrame) -> pl.DataFrame:
    return frame.sort(frame.columns, nulls_last=True)


def _text(value: Any) -> str:
    return "-" if value is None else str(value)
