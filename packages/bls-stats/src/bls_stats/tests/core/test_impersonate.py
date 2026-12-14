"""The curl_cffi adapter behind P12's `www.bls.gov` routing, offline through a fake session."""

import gzip
import http.server
import threading

import httpx
import pytest
from bls_stats.core.http import download, get
from bls_stats.core.impersonate import ImpersonatingTransport, create_impersonating_session
from curl_cffi import CurlError
from curl_cffi import requests as curl_requests
from curl_cffi.requests import exceptions as curl_errors
from curl_cffi.requests.headers import Headers as CurlHeaders

UA = "bls-stats/0.1.0 (me@example.org)"
PAGE = b"<html><body>Correction Status: " + b"x" * 5000 + b"</body></html>"


class FakeCurlResponse:
    """The slice of a streamed `curl_cffi` response the adapter reads."""

    def __init__(self, status_code=200, headers=(), chunks=(b"ok",), http_version=3, fail=None):
        self.status_code = status_code
        self.headers = CurlHeaders(list(headers))
        self.http_version = http_version  # curl's code: 3 is HTTP/2
        self._chunks, self._fail = chunks, fail
        self.closed = False

    def iter_content(self, chunk_size=None):
        yield from self._chunks
        if self._fail is not None:
            raise self._fail

    def close(self):
        self.closed = True


class FakeSession:
    """Replays outcomes (responses or curl errors) and records each request's arguments."""

    def __init__(self, *outcomes):
        self._outcomes = list(outcomes)
        self.calls: list[dict] = []
        self.closed = False

    def request(self, method, url, **kwargs):
        self.calls.append({"method": method, "url": url, **kwargs})
        outcome = self._outcomes.pop(0)
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome

    def close(self):
        self.closed = True


def _client(session: FakeSession, default: httpx.BaseTransport | None = None) -> httpx.Client:
    """A client shaped like `build_client`'s: the adapter mounted for `www.bls.gov`."""
    return httpx.Client(
        headers={"User-Agent": UA},
        timeout=300.0,
        follow_redirects=True,
        transport=default,
        mounts={"all://www.bls.gov": ImpersonatingTransport(session_factory=lambda: session)},
    )


def test_the_session_factory_impersonates_chrome() -> None:
    session = create_impersonating_session()  # constructing a session makes no request
    try:
        assert session.impersonate == "chrome"
    finally:
        session.close()


def test_the_session_is_made_on_first_use_and_closed_with_the_client() -> None:
    made: list[FakeSession] = []

    def factory() -> FakeSession:
        made.append(FakeSession(FakeCurlResponse()))
        return made[-1]

    client = httpx.Client(mounts={"all://www.bls.gov": ImpersonatingTransport(factory)})
    assert made == []
    client.get("https://www.bls.gov/x")
    client.close()
    assert len(made) == 1 and made[0].closed


def test_session_owned_headers_are_dropped_and_others_forwarded() -> None:
    session = FakeSession(FakeCurlResponse())
    _client(session).get(
        "https://www.bls.gov/x", headers={"Range": "bytes=0-9", "Accept-Encoding": "gzip"}
    )
    call = session.calls[0]
    assert {name.lower() for name in call["headers"]} == {"range"}  # no UA, no gzip pin (P12)
    assert call["allow_redirects"] is False
    assert call["stream"] is True
    assert call["timeout"] == (30.0, 60.0)  # the client's 300 s, capped (stage S1.3 C4)


def test_decoded_headers_move_to_the_wire_extension() -> None:
    reply = FakeCurlResponse(
        headers=[
            ("Content-Encoding", "gzip"),
            ("Content-Length", "5"),
            ("Content-Type", "text/html"),
        ],
        chunks=(b"hello ", b"world"),  # curl hands over the decoded body
    )
    resp = _client(FakeSession(reply)).get("https://www.bls.gov/x")
    assert resp.content == b"hello world"  # not decoded a second time
    assert "content-encoding" not in resp.headers and "content-length" not in resp.headers
    assert resp.headers["content-type"] == "text/html"
    assert resp.extensions["wire_headers"]["content-encoding"] == "gzip"
    assert resp.http_version == "HTTP/2"


