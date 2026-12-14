import gzip
import logging

import httpx
import pytest
from bls_stats.core.config import Settings
from bls_stats.core.http import (
    Throttle,
    build_client,
    download,
    get,
    head_last_modified,
    stream_raw,
)


def _client_with(handler) -> httpx.Client:
    # An explicit transport also switches off httpx's environment proxies (HTTPS_PROXY, ...).
    return build_client(
        Settings(contact_email="me@example.org"), transport=httpx.MockTransport(handler)
    )


def test_user_agent_includes_contact() -> None:
    c = build_client(Settings(contact_email="me@example.org"))
    assert "me@example.org" in c.headers["User-Agent"]
    assert c.headers["User-Agent"].startswith("bls-stats/")


def test_5xx_retries_then_succeeds() -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(500 if len(calls) < 3 else 200, text="ok")

    resp = get(_client_with(handler), "https://example.com/x", sleep=lambda _s: None)
    assert resp.status_code == 200
    assert len(calls) == 3


def test_4xx_fails_fast() -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(404)

    with pytest.raises(httpx.HTTPStatusError):
        get(_client_with(handler), "https://example.com/x", sleep=lambda _s: None)
    assert len(calls) == 1


def test_5xx_exhausts_retries() -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(503)

    with pytest.raises(httpx.HTTPStatusError):
        get(_client_with(handler), "https://example.com/x", retries=2, sleep=lambda _s: None)
    assert len(calls) == 3  # retries=2 → 3 total attempts


def test_head_last_modified_parses_to_utc() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "HEAD"
        return httpx.Response(200, headers={"Last-Modified": "Thu, 02 Jul 2026 12:30:00 GMT"})

    lm = head_last_modified(_client_with(handler), "https://example.com/x")
    assert lm is not None and lm.isoformat() == "2026-07-02T12:30:00+00:00"


def test_download_retries_5xx_then_succeeds(tmp_path) -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(500 if len(calls) < 2 else 200, text="payload")

    dest = download(
        _client_with(handler), "https://example.com/f", tmp_path / "f.txt", sleep=lambda _s: None
    )
    assert dest.read_text() == "payload"
    assert len(calls) == 2


def test_throttle_waits_only_when_needed() -> None:
    now = {"t": 0.0}
    slept: list[float] = []
    th = Throttle(2.0, clock=lambda: now["t"], sleep=lambda s: slept.append(s))
    th.wait()  # first call: no sleep
    now["t"] = 0.5
    th.wait()  # 1.5s remaining
    assert slept == [1.5]


def test_get_sends_extra_headers() -> None:
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["range"] = request.headers.get("Range")
        seen["user_agent"] = request.headers.get("User-Agent")
        return httpx.Response(206, text="partial")

    resp = get(_client_with(handler), "https://example.com/x", headers={"Range": "bytes=0-9"})
    assert resp.status_code == 206
    assert seen["range"] == "bytes=0-9"
    assert seen["user_agent"].startswith("bls-stats/")  # the client's own headers are kept


class _BrokenBody(httpx.SyncByteStream):
    """A body that yields a chunk and then drops the connection."""

    def __iter__(self):
        yield b"stale-partial"
        raise httpx.ReadError("connection reset")


def test_download_4xx_fails_fast_before_writing(tmp_path) -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(404)

    dest = tmp_path / "f.txt"
    with pytest.raises(httpx.HTTPStatusError):
        download(_client_with(handler), "https://example.com/f", dest, sleep=lambda _s: None)
    assert len(calls) == 1
    assert not dest.exists()


def test_download_exhausts_retries(tmp_path) -> None:
    calls, slept = [], []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(503)

    with pytest.raises(httpx.HTTPStatusError):
        download(
            _client_with(handler),
            "https://example.com/f",
            tmp_path / "f",
            retries=2,
            sleep=slept.append,
        )
    assert len(calls) == 3  # retries=2 → 3 total attempts
    assert slept == [2.0, 4.0]


def test_download_retry_truncates_a_partial_attempt(tmp_path) -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        if len(calls) == 1:
            return httpx.Response(200, stream=_BrokenBody())
        return httpx.Response(200, content=b"fresh")

    dest = download(
        _client_with(handler), "https://example.com/f", tmp_path / "f", sleep=lambda _s: None
    )
    assert dest.read_bytes() == b"fresh"  # the first attempt's bytes are gone
    assert len(calls) == 2


