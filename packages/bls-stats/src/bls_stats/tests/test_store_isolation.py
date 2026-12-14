"""Self-test for the workspace store isolation, producer side (V3; M13 and P11).

Checks what the workspace `conftest.py` guarantees producer code in a test not marked
`real_store`:
- the default store root is a per-test temporary directory;
- opening, creating, probing or writing an `s3://` Delta table raises the isolation error (a
  `FileNotFoundError` whose message starts "store isolation"), through a module-level
  `write_deltalake` binding too;
- so does creating a botocore client, or any Polars read, scan, write or sink of an `s3://`
  path, partitioned or not;
- the loopback in-process S3 double stays reachable through boto3, Polars and
  `DeltaTable.create`.

This module imports no `nfp_*` package (M1). The consumer half is
`packages/nfp-vintages/src/nfp_vintages/tests/test_store_safety_net.py`.
"""

import os
from pathlib import Path

import polars as pl
import pytest
from bls_stats.cli import app
from bls_stats.core.config import load_settings
from deltalake import write_deltalake  # a module-level binding, taken at import (M13)
from typer.testing import CliRunner

ISOLATION = "store isolation"
S3 = "s3://bls-stats-isolation/store"

# The only AWS_* names an unmarked test sees: the credential sources, pointed nowhere.
_AWS_REDIRECTS = frozenset(
    {"AWS_CONFIG_FILE", "AWS_SHARED_CREDENTIALS_FILE", "AWS_EC2_METADATA_DISABLED"}
)
_FRAME = pl.DataFrame({"a": [1, 2]})
# One call per Polars verb and format on an s3:// path, plus the partitioned write and sink
# (their target is a `PartitionBy`); each resolves credentials first.
_POLARS_S3_IO = {
    "read_parquet": lambda: pl.read_parquet(f"{S3}/x.parquet"),
    "scan_parquet": lambda: pl.scan_parquet(f"{S3}/x.parquet").collect(),
    "write_parquet": lambda: _FRAME.write_parquet(f"{S3}/x.parquet"),
    "sink_parquet": lambda: _FRAME.lazy().sink_parquet(f"{S3}/x.parquet"),
    "write_parquet_partitioned": lambda: _FRAME.write_parquet(f"{S3}/part", partition_by="a"),
    "sink_parquet_partitioned": lambda: _FRAME.lazy().sink_parquet(
        pl.PartitionBy(f"{S3}/part", key="a")
    ),
    "scan_csv": lambda: pl.scan_csv(f"{S3}/x.csv").collect(),
    "write_csv": lambda: _FRAME.write_csv(f"{S3}/x.csv"),
    "sink_csv": lambda: _FRAME.lazy().sink_csv(f"{S3}/x.csv"),
    "scan_ipc": lambda: pl.scan_ipc(f"{S3}/x.arrow").collect(),
    "sink_ipc": lambda: _FRAME.lazy().sink_ipc(f"{S3}/x.arrow"),
    "scan_ndjson": lambda: pl.scan_ndjson(f"{S3}/x.ndjson").collect(),
    "sink_ndjson": lambda: _FRAME.lazy().sink_ndjson(f"{S3}/x.ndjson"),
}


def _delta_schema():
    from deltalake import Field, Schema
    from deltalake.schema import PrimitiveType

    return Schema([Field("a", PrimitiveType("long"), nullable=True)])


def _double_options(s3_double) -> dict[str, str]:
    return {
        **s3_double.credentials,
        "aws_endpoint_url": s3_double.endpoint_url,
        "aws_allow_http": "true",
    }


def test_default_store_root_is_a_per_test_temporary_directory(tmp_path_factory) -> None:
    settings = load_settings()
    base = tmp_path_factory.getbasetemp()
    assert settings.store_uri == os.environ["NFP_STORE_URI"]
    assert Path(settings.store_uri).is_relative_to(base)


