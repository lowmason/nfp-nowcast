"""The findings ledger (BLS Req 15; merge stages S2.1, S2.2b C10), on a temporary store root."""

import hashlib
from datetime import UTC, date, datetime

import polars as pl
import pytest
from bls_stats.capture.layout import FINDING, location
from bls_stats.findings.ledger import (
    FINDING_COLUMNS,
    POLICY_COLUMNS,
    Finding,
    FindingError,
    acknowledge,
    add_policy,
    list_lines,
    read_findings,
    read_policies,
    record,
    resolve,
)
from deltalake import DeltaTable

NOW = datetime(2026, 9, 24, 16, 0, tzinfo=UTC)
FV = "a" * 64


def _own_code(code: str, observed_at: datetime = NOW, fv: str = FV) -> Finding:
    return Finding(
        rule_id="unknown_qcew_own_code",
        stage="native commit",
        program="qcew",
        subject=f"agglvl 11 own_code {code}",
        detail=f"3 rows at agglvl 11 carry own_code {code}",
        observed_at=observed_at,
        file_vintage_id=fv,
    )


def _block(observed_at: datetime = NOW) -> Finding:
    return Finding(
        rule_id="closed_vocabulary",
        stage="native commit",
        program="bed",
        subject="industry_code 300999",
        detail="2 rows carry industry_code 300999, which no tag table lists: industry_type null "
        "or outside the closed vocabulary",
        observed_at=observed_at,
        file_vintage_id=FV,
    )


def test_an_absent_ledger_reads_as_no_rows_and_creates_nothing(tmp_path) -> None:
    findings, policies = read_findings(str(tmp_path)), read_policies(str(tmp_path))
    assert findings.is_empty() and findings.columns == [name for name, _, _ in FINDING_COLUMNS]
    assert policies.is_empty() and policies.columns == [name for name, _, _ in POLICY_COLUMNS]
    assert list(tmp_path.iterdir()) == []


def test_the_finding_id_hashes_its_identity_not_its_detail() -> None:
    finding = _own_code("4")
    identity = f"unknown_qcew_own_code|qcew|{FV}||agglvl 11 own_code 4"
    assert finding.finding_id == hashlib.sha256(identity.encode()).hexdigest()
    reworded = Finding(**{**finding.__dict__, "detail": "5 rows"})
    assert reworded.finding_id == finding.finding_id
    assert _own_code("7").finding_id != finding.finding_id


def test_record_appends_each_finding_once(tmp_path) -> None:
    root = str(tmp_path)
    assert record(root, [_own_code("4"), _block(), _own_code("4")], now=NOW) == 2
    assert record(root, [_own_code("4"), _block()], now=NOW) == 0
    findings = read_findings(root)
    assert findings.height == 2
    assert findings.schema["observed_at"] == pl.Datetime("us", "UTC")
    assert dict(findings.select("rule_id", "severity").rows()) == {
        "unknown_qcew_own_code": "warn",
        "closed_vocabulary": "block",
    }
    assert set(findings["state"]) == {"open"}
    assert findings["raised_at"].to_list() == [NOW, NOW]


@pytest.mark.parametrize(
    ("change", "match"),
    [
        ({"rule_id": "nope"}, "no rule 'nope'"),
        ({"stage": "differ"}, "runs at"),
        ({"program": "nope"}, "unknown program"),
        ({"observed_at": datetime(2026, 9, 23, 3, 0)}, "timezone"),  # naive: which date is it?
    ],
)
def test_record_refuses_a_bad_finding_and_writes_nothing(tmp_path, change, match) -> None:
    bad = Finding(**{**_own_code("4").__dict__, **change})
    with pytest.raises(FindingError, match=match):
        record(str(tmp_path), [_own_code("7"), bad], now=NOW)
    assert list(tmp_path.iterdir()) == []


def test_acknowledge_sets_the_state_its_reason_and_time(tmp_path) -> None:
    root, later = str(tmp_path), datetime(2026, 9, 25, 12, tzinfo=UTC)
    record(root, [_own_code("4"), _block()], now=NOW)
    acknowledge(root, _own_code("4").finding_id, "V8 pending", now=later)
    rows = {row["rule_id"]: row for row in read_findings(root).iter_rows(named=True)}
    acked = rows["unknown_qcew_own_code"]
    assert (acked["state"], acked["state_reason"], acked["state_changed_at"]) == (
        "acknowledged",
        "V8 pending",
        later,
    )
    assert rows["closed_vocabulary"]["state"] == "open"
    assert record(root, [_own_code("4")], now=later) == 0  # a re-parse keeps the state
    assert read_findings(root, state="acknowledged").height == 1


