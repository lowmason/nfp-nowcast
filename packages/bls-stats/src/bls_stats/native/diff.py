"""The scopes and the differ (BLS Req 11; merge stage S2.2 C7).

**`authoritative_scope`** (N4) is what a data artifact may write `deleted` rows for: Req 11's
table, as owner decision #2 amends it.
- A full-history LABSTAT file (`ce.data.0.AllCESSeries`, `jt.data.1.AllItems`,
  `bd.data.1.AllItems`) covers every in-scope series of its program, across the file's full
  period span, its earliest to its latest period. The `<prefix>.series` catalog plays no part,
  so a series BLS drops from the file is `deleted`.
- `qcew/{Y}_qtrly_singlefile.zip` covers every in-scope all-sizes key of year Y, across the
  quarters the file carries.
- `qcew/{Y}_q1_by_size.zip` covers every in-scope size key of Q1 of year Y, at `own_code` 5.

QCEW's two sets of levels come from `tags/qcew_agglvl.csv`. A by-size level is one whose
`own_codes` is `5` alone (21–26 and 61–64); an all-sizes level is any other (10–16 and 50–56).

**`diff_vintage`** diffs one data vintage under a release event (owner decision #7). It writes
nothing to the log or the ledger. Its one write is a lagging `current_state`'s roll-forward,
which only brings derived state up to the log. It:
1. refuses a vintage that is not a native parse input, and an event it does not take;
2. rolls `current_state` forward if it lags the log;
3. treats a vintage whose transaction the log records as a replay, which writes no row (C8).
   Otherwise it refuses, before parsing, an event earlier than a `current_state` row of the
   artifact's scope, tombstones included (`ChainOrderError`; owner decision #9);
4. parses and types the vintage, then checks every row's key columns for a null
   (`closed_vocabulary_keys`) before keeping only the rows inside its artifact's scope
   (`Scope.keys`; merge stage S2.2b C14) for the rest of the row checks and the diff, so a row
   the fence would drop for an undateable period is blocked rather than silently lost. The parse
   keeps a by-size row at an `own_code` other than 5 verbatim and warns on it
   (`unknown_qcew_own_code`); the differ writes no row outside the scope;
5. reads `current_state` for the artifact's scope only, carrying only the compared columns and
   the two `classify`'s denominators need, `seasonality` and `geographic_type` (merge stage
   S2.3 C12);
6. gives each cell its change against its state row (`assign_changes`), and writes `deleted`
   for a live state row in scope that the vintage no longer carries.

The result, a `VintageDiff`, carries what `native.classify` reads between the diff and `commit`
(merge stage S2.3 C9): the changed rows, `t_max`, the newest period per family and seasonality,
and the findings.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from typing import Any

import polars as pl

from bls_stats.capture.ledger import empty_table
from bls_stats.findings.ledger import Finding
from bls_stats.native.events import EventError, ReleaseEvent, check_event
from bls_stats.native.footprint import FAMILY
from bls_stats.native.parse import NativeParseError, native_parser, parse_vintage
from bls_stats.native.rows import (
    PROVENANCE_BY_KIND,
    closed_vocabulary_keys,
    key_uniqueness,
    make_finding,
    n1_knowledge_time_source,
    null_rate,
    per_period,
    restamp,
    row_count_band,
    shown_keys,
    stamp,
    temporal_order,
    type_rows,
)
from bls_stats.native.tables import (
    OBSERVATION_COLUMNS,
    STATE_KEY,
    TYPED_COLUMNS,
    held_keys,
    log_version,
    recorded,
    roll_forward,
    scan_log,
    scan_state,
)
from bls_stats.native.tags import tag_table

DIFF_KINDS: tuple[str, ...] = ("seed", "routine", "out_of_cycle")
"""The kinds of event a data vintage is diffed and committed under (C7)."""

COMPARED: tuple[str, ...] = ("value", "suppressed", "footnote_codes", "disclosure_code")
"""The columns a cell is compared on with its prior row (Req 11); `value` as a number."""

_QCEW_KEY = re.compile(r"qcew/(\d{4})_(qtrly_singlefile|q1_by_size)\.zip")
_STAGE = "differ"
_CHANGED = (*TYPED_COLUMNS, "change_kind", "prev_value")


class ChainOrderError(ValueError):
    """Rows that would land behind a later row of their keys (owner decision #9; C7, C10)."""


@dataclass(frozen=True)
class Scope:
    """What one data artifact may write `deleted` rows for (Req 11's `authoritative_scope`).

    Attributes:
        program: The artifact's program.
        year: A QCEW file's calendar year; `None` for a LABSTAT file, which spans every year.
        levels: The QCEW `agglvl_code`s in scope; `None` for a LABSTAT file.
        own_codes: The QCEW `own_code`s in scope; `None` for every one.
        period_code: The one period in scope, `Q01` for the by-size file; `None` for any.
    """

    program: str
    year: int | None = None
    levels: tuple[str, ...] | None = None
    own_codes: tuple[str, ...] | None = None
    period_code: str | None = None

    def keys(self) -> pl.Expr:
        """A filter over stored rows: the scope's partitions and keys, in every period it spans."""
        expr = pl.col("program") == self.program
        if self.year is not None:
            expr &= pl.col("ref_year") == self.year
        if self.levels is not None:
            expr &= pl.col("agglvl_code").is_in(self.levels)
        if self.own_codes is not None:
            expr &= pl.col("own_code").is_in(self.own_codes)
        if self.period_code is not None:
            expr &= pl.col("period_code") == self.period_code
        return expr

    def periods(self, typed: pl.DataFrame) -> pl.Expr:
        """A filter over rows by `ref_date` and `period_code`: the periods a vintage carries.

        Args:
            typed: The vintage's typed rows.

        Returns:
            For a LABSTAT file, its earliest to its latest `ref_date`; for a QCEW file, the
            quarters it carries. Nothing, for a vintage with no row.
        """
        if not typed.height:
            return pl.lit(False)
        if self.year is None:
            return pl.col("ref_date").is_between(typed["ref_date"].min(), typed["ref_date"].max())
        return pl.col("period_code").is_in(tuple(typed["period_code"].unique().sort()))


@dataclass(frozen=True)
class VintageDiff:
    """One data vintage's diff under a release event (C7), which `commit` writes.

    Attributes:
        vintage: The vintage's `file_vintage` row.
        event: The release event it was diffed under.
        rows: The changed rows: `OBSERVATION_COLUMNS` under the event, with null counters. A
            replay has none.
        replay: Whether the log records the vintage's transaction, so its rows are there (C8).
        t_max: The newest period among the vintage's rows, as (`period_code`, `ref_date`);
            `None` for a vintage with no row.
        newest: The newest `ref_date` among the vintage's rows per (geography family,
            seasonality): the family is `footprint.FAMILY`'s (merge stage S2.3 C4).
        live_series: The live `current_state` series (`unit_key`s) in the artifact's scope
            before the vintage, per (geography family, seasonality) (merge stage S2.3 C7, C12).
        live_cells: The live `current_state` cells in the artifact's scope before the vintage,
            per (geography family, seasonality, `ref_date`) (merge stage S2.3 C7, C12).
        cells: The vintage's rows per period: `ref_date`, `period_code` and `cells`.
        findings: The parse's and the checks' findings, under the event.
        observation_version: The `store/observation` version the diff read; `None` before the
            log's first write.
    """

    vintage: Mapping[str, Any]
    event: ReleaseEvent
    rows: pl.DataFrame
    replay: bool
    t_max: tuple[str, date] | None
    newest: Mapping[tuple[str | None, str], date]
    live_series: Mapping[tuple[str | None, str], int]
    live_cells: Mapping[tuple[str | None, str, date], int]
    cells: pl.DataFrame
    findings: tuple[Finding, ...]
    observation_version: int | None


def authoritative_scope(vintage: Mapping[str, Any]) -> Scope | None:
    """A data vintage's authoritative scope (N4).

    Args:
        vintage: A `file_vintage` row.

    Returns:
        The artifact's scope, or `None` for an artifact that declares none.
    """
    if native_parser(vintage) is None:
        return None
    if vintage["program"] != "qcew":
        return Scope(vintage["program"])
    match = _QCEW_KEY.fullmatch(vintage["artifact_key"])
    levels = tag_table("qcew_agglvl")
    by_size = pl.col("own_codes") == "5"
    year = int(match.group(1))
    if match.group(2) == "qtrly_singlefile":
        return Scope("qcew", year, tuple(levels.filter(~by_size)["agglvl_code"]))
    return Scope("qcew", year, tuple(levels.filter(by_size)["agglvl_code"]), ("5",), "Q01")


def assign_changes(typed: pl.DataFrame, prior: pl.DataFrame) -> pl.DataFrame:
    """Each typed row's change against its key's prior row (Req 11); unchanged rows drop out.

    The first condition that holds decides: no prior row, `first_print`; a `deleted` prior,
    `reinstated`; `suppressed` flipped, `suppressed` or `unsuppressed`; the value changed as a
    number, `revised`; only `footnote_codes` or `disclosure_code` changed, `footnote_only`.

    Args:
        typed: Typed rows (`TYPED_COLUMNS`).
        prior: At most one row per `STATE_KEY`: `STATE_KEY`, `COMPARED` and `change_kind`.

    Returns:
        The changed rows: `TYPED_COLUMNS`, `change_kind`, and `prev_value`, the prior row's
        value, null for a `first_print`.
    """
    held = prior.select(
        *STATE_KEY,
        *(pl.col(column).alias(f"prior_{column}") for column in COMPARED),
        prior_kind=pl.col("change_kind"),
    )
    narrow = typed.select(*STATE_KEY, *COMPARED)  # the wide columns are gathered once, below
    joined = narrow.join(held, on=list(STATE_KEY), how="left", maintain_order="left")
    flipped = pl.when(pl.col("suppressed")).then(pl.lit("suppressed"))
    codes = pl.col("footnote_codes").ne_missing(pl.col("prior_footnote_codes"))
    codes |= pl.col("disclosure_code").ne_missing(pl.col("prior_disclosure_code"))
    kind = (
        pl.when(pl.col("prior_kind").is_null())
        .then(pl.lit("first_print"))
        .when(pl.col("prior_kind") == "deleted")
        .then(pl.lit("reinstated"))
        .when(pl.col("suppressed") != pl.col("prior_suppressed"))
        .then(flipped.otherwise(pl.lit("unsuppressed")))
        .when(pl.col("value").ne_missing(pl.col("prior_value")))
        .then(pl.lit("revised"))
        .when(codes)
        .then(pl.lit("footnote_only"))
    )
    changes = joined.select(change_kind=kind, prev_value=pl.col("prior_value"))
    changed = typed.with_columns(changes.get_columns()).select(_CHANGED)
    if changes["change_kind"].null_count():  # a seed changes every row: no copy then
        changed = changed.filter(pl.col("change_kind").is_not_null())
    return changed


def diff_vintage(root: str, vintage: Mapping[str, Any], event: ReleaseEvent) -> VintageDiff:
    """Diff one data vintage against `current_state` under a release event (C7).

    Args:
        root: The store root.
        vintage: A native parse input's `file_vintage` row.
        event: A `seed`, `routine` or `out_of_cycle` event of the vintage's program.

    Returns:
        The diff. Nothing is written to the log or the ledger.

    Raises:
        NativeParseError: The vintage is not a native parse input, or not an `observed` one:
            `commit_archive` writes a `seed_input` vintage (P2).
        EventError: The event is one `ledger/release_event` refuses, of a kind outside
            `DIFF_KINDS`, or of another program; or the vintage's transaction is recorded and
            its rows carry another event, which the message names: a replay binds to it.
        ChainOrderError: The vintage's transaction is unrecorded, and a `current_state` row of
            its scope is later than the event's `knowledge_time`; nothing was parsed.
    """
    if native_parser(vintage) is None:
        raise NativeParseError(f"{vintage['artifact_key']} is not a native parse input")
    if vintage["artifact_class"] != "observed":
        raise NativeParseError(
            f"{vintage['artifact_key']} is {vintage['artifact_class']}, not observed: "
            "commit_archive writes it (P2)"
        )
    _check_event(vintage, event)
    roll_forward(root)
    version = log_version(root)
    replay = recorded(root, vintage["file_vintage_id"])
    scope = authoritative_scope(vintage)
    fence = pl.col("program") == vintage["program"] if scope is None else scope.keys()
    if replay:
        _check_replay(root, vintage, event)
    else:
        _check_order(root, fence, vintage, event)
    typed, parse_findings = _parsed(root, vintage, event)
    key_findings = closed_vocabulary_keys(typed, vintage, event)  # before the fence (C14)
    if scope is not None:  # the fence: a row outside the scope is neither diffed nor written
        typed = typed.filter(fence)
    findings = [
        *parse_findings,
        *key_findings,
        *temporal_order(typed, vintage, event),
        *n1_knowledge_time_source(vintage, event, PROVENANCE_BY_KIND[event.release_kind]),
        *null_rate(typed, vintage, event),
    ]
    read = (*STATE_KEY, *COMPARED, "change_kind", "seasonality", "geographic_type")
    state = scan_state(root).filter(fence).select(read).collect()
    live = state.filter(pl.col("change_kind") != "deleted")
    cells = per_period(typed, "cells")
    findings += row_count_band(cells, per_period(live, "live"), vintage, event)
    if scope is None:
        detail = f"{vintage['artifact_key']} declares no authoritative_scope: no row is deleted"
        findings.append(_finding("n4_undeclared_scope", vintage, event, "scope", detail))
    rows = empty_table(OBSERVATION_COLUMNS)
    if replay:
        findings += key_uniqueness(typed, vintage, event)
    else:
        changed = assign_changes(typed, state)
        deleted = changed.clear() if scope is None else _deleted_rows(root, scope, typed, live)
        findings += _outside_scope(deleted, scope, typed, vintage, event)
        if deleted.height:  # the changed rows keep the typed rows' key order
            changed = pl.concat([changed, deleted]).sort(STATE_KEY, nulls_last=True)
        rows = stamp(changed, vintage, event)
        held = held_keys(root, event.program, event.knowledge_time)
        findings += key_uniqueness(typed, vintage, event, written=rows, held=held)
    return VintageDiff(
        vintage=vintage,
        event=event,
        rows=rows,
        replay=replay,
        t_max=_t_max(cells),
        newest=_newest(typed),
        live_series=_live_series(live),
        live_cells=_live_cells(live),
        cells=cells,
        findings=tuple(findings),
        observation_version=version,
    )


def _parsed(
    root: str, vintage: Mapping[str, Any], event: ReleaseEvent
) -> tuple[pl.DataFrame, list[Finding]]:
    """The vintage's typed rows, and its parse's findings under the event.

    The parsed strings are released on return, before the diff reads any state.
    """
    parsed = parse_vintage(root, vintage)
    return type_rows(parsed.rows, vintage["program"]), restamp(parsed.findings, event)


def _check_event(vintage: Mapping[str, Any], event: ReleaseEvent) -> None:
    check_event(event)
    if event.release_kind not in DIFF_KINDS:
        raise EventError(
            f"a data vintage is diffed under a {'/'.join(DIFF_KINDS)} event, "
            f"not {event.release_kind!r}"
        )
    if event.program != vintage["program"]:
        raise EventError(
            f"a {event.program} event cannot take the {vintage['program']} vintage "
            f"{vintage['artifact_key']}"
        )


def _check_order(
    root: str, fence: pl.Expr, vintage: Mapping[str, Any], event: ReleaseEvent
) -> None:
    latest = scan_state(root).filter(fence).select(pl.col("knowledge_time").max()).collect()
    latest = latest.item()
    if latest is not None and latest > event.knowledge_time:
        raise ChainOrderError(
            f"{vintage['artifact_key']}: current_state holds a row of its scope at "
            f"{latest.isoformat()}, later than the event's knowledge_time "
            f"{event.knowledge_time.isoformat()}"
        )


def _check_replay(root: str, vintage: Mapping[str, Any], event: ReleaseEvent) -> None:
    """Refuse a replay under an event other than the one its rows carry (C8, C9).

    A run that died after the append left the vintage's `release_event_id` null, so the event
    is read back from the rows, by the vintage's id.
    """
    rows = scan_log(root).filter(
        (pl.col("program") == vintage["program"])
        & (pl.col("file_vintage_id") == vintage["file_vintage_id"])
    )
    carried = sorted(rows.select(pl.col("release_event_id").unique()).collect()["release_event_id"])
    if carried != [event.release_event_id]:
        raise EventError(
            f"{vintage['artifact_key']}: the vintage's committed rows carry release event "
            f"{', '.join(carried)}, not {event.release_event_id}: a replay binds to it"
        )


def _deleted_rows(root: str, scope: Scope, typed: pl.DataFrame, live: pl.DataFrame) -> pl.DataFrame:
    """The live state rows in scope that the vintage no longer carries, as `deleted` rows."""
    gone = live.filter(scope.periods(typed)).select(STATE_KEY)
    gone = gone.join(typed.select(STATE_KEY), on=list(STATE_KEY), how="anti")
    if not gone.height:
        return empty_table(OBSERVATION_COLUMNS).select(_CHANGED)
    rows = scan_state(root).filter(scope.keys())
    rows = rows.join(gone.lazy(), on=list(STATE_KEY), how="semi").collect()
    rows = rows.with_columns(
        change_kind=pl.lit("deleted"), prev_value=pl.col("value"), value=pl.lit(None, pl.Float64)
    )
    return rows.select(_CHANGED)


def _outside_scope(
    deleted: pl.DataFrame,
    scope: Scope | None,
    typed: pl.DataFrame,
    vintage: Mapping[str, Any],
    event: ReleaseEvent,
) -> list[Finding]:
    """`n4_deleted_outside_scope`: a `deleted` row its artifact's scope does not cover (N4)."""
    if scope is None:
        outside = deleted
    else:
        outside = deleted.filter(~(scope.keys() & scope.periods(typed)).fill_null(False))
    if not outside.height:
        return []
    detail = (
        f"{outside.height} deleted rows fall outside {vintage['artifact_key']}'s "
        f"authoritative_scope: {shown_keys(outside)}"
    )
    return [_finding("n4_deleted_outside_scope", vintage, event, "deleted rows", detail)]


def _finding(
    rule_id: str, vintage: Mapping[str, Any], event: ReleaseEvent, subject: str, detail: str
) -> Finding:
    return make_finding(rule_id, vintage, event, subject=subject, detail=detail, stage=_STAGE)


def _t_max(cells: pl.DataFrame) -> tuple[str, date] | None:
    dated = cells.drop_nulls("ref_date")
    if not dated.height:
        return None
    newest = dated.sort("ref_date").row(-1, named=True)
    return newest["period_code"], newest["ref_date"]


def _live_series(live: pl.DataFrame) -> dict[tuple[str | None, str], int]:
    """The live series (`unit_key`s) per (family, seasonality)."""
    family = FAMILY.alias("family")
    groups = live.group_by(family, "seasonality").agg(pl.col("unit_key").n_unique())
    return {
        (row["family"], row["seasonality"]): row["unit_key"] for row in groups.iter_rows(named=True)
    }


def _live_cells(live: pl.DataFrame) -> dict[tuple[str | None, str, date], int]:
    """The live cells per (family, seasonality, `ref_date`)."""
    groups = live.group_by(FAMILY.alias("family"), "seasonality", "ref_date").len()
    return {
        (row["family"], row["seasonality"], row["ref_date"]): row["len"]
        for row in groups.iter_rows(named=True)
    }


def _newest(typed: pl.DataFrame) -> dict[tuple[str | None, str], date]:
    """The newest `ref_date` per (family, seasonality), over the typed rows with one."""
    groups = typed.group_by(FAMILY.alias("family"), "seasonality").agg(pl.col("ref_date").max())
    return {
        (row["family"], row["seasonality"]): row["ref_date"]
        for row in groups.drop_nulls("ref_date").iter_rows(named=True)
    }
