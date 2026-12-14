"""One vintage's native parse and its checks (BLS Reqs 3–5, 15; merge stage S2.1).

The archived fixtures are laid down as a store root (`native_doubles.archived_store`), and each
data vintage parses through `open_vintage`, as stage S2.2's commit will call it. A changed code
is archived as a new vintage of a fixture's artifact. Stage 4's exit runs end to end: an unknown
QCEW `own_code` writes a warn finding that `findings list` shows, and `findings ack` changes
its state.
"""

import gzip
import hashlib
import io
import zipfile
from pathlib import Path
from typing import Any

import polars as pl
import pytest
from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import read_table
from bls_stats.cli import app
from bls_stats.findings.ledger import read_findings, record
from bls_stats.native.labstat import SeriesWidthError
from bls_stats.native.parse import NativeParseError, native_parser, parse_vintage
from bls_stats.native.tags import TAGS
from native_doubles import ARCHIVE, archived_store, fixture_entries, live_root
from typer.testing import CliRunner

runner = CliRunner()
KEPT = {
    "ces/ce.data.0.AllCESSeries": 190,
    "jolts/jt.data.1.AllItems": 202,
    "bed/bd.data.1.AllItems": 4222,
    "qcew/2025_qtrly_singlefile.zip": 340,
    "qcew/2025_q1_by_size.zip": 639,
}


def _no_null_tags(rows: pl.DataFrame) -> bool:
    return rows.select(pl.col(TAGS).null_count()).row(0) == (0,) * len(TAGS)


def _fixture(key: str) -> tuple[dict[str, Any], bytes]:
    """A fixture's `file_vintage` row, and its decoded bytes."""
    (entry,) = [e for e in fixture_entries() if e["row"]["artifact_key"] == key]
    blob = (ARCHIVE / entry["fixture"]).read_bytes()
    return entry["row"], gzip.decompress(blob) if entry["fixture"].endswith(".gz") else blob


def _archive(root: Path, row: dict[str, Any], content: bytes) -> dict[str, Any]:
    """Archive `content` as a new vintage of `row`'s artifact, encoded as `row`'s blob is."""
    wire = gzip.compress(content) if row["content_encoding"] == "gzip" else content
    sha = hashlib.sha256(wire).hexdigest()
    blob_key = f"raw/blob/sha256={sha[:2]}/{sha[2:4]}/{sha}"
    (root / blob_key).parent.mkdir(parents=True, exist_ok=True)
    (root / blob_key).write_bytes(wire)
    return {
        **row,
        "file_vintage_id": "e" * 64,
        "wire_sha256": sha,
        "content_sha256": hashlib.sha256(content).hexdigest(),
        "blob_key": blob_key,
    }


def test_every_archived_data_vintage_parses_with_non_null_tags_and_no_finding(tmp_path) -> None:
    rows = archived_store(tmp_path)
    inputs = [row for row in rows if native_parser(row) is not None]
    assert {row["artifact_key"] for row in inputs} == set(KEPT)
    for row in inputs:
        parsed = parse_vintage(str(tmp_path), row)
        assert parsed.rows.height == KEPT[row["artifact_key"]]
        assert _no_null_tags(parsed.rows)
        assert parsed.findings == ()


@pytest.mark.parametrize(
    ("program", "artifact_key"),
    [
        ("ces", "ces/ce.series"),
        ("bed", "bed/bd.sizeclass"),
        ("ces", "ces/prebmk.htm"),
        ("qcew", "qcew/qcew-revisions.csv"),
        ("_calendar", "_calendar/cew/release-calendar.htm"),
    ],
)
def test_a_vintage_that_is_not_a_native_input_is_refused_unopened(
    tmp_path, program, artifact_key
) -> None:
    vintage = {"program": program, "artifact_key": artifact_key, "blob_key": "raw/blob/absent"}
    assert native_parser(vintage) is None
    with pytest.raises(NativeParseError, match="not a native parse input"):
        parse_vintage(str(tmp_path), vintage)


