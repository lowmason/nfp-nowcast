"""Self-test for the workspace store isolation, consumer side (V3, specs/bls-stats-merge.md M13).

The root ``conftest.py`` isolates every test not marked ``real_store``:
- ``NFP_STORE_URI`` and ``NFP_BASE_DIR`` point at a fresh temporary directory;
- ``AWS_*``, ``NFP_LEGACY_STORE_URI``, every other ``NFP_*_URI`` and ``NFP_CONSENSUS_PATH``
  are removed, and the AWS config and credential files point at nothing;
- the repository ``.env`` cannot be re-loaded;
- chokes on s3fs, Delta (open, create, probe and write), botocore and Polars' native S3 I/O
  raise :class:`nfp_lookups.paths.StoreIsolationError` for any non-loopback ``s3://`` target.

The producer half is ``packages/bls-stats/src/bls_stats/tests/test_store_isolation.py``: Delta,
botocore, Polars, the loopback double and the producer's default store root.
"""

import os
from pathlib import Path

import pytest
from nfp_lookups.paths import StoreIsolationError
from nfp_vintages.__main__ import app  # imported at collection, outside any test's isolation
from typer.testing import CliRunner

# The only AWS_* names an unmarked test sees: the credential sources, pointed nowhere.
_AWS_REDIRECTS = frozenset(
    {"AWS_CONFIG_FILE", "AWS_SHARED_CREDENTIALS_FILE", "AWS_EC2_METADATA_DISABLED"}
)


def test_unmarked_environment_is_isolated(tmp_path_factory):
    base = tmp_path_factory.getbasetemp()
    assert Path(os.environ["NFP_STORE_URI"]).is_relative_to(base)
    assert Path(os.environ["NFP_BASE_DIR"]).is_relative_to(base)
    assert not [k for k in os.environ if k.startswith("AWS_") and k not in _AWS_REDIRECTS]
    assert not [
        k for k in os.environ if k.startswith("NFP_") and k.endswith("_URI") and k != "NFP_STORE_URI"
    ]
    assert "NFP_CONSENSUS_PATH" not in os.environ


def test_unmarked_environment_has_no_aws_credential_source(tmp_path_factory):
    """Beneath the chokes, no credential source is left: boto3's chain and Polars' AWS
    credential provider both come up empty.

    The environment checks run first, so a red run fails before anything resolves
    credentials (a workstation may hold a live AWS login session in its home directory).
    """
    base = tmp_path_factory.getbasetemp()
    for name in ("AWS_CONFIG_FILE", "AWS_SHARED_CREDENTIALS_FILE"):
        redirected = Path(os.environ.get(name, ""))
        assert redirected.is_relative_to(base), f"{name} is not redirected"
        assert not redirected.exists()
    assert os.environ.get("AWS_EC2_METADATA_DISABLED") == "true"

    import boto3
    import polars as pl

    assert boto3.Session().get_credentials() is None
    with pytest.raises(Exception, match="did not receive any credentials"):
        pl.CredentialProviderAWS(region_name="us-east-1")()


def test_sever_blocks_any_remote_upath():
    """An s3 UPath's metadata probe degrades to False instead of reaching a store."""
    from upath import UPath

    assert UPath("s3://example-bucket/store/source=ces").exists() is False


def test_s3fs_read_and_write_raise_the_isolation_error():
    import s3fs

    fs = s3fs.S3FileSystem(anon=True)
    with pytest.raises(StoreIsolationError):
        fs.cat_file("example-bucket/store/source=ces/part-0.parquet")
    with pytest.raises(StoreIsolationError):
        fs.pipe_file("example-bucket/store/probe", b"a")


@pytest.mark.parametrize("call", ["read", "scan", "write", "sink", "sink_partitioned"])
def test_polars_native_s3_io_raises_the_isolation_error(call):
    """Polars' own S3 client is choked too: read, scan, write and sink of an s3:// path, and a
    partitioned sink (its target is a ``PartitionBy``)."""
    import polars as pl

    uri = "s3://isolation-probe/store/part-0.parquet"
    frame = pl.DataFrame({"a": [1]})
    calls = {
        "read": lambda: pl.read_parquet(uri),
        "scan": lambda: pl.scan_parquet(uri).collect(),
        "write": lambda: frame.write_parquet(uri),
        "sink": lambda: frame.lazy().sink_parquet(uri),
        "sink_partitioned": lambda: frame.lazy().sink_parquet(
            pl.PartitionBy("s3://isolation-probe/store/part", key="a")
        ),
    }
    with pytest.raises(StoreIsolationError):
        calls[call]()


