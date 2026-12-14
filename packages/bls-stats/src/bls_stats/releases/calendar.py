"""The release calendar's page parsers (BLS Req 10; merge stage S1.3b C4).

Each parser is a pure function from a page's bytes to `CalendarRow`s, and raises
`CalendarParseError` when it finds no row, so a relaid-out page never parses to nothing in
silence:

- `scrape_schedule`: a per-program schedule page, with each row's time as its `scheduled_at`;
- `scrape_archive`: a per-program archive index, with no time;
- `scrape_qcew_full_data`: the QCEW full-data schedule page.

`releases.ics.parse_ics` reads `bls.ics` into the same rows. A page row's series comes from the
row, never blindly from the page: a row naming a release takes that title's series
(`RELEASE_TITLES`), a row naming only its reference period takes its page's (`PAGE_SERIES`),
and a row naming any other release is skipped.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup, Tag

from bls_stats.core.periods import ref_date
from bls_stats.registry import REGISTRY, Frequency

log = logging.getLogger(__name__)

EASTERN_ZONE = "America/New_York"
"""The zone of every BLS release time (Req 10); `scheduled_at` is stored in UTC beside it."""

EASTERN = ZoneInfo(EASTERN_ZONE)
"""`EASTERN_ZONE` as a `tzinfo`."""

RELEASE_TITLES: dict[str, tuple[str, str]] = {
    "Employment Situation": ("ces", "empsit"),
    "Current Employment Statistics Preliminary Benchmark (National)": ("ces", "prebmk"),
    "Job Openings and Labor Turnover Survey": ("jolts", "jolts"),
    "State Job Openings and Labor Turnover": ("jolts", "jltst"),
    "Quarterly Data Series on Business Employment Dynamics": ("bed", "cewbd"),
    "County Employment and Wages": ("qcew", "cewqtr"),
    "County Employment and Wages Full Data Update": ("qcew", "cewqtr_full"),
}
"""The release titles the calendar keeps, as `bls.ics` spells them (C4): each maps to its
`(program, series)`. Every other title, a look-alike included, maps to nothing."""


class CalendarParseError(ValueError):
    """A calendar source that yields no row: a relaid-out page, or a body that is not one (C4)."""


@dataclass(frozen=True)
class CalendarRow:
    """One release as one calendar source lists it (C4).

    Attributes:
        program: The registry program.
        series: The BLS release code, such as `empsit` or `jltst` (`RELEASE_TITLES`).
        ref_date: The reference period's `core.periods.ref_date`; `None` when the source names
            none, as `bls.ics` does not.
        release_date: The release's date in `America/New_York`.
        scheduled_at: The release's instant in UTC; `None` when the source gives no time.
        full_data_available_date: The QCEW full-data date; `None` elsewhere.
    """

    program: str
    series: str
    ref_date: date | None
    release_date: date
    scheduled_at: datetime | None
    full_data_available_date: date | None = None


PAGE_SERIES: dict[str, str] = {"ces": "empsit", "jolts": "jolts", "bed": "cewbd", "qcew": "cewqtr"}
"""The series of a page row that names no release, only its reference period, by the page's
program (C4)."""

_LINK_DATE = re.compile(r"_(\d{2})(\d{2})(\d{4})\.htm")
_MONTH_NAMES = (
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
)
_MONTHS = {name: number for number, name in enumerate(_MONTH_NAMES, start=1)}
_QUARTERS = {"First": 1, "Second": 2, "Third": 3, "Fourth": 4}
_MONTH_TOKENS = {**_MONTHS, **{name[:3]: n for name, n in _MONTHS.items()}, "Sept": 9}
_MONTH_WORDS = "|".join(sorted(_MONTH_TOKENS, key=len, reverse=True))
_DATE = re.compile(rf"\b({_MONTH_WORDS})\.?\s+(\d{{1,2}}),\s*(\d{{4}})\b")
_PERIOD = re.compile(
    r"\b(?:(?P<month>" + "|".join(_MONTH_NAMES) + r")|(?P<quarter>First|Second|Third|Fourth)"
    r"\s+Quarter)(?:\s+(?P<year>\d{4}))?\b"
)
_ORDINAL_QUARTER = re.compile(r"\b([1-4])(?:st|nd|rd|th)\s+Quarter\s+(\d{4})\b")
_CLOCK = re.compile(r"\b(\d{1,2}):(\d{2})\s*([AaPp])\.?\s*[Mm]\b")
_FORMATS = re.compile(r"\(\s*(?:HTML|PDF|TXT)?\s*\)")
_TRAILING_FOR = re.compile(r"(?:^|\s)for$")
_YEAR_HEADING = re.compile(r"(\d{4})\b")


def parse_abbr_date(text: str) -> date | None:
    """The first date in `text` written as a month, a day and a year: `"Jul. 02, 2026"`.

    The month may be abbreviated, with or without its period (`"Sep."`, `"Sept."`, `"May."`),
    or spelled out (`"June"`, `"March"`), as the schedule and QCEW pages write it (C4).

    Args:
        text: Text to search.

    Returns:
        The date, or `None` when the text holds no such date or it does not exist.
    """
    m = _DATE.search(text)
    if m is None:
        return None
    try:
        return date(int(m.group(3)), _MONTH_TOKENS[m.group(1)], int(m.group(2)))
    except ValueError:
        return None


def clean_text(text: str) -> str:
    """A cell's text with `*` markers dropped and whitespace, non-breaking included, collapsed.

    Args:
        text: Text scraped from a page, such as `"Friday, Dec. 19, 2025 **"`.

    Returns:
        The text, single-spaced and stripped.
    """
    return " ".join(text.replace("*", " ").split())


def eastern_instant(day: date, text: str) -> datetime | None:
    """The instant of a clock time such as `"08:30 AM"` on `day` in `America/New_York`.

    Args:
        day: The release's date.
        text: A cell holding the time.

    Returns:
        The instant in UTC, or `None` when `text` holds no time that parses.
    """
    m = _CLOCK.search(text)
    if m is None or int(m.group(1)) > 12 or int(m.group(2)) > 59:
        return None
    hour = int(m.group(1)) % 12 + (12 if m.group(3).upper() == "P" else 0)
    return datetime.combine(day, time(hour, int(m.group(2))), tzinfo=EASTERN).astimezone(UTC)


def scrape_schedule(html: bytes, program: str) -> list[CalendarRow]:
    """A per-program schedule page's releases, with each row's time as its `scheduled_at` (C4).

    A row is a table row of at least two cells: the reference period, the release date, then
    the release time. The page's layout rows, whose one cell wraps the schedule table, are
    passed over.

    Args:
        html: The page's body.
        program: The page's registry program.

    Returns:
        One row per release, in page order, the first of any repeated release kept.

    Raises:
        CalendarParseError: The page lists no release.
    """
    rows = []
    for tr in BeautifulSoup(html, "lxml").find_all("tr"):
        cells = [clean_text(td.get_text(" ")) for td in tr.find_all("td", recursive=False)]
        if len(cells) < 2:
            continue
        released = parse_abbr_date(cells[1])
        at = eastern_instant(released, cells[2]) if released and len(cells) > 2 else None
        row = _page_row(cells[0], program, released=released, scheduled_at=at)
        if row is not None:
            rows.append(row)
    return _unique(rows, f"{program} schedule page")


def scrape_archive(html: bytes, program: str) -> list[CalendarRow]:
    """A per-program archive index's releases, each dated by its `_MMDDYYYY.htm` link (C4).

    A release's row is the list item holding its link, which names the reference period:
    `"June 2026 Employment Situation"`, `"May 2021 (HTML) (PDF)"`, or `"Third Quarter"`, whose
    year is the one in the list's heading (`"2025 Business Employment Dynamics"`). An archive
    gives no time, so `scheduled_at` is `None`.

    Args:
        html: The page's body.
        program: The page's registry program.

    Returns:
        One row per release, in page order, the first of any repeated release kept.

    Raises:
        CalendarParseError: The page lists no release.
    """
    rows = []
    for link in BeautifulSoup(html, "lxml").find_all("a", href=_LINK_DATE):
        m = _LINK_DATE.search(link["href"])
        try:
            released = date(int(m.group(3)), int(m.group(1)), int(m.group(2)))
        except ValueError:
            log.warning("%s archive page: impossible date in %r, skipped", program, link["href"])
            continue
        item = link.find_parent("li") or link
        label = clean_text(item.get_text(" "))
        year = _heading_year(link)
        row = _page_row(label, program, released=released, scheduled_at=None, year=year)
        if row is not None:
            rows.append(row)
    return _unique(rows, f"{program} archive page")


def scrape_qcew_full_data(html: bytes) -> list[CalendarRow]:
    """The QCEW full-data schedule page's releases, series `cewqtr` (C4; BLS Req 25).

    Every table whose first header is "Reference Quarter" is read, its columns found by header
    text: "Release Date" or "News Release Date", each followed by a "Release Time", and "Full
    Data Release Date".
    - A dual-column table (2017–2024) gives the news release's date and time, and the
      `full_data_available_date`.
    - A single-column table (2012–2016, and 2025 on) gives a release date and time, recorded
      as labeled, with no full-data date. V13 (stage S2.4) decides what each era's date means.

    A cell with no date, such as "To be determined", skips its row. A reference quarter listed
    more than once keeps its first dated row, and a later row with another date logs a
    WARNING.

    Args:
        html: The page's body.

    Returns:
        One row per reference quarter, in page order.

    Raises:
        CalendarParseError: The page lists no dated release.
    """
    by_quarter: dict[date, CalendarRow] = {}
    for table in BeautifulSoup(html, "lxml").find_all("table"):
        headers = [clean_text(th.get_text(" ")) for th in table.find_all("th")]
        release = _column(headers, "News Release Date", "Release Date")
        if not headers or headers[0] != "Reference Quarter" or release is None:
            continue
        timed = release + 1 < len(headers) and headers[release + 1] == "Release Time"
        full = _column(headers, "Full Data Release Date")
        for tr in table.find_all("tr"):
            cells = [clean_text(td.get_text(" ")) for td in tr.find_all("td")]
            row = _qcew_row(cells, len(headers), release, timed, full)
            if row is None:
                continue
            first = by_quarter.setdefault(row.ref_date, row)
            if first.release_date != row.release_date:
                log.warning(
                    "QCEW full-data page: %s listed again released %s; the first row, "
                    "released %s, stands",
                    row.ref_date,
                    row.release_date,
                    first.release_date,
                )
    if not by_quarter:
        raise CalendarParseError("QCEW full-data page: no dated release found")
    return list(by_quarter.values())


@dataclass(frozen=True)
class _Period:
    """A reference period a row names, and where in the row's text it was found."""

    monthly: bool
    year: int
    number: int
    span: tuple[int, int]


