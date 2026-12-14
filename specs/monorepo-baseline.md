# Monorepo baseline

The frozen state before the wiring and cleanup work in `specs/monorepo-wiring-and-cleanup.md`.
Every later phase compares against the files in `specs/monorepo-baseline/`. They were captured on
one commit with no other change in between, by `scripts/check.py`.

## Baseline test results, default suite

`slow` and `network` are deselected where a repository does so.

| Repository | Passed | Skipped | Deselected | Failed |
|---|---|---|---|---|
| This repository at `9b4e61c` | 1,649 | 66 | 45 | 0 |
| The data source repository | 1,674 | 56 | 34 | 0 |
| The model source repository | 65 | 0 | 0 | 0 |

The 66 skips need a store or fixtures that no longer exist. The 45 deselected tests were not run.

## Outcome counts of the two captures in this repository

| Run | Command | Passed | Skipped | Deselected | Failed | Rows in file |
|---|---|---|---|---|---|---|
| Default | `uv run python scripts/check.py outcomes capture <out>` | 1,649 | 66 | 45 | 0 | 1,715 |
| Full | `uv run python scripts/check.py outcomes capture <out> --full` | 1,660 | 71 | 29 | 0 | 1,731 |

The full run includes the `slow` tests and still deselects the 29 `network` tests. Its 1,731 rows
plus those 29 make the 1,760 test ids of the collection. No test failed in either run. No
pre-existing failure is recorded.

## Machine fingerprint

The posterior summary is compared only on the machine that took the baseline. It is stored beside
its hash under `posterior/fingerprint` in `goldens.json`:

- platform: `macOS-27.2.1-arm64-arm-64bit`
- machine: `arm64`
- jax: `0.10.1`

## Files

- `specs/monorepo-baseline/goldens.json`: 46 keys. A SHA-256 for each golden output: the four
  snapshot-contract files and whether they equal the committed fixture, the producer's parsed
  fixtures and archive blobs, the help text of the three CLIs and each subcommand, and the
  posterior summary with its fingerprint.
- `specs/monorepo-baseline/outcomes-default.tsv`: the outcome of every test id in the default
  suite (1,715 rows).
- `specs/monorepo-baseline/outcomes-full.tsv`: the outcome of every test id in one full run with
  `slow` included (1,731 rows).
- `specs/monorepo-baseline/uv.lock.pairs`: every `name==version` pair in `uv.lock`, sorted, with
  the workspace members (203 lines).

## Made before the baseline

A sentence about a removed payroll provider was deleted from the report text that
`scripts/run_a5_backtest.py` writes, in local commit `43576f3`, before the baseline. No number
changed. Twenty-two dates of work events were also deleted in that commit.

## Expected golden deltas

These are hits of the banned-term, home-path and early-date patterns inside golden inputs. Each
is a change that a later task makes on purpose. The text of each hit is not quoted here.

| File | Category | Count | Removed by |
|---|---|---|---|
| `packages/[removed]/src/[removed]/tests/golden/snapshot_contract/expected_meta.json` | old name | 1 | Task 9 |
| `scripts/export_snapshot_fixture.py` | old name | 1 | Task 9 |

Notes:

- Both hits are the `generator` line of the snapshot fixture and of the script that writes it.
  The golden hash of the `.json` files drops the top-level `generator` key, so this change moves
  no hash. The committed-fixture equality check stays true if both lines change together.
- No hit was found in the producer fixtures under
  `packages/bls-stats/src/bls_stats/tests/fixtures/` (archive blobs and zips opened), in the
  captured text of the 3 CLIs and all their subcommands, or in the report string of
  `scripts/run_a5_backtest.py`. Categories searched: old name, source repository names,
  commercial data vendors, payroll providers, home-directory paths, early dates.
- Dates of the form 2026-01 to 2026-09 in the producer fixtures are BLS release days and capture
  stamps, which are data dates. They stay.
- Tasks 11 to 13 (names, paths and dates) and Task 12 (`CLAUDE.md` files) change files outside
  the golden inputs. They need no golden delta.

## Fault demonstrations

