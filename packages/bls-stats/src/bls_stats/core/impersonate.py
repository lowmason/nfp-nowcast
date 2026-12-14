"""The Chrome-impersonating transport for `www.bls.gov` (`specs/bls-stats-merge.md` P12).

Akamai's bot management on `www.bls.gov` fingerprints the TLS handshake, and its blocking is
intermittent, so a passing plain fetch proves nothing (P12). Every request to that host goes
through a curl_cffi session that impersonates Chrome's handshake and sends Chrome's own
headers. `ImpersonatingTransport` adapts that session to httpx's transport interface, and
`bls_stats.core.http.build_client` mounts it for `www.bls.gov`, so the rest of the package
keeps one client, one retry policy (Req 27) and one exception family.

This is the only module that imports curl_cffi.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any

import httpx
from curl_cffi import CurlECode, CurlError
from curl_cffi import requests as curl_requests

SESSION_OWNED_HEADERS: frozenset[str] = frozenset(
    {
        "accept",
        "accept-encoding",
        "accept-language",
        "connection",
        "content-length",
        "cookie",
        "host",
        "user-agent",
    }
)
"""Request headers the impersonating session supplies itself, dropped from each forwarded
request. httpx merges the client's defaults into every request (the descriptive User-Agent,
`Accept`, `Accept-Encoding`, `Connection`); sending them would contradict the Chrome
fingerprint, and P12 fetches `www.bls.gov` with the session's own headers and no
`Accept-Encoding` pin. The session's cookie jar owns `Cookie`. Any other header, such as a
`Range` or a conditional validator, is forwarded."""

WIRE_ONLY_HEADERS: frozenset[str] = frozenset({"content-encoding", "content-length", "set-cookie"})
"""Response headers kept out of the `httpx.Response`, and only in its `wire_headers` extension.

`Content-Encoding` and `Content-Length` describe the wire representation: curl has already
decoded the body, and httpx would decode it a second time. `Set-Cookie` stays with the session,
whose own jar already holds the cookie. In the client's shared jar, a `Domain=.bls.gov` cookie
would ride along to the httpx hosts, which stage S1.1 reached with no `www.bls.gov` cookie."""

CURL_TIMEOUT_CAP: tuple[float, float] = (30.0, 60.0)
"""The most curl gets as its (connect, read) timeout, in seconds (merge stage S1.3 C4).

