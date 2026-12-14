"""The native commits, N6 and the halt (BLS Reqs 8, 11, 15; merge stage S2.2 C8–C10).

**`commit`** writes one data vintage's `VintageDiff` in Req 11's order:
0. It refuses, before any write, a halted program (`ProgramHalted`), an `event` that is not the
   diff's, and a diff whose `store/observation` version the log has moved past (`StaleDiff`).
1. It upserts the event (`put_event`). An `event` argument replaces the diff's: this is how
   `native.classify` passes the event it declares (merge stage S2.3 C4).
2. If a finding blocks, it records the findings and marks the vintage `failed`, with the event's
   id and the blocking rule ids, and writes nothing to `store/`. A `benchmark_reference_period`
   or `qcew_final_label` finding the ledger holds `resolved` no longer blocks, so the vintage
   commits as classified (`findings.rules.RELEASED_BY_RESOLVE`; merge stage S2.3 C8).
3. It appends the changed rows, with the counters applied (`native.counters`, merge stage S2.3
   C5), under the Delta transaction `app_id = file_vintage_id`. A recorded transaction skips the
   append, and an empty diff appends nothing, so records no transaction.
4. It rolls `current_state` forward over the appended rows, merging the rows it holds rather
   than reading them back (merge stage S2.2b C13).
5. For a `routine` event `classify` declared, it runs `mass_change_breaker` (N5; merge stage S2.3
   C7): per family, the vintage's revisions outside the event's footprint and JOLTS's SA
   tolerance, over the live cells in scope outside them. Above the program's `mass_change` share
   it warns. QCEW is never evaluated, nor a family with no such live cell, nor an event committed
   without `classify`, which carries no footprint.
6. It runs N6's window check over the rows the vintage wrote (`prev_value_breaks`).
7. It records the findings.
8. It marks the vintage `parsed` with the event's id, or `failed` when N6 found a break.

A run that dies after step 3 leaves the vintage `pending` with its transaction recorded. The
next run's `diff_vintage` finds it a replay (C7), and `commit` appends nothing and finishes.

**`commit_archive`** (C10) is P1's and P2's writer, for S3's `bls-stats seed`. It commits one
`seed_input` source's typed rows under an `archive` event, as `reconstructed` rows of the
`exact` or the `retrospective` chain:
- its checks are C6's key half and S2.1's tag half of `closed_vocabulary`, `key_uniqueness`
  within the rows, `temporal_order`, N1 and the null rate;
- first written wins (P1): a row whose key the log holds at the event's instant is dropped;
- each remaining row is diffed with `assign_changes` against its key's latest earlier row in its
  chain, and a key's first `retrospective` row against the key's latest earlier row. An
  unchanged row writes nothing, and no row is `deleted`;
- a chain that holds a later row of one of the keys raises `ChainOrderError` before any write;
- the rows go in under the Delta transaction `app_id = file_vintage_id|release_event_id`.

It leaves `current_state` and the vintage's `release_event_id` alone. A block marks the vintage
`failed`; any other `parse_state` change is S3's.

**N6 and the halt** (C9). Every `revised` row a commit wrote must carry the value of its key's
preceding row in its chain. P2's three chains are `observed` with `seed` rows, `exact`
reconstructed rows, and `retrospective` reconstructed rows; a key's first `retrospective` row
takes the latest earlier row of the key. A break is an `n6_prev_value_chain` block, raised after
the append: the rows stay in the log, the vintage is marked `failed`, and the program is halted.
While the program has such a finding in any state but `resolved`, `check_halt` raises
`ProgramHalted`, so every commit for it is refused. An `acknowledged` finding still halts.
`commit` marks its vintage `failed` for a break only while the break's finding is not
`resolved`: after `findings resolve`, a replay finds the same break under the same id, and
marks the vintage `parsed` (merge stage S2.2b C10). `commit_archive` is unchanged.

**`mark_vintage`** sets one `file_vintage` row's `parse_state`, `parse_error` and
`release_event_id` with `DeltaTable.update`. It refuses an id that names no row. Every value it
writes is a SQL literal with its quotes escaped, and an id must be a sha256 before it enters a
predicate.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC
from typing import Any

import polars as pl
from deltalake import DeltaTable

from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import read_table
from bls_stats.findings.ledger import Finding, read_findings, record
from bls_stats.findings.rules import RELEASED_BY_RESOLVE, rule
from bls_stats.native.counters import Counters
from bls_stats.native.diff import COMPARED, ChainOrderError, VintageDiff, assign_changes
from bls_stats.native.events import EventError, ReleaseEvent, check_event, put_event
from bls_stats.native.footprint import FAMILIES, native_period, tolerated
from bls_stats.native.parse import closed_vocabulary
from bls_stats.native.rows import (
    PROVENANCE_BY_KIND,
    closed_vocabulary_keys,
    key_uniqueness,
    make_finding,
    n1_knowledge_time_source,
    null_rate,
    restamp,
    shown_keys,
    stamp,
    temporal_order,
)
from bls_stats.native.tables import (
    STATE_KEY,
    TYPED_COLUMNS,
    VINTAGE_QUALITIES,
    append_log,
    held_keys,
    log_version,
    recorded,
    roll_forward,
    scan_log,
)
from bls_stats.registry import REGISTRY

PARSE_STATES: tuple[str, ...] = ("pending", "parsed", "failed", "skipped")
"""A `file_vintage` row's parse states (Req 8)."""

