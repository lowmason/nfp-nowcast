"""The raw archive writer (stage S1.3 C3; plan 24 R3), offline over `httpx.MockTransport`."""

import errno
import gzip
import hashlib
import os
import tempfile
from pathlib import Path

import httpx
import pytest
from bls_stats.capture.archive import ArchiveError, fetch_to_temp, open_vintage, place_blob
from bls_stats.capture.layout import blob_key
from bls_stats.core.config import Settings
from bls_stats.core.http import build_client

BODY = b"series_id\tyear\tperiod\tvalue\tfootnote_codes\n" * 500
WIRE = gzip.compress(BODY, mtime=0)
LABSTAT = "https://download.bls.gov/pub/time.series/jt/jt.series"
BY_SIZE = "https://data.bls.gov/cew/data/files/2025/csv/2025_q1_by_size.zip"
REVISIONS = "https://www.bls.gov/cew/revisions/qcew-revisions.csv"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _no_sleep(_seconds: float) -> None:
    pass


def _client(flat=None, www=None) -> httpx.Client:
    """`build_client` with each host's handler mocked, as the sweep builds its client."""
    return build_client(
        Settings(contact_email="me@example.org"),
        transport=httpx.MockTransport(flat) if flat else None,
        www_transport=httpx.MockTransport(www) if www else None,
    )


def _reply(body: bytes, **headers: str) -> httpx.Response:
    """A streamed reply: one built with `content=` is read, and decoded, at construction."""
    return httpx.Response(200, headers=headers, stream=httpx.ByteStream(body))


def _gzip(request: httpx.Request) -> httpx.Response:
    return _reply(WIRE, **{"Content-Encoding": "gzip"})


class _Broken(httpx.SyncByteStream):
    """A body that yields a chunk, then drops the connection."""

    def __iter__(self):
        yield WIRE[:100]
        raise httpx.ReadError("connection reset")


@pytest.fixture
def scratch(tmp_path, monkeypatch) -> Path:
    """The system temporary directory, pointed at an empty directory the test can inspect."""
    directory = tmp_path / "tmp"
    directory.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(directory))
    return directory


def test_a_gzip_body_is_archived_as_its_wire_bytes(scratch, tmp_path) -> None:
    root = str(tmp_path / "store")
    with fetch_to_temp(_client(flat=_gzip), LABSTAT, sleep=_no_sleep) as capture:
        assert capture.wire_sha256 == _sha(WIRE)
        assert capture.content_sha256 == _sha(gzip.decompress(WIRE)) != capture.wire_sha256
        assert (capture.byte_size, capture.content_encoding) == (len(WIRE), "gzip")
        assert capture.wire_content_encoding == "gzip"
        key = place_blob(capture, root)
    h = _sha(WIRE)
    assert key == blob_key(h) == f"raw/blob/sha256={h[:2]}/{h[2:4]}/{h}"
    blob = Path(root) / key
    assert _sha(blob.read_bytes()) == blob.name  # every blob's sha256 is its key
    assert list(scratch.iterdir()) == []  # the temporary file became the blob


def test_an_identity_body_has_equal_hashes(scratch) -> None:
    def zip_host(request: httpx.Request) -> httpx.Response:
        return _reply(BODY)

    with fetch_to_temp(_client(flat=zip_host), BY_SIZE, sleep=_no_sleep) as capture:
        assert capture.wire_sha256 == capture.content_sha256 == _sha(BODY)
        assert capture.content_encoding is None and capture.wire_content_encoding is None
    assert list(scratch.iterdir()) == []  # let go when the block ends


def test_a_www_body_is_curls_decoded_body(scratch) -> None:
    """P12: the body arrives decoded, and `wire_headers` carries the wire encoding."""
    etag = '"0bfb184323add1:0"'
    wire = {"Content-Encoding": "gzip", "Content-Length": str(len(WIRE)), "ETag": etag}

    def www(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"ETag": etag},
            stream=httpx.ByteStream(BODY),
            extensions={"wire_headers": httpx.Headers(wire)},
        )

    with fetch_to_temp(_client(www=www), REVISIONS, sleep=_no_sleep) as capture:
        assert capture.wire_sha256 == capture.content_sha256 == _sha(BODY)
        assert capture.content_encoding is None  # file_vintage.content_encoding
        assert (capture.wire_content_encoding, capture.wire_content_length) == ("gzip", len(WIRE))
        assert capture.etag == etag


