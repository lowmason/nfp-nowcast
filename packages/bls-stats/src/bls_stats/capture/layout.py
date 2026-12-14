"""The store layout the capture plane writes (BLS Req 7d; merge stage S1.3 C2), and F3's guard.

Stage S1.3 created three 7d prefixes under the store root: `raw/blob/`, `ledger/fetch_log/`
and `ledger/file_vintage/`. Stage S1.3b adds `ledger/release_calendar/` and
`ledger/ingest_ledger/`, and stage S2.1 names `ledger/finding/` and `ledger/finding_policy/`,
which `bls_stats.findings.ledger` writes. Stage S2.2 names the native store's
`store/observation/`, `store/current_state/` and `store/series_catalog_vintage/`, and
`ledger/release_event/`, which `bls_stats.native` writes. Blob keys and table locations are
relative to the root, so a copied ledger row resolves under any root (Req 8).

BLS F3 (C10): the capture commands refuse a root that holds as-built tables, and the native
commands require a capture root, a local root that holds `ledger/` or `raw/`. Both predicates
look at local roots only: no bucket exists before stage S6.2. The as-built writers retired at
merge stage S2.2b (C15).
"""

from __future__ import annotations

from pathlib import Path

from bls_stats.registry import REGISTRY

RAW_BLOB = "raw/blob"
"""The blob prefix: `raw/blob/sha256=<h[0:2]>/<h[2:4]>/<wire_sha256>` (Req 7d)."""

FETCH_LOG = "ledger/fetch_log"
"""The `fetch_log` Delta table, partitioned by `dt` (Req 7d, Req 8)."""

FILE_VINTAGE = "ledger/file_vintage"
"""The `file_vintage` Delta table, partitioned by `program` (Req 7d, Req 8)."""

RELEASE_CALENDAR = "ledger/release_calendar"
"""The `release_calendar` Delta table, unpartitioned (Req 7d, Req 10; merge stage S1.3b C5)."""

INGEST_LEDGER = "ledger/ingest_ledger"
"""The `ingest_ledger` Delta table, unpartitioned (Req 7d, Req 9; merge stage S1.3b C8)."""

FINDING = "ledger/finding"
"""The `finding` Delta table, partitioned by `program` (Req 7d, Req 15; merge stage S2.1)."""

FINDING_POLICY = "ledger/finding_policy"
"""The `finding_policy` Delta table, unpartitioned (Req 7d, Req 15; merge stage S2.1)."""

RELEASE_EVENT = "ledger/release_event"
"""The `release_event` Delta table, partitioned by `program` (Req 7d, Req 10; merge stage S2.2)."""

OBSERVATION = "store/observation"
"""The native change log, partitioned by `program` and `ref_year` (Req 7d, Req 11; merge stage
S2.2)."""

CURRENT_STATE = "store/current_state"
"""Each native key's latest `observed` or `seed` row, partitioned as `OBSERVATION` is (Req 7d,
Req 11; merge stage S2.2)."""

SERIES_CATALOG_VINTAGE = "store/series_catalog_vintage"
"""The parsed `<prefix>.series` and mapping vintages, partitioned by `program` (Req 7d, Req 8;
merge stage S2.2)."""

TABLES: tuple[str, ...] = (
    OBSERVATION,
    CURRENT_STATE,
    SERIES_CATALOG_VINTAGE,
    RELEASE_EVENT,
    FINDING,
    FINDING_POLICY,
    FILE_VINTAGE,
    FETCH_LOG,
    INGEST_LEDGER,
    RELEASE_CALENDAR,
)
"""Every Delta table of the layout, in the order `store maintain` compacts them (merge stage
S2.2b C12)."""


def blob_key(wire_sha256: str) -> str:
    """The 7d key of the blob whose wire bytes hash to `wire_sha256`, relative to the root.

    Args:
        wire_sha256: The lowercase hex SHA-256 of the bytes as received.

    Returns:
        `raw/blob/sha256=<h[0:2]>/<h[2:4]>/<h>`.
    """
    h = wire_sha256
    return f"{RAW_BLOB}/sha256={h[0:2]}/{h[2:4]}/{h}"


def location(root: str, key: str) -> str:
    """`key` resolved under `root`: a ledger table's URI, or a blob's path.

    Args:
        root: The store root, `Settings.store_uri`.
        key: A path relative to the root, such as `FETCH_LOG` or a blob key.

    Returns:
        `<root>/<key>`, with any trailing slash on `root` dropped.
    """
    return f"{root.rstrip('/')}/{key}"


def is_local(root: str) -> bool:
    """Whether `root` is a local path, not a URI such as `s3://…` or `file://…` (C2).

    Args:
        root: The store root, `Settings.store_uri`.

    Returns:
        `False` for a root with a URI scheme: stage S1.3 writes local roots only.
    """
    return "://" not in root


def is_capture_root(root: str) -> bool:
    """Whether `root` is a capture root: a local root that holds `ledger/` or `raw/` (C10).

    Args:
        root: The store root, `Settings.store_uri`.

    Returns:
        `True` for a capture root; always `False` for a URI root, such as `s3://`.
    """
    if not is_local(root):
        return False
    base = Path(root)
    return (base / "ledger").exists() or (base / "raw").exists()


def as_built_tables(root: str) -> list[str]:
    """The as-built tables a local `root` holds: `state` and each `<program>/observations` (C10).

    Args:
        root: The store root, `Settings.store_uri`.

    Returns:
        Their paths relative to the root, in registry order after `state`; `[]` for a URI
        root, such as `s3://`, or a root that holds none.
    """
    if not is_local(root):
        return []
    base = Path(root)
    candidates = ["state", *(f"{program}/observations" for program in REGISTRY)]
    return [path for path in candidates if (base / path).exists()]
