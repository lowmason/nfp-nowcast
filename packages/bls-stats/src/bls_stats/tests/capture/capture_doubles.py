"""Boundary doubles for the capture tests (merge stages S1.3 and S1.3b).

Only the boundaries are doubled: BLS by `FakeBLS`, an `httpx.MockTransport` script per URL and
method, and the clock and the sleep by `FakeClock`, whose sleep advances the clock and never
waits. The archive, the ledger and the capture code run for real. pytest's prepend import mode
puts this directory on `sys.path`, so a test module here imports this one by name.
"""

import gzip
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from bls_stats.capture.artifacts import BLS_ICS_URL, Artifact
from bls_stats.capture.calendar import run_calendar
from bls_stats.core.config import Settings
from bls_stats.registry import REGISTRY

DAY_1 = datetime(2026, 9, 24, 15, 0, tzinfo=UTC)
LM_1 = "Fri, 11 Sep 2026 12:30:00 GMT"
LM_2 = "Fri, 18 Sep 2026 12:30:00 GMT"
CALENDAR_FIXTURES = Path(__file__).resolve().parent.parent / "fixtures" / "calendar"
WWW = "https://www.bls.gov"
CALENDAR_PAGES = {
    f"{WWW}/schedule/news_release/bls.ics": "bls.ics",
    f"{WWW}/schedule/news_release/empsit.htm": "ces_schedule.html",
    f"{WWW}/schedule/news_release/jolts.htm": "jolts_schedule.html",
    f"{WWW}/schedule/news_release/cewbd.htm": "bed_schedule.html",
    f"{WWW}/bls/news-release/empsit.htm": "ces_archive.html",
    f"{WWW}/bls/news-release/jolts.htm": "jolts_archive.html",
    f"{WWW}/bls/news-release/cewqtr.htm": "qcew_archive.html",
    f"{WWW}/bls/news-release/cewbd.htm": "bed_archive.html",
    f"{WWW}/cew/release-calendar.htm": "qcew_release_calendar.html",
}
"""Each calendar source's URL, and the trimmed live fixture that stands in for it."""


class FakeClock:
    """The sweep's injected clock and sleep: `sleep` advances the clock at once."""

    def __init__(self, start: datetime) -> None:
        self.now = start

    def __call__(self) -> datetime:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += timedelta(seconds=seconds)

    def next_day(self) -> None:
        """15:00 UTC the next day, when the next sweep runs."""
        day = self.now + timedelta(days=1)
        self.now = day.replace(hour=15, minute=0, second=0, microsecond=0)


@dataclass
class Served:
    """One file as BLS serves it."""

    body: bytes
    last_modified: str | None = LM_1
    etag: str | None = '"0d41a43e941dd1:0"'


@dataclass(frozen=True)
class Seen:
    """One request as BLS received it."""

    method: str
    url: str
    at: datetime
    accept_encoding: str | None


class FakeBLS:
    """BLS's three hosts as the sweep meets them (stage S1.1 findings §1, §5, §6).

    - `download.bls.gov` answers a HEAD with the identity size, and a GET gzip-encoded under
      the pin.
    - `data.bls.gov` serves its ZIPs unencoded.
    - `www.bls.gov` hands over the decoded body, with `Content-Encoding` only in the
      `wire_headers` extension, as `ImpersonatingTransport` does (P12).

    A URL with no file answers 404. `fault(method, url, ...)` queues statuses, exceptions or
    whole responses that answer that method before the file does. Bodies are streams, as a
    real transport's are: a response built with `content=` is read, and decoded, at
    construction.
    """

    def __init__(self, clock: FakeClock) -> None:
        self.clock = clock
        self.files: dict[str, Served] = {}
        self.faults: dict[tuple[str, str], list[int | Exception | httpx.Response]] = {}
        self.seen: list[Seen] = []

    def serve(self, *artifacts: Artifact, version: str = "v1") -> None:
        for artifact in artifacts:
            self.files[artifact.url] = Served(f"{artifact.key} {version}\n".encode() * 40)

    def fault(self, method: str, url: str, *faults: int | Exception | httpx.Response) -> None:
        self.faults[(method, url)] = list(faults)

    def requests(self, method: str) -> list[Seen]:
        return [seen for seen in self.seen if seen.method == method]

    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(lambda request: self._answer(request, www=False))

    def www_transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(lambda request: self._answer(request, www=True))

    def _answer(self, request: httpx.Request, *, www: bool) -> httpx.Response:
        url = str(request.url)
        encoding = request.headers.get("accept-encoding")
        self.seen.append(Seen(request.method, url, self.clock(), encoding))
        queued = self.faults.get((request.method, url))
        if queued:
            fault = queued.pop(0)
            if isinstance(fault, Exception):
                raise fault
            return fault if isinstance(fault, httpx.Response) else httpx.Response(fault)
        served = self.files.get(url)
        if served is None:
            return httpx.Response(404)
        validators = {}
        if served.last_modified is not None:
            validators["Last-Modified"] = served.last_modified
        if served.etag is not None:
            validators["ETag"] = served.etag
        head = request.method == "HEAD"
        body = httpx.ByteStream(b"" if head else served.body)
        if www:
            wire = gzip.compress(served.body, mtime=0)
            on_wire = {**validators, "Content-Encoding": "gzip", "Content-Length": str(len(wire))}
            extensions = {"wire_headers": httpx.Headers(on_wire)}
            return httpx.Response(200, headers=validators, stream=body, extensions=extensions)
        if urlsplit(url).hostname == "download.bls.gov":
            if head:
                size = {"Content-Length": str(len(served.body))}
                return httpx.Response(200, headers={**validators, **size}, stream=body)
            gz = httpx.ByteStream(gzip.compress(served.body, mtime=0))
            return httpx.Response(
                200, headers={**validators, "Content-Encoding": "gzip"}, stream=gz
            )
        return httpx.Response(200, headers=validators, stream=body)


