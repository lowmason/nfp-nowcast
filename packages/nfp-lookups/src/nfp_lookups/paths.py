"""Canonical data directory layout for the NFP project.

All path constants are derived from a single BASE_DIR (the repository root).
Other packages import these paths rather than constructing their own.

Set the ``NFP_BASE_DIR`` environment variable (before first import) to point
the layout at a different root, e.g. a snapshot or fixture directory.

Store roots (``specs/bls-stats-merge.md`` M10, M12):

- The producer store (``NFP_STORE_URI``) belongs to ``bls-stats``; nothing in the
  ``nfp-*`` packages reads it in stage S0.
- The legacy store the consumer reads until stage S5 is the read-only **bridge**: the
  exported ``store`` prefix of the retired object store, named by
  ``NFP_LEGACY_STORE_URI`` and resolved at call time by :func:`legacy_store_path`.
  Unset, it raises :class:`StoreIsolationError`; there is no local default.
- Remote roots (``s3://``) take ``AWS_ACCESS_KEY_ID``, ``AWS_SECRET_ACCESS_KEY`` and
  ``AWS_REGION`` (default ``us-east-1``). There is no endpoint override:
  ``AWS_ENDPOINT_URL`` is retired.

Remote locations are ``upath.UPath`` objects whose pathlib-style operations go through
s3fs; hand Polars I/O the matching options via :func:`storage_options_for`.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any


class StoreIsolationError(FileNotFoundError):
    """A store root was requested that the environment does not name or allow.

    Raised by :func:`legacy_store_path` when ``NFP_LEGACY_STORE_URI`` is unset, and by
    the root ``conftest.py`` isolation chokes when a test not marked ``real_store``
    reaches for an ``s3://`` root (``specs/bls-stats-merge.md`` M13). Subclasses
    ``FileNotFoundError`` so fsspec ``exists()`` probes degrade to ``False``.
    """


def _find_base_dir() -> Path:
    """Resolve the workspace root.

    Precedence: the ``NFP_BASE_DIR`` environment variable, then walking up
    from this file to the first directory containing both ``packages/`` and
    ``pyproject.toml`` (committed markers — ``data/`` is gitignored, so it
    cannot be relied on after a fresh clone), then a fixed-depth fallback
    for editable installs.
    """
    env = os.environ.get("NFP_BASE_DIR")
    if env:
        return Path(env).expanduser().resolve()

    candidate = Path(__file__).resolve()
    for parent in candidate.parents:
        if (parent / "packages").is_dir() and (parent / "pyproject.toml").is_file():
            return parent
    # Fallback: four levels above packages/nfp-lookups/src/nfp_lookups/
    return Path(__file__).resolve().parents[4]


BASE_DIR: Path = _find_base_dir()
DATA_DIR: Path = BASE_DIR / "data"
STORE_DIR: Path = DATA_DIR / "store"  # NFP_STORE_URI's default root (the producer store, M10)
DOWNLOADS_DIR: Path = DATA_DIR / "downloads"
INTERMEDIATE_DIR: Path = DATA_DIR / "intermediate"
OUTPUT_DIR: Path = BASE_DIR / "output"

# Release-dates pipeline artifacts (scraped BLS schedules → parquet)
RELEASES_DIR: Path = DOWNLOADS_DIR / "releases"


# ---------------------------------------------------------------------------
# Vintage store location (local dir or S3-compatible object storage)
# ---------------------------------------------------------------------------


def is_remote(path: Any) -> bool:
    """True if *path* points at object storage rather than the local fs."""
    return str(getattr(path, "protocol", "")) in ("s3", "s3a")


def is_canonical_store(path: Any) -> bool:
    """True if *path* is the legacy canonical store (``s3://example-bucket/store``).

    That store is retired (``specs/bls-stats-merge.md`` M12: its export is the
    read-only bridge). The predicate stays until stage S5 because the legacy write
    doors (``build_store``, ``write_rebuild_store``) still guard on
    it.

    A value is treated as the canonical store when it is a *remote* path
    whose URI ends in ``/store``. Remoteness is detected for both ``UPath``
    objects (via :func:`is_remote`, duck-typed on ``.protocol``) and plain
    ``str`` URIs beginning with ``s3://`` / ``s3a://`` — the latter matters
    because a caller may build the destination as a string.

    A scratch rebuild prefix (e.g. ``s3://example-bucket/store-rebuild``) and any
    local path return ``False``; rebuilds target a scratch prefix.
    """
    text = str(path)
    if not (is_remote(path) or text.startswith(("s3://", "s3a://"))):
        return False
    return text.rstrip("/").endswith("/store")


def legacy_store_path() -> Any:
    """Resolve the legacy store bridge from ``NFP_LEGACY_STORE_URI`` at call time.

    The bridge is the exported ``store`` prefix of the retired legacy object store
    (``specs/bls-stats-merge.md`` M12), read-only, and the default store root of every
    consumer reader until stage S5. Resolving at call time lets the root
    ``conftest.py`` fail an unmarked test closed by removing the variable (M13).

    Returns
    -------
    Path or UPath
        A local ``Path`` (``~`` expanded), or a credentialed ``UPath`` for ``s3://``.

    Raises
    ------
    StoreIsolationError
        If ``NFP_LEGACY_STORE_URI`` is unset or empty.
    """
    uri = os.environ.get("NFP_LEGACY_STORE_URI")
    if not uri:
        raise StoreIsolationError(
            "NFP_LEGACY_STORE_URI is not set: the legacy store bridge "
            "(specs/bls-stats-merge.md M12) is unconfigured. Set it in the repository "
            ".env, or mark the test @pytest.mark.real_store."
        )
    if uri.startswith(("s3://", "s3a://")):
        return upath_for(uri)
    return Path(uri).expanduser()


def dotenv_path() -> Path:
    """The repository-root ``.env``, resolved from ``NFP_BASE_DIR`` at call time.

    CLI entry callbacks load this file once (``specs/bls-stats-merge.md`` M10). Under
    pytest the root ``conftest.py`` points ``NFP_BASE_DIR`` at a temporary directory for
    unmarked tests, so a CLI invoked there loads nothing.

    Returns
    -------
    Path
        ``<base dir>/.env``; the file need not exist.
    """
    return _find_base_dir() / ".env"


def storage_options_for(path: Any) -> dict[str, str] | None:
    """Polars/object_store ``storage_options`` for *path*.

    Returns ``None`` for local paths (Polars default). For remote paths, builds the
    region and credential options from ``AWS_REGION`` (default ``us-east-1``),
    ``AWS_ACCESS_KEY_ID`` and ``AWS_SECRET_ACCESS_KEY``. There is no endpoint override
    (``AWS_ENDPOINT_URL`` is retired, ``specs/bls-stats-merge.md`` M10).
    """
    if not is_remote(path):
        return None
    options: dict[str, str] = {"aws_region": os.environ.get("AWS_REGION", "us-east-1")}
    key = os.environ.get("AWS_ACCESS_KEY_ID")
    secret = os.environ.get("AWS_SECRET_ACCESS_KEY")
    if key:
        options["aws_access_key_id"] = key
    if secret:
        options["aws_secret_access_key"] = secret
    return options


# ---------------------------------------------------------------------------
# Persistent non-store data artifacts (indicators, competitors, derived files)
# ---------------------------------------------------------------------------


def upath_for(uri: str) -> Any:
    """Build a credentialed UPath from env (shared by all *_location helpers)."""
    from upath import UPath  # deferred: s3fs only needed in remote mode

    return UPath(
        uri,
        key=os.environ.get("AWS_ACCESS_KEY_ID"),
        secret=os.environ.get("AWS_SECRET_ACCESS_KEY"),
    )


def output_root(arg: str) -> Any:
    """Resolve a CLI output-root argument to a Path (local) or credentialed UPath (s3://).

    Dev/eval scripts take their output root as argv; a local path (e.g. under ``/tmp``) or an
    ``s3://`` URI, never ``./data`` (plans/15 Task 11).
    """
    s = str(arg)
    if s.startswith(("s3://", "s3a://")):
        return upath_for(s)
    return Path(s).resolve()


def data_location() -> Any:
    """Root for PERSISTENT non-store data artifacts (indicators, competitors,
    derived release/vintage schedules).

    ``NFP_DATA_URI`` (e.g. ``s3://<bucket>``) selects object storage; unset selects
    the local ``DATA_DIR``. Returns ``Path`` or ``UPath`` — same credential contract
    as :func:`upath_for`. Bulky rebuild byproducts (downloads, the revisions
    intermediates) are NOT routed here; they use tempfile (plans/15 Tier C).
    """
    uri = os.environ.get("NFP_DATA_URI")
    return upath_for(uri) if uri else DATA_DIR


_DATA_ROOT = data_location()
INDICATORS_DIR = _DATA_ROOT / "indicators"
COMPETITORS_DIR = _DATA_ROOT / "competitors"
RELEASE_DATES_PATH = _DATA_ROOT / "intermediate" / "release_dates.parquet"
VINTAGE_DATES_PATH = _DATA_ROOT / "intermediate" / "vintage_dates.parquet"