def test_curl_gets_a_timeout_pair_within_the_cap() -> None:  # stage S1.3 C4 (plan 24 R1)
    session = FakeSession(FakeCurlResponse(), FakeCurlResponse(), FakeCurlResponse())

    def mounts() -> dict[str, httpx.BaseTransport]:
        return {"all://www.bls.gov": ImpersonatingTransport(session_factory=lambda: session)}

    with httpx.Client(timeout=300.0, mounts=mounts()) as larger:  # build_client's default
        larger.get("https://www.bls.gov/x")
    with httpx.Client(timeout=None, mounts=mounts()) as missing:  # no httpx timeout at all
        missing.get("https://www.bls.gov/x")
    with httpx.Client(timeout=httpx.Timeout(5.0, read=20.0), mounts=mounts()) as lower:
        lower.get("https://www.bls.gov/x")
    assert [call["timeout"] for call in session.calls] == [
        (30.0, 60.0),  # capped: a stall now fails within ceil(30 + 60) = 90 s
        (30.0, 60.0),  # the cap stands in for a missing value
        (5.0, 20.0),  # a lower httpx value passes through
    ]


# Stream mode raises every curl failure as a plain RequestException carrying curl's code
# (curl_cffi/requests/session.py:689), never a subclass such as Timeout: 28 is a timeout,
# 7 a refused connection, 56 a receive failure.
@pytest.mark.parametrize(
    ("curl_error", "httpx_error"),
    [
        (curl_errors.RequestException("timed out", 28), httpx.TimeoutException),
        (curl_errors.RequestException("connection refused", 7), httpx.NetworkError),
        (CurlError("setopt failed", 43), httpx.NetworkError),  # a bare CurlError, too
    ],
)
def test_curl_errors_surface_as_httpx_errors(curl_error, httpx_error) -> None:
    with pytest.raises(httpx_error):
        _client(FakeSession(curl_error)).get("https://www.bls.gov/x")


@pytest.mark.parametrize(("code", "httpx_error"), [(28, httpx.ReadTimeout), (56, httpx.ReadError)])
def test_mid_body_curl_errors_surface_as_read_errors(code, httpx_error) -> None:
    reply = FakeCurlResponse(chunks=(b"partial",), fail=curl_errors.RequestException("x", code))
    with pytest.raises(httpx_error):
        _client(FakeSession(reply)).get("https://www.bls.gov/x")


def test_core_get_retries_curl_failures() -> None:
    session = FakeSession(
        curl_errors.RequestException("timed out", 28),
        curl_errors.RequestException("connection refused", 7),
        FakeCurlResponse(chunks=(b"fine",)),
    )
    slept: list[float] = []
    resp = get(_client(session), "https://www.bls.gov/x", sleep=slept.append)
    assert resp.content == b"fine"
    assert slept == [2.0, 4.0]


def test_download_retries_a_mid_body_curl_failure(tmp_path) -> None:
    session = FakeSession(
        FakeCurlResponse(
            chunks=(b"stale-partial",), fail=curl_errors.RequestException("reset", 56)
        ),
        FakeCurlResponse(chunks=(b"fresh",)),
    )
    dest = download(
        _client(session), "https://www.bls.gov/f.zip", tmp_path / "f.zip", sleep=lambda _s: None
    )
    assert dest.read_bytes() == b"fresh"
    assert len(session.calls) == 2


