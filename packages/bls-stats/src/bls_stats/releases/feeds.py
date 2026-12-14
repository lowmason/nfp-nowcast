"""Atom feed → typed Release events (ARCH §5.1–§5.2); `ingest`'s trigger (merge stage S1.3b C9)."""

from __future__ import annotations

import logging
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from xml.etree import ElementTree

import httpx

from bls_stats.native.footprint import annual_period
from bls_stats.registry import REGISTRY, Frequency

log = logging.getLogger(__name__)

ATOM = "{http://www.w3.org/2005/Atom}"
_LINK_DATE = re.compile(r"_(\d{2})(\d{2})(\d{4})\.htm")
_MONTHS = {
    m: i
    for i, m in enumerate(
        [
            "January",
            "February",
            "March",
            "April",
            "May",
            "June",
            "July",
            "August",
            "September",
            "October",
            "November",
            "December",
        ],
        start=1,
    )
}
_MONTH_RE = re.compile(r"\b(" + "|".join(_MONTHS) + r")\b")
_QUARTERS = {
    name: number
    for names in (("first", "second", "third", "fourth"), ("1st", "2nd", "3rd", "4th"))
    for number, name in enumerate(names, start=1)
}
_QUARTER_RE = re.compile(
    r"\b(" + "|".join(_QUARTERS) + r")[\s-]+quarter\b(?:\s+of\b)?(?:\s+(\d{4})\b)?", re.IGNORECASE
)


class FeedParseError(ValueError):
    """Raised when a feed's body is not valid XML (e.g. a non-XML 200 response such as a
    maintenance page). Entry-level issues are logged and skipped instead (see `parse_feed`);
    this is reserved for feed-level failures that `poll` catches and treats like a fetch
    failure — the feed is skipped for this run rather than aborting the whole poll."""


@dataclass(frozen=True)
class Release:
    """One detected BLS release event for a single program (ARCH §5.1).

    Produced by `parse_feed`/`poll` from an Atom feed entry. Each program's feed yields its
    own `Release` events, so each event carries its program's own `is_benchmark`
    determination (ARCH §5.2).

    Attributes:
        program: Registry key, e.g. `"ces"`.
        release_date: The date this release was (or will be) published, parsed from the
            archive-link href — the only stable identity key (ARCH §5.2); never from feed
            timestamps.
        ref_year: Reference year of the data this release covers.
        ref_period: Reference period within `ref_year` — month (1-12) or quarter (1-4) —
            read from the entry's title and content (`_ref_period`).
        is_benchmark: Whether this release is a benchmark event: its `ref_period` is its
            family's annual period (`native.footprint.annual_period`; merge stage S2.3 C4), M01
            for CES and JOLTS, Q1 for BED and none for QCEW. It is determined structurally
            (ARCH §5.2), never from feed text.
    """

    program: str
    release_date: date
    ref_year: int
    ref_period: int
    is_benchmark: bool


def _infer_year(month: int, published: date) -> int:
    """Latest occurrence of `month` strictly before the release date (ARCH §5.2)."""
    year = published.year
    if month >= published.month:
        year -= 1
    return year


def _ref_period(text: str, freq: Frequency, release_date: date) -> tuple[int, int] | None:
    """Extract `(ref_year, ref_period)` from entry text. Monthly titles omit the year
    (ARCH §5.2) and need `_infer_year`; a quarter comes from `_ref_quarter`."""
    if freq == Frequency.MONTHLY:
        m = _MONTH_RE.search(text)
        if not m:
            return None
        month = _MONTHS[m.group(1)]
        return _infer_year(month, release_date), month
    return _ref_quarter(text, release_date)


def _ref_quarter(text: str, published: date) -> tuple[int, int] | None:
    """The latest quarter the entry names with its year that had ended by its release.

    QCEW's entries run "From first quarter 2025 to first quarter 2026", of which the later is
    the reference, and BED's write "4th quarter 2025" or "the 1st quarter of 2023". When no
    quarter named with its year had ended by the release, the first one named bare, as in a
    county headline's "1st quarter over-the-year", takes its latest end before the release, as
    `_infer_year` finds a month's year.
    """
    spelled: list[tuple[int, int]] = []
    bare: list[tuple[int, int]] = []
    for m in _QUARTER_RE.finditer(text):
        quarter = _QUARTERS[m.group(1).lower()]
        if m.group(2):
            spelled.append((int(m.group(2)), quarter))
        else:
            bare.append((_infer_year(3 * quarter, published), quarter))
    ended = [(y, q) for y, q in spelled if (y, 3 * q) < (published.year, published.month)]
    if ended:
        return max(ended)
    return bare[0] if bare else None


