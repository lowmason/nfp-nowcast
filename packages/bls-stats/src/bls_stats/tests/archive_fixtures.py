"""Cut the archived test fixtures from a store root's pinned vintages (read-only; run manually).

Usage:
    uv run python packages/bls-stats/src/bls_stats/tests/archive_fixtures.py --root ROOT

Merge stage S2.1 parses archived fixtures of all four programs (Stage 4's exit). Each fixture
is a blob as the archive holds it, and `fixtures/archive/vintages.json` holds the
`file_vintage` row that names it:

- The mapping and series files are copied whole: their gzip wire bytes, with their rows as the
  root's ledger holds them. The tag tables are checked against the codes they list.
- Each data file is cut: a sample of its rows, chosen by rules that never read a tag table,
  encoded as the archive holds that artifact. A flat file is gzip-encoded, and a QCEW file is a
  ZIP. Its row is the source vintage's, with the cut's hashes, size, blob key and
  `file_vintage_id`, and its entry names the source vintage.

Each source is pinned by `file_vintage_id` (`SOURCES`), and the ledger only appends, so a rerun
writes the same bytes. Kept rows keep their bytes: the CRLF endings, the padding and the
quoting. The root is only read: its ledger through `pl.read_delta`, its blobs through
`open_vintage`.
"""

import argparse
import gzip
import hashlib
import io
import json
import re
import zipfile
from datetime import datetime
from pathlib import Path

import polars as pl
from bls_stats.capture.archive import open_vintage
from bls_stats.capture.layout import FILE_VINTAGE, blob_key, location
from bls_stats.capture.ledger import file_vintage_id

ARCHIVE = Path(__file__).resolve().parent / "fixtures" / "archive"  # cwd-independent
SOURCES = {
    "ces/ce.industry": "2b80807c9d0dd7f5569d9ad998c1bcb57b7864ac4798532b45f1ab9b9388e422",
    "ces/ce.series": "76a63c8ca5109394c64c19a09b7fc192c0c2e3842c8ab9a8cb48ee32026144e1",
    "jolts/jt.industry": "dba35a2c5a3df3dd1ee3baae119cb5e7ceb8d66d370c6dd07abc276f8020721d",
    "jolts/jt.series": "36284b3b0a9deb2196b12aeaf8cc4672a95ec828e9a05b245ce3af3670409505",
    "jolts/jt.sizeclass": "be810ae05e59c35b0523bb45c5b7c0cb481eccb17397bf319bfcf1ded900d594",
    "jolts/jt.state": "0de30467224d958186b7cdfcc5c8701a35b146bbac9743227df6c70989f00d14",
    "bed/bd.industry": "df066ec721ff896ff5d400d8649331697e1e83d2ad362c182208acc2c96fa719",
    "bed/bd.series": "e0d96c93acb888d59fde52d90f44050265d50b27c49f93559effb67f55a06f04",
    "bed/bd.sizeclass": "c092643ef46096eb0502aedb4a22c6b093f6fc579ba9c7f01057db7a9a85aa13",
    "bed/bd.state": "b79c897abea1a4c9825e21d8703f618a6a0b2eebdb0453212a360c28a3f060d8",
    "ces/ce.data.0.AllCESSeries": "3104442112ebaeae76aba8e2481a9120df2304e941313d63f7443695e2d0d4a0",
    "jolts/jt.data.1.AllItems": "a26bc795ceb4e5f37c8cc112bea6c0dd6e5ac9bc556275482cf27588d1fb52b0",
    "bed/bd.data.1.AllItems": "60d6d57df7c5040f147c8b017caf3d36690907a882cfd7b24e6cfc02d5d2c2c6",
    "qcew/2025_qtrly_singlefile.zip": "8d768021f05f0e6de419e5db15ed0e334fd0a32e76d020d04f06e140a1c9c664",
    "qcew/2025_q1_by_size.zip": "9e5693f8c40c401235805485b67f6293f7197d46d539278068af53c360ac806b",
}
"""Each fixture's source vintage, by artifact key: the root's latest when cut (2026-09-24)."""

LABSTAT_CUTS = ("ces/ce.data.0.AllCESSeries", "jolts/jt.data.1.AllItems", "bed/bd.data.1.AllItems")
QCEW_CUTS = ("qcew/2025_qtrly_singlefile.zip", "qcew/2025_q1_by_size.zip")
REGULAR = re.compile(rb"^(M(0[1-9]|1[0-2])|Q0[1-4])$")
ANNUAL = (b"M13", b"Q05", b"A01")
QCEW_AREAS = (b'"US000"', b'"11000"', b'"72000"', b'"01001"')
"""The nation, a state-equivalent (DC), a territory (Puerto Rico) and a county (Autauga, AL)."""

QCEW_PREFIX = re.compile(rb'^"([^"]*)","([^"]*)","([^"]*)","([^"]*)","([^"]*)","([^"]*)","([^"]*)"')
QCEW_ALWAYS = {b"1133", b"113310", b"814", b"8141"}
"""Industries kept at every level: logging (Req 21's `5/1133`) and private households (`814`)."""

