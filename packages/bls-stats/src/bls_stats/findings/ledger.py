"""The findings ledger (BLS Req 15; merge stage S2.1): `ledger/finding` and `finding_policy`.

- `ledger/finding`, partitioned by `program` (a registry program, or `_global`; Req 7d), holds
  one row per finding. `finding_id` is the sha256 of its rule, program, file vintage, release
  event and subject, so re-raising a finding appends nothing (`record`), and a state that
  `findings ack` or `findings resolve` set survives a re-parse. A finding's `state` is `open`,
  `acknowledged`, `resolved` or `expected`.
- The transitions (merge stage S2.2b C10): `acknowledge` moves a finding from `open` to
  `acknowledged`, and `resolve` from `open` or `acknowledged` to `resolved`. Each refuses every
  other state, `expected` (a policy's) and `resolved` (final) among them, and writes nothing.
  Its write re-checks the state it read, so a change another writer made in between is refused
  the same way, not overwritten (plan 29's review, M2). Nothing reopens a finding.
- `ledger/finding_policy`, unpartitioned, holds the policies. Each marks one **warn** rule
  `expected` for one program over a window of dates, both ends included; a block rule cannot
  be policy-suppressed (Req 15). A finding falls in a window when its `observed_at`, read as a
  date in US Eastern time, does. `observed_at` is the file vintage's `first_observed_at`,
  which a re-parse keeps, or the instant the finding was raised when it has no vintage.
  `add_policy` also marks the matching `open` findings `expected`; there is no CLI command for
  it (Req 26 names none).

Neither table exists until its first row: reading an absent table gives no rows, and only
`record` and `add_policy` create one. A value never enters Delta's SQL unchecked: in a
predicate, `finding_id` must be a sha256 and a rule or program one the registry names, and
every string a state change writes, a free-text reason included, is a SQL literal with its
quotes escaped.
"""

import hashlib
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import polars as pl
from deltalake import DeltaTable

from bls_stats.capture.layout import FINDING, FINDING_POLICY, location
from bls_stats.capture.ledger import Columns, create_table, empty_table, read_table, write_table
from bls_stats.findings.rules import rule
from bls_stats.registry import REGISTRY

FINDING_COLUMNS: Columns = (
    ("finding_id", "string", False),
    ("rule_id", "string", False),
    ("severity", "string", False),
    ("stage", "string", False),
    ("program", "string", False),
    ("file_vintage_id", "string", True),
    ("release_event_id", "string", True),
    ("subject", "string", False),
    ("detail", "string", False),
    ("state", "string", False),
    ("observed_at", "timestamp", False),
    ("raised_at", "timestamp", False),
    ("state_changed_at", "timestamp", True),
    ("state_reason", "string", True),
)
"""`ledger/finding`'s declared columns (Req 15), in order: name, Delta type, nullable."""

POLICY_COLUMNS: Columns = (
    ("policy_id", "string", False),
    ("rule_id", "string", False),
    ("program", "string", False),
    ("window_start", "date", False),
    ("window_end", "date", False),
    ("reason", "string", False),
    ("created_at", "timestamp", False),
)
"""`ledger/finding_policy`'s declared columns (Req 15), in order."""

STATES: tuple[str, ...] = ("open", "acknowledged", "resolved", "expected")
"""A finding's states (Req 15)."""

PROGRAMS: tuple[str, ...] = (*REGISTRY, "_global")
"""The programs a finding or a policy may name: the registry's four, or `_global`."""

_EASTERN = "America/New_York"
_EASTERN_ZONE = ZoneInfo(_EASTERN)
_SHA256 = re.compile(r"[0-9a-f]{64}")
_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
_MICROSECOND = timedelta(microseconds=1)


class FindingError(ValueError):
    """A finding, a policy or a state change the ledger refuses."""


def is_finding_id(value: str) -> bool:
    """Whether `value` has a finding id's form: 64 lowercase hex digits, a sha256."""
    return _SHA256.fullmatch(value) is not None