def test_a_redirect_hop_is_routed_by_its_own_host() -> None:
    session = FakeSession(
        FakeCurlResponse(
            status_code=301, headers=[("Location", "https://download.bls.gov/y")], chunks=()
        )
    )
    seen: list[str] = []

    def flat_file_host(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(200, text="flat")

    resp = _client(session, httpx.MockTransport(flat_file_host)).get("https://www.bls.gov/x")
    assert resp.text == "flat"
    assert seen == ["https://download.bls.gov/y"]  # httpx followed the hop, off the mount
    assert len(session.calls) == 1


def test_session_cookies_never_reach_the_client_jar() -> None:
    """A `www.bls.gov` cookie stays with the session, so no httpx host is sent it."""
    cookie = "bm=1; Domain=.bls.gov; Path=/"
    session = FakeSession(FakeCurlResponse(headers=[("Set-Cookie", cookie)]))
    seen: list[httpx.Request] = []

    def flat_file_host(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200)

    client = _client(session, httpx.MockTransport(flat_file_host))
    resp = client.get("https://www.bls.gov/x")
    assert "set-cookie" not in resp.headers
    assert resp.extensions["wire_headers"]["set-cookie"] == cookie
    client.get("https://download.bls.gov/y")
    assert "cookie" not in seen[0].headers
    assert not client.cookies


class _LoopbackHandler(http.server.BaseHTTPRequestHandler):
    """Serves a gzip page, a chunked page, a redirect, a HEAD and a stall on 127.0.0.1."""

    protocol_version = "HTTP/1.1"  # chunked transfer needs it

    def _gzip_headers(self, body: bytes) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Set-Cookie", "bm=1; Path=/")
        self.end_headers()

    def do_GET(self) -> None:
        if self.path == "/gzip":
            body = gzip.compress(PAGE)
            self._gzip_headers(body)
            self.wfile.write(body)
        elif self.path == "/chunked":
            self.send_response(200)
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            for part in (PAGE[:10], PAGE[10:]):
                self.wfile.write(b"%x\r\n%s\r\n" % (len(part), part))
            self.wfile.write(b"0\r\n\r\n")
        elif self.path == "/moved":
            self.send_response(301)
            self.send_header("Location", "/gzip")
            self.send_header("Content-Length", "0")
            self.end_headers()
        elif self.path == "/stall":
            self.server.release.wait(10)  # send nothing; the fixture releases it at teardown
        else:
            self.send_error(404)

    def do_HEAD(self) -> None:
        self._gzip_headers(gzip.compress(PAGE))

    def log_message(self, format, *args) -> None:  # keep the test output quiet
        pass


def _loopback_session() -> curl_requests.Session:
    """A real impersonating session that ignores proxy variables, so loopback stays local.

    libcurl reads `http_proxy` and its kin itself, and curl_cffi 0.15 ignores `trust_env`; an
    empty proxy string is what turns the environment's proxies off.
    """
    return curl_requests.Session(impersonate="chrome", proxies={"all": ""})


@pytest.fixture
def loopback():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _LoopbackHandler)
    server.release = threading.Event()  # server_close() joins handler threads, /stall's too
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.release.set()
        server.shutdown()
        server.server_close()


def test_a_real_curl_session_against_a_loopback_server(loopback) -> None:
    """The adapter over a real curl_cffi session in stream mode; nothing leaves the machine."""
    transport = ImpersonatingTransport(_loopback_session)
    with httpx.Client(
        follow_redirects=True, timeout=10.0, mounts={"all://127.0.0.1": transport}
    ) as client:
        page = client.get(f"{loopback}/gzip")
        assert page.content == PAGE  # decoded by curl, and not decoded again by httpx
        assert "content-encoding" not in page.headers
        assert page.extensions["wire_headers"]["content-encoding"] == "gzip"
        assert page.http_version == "HTTP/1.1"
        assert not client.cookies  # the session kept the cookie
        assert client.get(f"{loopback}/chunked").content == PAGE
        moved = client.get(f"{loopback}/moved")
        assert moved.content == PAGE
        assert [r.status_code for r in moved.history] == [301]
        head = client.head(f"{loopback}/gzip")
        assert (head.status_code, head.content) == (200, b"")
        assert client.get(f"{loopback}/missing").status_code == 404


def test_a_real_curl_timeout_is_an_httpx_timeout(loopback) -> None:
    """Real curl in stream mode reports a timeout only through its code (28), which the
    adapter must still turn into httpx's timeout. A 1 s httpx timeout gives curl a stall
    guard of ceil(1 + 1) = 2 s (`curl_cffi/requests/utils.py`), so this takes about 2 s."""
    transport = ImpersonatingTransport(_loopback_session)
    with httpx.Client(timeout=1.0, mounts={"all://127.0.0.1": transport}) as client:
        with pytest.raises(httpx.TimeoutException):
            client.get(f"{loopback}/stall")
