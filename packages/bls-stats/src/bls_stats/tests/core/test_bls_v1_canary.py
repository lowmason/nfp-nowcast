"""BLS V1's permanent canary (`specs/bls-stats-spec.md` V1 and Req 28, as amended by
`specs/bls-stats-merge.md` P12).

The live test is marked `network`. It records the status each BLS host returns through the
producer transport, `bls_stats.core.http.build_client`:

- the five BLS V1 surfaces on `www.bls.gov`, which `build_client` sends through the
  impersonating session (P12). The schedule page is `empsit`'s, because
  `/schedule/news_release/cewqtr.htm` does not exist (stage S1.1 findings §1);
- one light request to each httpx host: `download.bls.gov`, `data.bls.gov` and `api.bls.gov`.
  P12 says V1 records the status each host returns, and Req 28 names `download.bls.gov`.

It records every status (a printed table and one `record_property` per surface) before it
asserts any, so one 403 cannot hide the rest. Under P12 a 403 no longer reopens T47; it fails
the canary. `www.bls.gov` requests are at least `WWW_DELAY_S` apart, and nothing is retried.
Stage S6.2 re-runs it from the AWS host::

    uv run pytest -m network packages/bls-stats/src/bls_stats/tests/core/test_bls_v1_canary.py -rA
"""

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import httpx
import pytest
from bls_stats.core.config import Settings, load_settings
from bls_stats.core.http import build_client

WWW_DELAY_S = 3.0
BLOCK_PAGE_MARKER = b"Access Denied"


@dataclass(frozen=True)
class Surface:
    """One canary request, and the evidence that its reply is genuine, not a block page."""

    key: str
    url: str
    markers: tuple[bytes, ...] = ()
    method: str = "GET"
    content_type: str = ""  # a HEAD reply has no body; its Content-Type is the evidence


SURFACES: tuple[Surface, ...] = (
    Surface("bls_ics", "https://www.bls.gov/schedule/news_release/bls.ics", (b"BEGIN:VCALENDAR",)),
    Surface("errata", "https://www.bls.gov/errata/", (b"Correction Status",)),
    Surface(
        "qcew_full_data_schedule", "https://www.bls.gov/cew/release-calendar.htm", (b"Full Data",)
    ),
    Surface(
        "schedule_empsit", "https://www.bls.gov/schedule/news_release/empsit.htm", (b"Employment",)
    ),
    Surface("archive_empsit", "https://www.bls.gov/bls/news-release/empsit.htm", (b"Employment",)),
    Surface("download_listing", "https://download.bls.gov/pub/time.series/jt/", (b"jt.series",)),
    Surface(
        "data_qcew_zip",
        "https://data.bls.gov/cew/data/files/2024/csv/2024_q1_by_size.zip",
        method="HEAD",
        content_type="zip",
    ),
    Surface(
        "api_v1",
        "https://api.bls.gov/publicAPI/v1/timeseries/data/CES0000000001",
        (b"REQUEST_SUCCEEDED",),
    ),
)


def is_genuine(surface: Surface, status: int | None, content_type: str, body: bytes) -> bool:
    """True for a 200 that carries the surface's evidence and is no block page."""
    if status != 200:
        return False
    if surface.method == "HEAD":
        return surface.content_type in content_type
    if not body or BLOCK_PAGE_MARKER in body[:4096]:
        return False
    return any(marker in body for marker in surface.markers)


def run_canary(
    client: httpx.Client,
    surfaces: tuple[Surface, ...] = SURFACES,
    *,
    sleep: Callable[[float], None] = time.sleep,
) -> list[dict[str, Any]]:
    """Request each surface once, in order, and record the outcome. Never raises or retries."""
    records: list[dict[str, Any]] = []
    www_requested = False
    for surface in surfaces:
        host = httpx.URL(surface.url).host
        if host == "www.bls.gov":
            if www_requested:
                sleep(WWW_DELAY_S)
            www_requested = True
        status, content_type, body, error = None, "", b"", None
        try:
            response = client.request(surface.method, surface.url)
            status = response.status_code
            content_type = response.headers.get("content-type", "")
            body = response.content
        except httpx.HTTPError as exc:
            error = f"{type(exc).__name__}: {exc}"
        records.append(
            {
                "key": surface.key,
                "host": host,
                "method": surface.method,
                "status": status,
                "genuine": is_genuine(surface, status, content_type, body),
                "content_type": content_type,
                "body_bytes": len(body),
                "error": error,
            }
        )
    return records


