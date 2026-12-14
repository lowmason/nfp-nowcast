"""Workspace test bootstrap and store isolation (specs/bls-stats-merge.md M13, P11).

The repository-root ``.env`` is loaded once, here, before any package import; then
``nfp_lookups.paths`` is imported so its import-time constants (``BASE_DIR``,
``DATA_DIR``, the consumer artifact roots) come from the real environment rather than
from a test's isolated one.

For every test not marked ``real_store`` the ``_isolate_store`` fixture:

- points ``NFP_STORE_URI`` and ``NFP_BASE_DIR`` at a fresh temporary directory (never
  merely deletes them: the ``NFP_STORE_URI`` default is the interim durable store under
  ``NFP_BASE_DIR``);
- removes every ``AWS_*`` variable, ``NFP_LEGACY_STORE_URI``, every other ``NFP_*_URI``
  and ``NFP_CONSENSUS_PATH``;
- points ``AWS_CONFIG_FILE`` and ``AWS_SHARED_CREDENTIALS_FILE`` at files that do not exist
  and sets ``AWS_EC2_METADATA_DISABLED``, so botocore and delta-rs find no credentials
  (Polars' object_store ignores that variable and probes instance metadata, so it is
  choked instead);
- refuses ``dotenv.load_dotenv`` of the repository ``.env`` (scripts that tests import
  call it at import time), so nothing puts them back;
- chokes the s3fs call funnel, Delta table open, ``DeltaTable.create`` and
  ``DeltaTable.is_deltatable``, botocore client creation, ``write_deltalake`` and Polars'
  cloud-I/O funnel. Each raises :class:`~nfp_lookups.paths.StoreIsolationError` for an
  ``s3://`` target unless the endpoint is loopback (the in-process double, P11).
  ``write_deltalake`` and the Polars funnel are choked in every module global bound to
  them, so a ``from ... import`` binding taken at import time is covered too.

``real_store`` tests (read-only, live roots) are exempt and see the session environment.
The ``s3_double`` fixture serves the loopback moto server with fake credentials. The
``legacy_bridge`` fixture gives a legacy ``real_store`` test the bridge: it skips the test when
``NFP_LEGACY_STORE_URI`` is unset, and fails it when the variable is set but unreadable.
"""

from __future__ import annotations

import functools
import inspect
import os
import socket
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

import dotenv
import pytest

_REPO_ENV = (Path(__file__).resolve().parent / ".env").resolve()
dotenv.load_dotenv(_REPO_ENV)

import nfp_lookups.paths  # noqa: E402,F401  (pin import-time constants to the real environment)
from nfp_lookups.paths import StoreIsolationError  # noqa: E402

_LOOPBACK = frozenset({"127.0.0.1", "localhost", "::1"})
_S3_SCHEMES = ("s3://", "s3a://")
_ENDPOINT_KEYS = frozenset({"aws_endpoint_url", "aws_endpoint", "endpoint_url", "endpoint"})
_TEST_CREDENTIALS = {
    "AWS_ACCESS_KEY_ID": "testing",
    "AWS_SECRET_ACCESS_KEY": "testing",
    "AWS_REGION": "us-east-1",
}
_ISOLATION: dict[str, bool] = {"active": False}
"""Set while an unmarked test runs (``_isolate_store``; monkeypatch restores it). The binding
guards refuse only while it is set, so a guard that a module imported mid-test bound to itself
passes through in a later ``real_store`` test."""


def _is_loopback(endpoint: object) -> bool:
    return bool(endpoint) and urlparse(str(endpoint)).hostname in _LOOPBACK


def _endpoint_in(options: object) -> object:
    for key, value in dict(options or {}).items():
        if str(key).lower() in _ENDPOINT_KEYS:
            return value
    return None


def _refusal(what: str) -> StoreIsolationError:
    return StoreIsolationError(
        f"store isolation: an unmarked test reached {what}; mark it "
        "@pytest.mark.real_store if the access is intentional and read-only"
    )


def _check_s3(target: object, options: object, what: str) -> None:
    """Refuse a non-loopback ``s3://`` path or URI with the isolation error."""
    if isinstance(target, str | os.PathLike) and str(target).startswith(_S3_SCHEMES):
        if not _is_loopback(_endpoint_in(options)):
            raise _refusal(what)


def _s3_targets(source: object) -> list[str]:
    """The ``s3://`` strings in a Polars source or sink target (one path or a list of them)."""
    items = source if isinstance(source, list | tuple) else [source]
    return [item for item in items if isinstance(item, str) and item.startswith(_S3_SCHEMES)]


def _patch_bindings(monkeypatch, name: str, original: object, guard: object) -> int:
    """Rebind every loaded module's global ``name`` that is ``original`` to ``guard``.

    Returns how many modules were patched; monkeypatch restores each one at teardown.
    """
    patched = 0
    for module in list(sys.modules.values()):
        namespace = getattr(module, "__dict__", None)
        if isinstance(namespace, dict) and namespace.get(name) is original:
            monkeypatch.setattr(module, name, guard)
            patched += 1
    return patched


