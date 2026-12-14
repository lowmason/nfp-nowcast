"""The archived fixtures (merge stage S2.1): each is the blob its `file_vintage` row names.

`archive_fixtures.py` cut them from a store root's pinned vintages. The mapping and series
files are copied whole; each data file is a sample cut by a rule its entry records, with the
vintage it was cut from. The cut rules are checked here on synthetic input.
"""

import hashlib
import importlib.util
import io
import sys
import zipfile
from pathlib import Path

import pytest
from bls_stats.capture.archive import open_vintage
from bls_stats.capture.layout import FILE_VINTAGE, blob_key, location
from bls_stats.capture.ledger import FILE_VINTAGE_COLUMNS, Ledger, read_table
from native_doubles import ARCHIVE, archived_store, fixture_entries, live_root

SCRIPT = Path(__file__).resolve().parents[1] / "archive_fixtures.py"
CUTS = {
    "ces/ce.data.0.AllCESSeries",
    "jolts/jt.data.1.AllItems",
    "bed/bd.data.1.AllItems",
    "qcew/2025_qtrly_singlefile.zip",
    "qcew/2025_q1_by_size.zip",
}
SAMPLED, UNSAMPLED = "XX00000000007", "XX00000000000"  # sha256 starts with 0; with 7


@pytest.fixture(scope="module")
def script():
    spec = importlib.util.spec_from_file_location(SCRIPT.stem, SCRIPT)
    assert spec and spec.loader, f"cannot load {SCRIPT}"
    module = importlib.util.module_from_spec(spec)
    previous = sys.modules.get(spec.name)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        if previous is None:
            sys.modules.pop(spec.name, None)
        else:
            sys.modules[spec.name] = previous
    return module


def test_every_fixture_is_the_blob_its_row_names() -> None:
    entries = fixture_entries()
    assert len(entries) == 15
    for entry in entries:
        row, data = entry["row"], (ARCHIVE / entry["fixture"]).read_bytes()
        assert set(row) == {name for name, _, _ in FILE_VINTAGE_COLUMNS}
        assert hashlib.sha256(data).hexdigest() == row["wire_sha256"], entry["fixture"]
        assert row["blob_key"] == blob_key(row["wire_sha256"])
        assert row["byte_size"] == len(data)
        assert (row["artifact_class"], row["parse_state"]) == ("observed", "pending")


def test_each_cut_names_the_vintage_it_was_cut_from() -> None:
    cuts = {e["row"]["artifact_key"]: e for e in fixture_entries() if e["cut_from"] is not None}
    assert set(cuts) == CUTS
    for entry in cuts.values():
        assert entry["cut_from"]["file_vintage_id"] != entry["row"]["file_vintage_id"]
        assert entry["cut_from"]["rule"]


def test_the_archived_store_reads_back_and_every_vintage_opens(tmp_path) -> None:
    rows = archived_store(tmp_path)
    read = Ledger(str(tmp_path)).read_file_vintage()
    assert read is not None
    assert sorted(read["file_vintage_id"]) == sorted(row["file_vintage_id"] for row in rows)
    for row in read.iter_rows(named=True):
        assert row["content_encoding"] == (None if row["program"] == "qcew" else "gzip")
        with open_vintage(str(tmp_path), row) as path:
            assert path.stat().st_size > 0


def test_the_labstat_cut_keeps_sampled_series_in_the_latest_periods(tmp_path, script) -> None:
    lines = [
        b"series_id      \tyear\tperiod\tvalue\tfootnote_codes\r\n",
        *(
            f"{series}\t{year}\t{period}\t1.0\t\r\n".encode()
            for series in (SAMPLED, UNSAMPLED)
            for year, period in (("2025", "M13"), ("2025", "M12"), ("2026", "M01"), ("2026", "M02"))
        ),
    ]
    path = tmp_path / "data"
    path.write_bytes(b"".join(lines))
    kept = script.cut_labstat(path).splitlines(keepends=True)
    assert kept[0] == lines[0]
    assert [line.split(b"\t")[1:3] for line in kept[1:]] == [
        [b"2025", b"M13"],
        [b"2026", b"M01"],
        [b"2026", b"M02"],
    ]
    assert all(line.startswith(SAMPLED.encode()) for line in kept[1:])


def test_the_qcew_cut_keeps_the_levels_and_areas_its_rule_names(tmp_path, script) -> None:
    header = b'"area_fips","own_code","industry_code","agglvl_code","size_code","year","qtr"\r\n'
    rows = [
        b'"US000","0","10","10","0","2025","1"\r\n',  # a shallow level: kept
        b'"US000","5","1133","16","0","2025","1"\r\n',  # logging: kept at every level
        b'"US000","5","1011","16","0","2025","1"\r\n',  # deep, unsampled: dropped
        b'"US000","5","999","15","0","2025","1"\r\n',  # all nines: kept
        b'"US000","0","10","10","0","2025","2"\r\n',  # Q2: dropped
        b'"06000","0","10","50","0","2025","1"\r\n',  # an area not cut: dropped
    ]
    path = tmp_path / "2025.q1-q4.singlefile.zip"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("2025.q1-q4.singlefile.csv", header + b"".join(rows))
    with zipfile.ZipFile(io.BytesIO(script.cut_qcew(path))) as zf:
        (member,) = zf.infolist()
        assert member.filename == "2025.q1-q4.singlefile.csv"
        assert zf.read(member) == header + rows[0] + rows[1] + rows[3]


@pytest.mark.real_store
def test_every_fixture_came_from_the_live_root() -> None:
    live = read_table(location(live_root(), FILE_VINTAGE))
    content = dict(zip(live["file_vintage_id"], live["content_sha256"], strict=True))
    for entry in fixture_entries():
        source = entry["cut_from"] or entry["row"]
        assert content.get(source["file_vintage_id"]) == source["content_sha256"], entry["fixture"]
