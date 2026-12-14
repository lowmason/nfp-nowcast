"""The LABSTAT native parse (BLS Reqs 3–6; merge stage S2.1), over the archived fixtures.

The `.series` files are copied whole, so the keep-sets and the tag tables are checked against
every series BLS published in them. The data files are cuts, parsed end to end.
"""

import gzip
from pathlib import Path

import polars as pl
import pytest
from bls_stats.native.labstat import (
    DATA_COLUMNS,
    SeriesWidthError,
    decode_series,
    keep_and_tag,
    layout_fields,
    parse_labstat,
)
from bls_stats.native.tags import TAGS, state_codes
from native_doubles import ARCHIVE, mapping_file

BD_SAMPLE = Path(__file__).resolve().parents[1] / "fixtures" / "labstat" / "bd.series.sample.txt"
SERIES = {"ces": "ces/ce.series", "jolts": "jolts/jt.series", "bed": "bed/bd.series"}
DATA = {
    "ces": "ces/ce.data.0.AllCESSeries",
    "jolts": "jolts/jt.data.1.AllItems",
    "bed": "bed/bd.data.1.AllItems",
}
KEPT_SERIES = {"ces": 1227, "jolts": 2060, "bed": 34192}
KEPT_ROWS = {"ces": 190, "jolts": 202, "bed": 4222}


def _tagged_series(program: str) -> pl.DataFrame:
    series = mapping_file(SERIES[program]).select("series_id").lazy()
    return keep_and_tag(decode_series(series, program), program).collect()


def _parsed(program: str, tmp_path: Path) -> pl.DataFrame:
    path = tmp_path / "data"
    path.write_bytes(gzip.decompress((ARCHIVE / f"{DATA[program]}.gz").read_bytes()))
    return parse_labstat(path, program)


@pytest.mark.parametrize("program", sorted(SERIES))
def test_every_series_id_decodes_to_its_series_file_columns(program: str) -> None:
    series = mapping_file(SERIES[program])
    fields = list(layout_fields(program))
    decoded = decode_series(series.select("series_id").lazy(), program).collect()
    assert decoded.select(fields).equals(series.select(fields))


@pytest.mark.parametrize("program", sorted(SERIES))
def test_every_in_scope_series_carries_non_null_tags(program: str) -> None:
    tagged = _tagged_series(program)
    assert tagged.height == KEPT_SERIES[program]
    assert tagged.select(pl.col(TAGS).null_count()).row(0) == (0,) * len(TAGS)


def test_the_ces_keep_set_is_the_node_set_national_all_sizes() -> None:
    tagged = _tagged_series("ces")
    assert tagged["industry_code"].n_unique() == 36
    assert set(tagged["seasonal"]) == {"S", "U"}
    tags = tagged.select("geographic_type", "geographic_code", "size_class_type", "size_class_code")
    assert tags.unique().rows() == [("national", "00", "all", "00")]


def test_the_jolts_keep_set_is_national_the_regions_and_the_states() -> None:
    geography = _tagged_series("jolts").select("geographic_type", "geographic_code").unique()
    regions = geography.filter(pl.col("geographic_type") == "region")
    assert sorted(regions["geographic_code"]) == ["1", "2", "3", "4"]
    states = geography.filter(pl.col("geographic_type") == "state")["geographic_code"]
    assert sorted(states) == sorted(state_codes())
    assert geography.filter(pl.col("geographic_type") == "national").rows() == [("national", "00")]


def test_the_bed_keep_set_drops_the_territories() -> None:
    series = mapping_file("bed/bd.series")
    tagged = _tagged_series("bed")
    assert set(series["state_code"]) - set(tagged["state_code"]) == {"72", "78"}
    assert set(tagged["geographic_type"]) == {"national", "state"}


def test_bed_size_tags_come_from_sizeclass_code_over_the_bd_series_sample() -> None:  # Req 6
    sample = pl.read_csv(BD_SAMPLE, separator="\t", infer_schema=False).rename(str.strip)
    series = sample.select(pl.col("series_id").str.strip_chars())
    tagged = keep_and_tag(decode_series(series.lazy(), "bed"), "bed").collect()
    dropped = set(series["series_id"]) - set(tagged["series_id"])
    assert {series_id[8:10] for series_id in dropped} == {"72", "78"}  # territories (Req 3)
    assert set(tagged["unitanalysis_code"]) == {"1"}  # it cannot separate the size schemes
    types = dict(tagged.select("sizeclass_code", "size_class_type").unique().rows())
    assert types == {
        "00": "all",
        **{f"{code:02d}": "bed_firm" for code in range(1, 10)},
        **{f"{code:02d}": "bed_size_of_change" for code in (*range(10, 29), 31, 32, 33)},
    }


@pytest.mark.parametrize("program", sorted(DATA))
def test_a_data_file_parses_every_period_with_non_null_tags(program: str, tmp_path) -> None:
    rows = _parsed(program, tmp_path)
    assert rows.height == KEPT_ROWS[program]
    assert rows.columns[: len(DATA_COLUMNS)] == list(DATA_COLUMNS)
    assert rows.columns[-len(TAGS) :] == list(TAGS)
    assert rows.select(pl.col(TAGS).null_count()).row(0) == (0,) * len(TAGS)
    assert set(rows.schema.values()) == {pl.String}


def test_the_ces_parse_keeps_the_annual_average(tmp_path) -> None:
    assert "M13" in set(_parsed("ces", tmp_path)["period"])  # Req 12 filters by Reqs 3-5 alone


@pytest.mark.parametrize("program", sorted(DATA))
def test_a_series_id_of_another_width_refuses_the_file(program: str, tmp_path) -> None:  # Req 6
    """One ID a character wider, as a layout change would make it, refuses the whole file.

    Unchecked, the keep-set would drop some such rows and keep others mis-decoded: CES IDs one
    character wider kept 30 of the cut's 190 rows, under other industries (plan 27's review).
    """
    data = gzip.decompress((ARCHIVE / f"{DATA[program]}.gz").read_bytes())
    header, first, rest = data.split(b"\n", 2)
    series_id, fields = first.split(b"\t", 1)
    series_id = series_id.strip()
    path = tmp_path / "data"
    wide = series_id[:3] + b"0" + series_id[3:]  # one digit more after the prefix and seasonal
    path.write_bytes(b"\n".join([header, wide + b"\t" + fields, rest]))
    with pytest.raises(SeriesWidthError, match=f"{program}: 1 rows carry a series_id"):
        parse_labstat(path, program)
