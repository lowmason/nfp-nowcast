from pathlib import Path

from bls_stats.core.config import Settings, base_dir, load_settings, storage_options


def test_defaults_when_env_absent(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("NFP_BASE_DIR", str(tmp_path))
    for var in ("NFP_STORE_URI", "BLS_CONTACT_EMAIL", "BLS_API_KEY", "FRED_API_KEY"):
        monkeypatch.delenv(var, raising=False)
    s = load_settings()
    assert s.store_uri == str(tmp_path.resolve() / "data" / "store")
    assert s.contact_email == "research@example.com"
    assert s.contact_email_is_default is True
    assert s.api_key is None
    assert s.fred_api_key is None
    assert s.endpoint_url is None


def test_reads_environment_only(monkeypatch, tmp_path: Path) -> None:
    """P10: the settings loader reads os.environ; dotenv files in the cwd are ignored."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("NFP_BASE_DIR", str(tmp_path / "base"))
    (tmp_path / ".env").write_text("NFP_STORE_URI=s3://from-dotenv/store\n")
    (tmp_path / ".project.env").write_text("NFP_STORE_URI=s3://from-project-env/store\n")
    monkeypatch.delenv("NFP_STORE_URI", raising=False)
    assert load_settings().store_uri == str((tmp_path / "base").resolve() / "data" / "store")
    monkeypatch.setenv("NFP_STORE_URI", "s3://from-environ/store")
    monkeypatch.setenv("BLS_CONTACT_EMAIL", "me@example.org")
    s = load_settings()
    assert s.store_uri == "s3://from-environ/store"
    assert s.contact_email == "me@example.org"
    assert s.contact_email_is_default is False


def test_retired_endpoint_variable_is_ignored(monkeypatch) -> None:
    monkeypatch.setenv("AWS_ENDPOINT_URL", "http://127.0.0.1:9000")
    assert load_settings().endpoint_url is None


def test_base_dir_prefers_env(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("NFP_BASE_DIR", str(tmp_path))
    assert base_dir() == tmp_path.resolve()


def test_base_dir_walks_to_the_workspace_root(monkeypatch) -> None:
    monkeypatch.delenv("NFP_BASE_DIR", raising=False)
    root = base_dir()
    assert (root / "packages" / "bls-stats").is_dir()
    assert (root / "pyproject.toml").is_file()


def test_storage_options_http_endpoint() -> None:
    s = Settings(store_uri="s3://bls-stats/store", endpoint_url="http://127.0.0.1:9000")
    opts = storage_options(s)
    assert opts["AWS_ENDPOINT_URL"] == "http://127.0.0.1:9000"
    assert opts["AWS_ALLOW_HTTP"] == "true"
    assert opts["aws_conditional_put"] == "etag"


def test_unsafe_rename_variable_is_ignored(monkeypatch) -> None:
    """Req 7a: the single-writer fallback is gone; an s3:// store always uses conditional put."""
    monkeypatch.setenv("BLS_S3_UNSAFE_RENAME", "true")
    opts = storage_options(
        Settings(store_uri="s3://bls-stats/store", endpoint_url="https://s3.example.com")
    )
    assert opts == {"AWS_ENDPOINT_URL": "https://s3.example.com", "aws_conditional_put": "etag"}


def test_empty_contact_email_counts_as_default(monkeypatch) -> None:
    """An empty BLS_CONTACT_EMAIL falls back to the placeholder, so doctor still warns."""
    monkeypatch.setenv("BLS_CONTACT_EMAIL", "")
    s = load_settings()
    assert s.contact_email == "research@example.com"
    assert s.contact_email_is_default is True


def test_storage_options_empty_for_local_store() -> None:
    assert storage_options(Settings()) == {}  # local path: no S3 commit options


def test_retired_metadata_cache_variable_is_ignored(monkeypatch) -> None:  # Req 2
    monkeypatch.setenv("BLS_METADATA_CACHE", "/nowhere/meta")
    assert not hasattr(load_settings(), "metadata_cache_dir")


def test_reads_fred_api_key(monkeypatch) -> None:  # P10
    monkeypatch.setenv("FRED_API_KEY", "fred-test-key")
    assert load_settings().fred_api_key == "fred-test-key"
    monkeypatch.setenv("FRED_API_KEY", "")
    assert load_settings().fred_api_key is None  # an empty key counts as unset
