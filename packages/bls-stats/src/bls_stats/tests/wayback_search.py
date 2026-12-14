"""Merge stage S2.4's web-archive search (V13; M8's archive search before design); run manually.

Usage:
    uv run python packages/bls-stats/src/bls_stats/tests/wayback_search.py --root ROOT --out DIR

It asks the Wayback Machine, and no other host (`HOST`), for metadata only:
- the CDX index (`QUERIES`): its captures of QCEW's yearly singlefile and Q1 by-size ZIPs on
  every host BLS served them from, of the revisions CSV and its page, of the schedule pages, old
  and current, and of the news-release index and archive, with a discovery query for other
  schedule pages;
- a HEAD of one capture per distinct body of each ZIP and of the CSV, whose `x-archive-orig-*`
  headers give the original response's `Last-Modified`, `Content-Length` and
  `Content-Encoding`.

It never GETs a capture's body: that is a download, which the owner approves case by case
(plan 31). The root is only read, for the seed's QCEW ZIPs, whose SHA-1 in base32 is the CDX
digest a byte-identical capture carries. A ZIP capture is `complete` when its WARC record, which
gzips the body, holds at least `COMPLETE_RATIO` of the original body's length: a ZIP barely
compresses, so a much shorter record is a truncated capture. Writes `cdx-<query>.json` per
query, `wayback.tsv`, one row per capture, and `wayback-news-releases.tsv`, the release dates the
news-release archive's file names carry.
"""

import argparse
import base64
import hashlib
import json
import re
import time
from collections.abc import Callable
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import httpx
import polars as pl
from bls_stats.capture.archive import open_vintage, parse_http_date
from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import read_table

HOST = "web.archive.org"
CDX = f"https://{HOST}/cdx/search/cdx"
FIELDS = ("timestamp", "original", "statuscode", "mimetype", "digest", "length")
ZIP = r".*/[0-9]{4}/csv/[0-9]{4}_(qtrly_singlefile|q1_by_size)\.zip$"
QUERIES: dict[str, dict[str, str]] = {
    "zips_data": {
        "url": "data.bls.gov/cew/data/files/",
        "matchType": "prefix",
        "filter": f"original:{ZIP}",
    },
    "zips_www": {
        "url": "www.bls.gov/cew/data/files/",
        "matchType": "prefix",
        "filter": f"original:{ZIP}",
    },
    "zips_ftp": {
        "url": "ftp.bls.gov/pub/special.requests/cew/",
        "matchType": "prefix",
        "filter": f"original:{ZIP}",
    },
    "revisions_csv": {"url": "www.bls.gov/cew/revisions/qcew-revisions.csv"},
    "revisions_page": {"url": "www.bls.gov/cew/revisions/home.htm"},
    "schedule_page": {"url": "www.bls.gov/cew/release-calendar.htm"},
    "index_page": {"url": "www.bls.gov/bls/news-release/cewqtr.htm"},
    "old_schedule_page": {"url": "www.bls.gov/cew/releasecalendar.htm"},
    "cew_schedule_urls": {
        "url": "www.bls.gov/cew/",
        "matchType": "prefix",
        "filter": "original:.*(calendar|sched).*",
        "collapse": "urlkey",
    },
    "news_release_list": {"url": "www.bls.gov/schedule/archives/cewqtr_nr.htm"},
    "news_releases": {
        "url": "www.bls.gov/news.release/archives/cewqtr_",
        "matchType": "prefix",
        "collapse": "urlkey",
    },
}
"""Each CDX query, by name: its `url`, `matchType`, `filter` and `collapse` parameters."""
HEADED = ("zips_data", "zips_www", "zips_ftp", "revisions_csv")
"""The queries whose captures are HEADed: the ZIPs and the CSV, whose sizes a download needs."""
COMPLETE_RATIO = 0.9
"""The least share of the original body's length a ZIP capture's WARC record must hold to be read
as complete. The record gzips the body, so a complete capture's is a little shorter: the captures
byte-identical to the archive's ZIPs, the only ones proven complete, came to 99.0–100.1%, and
distinct captures ran down to 95%. The truncated records held 3–38%, and none fell between 50% and
90% (plan 31; `specs/completed/bls-stats-merge-s2.4-findings.md` §6). Only a download proves a
distinct capture complete."""
DELAY_S = 1.0
USER_AGENT = "bls-stats archive search (nfp-stats merge stage S2.4)"


def _only_wayback(request: httpx.Request) -> None:
    if request.url.host != HOST:
        raise RuntimeError(f"{request.url.host}: the archive search asks {HOST} alone")


def build_client(transport: httpx.BaseTransport | None = None) -> httpx.Client:
    """A client that refuses every host but the Wayback Machine, redirects included."""
    return httpx.Client(
        transport=transport,
        headers={"User-Agent": USER_AGENT},
        timeout=120,
        follow_redirects=True,
        event_hooks={"request": [_only_wayback]},
    )


def cdx(client: httpx.Client, query: dict[str, str]) -> list[dict[str, str]]:
    """One CDX query's captures, each a mapping of `FIELDS`."""
    response = client.get(CDX, params={**query, "output": "json", "fl": ",".join(FIELDS)})
    response.raise_for_status()
    table = response.json() if response.content.strip() else []
    return [dict(zip(table[0], row, strict=True)) for row in table[1:]]


