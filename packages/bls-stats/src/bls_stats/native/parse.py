"""One archived vintage's native parse and its checks (BLS Reqs 3–5, 15; merge stage S2.1).

`parse_vintage` opens a vintage's blob through `open_vintage`, which undoes its encoding and
checks its hash, and parses it by its program (`native.labstat`, `native.qcew`). It then runs
the two checks stage S2.1 owns, each a rule of Req 15's registry:

- `closed_vocabulary` (block): a kept row with a null tag, because its code is one no tag
  table lists, or a type outside its vocabulary. One finding per (code column, code).
- `unknown_qcew_own_code` (warn, until V8): a QCEW row whose `own_code` is not one
  `qcew_agglvl` lists for its level. The row stays in the parse, verbatim. One finding per
  (`agglvl_code`, `own_code`).

Each finding is stamped with the vintage's id and `first_observed_at`, at the native-commit
stage the rules name. `parse_vintage` records nothing: a caller writes the findings with
`bls_stats.findings.ledger.record`, and stage S2.2 commits the rows.

Only a program's data files are native parse inputs: a LABSTAT program's full-history data file
(its registry `backfill_url`), and a QCEW year's singlefile and Q1 by-size ZIPs. The `.series`
and mapping files, the revisions CSV, the `_calendar` pages and `ces/prebmk.htm` are not.
"""

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import Any

import polars as pl

from bls_stats.capture.archive import open_vintage
from bls_stats.findings.ledger import Finding
from bls_stats.native.labstat import parse_labstat
from bls_stats.native.qcew import parse_qcew
from bls_stats.native.tags import (
    GEOGRAPHIC_TYPES,
    INDUSTRY_TYPES,
    SIZE_CLASS_TYPES,
    TAGS,
    tag_table,
)
from bls_stats.registry import REGISTRY

_QCEW_KEY = re.compile(r"qcew/\d{4}_(qtrly_singlefile|q1_by_size)\.zip")
_STAGE = "native commit"
# Each program's code columns, with the tags each one's code→tag table gives.
_SOURCES: dict[str, dict[str, tuple[str, ...]]] = {
    "ces": {"industry_code": TAGS},  # a CES row's geography and size are constants
    "jolts": {
        "state_code": ("geographic_type", "geographic_code"),
        "industry_code": ("industry_type", "industry_code"),
        "sizeclass_code": ("size_class_type", "size_class_code"),
    },
    "qcew": {
        "agglvl_code": ("geographic_type", "industry_type"),
        "area_fips": ("geographic_code",),
        "industry_code": ("industry_code",),
        "size_code": ("size_class_type", "size_class_code"),
    },
}
_SOURCES["bed"] = _SOURCES["jolts"]
_VOCABULARIES = {
    "geographic_type": GEOGRAPHIC_TYPES,
    "industry_type": INDUSTRY_TYPES,
    "size_class_type": SIZE_CLASS_TYPES,
}


class NativeParseError(ValueError):
    """A vintage that is not a native parse input."""


@dataclass(frozen=True)
class ParsedVintage:
    """One vintage's native parse.

    Attributes:
        rows: The tagged in-scope rows: the program's columns, then `tags.TAGS`.
        findings: The checks' findings, blocks first.
    """

    rows: pl.DataFrame
    findings: tuple[Finding, ...]


def native_parser(vintage: Mapping[str, Any]) -> Callable[[Path], pl.DataFrame] | None:
    """The parser for a vintage's artifact, or `None` when it is not a native parse input.

    Args:
        vintage: A `file_vintage` row, or any mapping with its `program` and `artifact_key`.

    Returns:
        A function from the decoded file's path to its tagged rows.
    """
    program, key = vintage["program"], vintage["artifact_key"]
    spec = REGISTRY.get(program)
    if spec is None:  # the `_calendar` pseudo-program
        return None
    if spec.series_prefix is None:
        return parse_qcew if _QCEW_KEY.fullmatch(key) else None
    data_file = f"{program}/{spec.backfill_url.rsplit('/', 1)[1]}"
    return partial(parse_labstat, program=program) if key == data_file else None