def test_unmarked_legacy_reader_fails_closed():
    """The legacy reader's default path raises: NFP_LEGACY_STORE_URI was removed."""
    from nfp_ingest.vintage_store import read_vintage_store

    with pytest.raises(StoreIsolationError):
        read_vintage_store(source="ces", seasonally_adjusted=True)


@pytest.mark.parametrize(
    "call",
    [
        "capture_ces_print",
        "capture_qcew_quarter",
        "capture_ces_alfred_window",
        "append_to_vintage_store",
        "build_store",
        "write_rebuild_store",
    ],
)
def test_the_legacy_writers_refuse_to_default_to_the_bridge(call):
    """Each legacy writer refuses ``store_path=None`` before any I/O, rather than write the
    bridge, which only the export's read-only files protect (plan 21's final review, #9)."""
    from datetime import date

    import polars as pl
    from nfp_ingest.capture import (
        capture_ces_alfred_window,
        capture_ces_print,
        capture_qcew_quarter,
    )
    from nfp_ingest.vintage_store import append_to_vintage_store
    from nfp_vintages.build_store import build_store
    from nfp_vintages.rebuild_store import write_rebuild_store

    calls = {
        "capture_ces_print": lambda: capture_ces_print(date(2026, 2, 6), store_path=None),
        "capture_qcew_quarter": lambda: capture_qcew_quarter(date(2024, 6, 1), store_path=None),
        "capture_ces_alfred_window": lambda: capture_ces_alfred_window(
            through=date(2026, 2, 6), store_path=None
        ),
        "append_to_vintage_store": lambda: append_to_vintage_store(pl.DataFrame(), None),
        "build_store": lambda: build_store(store_path=None),
        "write_rebuild_store": lambda: write_rebuild_store(pl.DataFrame(), None),
    }
    with pytest.raises(ValueError, match=f"^{call} writes the legacy store, which is frozen"):
        calls[call]()


def test_repository_env_cannot_be_reloaded():
    """A script's import-time load_dotenv of the repository .env is refused."""
    import dotenv
    from nfp_lookups.paths import BASE_DIR

    assert dotenv.load_dotenv(BASE_DIR / ".env") is False
    assert dotenv.load_dotenv() is False
    assert "NFP_LEGACY_STORE_URI" not in os.environ


def test_unmarked_cli_run_leaves_the_environment_isolated():
    """The nfp-vintages entry callback loads <NFP_BASE_DIR>/.env, which isolation points at nothing."""
    result = CliRunner().invoke(app, ["snapshot", "--as-of", "2026-01-13"])
    assert result.exit_code == 2  # the day-12 check rejects the date after the callback ran
    assert "NFP_LEGACY_STORE_URI" not in os.environ
    assert not [k for k in os.environ if k.startswith("AWS_") and k not in _AWS_REDIRECTS]


@pytest.mark.real_store
def test_real_store_marked_test_keeps_the_bridge():
    """A real_store test is exempt: it keeps the session's NFP_LEGACY_STORE_URI."""
    from dotenv import dotenv_values
    from nfp_lookups.paths import BASE_DIR

    configured = dotenv_values(BASE_DIR / ".env").get("NFP_LEGACY_STORE_URI")
    if not configured:
        pytest.skip("no NFP_LEGACY_STORE_URI in the repository .env; nothing to assert")
    assert os.environ.get("NFP_LEGACY_STORE_URI") == configured


@pytest.mark.real_store
def test_real_store_tests_see_the_libraries_own_io_functions():
    """The chokes are per test: after unmarked tests, a real_store test sees Delta's and
    Polars' own functions, not the isolation guards."""
    import deltalake
    import deltalake.writer.writer as delta_writer
    import polars.io.parquet.functions as polars_parquet
    from polars.io.cloud.credential_provider import _builder

    assert deltalake.write_deltalake is delta_writer.write_deltalake
    assert delta_writer.write_deltalake.__module__ == "deltalake.writer.writer"
    funnel = _builder._init_credential_provider_builder
    assert polars_parquet._init_credential_provider_builder is funnel
    assert funnel.__module__ == "polars.io.cloud.credential_provider._builder"
    assert deltalake.DeltaTable.create.__func__.__module__ == "deltalake.table"
    assert deltalake.DeltaTable.is_deltatable.__module__ == "deltalake.table"
