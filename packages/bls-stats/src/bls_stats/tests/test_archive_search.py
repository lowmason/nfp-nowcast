"""Offline tests of merge stage S2.4's archive-search script (V13; BLS V3), over synthetic inputs."""

import importlib.util
import sys
import zipfile
from datetime import UTC, date, datetime
from pathlib import Path

import polars as pl
import pytest
from bls_stats.core.periods import ref_date

SCRIPT = Path(__file__).with_name("archive_search.py")


def _load():
    spec = importlib.util.spec_from_file_location(SCRIPT.stem, SCRIPT)
    assert spec and spec.loader, f"cannot load {SCRIPT}"
    module = importlib.util.module_from_spec(spec)
    previous = sys.modules.get(spec.name)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        if previous is None:
            sys.modules.pop(spec.name, None)
        else:
            sys.modules[spec.name] = previous
    return module


@pytest.fixture(scope="module")
def search():
    return _load()


def _utc(*parts: int) -> datetime:
    return datetime(*parts, tzinfo=UTC)


def _schedule(*rows) -> pl.DataFrame:
    """Calendar rows of the schedule page: (year, quarter, release, full data, scheduled_at)."""
    return pl.DataFrame(
        [
            {
                "ref_date": ref_date("qcew", y, q),
                "release_date": release,
                "full_data_available_date": full,
                "scheduled_at": scheduled,
            }
            for y, q, release, full, scheduled in rows
        ],
        schema={
            "ref_date": pl.Date,
            "release_date": pl.Date,
            "full_data_available_date": pl.Date,
            "scheduled_at": pl.Datetime("us", "UTC"),
        },
    )


def _index(*rows) -> pl.DataFrame:
    """Calendar rows of the news-release index page: (year, quarter, release)."""
    return pl.DataFrame(
        [{"ref_date": ref_date("qcew", y, q), "release_date": release} for y, q, release in rows],
        schema={"ref_date": pl.Date, "release_date": pl.Date},
    )


SCHEDULE = _schedule(
    (2012, 1, date(2012, 9, 27), None, _utc(2012, 9, 27, 14)),
    (2016, 3, date(2016, 12, 7), None, _utc(2016, 12, 7, 15)),
    (2016, 4, date(2017, 3, 7), None, _utc(2017, 3, 7, 15)),
    (2017, 1, date(2017, 9, 6), date(2017, 9, 6), _utc(2017, 9, 6, 14)),
    (2017, 2, date(2017, 12, 5), date(2017, 12, 5), _utc(2017, 12, 5, 15)),
    (2017, 3, date(2018, 3, 8), date(2018, 3, 8), _utc(2018, 3, 8, 15)),
    (2017, 4, date(2018, 5, 23), date(2018, 6, 7), _utc(2018, 5, 23, 14)),
    (2018, 1, date(2018, 8, 22), date(2018, 9, 5), _utc(2018, 8, 22, 14)),
    (2025, 1, date(2025, 9, 9), None, _utc(2025, 9, 9, 14)),
)
INDEX = _index((2011, 4, date(2012, 6, 20)), (2012, 1, date(2012, 9, 27)))
COLUMNS = {2012: "single", 2016: "single", 2017: "dual", 2018: "dual", 2025: "single"}


def test_eras_reads_each_tables_columns_and_the_notes_dates(search) -> None:
    html = b"""<html><body>
    <h2>2026 News Releases</h2><h2>2024 News Releases and Full Data Availability</h2>
    <h2>2016 News Releases</h2><h2>2024 News Releases</h2><h2>Other Releases</h2>
    <p>The publication schedule for the County Employment and Wages news release has changed.
    Beginning with the release of QCEW data for the fourth quarter of 2017 on May 23, 2018, BLS
    separated the dates of the news release from the full QCEW data release.</p>
    <p>Below is the schedule of QCEW quarterly publication.</p>
    </body></html>"""
    found = search.eras(html)
    assert found["columns"] == {2016: "single", 2024: "dual", 2026: "single"}  # first heading wins
    assert [note["date"] for note in found["notes"]] == [date(2018, 5, 23)]
    assert found["notes"][0]["text"].startswith("The publication schedule")


