# nfp-vintages

Vintage data pipeline for CES, QCEW, and SAE employment data.

## Overview

Pipeline: process → build for managing real-time data vintages (acquisition
lives in `nfp_download.bls.bulk` since the A2 seam fix). Provides:
- **Processing** (`processing/`): transform raw downloads into revision-tagged parquet
- **Store builder** (`build_store.py`): merge revisions + current estimates into `data/store/`
- **Views** (`views.py`): `real_time_view()`, `final_view()`, `specific_vintage_view()`
- **Evaluation** (`evaluation.py`): `vintage_diff()`, noise multiplier construction
- **A5 / Tier 0–1 eval** (`a5.py`, `scoreboard.py`, `diagnostics.py`, `competitors/`):
  the **private** first-print scoreboard — month-type/calibration/CRPS metrics
  (`scoreboard.py`), Aruoba revision + Mincer–Zarnowitz diagnostics +
  `pooled_first_print_bias` (the §5A post-hoc offset δ) (`diagnostics.py`), and the
  competitor adapters (`competitors/naive.py` random-walk + trailing-mean floors;
  `competitors/consensus.py` `load_consensus`/`Consensus`). The §5A offset surfaces
  in `run_a5_backtest.py:cmd_score` as a `model_5a` competitor row (point + draws
  shifted by δ). Evaluation-side
  only — shippable code imports no `[removed]`; the harness tests `test_parity_golden.py` and `test_total_backtest_smoke.py` do.
- **Track B — Total assembly** (`assembly.py`, `wedge_diagnostics.py`):
  `assemble_total()` convolves the private nowcast posterior with the government
  **wedge** posterior into a Total-NFP posterior; `score_total()` scores it vs the
  Total `00` first print + consensus; `wedge_diagnostics.py` holds the wedge
  decomposition + RIF intervention-sd calibration. Spec: the government-wedge spec.
- **CLI**: `nfp-vintages` (or `python -m nfp_vintages`)

## Tech Stack

- **Language**: Python 3.12 (requires >= 3.12)
- **Dependencies**: httpx (SAE fetches), polars, typer (CLI)
- **Build**: hatchling
- **Internal deps**: `nfp-lookups` (industry, geography, revision schedules), `nfp-download` (HTTP client), `nfp-ingest` (vintage store read/write)

## Key Commands

```bash
uv run nfp-vintages snapshot --as-of 2026-01-12 [--grid-end 2026-06-12]     # hash-pinned ModelData (reads the bridge)
uv run nfp-vintages status [--as-of 2026-01-12] [--store URI]               # legacy-store coverage report
uv run nfp-vintages indicators                                              # refresh the FRED indicator store

# Run vintage tests / lint
uv run pytest packages/nfp-vintages
uv run ruff check packages/nfp-vintages
```

## Package Structure

```
src/nfp_vintages/
├── __init__.py             # Exports: real_time_view, final_view, vintage_diff
├── __main__.py             # CLI entry point (snapshot/status/indicators; update and watch removed in S0, M3)
├── calendar.py             # advance_release_calendar() — release-calendar scrape (lifted from __main__)
├── store_status.py         # compute_status()/format_status() — read-only coverage report (status)
├── views.py                # real_time_view(), final_view(), specific_vintage_view()
├── evaluation.py           # vintage_diff(), build_noise_multiplier_vector()
├── build_store.py          # Merge revisions + current → Hive-partitioned store
│   # ── A5 / Tier 0–1 evaluation layer (private first-print scoreboard) ──
├── a5.py                   # A5 first-print index / target extraction (private '05')
├── scoreboard.py           # month-type classify, interval coverage, CRPS, change_draws_k, venue
├── diagnostics.py          # OLS, first→third revision table, Aruoba + Mincer–Zarnowitz
├── competitors/
│   ├── naive.py            # RandomWalk + TrailingMean floors
│   └── consensus.py        # load_consensus() + Consensus (Track B; None-tolerant → '—')
│   # ── Track B — Total assembly (private nowcast ⊕ government wedge) ──
├── assembly.py             # assemble_total() + score_total() (vs Total first print + consensus)
├── wedge_diagnostics.py    # wedge decomposition residual + RIF intervention-sd calibration
│   # (store-rebuild infra rebuild_store.py / rebuild_gates.py — see plans 10-12)
└── processing/
    ├── __init__.py
    ├── ces_triangular.py   # CES triangular-revision CSV processing
    ├── qcew_bulk.py        # QCEW vintage processing (4 input streams)
    ├── sae_states.py       # State and Area Employment processing (disabled)
    └── combine.py          # Combine vintage files
```

Downloads (`download_ces`, `download_qcew`, `download_qcew_bulk`) moved to
`nfp_download.bls.bulk` in A2 — see nfp-download's CLAUDE.md.

## Code Style

