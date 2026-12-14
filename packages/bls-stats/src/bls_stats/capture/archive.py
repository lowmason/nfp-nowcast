"""The raw archive writer (BLS Req 8; merge stage S1.3 C3).

`fetch_to_temp` streams one GET's raw body into a temporary file in the system temporary
directory, never under the store root (M10), and computes in one pass:

- `wire_sha256` and `byte_size`, over the bytes as the transport delivers them;
- `content_sha256`, over the bytes once the response's `Content-Encoding` is undone: gzip is
  decoded as a stream, and identity is taken as is.

The caller compares `content_sha256` with the artifact's latest vintage. New content goes to
its blob key through `place_blob`; content equal to the latest vintage is let go. Either way no
temporary file outlives the `fetch_to_temp` block, whatever fails inside it (plan 24 R3). The
file reaches the disk before the block begins, by `os.fsync` and, on macOS, `F_FULLFSYNC`, so a
blob moved into place holds its bytes after a crash (merge stage S1.3b C13). `place_blob` then
syncs the directories the move changed the same way, so the move itself survives a crash
before any ledger row names the blob.

A `www.bls.gov` response carries curl's decoded body, with the wire headers only in its
`wire_headers` extension (P12). Its blob holds that decoded body, so its `wire_sha256` equals
its `content_sha256`, and `fetch_log`'s wire `Content-Encoding` and `Content-Length` come from
the extension (`wire_headers`).

`open_vintage` is the reader (merge stage S2.1). A parse undoes the blob's
`file_vintage.content_encoding`, and reads only bytes that hash to the row's `content_sha256`.
"""

from __future__ import annotations

import errno
import fcntl
import hashlib
import os
import tempfile
import zlib
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, BinaryIO

import httpx

from bls_stats.capture.layout import RAW_BLOB, blob_key, location
from bls_stats.core.http import stream_raw

PINNED_HEADERS: Mapping[str, str] = {"Accept-Encoding": "gzip"}
"""Req 8's `Accept-Encoding` pin, sent on every request the sweep issues. A CDN recompression
then changes `wire_sha256` only, never `content_sha256`. The impersonating transport drops the
header for `www.bls.gov`, which keeps its own headers (P12)."""

_CHUNK = 1 << 20


class ArchiveError(Exception):
    """A local archiving failure: the artifact's check ends in `error`, and nothing is written."""


@dataclass(frozen=True)
class Capture:
    """One GET's body in a temporary file, hashed, with what the ledger records of its response.

    Attributes:
        path: The temporary file. `fetch_to_temp` deletes it when its block ends, unless
            `place_blob` has moved it to its blob key.
        status: The response's HTTP status.
        wire_sha256: Hex SHA-256 of the bytes as the transport delivered them: the blob's key.
        content_sha256: Hex SHA-256 of the bytes once `content_encoding` is undone.
        byte_size: The number of bytes as delivered: the blob's size.
        content_encoding: The encoding of the file's bytes, which a parse undoes: `"gzip"`, or
            `None` for identity and for every `www.bls.gov` body (`file_vintage`).
        http_last_modified: The response's `Last-Modified` in UTC; `None` when absent or
            unparseable.
        etag: The response's `ETag`, or `None`.
        wire_content_length: The wire `Content-Length`, or `None` when absent (`fetch_log`).
        wire_content_encoding: The wire `Content-Encoding`, or `None` when absent
            (`fetch_log`).
    """

    path: Path
    status: int
    wire_sha256: str
    content_sha256: str
    byte_size: int
    content_encoding: str | None
    http_last_modified: datetime | None
    etag: str | None
    wire_content_length: int | None
    wire_content_encoding: str | None


def wire_headers(response: httpx.Response) -> httpx.Headers:
    """The headers `response` carried on the wire.

    `ImpersonatingTransport` keeps a `www.bls.gov` response's wire headers in its
    `wire_headers` extension, because curl has already decoded the body (P12). Every other
    response's headers are its wire headers.

    Args:
        response: A response from the sweep's client.

    Returns:
        The `wire_headers` extension when present, else `response.headers`.
    """
    return response.extensions.get("wire_headers", response.headers)


