import logging
from datetime import date, timedelta
from pathlib import Path
from xml.etree import ElementTree

import pytest
from bls_stats.core.periods import ref_date
from bls_stats.registry import REGISTRY
from bls_stats.releases.feeds import ATOM, Release, parse_feed, poll

FIXTURES = Path(__file__).parent.parent / "fixtures" / "feeds"
# Each program's feed, named as `capture_fixtures.py feeds` names its capture.
LIVE_FEEDS = {p: s.feed_url.rsplit("/", 1)[-1].removesuffix(".rss") for p, s in REGISTRY.items()}


def _empsit() -> bytes:
    return (FIXTURES / "empsit.xml").read_bytes()


def _live(feed: str) -> bytes:
    """A feed as BLS served it on 2026-09-24 (`capture_fixtures.py feeds`)."""
    return (FIXTURES / f"{feed}.live.xml").read_bytes()


def _outside_a_year(releases: list[Release]) -> list[tuple[Release, timedelta]]:
    """Each release not out within a year after its reference period's `ref_date`, with its lag."""
    lags = [(r, r.release_date - ref_date(r.program, r.ref_year, r.ref_period)) for r in releases]
    return [(r, lag) for r, lag in lags if not timedelta(0) < lag < timedelta(days=366)]


def test_release_date_from_link_href_not_id() -> None:
    releases = parse_feed(_empsit(), "ces")
    assert releases[0].release_date == date(2025, 11, 20)  # oldest first


def test_monthly_year_inference_handles_shutdown_lag() -> None:
    sept = parse_feed(_empsit(), "ces")[0]
    assert (sept.ref_year, sept.ref_period) == (2025, 9)  # published 2025-11-20, 2-month lag


def test_benchmark_detected_structurally_not_textually() -> None:
    releases = {(r.ref_year, r.ref_period): r for r in parse_feed(_empsit(), "ces")}
    assert releases[(2026, 1)].is_benchmark is True  # January data ⇒ CES benchmark
    assert releases[(2026, 6)].is_benchmark is False


@pytest.mark.parametrize(
    ("feed", "program", "annual"),
    [
        ("empsit", "ces", {1}),
        ("jolts", "jolts", {1}),
        ("cewbd", "bed", {1}),
        ("cewqtr", "qcew", set()),
    ],
)
def test_a_feed_release_is_a_benchmark_at_its_familys_annual_period(feed, program, annual) -> None:
    """Merge stage S2.3 C4: CES's and JOLTS national's M01, BED's Q1; QCEW has no annual event,
    so its Q1 release is routine."""
    releases = parse_feed(_live(feed), program)
    assert any(r.ref_period == 1 for r in releases)  # each feed holds a first period
    assert {r.ref_period for r in releases if r.is_benchmark} == annual


def test_quarterly_parse_uses_link_date_despite_edited_entry() -> None:
    releases = parse_feed((FIXTURES / "cewbd.xml").read_bytes(), "bed")
    assert releases == [Release("bed", date(2026, 4, 29), 2025, 3, False)]


def test_unparseable_entry_skipped_not_fatal() -> None:
    xml = b"""<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom">
      <entry><title>Nothing useful here</title>
      <link href="https://www.bls.gov/news.release/archives/empsit_01022026.htm"/>
      <published>2026-01-02T08:30:00-05:00</published></entry></feed>"""
    assert parse_feed(xml, "ces") == []


@pytest.mark.network
def test_live_feeds_parse(caplog: pytest.LogCaptureFixture) -> None:
    from bls_stats.core.config import load_settings
    from bls_stats.core.http import build_client
    from bls_stats.releases.feeds import poll

    with caplog.at_level(logging.WARNING, logger="bls_stats.releases.feeds"):
        releases = poll(build_client(load_settings()), list(LIVE_FEEDS))
    assert {r.program for r in releases} == set(LIVE_FEEDS)  # every feed yields releases
    skipped = [r.getMessage() for r in caplog.records if r.name == "bls_stats.releases.feeds"]
    assert skipped == []  # and no entry is skipped: a total alone hid two dead feeds (plan 26)
    assert _outside_a_year(releases) == []  # nor a year off


_ENTRY = (
    '<entry xmlns="http://www.w3.org/2005/Atom">'
    "<title>Employment Situation for June</title>"
    '<link href="https://www.bls.gov/news.release/archives/empsit_{date}.htm"/>'
    "</entry>"
)


def _feed(*entries: str) -> bytes:
    body = "".join(entries)
    return f'<feed xmlns="http://www.w3.org/2005/Atom">{body}</feed>'.encode()


def test_parse_feed_skips_impossible_embedded_date() -> None:  # C-2
    good = _ENTRY.format(date="07032026")
    bad = _ENTRY.format(date="02292023")  # Feb 29 in a non-leap year
    out = parse_feed(_feed(bad, good), "ces")
    assert [r.release_date.isoformat() for r in out] == ["2026-07-03"]  # bad skipped, good kept


def test_poll_tolerates_non_xml_body() -> None:  # C-2
    import httpx

    def handler(request: httpx.Request) -> httpx.Response:
        if "empsit" in str(request.url):  # the ces feed serves an HTML maintenance page
            # Deliberately not well-formed XML (undefined entity) so it triggers
            # ElementTree.ParseError — a real maintenance page with `<html><body>down
            # </body></html>` alone is valid XML and would not exercise this path.
            return httpx.Response(200, text="<html><body>down &nbsp; for maintenance</body></html>")
        return httpx.Response(200, content=_feed(_ENTRY.format(date="07022026")))

    client = httpx.Client(transport=httpx.MockTransport(handler))
    out = poll(client, ["ces", "jolts"])  # empsit broken; jolts healthy
    assert {r.program for r in out} == {"jolts"}  # jolts survived, no exception raised