- **Formatter**: none. The repository has no formatter step. Ruff lints at line length 100.
- **Linter**: ruff (line length 100, rules: E, W, F, I, B, C4, UP)
- Line length limit: 100 characters

## Key Patterns

- **Vintage store format**: Hive-partitioned parquet at `data/store/`, partitioned by `(source, seasonally_adjusted)`. Sources: `ces`, `qcew`, `sae`.
- **QCEW processing** (`processing/qcew_bulk.py`): four input streams: (1) total all-ownership, (2) private 2-digit NAICS, (3) government by ownership (→ sectors 91/92/93), (4) manufacturing 3-digit NAICS (→ durable 31 / nondurable 32). Employment units converted from persons to thousands.
- **CES processing** (`processing/ces_triangular.py`): parses triangular revision CSV structure from `cesvinall/`, assigns vintage dates from release schedule.
- **SAE processing** (`processing/sae_states.py`): State and Area Employment, fetched via httpx.
- **Views** (`views.py`): pure Polars operations on vintage DataFrames. `real_time_view()` returns what was known at a given date. `final_view()` returns latest available revision.
- **Evaluation** (`evaluation.py`): `vintage_diff()` computes revision magnitudes. `build_noise_multiplier_vector()` constructs empirical noise multipliers by source and revision. Uses `nfp_lookups.revision_schedules` for CES/QCEW revision specs.
- **CLI** (`__main__.py`): typer app with `snapshot` (hash-pinned ModelData, day-12), `status` (read-only legacy-store coverage + uncaptured alarm; `--store` overrides the bridge until S5) and `indicators` (FRED indicator refresh under `NFP_DATA_URI`). The entry callback loads `<NFP_BASE_DIR>/.env` via `nfp_lookups.paths.dotenv_path()`. Forward capture is the producer's (`bls-stats ingest`); the legacy rebuild (`build_store.py`, `rebuild_store.py`, `rebuild_gates.py`, the bootstrap-store script) is frozen and retires in S3/S5.
- **Total assembly seam** (`assembly.py`, Track B): the private nowcast draws are in **growth/index space**, the wedge draws are native **change-k** — `assemble_total` converts the private leg via `scoreboard.change_draws_k` (using a **first-finite** `(base_index, idx_to_level)` anchor from `nfp_ingest.model_data.levels_provenance`, to avoid the `base_index` NaN class) and resamples it to the **wedge** draw count before the element-wise add. The two MCMC fits are independent (no shared seed); pairing is positional after resample. A residual-coupling knob exists but is **default off** (point-invariant). Consumed by `scripts/run_a5_backtest.py:cmd_total`.

## Data Layout

> **Storage rule (specs/bls-stats-merge.md M10):** persistent artifacts resolve through env
> URIs, each with a local fallback; scratch goes to `tempfile`. The legacy **store** is the
> read-only bridge (`NFP_LEGACY_STORE_URI`, the `store` prefix of the legacy export);
> `release_dates.parquet`/`vintage_dates.parquet` are persistent inputs (`NFP_DATA_URI`).
> Everything else below is rebuild scratch → `tempfile`, not `data/`.

```
data/
├── store/                  # NFP_STORE_URI's default: the producer's interim store (bls-stats)
│   ├── source=ces/
│   ├── source=qcew/
│   └── source=sae/
├── downloads/              # Rebuild scratch (→ tempfile): raw fetched files
│   ├── ces/cesvinall/      # CES triangular revision CSVs
│   ├── qcew/               # QCEW bulk + revisions
│   └── releases/           # Scraped BLS schedule HTML (tempfile)
└── intermediate/           # Pipeline byproducts
    ├── ces_revisions.parquet   # rebuild scratch → tempfile
    ├── qcew_revisions.parquet  # rebuild scratch → tempfile
    ├── revisions.parquet       # rebuild scratch → tempfile
    ├── release_dates.parquet   # persistent input → NFP_DATA_URI (S3)
    └── vintage_dates.parquet   # persistent input → NFP_DATA_URI (S3)
```

## Test Mapping

Tests live in `src/nfp_vintages/tests/` within this package:
- `test_vintages.py` — vintage view & evaluation tests
- `test_parity_golden.py` — A3 posterior-parity spot check, moved from [removed] in the repo split (opt-in `NFP_A3_PARITY=1` + `NFP_LEGACY_STORE_URI` at the export's `store-prev`; frozen pre-rebuild; `slow` + `real_store`; manifest in `src/nfp_vintages/tests/golden/`)
- `test_total_backtest_smoke.py` — government-wedge fit convergence on the real store (`slow` + `real_store`; imports `[removed].wedge`)
- (download transport tests moved to `packages/nfp-download/src/nfp_download/tests/bls/test_bulk_network.py`)
- `test_cli_commands.py` — the S0 command set
- `test_store_safety_net.py` — V3's consumer-side isolation self-test