COUNTERS: tuple[str, ...] = ("revision", "benchmark")
"""The counter columns: `commit` sets them from `native.counters` (merge stage S2.3 C5), and
`commit_archive` takes those its source gives."""

_SHA256 = re.compile(r"[0-9a-f]{64}")
_N6 = "n6_prev_value_chain"
# The typed columns declared non-null that no rule checks: `closed_vocabulary` blocks a null
# key column or tag.
_NOT_NULL = ("seasonality", "suppressed", "ref_year")
# A row's chain (P2): `observed` for observed and seed rows, else its `vintage_quality`.
_CHAIN = (
    pl.when(pl.col("provenance") == "reconstructed")
    .then(pl.col("vintage_quality"))
    .otherwise(pl.lit("observed"))
)


class ArchiveInputError(ValueError):
    """An input `commit_archive` refuses (C10).

    The vintage is not `seed_input`, the quality is not a `vintage_quality`, or the rows lack a
    typed column, hold another program's rows, or hold a null in a non-null column no rule
    checks.
    """


class ProgramHalted(RuntimeError):
    """A program with an `n6_prev_value_chain` finding that is not `resolved` (C9)."""


class StaleDiff(RuntimeError):
    """A diff read a `store/observation` version the log has since moved past (C8)."""


class VintageStateError(ValueError):
    """A `file_vintage` id or `parse_state` that `mark_vintage` refuses."""


@dataclass(frozen=True)
class CommitOutcome:
    """What one commit did (C8).

    Attributes:
        file_vintage_id: The vintage committed.
        release_event_id: The event it was committed under.
        parse_state: The vintage's resulting `parse_state`: `parsed`, or `failed` on a block.
            `commit_archive` leaves it as it was, but for a block.
        replayed: Whether an earlier run had appended the rows, so this one appended none.
        written: The rows this commit appended: per `change_kind` in the log, or under
            `series_catalog_vintage` for `commit_catalog`.
        findings: The findings recorded, under the event.
    """

    file_vintage_id: str
    release_event_id: str
    parse_state: str
    replayed: bool
    written: Mapping[str, int]
    findings: tuple[Finding, ...]