def test_poll_requests_each_feed_once_skips_failures_and_sorts_oldest_first() -> None:
    """Deferred item (bls-stats-1): each feed once; a 500 and a non-XML body each skipped."""
    import httpx
    from bls_stats.registry import REGISTRY
    from bls_stats.releases.feeds import poll_feeds

    feed = {p: REGISTRY[p].feed_url for p in REGISTRY}
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        seen.append(url)
        if url == feed["jolts"]:
            return httpx.Response(500)
        if url == feed["bed"]:
            return httpx.Response(200, text="<html><body>down &nbsp; for maintenance</body></html>")
        if url == feed["ces"]:  # the newest entry first, as BLS lists them
            return httpx.Response(
                200, content=_feed(*(_ENTRY.format(date=d) for d in ("10022026", "07022026")))
            )
        return httpx.Response(200, content=_feed())  # qcew: a feed with no entry

    client = httpx.Client(transport=httpx.MockTransport(handler))
    polled = poll_feeds(client, list(REGISTRY), sleep=lambda seconds: None)
    assert sorted(seen) == sorted([feed["ces"], feed["bed"], feed["qcew"], *[feed["jolts"]] * 4])
    assert polled.failed == [feed["jolts"], feed["bed"]]  # each skipped, the others parsed
    assert [r.release_date.isoformat() for r in polled.releases] == ["2026-07-02", "2026-10-02"]
    assert poll(client, ["ces"], sleep=lambda seconds: None) == polled.releases


@pytest.mark.parametrize("program", sorted(LIVE_FEEDS))
def test_every_live_entry_parses_to_a_period_within_a_year_of_its_release(program: str) -> None:
    """Plan 26, L3: the live BED and QCEW entries were all skipped, since the parser knew only a
    hand-written fixture's wording. Within a year also catches a wrong year's pick."""
    body = _live(LIVE_FEEDS[program])
    releases = parse_feed(body, program)
    assert len(releases) == len(ElementTree.fromstring(body).findall(f"{ATOM}entry")) == 12
    assert _outside_a_year(releases) == []


def test_a_quarterly_entry_is_the_latest_quarter_its_text_names() -> None:
    """QCEW's content runs "From first quarter 2025 to first quarter 2026"; BED's titles write
    ordinals, "4th quarter 2025"."""
    qcew = {r.release_date: (r.ref_year, r.ref_period) for r in parse_feed(_live("cewqtr"), "qcew")}
    bed = {r.release_date: (r.ref_year, r.ref_period) for r in parse_feed(_live("cewbd"), "bed")}
    assert qcew[date(2026, 8, 28)] == (2026, 1)
    assert qcew[date(2025, 12, 19)] == (2025, 2)  # "fully updated through 2nd quarter 2025"
    assert bed[date(2026, 7, 29)] == (2025, 4)


_QCEW_ENTRY = (
    '<entry xmlns="http://www.w3.org/2005/Atom">'
    "<title>{title}</title>"
    '<link href="https://www.bls.gov/news.release/archives/cewqtr_{date}.htm"/>'
    "</entry>"
)


def test_a_quarter_without_its_year_is_its_latest_before_the_release() -> None:
    """A county headline names its quarter bare, as `_infer_year` finds a month's year; a
    quarter that had not ended by the release is never the reference."""
    headline = "Kings, NY, has largest county {} quarter over-the-year wage gain"
    march = _QCEW_ENTRY.format(
        title=headline.format("3rd") + "; 2nd quarter 2026 data follow", date="03102026"
    )
    august = _QCEW_ENTRY.format(title=headline.format("1st"), date="08282026")
    releases = parse_feed(_feed(august, march), "qcew")
    assert [(r.release_date, r.ref_year, r.ref_period) for r in releases] == [
        (date(2026, 3, 10), 2025, 3),
        (date(2026, 8, 28), 2026, 1),
    ]


@pytest.mark.parametrize(
    ("text", "released", "quarter"),
    [
        ("Revised data for the 3rd quarter of 2024", "03102026", (2024, 3)),
        ("GROSS JOB GAINS IN FOURTH QUARTER 2025", "07292026", (2025, 4)),
        ("From first quarter 2025 to first  quarter\n2026", "08282026", (2026, 1)),
        ("Wages rose in the first-quarter 2026 data", "08282026", (2026, 1)),
        ("First quarter 2026, up from first quarter 2025", "08282026", (2026, 1)),
        ("Gains in 4th quarter 2025 topped the 1st quarter's", "07292026", (2025, 4)),
        ("Largest county 1st quarter wage gain; 2nd quarter data follow", "08282026", (2026, 1)),
    ],
    ids=[
        "of-year",
        "capitals",
        "spacing",
        "hyphen",
        "latest-not-last",
        "year-over-bare",
        "first-bare",
    ],
)
def test_a_quarter_reads_alike_across_bls_wordings(text, released, quarter) -> None:
    """BLS's feed text doubles spaces, so the later quarter must match however it is spaced,
    or the year-ago quarter is recorded in its place, silently (plan 26, L3 fix review)."""
    (release,) = parse_feed(_feed(_QCEW_ENTRY.format(title=text, date=released)), "qcew")
    assert (release.ref_year, release.ref_period) == quarter
