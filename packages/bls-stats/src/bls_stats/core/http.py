"""The one HTTP client (ARCH §10): P12's routing, 4xx fast-fail, 5xx backoff, throttle.

`build_client` routes by host (`specs/bls-stats-merge.md` P12): every `www.bls.gov` request
goes through the Chrome-impersonating session (`core.impersonate`), and every other host
through httpx with the descriptive User-Agent. `get`, `download` and `stream_raw` share one
retry policy (Req 27): a 4xx fails fast, and a 5xx or a transport error retries with
exponential backoff. `stream_raw` hands a GET's raw body to a caller's sink, attempt by
attempt, for the raw archive (merge stage S1.3). Credential query values (`api_key`,
`registrationkey`) are redacted (`redact`) from every log line and error message they write,
and from httpx's own request log line (a filter on the `httpx` logger), so a FRED key passed
as a query parameter reaches no log line. A raised `HTTPStatusError` still holds the full URL
in its `request.url` and `response.url`; callers must not log those.
"""

from __future__ import annotations

import logging
import re
import time as _time
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Protocol

import httpx

import bls_stats
from bls_stats.core.config import Settings
from bls_stats.core.impersonate import ImpersonatingTransport

log = logging.getLogger(__name__)

WWW_BLS_GOV = "all://www.bls.gov"
"""httpx mount pattern for P12's rule: `www.bls.gov` over either scheme, and no other host."""

_CREDENTIAL = re.compile(r"\b(api_key|registrationkey)=[^&\s'\"]+", re.IGNORECASE)