def test_the_request_carries_the_accept_encoding_pin(scratch) -> None:
    seen = []

    def flat(request: httpx.Request) -> httpx.Response:
        seen.append(request.headers["accept-encoding"])
        return _gzip(request)

    with fetch_to_temp(_client(flat=flat), LABSTAT, sleep=_no_sleep):
        pass
    assert seen == ["gzip"]


def test_exhausted_retries_leave_no_temporary_file_and_no_blob(scratch, tmp_path) -> None:
    calls = []

    def flat(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(503)

    with pytest.raises(httpx.HTTPStatusError):
        with fetch_to_temp(_client(flat=flat), LABSTAT, sleep=_no_sleep):
            pytest.fail("no capture after exhausted retries")
    assert len(calls) == 4
    assert list(scratch.iterdir()) == []  # R3's Done-when
    assert not (tmp_path / "store").exists()


def test_a_mid_body_failure_leaves_no_temporary_file_and_no_blob(scratch) -> None:
    def flat(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, headers={"Content-Encoding": "gzip"}, stream=_Broken())

    with pytest.raises(httpx.ReadError):
        with fetch_to_temp(_client(flat=flat), LABSTAT, sleep=_no_sleep):
            pytest.fail("no capture from a broken body")
    assert list(scratch.iterdir()) == []


def test_a_retry_that_succeeds_stores_only_its_own_bytes(scratch, tmp_path) -> None:
    calls = []

    def flat(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        if len(calls) == 1:
            return httpx.Response(200, headers={"Content-Encoding": "gzip"}, stream=_Broken())
        return _gzip(request)

    root = str(tmp_path / "store")
    with fetch_to_temp(_client(flat=flat), LABSTAT, sleep=_no_sleep) as capture:
        assert (capture.wire_sha256, capture.byte_size) == (_sha(WIRE), len(WIRE))
        key = place_blob(capture, root)
    assert (Path(root) / key).read_bytes() == WIRE
    assert len(calls) == 2


def test_an_existing_blob_with_matching_bytes_is_left_as_it_is(scratch, tmp_path) -> None:
    root = str(tmp_path / "store")
    with fetch_to_temp(_client(flat=_gzip), LABSTAT, sleep=_no_sleep) as first:
        key = place_blob(first, root)
    blob = Path(root) / key
    before = blob.stat()
    with fetch_to_temp(_client(flat=_gzip), LABSTAT, sleep=_no_sleep) as again:
        assert place_blob(again, root) == key
    after = blob.stat()
    assert (after.st_ino, after.st_mtime_ns) == (before.st_ino, before.st_mtime_ns)
    assert list(scratch.iterdir()) == []


def test_an_existing_key_with_other_bytes_errors_and_stays_untouched(scratch, tmp_path) -> None:
    root = tmp_path / "store"
    stored = root / blob_key(_sha(WIRE))
    stored.parent.mkdir(parents=True)
    stored.write_bytes(b"not these bytes")
    with fetch_to_temp(_client(flat=_gzip), LABSTAT, sleep=_no_sleep) as capture:
        with pytest.raises(ArchiveError, match="other bytes"):
            place_blob(capture, str(root))
    assert stored.read_bytes() == b"not these bytes"
    assert list(scratch.iterdir()) == []


def test_a_cross_filesystem_move_errors_and_writes_nothing(scratch, tmp_path, monkeypatch) -> None:
    def exdev(src, dst):
        raise OSError(errno.EXDEV, os.strerror(errno.EXDEV))

    monkeypatch.setattr(os, "replace", exdev)
    root = tmp_path / "store"
    with fetch_to_temp(_client(flat=_gzip), LABSTAT, sleep=_no_sleep) as capture:
        with pytest.raises(ArchiveError, match="TMPDIR"):
            place_blob(capture, str(root))
    assert not root.exists()  # the directories made for the move are gone again
    assert list(scratch.iterdir()) == []


def test_an_unsupported_encoding_is_an_archiving_error(scratch) -> None:
    def flat(request: httpx.Request) -> httpx.Response:
        return _reply(b"\x8b\x00", **{"Content-Encoding": "br"})

    with pytest.raises(ArchiveError, match="'br'"):
        with fetch_to_temp(_client(flat=flat), LABSTAT, sleep=_no_sleep):
            pytest.fail("no capture of an unpinned encoding")
    assert list(scratch.iterdir()) == []


def test_a_truncated_gzip_body_is_an_archiving_error(scratch) -> None:
    def flat(request: httpx.Request) -> httpx.Response:
        return _reply(WIRE[:-8], **{"Content-Encoding": "gzip"})  # no CRC32 and length trailer

    with pytest.raises(ArchiveError, match="ended inside"):
        with fetch_to_temp(_client(flat=flat), LABSTAT, sleep=_no_sleep):
            pytest.fail("no capture of a truncated body")
    assert list(scratch.iterdir()) == []


def test_the_file_reaches_the_disk_before_it_moves_into_place(
    scratch, tmp_path, monkeypatch
) -> None:
    """Stage S1.3b C13 (plan 25's deferred item): fsync, then F_FULLFSYNC, then os.replace."""
    import fcntl

    calls: list[str] = []
    fsync, replace = os.fsync, os.replace

    def spy_fsync(fd: int) -> None:
        calls.append("fsync")
        fsync(fd)

    def spy_fcntl(fd: int, command: int, *args):
        calls.append("F_FULLFSYNC" if command == fcntl.F_FULLFSYNC else f"fcntl {command}")
        return 0

    def spy_replace(src, dst) -> None:
        calls.append("replace")
        replace(src, dst)

    monkeypatch.setattr(fcntl, "F_FULLFSYNC", getattr(fcntl, "F_FULLFSYNC", 51), raising=False)
    monkeypatch.setattr(os, "fsync", spy_fsync)
    monkeypatch.setattr(fcntl, "fcntl", spy_fcntl)
    monkeypatch.setattr(os, "replace", spy_replace)
    with fetch_to_temp(_client(flat=_gzip), LABSTAT, sleep=_no_sleep) as capture:
        place_blob(capture, str(tmp_path / "store"))
    assert calls[:3] == ["fsync", "F_FULLFSYNC", "replace"]  # the directories' half: next test


def test_the_move_reaches_the_disk_before_place_blob_returns(
    scratch, tmp_path, monkeypatch
) -> None:
    """Plan 26's review, finding 3: after `os.replace`, the blob's directory, then the parent of
    each directory the call created, is fsynced and then F_FULLFSYNCed, deepest first."""
    import fcntl

    root = tmp_path / "store"
    root.mkdir()
    calls: list[str] = []
    paths: dict[int, Path] = {}
    real_open, fsync, replace = os.open, os.fsync, os.replace

    def name(fd: int) -> str:
        path = paths.get(fd)
        return path.relative_to(root).as_posix() if path and path.is_relative_to(root) else "file"

    def spy_open(path, flags, *args, **kwargs) -> int:
        fd = real_open(path, flags, *args, **kwargs)
        paths[fd] = Path(path)
        return fd

    def spy_fsync(fd: int) -> None:
        calls.append(f"fsync {name(fd)}")
        fsync(fd)

    def spy_fcntl(fd: int, command: int, *args):
        full = command == fcntl.F_FULLFSYNC
        calls.append(f"F_FULLFSYNC {name(fd)}" if full else f"fcntl {command}")
        return 0

    def spy_replace(src, dst) -> None:
        calls.append("replace")
        replace(src, dst)

    monkeypatch.setattr(fcntl, "F_FULLFSYNC", getattr(fcntl, "F_FULLFSYNC", 51), raising=False)
    monkeypatch.setattr(os, "open", spy_open)
    monkeypatch.setattr(os, "fsync", spy_fsync)
    monkeypatch.setattr(fcntl, "fcntl", spy_fcntl)
    monkeypatch.setattr(os, "replace", spy_replace)
    with fetch_to_temp(_client(flat=_gzip), LABSTAT, sleep=_no_sleep) as capture:
        key = place_blob(capture, str(root))
    blob_dir = Path(key).parent  # raw/blob/sha256=<h[0:2]>/<h[2:4]>, all four created here
    synced = [blob_dir, blob_dir.parent, Path("raw/blob"), Path("raw"), Path(".")]
    assert calls == ["fsync file", "F_FULLFSYNC file", "replace"] + [
        f"{op} {directory.as_posix()}" for directory in synced for op in ("fsync", "F_FULLFSYNC")
    ]


def test_a_blob_moved_into_an_existing_shard_syncs_only_its_directory(
    scratch, tmp_path, monkeypatch
) -> None:
    """A move that creates no directory syncs only the blob's (plan 26's review of its fixes)."""
    import bls_stats.capture.archive as archive

    root = tmp_path / "store"
    synced: list[str] = []
    real_sync = archive._sync_directory

    def spy(path: Path) -> None:
        synced.append(path.relative_to(root).as_posix())
        real_sync(path)

    monkeypatch.setattr(archive, "_sync_directory", spy)
    with fetch_to_temp(_client(flat=_gzip), LABSTAT, sleep=_no_sleep) as capture:
        key = blob_key(capture.wire_sha256)
        (root / key).parent.mkdir(parents=True)
        assert place_blob(capture, str(root)) == key
    assert synced == [Path(key).parent.as_posix()]


def _archived(root: Path, data: bytes, *, encoding: str | None) -> dict[str, str | None]:
    """`data` archived under `root` as a sweep stores it, and the `file_vintage` fields naming it.

    `encoding` is `"gzip"` for a flat-file blob, which holds its wire bytes, or `None` for an
    identity blob, such as a QCEW ZIP.
    """
    wire = gzip.compress(data, mtime=0) if encoding == "gzip" else data
    key = blob_key(_sha(wire))
    (root / key).parent.mkdir(parents=True)
    (root / key).write_bytes(wire)
    return {
        "artifact_key": "jolts/jt.series",
        "blob_key": key,
        "content_encoding": encoding,
        "content_sha256": _sha(data),
    }


def test_open_vintage_decodes_a_gzip_blob_into_a_temporary_file(scratch, tmp_path) -> None:
    root = tmp_path / "store"
    vintage = _archived(root, BODY, encoding="gzip")
    blob = root / vintage["blob_key"]
    with open_vintage(str(root), vintage) as path:
        assert path.read_bytes() == BODY
        assert path.parent == scratch  # decoded in the system temporary directory
    assert list(scratch.iterdir()) == []  # the decoded copy goes when the block ends
    assert _sha(blob.read_bytes()) == blob.name  # the blob itself is untouched


def test_open_vintage_yields_an_identity_blob_in_place(scratch, tmp_path) -> None:
    root = tmp_path / "store"
    vintage = _archived(root, BODY, encoding=None)
    with open_vintage(str(root), vintage) as path:
        assert path == root / vintage["blob_key"]
        assert path.read_bytes() == BODY
    assert list(scratch.iterdir()) == []  # nothing was copied


@pytest.mark.parametrize("encoding", ["gzip", None])
def test_open_vintage_refuses_bytes_that_miss_content_sha256(scratch, tmp_path, encoding) -> None:
    root = tmp_path / "store"
    vintage = {**_archived(root, BODY, encoding=encoding), "content_sha256": _sha(b"other")}
    with pytest.raises(ArchiveError, match="content_sha256"):
        with open_vintage(str(root), vintage):
            pytest.fail("no path for bytes the row does not name")
    assert list(scratch.iterdir()) == []


def test_open_vintage_refuses_a_truncated_gzip_blob(scratch, tmp_path) -> None:
    root = tmp_path / "store"
    vintage = _archived(root, BODY, encoding="gzip")
    blob = root / vintage["blob_key"]
    blob.write_bytes(blob.read_bytes()[:-8])  # no CRC32 and length trailer
    with pytest.raises(ArchiveError, match="ended inside"):
        with open_vintage(str(root), vintage):
            pytest.fail("no path for a blob that does not decode")
    assert list(scratch.iterdir()) == []


def test_open_vintage_refuses_an_unknown_encoding_and_a_missing_blob(scratch, tmp_path) -> None:
    root = tmp_path / "store"
    vintage = _archived(root, BODY, encoding="gzip")
    with pytest.raises(ArchiveError, match="'br'"):
        with open_vintage(str(root), {**vintage, "content_encoding": "br"}):
            pytest.fail("no path for an encoding the archive never writes")
    with pytest.raises(ArchiveError, match="not in the archive"):
        with open_vintage(str(tmp_path / "other"), vintage):
            pytest.fail("no path for a blob the root does not hold")
    assert list(scratch.iterdir()) == []


@pytest.mark.parametrize("escape", ["dot-dot", "ledger", "symlink"])
def test_open_vintage_refuses_a_blob_outside_the_archive(scratch, tmp_path, escape) -> None:
    root = tmp_path / "store"
    vintage = _archived(root, BODY, encoding=None)
    stray = root / "ledger" / "stray" if escape == "ledger" else tmp_path / "stray"
    stray.parent.mkdir(exist_ok=True)
    stray.write_bytes(BODY)  # hashes to the row's content_sha256: only the key is wrong
    if escape == "symlink":
        (root / vintage["blob_key"]).unlink()
        (root / vintage["blob_key"]).symlink_to(stray)
    else:
        vintage["blob_key"] = "../stray" if escape == "dot-dot" else "ledger/stray"
    with pytest.raises(ArchiveError, match="not in the archive"):
        with open_vintage(str(root), vintage):
            pytest.fail("no path for bytes outside the archive's raw/blob/")
    assert list(scratch.iterdir()) == []
