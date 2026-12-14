import uuid

from bls_stats.core.config import Settings
from bls_stats.storage.doctor import (
    CheckResult,
    check_conditional_put,
    check_deltalake,
    check_env,
    check_object_lock,
    check_store,
    check_versioning,
)
from botocore.exceptions import ClientError


def test_check_env_warns_not_fails_on_optional() -> None:  # C-6
    results = {c.name: c for c in check_env(Settings())}  # all defaults
    assert results["api_key"].ok is True and results["api_key"].warn is True
    assert results["store_uri"].ok is True and results["store_uri"].warn is True
    assert results["contact_email"].ok is True and results["contact_email"].warn is True


def test_check_env_passes_with_real_config() -> None:
    s = Settings(
        store_uri="s3://bls-stats/store",
        contact_email="me@example.org",
        contact_email_is_default=False,
        api_key="k",
    )
    assert all(r.ok for r in check_env(s))


def test_check_deltalake_importable() -> None:
    assert check_deltalake().ok is True


def test_conditional_put_skips_on_local_store() -> None:
    r = check_conditional_put(Settings(store_uri="./data/store"))
    assert r.ok is True and r.detail == "skipped: interim local store (Req 7b)"


def test_conditional_put_against_s3_double(s3_double) -> None:
    """P11: the probe runs unmarked against the loopback double; the endpoint is passed in code."""
    bucket = s3_double.make_bucket("bls-stats-doctor")
    r = check_conditional_put(
        Settings(store_uri=f"s3://{bucket}/store", endpoint_url=s3_double.endpoint_url)
    )
    assert r.ok is True and "supported" in r.detail


def test_conditional_put_probe_uses_store_prefix(monkeypatch) -> None:  # C-17
    from bls_stats.core.config import Settings
    from bls_stats.storage import doctor
    from botocore.exceptions import ClientError

    captured = {}

    class FakeS3:
        def put_object(self, Bucket, Key, Body, IfNoneMatch):
            captured.setdefault("bucket", Bucket)
            captured.setdefault("key", Key)
            if "n" not in captured:
                captured["n"] = 1
                return {}
            raise ClientError({"ResponseMetadata": {"HTTPStatusCode": 412}}, "PutObject")

        def delete_object(self, Bucket, Key):
            pass

    monkeypatch.setattr("boto3.client", lambda *a, **k: FakeS3())
    s = Settings(store_uri="s3://mybucket/prefix/store", endpoint_url="http://localhost:9000")
    doctor.check_conditional_put(s)
    assert captured["bucket"] == "mybucket"
    assert captured["key"].startswith("prefix/store/ops/doctor/probe-")  # Req 7b's prefix


def test_conditional_put_not_honored_is_a_hard_fail_with_no_fallback(monkeypatch) -> None:
    """Req 7a: a store that accepts the second PUT is unsupported; no fallback is offered."""

    class AcceptsEveryPut:
        def put_object(self, Bucket, Key, Body, IfNoneMatch):
            return {}

        def delete_object(self, Bucket, Key):
            pass

    monkeypatch.setattr("boto3.client", lambda *a, **k: AcceptsEveryPut())
    r = check_conditional_put(
        Settings(store_uri="s3://mybucket/store", endpoint_url="http://localhost:9000")
    )
    assert r.ok is False
    assert r.detail == (
        "NOT honored — an S3 store needs conditional writes; "
        "there is no unsafe-rename fallback (Req 7a)"
    )


def _on(s3_double, bucket: str) -> Settings:
    return Settings(store_uri=f"s3://{bucket}/store", endpoint_url=s3_double.endpoint_url)


def test_a_local_root_warns_and_skips_the_three_bucket_checks(tmp_path) -> None:  # Req 7b
    settings = Settings(store_uri=str(tmp_path / "store"))
    store_uri = {c.name: c for c in check_env(settings)}["store_uri"]
    assert store_uri.ok and store_uri.warn and "interim durable store" in store_uri.detail
    for check in (check_conditional_put, check_versioning, check_object_lock):
        result = check(settings)
        assert (result.ok, result.detail) == (True, "skipped: interim local store (Req 7b)")


