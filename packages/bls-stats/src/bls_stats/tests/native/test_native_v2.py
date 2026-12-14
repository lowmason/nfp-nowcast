"""BLS V2 through the seam (merge stages S2.2 C12, S2.3 C12): a seed commit and its re-diffs,
declared and counted, under 14 GiB.

Marked `real_store` and `slow`. The test copies one vintage's `file_vintage` row and blob, the
calendar and its `_calendar` vintages from the live root (`NFP_STORE_URI`'s), which it only
reads, into a scratch root, with a `fetch_log` row that makes the vintage its program's seed run.
A subprocess then runs the driver's seam, `diff_vintage`, `classify` and `commit`:
1. the seed: `seed_of`'s event, declared from the calendar, every cell a `first_print` with its
   counters;
2. a re-diff of the vintage: its transaction is recorded, so the diff is a replay and finds no
   change;
3. the daily re-diff: a copy of the vintage, the same blob under a new id observed a day later,
   under a `routine` event: the full join against `current_state`, which finds no change either,
   classified and committed.

The child reports its peak RSS (`ru_maxrss`: bytes on macOS, KiB on Linux) after the seed's
commit and after the daily re-diff, and the test times both. Both files, QCEW's 2025 singlefile
and BED's full-history file, must peak under Req 12's 14 GiB budget (merge stage S2.2b C13; owner
decision #4). Run with `-s` to see the measurements.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import polars as pl
import pytest
from bls_stats.capture.calendar import read_calendar, write_calendar
from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import (
    FILE_VINTAGE_COLUMNS,
    Ledger,
    create_table,
    fetch_log_row,
    read_table,
    write_table,
)
from native_doubles import live_root

BUDGET = 14 * 2**30
"""V2's peak-RSS budget, in bytes: Req 12's 14 GiB (merge stage S2.2b C13)."""

CHILD = """
import json, platform, resource, sys, time
from dataclasses import replace
from datetime import timedelta
import polars as pl
from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import Ledger, file_vintage_id, read_table
from bls_stats.native.bind import seed_of
from bls_stats.native.classify import classify
from bls_stats.native.commit import commit
from bls_stats.native.diff import diff_vintage
from bls_stats.native.events import ReleaseEvent
from bls_stats.native.tables import scan_log

def peak():
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return rss if platform.system() == "Darwin" else rss * 1024

def seam(vintage, event):
    diff = diff_vintage(root, vintage, event)
    classified = classify(root, diff)
    diff = replace(diff, findings=classified.findings)
    return diff, classified.event, commit(root, diff, classified.event, classified.counters)

root, program = sys.argv[1], sys.argv[2]
ledger = read_table(location(root, FILE_VINTAGE))
(vintage,) = ledger.filter(pl.col("program") == program).to_dicts()
start = time.perf_counter()
seeded, seed, outcome = seam(vintage, seed_of(root, program).event)
at_seed = (peak(), time.perf_counter() - start)
again = diff_vintage(root, vintage, seed)
later = vintage["first_observed_at"] + timedelta(days=1)
copy = {
    **vintage,
    "file_vintage_id": file_vintage_id(vintage["artifact_key"], vintage["content_sha256"], later),
    "sequence": vintage["sequence"] + 1,
    "first_observed_at": later,
}
Ledger(root).append_file_vintage(copy)
routine = ReleaseEvent(program, "routine", later, "scheduled", scheduled_at=later)
full, _, daily = seam(copy, routine)
at_daily = (peak(), time.perf_counter() - start)
nulls = scan_log(root).select(pl.col("revision", "benchmark").null_count()).collect().row(0)
print(json.dumps({
    "seed": at_seed,
    "daily": at_daily,
    "declared": seed.t_max_period_code,
    "parse_state": [outcome.parse_state, daily.parse_state],
    "written": dict(outcome.written),
    "null_counters": list(nulls),
    "replay": again.replay,
    "rows_again": again.rows.height,
    "rows_full": full.rows.height,
    "cells": int(full.cells["cells"].sum()),
}))
"""


def _scratch_root(live: str, root: Path, vintage: dict) -> None:
    """The vintage, its blob, the calendar and a seed run's `fetch_log` row under `root`."""
    blob = root / vintage["blob_key"]
    blob.parent.mkdir(parents=True)
    shutil.copyfile(Path(live) / vintage["blob_key"], blob)
    ledger = read_table(location(live, FILE_VINTAGE))
    calendar = ledger.filter(pl.col("program") == "_calendar").to_dicts()
    uri = location(str(root), FILE_VINTAGE)
    create_table(uri, FILE_VINTAGE_COLUMNS, "program")
    write_table(uri, FILE_VINTAGE_COLUMNS, [vintage, *calendar])
    write_calendar(str(root), read_calendar(live).to_dicts())
    run = fetch_log_row(
        run_id="v2",
        fetched_at=vintage["first_observed_at"],
        program=vintage["program"],
        artifact_key=vintage["artifact_key"],
        url=vintage["url"],
        method="GET",
        status=200,
        attempts=1,
        outcome="new_bytes",
        file_vintage_id=vintage["file_vintage_id"],
    )
    Ledger(str(root)).append_fetch_log([run])


@pytest.mark.real_store
@pytest.mark.slow
@pytest.mark.parametrize(
    "artifact_key", ["qcew/2025_qtrly_singlefile.zip", "bed/bd.data.1.AllItems"]
)
def test_the_real_differ_commits_and_rediffs_within_budget(tmp_path, artifact_key) -> None:
    live = live_root()
    ledger = read_table(location(live, FILE_VINTAGE))
    rows = ledger.filter(pl.col("artifact_key") == artifact_key).sort("sequence")
    if not rows.height:
        pytest.skip(f"{live} holds no {artifact_key} vintage")
    vintage = rows.row(-1, named=True)
    _scratch_root(live, tmp_path, vintage)
    env = {**os.environ, "NFP_STORE_URI": str(tmp_path)}  # the child never sees the live root
    child = subprocess.run(
        [sys.executable, "-c", CHILD, str(tmp_path), vintage["program"]],
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    report = json.loads(child.stdout.splitlines()[-1])
    (seed_peak, seed_seconds), (daily_peak, daily_seconds) = report["seed"], report["daily"]
    print(
        f"V2 {artifact_key}: {report['cells']} cells, seed {report['declared']}; seed commit "
        f"peak {seed_peak / 2**30:.3f} GiB at {seed_seconds:.1f} s; daily re-diff peak "
        f"{daily_peak / 2**30:.3f} GiB at {daily_seconds:.1f} s"
    )
    assert report["declared"] is not None
    assert report["parse_state"] == ["parsed", "parsed"]
    assert report["written"] == {"first_print": report["cells"]}
    assert report["null_counters"] == [0, 0]
    assert (report["replay"], report["rows_again"], report["rows_full"]) == (True, 0, 0)
    assert daily_peak < BUDGET
