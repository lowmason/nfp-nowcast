"""`store/series_catalog_vintage` and `commit_catalog` (merge stage S2.2 C4).

The real catalogs' headers are scanned read-only on the live root (merge stage S2.2b C18).
"""

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import polars as pl
import pytest
from bls_stats.capture.archive import open_vintage
from bls_stats.capture.layout import FILE_VINTAGE, SERIES_CATALOG_VINTAGE, location
from bls_stats.capture.ledger import polars_schema, read_table
from bls_stats.findings.ledger import record
from bls_stats.native.catalog import (
    CATALOG_COLUMNS,
    CATALOG_PROGRAMS,
    CatalogError,
    catalog_keys,
    commit_catalog,
    read_catalog,
)
from bls_stats.native.commit import ProgramHalted
from bls_stats.native.events import EventError, ReleaseEvent, release_events
from bls_stats.native.rows import make_finding
from deltalake import DeltaTable
from native_doubles import archived_store, live_root
from store_doubles import by_key, derive_vintage

T0 = datetime(2026, 9, 23, 23, 0, tzinfo=UTC)
T1 = datetime(2026, 10, 2, 12, 30, tzinfo=UTC)
JOLTS = ReleaseEvent("jolts", "seed", T0, "seed")


def _vintage_row(root: str, file_vintage_id: str) -> dict[str, Any]:
    ledger = read_table(location(root, FILE_VINTAGE))
    (row,) = ledger.filter(pl.col("file_vintage_id") == file_vintage_id).to_dicts()
    return row


def _catalog(root: str) -> pl.DataFrame:
    return pl.read_delta(location(root, SERIES_CATALOG_VINTAGE)).select(
        name for name, _, _ in CATALOG_COLUMNS
    )


@pytest.fixture
def fixtures(tmp_path) -> tuple[str, list[dict[str, Any]]]:
    """A fixture store's root, and its `file_vintage` rows."""
    return str(tmp_path), archived_store(tmp_path)


def test_each_program_names_its_series_file_then_its_mapping_files() -> None:
    assert catalog_keys("jolts")[:2] == ("jolts/jt.series", "jolts/jt.area")
    assert len(catalog_keys("ces")) == 7 and len(catalog_keys("bed")) == 14


def test_a_mapping_file_is_written_long_and_the_vintage_parsed(fixtures) -> None:
    root, rows = fixtures
    vintage = by_key(rows, "jolts/jt.state")
    outcome = commit_catalog(root, vintage, JOLTS)
    assert (outcome.parse_state, outcome.replayed) == ("parsed", False)
    assert outcome.written == {"series_catalog_vintage": 56 * 5}
    table = _catalog(root)
    assert table.schema == polars_schema(CATALOG_COLUMNS)
    assert DeltaTable(location(root, SERIES_CATALOG_VINTAGE)).metadata().partition_columns == [
        "program"
    ]
    first = table.filter(pl.col("record_number") == 2).select("record_key", "field", "value")
    assert first.rows() == [
        ("00", "state_code", "00"),
        ("00", "state_text", "Total US"),
        ("00", "display_level", "0"),
        ("00", "selectable", "T"),
        ("00", "sort_sequence", "1"),
    ]
    assert table["record_number"].max() == 57  # 56 records after the header
    assert set(table["file_vintage_id"]) == {vintage["file_vintage_id"]}
    row = _vintage_row(root, vintage["file_vintage_id"])
    assert (row["parse_state"], row["release_event_id"]) == ("parsed", JOLTS.release_event_id)
    assert release_events(root, "jolts")["release_event_id"].to_list() == [JOLTS.release_event_id]


def test_a_series_file_is_keyed_by_its_series_ids_stripped(fixtures) -> None:
    root, rows = fixtures
    commit_catalog(root, by_key(rows, "ces/ce.series"), ReleaseEvent("ces", "seed", T0, "seed"))
    table = _catalog(root)
    assert table.height == 22_049 * 11
    first = table.filter(pl.col("record_number") == 2)
    assert set(first["record_key"]) == {"CES0000000001"}
    assert dict(first.select("field", "value").rows())["series_id"] == "CES0000000001"