class _RedactingFilter(logging.Filter):
    """Redact credential query values from httpx's own request log lines.

    httpx logs every request's full URL, query included, at INFO on its `httpx` logger, so a
    FRED key passed as a query parameter would otherwise reach the CLI's INFO log.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        """Rewrite `record`'s message with credential values redacted; never drop it.

        Args:
            record: A record logged on the `httpx` logger.

        Returns:
            `True` always: the record is kept, and only its text changes.
        """
        message = record.getMessage()
        redacted = redact(message)
        if redacted != message:
            record.msg, record.args = redacted, ()
        return True


logging.getLogger("httpx").addFilter(_RedactingFilter())


def build_client(
    settings: Settings,
    timeout: float = 300.0,
    *,
    transport: httpx.BaseTransport | None = None,
    www_transport: httpx.BaseTransport | None = None,
) -> httpx.Client:
    """Construct the one shared `httpx.Client` used across the package (ARCH §10; P12).

    Every host but `www.bls.gov` gets httpx's own transport and the descriptive User-Agent
    (`bls-stats/<version> (<contact email>)`) that BLS's terms and the flat-file host require.
    `www.bls.gov` requests go to the transport mounted at `WWW_BLS_GOV`, by default an
    `ImpersonatingTransport`, which sends Chrome's headers in place of ours (P12). The client
    follows redirects itself, so each hop is routed by its own host.

    Args:
        settings: Resolved settings; `contact_email` is embedded in the User-Agent.
        timeout: Per-request timeout in seconds. Defaults generously (300s) to accommodate
            the 300+ MB flat-file downloads (ARCH §10).
        transport: Transport for every host but `www.bls.gov`; `None` uses httpx's own.
            Tests pass an `httpx.MockTransport`.
        www_transport: Transport mounted for `www.bls.gov`; `None` uses a new
            `ImpersonatingTransport`. Tests pass an `httpx.MockTransport`.

    Returns:
        A configured `httpx.Client` ready for `get`/`download`/`head_last_modified`.
    """
    ua = f"bls-stats/{bls_stats.__version__} ({settings.contact_email})"
    return httpx.Client(
        headers={"User-Agent": ua},
        timeout=timeout,
        follow_redirects=True,
        transport=transport,
        mounts={
            WWW_BLS_GOV: www_transport if www_transport is not None else ImpersonatingTransport()
        },
    )


def get(
    client: httpx.Client,
    url: str,
    *,
    params: Mapping[str, str | int] | None = None,
    retries: int = 3,
    backoff: float = 2.0,
    method: str = "GET",
    headers: Mapping[str, str] | None = None,
    sleep: Callable[[float], None] = _time.sleep,
) -> httpx.Response:
    """Issue one request with the package-wide retry policy (ARCH §7.4): 4xx fails fast,
    5xx/transport errors retry with exponential backoff.

    Args:
        client: The shared `httpx.Client` (see `build_client`).
        url: Request URL.
        params: Query parameters, merged into the URL by httpx. Credential values
            (`api_key`, `registrationkey`) are redacted from every log line and error message.
        retries: Maximum retry attempts after the first try (so `retries=3` allows up to 4
            total attempts).
        backoff: Base delay in seconds; actual delay is `backoff * 2**attempt`.
        method: HTTP method, e.g. `"GET"` or `"HEAD"`.
        headers: Extra request headers (e.g. a `Range`), merged over the client's own
            User-Agent and defaults.
        sleep: Injected sleep function (real `time.sleep` by default) — swap in a no-op or
            recorder in tests for determinism (ARCH §9).

    Returns:
        The successful `httpx.Response` (a 2xx, possibly after retried 5xx or transport
        errors).

    Raises:
        httpx.HTTPStatusError: A 4xx response (raised immediately, no retry) or a 5xx
            response that persisted through all retries. Its message names the URL with
            credential values redacted.
        httpx.TransportError: A connection-level failure that persisted through all retries.
    """

    def attempt() -> httpx.Response:
        resp = client.request(method, url, params=params, headers=headers)
        _raise_for_status(resp)
        return resp

    return _retrying(attempt, url, retries=retries, backoff=backoff, sleep=sleep, label="retry")


def download(
    client: httpx.Client,
    url: str,
    dest: Path,
    *,
    retries: int = 3,
    backoff: float = 2.0,
    sleep: Callable[[float], None] = _time.sleep,
) -> Path:
    """Stream a URL to disk, applying the same 4xx-fail-fast / 5xx-retry policy as `get`.

    Streams in chunks rather than buffering in memory, so a 300+ MB flat file stays within
    Req 12's budget: peak RSS under 14 GiB, one-time commits included (merge stage S2.2b C13).
    Each retry truncates and rewrites `dest` from scratch (`"wb"` mode), so a partial prior
    attempt never leaves stale bytes on disk. A 4xx fails before `dest` is opened.

    Args:
        client: The shared `httpx.Client`.
        url: File URL to download.
        dest: Destination path; parent directories are created if missing.
        retries: Maximum retry attempts after the first try.
        backoff: Base delay in seconds; actual delay is `backoff * 2**attempt`.
        sleep: Injected sleep function, overridable for deterministic tests.

    Returns:
        `dest`, once the file has been fully written.

    Raises:
        httpx.HTTPStatusError: A 4xx response, or a 5xx response that persisted through
            all retries.
        httpx.TransportError: A connection-level failure, mid-stream included, that
            persisted through all retries.
    """
    dest.parent.mkdir(parents=True, exist_ok=True)

    def attempt() -> Path:
        with client.stream("GET", url) as resp:
            _raise_for_status(resp)
            with dest.open("wb") as fh:  # "wb" truncates any partial previous attempt
                for chunk in resp.iter_bytes():
                    fh.write(chunk)
        return dest

    return _retrying(
        attempt, url, retries=retries, backoff=backoff, sleep=sleep, label="download retry"
    )


class RawSink(Protocol):
    """Where `stream_raw` writes a GET's raw body, one attempt at a time."""

    def reset(self, response: httpx.Response) -> None:
        """Start over for an attempt, before its first byte.

        Args:
            response: The attempt's response, whose status passed; its headers name the
                body's `Content-Encoding`.
        """

    def write(self, chunk: bytes) -> None:
        """Take the attempt's next chunk of raw body bytes.

        Args:
            chunk: Bytes as the transport delivered them.
        """


def stream_raw(
    client: httpx.Client,
    url: str,
    sink: RawSink,
    *,
    headers: Mapping[str, str] | None = None,
    retries: int = 3,
    backoff: float = 2.0,
    sleep: Callable[[float], None] = _time.sleep,
) -> httpx.Response:
    """Stream a GET's raw body into `sink` under the package retry policy (Req 27).

    The body goes to the sink as the transport delivers it (`iter_raw`), with no
    `Content-Encoding` undone: a gzip-encoded body arrives as its gzip bytes. `www.bls.gov`'s
    transport hands over curl's decoded body (P12). Each attempt resets the sink before its
    first byte, so the sink ends holding only the last attempt's bytes; a 4xx fails fast
    before the sink is touched.

    Args:
        client: The shared `httpx.Client` (see `build_client`).
        url: File URL to fetch.
        sink: Receives each attempt's body (`RawSink`).
        headers: Extra request headers, such as an `Accept-Encoding` pin, merged over the
            client's own.
        retries: Maximum retry attempts after the first try.
        backoff: Base delay in seconds; actual delay is `backoff * 2**attempt`.
        sleep: Injected sleep function, overridable for deterministic tests.

    Returns:
        The final attempt's response, closed; its status, headers and extensions stay
        readable.

    Raises:
        httpx.HTTPStatusError: A 4xx response, or a 5xx response that persisted through all
            retries.
        httpx.TransportError: A connection-level failure, mid-body included, that persisted
            through all retries.
        Exception: Whatever the sink raises, which is not retried.
    """

    def attempt() -> httpx.Response:
        with client.stream("GET", url, headers=headers) as resp:
            _raise_for_status(resp)
            sink.reset(resp)
            for chunk in resp.iter_raw():
                sink.write(chunk)
        return resp

    return _retrying(
        attempt, url, retries=retries, backoff=backoff, sleep=sleep, label="stream retry"
    )


