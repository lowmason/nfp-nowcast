"""The live root after S2.2c's seed commit (merge stage S2.2c; S2.2b spec, C18 and Handoff).

Marked `real_store`: each test reads the root `NFP_STORE_URI` names, and writes nothing. In a
development checkout that is the dev store, a clone of the live root that
the dev-store refresh script recreates (ADR 0001): refresh it first. Each test skips until the
root holds `ledger/release_event`, which S2.2c's seed commit creates (`seeded_live_root`; M13 as
amended at merge stage S2.1). The two counter tests read every live row of `store/observation`,
one program at a time on Polars' streaming engine, and the `as_of` test reads CES's seed, so
those three are also `slow`.

No test pins a JOLTS state-family value. The state rule is plan 30's Task 11's
(`native.footprint.JOLTS_STATE_RULE`), and the state counters the seed wrote under it are
permanent, so each check holds under either rule in `STATE_RULES`.

`test_no_calendar_vintage_is_pending_or_reached_the_store` holds once the moved runner's first
`calendar refresh` has marked the `_calendar` vintages the runner at `b50a254` captured. Against
the live root itself, run the module outside the daily cycle's 10:45–11:30 ET window: a cycle
writes several tables in turn.
"""

from datetime import timedelta

import polars as pl
import pytest
from bls_stats.capture.artifacts import CALENDAR_PROGRAM
from bls_stats.capture.layout import FILE_VINTAGE, SERIES_CATALOG_VINTAGE, location
from bls_stats.capture.ledger import read_table
from bls_stats.findings.ledger import read_findings
from bls_stats.native.bind import REVISIONS_CSV_KEY, seed_of
from bls_stats.native.commit import check_halt
from bls_stats.native.counters import counters
from bls_stats.native.events import ReleaseEvent, release_events
from bls_stats.native.footprint import FAMILY, STATE_RULES, terminal
from bls_stats.native.reads import as_of
from bls_stats.native.tables import scan_log, scan_state
from bls_stats.registry import REGISTRY
from native_doubles import seeded_live_root
from seed_doubles import PLAN_25_SIZES, PLAN_25_T0, RUN, SEED_RELEASES

N6 = "n6_prev_value_chain"
LIVE = ("observed", "seed")
"""The provenances a live commit writes; S3's `reconstructed` rows are not live."""
DECLARED = {program: ref_date for program, _, _, ref_date in SEED_RELEASES}
"""Each seed's declared `t_max`, as a `ref_date`: its program's latest release at or before `T₀`."""


def _seed_event(root: str, program: str) -> ReleaseEvent:
    """The program's one `seed` event, as stored."""
    seeds = release_events(root, program).filter(pl.col("release_kind") == "seed")
    assert seeds.height == 1, (program, seeds.height)
    return ReleaseEvent.from_row(seeds.row(0, named=True))


@pytest.mark.real_store
def test_each_program_has_one_seed_event_at_plan_25s_t0() -> None:
    """`backfill` put one `seed` event per program, at plan 25's `T₀` (S2.2b C5; #12), with the
    `t_max` the calendar declares and no footprint (S2.3 C2, C4)."""
    root = seeded_live_root()
    for program in REGISTRY:
        event, seed = _seed_event(root, program), seed_of(root, program)
        assert seed.run_id == RUN, program
        assert event.release_event_id == seed.event.release_event_id, program
        assert (event.knowledge_time, event.first_observed_at) == (PLAN_25_T0[program],) * 2
        assert (event.knowledge_time_source, event.knowledge_time_flags) == ("seed", ()), program
        assert (event.scheduled_at, event.geography_family) == (None, seed.event.geography_family)
        assert event.t_max_ref_date == DECLARED[program], program
        assert (event.expected_footprint, event.observed_footprint) == (None, None), program


@pytest.mark.real_store
def test_the_seed_commit_took_plan_25s_83_vintages() -> None:
    """82 seed vintages are `parsed` under their program's seed event, and the revisions CSV is
    `skipped` with no event (P2)."""
    root = seeded_live_root()
    vintages = read_table(location(root, FILE_VINTAGE))
    sizes = {}
    for program in REGISTRY:
        seed = seed_of(root, program)
        members = vintages.filter(pl.col("file_vintage_id").is_in(list(seed.members)))
        bound = members.filter(pl.col("artifact_key") != REVISIONS_CSV_KEY)
        assert set(bound["parse_state"]) == {"parsed"}, (program, bound["parse_state"].to_list())
        assert set(bound["release_event_id"]) == {seed.event.release_event_id}, program
        csv = members.filter(pl.col("artifact_key") == REVISIONS_CSV_KEY)
        expected = [("skipped", None)] if program == "qcew" else []
        assert csv.select("parse_state", "release_event_id").rows() == expected, program
        sizes[program] = members.height
    assert sizes == PLAN_25_SIZES and sum(sizes.values()) == 83


@pytest.mark.real_store
def test_no_calendar_vintage_is_pending_or_reached_the_store() -> None:
    """`calendar refresh` marked every `_calendar` vintage, with no event, and none wrote a
    `store/` row (S1.3b spec, Handoff; S2.2b C7)."""
    root = seeded_live_root()
    vintages = read_table(location(root, FILE_VINTAGE))
    calendar = vintages.filter(pl.col("program") == CALENDAR_PROGRAM)
    pending = calendar.filter(pl.col("parse_state") == "pending")
    assert calendar.height
    assert pending.is_empty(), pending.select("artifact_key", "sequence").rows()
    assert calendar["release_event_id"].null_count() == calendar.height
    ids = calendar["file_vintage_id"].to_list()
    written = (pl.col("program") == CALENDAR_PROGRAM) | pl.col("file_vintage_id").is_in(ids)
    catalogs = pl.scan_delta(location(root, SERIES_CATALOG_VINTAGE))
    for table in (scan_log(root), scan_state(root), catalogs):
        assert table.filter(written).select(pl.len()).collect().item() == 0