def test_get_sends_query_params() -> None:
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(request.url.params)
        return httpx.Response(200)

    get(_client_with(handler), "https://example.com/x", params={"series_id": "X", "limit": 5})
    assert seen == {"series_id": "X", "limit": "5"}


def test_credentials_never_reach_a_retry_log(caplog) -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(503 if len(calls) == 1 else 200)

    with caplog.at_level(logging.WARNING, logger="bls_stats.core.http"):
        get(
            _client_with(handler),
            "https://example.com/x",
            params={"api_key": "fred-secret", "registrationkey": "bls-secret"},
            sleep=lambda _s: None,
        )
    assert "retry 1/3" in caplog.text
    assert "fred-secret" not in caplog.text and "bls-secret" not in caplog.text
    assert "api_key=REDACTED" in caplog.text


def test_credentials_never_reach_a_fail_fast_error(caplog) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(400)

    with caplog.at_level(logging.ERROR, logger="bls_stats.core.http"):
        with pytest.raises(httpx.HTTPStatusError) as excinfo:
            get(_client_with(handler), "https://example.com/x", params={"api_key": "fred-secret"})
    assert "fred-secret" not in str(excinfo.value)
    assert "api_key=REDACTED" in str(excinfo.value)
    assert excinfo.value.__suppress_context__  # a logged traceback omits the unredacted original
    assert excinfo.value.response.status_code == 400
    assert "fred-secret" not in caplog.text


def test_credentials_never_reach_httpx_request_log(caplog) -> None:
    """httpx logs every request's full URL, query included, at INFO on its `httpx` logger."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200)

    with caplog.at_level(logging.INFO):
        get(
            _client_with(handler),
            "https://example.com/x",
            params={"api_key": "fred-secret", "registrationkey": "bls-secret"},
        )
    assert "HTTP Request: GET" in caplog.text  # httpx's own line was captured
    assert "fred-secret" not in caplog.text and "bls-secret" not in caplog.text
    assert "api_key=REDACTED" in caplog.text


class _RecordingSink:
    """A `RawSink` that keeps what `stream_raw` gave it, attempt by attempt."""

    def __init__(self) -> None:
        self.resets: list[int] = []
        self.data = bytearray()

    def reset(self, response: httpx.Response) -> None:
        self.resets.append(response.status_code)
        self.data.clear()

    def write(self, chunk: bytes) -> None:
        self.data += chunk


def test_stream_raw_hands_over_the_wire_bytes() -> None:  # stage S1.3 C3
    wire = gzip.compress(b"series_id\tvalue\n" * 100, mtime=0)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"Content-Encoding": "gzip", "ETag": '"e1"'},
            stream=httpx.ByteStream(wire),  # `content=` would be read, and decoded, at once
        )

    sink = _RecordingSink()
    resp = stream_raw(_client_with(handler), "https://download.bls.gov/f", sink)
    assert bytes(sink.data) == wire  # as the transport delivered it: nothing is decoded
    assert sink.resets == [200]
    assert resp.headers["etag"] == '"e1"'  # the closed response keeps its headers


def test_stream_raw_resets_the_sink_for_each_attempt() -> None:  # plan 24 R3
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        if len(calls) == 1:
            return httpx.Response(200, stream=_BrokenBody())
        return httpx.Response(200, stream=httpx.ByteStream(b"fresh"))

    sink = _RecordingSink()
    stream_raw(_client_with(handler), "https://example.com/f", sink, sleep=lambda _s: None)
    assert bytes(sink.data) == b"fresh"  # the broken attempt's bytes are gone
    assert sink.resets == [200, 200]


def test_stream_raw_4xx_fails_fast_before_the_sink() -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(404)

    sink = _RecordingSink()
    with pytest.raises(httpx.HTTPStatusError):
        stream_raw(_client_with(handler), "https://example.com/f", sink, sleep=lambda _s: None)
    assert len(calls) == 1
    assert sink.resets == []


def test_stream_raw_sends_the_callers_headers() -> None:
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["accept-encoding"] = request.headers.get("accept-encoding")
        return httpx.Response(200, stream=httpx.ByteStream(b"x"))

    stream_raw(
        _client_with(handler),
        "https://example.com/f",
        _RecordingSink(),
        headers={"Accept-Encoding": "gzip"},
    )
    assert seen["accept-encoding"] == "gzip"  # over httpx's default "gzip, deflate"
