# Monorepo baseline

The frozen state before the wiring and cleanup work in `specs/completed/monorepo-wiring-and-cleanup.md`.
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
- The two `.npz` keys have a tolerance. They hash float arrays as text, rounded to 10
  significant digits. Integer and boolean arrays are hashed as raw bytes.
  - Spec rule A6 leaves tolerances to the owner. The controller set this one under the owner's
    delegation. The owner may overturn it.
  - The tolerance applies on every machine, the baseline machine too. A relative change of 1e-9
    or more to any value is caught. Near 1e-10 it is caught only sometimes. At 1e-11 or less it
    is almost never caught.
  - The reason: the synthetic draws differ in the last bits between this machine (arm64) and the
    Linux CI runner (x86_64). Both use numpy 2.3.5. Only the three arrays drawn with a nonzero
    mean differ: `g_ces_sa` (12 of 40 values, at most 6 ULP), `g_ces_nsa` (8 of 40, at most 16
    ULP) and `g_qcew` (8 of 40, at most 3 ULP). The largest relative difference is 2.1e-15. The
    pattern fits a fused multiply-add in `loc + scale * z` on one build only.
  - At 10 digits the two platforms give the same hash today. That is not a guarantee. A value
    within noise of a rounding boundary can still flip the hash. The chance is about 1 value in
    10^5 at 16 ULP. That is about 1e-3 for each change of the data, the seed or numpy.
  - If CI then fails on these two keys with no real difference, compare the hex dump of the
    values on both machines. Or gate the two keys on the machine fingerprint, as the posterior
    is gated.
  - The two keys share one hash because both files hold the same 15 arrays.
- `specs/monorepo-baseline/outcomes-default.tsv`: the outcome of every test id in the default
  suite (1,715 rows).
- `specs/monorepo-baseline/outcomes-full.tsv`: the outcome of every test id in one full run with
  `slow` included (1,731 rows).
- `specs/monorepo-baseline/uv.lock.pairs`: every `name==version` pair in `uv.lock`, sorted, with
  the workspace members (203 lines at capture, 126 after the dev tools of plan task 18 left).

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

## D5 result

D5 asks that no module have 0% coverage. It first ran at commit `e2c9d79`, with
`uv run pytest -q -m "not network" --cov=packages --cov-report=term-missing`. The run had 1,660
passed, 71 skipped, 29 deselected and 0 failed tests. Total coverage was 91%. No module was at
0%. The lowest module was `nfp_download/bls/qcew.py`, at 13%.
The same command at commit `5b4a559` gave the same counts, the same total and the same lowest
module.

## Re-baselining

The `code` level compares the tree with this baseline. Four steps fail on an intended change:

- `outcomes` fails on a test id that `outcomes-default.tsv` does not hold, or on a changed outcome.
- `golden` fails on any changed hash, for example new CLI help text.
- W14 fails when a pair of `uv.lock.pairs` is no longer locked, for example after a version bump.
- W8 fails when the collected test count plus the ledger's removed test rows is not
  `BASELINE_TEST_COUNT` in `scripts/check.py`.

Re-baseline only for a change that is on purpose, in the commit that makes the change. Never
re-baseline to hide a difference that nobody can explain. The steps:

1. Ledger. Add a row to `specs/monorepo-deletion-ledger.md` for each test id that the change
   removes or moves. A removed test is `removed`, with the test id in Item. A moved test is
   `moved`, with `old id → new id` in Item. `outcomes compare --moves` and W8 read these rows.
2. Test count. Run `uv run pytest --collect-only -q -m "" -p no:cacheprovider --no-cov` and read
   the collected count. Add the number of `removed` ledger rows whose Item holds `::`. Set
   `BASELINE_TEST_COUNT` in `scripts/check.py` to that sum, and update its comment.
3. Outcomes. Run
   `uv run python scripts/check.py outcomes capture specs/monorepo-baseline/outcomes-default.tsv`.
   No test may fail. The `code` level reads only this file. To keep the record complete, also run
   `uv run python scripts/check.py outcomes capture specs/monorepo-baseline/outcomes-full.tsv --full`.
   Update the table "Outcome counts of the two captures in this repository" and the row counts
   under "Files".