def _is_benchmark(program: str, ref_period: int) -> bool:
    """Whether a feed release publishes its family's annual period: a JOLTS feed is national's."""
    return ref_period == annual_period(program, "national" if program == "jolts" else None)


def parse_feed(xml_bytes: bytes, program: str) -> list[Release]:
    """Parse one program's Atom feed body into `Release` events, oldest first (ARCH §5.1-§5.2).

    Feeds are Atom 1.0 despite the `.rss` extension. Each entry's release date comes from the
    archive-link href (`..._MMDDYYYY.htm`) — the only stable identity key; the Atom `id` is not
    stable (observed edited in place on `cewbd`) and entry timestamps are unreliable (embargo
    quirks, mislabeled UTC on some feeds). An entry without a parseable link or reference
    period is logged at WARNING and skipped rather than raising — calendar gaps and malformed
    entries are expected, not fatal (ARCH §5.2).

    Args:
        xml_bytes: Raw Atom feed body.
        program: Registry key whose `frequency` drives parsing.

    Returns:
        `Release` events sorted by `release_date` ascending. Empty if no entry parsed.
    """
    spec = REGISTRY[program]
    try:
        root = ElementTree.fromstring(xml_bytes)
    except ElementTree.ParseError as exc:
        raise FeedParseError(f"{program}: feed body is not valid XML: {exc}") from exc
    releases: list[Release] = []
    for entry in root.iter(f"{ATOM}entry"):
        link = entry.find(f"{ATOM}link")
        href = link.get("href", "") if link is not None else ""
        m = _LINK_DATE.search(href)
        if not m:
            log.warning("%s: entry without parseable archive link (%r) — skipped", program, href)
            continue
        try:
            release_date = date(int(m.group(3)), int(m.group(1)), int(m.group(2)))
        except ValueError:
            log.warning("%s: entry with impossible archive date (%r) — skipped", program, href)
            continue
        title = (
            (entry.findtext(f"{ATOM}title") or "") + " " + (entry.findtext(f"{ATOM}content") or "")
        )
        parsed = _ref_period(title, spec.frequency, release_date)
        if parsed is None:
            log.warning("%s: no reference period in entry %r — skipped", program, title[:80])
            continue
        ref_year, ref_period = parsed
        releases.append(
            Release(
                program,
                release_date,
                ref_year,
                ref_period,
                _is_benchmark(program, ref_period),
            )
        )
    releases.sort(key=lambda r: r.release_date)
    return releases


@dataclass(frozen=True)
class FeedPoll:
    """What one poll of the feeds found (merge stage S1.3b C9).

    Attributes:
        releases: The releases across every feed that parsed, oldest first.
        failed: The URL of each feed that failed to fetch or parse.
    """

    releases: list[Release]
    failed: list[str]


def poll_feeds(
    client: httpx.Client, programs: list[str], *, sleep: Callable[[float], None] = time.sleep
) -> FeedPoll:
    """Fetch each distinct feed once and parse it for every program that polls it (`poll`).

    Args:
        client: The shared `httpx.Client`.
        programs: Registry keys to poll, e.g. `["ces", "jolts"]`.
        sleep: Injected sleep for the retry backoff.

    Returns:
        The releases, as `poll` returns them, and the feeds that failed.
    """
    from bls_stats.core.http import get

    by_feed: dict[str, list[str]] = {}
    for p in programs:
        by_feed.setdefault(REGISTRY[p].feed_url, []).append(p)
    out: list[Release] = []
    failed: list[str] = []
    for url, progs in by_feed.items():
        try:
            body = get(client, url, sleep=sleep).content
            feed_releases = [r for p in progs for r in parse_feed(body, p)]
        except (httpx.HTTPError, FeedParseError) as exc:
            log.warning("feed %s failed (%s) — programs %s skipped this run", url, exc, progs)
            failed.append(url)
            continue
        out.extend(feed_releases)
    out.sort(key=lambda r: r.release_date)
    return FeedPoll(out, failed)


def poll(
    client: httpx.Client, programs: list[str], *, sleep: Callable[[float], None] = time.sleep
) -> list[Release]:
    """Fetch each distinct feed once and parse it for every program that polls it.

    Groups `programs` by their `feed_url`, downloads each feed a single time, then calls
    `parse_feed` once per program against those bytes, before any ledger anti-join
    (ARCH §5.2), so each program's events and failure isolation stay independent downstream.
    A feed that fails to fetch logs a warning and is skipped for this run; the programs it
    would have covered continue via the ledger's next poll.

    Args:
        client: The shared `httpx.Client`.
        programs: Registry keys to poll, e.g. `["ces", "jolts"]`.
        sleep: Injected sleep for the retry backoff.

    Returns:
        `Release` events across all requested programs and their feeds, sorted by
        `release_date` ascending.
    """
    return poll_feeds(client, programs, sleep=sleep).releases
