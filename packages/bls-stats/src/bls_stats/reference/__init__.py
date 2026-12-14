"""Vendored reference data (BLS Req 25; merge stage S2.1).

Runtime reads reference data from this package only, never from a path outside it (Req 25).
`MANIFEST.tsv` lists every data file with its sha256, which is the file's version, and its
upstream: the source URL, the retrieval date and the upstream bytes' sha256. A file authored
from several upstreams lists them space-separated, in the same order in `source_url` and
`source_sha256`.

- `census_states.csv` is the Census state table (Req 3): the 50 states and DC with their Census
  region and division codes, and the territories unassigned. It is authored from the two Census
  files under `sources/`, which are vendored verbatim for an offline cross-check.
- `tags/` holds the per-program code→tag tables (Req 4), which `bls_stats.native.tags` loads.
"""

import io
from importlib.resources import files

import polars as pl


def read_bytes(name: str) -> bytes:
    """A vendored file's bytes.

    Args:
        name: The file's path in this package, as `MANIFEST.tsv` lists it, such as
            `"census_states.csv"` or `"sources/census_state.txt"`.

    Returns:
        The file's bytes.
    """
    return files(__name__).joinpath(*name.split("/")).read_bytes()


def read_csv(name: str, separator: str = ",") -> pl.DataFrame:
    """A vendored delimited file, with every column a string and every empty field null.

    Args:
        name: The file's path in this package.
        separator: The field separator.

    Returns:
        The file's rows, codes with their leading zeros.
    """
    return pl.read_csv(io.BytesIO(read_bytes(name)), separator=separator, infer_schema=False)


def manifest() -> pl.DataFrame:
    """`MANIFEST.tsv`: `file`, `sha256`, `source_url`, `retrieved` and `source_sha256`."""
    return read_csv("MANIFEST.tsv", separator="\t")


def census_states() -> pl.DataFrame:
    """The Census state table (Req 3), one row per state-level FIPS code.

    Returns:
        `state_fips`, `postal`, `state_name`, `region_code`, `region_name`, `division_code` and
        `division_name`. The four region and division columns are null for a territory.
    """
    return read_csv("census_states.csv")
