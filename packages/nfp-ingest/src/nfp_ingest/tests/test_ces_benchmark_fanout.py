"""Regression: the CES per-benchmark ``(2,1)`` fan-out must survive incremental writes.

``ces_builder._diagonals`` emits one ``(revision=2, benchmark_revision=1)`` row per
distinct annual-benchmark generation of each ref month, each stamped with its own
benchmark-release ``vintage_date``. The store's incremental-maintenance identity
(the append anti-join, the compaction dedup, the corrected-level join) must keep
those generations distinct, otherwise the first CES capture after a bootstrap
(live print or ALFRED frontier patch) collapses every month to its earliest
benchmark basis.

The collapse is not merely a store-integrity loss: the uncensored panel keeps each
month's latest restatement as its level-only benchmark row, so a collapse would
silently regress every month to its first benchmark level. A frontier capture must
therefore leave historical panels (censored and uncensored) unchanged.

Every test writes to a local ``tmp_path`` store only — never the live store.
"""

from __future__ import annotations

from datetime import date, timedelta

import polars as pl
from nfp_ingest.capture import _detect_corrected_levels, capture_ces_alfred_window
from nfp_ingest.ces_builder import build_ces_panel
from nfp_ingest.panel import build_panel
from nfp_ingest.vintage_store import (
    append_to_vintage_store,
    compact_partition,
    read_vintage_store,
)
from nfp_lookups.revision_schedules import get_ces_vintage_date
from nfp_lookups.schemas import VINTAGE_STORE_SCHEMA

_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
           "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")

# Release rows: every 2017 release, then the January-data releases that carried
# the 2017, 2018 and 2019 annual benchmarks (published Feb 2018/2019/2020).
_VINTAGES = [(2017, m) for m in range(1, 13)] + [(2018, 1), (2019, 1), (2020, 1)]

# Ref-month column → value per release row. Each month: three real-time prints,
# then one restatement per benchmark. 2017-03's 2018 benchmark leaves it unchanged,
# so the builder emits only two (2,1) generations for it (eight in total).
_CELLS: dict[tuple[int, int], list[float | None]] = {
    (2017, 1): [100.0, 101.0, 102.0] + [None] * 9 + [103.0, 104.0, 105.0],
    (2017, 2): [None, 200.0, 201.0, 202.0] + [None] * 8 + [203.0, 204.0, 205.0],
    (2017, 3): [None, None, 300.0, 301.0, 302.0] + [None] * 7 + [303.0, 303.0, 306.0],
}

# The partition every fixture row lands in (tri_000000_NSA → total nonfarm, NSA).
_SA = False

# A horizon at which all three benchmark generations are already published.
_HISTORICAL_AS_OF = date(2020, 5, 12)


def _bench_vintage(year: int) -> date:
    """Release date of the January-``year`` first print (carries the ``year-1`` benchmark)."""
    return get_ces_vintage_date(date(year, 1, 12), 0)


def _build_fanout(tmp_path, *, as_of: date = date(2026, 1, 1)) -> pl.DataFrame:
    """Store rows from the real CES builder for the synthetic triangle above."""
    tri_dir = tmp_path / "cesvinall"
    tri_dir.mkdir(exist_ok=True)
    data: dict[str, list] = {
        "year": [y for y, _ in _VINTAGES],
        "month": [m for _, m in _VINTAGES],
    }
    for (ry, rm), column in _CELLS.items():
        data[f"{_MONTHS[rm - 1]}_{ry % 100:02d}"] = column
    pl.DataFrame(data).write_csv(tri_dir / "tri_000000_NSA.csv")
    return build_ces_panel(tri_dir, as_of=as_of)


def _benchmark_rows(df: pl.DataFrame) -> set[tuple]:
    """The (ref_date, vintage_date, employment) identity of every (2,1) row."""
    return set(
        df.filter((pl.col("revision") == 2) & (pl.col("benchmark_revision") == 1))
        .select("ref_date", "vintage_date", "employment")
        .iter_rows()
    )


def _stored(store_path) -> pl.DataFrame:
    return read_vintage_store(
        store_path, source="ces", seasonally_adjusted=_SA
    ).collect()


def _frontier_row(**_kw) -> pl.DataFrame:
    """An ALFRED-style frontier print for the same series, far past the fixture history."""
    return pl.DataFrame(
        [
            {
                "geographic_type": "national",
                "geographic_code": "00",
                "ownership": "total",
                "industry_type": "total",
                "industry_code": "00",
                "ref_date": date(2026, 2, 12),
                "vintage_date": date(2026, 3, 6),
                "revision": 0,
                "benchmark_revision": 0,
                "employment": 158_000.0,
                "size_class_type": None,
                "size_class_code": None,
                "source": "ces",
                "seasonally_adjusted": _SA,
            }
        ]
    ).cast(VINTAGE_STORE_SCHEMA)


def _capture_frontier(store_path, **kw):
    return capture_ces_alfred_window(
        through=date(2026, 6, 28),
        store_path=store_path,
        api_key="x",
        builder=_frontier_row,
        calendar=pl.DataFrame(),
        **kw,
    )


def _historical_panel(store_path, *, censored: bool) -> pl.DataFrame:
    """The 2017 panel: A1-shaped censored at a fixed horizon, or uncensored."""
    panel = build_panel(
        store_path=store_path,
        start_year=2017,
        end_year=2017,
        as_of_ref=_HISTORICAL_AS_OF if censored else None,
    )
    return panel.sort(panel.columns)


