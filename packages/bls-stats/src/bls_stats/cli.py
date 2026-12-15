"""typer CLI (ARCH §8). Thin adapters over capture, native, findings, releases and doctor.

Commands parse options, call into `bls_stats.capture`, `bls_stats.native`,
`bls_stats.findings`, `bls_stats.releases` or `bls_stats.storage.doctor`, and translate the
result into stdout/stderr text and a process exit code. `gaps` and the `store` commands keep
their few lines of reading and compaction here (merge stage S2.2b C11, C12).
"""

from __future__ import annotations

import logging
import sys
from collections.abc import Callable, Mapping
from datetime import date, datetime
from typing import TYPE_CHECKING

import typer
from dotenv import load_dotenv

from bls_stats.core.config import Settings, base_dir, load_settings
from bls_stats.registry import REGISTRY

if TYPE_CHECKING:
    import polars as pl

    from bls_stats.capture.ingest import ReleaseStatus
    from bls_stats.native.events import ReleaseEvent

app = typer.Typer(help="Vintage-aware BLS data downloads and ingest.")
calendar_app = typer.Typer(help="Release-date calendar.")
store_app = typer.Typer(help="Inspect and maintain the vintage store.")
findings_app = typer.Typer(help="Warn and block findings (BLS Req 15).")
app.add_typer(calendar_app, name="calendar")
app.add_typer(store_app, name="store")
app.add_typer(findings_app, name="findings")


@app.callback()
def main() -> None:
    """Load the repository-root `.env` once, before any command reads settings (P10)."""
    load_dotenv(base_dir() / ".env")


PROGRAMS = list(REGISTRY)


def _require_program(program: str) -> None:
    if program not in REGISTRY:
        typer.echo(f"unknown program {program!r} — choose from {PROGRAMS}", err=True)
        raise typer.Exit(2)


