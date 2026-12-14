"""The native tag vocabularies and code→tag tables (BLS Reqs 3–5; merge stage S2.1).

Each LABSTAT table is checked against the archived mapping file its `MANIFEST.tsv` row names,
by content hash, and each QCEW table against the BLS titles file vendored beside it.
"""

import csv
import io

import bls_stats.reference as reference
import polars as pl
import pytest
from bls_stats.native import tags
from bls_stats.native.tags import TABLES, TagTableError, state_codes, tag_table
from native_doubles import fixture_entries, mapping_file

NODE_SET = {
    "00000000", "05000000", "06000000", "07000000", "08000000", "10000000", "20000000",
    "30000000", "40000000", "50000000", "55000000", "60000000", "65000000", "70000000",
    "80000000", "90000000", "10113300", "10210000", "31000000", "32000000", "41420000",
    "42000000", "43000000", "44220000", "55520000", "55530000", "60540000", "60550000",
    "60560000", "65610000", "65620000", "70710000", "70720000", "90910000", "90920000",
    "90930000",
}  # fmt: skip
"""Req 19's node set, without `99000000`, which `ce.industry` does not list."""

LABSTAT_SOURCES = {
    "ces_industry": "ces/ce.industry",
    "jolts_industry": "jolts/jt.industry",
    "bed_industry": "bed/bd.industry",
    "jolts_size": "jolts/jt.sizeclass",
    "bed_size": "bed/bd.sizeclass",
    "jolts_region": "jolts/jt.state",
}
TIERS = {
    "total": "total",
    "domain": "domain",
    "supersector": "supersector",
    "sector": "naics sector",
    "subsector": "naics 3-digit",
    "industry_group": "naics 4-digit",
}


def _manifest_row(name: str) -> dict:
    return reference.manifest().filter(pl.col("file") == f"tags/{name}.csv").row(0, named=True)


def _titles(name: str) -> dict[str, str]:
    """A vendored QCEW titles file, code to title."""
    text = reference.read_bytes(f"sources/{name}").decode("ascii")
    return dict(list(csv.reader(io.StringIO(text)))[1:])


@pytest.mark.parametrize("name", sorted(TABLES))
def test_every_tag_table_loads_inside_the_closed_vocabularies(name: str) -> None:
    table = tag_table(name)
    assert table.height > 0
    assert table[TABLES[name]].n_unique() == table.height


@pytest.mark.parametrize(
    ("rows", "match"),
    [
        ({"industry_code": ["10", "10"], "industry_type": ["total", "total"]}, "repeats"),
        ({"industry_code": ["10"], "industry_type": ["nation"]}, "outside its vocabulary"),
        ({"industry_code": ["10"], "industry_type": [None]}, "outside its vocabulary"),
    ],
)
def test_a_bad_tag_table_is_refused(monkeypatch, rows, match) -> None:
    monkeypatch.setattr(tags.reference, "read_csv", lambda name: pl.DataFrame(rows))
    with pytest.raises(TagTableError, match=match):
        tag_table("qcew_industry")


@pytest.mark.parametrize("name", sorted(LABSTAT_SOURCES))
def test_a_labstat_table_cites_the_archived_file_it_was_built_from(name: str) -> None:
    key = LABSTAT_SOURCES[name]
    (row,) = [e["row"] for e in fixture_entries() if e["row"]["artifact_key"] == key]
    manifest = _manifest_row(name)
    source = (manifest["source_url"], manifest["source_sha256"])
    assert source == (row["url"], row["content_sha256"])
    assert manifest["retrieved"] == row["first_observed_at"].date().isoformat()


def test_jolts_bed_and_size_tables_list_exactly_their_mapping_files_codes() -> None:
    for name, key in LABSTAT_SOURCES.items():
        if name in {"ces_industry", "jolts_region"}:
            continue
        column = TABLES[name]
        assert tag_table(name)[column].to_list() == mapping_file(key)[column].to_list(), name


def test_the_ces_table_is_req_19s_node_set() -> None:
    table = tag_table("ces_industry")
    assert set(table["industry_code"]) == NODE_SET
    assert NODE_SET <= set(mapping_file("ces/ce.industry")["industry_code"])
    single = table.filter(pl.col("industry_code").is_in(["20000000", "50000000", "80000000"]))
    assert set(single["industry_type"]) == {"supersector"}


def test_the_jolts_composites_are_req_4s_four() -> None:
    table = tag_table("jolts_industry")
    composites = table.filter("composite")
    assert composites.select("industry_code", "industry_type").rows() == [
        ("480099", "sector"),
        ("920000", "sector"),
        ("923000", "subsector"),
        ("929000", "subsector"),
    ]
    exact = table.filter(pl.col("industry_code").is_in(["110099", "510099", "540099"]))
    assert set(exact["industry_type"]) == {"supersector"}


def test_the_bed_notes_record_v7_and_v9() -> None:
    notes = dict(tag_table("bed_industry").select("industry_code", "note").rows())
    assert "V7" in notes["200000"]
    assert "V9" in notes["300519"] and "unconfirmed" in notes["300519"]
    assert tag_table("bed_industry").filter(pl.col("industry_type") == "unclassified").is_empty()


def test_the_jolts_regions_are_census_regions() -> None:
    names = dict(mapping_file("jolts/jt.state").select("state_code", "state_text").rows())
    census = dict(reference.census_states().select("region_name", "region_code").unique().rows())
    for code, region in tag_table("jolts_region").rows():
        assert census[names[code].removesuffix(" region")] == region  # "Northeast region"


def test_the_qcew_levels_agree_with_bls_agglevel_titles() -> None:
    titles = _titles("qcew_agglevel_titles.csv")
    for level in tag_table("qcew_agglvl").iter_rows(named=True):
        title = titles[level["agglvl_code"]].lower()
        assert title.startswith(level["geographic_type"]), level
        assert TIERS[level["industry_type"]] in title, level
        by_size = "by establishment size class" in title
        assert level["own_codes"] == ("5" if by_size else "0" if "covered" in title else "1 2 3 5")


def test_the_qcew_size_table_is_bls_size_titles() -> None:
    table = tag_table("qcew_size")
    assert table["size_code"].to_list() == list(_titles("qcew_size_titles.csv"))
    assert table.row(0) == ("0", "all", "00")
    assert set(table["size_class_type"][1:]) == {"qcew_establishment"}


def test_the_unclassified_overrides_are_the_chain_the_keep_set_reaches() -> None:
    table = tag_table("qcew_industry")
    assert table.select("industry_code", "industry_type").rows() == [
        ("1029", "unclassified"),
        ("99", "unclassified"),
        ("999", "unclassified"),
        ("9999", "unclassified"),
    ]


def test_the_state_codes_are_the_fifty_states_and_dc() -> None:
    codes = state_codes()
    assert len(codes) == 51
    assert "11" in codes and "72" not in codes and "78" not in codes
