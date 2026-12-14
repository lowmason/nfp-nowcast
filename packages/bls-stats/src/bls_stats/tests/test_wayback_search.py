"""Offline tests of merge stage S2.4's web-archive search script, over `httpx.MockTransport`."""

import base64
import hashlib
import importlib.util
import json
import sys
from datetime import UTC, date, datetime
from pathlib import Path

import httpx
import polars as pl
import pytest
from bls_stats.capture.layout import FILE_VINTAGE, blob_key, location
from bls_stats.capture.ledger import (
    FILE_VINTAGE_COLUMNS,
    create_table,
    file_vintage_row,
    write_table,
)

SCRIPT = Path(__file__).with_name("wayback_search.py")
SINGLEFILE = "https://data.bls.gov/cew/data/files/2016/csv/2016_qtrly_singlefile.zip"
BY_SIZE = "https://data.bls.gov/cew/data/files/2016/csv/2016_q1_by_size.zip"
REVISIONS = "https://www.bls.gov/cew/revisions/qcew-revisions.csv"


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
def wayback():
    return _load()


def _b32(body: bytes) -> str:
    return base64.b32encode(hashlib.sha1(body).digest()).decode()


def test_the_client_refuses_every_host_but_the_wayback_machine(wayback) -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/moved":
            return httpx.Response(302, headers={"Location": "https://www.bls.gov/cew/"})
        return httpx.Response(200, text="ok")

    with wayback.build_client(httpx.MockTransport(answer)) as client:
        assert client.get("https://web.archive.org/cdx/search/cdx").text == "ok"
        with pytest.raises(RuntimeError, match="www.bls.gov: the archive search asks"):
            client.get("https://www.bls.gov/cew/release-calendar.htm")
        with pytest.raises(RuntimeError, match="www.bls.gov"):
            client.get("https://web.archive.org/moved")  # a redirect off the archive


def test_cdx_reads_the_json_table_and_an_empty_answer(wayback) -> None:
    seen = []

    def answer(request: httpx.Request) -> httpx.Response:
        seen.append(dict(request.url.params))
        if request.url.params["url"] == "empty":
            return httpx.Response(200, content=b"")
        fields = list(wayback.FIELDS)
        row = ["20170106045928", SINGLEFILE, "200", "application/zip", "ABC", "155836617"]
        return httpx.Response(200, json=[fields, row])

    with wayback.build_client(httpx.MockTransport(answer)) as client:
        found = wayback.cdx(client, {"url": "data.bls.gov/cew/data/files/", "matchType": "prefix"})
        assert found == [
            {
                "timestamp": "20170106045928",
                "original": SINGLEFILE,
                "statuscode": "200",
                "mimetype": "application/zip",
                "digest": "ABC",
                "length": "155836617",
            }
        ]
        assert wayback.cdx(client, {"url": "empty"}) == []
    assert seen[0]["output"] == "json" and seen[0]["fl"] == ",".join(wayback.FIELDS)
    assert seen[0]["matchType"] == "prefix"


