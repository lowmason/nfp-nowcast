from pathlib import Path

import pytest
from bls_stats.core.series_id import SeriesIdError, decode
from bls_stats.registry import SERIES_LAYOUTS

BD_SERIES = Path(__file__).parent.parent / "fixtures" / "labstat" / "bd.series.sample.txt"
BD_FIELDS = [name for name, _ in SERIES_LAYOUTS["BD"] if name != "prefix"]


def _bd_series_rows() -> list[dict[str, str]]:
    header, *lines = BD_SERIES.read_text().splitlines()
    names = [name.strip() for name in header.split("\t")]
    return [
        dict(zip(names, (field.strip() for field in line.split("\t")), strict=True))
        for line in lines
        if line.strip()
    ]


def test_decode_ces() -> None:
    parts = decode("CES0500000003")
    assert parts == {
        "prefix": "CE",
        "seasonal": "S",
        "industry_code": "05000000",
        "data_type_code": "03",
    }


def test_decode_jolts_length_21() -> None:
    parts = decode("JTS000000000000000HIL")
    assert parts["dataelement_code"] == "HI"
    assert parts["ratelevel_code"] == "L"


def test_whitespace_tolerated() -> None:
    assert decode(" CES0500000003 ")["industry_code"] == "05000000"


@pytest.mark.parametrize("bad", ["XX123", "CES05000000", ""])  # unknown prefix / wrong length
def test_errors(bad: str) -> None:
    with pytest.raises(SeriesIdError):
        decode(bad)


def test_decode_bd_corrected_field_names() -> None:  # Req 6
    assert decode("BDS0000006000000000110001LQ5") == {
        "prefix": "BD",
        "seasonal": "S",
        "msa_code": "00000",
        "state_code": "06",
        "county_code": "000",
        "industry_code": "000000",
        "unitanalysis_code": "1",
        "dataelement_code": "1",
        "sizeclass_code": "00",
        "dataclass_code": "01",
        "ratelevel_code": "L",
        "periodicity_code": "Q",
        "ownership_code": "5",
    }


def test_decode_bd_catalog_id_whose_one_character_fields_all_differ() -> None:  # Req 6
    """A `bd.series` row (the 2026-07-29 catalog) whose six 1-character fields all differ.

    The fixture's rows carry `1` in both `unitanalysis_code` and `dataelement_code`, so only an
    ID like this one catches those two names swapped. The expected fields are the row's columns.
    """
    assert decode("BDU0000000000100000120002RA5") == {
        "prefix": "BD",
        "seasonal": "U",
        "msa_code": "00000",
        "state_code": "00",
        "county_code": "000",
        "industry_code": "100000",
        "unitanalysis_code": "1",
        "dataelement_code": "2",
        "sizeclass_code": "00",
        "dataclass_code": "02",
        "ratelevel_code": "R",
        "periodicity_code": "A",
        "ownership_code": "5",
    }


def test_bd_series_fixture_ids_decode_to_their_catalog_columns() -> None:  # Req 6; Req 28
    rows = _bd_series_rows()
    assert len(rows) > 1
    for row in rows:
        series_id = row["series_id"]
        assert len(series_id) == 28, series_id
        parts = decode(series_id)
        assert parts["prefix"] == "BD"
        assert {f: parts[f] for f in BD_FIELDS} == {f: row[f] for f in BD_FIELDS}, series_id
    assert {row["unitanalysis_code"] for row in rows} == {"1"}  # Req 6: it cannot separate them
    assert len({row["state_code"] for row in rows}) > 1  # positions exercised off the zeros
    assert len({row["sizeclass_code"] for row in rows}) > 1
