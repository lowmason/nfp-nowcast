"""The QCEW native parse (BLS Reqs 3–5; merge stage S2.1), over the archived fixtures.

The cuts keep the nation, DC, Puerto Rico and one county, so the keep-set's geography is
exercised both ways, and every all-nines code and `1029` at every level (`archive_fixtures`).
"""

import polars as pl
import pytest
from bls_stats.engines.qcew import BY_SIZE_SPELLINGS, read_zip_csv
from bls_stats.native.qcew import parse_qcew, scope
from bls_stats.native.tags import TAGS, tag_table
from native_doubles import ARCHIVE

SINGLEFILE = ARCHIVE / "qcew" / "2025_qtrly_singlefile.zip"
BY_SIZE = ARCHIVE / "qcew" / "2025_q1_by_size.zip"
KEPT = {SINGLEFILE: 340, BY_SIZE: 639}


def test_both_files_read_to_the_singlefile_columns() -> None:
    singlefile, by_size = read_zip_csv(SINGLEFILE), read_zip_csv(BY_SIZE)
    assert by_size.columns == singlefile.columns
    assert set(BY_SIZE_SPELLINGS.values()) <= set(by_size.columns)
    assert not [column for column in by_size.columns if column.endswith("_title")]


def _levels(first: int, last: int) -> set[str]:
    return {str(level) for level in range(first, last + 1)}


def test_the_keep_set_is_each_level_at_its_geography() -> None:
    assert set(read_zip_csv(SINGLEFILE)["area_fips"]) == {"US000", "11000", "72000", "01001"}
    expected = {
        SINGLEFILE: (_levels(10, 16), _levels(50, 56)),
        BY_SIZE: (_levels(21, 26), {"61", "62", "64"}),  # the cut holds no DC row at 63
    }
    for path, (national, state) in expected.items():
        pairs = set(parse_qcew(path).select("agglvl_code", "area_fips").unique().rows())
        assert pairs == {(n, "US000") for n in national} | {(s, "11000") for s in state}


@pytest.mark.parametrize("path", [SINGLEFILE, BY_SIZE], ids=["singlefile", "by_size"])
def test_every_kept_row_carries_non_null_tags(path) -> None:
    rows = parse_qcew(path)
    assert rows.height == KEPT[path]
    assert rows.select(pl.col(TAGS).null_count()).row(0) == (0,) * len(TAGS)
    assert set(rows.schema.values()) == {pl.String}


def test_every_unclassified_code_the_keep_set_reaches_is_in_the_override_table() -> None:
    overrides = set(tag_table("qcew_industry")["industry_code"])
    for path in (SINGLEFILE, BY_SIZE):
        codes = set(read_zip_csv(path, keep=scope())["industry_code"])
        chain = {code for code in codes if set(code) == {"9"} or code == "1029"}
        assert chain and chain <= overrides
        rows = parse_qcew(path).filter(pl.col("industry_code").is_in(sorted(chain)))
        assert set(rows["industry_type"]) == {"unclassified"}


def test_industry_10_is_total_at_every_own_code() -> None:
    total = parse_qcew(SINGLEFILE).filter(pl.col("industry_code") == "10")
    assert set(total["own_code"]) == {"0", "1", "2", "3", "5"}
    assert set(total["industry_type"]) == {"total"}


def test_the_size_pair_comes_from_size_code() -> None:
    singlefile = parse_qcew(SINGLEFILE).select("size_class_type", "size_class_code").unique()
    assert singlefile.rows() == [("all", "00")]
    by_size = parse_qcew(BY_SIZE)
    assert set(by_size["size_class_type"]) == {"qcew_establishment"}
    assert set(by_size["size_class_code"]) == {str(code) for code in range(1, 10)}
    assert by_size["size_class_code"].equals(by_size["size_code"], check_names=False)


def test_the_logging_consumers_cells_are_kept_at_levels_16_and_26() -> None:
    levels = {
        level
        for path in (SINGLEFILE, BY_SIZE)
        for level in parse_qcew(path).filter(pl.col("industry_code") == "1133")["agglvl_code"]
    }
    assert levels == {"16", "26"}  # 113310 at 18 and 28 carries the same cells (Req 4)