def commit(
    root: str,
    diff: VintageDiff,
    event: ReleaseEvent | None = None,
    counters: Counters | None = None,
) -> CommitOutcome:
    """Commit one data vintage's diff (C8).

    Args:
        root: The store root.
        diff: `diff_vintage`'s result.
        event: The event to commit under, as `classify` declares it (merge stage S2.3 C4);
            `None` for the diff's. Its id and its `knowledge_time_source` must be the diff's.
        counters: The counter expressions (merge stage S2.3 C5), applied after the blocks to
            the rows appended; `None` leaves the rows' counters null.

    Returns:
        What the commit did.

    Raises:
        ProgramHalted: The vintage's program is halted (C9).
        EventError: `event` is not the diff's event (its id or its `knowledge_time_source`
            differs), or `ledger/release_event` refuses it.
        StaleDiff: `store/observation` is not at the version the diff read.
    """
    vintage, event = diff.vintage, event or diff.event
    check_halt(root, vintage["program"])
    if event.release_event_id != diff.event.release_event_id:
        raise EventError(
            f"the event {event.release_event_id} is not the diff's {diff.event.release_event_id}"
        )
    if event.knowledge_time_source != diff.event.knowledge_time_source:  # N1 checked the diff's
        raise EventError(
            f"the event's knowledge_time_source {event.knowledge_time_source!r} is not the "
            f"diff's {diff.event.knowledge_time_source!r}"
        )
    version = log_version(root)
    if version != diff.observation_version:
        raise StaleDiff(
            f"{vintage['artifact_key']}: the diff read store/observation version "
            f"{diff.observation_version}, and the log is at {version}"
        )
    put_event(root, event)
    fvid, event_id = vintage["file_vintage_id"], event.release_event_id
    released = _released(root, vintage["program"], diff.findings)
    blocks = sorted(
        {
            f.rule_id
            for f in diff.findings
            if rule(f.rule_id).severity == "block" and f.finding_id not in released
        }
    )
    if blocks:
        record(root, diff.findings)
        mark_vintage(root, fvid, state="failed", error=", ".join(blocks), release_event_id=event_id)
        return CommitOutcome(fvid, event_id, "failed", False, {}, diff.findings)
    rows = diff.rows if counters is None else counters.apply(diff.rows)
    appended = bool(rows.height) and append_log(
        root, rows, app_id=fvid, metadata=_metadata(vintage, event)
    )
    roll_forward(root, written=(fvid, rows) if appended else None)
    broken = _n6(root, vintage, event)
    findings = (*diff.findings, *_breaker(diff, event), *broken)
    record(root, findings)
    holding = _unresolved(root, vintage["program"], broken)
    state = "failed" if holding else "parsed"
    mark_vintage(root, fvid, state=state, error=_N6 if holding else None, release_event_id=event_id)
    written = (
        dict(rows.group_by("change_kind").len().sort("change_kind").rows()) if appended else {}
    )
    replayed = diff.replay or (rows.height > 0 and not appended)
    return CommitOutcome(fvid, event_id, state, replayed, written, findings)


