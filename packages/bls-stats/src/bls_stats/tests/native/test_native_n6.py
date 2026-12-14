"""N6 and the program halt (merge stage S2.2 C9): the three chains, the block and the halt."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import polars as pl
import pytest
from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import polars_schema, read_table
from bls_stats.findings.ledger import acknowledge, read_findings, resolve
from bls_stats.native import driver
from bls_stats.native.commit import ProgramHalted, check_halt, commit, prev_value_breaks
from bls_stats.native.diff import diff_vintage
from bls_stats.native.driver import parse
from bls_stats.native.events import ReleaseEvent
from bls_stats.native.tables import OBSERVATION_COLUMNS, append_log, scan_log
from native_doubles import archived_store
from seed_doubles import seeded_store
from store_doubles import Edit, by_key, derive_vintage, first_prints, labstat

CES = "ces/ce.data.0.AllCESSeries"
T0 = datetime(2026, 9, 23, 23, 0, tzinfo=UTC)
T1 = datetime(2026, 10, 2, 12, 30, tzinfo=UTC)
T2 = datetime(2026, 10, 9, 12, 30, tzinfo=UTC)
SEED = ReleaseEvent("ces", "seed", T0, "seed")
R1 = ReleaseEvent("ces", "routine", T1, "scheduled")
R2 = ReleaseEvent("ces", "routine", T2, "scheduled")
A = "CES0500000017"
# One key's chain, a commit per row: (day, provenance, quality, change_kind, value, prev_value).
CHAIN = (
    (1, "reconstructed", "exact", "first_print", 10.0, None),
    (2, "reconstructed", "exact", "revised", 11.0, 10.0),
    (3, "reconstructed", "retrospective", "revised", 12.0, 11.0),  # first: any earlier row
    (4, "reconstructed", "exact", "revised", 13.0, 11.0),  # passes over day 3
    (5, "reconstructed", "retrospective", "revised", 14.0, 12.0),  # passes over day 4
    (6, "seed", "exact", "first_print", 20.0, None),
    (7, "observed", "exact", "revised", 21.0, 20.0),  # passes over days 1–5
)


def _revise(value: str) -> Edit:
    """A's M08 set to `value`."""
    return labstat(
        lambda record: (
            {**record, "value": value}
            if (record["series_id"], record["period"]) == (A, "M08")
            else record
        )
    )


@pytest.fixture
def ces(tmp_path) -> tuple[str, dict[str, Any]]:
    """A fixture store's root, and its CES data vintage."""
    return str(tmp_path), by_key(archived_store(tmp_path), CES)


@pytest.fixture
def halted(ces) -> tuple[str, dict[str, Any], str]:
    """A store whose `ces` is halted by R1's commit, whose revised row has a wrong prev_value."""
    root, base = ces
    commit(root, diff_vintage(root, base, SEED))
    first = derive_vintage(Path(root), base, _revise("212.0"), observed_at=T1)
    diff = diff_vintage(root, first, R1)
    outcome = commit(root, replace(diff, rows=diff.rows.with_columns(prev_value=pl.lit(1.0))))
    assert outcome.parse_state == "failed"
    return root, base, first["file_vintage_id"]


@pytest.mark.parametrize(
    ("day", "change"),
    [
        (None, {}),
        (3, {"prev_value": 10.0}),  # a first retrospective row takes the latest earlier row
        (4, {"prev_value": 12.0}),  # the exact chain has no retrospective row
        (5, {"prev_value": 13.0}),  # a later retrospective row takes its own chain
        (7, {"prev_value": 14.0}),  # the observed chain has no reconstructed row
        (1, {"change_kind": "revised", "prev_value": 5.0}),  # a revised row with no predecessor
    ],
)
def test_each_chain_takes_its_own_predecessor(ces, day, change) -> None:
    root, base = ces
    template = first_prints(Path(root), base, SEED).row(0, named=True)
    for n, provenance, quality, kind, value, prev in CHAIN:
        row = {
            **template,
            "knowledge_time": T0 + timedelta(days=n),
            "provenance": provenance,
            "vintage_quality": quality,
            "change_kind": kind,
            "value": value,
            "prev_value": prev,
            "file_vintage_id": f"{n:064x}",
            "release_event_id": f"{n:064x}",
        }
        row |= change if n == day else {}
        rows = pl.DataFrame([row], schema=polars_schema(OBSERVATION_COLUMNS))
        metadata = {"file_vintage_id": row["file_vintage_id"], "program": "ces"}
        append_log(root, rows, app_id=f"{n:064x}", metadata=metadata)
    broken = [
        n for n, *_ in CHAIN if prev_value_breaks(root, "ces", f"{n:064x}", f"{n:064x}").height
    ]
    assert broken == ([] if day is None else [day])


