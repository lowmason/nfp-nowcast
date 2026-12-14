# nfp-ingest

Data ingestion, vintage store management, panel construction, and compositing.

## Overview

Transforms raw downloaded data into analysis-ready panels. Provides:
- **Vintage store** (`vintage_store.py`): Hive-partitioned parquet read/write with rank-based horizon censoring. `store_path` accepts a local `Path` or an `s3://` `UPath`; a reader's default (`None`) is the read-only legacy store bridge, resolved at call time by `nfp_lookups.paths.legacy_store_path()` from `NFP_LEGACY_STORE_URI`, and a writer refuses `None`. Polars I/O passes `storage_options_for(store_path)` and `mkdir` is guarded by `is_remote()`. The write half is frozen with the legacy store and retires in S5.
- **Panel construction** (`panel.py`): `build_panel()` assembles CES + QCEW into a unified panel
- **CES/QCEW ingestion** (`ces_national.py`, `ces_state.py`, `qcew.py`): source-specific transformers
- **Indicator store** (`indicators.py`): download + read cyclical indicator parquets under `INDICATORS_DIR` (S3 via `NFP_DATA_URI`); reads/writes thread `storage_options_for` + an `is_remote` mkdir guard (plans/15)
- **Model data** (`model_data.py`): `build_model_data(as_of=D)` — the single entry point answering "what was knowable on D" (A2). Layer-1 `build_panel(as_of_ref=D)` + layer-2 extraction (best-available CES selection with vintage remap, QCEW noise multipliers incl. post-COVID boundary inflation, cyclical pub-lag masking). Knobs in `ModelDataConfig` (defaults frozen from the reference settings). No plotting concerns, no acquisition imports.
- **Snapshots** (`snapshots.py`): hash-pinned ModelData artifacts (`.npz` arrays + embedded JSON meta) under `NFP_SNAPSHOTS_URI` (S3) or `data/snapshots/`. `content_hash` is over array bytes + canonical meta — never npz file bytes (zip timestamps). `nfp-vintages snapshot --as-of D [--grid-end E]` writes them. Schema v4 (2026-12-13) holds CES, QCEW and cyclical-indicator arrays only. The ingest → model contract is tested on both sides: `tests/test_snapshot_model_contract.py` here (live, against the pinned model) and a frozen fixture in [removed] that `scripts/export_snapshot_fixture.py` regenerates.
- **Release dates** (`release_dates/`): config and vintage date builder
- **First-print target** (`first_print.py`, A5): `first_print_changes(industry_code=…)`
  — the within-release headline MoM change BLS announces, an additive read over store
  levels (private `'05'` for Track A; `'00'` for the Total target). Keyword-only after
  `store_path`. Touches no A1/A2 pinned path.
- **Wedge data** (`wedge_data.py`, Track B): `wedge_first_print_changes()` (the
  `00 − 05` first-print join, same-vintage guard), `build_wedge_model_data(as_of,
  target_month)` (the wedge ModelData dict + announcement-date lookahead guard via
  `nfp_lookups.government.get_known_interventions_as_of`), and `read_government_signal`
  (diagnostic reader). Feeds the standalone `[removed].wedge` model (`packages/[removed]`); **not** part of
  the A2 `build_model_data` firewall. Spec: the government-wedge spec.

## Tech Stack

- **Language**: Python 3.12 (requires >= 3.12)
- **Dependencies**: numpy, polars
- **Build**: hatchling
- **Internal deps**: `nfp-lookups` (schemas, industry, geography, revision schedules, cyclical-indicator config), `nfp-download` (BLS/FRED clients)

## Key Commands

```bash
# Run ingest tests
pytest src/nfp_ingest/tests/

# Lint
ruff check src/nfp_ingest/
```

## Package Structure

