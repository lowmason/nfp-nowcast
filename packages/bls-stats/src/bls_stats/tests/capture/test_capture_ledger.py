"""The capture ledger (stage S1.3 C5, C6) on a `tmp_path` root."""

import hashlib
import json
from datetime import UTC, date, datetime, timedelta

import polars as pl
import pytest
from bls_stats.capture.ledger import (
    Baseline,
    Ledger,
    LedgerState,
    StructArray,
    create_table,
    fetch_log_row,
    file_vintage_id,
    file_vintage_row,
    polars_schema,
    read_table,
    validators_equal,
    write_table,
)
from deltalake import DeltaTable

T = datetime(2026, 9, 24, 15, 0, 0, 123456, tzinfo=UTC)
LM = datetime(2026, 9, 11, 12, 30, tzinfo=UTC)

FILE_VINTAGE_DECLARED = [
    ("file_vintage_id", "string", False),
    ("program", "string", False),
    ("artifact_key", "string", False),
    ("url", "string", False),
    ("artifact_class", "string", False),
    ("wire_sha256", "string", False),
    ("content_sha256", "string", False),
    ("blob_key", "string", False),
    ("byte_size", "long", False),
    ("content_encoding", "string", True),
    ("http_last_modified", "timestamp", True),
    ("etag", "string", True),
    ("sequence", "long", False),
    ("first_observed_at", "timestamp", False),
    ("release_event_id", "string", True),
    ("parse_state", "string", False),
    ("parse_error", "string", True),
]
FETCH_LOG_DECLARED = [
    ("run_id", "string", False),
    ("fetched_at", "timestamp", False),
    ("dt", "string", False),
    ("program", "string", False),
    ("artifact_key", "string", False),
    ("url", "string", False),
    ("method", "string", False),
    ("status", "short", True),
    ("attempts", "short", False),
    ("http_last_modified", "timestamp", True),
    ("etag", "string", True),
    ("content_length", "long", True),
    ("content_encoding", "string", True),
    ("wire_sha256", "string", True),
    ("content_sha256", "string", True),
    ("byte_size", "long", True),
    ("file_vintage_id", "string", True),
    ("outcome", "string", False),
    ("error", "string", True),
]


def _declared(uri: str) -> list[tuple[str, str, bool]]:
    """A Delta table's schema as written in its log: `(name, type, nullable)` per column."""
    fields = json.loads(DeltaTable(uri).schema().to_json())["fields"]
    return [(f["name"], f["type"], f["nullable"]) for f in fields]


def _vintage(program: str, key: str, content: bytes, sequence: int) -> dict:
    h = hashlib.sha256(content).hexdigest()
    return file_vintage_row(
        program=program,
        artifact_key=key,
        url=f"https://download.bls.gov/{key}",
        wire_sha256=h,
        content_sha256=h,
        byte_size=len(content),
        content_encoding=None,
        http_last_modified=LM,
        etag='"e"',
        sequence=sequence,
        first_observed_at=T,
    )


def _head(key: str, outcome: str, at: datetime, etag: str | None = '"e"') -> dict:
    return fetch_log_row(
        run_id=at.strftime("%Y%m%dT%H%M%S.%fZ"),
        fetched_at=at,
        program=key.split("/")[0],
        artifact_key=key,
        url=f"https://download.bls.gov/{key}",
        method="HEAD",
        status=200,
        attempts=1,
        outcome=outcome,
        http_last_modified=LM,
        etag=etag,
    )


def test_both_tables_read_back_with_their_declared_schemas(tmp_path) -> None:
    ledger = Ledger(str(tmp_path / "store"))
    ledger.append_file_vintage(_vintage("ces", "ces/ce.series", b"a", 1))
    ledger.append_fetch_log([_head("ces/ce.series", "changed", T)])
    assert _declared(ledger.file_vintage_uri) == FILE_VINTAGE_DECLARED
    assert _declared(ledger.fetch_log_uri) == FETCH_LOG_DECLARED
    assert DeltaTable(ledger.file_vintage_uri).metadata().partition_columns == ["program"]
    assert DeltaTable(ledger.fetch_log_uri).metadata().partition_columns == ["dt"]
    log = ledger.read_fetch_log()
    assert log.schema["fetched_at"] == pl.Datetime("us", "UTC")
    assert (log.schema["status"], log.schema["attempts"]) == (pl.Int16, pl.Int16)
    assert log["dt"].to_list() == ["2026-09-24"]  # the UTC date of fetched_at