@pytest.mark.parametrize(
    ("finding_id", "reason", "match"),
    [
        ("abc", "why", "not a finding id"),
        ("x' OR '1'='1", "why", "not a finding id"),
        ("b" * 64, "why", "no finding"),
        (None, "  ", "a reason is required"),
    ],
)
def test_acknowledge_refuses_and_changes_nothing(tmp_path, finding_id, reason, match) -> None:
    root = str(tmp_path)
    record(root, [_own_code("4")], now=NOW)
    before = read_findings(root)
    with pytest.raises(FindingError, match=match):
        acknowledge(root, finding_id or _own_code("4").finding_id, reason, now=NOW)
    assert read_findings(root).equals(before)


def test_acknowledge_on_an_empty_root_creates_nothing(tmp_path) -> None:
    with pytest.raises(FindingError, match="no finding"):
        acknowledge(str(tmp_path), "c" * 64, "why", now=NOW)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    "reason",
    ["BLS's fix pending", "x' || 'y", "a' || finding_id || '"],
    ids=["apostrophe", "concatenation", "column"],
)
def test_acknowledge_stores_the_reason_as_typed(tmp_path, reason) -> None:
    root = str(tmp_path)
    record(root, [_own_code("4")], now=NOW)
    acknowledge(root, _own_code("4").finding_id, reason, now=NOW)
    (row,) = read_findings(root).iter_rows(named=True)
    assert (row["state"], row["state_reason"]) == ("acknowledged", reason)


def test_a_policy_marks_its_windows_open_warns_expected(tmp_path) -> None:
    root = str(tmp_path)
    before = datetime(2026, 9, 23, 3, 0, tzinfo=UTC)  # 2026-09-22 23:00 in New York
    inside = datetime(2026, 9, 23, 5, 0, tzinfo=UTC)  # 2026-09-23 01:00 in New York
    record(root, [_own_code("4", before), _own_code("7", inside), _block(inside)], now=NOW)
    policy_id = add_policy(
        root, "unknown_qcew_own_code", "qcew", (date(2026, 9, 23), date(2026, 9, 30)), "V8", now=NOW
    )
    states = dict(read_findings(root).select("subject", "state").rows())
    assert states == {
        "agglvl 11 own_code 4": "open",
        "agglvl 11 own_code 7": "expected",
        "industry_code 300999": "open",  # a block is never expected
    }
    expected = read_findings(root, state="expected").row(0, named=True)
    assert (expected["state_reason"], expected["state_changed_at"]) == (f"policy {policy_id}", NOW)
    later = datetime(2026, 9, 25, 14, tzinfo=UTC)
    record(root, [_own_code("9", later, fv="d" * 64)], now=later)
    assert read_findings(root, state="expected").height == 2  # a later warn starts expected


@pytest.mark.parametrize(
    ("rule_id", "program", "window", "reason", "match"),
    [
        ("closed_vocabulary", "bed", (date(2026, 9, 1), date(2026, 9, 2)), "r", "block rule"),
        ("nope", "qcew", (date(2026, 9, 1), date(2026, 9, 2)), "r", "no rule 'nope'"),
        ("unknown_qcew_own_code", "nope", (date(2026, 9, 1), date(2026, 9, 2)), "r", "program"),
        ("unknown_qcew_own_code", "qcew", (date(2026, 9, 2), date(2026, 9, 1)), "r", "window"),
        ("unknown_qcew_own_code", "qcew", (date(2026, 9, 1), date(2026, 9, 2)), " ", "reason"),
    ],
)
def test_a_bad_policy_is_refused(tmp_path, rule_id, program, window, reason, match) -> None:
    with pytest.raises(FindingError, match=match):
        add_policy(str(tmp_path), rule_id, program, window, reason, now=NOW)
    assert list(tmp_path.iterdir()) == []


def _after_the_read(monkeypatch, second_writer) -> None:
    """Run `second_writer` once, just after the ledger's next read of the findings: a second
    writer landing between a state change's read and its write."""
    from bls_stats.findings import ledger

    read, raced = ledger.read_findings, False

    def racing_read(*args, **kwargs) -> pl.DataFrame:
        nonlocal raced
        held = read(*args, **kwargs)
        if not raced:
            raced = True
            second_writer()
        return held

    monkeypatch.setattr(ledger, "read_findings", racing_read)


def test_a_policy_marks_only_findings_still_open_when_it_writes(tmp_path, monkeypatch) -> None:
    """The review of plan 29's M2: a finding a second writer resolves after `add_policy` reads
    it stays resolved, since nothing reopens a finding."""
    root = str(tmp_path)
    finding = _own_code("7", datetime(2026, 9, 23, 5, 0, tzinfo=UTC))  # inside the window
    record(root, [finding], now=NOW)
    _after_the_read(
        monkeypatch, lambda: resolve(root, finding.finding_id, "the other writer", now=NOW)
    )
    window = (date(2026, 9, 23), date(2026, 9, 30))
    add_policy(root, "unknown_qcew_own_code", "qcew", window, "V8", now=NOW)
    assert read_findings(root)[["state", "state_reason"]].row(0) == ("resolved", "the other writer")


