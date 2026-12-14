"""A1 golden-master tests: reproduce the frozen reference panels exactly.

The fixtures were generated from the frozen earlier repository (the reference) by a script
that has since been removed. They lived in the legacy store export's ``golden/a1/``
(``NFP_GOLDEN_URI``; specs/bls-stats-merge.md M12). That export is lost, so the tests skip
now, and only the manifest is committed. The data
layer here must reproduce every censored panel value-identically; one horizon is
pinned as an expected failure. See plan 3 (golden masters).
"""

import json
import os
from datetime import date
from pathlib import Path

import polars as pl
import pytest
from nfp_ingest.panel import build_panel
from nfp_lookups.paths import output_root, storage_options_for

MANIFEST = json.loads(
    (Path(__file__).parent / "golden" / "a1_manifest.json").read_text()
)
START_YEAR = MANIFEST["provenance"]["start_year"]
END_YEAR = MANIFEST["provenance"]["end_year"]
GOLDEN_URI = os.environ.get("NFP_GOLDEN_URI")


def _golden_root():
    """The A1 golden fixtures (``NFP_GOLDEN_URI``: the export's ``golden/a1``), or None."""
    return output_root(GOLDEN_URI) if GOLDEN_URI else None


def _golden_available() -> bool:
    try:
        root = _golden_root()
        return (
            root is not None
            and (root / "a1_manifest.json").exists()
            and bool(os.environ.get("NFP_LEGACY_STORE_URI"))
        )
    except Exception:  # unreadable fixtures → skip
        return False


pytestmark = [
    pytest.mark.skipif(
        not _golden_available(),
        reason="golden fixtures unavailable (need NFP_GOLDEN_URI and NFP_LEGACY_STORE_URI)",
    ),
    pytest.mark.real_store,  # reads the golden export + the bridge; exempt from isolation
]


def _read_fixture(fname: str) -> pl.DataFrame:
    root = _golden_root()
    return pl.read_parquet(str(root / fname), storage_options=storage_options_for(root))


_PANELS = {
    n: m for n, m in MANIFEST["fixtures"].items() if m["kind"] == "censored_panel"
}


@pytest.mark.parametrize("fname", sorted(_PANELS))
def test_censored_panel_matches_master(fname):
    meta = _PANELS[fname]
    as_of = date.fromisoformat(meta["as_of_ref"])

    fixture = _read_fixture(fname)
    assert fixture.height == meta["rows"], "fixture corrupted in transport"
    assert fixture.columns == meta["columns"]

    panel = build_panel(
        start_year=START_YEAR, end_year=END_YEAR, as_of_ref=as_of
    )
    assert panel.columns == fixture.columns
    assert panel.height == fixture.height, (
        f"as_of={as_of}: {panel.height} rows vs master {fixture.height}"
    )
    cols = panel.columns
    assert panel.sort(cols).equals(fixture.sort(cols)), (
        f"as_of={as_of}: values diverge from golden master"
    )


@pytest.mark.parametrize("case", MANIFEST["expected_failures"])
def test_unbuildable_horizon_raises(case):
    """Negative master: shutdown-gapped horizons must fail fast, not build."""
    as_of = date.fromisoformat(case["as_of_ref"])
    with pytest.raises(ValueError, match=case["error_contains"]):
        build_panel(
            start_year=START_YEAR, end_year=END_YEAR, as_of_ref=as_of
        )