def _isolate_environment(monkeypatch, tmp_path_factory) -> None:
    root = tmp_path_factory.mktemp("isolated")
    monkeypatch.setenv("NFP_BASE_DIR", str(root / "base"))
    monkeypatch.setenv("NFP_STORE_URI", str(root / "store"))
    for name in list(os.environ):
        if (
            name.startswith("AWS_")
            or name == "NFP_CONSENSUS_PATH"
            or (name.startswith("NFP_") and name.endswith("_URI") and name != "NFP_STORE_URI")
        ):
            monkeypatch.delenv(name)
    # After the loop, which would delete them: credential sources outside the environment.
    # A client no choke covers must find no AWS config or credentials file and no instance
    # metadata either.
    nowhere = root / "no-aws"
    monkeypatch.setenv("AWS_CONFIG_FILE", str(nowhere / "config"))
    monkeypatch.setenv("AWS_SHARED_CREDENTIALS_FILE", str(nowhere / "credentials"))
    monkeypatch.setenv("AWS_EC2_METADATA_DISABLED", "true")


def _refuse_repository_dotenv(monkeypatch) -> None:
    real_load = dotenv.load_dotenv

    def _guarded(dotenv_path=None, stream=None, *args, **kwargs):
        if stream is None and (dotenv_path is None or Path(dotenv_path).resolve() == _REPO_ENV):
            return False
        return real_load(dotenv_path, stream, *args, **kwargs)

    monkeypatch.setattr(dotenv, "load_dotenv", _guarded)


def _choke_s3fs(monkeypatch) -> None:
    try:
        import s3fs
    except ImportError:  # no s3fs installed: no s3fs path to a store
        return
    original = s3fs.S3FileSystem._call_s3

    async def _guarded_call_s3(self, *args, **kwargs):
        endpoint = getattr(self, "endpoint_url", None) or (
            getattr(self, "client_kwargs", None) or {}
        ).get("endpoint_url")
        if _is_loopback(endpoint):
            return await original(self, *args, **kwargs)
        raise _refusal("s3fs network I/O")

    def _cache_miss(self, *args, **kwargs):
        return None  # a dircache hit would bypass _call_s3

    monkeypatch.setattr(s3fs.S3FileSystem, "_call_s3", _guarded_call_s3)
    monkeypatch.setattr(s3fs.S3FileSystem, "_ls_from_cache", _cache_miss)


@functools.cache
def _delta_write_guard() -> tuple[object, object]:
    """``write_deltalake`` and its call-site guard, built once per session."""
    import deltalake.writer.writer as writer

    original = writer.write_deltalake

    def write_deltalake(table_or_uri, *args, **kwargs):
        if _ISOLATION["active"]:
            _check_s3(table_or_uri, kwargs.get("storage_options"), "a Delta write")
        return original(table_or_uri, *args, **kwargs)

    return original, write_deltalake


def _choke_delta(monkeypatch) -> None:
    try:
        import deltalake
    except ImportError:
        return
    table = deltalake.DeltaTable
    original_init = table.__init__
    original_create = table.__dict__["create"].__func__
    original_is_deltatable = table.__dict__["is_deltatable"].__func__
    create_signature = inspect.signature(original_create)

    def _guarded_init(self, table_uri, *args, **kwargs):
        options = kwargs.get("storage_options", args[1] if len(args) > 1 else None)
        _check_s3(table_uri, options, "a Delta table open")
        original_init(self, table_uri, *args, **kwargs)

    def _guarded_create(cls, *args, **kwargs):
        # DeltaTable.create commits the table before it constructs one: __init__ is too late.
        bound = create_signature.bind_partial(cls, *args, **kwargs).arguments
        _check_s3(bound.get("table_uri"), bound.get("storage_options"), "a Delta table create")
        return original_create(cls, *args, **kwargs)

    def _guarded_is_deltatable(table_uri, storage_options=None):
        _check_s3(table_uri, storage_options, "a Delta table probe")
        return original_is_deltatable(table_uri, storage_options)

    monkeypatch.setattr(table, "__init__", _guarded_init)
    monkeypatch.setattr(table, "create", classmethod(_guarded_create))
    monkeypatch.setattr(table, "is_deltatable", staticmethod(_guarded_is_deltatable))
    original_write, guarded_write = _delta_write_guard()
    _patch_bindings(monkeypatch, "write_deltalake", original_write, guarded_write)


def _choke_botocore(monkeypatch) -> None:
    try:
        import botocore.session
    except ImportError:
        return
    original = botocore.session.Session.create_client

    def _guarded_create_client(self, service_name, *args, **kwargs):
        if not _is_loopback(kwargs.get("endpoint_url")):
            raise _refusal(f"creation of a botocore {service_name} client")
        return original(self, service_name, *args, **kwargs)

    monkeypatch.setattr(botocore.session.Session, "create_client", _guarded_create_client)