def wire_length(response: httpx.Response) -> int | None:
    """The wire `Content-Length` of `response`.

    Args:
        response: A response from the sweep's client.

    Returns:
        The length, or `None` when the header is absent or not a whole number.
    """
    value = wire_headers(response).get("content-length")
    return int(value) if value is not None and value.isdigit() else None


def parse_http_date(value: str | None) -> datetime | None:
    """An HTTP date header value as an aware UTC `datetime`.

    Args:
        value: The header's value, such as `"Fri, 11 Sep 2026 12:30:00 GMT"`, or `None`.

    Returns:
        The instant in UTC, or `None` when the value is absent or unparseable.
    """
    if value is None:
        return None
    try:
        parsed = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    return (parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)).astimezone(UTC)


def response_validators(response: httpx.Response) -> tuple[datetime | None, str | None]:
    """The validators of `response`: its `Last-Modified` in UTC and its `ETag`.

    Args:
        response: A response from the sweep's client.

    Returns:
        `(http_last_modified, etag)`, each `None` when absent; an unparseable `Last-Modified`
        counts as absent (`fetch_log`).
    """
    return parse_http_date(response.headers.get("last-modified")), response.headers.get("etag")


@contextmanager
def fetch_to_temp(
    client: httpx.Client, url: str, *, sleep: Callable[[float], None]
) -> Iterator[Capture]:
    """GET `url` into a temporary file, hashed, and delete that file when the block ends.

    The request carries `PINNED_HEADERS` and runs under Req 27's retry policy
    (`core.http.stream_raw`). The file lives in the system temporary directory, which must
    share the store root's filesystem for `place_blob`'s move; a capture run checks this
    before its first request. The file is flushed to disk before the block begins
    (`_flush_to_disk`). Whatever is raised, in the request or inside the block, no temporary
    file survives it (plan 24 R3).

    Args:
        client: The sweep's client (`core.http.build_client`).
        url: The artifact's URL.
        sleep: Injected sleep for the retry backoff.

    Yields:
        The `Capture`. Inside the block the caller may `place_blob` it.

    Raises:
        httpx.HTTPStatusError: A 4xx, or a 5xx that outlasted the retries.
        httpx.TransportError: A connection failure, mid-body included, that outlasted them.
        ArchiveError: An encoding other than gzip or identity, or a gzip body that does not
            decode to its end.
    """
    fd, name = tempfile.mkstemp(prefix="bls-stats-", suffix=".part")
    path = Path(name)
    try:
        with os.fdopen(fd, "wb") as fh:
            sink = _HashingSink(fh)
            response = stream_raw(client, url, sink, headers=PINNED_HEADERS, sleep=sleep)
            capture = sink.capture(path, response)
            _flush_to_disk(fh)
        yield capture
    finally:
        path.unlink(missing_ok=True)


def place_blob(capture: Capture, root: str) -> str:
    """Store `capture`'s file at its blob key under `root`, unless the key already holds it.

    New bytes move into place by `os.replace`. The blob's directory, and the parent of each
    directory the call created, are then synced, so the move reaches the disk before the
    caller writes the blob's `file_vintage` row. A key that already exists, after a revert,
    for identical bytes under another artifact, or after a run whose directory sync failed, is
    hashed: a match leaves the stored blob as it is, syncs each directory from the blob's up
    to the root, and the temporary file goes when `fetch_to_temp`'s block ends.

    Args:
        capture: A capture from an open `fetch_to_temp` block.
        root: The local store root.

    Returns:
        The blob key, relative to `root` (`layout.blob_key`).

    Raises:
        ArchiveError: The key holds other bytes, which stay untouched; or the temporary
            directory is on another filesystem than `root` (`EXDEV`). The directories this
            call created are removed again, so nothing is written.
        OSError: Any other failure of the move, after the same removal; or a directory that
            does not sync after the move, which leaves the blob in place with no row naming it.
    """
    key = blob_key(capture.wire_sha256)
    dest = Path(location(root, key))
    if dest.exists():
        if _sha256_file(dest) != capture.wire_sha256:
            raise ArchiveError(f"{key} already holds other bytes; the stored blob is untouched")
        shard = Path(key).parent
        for directory in (shard, *shard.parents):  # a failed run may have left them unsynced
            _sync_directory(Path(root) / directory)
        return key
    created = [d for d in (dest.parent, *dest.parent.parents) if not d.exists()]
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.replace(capture.path, dest)
    except OSError as exc:
        for directory in created:  # deepest first, so each is empty when it goes
            directory.rmdir()
        if exc.errno == errno.EXDEV:
            raise ArchiveError(
                f"the temporary directory {tempfile.gettempdir()} is on another filesystem "
                f"than {root}; point TMPDIR at a directory on the store root's filesystem"
            ) from exc
        raise
    for directory in dict.fromkeys([dest.parent, *(d.parent for d in created)]):
        _sync_directory(directory)  # the blob's entry, then each new directory's
    return key


