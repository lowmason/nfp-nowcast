"""Reads of the native change log (BLS Req 14, as amended by P3; merge stage S2.2 C11).

Each read runs over `store/observation` and returns a `LazyFrame` of `OBSERVATION_COLUMNS`.
- **`as_of(root, D, program, *, strict=True)`** is what was known at `D`:
  - `D` is a `date`, read as the end of that day in `America/New_York`, or a timezone-aware
    `datetime`, used as given. A naive `datetime` is refused (P3);
  - it admits the program's rows with `knowledge_time ≤ D` whose `vintage_quality` the mode
    admits, before the argmax. Strict admits `exact` rows of any provenance; non-strict adds
    `retrospective`;
  - per key less `knowledge_time`, it keeps the row with the greatest `knowledge_time` (Req 14's
    argmax). `key_uniqueness` rules out two rows of one key at one instant, so
    `file_vintage.sequence` never breaks a tie and no read joins `file_vintage`;
  - a `deleted` row is dropped after the argmax.

  A `D` before a program's T₀ gets whatever `exact` archive rows answer it (P3).
- **`latest(root, program, *, strict=True)`** is `as_of` with no upper bound. AB §10's tie-break
  chain (source, benchmark, revision) retires with its columns: one key has one row per instant.
- **`prints(root, program, *, revision=None, benchmark=None, strict=True)`** is AB §10's specific
  print (owner decision #5). It returns every admitted row whose counters equal those given, by
  plain equality: a counter left `None` skips its filter, and a null counter never matches. Rows
  are not collapsed per key.

  An unchanged republication writes no row, so a print that republished a value unchanged has
  none. That print's value is `as_of` at its release's `knowledge_time`, and whether the print
  occurred is Req 13's `prints_as_of` (stage S2.3b).
"""

from datetime import UTC, date, datetime, time
from zoneinfo import ZoneInfo

import polars as pl

from bls_stats.native.tables import STATE_KEY, VINTAGE_QUALITIES, scan_log

_EASTERN = ZoneInfo("America/New_York")


def as_of(root: str, when: date | datetime, program: str, *, strict: bool = True) -> pl.LazyFrame:
    """What was known of a program's native keys at an instant (Req 14's argmax).

    Args:
        root: The store root.
        when: A `date`, read as the end of that day in `America/New_York`, or a timezone-aware
            `datetime`.
        program: The program.
        strict: Admit `exact` rows only; `False` adds `retrospective` rows.

    Returns:
        Each live key's latest admitted row at `when`.

    Raises:
        ValueError: `when` is a naive `datetime`.
    """
    bound = _instant(when)
    return _argmax(_admitted(root, program, strict).filter(pl.col("knowledge_time") <= bound))


def latest(root: str, program: str, *, strict: bool = True) -> pl.LazyFrame:
    """Each live key's latest admitted row: `as_of` with no upper bound.

    Args:
        root: The store root.
        program: The program.
        strict: Admit `exact` rows only; `False` adds `retrospective` rows.

    Returns:
        The rows.
    """
    return _argmax(_admitted(root, program, strict))


def prints(
    root: str,
    program: str,
    *,
    revision: int | None = None,
    benchmark: int | None = None,
    strict: bool = True,
) -> pl.LazyFrame:
    """AB §10's specific print: every admitted row whose counters equal those given.

    A print that republished a value unchanged wrote no row, so it returns none here. Its value
    is `as_of` at that release's `knowledge_time`, and whether it occurred is Req 13's
    `prints_as_of` (stage S2.3b).

    Args:
        root: The store root.
        program: The program.
        revision: The `revision` counter to match; `None` skips the filter.
        benchmark: The `benchmark` counter to match; `None` skips the filter.
        strict: Admit `exact` rows only; `False` adds `retrospective` rows.

    Returns:
        The matching rows, not collapsed per key. A null counter never matches.
    """
    rows = _admitted(root, program, strict)
    if revision is not None:
        rows = rows.filter(pl.col("revision") == revision)
    if benchmark is not None:
        rows = rows.filter(pl.col("benchmark") == benchmark)
    return rows


def _admitted(root: str, program: str, strict: bool) -> pl.LazyFrame:
    qualities = ("exact",) if strict else VINTAGE_QUALITIES
    admitted = (pl.col("program") == program) & pl.col("vintage_quality").is_in(qualities)
    return scan_log(root).filter(admitted)


def _argmax(rows: pl.LazyFrame) -> pl.LazyFrame:
    newest = pl.col("knowledge_time") == pl.col("knowledge_time").max().over(STATE_KEY)
    return rows.filter(newest).filter(pl.col("change_kind") != "deleted")


def _instant(when: date | datetime) -> datetime:
    if isinstance(when, datetime):
        if when.utcoffset() is None:
            raise ValueError(f"as_of needs a timezone-aware instant or a date, not {when!r}")
        return when.astimezone(UTC)
    return datetime.combine(when, time.max, tzinfo=_EASTERN).astimezone(UTC)