@functools.cache
def _polars_funnel_guard() -> tuple[object, object]:
    """Polars' cloud-I/O funnel and its call-site guard, built once per session.

    Every Polars read, scan, write and sink of a cloud path resolves its credential provider
    here before any I/O. Polars' object_store ignores ``AWS_EC2_METADATA_DISABLED`` and
    probes instance metadata, so starving it of credentials is not enough. The guard checks
    every listed path and the one Polars itself resolves credentials for
    (``_first_scan_path``): a partitioned write or sink passes a ``PartitionBy``, whose base
    path only that helper unwraps.
    """
    from polars.io.cloud import _utils
    from polars.io.cloud.credential_provider import _builder

    original = getattr(_builder, "_init_credential_provider_builder", None)
    first_scan_path = getattr(_utils, "_first_scan_path", None)
    if original is None or first_scan_path is None:
        raise RuntimeError(
            "store isolation cannot find Polars' _init_credential_provider_builder or "
            "_first_scan_path; re-derive the Polars choke for this Polars version "
            "(specs/bls-stats-merge.md M13)"
        )

    def _init_credential_provider_builder(
        credential_provider, source, storage_options, caller_name
    ):
        if (
            _ISOLATION["active"]
            and (_s3_targets(source) or _s3_targets(first_scan_path(source)))
            and not _is_loopback(_endpoint_in(storage_options))
        ):
            raise _refusal(f"Polars native S3 I/O ({caller_name})")
        return original(credential_provider, source, storage_options, caller_name)

    return original, _init_credential_provider_builder


def _choke_polars(monkeypatch) -> None:
    original, guard = _polars_funnel_guard()
    if not _patch_bindings(monkeypatch, "_init_credential_provider_builder", original, guard):
        raise RuntimeError(
            "store isolation found no module bound to Polars' cloud-I/O funnel; "
            "re-derive the Polars choke (specs/bls-stats-merge.md M13)"
        )


@pytest.fixture(autouse=True)
def _isolate_store(request, monkeypatch, tmp_path_factory):
    """Isolate every test not marked ``real_store`` (see the module docstring)."""
    if request.node.get_closest_marker("real_store") is not None:
        return
    monkeypatch.setitem(_ISOLATION, "active", True)
    _isolate_environment(monkeypatch, tmp_path_factory)
    _refuse_repository_dotenv(monkeypatch)
    _choke_s3fs(monkeypatch)
    _choke_delta(monkeypatch)
    _choke_botocore(monkeypatch)
    _choke_polars(monkeypatch)


@dataclass(frozen=True)
class S3Double:
    """The loopback in-process S3 double (moto server, P11), reachable despite isolation."""

    endpoint_url: str

    @property
    def credentials(self) -> dict[str, str]:
        """Fake credentials and region the double accepts, as Delta storage options."""
        return dict(_TEST_CREDENTIALS)

    def client(self):
        """A boto3 S3 client on the double."""
        import boto3

        return boto3.client(
            "s3",
            endpoint_url=self.endpoint_url,
            region_name=_TEST_CREDENTIALS["AWS_REGION"],
            aws_access_key_id=_TEST_CREDENTIALS["AWS_ACCESS_KEY_ID"],
            aws_secret_access_key=_TEST_CREDENTIALS["AWS_SECRET_ACCESS_KEY"],
        )

    def make_bucket(self, prefix: str) -> str:
        """Create a uniquely named bucket and return its name."""
        name = f"{prefix}-{uuid.uuid4().hex[:8]}"
        self.client().create_bucket(Bucket=name)
        return name


def _free_loopback_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture(scope="session")
def _s3_double_server():
    from moto.server import ThreadedMotoServer

    port = _free_loopback_port()
    server = ThreadedMotoServer(ip_address="127.0.0.1", port=port, verbose=False)
    server.start()
    yield f"http://127.0.0.1:{port}"
    server.stop()


@pytest.fixture
def s3_double(_s3_double_server, monkeypatch) -> S3Double:
    """The in-process S3 double on a loopback port, with fake credentials in the environment.

    Tests pass ``s3_double.endpoint_url`` to the code under test programmatically
    (``AWS_ENDPOINT_URL`` is retired); the fake credentials let boto3 and Delta sign
    requests without touching any real credential source.
    """
    for name, value in _TEST_CREDENTIALS.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("AWS_DEFAULT_REGION", _TEST_CREDENTIALS["AWS_REGION"])
    return S3Double(_s3_double_server)


@pytest.fixture
def legacy_bridge() -> Path:
    """The legacy store bridge, for a legacy ``real_store`` test that reads it (M13).

    It skips the test only when ``NFP_LEGACY_STORE_URI`` is unset, and fails it when the
    variable is set but its root is missing or holds no parquet, so a moved or emptied export
    fails the tests that read it rather than skipping them (plan 21's final review, #8).
    """
    if not os.environ.get("NFP_LEGACY_STORE_URI"):
        pytest.skip("legacy store bridge not configured (NFP_LEGACY_STORE_URI unset)")
    store = nfp_lookups.paths.legacy_store_path()
    if not (store.exists() and next(store.glob("**/*.parquet"), None) is not None):
        pytest.fail(f"NFP_LEGACY_STORE_URI is set, but {store} is missing or holds no parquet")
    return store
