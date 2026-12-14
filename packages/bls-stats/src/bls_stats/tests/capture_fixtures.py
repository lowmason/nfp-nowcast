"""Capture live BLS payloads as test fixtures (network; run manually).

Usage:
    uv run python packages/bls-stats/src/bls_stats/tests/capture_fixtures.py [TARGET ...]

TARGET is any of feeds, calendar, labstat and bd-series; the default runs all four. Every
request goes through `bls_stats.core.http.get`, so the package's routing, retry and 4xx rules
apply: `www.bls.gov` pages go through the impersonating session (merge spec P12), and every
other host gets the package's User-Agent. The calendar target captures the nine calendar
sources of merge stage S1.3b (`calendar_fixture_targets`), as `*.live.*` files that a
committed fixture is trimmed from. The feeds target's `*.live.xml` files are small, and are
committed whole: `tests/releases/test_feeds.py` parses every entry of each.
"""

import argparse
from pathlib import Path

from bls_stats.capture.artifacts import BLS_ICS_URL, QCEW_FULL_DATA_URL
from bls_stats.core.config import base_dir, load_settings
from bls_stats.core.http import Throttle, build_client, get
from bls_stats.registry import REGISTRY
from dotenv import load_dotenv

FIXTURES = Path(__file__).resolve().parent / "fixtures"  # beside this script, cwd-independent
BD_SERIES_URL = "https://download.bls.gov/pub/time.series/bd/bd.series"

_LABSTAT_PROGRAMS = ("ces", "jolts", "bed")


def capture_feeds() -> None:
    client = build_client(load_settings())
    throttle = Throttle(2.0)
    for url in sorted({s.feed_url for s in REGISTRY.values()}):
        throttle.wait()
        name = url.rsplit("/", 1)[-1].replace(".rss", ".live.xml")
        (FIXTURES / "feeds" / name).write_bytes(get(client, url).content)
        print("captured", name)


def calendar_fixture_targets() -> list[tuple[str, str]]:
    """Each calendar source's capture file, relative to `FIXTURES`, and its URL (S1.3b C2).

    Each program's archive and schedule pages, `bls.ics` and the QCEW full-data page: the nine
    sources `bls-stats calendar build` and `calendar refresh` capture between them.
    """
    targets = []
    for program, spec in sorted(REGISTRY.items()):
        for kind, url in (("archive", spec.archive_url), ("schedule", spec.schedule_url)):
            if url is not None:
                targets.append((f"html/{program}_{kind}.live.html", url))
    targets.append(("calendar/bls.live.ics", BLS_ICS_URL))
    targets.append(("html/qcew_release_calendar.live.html", QCEW_FULL_DATA_URL))
    return targets


def capture_calendar_pages() -> None:
    throttle = Throttle(2.0)
    with build_client(load_settings()) as client:
        for name, url in calendar_fixture_targets():
            throttle.wait()
            (FIXTURES / name).write_bytes(get(client, url).content)
            print("captured", name)


def capture_labstat() -> None:
    """Range-request the first ~200 lines of each LABSTAT program's increment file."""
    client = build_client(load_settings())
    throttle = Throttle(2.0)
    for program in _LABSTAT_PROGRAMS:
        spec = REGISTRY[program]
        url = spec.increment_url
        if url is None:
            continue
        throttle.wait()
        resp = get(client, url, headers={"Range": "bytes=0-20000"})
        text = resp.content.decode("utf-8", errors="replace")
        lines = text.splitlines(keepends=True)
        if lines and not lines[-1].endswith("\n"):
            lines = lines[:-1]  # trim the partial trailing line from the byte-range cut
        prefix = spec.series_prefix.lower()
        name = f"{prefix}.data.live.txt"
        (FIXTURES / "labstat" / name).write_text("".join(lines))
        print("captured", name)


def select_bd_series_rows(raw: bytes) -> bytes:
    """The `bd.series` header and the first row of each (state_code, sizeclass_code) pair.

    Selected lines keep their own bytes, CRLF and padding included, so the fixture is what BLS
    serves. The rows span every state and every size class, so a field-position error in the
    `BD` layout shows up away from the all-zero codes (Req 6).

    Raises:
        ValueError: The header lacks `state_code` or `sizeclass_code`.
    """
    header, *rows = raw.splitlines(keepends=True)
    names = [name.strip() for name in header.decode("utf-8").split("\t")]
    missing = [column for column in ("state_code", "sizeclass_code") if column not in names]
    if missing:
        raise ValueError(f"bd.series header lacks {missing}: {names}")
    state, size = names.index("state_code"), names.index("sizeclass_code")
    kept, seen = [header], set()
    for row in rows:
        fields = row.decode("utf-8").split("\t")
        if len(fields) != len(names):
            continue  # a blank or truncated line
        key = (fields[state].strip(), fields[size].strip())
        if key not in seen:
            seen.add(key)
            kept.append(row)
    return b"".join(kept)


def capture_bd_series() -> None:
    """Fetch `bd.series` (about 5.6 MB, one GET) and write Req 6's layout fixture."""
    raw = get(build_client(load_settings()), BD_SERIES_URL).content
    out = FIXTURES / "labstat" / "bd.series.sample.txt"
    out.write_bytes(select_bd_series_rows(raw))
    print("captured", out.name)


_TARGETS = {
    "feeds": capture_feeds,
    "calendar": capture_calendar_pages,
    "labstat": capture_labstat,
    "bd-series": capture_bd_series,
}


def parse_targets(argv: list[str] | None = None) -> list[str]:
    """The targets named in `argv` (the command line when `None`); naming none means all four."""
    parser = argparse.ArgumentParser(description="Capture live BLS payloads as test fixtures.")
    # No default: Python 3.12's argparse checks a list default against `choices` as one value.
    parser.add_argument("targets", nargs="*", choices=sorted(_TARGETS))
    return parser.parse_args(argv).targets or list(_TARGETS)


if __name__ == "__main__":
    targets = parse_targets()
    # An entry point, like the CLI callback: load_settings() reads os.environ only (P10).
    load_dotenv(base_dir() / ".env")
    for sub in ("calendar", "feeds", "html", "labstat"):
        FIXTURES.joinpath(sub).mkdir(parents=True, exist_ok=True)
    for target in targets:
        _TARGETS[target]()