@pytest.mark.real_store
def test_no_n6_finding_holds_a_program() -> None:
    """N6 passed after each commit: no `n6_prev_value_chain` finding is held in a state but
    `resolved`, so `check_halt` refuses no program (S2.2 C9; S2.2b C10)."""
    root = seeded_live_root()
    findings = read_findings(root)
    holding = findings.filter((pl.col("rule_id") == N6) & (pl.col("state") != "resolved"))
    assert holding.is_empty(), holding.select("program", "file_vintage_id", "state").rows()
    for program in REGISTRY:
        check_halt(root, program)  # raises ProgramHalted


@pytest.mark.real_store
@pytest.mark.slow
def test_the_seed_rows_carry_the_seed_events_counters() -> None:
    """Each seed row is a `first_print` at `T₀` with `benchmark` 0 and the `revision` its seed
    event's declared `t_max` gives under one state rule (S2.3 C5); no live row precedes `T₀`."""
    root = seeded_live_root()
    for program in REGISTRY:
        event, t0 = _seed_event(root, program), PLAN_25_T0[program]
        log = scan_log(root).filter(pl.col("program") == program)
        expected = {rule: counters(event, [], state_rule=rule).revision for rule in STATE_RULES}
        checked = (
            log.filter(pl.col("release_event_id") == event.release_event_id)
            .select(
                rows=pl.len(),
                seed=(pl.col("provenance") == "seed").all(),
                at_t0=(pl.col("knowledge_time") == t0).all(),
                first=(pl.col("change_kind") == "first_print").all(),
                benchmark=pl.col("benchmark").eq_missing(0).all(),
                **{rule: pl.col("revision").eq_missing(e).all() for rule, e in expected.items()},
            )
            .collect(engine="streaming")
            .row(0, named=True)
        )
        assert checked["rows"], program
        assert all(checked[name] for name in ("seed", "at_t0", "first", "benchmark")), checked
        assert any(checked[rule] for rule in STATE_RULES), (program, checked)
        earlier = log.filter(pl.col("provenance").is_in(LIVE) & (pl.col("knowledge_time") < t0))
        assert earlier.select(pl.len()).collect(engine="streaming").item() == 0, program


@pytest.mark.real_store
@pytest.mark.slow
def test_every_live_rows_counters_lie_within_its_programs_reach() -> None:
    """Req 13's counters on every `observed` and `seed` row (S2.3 C5): both set; `revision` from
    0 to the cell's terminal revision under either state rule; `benchmark` from 0 to the number
    of the program's `routine` events that carry `benchmark`."""
    root = seeded_live_root()
    for program in REGISTRY:
        carried = pl.col("secondary_kinds").list.contains("benchmark")
        events = release_events(root, program)
        annual = events.filter((pl.col("release_kind") == "routine") & carried).height
        cells = (
            scan_log(root)
            .filter((pl.col("program") == program) & pl.col("provenance").is_in(LIVE))
            .group_by(family=FAMILY, quarter=(pl.col("ref_date").dt.month() - 1) // 3 + 1)
            .agg(
                unset=pl.col("revision").null_count() + pl.col("benchmark").null_count(),
                low=pl.min_horizontal(pl.col("revision").min(), pl.col("benchmark").min()),
                revision=pl.col("revision").max(),
                benchmark=pl.col("benchmark").max(),
            )
            .collect(engine="streaming")
        )
        assert cells.height, program
        for cell in cells.iter_rows(named=True):
            period = (2000, cell["quarter"])  # only QCEW's terminal revision reads the quarter
            reach = max(
                terminal(program, cell["family"], period, state_rule=rule) for rule in STATE_RULES
            )
            assert (cell["unset"], cell["low"] >= 0) == (0, True), (program, cell)
            assert cell["revision"] <= reach and cell["benchmark"] <= annual, (program, cell)


@pytest.mark.real_store
@pytest.mark.slow
def test_ces_as_of_t0_reads_the_seed() -> None:
    """`as_of` at CES's `T₀` is the seed's rows, and just before it no live row (Req 14; P3).

    CES only: a four-program `as_of` run, dominated by QCEW's 30.6M seed rows, peaked at
    10.2 GiB on S2.2b's rehearsal clone, and CES alone at 0.51 GiB."""
    root = seeded_live_root()
    event, t0 = _seed_event(root, "ces"), PLAN_25_T0["ces"]
    live = pl.col("provenance") != "reconstructed"
    known = as_of(root, t0, "ces").filter(live).group_by("release_event_id").len().collect()
    seeded = scan_log(root).filter(
        (pl.col("program") == "ces") & (pl.col("release_event_id") == event.release_event_id)
    )
    assert known.rows() == [(event.release_event_id, seeded.select(pl.len()).collect().item())]
    before = as_of(root, t0 - timedelta(microseconds=1), "ces").filter(live)
    assert before.select(pl.len()).collect().item() == 0