def test_releases_date_each_quarter_by_its_era(search) -> None:
    frame = search.releases(SCHEDULE, INDEX, COLUMNS)
    rows = {row["quarter"]: row for row in frame.iter_rows(named=True)}
    assert frame["quarter"][0] == "2003Q1" and frame["quarter"][-1] == "2025Q1"
    assert rows["2003Q1"]["date_source"] == "none" and rows["2003Q1"]["knowledge_time"] is None
    assert rows["2011Q4"]["date_source"] == "index_news_release"
    assert rows["2011Q4"]["knowledge_time"] == search.end_of_day(date(2012, 6, 20))
    assert rows["2012Q1"]["date_source"] == "single_column_2012_2016"
    assert rows["2012Q1"]["index_agrees"] is True
    assert rows["2012Q1"]["knowledge_time"] == search.end_of_day(date(2012, 9, 27))
    assert rows["2017Q4"]["date_source"] == "full_data_column"
    assert rows["2017Q4"]["knowledge_time"] == search.end_of_day(date(2018, 6, 7))  # never 05-23
    assert rows["2025Q1"]["date_source"] == "single_column_2025"
    assert rows["2025Q1"]["knowledge_time"] == _utc(2025, 9, 9, 14)  # the era rule's scheduled_at
    assert rows["2017Q4"]["table_columns"] == "dual" and rows["2011Q4"]["table_columns"] is None
    assert search.end_of_day(date(2012, 9, 27)) == _utc(2012, 9, 28, 3, 59, 59, 999999)


def test_measure_maps_each_field_in_its_quarter(search) -> None:
    assert search.measure("Quarterly Establishments", 3) == "qtrly_estabs"
    assert search.measure("Total Quarterly Wages", 1) == "total_qtrly_wages"
    assert search.measure("March Employment", 1) == "month3_emplvl"
    assert search.measure("April Employment", 2) == "month1_emplvl"
    assert search.measure("December Employment", 4) == "month3_emplvl"
    assert search.measure("April Employment", 1) is None  # not a month of its quarter
    assert search.measure("Average Weekly Wage", 1) is None


def test_area_fips_maps_the_nation_states_and_territories(search) -> None:
    names = ["United States", "Alabama", "District of Columbia", "Puerto Rico", "Atlantis"]
    assert search.area_fips(names) == {
        "United States": "US000",
        "Alabama": "01000",
        "District of Columbia": "11000",
        "Puerto Rico": "72000",
        "Atlantis": None,
    }


CSV_SCHEMA = {
    "Year": pl.Int32,
    "Quarter": pl.Int32,
    "Area": pl.String,
    "Field": pl.String,
    **dict.fromkeys(
        (
            "Initial Value",
            "First Revised Value",
            "Second Revised Value",
            "Third Revised Value",
            "Fourth Revised Value",
            "Final Value",
        ),
        pl.String,
    ),
}


def _csv(*rows) -> pl.DataFrame:
    """Revisions-CSV rows: (year, quarter, area, field, the five print columns, final)."""
    return pl.DataFrame(
        [dict(zip(CSV_SCHEMA, row, strict=True)) for row in rows], schema=CSV_SCHEMA
    )


NA, NYP = "Not applicable", "Not yet published"
WHEN = {
    "2025Q4": _utc(2026, 6, 2, 14),
    "2026Q1": _utc(2026, 8, 28, 14),
    "2026Q2": _utc(2026, 12, 2, 15),
}
KNOWN = _utc(2026, 9, 23, 22, 55)