@contextmanager
def open_vintage(root: str, vintage: Mapping[str, Any]) -> Iterator[Path]:
    """The decoded bytes of one archived vintage, as a local file (merge stage S2.1).

    A parse undoes the blob's `file_vintage.content_encoding` (S1.3 spec C5):
    - a gzip blob, a flat-file host's wire bytes, is decoded as a stream into a temporary file
      in the system temporary directory, which the block removes;
    - an identity blob, such as a QCEW ZIP or a `www.bls.gov` page, is yielded in place, never
      copied.

    Either way the decoded bytes are hashed before the block begins, and must equal the row's
    `content_sha256`. The blob is only read, and only from the archive: its key must resolve,
    through any `..` or symlink, to a file under the root's `raw/blob/`, since the row that
    names the bytes also names their hash.

    Args:
        root: The local store root.
        vintage: A `file_vintage` row, or any mapping with its `artifact_key`, `blob_key`,
            `content_encoding` and `content_sha256`.

    Yields:
        The path of the decoded bytes. The caller only reads it.

    Raises:
        ArchiveError: The blob is not a file under `root`'s `raw/blob/` once its key is
            resolved; its encoding is neither gzip nor identity; it does not decode; or its
            decoded bytes do not hash to `content_sha256`.
    """
    blob = Path(location(root, vintage["blob_key"]))
    if not (blob.resolve().is_relative_to(Path(root, RAW_BLOB).resolve()) and blob.is_file()):
        raise ArchiveError(f"{vintage['blob_key']} is not in the archive at {root}")
    encoding = vintage["content_encoding"]
    if encoding is None:
        _check_content(_sha256_file(blob), vintage)
        yield blob
    elif encoding == "gzip":
        fd, name = tempfile.mkstemp(prefix="bls-stats-", suffix=".decoded")
        decoded = Path(name)
        try:
            with os.fdopen(fd, "wb") as out:
                _check_content(_gunzip_into(blob, out), vintage)
            yield decoded
        finally:
            decoded.unlink(missing_ok=True)
    else:
        raise ArchiveError(
            f"{vintage['artifact_key']}: unsupported content_encoding {encoding!r}; "
            "the archive holds gzip or identity blobs only (Req 8)"
        )


def _gunzip_into(blob: Path, out: BinaryIO) -> str:
    """Decode the gzip `blob` into `out` as a stream, returning the decoded bytes' sha256."""
    digest, gunzip = hashlib.sha256(), _Gunzip()
    with blob.open("rb") as fh:
        while chunk := fh.read(_CHUNK):
            data = gunzip.feed(chunk)
            out.write(data)
            digest.update(data)
    gunzip.finish()
    return digest.hexdigest()


def _check_content(content_sha256: str, vintage: Mapping[str, Any]) -> None:
    """Refuse decoded bytes whose hash is not the row's `content_sha256`."""
    if content_sha256 != vintage["content_sha256"]:
        raise ArchiveError(
            f"{vintage['artifact_key']}: {vintage['blob_key']} decodes to content_sha256 "
            f"{content_sha256}, not the row's {vintage['content_sha256']}"
        )


