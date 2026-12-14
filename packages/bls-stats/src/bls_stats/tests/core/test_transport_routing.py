"""P12's routing (merge spec P12): `build_client` sends every `www.bls.gov` URL the producer
knows through the impersonating transport, and every other host through httpx's own."""

from pathlib import Path

import httpx
from bls_stats.capture.artifacts import QCEW_BY_SIZE_URL
from bls_stats.core import http as core_http
from bls_stats.core.config import Settings, load_settings
from bls_stats.core.http import build_client, get
from bls_stats.engines.api_v2 import ENDPOINT as API_V2_ENDPOINT
from bls_stats.registry import REGISTRY
from bls_stats.releases.feeds import poll

FEEDS = Path(__file__).parent.parent / "fixtures" / "feeds"

# Req 8's enumerated www.bls.gov artifacts and BLS V1's surfaces that no registry field holds.
WWW_ARTIFACTS = (
    "https://www.bls.gov/cew/revisions/qcew-revisions.csv",
    "https://www.bls.gov/cew/release-calendar.htm",
    "https://www.bls.gov/schedule/news_release/bls.ics",
    "https://www.bls.gov/errata/",
    "https://www.bls.gov/news.release/prebmk.htm",
    "https://www.bls.gov/web/empsit/cesvindata.htm",
)
# Every other host the producer reaches, and two near misses.
OTHER_URLS = (
    "https://download.bls.gov/pub/time.series/jt/",  # doctor's reachability probe
    QCEW_BY_SIZE_URL.format(year=2024),
    API_V2_ENDPOINT,
    "https://api.stlouisfed.org/fred/series/observations",  # the FRED API
    "https://bls.gov/",  # the apex is not www.bls.gov
    "https://www.bls.gov.example.com/",  # nor is a lookalike
)


def _registry_urls() -> set[str]:
    """Every `*_url` field of every registry program, QCEW's `{year}` filled in."""
    urls = set()
    for spec in REGISTRY.values():
        for name, value in vars(spec).items():
            if name.endswith("_url") and isinstance(value, str):
                urls.add(value.format(year=2024))
    return urls


ALL_URLS = sorted({*_registry_urls(), *WWW_ARTIFACTS, *OTHER_URLS})


def _recorder(seen: list[httpx.Request]) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200)

    return httpx.MockTransport(handler)


def _route(urls) -> tuple[list[httpx.Request], list[httpx.Request]]:
    """GET each URL through `core.http.get` on a `build_client` whose two transports record."""
    www: list[httpx.Request] = []
    other: list[httpx.Request] = []
    client = build_client(load_settings(), transport=_recorder(other), www_transport=_recorder(www))
    for url in urls:
        get(client, url)
    return www, other


def test_every_known_url_is_routed_by_its_host() -> None:
    www, other = _route(ALL_URLS)
    expected_www = {url for url in ALL_URLS if httpx.URL(url).host == "www.bls.gov"}
    assert {str(r.url) for r in www} == expected_www
    assert {str(r.url) for r in other} == set(ALL_URLS) - expected_www
    assert {spec.feed_url for spec in REGISTRY.values()} <= expected_www
    assert {r.url.host for r in other} >= {
        "download.bls.gov",
        "data.bls.gov",
        "api.bls.gov",
        "api.stlouisfed.org",
    }
    assert all(r.headers["User-Agent"].startswith("bls-stats/") for r in other)


def test_the_mount_matches_www_bls_gov_on_either_scheme_only() -> None:
    urls = [
        "https://www.bls.gov/x",
        "http://www.bls.gov/x",
        "https://bls.gov/x",
        "https://www.bls.gov.example.com/x",
        "https://download.bls.gov/x",
    ]
    www, other = _route(urls)
    assert [str(r.url) for r in www] == urls[:2]
    assert [str(r.url) for r in other] == urls[2:]


def test_no_request_carries_a_bls_api_key(monkeypatch) -> None:
    """nfp_download's get_with_retry appended BLS_API_KEY to any bls.gov URL; here the key
    travels only in api_v2's POST body."""
    monkeypatch.setenv("BLS_API_KEY", "bls-test-key")
    www, other = _route(ALL_URLS)
    for request in www + other:
        assert "registrationkey" not in request.url.params
        assert "bls-test-key" not in str(request.url)


def test_build_client_mounts_the_impersonating_transport_by_default(monkeypatch) -> None:
    seen: list[str] = []

    class Recording(httpx.BaseTransport):
        def handle_request(self, request: httpx.Request) -> httpx.Response:
            seen.append(str(request.url))
            return httpx.Response(200)

    monkeypatch.setattr(core_http, "ImpersonatingTransport", Recording)
    client = build_client(Settings(), transport=httpx.MockTransport(lambda r: httpx.Response(204)))
    assert client.get("https://www.bls.gov/x").status_code == 200
    assert client.get("https://download.bls.gov/x").status_code == 204
    assert seen == ["https://www.bls.gov/x"]


def test_the_feed_poll_fetches_through_the_mount() -> None:
    """Owner decision 3: `feeds.poll` is unedited, yet its `www.bls.gov` fetch takes the mount."""
    www: list[str] = []

    def feed(request: httpx.Request) -> httpx.Response:
        www.append(str(request.url))
        return httpx.Response(200, content=(FEEDS / "empsit.xml").read_bytes())

    def elsewhere(request: httpx.Request) -> httpx.Response:
        raise AssertionError(f"{request.url} left the mount")

    client = build_client(
        Settings(),
        transport=httpx.MockTransport(elsewhere),
        www_transport=httpx.MockTransport(feed),
    )
    releases = poll(client, ["ces"])
    assert www == ["https://www.bls.gov/feed/empsit.rss"]
    assert releases and {r.program for r in releases} == {"ces"}
