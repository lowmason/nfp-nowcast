"""The calendar's page parsers (stage S1.3b C4), on trimmed live fixtures and in-test pages.

The fixtures under `fixtures/calendar/` are trimmed from the pages BLS served on the day they
were captured: each schedule page's release list, inside its layout table; a few years of each
archive index; and every table of the QCEW full-data page.
"""

import logging
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from bls_stats.releases.calendar import (
    CalendarParseError,
    parse_abbr_date,
    scrape_archive,
    scrape_qcew_full_data,
    scrape_schedule,
)

CALENDAR = Path(__file__).parent.parent / "fixtures" / "calendar"


def _page(name: str) -> bytes:
    return (CALENDAR / f"{name}.html").read_bytes()


def _schedule(*rows: tuple[str, str, str]) -> bytes:
    """A schedule page of `(label, date, time)` rows."""
    cells = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return f'<html><body><table class="release-list">{cells}</table></body></html>'.encode()


def test_a_schedule_rows_time_is_its_instant_in_eastern_time() -> None:
    rows = {r.release_date: r for r in scrape_schedule(_page("jolts_schedule"), "jolts")}
    assert len(rows) == 13 and {(r.program, r.series) for r in rows.values()} == {
        ("jolts", "jolts")
    }
    august = rows[date(2026, 9, 29)]
    assert august.ref_date == date(2026, 8, 31)  # JOLTS: the month's last business day
    assert august.scheduled_at == datetime(2026, 9, 29, 14, 0, tzinfo=UTC)  # 10:00 EDT
    assert rows[date(2026, 12, 1)].scheduled_at == datetime(2026, 12, 1, 15, 0, tzinfo=UTC)  # EST
    assert rows[date(2026, 5, 5)].ref_date == date(2026, 3, 31)  # "May. 05, 2026" parses


def test_the_layout_table_adds_no_row() -> None:
    """The release list sits in a layout table's cell; the as-built scrape counted it twice."""
    rows = scrape_schedule(_page("ces_schedule"), "ces")
    assert len(rows) == 13 and len({r.release_date for r in rows}) == 13
    assert rows[0].scheduled_at == datetime(2025, 12, 16, 13, 30, tzinfo=UTC)  # 08:30 EST


def test_a_bed_schedule_row_names_a_quarter() -> None:
    rows = {r.release_date: r for r in scrape_schedule(_page("bed_schedule"), "bed")}
    assert len(rows) == 5
    assert rows[date(2026, 4, 29)].ref_date == date(2025, 9, 12)  # Third Quarter 2025
    assert rows[date(2026, 10, 28)].scheduled_at == datetime(2026, 10, 28, 14, 0, tzinfo=UTC)


def test_a_time_that_does_not_parse_gives_no_instant() -> None:
    (row,) = scrape_schedule(_schedule(("June 2026", "Jul. 02, 2026", "TBA")), "ces")
    assert (row.release_date, row.scheduled_at) == (date(2026, 7, 2), None)


def test_a_row_naming_the_state_release_is_jltst() -> None:
    page = _schedule(
        ("June 2026", "Aug. 04, 2026", "10:00 AM"),
        ("State Job Openings and Labor Turnover for June 2026", "Aug. 19, 2026", "10:00 AM"),
    )
    rows = {r.release_date: (r.program, r.series) for r in scrape_schedule(page, "jolts")}
    assert rows == {date(2026, 8, 4): ("jolts", "jolts"), date(2026, 8, 19): ("jolts", "jltst")}


def test_a_row_naming_a_look_alike_is_skipped_and_logged(caplog) -> None:
    page = _schedule(
        ("Employment Situation for June 2026", "Jul. 02, 2026", "08:30 AM"),
        ("Employment Situation of Veterans for June 2026", "Jul. 02, 2026", "10:00 AM"),
    )
    with caplog.at_level(logging.WARNING, logger="bls_stats.releases.calendar"):
        rows = scrape_schedule(page, "ces")
    assert [(r.series, r.scheduled_at) for r in rows] == [
        ("empsit", datetime(2026, 7, 2, 12, 30, tzinfo=UTC))
    ]
    assert "Veterans" in caplog.text


def test_an_archive_reads_the_period_from_the_list_item() -> None:
    """JOLTS links its releases as "HTML" beside the period, and one item links twice."""
    rows = scrape_archive(_page("jolts_archive"), "jolts")
    assert len(rows) == 30  # 7 in 2026, 11 in 2025 (September's was not published), 12 in 2021
    by_release = {r.release_date: r for r in rows}
    assert by_release[date(2026, 2, 5)].ref_date == date(2025, 12, 31)  # "December 2025 (HTML)"
    may_2021 = [r.ref_date for r in rows if r.release_date == date(2021, 7, 7)]
    assert may_2021 == [date(2021, 5, 31)]  # its item links jolts_07072021.htm twice
    assert {(r.program, r.series, r.scheduled_at) for r in rows} == {("jolts", "jolts", None)}