4. Snapshot fixture. If the snapshot format, `make_synthetic_data` or `model_inputs` changed,
   first regenerate the committed fixture with the two steps in `CLAUDE.md`. `golden capture`
   exits 1 while the export differs from the committed fixture.
5. Goldens, on the baseline machine. Run
   `uv run python scripts/check.py golden capture specs/monorepo-baseline/goldens.json` on the
   machine of "Machine fingerprint". A capture on another machine writes that machine's
   fingerprint, and the posterior is then compared only there. On another machine, capture to a
   temporary file instead. Copy only the changed keys into `goldens.json`, and keep `posterior`
   and `posterior/fingerprint` as they are. Update the key count under "Files".
6. Lock pairs. After an intended change to `uv.lock`, rewrite `uv.lock.pairs` with the same parse
   as W14:
   `uv run python -c 'import tomllib; lock = tomllib.load(open("uv.lock", "rb")); print("\n".join(sorted({p["name"] + "==" + p["version"] for p in lock["package"] if "version" in p})))' > specs/monorepo-baseline/uv.lock.pairs`.
   The new file also holds the check tools that came after the baseline. Update the line count
   under "Files".
7. Machine fingerprint. If the baseline machine's platform or jax version changed, recapture the
   goldens there (step 5) and update "Machine fingerprint".
8. Run `uv run python scripts/check.py code` and confirm that every step passes. Commit the
   ledger rows, `scripts/check.py`, the files under `specs/monorepo-baseline/` and this file
   together. The commit then takes the CI code path.

Only step 5 and step 7 need the baseline machine.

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

### code level

Each step of the `code` level ran once in a scratch clone with one planted fault. The clone
carried the new `scripts/check.py`, and its environment came from `uv sync --frozen`. Each run
named one id with `--only` and exited 1. Every planted file was staged with `git add`, because
several steps read only tracked files. The clone was reset after each run. Lines that print
`pass` are left out.

Command for each run, with the id of the step:

```bash
.venv/bin/python scripts/check.py code --only <id>
```

Some steps already fail on this tree. For them, the block shows the planted line and the
count, which rose by one. W3 and D2 list only their first 10 items. So for them the block shows
the result line, whose count for each member names the planted item: `nfp-nowcast/src=1` and
`packages/nfp-nowcast=1`. W2 and W12 list the value of every file. Their blocks show only the
file that differs and the result line.

**W1.** The fault: the line `nfp-ingest = { workspace = true }` deleted from
`packages/nfp-vintages/pyproject.toml`.

```text
W1 fail packages/nfp-vintages/pyproject.toml nfp-ingest has no workspace = true source
W1 fail 1 problems
```

**W2.** The fault: `requires-python = ">=3.11"` in `packages/nfp-nowcast/pyproject.toml`.

```text
W2 fail packages/nfp-nowcast/pyproject.toml requires-python >=3.11
W2 fail requires-python ['>=3.11', '>=3.12']
```

**W3.** The fault: `import yaml` added to the `nfp_nowcast` package, which declares no
dependency.

```text
W3 fail 189 deptry issues (bls-stats/src=3 bls-stats/tests=88 nfp-download/src=1 nfp-download/tests=13 nfp-ingest/tests=21 nfp-lookups/src=1 nfp-lookups/tests=12 [removed]/tests=4 nfp-nowcast/src=1 nfp-vintages/src=9 nfp-vintages/tests=36)
```

**W4, import walk.** The fault: a new module `nfp_nowcast/planted.py` that imports a module
that does not exist.

```text
W4 fail nfp_nowcast.planted: ModuleNotFoundError: No module named 'no_such_module_planted'
W4 fail 131 modules imported; 1760 tests collected in 2.37s
```

**W4, collection.** The fault: a new test file that imports a module that does not exist.

```text
W4 fail pytest --collect-only exited 2: 1760 tests collected, 1 error in 2.41s
W4 fail 131 modules imported; 1760 tests collected, 1 error in 2.41s
```