def test_a_break_fails_the_vintage_keeps_its_rows_and_halts_the_program(halted) -> None:
    root, base, fvid = halted
    ledger = read_table(location(root, FILE_VINTAGE))
    (row,) = ledger.filter(pl.col("file_vintage_id") == fvid).to_dicts()
    assert (row["parse_state"], row["parse_error"]) == ("failed", "n6_prev_value_chain")
    assert row["release_event_id"] == R1.release_event_id
    assert scan_log(root).filter(pl.col("file_vintage_id") == fvid).collect().height == 1
    (finding,) = (
        read_findings(root, "ces")
        .filter(pl.col("rule_id") == "n6_prev_value_chain")
        .rows(named=True)
    )
    assert (finding["severity"], finding["stage"], finding["state"]) == (
        "block",
        "post-commit",
        "open",
    )
    assert finding["detail"].startswith(
        "1 revised rows carry a prev_value that is not the value of the preceding row in their "
        f"chain: {A} value 2026-08-12 M08"
    )
    second = derive_vintage(Path(root), base, _revise("213.5"), observed_at=T2)
    with pytest.raises(ProgramHalted, match="ces is halted"):
        commit(root, diff_vintage(root, second, R2))
    jolts = by_key(read_table(location(root, FILE_VINTAGE)).to_dicts(), "jolts/jt.data.1.AllItems")
    other = commit(root, diff_vintage(root, jolts, ReleaseEvent("jolts", "seed", T0, "seed")))
    assert other.parse_state == "parsed"  # the halt is the program's alone


def test_an_acknowledged_finding_still_halts_and_a_resolved_one_does_not(halted) -> None:
    root, base, _ = halted
    (finding_id,) = read_findings(root, "ces")["finding_id"]
    acknowledge(root, finding_id, "the tampered prev_value is known")
    with pytest.raises(ProgramHalted):
        check_halt(root, "ces")
    resolve(root, finding_id, "the tampered prev_value is accepted")
    check_halt(root, "ces")
    second = derive_vintage(Path(root), base, _revise("213.5"), observed_at=T2)
    assert commit(root, diff_vintage(root, second, R2)).parse_state == "parsed"


def test_n6s_way_out_resolve_then_reparse_and_a_later_break_halts_again(tmp_path, monkeypatch):
    """Merge stage S2.2b C10, through the routine: a break halts; `acknowledge` keeps the halt;
    `resolve` lifts it; the replay marks the vintage `parsed`; a later break halts again."""
    root = str(tmp_path)
    base = by_key(seeded_store(tmp_path), CES)
    assert parse(root, "ces", "pending").exit_code == 0  # the seed
    first = derive_vintage(tmp_path, base, _revise("212.0"), observed_at=T1)
    second = derive_vintage(tmp_path, base, _revise("213.5"), observed_at=T2)
    real = driver.diff_vintage

    def tampered(root: str, vintage: dict, event: ReleaseEvent):  # a break in each new print
        diff = real(root, vintage, event)
        return replace(diff, rows=diff.rows.with_columns(prev_value=pl.lit(1.0)))

    monkeypatch.setattr(driver, "diff_vintage", tampered)
    run = parse(root, "ces", first["file_vintage_id"])
    assert [o.outcome for o in run.outcomes] == ["failed"]
    (finding_id,) = read_findings(root, "ces")["finding_id"]
    monkeypatch.undo()
    acknowledge(root, finding_id, "the break is known")
    assert parse(root, "ces", first["file_vintage_id"]).stop == "halted"
    resolve(root, finding_id, "the break is accepted; its rows stay in the log")
    replay = parse(root, "ces", first["file_vintage_id"])
    assert [o.outcome for o in replay.outcomes] == ["parsed"]
    assert read_findings(root, "ces")[["finding_id", "state"]].rows() == [(finding_id, "resolved")]
    monkeypatch.setattr(driver, "diff_vintage", tampered)
    later = parse(root, "ces", "pending")
    assert [(o.file_vintage_id, o.outcome) for o in later.outcomes] == [
        (second["file_vintage_id"], "failed")
    ]
    with pytest.raises(ProgramHalted):  # a new finding, open
        check_halt(root, "ces")
