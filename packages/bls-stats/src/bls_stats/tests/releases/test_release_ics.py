"""The `bls.ics` parser (stage S1.3b C4), on a trimmed live fixture and small in-test bodies."""

from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from bls_stats.releases.calendar import CalendarParseError
from bls_stats.releases.ics import parse_ics

ICS = Path(__file__).parent.parent / "fixtures" / "calendar" / "bls.ics"


def _ics(*events: tuple[str, str]) -> bytes:
    """A calendar of `(SUMMARY, DTSTART line)` events, with LF line ends as BLS serves them."""
    body = "".join(
        f"BEGIN:VEVENT\nUID:{n}\n{start}\nSUMMARY:{summary}\nEND:VEVENT\n"
        for n, (summary, start) in enumerate(events)
    )
    return f"BEGIN:VCALENDAR\nVERSION:2.0\n{body}END:VCALENDAR\n".encode()


def test_each_kept_title_maps_to_its_program_and_series() -> None:
    rows = parse_ics(ICS.read_bytes())
    assert sorted({(r.program, r.series) for r in rows}) == [
        ("bed", "cewbd"),
        ("ces", "empsit"),
        ("ces", "prebmk"),
        ("jolts", "jltst"),
        ("jolts", "jolts"),
        ("qcew", "cewqtr"),
        ("qcew", "cewqtr_full"),
    ]
    assert {r.ref_date for r in rows} == {None}  # the file names no reference period


def test_look_alike_and_other_titles_map_to_nothing() -> None:
    """The fixture also holds the Veterans release, the State and Area benchmark and the CPI."""
    rows = parse_ics(ICS.read_bytes())
    assert len(rows) == 9  # its 12 events less those three
    on_aug_28 = [(r.program, r.series) for r in rows if r.release_date == date(2026, 8, 28)]
    assert on_aug_28 == [("ces", "prebmk")]  # National, not State and Area


def test_eastern_times_become_utc_instants_across_the_clock_change() -> None:
    rows = {(r.series, r.release_date): r.scheduled_at for r in parse_ics(ICS.read_bytes())}
    assert rows[("jolts", date(2026, 9, 29))] == datetime(2026, 9, 29, 14, 0, tzinfo=UTC)  # EDT
    assert rows[("jolts", date(2026, 12, 1))] == datetime(2026, 12, 1, 15, 0, tzinfo=UTC)  # EST
    assert rows[("empsit", date(2025, 1, 10))] == datetime(2025, 1, 10, 13, 30, tzinfo=UTC)


def test_a_date_only_event_has_no_instant_and_a_utc_one_is_taken_as_is() -> None:
    body = _ics(
        ("Employment Situation", "DTSTART;VALUE=DATE:20261106"),
        ("County Employment and Wages", "DTSTART:20261202T150000Z"),
    )
    rows = {r.series: r for r in parse_ics(body)}
    assert (rows["empsit"].release_date, rows["empsit"].scheduled_at) == (date(2026, 11, 6), None)
    assert rows["cewqtr"].scheduled_at == datetime(2026, 12, 2, 15, 0, tzinfo=UTC)


def test_a_folded_line_unfolds() -> None:
    body = _ics(("Employment\r\n  Situation", "DTSTART;TZID=US-Eastern:20261002T083000"))
    (row,) = parse_ics(body)  # "Employment" + " Situation": the fold's one space is dropped
    assert (row.series, row.scheduled_at) == ("empsit", datetime(2026, 10, 2, 12, 30, tzinfo=UTC))


@pytest.mark.parametrize(
    "start",
    [
        "DTSTART;TZID=America/Chicago:20261002T083000",  # another zone
        "DTSTART:20261002T083000",  # a time with no zone
        "DTSTART;TZID=US-Eastern:2026-10-02",  # a value that does not parse
    ],
)
def test_a_start_the_parser_cannot_place_raises(start) -> None:
    with pytest.raises(CalendarParseError):
        parse_ics(_ics(("Employment Situation", start)))


def test_a_body_with_no_kept_event_raises() -> None:
    with pytest.raises(CalendarParseError, match="no event"):
        parse_ics(_ics())
    with pytest.raises(CalendarParseError):
        parse_ics(_ics(("Consumer Price Index", "DTSTART;TZID=US-Eastern:20261014T083000")))