def head(client: httpx.Client, timestamp: str, original: str) -> dict[str, Any]:
    """A capture's original `Last-Modified`, `Content-Length` and `Content-Encoding`, by HEAD."""
    try:
        response = client.head(f"https://{HOST}/web/{timestamp}id_/{original}")
    except httpx.HTTPError as error:
        return {"head_status": None, "head_error": type(error).__name__}
    headers = response.headers
    length = headers.get("x-archive-orig-content-length")
    return {
        "head_status": response.status_code,
        "head_error": None,
        "orig_last_modified": parse_http_date(headers.get("x-archive-orig-last-modified")),
        "orig_content_length": int(length) if length and length.isdigit() else None,
        "orig_content_encoding": headers.get("x-archive-orig-content-encoding"),
    }


def artifact_key(original: str) -> str | None:
    """The store's artifact key of a captured QCEW ZIP or of the revisions CSV."""
    match = re.search(r"/([0-9]{4}_(?:qtrly_singlefile|q1_by_size)\.zip)$", original)
    if match:
        return f"qcew/{match[1]}"
    return "qcew/qcew-revisions.csv" if original.endswith("/qcew-revisions.csv") else None


def sha1_base32(path: Path) -> str:
    """A file's SHA-1 in base32, the form of a CDX digest."""
    digest = hashlib.sha1()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return base64.b32encode(digest.digest()).decode()


def local_digests(root: str, keys: set[str]) -> dict[str, str]:
    """The seed vintage's digest of each archived ZIP among `keys`."""
    vintages = read_table(location(root, FILE_VINTAGE))
    if vintages is None:
        raise SystemExit(f"{root}: no ledger/file_vintage")
    digests = {}
    for key in sorted(k for k in keys if k.endswith(".zip")):
        rows = vintages.filter(pl.col("artifact_key") == key).sort("first_observed_at")
        if rows.height:
            with open_vintage(root, rows.row(0, named=True)) as path:
                digests[key] = sha1_base32(path)
    return digests


def classify(capture: dict[str, Any], local: dict[str, str]) -> dict[str, Any]:
    """A capture's comparison with the archive: byte-identical, its WARC record's length as a
    share of the original body's, and complete by `COMPLETE_RATIO`."""
    key = capture["artifact_key"]
    zipped = key is not None and key.endswith(".zip")
    length, original = capture.get("length"), capture.get("orig_content_length")
    known = zipped and bool(original) and bool(length) and length.isdigit()
    ratio = int(length) / original if known else None
    return {
        "local_digest": local.get(key) if zipped else None,
        "same_as_archived": capture["digest"] == local[key] if zipped and key in local else None,
        "length_ratio": ratio,
        "complete": None if ratio is None else ratio >= COMPLETE_RATIO,
    }


def survey(
    client: httpx.Client, root: str, out: Path, sleep: Callable[[float], None] = time.sleep
) -> pl.DataFrame:
    """Every query's captures, with each ZIP's and the CSV's original headers and comparison."""
    captures = []
    for name, query in QUERIES.items():
        found = cdx(client, query)
        (out / f"cdx-{name}.json").write_text(json.dumps(found, indent=1) + "\n")
        print(f"cdx {name}: {len(found)} captures")
        captures += [
            {"query": name, **row, "artifact_key": artifact_key(row["original"])} for row in found
        ]
        sleep(DELAY_S)
    local = local_digests(root, {c["artifact_key"] for c in captures if c["artifact_key"]})
    rows, headed = [], {}
    for capture in captures:
        body = (capture["artifact_key"], capture["digest"])
        if capture["query"] in HEADED and capture["statuscode"] == "200":
            if body not in headed:  # identical bytes carry the same original headers
                headed[body] = head(client, capture["timestamp"], capture["original"])
                sleep(DELAY_S)
            capture |= headed[body]
        stamp = datetime.strptime(capture["timestamp"], "%Y%m%d%H%M%S").replace(tzinfo=UTC)
        rows.append({**capture, "captured_at": stamp, **classify(capture, local)})
    frame = pl.DataFrame(rows, infer_schema_length=None)
    frame.write_csv(out / "wayback.tsv", separator="\t")
    news_releases(captures).write_csv(out / "wayback-news-releases.tsv", separator="\t")
    return frame


def news_releases(captures: list[dict[str, Any]]) -> pl.DataFrame:
    """The release dates the news-release archive's file names carry, `cewqtr_MMDDYYYY`."""
    found: dict[date, set[str]] = {}
    for capture in captures:
        match = re.search(r"/cewqtr_(\d{2})(\d{2})(\d{4})\.(htm|pdf)$", capture["original"])
        if capture["query"] == "news_releases" and match:
            day = date(int(match[3]), int(match[1]), int(match[2]))
            found.setdefault(day, set()).add(match[4])
    return pl.DataFrame(
        {
            "release_date": sorted(found),
            "formats": [",".join(sorted(found[d])) for d in sorted(found)],
        },
        schema={"release_date": pl.Date, "formats": pl.String},
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", required=True, help="the store root to read, e.g. data/store")
    parser.add_argument("--out", required=True, type=Path, help="the directory the records go to")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with build_client() as client:
        frame = survey(client, args.root, args.out)
    zips = frame.filter(pl.col("artifact_key").str.ends_with(".zip").fill_null(False))
    print(
        f"wayback: {frame.height} captures; ZIPs {zips.height}, identical"
        f" {zips['same_as_archived'].sum()}, complete {zips['complete'].sum()}"
    )


if __name__ == "__main__":
    main()
