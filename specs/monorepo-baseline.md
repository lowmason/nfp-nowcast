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


Each check of the `docs` level ran once in a scratch clone with one planted fault. The clone
carried the new `scripts/check.py`. Each run used `BANNED_TERMS=zzplantedterm`, a made-up token.
The tree already fails W5, W9 and W13, so each block shows only the lines the fault added.
Every run exited 1.

Command for each run:

```bash
BANNED_TERMS=zzplantedterm python3 scripts/check.py docs
```

**W5, banned term.** The fault: a line with the made-up token, added to `README.md`.

```text
W5 fail README.md:96 banned-term-1
W5 fail 164 hits
```

**W5, the critique allowlist.** The fault: five lines with the made-up token, added to
`specs/nfp-nowcast-critique.md`. Four hit lines are allowed there.

```text
W5 fail specs/nfp-nowcast-critique.md:564,565,566,567,568 5 hit lines, at most 4 allowed
W5 fail 164 hits
```

**W5, early work date.** The fault: a line in `README.md` with a work-event word and a date
before the cut-off.

```text
W5 fail README.md:96 early-work-date
W5 fail 164 hits
```

**W5, home path.** The fault: a line in `README.md` with an absolute home-directory path.

```text
W5 fail README.md:96 home-path
W5 fail 164 hits
```

**W9.** The fault: one line added to `AGENTS.md` only.

```text
W9 fail AGENTS.md differs from CLAUDE.md
W9 fail 2 problems
```

**W13.** The fault: a Markdown link to `specs/no-such-file-example.md`, added to
`ARCHITECTURE.md`.

```text
W13 fail ARCHITECTURE.md:109 specs/no-such-file-example.md
W13 fail 129 missing paths
```

**Secret scan.** The fault: a new tracked file, `specs/planted-key.md`. Its line 1 holds a fake
AWS access key id (redacted here). Line 2 holds a private-key header. Line 3 assigns a made-up
value to a `*_API_KEY` name. The output names the rule and never the value.

```text
secrets fail specs/planted-key.md:1 aws-access-key-id
secrets fail specs/planted-key.md:2 private-key-header
secrets fail specs/planted-key.md:3 secret-assignment
secrets fail 3 hits
docs fail failed: W5 W9 W13 secrets
```

**W5 without terms in CI.** The run: `BANNED_TERMS` unset, no `.banned-terms` file, `CI=true`.
In this tree the run exits 1 for W9 and W13 too. So the rule was also shown in a small new
repository that passes every other check. There, the run without `CI` exits 0, and the run with
`CI=true` exits 1.

```text
W5 skipped no banned terms
W5 skipped 0 hits; banned terms not checked
W9 pass 0 problems
W13 pass 0 missing paths
secrets pass 0 hits
docs fail failed: W5 (W5 skipped: no banned terms)
```

**Fix round 1.** These runs used the revised script. W13 now reads every word of a backticked
span and every word of a fenced code line. W5 now reports an invalid term without its text and
goes on to the other checks. The counts in the blocks above came from the first script.

**W5, invalid term.** The run: `BANNED_TERMS` held the made-up token and, on its second line, a
pattern with an unbalanced parenthesis. The output names only the term's position. W9, W13 and
the secret scan still ran.

```text
W5 fail banned-term-2 invalid pattern
W5 fail 166 hits
```

**W13, a later word of a backticked span.** The fault: a backticked command in
`ARCHITECTURE.md` whose fourth word is `specs/no-such-file-example.md`.

```text
W13 fail ARCHITECTURE.md:109 specs/no-such-file-example.md
W13 fail 179 missing paths
```

**W13, a path in a fenced code block.** The fault: a fenced `bash` block in `ARCHITECTURE.md`
that reads `specs/no-such-file-example.md`.

```text
W13 fail ARCHITECTURE.md:110 specs/no-such-file-example.md
W13 fail 179 missing paths
```