def _sync_directory(path: Path) -> None:
    """`os.fsync` the directory `path`, then `F_FULLFSYNC` it where the platform has it, so the
    entries it names reach the disk (plan 26's review, finding 3)."""
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
        if hasattr(fcntl, "F_FULLFSYNC"):
            fcntl.fcntl(fd, fcntl.F_FULLFSYNC)
    finally:
        os.close(fd)


def _flush_to_disk(fh: BinaryIO) -> None:
    """Flush `fh`, then `os.fsync` it, then `F_FULLFSYNC` it where the platform has it (C13).

    On macOS a plain `os.fsync` hands the bytes to the drive without flushing its cache;
    `F_FULLFSYNC` makes the drive write them.
    """
    fh.flush()
    os.fsync(fh.fileno())
    if hasattr(fcntl, "F_FULLFSYNC"):
        fcntl.fcntl(fh.fileno(), fcntl.F_FULLFSYNC)


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(_CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def _blob_encoding(response: httpx.Response) -> str | None:
    """The encoding of the body httpx hands over: `"gzip"`, or `None` for identity.

    A `www.bls.gov` response carries no `Content-Encoding`, because curl has decoded its body
    (P12). Any encoding but gzip is refused: under the pin it would otherwise be hashed as
    identity, and a CDN switch to it would manufacture vintages.
    """
    value = (response.headers.get("content-encoding") or "identity").strip().lower()
    if value == "identity":
        return None
    if value == "gzip":
        return "gzip"
    raise ArchiveError(f"unsupported Content-Encoding {value!r}: the sweep pins gzip (Req 8)")


class _Gunzip:
    """A gzip body decoded chunk by chunk, following concatenated members as `gzip` does."""

    def __init__(self) -> None:
        self._member = zlib.decompressobj(wbits=31)
        self._open = False  # a member has started and not yet ended

    def feed(self, data: bytes) -> bytes:
        out = bytearray()
        try:
            while data:
                self._open = True
                out += self._member.decompress(data)
                if not self._member.eof:
                    break
                data = self._member.unused_data
                self._member = zlib.decompressobj(wbits=31)
                self._open = False
        except zlib.error as exc:
            raise ArchiveError(f"the gzip body does not decode: {exc}") from exc
        return bytes(out)

    def finish(self) -> None:
        if self._open:
            raise ArchiveError("the gzip body ended inside a member")


class _HashingSink:
    """A `core.http.RawSink` over the temporary file: both hashes and the size in one pass."""

    def __init__(self, fh: BinaryIO) -> None:
        self._fh = fh
        self._encoding: str | None = None
        self._wire = hashlib.sha256()
        self._content = hashlib.sha256()
        self._size = 0
        self._gunzip: _Gunzip | None = None

    def reset(self, response: httpx.Response) -> None:
        self._fh.seek(0)
        self._fh.truncate()
        self._encoding = _blob_encoding(response)
        self._wire, self._content, self._size = hashlib.sha256(), hashlib.sha256(), 0
        self._gunzip = _Gunzip() if self._encoding == "gzip" else None

    def write(self, chunk: bytes) -> None:
        self._fh.write(chunk)
        self._wire.update(chunk)
        self._size += len(chunk)
        self._content.update(self._gunzip.feed(chunk) if self._gunzip else chunk)

    def capture(self, path: Path, response: httpx.Response) -> Capture:
        if self._gunzip is not None:
            self._gunzip.finish()
        last_modified, etag = response_validators(response)
        return Capture(
            path=path,
            status=response.status_code,
            wire_sha256=self._wire.hexdigest(),
            content_sha256=self._content.hexdigest(),
            byte_size=self._size,
            content_encoding=self._encoding,
            http_last_modified=last_modified,
            etag=etag,
            wire_content_length=wire_length(response),
            wire_content_encoding=wire_headers(response).get("content-encoding"),
        )
