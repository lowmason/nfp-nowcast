# nfp-nowcast — Architecture Sketch

## Purpose

Bayesian state-space **nowcasting of US nonfarm payrolls (NFP)** from real-time data vintages. It fuses CES survey prints, QCEW administrative anchors, and cyclical indicators (jobless claims, JOLTS openings) under strict **as-of censoring**, so every backtest sees only what was knowable on a given day. This repository is a public uv monorepo. The new nowcast package, `packages/nfp-nowcast`, is a stub today. The roadmap `specs/nfp-nowcast-roadmap.md` builds it, and the design is `specs/nfp-nowcast-methodology.md`. The other packages are snapshot imports with no history, kept for possible use: code counts as built only where a stage spec adopts it. The imported data layer was ported from a frozen reference (a separate earlier repository), and the imported model layer (`packages/[removed]`) is a JAX rewrite gated against that reference for **port-fidelity**. The reference is a work-in-progress, not validated truth — **parity is a fidelity floor, not a correctness certificate**; correctness is validated against external ground truth (published BLS / ALFRED real-time vintages), see `specs/completed/0-port_and_staged_plan.md`. Phases A0–A4 passed; A5 (real competitors: consensus + naive floors) is in progress. The repository also holds the BLS producer, `packages/bls-stats`, which the `nfp-*` packages consume through `specs/bls-stats-merge.md`'s staged roadmap.

## Languages & frameworks