def test_a_replay_is_skipped_by_its_transaction(fixtures) -> None:
    root, rows = fixtures
    vintage = by_key(rows, "jolts/jt.state")
    commit_catalog(root, vintage, JOLTS)
    version = DeltaTable(location(root, SERIES_CATALOG_VINTAGE)).version()
    again = commit_catalog(root, vintage, JOLTS)
    assert (again.parse_state, again.replayed, again.written) == ("parsed", True, {})
    assert DeltaTable(location(root, SERIES_CATALOG_VINTAGE)).version() == version
    assert _catalog(root).height == 56 * 5


@pytest.mark.parametrize(
    ("edit", "error"),
    [
        (
            lambda text: text.replace("01\tAlabama", "01\tAlabama\textra", 1),
            "jolts/jt.state: 1 records do not have the header's 5 fields, the first at line 3",
        ),
        (lambda text: text.replace("Alabama", "Alabamá", 1), "jolts/jt.state is not UTF-8"),
        (lambda text: "\r\n" + text, "jolts/jt.state has no header"),
        (
            lambda text: text.replace("state_text", "state_code", 1),
            "jolts/jt.state's header has an empty or repeated name",
        ),
        (
            lambda text: text.replace("state_text", " ", 1),
            "jolts/jt.state's header has an empty or repeated name",
        ),
    ],
)
def test_a_file_that_does_not_read_fails_the_vintage_and_writes_nothing(
    fixtures, edit, error
) -> None:
    root, rows = fixtures
    vintage = derive_vintage(Path(root), by_key(rows, "jolts/jt.state"), edit, observed_at=T1)
    outcome = commit_catalog(root, vintage, JOLTS)
    assert (outcome.parse_state, outcome.written) == ("failed", {})
    row = _vintage_row(root, vintage["file_vintage_id"])
    assert (row["parse_state"], row["release_event_id"]) == ("failed", JOLTS.release_event_id)
    assert row["parse_error"].startswith(error)
    assert not (Path(root) / "store").exists()


def test_a_vintage_or_an_event_it_does_not_take_is_refused_before_opening(fixtures) -> None:
    root, rows = fixtures
    with pytest.raises(CatalogError, match="jolts/jt.data.1.AllItems is not a series or mapping"):
        commit_catalog(root, by_key(rows, "jolts/jt.data.1.AllItems"), JOLTS)
    with pytest.raises(CatalogError, match="qcew/2025_q1_by_size.zip is not"):
        commit_catalog(root, by_key(rows, "qcew/2025_q1_by_size.zip"), JOLTS)
    state = by_key(rows, "jolts/jt.state")
    with pytest.raises(EventError, match="not a jolts 'archive' one"):
        commit_catalog(root, state, ReleaseEvent("jolts", "archive", T0, "archive"))
    with pytest.raises(EventError, match="not a ces 'seed' one"):
        commit_catalog(root, state, ReleaseEvent("ces", "seed", T0, "seed"))
    assert not (Path(root) / "ledger" / "release_event").exists()


def test_a_halted_program_commits_no_catalog(fixtures) -> None:
    root, rows = fixtures
    state = by_key(rows, "jolts/jt.state")
    n6 = make_finding(
        "n6_prev_value_chain",
        state,
        JOLTS,
        subject="prev_value chain",
        detail="injected",
        stage="post-commit",
    )
    record(root, [n6])
    with pytest.raises(ProgramHalted, match="jolts is halted"):
        commit_catalog(root, state, JOLTS)
    assert _vintage_row(root, state["file_vintage_id"])["parse_state"] == "pending"


@pytest.mark.real_store
def test_every_real_catalog_vintage_reads() -> None:
    """C18's catalog check (plan 28's item): each real catalog vintage reads through `read_catalog`."""
    root = live_root()
    ledger = read_table(location(root, FILE_VINTAGE)).filter(
        pl.col("program").is_in(CATALOG_PROGRAMS) & (pl.col("artifact_class") == "observed")
    )
    catalogs = [v for v in ledger.to_dicts() if v["artifact_key"] in catalog_keys(v["program"])]
    assert catalogs
    for vintage in catalogs:
        with open_vintage(root, vintage) as path:
            assert read_catalog(path, vintage).height, vintage["artifact_key"]