def _parse_date(value: str, label: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError:
        typer.echo(f"{label}: invalid date {value!r} (expected YYYY-MM-DD)", err=True)
        raise typer.Exit(2) from None


def _capture_root(settings: Settings, command: str) -> None:
    """Exit 2 unless the root is a capture root whose ledger reads (merge stage S2.2b C5, C6)."""
    from bls_stats.capture.check import open_ledger
    from bls_stats.capture.layout import is_capture_root

    if not is_capture_root(settings.store_uri):
        typer.echo(f"{command}: {settings.store_uri} is not a capture root", err=True)
        raise typer.Exit(2)
    if open_ledger(settings.store_uri, command, logging.getLogger(__name__)) is None:
        raise typer.Exit(2)


def _setup() -> Settings:
    settings = load_settings()
    level = logging.getLevelNamesMapping().get(settings.log_level.upper())
    if level is None:
        typer.echo(f"unknown BLS_LOG_LEVEL {settings.log_level!r} — using INFO", err=True)
        level = logging.INFO
    logging.basicConfig(
        stream=sys.stderr,
        level=level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    return settings


@app.command()
def sweep() -> None:
    """The daily sweep (BLS Req 9; merge stage S1.3): HEAD, GET and archive every artifact.

    Takes no options, `--dry-run` included. A thin adapter over
    `bls_stats.capture.sweep.run_sweep`: it checks Req 8's artifacts, archives new content
    under `raw/blob/` and appends `ledger/file_vintage` and `ledger/fetch_log`, then parses
    each seeded program's `pending` vintages (merge stage S2.2b C7). Exit code: the higher of
    the capture's and the parse's. The capture's is `0` when no artifact's check ends in
    `error` (`absent` is not an error), `1` when some do, and `2` when all do or the run
    cannot start; the parse's is `1` when a vintage is `failed`, `held` or `halted`, or a
    program's parse could not run.
    """
    from bls_stats.capture.sweep import run_sweep

    settings = _setup()
    raise typer.Exit(run_sweep(settings))


@app.command()
def ingest(
    program: str | None = typer.Option(None, help="One program; default: all four."),
) -> None:
    """The release trigger (BLS Req 9; merge stage S1.3b): capture each due release's files.

    A thin adapter over `bls_stats.capture.ingest.run_ingest`: it polls the release feeds,
    gates each new release on the calendar's time, and captures its files through the
    archive, then parses the `pending` vintages of each seeded program it polled (merge stage
    S2.2b C7). It takes no `--dry-run`. Exit code: the higher of the capture's and the
    parse's. The capture's is `0` when no release failed, deferrals and a run with nothing new
    included; `1` when some did; `2` when every release it tried to capture failed. The
    parse's is `1` when a vintage is `failed`, `held` or `halted`, or a program's parse could
    not run. A run whose every feed failed, or that cannot start, exits `2` before the parse.
    """
    from bls_stats.capture.ingest import run_ingest

    settings = _setup()
    if program is not None:
        _require_program(program)
    raise typer.Exit(run_ingest(settings, [program] if program else None))


@app.command()
def backfill(
    program: str | None = typer.Option(None, help="One program; default: all four."),
) -> None:
    """The seed commit (BLS Req 14, Req 26; merge stage S2.2b C5): each program's first capture.

    A thin adapter over `bls_stats.native.driver.seed`, for each named program in registry
    order: it puts the program's `seed` event and parses the vintages of its first capture run
    under it, finishing one an earlier run left mid-way (C5). A program whose `seed` event
    exists with every seed vintage `parsed` or `skipped` prints `already seeded` and is left
    alone. A `failed` seed vintage is not retried: it is reported, with a `reparse --failed`
    hint, whether or not this run also finishes a `pending` member an interrupted earlier run
    left behind. It writes the store: stage S2.2c ran it against the real root, through
    the runner promotion script. Exit code: `0` when every named program is seeded; `1` when a
    seed vintage failed or a program is halted; `2` when it cannot start: not a capture root, a
    ledger table that does not read, or a named program with no capture.
    """
    from bls_stats.native.bind import BindError, seed_of
    from bls_stats.native.driver import failed_seed_vintages, seed, seeded

    settings = _setup()
    if program is not None:
        _require_program(program)
    _capture_root(settings, "backfill")
    programs = [program] if program else PROGRAMS
    missing = [name for name in programs if seed_of(settings.store_uri, name) is None]
    if missing:
        typer.echo(f"backfill: no capture of {', '.join(missing)}, so no seed", err=True)
        raise typer.Exit(2)
    code = 0
    for name in programs:
        if seeded(settings.store_uri, name):
            typer.echo(f"{name}: already seeded")
            continue
        try:
            run = seed(settings.store_uri, name)
        except BindError as exc:
            typer.echo(f"backfill: {exc}", err=True)
            raise typer.Exit(2) from None
        if run.outcomes:
            for line in run.lines():
                typer.echo(line)
        reported = {o.file_vintage_id for o in run.outcomes}
        stale = [
            v
            for v in failed_seed_vintages(settings.store_uri, name)
            if v["file_vintage_id"] not in reported
        ]
        for v in stale:
            typer.echo(f"  failed {v['artifact_key']} {v['file_vintage_id']}: {v['parse_error']}")
        if stale:
            typer.echo(f"{name}: seed failed; run reparse --program {name} --failed")
        code = max(code, 1 if (run.failing or stale) else 0)
    raise typer.Exit(code)


@app.command()
def reparse(
    file_vintage: str | None = typer.Option(None, "--file-vintage", help="One vintage's id."),
    program: str | None = typer.Option(None, help="With --pending or --failed."),
    pending: bool = typer.Option(False, "--pending", help="The program's pending vintages."),
    failed: bool = typer.Option(False, "--failed", help="The program's failed vintages."),
) -> None:
    """Parse selected vintages again (BLS Req 26; merge stage S2.2b C6).

    A thin adapter over `bls_stats.native.driver.parse`, over exactly one selection:
    `--file-vintage ID`, `--program P --pending` or `--program P --failed`. A `parsed` vintage
    is left as it is; a vintage held behind an earlier vintage of its artifact stays `pending`.
    An id that names no vintage, a `_calendar` vintage (`calendar build|refresh` parse those) or
    a `seed_input` vintage exits 2 before any write. It writes the store: against the real root
    it runs with the agent paused, through the runner promotion script's `run` in a stage's live
    steps, otherwise from the runner's own `bls-stats`. Exit code: `0` when every selected vintage
    ends `parsed` or `skipped`, or none is selected; `1` when some fail or are held or halted;
    `2` when all fail, the program is halted or has no `seed` event, or it cannot start.
    """
    from bls_stats.native.bind import BindError
    from bls_stats.native.driver import parse

    settings = _setup()
    by_state = [name for name, flag in (("pending", pending), ("failed", failed)) if flag]
    one_vintage = file_vintage is not None and program is None and not by_state
    one_state = file_vintage is None and program is not None and len(by_state) == 1
    if not (one_vintage or one_state):
        typer.echo(
            "reparse: give --file-vintage ID, or --program P with --pending or --failed", err=True
        )
        raise typer.Exit(2)
    _capture_root(settings, "reparse")
    if file_vintage is not None:
        program = _vintage_program(settings.store_uri, file_vintage)
    else:
        _require_program(program)
    try:
        run = parse(settings.store_uri, program, file_vintage or by_state[0])
    except BindError as exc:
        typer.echo(f"reparse: {exc}", err=True)
        raise typer.Exit(2) from None
    for line in run.lines():
        typer.echo(line)
    raise typer.Exit(run.exit_code)


def _vintage_program(root: str, file_vintage_id: str) -> str:
    """The program of the `observed` registry vintage `reparse` names, or exit 2 (C6)."""
    import polars as pl

    from bls_stats.capture.layout import FILE_VINTAGE, location
    from bls_stats.capture.ledger import read_table

    vintages = read_table(location(root, FILE_VINTAGE))
    rows = vintages.filter(pl.col("file_vintage_id") == file_vintage_id).to_dicts()
    if not rows:
        typer.echo(f"reparse: no vintage {file_vintage_id}", err=True)
        raise typer.Exit(2)
    (row,) = rows
    if row["program"] not in REGISTRY:
        typer.echo(
            f"reparse: {file_vintage_id} is a {row['program']} vintage: "
            "calendar build|refresh parse those",
            err=True,
        )
        raise typer.Exit(2)
    if row["artifact_class"] != "observed":
        typer.echo(
            f"reparse: {file_vintage_id} is {row['artifact_class']}: bls-stats seed commits it",
            err=True,
        )
        raise typer.Exit(2)
    return row["program"]


@calendar_app.command("build")
def calendar_build() -> None:
    """Capture the calendar's pages and rebuild `ledger/release_calendar` (merge stage S1.3b).

    A thin adapter over `bls_stats.capture.calendar.run_calendar` in mode `build`: it GETs each
    program's schedule and archive pages and the QCEW full-data page into the archive, then
    rebuilds the table from every archived calendar vintage. Exit code: `0` when every source
    was captured and the latest vintage of each parsed, `1` when a check failed or a source's
    latest vintage did not parse, and `2` when every check failed or the run cannot start.
    """
    from bls_stats.capture.calendar import run_calendar

    settings = _setup()
    raise typer.Exit(run_calendar(settings, "build"))


@calendar_app.command("refresh")
def calendar_refresh() -> None:
    """Capture `bls.ics` and the schedule pages, and rebuild the calendar (merge stage S1.3b).

    A thin adapter over `bls_stats.capture.calendar.run_calendar` in mode `refresh`: it GETs
    `bls.ics`, the schedule pages and the QCEW full-data page into the archive, then rebuilds
    `ledger/release_calendar` from every archived calendar vintage. The daily cycle's first
    command. Exit codes as `calendar build`'s.
    """
    from bls_stats.capture.calendar import run_calendar

    settings = _setup()
    raise typer.Exit(run_calendar(settings, "refresh"))


@calendar_app.command("show")
def calendar_show(program: str = typer.Option(...)) -> None:
    """Print one program's resolved release calendar (BLS Req 10; merge stage S1.3b C5, C12).

    Reads `ledger/release_calendar` through `bls_stats.capture.calendar.resolved_calendar`
    and prints the program's releases in `release_date` order, `scheduled_at` in US Eastern
    time, each with the sources that hold it. Exits `1` when the table does not exist (run
    `calendar build` first); `0` otherwise, even if `program` has no release.
    """
    from bls_stats.capture.calendar import resolved_calendar, show_lines

    settings = _setup()
    _require_program(program)
    resolved = resolved_calendar(settings.store_uri)
    if resolved is None:
        typer.echo("no calendar — run `bls-stats calendar build`", err=True)
        raise typer.Exit(1)
    for line in show_lines(resolved, program):
        typer.echo(line)


GAPS_SERIES = {
    "ces": ("empsit", "prebmk"),
    "jolts": ("jolts",),
    "bed": ("cewbd",),
    "qcew": ("cewqtr",),
}
"""The series `gaps` expects releases of, per program (merge stage S2.2b C11): not `jltst`, which
may publish no file, nor `cewqtr_full`."""


@app.command()
def gaps(
    program: str | None = typer.Option(None),
    strict: bool = typer.Option(False, "--strict", help="any uncovered release exits 1"),
    as_of_date: str | None = typer.Option(
        None, "--as-of-date", help="audit the releases due by the end of this YYYY-MM-DD (ET)"
    ),
) -> None:
    """Audit the calendar's releases against `ledger/release_event` (BLS Req 26; S2.2b C11).

    A resolved calendar row of a program's series in `GAPS_SERIES` is *expected* when its
    `scheduled_at` (for a row with none, the end of its `release_date` in US Eastern time) is
    after the program's `T₀` and at or before the audit instant: now, or the end of
    `--as-of-date` in US Eastern time. It is *covered* by the program's `routine` event, or
    `announcement` event for `prebmk`, with its `scheduled_at`; a release bound late counts, and
    a row with no `scheduled_at` is never covered. Per program it prints the counts, then each
    uncovered release with the ingest ledger's status. A program with no `seed` event prints
    `not seeded` and expects nothing. It only reads. Exits `1` on an uncovered release whose
    status is `captured` or none, on any under `--strict`, or with no calendar; `2` when it
    cannot start (not a capture root, or a table that does not read); `0` otherwise.
    """
    from datetime import UTC

    from bls_stats.capture.calendar import resolved_calendar
    from bls_stats.capture.ingest import read_ingest_ledger, release_statuses
    from bls_stats.native.bind import stored_events

    settings = _setup()
    if program:
        _require_program(program)
    audit = (
        _end_of_day(_parse_date(as_of_date, "--as-of-date")) if as_of_date else datetime.now(UTC)
    )
    _capture_root(settings, "gaps")
    programs = [program] if program else PROGRAMS
    root = settings.store_uri
    try:
        calendar = resolved_calendar(root)
        statuses = release_statuses(read_ingest_ledger(root))
        events = {name: stored_events(root, name) for name in programs}
    except Exception as exc:  # a table that does not read: it cannot start
        typer.echo(f"gaps: a ledger table under {root} does not read: {exc}", err=True)
        raise typer.Exit(2) from None
    if calendar is None:
        typer.echo("no calendar — run `bls-stats calendar build`", err=True)
        raise typer.Exit(1)
    code = 0
    for name in programs:
        lines, failing = _gaps_lines(name, calendar, events[name], statuses, audit, strict)
        for line in lines:
            typer.echo(line)
        code = max(code, int(failing))
    raise typer.Exit(code)


def _gaps_lines(
    program: str,
    calendar: pl.DataFrame,
    events: Mapping[str, ReleaseEvent],
    statuses: Mapping[tuple[str, date], ReleaseStatus],
    audit: datetime,
    strict: bool,
) -> tuple[list[str], bool]:
    """One program's `gaps` lines, and whether it exits 1 (merge stage S2.2b C11)."""
    import polars as pl

    from bls_stats.releases.calendar import EASTERN

    seeds = [event for event in events.values() if event.release_kind == "seed"]
    if not seeds:
        return [f"{program}: not seeded"], False
    t0 = seeds[0].knowledge_time
    covered = {
        (event.release_kind, event.scheduled_at)
        for event in events.values()
        if event.release_kind in ("routine", "announcement")
    }
    rows = calendar.filter(
        (pl.col("program") == program) & pl.col("series").is_in(GAPS_SERIES[program])
    ).sort("release_date", "series")
    expected, uncovered = 0, []
    for row in rows.iter_rows(named=True):
        at = row["scheduled_at"] or _end_of_day(row["release_date"])
        if not t0 < at <= audit:
            continue
        expected += 1
        kind = "announcement" if row["series"] == "prebmk" else "routine"
        if row["scheduled_at"] is not None and (kind, row["scheduled_at"]) in covered:
            continue
        status = statuses.get((program, row["release_date"]))
        uncovered.append((row, status.status if status else None))
    lines = [f"{program}: expected {expected}, covered {expected - len(uncovered)}"]
    for row, status in uncovered:
        at = row["scheduled_at"]
        shown = at.astimezone(EASTERN).strftime("%Y-%m-%d %H:%M %Z") if at else "no time"
        lines.append(
            f"  uncovered {row['series']} {row['release_date']} ({shown}): {status or 'none'}"
        )
    failing = any(strict or status in (None, "captured") for _, status in uncovered)
    return lines, failing


def _end_of_day(day: date) -> datetime:
    """The end of `day` in US Eastern time: the next day's midnight there, in UTC."""
    from datetime import UTC, time, timedelta

    from bls_stats.releases.calendar import EASTERN

    return datetime.combine(day + timedelta(days=1), time(), tzinfo=EASTERN).astimezone(UTC)


@store_app.command("info")
def store_info(program: str | None = typer.Option(None)) -> None:
    """Summarize the native store per program (BLS Req 26; merge stage S2.2b C12).

    Prints, per program: the rows of `store/observation` and the live keys of
    `store/current_state`; the events per `release_kind`, with the first and last
    `knowledge_time` in US Eastern time; and the vintages per `parse_state`. A program with
    none of these prints `(empty)`. It only reads, and exits `0`.
    """
    settings = _setup()
    if program:
        _require_program(program)
    for name in [program] if program else PROGRAMS:
        for line in _info_lines(settings.store_uri, name):
            typer.echo(line)


def _info_lines(root: str, program: str) -> list[str]:
    """`store info`'s lines for one program (merge stage S2.2b C12)."""
    import polars as pl

    from bls_stats.capture.layout import FILE_VINTAGE, location
    from bls_stats.capture.ledger import read_table
    from bls_stats.native.commit import PARSE_STATES
    from bls_stats.native.events import RELEASE_KINDS, release_events
    from bls_stats.native.tables import scan_log, scan_state
    from bls_stats.releases.calendar import EASTERN

    mine = pl.col("program") == program
    rows = scan_log(root).filter(mine).select(pl.len()).collect().item()
    live = mine & (pl.col("change_kind") != "deleted")
    keys = scan_state(root).filter(live).select(pl.len()).collect().item()
    events = release_events(root, program)
    ledger = read_table(location(root, FILE_VINTAGE))
    vintages = ledger.filter(mine) if ledger is not None else pl.DataFrame()
    if not (rows or keys or events.height or vintages.height):
        return [f"{program}: (empty)"]
    lines = [f"{program}: {rows} observation rows, {keys} live keys"]
    for kind in RELEASE_KINDS:
        times = events.filter(pl.col("release_kind") == kind)["knowledge_time"]
        if times.len():
            first, last = (
                t.astimezone(EASTERN).strftime("%Y-%m-%d %H:%M %Z")
                for t in (times.min(), times.max())
            )
            lines.append(f"  {kind} events {times.len()}: {first} to {last}")
    if vintages.height:
        counts = dict(vintages.group_by("parse_state").len().iter_rows())
        states = ", ".join(f"{state} {counts[state]}" for state in PARSE_STATES if state in counts)
        lines.append(f"  vintages: {states}")
    return lines


@store_app.command("maintain")
def store_maintain() -> None:
    """Compact every table of the store layout, vacuuming none (BLS Req 23; S2.2b C12).

    Runs `optimize.compact()` on each Delta table of `capture.layout.TABLES` that exists, in
    that order, and prints a line per table. It vacuums none, so every file a compaction
    replaces stays on disk. delta-rs's log cleanup stays on for `store/` and `ledger/`, which
    read only current versions; Req 23's reachable prior build is stage S4's `ces/` tables,
    created with the cleanup off. It writes the store: against the real root only the runner
    runs it, on Sundays after the daily cycle's `sweep`. Exits `1` when a table fails, after
    one stderr line naming it and the error; `0` otherwise.
    """
    from deltalake import DeltaTable

    from bls_stats.capture.layout import TABLES, location

    settings = _setup()
    code = 0
    for key in TABLES:
        uri = location(settings.store_uri, key)
        try:
            if not DeltaTable.is_deltatable(uri):
                continue
            DeltaTable(uri).optimize.compact()
        except Exception as exc:  # one table's failure is reported, and the others go on
            typer.echo(f"{key}: failed: {type(exc).__name__}: {exc}", err=True)
            code = 1
            continue
        typer.echo(f"{key}: compacted")
    raise typer.Exit(code)


@store_app.command("query")
def store_query(
    program: str = typer.Option(...),
    ref_date: str = typer.Option(..., help="YYYY-MM-DD"),
    as_of: str | None = typer.Option(None, help="YYYY-MM-DD: what was known by its end (ET)"),
    all_vintages: bool = typer.Option(False, "--all-vintages"),
) -> None:
    """Read one program's rows of one `ref_date` from the native store (BLS Req 14; S2.2b C12).

    Reads through `bls_stats.native.reads`: `latest` by default; `as_of` with `--as-of D`, D
    read as the end of that day in US Eastern time; `prints` with no counter for
    `--all-vintages`, every row in `knowledge_time` order. Exits `1` when the program has no
    log row; `2` on a bad date or both options; `0` otherwise.
    """
    import polars as pl

    from bls_stats.native.reads import as_of as as_of_read
    from bls_stats.native.reads import latest, prints
    from bls_stats.native.tables import scan_log

    _require_program(program)
    day = _parse_date(ref_date, "--ref-date")
    when = _parse_date(as_of, "--as-of") if as_of else None
    if when is not None and all_vintages:
        typer.echo("store query: --as-of and --all-vintages exclude each other", err=True)
        raise typer.Exit(2)
    settings = _setup()
    root = settings.store_uri
    held = scan_log(root).filter(pl.col("program") == program).select(pl.len()).collect()
    if not held.item():
        typer.echo(f"{program}: (empty)", err=True)
        raise typer.Exit(1)
    if all_vintages:
        rows = prints(root, program).sort("knowledge_time")
    elif when is not None:
        rows = as_of_read(root, when, program)
    else:
        rows = latest(root, program)
    typer.echo(str(rows.filter(pl.col("ref_date") == day).collect()))


@findings_app.command("list")
def findings_list(
    program: str | None = typer.Option(None, help="A registry program, or _global."),
    state: str | None = typer.Option(None, help="open, acknowledged, resolved or expected."),
) -> None:
    """List findings (BLS Req 15, Req 26; merge stage S2.1).

    Reads `ledger/finding` and prints a header, then one tab-separated line per finding, oldest
    first: its id, state, severity, rule, program, the US Eastern date it was observed, subject
    and detail. With no finding it prints `no findings`. It only reads, and creates no table.
    Exits `0`; `2` on an unknown program or state.
    """
    from bls_stats.findings.ledger import PROGRAMS as FINDING_PROGRAMS
    from bls_stats.findings.ledger import STATES, list_lines, read_findings

    settings = _setup()
    options = (("program", program, FINDING_PROGRAMS), ("state", state, STATES))
    for label, value, allowed in options:
        if value is not None and value not in allowed:
            typer.echo(f"unknown {label} {value!r} — choose from {list(allowed)}", err=True)
            raise typer.Exit(2)
    findings = read_findings(settings.store_uri, program, state)
    if findings.is_empty():
        typer.echo("no findings")
        return
    for line in list_lines(findings):
        typer.echo(line)


@findings_app.command("ack")
def findings_ack(
    finding_id: str = typer.Argument(..., help="The 64-digit id `findings list` prints."),
    reason: str = typer.Option(..., help="Why the finding is acknowledged."),
) -> None:
    """Acknowledge a finding (BLS Req 15, Req 26; merge stages S2.1, S2.2b C10).

    Moves the finding from `open` to `acknowledged`, with the reason and the time; an
    `acknowledged` `n6_prev_value_chain` finding still halts its program. It writes
    `ledger/finding`, so it is a store writer: against the real root it runs with the agent
    paused, through the runner promotion script's `run` in a stage's live steps, otherwise from
    the runner's own `bls-stats` (Req 7a's single writer). Exits `0` when
    acknowledged; `1` when the root holds no such finding or its state is not `open`; `2` when
    the id is not 64 lowercase hex digits or the reason is empty. It writes nothing unless it
    exits `0`.
    """
    from bls_stats.findings.ledger import acknowledge

    _change_finding("findings ack", acknowledge, finding_id, reason, "acknowledged")


@findings_app.command("resolve")
def findings_resolve(
    finding_id: str = typer.Argument(..., help="The 64-digit id `findings list` prints."),
    reason: str = typer.Option(..., help="Why the finding is resolved."),
) -> None:
    """Resolve a finding (BLS Req 15, Req 26; merge stage S2.2b C10).

    Moves the finding from `open` or `acknowledged` to `resolved`, with the reason and the time.
    `resolved` is final. A resolved `n6_prev_value_chain` finding no longer halts its program,
    and `reparse --file-vintage` then marks the vintage that broke the chain `parsed`. It writes
    `ledger/finding`: against the real root it runs with the agent paused, through the runner
    promotion script's `run` in a stage's live steps, otherwise from the runner's own `bls-stats`.
    Exits `0` when resolved; `1` when the root holds no such finding, its state is `resolved` or
    `expected`, or another writer changed it first; `2` when the id is not 64 lowercase hex digits
    or the reason is empty. It writes nothing unless it exits `0`.
    """
    from bls_stats.findings.ledger import resolve

    _change_finding("findings resolve", resolve, finding_id, reason, "resolved")


def _change_finding(
    command: str, change: Callable[[str, str, str], None], finding_id: str, reason: str, done: str
) -> None:
    """Run one findings transition with its exit codes (merge stage S2.2b C10)."""
    from bls_stats.findings.ledger import FindingError, is_finding_id

    settings = _setup()
    if not is_finding_id(finding_id) or not reason.strip():
        typer.echo(f"{command}: the id must be 64 lowercase hex digits, with a reason", err=True)
        raise typer.Exit(2)
    try:
        change(settings.store_uri, finding_id, reason)
    except FindingError as exc:
        typer.echo(f"{command}: {exc}", err=True)
        raise typer.Exit(1) from None
    typer.echo(f"{done} {finding_id}")


@app.command()
def doctor() -> None:
    """Pre-flight probes (BLS Req 7b, as amended by merge stage S1.3): a checklist.

    Runs `storage.doctor.run_all` — the environment, delta-rs, the store root (never created),
    the conditional-put, versioning and Object Lock checks (skipped on the interim local
    store), and BLS reachability — and prints one line per check: `✗` for a failed check,
    whatever its warning flag, `!` for a warning, `✓` otherwise. Exits `1` if any check
    fails, `0` if every check passes.
    """
    from bls_stats.storage.doctor import run_all

    settings = _setup()
    results = run_all(settings)
    for r in results:
        mark = "✗" if not r.ok else ("!" if r.warn else "✓")
        typer.echo(f"{mark} {r.name}: {r.detail}")
    raise typer.Exit(0 if all(r.ok for r in results) else 1)