- **Python 3.12** throughout (`requires-python >=3.12`).
- **Data layer:** Polars (DataFrames/lazy I/O), NumPy, `universal-pathlib` + `s3fs` (local/S3 transparency), `deltalake` + `boto3` (the producer's Delta store and S3 probe), `curl-cffi` + `httpx[http2]` + BeautifulSoup/lxml (BLS/FRED fetching & scraping), Typer (CLI).
- **Model layer:** `[removed]`, a workspace package — JAX + NumPyro (NUTS; `vmap` batching). Importing `[removed]` globally enables float64 (parity is defined in double precision). (An early plan floated dynamax/Kalman marginalization; it was never pursued and isn't in the path — the AR(1) latent is a hand-rolled `jax.lax.scan`.)
- **Tooling:** `uv` (workspace + lockfile), pytest (+cov), ruff, black, mypy (soft).

## Repository = a `uv` workspace of 7 packages

A **virtual workspace root** (`nfp-nowcast-workspace`, not itself installable) with `members = ["packages/*"]`. The graph is **layered** (`specs/bls-stats-merge.md` M1): `bls-stats` produces; `nfp-ingest` and `nfp-vintages` consume; `nfp-lookups` holds consumer reference data. Until stage S5 the consumer keeps its original chain (`nfp-lookups → nfp-download → nfp-ingest → nfp-vintages`) and reads the frozen legacy store through a read-only bridge. `[removed]` is a workspace package that imports **no** `nfp_*` package. `nfp-nowcast` is the new, empty nowcast package.

```
bls-stats                                            (producer; imports no nfp_*)
nfp-lookups  →  nfp-download  →  nfp-ingest  →  nfp-vintages      (consumer until S5)
                                     ⇣ (arrays/snapshots only — NO import)
                                 [removed]   (workspace package; jax / numpyro / numpy only)

nfp-nowcast                                          (the new nowcast; a stub today)
```

| Package | Role | Key modules |
|---|---|---|
| **bls-stats** | Producer: BLS capture into a Delta store (`NFP_STORE_URI`), release calendar, `bls-stats` CLI; seed path and CES-coded layer from S3–S4. | `cli`, `pipeline`, `registry`, `core/` (`config`, `http`, `impersonate`, `fred`, `alfred`), `capture/` (`layout`, `archive`, `ledger`, `artifacts`, `check`, `sweep`, `calendar`, `ingest`), `native/` (`tags`, `labstat`, `qcew`, `parse`), `findings/` (`rules`, `ledger`), `reference/`, `engines/`, `releases/` (`calendar`, `ics`, `feeds`, `profiles`), `storage/` (`delta`, `reads`, `doctor`), `vintage/ledger` |
| **nfp-lookups** | Consumer reference data; imports no other `nfp_*`. **Canonical paths** (`NFP_BASE_DIR`, the bridge `NFP_LEGACY_STORE_URI`). | `paths`, `schemas`, `government`, `size_classes` (BLS tables retire in S5) |
| **nfp-download** | HTTP fetching/scraping; dissolves into `bls-stats` by S5. | `bls/`, `fred`, `alfred`, `client`, `release_dates/` |
| **nfp-ingest** | Legacy-store reader, as-of censoring, panel/growth construction, indicators, and the **knowability + snapshot boundary**. | `vintage_store`, `panel`, `model_data` (`build_model_data(as_of=D)`), `snapshots`, `compositing`, `indicators` |
| **nfp-vintages** | Evaluation and the `nfp-vintages` CLI; the frozen legacy rebuild tooling until S3/S5. | `__main__` (Typer app), `store_status`, `scoreboard`, `diagnostics`, `competitors/`, `assembly`, `views` |
| **[removed]** | JAX/NumPyro inference: ModelData arrays in → posterior out. Never sees a `vintage_date`. | `model`, `sampling` (`fit_model`), `batch` (`fit_model_batch`), `nowcast`, `parity`, `data`, `config` |

## Entry points

- **CLI: `bls-stats`** → `bls_stats.cli:app` — the producer: `sweep`, `ingest`, `backfill`, `calendar build|refresh|show`, `gaps`, `store info|maintain|query`, `findings list|ack`, `doctor`.
- **CLI: `nfp-vintages`** → `nfp_vintages.__main__:app` — the consumer: `snapshot` (hash-pinned ModelData), `status` (legacy-store coverage), `indicators` (FRED refresh). `update` and `watch` were removed in S0 (M3).
- **CLI: `nfp-nowcast`** → `nfp_nowcast:main` — a placeholder that prints a greeting.
- **Library API: `[removed]`** — `fit_model(data)`, `fit_model_batch(batched)`, `from_snapshot`, `model_inputs`, `nowcast_summary`, plus `PRESETS`/`ModelPriors`/`SamplerSettings`. This is how the `scripts/` harness runs inference.
- **Harness scripts** (`scripts/`, not packaged): `generate_golden_masters.py` (built the A1 fixtures from the reference repo), `run_a3_parity.py`, `run_a4_backtest.py` (the `snapshot`/`serial`/`batched`/`compare` backtest), `export_snapshot_fixture.py` (regenerates the frozen snapshot-contract fixture of `packages/[removed]`).

## Build / test / deploy

- **Install:** `uv sync` (workspace + `dev` group).
- **Test:** `uv run pytest` — `testpaths = packages`; markers `network`, `slow`, `real_store`; `addopts` deselects `network` and `slow`, and `uv run pytest -m "not network" --no-cov` is the full local run. Unmarked tests are isolated from every store by the root `conftest.py` (M13; see root `CLAUDE.md`); store-dependent tests **self-skip** when their store is unavailable (the legacy bridge's fail instead when `NFP_LEGACY_STORE_URI` is set but unreadable).
- **Lint/format:** `uv run ruff check .` (line 100; `E,W,F,I,B,C4,UP`; excludes `docs`), black (100), mypy (soft — research code leans on Polars expression dynamism).
- **CI:** one workflow runs on each pull request, with a quick docs path for prose-only changes. Run `python3 scripts/check.py docs` and `uv run python scripts/check.py code` before you push. Docstring coverage of `packages/` is checked with `interrogate` (100%).
- **"Deploy":** none in the production sense — this is a research/inference repo. Operational surface is the `nfp-vintages` CLI (pipeline maintenance) and the `scripts/` harness driving the `[removed]` library (fits/backtests). GPU is the intended A4 speed lever; the same batched code runs unmodified there.
- **Config & data:** one gitignored `.env`, loaded once by the root `conftest.py` and by each CLI's entry callback. `NFP_STORE_URI` is the producer store (interim local root, AWS S3 after the S6 cut-over); `NFP_LEGACY_STORE_URI` is the read-only bridge the consumer reads until S5 — the verified export of the retired legacy object store. That export was lost on 2026-12-13 (`specs/deferred_items.md`). There is no vendor object store and no `AWS_ENDPOINT_URL`. **All consumer layout comes from `nfp_lookups.paths`** (override root with `NFP_BASE_DIR`). The legacy store is frozen: nothing rebuilds or writes it (see root `CLAUDE.md`).

## How the system fits together (data & control flow)

The design enforces **three physically separated concerns**, with a serialized artifact — not a function call — as the boundary between knowability and inference:

```
        ┌─────────────── ACQUISITION (network, credentials; run rarely) ───────────────┐
        │  BLS flat files / JSON API, FRED, release-calendar scrape                     │
        │               nfp-download  (bls-stats captures from S1.3)                    │
        └───────────────────────────────────┬──────────────────────────────────────────┘
                                             │ raw files → data/downloads/  (append-only archive)
        ┌────────────────────────────────────▼─────────────────────────────────────────┐
        │ KNOWABILITY  (pure, deterministic, no network, no model — ruthlessly tested)   │
        │  nfp-vintages.processing ──► revisions.parquet  +  releases.parquet            │
        │            (ces_triangular, qcew_bulk, combine)        (releases.build_releases)│
        │                                   │                                            │
        │            build_store  ─────────►│  LEGACY STORE  (read-only bridge)          │
        │                                   │  partitioned by (source, seasonally_adj);  │
        │                                   │  holds LEVELS only + vintage/revision tags │
        │                                   ▼                                            │
        │  nfp-ingest.vintage_store.transform_to_panel(as_of_ref=D)                      │
        │   • two-layer as-of censoring  (vintage_date≤D  +  ref_date<D, then rank-based │
        │     CES/QCEW selection)        • log-growth computed per revision-cohort        │
        │                                   ▼                                            │
        │  build_panel  +  indicators                                                    │
        │                                   ▼                                            │
        │  build_model_data(as_of=D)  ──►  snapshot_model_data  ──►  *.npz + JSON meta    │
        │     (one dict answering "what was knowable on D")        (content-hash pinned)  │
        └────────────────────────────────────┬─────────────────────────────────────────┘
                                              │  ModelData arrays / snapshots  (NO vintage_date crosses here — a package boundary)
        ┌─────────────────────────────────────▼────────────────────────────────────────┐
        │ INFERENCE  (workspace package [removed] — imports only jax/numpyro/numpy)     │
        │  [removed].data.from_snapshot/model_inputs  →  strips to pure arrays           │
        │  [removed].model.[removed]  (NumPyro state-space):                             │
        │     latent AR(1) continuing-units (era-specific means) + Fourier seasonal      │
        │     + structural birth/death + QCEW Student-t anchor + CES vintage-indexed     │
        │  fit_model (NUTS)   │   fit_model_batch (vmap over as-of grid, padded+masked)  │
        │                                   ▼                                            │
        │  posterior  →  nowcast_summary  /  parity.compare_reduced  (backtest reports)  │
        └────────────────────────────────────────────────────────────────────────────────┘
```

**Control flow.** The `bls-stats` CLI owns acquisition into the producer store; the `nfp-vintages` CLI bakes snapshots from the bridge and refreshes indicators. The model layer is a pure library invoked by the `scripts/` harnesses (`run_a4_backtest.py`: `snapshot → serial → batched → compare`) or any caller holding a snapshot. Because the boundary is a hash-pinned `.npz`, the GPU/backtest loop never touches the network, every run pins to a snapshot hash, and failures localize cleanly to one side of the seam.

## Design invariants that make sense of the code

- **The knowability/inference boundary is an artifact, not an import.** `[removed]` consuming finished arrays (its only deps are jax/numpyro/numpy; intake goes through `[removed].data`) is what lets the model be developed offline against fixtures and run identically on CPU/GPU. It is tested on both sides: live in `nfp_ingest/tests/test_snapshot_model_contract.py` and frozen in `packages/[removed]` (a fixture exported by `scripts/export_snapshot_fixture.py`).
- **Two-layer as-of censoring is mandatory** (settled empirically): combined `vintage_date≤D` + `ref_date<D` filtering, then rank-based revision selection (`_select_ces_at_horizon`, `_select_qcew_at_horizon`). Vintage-date-only or ref-date-only filtering each fail in known ways.
- **The store holds levels; growth is derived at read time** per `(source, geo, industry, revision, benchmark_revision)` cohort — a convention with evaluation consequences documented in `specs/ces_growth_convention.md` (the open A5 scoring question).
- **Parity is the Phase-A *port-fidelity* floor — not correctness.** Each A-gate is a statistical match against the frozen reference (a separate earlier repository), enforced by golden-master fixtures (the legacy export's `golden/a{1,2,3}/`, via `NFP_GOLDEN_URI`/`NFP_GOLDEN_A2_URI`/`NFP_GOLDEN_A3_URI`) and `[removed].parity` (the A3 spot check `test_parity_golden.py` lives in nfp-vintages' tests). It proved the JAX rewrite reproduced the reference; it does **not** certify the reference is right (it's a buggy WIP). Correctness is validated against external ground truth (published BLS / ALFRED), see `specs/completed/0-port_and_staged_plan.md`. The reference stays frozen as the port target + fixture generator — not as an assumed fallback.
- **Design record is in-repo:** `specs/bls-stats-merge.md` and its roadmap (the active work), `specs/plans/` (plans + gate logs), `specs/` (active design), `specs/completed/` (implemented/superseded specs + pre-port todos), and a per-package `CLAUDE.md` map. External reference material is no longer kept as static `references/` files: BLS program methodology (QCEW/CES/JOLTS series grammar, flat-file schemas, SA/benchmark/vintage behavior, cross-program reconciliation) is queryable via the **`bls-data-context`** skill, and the Bayesian modeling guardrails via the **`bayesian-workflow`** skill.

## Two load-bearing choices

- The repo's spine is a **deliberately one-directional import graph** enforced by the `uv` workspace `[tool.uv.sources]` and — in `[removed]` — an in-test assertion that `[removed]` imports no `nfp_*`. The merge adds a second one-way edge, producer → consumer, with the producer importing nothing from the consumer. That single rule is what makes "the model never sees a `vintage_date`" a structural guarantee rather than a convention.
- The **content-hashed `.npz` snapshot** is the load-bearing architectural choice: it turns a fuzzy "what was knowable on D" question into a frozen, addressable artifact, which is simultaneously the censoring contract, the GPU-batching enabler, and the parity-gate anchor.