def test_adding_a_policy_twice_writes_one_row(tmp_path) -> None:
    root, window = str(tmp_path), (date(2026, 9, 1), date(2026, 9, 30))
    first = add_policy(root, "unexplained_mutation", "qcew", window, "V14", now=NOW)
    assert add_policy(root, "unexplained_mutation", "qcew", window, "V14", now=NOW) == first
    assert read_policies(root).height == 1


def test_list_lines_print_the_new_york_date_tab_separated(tmp_path) -> None:
    root = str(tmp_path)
    record(root, [_own_code("4", datetime(2026, 9, 23, 3, 0, tzinfo=UTC))], now=NOW)
    header, line = list_lines(read_findings(root))
    assert header.split("\t")[:6] == [
        "finding_id",
        "state",
        "severity",
        "rule_id",
        "program",
        "observed",
    ]
    assert line.split("\t") == [
        _own_code("4").finding_id,
        "open",
        "warn",
        "unknown_qcew_own_code",
        "qcew",
        "2026-09-22",
        "agglvl 11 own_code 4",
        "3 rows at agglvl 11 carry own_code 4",
    ]


def _in_state(root: str, state: str) -> str:
    """A recorded finding's id, moved to `state` as the commands and a policy move one."""
    finding = _own_code("4")
    record(root, [finding], now=NOW)
    if state == "acknowledged":
        acknowledge(root, finding.finding_id, "seen", now=NOW)
    elif state == "resolved":
        resolve(root, finding.finding_id, "fixed", now=NOW)
    elif state == "expected":
        window = (date(2026, 9, 23), date(2026, 9, 30))
        add_policy(root, "unknown_qcew_own_code", "qcew", window, "V8", now=NOW)
    return finding.finding_id


@pytest.mark.parametrize(
    ("change", "state", "after"),
    [
        (acknowledge, "open", "acknowledged"),
        (acknowledge, "acknowledged", None),
        (acknowledge, "resolved", None),
        (acknowledge, "expected", None),
        (resolve, "open", "resolved"),
        (resolve, "acknowledged", "resolved"),
        (resolve, "resolved", None),
        (resolve, "expected", None),
    ],
)
def test_each_transition_is_allowed_or_refused_writing_nothing(
    tmp_path, change, state, after
) -> None:
    """Merge stage S2.2b C10: `ack` takes `open`; `resolve` takes `open` or `acknowledged`."""
    root = str(tmp_path)
    finding_id = _in_state(root, state)
    before = read_findings(root)
    if after is None:
        with pytest.raises(FindingError, match=f"is {state}: only "):
            change(root, finding_id, "why", now=NOW)
        assert read_findings(root).equals(before)
    else:
        change(root, finding_id, "why", now=NOW)
        assert read_findings(root)[["state", "state_reason"]].row(0) == (after, "why")


@pytest.mark.parametrize(
    ("change", "racer", "after"),
    [(acknowledge, resolve, "resolved"), (resolve, acknowledge, "acknowledged")],
)
def test_a_state_changed_between_the_read_and_the_write_is_refused(
    tmp_path, monkeypatch, change, racer, after
) -> None:
    """Plan 29's M2: the write re-checks the state it read, so a second writer's change between
    the two is neither overwritten nor reported as done, and the refusal commits nothing."""
    root = str(tmp_path)
    finding_id = _in_state(root, "open")
    version = DeltaTable(location(root, FINDING)).version()
    _after_the_read(monkeypatch, lambda: racer(root, finding_id, "the other writer", now=NOW))
    with pytest.raises(FindingError, match="is no longer open"):
        change(root, finding_id, "why", now=NOW)
    assert read_findings(root)[["state", "state_reason"]].row(0) == (after, "the other writer")
    assert DeltaTable(location(root, FINDING)).version() == version + 1  # the second writer's


@pytest.mark.parametrize(
    ("finding_id", "reason", "match"),
    [
        ("abc", "why", "not a finding id"),
        ("b" * 64, "why", "no finding"),
        (None, "  ", "a reason is required"),
    ],
)
def test_resolve_checks_its_arguments_as_acknowledge_does(tmp_path, finding_id, reason, match):
    root = str(tmp_path)
    record(root, [_own_code("4")], now=NOW)
    before = read_findings(root)
    with pytest.raises(FindingError, match=match):
        resolve(root, finding_id or _own_code("4").finding_id, reason, now=NOW)
    assert read_findings(root).equals(before)