In stream mode curl turns the pair into a connect timeout and a stall guard of
`ceil(connect + read)` seconds. Capped, a stalled `www.bls.gov` stream fails, and a close
after a stall returns, within 90 s, not the 600 s that `build_client`'s 300 s default gave
(plan 24 R1)."""

_HTTP_VERSIONS = {1: b"HTTP/1.0", 2: b"HTTP/1.1", 3: b"HTTP/2", 30: b"HTTP/3"}


def create_impersonating_session(*, timeout: float = 60.0) -> curl_requests.Session:
    """A curl_cffi session that passes `www.bls.gov`'s TLS-fingerprint bot detection (P12).

    `impersonate="chrome"` tracks the newest Chrome handshake curl_cffi supports and supplies
    matching default headers, so no User-Agent of ours is sent.

    Args:
        timeout: The session's default timeout in seconds. `ImpersonatingTransport` never
            relies on it: every request gets its own (connect, read) pair, capped by
            `CURL_TIMEOUT_CAP`. In stream mode, which the transport always uses, curl
            applies a timeout as the connect timeout and a stall guard, not as a cap on the
            whole transfer.

    Returns:
        A `curl_cffi.requests.Session`; the caller closes it.
    """
    return curl_requests.Session(impersonate="chrome", timeout=timeout)


class ImpersonatingTransport(httpx.BaseTransport):
    """An httpx transport that sends each request through an impersonating curl_cffi session.

    The session is created on the first request and reused, so its cookies persist across
    requests as a browser's would. For each request the transport:

    - drops `SESSION_OWNED_HEADERS` and forwards every other header, the method and the body;
    - never follows a redirect itself, so httpx follows each hop and routes it by host (P12);
    - passes curl a (connect, read) timeout on every request: httpx's own, capped by
      `CURL_TIMEOUT_CAP`;
    - streams the body, which curl has already decoded, dropping `WIRE_ONLY_HEADERS` from the
      response and keeping every header as received in the `wire_headers` extension;
    - maps every curl_cffi error, which subclasses `OSError` rather than an httpx exception,
      onto httpx's by curl's error code, because stream mode raises each failure as a plain
      `RequestException`: a timeout (code 28) becomes `httpx.TimeoutException` before the
      body and `httpx.ReadTimeout` mid-body, and any other failure `httpx.NetworkError` before
      the body and `httpx.ReadError` mid-body. `core.http`'s retry and callers'
      `except httpx.HTTPError` therefore see them.
    """

    def __init__(self, session_factory: Callable[[], Any] = create_impersonating_session) -> None:
        """Hold the factory; no session exists until the first request.

        Args:
            session_factory: Builds the session on first use. Tests pass a fake.
        """
        self._session_factory = session_factory
        self._session: Any = None

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        """Send `request` through the session and wrap the reply as an `httpx.Response`.

        Args:
            request: The request httpx routed to this transport.

        Returns:
            The response, its body streamed from curl. A failure while the body is read
            raises `httpx.ReadTimeout` (curl timed out) or `httpx.ReadError`.

        Raises:
            httpx.TimeoutException: curl timed out before the body.
            httpx.NetworkError: Any other curl failure before the body.
        """
        if self._session is None:
            self._session = self._session_factory()
        headers = {
            name: value
            for name, value in request.headers.items()
            if name.lower() not in SESSION_OWNED_HEADERS
        }
        try:
            response = self._session.request(
                request.method,
                str(request.url),
                headers=headers,
                data=request.read() or None,
                allow_redirects=False,
                stream=True,
                **_timeout_kwargs(request),
            )
        except CurlError as exc:
            error = httpx.TimeoutException if _is_timeout(exc) else httpx.NetworkError
            raise error(str(exc), request=request) from exc
        wire = httpx.Headers(list(response.headers.multi_items()))
        return httpx.Response(
            response.status_code,
            headers=[(k, v) for k, v in wire.multi_items() if k.lower() not in WIRE_ONLY_HEADERS],
            stream=_CurlStream(response, request),
            request=request,
            extensions={
                "http_version": _HTTP_VERSIONS.get(response.http_version, b"HTTP/1.1"),
                "wire_headers": wire,
            },
        )

    def close(self) -> None:
        """Close the session, if one was created."""
        if self._session is not None:
            self._session.close()
            self._session = None


def _is_timeout(exc: CurlError) -> bool:
    """Whether a curl failure is curl's timeout (`CURLE_OPERATION_TIMEDOUT`, code 28).

    In stream mode curl_cffi raises every failure as a plain `RequestException` carrying
    curl's code, never its `Timeout` subclass, so the code is the only reliable signal.
    """
    return exc.code == CurlECode.OPERATION_TIMEDOUT


def _timeout_kwargs(request: httpx.Request) -> dict[str, tuple[float, float]]:
    """curl's `(connect, read)` timeout: httpx's per-request pair, capped by `CURL_TIMEOUT_CAP`.

    Each part is httpx's value where it is lower than the cap, and the cap where it is higher
    or missing. In stream mode curl_cffi turns the pair into a connect timeout and a stall
    guard: the transfer fails once it has run below one byte a second for
    `ceil(connect + read)` seconds. It sets no cap on the whole transfer.
    """
    timeout = request.extensions.get("timeout", {})
    connect_cap, read_cap = CURL_TIMEOUT_CAP
    return {
        "timeout": (
            _capped(timeout.get("connect"), connect_cap),
            _capped(timeout.get("read"), read_cap),
        )
    }


def _capped(value: float | None, cap: float) -> float:
    """`value`, or `cap` where `value` is missing or higher."""
    return cap if value is None else min(value, cap)


class _CurlStream(httpx.SyncByteStream):
    """A curl_cffi streamed body as an httpx byte stream; a mid-body failure is a `ReadError`."""

    def __init__(self, response: Any, request: httpx.Request) -> None:
        self._response, self._request = response, request

    def __iter__(self) -> Iterator[bytes]:
        try:
            yield from self._response.iter_content()
        except CurlError as exc:
            error = httpx.ReadTimeout if _is_timeout(exc) else httpx.ReadError
            raise error(str(exc), request=self._request) from exc

    def close(self) -> None:
        self._response.close()