@dataclass(frozen=True)
class Finding:
    """A finding a stage raises, before `record` writes it (Req 15).

    Attributes:
        rule_id: The `Rule.id` it names.
        stage: The stage that raised it: one of the rule's stages.
        program: A registry program, or `_global`.
        subject: What it is about, stable across re-parses: no count or timestamp.
        detail: What was found, for a person to read.
        observed_at: The file vintage's `first_observed_at`, else the instant it was raised;
            timezone-aware.
        file_vintage_id: The file vintage it concerns, if any.
        release_event_id: The release event it concerns, if any.
    """

    rule_id: str
    stage: str
    program: str
    subject: str
    detail: str
    observed_at: datetime
    file_vintage_id: str | None = None
    release_event_id: str | None = None

    @property
    def finding_id(self) -> str:
        """The sha256 of the rule, program, file vintage, release event and subject."""
        parts = (
            self.rule_id,
            self.program,
            self.file_vintage_id or "",
            self.release_event_id or "",
            self.subject,
        )
        return hashlib.sha256("|".join(parts).encode()).hexdigest()


def read_findings(root: str, program: str | None = None, state: str | None = None) -> pl.DataFrame:
    """The findings under `root`, oldest first by `observed_at`, then `finding_id`.

    Args:
        root: The store root.
        program: Keep only this program's findings; `None` keeps every program's.
        state: Keep only findings in this state; `None` keeps every state.

    Returns:
        `FINDING_COLUMNS`' rows; none when the table does not exist.
    """
    table = _read(root, FINDING, FINDING_COLUMNS)
    if program is not None:
        table = table.filter(pl.col("program") == program)
    if state is not None:
        table = table.filter(pl.col("state") == state)
    return table.sort("observed_at", "finding_id")


def read_policies(root: str) -> pl.DataFrame:
    """The policies under `root`; none when the table does not exist."""
    return _read(root, FINDING_POLICY, POLICY_COLUMNS)


def record(root: str, findings: Sequence[Finding], *, now: datetime | None = None) -> int:
    """Append the findings `root` does not yet hold, each in its initial state.

    A warn finding that a policy covers starts `expected`; every other one starts `open`.

    Args:
        root: The store root.
        findings: The findings a stage raised.
        now: Their `raised_at`; the current instant by default.

    Returns:
        How many rows were appended: a finding already recorded, or repeated in `findings`,
        is appended once.

    Raises:
        FindingError: A finding names an unknown rule or program, or a stage its rule does not
            run at, or its `observed_at` is naive. Nothing is written.
    """
    raised_at = now or datetime.now(UTC)
    for finding in findings:
        _check_finding(finding)
    held = set(read_findings(root)["finding_id"])
    fresh = {f.finding_id: f for f in findings if f.finding_id not in held}
    if not fresh:
        return 0
    policies = read_policies(root)
    rows = [
        {
            "finding_id": finding_id,
            "rule_id": f.rule_id,
            "severity": rule(f.rule_id).severity,
            "stage": f.stage,
            "program": f.program,
            "file_vintage_id": f.file_vintage_id,
            "release_event_id": f.release_event_id,
            "subject": f.subject,
            "detail": f.detail,
            "state": "expected" if _covered(policies, f) else "open",
            "observed_at": f.observed_at,
            "raised_at": raised_at,
            "state_changed_at": None,
            "state_reason": None,
        }
        for finding_id, f in fresh.items()
    ]
    uri = location(root, FINDING)
    create_table(uri, FINDING_COLUMNS, "program")
    write_table(uri, FINDING_COLUMNS, rows)
    return len(rows)


def acknowledge(root: str, finding_id: str, reason: str, *, now: datetime | None = None) -> None:
    """Move one finding from `open` to `acknowledged`, with the reason and the time (Req 26).

    An `acknowledged` `n6_prev_value_chain` finding still halts its program (merge stage S2.2b
    C10).

    Args:
        root: The store root.
        finding_id: The finding's id, as `findings list` prints it.
        reason: Why it is acknowledged; not empty.
        now: The `state_changed_at` written; the current instant by default.

    Raises:
        FindingError: The id is not a sha256, the reason is empty, `root` holds no such finding,
            or its state is not `open`. Nothing is written.
    """
    _transition(root, finding_id, reason, "acknowledged", ("open",), now)