def test_a_local_root_that_does_not_exist_is_reported_not_created(tmp_path) -> None:
    root = tmp_path / "store"
    result = check_store(Settings(store_uri=str(root)))
    assert result.ok and result.warn and "the first `bls-stats sweep` creates it" in result.detail
    assert not root.exists()


def test_store_reads_ledger_file_vintage(tmp_path) -> None:  # C11
    root = tmp_path / "store"
    as_built = root / "state" / "ledger" / "_delta_log"
    as_built.mkdir(parents=True)
    (as_built / "00000000000000000000.json").write_text("not a delta log\n")
    settings = Settings(store_uri=str(root))
    result = check_store(settings)
    assert result.ok and not result.warn  # the as-built state/ledger is no longer read
    assert result.detail == f"reachable: {root}; no ledger/file_vintage yet"
    ledger = root / "ledger" / "file_vintage" / "_delta_log"
    ledger.mkdir(parents=True)
    (ledger / "00000000000000000000.json").write_text("not a delta log\n")
    result = check_store(settings)
    assert not result.ok and "ledger/file_vintage" in result.detail


def test_the_probe_key_lies_under_ops_doctor(s3_double) -> None:
    bucket = s3_double.make_bucket("bls-stats-doctor")
    client = s3_double.client()
    client.put_bucket_versioning(Bucket=bucket, VersioningConfiguration={"Status": "Enabled"})
    result = check_conditional_put(_on(s3_double, bucket))
    assert result.ok and not result.warn
    versions = client.list_object_versions(Bucket=bucket).get("Versions", [])
    keys = {version["Key"] for version in versions}  # the deleted probe keeps its versions
    assert len(keys) == 1 and keys.pop().startswith("store/ops/doctor/probe-")


def test_versioning_off_fails_and_on_passes(s3_double) -> None:
    bucket = s3_double.make_bucket("bls-stats-versioning")
    assert check_versioning(_on(s3_double, bucket)).ok is False
    s3_double.client().put_bucket_versioning(
        Bucket=bucket, VersioningConfiguration={"Status": "Enabled"}
    )
    assert check_versioning(_on(s3_double, bucket)).ok is True


def test_object_lock_absent_fails_and_enabled_passes(s3_double) -> None:
    plain = s3_double.make_bucket("bls-stats-plain")
    assert check_object_lock(_on(s3_double, plain)).ok is False
    locked = f"bls-stats-locked-{uuid.uuid4().hex[:8]}"
    s3_double.client().create_bucket(Bucket=locked, ObjectLockEnabledForBucket=True)
    result = check_object_lock(_on(s3_double, locked))
    assert result.ok and result.detail == "ObjectLockEnabled: Enabled"


def test_a_failed_probe_cleanup_warns_and_keeps_the_verdict(s3_double, monkeypatch) -> None:
    import boto3

    bucket = s3_double.make_bucket("bls-stats-cleanup")  # before boto3.client is wrapped
    real_client = boto3.client

    class CleanupFails:
        def __init__(self, inner) -> None:
            self._inner = inner

        def __getattr__(self, name):
            return getattr(self._inner, name)

        def delete_object(self, **kwargs):
            error = {"Error": {"Code": "AccessDenied"}, "ResponseMetadata": {"HTTPStatusCode": 403}}
            raise ClientError(error, "DeleteObject")

    monkeypatch.setattr("boto3.client", lambda *a, **k: CleanupFails(real_client(*a, **k)))
    result = check_conditional_put(_on(s3_double, bucket))
    assert result.ok is True and result.warn is True  # the verdict stands
    assert result.detail.startswith("supported (412 on overwrite); the probe's cleanup failed")


def test_run_all_is_req_7bs_checks_in_order(monkeypatch, tmp_path) -> None:
    from bls_stats.storage import doctor

    monkeypatch.setattr(doctor, "check_bls", lambda s: CheckResult("bls", True, "HTTP 200"))
    names = [r.name for r in doctor.run_all(Settings(store_uri=str(tmp_path / "store")))]
    assert names == [
        "contact_email",
        "store_uri",
        "api_key",
        "deltalake",
        "store",
        "conditional_put",
        "versioning",
        "object_lock",
        "bls",
    ]