@pytest.mark.parametrize(
    ("key", "code", "subject", "tags"),
    [
        ("jolts/jt.data.1.AllItems", slice(16, 18), "sizeclass_code 07", "size_class_type"),
        ("bed/bd.data.1.AllItems", slice(13, 19), "industry_code 300999", "industry_type"),
    ],
    ids=["jolts_size_class", "bed_industry"],
)
def test_a_code_no_tag_table_lists_writes_one_block(tmp_path, key, code, subject, tags) -> None:
    row, content = _fixture(key)
    old = parse_vintage(str(tmp_path), _archive(tmp_path, row, content)).rows["series_id"][0]
    new = old[: code.start] + subject.split()[1] + old[code.stop :]
    vintage = _archive(tmp_path, row, content.replace(old.encode(), new.encode()))
    parsed = parse_vintage(str(tmp_path), vintage)
    (finding,) = parsed.findings
    assert (finding.rule_id, finding.subject, finding.program) == (
        "closed_vocabulary",
        subject,
        row["program"],
    )
    count = parsed.rows.filter(pl.col("series_id") == new).height
    assert count > 0 and finding.detail.startswith(f"{count} rows carry {subject}")
    assert tags in finding.detail
    assert (finding.file_vintage_id, finding.observed_at) == ("e" * 64, row["first_observed_at"])


def test_a_series_id_of_another_width_refuses_the_vintage(tmp_path) -> None:  # Req 6
    row, content = _fixture("ces/ce.data.0.AllCESSeries")
    old = parse_vintage(str(tmp_path), _archive(tmp_path, row, content)).rows["series_id"][0]
    new = old[:3] + "0" + old[3:]  # every row of one series, a character wider
    vintage = _archive(tmp_path, row, content.replace(old.encode(), new.encode()))
    with pytest.raises(SeriesWidthError, match="the CE layout's width"):
        parse_vintage(str(tmp_path), vintage)


def _own_code_4(content: bytes) -> bytes:
    """A singlefile ZIP with its first national agglvl 11 row's `own_code` set to 4."""
    with zipfile.ZipFile(io.BytesIO(content)) as zf:
        member = next(name for name in zf.namelist() if name.endswith(".csv"))
        frame = pl.read_csv(io.BytesIO(zf.read(member)), infer_schema=False)
    national_11 = (pl.col("agglvl_code") == "11") & (pl.col("area_fips") == "US000")
    first = frame.with_row_index().filter(national_11)["index"][0]
    frame = frame.with_columns(
        own_code=pl.when(pl.int_range(pl.len()) == first)
        .then(pl.lit("4"))
        .otherwise(pl.col("own_code"))
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(member, frame.write_csv())
    return buffer.getvalue()


def test_an_unknown_own_code_warns_and_the_cli_lists_and_acks_it(tmp_path, monkeypatch) -> None:
    root = tmp_path / "store"
    row, content = _fixture("qcew/2025_qtrly_singlefile.zip")
    parsed = parse_vintage(str(root), _archive(root, row, _own_code_4(content)))
    (finding,) = parsed.findings
    assert (finding.rule_id, finding.subject) == ("unknown_qcew_own_code", "agglvl 11 own_code 4")
    assert parsed.rows.height == KEPT[row["artifact_key"]]  # the row is kept verbatim
    assert parsed.rows.filter(pl.col("own_code") == "4").height == 1
    assert record(str(root), parsed.findings) == 1
    monkeypatch.setenv("NFP_STORE_URI", str(root))
    listed = runner.invoke(app, ["findings", "list", "--state", "open"])
    assert listed.exit_code == 0
    assert listed.output.splitlines()[1].split("\t")[:5] == [
        finding.finding_id,
        "open",
        "warn",
        "unknown_qcew_own_code",
        "qcew",
    ]
    acked = runner.invoke(app, ["findings", "ack", finding.finding_id, "--reason", "V8 pending"])
    assert (acked.exit_code, acked.output) == (0, f"acknowledged {finding.finding_id}\n")
    assert read_findings(str(root))["state"].to_list() == ["acknowledged"]


@pytest.mark.slow
@pytest.mark.real_store
def test_every_data_artifacts_latest_live_vintage_parses_clean() -> None:
    root = live_root()
    latest = read_table(location(root, FILE_VINTAGE)).sort("first_observed_at")
    latest = latest.group_by("artifact_key", maintain_order=True).last()
    inputs = [row for row in latest.iter_rows(named=True) if native_parser(row) is not None]
    assert {row["program"] for row in inputs} == {"ces", "jolts", "bed", "qcew"}
    for row in inputs:
        parsed = parse_vintage(root, row)
        assert parsed.rows.height > 0, row["artifact_key"]
        assert _no_null_tags(parsed.rows), row["artifact_key"]
        assert parsed.findings == (), row["artifact_key"]