def test_attribution_checks_each_column_against_prints_of(search) -> None:
    frame = _csv(
        (2025, 4, "Alabama", "December Employment", "100", "101", NA, NA, NA, "101"),
        (2026, 1, "Alabama", "March Employment", "200", NYP, NYP, NYP, NYP, NYP),
    )
    prints = search.attribution(frame, WHEN, KNOWN)
    rows = {(row["quarter"], row["print"]): row for row in prints.iter_rows(named=True)}
    assert prints["ok"].all()
    assert rows[("2025Q4", 1)]["release"] == "2026Q1"
    assert rows[("2025Q4", 1)]["knowledge_time"] == WHEN["2026Q1"]
    assert rows[("2025Q4", 2)]["expected"] == NA and rows[("2025Q4", 2)]["release"] is None
    assert rows[("2026Q1", 1)]["release"] == "2026Q2" and rows[("2026Q1", 1)]["expected"] == NYP
    assert rows[("2026Q1", 4)]["release"] == "2027Q1" and rows[("2026Q1", 4)]["expected"] == NYP

    late = _csv((2025, 4, "Alabama", "December Employment", "100", NYP, NA, NA, NA, NYP))
    broken = search.attribution(late, WHEN, KNOWN)
    assert broken.filter(~pl.col("ok"))["print"].to_list() == [1]


def test_final_agrees_repeats_the_terminal_print(search) -> None:
    frame = _csv(
        (2025, 4, "Alabama", "December Employment", "100", "101", NA, NA, NA, "101"),
        (2025, 4, "Alaska", "December Employment", "50", "51", NA, NA, NA, "52"),
        (2026, 1, "Alabama", "March Employment", "200", NYP, NYP, NYP, NYP, NYP),
    )
    finals = search.final_agrees(frame)
    assert finals.rows() == [("2025Q4", 2, 1)]  # 2026Q1's terminal print is not yet published


SINGLEFILE_COLUMNS = (
    "area_fips",
    "own_code",
    "industry_code",
    "agglvl_code",
    "size_code",
    "year",
    "qtr",
    "qtrly_estabs",
    "month1_emplvl",
    "month2_emplvl",
    "month3_emplvl",
    "total_qtrly_wages",
)


def _zip(path: Path, rows: list[tuple[str, ...]]) -> Path:
    """A QCEW ZIP whose one CSV member quotes every field, as BLS's do."""
    lines = [",".join(f'"{v}"' for v in SINGLEFILE_COLUMNS)]
    lines += [",".join(f'"{v}"' for v in row) for row in rows]
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("2026.q1-q1.singlefile.csv", "\n".join(lines) + "\n")
    return path


def test_the_latest_print_meets_the_singlefiles_total(search, tmp_path) -> None:
    csv = search.latest(
        _csv(
            (2026, 1, "United States", "March Employment", "300", NYP, NYP, NYP, NYP, NYP),
            (2026, 1, "Alabama", "March Employment", "20", NYP, NYP, NYP, NYP, NYP),
            (2026, 1, "Alaska", "Total Quarterly Wages", "9", NYP, NYP, NYP, NYP, NYP),
            (2025, 4, "Alabama", "Quarterly Establishments", "7", "8", NA, NA, NA, "8"),
        )
    )
    assert sorted(csv.select("area_fips", "measure", "csv").rows())[-1] == (
        "US000",
        "month3_emplvl",
        300,
    )
    file = search.totals(
        _zip(
            tmp_path / "2026_qtrly_singlefile.zip",
            [
                ("US000", "0", "10", "10", "0", "2026", "1", "1", "1", "2", "300", "5"),
                ("US000", "5", "10", "11", "0", "2026", "1", "1", "1", "2", "250", "5"),  # private
                ("01000", "0", "10", "50", "0", "2026", "1", "1", "1", "2", "21", "5"),
                ("01000", "0", "10", "50", "0", "2025", "4", "8", "1", "2", "3", "5"),
            ],
        )
    )
    assert file.height == 15  # three total rows, five measures each; own 5 is not a total
    summary, differ = search.compare(csv, file)
    assert summary.rows() == [("2025Q4", 1, 1, 0, 0), ("2026Q1", 3, 1, 1, 1)]
    assert differ.select("area_fips", "outcome").rows() == [
        ("01000", "mismatched"),
        ("02000", "missing"),
    ]