```
src/nfp_ingest/
├── __init__.py
├── base.py                 # validate_panel(), empty_panel() — uses schemas from nfp_lookups
├── vintage_store.py        # read/write vintage store, transform_to_panel(), rank-based censoring
├── qcew_acquire.py         # acquire_qcew_levels()/acquire_qcew_size_native() — CEW API slices (was private in nfp-vintages)
├── capture.py              # capture_ces_print()/capture_qcew_quarter() — legacy forward capture (its consumer `update` caller was removed in S0; retires in S5)
├── ces_national.py         # CES national-level ingestion
├── ces_state.py            # CES state-level ingestion
├── qcew.py                 # QCEW ingestion (4 input streams, industry hierarchy)
├── indicators.py           # download_indicators(), read_indicator() — FRED cyclical indicators
├── panel.py                # build_panel(), save_panel(), load_panel()
├── first_print.py          # first_print_changes() — within-release headline target (A5)
├── wedge_data.py           # wedge_first_print_changes() + build_wedge_model_data() (Track B)
├── aggregate.py            # Geographic aggregation (FIPS → division → region)
├── tagger.py               # Tag estimates with source/vintage metadata
├── releases.py             # Release management, combine_estimates()
└── release_dates/
    ├── __init__.py
    ├── config.py            # Release date path config (VINTAGE_DATES_PATH, etc.)
    └── vintage_dates.py     # build_vintage_dates() from release_dates.parquet
```

## Code Style

- **Formatter**: none. The repository has no formatter step. Ruff lints at line length 100.
- **Linter**: ruff (line length 100, rules: E, W, F, I, B, C4, UP)
- Line length limit: 100 characters

## Key Patterns

- **Rank-based horizon censoring** (`vintage_store.py`): `transform_to_panel(lf, as_of_ref=D)` applies two-layer censoring: (1) `vintage_date <= D` + `ref_date < D` filtering prevents lookahead; (2) rank-based selection picks the correct revision per recency rank. CES uses `_select_ces_at_horizon` (rank 1→rev-0, rank 2→rev-1, rank 3+→rev-2 with `benchmark_revision=0`). QCEW uses `_select_qcew_at_horizon` with quarter-dependent revision rules. `_validate_censored_selection` runs fail-fast checks before data reaches the sampler. Growth is computed *before* rank selection to preserve per-vintage measurement error semantics. **Benchmark restatements** (`benchmark_revision >= 1`, one per benchmark generation per month) get **no growth**: censored panels mask them before growth (model spec §7.2, so the fallback can never select one and the store's first month 2017-01 drops out); uncensored panels keep each month's latest one as a level-only `revision_number=-1` row (`growth` null), which is what `_emp_level_series`/`ces_sa_level` read.
- **Store identity** (`vintage_store.STORE_IDENTITY` + `with_store_identity()`): the ONE key for the append anti-join, compaction dedup, `capture._detect_corrected_levels` and the ALFRED dry-run — the 10 key columns plus `vintage_date` for `benchmark_revision >= 1` rows, because the store keeps one `(2,1)` row per benchmark generation (`ces_builder._diagonals`). Never re-declare a local key. Compaction keeps read order (it never reorders stored rows); panels do not depend on that order, since restatements carry no growth.
- **Panel schema validation**: `validate_panel()` enforces the schema from `nfp_lookups.schemas`. All panel DataFrames must pass validation before use.

## Test Mapping

Tests live in `src/nfp_ingest/tests/` within this package:
- `test_ingest.py` — panel validation & schema tests
- `test_new_ingest.py` — new ingest module tests
- `test_release_dates.py` — release date parsing/scraping tests
- `test_vintage_store.py` — vintage store + rank-based censoring + validation guards
- `test_restatement_masking.py` — benchmark restatements: masked from censored panels, level-only in uncensored, storage-order independent
- `test_store_coverage.py` — store data-integrity + CES censored diagonal invariant
- `test_golden_masters.py` — A1 golden masters: censored panels vs frozen-reference fixtures in `s3://…/golden/a1/` (manifest in `src/nfp_ingest/tests/golden/`); self-skips without store env
- `test_model_data_golden.py` — A2 golden masters: `build_model_data` arrays/frames vs frozen-reference `panel_to_model_data` outputs in `s3://…/golden/a2/`; self-skips without store env + local indicators
- `test_snapshots.py` — snapshot content hash (deterministic, order-insensitive, corruption-detecting), round-trip, and build-twice hash stability
- `test_snapshot_model_contract.py` — live ingest → model snapshot contract: `collect_snapshot` output through the workspace `[removed].from_snapshot` (a test-only `[removed]` import); its synthetic ModelData builders come from the module `[removed].synthetic`
- `test_indicators_fred.py` — FRED indicator fetch and merge tests
- `test_qcew_hierarchy.py` — QCEW hierarchy tests (need `nfp_ingest`)
- `test_cyclical_indicators.py` — NOT yet ported: depends on `nfp_models.panel_adapter`; comes over when knowability logic moves into the data layer (Phase A2)
- `test_fred.py` — lives in `packages/nfp-download/src/nfp_download/tests/` (imports only `nfp_download.fred`)
