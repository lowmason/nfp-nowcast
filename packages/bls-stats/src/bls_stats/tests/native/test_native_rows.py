"""Typed native rows and the row checks (merge stage S2.2 C5, C6), over the archived fixtures."""

from dataclasses import replace
from datetime import UTC, date, datetime
from typing import Any

import polars as pl
import pytest
from bls_stats.capture.ledger import polars_schema
from bls_stats.native.events import ReleaseEvent
from bls_stats.native.parse import native_parser, parse_vintage
from bls_stats.native.rows import (
    QCEW_MEASURES,
    closed_vocabulary_keys,
    key_uniqueness,
    n1_knowledge_time_source,
    null_rate,
    per_period,
    restamp,
    row_count_band,
    temporal_order,
    type_rows,
)
from bls_stats.native.tables import OBSERVATION_COLUMNS, STATE_KEY, TYPED_COLUMNS
from native_doubles import archived_store

SEED = ReleaseEvent("ces", "seed", datetime(2026, 9, 23, 22, 46, 59, tzinfo=UTC), "seed")
ROUTINE = ReleaseEvent("ces", "routine", datetime(2026, 10, 2, 12, 30, tzinfo=UTC), "scheduled")


@pytest.fixture(scope="module")
def parsed(tmp_path_factory) -> dict[str, tuple[dict[str, Any], pl.DataFrame]]:
    """Each data fixture's `file_vintage` row and parsed rows, by artifact key."""
    root = tmp_path_factory.mktemp("archive")
    rows = [row for row in archived_store(root) if native_parser(row) is not None]
    return {row["artifact_key"]: (row, parse_vintage(str(root), row).rows) for row in rows}


def _typed(parsed, key: str) -> tuple[dict[str, Any], pl.DataFrame]:
    vintage, rows = parsed[key]
    return vintage, type_rows(rows, vintage["program"])


def test_every_fixture_types_to_the_logs_columns_sorted_by_the_key(parsed) -> None:
    declared = polars_schema(OBSERVATION_COLUMNS)
    for key in parsed:
        _, typed = _typed(parsed, key)
        assert typed.columns == list(TYPED_COLUMNS), key
        assert typed.schema == pl.Schema({name: declared[name] for name in TYPED_COLUMNS}), key
        assert typed.equals(typed.sort(STATE_KEY)), key
        assert typed.select(pl.col(STATE_KEY).null_count()).row(0) == (0,) * len(STATE_KEY), key
        assert not typed.select(STATE_KEY).is_duplicated().any(), key


def test_the_annual_periods_are_dropped(parsed) -> None:
    vintage, rows = parsed["ces/ce.data.0.AllCESSeries"]
    annual = rows.filter(pl.col("period") == "M13").height
    typed = type_rows(rows, "ces")
    assert annual and typed.height == rows.height - annual
    assert set(typed["period_code"]) == {"M07", "M08"}
    vintage, rows = parsed["bed/bd.data.1.AllItems"]
    retimed = rows.with_columns(
        period=pl.when(pl.int_range(pl.len()) == 0)
        .then(pl.lit("Q05"))
        .when(pl.int_range(pl.len()) == 1)
        .then(pl.lit("A01"))
        .otherwise(pl.col("period"))
    )
    assert type_rows(retimed, "bed").height == rows.height - 2


def test_a_labstat_dash_is_a_suppressed_null_and_a_stray_token_a_plain_null(parsed) -> None:
    _, typed = _typed(parsed, "bed/bd.data.1.AllItems")
    dashes = typed.filter(pl.col("suppressed"))
    assert dashes.height == 68  # the fixture's `-` values
    assert dashes["value"].null_count() == 68
    assert set(dashes["footnote_codes"]) <= {"", "1"}  # footnotes kept as published
    vintage, rows = parsed["ces/ce.data.0.AllCESSeries"]
    first = (
        rows.filter(pl.col("period") != "M13").head(2).with_columns(value=pl.Series(["-", "12x"]))
    )
    stray = type_rows(first, "ces")
    typed = {
        (r["unit_key"], r["period_code"]): (r["value"], r["suppressed"]) for r in stray.to_dicts()
    }
    dash, token = first.select("series_id", "period").rows()
    assert typed == {dash: (None, True), token: (None, False)}
    assert stray["disclosure_code"].to_list() == [None, None]


