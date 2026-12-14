"""Pre-flight probes (ARCH §8 doctor; BLS Req 7b, as amended by merge stage S1.3 C11).

`doctor` runs Req 7b's checks and exits non-zero on any failed one. On a local root, the
interim durable store of Req 7a, it warns, naming that store, and skips the three bucket
checks; on an `s3://` root each bucket check is a hard fail. It never creates a root.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.core.config import Settings, storage_options
from bls_stats.core.http import build_client, get

INTERIM_STORE = (
    "the interim durable store (Req 7a): single writer; no versioning, Object Lock or "
    "conditional put until the cut-over"
)
"""What `doctor` says of a local root (Req 7b)."""

SKIPPED_LOCALLY = "skipped: interim local store (Req 7b)"
"""The detail of each bucket check on a local root."""


@dataclass(frozen=True)
class CheckResult:
    """Outcome of one `doctor` pre-flight probe.

    Attributes:
        name: Stable machine-readable check identifier (e.g. `"conditional_put"`), used as a
            dict key by callers that index results by name.
        ok: Whether the check passed. A probe that is skipped as not applicable (a bucket
            check on the local store) reports `ok=True` with a `"skipped: ..."` detail.
        detail: Human-readable explanation — the value observed, or the reason for failure.
        warn: A note beside the verdict: a placeholder or interim setting, or a probe's failed
            cleanup. It never turns a failure into a pass.
    """

    name: str
    ok: bool
    detail: str
    warn: bool = False


def check_env(settings: Settings) -> list[CheckResult]:
    """Check contact email, store URI, and API key configuration for production-readiness.

    Each sub-check warns and never fails. A default contact email is a BLS-etiquette problem,
    not a crash. A local `store_uri` is the interim durable store of Req 7a, named as such
    (Req 7b). A missing API key merely disables the `api_v2` fetch engine.

    Args:
        settings: Loaded application settings.

    Returns:
        Three `CheckResult`s named `"contact_email"`, `"store_uri"`, `"api_key"`.
    """
    local = not settings.store_uri.startswith("s3://")
    return [
        CheckResult(
            "contact_email",
            True,
            (
                settings.contact_email
                if not settings.contact_email_is_default
                else "BLS_CONTACT_EMAIL unset — using placeholder; BLS expects a real contact"
            ),
            warn=settings.contact_email_is_default,
        ),
        CheckResult(
            "store_uri",
            True,
            f"{settings.store_uri} is {INTERIM_STORE}" if local else settings.store_uri,
            warn=local,
        ),
        CheckResult(
            "api_key",
            True,
            "set" if settings.api_key else "BLS_API_KEY unset — api_v2 engine unavailable",
            warn=settings.api_key is None,
        ),
    ]


def check_deltalake() -> CheckResult:
    """Verify the `deltalake` package imports in this environment.

    Returns:
        `CheckResult` named `"deltalake"`; `detail` carries the installed version on success.
    """
    try:
        import deltalake

        return CheckResult("deltalake", True, f"deltalake {deltalake.__version__}")
    except Exception as exc:  # pragma: no cover - import failure environment-specific
        return CheckResult("deltalake", False, str(exc))


def check_store(settings: Settings) -> CheckResult:
    """Verify the store root reads, without creating it (Req 7b, as amended by S1.3 C11).

    A local root that does not exist yet passes with a warning, as one the first `bls-stats
    sweep` creates. Otherwise `ledger/file_vintage` is opened: an absent table passes, and one
    that does not read fails. The as-built `state/ledger` is no longer read.

    Args:
        settings: Loaded application settings.

    Returns:
        `CheckResult` named `"store"`.
    """
    from deltalake import DeltaTable
    from deltalake.exceptions import TableNotFoundError

    root = settings.store_uri
    if not root.startswith("s3://") and not Path(root).exists():
        detail = f"{root} does not exist yet; the first `bls-stats sweep` creates it"
        return CheckResult("store", True, detail, warn=True)
    uri = location(root, FILE_VINTAGE)
    try:
        DeltaTable(uri, storage_options=storage_options(settings) or None)
    except TableNotFoundError:
        return CheckResult("store", True, f"reachable: {root}; no {FILE_VINTAGE} yet")
    except Exception as exc:
        return CheckResult("store", False, f"{uri}: {exc}")
    return CheckResult("store", True, f"reachable: {root}")


def check_conditional_put(settings: Settings) -> CheckResult:
    """If-None-Match probe (Req 7b): an S3 store must honor conditional writes (Req 7a).

    Writes the same object key twice with `IfNoneMatch="*"`, which asks S3 to accept the PUT
    only if the key does not already exist. A store that honors conditional PUT lets
    `delta-rs` make commits that are safe under concurrent writers. A `412 Precondition
    Failed` on the second PUT proves it; a second success, or any other status, fails.

    The probe key is `<prefix>/ops/doctor/probe-<uuid>`, never under `raw/`. Its cleanup
    delete is caught on its own: a failure adds a note and the warning flag, and never changes
    the verdict. On a local root the check is skipped.

    Args:
        settings: Loaded application settings; `store_uri` selects S3 vs. local, and
            `endpoint_url` targets the in-process S3 test double (P11); production leaves
            it unset.

    Returns:
        `CheckResult` named `"conditional_put"`.
    """
    if not settings.store_uri.startswith("s3://"):
        return CheckResult("conditional_put", True, SKIPPED_LOCALLY)
    from botocore.exceptions import ClientError

    bucket, prefix = _bucket_and_prefix(settings.store_uri)
    key = f"{prefix}ops/doctor/probe-{uuid.uuid4().hex}"
    try:
        s3 = _s3(settings)
        s3.put_object(Bucket=bucket, Key=key, Body=b"a", IfNoneMatch="*")
    except Exception as exc:
        return CheckResult("conditional_put", False, f"probe failed: {exc}")
    try:
        s3.put_object(Bucket=bucket, Key=key, Body=b"b", IfNoneMatch="*")
        result = CheckResult(
            "conditional_put",
            False,
            "NOT honored — an S3 store needs conditional writes; "
            "there is no unsafe-rename fallback (Req 7a)",
        )
    except ClientError as exc:
        code = exc.response["ResponseMetadata"]["HTTPStatusCode"]
        detail = "supported (412 on overwrite)" if code == 412 else f"odd status {code}"
        result = CheckResult("conditional_put", code == 412, detail)
    except Exception as exc:
        result = CheckResult("conditional_put", False, f"probe failed: {exc}")
    try:
        s3.delete_object(Bucket=bucket, Key=key)
    except Exception as exc:
        note = f"{result.detail}; the probe's cleanup failed ({exc}): delete {key} by hand"
        return replace(result, detail=note, warn=True)
    return result


def check_versioning(settings: Settings) -> CheckResult:
    """Read-only (Req 7b): bucket versioning must read `Enabled`. Skipped on a local root.

    Args:
        settings: Loaded application settings.

    Returns:
        `CheckResult` named `"versioning"`.
    """
    if not settings.store_uri.startswith("s3://"):
        return CheckResult("versioning", True, SKIPPED_LOCALLY)
    bucket, _ = _bucket_and_prefix(settings.store_uri)
    try:
        status = _s3(settings).get_bucket_versioning(Bucket=bucket).get("Status")
    except Exception as exc:
        return CheckResult("versioning", False, f"cannot read versioning: {exc}")
    detail = f"bucket versioning: {status or 'never enabled'}"
    return CheckResult("versioning", status == "Enabled", detail)


def check_object_lock(settings: Settings) -> CheckResult:
    """Read-only (Req 7b): the bucket's Object Lock must read `ObjectLockEnabled: Enabled`.

    S3 configures Object Lock per bucket, so this is a bucket-level check. Whether `raw/`
    objects carry retention stays Stage 12's open question (merge stage S6.2). Skipped on a
    local root.

    Args:
        settings: Loaded application settings.

    Returns:
        `CheckResult` named `"object_lock"`.
    """
    if not settings.store_uri.startswith("s3://"):
        return CheckResult("object_lock", True, SKIPPED_LOCALLY)
    from botocore.exceptions import ClientError

    bucket, _ = _bucket_and_prefix(settings.store_uri)
    try:
        config = _s3(settings).get_object_lock_configuration(Bucket=bucket)
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code", "unknown")
        return CheckResult("object_lock", False, f"no Object Lock configuration ({code})")
    except Exception as exc:
        return CheckResult("object_lock", False, f"cannot read Object Lock: {exc}")
    enabled = config.get("ObjectLockConfiguration", {}).get("ObjectLockEnabled")
    return CheckResult("object_lock", enabled == "Enabled", f"ObjectLockEnabled: {enabled}")


def check_bls(settings: Settings) -> CheckResult:
    """Verify `download.bls.gov` is reachable with a lightweight `HEAD` request.

    Args:
        settings: Loaded application settings (HTTP client config: contact email, timeouts).

    Returns:
        `CheckResult` named `"bls"`; `ok` iff the response status is 200.
    """
    try:
        client = build_client(settings, timeout=30.0)
        resp = get(client, "https://download.bls.gov/pub/time.series/jt/", method="HEAD")
        return CheckResult("bls", resp.status_code == 200, f"HTTP {resp.status_code}")
    except Exception as exc:
        return CheckResult("bls", False, str(exc))


def run_all(settings: Settings) -> list[CheckResult]:
    """Run every pre-flight probe in Req 7b's order.

    The order is `contact_email`, `store_uri`, `api_key`, `deltalake`, `store`,
    `conditional_put`, `versioning`, `object_lock`, `bls`: the full `bls-stats doctor`
    battery (ARCH §8), run before deployment or when diagnosing an environment.

    Args:
        settings: Loaded application settings.

    Returns:
        All `CheckResult`s concatenated, in probe order.
    """
    return [
        *check_env(settings),
        check_deltalake(),
        check_store(settings),
        check_conditional_put(settings),
        check_versioning(settings),
        check_object_lock(settings),
        check_bls(settings),
    ]


def _bucket_and_prefix(store_uri: str) -> tuple[str, str]:
    """`s3://bucket/a/b` as `("bucket", "a/b/")`; the prefix is empty at the bucket's top."""
    bucket, _, prefix = store_uri.removeprefix("s3://").partition("/")
    prefix = prefix.strip("/")
    return bucket, f"{prefix}/" if prefix else ""


def _s3(settings: Settings) -> Any:
    """A boto3 S3 client; `endpoint_url` reaches the in-process double in tests (P11)."""
    import boto3

    return boto3.client("s3", endpoint_url=settings.endpoint_url)