def resolve(root: str, finding_id: str, reason: str, *, now: datetime | None = None) -> None:
    """Move one finding from `open` or `acknowledged` to `resolved` (merge stage S2.2b C10).

    `resolved` is final. A `resolved` `n6_prev_value_chain` finding no longer halts its
    program, and a re-parse of the vintage that broke the chain marks it `parsed`.

    Args:
        root: The store root.
        finding_id: The finding's id, as `findings list` prints it.
        reason: Why it is resolved; not empty.
        now: The `state_changed_at` written; the current instant by default.

    Raises:
        FindingError: The id is not a sha256, the reason is empty, `root` holds no such finding,
            or its state is `resolved` or `expected` or changed after it was read. Nothing is
            written.
    """
    _transition(root, finding_id, reason, "resolved", ("open", "acknowledged"), now)


def add_policy(
    root: str,
    rule_id: str,
    program: str,
    window: tuple[date, date],
    reason: str,
    *,
    now: datetime | None = None,
) -> str:
    """Mark a warn rule `expected` for a program over a window, and its open findings too.

    Args:
        root: The store root.
        rule_id: A warn rule's id.
        program: A registry program, or `_global`.
        window: The first and last dates it covers, in US Eastern time.
        reason: Why the rule's findings are expected there; not empty.
        now: The policy's `created_at` and the findings' `state_changed_at`; the current
            instant by default.

    Returns:
        The policy's id: the sha256 of its rule, program, window and reason. Adding a policy
        that `root` already holds writes no second row.

    Raises:
        FindingError: The rule is unknown or a block rule, the program is unknown, the window
            is reversed, or the reason is empty. Nothing is written.
    """
    created_at = now or datetime.now(UTC)
    start, end = window
    try:
        severity = rule(rule_id).severity
    except KeyError as exc:
        raise FindingError(str(exc.args[0])) from None
    if severity != "warn":
        raise FindingError(f"{rule_id} is a block rule, which no policy may suppress (Req 15)")
    if program not in PROGRAMS:
        raise FindingError(f"unknown program {program!r}: choose from {PROGRAMS}")
    if start > end or not reason.strip():
        raise FindingError("a policy needs a window whose start is not after its end, and a reason")
    parts = (rule_id, program, start.isoformat(), end.isoformat(), reason)
    policy_id = hashlib.sha256("|".join(parts).encode()).hexdigest()
    row = {
        "policy_id": policy_id,
        "rule_id": rule_id,
        "program": program,
        "window_start": start,
        "window_end": end,
        "reason": reason,
        "created_at": created_at,
    }
    if policy_id not in set(read_policies(root)["policy_id"]):
        uri = location(root, FINDING_POLICY)
        create_table(uri, POLICY_COLUMNS)
        write_table(uri, POLICY_COLUMNS, [row])
    matching = _in_window(
        read_findings(root, program, "open").filter(pl.col("rule_id") == rule_id), start, end
    )
    if matching.height:
        ids = ", ".join(f"'{finding_id}'" for finding_id in matching["finding_id"])
        predicate = f"state = 'open' AND finding_id IN ({ids})"  # still open at the write
        _set_state(root, predicate, "expected", f"policy {policy_id}", created_at)
    return policy_id


def list_lines(findings: pl.DataFrame) -> list[str]:
    """`findings list`'s output: a header, then one tab-separated line per finding.

    Args:
        findings: Rows from `read_findings`.

    Returns:
        The lines: `finding_id`, `state`, `severity`, `rule_id`, `program`, the US Eastern
        date of `observed_at`, `subject` and `detail`.
    """
    header = "finding_id\tstate\tseverity\trule_id\tprogram\tobserved\tsubject\tdetail"
    observed = pl.col("observed_at").dt.convert_time_zone(_EASTERN).dt.date().cast(pl.String)
    fields = ("finding_id", "state", "severity", "rule_id", "program", "observed", "subject")
    table = findings.with_columns(observed=observed).select(*fields, "detail")
    return [header, *("\t".join(row) for row in table.iter_rows())]