def test_an_all_null_optional_batch_keeps_the_declared_types(tmp_path) -> None:
    """Day 2's HEAD-only `unchanged` rows: every GET column is null in the first append."""
    ledger = Ledger(str(tmp_path / "store"))
    ledger.append_fetch_log([_head("jolts/jt.series", "unchanged", T, etag=None)])
    log = ledger.read_fetch_log()
    assert log.schema["byte_size"] == pl.Int64 and log.schema["content_length"] == pl.Int64
    for column in ("etag", "wire_sha256", "content_sha256", "file_vintage_id", "error"):
        assert log.schema[column] == pl.String, column
    assert log.row(0, named=True)["wire_sha256"] is None


def test_sequence_is_dense_per_program_across_interleaved_writes(tmp_path) -> None:
    root = str(tmp_path / "store")
    ledger, state = Ledger(root), LedgerState()
    writes = [
        ("ces", "ces/ce.series", b"1"),
        ("jolts", "jolts/jt.series", b"2"),
        ("ces", "ces/ce.industry", b"3"),
        ("jolts", "jolts/jt.area", b"4"),
        ("ces", "ces/ce.series", b"5"),
    ]
    for program, key, content in writes:
        row = _vintage(program, key, content, state.next_sequence(program))
        ledger.append_file_vintage(row)
        state.record([], row)
    back = ledger.read_file_vintage().sort("program", "sequence")
    assert back.filter(pl.col("program") == "ces")["sequence"].to_list() == [1, 2, 3]
    assert back.filter(pl.col("program") == "jolts")["sequence"].to_list() == [1, 2]
    fresh = Ledger(root).read_state()  # what the next run reads
    assert fresh.sequences == {"ces": 3, "jolts": 2}
    assert fresh.next_sequence("ces") == 4 and fresh.next_sequence("bed") == 1
    assert fresh.latest["ces/ce.series"].sequence == 3  # the artifact's highest is its latest


def test_file_vintage_id_is_reproducible_and_unique() -> None:
    content = "c" * 64
    first = file_vintage_id("ces/ce.series", content, T)
    assert first == file_vintage_id("ces/ce.series", content, T)  # a fixed clock reproduces it
    expected = f"ces/ce.series|{content}|2026-09-24T15:00:00.123456Z"
    assert first == hashlib.sha256(expected.encode()).hexdigest()
    others = {
        file_vintage_id("ces/ce.industry", content, T),
        file_vintage_id("ces/ce.series", "d" * 64, T),
        file_vintage_id("ces/ce.series", content, T + timedelta(microseconds=1)),
    }
    assert len(others | {first}) == 4


def test_a_new_vintage_is_pending_and_observed(tmp_path) -> None:
    ledger = Ledger(str(tmp_path / "store"))
    ledger.append_file_vintage(_vintage("qcew", "qcew/2025_q1_by_size.zip", b"zip", 1))
    row = ledger.read_file_vintage().row(0, named=True)
    h = hashlib.sha256(b"zip").hexdigest()
    assert row["artifact_class"] == "observed"  # P2: every swept vintage is observed
    assert (row["parse_state"], row["parse_error"], row["release_event_id"]) == (
        "pending",
        None,
        None,
    )
    assert row["blob_key"] == f"raw/blob/sha256={h[:2]}/{h[2:4]}/{h}"
    assert (row["first_observed_at"], row["http_last_modified"]) == (T, LM)


