"""Invariant 27 (BLS Req 10; merge stage S1.3b C7): no release time is a code constant.

A static scan finds no clock time in `bls_stats`'s code, and a behaviour test shows the gate
reading its instant from the calendar: a release at 09:17 ET, a time no code holds.
"""

import ast
import dataclasses
import re
from datetime import UTC, date, datetime
from pathlib import Path

import bls_stats
from bls_stats.capture.artifacts import Artifact, labstat_reference_artifacts
from bls_stats.capture.ingest import read_ingest_ledger, run_ingest
from bls_stats.registry import ProgramSpec
from capture_doubles import FakeBLS, FakeClock, refresh_calendar, serve_feed, settings_for

PACKAGE = Path(bls_stats.__file__).parent
CLOCK_TIME = re.compile(r"\b\d{1,2}:\d{2}\b")
"""A time of day, `08:30` or `10:00 AM`, alone or inside a longer string."""


def _called(call: ast.Call) -> str | None:
    """The name a call calls: `time` for `time(8, 30)` and for `datetime.time(8, 30)`."""
    return getattr(call.func, "id", None) or getattr(call.func, "attr", None)


def _constants_in_code() -> list[tuple[str, int, str]]:
    """Every string constant in `bls_stats`'s non-test code, outside a docstring."""
    found = []
    for path in sorted(PACKAGE.rglob("*.py")):
        relative = path.relative_to(PACKAGE)
        if "tests" in relative.parts:
            continue
        tree = ast.parse(path.read_text())
        standalone = {
            id(node.value)
            for node in ast.walk(tree)
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
        }  # docstrings, and the strings that document a module constant
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                if id(node) not in standalone:
                    found.append((str(relative), node.lineno, node.value))
            elif isinstance(node, ast.Call) and _called(node) == "time" and node.args:
                if all(isinstance(arg, ast.Constant) for arg in node.args):
                    found.append((str(relative), node.lineno, "time() of literals"))
    return found


def test_no_release_time_is_a_code_constant() -> None:
    clock_times = [hit for hit in _constants_in_code() if CLOCK_TIME.search(hit[2])]
    clock_times += [hit for hit in _constants_in_code() if hit[2] == "time() of literals"]
    assert clock_times == []
    assert [f.name for f in dataclasses.fields(ProgramSpec) if "time" in f.name] == []


def test_the_scan_sees_code_constants() -> None:
    """A positive control: the scan reads the code's strings, such as the calendar's zone."""
    assert ("releases/calendar.py", "America/New_York") in {
        (path, value) for path, _, value in _constants_in_code()
    }


def test_the_gate_takes_its_instant_from_the_calendar(tmp_path) -> None:
    """A release at 09:17 ET: a `Last-Modified` of 09:16 ET defers it, and 09:17 captures it."""
    clock = FakeClock(datetime(2026, 10, 2, 15, 0, tzinfo=UTC))
    bls = FakeBLS(clock)
    root = tmp_path / "store"
    refresh_calendar(root, clock, bls, ("Employment Situation", datetime(2026, 10, 2, 9, 17)))
    data = Artifact("ces", "https://download.bls.gov/pub/time.series/ce/ce.data.0.AllCESSeries")
    bls.serve(data, *labstat_reference_artifacts("ces"))
    serve_feed(bls, "ces", (date(2026, 10, 2), "September"))

    def ingest_at(last_modified: str) -> dict:
        bls.files[data.url].last_modified = last_modified
        run_ingest(
            settings_for(root),
            ["ces"],
            clock=clock,
            sleep=clock.sleep,
            transport=bls.transport(),
            www_transport=bls.www_transport(),
            echo=lambda line: None,
        )
        return read_ingest_ledger(str(root)).sort("recorded_at").row(-1, named=True)

    early = ingest_at("Fri, 02 Oct 2026 13:16:00 GMT")  # 09:16 EDT
    assert (early["status"], early["reason"]) == (
        "deferred",
        "not fresh: Last-Modified 2026-10-02T13:16:00+00:00 before 2026-10-02T13:17:00+00:00",
    )
    clock.next_day()
    assert ingest_at("Fri, 02 Oct 2026 13:17:00 GMT")["status"] == "captured"  # 09:17 EDT