def _check_finding(finding: Finding) -> None:
    try:
        stages = rule(finding.rule_id).stages
    except KeyError as exc:
        raise FindingError(str(exc.args[0])) from None
    if finding.stage not in stages:
        raise FindingError(f"{finding.rule_id} runs at {stages}, not at {finding.stage!r}")
    if finding.program not in PROGRAMS:
        raise FindingError(f"unknown program {finding.program!r}: choose from {PROGRAMS}")
    if finding.observed_at.utcoffset() is None:  # stored as UTC, but windowed as local time
        raise FindingError(f"{finding.rule_id}: observed_at needs a timezone, not a naive time")


def _covered(policies: pl.DataFrame, finding: Finding) -> bool:
    """Whether a policy marks this finding `expected`: warn rules only (Req 15)."""
    if rule(finding.rule_id).severity != "warn":
        return False
    day = finding.observed_at.astimezone(_EASTERN_ZONE).date()
    return (
        policies.filter(
            (pl.col("rule_id") == finding.rule_id)
            & (pl.col("program") == finding.program)
            & (pl.col("window_start") <= day)
            & (pl.col("window_end") >= day)
        ).height
        > 0
    )


def _in_window(findings: pl.DataFrame, start: date, end: date) -> pl.DataFrame:
    day = pl.col("observed_at").dt.convert_time_zone(_EASTERN).dt.date()
    return findings.filter(day.is_between(start, end))


def _transition(
    root: str,
    finding_id: str,
    reason: str,
    state: str,
    allowed: tuple[str, ...],
    now: datetime | None,
) -> None:
    """Move one finding to `state` from one of the `allowed` states, or refuse (C10)."""
    if not is_finding_id(finding_id):
        raise FindingError(f"{finding_id!r} is not a finding id (64 lowercase hex digits)")
    if not reason.strip():
        raise FindingError("a reason is required")
    held = read_findings(root).filter(pl.col("finding_id") == finding_id)
    if not held.height:
        raise FindingError(f"no finding {finding_id} under {root}")
    current = held["state"].item()
    if current not in allowed:
        raise FindingError(
            f"finding {finding_id} is {current}: only {' or '.join(allowed)} becomes {state}"
        )
    predicate = f"finding_id = '{finding_id}' AND state = {_sql_string(current)}"
    if not _set_state(root, predicate, state, reason, now or datetime.now(UTC)):
        raise FindingError(
            f"finding {finding_id} is no longer {current}: another writer changed it first; "
            "run it again"
        )


def _set_state(root: str, predicate: str, state: str, reason: str, changed_at: datetime) -> int:
    """Set the state, its reason and its time on the findings `predicate` selects.

    Each value is a SQL literal built here. deltalake's `new_values` quotes a string without
    escaping it, so a reason holding `'` would end its literal early (plan 27's review). Returns
    how many findings were set; when none is, the update commits nothing.
    """
    metrics = DeltaTable(location(root, FINDING)).update(
        updates={
            "state": _sql_string(state),
            "state_reason": _sql_string(reason),
            "state_changed_at": str((changed_at - _EPOCH) // _MICROSECOND),
        },
        predicate=predicate,
    )
    return metrics["num_updated_rows"]


def _sql_string(value: str) -> str:
    """`value` as a SQL string literal: single-quoted, each quote inside it doubled."""
    return "'" + value.replace("'", "''") + "'"


def _read(root: str, key: str, columns: Columns) -> pl.DataFrame:
    table = read_table(location(root, key))
    if table is None:
        return empty_table(columns)
    return table.select(name for name, _, _ in columns)
