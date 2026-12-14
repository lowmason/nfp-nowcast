"""`store/series_catalog_vintage` and `commit_catalog` (BLS Req 8; merge stage S2.2 C4).

The table holds the `<prefix>.series` and mapping vintages of `ces`, `jolts` and `bed` as
vintage data (owner decision #2). It is partitioned by `program`, with one row per field of each
record:
- `program`, `file_vintage_id` and `artifact_key`;
- `record_number`, the record's 1-based line in the file, the header being line 1;
- `record_key`, the record's first field: a series ID or a code;
- `field`, a header name, and `value`, each stripped of its padding.

It is keyed by the catalog's own `file_vintage_id`. The release it belongs to is that vintage's
`file_vintage.release_event_id`, so Req 8's "committed under the same file vintage as the values
it describes" reads "committed under the same release event". It plays no part in N4. Its
readers are S6.1's catalog diff and the store's reproducibility.

`commit_catalog` refuses, before it opens the blob, a halted program, a vintage that is not a
catalog and an event it does not take. It then upserts the event, writes the rows under the
Delta transaction `app_id = file_vintage_id` unless that is recorded, and marks the vintage
`parsed`. A file that does not read (bytes that are not UTF-8, a missing header, a record whose
fields do not match the header) leaves the vintage `failed`, with the error as its `parse_error`
(Req 8), and writes no row.
"""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import polars as pl

from bls_stats.capture.archive import open_vintage
from bls_stats.capture.artifacts import labstat_reference_artifacts
from bls_stats.capture.layout import SERIES_CATALOG_VINTAGE, location
from bls_stats.capture.ledger import Columns
from bls_stats.native.commit import CommitOutcome, check_halt, mark_vintage
from bls_stats.native.diff import DIFF_KINDS
from bls_stats.native.events import EventError, ReleaseEvent, check_event, put_event
from bls_stats.native.tables import append_once

CATALOG_COLUMNS: Columns = (
    ("program", "string", False),
    ("file_vintage_id", "string", False),
    ("artifact_key", "string", False),
    ("record_number", "integer", False),
    ("record_key", "string", False),
    ("field", "string", False),
    ("value", "string", False),
)
"""`store/series_catalog_vintage`'s declared columns (C4), in order."""

CATALOG_PROGRAMS: tuple[str, ...] = ("ces", "jolts", "bed")
"""The programs with `<prefix>.series` and mapping files (Req 8's enumerated rows)."""


class CatalogError(ValueError):
    """A vintage `commit_catalog` does not take, or a catalog file that does not read."""


def catalog_keys(program: str) -> tuple[str, ...]:
    """A program's catalog artifact keys: its `<prefix>.series`, then its mapping files.

    Args:
        program: One of `CATALOG_PROGRAMS`.

    Returns:
        The `artifact_key`s, in Req 8's order.
    """
    return tuple(artifact.key for artifact in labstat_reference_artifacts(program))


def read_catalog(path: Path, vintage: Mapping[str, Any]) -> pl.DataFrame:
    """A decoded catalog file as `CATALOG_COLUMNS`' rows, in file order.

    Args:
        path: The decoded file, as `open_vintage` yields it.
        vintage: Its `file_vintage` row.

    Returns:
        One row per field of each record.

    Raises:
        CatalogError: The file does not read: it is not UTF-8, its header is missing or has an
            empty or repeated name, or a record's fields do not match the header's.
    """
    try:
        text = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError as error:
        raise CatalogError(f"{vintage['artifact_key']} is not UTF-8: {error}") from error
    header, *lines = text.replace("\r\n", "\n").split("\n")
    fields = [name.strip() for name in header.split("\t")]
    if not header.strip():
        raise CatalogError(f"{vintage['artifact_key']} has no header")
    if "" in fields or len(set(fields)) < len(fields):
        raise CatalogError(f"{vintage['artifact_key']}'s header has an empty or repeated name")
    records = pl.DataFrame({"line": lines}, schema={"line": pl.String})
    records = records.with_row_index("record_number", offset=2).filter(pl.col("line") != "")
    records = records.with_columns(pl.col("line").str.split("\t"))
    ragged = records.filter(pl.col("line").list.len() != len(fields))
    if ragged.height:
        first = ragged["record_number"][0]
        raise CatalogError(
            f"{vintage['artifact_key']}: {ragged.height} records do not have the header's "
            f"{len(fields)} fields, the first at line {first}"
        )
    wide = records.select(
        pl.col("record_number").cast(pl.Int32),
        pl.col("line").list.to_struct(fields=fields),
    ).unnest("line")
    wide = wide.with_columns(pl.col(fields).str.strip_chars())
    long = wide.with_columns(record_key=pl.col(fields[0])).unpivot(
        on=fields, index=["record_number", "record_key"], variable_name="field"
    )
    return long.sort("record_number", maintain_order=True).select(
        program=pl.lit(vintage["program"]),
        file_vintage_id=pl.lit(vintage["file_vintage_id"]),
        artifact_key=pl.lit(vintage["artifact_key"]),
        record_number="record_number",
        record_key="record_key",
        field="field",
        value="value",
    )


def commit_catalog(root: str, vintage: Mapping[str, Any], event: ReleaseEvent) -> CommitOutcome:
    """Commit one `<prefix>.series` or mapping vintage to `store/series_catalog_vintage` (C4).

    Args:
        root: The store root.
        vintage: The catalog's `file_vintage` row.
        event: A `seed`, `routine` or `out_of_cycle` event of the vintage's program.

    Returns:
        What the commit did: `written` counts the rows under `series_catalog_vintage`.

    Raises:
        ProgramHalted: The vintage's program is halted (C9).
        CatalogError: The vintage is not a catalog of `CATALOG_PROGRAMS`; nothing is opened.
        EventError: The event is one `ledger/release_event` refuses, of a kind outside
            `DIFF_KINDS`, or of another program.
        ArchiveError: The blob is missing, does not decode, or misses its `content_sha256`.
    """
    program, key = vintage["program"], vintage["artifact_key"]
    check_halt(root, program)
    if program not in CATALOG_PROGRAMS or key not in catalog_keys(program):
        raise CatalogError(f"{key} is not a series or mapping file of {CATALOG_PROGRAMS}")
    check_event(event)
    if event.release_kind not in DIFF_KINDS or event.program != program:
        raise EventError(
            f"a {program} catalog is committed under a {program} {'/'.join(DIFF_KINDS)} event, "
            f"not a {event.program} {event.release_kind!r} one"
        )
    put_event(root, event)
    fvid, event_id = vintage["file_vintage_id"], event.release_event_id
    try:
        with open_vintage(root, vintage) as path:
            rows = read_catalog(path, vintage)
    except CatalogError as error:
        mark_vintage(root, fvid, state="failed", error=str(error), release_event_id=event_id)
        return CommitOutcome(fvid, event_id, "failed", False, {}, ())
    metadata = {"file_vintage_id": fvid, "release_event_id": event_id, "program": program}
    uri = location(root, SERIES_CATALOG_VINTAGE)
    appended = append_once(uri, CATALOG_COLUMNS, ("program",), rows, app_id=fvid, metadata=metadata)
    mark_vintage(root, fvid, state="parsed", release_event_id=event_id)
    written = {"series_catalog_vintage": rows.height} if appended else {}
    return CommitOutcome(fvid, event_id, "parsed", not appended, written, ())