def test_the_baseline_is_the_last_completed_check(tmp_path) -> None:
    root = str(tmp_path / "store")
    key = "ces/ce.series"
    ledger = Ledger(root)
    ledger.append_fetch_log([_head(key, "unchanged", T, etag='"old"')])
    failed_get = fetch_log_row(
        run_id="day-2",
        fetched_at=T + timedelta(days=1, seconds=2),
        program="ces",
        artifact_key=key,
        url="https://download.bls.gov/ces/ce.series",
        method="GET",
        status=503,
        attempts=4,
        outcome="error",
        error="HTTPStatusError: 503",
    )
    ledger.append_fetch_log([_head(key, "changed", T + timedelta(days=1), '"new"'), failed_get])
    assert Ledger(root).read_state().baselines[key] == Baseline(LM, '"old"')  # not the failure
    ledger.append_fetch_log([_head(key, "unchanged", T + timedelta(days=2), '"new"')])
    assert Ledger(root).read_state().baselines[key] == Baseline(LM, '"new"')


def test_validators_equal_needs_a_baseline_and_a_validator() -> None:
    baseline = Baseline(LM, '"e"')
    assert validators_equal(LM, '"e"', baseline)
    assert not validators_equal(LM, '"f"', baseline)
    assert not validators_equal(None, '"e"', baseline)  # a validator went missing
    assert not validators_equal(LM, '"e"', None)  # no baseline
    assert validators_equal(None, '"e"', Baseline(None, '"e"'))  # null matches null
    assert not validators_equal(None, None, Baseline(None, None))  # but one must be present


def test_a_row_with_a_stray_column_is_refused(tmp_path) -> None:
    root = tmp_path / "store"
    row = {**_head("ces/ce.series", "unchanged", T), "stray": 1}
    with pytest.raises(ValueError, match="stray"):
        Ledger(str(root)).append_fetch_log([row])
    assert not root.exists()  # refused before the table was created


def test_fetch_log_row_refuses_an_unknown_outcome_or_method() -> None:
    common = {
        "run_id": "r",
        "fetched_at": T,
        "program": "ces",
        "artifact_key": "ces/ce.series",
        "url": "https://download.bls.gov/ces/ce.series",
        "status": 200,
        "attempts": 1,
    }
    with pytest.raises(ValueError, match="bogus"):
        fetch_log_row(**common, method="HEAD", outcome="bogus")
    with pytest.raises(ValueError, match="POST"):
        fetch_log_row(**common, method="POST", outcome="unchanged")


def _get(key: str, outcome: str, at: datetime) -> dict:
    return fetch_log_row(
        run_id=at.strftime("%Y%m%dT%H%M%S.%fZ"),
        fetched_at=at,
        program=key.split("/")[0],
        artifact_key=key,
        url=f"https://download.bls.gov/{key}",
        method="GET",
        status=404 if outcome == "absent" else 503 if outcome == "error" else 200,
        attempts=1,
        outcome=outcome,
    )


def test_last_get_is_the_latest_get_that_completed(tmp_path) -> None:
    """Stage S1.3b C3: a GET whose outcome is not `error`, `absent` included; never a HEAD."""
    ledger = Ledger(str(tmp_path / "store"))
    day = timedelta(days=1)
    ledger.append_fetch_log([_get("ces/ce.series", "new_bytes", T)])
    ledger.append_fetch_log([_get("ces/ce.series", "error", T + day)])
    ledger.append_fetch_log([_head("ces/ce.series", "unchanged", T + 2 * day)])
    ledger.append_fetch_log([_get("qcew/2027_q1_by_size.zip", "absent", T + day)])
    state = Ledger(str(tmp_path / "store")).read_state()
    assert state.last_get == {"ces/ce.series": T, "qcew/2027_q1_by_size.zip": T + day}
    state.record([_get("ces/ce.series", "restamp_only", T + 3 * day)], None)
    assert state.last_get["ces/ce.series"] == T + 3 * day


def test_last_get_modified_is_the_latest_gets_own_not_the_latest_one(tmp_path) -> None:
    """Plan 26's re-review, item a: the `Last-Modified` the latest completed GET recorded, by the
    GET's time. A later GET that received a stale copy carries an older one, and it stands."""
    ledger = Ledger(str(tmp_path / "store"))
    day, stale = timedelta(days=1), LM - timedelta(days=29)
    ledger.append_fetch_log([{**_get("ces/ce.series", "new_bytes", T), "http_last_modified": LM}])
    ledger.append_fetch_log(
        [{**_get("ces/ce.series", "unchanged", T + day), "http_last_modified": stale}]
    )
    ledger.append_fetch_log([_get("qcew/2027_q1_by_size.zip", "absent", T)])  # no header
    state = ledger.read_state()
    assert state.last_get_modified == {"ces/ce.series": stale, "qcew/2027_q1_by_size.zip": None}
    state.record(
        [{**_get("ces/ce.series", "new_bytes", T + 2 * day), "http_last_modified": LM}], None
    )
    assert state.last_get_modified["ces/ce.series"] == LM