**W6.** The fault: a `sys.path.append` call added to the `nfp_nowcast` package.

```text
W6 fail packages/nfp-nowcast/src/nfp_nowcast/__init__.py:5 path hack
W6 fail scripts/export_snapshot_fixture.py:59 path hack
W6 fail root tests: 34 passed in 0.78s
```

**W7.** The fault: the `nfp-nowcast` entry point exits 2.

```text
W7 fail nfp-nowcast exited 2
W7 fail 3 entry points
```

**W8.** The fault: a `[tool.ruff]` table added to `packages/nfp-nowcast/pyproject.toml`.

```text
W8 fail packages/nfp-nowcast/pyproject.toml has a [tool.ruff] table
W8 fail 0 tracked workflow files, expected 1
W8 fail 1760 tests collected, 0 removed in the ledger
```

**W10.** The fault: a committed `uv.lock` with one line that does not parse. The step cloned
that commit, and `uv sync --frozen` failed there, so the other two commands did not run.

```text
W10 fail uv sync --frozen exited 2: unexpected key or value, expected newline, `#`
W10 fail clone of 112c45f
```

**W11.** The fault: `import jax` added to the `nfp_nowcast` package.

```text
W11 fail packages/nfp-nowcast/src/nfp_nowcast/__init__.py imports the model stack
W11 fail 23 importing files
```

**W12.** The fault: `version = "0.2.0"` in `packages/nfp-nowcast/pyproject.toml`.

```text
W12 fail packages/nfp-nowcast/pyproject.toml version 0.2.0
W12 fail versions ['0.1.0', '0.2.0']
```

**W14.** The fault: the locked version of `polars` changed in `uv.lock`.

```text
W14 fail polars==1.41.2 no longer locked
W14 fail 203 baseline pairs, 207 locked
```

**D1.** The fault: a byte-for-byte copy of the `nfp_nowcast` package's `__init__.py`.

```text
D1 fail identical: packages/nfp-nowcast/src/nfp_nowcast/__init__.py packages/nfp-nowcast/src/nfp_nowcast/planted_copy.py
D1 fail 8 problems
```

**D2.** The fault: a new public function that nothing calls.

```text
D2 fail 92 vulture hits (packages/bls-stats=29 packages/nfp-download=34 packages/nfp-ingest=13 packages/nfp-lookups=7 packages/[removed]=1 packages/nfp-nowcast=1 packages/nfp-vintages=7); no [tool.vulture] allowlist
```

**D3.** The fault: an unused `import os` in a new module.

```text
D3 fail packages/nfp-nowcast/src/nfp_nowcast/planted.py:1:8: F401 [*] `os` imported but unused
D3 fail ruff exited 1: [*] 1 fixable with the `--fix` option.
D3 fail 3 problems
```

**D6.** The fault: a pytest marker named `planted` that no test uses.

```text
D6 fail pytest marker planted is used by no test
D6 fail 2 problems
```

**D7.** The fault: a new script, `scripts/planted_script.py`.

```text
D7 fail scripts/planted_script.py is not a kept script
D7 fail 3 problems
```

**D9.** The fault: a new tracked site configuration file, `mkdocs.yml`.

```text
D9 fail mkdocs.yml is tracked
D9 fail 1 problems
```

**interrogate.** The fault: a public function with no docstring in the `nfp_nowcast` package.

```text
interrogate fail nfp-nowcast/src/nfp_nowcast/__init__.py 1 missing
interrogate fail interrogate exited 1
interrogate fail RESULT: FAILED (minimum: 100.0%, actual: 99.8%)
```

**outcomes.** The fault: `assert False` added to one test of `nfp_lookups.paths`.

```text
outcomes packages.nfp-lookups.src.nfp_lookups.tests.test_paths::test_is_canonical_store_matches_canonical_uri fail passed -> failed
outcomes compare fail passed=1648 skipped=66 failed=1 error=0 deselected=45 differing=1
```

**golden.** The fault: the text that `nfp-nowcast` prints, changed.

```text
golden help/nfp-nowcast fail d9df68fa9bc8256dc358c7223cba35afaec3516efc77ee134b9d355a0c1a620d -> 82af7a2ccaf34160115590b8265b07e5651d74a680cf3d92de42a145bd5259dc
golden compare fail 1 failed
```

**golden, the rounded snapshot hash.** The fault: the mean of `g_ces_sa` in
`[removed]/synthetic.py` changed from 0.0015 to 0.0016. The rounded hash still catches it, and the
posterior moves with it.

```text
golden posterior fail c7cb57c34e5a2cb8a84dc0966aff08f45b0918669afd04aa1a08817a4844b87d -> 2ce88eedb1af77ac304ab59b13f2cdcc1ace324a2bafdee8fc48a76caebdd5b7
golden snapshot/equals_committed fail true -> false
golden snapshot/expected_arrays.npz fail f4c1fbc329e472039b11da3a0c9cff291d5aa1dea6436c0b09e4d4a320d10abc -> fa927e9e1dc9af287d989a42a301a51f12f960dab319a09c9173f3dae7a0a9ed
golden snapshot/snapshot_arrays.npz fail f4c1fbc329e472039b11da3a0c9cff291d5aa1dea6436c0b09e4d4a320d10abc -> fa927e9e1dc9af287d989a42a301a51f12f960dab319a09c9173f3dae7a0a9ed
golden compare fail 4 failed
```

A relative change of 1e-8 to one value of `g_qcew` also changes the hash.

**Fix round 1.** These runs used the revised script, in a new scratch clone, with the same
hygiene. Every run exited 1. Lines that print `pass` are left out.

**A step that raises does not stop the run.** The run had no `uv` on `PATH`, so W1 raised. W1
printed the exception type, D7 still ran, and the summary line printed.

```text
W1 fail FileNotFoundError: [Errno 2] No such file or directory: 'uv'
D7 fail scripts/_wedge_diag.py is not a kept script
D7 fail scripts/generate_golden_masters.py is not a kept script
D7 fail 2 problems
code fail failed: W1 D7
```

**D1, a deleted module and a module that does not parse.** The faults: a tracked module of
`nfp_lookups` deleted and not staged, and a new staged module with a syntax error. D1 skipped the
missing file and named the broken one. The block leaves out the lines that the tree already fails.

```text
D1 fail packages/nfp-nowcast/src/nfp_nowcast/planted.py:1 does not parse
D1 fail 8 problems
```

**W6, a missing root test.** The fault: `test_paths.py` of `nfp_lookups` deleted. W6 now fails
and prints one result line.

```text
W6 fail scripts/export_snapshot_fixture.py:59 path hack
W6 fail no root test: packages/nfp-lookups/src/nfp_lookups/tests/test_paths.py missing
W6 fail 2 problems
```

**D6, a variable that only a longer name contains.** The fault: a row for `NFP_CONSENSUS` added
to the variable table of `CLAUDE.md`. Only `NFP_CONSENSUS_PATH` holds that text, so the old
substring match passed it. The word match fails it.

```text
D6 fail CLAUDE.md variable NFP_CONSENSUS is read by no .py file
D6 fail 2 problems
```

**An empty `--only`.** The runs: `--only ""` and `--only ,`. Both print the same line.

```text
code fail no ids given
```

**`--except`.** The option leaves the listed ids out and fails closed. Each run below was made
in a scratch clone of the committed tree.

- `--except D9,NOPE` exits 1:

```text
code fail unknown ids: NOPE; known: docs W1 W2 W3 W4 W6 W7 W8 W10 W11 W12 W14 D1 D2 D3 D6 D7 D9 interrogate outcomes golden
```

- `--except ""` exits 1:

```text
code fail no ids given
```

- `--only W1 --except D1` exits 1:

```text
code fail --only and --except cannot be used together
```

- `--except D1,D2,D3,D6,D7` exits 0, and the last line names the skipped ids:

```text
code pass no step failed (skipped: D1 D2 D3 D6 D7)
```

### W5 home path, widened

W5 now counts a tilde path whose first character is a letter, a dot or an underscore. Before, it
counted only an uppercase letter. Each run below used a scratch clone with the widened script and
one planted fault. Each run used the local banned terms. The clone was reset after each run. Every
run with a fault exited 1.

Command for each run:

```bash
python3 scripts/check.py docs
```

**A hidden folder.** The fault: a line in `README.md` with a tilde path to a folder whose name
starts with a dot.

```text
W5 fail README.md:95 home-path
W5 fail 1 hits
docs fail failed: W5
```

**A lowercase folder.** The fault: a line in `README.md` with a tilde path to a folder whose
name starts with a lowercase letter. **An underscore folder.** The same fault with a folder whose
name starts with an underscore. Both runs printed the same three lines as the hidden folder.

**The allowed test value is narrow.** The fault: the tilde path in the allowed line of
`packages/nfp-lookups/src/nfp_lookups/tests/test_paths.py` changed to another folder name. W5
then fails it, because the allowance holds the exact line text only.

```text
W5 fail packages/nfp-lookups/src/nfp_lookups/tests/test_paths.py:49 home-path
W5 fail 1 hits
docs fail failed: W5
```

**The old pattern misses it.** The run: the script from before this change, with the
hidden-folder fault. It printed `W5 pass 0 hits` and `docs pass all passed`.

### CI path choice

**Check inputs take the code path.** The shell body of the `changes` job ran outside the
repository. A YAML parser copied the `run:` block of the `diff` step from `ci.yml` into a
temporary script, so the run tested the committed text. The script ran with `bash` in a new
temporary git repository. Each case changed one file on top of one base commit. The environment
set `EVENT_NAME=push`, the base as `PUSH_BEFORE_SHA`, the new commit as `HEAD_SHA` and a temporary
`GITHUB_OUTPUT`.

| Changed file | Result |
|---|---|
| `specs/monorepo-baseline/goldens.json` | `code=true (check input changed: specs/monorepo-baseline/goldens.json)` |
| `specs/x.md` | `code=false (only prose paths changed)` |
| `CLAUDE.md` | `code=true (check input changed: CLAUDE.md)` |
| `README.md` | `code=true (check input changed: README.md)` |

The same script taken from the workflow before this change printed `code=false (only prose paths
changed)` for the change to `goldens.json`.

### W13 record files after the plan retired

Plan 33 retired. Its plan moved to `specs/plans/completed/` and its spec to `specs/completed/`.
`W13_EXEMPT_FILES` in `scripts/check.py` now names both files at their new paths. Each run below
used the working tree with both files moved and the local banned terms.

Command for each run:

```bash
python3 scripts/check.py docs
```

**The old list misses the moved files.** The run: the script from before this change. W13 read
the two moved record files and failed on the paths that they name and this work deleted. It also
failed on the two old paths in the script's own list. The run exited 1. Its first and last lines:

```text
W13 fail scripts/check.py:536 specs/monorepo-wiring-and-cleanup.md
W13 fail scripts/check.py:537 specs/plans/33-monorepo-wiring-and-cleanup.md
W13 fail specs/completed/monorepo-wiring-and-cleanup.md:137 scripts/generate_golden_masters.py
W13 fail 12 missing paths
docs fail failed: W13
```

**The new list.** The run: the changed script on the same tree. It printed
`W13 pass 0 missing paths` and `docs pass all passed`, and exited 0.

## Banned-terms variable

The W5 check reads its patterns from the repository variable `BANNED_TERMS` on CI, and from the
gitignored `.banned-terms` file locally. The controller set the variable on 2026-12-14, at the
owner's request and from the owner's list.

What the list bans:

- the old project names, on any line
- six payroll terms: three generic terms and three company names.

A line with one of the six payroll terms fails only when the same line
also says microdata. Public estimates may name a provider.

Decision 8 of the spec allows no vendor name anywhere. The list does not enforce that rule in
full. Other commercial data vendors are not machine-checked, so a review must catch them.
