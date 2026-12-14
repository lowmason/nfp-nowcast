"""Tests for nfp_lookups.paths — base-dir discovery, store location, layout."""

from pathlib import Path

import pytest
from nfp_lookups import paths
from nfp_lookups.paths import (
    StoreIsolationError,
    _find_base_dir,
    dotenv_path,
    is_canonical_store,
    legacy_store_path,
)


@pytest.fixture(autouse=True)
def _isolate_paths_module():
    """Undo any ``reload(nfp_lookups.paths)`` a test in this module performs: a reload
    recomputes the import-time constants (``BASE_DIR``, ``DATA_DIR``, the artifact roots)
    from the test's environment, and left in place they would leak into later tests.
    """
    snapshot = dict(paths.__dict__)
    yield
    paths.__dict__.clear()
    paths.__dict__.update(snapshot)


def test_is_canonical_store_matches_canonical_uri():
    assert is_canonical_store("s3://example-bucket/store") is True
    assert is_canonical_store("s3://example-bucket/store/") is True
    assert is_canonical_store("s3://example-bucket/store-rebuild") is False
    assert is_canonical_store("s3://example-bucket/store-rebuild/") is False
    # s3a:// scheme is handled identically (docstring claims it)
    assert is_canonical_store("s3a://example-bucket/store") is True
    assert is_canonical_store("s3a://example-bucket/store-rebuild") is False


def test_is_canonical_store_false_for_local_paths(tmp_path):
    assert is_canonical_store(tmp_path) is False
    assert is_canonical_store(str(tmp_path / "store")) is False


class TestFindBaseDir:
    def test_env_override_wins(self, monkeypatch, tmp_path):
        monkeypatch.setenv("NFP_BASE_DIR", str(tmp_path))
        assert _find_base_dir() == tmp_path.resolve()

    def test_env_override_expands_user(self, monkeypatch):
        monkeypatch.setenv("NFP_BASE_DIR", "~/somewhere")
        assert _find_base_dir() == (Path.home() / "somewhere").resolve()

    def test_marker_discovery_finds_workspace_root(self, monkeypatch):
        monkeypatch.delenv("NFP_BASE_DIR", raising=False)
        root = _find_base_dir()
        assert (root / "packages").is_dir()
        assert (root / "pyproject.toml").is_file()

    def test_fallback_depth_matches_editable_layout(self):
        # parents[4] above src/nfp_lookups/paths.py is the workspace root,
        # so the fixed-depth fallback agrees with marker discovery.
        assert Path(paths.__file__).resolve().parents[4] == paths.BASE_DIR


class TestDerivedLayout:
    def test_paths_hang_off_base_dir(self):
        assert paths.DATA_DIR == paths.BASE_DIR / "data"
        assert paths.STORE_DIR == paths.DATA_DIR / "store"
        assert paths.DOWNLOADS_DIR == paths.DATA_DIR / "downloads"
        assert paths.INTERMEDIATE_DIR == paths.DATA_DIR / "intermediate"
        assert paths.INDICATORS_DIR == paths.DATA_DIR / "indicators"
        assert paths.OUTPUT_DIR == paths.BASE_DIR / "output"

    def test_release_dates_artifacts(self):
        assert paths.RELEASES_DIR == paths.DOWNLOADS_DIR / "releases"
        assert paths.RELEASE_DATES_PATH == paths.INTERMEDIATE_DIR / "release_dates.parquet"
        assert paths.VINTAGE_DATES_PATH == paths.INTERMEDIATE_DIR / "vintage_dates.parquet"


_S3_CREDS = {"AWS_ACCESS_KEY_ID": "test-key", "AWS_SECRET_ACCESS_KEY": "test-secret"}


def _set_s3_creds(monkeypatch):
    for k, v in _S3_CREDS.items():
        monkeypatch.setenv(k, v)
    monkeypatch.delenv("AWS_REGION", raising=False)


