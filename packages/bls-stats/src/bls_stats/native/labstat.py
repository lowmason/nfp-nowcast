"""The LABSTAT native parse: CES, JOLTS and BED data files (BLS Reqs 3–6; merge stage S2.1).

A data file is read as published: every row and every period, M13 and the other annual
periods included, since Req 12's scope filter is Reqs 3–5 alone. Every column is a string,
stripped of its padding; Stage 5 (merge stage S2.2) types them. Each series ID is decoded by its
registry layout into its `.series` file's code columns. The program's keep-set then applies, and
the rows are tagged from its code→tag tables (`bls_stats.native.tags`):

- CES keeps the series whose `industry_code` is in Req 19's node set, every data type, SA and
  NSA; each is national, all sizes.
- JOLTS keeps national (`00`), the four Census regions and the 50 states and DC, at
  `area_code` `00000`; every industry and size class.
- BED keeps national (`00`) and the 50 states and DC, at `msa_code` `00000` and `county_code`
  `000`; every industry and size class. `sizeclass_code` separates the firm-size series from
  the size-of-change series (Req 6); `unitanalysis_code` is always `1`, so it cannot.

A JOLTS or BED code that no table lists leaves its tag null, for the closed-vocabulary check
to find. Every series ID must be its layout's width (Req 6): a file holding one that is not,
as a layout change would make it, is refused with `SeriesWidthError` before the keep-set, which
would drop some such rows and keep others mis-decoded.
"""

from pathlib import Path

import polars as pl

from bls_stats.native.tags import TAGS, state_codes, tag_table
from bls_stats.registry import REGISTRY, SERIES_LAYOUTS

DATA_COLUMNS: tuple[str, ...] = ("series_id", "year", "period", "value", "footnote_codes")
"""A LABSTAT data file's columns, in order."""


class SeriesWidthError(ValueError):
    """A LABSTAT data file holding a series ID that is not its layout's width (Req 6)."""


def layout_fields(program: str) -> tuple[str, ...]:
    """The code columns a program's series IDs decode to: its layout's fields, but `prefix`.

    Args:
        program: `ces`, `jolts` or `bed`.

    Returns:
        The field names, in layout order.
    """
    layout = SERIES_LAYOUTS[REGISTRY[program].series_prefix]
    return tuple(name for name, _ in layout if name != "prefix")


def scan_data(path: Path) -> pl.LazyFrame:
    """A LABSTAT data file, lazily: `DATA_COLUMNS`, every value a stripped string.

    Args:
        path: The decoded data file, such as `open_vintage` yields.

    Returns:
        The file's rows, unfiltered.
    """
    frame = pl.scan_csv(path, separator="\t", infer_schema=False, missing_utf8_is_empty_string=True)
    frame = frame.rename(lambda column: column.strip())  # LABSTAT headers are space-padded
    return frame.select(pl.col(DATA_COLUMNS).str.strip_chars())


def decode_series(frame: pl.LazyFrame, program: str) -> pl.LazyFrame:
    """Add the code columns each row's `series_id` decodes to (`layout_fields`).

    Args:
        frame: Rows with a stripped `series_id`.
        program: `ces`, `jolts` or `bed`.

    Returns:
        `frame` with one string column per layout field, but `prefix`.
    """
    columns, start = [], 0
    for name, width in SERIES_LAYOUTS[REGISTRY[program].series_prefix]:
        if name != "prefix":
            columns.append(pl.col("series_id").str.slice(start, width).alias(name))
        start += width
    return frame.with_columns(columns)


def keep_and_tag(frame: pl.LazyFrame, program: str) -> pl.LazyFrame:
    """Apply a program's keep-set to decoded rows, and add their tags (`TAGS`).

    Args:
        frame: Rows with `layout_fields(program)`, as `decode_series` adds them.
        program: `ces`, `jolts` or `bed`.

    Returns:
        The in-scope rows: `frame`'s columns but the layout's `industry_code`, then `TAGS`.
    """
    if program == "ces":
        industry = tag_table("ces_industry").select("industry_code", "industry_type")
        tagged = frame.join(industry.lazy(), on="industry_code", how="inner").with_columns(
            geographic_type=pl.lit("national"),
            geographic_code=pl.lit("00"),
            size_class_type=pl.lit("all"),
            size_class_code=pl.lit("00"),
        )
    else:
        tagged = _geography(frame, program)
        industry = tag_table(f"{program}_industry").select("industry_code", "industry_type")
        size = tag_table(f"{program}_size")
        tagged = tagged.join(industry.lazy(), on="industry_code", how="left").join(
            size.lazy(), on="sizeclass_code", how="left"
        )
    rest = [column for column in frame.collect_schema().names() if column not in TAGS]
    return tagged.select(*rest, *TAGS)


def parse_labstat(path: Path, program: str) -> pl.DataFrame:
    """Parse a LABSTAT data file into tagged in-scope rows.

    Args:
        path: The decoded data file.
        program: `ces`, `jolts` or `bed`.

    Returns:
        `DATA_COLUMNS`, the layout's code columns but `industry_code`, then `TAGS`: every in-scope
        row as published, collected with the streaming engine.

    Raises:
        SeriesWidthError: A row's series ID is not its layout's width, so the file's layout is
            not the registry's (Req 6). Nothing is parsed.
    """
    _check_widths(path, program)
    frame = decode_series(scan_data(path), program)
    return keep_and_tag(frame, program).collect(engine="streaming")


def _check_widths(path: Path, program: str) -> None:
    """Refuse a data file holding a series ID that is not its layout's width, in one streamed pass."""
    prefix = REGISTRY[program].series_prefix
    width = sum(size for _, size in SERIES_LAYOUTS[prefix])
    misfits = (
        scan_data(path)
        .filter(pl.col("series_id").str.len_chars() != width)
        .select(pl.len())
        .collect(engine="streaming")
        .item()
    )
    if misfits:
        raise SeriesWidthError(
            f"{program}: {misfits} rows carry a series_id that is not {width} characters, the "
            f"{prefix} layout's width, so the file's layout is not the registry's (Req 6)"
        )


def _geography(frame: pl.LazyFrame, program: str) -> pl.LazyFrame:
    """Keep a JOLTS or BED frame's in-scope geography, and tag it (Req 3)."""
    states = state_codes()
    code = pl.col("state_code")
    if program == "jolts":
        regions = dict(tag_table("jolts_region").rows())
        kept = frame.filter(
            (pl.col("area_code") == "00000") & code.is_in(["00", *regions, *states])
        )
        region = code.replace_strict(regions, default=None)
        geographic_type = (
            pl.when(code == "00")
            .then(pl.lit("national"))
            .when(code.is_in(list(regions)))
            .then(pl.lit("region"))
            .otherwise(pl.lit("state"))
        )
        geographic_code = pl.when(code.is_in(list(regions))).then(region).otherwise(code)
    else:
        kept = frame.filter(
            (pl.col("msa_code") == "00000")
            & (pl.col("county_code") == "000")
            & code.is_in(["00", *states])
        )
        geographic_type = pl.when(code == "00").then(pl.lit("national")).otherwise(pl.lit("state"))
        geographic_code = code
    return kept.with_columns(geographic_type=geographic_type, geographic_code=geographic_code)
