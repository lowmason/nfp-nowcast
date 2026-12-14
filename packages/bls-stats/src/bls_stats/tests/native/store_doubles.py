"""Derived vintages and log rows for the native store's tests (merge stage S2.2).

`derive_vintage` archives a later vintage of an archived fixture's artifact under a store root:
the fixture's decoded text passes through one edit, and the result is encoded as the archive
holds that artifact, a gzip blob for a LABSTAT file and a ZIP for QCEW, with its `file_vintage`
row appended. The encoding is byte-for-byte the same at every run (`gzip` with `mtime=0`, a ZIP
entry dated 1980-01-01), and the row names the blob's hashes, so the vintage passes
`open_vintage`'s check and parses as a sweep's would.

An edit maps the decoded text to new text. `labstat` and `qcew` build one from a change to each
data record, a mapping of the file's header names to its stripped fields: the change returns the
record itself to keep its line as it was, a new record to replace it, a list of records to
replace it with several, or `None` to drop it.
"""

import csv
import gzip
import hashlib
import io
import zipfile
from collections.abc import Callable, Mapping
from datetime import datetime
from pathlib import Path
from typing import Any

import polars as pl
from bls_stats.capture.archive import open_vintage
from bls_stats.capture.layout import FILE_VINTAGE, blob_key, location
from bls_stats.capture.ledger import Ledger, file_vintage_id, read_table
from bls_stats.native.events import ReleaseEvent
from bls_stats.native.parse import parse_vintage
from bls_stats.native.rows import stamp, type_rows

Record = dict[str, str]
Change = Callable[[Record], Record | list[Record] | None]
Edit = Callable[[str], str]

_ENCODING = "latin-1"  # one character per byte, so an untouched line keeps its bytes
_ZIP_DATE = (1980, 1, 1, 0, 0, 0)


def labstat(change: Change) -> Edit:
    """An edit of a LABSTAT data file: `change` applied to each data record.

    Args:
        change: From a record (`series_id`, `year`, `period`, `value`, `footnote_codes`) to
            itself, a replacement, several, or `None`.

    Returns:
        The edit. A replaced record is written tab-separated, without the file's padding.
    """

    def split(line: str) -> list[str]:
        return [field.strip() for field in line.split("\t")]

    return _edit(change, split, "\t".join)


def qcew(change: Change) -> Edit:
    """An edit of a QCEW CSV: `change` applied to each data record.

    Args:
        change: From a record, keyed by the CSV header's names, to itself, a replacement,
            several, or `None`.

    Returns:
        The edit. A replaced record is written with every field quoted.
    """

    def split(line: str) -> list[str]:
        return next(csv.reader([line]))

    def join(fields: list[str]) -> str:
        buffer = io.StringIO()
        csv.writer(buffer, quoting=csv.QUOTE_ALL, lineterminator="").writerow(fields)
        return buffer.getvalue()

    return _edit(change, split, join)


def derive_vintage(
    root: Path, base: Mapping[str, Any], edit: Edit, *, observed_at: datetime
) -> dict[str, Any]:
    """Archive a later vintage of `base`'s artifact under `root`, its text passed through `edit`.

    Args:
        root: A store root holding `base`'s blob and `ledger/file_vintage`.
        base: The `file_vintage` row of the vintage to derive from.
        edit: The change to the decoded text; `lambda text: text` copies it.
        observed_at: The new vintage's `first_observed_at`.

    Returns:
        The new `file_vintage` row: `base`'s, with the new bytes' hashes and blob key, the
        program's next `sequence`, `observed_at`, and `pending`.
    """
    with open_vintage(str(root), base) as path:
        decoded = path.read_bytes()
    if base["content_encoding"] == "gzip":
        content = edit(decoded.decode(_ENCODING)).encode(_ENCODING)
        wire = gzip.compress(content, mtime=0)
    else:
        with zipfile.ZipFile(io.BytesIO(decoded)) as zf:
            (member,) = zf.namelist()
            text = zf.read(member).decode(_ENCODING)
        content = wire = _zipped(member, edit(text).encode(_ENCODING))
    wire_sha256 = hashlib.sha256(wire).hexdigest()
    content_sha256 = hashlib.sha256(content).hexdigest()
    key = blob_key(wire_sha256)
    (root / key).parent.mkdir(parents=True, exist_ok=True)
    (root / key).write_bytes(wire)
    row = {
        **base,
        "file_vintage_id": file_vintage_id(base["artifact_key"], content_sha256, observed_at),
        "wire_sha256": wire_sha256,
        "content_sha256": content_sha256,
        "blob_key": key,
        "byte_size": len(wire),
        "http_last_modified": None,
        "etag": None,
        "sequence": _next_sequence(root, base["program"]),
        "first_observed_at": observed_at,
        "release_event_id": None,
        "parse_state": "pending",
        "parse_error": None,
    }
    Ledger(str(root)).append_file_vintage(row)
    return row


def first_prints(root: Path, vintage: Mapping[str, Any], event: ReleaseEvent) -> pl.DataFrame:
    """A vintage's typed rows as `first_print` log rows under `event`, as a seed writes them.

    Args:
        root: The store root holding the vintage.
        vintage: A native parse input's `file_vintage` row.
        event: The event to stamp.

    Returns:
        The rows, with the log's columns.
    """
    typed = type_rows(parse_vintage(str(root), vintage).rows, vintage["program"])
    changed = typed.with_columns(
        change_kind=pl.lit("first_print"), prev_value=pl.lit(None, pl.Float64)
    )
    return stamp(changed, vintage, event)


def by_key(rows: list[dict[str, Any]], artifact_key: str) -> dict[str, Any]:
    """The one row of `rows` whose `artifact_key` is `artifact_key`."""
    (row,) = [row for row in rows if row["artifact_key"] == artifact_key]
    return row


def _edit(
    change: Change, split: Callable[[str], list[str]], join: Callable[[list[str]], str]
) -> Edit:
    def edit(text: str) -> str:
        newline = "\r\n" if "\r\n" in text else "\n"
        header, *lines = text.split(newline)
        names = split(header)
        out = [header]
        for line in lines:
            if not line:  # the end of the file
                out.append(line)
                continue
            record = dict(zip(names, split(line), strict=True))
            changed = change(record)
            if changed is record:
                out.append(line)
            elif changed is not None:
                records = changed if isinstance(changed, list) else [changed]
                out.extend(join([r[name] for name in names]) for r in records)
        return newline.join(out)

    return edit


def _zipped(member: str, data: bytes) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        info = zipfile.ZipInfo(member, date_time=_ZIP_DATE)
        info.compress_type = zipfile.ZIP_DEFLATED
        zf.writestr(info, data)
    return buffer.getvalue()


def _next_sequence(root: Path, program: str) -> int:
    ledger = read_table(location(str(root), FILE_VINTAGE))
    if ledger is None:
        return 1
    held = ledger.filter(pl.col("program") == program)["sequence"]
    return (held.max() or 0) + 1