class TestLegacyStorePath:
    def test_unset_raises_isolation_error(self, monkeypatch):
        monkeypatch.delenv("NFP_LEGACY_STORE_URI", raising=False)
        with pytest.raises(StoreIsolationError, match="NFP_LEGACY_STORE_URI"):
            legacy_store_path()

    def test_empty_raises_isolation_error(self, monkeypatch):
        monkeypatch.setenv("NFP_LEGACY_STORE_URI", "")
        with pytest.raises(StoreIsolationError):
            legacy_store_path()

    def test_isolation_error_is_a_file_not_found_error(self):
        assert issubclass(StoreIsolationError, FileNotFoundError)

    def test_local_path(self, monkeypatch, tmp_path):
        monkeypatch.setenv("NFP_LEGACY_STORE_URI", str(tmp_path / "store"))
        assert legacy_store_path() == tmp_path / "store"

    def test_resolved_at_call_time(self, monkeypatch, tmp_path):
        monkeypatch.setenv("NFP_LEGACY_STORE_URI", str(tmp_path / "a"))
        first = legacy_store_path()
        monkeypatch.setenv("NFP_LEGACY_STORE_URI", str(tmp_path / "b"))
        assert (first, legacy_store_path()) == (tmp_path / "a", tmp_path / "b")

    def test_s3_uri_selects_remote_upath(self, monkeypatch):
        _set_s3_creds(monkeypatch)
        monkeypatch.setenv("NFP_LEGACY_STORE_URI", "s3://test-bucket/store")
        loc = legacy_store_path()
        assert paths.is_remote(loc)
        assert str(loc) == "s3://test-bucket/store"

    def test_remote_path_joins_preserve_uri(self, monkeypatch):
        _set_s3_creds(monkeypatch)
        monkeypatch.setenv("NFP_LEGACY_STORE_URI", "s3://test-bucket/store")
        joined = legacy_store_path() / "source=ces" / "f.parquet"
        assert str(joined) == "s3://test-bucket/store/source=ces/f.parquet"

    def test_is_remote_false_for_plain_path(self):
        assert not paths.is_remote(Path("/tmp/store"))
        assert not paths.is_remote(paths.STORE_DIR)


class TestDotenvPath:
    def test_follows_nfp_base_dir(self, monkeypatch, tmp_path):
        monkeypatch.setenv("NFP_BASE_DIR", str(tmp_path))
        assert dotenv_path() == tmp_path.resolve() / ".env"

    def test_defaults_to_the_workspace_root(self, monkeypatch):
        monkeypatch.delenv("NFP_BASE_DIR", raising=False)
        assert dotenv_path() == paths.BASE_DIR / ".env"


def test_data_location_local_when_unset(monkeypatch):
    monkeypatch.delenv("NFP_DATA_URI", raising=False)
    from importlib import reload

    from nfp_lookups import paths

    reload(paths)
    assert paths.data_location() == paths.DATA_DIR
    assert paths.INDICATORS_DIR == paths.DATA_DIR / "indicators"


def test_data_location_remote_when_set(monkeypatch):
    monkeypatch.setenv("NFP_DATA_URI", "s3://example-bucket")
    from importlib import reload

    from nfp_lookups import paths

    reload(paths)
    loc = paths.data_location()
    assert paths.is_remote(loc)
    assert str(loc / "indicators").startswith("s3://example-bucket/indicators")
    # Module state is restored by the autouse _isolate_paths_module fixture.


class TestStorageOptions:
    def test_local_path_returns_none(self):
        assert paths.storage_options_for(Path("/tmp/store")) is None
        assert paths.storage_options_for(paths.STORE_DIR) is None

    def test_remote_options_carry_region_and_credentials_only(self, monkeypatch):
        _set_s3_creds(monkeypatch)
        monkeypatch.setenv("AWS_ENDPOINT_URL", "http://127.0.0.1:9000")  # retired: ignored
        monkeypatch.setenv("NFP_LEGACY_STORE_URI", "s3://test-bucket/store")
        assert paths.storage_options_for(legacy_store_path()) == {
            "aws_region": "us-east-1",
            "aws_access_key_id": "test-key",
            "aws_secret_access_key": "test-secret",
        }

    def test_region_env_respected(self, monkeypatch):
        _set_s3_creds(monkeypatch)
        monkeypatch.setenv("AWS_REGION", "eu-west-1")
        monkeypatch.setenv("NFP_LEGACY_STORE_URI", "s3://test-bucket/store")
        assert paths.storage_options_for(legacy_store_path())["aws_region"] == "eu-west-1"
