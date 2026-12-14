"""Environment-driven settings (ARCH §10), read from `os.environ` only.

The repository-root `.env` is loaded once by the CLI entry callback (`bls_stats.cli.main`)
and by the workspace `conftest.py` for tests; this module never loads a dotenv file
(`specs/bls-stats-merge.md` P10), so a variable a caller removed stays removed.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def base_dir() -> Path:
    """Root for local fallbacks and the repository `.env`, resolved at call time (M10).

    Returns:
        `NFP_BASE_DIR` when set; else the first ancestor of this file holding both
        `packages/` and `pyproject.toml` (the workspace root of an editable install); else
        the working directory. Always absolute.
    """
    env = os.environ.get("NFP_BASE_DIR")
    if env:
        return Path(env).expanduser().resolve()
    for parent in Path(__file__).resolve().parents:
        if (parent / "packages").is_dir() and (parent / "pyproject.toml").is_file():
            return parent
    return Path.cwd().resolve()


def _default_store_uri() -> str:
    return str(base_dir() / "data" / "store")


@dataclass(frozen=True)
class Settings:
    """Resolved runtime configuration (ARCH §10). Immutable; construct via `load_settings`.

    Attributes:
        store_uri: Store root, from `NFP_STORE_URI`: a local path (the interim durable store
            of Req 7a) or `s3://bucket/prefix`. Defaults to `data/store` under `base_dir()`;
            `doctor` warns on a local path.
        contact_email: Contact address embedded in the HTTP `User-Agent` (ARCH §10).
        contact_email_is_default: `True` when `contact_email` fell back to the placeholder
            because `BLS_CONTACT_EMAIL` was unset or empty — `doctor` surfaces this as a
            warning.
        api_key: BLS API v2 key for the utility engine (ARCH §6.1), or `None` if unset.
        fred_api_key: FRED API key for the FRED and ALFRED clients (`core.fred`,
            `core.alfred`; P10), or `None` if unset or empty.
        log_level: stderr log verbosity, e.g. `"INFO"`.
        endpoint_url: S3 endpoint of the in-process test double (P11), passed
            programmatically; never read from the environment (`AWS_ENDPOINT_URL` is retired,
            P10). `None` uses AWS's default endpoint resolution.
    """

    store_uri: str = field(default_factory=_default_store_uri)
    contact_email: str = "research@example.com"
    contact_email_is_default: bool = True
    api_key: str | None = None
    fred_api_key: str | None = None
    log_level: str = "INFO"
    endpoint_url: str | None = None


def load_settings() -> Settings:
    """Build `Settings` from `os.environ` (P10: no dotenv file is read here).

    Returns:
        A `Settings` populated from `NFP_STORE_URI`, `BLS_CONTACT_EMAIL`, `BLS_API_KEY`,
        `FRED_API_KEY` and `BLS_LOG_LEVEL`; the store default resolves under `base_dir()`, an
        empty `FRED_API_KEY` counts as unset, and `endpoint_url` is always `None`.
    """
    email = os.getenv("BLS_CONTACT_EMAIL")
    return Settings(
        store_uri=os.getenv("NFP_STORE_URI", _default_store_uri()),
        contact_email=email or "research@example.com",
        contact_email_is_default=not email,
        api_key=os.getenv("BLS_API_KEY"),
        fred_api_key=os.getenv("FRED_API_KEY") or None,
        log_level=os.getenv("BLS_LOG_LEVEL", "INFO"),
    )


def storage_options(s: Settings) -> dict[str, str]:
    """Build delta-rs storage options for the store (Req 7a).

    Local paths need no S3 options at all. An `s3://` store always commits through S3's
    conditional writes (`aws_conditional_put=etag`), which make concurrent Delta commits safe.
    There is no single-writer unsafe-rename fallback (Req 7a): `doctor` hard-fails a store
    that does not honor conditional writes.

    Args:
        s: Resolved settings; `store_uri` and `endpoint_url` drive the decision.

    Returns:
        A dict of delta-rs storage option keys/values, empty for a local (non-`s3://`) store.
    """
    opts: dict[str, str] = {}
    if not s.store_uri.startswith("s3://"):
        return opts  # local store: no S3 options (the interim durable store, Req 7a)
    if s.endpoint_url:
        opts["AWS_ENDPOINT_URL"] = s.endpoint_url
        if s.endpoint_url.startswith("http://"):
            opts["AWS_ALLOW_HTTP"] = "true"
    opts["aws_conditional_put"] = "etag"
    return opts