def head_last_modified(client: httpx.Client, url: str) -> datetime | None:
    """HEAD a URL and return its `Last-Modified` header, normalized to UTC.

    Used as the stale-file guard for increment fetches (ARCH §6.3): verifies a flat file has
    actually flipped to the new vintage before trusting its contents, rather than relying on
    feed timestamps (unreliable per ARCH §5.2).

    Args:
        client: The shared `httpx.Client`.
        url: File URL to check.

    Returns:
        The parsed `Last-Modified` timestamp as a timezone-aware UTC `datetime`, or `None` if
        the header is absent.
    """
    resp = get(client, url, method="HEAD")
    value = resp.headers.get("Last-Modified")
    if value is None:
        return None
    return parsedate_to_datetime(value).astimezone(UTC)


class Throttle:
    """A simple wall-clock rate limiter: `wait()` sleeps just enough to enforce a minimum
    interval between calls.

    Used to pace scrapes against BLS pages (ARCH §5.4) and could apply equally to the API v2
    engine's request cap (ARCH §6.1). Clock and sleep are injected for deterministic tests
    (ARCH §9).
    """

    def __init__(
        self,
        seconds: float,
        clock: Callable[[], float] = _time.monotonic,
        sleep: Callable[[float], None] = _time.sleep,
    ) -> None:
        """Initialize the throttle; the interval starts unarmed (first `wait()` never sleeps).

        Args:
            seconds: Minimum interval enforced between successive `wait()` calls.
            clock: Injected monotonic clock function.
            sleep: Injected sleep function.
        """
        self.seconds, self._clock, self._sleep = seconds, clock, sleep
        self._last: float | None = None

    def wait(self) -> None:
        """Block until at least `seconds` have elapsed since the previous `wait()` call.

        Returns immediately (no sleep) on the first call and whenever the interval has
        already elapsed.
        """
        if self._last is not None:
            remaining = self.seconds - (self._clock() - self._last)
            if remaining > 0:
                self._sleep(remaining)
        self._last = self._clock()


def redact(text: str) -> str:
    """Hide the value of every `api_key` or `registrationkey` query parameter in `text`.

    Args:
        text: Any text that may quote a request URL, such as an error message.

    Returns:
        `text` with each such value replaced by `REDACTED`.
    """
    return _CREDENTIAL.sub(r"\1=REDACTED", text)


def _raise_for_status(resp: httpx.Response) -> None:
    """`resp.raise_for_status()`, re-raised with credential values redacted from its message.

    httpx's message quotes the full request URL, query included. `from None` keeps the
    unredacted original out of a logged traceback.
    """
    try:
        resp.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise httpx.HTTPStatusError(
            redact(str(exc)), request=exc.request, response=exc.response
        ) from None


def _retrying[T](
    call: Callable[[], T],
    url: str,
    *,
    retries: int,
    backoff: float,
    sleep: Callable[[float], None],
    label: str,
) -> T:
    """Run `call` under the package retry policy (Req 27), shared by `get` and `download`.

    A 4xx `HTTPStatusError` is logged and re-raised at once. A 5xx or a `TransportError` is
    retried up to `retries` times, `backoff * 2**attempt` seconds apart, and the last one is
    raised. Every log line passes the URL and error through `redact`.
    """
    last_exc: httpx.HTTPError | None = None
    for attempt in range(retries + 1):
        try:
            return call()
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code < 500:
                log.error("HTTP %s for %s — failing fast", exc.response.status_code, redact(url))
                raise
            last_exc = exc
        except httpx.TransportError as exc:
            last_exc = exc
        if attempt < retries:
            delay = backoff * 2**attempt
            log.warning(
                "%s %d/%d for %s in %.1fs (%s)",
                label,
                attempt + 1,
                retries,
                redact(url),
                delay,
                redact(str(last_exc)),
            )
            sleep(delay)
    assert last_exc is not None
    raise last_exc
