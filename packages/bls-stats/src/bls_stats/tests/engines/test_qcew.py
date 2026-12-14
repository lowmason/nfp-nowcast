"""`read_zip_csv`, the QCEW ZIP reader `native.qcew` parses through (Req 5, Req 12)."""

import zipfile

import polars as pl
from bls_stats.engines.qcew import read_zip_csv


def test_qcew_read_zip_csv_streams_and_locks_dtypes(tmp_path) -> None:  # C-19
    csv = (
        "area_fips,own_code,industry_code,agglvl_code,size_code,disclosure_code,"
        "year,qtr,qtrly_estabs,month1_emplvl,month2_emplvl,month3_emplvl,"
        "total_qtrly_wages,taxable_qtrly_wages,qtrly_contributions,avg_wkly_wage\n"
        '"01001","0","10","70","0","",2024,1,5,10,10,10,1000,1000,10,500\n'
        '"01001","0","10","70","0","",2024,2,5,10,10,10,1000,1000,10,500\n'
    )
    zpath = tmp_path / "y.zip"
    with zipfile.ZipFile(zpath, "w") as zf:
        zf.writestr("2024.singlefile.csv", csv)
    df = read_zip_csv(zpath, keep=pl.col("qtr") == "1")
    assert df.height == 1  # the filter runs before collection
    assert set(df.schema.values()) == {pl.String}  # every column read as published
    assert df["area_fips"][0] == "01001"  # leading zero kept