def test_by_size_reach_and_when_the_file_was_last_written(search) -> None:
    rows = pl.DataFrame(
        {
            "area_fips": ["US000", "US000", "01000"],
            "qtr": ["1", "1", "1"],
            "own_code": ["5", "5", "5"],
            "agglvl_code": ["21", "27", "61"],
            "size_code": ["1", "2", "1"],
        }
    )
    assert search.by_size(rows) == {
        "rows": 3,
        "quarters": "1",
        "own": "5",
        "agglvl": "21,27,61",
        "size": "1,2",
        "areas": 2,
        "keep_set_levels": "21,61",
    }
    release = _utc(2026, 8, 28, 14)
    assert search.rewritten(_utc(2026, 8, 21), release, 2026) is False  # its first print
    assert search.rewritten(_utc(2026, 8, 21), _utc(2025, 9, 9, 14), 2025) is True
    assert search.rewritten(_utc(2015, 5, 7), None, 2003) is True  # after the end of 2004
    assert search.rewritten(_utc(2004, 6, 1), None, 2003) is False
    assert search.rewritten(None, release, 2026) is None


def test_stability_counts_restated_filled_and_withdrawn(search) -> None:
    seed = _csv(
        (2024, 1, "Alabama", "March Employment", "10", "11", "12", "13", "14", "14"),
        (2024, 1, "Alaska", "March Employment", "20", "21", "22", "23", "24", "24"),
    )
    capture = _csv(
        (2024, 1, "Alabama", "March Employment", "10", "11", "12", NYP, NYP, NYP),
        (2024, 1, "Alaska", "March Employment", "19", "21", "22", "23", NYP, NYP),
        (2016, 1, "Alaska", "March Employment", "5", NA, NA, NA, NA, "5"),
    )
    record = search.stability(seed, capture)
    assert (record["rows"], record["first_quarter"], record["last_quarter"]) == (
        3,
        "2016Q1",
        "2024Q1",
    )
    assert record["absent_from_seed"] == 1
    assert record["Initial Value"] == {"agree": 1, "restated": 1, "filled": 0, "withdrawn": 0}
    assert record["Third Revised Value"] == {"agree": 1, "restated": 0, "filled": 1, "withdrawn": 0}
    assert record["Final Value"]["filled"] == 2
    cells = search.restated(seed, capture, "20250101000000")
    assert cells.select("Area", "column", "then", "now").rows() == [
        ("Alaska", "Initial Value", "19", "20")
    ]
    withdrawn = search.stability(
        _csv((2024, 1, "Arizona", "March Employment", "30", NYP, NYP, NYP, NYP, NYP)),
        _csv((2024, 1, "Arizona", "March Employment", "30", "31", NYP, NYP, NYP, NYP)),
    )
    assert withdrawn["First Revised Value"] == {
        "agree": 0,
        "restated": 0,
        "filled": 0,
        "withdrawn": 1,
    }