def _find_period(text: str, year: int | None) -> _Period | None:
    """The first month or quarter `text` names, its year from `year` when the text has none."""
    m = _PERIOD.search(text)
    found = int(m.group("year")) if m and m.group("year") else year
    if m is None or found is None:
        return None
    if m.group("month"):
        return _Period(True, found, _MONTHS[m.group("month")], m.span())
    return _Period(False, found, _QUARTERS[m.group("quarter")], m.span())


def _release_name(label: str, span: tuple[int, int]) -> str:
    """What a row names besides its period: `"Employment Situation for June 2026"` gives
    `"Employment Situation"`, and `"May 2021 (HTML) (PDF)"` gives `""`."""
    rest = " ".join(_FORMATS.sub(" ", f"{label[: span[0]]} {label[span[1] :]}").split())
    return _TRAILING_FOR.sub("", rest).strip()


def _page_row(
    label: str,
    page_program: str,
    *,
    released: date | None,
    scheduled_at: datetime | None,
    year: int | None = None,
) -> CalendarRow | None:
    """A page row's release, its series from the row (C4); `None` when it is none of ours."""
    period = _find_period(label, year)
    if period is None or released is None:
        return None
    name = _release_name(label, period.span)
    if not name:
        program, series = page_program, PAGE_SERIES[page_program]
    elif name in RELEASE_TITLES:
        program, series = RELEASE_TITLES[name]
    else:
        log.warning("%s page: %r names no release the calendar keeps, skipped", page_program, label)
        return None
    if period.monthly != (REGISTRY[program].frequency == Frequency.MONTHLY):
        log.warning("%s page: %r names no %s period, skipped", page_program, label, program)
        return None
    reference = ref_date(program, period.year, period.number)
    return CalendarRow(program, series, reference, released, scheduled_at)