def parse_vintage(root: str, vintage: Mapping[str, Any]) -> ParsedVintage:
    """Parse one archived data vintage, and check its rows.

    Args:
        root: The local store root.
        vintage: A `file_vintage` row.

    Returns:
        The tagged rows and the findings.

    Raises:
        NativeParseError: The vintage is not a native parse input; nothing is opened.
        ArchiveError: The blob is missing, does not decode, or misses its `content_sha256`.
        SeriesWidthError: A LABSTAT data file holds a series ID that is not its layout's width
            (`native.labstat`); nothing is parsed.
    """
    parser = native_parser(vintage)
    if parser is None:
        raise NativeParseError(f"{vintage['artifact_key']} is not a native parse input")
    with open_vintage(root, vintage) as path:
        rows = parser(path)
    findings = closed_vocabulary(rows, vintage)
    if vintage["program"] == "qcew":
        findings += unknown_own_codes(rows, vintage)
    return ParsedVintage(rows, tuple(findings))


def closed_vocabulary(rows: pl.DataFrame, vintage: Mapping[str, Any]) -> list[Finding]:
    """Block findings for the rows a code leaves untagged (Req 15's `closed_vocabulary`).

    Args:
        rows: A program's tagged rows.
        vintage: The `file_vintage` row they were parsed from.

    Returns:
        One finding per code column and code whose rows carry a null tag, or a type outside its
        vocabulary: a code no tag table lists.
    """
    findings = []
    for source, tags in _SOURCES[vintage["program"]].items():
        wrong = {tag: _wrong(tag) for tag in tags}
        codes = (
            rows.filter(pl.any_horizontal(*wrong.values()))
            .group_by(source)
            .agg(pl.len().alias("rows"), *(w.any().alias(f"{tag}?") for tag, w in wrong.items()))
            .sort(source, nulls_last=True)
        )
        for row in codes.iter_rows(named=True):
            code, bad = row[source], ", ".join(tag for tag in tags if row[f"{tag}?"])
            findings.append(
                _finding(
                    "closed_vocabulary",
                    vintage,
                    subject=f"{source} {code}",
                    detail=f"{row['rows']} rows carry {source} {code}, which no tag table "
                    f"lists: {bad} null or outside the closed vocabulary",
                )
            )
    return findings


def unknown_own_codes(rows: pl.DataFrame, vintage: Mapping[str, Any]) -> list[Finding]:
    """Warn findings for QCEW rows whose `own_code` their level does not list (until V8).

    Args:
        rows: QCEW tagged rows.
        vintage: The `file_vintage` row they were parsed from.

    Returns:
        One finding per (`agglvl_code`, `own_code`) outside `qcew_agglvl`'s `own_codes`.
    """
    levels = tag_table("qcew_agglvl").select("agglvl_code", pl.col("own_codes").str.split(" "))
    unknown = (
        rows.select("agglvl_code", "own_code")
        .join(levels, on="agglvl_code")
        .filter(~pl.col("own_codes").list.contains(pl.col("own_code")))
        .group_by("agglvl_code", "own_code")
        .len()
        .sort("agglvl_code", "own_code")
    )
    return [
        _finding(
            "unknown_qcew_own_code",
            vintage,
            subject=f"agglvl {level} own_code {own_code}",
            detail=f"{count} rows at agglvl {level} carry own_code {own_code}, which "
            "tags/qcew_agglvl.csv does not list for the level; they are kept verbatim (V8)",
        )
        for level, own_code, count in unknown.iter_rows()
    ]


def _wrong(tag: str) -> pl.Expr:
    wrong = pl.col(tag).is_null()
    if tag in _VOCABULARIES:
        wrong = wrong | ~pl.col(tag).is_in(_VOCABULARIES[tag])
    return wrong


def _finding(rule_id: str, vintage: Mapping[str, Any], *, subject: str, detail: str) -> Finding:
    return Finding(
        rule_id=rule_id,
        stage=_STAGE,
        program=vintage["program"],
        subject=subject,
        detail=detail,
        observed_at=vintage["first_observed_at"],
        file_vintage_id=vintage["file_vintage_id"],
        release_event_id=vintage["release_event_id"],
    )