def test_a_capture_is_attributed_to_the_release_it_was_written_for(search) -> None:
    released = search.releases(SCHEDULE, INDEX, COLUMNS)
    assert search.attributed(_utc(2016, 12, 1), released) == "2016Q3"
    assert search.attributed(_utc(2018, 5, 30), released) == "2017Q4"  # its full data, 06-07
    assert search.attributed(_utc(2015, 5, 6), released) is None  # an out-of-cycle rewrite
    assert search.attributed(_utc(2016, 11, 16), released) == "2016Q3"  # 21 days before 12-07
    assert search.attributed(_utc(2016, 11, 15), released) is None  # 22 days: past the window
    assert search.held_prints(2016, "2016Q3") == {"2016Q1": 2, "2016Q2": 1, "2016Q3": 0}
    assert search.held_prints(2016, "2017Q1") == {
        "2016Q1": 4,
        "2016Q2": 3,
        "2016Q3": 2,
        "2016Q4": 1,
    }
    files = [(2016, _utc(2016, 12, 1)), (2016, _utc(2015, 5, 6)), (2016, _utc(2017, 3, 1))]
    assert search.file_prints(files, released) == {
        "2016Q1": ["2@2016Q3", "3@2016Q4"],
        "2016Q2": ["1@2016Q3", "2@2016Q4"],
        "2016Q3": ["0@2016Q3", "1@2016Q4"],
        "2016Q4": ["0@2016Q4"],
    }
    assert search.recovered(["0@2016Q3", "1@2016Q4"], ["2016Q4", "2017Q1"]) == 1


def test_the_quarter_record_gives_each_quarter_its_verdicts(search) -> None:
    released = search.releases(SCHEDULE, INDEX, COLUMNS)
    prints = pl.DataFrame(
        [{"quarter": "2017Q1", "print": k, "expected": "number", "ok": True} for k in range(5)]
    )
    grain = pl.DataFrame(
        {"quarter": ["2017Q1"], "cells": [270], "matched": [270], "mismatched": [0], "missing": [0]}
    )
    singlefiles = {year: _utc(2015, 5, 6) for year in range(2003, 2016)} | {
        2016: _utc(2017, 8, 30),  # written for 2017 Q1's release
        2017: _utc(2018, 8, 30),  # and this one for 2018 Q1's
    }
    by_size_files = {2016: _utc(2017, 8, 30), 2017: _utc(2018, 8, 30)}
    wayback = pl.DataFrame(
        {
            "artifact_key": [
                "qcew/2016_qtrly_singlefile.zip",
                "qcew/2016_qtrly_singlefile.zip",
                "qcew/2015_qtrly_singlefile.zip",
                "qcew/2017_qtrly_singlefile.zip",  # truncated: holds no print
                "qcew/2017_qtrly_singlefile.zip",  # no Last-Modified: holds no print
            ],
            "same_as_archived": [False, False, True, False, False],
            "complete": [True, True, True, False, True],
            "orig_last_modified": [
                _utc(2016, 12, 1),
                _utc(2017, 3, 1),
                _utc(2016, 8, 30),
                _utc(2017, 11, 30),  # 5 days before 2017 Q2's release
                None,
            ],
        }
    )
    record = search.quarter_record(released, prints, grain, singlefiles, by_size_files, wayback)
    rows = {row["quarter"]: row for row in record.iter_rows(named=True)}
    assert record["quarter"][0] == "2003Q1" and record["quarter"][-1] == "2025Q1"
    assert rows["2017Q1"]["prints_before_t0"] == rows["2017Q1"]["dated_prints"] == 5
    assert (rows["2017Q1"]["verdict_total"], rows["2017Q1"]["verdict_industry"]) == (
        "exact",
        "exact_in_part",
    )
    assert rows["2017Q1"]["seed_prints_industry"] == "4@2018Q1"  # the terminal print
    assert rows["2016Q4"]["verdict_total"] == "retrospective"
    assert rows["2016Q4"]["seed_prints_industry"] == "1@2017Q1"
    assert rows["2016Q4"]["wayback_prints_industry"] == "0@2016Q4"
    assert (rows["2016Q4"]["verdict_industry"], rows["2016Q4"]["verdict_industry_wayback"]) == (
        "exact_in_part",
        "exact",
    )
    assert rows["2012Q1"]["verdict_industry"] == "retrospective"  # rewritten out of cycle
    assert rows["2017Q1"]["verdict_by_size"] == "exact_in_part"
    assert rows["2017Q2"]["verdict_by_size"] is None  # by size is Q1 only
    assert rows["2012Q1"]["verdict_by_size"] == "none"  # no 2012 file archived
    assert rows["2003Q1"]["verdict_total"] == "undated" and rows["2003Q1"]["dated_prints"] == 0
    assert rows["2011Q4"]["date_sources"] == "index_news_release,single_column_2012_2016"
    assert rows["2017Q2"]["wayback_prints_industry"] == ""  # neither 2017 capture counts

    mismatched = grain.with_columns(matched=pl.lit(269), mismatched=pl.lit(1))
    broken = search.quarter_record(
        released, prints, mismatched, singlefiles, by_size_files, wayback
    )
    assert broken.filter(pl.col("quarter") == "2017Q1")["verdict_total"].item() == "retrospective"