CUT_RULES = {
    "labstat": "the header; every row of the series whose sha256 starts with 0, in the file's "
    "two latest regular periods; and those series' annual rows (M13, Q05, A01) in the latest "
    "year that has any",
    "qcew": "the header; Q1 rows at US000, 11000, 72000 and 01001: every row at agglvl 10-14, "
    "21-24, 50-54, 61-62 and 70-74, and at deeper levels the industries whose sha256 starts "
    "with 0, every all-nines code, and 1133, 113310, 814 and 8141",
}


def _sampled(code: bytes) -> bool:
    """One series or industry in sixteen, by the first hex digit of its sha256."""
    return hashlib.sha256(code).hexdigest()[0] == "0"


def cut_labstat(path: Path) -> bytes:
    """Cut a LABSTAT data file by `CUT_RULES["labstat"]`, in two streamed passes."""
    sampled: dict[bytes, bool] = {}
    regular: set[tuple[bytes, bytes]] = set()
    annual_years: set[bytes] = set()
    with path.open("rb") as fh:
        fh.readline()
        for line in fh:
            _series_id, year, period, _rest = line.split(b"\t", 3)
            year, period = year.strip(), period.strip()
            if REGULAR.match(period):
                regular.add((year, period))
            elif period in ANNUAL:
                annual_years.add(year)
    latest = set(sorted(regular)[-2:])
    annual_year = max(annual_years) if annual_years else None
    with path.open("rb") as fh:
        kept = [fh.readline()]
        for line in fh:
            series_id, year, period, _rest = line.split(b"\t", 3)
            series_id, year, period = series_id.strip(), year.strip(), period.strip()
            if series_id not in sampled:
                sampled[series_id] = _sampled(series_id)
            if sampled[series_id] and (
                (year, period) in latest or (period in ANNUAL and year == annual_year)
            ):
                kept.append(line)
    return b"".join(kept)


def _qcew_kept(fields: tuple[bytes, ...]) -> bool:
    _area, _own, industry, agglvl, _size, _year, qtr = fields
    level = int(agglvl)
    shallow = any(
        lo <= level <= hi for lo, hi in ((10, 14), (21, 24), (50, 54), (61, 62), (70, 74))
    )
    deep = _sampled(industry) or set(industry) == {ord("9")} or industry in QCEW_ALWAYS
    return qtr == b"1" and (shallow or deep)


def cut_qcew(path: Path) -> bytes:
    """Cut a QCEW ZIP by `CUT_RULES["qcew"]`, streamed: the same member name, kept lines' bytes."""
    with zipfile.ZipFile(path) as zf:
        (member,) = zf.infolist()
        with zf.open(member) as fh:
            kept = [fh.readline()]
            for line in fh:
                if not line.startswith(QCEW_AREAS):
                    continue
                match = QCEW_PREFIX.match(line)
                if match is None:
                    raise ValueError(f"{member.filename}: a row not led by 7 quoted codes")
                if _qcew_kept(match.groups()):
                    kept.append(line)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        info = zipfile.ZipInfo(member.filename, date_time=(1980, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        zf.writestr(info, b"".join(kept))
    return out.getvalue()


def _source(vintages: pl.DataFrame, key: str) -> dict:
    rows = vintages.filter(pl.col("file_vintage_id") == SOURCES[key])
    if rows.height != 1 or rows["artifact_key"][0] != key:
        raise SystemExit(f"the root holds no vintage {SOURCES[key]} of {key}")
    return rows.row(0, named=True)


def _json_row(row: dict) -> dict:
    return {k: v.isoformat() if isinstance(v, datetime) else v for k, v in row.items()}


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    print(f"{hashlib.sha256(data).hexdigest()}  {len(data):>9}  {path.relative_to(ARCHIVE)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", required=True, help="the store root to read, e.g. data/store")
    root = parser.parse_args().root
    vintages = pl.read_delta(location(root, FILE_VINTAGE))
    entries = []
    for key in SOURCES:
        source = _source(vintages, key)
        if key not in LABSTAT_CUTS + QCEW_CUTS:
            fixture = f"{key}.gz"
            _write(ARCHIVE / fixture, Path(location(root, source["blob_key"])).read_bytes())
            entries.append({"fixture": fixture, "row": _json_row(source), "cut_from": None})
            continue
        with open_vintage(root, source) as path:
            if key in QCEW_CUTS:
                content = blob = cut_qcew(path)
                fixture, rule = key, CUT_RULES["qcew"]
            else:
                content = cut_labstat(path)
                blob = gzip.compress(content, mtime=0)
                fixture, rule = f"{key}.gz", CUT_RULES["labstat"]
        _write(ARCHIVE / fixture, blob)
        content_sha256, wire_sha256 = (hashlib.sha256(b).hexdigest() for b in (content, blob))
        row = {
            **source,
            "file_vintage_id": file_vintage_id(key, content_sha256, source["first_observed_at"]),
            "wire_sha256": wire_sha256,
            "content_sha256": content_sha256,
            "blob_key": blob_key(wire_sha256),
            "byte_size": len(blob),
        }
        cut_from = {
            "file_vintage_id": source["file_vintage_id"],
            "content_sha256": source["content_sha256"],
            "rule": rule,
        }
        entries.append({"fixture": fixture, "row": _json_row(row), "cut_from": cut_from})
    (ARCHIVE / "vintages.json").write_text(json.dumps(entries, indent=2) + "\n")
    print(f"wrote {len(entries)} fixtures and vintages.json under {ARCHIVE}")


if __name__ == "__main__":
    main()
