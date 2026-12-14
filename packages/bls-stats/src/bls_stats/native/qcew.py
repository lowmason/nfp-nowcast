"""The QCEW native parse: the yearly singlefile and Q1 by-size ZIPs (BLS Reqs 3–5; S2.1).

Both files read through `bls_stats.engines.qcew.read_zip_csv`, every column a string, with
Req 12's scope filter pushed down to the scan (V2). A row is kept when `qcew_agglvl` lists its
`agglvl_code` and its `area_fips` is that level's geography: `US000` at a national level, and
a state's `SS000` at a state level, for the 50 states and DC. Every `own_code`, industry,
size and quarter at a kept level is kept verbatim.

Tags:
- `industry_type` is the level's tier, except for the unclassified codes `qcew_industry`
  lists, which override it (Req 4). Industry `10` is `total` at every `own_code`; ownership
  stays in `own_code`.
- The geography is `national` and `00` at `US000`, and `state` with the 2-digit FIPS code at a
  state's `SS000`.
- The size pair comes from `qcew_size` by `size_code` (Req 5): `all` and `00` in the
  singlefile, `qcew_establishment` and the code verbatim in the by-size file.
"""

from pathlib import Path

import polars as pl

from bls_stats.engines.qcew import read_zip_csv
from bls_stats.native.tags import TAGS, state_codes, tag_table


def scope() -> pl.Expr:
    """Req 12's QCEW scope filter over `read_zip_csv`'s string columns.

    Returns:
        True for a row whose level `qcew_agglvl` lists, at that level's geography.
    """
    levels = tag_table("qcew_agglvl")
    national = levels.filter(pl.col("geographic_type") == "national")["agglvl_code"]
    state = levels.filter(pl.col("geographic_type") == "state")["agglvl_code"]
    areas = [f"{code}000" for code in state_codes()]
    agglvl, area = pl.col("agglvl_code"), pl.col("area_fips")
    return (agglvl.is_in(national.to_list()) & (area == "US000")) | (
        agglvl.is_in(state.to_list()) & area.is_in(areas)
    )


def tag(rows: pl.DataFrame) -> pl.DataFrame:
    """Tag in-scope QCEW rows (`TAGS`).

    Args:
        rows: Rows `scope` keeps, as `read_zip_csv` reads them.

    Returns:
        `rows`' columns but `industry_code`, then `TAGS`.
    """
    levels = tag_table("qcew_agglvl").select("agglvl_code", "industry_type", "geographic_type")
    unclassified = tag_table("qcew_industry").select(
        "industry_code", pl.col("industry_type").alias("unclassified")
    )
    national = pl.col("area_fips") == "US000"
    tagged = (
        rows.join(levels, on="agglvl_code", how="left")
        .join(unclassified, on="industry_code", how="left")
        .join(tag_table("qcew_size"), on="size_code", how="left")
        .with_columns(
            industry_type=pl.coalesce("unclassified", "industry_type"),
            geographic_code=pl.when(national)
            .then(pl.lit("00"))
            .otherwise(pl.col("area_fips").str.slice(0, 2)),
        )
    )
    rest = [column for column in rows.columns if column not in TAGS]
    return tagged.select(*rest, *TAGS)


def parse_qcew(path: Path) -> pl.DataFrame:
    """Parse a QCEW singlefile or by-size ZIP into tagged in-scope rows.

    Args:
        path: The ZIP, such as `open_vintage` yields for an identity blob.

    Returns:
        The singlefile's columns but `industry_code`, then `TAGS`, as strings.
    """
    return tag(read_zip_csv(path, keep=scope()))
