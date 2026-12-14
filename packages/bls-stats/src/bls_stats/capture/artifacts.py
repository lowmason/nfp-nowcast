"""The captured artifacts (BLS Req 8's enumerated table; merge stages S1.3 C7 and S1.3b C2).

- **The sweep's list** is Req 8's rows whose "Captured by" names `sweep`: for a 2026 clock, 84
  artifacts (CES 9, JOLTS 11, BED 15, QCEW 49), P8's preliminary benchmark announcement
  included. `seed_input` artifacts are never swept (P2). The full-history data files and the
  QCEW singlefile template come from the registry's `backfill_url`; the mapping files, the
  by-size template, the revisions CSV and the announcement are this module's constants, with
  Req 8's values.
- **The calendar's sources** are filed under the pseudo-program `_calendar`, each keyed
  `_calendar/<URL path>` (`calendar_artifacts`).
- **A release's due set** is the files its release rewrites (`due_artifacts`), which
  `ingest` and the sweep's due-date GET fetch ignoring validators.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from urllib.parse import urlsplit

from bls_stats.registry import REGISTRY

MAPPING_FILES: dict[str, tuple[str, ...]] = {
    "ces": (
        "ce.datatype",
        "ce.footnote",
        "ce.industry",
        "ce.period",
        "ce.seasonal",
        "ce.supersector",
    ),
    "jolts": (
        "jt.area",
        "jt.dataelement",
        "jt.footnote",
        "jt.industry",
        "jt.period",
        "jt.ratelevel",
        "jt.seasonal",
        "jt.sizeclass",
        "jt.state",
    ),
    "bed": (
        "bd.county",
        "bd.dataclass",
        "bd.dataelement",
        "bd.footnote",
        "bd.industry",
        "bd.msa",
        "bd.ownership",
        "bd.periodicity",
        "bd.ratelevel",
        "bd.seasonal",
        "bd.sizeclass",
        "bd.state",
        "bd.unitanalysis",
    ),
}
"""Each LABSTAT program's mapping files, in Req 8's order."""

QCEW_BY_SIZE_URL = "https://data.bls.gov/cew/data/files/{year}/csv/{year}_q1_by_size.zip"
"""The Q1 by-size ZIP of a QCEW year (Req 8): a `str.format` template taking `year`."""

QCEW_REVISIONS_CSV_URL = "https://www.bls.gov/cew/revisions/qcew-revisions.csv"
"""The QCEW revisions CSV (Req 8, Req 17). `www.bls.gov` serves it, so it is never HEADed."""

QCEW_FIRST_YEAR = 2003
"""The first QCEW year the sweep covers (Req 8; stage S1.1 findings §6)."""

PREBMK_URL = "https://www.bls.gov/news.release/prebmk.htm"
"""P8's CES preliminary benchmark announcement, which the sweep GETs at every run (S1.3b C2)."""

ANNOUNCEMENT_URLS: dict[str, tuple[str, ...]] = {"ces": (PREBMK_URL,)}
"""Each program's announcement pages, swept after its full-history data file (P8)."""

CALENDAR_PROGRAM = "_calendar"
"""The pseudo-program the calendar's sources are filed under, so no registry program's
`file_vintage` partition or `sequence` holds a calendar page (merge stage S1.3b C2)."""

BLS_ICS_URL = "https://www.bls.gov/schedule/news_release/bls.ics"
"""BLS's release schedule as iCalendar events, with dates and times (Req 10)."""

QCEW_FULL_DATA_URL = "https://www.bls.gov/cew/release-calendar.htm"
"""The QCEW "Schedule of News Releases and Full Data Availability" page (Req 25)."""

CALENDAR_MODES: tuple[str, ...] = ("build", "refresh")
"""The calendar commands' modes: `calendar build` and `calendar refresh`."""

_NO_HEAD_HOST = "www.bls.gov"


@dataclass(frozen=True)
class Artifact:
    """One artifact a capture command checks.

    Attributes:
        program: Its registry program, or `CALENDAR_PROGRAM` for a calendar source.
        url: The URL requested.
        explicit_key: Its `artifact_key` when not the default `<program>/<file name>`, as for
            the calendar's sources; `None` otherwise.
    """

    program: str
    url: str
    explicit_key: str | None = None

    @property
    def file_name(self) -> str:
        """The URL's last path segment."""
        return urlsplit(self.url).path.rsplit("/", 1)[-1]

    @property
    def key(self) -> str:
        """The artifact's `artifact_key` (Req 8, as amended by stages S1.3 and S1.3b).

        `explicit_key` when set, else `<program>/<file name>`.
        """
        return self.explicit_key or f"{self.program}/{self.file_name}"

    @property
    def headable(self) -> bool:
        """Whether the sweep HEADs it first: on every host but `www.bls.gov` (P12)."""
        return urlsplit(self.url).hostname != _NO_HEAD_HOST