def commit_archive(
    root: str,
    vintage: Mapping[str, Any],
    event: ReleaseEvent,
    rows: pl.DataFrame,
    quality: str,
) -> CommitOutcome:
    """Commit one `seed_input` source's rows under an `archive` event (C10).

    Args:
        root: The store root.
        vintage: The `seed_input` vintage the rows come from.
        event: An `archive` event of the vintage's program.
        rows: Typed rows (`TYPED_COLUMNS`), with `revision` and `benchmark` when the source
            gives them; a counter they lack is null.
        quality: The rows' `vintage_quality`: `exact` or `retrospective`.

    Returns:
        What the commit did.

    Raises:
        ProgramHalted: The vintage's program is halted (C9).
        ArchiveInputError: The vintage is not `seed_input`, the quality is unknown, or the rows
            lack a typed column, hold another program's rows, or hold a null in `seasonality`,
            `suppressed` or `ref_year`. Nothing is written.
        EventError: The event is one `ledger/release_event` refuses, not an `archive` event, or
            of another program.
        ChainOrderError: The rows' chain holds a later row of one of their keys; nothing is
            written.
    """
    program = vintage["program"]
    check_halt(root, program)
    if vintage["artifact_class"] != "seed_input":
        raise ArchiveInputError(
            f"{vintage['artifact_key']} is {vintage['artifact_class']}, not seed_input"
        )
    if quality not in VINTAGE_QUALITIES:
        raise ArchiveInputError(f"vintage_quality {quality!r} is not one of {VINTAGE_QUALITIES}")
    missing = [name for name in TYPED_COLUMNS if name not in rows.columns]
    if missing:
        raise ArchiveInputError(f"the rows lack typed columns: {', '.join(missing)}")
    strays = rows.filter(pl.col("program") != program).height  # a null is closed_vocabulary's
    if strays:
        raise ArchiveInputError(f"{strays} rows are not {program}'s")
    nulls = [name for name in _NOT_NULL if rows[name].null_count()]
    if nulls:
        raise ArchiveInputError(f"the rows hold nulls in non-null columns: {', '.join(nulls)}")
    check_event(event)
    if event.release_kind != "archive" or event.program != program:
        raise EventError(
            f"a {program} source is committed under a {program} archive event, not a "
            f"{event.program} {event.release_kind!r} one"
        )
    fvid, event_id = vintage["file_vintage_id"], event.release_event_id
    app_id = f"{fvid}|{event_id}"
    replay = recorded(root, app_id)
    prior = None if replay else _chain_prior(root, vintage, event, rows, quality)
    put_event(root, event)
    findings = [
        *closed_vocabulary_keys(rows, vintage, event),
        *restamp(closed_vocabulary(rows, vintage), event),
        *key_uniqueness(rows, vintage, event),
        *temporal_order(rows, vintage, event),
        *n1_knowledge_time_source(vintage, event, PROVENANCE_BY_KIND["archive"]),
        *null_rate(rows, vintage, event),
    ]
    blocks = sorted({f.rule_id for f in findings if rule(f.rule_id).severity == "block"})
    if blocks:
        record(root, findings)
        mark_vintage(root, fvid, state="failed", error=", ".join(blocks))
        return CommitOutcome(fvid, event_id, "failed", False, {}, tuple(findings))
    written: dict[str, int] = {}
    if prior is not None:
        held = held_keys(root, program, event.knowledge_time)
        fresh = rows.join(held, on=list(STATE_KEY), how="anti")
        changed = assign_changes(fresh, prior)
        counters = [name for name in COUNTERS if name in rows.columns]
        if counters:
            given = fresh.select(*STATE_KEY, *counters)
            changed = changed.join(given, on=list(STATE_KEY), how="left")
        stamped = stamp(changed, vintage, event, quality=quality)
        metadata = _metadata(vintage, event)
        if stamped.height and append_log(root, stamped, app_id=app_id, metadata=metadata):
            written = dict(stamped.group_by("change_kind").len().sort("change_kind").rows())
    broken = _n6(root, vintage, event)
    findings += broken
    record(root, findings)
    state = vintage["parse_state"]
    if broken:
        state = "failed"
        mark_vintage(root, fvid, state=state, error=_N6)
    return CommitOutcome(fvid, event_id, state, replay, written, tuple(findings))


def check_halt(root: str, program: str) -> None:
    """Refuse to commit for a halted program (C9).

    Args:
        root: The store root.
        program: The program about to commit.

    Raises:
        ProgramHalted: The program has an `n6_prev_value_chain` finding in any state but
            `resolved`; an `acknowledged` one still halts.
    """
    findings = read_findings(root, program)
    holding = findings.filter((pl.col("rule_id") == _N6) & (pl.col("state") != "resolved"))
    if holding.height:
        raise ProgramHalted(
            f"{program} is halted until its n6_prev_value_chain findings are resolved: "
            f"{', '.join(holding['finding_id'])}"
        )