def test_a_qcew_row_melts_into_its_eight_level_measures(parsed) -> None:
    for key in ("qcew/2025_qtrly_singlefile.zip", "qcew/2025_q1_by_size.zip"):
        vintage, rows = parsed[key]
        typed = type_rows(rows, "qcew")
        assert typed.height == rows.height * 8
        assert set(typed["measure_code"]) == set(QCEW_MEASURES)
        assert not [c for c in typed.columns if c.startswith(("lq_", "oty_"))]
        assert typed["footnote_codes"].null_count() == typed.height
        assert set(typed["seasonality"]) == {"U"}


def test_qcew_disclosure_n_is_suppressed_and_blank_and_dash_keep_their_number(parsed) -> None:
    _, rows = parsed["qcew/2025_qtrly_singlefile.zip"]
    typed = type_rows(rows, "qcew")
    withheld = typed.filter(pl.col("disclosure_code") == "N")
    assert withheld.height == 73 * 8
    assert withheld["suppressed"].all() and withheld["value"].null_count() == withheld.height
    published = typed.filter(pl.col("disclosure_code") == "")
    assert not published["suppressed"].any() and published["value"].null_count() == 0
    dash = type_rows(rows.head(1).with_columns(disclosure_code=pl.lit("-")), "qcew")
    assert dash["disclosure_code"].to_list() == ["-"] * 8
    assert not dash["suppressed"].any() and dash["value"].null_count() == 0


def test_unit_key_period_code_and_ref_date_follow_each_program(parsed) -> None:
    expected = {
        "ces/ce.data.0.AllCESSeries": ("CES0500000017", "M07", date(2026, 7, 12)),
        "jolts/jt.data.1.AllItems": (None, "M06", date(2026, 6, 30)),  # the last business day
        "bed/bd.data.1.AllItems": (None, "Q03", date(2025, 9, 12)),
        "qcew/2025_qtrly_singlefile.zip": ("US000|0|10|10|0", "Q01", date(2025, 3, 12)),
        "qcew/2025_q1_by_size.zip": (None, "Q01", date(2025, 3, 12)),
    }
    for key, (unit_key, period_code, day) in expected.items():
        _, typed = _typed(parsed, key)
        row = typed.filter(
            (pl.col("period_code") == period_code) & (pl.col("ref_date") == day)
        ).row(0, named=True)
        assert row["ref_year"] == day.year, key
        if unit_key is not None:
            assert typed.filter(pl.col("unit_key") == unit_key).height, key
        if typed["program"][0] != "qcew":
            assert typed["unit_key"].equals(typed["series_id"], check_names=False), key


def test_a_period_typing_cannot_date_leaves_a_null_ref_date_that_blocks(parsed) -> None:
    vintage, rows = parsed["ces/ce.data.0.AllCESSeries"]
    broken = rows.filter(pl.col("period") != "M13").head(3).with_columns(period=pl.lit("M14"))
    typed = type_rows(broken, "ces")
    assert typed["ref_date"].null_count() == 3
    (finding,) = closed_vocabulary_keys(typed, vintage, SEED)
    assert (finding.rule_id, finding.subject) == ("closed_vocabulary", "null ref_date")
    assert finding.detail.startswith("3 rows carry a null ref_date")


def test_a_null_key_column_blocks_once_per_column(parsed) -> None:
    vintage, typed = _typed(parsed, "jolts/jt.data.1.AllItems")
    broken = typed.with_columns(
        unit_key=pl.when(pl.int_range(pl.len()) < 2).then(None).otherwise(pl.col("unit_key")),
        period_code=pl.when(pl.int_range(pl.len()) == 5).then(None).otherwise("period_code"),
    )
    findings = closed_vocabulary_keys(broken, vintage, SEED)
    assert [f.subject for f in findings] == ["null unit_key", "null period_code"]
    assert {f.stage for f in findings} == {"native commit"}
    assert closed_vocabulary_keys(typed, vintage, SEED) == []


def test_key_uniqueness_raises_one_finding_for_repeats_and_held_keys(parsed) -> None:
    vintage, typed = _typed(parsed, "ces/ce.data.0.AllCESSeries")
    assert key_uniqueness(typed, vintage, SEED, held=typed.head(0)) == []
    repeated = pl.concat([typed, typed.head(2)])
    (finding,) = key_uniqueness(repeated, vintage, SEED, held=typed.slice(10, 3))
    assert finding.subject == "keys"
    assert "4 rows repeat a key" in finding.detail
    assert (
        "3 rows to write carry a key the log holds at 2026-09-23T22:46:59+00:00" in finding.detail
    )
    # only the rows a commit writes can collide with the log
    written = typed.slice(11, 5)
    (finding,) = key_uniqueness(typed, vintage, SEED, written=written, held=typed.slice(10, 3))
    assert finding.detail.startswith("2 rows to write carry a key the log holds")
    assert key_uniqueness(typed, vintage, SEED, written=typed.head(0), held=typed) == []