def test_head_reads_the_original_headers(wayback) -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        assert request.method == "HEAD"
        assert str(request.url) == f"https://web.archive.org/web/20170106045928id_/{SINGLEFILE}"
        return httpx.Response(
            200,
            headers={
                "x-archive-orig-last-modified": "Thu, 01 Dec 2016 15:00:00 GMT",
                "x-archive-orig-content-length": "155000000",
            },
        )

    with wayback.build_client(httpx.MockTransport(answer)) as client:
        assert wayback.head(client, "20170106045928", SINGLEFILE) == {
            "head_status": 200,
            "head_error": None,
            "orig_last_modified": datetime(2016, 12, 1, 15, tzinfo=UTC),
            "orig_content_length": 155_000_000,
            "orig_content_encoding": None,
        }

    def fail(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("slow", request=request)

    with wayback.build_client(httpx.MockTransport(fail)) as client:
        assert wayback.head(client, "20170106045928", SINGLEFILE) == {
            "head_status": None,
            "head_error": "ConnectTimeout",
        }


def test_artifact_keys_and_digests(wayback, tmp_path) -> None:
    assert wayback.artifact_key(SINGLEFILE) == "qcew/2016_qtrly_singlefile.zip"
    assert wayback.artifact_key(BY_SIZE) == "qcew/2016_q1_by_size.zip"
    assert wayback.artifact_key(REVISIONS) == "qcew/qcew-revisions.csv"
    assert wayback.artifact_key("https://www.bls.gov/cew/release-calendar.htm") is None
    path = tmp_path / "blob"
    path.write_bytes(b"PK\x03\x04" * 1000)
    assert wayback.sha1_base32(path) == _b32(b"PK\x03\x04" * 1000)


def test_classify_compares_zip_captures_only(wayback) -> None:
    local = {"qcew/2016_qtrly_singlefile.zip": "SAME"}
    capture = {"artifact_key": "qcew/2016_qtrly_singlefile.zip", "digest": "SAME", "length": "300"}
    assert wayback.classify({**capture, "orig_content_length": 250}, local) == {
        "local_digest": "SAME",
        "same_as_archived": True,
        "length_ratio": 1.2,
        "complete": True,
    }
    truncated = {**capture, "digest": "OTHER", "length": "15", "orig_content_length": 299}
    assert wayback.classify(truncated, local)["complete"] is False
    assert wayback.classify(truncated, local)["same_as_archived"] is False
    squeezed = {**capture, "digest": "OTHER", "length": "297", "orig_content_length": 299}
    assert wayback.classify(squeezed, local)["complete"] is True  # the record gzips the body
    unknown = {"artifact_key": "qcew/2003_q1_by_size.zip", "digest": "X", "length": "5"}
    assert wayback.classify(unknown, local) == {
        "local_digest": None,
        "same_as_archived": None,
        "length_ratio": None,
        "complete": None,
    }
    csv = {
        "artifact_key": "qcew/qcew-revisions.csv",
        "digest": "Y",
        "length": "9",
        "orig_content_length": 99,
    }
    assert wayback.classify(csv, local) == {
        "local_digest": None,
        "same_as_archived": None,
        "length_ratio": None,
        "complete": None,
    }


def _archive(root: Path, key: str, url: str, body: bytes) -> None:
    """One identity blob and its `file_vintage` row, as S1.3's capture writes them."""
    sha = hashlib.sha256(body).hexdigest()
    blob = Path(location(str(root), blob_key(sha)))
    blob.parent.mkdir(parents=True, exist_ok=True)
    blob.write_bytes(body)
    row = file_vintage_row(
        program="qcew",
        artifact_key=key,
        url=url,
        wire_sha256=sha,
        content_sha256=sha,
        byte_size=len(body),
        content_encoding=None,
        http_last_modified=datetime(2018, 6, 1, 19, 45, tzinfo=UTC),
        etag=None,
        sequence=1,
        first_observed_at=datetime(2026, 9, 23, 22, 50, tzinfo=UTC),
    )
    uri = location(str(root), FILE_VINTAGE)
    create_table(uri, FILE_VINTAGE_COLUMNS, "program")
    write_table(uri, FILE_VINTAGE_COLUMNS, [row])


def test_the_survey_writes_one_row_per_capture(wayback, tmp_path, monkeypatch) -> None:
    body = b"PK\x03\x04 the 2016 singlefile as archived"
    _archive(tmp_path / "store", "qcew/2016_qtrly_singlefile.zip", SINGLEFILE, body)
    queries = {
        "zips_data": {"url": "zips"},
        "schedule_page": {"url": "page"},
        "news_releases": {"url": "news"},
    }
    monkeypatch.setattr(wayback, "QUERIES", queries)
    fields = list(wayback.FIELDS)
    archive = "https://www.bls.gov/news.release/archives/cewqtr_"
    tables = {
        "zips": [
            fields,
            ["20170106045928", SINGLEFILE, "200", "application/zip", "OLDER", "155836617"],
            ["20201017170539", SINGLEFILE, "200", "application/zip", _b32(body), "302697545"],
            ["20231110092917", SINGLEFILE, "200", "application/zip", _b32(body), "302697545"],
            ["20250206063249", SINGLEFILE, "-", "warc/revisit", "X", "762"],
        ],
        "page": [
            fields,
            [
                "20190818023406",
                "https://www.bls.gov/cew/release-calendar.htm",
                "200",
                "text/html",
                "P",
                "13369",
            ],
        ],
        "news": [
            fields,
            ["20100101000000", f"{archive}04232003.pdf", "200", "application/pdf", "A", "9"],
            ["20100101000000", f"{archive}04232003.htm", "200", "text/html", "B", "9"],
            ["20100101000000", f"{archive}01072004.pdf", "200", "application/pdf", "C", "9"],
            ["20100101000000", archive, "404", "text/html", "D", "9"],
        ],
    }
    lengths = {"20170106045928": "155836000", "20201017170539": "302697000"}
    heads = []

    def answer(request: httpx.Request) -> httpx.Response:
        if request.method == "HEAD":
            stamp = request.url.path.split("/")[2].removesuffix("id_")
            heads.append(stamp)
            return httpx.Response(
                200,
                headers={
                    "x-archive-orig-last-modified": "Thu, 01 Dec 2016 15:00:00 GMT",
                    "x-archive-orig-content-length": lengths[stamp],
                },
            )
        return httpx.Response(200, json=tables[request.url.params["url"]])

    out = tmp_path / "out"
    out.mkdir()
    with wayback.build_client(httpx.MockTransport(answer)) as client:
        frame = wayback.survey(client, str(tmp_path / "store"), out, sleep=lambda _s: None)
    assert json.loads((out / "cdx-zips_data.json").read_text())[0]["digest"] == "OLDER"
    assert frame.height == 9
    assert heads == ["20170106045928", "20201017170539"]  # one HEAD per distinct body
    zips = frame.filter(pl.col("statuscode") == "200", pl.col("query") == "zips_data").sort(
        "timestamp"
    )
    assert zips["same_as_archived"].to_list() == [False, True, True]
    assert zips["complete"].to_list() == [True, True, True]
    assert zips["orig_last_modified"].to_list() == [datetime(2016, 12, 1, 15, tzinfo=UTC)] * 3
    revisit = frame.filter(pl.col("statuscode") == "-").row(0, named=True)
    assert revisit["head_status"] is None  # a revisit record is not HEADed
    page = frame.filter(pl.col("query") == "schedule_page").row(0, named=True)
    assert page["artifact_key"] is None and page["head_status"] is None
    assert pl.read_csv(out / "wayback.tsv", separator="\t").height == 9
    releases = pl.read_csv(out / "wayback-news-releases.tsv", separator="\t", try_parse_dates=True)
    assert releases.rows() == [(date(2003, 4, 23), "htm,pdf"), (date(2004, 1, 7), "pdf")]