def test_an_archive_item_naming_its_release_takes_that_series() -> None:
    rows = scrape_archive(_page("ces_archive"), "ces")  # "August 2026 Employment Situation"
    assert len(rows) == 19 and {(r.program, r.series) for r in rows} == {("ces", "empsit")}
    assert (rows[0].ref_date, rows[0].release_date) == (date(2026, 8, 12), date(2026, 9, 4))


def test_a_quarter_takes_its_year_from_the_lists_heading() -> None:
    bed = {r.release_date: r.ref_date for r in scrape_archive(_page("bed_archive"), "bed")}
    assert len(bed) == 8
    assert bed[date(2026, 7, 29)] == date(2025, 12, 12)  # "2025 …": Fourth Quarter 2025
    assert bed[date(2026, 4, 29)] == date(2025, 9, 12)  # "Third\xa0Quarter"
    qcew = scrape_archive(_page("qcew_archive"), "qcew")
    assert len(qcew) == 9 and (qcew[0].series, qcew[0].ref_date) == ("cewqtr", date(2026, 3, 12))


def test_a_dual_table_gives_the_news_instant_and_the_full_data_date() -> None:
    rows = {r.ref_date: r for r in scrape_qcew_full_data(_page("qcew_release_calendar"))}
    q3_2024 = rows[date(2024, 9, 12)]
    assert (q3_2024.release_date, q3_2024.full_data_available_date) == (
        date(2025, 2, 19),
        date(2025, 3, 5),
    )
    assert q3_2024.scheduled_at == datetime(2025, 2, 19, 15, 0, tzinfo=UTC)  # 10:00 EST
    assert (
        rows[date(2024, 12, 12)].release_date,
        rows[date(2024, 12, 12)].full_data_available_date,
    ) == (
        date(2025, 6, 4),
        date(2025, 6, 4),
    )  # "June 4, 2025": a full month name


def test_a_single_column_table_gives_no_full_data_date() -> None:
    rows = {r.ref_date: r for r in scrape_qcew_full_data(_page("qcew_release_calendar"))}
    q2_2025 = rows[date(2025, 6, 12)]  # "Friday, Dec. 19, 2025 **"
    assert (q2_2025.release_date, q2_2025.full_data_available_date) == (date(2025, 12, 19), None)
    assert rows[date(2016, 12, 12)].scheduled_at == datetime(2017, 6, 7, 14, 0, tzinfo=UTC)


def test_undated_rows_are_skipped_and_stale_tables_add_no_row() -> None:
    rows = scrape_qcew_full_data(_page("qcew_release_calendar"))
    assert len(rows) == 58  # 2012 Q1 to 2026 Q2: 2026's last two quarters are "To be determined"
    assert date(2026, 9, 12) not in {r.ref_date for r in rows}
    q3_2023 = next(r for r in rows if r.ref_date == date(2023, 9, 12))  # also TBD in stale copies
    assert (q3_2023.release_date, q3_2023.full_data_available_date) == (
        date(2024, 2, 21),
        date(2024, 3, 6),
    )  # "Wednesday,\xa0Feb. 21, 2024" and "Mar. 6,\xa02024"


def test_a_stale_duplicate_with_another_date_leaves_the_first_dated_row(caplog) -> None:
    table = (
        "<table><tr><th>Reference Quarter</th><th>Release Date</th><th>Release Time</th></tr>"
        "<tr><td>1st Quarter 2026</td><td>{}</td><td>10:00 AM</td></tr></table>"
    )
    page = f"<html><body>{table.format('Friday, Aug. 28, 2026')}{table.format('Friday, Aug. 21, 2026')}</body></html>"
    with caplog.at_level(logging.WARNING, logger="bls_stats.releases.calendar"):
        (row,) = scrape_qcew_full_data(page.encode())
    assert row.release_date == date(2026, 8, 28)
    assert "2026-03-12 listed again" in caplog.text


@pytest.mark.parametrize(
    "parse",
    [
        lambda body: scrape_schedule(body, "ces"),
        lambda body: scrape_archive(body, "jolts"),
        scrape_qcew_full_data,
    ],
    ids=["schedule", "archive", "qcew_full_data"],
)
def test_a_page_with_no_row_raises(parse) -> None:
    with pytest.raises(CalendarParseError):
        parse(b"<html><body><p>This page has moved.</p></body></html>")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Jul. 02, 2026", date(2026, 7, 2)),
        ("May 08, 2026", date(2026, 5, 8)),
        ("May. 05, 2026", date(2026, 5, 5)),
        ("Tuesday, June 2, 2026", date(2026, 6, 2)),
        ("Tuesday, March 9, 2021", date(2021, 3, 9)),
        ("Sept. 5, 2025", date(2025, 9, 5)),
        ("Tuesday, Sep. 9, 2025", date(2025, 9, 9)),
        ("Feb. 30, 2026", None),
        ("To be determined, 2027", None),
    ],
)
def test_parse_abbr_date_reads_every_month_form(text, expected) -> None:
    assert parse_abbr_date(text) == expected