def test_temporal_order_ends_a_period_at_the_end_of_its_new_york_day(parsed) -> None:
    vintage, typed = _typed(parsed, "ces/ce.data.0.AllCESSeries")
    august = typed.filter(pl.col("period_code") == "M08")
    late = {**vintage, "first_observed_at": datetime(2026, 9, 1, 3, 59, tzinfo=UTC)}
    (finding,) = temporal_order(august, late, ROUTINE)  # 23:59 on 31 August in New York
    assert finding.rule_id == "temporal_order" and finding.detail.startswith(
        f"{august.height} rows"
    )
    on_time = {**vintage, "first_observed_at": datetime(2026, 9, 1, 4, 0, tzinfo=UTC)}
    assert temporal_order(august, on_time, ROUTINE) == []


@pytest.mark.parametrize(
    ("event", "provenance", "blocks"),
    [
        (SEED, "seed", False),
        (ROUTINE, "observed", False),
        (replace(ROUTINE, knowledge_time_source="observed"), "observed", False),
        (
            ReleaseEvent("ces", "archive", SEED.knowledge_time, "full_data_schedule"),
            "reconstructed",
            False,
        ),
        (replace(SEED, knowledge_time_source="scheduled"), "seed", True),
        (replace(ROUTINE, knowledge_time_source="seed"), "observed", True),
        (ReleaseEvent("ces", "archive", SEED.knowledge_time, "observed"), "reconstructed", True),
        (SEED, "observed", True),
        (ReleaseEvent("ces", "announcement", SEED.knowledge_time, "scheduled"), "observed", True),
    ],
)
def test_n1_blocks_a_kind_source_and_provenance_that_disagree(parsed, event, provenance, blocks):
    vintage, _ = parsed["ces/ce.data.0.AllCESSeries"]
    findings = n1_knowledge_time_source(vintage, event, provenance)
    assert [f.rule_id for f in findings] == (["n1_knowledge_time_source"] if blocks else [])


def test_the_band_warns_outside_twenty_percent_on_a_routine_commit_only(parsed) -> None:
    vintage, typed = _typed(parsed, "bed/bd.data.1.AllItems")
    cells = per_period(typed, "cells")
    live = per_period(typed, "live")
    assert row_count_band(cells, live, vintage, ROUTINE) == []
    shrunk = per_period(typed.filter(pl.col("period_code") == "Q03").head(1500), "cells")
    (finding,) = row_count_band(shrunk, live, vintage, ROUTINE)  # only Q03 is carried by both
    assert finding.subject == "row-count band" and "over the 1 periods" in finding.detail
    assert row_count_band(shrunk, live, vintage, SEED) == []  # the band is not a seed's
    assert row_count_band(shrunk, live.head(0), vintage, ROUTINE) == []  # no live cells
    within = per_period(typed.head(int(typed.height * 0.85)), "cells")
    assert row_count_band(within, live, vintage, ROUTINE) == []


def test_the_null_rate_leaves_suppressed_cells_out(parsed) -> None:
    vintage, typed = _typed(parsed, "bed/bd.data.1.AllItems")
    assert null_rate(typed, vintage, SEED) == []  # 68 suppressed nulls of 4,222 cells

    def blanked(n: int) -> pl.DataFrame:
        """`typed` with the value of its first `n` unsuppressed cells nulled."""
        unsuppressed = ~pl.col("suppressed")
        chosen = unsuppressed & (unsuppressed.cum_sum() <= n)
        return typed.with_columns(value=pl.when(chosen).then(None).otherwise(pl.col("value")))

    (finding,) = null_rate(blanked(212), vintage, SEED)  # 5.02%
    assert finding.subject == "null rate" and finding.rule_id == "row_count_band"
    assert finding.detail.startswith("212 of 4222 cells")
    assert null_rate(blanked(211), vintage, SEED) == []  # 4.998%


def test_restamped_findings_carry_the_event_and_keep_their_ids(parsed) -> None:
    vintage, typed = _typed(parsed, "jolts/jt.data.1.AllItems")
    raised = closed_vocabulary_keys(
        typed.with_columns(unit_key=pl.lit(None, pl.String)), vintage, SEED
    )
    unstamped = [replace(f, release_event_id=None) for f in raised]
    stamped = restamp(unstamped, ROUTINE)
    assert {f.release_event_id for f in stamped} == {ROUTINE.release_event_id}
    assert [f.finding_id for f in stamped] == [f.finding_id for f in restamp(unstamped, ROUTINE)]
    assert stamped[0].finding_id != raised[0].finding_id  # the event is part of the id
