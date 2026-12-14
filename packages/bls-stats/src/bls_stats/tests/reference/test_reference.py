"""The vendored reference package (BLS Req 25; merge stage S2.1).

`MANIFEST.tsv` lists every data file with its sha256 and its upstream, and the Census state
table agrees with the two Census files it was authored from.
"""

import hashlib
import re
from pathlib import Path

import bls_stats.reference as reference
import polars as pl

PACKAGE = Path(reference.__file__).parent


def _data_files() -> set[str]:
    return {
        path.relative_to(PACKAGE).as_posix()
        for path in PACKAGE.rglob("*")
        if path.is_file() and path.suffix not in {".py", ".pyc"} and path.name != "MANIFEST.tsv"
    }


def _reg_div() -> dict[str, tuple[str, ...]]:
    """Census's `reg_div.txt`: each state's name, region and division, by FIPS code."""
    region = division = ("", "")
    states = {}
    for line in reference.read_bytes("sources/census_reg_div.txt").decode("ascii").split("\r\n"):
        if m := re.match(r"REGION (\w+): (\w+)", line):
            region = ("1" if m[1] == "I" else m[1], m[2].title())
        elif m := re.match(r"Division (\w+):\s+(.+?)\s*$", line):
            division = ("1" if m[1] == "I" else m[1], m[2])
        elif m := re.match(r"(.+?)\s+\((\d\d)\)\s*$", line):
            states[m[2]] = (m[1], *region, *division)
    return states


def test_every_data_file_is_in_the_manifest_with_its_sha256() -> None:
    manifest = reference.manifest()
    assert manifest.columns == ["file", "sha256", "source_url", "retrieved", "source_sha256"]
    assert sorted(manifest["file"]) == sorted(_data_files())
    for row in manifest.iter_rows(named=True):
        data = reference.read_bytes(row["file"])
        assert hashlib.sha256(data).hexdigest() == row["sha256"], row["file"]
        assert len(row["source_url"].split()) == len(row["source_sha256"].split()) >= 1
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", row["retrieved"]), row["file"]


def test_a_vendored_source_is_its_upstream_bytes() -> None:
    sources = reference.manifest().filter(pl.col("file").str.starts_with("sources/"))
    assert sources["sha256"].to_list() == sources["source_sha256"].to_list()


def test_the_state_table_names_its_two_census_sources() -> None:
    rows = {row["file"]: row for row in reference.manifest().iter_rows(named=True)}
    sources = [rows["sources/census_state.txt"], rows["sources/census_reg_div.txt"]]
    assert rows["census_states.csv"]["source_url"].split() == [s["source_url"] for s in sources]
    assert rows["census_states.csv"]["source_sha256"].split() == [s["sha256"] for s in sources]


def test_the_state_table_agrees_with_census_reg_div() -> None:
    assigned = reference.census_states().filter(pl.col("region_code").is_not_null())
    columns = ("state_name", "region_code", "region_name", "division_code", "division_name")
    table = {row[0]: row[1:] for row in assigned.select("state_fips", *columns).iter_rows()}
    assert table == _reg_div()


def test_the_state_table_agrees_with_census_state_txt() -> None:
    lines = reference.read_bytes("sources/census_state.txt").decode("ascii").splitlines()
    expected = [tuple(line.split("|")[:3]) for line in lines[1:]]
    table = reference.census_states().select("state_fips", "postal", "state_name")
    assert list(table.iter_rows()) == expected


def test_the_territories_are_unassigned_and_dc_is_in_the_south_atlantic() -> None:
    table = reference.census_states()
    unassigned = table.filter(pl.col("region_code").is_null())
    assert sorted(unassigned["postal"]) == ["AS", "GU", "MP", "PR", "UM", "VI"]
    assert unassigned.drop("state_fips", "postal", "state_name").null_count().row(0) == (6,) * 4
    assert table.height - unassigned.height == 51
    dc = table.filter(pl.col("postal") == "DC").row(0, named=True)
    assert (dc["region_code"], dc["division_code"]) == ("3", "5")