def test_runs_folds_consecutive_quarters_with_the_same_verdicts(search) -> None:
    record = pl.DataFrame(
        {
            "quarter": ["2003Q1", "2003Q2", "2017Q1", "2018Q1"],
            "verdict_total": ["undated", "undated", "exact", "exact"],
            "verdict_industry": ["undated", "undated", "exact_in_part", "exact_in_part"],
            "verdict_industry_wayback": ["undated", "undated", "exact", "exact"],
            "date_sources": ["none", "none", "full_data_column", "full_data_column"],
            "verdict_by_size": ["undated", None, "exact_in_part", "exact_in_part"],
            "verdict_by_size_wayback": ["undated", None, "exact_in_part", "exact_in_part"],
        }
    )
    lines = search.runs(record).splitlines()
    assert lines[2:4] == [
        "| 2003Q1–2003Q2 | undated | undated | undated | none |",
        "| 2017Q1–2018Q1 | exact | exact_in_part | exact | full_data_column |",
    ]
    assert lines[-2:] == [
        "| 2003Q1 | undated | undated |",
        "| 2017Q1–2018Q1 | exact_in_part | exact_in_part |",
    ]


def test_extend_dates_the_quarters_no_archived_page_dates(search) -> None:
    assert search.quarter_end(2003, 1) == date(2003, 3, 31)
    assert search.quarter_end(2012, 4) == date(2012, 12, 31)
    html = (
        b'<a href="/news.release/history/cewqtr_10152003.txt">Text</a>'
        b'<a href="/news.release/archives/cewqtr_10152003.pdf">PDF</a>'
        b'<a href="https://www.bls.gov/news.release/archives/cewqtr_06202012.htm">HTML</a>'
        b'<a href="/bls/news-release/cewqtr.htm">the index</a>'
    )
    assert search.index_links(html) == [date(2003, 10, 15), date(2012, 6, 20)]
    released = search.releases(SCHEDULE, INDEX, COLUMNS)
    dates = [date(2003, 10, 15), date(2012, 6, 20), date(2012, 7, 20), date(2012, 9, 27)]
    rows = {row["quarter"]: row for row in search.extend(released, dates).iter_rows(named=True)}
    assert rows["2003Q1"]["date_source"] == "index_link"
    assert rows["2003Q1"]["knowledge_time"] == search.end_of_day(date(2003, 10, 15))
    assert rows["2003Q1"]["after_t0"] is False  # recomputed for the newly dated quarter
    assert rows["2003Q2"]["date_source"] == "none"  # 2003-10-15 is 93 days off its lag
    assert rows["2003Q2"]["link_release_date"] is None
    assert rows["2011Q4"]["link_release_date"] == date(2012, 6, 20)  # the earlier of two
    assert rows["2011Q4"]["link_agrees"] is True
    assert rows["2011Q4"]["date_source"] == "index_news_release"  # the page's table dates it
    assert rows["2012Q1"]["link_release_date"] is None  # after LINKS_THROUGH
    assert rows["2012Q1"]["knowledge_time"] == search.end_of_day(date(2012, 9, 27))
