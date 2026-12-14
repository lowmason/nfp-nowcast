# nfp-nowcast

A public uv monorepo for a Bayesian state-space nowcast of US nonfarm payrolls (NFP) from
real-time data vintages.

- The new nowcast is `packages/nfp-nowcast`. It is a stub today (`nfp_nowcast:main` prints a
  greeting). `specs/nfp-nowcast-roadmap.md` builds it, and the design is
  `specs/nfp-nowcast-methodology.md`.
- The other packages are snapshot imports with no history, kept for possible use. Imported code
  counts as built only where a stage spec adopts it.
- `packages/bls-stats` is the BLS producer. It captures BLS files into its own Delta store, and
  will own the seed path and the CES-coded layer. The `nfp-*` data packages become its
  consumers (`specs/bls-stats-merge.md`, staged by `specs/bls-stats-merge-roadmap.md`).
- `packages/[removed]` is the JAX/NumPyro inference layer. It is a workspace member.

The imported data layer was ported from a frozen earlier repository, gated for **fidelity**: did
the rewrite reproduce it? But that repository is a work in progress with bugs, **not validated
truth**.

- Parity is a port-fidelity floor, not a correctness certificate.
- Correctness is validated against **external ground truth**: published BLS and ALFRED
  real-time vintages. See the finished port and staged plan.

Where to find things:
- roadmaps: `specs/nfp-nowcast-roadmap.md` (the nowcast) and `specs/bls-stats-merge-roadmap.md`
  (the producer merge, whose unticked stages the nowcast roadmap now orders);
- plans: `specs/plans/`;
- design record: `specs/` (active) and `specs/completed/` (implemented or superseded);
- decisions: `specs/adr/`, one record per decision; an accepted record changes only by
  supersession.

## Workspace

A uv workspace of seven members (`members = ["packages/*"]`). The data graph is **layered**, not a
chain (`specs/bls-stats-merge.md` M1):

```
bls-stats ───────────────────────────► nfp-ingest ──► nfp-vintages
  (capture, native store, seed path,        ▲
   CES-coded layer, release calendar,       │
   BLS + FRED transport, `bls-stats` CLI)   │
nfp-lookups ────────────────────────────────┘
  (consumer reference data)             ⇣ arrays / snapshots only, no import
                                      [removed]  (workspace package)

nfp-nowcast  (the new nowcast; a stub today)
```

That graph is the target. Until stage S5 of the merge roadmap:
- the consumer keeps its pre-merge imports, `nfp-lookups → nfp-download → nfp-ingest →
  nfp-vintages`;
- no `nfp_*` package imports `bls_stats`;
- the consumer reads the legacy store through the read-only **bridge** (below).

S5 re-points the consumer at the producer and deletes `nfp-download`.

| Package | Role |
|---|---|
| `bls-stats` | Producer: BLS capture, the native Delta store (`NFP_STORE_URI`), the release calendar and the `bls-stats` CLI, on P12's transport (curl_cffi for `www.bls.gov`, httpx elsewhere) with the FRED and ALFRED clients. The seed path and the CES-coded layer land in S3–S4. Imports no `nfp_*` package — ever. Google-style docstrings. |
| `nfp-lookups` | Consumer reference data and canonical paths (`nfp_lookups.paths`). Imports no other `nfp_*` package. Its BLS vocabulary tables retire in S5. |
| `nfp-download` | HTTP clients and scrapers for BLS and FRED. Dissolves into `bls-stats` by S5. |
| `nfp-ingest` | Legacy-store reader, as-of censoring, panel construction, ModelData and snapshots. |
| `nfp-vintages` | Evaluation (scoreboard, diagnostics, competitors, Total assembly), the frozen legacy rebuild tooling, and the `nfp-vintages` CLI. |
| `[removed]` | JAX/NumPyro inference: ModelData arrays in, posterior out. Imports only jax, numpyro and numpy; importing it enables global float64. Imported only by `scripts/` glue and tests, never by shippable data-package code under `packages/*/src/` (a convention, not test-enforced). |
| `nfp-nowcast` | The new nowcast. A stub today; `specs/nfp-nowcast-roadmap.md` builds it. |

Each package has its own `CLAUDE.md` with the internal map.

## Commands

