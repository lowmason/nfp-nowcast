"""Offline tests of the fixture-capture script's bd.series selection (Req 6's fixture)."""

import importlib.util
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).with_name("capture_fixtures.py")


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
def capture():
    return _load()


def test_bd_series_selection_keeps_one_row_per_state_and_size_class(capture) -> None:
    header = b"series_id   \tseasonal\tstate_code\tsizeclass_code\tseries_title\r\n"
    rows = [
        b"BDS0000000000000000110001LQ5\tS\t00\t00\tnational, all sizes\r\n",
        b"BDS0000000000000000110101LQ5\tS\t00\t00\tnational, all sizes again\r\n",
        b"BDS0000000000000000110101LQ5\tS\t00\t01\tnational, firm size 1\r\n",
        b"BDS0000006000000000110001LQ5\tS\t06\t00\tCalifornia, all sizes\r\n",
    ]
    selected = capture.select_bd_series_rows(header + b"".join(rows))
    assert selected == header + rows[0] + rows[2] + rows[3]  # bytes kept, CRLF included


def test_bd_series_selection_needs_the_layout_columns(capture) -> None:
    with pytest.raises(ValueError, match="state_code"):
        capture.select_bd_series_rows(b"series_id\tseasonal\r\nBDS0\tS\r\n")


def test_naming_no_target_captures_all_four(capture) -> None:
    assert capture.parse_targets([]) == ["feeds", "calendar", "labstat", "bd-series"]
    assert capture.parse_targets(["bd-series"]) == ["bd-series"]


def test_the_calendar_target_captures_the_nine_calendar_sources(capture) -> None:
    """Merge stage S1.3b: every source of `calendar build|refresh`, and no retired lapse page."""
    from bls_stats.capture.artifacts import calendar_artifacts

    targets = capture.calendar_fixture_targets()
    urls = [url for _, url in targets]
    sources = {a.url for mode in ("build", "refresh") for a in calendar_artifacts(mode)}
    assert len(targets) == 9 and set(urls) == sources
    assert len({name for name, _ in targets}) == 9
    assert not any("lapse" in url or "updated_release_schedule" in url for url in urls)
