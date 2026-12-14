# nfp-nowcast

A uv monorepo for a Bayesian state-space nowcast of US nonfarm payrolls (NFP) from real-time data
vintages. Every backtest sees only what was knowable on the day (strict as-of censoring). The
sources are:
- CES survey prints;
- QCEW administrative anchors;
- cyclical indicators.

The new nowcast is `packages/nfp-nowcast`. It is a stub today. The roadmap
[`specs/nfp-nowcast-roadmap.md`](specs/nfp-nowcast-roadmap.md) builds it, and the design is in
[`specs/nfp-nowcast-methodology.md`](specs/nfp-nowcast-methodology.md).

The other packages came in as snapshot imports, with no history:
- `bls-stats`, `nfp-download`, `nfp-ingest`, `nfp-lookups` and `nfp-vintages` are the data layer,
  evaluation harness and BLS producer;
- `[removed]` is the earlier JAX/NumPyro inference layer.

That code is for possible use by the nowcast. It counts as built only where a stage spec adopts
it. Its staged roadmap makes `bls-stats` the single BLS capture, store and CES-coding layer
(`specs/bls-stats-merge.md`).

The imported data layer was ported from a frozen earlier repository, and the port was gated for
fidelity. That earlier repository is a work in progress, not validated truth. Correctness is
validated against external ground truth, meaning published BLS and ALFRED real-time vintages.

See [specs/](specs/) for the design record.

## Layout

A [uv](https://docs.astral.sh/uv/) workspace of seven members (`members = ["packages/*"]`). The
model package, `[removed]`, is a workspace member. It imports no `nfp_*` package.

The target graph is layered: `bls-stats` produces, `nfp-ingest` and `nfp-vintages` consume, and
`nfp-lookups` holds consumer reference data. Until the consumer is re-pointed (merge roadmap stage
S5), it keeps its original chain and reads the frozen legacy store through a read-only bridge:

```
bls-stats                                           (producer; imports no nfp_* package)
nfp-lookups  →  nfp-download  →  nfp-ingest  →  nfp-vintages       (consumer, until S5)
                                     ⇣ (arrays / snapshots only, no import)
                                 [removed]   (workspace package; jax / numpyro / numpy only)

nfp-nowcast                                         (the new nowcast; a stub today)
```

| Package | Role |
|---|---|
| [`bls-stats`](packages/bls-stats/) | BLS capture, the native Delta vintage store, the release calendar and the `bls-stats` CLI; the seed path and the CES-coded layer are next |
| [`nfp-lookups`](packages/nfp-lookups/) | Consumer reference data: schemas, hierarchies, canonical paths |
| [`nfp-download`](packages/nfp-download/) | HTTP clients and scrapers for BLS and FRED (folds into `bls-stats` by stage S5) |
| [`nfp-ingest`](packages/nfp-ingest/) | Legacy-store reader, as-of censoring, panel construction, ModelData snapshots |
| [`nfp-vintages`](packages/nfp-vintages/) | Evaluation (scoreboard, diagnostics, competitors) and the `nfp-vintages` CLI |
| [`[removed]`](packages/[removed]/) | JAX/NumPyro inference: `ModelData` arrays in, posterior out. Imports only jax, numpyro and numpy; importing it enables global float64 |
| [`nfp-nowcast`](packages/nfp-nowcast/) | The new nowcast, built by `specs/nfp-nowcast-roadmap.md`. Only a stub exists today |

Each package has a `CLAUDE.md` with its internal map.

## Quickstart

```bash
git clone https://github.com/lowmason/nfp-nowcast.git
cd nfp-nowcast
uv sync                              # install workspace + dev tools
uv run pytest -m "not network"       # test suite (network-marked tests excluded)
uv run ruff check .                  # lint
uv run bls-stats --help              # producer CLI
uv run nfp-vintages --help                # consumer CLI (snapshot / status / indicators)
```

## Data

Configuration lives in one gitignored `.env` at the repository root, for example:

```dotenv
NFP_STORE_URI=/path/to/nfp-nowcast/data/store             # the producer store (interim local root)
NFP_LEGACY_STORE_URI=/path/to/legacy-export/store     # the read-only bridge the consumer reads until S5
BLS_CONTACT_EMAIL=you@example.com
BLS_API_KEY=…
FRED_API_KEY=…
```

The producer's store moves to an AWS S3 bucket at the merge roadmap's cut-over stage. There is no
vendor object store and no endpoint override. Tests that need a store self-skip when it is
unavailable; the legacy bridge's fail instead when `NFP_LEGACY_STORE_URI` is set but unreadable.
`CLAUDE.md` lists every variable and its fallback.

`data/` is gitignored and never committed. The rest of `data/` (downloads, intermediate pipeline
artifacts) stays local. The consumer's directory layout is centralized in
`nfp_lookups.paths`; set `NFP_BASE_DIR` to point it at a different root.

## License

MIT — see [LICENSE](LICENSE).