def serve_calendar(bls: FakeBLS) -> None:
    """Serve every calendar source from its fixture, with the validators BLS sends.

    `bls.ics` carries `Last-Modified` and `ETag`; the HTML pages carry neither (stage S1.1
    findings §6), so a same-content GET of one reads `restamp_only`.
    """
    for url, name in CALENDAR_PAGES.items():
        body = (CALENDAR_FIXTURES / name).read_bytes()
        html = name.endswith(".html")
        bls.files[url] = Served(body, **({"last_modified": None, "etag": None} if html else {}))


FEED_CODES = {"ces": "empsit", "jolts": "jolts", "bed": "cewbd", "qcew": "cewqtr"}
"""Each program's release code, as its feed's archive links carry it."""


def settings_for(root: Path | str) -> Settings:
    """Settings for a store root, with a contact address."""
    return Settings(store_uri=str(root), contact_email="me@example.org")


def feed_xml(program: str, *entries: tuple[date, str]) -> bytes:
    """`program`'s Atom feed of `(release date, reference period)` entries, oldest last.

    The period is what the feed's title names: a month (`"September"`) for a monthly program,
    or a quarter and year (`"First Quarter 2026"`) for a quarterly one (ARCH §5.2).
    """
    code = FEED_CODES[program]
    body = "".join(
        f"<entry><title>{program} release for {period}</title>"
        f'<link href="https://www.bls.gov/news.release/archives/{code}_{day:%m%d%Y}.htm"/>'
        "</entry>"
        for day, period in entries
    )
    return f'<feed xmlns="http://www.w3.org/2005/Atom">{body}</feed>'.encode()


def serve_feed(bls: FakeBLS, program: str, *entries: tuple[date, str]) -> None:
    """Serve `program`'s feed with `entries`, with no validators, as BLS serves its feeds."""
    bls.files[REGISTRY[program].feed_url] = Served(feed_xml(program, *entries), None, None)


def ics_body(*events: tuple[str, datetime]) -> bytes:
    """A `bls.ics` body of `(title, US Eastern wall-clock start)` events."""
    body = "".join(
        f"BEGIN:VEVENT\nUID:{n}\nDTSTART;TZID=US-Eastern:{start:%Y%m%dT%H%M%S}\n"
        f"SUMMARY:{title}\nEND:VEVENT\n"
        for n, (title, start) in enumerate(events)
    )
    return f"BEGIN:VCALENDAR\nVERSION:2.0\n{body}END:VCALENDAR\n".encode()


def refresh_calendar(
    root: Path, clock: FakeClock, bls: FakeBLS, *events: tuple[str, datetime]
) -> int:
    """Build `root`'s calendar from a `bls.ics` of `events`, by running `calendar refresh`.

    The other refresh sources are not served, so they read `absent`, and the calendar holds
    only the events' releases.
    """
    bls.files[BLS_ICS_URL] = Served(ics_body(*events))
    return run_calendar(
        settings_for(root),
        "refresh",
        clock=clock,
        sleep=clock.sleep,
        transport=bls.transport(),
        www_transport=bls.www_transport(),
        echo=lambda line: None,
    )
