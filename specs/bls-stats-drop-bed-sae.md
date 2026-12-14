# Program scope: CES, JOLTS and QCEW on both sides — design spec

| | |
|---|---|
| **Status** | Approved by the owner on the written spec (2026-12-13) |
| **Decided by** | Lowell Mason (owner), 2026-12-13 |
| **Next step** | writing-plans, in a fresh session, against this file |
| **Amended** | 2026-12-13 (owner): the MkDocs site is removed, so the bls-stats docs folder edits and the `mkdocs build` check below no longer apply. `interrogate` at 100% stays. |
| **Amends** | `specs/bls-stats-spec.md` Req 1; `specs/bls-stats-merge.md` (BED's rows); `specs/bls-stats-merge-roadmap.md` (a new stage S2.2d, and S4b withdrawn). Plan 32 (S2.2c) is not changed. |

## Intent

The producer (`bls-stats`) and the legacy consumer client (`nfp-download`) cover different BLS
programs today:

| Program | `bls-stats` | `nfp-download` |
|---|---|---|
| CES national (`CE`) | yes | yes |
| CES State and Area, SAE (`SM`) | no | yes |
| QCEW | yes | yes |
| JOLTS (`JT`) | yes | no |
| BED (`BD`) | yes | no |

The owner wants both sides to cover the same three programs: **CES national, JOLTS and QCEW.**

- BED is dropped from the producer.
- SAE is dropped from the consumer.
- JOLTS is added to the consumer client.

**Why.** Neither BED nor SAE feeds the model or the evaluation:
- The model has no state nodes. Nothing in `packages/*/src/` calls `nfp_ingest/ces_state.py`.
- The bls-stats spec records that BED firm-size series are "modelled nowhere". No consumer reads
  BED.

Each unused program still costs upkeep: a calendar, footprint and classify rules, a seed, tests,
docs and a daily capture. JOLTS is the one flow program the model reads. Today the model reads it
as the FRED series `JTSJOL`, a cyclical indicator for the birth-death component
(`CYCLICAL_INDICATORS` in `nfp_lookups`).

## Goals

1. `bls-stats` registers exactly three programs: `ces`, `jolts` and `qcew`.
2. No `bls-stats` code path, CLI choice, calendar, feed, footprint, rule, reference table, test or
   docs page names BED, except as history (below).
3. No consumer package holds SAE code, grammar, tests or docs. This includes disabled and
   commented-out SAE code, and SAE read from FRED or ALFRED. (Scope widened by the assistant
   from the builder check: the owner's words were "drop SAE".)
4. `nfp-download` can fetch JOLTS from LABSTAT, and `nfp-lookups` parses and builds `JT` series IDs.
5. The roadmap and the specs say the same: Req 1 names three programs, and S4b is withdrawn.

## Non-goals

- **No rewiring of the model's JOLTS input.** The cyclical indicator stays on FRED `JTSJOL`.
  The new `nfp-download` JOLTS fetcher is a capability only. No ingest or `ModelData` code
  calls it in this work.
- **No change to how JOLTS state rows are handled.** They stay under the `jolts` key (bls-stats
  spec, decision #9), and plan 30's Task 11 probe (C10) is unchanged.
- **No state CES anywhere.** SAE is not moved to the producer.
- **No change to `nfp-download`'s retirement.** It is still deleted at S5.6. The JOLTS fetcher
  is deleted with it.

## Anti-goals

The work fails, even if the tests pass, if any of these happen:

- **A write to the live root to remove BED.** BED's archived vintages
  (`ledger/file_vintage/program=bed` and their raw blobs) keep the same stored rows. Purging them
  would need a live write and a new change-log event, for no gain.
  - "The same" means the same rows and the same raw blobs, not the same Parquet files. The Sunday
    `store maintain` compacts every table, `program=bed` partitions included. A compaction rewrites
    files but keeps rows, so it is allowed. (Assistant's call, from the builder check.)
- **A BED row that is processed after the change.** BED's archived data must be inert: its
  ledger rows, its pending vintages and the native rows that S2.2c's seed wrote. None of them may
  be bound, parsed, re-seeded, classified, compacted away or reported as a finding.
- **Any change to plan 32.** S2.2c runs as written and reviewed, BED's seed included.

## Constraints

- **The live root has one writer, the runner.** It is pinned at `b50a254`, and it sweeps all
  four programs each day at 11:00 ET. It changes code only through the runner promotion script
  (plan 32, ADR 0002).
- **The archive cannot be backfilled.** A missed BLS release cannot be re-captured later.
  Before the removal, BED is captured as normal.
- **Repository rules hold.** These include the boundaries (`bls_stats` imports no `nfp_*`
  package), test isolation (M13), and 100% `interrogate` coverage of `packages/`.

## Approaches

The open choice was **when BED comes out of the producer**, given that plan 32 (S2.2c) is in
flight on `s2.2c-live`.

1. **After S2.2c, as its own roadmap stage, with S2.2c unchanged. Picked (owner, on the
   assistant's recommendation, 2026-12-13).**
   - S2.2c seeds BED on the live root as written. The cost is one extra seed run, about
     10.4 GiB peak by plan 32's rehearsal record.
   - The removal stage changes code and docs only, and leaves BED's rows unused.
   - The runner stops sweeping BED once a normal promotion moves it past that stage.
   - Until then BED is still captured, so a change of mind loses nothing.
2. **After S2.2c, but with S2.2c skipping BED's seed.** Rejected by the owner.
   - It would need a code task on `s2.2c-live` before its review (Task 5).
   - Two committed `real_store` tests in `test_native_live.py` would change: one seed event per
     program, and 83 seeded vintages, 15 of them BED's. So would `seed_doubles.py`, the S2.2c Exit
     (83 becomes 68) and plan 32's expected outputs.
   - That changes a reviewed plan to save one run.
3. **Before S2.2c's live steps, folded into plan 32.**
   - The promoted runner would never sweep BED.
   - But this reopens plan 32's review and rehearsal for a much larger branch.
   - It is also the more expensive way to be wrong: a gap in BED's vintages cannot be filled.
4. **Purge BED from the live root as well.** Rejected: see Anti-goals.

The consumer half (SAE out, JOLTS in) touches neither the live root nor plan 32. It may land in
the same stage or earlier.

## The design

### Part A — producer: remove BED (new roadmap stage after S2.2c)

**What S2.2c leaves behind.** S2.2c runs unchanged. So when this stage starts, the live root
holds BED's ledger rows, its seed event, its native rows from the seed and the daily parse, and
any findings on them. All of it stays, unused.

**The stage.** The plan adds a stage, `S2.2d: Program scope — drop BED`, after S2.2c and before
S2.3b. It withdraws `S4b: CES-coded BED`, with a note that points here.

**Code.** Remove BED from everything that is keyed on a program:
- `registry.py`: the `bed` `ProgramSpec`, and the `BD` series layout in `SERIES_LAYOUTS`.
- `cli.py` program choices. These follow `REGISTRY`, so check them, not hand-edit them.
- capture: `capture/artifacts.py`, `capture/calendar.py` and `capture/ingest.py`.
- releases: `releases/calendar.py` and `releases/feeds.py`.
- native: `bind.py`, `catalog.py`, `classify.py`, `diff.py`, `footprint.py`, `labstat.py`,
  `parse.py` and `tables.py`.
- `findings/rules.py`, `core/series_id.py` and `engines/api_v2.py`.
- `reference/tags/bed_industry.csv`, and its row in `reference/MANIFEST.tsv`.
- `v18-allowlist.txt` entries for BED.

About 22 source files, 29 test files and 11 fixtures name BED today.

**BED's archived data.** After the change, any BED row already in a store must be inert:
- Readers that take a program from stored rows must skip `program = bed` quietly, without errors
  or findings. They must not crash on a program they no longer know. These include
  `ledger/file_vintage`, `release_event` (BED's seed event included), the release calendar,
  the findings ledger and the native change-log tables.
- `ingest` and `sweep` must not pick up BED's pending vintages. `reparse`, `backfill` and
  `gaps` must not accept `bed`.
- Native reads as of an instant, and the chain checks on `prev_value`, must not trip over BED's
  native rows.
- `store info` and `doctor` may report the archived BED partitions as history.
- A test pins this: a store fixture that holds BED ledger rows, a BED seed event and BED native
  rows passes through `ingest`, `sweep`, `doctor`, `findings list` and a native read, with no
  error, no finding and no change to those rows.

**Specs and docs.**
- Req 1 says three programs, with a dated note that BED was dropped on 2026-12-13 and why.
- BED-only requirements and verifications (V7's BED re-run, BLS V9, BED's rows in the inputs
  and geography tables) are marked withdrawn, not deleted, so their history reads.
- Remove BED from the bls-stats docs folder (`index.md`, `cli.md` and the `concepts/` pages), and from
  `packages/bls-stats/CLAUDE.md`.

**Runner.** Nothing changes until the next normal promotion past S2.2d. From then on the daily
cycle captures three programs.

### Part B — consumer: drop SAE, add JOLTS

**Drop SAE:**
- `nfp-download`: `bls/ces_state.py`, its export in `bls/__init__.py` and `nfp_download/__init__.py`,
  any `SM` handling in `bls/_http.py`, and its tests in `tests/bls/test_downloads.py`.
- `nfp-ingest`: `ces_state.py` and its mention in `packages/nfp-ingest/CLAUDE.md`.
- `nfp-lookups`: the `SM` program in `series_ids.PROGRAMS`, and its tests.
- `nfp-vintages`: the disabled `processing/sae_states.py`, which reads SAE from FRED and ALFRED,
  its test `tests/test_sae_states.py`, and its lines in `processing/__init__.py` and
  `packages/nfp-vintages/CLAUDE.md`. Also the docstring in `nfp_download/fred.py` that cites it.
- Commented-out SAE blocks in `nfp_ingest/release_dates/vintage_dates.py`, `vintage_store.py`,
  their tests `tests/test_release_dates.py` and `tests/test_vintage_store.py`, and
  `nfp_lookups/revision_schedules.py`.
- `packages/nfp-download/CLAUDE.md`, and the merge spec's inventory rows that name these files.

**Add JOLTS:**
- `nfp-lookups.series_ids`: a `JT` program with the JOLTS series-ID grammar.
  - Take the field layout from BLS's `jt.series` header. Do not take it from memory.
  - The producer's `JT` layout in `bls_stats.registry` is the cross-check. The packages
    must not import each other.
- `nfp-download.bls`: a `fetch_jolts` built like `ces_national.py`. It reads LABSTAT
  `jt.data.0.Current`, or `jt.data.1.AllItems` for full history, through the existing
  `BLSHttpClient` and its etiquette. It returns the package's usual long frame.
- Tests: fixture-backed parse tests, plus one `network`-marked live fetch.

## Left to the builder

- The exact stage name and number for Part A, and its Exit wording.
- Whether Part B lands inside S2.2d or as a quick fix before it.
- How "skip a retired program" is put into code: one helper, or a check at each reader. It must
  be tested once against a store fixture with BED rows.
- The JOLTS fetcher's function name and frame columns, following `ces_national.py`.

## Verification

- `uv run ruff check .`, `uv run pytest -m "not network" --no-cov`, `uv run --group docs
  mkdocs build --strict` and `interrogate` at 100% all pass.
- `git grep -n -i -w -E "bed|bd"` over `packages/bls-stats` and the bls-stats docs folder returns only
  the retired-program skip and its test. Over `specs/`, it returns only dated history.
- `git grep -n -i -E "ces_state|sae|\bSM\b|state.and.area"` over `packages/nfp-*` returns
  nothing.
- `bls-stats --help` lists `ces`, `jolts` and `qcew` as program choices.
- After the runner's promotion past S2.2d, the first scheduled cycle's log shows no BED line.
  A read of every `program = bed` row across the ledger and native tables, taken just before
  that promotion and again after the cycle, returns the same rows.