def test_delta_table_open_on_s3_is_refused() -> None:
    from deltalake import DeltaTable

    with pytest.raises(FileNotFoundError, match=ISOLATION):
        DeltaTable("s3://bls-stats-isolation/store/state/ledger")


def test_delta_write_on_s3_is_refused() -> None:
    with pytest.raises(FileNotFoundError, match=ISOLATION):
        pl.DataFrame({"a": [1]}).write_delta("s3://bls-stats-isolation/store/t")


def test_polars_delta_scan_on_s3_is_refused() -> None:
    with pytest.raises(FileNotFoundError, match=ISOLATION):
        pl.scan_delta("s3://bls-stats-isolation/store/t").collect()


def test_delta_table_create_on_s3_is_refused() -> None:
    from deltalake import DeltaTable

    with pytest.raises(FileNotFoundError, match="reached a Delta table create"):
        DeltaTable.create(f"{S3}/created", schema=_delta_schema())


def test_delta_table_probe_on_s3_is_refused() -> None:
    from deltalake import DeltaTable

    with pytest.raises(FileNotFoundError, match="reached a Delta table probe"):
        DeltaTable.is_deltatable(f"{S3}/probed")


def test_module_level_write_deltalake_binding_is_refused_as_a_write() -> None:
    with pytest.raises(FileNotFoundError, match="reached a Delta write"):
        write_deltalake(f"{S3}/written", _FRAME)


@pytest.mark.parametrize("call", sorted(_POLARS_S3_IO))
def test_polars_native_s3_io_is_refused(call: str) -> None:
    with pytest.raises(FileNotFoundError, match="reached Polars native S3 I/O"):
        _POLARS_S3_IO[call]()


def test_polars_funnel_refuses_a_partitioned_sinks_base_path() -> None:
    """The guard sees the `PartitionBy` base path that Polars resolves credentials for.

    It calls the funnel itself, so a regression fails here before any object_store I/O.
    """
    from polars.io.cloud.credential_provider import _builder

    target = pl.PartitionBy(f"{S3}/part", key="a")
    with pytest.raises(FileNotFoundError, match="reached Polars native S3 I/O"):
        _builder._init_credential_provider_builder("auto", target, None, "sink_parquet")


def test_boto3_client_creation_is_refused() -> None:
    import boto3

    with pytest.raises(FileNotFoundError, match=ISOLATION):
        boto3.client("s3", region_name="us-east-1")


def test_loopback_double_is_reachable(s3_double) -> None:
    bucket = s3_double.make_bucket("bls-stats-isolation")
    client = s3_double.client()
    client.put_object(Bucket=bucket, Key="probe", Body=b"ok")
    assert client.get_object(Bucket=bucket, Key="probe")["Body"].read() == b"ok"


def test_loopback_double_is_reachable_through_polars(s3_double) -> None:
    bucket = s3_double.make_bucket("bls-stats-isolation")
    target = f"s3://{bucket}/x.parquet"
    _FRAME.write_parquet(target, storage_options=_double_options(s3_double))
    assert pl.read_parquet(target, storage_options=_double_options(s3_double)).equals(_FRAME)


def test_loopback_double_accepts_a_delta_table_create(s3_double) -> None:
    from deltalake import DeltaTable

    bucket = s3_double.make_bucket("bls-stats-isolation")
    options = {**_double_options(s3_double), "aws_conditional_put": "etag"}
    table = DeltaTable.create(f"s3://{bucket}/t", schema=_delta_schema(), storage_options=options)
    assert table.version() == 0


def test_unmarked_cli_run_leaves_the_environment_isolated() -> None:
    result = CliRunner().invoke(app, ["ingest", "--program", "no-such-program"])
    assert result.exit_code == 2
    assert "NFP_LEGACY_STORE_URI" not in os.environ
    assert not [k for k in os.environ if k.startswith("AWS_") and k not in _AWS_REDIRECTS]
