"""The QCEW ZIP reader (BLS Req 5, Req 12): one CSV member, every column a string.

QCEW publishes one ZIP per year, `{Y}_qtrly_singlefile.zip`, and a Q1 by-size ZIP,
`{Y}_q1_by_size.zip`. `native.qcew` parses both through `read_zip_csv`, which reads either one to
the singlefile's columns. The as-built engine that fetched and typed them retired at merge stage
S2.2b (C15).
"""

from __future__ import annotations

import tempfile
import zipfile
from pathlib import Path

import polars as pl

BY_SIZE_SPELLINGS: dict[str, str] = {
    "qtrly_estabs_count": "qtrly_estabs",
    "lq_qtrly_estabs_count": "lq_qtrly_estabs",
    "oty_qtrly_estabs_count_chg": "oty_qtrly_estabs_chg",
    "oty_qtrly_estabs_count_pct_chg": "oty_qtrly_estabs_pct_chg",
}
"""The Q1 by-size file's spellings of the singlefile's establishment-count columns (Req 5)."""


def read_zip_csv(zip_path: Path, keep: pl.Expr | None = None) -> pl.DataFrame:
    """Read the single CSV member of a QCEW ZIP, every column a string, streaming from disk.

    Strings keep the code columns' leading zeros and alpha `area_fips` values such as `"C1010"`.
    The by-size file's establishment-count columns take the singlefile's names
    (`BY_SIZE_SPELLINGS`) and its `*_title` columns are dropped, so both files read to the
    singlefile's columns (Req 5). The member is extracted to a temporary file and scanned lazily,
    with `keep` pushed down before a streaming collect, so peak memory stays bounded on a
    multi-GB year (Req 12; V2): it is never decompressed whole into memory.

    Args:
        zip_path: A QCEW singlefile or by-size ZIP.
        keep: A filter over the string columns, applied before collection; `None` keeps every
            row.

    Returns:
        The member's rows, with the singlefile's columns, as strings.
    """
    with zipfile.ZipFile(zip_path) as zf:
        member = next(n for n in zf.namelist() if n.endswith(".csv"))
        with tempfile.TemporaryDirectory() as td:
            frame = pl.scan_csv(Path(zf.extract(member, td)), infer_schema=False)
            titles = [n for n in frame.collect_schema().names() if n.endswith("_title")]
            frame = frame.drop(titles).rename(BY_SIZE_SPELLINGS, strict=False)
            if keep is not None:
                frame = frame.filter(keep)
            return frame.collect(engine="streaming")
