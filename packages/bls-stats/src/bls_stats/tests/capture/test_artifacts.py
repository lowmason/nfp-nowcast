"""The captured artifacts (stages S1.3 C7 and S1.3b C2), against hand-written copies of Req 8."""

from collections import Counter
from datetime import date

import pytest
from bls_stats.capture.artifacts import (
    Artifact,
    calendar_artifacts,
    due_artifacts,
    labstat_reference_artifacts,
    sweep_artifacts,
)

TS = "https://download.bls.gov/pub/time.series"
CEW = "https://data.bls.gov/cew/data/files"
REVISIONS = "https://www.bls.gov/cew/revisions/qcew-revisions.csv"

REQ_8_LABSTAT = [
    ("ces", f"{TS}/ce/ce.series"),
    ("ces", f"{TS}/ce/ce.datatype"),
    ("ces", f"{TS}/ce/ce.footnote"),
    ("ces", f"{TS}/ce/ce.industry"),
    ("ces", f"{TS}/ce/ce.period"),
    ("ces", f"{TS}/ce/ce.seasonal"),
    ("ces", f"{TS}/ce/ce.supersector"),
    ("ces", f"{TS}/ce/ce.data.0.AllCESSeries"),
    ("ces", "https://www.bls.gov/news.release/prebmk.htm"),  # P8's announcement (S1.3b C2)
    ("jolts", f"{TS}/jt/jt.series"),
    ("jolts", f"{TS}/jt/jt.area"),
    ("jolts", f"{TS}/jt/jt.dataelement"),
    ("jolts", f"{TS}/jt/jt.footnote"),
    ("jolts", f"{TS}/jt/jt.industry"),
    ("jolts", f"{TS}/jt/jt.period"),
    ("jolts", f"{TS}/jt/jt.ratelevel"),
    ("jolts", f"{TS}/jt/jt.seasonal"),
    ("jolts", f"{TS}/jt/jt.sizeclass"),
    ("jolts", f"{TS}/jt/jt.state"),
    ("jolts", f"{TS}/jt/jt.data.1.AllItems"),
    ("bed", f"{TS}/bd/bd.series"),
    ("bed", f"{TS}/bd/bd.county"),
    ("bed", f"{TS}/bd/bd.dataclass"),
    ("bed", f"{TS}/bd/bd.dataelement"),
    ("bed", f"{TS}/bd/bd.footnote"),
    ("bed", f"{TS}/bd/bd.industry"),
    ("bed", f"{TS}/bd/bd.msa"),
    ("bed", f"{TS}/bd/bd.ownership"),
    ("bed", f"{TS}/bd/bd.periodicity"),
    ("bed", f"{TS}/bd/bd.ratelevel"),
    ("bed", f"{TS}/bd/bd.seasonal"),
    ("bed", f"{TS}/bd/bd.sizeclass"),
    ("bed", f"{TS}/bd/bd.state"),
    ("bed", f"{TS}/bd/bd.unitanalysis"),
    ("bed", f"{TS}/bd/bd.data.1.AllItems"),
]


def _req_8_qcew(last_year: int) -> list[tuple[str, str]]:
    rows = []
    for y in range(2003, last_year + 1):
        rows.append(("qcew", f"{CEW}/{y}/csv/{y}_qtrly_singlefile.zip"))
        rows.append(("qcew", f"{CEW}/{y}/csv/{y}_q1_by_size.zip"))
    return [*rows, ("qcew", REVISIONS)]


def test_the_2026_list_is_req_8s_84_artifacts_in_sweep_order() -> None:
    got = [(a.program, a.url) for a in sweep_artifacts(2026)]
    assert got == REQ_8_LABSTAT + _req_8_qcew(2026)  # the same URLs, in C7's order
    counts = Counter(program for program, _ in got)
    assert counts == {"ces": 9, "jolts": 11, "bed": 15, "qcew": 49}
    assert len(got) == 84


def test_the_keys_are_unique_and_named_by_file() -> None:
    keys = [a.key for a in sweep_artifacts(2026)]
    assert len(set(keys)) == 84
    assert {
        "ces/ce.data.0.AllCESSeries",
        "jolts/jt.series",
        "qcew/2025_qtrly_singlefile.zip",
        "qcew/2025_q1_by_size.zip",
        "qcew/qcew-revisions.csv",
        "ces/prebmk.htm",
    } <= set(keys)


