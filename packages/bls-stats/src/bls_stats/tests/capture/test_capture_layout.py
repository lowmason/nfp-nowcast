"""The capture layout (stage S1.3 C2): 7d paths under a root."""

import hashlib

from bls_stats.capture.layout import (
    FETCH_LOG,
    FILE_VINTAGE,
    as_built_tables,
    blob_key,
    is_capture_root,
    is_local,
    location,
)


def test_blob_key_is_the_7d_path() -> None:
    h = hashlib.sha256(b"x").hexdigest()
    assert blob_key(h) == f"raw/blob/sha256={h[:2]}/{h[2:4]}/{h}"


def test_location_joins_a_key_under_the_root() -> None:
    assert location("/data/store/", FETCH_LOG) == "/data/store/ledger/fetch_log"
    assert location("/data/store", FILE_VINTAGE) == "/data/store/ledger/file_vintage"


def test_a_capture_root_holds_ledger_or_raw(tmp_path) -> None:  # BLS F3; C10
    root = tmp_path / "store"
    assert not is_capture_root(str(root))  # absent
    root.mkdir()
    assert not is_capture_root(str(root))  # empty
    (root / "raw").mkdir()
    assert is_capture_root(str(root))
    other = tmp_path / "other"
    (other / "ledger").mkdir(parents=True)
    assert is_capture_root(str(other))
    assert not is_capture_root("s3://bucket/prefix")  # local roots only


def test_as_built_tables_names_state_and_each_observations_table(tmp_path) -> None:  # C10
    root = tmp_path / "store"
    assert as_built_tables(str(root)) == []
    (root / "state").mkdir(parents=True)
    (root / "qcew" / "observations").mkdir(parents=True)
    (root / "ces" / "observations").mkdir(parents=True)
    assert as_built_tables(str(root)) == ["state", "ces/observations", "qcew/observations"]
    assert as_built_tables("s3://bucket/prefix") == []


def test_only_a_path_is_a_local_root() -> None:  # C2: stage S1.3 writes local roots only
    assert is_local("/data/store") and is_local("data/store")
    assert not is_local("s3://bucket/store") and not is_local("file:///data/store")