def format_records(records: list[dict[str, Any]]) -> str:
    """The records as a fixed-width table, one line per surface."""
    lines = [f"{'surface':26} {'host':18} {'method':6} {'status':>6}  genuine"]
    for r in records:
        status = r["status"] if r["status"] is not None else "-"
        line = f"{r['key']:26} {r['host']:18} {r['method']:6} {status:>6}  {r['genuine']}"
        lines.append(line + (f"  {r['error']}" if r["error"] else ""))
    return "\n".join(lines)


def test_the_canary_covers_the_five_v1_surfaces_and_each_httpx_host() -> None:
    www = [s.key for s in SURFACES if httpx.URL(s.url).host == "www.bls.gov"]
    assert www == [
        "bls_ics",
        "errata",
        "qcew_full_data_schedule",
        "schedule_empsit",
        "archive_empsit",
    ]
    others = {httpx.URL(s.url).host for s in SURFACES} - {"www.bls.gov"}
    assert others == {"download.bls.gov", "data.bls.gov", "api.bls.gov"}
    assert not any("cewqtr" in s.url for s in SURFACES)  # no such schedule page (S1.1 §1)
    assert not any("registrationkey" in s.url for s in SURFACES)  # unregistered: no key


def test_a_genuine_reply_is_a_200_with_evidence_and_no_block_page() -> None:
    errata = next(s for s in SURFACES if s.key == "errata")
    assert is_genuine(errata, 200, "text/html", b"<th>Correction Status</th>")
    assert not is_genuine(errata, 200, "text/html", b"<h1>Access Denied</h1> Correction Status")
    assert not is_genuine(errata, 200, "text/html", b"<html>down for maintenance</html>")
    assert not is_genuine(errata, 403, "text/html", b"Correction Status")
    assert not is_genuine(errata, None, "", b"")
    head = next(s for s in SURFACES if s.method == "HEAD")
    assert is_genuine(head, 200, "application/zip", b"")
    assert not is_genuine(head, 200, "text/html", b"")


def test_the_canary_records_every_surface_and_paces_www_bls_gov() -> None:
    def www(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/errata/":
            return httpx.Response(403, text="Access Denied")
        surface = next(s for s in SURFACES if s.url == str(request.url))
        return httpx.Response(200, content=b"<html>" + surface.markers[0] + b"</html>")

    def other(request: httpx.Request) -> httpx.Response:
        if request.url.host == "api.bls.gov":
            raise httpx.ConnectError("no route to host", request=request)
        if request.method == "HEAD":
            return httpx.Response(200, headers={"Content-Type": "application/zip"})
        return httpx.Response(200, content=b"<a href='jt.series'>jt.series</a>")

    slept: list[float] = []
    client = build_client(
        Settings(), transport=httpx.MockTransport(other), www_transport=httpx.MockTransport(www)
    )
    records = run_canary(client, sleep=slept.append)
    assert [r["key"] for r in records] == [s.key for s in SURFACES]
    by_key = {r["key"]: r for r in records}
    assert (by_key["errata"]["status"], by_key["errata"]["genuine"]) == (403, False)
    assert by_key["api_v1"]["status"] is None and "ConnectError" in by_key["api_v1"]["error"]
    assert [key for key, r in by_key.items() if r["genuine"]] == [
        "bls_ics",
        "qcew_full_data_schedule",
        "schedule_empsit",
        "archive_empsit",
        "download_listing",
        "data_qcew_zip",
    ]
    assert slept == [WWW_DELAY_S] * 4  # five www.bls.gov requests, four gaps; none elsewhere
    assert "errata" in format_records(records)


@pytest.mark.network
def test_bls_v1_canary(record_property) -> None:
    client = build_client(load_settings())
    try:
        records = run_canary(client)
    finally:
        client.close()
    for record in records:
        record_property(record["key"], f"{record['status']} genuine={record['genuine']}")
    print("\n" + format_records(records))
    failed = [r for r in records if not r["genuine"]]
    assert not failed, "not genuine: " + ", ".join(
        f"{r['key']}={r['status'] or r['error']}" for r in failed
    )
