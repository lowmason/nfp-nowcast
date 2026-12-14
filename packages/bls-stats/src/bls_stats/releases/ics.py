"""The `bls.ics` parser (BLS Req 10; merge stage S1.3b C4).

`https://www.bls.gov/schedule/news_release/bls.ics` lists BLS's news releases as iCalendar
events, with dates and times. `parse_ics` reads each `VEVENT`'s `DTSTART` and `SUMMARY` into
`releases.calendar.CalendarRow`s:

- lines are unfolded (RFC 5545), and `SUMMARY`'s `\\,`, `\\;` and `\\\\` escapes are undone;
- `DTSTART;TZID=US-Eastern:…` is local time in `America/New_York`, converted to UTC; a UTC
  value (`…Z`) is taken as is; a date-only value (`VALUE=DATE`) gives no `scheduled_at`; any
  other zone, and a time with no zone, raise;
- `SUMMARY`, whitespace collapsed, must equal a `releases.calendar.RELEASE_TITLES` title
  exactly. Every other event is ignored.

The file names no reference period, so every row's `ref_date` is `None`. The parser needs no
dependency beyond the standard library.
"""

from __future__ import annotations

import re
from datetime import UTC, date, datetime

from bls_stats.releases.calendar import EASTERN, RELEASE_TITLES, CalendarParseError, CalendarRow

EASTERN_TZID = "US-Eastern"
"""The one `TZID` `bls.ics` uses; its `VTIMEZONE` is US Eastern time (stage S1.1 findings §3)."""

_FOLD = re.compile(r"\r?\n[ \t]")
_ESCAPE = re.compile(r"\\([,;\\])")


def parse_ics(body: bytes) -> list[CalendarRow]:
    """The releases `bls.ics` lists under the titles the calendar keeps.

    Args:
        body: The file's bytes, UTF-8.

    Returns:
        One row per mapped event, in file order, the first of any repeated release kept.

    Raises:
        CalendarParseError: The body holds no mapped event, or a mapped event's `DTSTART` has
            a zone other than `US-Eastern` or UTC, a time with no zone, or a value that does not
            parse.
    """
    rows: dict[tuple[str, str, date], CalendarRow] = {}
    event: dict[str, str] | None = None
    for line in _FOLD.sub("", body.decode("utf-8")).splitlines():
        if line == "BEGIN:VEVENT":
            event = {}
        elif line == "END:VEVENT" and event is not None:
            row = _row(event)
            if row is not None:
                rows.setdefault((row.program, row.series, row.release_date), row)
            event = None
        elif event is not None:
            name = line.partition(":")[0].split(";", 1)[0].upper()
            event.setdefault(name, line)
    if not rows:
        raise CalendarParseError("bls.ics: no event under a title the calendar keeps")
    return list(rows.values())


def _row(event: dict[str, str]) -> CalendarRow | None:
    """An event's row, or `None` when its title is not one the calendar keeps."""
    summary = event.get("SUMMARY", "").partition(":")[2]
    title = " ".join(_ESCAPE.sub(r"\1", summary).split())
    if title not in RELEASE_TITLES:
        return None
    if "DTSTART" not in event:
        raise CalendarParseError(f"bls.ics: {title!r} has no DTSTART")
    program, series = RELEASE_TITLES[title]
    release_date, scheduled_at = _start(event["DTSTART"])
    return CalendarRow(program, series, None, release_date, scheduled_at)


def _start(line: str) -> tuple[date, datetime | None]:
    """A `DTSTART` line's release date in `America/New_York`, and its instant in UTC."""
    head, _, value = line.partition(":")
    params = dict(param.partition("=")[::2] for param in head.split(";")[1:])
    value = value.strip()
    tzid = params.get("TZID")
    if params.get("VALUE") != "DATE" and not value.endswith("Z") and tzid != EASTERN_TZID:
        raise CalendarParseError(f"bls.ics: {line!r} is in zone {tzid!r}, not {EASTERN_TZID}")
    try:
        if params.get("VALUE") == "DATE":
            return datetime.strptime(value, "%Y%m%d").date(), None
        if value.endswith("Z"):
            instant = datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
            return instant.astimezone(EASTERN).date(), instant
        local = datetime.strptime(value, "%Y%m%dT%H%M%S").replace(tzinfo=EASTERN)
    except ValueError as exc:
        raise CalendarParseError(f"bls.ics: {line!r} does not parse: {exc}") from exc
    return local.date(), local.astimezone(UTC)
