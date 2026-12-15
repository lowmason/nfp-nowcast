"""Merge stage S2.4's archive search (V13; BLS V3), read-only over a store root; run manually.

Usage:
    uv run --offline python packages/bls-stats/src/bls_stats/tests/archive_search.py \\
        COMMAND --root ROOT --out DIR

Each command reads the root's ledger through `capture.ledger.read_table` and its blobs through
`open_vintage`, writes only under `--out`, and names the vintages it read. Its inputs are the
seed's vintages, the earliest of each artifact, since the ledger only appends. `--help` lists the
commands, and each command's docstring says what it writes.
"""

import argparse
import json
import re
from calendar import monthrange
from collections.abc import Iterable, Mapping
from datetime import UTC, date, datetime, time, timedelta
from importlib.resources import as_file, files
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import polars as pl
from bls_stats.capture.archive import open_vintage
from bls_stats.capture.layout import FILE_VINTAGE, RELEASE_CALENDAR, location
from bls_stats.capture.ledger import read_table
from bls_stats.core.periods import ref_date
from bls_stats.engines.qcew import read_zip_csv
from bls_stats.native.footprint import prints_of
from bs4 import BeautifulSoup

REVISIONS = "qcew/qcew-revisions.csv"
SCHEDULE = "_calendar/cew/release-calendar.htm"
INDEX = "_calendar/bls/news-release/cewqtr.htm"
SERIES = "cewqtr"
FIRST_YEAR = 2003
"""M8's singlefile reach starts here, and so does the per-quarter record."""
T0 = datetime(2026, 9, 23, 22, 55, 15, 669427, tzinfo=UTC)
"""QCEW's `T₀`: the latest `first_observed_at` among its seed vintages (plan 25, Task 11)."""
SCHEDULED_FROM = date(2025, 6, 4)
"""Req 17's era rule: a release on or after this date takes the calendar's `scheduled_at`."""
PRINT_COLUMNS = (
    "Initial Value",
    "First Revised Value",
    "Second Revised Value",
    "Third Revised Value",
    "Fourth Revised Value",
)
"""The CSV's print columns: print k is the k-th column, `revision` k (Req 13)."""
FINAL = "Final Value"
CSV_COLUMNS = ("Year", "Quarter", "Area", "Field", *PRINT_COLUMNS, FINAL)
NUMBER = "number"
NOT_APPLICABLE = "Not applicable"
NOT_YET = "Not yet published"
MONTHS = (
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
TERRITORIES = {"Puerto Rico": "72", "Virgin Islands": "78"}
"""The CSV's two territories, which Req 3 keeps out of ingest scope."""
MEASURES = ("qtrly_estabs", "month1_emplvl", "month2_emplvl", "month3_emplvl", "total_qtrly_wages")
"""The native measures the CSV's five fields name."""
EASTERN = ZoneInfo("America/New_York")


def label(year: int, quarter: int) -> str:
    """A quarter's label, `YYYYQn`."""
    return f"{year}Q{quarter}"


def end_of_day(day: date) -> datetime:
    """The end of a day in `America/New_York`, in UTC (Req 17; P3)."""
    return datetime.combine(day, time.max, tzinfo=EASTERN).astimezone(UTC)


def ledger(root: str) -> pl.DataFrame:
    """The root's `ledger/file_vintage`."""
    frame = read_table(location(root, FILE_VINTAGE))
    if frame is None:
        raise SystemExit(f"{root}: no ledger/file_vintage")
    return frame


def seed_vintage(vintages: pl.DataFrame, key: str) -> dict[str, Any] | None:
    """An artifact's earliest vintage, the seed's, or `None` when the ledger has none."""
    rows = vintages.filter(pl.col("artifact_key") == key).sort("first_observed_at")
    return rows.row(0, named=True) if rows.height else None


def named(vintage: Mapping[str, Any]) -> dict[str, Any]:
    """What a record says of a vintage it read."""
    return {
        name: vintage[name].isoformat() if isinstance(vintage[name], datetime) else vintage[name]
        for name in (
            "artifact_key",
            "file_vintage_id",
            "content_sha256",
            "byte_size",
            "http_last_modified",
            "first_observed_at",
        )
    }


def required(vintages: pl.DataFrame, key: str) -> dict[str, Any]:
    """An artifact's seed vintage, which the command cannot run without."""
    vintage = seed_vintage(vintages, key)
    if vintage is None:
        raise SystemExit(f"{key}: no vintage in the ledger")
    return vintage


def write_json(record: Any, path: Path) -> None:
    """A JSON record, indented, dates as ISO strings."""
    path.write_text(json.dumps(record, indent=2, default=str) + "\n")


# --- schedule ------------------------------------------------------------------------------


def _note_date(text: str) -> date | None:
    match = re.search(r" on ([A-Z][a-z]+\.? \d{1,2}, \d{4})", text)
    if match is None:
        return None
    for form in ("%B %d, %Y", "%b %d, %Y"):
        try:
            return datetime.strptime(match[1].replace(".", ""), form).date()
        except ValueError:
            continue
    return None


def eras(html: bytes) -> dict[str, Any]:
    """The schedule page's table years, each `dual` or `single`, and its notes on the eras.

    A table headed "YYYY News Releases and Full Data Availability" has the dual columns; one
    headed "YYYY News Releases" has the single date. A note is a paragraph saying the
    publication schedule has changed, with the date it names.
    """
    soup = BeautifulSoup(html, "html.parser")
    columns: dict[int, str] = {}
    for heading in soup.find_all("h2"):
        text = " ".join(heading.get_text(" ", strip=True).split())
        match = re.fullmatch(r"(\d{4}) News Releases( and Full Data Availability)?", text)
        if match:
            columns.setdefault(int(match[1]), "dual" if match[2] else "single")
    notes = []
    for paragraph in soup.find_all("p"):
        text = " ".join(paragraph.get_text(" ", strip=True).split())
        if "publication schedule" in text and "has changed" in text:
            notes.append({"date": _note_date(text), "text": text})
    return {"columns": dict(sorted(columns.items())), "notes": notes}


def releases(
    schedule: pl.DataFrame, index: pl.DataFrame, columns: Mapping[int, str]
) -> pl.DataFrame:
    """Every QCEW release from `FIRST_YEAR`, keyed by its reference quarter, with its date source.

    Args:
        schedule: The schedule page's `release_calendar` rows.
        index: The news-release index page's `release_calendar` rows.
        columns: Each schedule table year's columns, from `eras`.

    Returns:
        One row per quarter, `FIRST_YEAR` Q1 to the schedule's last: its dates, the source of
        its full-data date (`full_data_column`, `single_column_2012_2016`, `single_column_2025`,
        `index_news_release` or `none`), and its `knowledge_time` by Req 17's era rule, which a
        release on or after `SCHEDULED_FROM` takes from `scheduled_at`.
    """
    last = schedule["ref_date"].max()
    quarters = [
        (year, quarter)
        for year in range(FIRST_YEAR, last.year + 1)
        for quarter in range(1, 5)
        if ref_date("qcew", year, quarter) <= last
    ]
    frame = pl.DataFrame(
        {
            "quarter": [label(y, q) for y, q in quarters],
            "ref_date": [ref_date("qcew", y, q) for y, q in quarters],
        }
    )
    frame = frame.join(
        schedule.select("ref_date", "release_date", "full_data_available_date", "scheduled_at"),
        on="ref_date",
        how="left",
    ).join(
        index.select("ref_date", pl.col("release_date").alias("index_release_date")),
        on="ref_date",
        how="left",
    )
    year = pl.col("ref_date").dt.year()
    table = year.replace_strict(dict(columns), default=None, return_dtype=pl.String)
    source = (
        pl.when(pl.col("full_data_available_date").is_not_null())
        .then(pl.lit("full_data_column"))
        .when(pl.col("release_date").is_not_null() & (year <= 2016))
        .then(pl.lit("single_column_2012_2016"))
        .when(pl.col("release_date").is_not_null() & (year >= 2025))
        .then(pl.lit("single_column_2025"))
        .when(pl.col("index_release_date").is_not_null())
        .then(pl.lit("index_news_release"))
        .otherwise(pl.lit("none"))
    )
    candidate = pl.coalesce("full_data_available_date", "release_date", "index_release_date")
    frame = frame.with_columns(
        table.alias("table_columns"),
        source.alias("date_source"),
        candidate.alias("full_data_date"),
        (pl.col("index_release_date") == pl.col("release_date")).alias("index_agrees"),
    )
    instants = [
        (
            None
            if day is None
            else scheduled
            if release is not None and release >= SCHEDULED_FROM
            else end_of_day(day)
        )
        for day, release, scheduled in frame.select(
            "full_data_date", "release_date", "scheduled_at"
        ).iter_rows()
    ]
    return frame.with_columns(
        pl.Series("knowledge_time", instants, dtype=pl.Datetime("us", "UTC"))
    ).with_columns((pl.col("knowledge_time") >= T0).alias("after_t0"))


def calendar_rows(root: str, key: str) -> pl.DataFrame:
    """The QCEW `release_calendar` rows an archived page supplied."""
    calendar = read_table(location(root, RELEASE_CALENDAR))
    if calendar is None:
        raise SystemExit(f"{root}: no ledger/release_calendar")
    return calendar.filter(
        (pl.col("program") == "qcew")
        & (pl.col("series") == SERIES)
        & (pl.col("artifact_key") == key)
    )


def schedule_command(root: str, out: Path) -> None:
    """`schedule`: `releases.tsv` and `schedule.json`."""
    vintages = ledger(root)
    page, index_page = required(vintages, SCHEDULE), required(vintages, INDEX)
    with open_vintage(root, page) as path:
        found = eras(path.read_bytes())
    schedule, index = calendar_rows(root, SCHEDULE), calendar_rows(root, INDEX)
    frame = releases(schedule, index, found["columns"])
    frame.write_csv(out / "releases.tsv", separator="\t")
    write_json(
        {
            "vintages": [named(page), named(index_page)],
            "calendar_vintages": {
                SCHEDULE: sorted(set(schedule["file_vintage_id"])),
                INDEX: sorted(set(index["file_vintage_id"])),
            },
            **found,
            "date_sources": dict(
                frame["date_source"].value_counts().sort("date_source").iter_rows()
            ),
            "index_disagrees": frame.filter(~pl.col("index_agrees"))["quarter"].to_list(),
        },
        out / "schedule.json",
    )
    print(
        f"schedule: {frame.height} quarters; {dict(frame['date_source'].value_counts().iter_rows())}"
    )


# --- revisions -----------------------------------------------------------------------------


def read_revisions(path: Path) -> pl.DataFrame:
    """The revisions CSV, every value a string, `Year` and `Quarter` as integers."""
    frame = pl.read_csv(path, infer_schema=False)
    if tuple(frame.columns) != CSV_COLUMNS:
        raise SystemExit(f"{path}: columns {frame.columns}, not {list(CSV_COLUMNS)}")
    return frame.with_columns(pl.col("Year").cast(pl.Int32), pl.col("Quarter").cast(pl.Int32))


def measure(field: str, quarter: int) -> str | None:
    """The native measure a CSV `Field` names in its quarter, or `None`."""
    if field == "Quarterly Establishments":
        return "qtrly_estabs"
    if field == "Total Quarterly Wages":
        return "total_qtrly_wages"
    month, _, rest = field.partition(" ")
    if rest == "Employment" and month in MONTHS:
        index = MONTHS.index(month) - 3 * (quarter - 1)
        if 0 <= index < 3:
            return f"month{index + 1}_emplvl"
    return None


def area_fips(names: Iterable[str]) -> dict[str, str | None]:
    """Each CSV `Area`'s `area_fips`: `US000`, a state's or territory's `ss000`, else `None`."""
    with as_file(files("bls_stats.reference") / "census_states.csv") as path:
        states = pl.read_csv(path, infer_schema=False)
    fips = dict(zip(states["state_name"], states["state_fips"], strict=True)) | TERRITORIES
    return {
        name: "US000" if name == "United States" else f"{fips[name]}000" if name in fips else None
        for name in names
    }


def state(value: str) -> str:
    """A CSV cell's state: `number`, or its text."""
    return NUMBER if re.fullmatch(r"\d+", value) else value


def attribution(
    frame: pl.DataFrame, when: Mapping[str, datetime | None], known: datetime
) -> pl.DataFrame:
    """Each (quarter, print) of the CSV, its release, and whether the CSV holds what it should.

    Print k of a quarter is the k-th release `prints_of` lists for it. In a CSV captured at
    `known`, its column should hold a number when that release's `knowledge_time` is before
    `known`, and `Not yet published` otherwise; a column past the quarter's terminal revision
    should hold `Not applicable`.

    Args:
        frame: The CSV, from `read_revisions`.
        when: Each release quarter's `knowledge_time`, from `releases`.
        known: When the CSV was captured.

    Returns:
        One row per (quarter, column): the print, its release and `knowledge_time`, the state
        expected, the states found with their counts, and `ok`.
    """
    rows = []
    for (year, quarter), cells in frame.group_by(["Year", "Quarter"], maintain_order=True):
        prints = prints_of("qcew", None, "U", (year, quarter))
        for k, column in enumerate(PRINT_COLUMNS):
            release = label(*prints[k].t_max) if k < len(prints) else None
            instant = when.get(release) if release else None
            expected = (
                NOT_APPLICABLE
                if release is None
                else NUMBER
                if instant is not None and instant < known
                else NOT_YET
            )
            found = cells[column].map_elements(state, return_dtype=pl.String).value_counts()
            counts = dict(found.iter_rows())
            rows.append(
                {
                    "quarter": label(year, quarter),
                    "print": k,
                    "column": column,
                    "release": release,
                    "knowledge_time": instant,
                    "expected": expected,
                    "found": json.dumps(dict(sorted(counts.items()))),
                    "ok": set(counts) == {expected},
                }
            )
    return pl.DataFrame(rows, schema_overrides={"knowledge_time": pl.Datetime("us", "UTC")})


def final_agrees(frame: pl.DataFrame) -> pl.DataFrame:
    """Per quarter whose terminal print is published: whether `Final Value` repeats it."""
    rows = []
    for (year, quarter), cells in frame.group_by(["Year", "Quarter"], maintain_order=True):
        terminal = PRINT_COLUMNS[len(prints_of("qcew", None, "U", (year, quarter))) - 1]
        published = cells.filter(pl.col(terminal).str.contains(r"^\d+$"))
        if published.height:
            agree = published.filter(pl.col(FINAL) == pl.col(terminal)).height
            rows.append(
                {"quarter": label(year, quarter), "cells": published.height, "agree": agree}
            )
    return pl.DataFrame(rows, schema={"quarter": pl.String, "cells": pl.Int64, "agree": pl.Int64})


def profile(frame: pl.DataFrame) -> dict[str, Any]:
    """BLS V3's first record: the CSV's columns, areas, fields, span and markers."""
    fips = area_fips(sorted(set(frame["Area"])))
    fields = sorted(set(frame["Field"]))
    unmapped = frame.filter(
        pl.struct("Field", "Quarter").map_elements(
            lambda row: measure(row["Field"], row["Quarter"]) is None, return_dtype=pl.Boolean
        )
    )
    per_quarter = frame.group_by(["Year", "Quarter"]).len()["len"]
    markers = {
        column: dict(
            sorted(
                frame[column].map_elements(state, return_dtype=pl.String).value_counts().iter_rows()
            )
        )
        for column in (*PRINT_COLUMNS, FINAL)
    }
    first = frame.sort("Year", "Quarter").row(0, named=True)
    last = frame.sort("Year", "Quarter").row(-1, named=True)
    return {
        "columns": frame.columns,
        "rows": frame.height,
        "areas": fips,
        "unmatched_areas": sorted(name for name, code in fips.items() if code is None),
        "territories": sorted(name for name in fips if name in TERRITORIES),
        "fields": fields,
        "unmapped_field_rows": unmapped.height,
        "first_quarter": label(first["Year"], first["Quarter"]),
        "last_quarter": label(last["Year"], last["Quarter"]),
        "quarters": int(per_quarter.len()),
        "rows_per_quarter": sorted(set(per_quarter.to_list())),
        "markers": markers,
        "unit_keys": sorted(
            f"{code}|0|10|{'10' if code == 'US000' else '50'}|0"
            for name, code in fips.items()
            if code is not None and name not in TERRITORIES
        ),
        "measures": list(MEASURES),
    }


def revisions_command(root: str, out: Path) -> None:
    """`revisions`: `v3-profile.json` and `v3-prints.tsv`, from `schedule`'s `releases.tsv`."""
    vintage = required(ledger(root), REVISIONS)
    with open_vintage(root, vintage) as path:
        frame = read_revisions(path)
    released = pl.read_csv(out / "releases.tsv", separator="\t", try_parse_dates=True)
    when = dict(released.select("quarter", "knowledge_time").iter_rows())
    prints = attribution(frame, when, vintage["first_observed_at"])
    prints.write_csv(out / "v3-prints.tsv", separator="\t")
    finals = final_agrees(frame)
    published = prints.filter(pl.col("expected") == NUMBER)
    latest = published.sort("knowledge_time")[-1].row(0, named=True)
    after = released.filter(pl.col("knowledge_time") > latest["knowledge_time"]).sort(
        "knowledge_time"
    )
    record = {
        "vintage": named(vintage),
        **profile(frame),
        "pattern_ok": bool(prints["ok"].all()),
        "pattern_failures": prints.filter(~pl.col("ok"))["quarter"].unique().sort().to_list(),
        "final_agrees": bool((finals["cells"] == finals["agree"]).all()),
        "latest_release_reflected": latest["release"],
        "next_release": after["quarter"][0] if after.height else None,
    }
    write_json(record, out / "v3-profile.json")
    print(
        f"revisions: {record['rows']} rows, {record['first_quarter']}–{record['last_quarter']},"
        f" {len(record['areas'])} areas, pattern_ok {record['pattern_ok']},"
        f" final_agrees {record['final_agrees']}, latest release {record['latest_release_reflected']}"
    )


# --- grain ---------------------------------------------------------------------------------


TOTAL = (
    (pl.col("own_code") == "0")
    & (pl.col("industry_code") == "10")
    & pl.col("agglvl_code").is_in(["10", "50"])
    & (pl.col("size_code") == "0")
)
"""A singlefile's total-covered rows: all ownerships, industries and sizes, national (agglvl 10)
and by state (agglvl 50)."""


def latest(frame: pl.DataFrame) -> pl.DataFrame:
    """Each CSV cell's latest published print, keyed by `area_fips`, year, quarter and measure."""
    fips = area_fips(sorted(set(frame["Area"])))
    numeric = [pl.when(pl.col(c).str.contains(r"^\d+$")).then(pl.col(c)) for c in PRINT_COLUMNS]
    return frame.select(
        pl.col("Area").replace_strict(fips, return_dtype=pl.String).alias("area_fips"),
        pl.col("Year").alias("year"),
        pl.col("Quarter").alias("qtr"),
        pl.struct("Field", "Quarter")
        .map_elements(lambda row: measure(row["Field"], row["Quarter"]), return_dtype=pl.String)
        .alias("measure"),
        pl.coalesce(list(reversed(numeric))).cast(pl.Int64).alias("csv"),
    ).filter(pl.col("csv").is_not_null())


def totals(path: Path) -> pl.DataFrame:
    """A singlefile's total-covered rows, one per (`area_fips`, year, quarter, measure)."""
    rows = read_zip_csv(path, TOTAL)
    return (
        rows.select("area_fips", "year", "qtr", *MEASURES)
        .unpivot(index=["area_fips", "year", "qtr"], variable_name="measure", value_name="file")
        .with_columns(
            pl.col("year").cast(pl.Int32),
            pl.col("qtr").cast(pl.Int32),
            pl.col("file").cast(pl.Int64),
        )
    )


def compare(csv: pl.DataFrame, file: pl.DataFrame) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Per quarter, how the CSV's cells meet the file's; and every cell that differs or is absent."""
    key = ["area_fips", "year", "qtr", "measure"]
    joined = csv.join(file, on=key, how="left")
    joined = joined.with_columns(
        pl.when(pl.col("file").is_null())
        .then(pl.lit("missing"))
        .when(pl.col("file") == pl.col("csv"))
        .then(pl.lit("matched"))
        .otherwise(pl.lit("mismatched"))
        .alias("outcome")
    )
    summary = (
        joined.group_by("year", "qtr")
        .agg(
            pl.len().alias("cells"),
            (pl.col("outcome") == "matched").sum().alias("matched"),
            (pl.col("outcome") == "mismatched").sum().alias("mismatched"),
            (pl.col("outcome") == "missing").sum().alias("missing"),
        )
        .sort("year", "qtr")
        .with_columns(pl.format("{}Q{}", "year", "qtr").alias("quarter"))
        .select("quarter", "cells", "matched", "mismatched", "missing")
    )
    return summary, joined.filter(pl.col("outcome") != "matched").sort(key)


def grain_command(root: str, out: Path) -> None:
    """`grain`: `grain.tsv`, `grain-mismatches.tsv` and `grain.json`."""
    vintages = ledger(root)
    vintage = required(vintages, REVISIONS)
    with open_vintage(root, vintage) as path:
        csv = latest(read_revisions(path))
    summaries, differences, read = [], [], []
    for year in sorted(set(csv["year"])):
        file_vintage = required(vintages, f"qcew/{year}_qtrly_singlefile.zip")
        with open_vintage(root, file_vintage) as path:
            file = totals(path)
        summary, differ = compare(csv.filter(pl.col("year") == year), file)
        summaries.append(summary)
        differences.append(differ)
        read.append(named(file_vintage))
        print(f"grain {year}: {summary.select(pl.exclude('quarter').sum()).row(0, named=True)}")
    pl.concat(summaries).write_csv(out / "grain.tsv", separator="\t")
    pl.concat(differences).write_csv(out / "grain-mismatches.tsv", separator="\t")
    write_json({"vintage": named(vintage), "singlefiles": read}, out / "grain.json")


# --- by size -------------------------------------------------------------------------------


BY_SIZE_KEEP = {"21", "22", "23", "24", "25", "26", "61", "62", "63", "64"}
"""Req 12's by-size keep-set (BLS Req 4, as plan 27 answered its third question)."""


def by_size(rows: pl.DataFrame) -> dict[str, Any]:
    """A Q1 by-size file's reach: its rows, quarters, ownerships, levels and sizes."""
    distinct = {
        name: sorted(set(rows[column]))
        for name, column in (
            ("quarters", "qtr"),
            ("own", "own_code"),
            ("agglvl", "agglvl_code"),
            ("size", "size_code"),
        )
    }
    return {
        "rows": rows.height,
        **{name: ",".join(values) for name, values in distinct.items()},
        "areas": rows["area_fips"].n_unique(),
        "keep_set_levels": ",".join(sorted(BY_SIZE_KEEP & set(distinct["agglvl"]))),
    }


def rewritten(
    last_modified: datetime | None, first_release: datetime | None, year: int
) -> bool | None:
    """Whether a Q1 file of `year` was last written after that quarter's first release.

    When the release is undated, the bound is the end of `year + 1`: every dated QCEW Q1
    release falls within the year after its quarter.
    """
    if last_modified is None:
        return None
    bound = first_release or end_of_day(date(year + 1, 12, 31))
    return last_modified > bound


def bysize_command(root: str, out: Path) -> None:
    """`bysize`: `bysize.tsv`, from `schedule`'s `releases.tsv`."""
    vintages = ledger(root)
    released = pl.read_csv(out / "releases.tsv", separator="\t", try_parse_dates=True)
    when = dict(released.select("quarter", "knowledge_time").iter_rows())
    sources = dict(released.select("quarter", "date_source").iter_rows())
    rows = []
    for year in range(FIRST_YEAR, T0.year + 1):
        vintage = seed_vintage(vintages, f"qcew/{year}_q1_by_size.zip")
        if vintage is None:
            rows.append({"year": year, "archived": False})
            continue
        with open_vintage(root, vintage) as path:
            reach = by_size(read_zip_csv(path))
        first = when.get(label(year, 1))
        again = rewritten(vintage["http_last_modified"], first, year)
        rows.append(
            {
                "year": year,
                "archived": True,
                "file_vintage_id": vintage["file_vintage_id"],
                "last_modified": vintage["http_last_modified"],
                **reach,
                "q1_release": first,
                "q1_date_source": sources.get(label(year, 1), "none"),
                "rewritten_after_q1_release": again,
            }
        )
        print(f"bysize {year}: {reach['rows']} rows, last written {vintage['http_last_modified']}")
    pl.DataFrame(rows).write_csv(out / "bysize.tsv", separator="\t")


# --- stability -----------------------------------------------------------------------------


def stability(seed: pl.DataFrame, capture: pl.DataFrame) -> dict[str, Any]:
    """A capture of the CSV against the seed's: per column, cells that agree, were restated,
    were filled since the capture, or were withdrawn since."""
    key = ["Year", "Quarter", "Area", "Field"]
    joined = capture.join(seed, on=key, how="left", suffix="_seed")
    record: dict[str, Any] = {
        "rows": capture.height,
        "first_quarter": label(*capture.sort("Year", "Quarter").select(key[:2]).row(0)),
        "last_quarter": label(*capture.sort("Year", "Quarter").select(key[:2]).row(-1)),
        "absent_from_seed": joined.filter(pl.col("Initial Value_seed").is_null()).height,
    }
    for column in (*PRINT_COLUMNS, FINAL):
        was, now = pl.col(column), pl.col(f"{column}_seed")
        number = r"^\d+$"
        record[column] = {
            "agree": joined.filter(was == now).height,
            "restated": joined.filter(
                was.str.contains(number) & now.str.contains(number) & (was != now)
            ).height,
            "filled": joined.filter((was == NOT_YET) & now.str.contains(number)).height,
            "withdrawn": joined.filter(was.str.contains(number) & ~now.str.contains(number)).height,
        }
    return record


def restated(seed: pl.DataFrame, capture: pl.DataFrame, timestamp: str) -> pl.DataFrame:
    """Every cell a capture holds as a number that the seed's CSV holds as a different number."""
    key = ["Year", "Quarter", "Area", "Field"]
    joined = capture.join(seed, on=key, how="inner", suffix="_seed")
    frames = [
        joined.filter(
            pl.col(c).str.contains(r"^\d+$")
            & pl.col(f"{c}_seed").str.contains(r"^\d+$")
            & (pl.col(c) != pl.col(f"{c}_seed"))
        ).select(
            pl.lit(timestamp).alias("capture"),
            *key,
            pl.lit(c).alias("column"),
            pl.col(c).alias("then"),
            pl.col(f"{c}_seed").alias("now"),
        )
        for c in (*PRINT_COLUMNS, FINAL)
    ]
    return pl.concat(frames)


def stability_command(root: str, out: Path, captures: Path) -> None:
    """`stability`: `csv-stability.tsv` and `csv-restated.tsv`."""
    vintage = required(ledger(root), REVISIONS)
    with open_vintage(root, vintage) as path:
        seed = read_revisions(path)
    rows, cells = [], []
    for path in sorted(captures.glob("qcew-revisions-*.csv")):
        timestamp = path.stem.removeprefix("qcew-revisions-")
        capture = read_revisions(path)
        record = stability(seed, capture)
        rows.append(
            {
                "capture": timestamp,
                **{k: v for k, v in record.items() if not isinstance(v, dict)},
                **{
                    f"{column}: {outcome}": count
                    for column in (*PRINT_COLUMNS, FINAL)
                    for outcome, count in record[column].items()
                },
            }
        )
        cells.append(restated(seed, capture, timestamp))
        print(f"stability {timestamp}: {record['first_quarter']}–{record['last_quarter']}")
    if not rows:
        raise SystemExit(f"{captures}: no qcew-revisions-<timestamp>.csv")
    pl.DataFrame(rows).write_csv(out / "csv-stability.tsv", separator="\t")
    pl.concat(cells).write_csv(out / "csv-restated.tsv", separator="\t")


# --- quarters ------------------------------------------------------------------------------


LINKS_THROUGH = 2011
"""The last year `extend` dates from the index page's links: the lag rule below holds for the
releases the page's table dates, 2007–2011, and later ones come sooner."""
LINK_LAG_DAYS = 200
LINK_SLACK_DAYS = 40
"""A news release before 2012 came about 200 days after its quarter ended (190–210 in the index
page's table); a quarter takes the earliest linked release within this slack of that lag."""
ATTRIBUTION_DAYS = 21
"""A captured file is attributed to the first release within this many days of its
`Last-Modified`: a QCEW file is written about a week before its release (S1.1 findings §6)."""


def quarter_end(year: int, quarter: int) -> date:
    """A quarter's last day."""
    month = 3 * quarter
    return date(year, month, monthrange(year, month)[1])


def index_links(html: bytes) -> list[date]:
    """The release dates the index page's links to its news releases carry, `cewqtr_MMDDYYYY`:
    the page links every release back to 2003 Q1's, though its table dates only 2007 Q3 on."""
    pattern = r"cewqtr_(\d{2})(\d{2})(\d{4})\.(?:htm|pdf|txt)"
    found = re.findall(pattern, html.decode("utf-8", errors="replace"))
    return sorted({date(int(y), int(m), int(d)) for m, d, y in found})


def link_release(year: int, quarter: int, dates: list[date]) -> date | None:
    """A quarter's linked news release through `LINKS_THROUGH`: the earliest within
    `LINK_SLACK_DAYS` of `LINK_LAG_DAYS` after its end, since a quarter's first release is its
    first print (the archive also holds a 2011-10-29 file in the window of 2011 Q1, released
    2011-09-29); `None` when none is."""
    if year > LINKS_THROUGH:
        return None
    target = quarter_end(year, quarter) + timedelta(days=LINK_LAG_DAYS)
    return min((day for day in dates if abs((day - target).days) <= LINK_SLACK_DAYS), default=None)


def extend(released: pl.DataFrame, dates: list[date]) -> pl.DataFrame:
    """The release table with the dates the index page's links carry (`index_links`).

    Each quarter through `LINKS_THROUGH` records its linked release date, and whether it agrees
    with the date an archived page's table gives. A quarter no table dates takes the linked date
    as its `index_link` date, read as the same-day full-data date, like the table's.
    """
    quarters = released["quarter"].to_list()
    matched = [link_release(int(q[:4]), int(q[-1]), dates) for q in quarters]
    frame = released.with_columns(
        pl.Series("link_release_date", matched, dtype=pl.Date)
    ).with_columns(
        (pl.col("link_release_date") == pl.coalesce("release_date", "index_release_date")).alias(
            "link_agrees"
        )
    )
    fill = (pl.col("date_source") == "none") & pl.col("link_release_date").is_not_null()
    frame = frame.with_columns(
        pl.when(fill)
        .then(pl.lit("index_link"))
        .otherwise(pl.col("date_source"))
        .alias("date_source"),
        pl.when(fill)
        .then(pl.col("link_release_date"))
        .otherwise(pl.col("full_data_date"))
        .alias("full_data_date"),
    )
    instants = [
        end_of_day(day) if source == "index_link" else instant
        for day, source, instant in frame.select(
            "full_data_date", "date_source", "knowledge_time"
        ).iter_rows()
    ]
    return frame.with_columns(
        pl.Series("knowledge_time", instants, dtype=pl.Datetime("us", "UTC"))
    ).with_columns((pl.col("knowledge_time") >= T0).alias("after_t0"))


def attributed(last_modified: datetime, released: pl.DataFrame) -> str | None:
    """The release a captured file's `Last-Modified` belongs to: the first dated release on or
    after it, within `ATTRIBUTION_DAYS`; `None` for a rewrite outside any release."""
    after = released.filter(
        pl.col("full_data_date").is_not_null() & (pl.col("full_data_date") >= last_modified.date())
    ).sort("full_data_date")
    if after.is_empty():
        return None
    first = after.row(0, named=True)
    return (
        first["quarter"]
        if (first["full_data_date"] - last_modified.date()).days <= ATTRIBUTION_DAYS
        else None
    )


def held_prints(year: int, release: str) -> dict[str, int]:
    """The quarters of a yearly file a release carries, each with its print index."""
    held = {}
    for quarter in range(1, 5):
        for k, point in enumerate(prints_of("qcew", None, "U", (year, quarter))):
            if label(*point.t_max) == release:
                held[label(year, quarter)] = k
    return held


def file_prints(
    files: Iterable[tuple[int, datetime]], released: pl.DataFrame
) -> dict[str, list[str]]:
    """Per quarter, the prints yearly files hold, as `k@release`: each file, attributed to a
    release by its `Last-Modified`, holds print k of each quarter of its year that the release
    published."""
    found: dict[str, set[str]] = {}
    for year, last_modified in files:
        release = attributed(last_modified, released)
        if release is None:
            continue
        for quarter, k in held_prints(year, release).items():
            found.setdefault(quarter, set()).add(f"{k}@{release}")
    return {quarter: sorted(prints) for quarter, prints in found.items()}


def wayback_prints(
    wayback: pl.DataFrame, released: pl.DataFrame, kind: str
) -> dict[str, list[str]]:
    """Per quarter, the prints the distinct, complete Wayback captures of one kind of file hold."""
    captures = wayback.filter(
        pl.col("artifact_key").str.ends_with(f"_{kind}.zip")
        & (pl.col("same_as_archived") == False)  # noqa: E712 - a null means not compared
        & pl.col("complete")
        & pl.col("orig_last_modified").is_not_null()
    )
    return file_prints(
        (
            (int(re.search(r"(\d{4})_", key)[1]), modified)
            for key, modified in captures.select("artifact_key", "orig_last_modified").iter_rows()
        ),
        released,
    )


def recovered(held: Iterable[str], dated: list[str]) -> int:
    """How many of a quarter's dated releases a set of `k@release` prints covers."""
    return len({print_ for print_ in held if print_.split("@")[1] in dated})


def verdict(prints: int, dated: int, exact: int, archived: bool, initial_dated: bool) -> str:
    """A quarter's verdict at one grain: `exact`, `exact_in_part`, `retrospective` or `undated`."""
    if prints and exact == prints == dated:
        return "exact"
    if exact:
        return "exact_in_part"
    if archived and initial_dated:
        return "retrospective"
    return "undated" if archived else "none"


def quarter_record(
    released: pl.DataFrame,
    prints: pl.DataFrame,
    grain: pl.DataFrame,
    singlefiles: Mapping[int, datetime],
    by_size_files: Mapping[int, datetime],
    wayback: pl.DataFrame | None,
) -> pl.DataFrame:
    """The per-quarter record: V13's verdicts at three grains, and their evidence.

    The total-covered grain reads the CSV. The per-industry and by-size grains read the seed's
    archived files (`singlefiles`, `by_size_files`: each year's `Last-Modified`), each holding the
    prints of the release it was written for, and again with the distinct, complete Wayback
    captures added, which only a download would confirm.
    """
    when = dict(released.select("quarter", "knowledge_time").iter_rows())
    sources = dict(released.select("quarter", "date_source").iter_rows())
    csv_prints = dict(
        prints.filter((pl.col("expected") == NUMBER) & pl.col("ok"))
        .group_by("quarter")
        .len()
        .iter_rows()
    )
    grain_ok = {
        row["quarter"]: row["matched"] == row["cells"] for row in grain.iter_rows(named=True)
    }
    grains = {
        "industry": (singlefiles, "qtrly_singlefile"),
        "by_size": (by_size_files, "q1_by_size"),
    }
    seed = {name: file_prints(dates.items(), released) for name, (dates, _) in grains.items()}
    captured = {
        name: {} if wayback is None else wayback_prints(wayback, released, kind)
        for name, (_, kind) in grains.items()
    }
    rows = []
    for own in released["quarter"]:
        if when[own] is not None and when[own] >= T0:
            continue
        year, quarter = int(own[:4]), int(own[-1])
        carried = [label(*p.t_max) for p in prints_of("qcew", None, "U", (year, quarter))]
        # A release the calendar does not list yet is after T₀; an undated one is before it.
        before = [r for r in carried if r in when and (when[r] is None or when[r] < T0)]
        dated = [r for r in before if when[r] is not None]
        initial = when[own] is not None
        exact_total = csv_prints.get(own, 0) if grain_ok.get(own, False) else 0
        row: dict[str, Any] = {
            "quarter": own,
            "prints_before_t0": len(before),
            "dated_prints": len(dated),
            "date_sources": ",".join(sorted({sources.get(r, "none") for r in before})),
            "csv_prints": csv_prints.get(own, 0),
            "grain_ok": grain_ok.get(own),
            "verdict_total": verdict(
                len(before), len(dated), exact_total, year in singlefiles, initial
            ),
        }
        for name, (dates, _) in grains.items():
            applies = name == "industry" or quarter == 1
            held = seed[name].get(own, []) if applies else []
            found = captured[name].get(own, []) if applies else []
            archived = year in dates
            row |= {
                f"seed_prints_{name}": ";".join(held),
                f"wayback_prints_{name}": ";".join(found),
                f"verdict_{name}": (
                    verdict(len(before), len(dated), recovered(held, dated), archived, initial)
                    if applies
                    else None
                ),
                f"verdict_{name}_wayback": (
                    verdict(
                        len(before),
                        len(dated),
                        recovered({*held, *found}, dated),
                        archived,
                        initial,
                    )
                    if applies
                    else None
                ),
            }
        rows.append(row)
    return pl.DataFrame(rows)


def fold(record: pl.DataFrame, keys: tuple[str, ...], headers: tuple[str, ...]) -> str:
    """A Markdown table of `keys` by quarter, consecutive rows with equal values folded."""
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    group: list[dict[str, Any]] = []
    for row in [*record.iter_rows(named=True), None]:
        if group and (
            row is None or tuple(row[k] for k in keys) != tuple(group[0][k] for k in keys)
        ):
            span = (
                group[0]["quarter"]
                if len(group) == 1
                else f"{group[0]['quarter']}–{group[-1]['quarter']}"
            )
            lines.append("| " + " | ".join([span, *(group[0][k] or "—" for k in keys)]) + " |")
            group = []
        if row is not None:
            group.append(row)
    return "\n".join(lines) + "\n"


def runs(record: pl.DataFrame) -> str:
    """The record as two Markdown tables: every quarter at the total-covered and per-industry
    grains, then each Q1 at the by-size grain."""
    quarters = fold(
        record,
        ("verdict_total", "verdict_industry", "verdict_industry_wayback", "date_sources"),
        ("Quarters", "Total grain", "Per industry", "Per industry, with Wayback", "Date sources"),
    )
    first = fold(
        record.filter(pl.col("quarter").str.ends_with("Q1")),
        ("verdict_by_size", "verdict_by_size_wayback"),
        ("Q1s", "By size", "By size, with Wayback"),
    )
    return quarters + "\n" + first


def quarters_command(root: str, out: Path) -> None:
    """`quarters`: `releases-extended.tsv`, `quarters.tsv` and `quarters.md`, from the other
    commands' records, the index page's links and the seed's own ZIPs' `Last-Modified`."""
    vintages = ledger(root)

    def written(kind: str) -> dict[int, datetime]:
        seeds = {
            year: seed_vintage(vintages, f"qcew/{year}_{kind}.zip")
            for year in range(FIRST_YEAR, T0.year + 1)
        }
        return {
            year: vintage["http_last_modified"]
            for year, vintage in seeds.items()
            if vintage is not None and vintage["http_last_modified"] is not None
        }

    def read(name: str) -> pl.DataFrame:
        return pl.read_csv(out / name, separator="\t", try_parse_dates=True)

    wayback = read("wayback.tsv") if (out / "wayback.tsv").exists() else None
    with open_vintage(root, required(vintages, INDEX)) as path:
        links = index_links(path.read_bytes())
    released = extend(read("releases.tsv"), links)
    released.write_csv(out / "releases-extended.tsv", separator="\t")
    agrees = released["link_agrees"].value_counts().sort("link_agrees").rows()
    print(f"index links: {len(links)} releases, {links[0]}–{links[-1]}; table agreement {agrees}")
    if (out / "wayback-news-releases.tsv").exists():
        archived = set(read("wayback-news-releases.tsv")["release_date"])
        print(f"the Wayback news-release archive holds {len(archived & set(links))} of them")
    record = quarter_record(
        released,
        read("v3-prints.tsv"),
        read("grain.tsv"),
        written("qtrly_singlefile"),
        written("q1_by_size"),
        wayback,
    )
    record.write_csv(out / "quarters.tsv", separator="\t")
    (out / "quarters.md").write_text(runs(record))
    for keys in (
        ("verdict_total", "verdict_industry", "verdict_industry_wayback"),
        ("verdict_by_size", "verdict_by_size_wayback"),
    ):
        counts = record.drop_nulls(keys[0]).group_by(*keys).len().sort(*keys)
        print(f"{' and '.join(keys)}: {counts.rows()}")


COMMANDS = {
    "schedule": schedule_command,
    "revisions": revisions_command,
    "grain": grain_command,
    "bysize": bysize_command,
    "quarters": quarters_command,
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=[*COMMANDS, "stability"])
    parser.add_argument("--root", required=True, help="the store root to read, e.g. data/store")
    parser.add_argument("--out", required=True, type=Path, help="the directory the records go to")
    parser.add_argument("--captures", type=Path, help="`stability`'s saved CSV captures")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.command == "stability":
        if args.captures is None:
            parser.error("stability needs --captures")
        stability_command(args.root, args.out, args.captures)
    else:
        COMMANDS[args.command](args.root, args.out)


if __name__ == "__main__":
    main()
