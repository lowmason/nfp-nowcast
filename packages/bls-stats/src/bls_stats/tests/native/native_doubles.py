"""The archived fixtures as a store root, for the native parse's tests (merge stage S2.1).

`fixtures/archive/` holds fifteen blobs, as the archive holds them, and `vintages.json` holds
the `file_vintage` row naming each (`archive_fixtures.py` cut them). `archived_store` lays them
down under a temporary root as a sweep would: each blob at its `blob_key`, and the rows in
`ledger/file_vintage`.

`mapping_file` reads a copied LABSTAT mapping or series file. `live_root` is the `real_store`
tests' root, `NFP_STORE_URI`'s, which they only read, and `seeded_live_root` is the same root once
merge stage S2.2c has seeded it.
"""

import gzip
import io
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

import polars as pl
import pytest
from bls_stats.capture.layout import FILE_VINTAGE, RELEASE_EVENT, location
from bls_stats.capture.ledger import FILE_VINTAGE_COLUMNS, create_table, read_table, write_table

ARCHIVE = Path(__file__).resolve().parents[1] / "fixtures" / "archive"
_TIMESTAMPS = ("http_last_modified", "first_observed_at")


def fixture_entries() -> list[dict[str, Any]]:
    """`vintages.json`'s entries: `fixture`, `row` (timestamps parsed) and `cut_from`."""
    entries = json.loads((ARCHIVE / "vintages.json").read_text())
    for entry in entries:
        row = entry["row"]
        for name in _TIMESTAMPS:
            if row[name] is not None:
                row[name] = datetime.fromisoformat(row[name])
    return entries


def archived_store(root: Path) -> list[dict[str, Any]]:
    """Lay the fixtures down under `root` as a sweep archives them, and return their rows."""
    entries = fixture_entries()
    for entry in entries:
        blob = root / entry["row"]["blob_key"]
        blob.parent.mkdir(parents=True, exist_ok=True)
        blob.write_bytes((ARCHIVE / entry["fixture"]).read_bytes())
    rows = [entry["row"] for entry in entries]
    uri = location(str(root), FILE_VINTAGE)
    create_table(uri, FILE_VINTAGE_COLUMNS, "program")
    write_table(uri, FILE_VINTAGE_COLUMNS, rows)
    return rows


def mapping_file(key: str) -> pl.DataFrame:
    """A copied LABSTAT mapping or series file, such as `"jolts/jt.industry"`, as strings.

    Headers and values are stripped of their padding.
    """
    data = gzip.decompress((ARCHIVE / f"{key}.gz").read_bytes())
    table = pl.read_csv(io.BytesIO(data), separator="\t", infer_schema=False)
    table = table.rename(lambda column: column.strip())
    return table.with_columns(pl.all().str.strip_chars())


def live_root() -> str:
    """The live store root a `real_store` test reads, or skip the test.

    It skips when `NFP_STORE_URI` is unset, or when its root holds no `ledger/file_vintage`, the
    table S2.1's `real_store` tests read (M13 as amended at merge stage S2.1).
    """
    root = os.environ.get("NFP_STORE_URI")
    if not root:
        pytest.skip("NFP_STORE_URI is unset")
    if read_table(location(root, FILE_VINTAGE)) is None:
        pytest.skip(f"{root} holds no ledger/file_vintage")
    return root


def seeded_live_root() -> str:
    """The live store root once merge stage S2.2c's seed commit has run, or skip the test.

    It skips as `live_root` does, and when the root holds no `ledger/release_event`, the table
    S2.2c's `real_store` tests read (M13 as amended at merge stage S2.1).
    """
    root = live_root()
    if read_table(location(root, RELEASE_EVENT)) is None:
        pytest.skip(f"{root} holds no ledger/release_event")
    return root