def test_fixture_has_a_multi_generation_fanout(tmp_path):
    """Guard the fixture itself: eight (2,1) rows, three of them for 2017-01."""
    fanout = _build_fanout(tmp_path)
    assert len(_benchmark_rows(fanout)) == 8
    jan = {r for r in _benchmark_rows(fanout) if r[0] == date(2017, 1, 12)}
    assert jan == {
        (date(2017, 1, 12), _bench_vintage(2018), 103.0),
        (date(2017, 1, 12), _bench_vintage(2019), 104.0),
        (date(2017, 1, 12), _bench_vintage(2020), 105.0),
    }


def test_compaction_keeps_every_benchmark_generation(tmp_path):
    """Two fragments (bootstrap + a frontier append) compact without losing a generation."""
    fanout = _build_fanout(tmp_path)
    store = tmp_path / "store"
    pdir = store / "source=ces" / "seasonally_adjusted=false"
    pdir.mkdir(parents=True)
    fanout.drop("source", "seasonally_adjusted").write_parquet(pdir / "bootstrap.parquet")
    _frontier_row().drop("source", "seasonally_adjusted").write_parquet(pdir / "frontier.parquet")

    compact_partition(store, "ces", _SA)

    assert [f.name for f in pdir.glob("*.parquet")] == ["compacted.parquet"]
    stored = _stored(store)
    assert _benchmark_rows(stored) == _benchmark_rows(fanout)
    assert stored.height == fanout.height + 1


def test_append_adds_a_new_benchmark_generation(tmp_path):
    """A later build that publishes one more benchmark appends exactly that generation."""
    before_2020_benchmark = _build_fanout(
        tmp_path, as_of=_bench_vintage(2020) - timedelta(days=1)
    )
    latest = _build_fanout(tmp_path)
    new_generation = _benchmark_rows(latest) - _benchmark_rows(before_2020_benchmark)
    assert {r[1] for r in new_generation} == {_bench_vintage(2020)}

    store = tmp_path / "store"
    assert append_to_vintage_store(before_2020_benchmark, store) == before_2020_benchmark.height
    assert append_to_vintage_store(latest, store) == len(new_generation)
    assert _benchmark_rows(_stored(store)) == _benchmark_rows(latest)
    # Idempotent: nothing further to append.
    assert append_to_vintage_store(latest, store) == 0


def test_corrected_levels_compare_within_a_generation(tmp_path):
    """Re-sending a stored generation, or a brand-new one, is not a level correction."""
    store = tmp_path / "store"
    fanout = _build_fanout(tmp_path)
    append_to_vintage_store(fanout, store)

    jan_2019_generation = fanout.filter(
        (pl.col("ref_date") == date(2017, 1, 12))
        & (pl.col("benchmark_revision") == 1)
        & (pl.col("vintage_date") == _bench_vintage(2019))
    )
    assert jan_2019_generation.height == 1
    unchanged = _detect_corrected_levels(
        jan_2019_generation, store, source="ces", seasonally_adjusted=_SA
    )
    assert unchanged == []

    new_generation = jan_2019_generation.with_columns(
        vintage_date=pl.lit(_bench_vintage(2021)), employment=pl.lit(107.0)
    )
    assert _detect_corrected_levels(
        new_generation, store, source="ces", seasonally_adjusted=_SA
    ) == []


def test_frontier_capture_preserves_the_benchmark_fanout(tmp_path):
    """The ALFRED patch appends one unrelated print; its compaction must not collapse (2,1)."""
    store = tmp_path / "store"
    fanout = _build_fanout(tmp_path)
    append_to_vintage_store(fanout, store)

    res = _capture_frontier(store)

    assert res.appended == 1
    assert res.corrected == []
    assert _benchmark_rows(_stored(store)) == _benchmark_rows(fanout)


def test_frontier_capture_leaves_historical_panels_unchanged(tmp_path):
    """Panels that predate the capture must not move (the A1 golden invariant).

    Censored panels mask restatements, so the uncensored panel is the one that
    would expose a collapsed fan-out: its 2017-01 benchmark row carries the latest
    generation's level (105.0), which a collapse would regress to the first (103.0).
    """
    store = tmp_path / "store"
    append_to_vintage_store(_build_fanout(tmp_path), store)
    before = {c: _historical_panel(store, censored=c) for c in (True, False)}
    jan = before[False].filter(
        (pl.col("period") == date(2017, 1, 12)) & (pl.col("revision_number") == -1)
    )
    assert jan["employment_level"].to_list() == [105.0]

    _capture_frontier(store)

    for censored, panel in before.items():
        assert _historical_panel(store, censored=censored).equals(panel)


def test_dry_run_counts_what_a_real_run_appends(tmp_path):
    """The dry-run anti-join uses the same identity as the append it previews."""

    def _mixed_batch(**_kw) -> pl.DataFrame:
        fanout = _build_fanout(tmp_path)
        next_generation = fanout.filter(
            (pl.col("ref_date") == date(2017, 1, 12)) & (pl.col("benchmark_revision") == 1)
        ).head(1).with_columns(
            vintage_date=pl.lit(_bench_vintage(2021)), employment=pl.lit(107.0)
        )
        return pl.concat([fanout, next_generation, _frontier_row()])

    store = tmp_path / "store"
    append_to_vintage_store(_build_fanout(tmp_path), store)

    kw = {"through": date(2026, 6, 28), "store_path": store, "api_key": "x",
          "builder": _mixed_batch, "calendar": pl.DataFrame()}
    preview = capture_ces_alfred_window(dry_run=True, **kw)
    real = capture_ces_alfred_window(**kw)

    assert preview.would_append == real.appended == 2
