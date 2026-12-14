from datetime import date
from pathlib import Path

from bls_stats.releases.calendar import scrape_archive, scrape_schedule

HTML = Path(__file__).parent.parent / "fixtures" / "html"


def test_scrape_archive_extracts_ref_and_release_dates() -> None:
    rows = {
        r.ref_date: r for r in scrape_archive((HTML / "empsit_archive.html").read_bytes(), "ces")
    }
    assert len(rows) == 3
    assert rows[date(2026, 6, 12)].release_date == date(2026, 7, 2)
    assert rows[date(2026, 1, 12)].release_date == date(2026, 2, 11)
    assert {(r.series, r.scheduled_at) for r in rows.values()} == {("empsit", None)}


def test_scrape_schedule_includes_upcoming() -> None:
    rows = scrape_schedule((HTML / "empsit_schedule.html").read_bytes(), "ces")
    assert {r.ref_date: r.release_date for r in rows}[date(2026, 7, 12)] == date(2026, 8, 7)