COLUMNS = (
    ("program", "string", False),
    ("release_date", "date", False),
    ("ref_date", "date", True),
    ("recorded_at", "timestamp", False),
)


def test_an_unpartitioned_table_keeps_its_declared_dates_through_an_overwrite(tmp_path) -> None:
    """Stage S1.3b C1: the declared-schema writer serves the two new tables, with `date`."""
    from datetime import date

    from bls_stats.capture.ledger import create_table, read_table, write_table

    uri = str(tmp_path / "store" / "ledger" / "t")
    assert read_table(uri) is None
    create_table(uri, COLUMNS)
    row = {"program": "ces", "release_date": date(2026, 10, 2), "ref_date": None, "recorded_at": T}
    write_table(uri, COLUMNS, [row])
    write_table(uri, COLUMNS, [row, {**row, "program": "jolts"}], mode="overwrite")
    assert _declared(uri) == list(COLUMNS)
    assert DeltaTable(uri).metadata().partition_columns == []
    back = read_table(uri)
    assert back.schema["release_date"] == pl.Date and back.schema["ref_date"] == pl.Date
    assert sorted(back["program"]) == ["ces", "jolts"]  # the overwrite replaced every row
    with pytest.raises(ValueError, match="stray"):
        write_table(uri, COLUMNS, [{**row, "stray": 1}])


def test_the_native_types_and_a_partition_list_round_trip(tmp_path) -> None:
    columns = (
        ("program", "string", False),
        ("ref_year", "integer", False),
        ("value", "double", True),
        ("suppressed", "boolean", False),
        ("kinds", "array<string>", False),
    )
    uri = str(tmp_path / "table")
    create_table(uri, columns, ("program", "ref_year"))
    row = {"program": "ces", "ref_year": 2026, "value": None, "suppressed": True, "kinds": ["a"]}
    write_table(uri, columns, [row])
    assert DeltaTable(uri).metadata().partition_columns == ["program", "ref_year"]
    table = read_table(uri).select(name for name, _, _ in columns)
    assert table.schema == polars_schema(columns)
    assert table.to_dicts() == [row]


def test_a_struct_array_keeps_its_field_types_and_a_null_apart_from_an_empty_list(
    tmp_path,
) -> None:
    """Merge stage S2.3 C6: `array<struct<…>>`, declared per column with its fields."""
    cell = StructArray(
        (
            ("family", "string", True),
            ("ref_date", "date", False),
            ("revision", "short", False),
            ("window", "boolean", False),
        )
    )
    columns = (("id", "string", False), ("cells", cell, True))
    uri = str(tmp_path / "table")
    create_table(uri, columns)
    one = {"family": None, "ref_date": date(2026, 8, 12), "revision": 2, "window": True}
    rows = [
        {"id": "null", "cells": None},
        {"id": "empty", "cells": []},
        {"id": "two", "cells": [one, {**one, "family": "state", "window": False}]},
    ]
    write_table(uri, columns, rows)
    table = read_table(uri).sort("id")
    assert table.schema == polars_schema(columns)
    assert polars_schema(columns)["cells"] == pl.List(
        pl.Struct(
            {"family": pl.String, "ref_date": pl.Date, "revision": pl.Int16, "window": pl.Boolean}
        )
    )
    assert table.to_dicts() == [rows[1], rows[0], rows[2]]
    (field,) = [
        f for f in json.loads(DeltaTable(uri).schema().to_json())["fields"] if f["name"] == "cells"
    ]
    assert field["type"]["containsNull"] is True  # deltalake 1.6.5 appends no non-null struct
    struct = field["type"]["elementType"]
    assert [(f["name"], f["type"], f["nullable"]) for f in struct["fields"]] == list(cell.fields)