def test_a_january_2027_clock_adds_2027s_two_zips() -> None:
    before, after = sweep_artifacts(2026), sweep_artifacts(2027)
    added = [a.key for a in after if a not in before]
    assert added == ["qcew/2027_qtrly_singlefile.zip", "qcew/2027_q1_by_size.zip"]
    assert after[-1].url == REVISIONS  # the revisions CSV stays last


def test_only_the_www_artifacts_skip_the_head() -> None:
    assert [a.key for a in sweep_artifacts(2026) if not a.headable] == [
        "ces/prebmk.htm",
        "qcew/qcew-revisions.csv",
    ]


WWW = "https://www.bls.gov"
SCHEDULES = [f"{WWW}/schedule/news_release/{name}.htm" for name in ("empsit", "jolts", "cewbd")]
ARCHIVES = [f"{WWW}/bls/news-release/{name}.htm" for name in ("empsit", "jolts", "cewbd", "cewqtr")]
QCEW_PAGE = f"{WWW}/cew/release-calendar.htm"


def test_an_explicit_key_overrides_the_default() -> None:
    assert Artifact("ces", f"{TS}/ce/ce.series").key == "ces/ce.series"  # S1.3's default
    assert Artifact("_calendar", QCEW_PAGE, "_calendar/cew/release-calendar.htm").key == (
        "_calendar/cew/release-calendar.htm"
    )


def test_refresh_checks_bls_ics_the_schedule_pages_then_the_qcew_page() -> None:
    artifacts = calendar_artifacts("refresh")
    assert [a.url for a in artifacts] == [
        f"{WWW}/schedule/news_release/bls.ics",
        *SCHEDULES,
        QCEW_PAGE,
    ]
    assert [a.key for a in artifacts] == [
        "_calendar/schedule/news_release/bls.ics",
        "_calendar/schedule/news_release/empsit.htm",
        "_calendar/schedule/news_release/jolts.htm",
        "_calendar/schedule/news_release/cewbd.htm",
        "_calendar/cew/release-calendar.htm",
    ]
    assert {a.program for a in artifacts} == {"_calendar"}
    assert not any(a.headable for a in artifacts)  # www.bls.gov: GET-only (P12)


def test_build_checks_the_schedule_and_archive_pages_then_the_qcew_page() -> None:
    artifacts = calendar_artifacts("build")
    assert [a.url for a in artifacts] == [*SCHEDULES, *ARCHIVES, QCEW_PAGE]
    keys = [a.key for a in artifacts]
    assert "_calendar/schedule/news_release/empsit.htm" in keys
    assert "_calendar/bls/news-release/empsit.htm" in keys  # S1.3's empsit.htm collision ended
    both = {a.key for a in calendar_artifacts("refresh")} | set(keys)
    assert len(both) == 9  # the two modes together cover 9 keys
    with pytest.raises(ValueError, match="mode"):
        calendar_artifacts("weekly")


def test_a_labstat_release_is_due_its_full_history_data_file() -> None:
    assert due_artifacts("ces", date(2026, 10, 2)) == [
        Artifact("ces", f"{TS}/ce/ce.data.0.AllCESSeries")
    ]
    assert [a.key for a in due_artifacts("jolts", date(2026, 9, 29))] == [
        "jolts/jt.data.1.AllItems"
    ]
    assert [a.key for a in due_artifacts("bed", date(2026, 10, 28))] == ["bed/bd.data.1.AllItems"]


def test_a_qcew_release_is_due_its_years_and_the_years_before_zips() -> None:
    assert [a.key for a in due_artifacts("qcew", date(2026, 12, 2))] == [
        "qcew/2025_qtrly_singlefile.zip",
        "qcew/2025_q1_by_size.zip",
        "qcew/2026_qtrly_singlefile.zip",
        "qcew/2026_q1_by_size.zip",
    ]
    assert [a.key for a in due_artifacts("qcew", date(2003, 9, 1))] == [  # from 2003
        "qcew/2003_qtrly_singlefile.zip",
        "qcew/2003_q1_by_size.zip",
    ]


def test_a_labstat_programs_reference_files_are_its_series_and_mapping_files() -> None:
    keys = [a.key for a in labstat_reference_artifacts("jolts")]
    assert (
        keys
        == [key for key in (a.key for a in sweep_artifacts(2026)) if key.startswith("jolts/")][:-1]
    )
    with pytest.raises(ValueError, match="LABSTAT"):
        labstat_reference_artifacts("qcew")
