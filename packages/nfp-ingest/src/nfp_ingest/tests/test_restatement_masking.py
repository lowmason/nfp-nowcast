"""Benchmark restatements (``benchmark_revision >= 1``) in ``transform_to_panel``.

The rebuilt store keeps one ``(revision=2, benchmark_revision=1)`` row per annual-
benchmark generation of each ref month (``ces_builder._diagonals``), each dated by
its own benchmark release. A restatement cohort is therefore not a time series: one
month can hold several generations, so differencing it by ``ref_date`` mixes
between-generation gaps with month-on-month changes. The panel contract:

- **Censored** (``as_of_ref`` set): restatements are masked before growth (model spec
  §7.2). The selection fallback can never pick one, so the store's first ref month
  (whose prints have no growth) drops out, and a month with no real-time print is a
  hole the validator rejects instead of one a restatement silently fills.
- **Uncensored**: each month keeps its latest restatement as a level-only row
  (``growth`` null, ``revision_number=-1``, ``is_final``). Truth-side levels and the
  model calendar are unchanged, and no cross-generation "growth" is emitted.

Every test builds a local ``tmp_path`` store, never the live store.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import numpy as np
import polars as pl
import pytest
from nfp_ingest.model_data import panel_to_model_data
from nfp_ingest.vintage_store import read_vintage_store, transform_to_panel
from nfp_lookups.schemas import VINTAGE_STORE_SCHEMA

_SERIES = {
    "geographic_type": "national",
    "geographic_code": "00",
    "ownership": "private",
    "industry_type": "total",
    "industry_code": "05",
    "size_class_type": None,
    "size_class_code": None,
    "source": "ces",
    "seasonally_adjusted": True,
}

# Six months starting at the store's first ref month; each has three real-time
# prints and two benchmark generations, like the rebuilt store's 2017 history.
_MONTHS = [date(2017, m, 12) for m in range(1, 7)]
_GEN_2018 = date(2018, 2, 2)  # release carrying the 2017 annual benchmark
_GEN_2019 = date(2019, 2, 1)  # release carrying the 2018 annual benchmark
_RESTATEMENT_OFFSET = {_GEN_2018: -300.0, _GEN_2019: 250.0}

# A horizon at which every print and both generations are knowable.
_AS_OF = date(2019, 5, 12)


def _print_level(i: int, revision: int) -> float:
    return 120_000.0 + 100.0 * i + 5.0 * revision


def _restated_level(i: int, generation: date) -> float:
    return 120_000.0 + 100.0 * i + _RESTATEMENT_OFFSET[generation]


def _rows() -> list[dict]:
    rows: list[dict] = []
    for i, ref in enumerate(_MONTHS):
        for revision in range(3):
            rows.append({
                **_SERIES,
                "ref_date": ref,
                "vintage_date": date(2017, ref.month + revision + 1, 6),
                "revision": revision,
                "benchmark_revision": 0,
                "employment": _print_level(i, revision),
            })
        for generation in (_GEN_2018, _GEN_2019):
            rows.append({
                **_SERIES,
                "ref_date": ref,
                "vintage_date": generation,
                "revision": 2,
                "benchmark_revision": 1,
                "employment": _restated_level(i, generation),
            })
    return rows


def _write_store(rows: list[dict], store: Path) -> Path:
    """One parquet file per partition, rows in the given order."""
    df = pl.DataFrame(rows, schema=VINTAGE_STORE_SCHEMA)
    pdir = store / "source=ces" / "seasonally_adjusted=true"
    pdir.mkdir(parents=True)
    df.drop("source", "seasonally_adjusted").write_parquet(pdir / "data.parquet")
    return store


def _panel(store: Path, *, as_of_ref: date | None = None) -> pl.DataFrame:
    panel = transform_to_panel(read_vintage_store(store), as_of_ref=as_of_ref)
    return panel.sort(panel.columns)


def _without_restatements() -> list[dict]:
    return [r for r in _rows() if r["benchmark_revision"] == 0]


def test_censored_panel_ignores_restatements(tmp_path):
    """Restatements have no influence on a censored panel (model spec §7.2)."""
    with_restatements = _panel(_write_store(_rows(), tmp_path / "a"), as_of_ref=_AS_OF)
    prints_only = _panel(
        _write_store(_without_restatements(), tmp_path / "b"), as_of_ref=_AS_OF
    )

    assert with_restatements.equals(prints_only)
    assert with_restatements.filter(pl.col("revision_number") == -1).is_empty()
    # The first month's prints have no growth, and no restatement stands in for them.
    assert with_restatements["period"].min() == _MONTHS[1]


def test_censored_hole_is_not_filled_by_a_restatement(tmp_path):
    """A month with no real-time print is a gap the validator rejects (fail fast)."""
    hole = _MONTHS[3]
    rows = [
        r for r in _rows()
        if not (r["ref_date"] == hole and r["benchmark_revision"] == 0)
    ]
    store = _write_store(rows, tmp_path)

    with pytest.raises(ValueError, match="ref_date gap"):
        transform_to_panel(read_vintage_store(store), as_of_ref=_AS_OF)


def test_uncensored_restatements_are_level_only(tmp_path):
    """Each month keeps its latest restatement: its level, never a growth value."""
    panel = _panel(_write_store(_rows(), tmp_path))

    restated = panel.filter(pl.col("revision_number") == -1).sort("period")
    assert restated["period"].to_list() == _MONTHS  # first month included
    assert restated["growth"].null_count() == restated.height
    assert restated["employment_level"].to_list() == [
        _restated_level(i, _GEN_2019) for i in range(len(_MONTHS))
    ]
    assert restated["vintage_date"].to_list() == [_GEN_2019] * len(_MONTHS)
    assert restated["is_final"].all()


def test_uncensored_print_growth_unaffected_by_restatements(tmp_path):
    """Real-time cohort growth is identical with or without restatements stored."""
    with_restatements = _panel(_write_store(_rows(), tmp_path / "a"))
    prints_only = _panel(_write_store(_without_restatements(), tmp_path / "b"))

    assert with_restatements.filter(pl.col("revision_number") != -1).equals(prints_only)


@pytest.mark.parametrize("as_of_ref", [None, _AS_OF], ids=["uncensored", "censored"])
def test_panel_does_not_depend_on_storage_order(tmp_path, as_of_ref):
    """Same-month generations tie in every sort; their stored order must not matter."""
    forward = _panel(_write_store(_rows(), tmp_path / "fwd"), as_of_ref=as_of_ref)
    backward = _panel(_write_store(_rows()[::-1], tmp_path / "bwd"), as_of_ref=as_of_ref)

    assert forward.equals(backward)


def test_truth_side_keeps_calendar_and_restated_levels(tmp_path):
    """Uncensored model data: the first month stays on the calendar with its
    restated level, while CES growth comes only from the real-time prints."""
    panel = transform_to_panel(read_vintage_store(_write_store(_rows(), tmp_path / "s")))

    md = panel_to_model_data(panel, industry_code="05", indicators_dir=tmp_path)

    assert md["dates"][0] == _MONTHS[0]
    assert md["levels"]["ces_sa_level"][0] == _restated_level(0, _GEN_2019)
    assert np.isnan(md["g_ces_sa"][0])
    third_print_growth = np.log(_print_level(1, 2)) - np.log(_print_level(0, 2))
    assert md["g_ces_sa"][1] == pytest.approx(third_print_growth)