```bash
uv sync                                   # install workspace + dev group
uv run pytest -m "not network" --no-cov   # full local suite (MCMC smoke included)
uv run pytest --no-cov                    # fast suite: addopts deselects network and slow
uv run ruff check .                       # lint (line 100; E,W,F,I,B,C4,UP)
python3 scripts/check.py docs             # docs checks: banned terms, CLAUDE.md hierarchy, paths
uv run python scripts/check.py code       # code checks: wiring, tests, dead code
uv run interrogate -c pyproject.toml packages  # docstring coverage (100% required)
uv run python scripts/export_snapshot_fixture.py /tmp/snapshot_contract  # regenerate the [removed] contract fixture
uv run bls-stats --help                   # producer CLI: sweep, ingest, backfill, reparse, calendar, gaps, store, findings, doctor
uv run nfp-vintages --help                     # consumer CLI: snapshot, status, indicators
uv run nfp-vintages snapshot --as-of 2026-01-12  # hash-pinned ModelData, read from the bridge
uv run nfp-vintages status                     # legacy-store coverage report (reads the bridge)
uv run nfp-vintages indicators                 # refresh the FRED indicator store under NFP_DATA_URI
```

Forward capture belongs to the producer's daily cycle, `bls-stats calendar refresh`, `ingest`
and `sweep` (roadmap stages S1.3 and S1.3b). The consumer's `update` and `watch` were removed in
S0. There is no store-rebuild command.

**The model seam.** `[removed]` is a workspace member (`[removed] = { workspace = true }` in
the root `pyproject.toml`), so `uv sync` installs it from `packages/[removed]` with no git
access. It depends on jax, numpyro and numpy only, and it imports no `nfp_*` package. Its source
never refers to a `vintage_date`: all censoring happens in `nfp_ingest` before arrays arrive.

The ingest → model snapshot contract is tested on both sides:
- live, against the workspace model:
  `packages/nfp-ingest/src/nfp_ingest/tests/test_snapshot_model_contract.py`;
- as a frozen fixture in `packages/[removed]/src/[removed]/tests/golden/snapshot_contract/`.

When the snapshot format, `make_synthetic_data`, or what `model_inputs` returns changes:
1. Rerun `scripts/export_snapshot_fixture.py`.
2. Copy its four files into `packages/[removed]/src/[removed]/tests/golden/snapshot_contract/`.

The exporter computes the expected half with the installed `[removed]`, which is the workspace
copy.

**CI.** One workflow runs on each pull request. A change that touches only prose takes the quick
docs path. A file that tests or checks read is not prose. The first case arm of the `changes` job
in `.github/workflows/ci.yml` lists those files. Run the same checks before you push:
- `python3 scripts/check.py docs` (git and a system Python only);
- `uv run python scripts/check.py code`.

The `code` level compares the tree with the plan 33 baseline. A new test, a new CLI option or a
version bump fails it until you re-baseline (`specs/monorepo-baseline.md`, "Re-baselining").

**Gotcha:** the local suite does **not** run `interrogate`. A new public symbol shipped without a
docstring passes the tests and fails the 100% coverage check. Run the `interrogate` command above
before adding public API.

## Hard rules

- **Paths.**
  - Consumer layout comes from `nfp_lookups.paths`; override the root with `NFP_BASE_DIR`.
  - The producer resolves its own from `bls_stats.core.config`: `NFP_STORE_URI`, with local
    fallbacks under `NFP_BASE_DIR`.
  - Never construct data paths anywhere else.
