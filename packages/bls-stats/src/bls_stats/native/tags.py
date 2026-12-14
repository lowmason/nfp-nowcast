"""The native tag vocabularies and code→tag tables (BLS Reqs 3–5; merge stage S2.1).

Every in-scope native row carries six tag columns, `TAGS`: the geography pair (Req 3), the
program's own `industry_code` with its `industry_type` (Req 4), and the size pair (Req 5). Each
`*_type` column is a closed vocabulary.

Tags come from explicit code→tag tables, never from `display_level` or a code's shape (Req 4).
The tables are vendored in `bls_stats.reference` under `tags/`, one per program and code
column, and each is versioned by its sha256 in the package's `MANIFEST.tsv`. `tag_table` loads
one and refuses a duplicate key or a type outside its vocabulary. State codes come from the
Census state table's 50 states and DC (Req 25), and a territory has no tag.
"""

import polars as pl

from bls_stats import reference

INDUSTRY_TYPES: tuple[str, ...] = (
    "total",
    "total_private",
    "domain",
    "supersector",
    "sector",
    "subsector",
    "industry_group",
    "unclassified",
)
"""`industry_type`'s closed vocabulary on native rows (Req 4)."""

GEOGRAPHIC_TYPES: tuple[str, ...] = ("national", "region", "division", "state")
"""`geographic_type`'s closed vocabulary (Req 3)."""

SIZE_CLASS_TYPES: tuple[str, ...] = (
    "all",
    "qcew_establishment",
    "jolts_establishment",
    "bed_firm",
    "bed_size_of_change",
)
"""`size_class_type`'s closed vocabulary on native rows (Req 5)."""

TAGS: tuple[str, ...] = (
    "geographic_type",
    "geographic_code",
    "industry_type",
    "industry_code",
    "size_class_type",
    "size_class_code",
)
"""The tag columns every in-scope native row carries, each non-null (Req 15)."""

TABLES: dict[str, str] = {
    "ces_industry": "industry_code",
    "jolts_industry": "industry_code",
    "bed_industry": "industry_code",
    "qcew_industry": "industry_code",
    "qcew_agglvl": "agglvl_code",
    "qcew_size": "size_code",
    "jolts_size": "sizeclass_code",
    "bed_size": "sizeclass_code",
    "jolts_region": "state_code",
}
"""Each code→tag table in `reference`'s `tags/`, by name, with its key column.

`qcew_industry` holds the unclassified codes, which override `qcew_agglvl`'s tier."""

_VOCABULARIES = {
    "industry_type": INDUSTRY_TYPES,
    "geographic_type": GEOGRAPHIC_TYPES,
    "size_class_type": SIZE_CLASS_TYPES,
    "composite": ("true", "false"),
}


class TagTableError(ValueError):
    """A code→tag table with a duplicate or null key, or a value outside its vocabulary."""


def tag_table(name: str) -> pl.DataFrame:
    """A code→tag table, checked against the closed vocabularies.

    Args:
        name: A key of `TABLES`, such as `"jolts_industry"`.

    Returns:
        The table's rows, every column a string except `composite`, which is Boolean.

    Raises:
        TagTableError: A key repeats or is null, or a vocabulary column holds a null or a value
            outside its vocabulary.
    """
    key = TABLES[name]
    table = reference.read_csv(f"tags/{name}.csv")
    if table[key].null_count() or table[key].is_duplicated().any():
        raise TagTableError(f"tags/{name}.csv: {key} is null or repeats")
    for column, vocabulary in _VOCABULARIES.items():
        if column in table.columns:
            stray = set(table[column].to_list()) - set(vocabulary)
            if stray:
                raise TagTableError(f"tags/{name}.csv: {column} outside its vocabulary: {stray}")
    if "composite" in table.columns:
        table = table.with_columns(pl.col("composite") == "true")
    return table


def state_codes() -> list[str]:
    """The 2-digit FIPS codes of the 50 states and DC, which the Census state table assigns."""
    states = reference.census_states().filter(pl.col("region_code").is_not_null())
    return states["state_fips"].to_list()