def prev_value_breaks(
    root: str, program: str, file_vintage_id: str, release_event_id: str
) -> pl.DataFrame:
    """N6's window check (C9): the `revised` rows one commit wrote that break their chain.

    A row breaks its chain when its `prev_value` is not the `value` of its key's preceding row
    in its chain, the one with the greatest earlier `knowledge_time`, or when it has none.

    Args:
        root: The store root.
        program: The commit's program.
        file_vintage_id: The vintage the commit wrote.
        release_event_id: The event it wrote under.

    Returns:
        The breaking rows, with `OBSERVATION_COLUMNS`.
    """
    log = scan_log(root).filter(pl.col("program") == program)
    written = log.filter(
        (pl.col("file_vintage_id") == file_vintage_id)
        & (pl.col("release_event_id") == release_event_id)
        & (pl.col("change_kind") == "revised")
    ).collect()
    if not written.height:
        return written
    history = log.join(written.lazy().select(STATE_KEY), on=list(STATE_KEY), how="semi")
    history = history.select(*STATE_KEY, "knowledge_time", "value", chain=_CHAIN).collect()
    rows = written.with_row_index("row").with_columns(chain=_CHAIN)
    pairs = rows.select("row", *STATE_KEY, "knowledge_time", "chain").join(
        history, on=list(STATE_KEY), suffix="_prior"
    )
    pairs = pairs.filter(pl.col("knowledge_time_prior") < pl.col("knowledge_time"))
    retrospective_before = (pl.col("chain_prior") == "retrospective").any().over("row")
    first = (pl.col("chain") == "retrospective") & ~retrospective_before
    prior = pairs.filter((pl.col("chain_prior") == pl.col("chain")) | first)
    prior = prior.group_by("row").agg(
        prior_value=pl.col("value").sort_by("knowledge_time_prior").last()
    )
    checked = rows.join(prior.with_columns(found=pl.lit(True)), on="row", how="left")
    breaks = pl.col("found").is_null() | pl.col("prev_value").ne_missing(pl.col("prior_value"))
    return checked.filter(breaks).select(written.columns)


def mark_vintage(
    root: str,
    file_vintage_id: str,
    *,
    state: str,
    error: str | None = None,
    release_event_id: str | None = None,
) -> None:
    """Set one `file_vintage` row's `parse_state`, `parse_error` and `release_event_id` (C8).

    Args:
        root: The store root.
        file_vintage_id: The row's id.
        state: One of `PARSE_STATES`.
        error: The `parse_error` to write; `None` writes null.
        release_event_id: The event to bind; `None` writes null.

    Raises:
        VintageStateError: An id is not a sha256, the state is unknown, or no row has the id.
            Nothing is written.
    """
    for name, value in (
        ("file_vintage_id", file_vintage_id),
        ("release_event_id", release_event_id),
    ):
        if value is not None and not _SHA256.fullmatch(value):
            raise VintageStateError(f"{name} {value!r} is not a sha256")
    if state not in PARSE_STATES:
        raise VintageStateError(f"parse_state {state!r} is not one of {PARSE_STATES}")
    uri = location(root, FILE_VINTAGE)
    ledger = read_table(uri)
    held = None if ledger is None else ledger.filter(pl.col("file_vintage_id") == file_vintage_id)
    if held is None or not held.height:
        raise VintageStateError(f"no file_vintage {file_vintage_id} under {root}")
    program = _literal(held["program"][0])
    DeltaTable(uri).update(
        updates={
            "parse_state": _literal(state),
            "parse_error": _literal(error),
            "release_event_id": _literal(release_event_id),
        },
        predicate=f"program = {program} AND file_vintage_id = '{file_vintage_id}'",
    )


def _breaker(diff: VintageDiff, event: ReleaseEvent) -> list[Finding]:
    """`mass_change_breaker` (N5) for a `routine` event, per family (merge stage S2.3 C7)."""
    program = event.program
    if event.release_kind != "routine" or program == "qcew" or event.expected_footprint is None:
        return []  # QCEW is never evaluated, and an unclassified commit has no footprint
    fvid, t_max = diff.vintage["file_vintage_id"], native_period(program, event.t_max_ref_date)
    revised = [cell for cell in event.footprint_divergence or () if cell.file_vintage_id == fvid]
    staged = {(c.geography_family, c.seasonality, c.ref_date) for c in event.expected_footprint}
    tripped = []
    for family in FAMILIES[program]:
        live = sum(
            cells
            for (held, seasonality, day), cells in diff.live_cells.items()
            if held == family
            and (held, seasonality, day) not in staged
            and not tolerated(program, held, seasonality, native_period(program, day), t_max)
        )
        if not live:  # a family with no live cell outside the footprint is not evaluated
            continue
        revisions = sum(cell.revisions for cell in revised if cell.geography_family == family)
        if revisions / live > REGISTRY[program].mass_change:
            tripped.append(f"{family or program}: {revisions} revisions over {live} live cells")
    if not tripped:
        return []
    detail = "revisions outside the footprint exceed the mass_change share: " + "; ".join(tripped)
    finding = make_finding(
        "mass_change_breaker",
        diff.vintage,
        event,
        subject="mass change",
        detail=detail,
        stage="native commit",
    )
    return [finding]