- **Storage rule** (`specs/bls-stats-merge.md` M10).
  - Persistent artifacts resolve through the env URIs below, each with a local fallback.
  - Scratch goes to temporary directories.
  - There is one gitignored `.env` at the repository root. The root `conftest.py` loads it
    once, and so does each CLI's entry callback (`<NFP_BASE_DIR>/.env`).

  | Variable | Read by | Default | What |
  |---|---|---|---|
  | `NFP_STORE_URI` | producer | `data/store` under `NFP_BASE_DIR` | The producer store: the interim local root now, an AWS S3 bucket after the S6 cut-over. |
  | `NFP_LEGACY_STORE_URI` | consumer: the legacy reader, `nfp-vintages status` and `snapshot`, and the legacy `real_store` tests | none; unset raises `StoreIsolationError` | The read-only **bridge**: the exported `store` prefix of the retired legacy object store. Its sibling `store-prev` is the history gate's legacy store. It lives until S5. |
  | `NFP_SNAPSHOTS_URI`, `NFP_DATA_URI` | consumer | `data/snapshots` and `data` under `NFP_BASE_DIR` | Snapshots; indicators, competitors and intermediates. |
  | `NFP_CONSENSUS_PATH` | consumer | `competitors/consensus.parquet` under `NFP_DATA_URI` | The consensus-file override. |
  | `NFP_GOLDEN_URI`, `NFP_GOLDEN_A2_URI`, `NFP_GOLDEN_A3_URI` | consumer tests | none; the tests self-skip | Golden A1/A2/A3 fixtures: the export's `golden/a1`, `golden/a2` and `golden/a3`. |
  | `BLS_CONTACT_EMAIL`, `BLS_API_KEY`, `BLS_LOG_LEVEL` | producer | warns if unset / none / `INFO` | BLS etiquette and API v2. |
  | `FRED_API_KEY` | both | none | FRED indicators (the consumer's until S5.6), and the producer's FRED/ALFRED clients. |
  | `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION` | both | none / none / `us-east-1` | Credentials for the future AWS bucket; unset until S6. |

  - There is **no vendor object store** and **no `AWS_ENDPOINT_URL`**. It was retired in S0;
    never set it, because botocore and Delta would honour it.
  - No `s3://` value may name the retired legacy bucket: without an endpoint it would
    resolve against real AWS.
- **The legacy store is frozen.**
  - **Its export no longer exists (lost 2026-12-13).** It was the bridge, the golden fixtures and the fidelity reference of V5a, V5b and V8. No
    copy survives (`specs/deferred_items.md` records what this blocks).
  - So `NFP_LEGACY_STORE_URI` and `NFP_GOLDEN_*` are unset. The bridge and golden tests skip,
    and `nfp-vintages status` and `snapshot` have no store to read until S5 re-points the consumer.
  - Nothing writes it. The legacy rebuild tooling must not be run:
    `build_store` and `write_rebuild_store`. Its scripts were deleted on 2026-12-13.
    The rest retires in S3 and S5, when `bls-stats seed` replaces it.
- **Boundaries.**
  - `bls_stats` imports no `nfp_*` package.
  - No upward imports; for example, lookups must not import download.
  - No cross-package imports of underscore-private names.
- **Test isolation** (M13). A test not marked `real_store` must not reach any store root or
  `s3://` URI. The root `conftest.py`:
  - points `NFP_STORE_URI` and `NFP_BASE_DIR` at a temporary directory;
  - removes `AWS_*`, every other `NFP_*_URI`, and `NFP_CONSENSUS_PATH`;
  - points `AWS_CONFIG_FILE` and `AWS_SHARED_CREDENTIALS_FILE` at nothing and disables
    instance metadata, so botocore and delta-rs find no credentials (Polars' object_store
    ignores that switch and probes instance metadata, one reason it is choked);
  - refuses to re-load the repository `.env`;
  - chokes s3fs, Delta (table open and write, `DeltaTable.create`, `DeltaTable.is_deltatable`
    and every module-level `write_deltalake` binding), botocore and Polars' native S3 I/O with
    `StoreIsolationError`. Only the loopback moto double (the `s3_double` fixture) is exempt.

  The markers:
  - `network`: live servers;
  - `slow`: full-size or long-running, including the MCMC smoke tests;
  - `real_store`: read-only, a live root; self-skips when its variable is unset.

  `addopts` deselects `network` and `slow`.
- **`data/` is gitignored and never committed.** Data never enters git. Tests that need a store self-skip when it is unavailable; the legacy bridge's fail
  instead when `NFP_LEGACY_STORE_URI` is set but unreadable (the root `legacy_bridge` fixture).
- **Git.** Each phase of work goes up as one pull request, after the owner says yes. Nothing is
  pushed without asking. Staged moves happen on a local branch and are reviewed first.
- **Specs workflow.**
  - Implemented specs move from `specs/` to `specs/completed/`, and implemented plans from
    `specs/plans/` to `specs/plans/completed/`.
  - Files that came from bls-stats carry a `bls-stats-` prefix. Its numbered plans are
    `specs/plans/completed/bls-stats-<n>-…`.
  - Superseded pre-port material (old todos) is not kept in this repository.
- **The old repo**, a separate earlier repository, is the frozen **port reference**. It is not
  part of this repository. Never modify it. But it is a buggy WIP, **not an oracle**:
  - Validate against external ground truth: published BLS and ALFRED.
  - Re-baseline a golden when a correctness fix diverges from the reference.
  - Parity ≠ correctness.