def _qcew_row(
    cells: list[str], width: int, release: int, timed: bool, full: int | None
) -> CalendarRow | None:
    """A QCEW full-data table row's release, or `None` for a header or undated row."""
    m = _ORDINAL_QUARTER.search(cells[0]) if len(cells) == width else None
    released = parse_abbr_date(cells[release]) if m else None
    if m is None or released is None:
        return None
    return CalendarRow(
        "qcew",
        "cewqtr",
        ref_date("qcew", int(m.group(2)), int(m.group(1))),
        released,
        eastern_instant(released, cells[release + 1]) if timed else None,
        parse_abbr_date(cells[full]) if full is not None else None,
    )


def _heading_year(link: Tag) -> int | None:
    """The year that opens the heading before `link`, such as 2025 in "2025 Business Employment
    Dynamics"; `None` without one."""
    heading = link.find_previous("h4")
    m = _YEAR_HEADING.match(clean_text(heading.get_text(" "))) if heading else None
    return int(m.group(1)) if m else None


def _column(headers: list[str], *names: str) -> int | None:
    """The index of the first header that is one of `names`."""
    return next((i for i, header in enumerate(headers) if header in names), None)


def _unique(rows: list[CalendarRow], source: str) -> list[CalendarRow]:
    """`rows`, the first of each release kept; a source with no row raises (C4)."""
    if not rows:
        raise CalendarParseError(f"{source}: no release found")
    kept: dict[tuple[str, str, date], CalendarRow] = {}
    for row in rows:
        kept.setdefault((row.program, row.series, row.release_date), row)
    return list(kept.values())