def _n6(root: str, vintage: Mapping[str, Any], event: ReleaseEvent) -> list[Finding]:
    """`n6_prev_value_chain`, after the append: one block for the commit's breaks, or none."""
    breaks = prev_value_breaks(
        root, vintage["program"], vintage["file_vintage_id"], event.release_event_id
    )
    if not breaks.height:
        return []
    detail = (
        f"{breaks.height} revised rows carry a prev_value that is not the value of the "
        f"preceding row in their chain: {shown_keys(breaks)}"
    )
    finding = make_finding(
        _N6, vintage, event, subject="prev_value chain", detail=detail, stage="post-commit"
    )
    return [finding]


def _released(root: str, program: str, findings: tuple[Finding, ...]) -> set[str]:
    """The ids of the findings whose `resolved` state releases their block (S2.3 C8)."""
    ids = [f.finding_id for f in findings if f.rule_id in RELEASED_BY_RESOLVE]
    if not ids:
        return set()
    resolved = read_findings(root, program, state="resolved")
    return set(resolved.filter(pl.col("finding_id").is_in(ids))["finding_id"])


def _unresolved(root: str, program: str, findings: list[Finding]) -> bool:
    """Whether any of N6's findings is recorded in a state but `resolved` (S2.2b C10)."""
    if not findings:
        return False
    ids = [finding.finding_id for finding in findings]
    states = read_findings(root, program).filter(pl.col("finding_id").is_in(ids))["state"]
    return any(state != "resolved" for state in states)


def _chain_prior(
    root: str,
    vintage: Mapping[str, Any],
    event: ReleaseEvent,
    rows: pl.DataFrame,
    quality: str,
) -> pl.DataFrame:
    """Each key's predecessor in the rows' chain (P2); a later row in it refuses the commit."""
    history = scan_log(root).filter(pl.col("program") == vintage["program"])
    history = history.join(rows.lazy().select(STATE_KEY), on=list(STATE_KEY), how="semi")
    history = history.select(*STATE_KEY, *COMPARED, "change_kind", "knowledge_time", chain=_CHAIN)
    history = history.collect()
    at = event.knowledge_time.astimezone(UTC)
    later = history.filter((pl.col("chain") == quality) & (pl.col("knowledge_time") > at))
    if later.height:
        raise ChainOrderError(
            f"{vintage['artifact_key']}: the {quality} chain holds {later.height} rows later "
            f"than {at.isoformat()}: {shown_keys(later)}"
        )
    earlier = history.filter(pl.col("knowledge_time") < at)
    prior = earlier.filter(pl.col("chain") == quality)
    if quality == "retrospective":  # a key's first retrospective row takes its latest earlier row
        opening = earlier.join(prior.select(STATE_KEY), on=list(STATE_KEY), how="anti")
        prior = pl.concat([prior, opening])
    return prior.sort("knowledge_time").unique(list(STATE_KEY), keep="last")


def _metadata(vintage: Mapping[str, Any], event: ReleaseEvent) -> dict[str, str]:
    return {
        "file_vintage_id": vintage["file_vintage_id"],
        "release_event_id": event.release_event_id,
        "program": vintage["program"],
        "provenance": PROVENANCE_BY_KIND[event.release_kind],
    }


def _literal(value: str | None) -> str:
    """`value` as a SQL literal: `NULL`, or single-quoted with each quote inside it doubled."""
    return "NULL" if value is None else "'" + value.replace("'", "''") + "'"