def sweep_artifacts(year: int) -> list[Artifact]:
    """The sweep's artifacts for a clock in `year`, in sweep order (C7).

    Programs come in registry order, each program's artifacts together. A LABSTAT program
    lists `<prefix>.series`, its mapping files, its full-history data file, then its
    announcement pages (`ANNOUNCEMENT_URLS`). QCEW lists each year from `QCEW_FIRST_YEAR`
    through `year`, its singlefile then its Q1 by-size ZIP, and the revisions CSV last.

    Args:
        year: The UTC year of the sweep's clock.

    Returns:
        84 artifacts for 2026; each later year adds two QCEW ZIPs.
    """
    artifacts: list[Artifact] = []
    for program, spec in REGISTRY.items():
        if spec.series_prefix is None:  # QCEW, the one program without LABSTAT series
            for y in range(QCEW_FIRST_YEAR, year + 1):
                artifacts.extend(_qcew_year(y))
            artifacts.append(Artifact(program, QCEW_REVISIONS_CSV_URL))
            continue
        artifacts.extend(labstat_reference_artifacts(program))
        artifacts.append(Artifact(program, spec.backfill_url))
        artifacts.extend(Artifact(program, url) for url in ANNOUNCEMENT_URLS.get(program, ()))
    return artifacts


def labstat_reference_artifacts(program: str) -> list[Artifact]:
    """A LABSTAT program's `<prefix>.series` and mapping files, in Req 8's order.

    Args:
        program: `ces`, `jolts` or `bed`.

    Returns:
        The series file, then the mapping files (`MAPPING_FILES`).

    Raises:
        ValueError: `program` is not a LABSTAT program.
    """
    spec = REGISTRY[program]
    if spec.series_prefix is None:
        raise ValueError(f"{program} is not a LABSTAT program")
    directory = spec.backfill_url.rsplit("/", 1)[0]
    names = (f"{spec.series_prefix.lower()}.series", *MAPPING_FILES[program])
    return [Artifact(program, f"{directory}/{name}") for name in names]


def calendar_artifact(url: str) -> Artifact:
    """A calendar source as an artifact: program `_calendar`, keyed `_calendar/<URL path>`.

    Args:
        url: The source's URL on `www.bls.gov`.

    Returns:
        The artifact; `https://www.bls.gov/schedule/news_release/empsit.htm` is keyed
        `_calendar/schedule/news_release/empsit.htm`.
    """
    path = urlsplit(url).path.lstrip("/")
    return Artifact(CALENDAR_PROGRAM, url, explicit_key=f"{CALENDAR_PROGRAM}/{path}")


def calendar_artifacts(mode: str) -> list[Artifact]:
    """The calendar sources a calendar command captures, in check order (C2; Req 8's split).

    Args:
        mode: `"refresh"`: `bls.ics`, the schedule pages in registry order, then the QCEW
            full-data page (5). `"build"`: the schedule pages, the archive index pages in
            registry order, then the QCEW full-data page (8).

    Returns:
        The artifacts.

    Raises:
        ValueError: `mode` is not one of `CALENDAR_MODES`.
    """
    if mode not in CALENDAR_MODES:
        raise ValueError(f"calendar mode must be one of {CALENDAR_MODES}, not {mode!r}")
    schedules = [s.schedule_url for s in REGISTRY.values() if s.schedule_url is not None]
    archives = [s.archive_url for s in REGISTRY.values() if s.archive_url is not None]
    urls = [BLS_ICS_URL, *schedules] if mode == "refresh" else [*schedules, *archives]
    return [calendar_artifact(url) for url in [*urls, QCEW_FULL_DATA_URL]]


def due_artifacts(program: str, release_date: date) -> list[Artifact]:
    """The files a release of `program` on `release_date` rewrites: its due set (C2).

    Args:
        program: A registry program.
        release_date: The release's date.

    Returns:
        A LABSTAT program's full-history data file; for `qcew`, the singlefile and the Q1
        by-size ZIP of the release date's year and the year before, from `QCEW_FIRST_YEAR`.
        A QCEW release dated in year C touches data years C-1 and C only: a Q1 release
        re-issues the year before (stage S1.1 findings §10).
    """
    spec = REGISTRY[program]
    if spec.series_prefix is not None:
        return [Artifact(program, spec.backfill_url)]
    years = (release_date.year - 1, release_date.year)
    return [artifact for y in years if y >= QCEW_FIRST_YEAR for artifact in _qcew_year(y)]


def _qcew_year(year: int) -> list[Artifact]:
    """A QCEW year's two ZIPs: the singlefile, then the Q1 by-size ZIP."""
    singlefile = REGISTRY["qcew"].backfill_url.format(year=year)
    return [Artifact("qcew", singlefile), Artifact("qcew", QCEW_BY_SIZE_URL.format(year=year))]
