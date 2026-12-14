# Monorepo wiring and cleanup

> For agentic workers: REQUIRED NEXT SKILL: writing-plans — plan this spec as one plan. It is not
> a roadmap stage, and no roadmap is derived from it.

**Status: COMPLETE (2026-12-14)** — implemented by plan 33
(`specs/plans/completed/33-monorepo-wiring-and-cleanup.md`). Deferred items are in
`specs/deferred_items.md`, section `33-monorepo-wiring-and-cleanup`.

Approved by the owner on 2026-12-13, on the written spec. Brainstormed with the
owner. Each owner answer is in "Owner decisions". Each choice the author made alone is in
"Author's calls", for the owner to check.

## Intent

Three repositories were merged into this one uv workspace: this repository, the model source
repository and the data source repository. The merge is one local commit, `9b4e61c`. This work
leaves the result correctly wired and free of code that nothing uses. It changes no feature and
no method.

"The source repositories" below means the two repositories that were imported. This file does
not name them, because the finished repository must not (check W5).

## Goals, non-goals, anti-goals

Goals:
- Every item of the wiring checklist passes from a fresh clone.
- Every item of the dead-code checklist passes, and each removal has a ledger entry.
- Test results and golden outputs are the same after every phase.

Non-goals:
- Roadmap stage S5, which re-points the consumer packages at `bls-stats` and deletes
  `nfp-download`.
- Porting anything into `nfp-nowcast`.
- Fixing or un-skipping a test.
- Any change that alters behavior. Such ideas go to "Backlog".

Anti-goals:
- A check that passes only on the owner's machine.
- A deletion with no evidence, or a duplicate resolved by a silent pick.
- A test suite that grew or shrank without a ledger entry that explains the count.

## State at the start (inventory, 2026-12-13)

Members, all at version 0.1.0, all `requires-python >=3.12`:

| Member | Import name | CLI | Source lines (tests excluded) |
|---|---|---|---|
| `bls-stats` | `bls_stats` | `bls-stats` → `bls_stats.cli:app` | 12,277 |
| `nfp-ingest` | `nfp_ingest` | none | 6,411 |
| `nfp-vintages` | `nfp_vintages` | `nfp-vintages` → `nfp_vintages.__main__:app` | 4,952 |
| `nfp-download` | `nfp_download` | none | 3,112 |
| `nfp-lookups` | `nfp_lookups` | none | 2,426 |
| `[removed]` | `[removed]` | none | 1,417 |
| `nfp-nowcast` | `nfp_nowcast` | `nfp-nowcast` → `nfp_nowcast:main` (prints a greeting) | 3 |

Already correct at the start:
- one virtual root `pyproject.toml`, one `uv.lock`, one Python range, one ruff config, one root
  `conftest.py`;
- every link between members is a workspace source;
- no pin conflict, because the source repositories shared one set of pins;
- all 124 non-test modules import, all three CLIs run, ruff passes, and pytest collects 1,760
  tests from the root.

Not correct at the start:
- `nfp-vintages` imports numpy, scipy, upath, deltalake, s3fs and boto3 without declaring them.
  scipy is declared by no member.
- Tests in `nfp-lookups` and `nfp-download` import `nfp_ingest`, which is above them.
- `scripts/export_snapshot_fixture.py` has one `sys.path.insert`.
- About 50 distinct file paths named in docs and code do not exist here.
- `specs/` holds about 420 hits for old names and local paths. One plan holds most of them.
- There is no CI workflow. `nfp-nowcast` has no `CLAUDE.md`.
- Two test-helper files are byte-identical. Three small private helpers each exist in two
  members. The FRED, ALFRED and HTTP-session clients exist in both `nfp_download` and
  `bls_stats.core`, rewritten and not copied (14% to 30% line similarity).
- vulture reports 197 candidates at 60% confidence. Ruff reports 89 unused imports in
  `__init__.py` files, which the config exempts today.

Baseline test results, default suite (`slow` and `network` deselected where a repository does so):

| Repository | Passed | Skipped | Deselected | Failed |
|---|---|---|---|---|
| This repository at `9b4e61c` | 1,649 | 66 | 45 | 0 |
| The data source repository | 1,674 | 56 | 34 | 0 |
| The model source repository | 65 | 0 | 0 | 0 |

The 66 skips need a store or fixtures that no longer exist. The 45 deselected tests were not run.

Changed before this file was written, on the owner's instruction, in local commit `43576f3`:
- 22 dates of work events were deleted from comments and three spec files (11 files);
- a payroll provider's name was removed from two scripts and `ARCHITECTURE.md` (7 edits). One
  edit is in a report string that `scripts/run_a5_backtest.py` writes, so that report's text
  changed. No number changed.

## Target layout

```
pyproject.toml            virtual workspace root: members, sources, dev group, all tool config
uv.lock                   the only lockfile
.python-version
conftest.py               the only conftest; store isolation
.github/workflows/ci.yml  the only workflow
CLAUDE.md  AGENTS.md      root guide and its verbatim mirror
README.md  ARCHITECTURE.md  LICENSE
scripts/                  the check script, and the scripts kept by Owner decision 6
packages/<member>/        pyproject.toml, CLAUDE.md, src/<import name>/ with tests/ inside
specs/                    design record, including this file, the baseline and the ledger
```

Dependency graph between members. An arrow means "is imported by". Source code follows it, and
after this work test code follows it too, with the one exception listed.

```
nfp-lookups ──► nfp-download ──► nfp-ingest ──► nfp-vintages

bls-stats      imports no member; no member imports it
[removed]      its source imports no member; no member's source imports it
nfp-nowcast    imports nothing
```

Exception: the "model dependents" below import `[removed]` from outside its member.

## Owner decisions

1. **What "in use" means.** Code is in use if a CLI, a script, a test or another member reaches
   it. The pass removes true orphans only. The roadmap's planned retirements stay with the
   roadmap.
2. **Package boundaries.** Seven members stay. No member is merged or split.
3. **Import names.** No rename, so no shims and no break.
4. **`[removed]` is reference only.** It will be deleted when it is no longer of use. Nothing new
   may come to depend on it. Its dependents are ported to `nfp-nowcast` if and only if the
   matching functionality is written in `nfp-nowcast`. That porting is roadmap work, not this
   work. A dependent that is never ported is deleted with the member.
5. **CI.** One root workflow, with two paths. A push that changes only prose (ADRs, specs, plans,
   other Markdown) takes a docs path that is much quicker than the code path.
6. **Scripts.**
   - Delete `scripts/generate_golden_masters.py` and `scripts/_wedge_diag.py`. Their inputs no
     longer exist and neither has a test that runs.
   - Keep `scripts/patch_ces_alfred.py` (it has a passing test file) and
     `scripts/seed_data_s3.py` (the roadmap names it for S6).
   - `scripts/run_tier1_diagnostics.py` is a model dependent.
   - Nothing else comes in from the source repositories: no notebook, no data, no further script.
7. **Spec files.** Every spec and plan is rewritten in place, plan 32 included. Old names become
   current names. Absolute paths become repository-relative. A reference to a file that was not
   imported becomes plain words. The second checkout that runs the daily capture is called "the
   runner checkout", with no path, and ADR 0002 defines it once.
8. **Dates and names.**
   - No vendor name and no payroll-provider name anywhere, with one exception:
     `specs/nfp-nowcast-critique.md` keeps its four lines that cite published research and a
     public report. The roadmap freezes that file's text.
   - No mention of work done before 2026-09-12. A date of a work event is deleted, and the
     sentence stays.
   - In `nfp_vintages/tests/golden/a3_manifest.json`, remove the `generated_on` date and the date
     inside the note.
   - The directory name that starts `store-prev-` and ends in a date loses the date: it becomes
     `store-prev` everywhere. That covers the path literal and the error message in
     `nfp_vintages/tests/test_rebuild_gates.py`, the three `CLAUDE.md` and `AGENTS.md` lines, the
     manifest note and the specs. It is a text change only. The directory it named was part of
     the lost legacy export, so no real directory exists to rename, and the tests that use the
     name skip before and after. If the export is ever recovered, that directory takes the new
     name.
9. **The source repositories.** Both get a README that points here. The model source repository
   is archived when this work is done. The data source repository is archived after roadmap
   stage S2.2c moves the runner. The owner runs or approves each of these steps. The plan does
   none of them on its own.
10. **How checks are held.** One check script with a `docs` level and a `code` level. The owner
    runs it as the gate between phases, and CI calls the same script.
11. **How the work reaches GitHub.** One pull request per phase. Each phase branch is pushed and
    opened as a pull request after the owner's yes. From phase 2 on, the workflow's run on that
    pull request is part of the phase's gate. The `CLAUDE.md` and `ARCHITECTURE.md` lines that
    say there is no CI and no pull request are rewritten to match. The local commits `9b4e61c`
    and `43576f3` go up with the first pull request.

## Author's calls

The owner did not decide these. Each can be overruled.

- **A1. Versions.** One version for the whole repository. A check asserts that every member's
  version equals the root's.
- **A2. Tests stay in `src/<pkg>/tests`.** Each member gets a `test` dependency group that names
  pytest and anything only its tests import. deptry checks source against `dependencies` and
  tests against the group.
- **A3. Upward test imports move.** A test in `nfp-lookups` or `nfp-download` that imports
  `nfp_ingest` moves, unchanged, into `nfp-ingest`'s tests. The baseline compares tests by
  function name and parameters, and the ledger records each move.
- **A4. The synthetic-data helper.** The one copy becomes an importable module inside
  `[removed]`. Every user of it already imports `[removed]` and leaves with it. The copy in
  `nfp-ingest`'s tests and the `sys.path.insert` go.
- **A5. The seal is an allowlist.** No file imports `[removed]`, `jax` or `numpyro` except
  `packages/[removed]` and the model dependents. The list may only shrink.
- **A6. Golden outputs match exactly.** No resolved version in `uv.lock` may change in this work.
  New dev tools may be added. If a step must move a version, it stops and the owner sets a
  tolerance.
- **A7. The golden set uses only inputs in the repository.** See "Baseline".
- **A8. Banned terms are not stored in the tree.** The check reads the sensitive terms from a
  repository variable in CI and from a gitignored file locally. Patterns that reveal nothing,
  such as a home-directory prefix, may live in the script. When the terms are unavailable, the
  step reports "skipped" and does not pass silently. The builder drafts the list: the old
  project name, the two source repositories' names, their GitHub URLs, and the vendor and
  payroll-provider names in the owner's standing rules. The owner reviews it, adds to it and
  sets the repository variable, which is an owner step that phase 2's gate waits for.
- **A9. The date check is a heuristic.** Data dates are legitimate: BLS release days, file
  modification stamps, `--as-of` examples and fixture values. So the check flags a date before
  2026-09-12 only when the same line has a work-event word, such as "verified", "measured",
  "merged", "approved" or "as-built". The gate of the wiring phase adds one manual review of
  every remaining earlier date in prose files.
- **A10. `AGENTS.md` stays a verbatim mirror of `CLAUDE.md`.** A check compares them.
- **A11. Same-folder test helpers stay.** `bls-stats` tests import four helper modules by bare
  name from their own folder, under pytest's default import mode. That is not a path hack and it
  crosses no member. deptry is told they are first-party.
- **A12. `__init__.py` re-exports become explicit.** Each gets an `__all__`, and the F401
  exemption for `__init__.py` is removed. A re-export that nothing uses is public-facing, so it
  comes to the owner and is not removed on a tool hit.
- **A13. One workflow detects the changed paths in its first job.** Two workflows with path
  filters would leave a required check with no status.
- **A14. The 66 skipped tests stay.** Their code is reachable under decision 1. They are listed
  in "Backlog" for S5.
- **A15. Model dependents declare `[removed]` in a `test` group.** The `test` groups of
  `nfp-ingest` and `nfp-vintages` name `[removed]`, and `numpyro` where a test imports it. This
  records a dependency that exists today. It adds none, so it does not break decision 4. A
  per-file ignore in deptry would hide the dependency instead. The lines go when the member goes.
- **A16. Where the golden level runs.** The deterministic goldens run everywhere, CI and the
  fresh clone included: the fixture files, the producer's parsed tables and the CLI help text at
  a fixed terminal width. The posterior summary is compared only on the machine that took the
  baseline, because a sampler does not reproduce bit for bit across operating systems. The check
  script reports that step as "skipped" elsewhere. If the owner wants it in CI, the owner sets a
  tolerance.

## Named exceptions

These are known and accepted. Each is recorded in the ledger as "kept, with reason", and each
check knows about it.

- **Transport duplicates.** `nfp_download` and `bls_stats.core` both hold FRED, ALFRED and
  HTTP-session clients. They are rewrites with different behavior, and S5 chooses between them.
  Both stay.
- **Release-feed parsers.** `nfp_download.release_dates.feed` and `bls_stats.releases.feeds` both
  define `parse_feed`. They are a third producer and consumer transport duplicate. `parse_feed`
  stays in both until S5. The controller's ruling in Task 21 records this, and the owner can
  overturn it.
- **`bls_stats.core.fred` and `bls_stats.core.alfred`** have no caller outside `bls_stats.core`.
  They are S5's destination. They stay, and vulture hits on them are allowlisted with that reason.
- **Model dependents**, eight files that import `[removed]` from outside its member:
  - `nfp_ingest/tests/test_snapshot_model_contract.py`
  - `nfp_vintages/tests/test_parity_golden.py`
  - `nfp_vintages/tests/test_total_backtest_smoke.py`
  - `scripts/export_snapshot_fixture.py`
  - `scripts/run_a3_parity.py`
  - `scripts/run_a4_backtest.py`
  - `scripts/run_a5_backtest.py`
  - `scripts/run_tier1_diagnostics.py`, which reads the old model's backtest output and imports
    no model code; it is on the list by decision 6, not by the seal.

  Removing `[removed]` later is one step: delete `packages/[removed]`, its two lines in the root
  `pyproject.toml`, and each dependent that was not ported.

## Approaches

Three ways to hold the checks were considered.

1. **One check script with two levels (picked).** One definition of "passing" for the owner, for
   CI and for the plan. The docs level needs no environment, so it is fast.
2. **Checks as pytest tests.** No new tool. But the docs path would need a synced environment,
   and new tests would change the baseline counts that prove nothing else changed.
3. **A task runner or pre-commit hooks.** Familiar. But it adds a dependency for every
   contributor and for CI, and hooks that run the code checks on each commit are slow.

The owner handed the pick to the author, who chose 1 for the reasons above. The order of phases
was fixed by the owner and had no alternatives.

## The check script

One script under `scripts/`. Its name and language are the builder's choice.

- `docs` level: runs with git and a system interpreter only. No `uv sync`. Target: well under one
  minute. It runs W5, W9, W13 and a secret scan.
- `code` level: runs the `docs` level, then every other wiring item and the automated dead-code
  items.
- `golden` level: captures the golden outputs and compares them to the committed record.

Each step prints its checklist id and pass, fail or skipped. The script exits non-zero on any
fail. The commands in the checklists below are the checks. The script wraps them.

## Wiring checklist

`<members>` means each directory under `packages/`. "Empty" means the command prints nothing.

| Id | Item | Command that verifies it |
|---|---|---|
| W1 | One root workspace; members link only through workspace sources | `uv lock --check` passes; `grep -nE '\b(git\|path\|url)\s*=' pyproject.toml packages/*/pyproject.toml` is empty; every member named in a `dependencies` list has `workspace = true` in that file's sources |
| W2 | One lockfile, one Python range | `git ls-files '*uv.lock'` prints one path; the `requires-python` value is identical in all eight `pyproject.toml` files; `.python-version` satisfies it |
| W3 | Each member declares exactly what it imports | `uv run deptry packages/<member>/src` is clean for each member, with tests checked against the `test` group |
| W4 | Every module imports | a walk of every package with `pkgutil.walk_packages` imports each non-test module with zero failures; `uv run pytest --collect-only -q -m ""` reports zero errors |
| W5 | No old name, URL, path, vendor name or early work date | `git grep -nIiE "<terms>" -- . ':!uv.lock'` is empty apart from the four allowlisted critique lines; the date heuristic of A9 is empty |
| W6 | No path hacks | `git grep -nE 'sys\.path\.(insert\|append)\|PYTHONPATH' -- '*.py' '*.toml' '*.yml'` is empty; the tests of `nfp_lookups.paths` and `bls_stats.core.config` show that the resolved root is this repository's root |
| W7 | Entry points run | `uv run bls-stats --help`, `uv run nfp-vintages --help` and `uv run nfp-nowcast` each exit 0 |
| W8 | One ruff config, one CI, one pytest root | `[tool.ruff]` appears only in the root `pyproject.toml` and no `ruff.toml` is tracked; `uv run ruff check .` passes; `git ls-files .github/workflows` prints one file; the collected test count equals the baseline's, adjusted by the ledger |
| W9 | `CLAUDE.md` is a hierarchy | one root file and one per member exist; `cmp CLAUDE.md AGENTS.md` passes; no line longer than 60 characters appears in both the root file and a member file |
| W10 | A fresh clone works | in a new clone in a temporary directory: `uv sync --frozen`, the `code` level, and `uv build --all-packages` all pass |
| W11 | The seal holds | `git grep -lE '^[[:space:]]*(from\|import) ([removed]\|jax\|numpyro)' -- '*.py'` lists only files under `packages/[removed]` and files on the model-dependents list |
| W12 | One version | every `version` in the eight `pyproject.toml` files is equal |
| W13 | No dangling reference | every repository-relative path named in a tracked `.md`, `.py`, `.toml` or `.yml` file exists, apart from glob patterns and placeholders |
| W14 | The lockfile did not move | every `(name, version)` pair in the baseline's `uv.lock` is in the current one |

W3 also enforces the dependency graph: an import of an undeclared member is a deptry error.

## Dead-code checklist

| Id | Item | Command that finds candidates or verifies it |
|---|---|---|
| D1 | One copy of each duplicated module | a hash scan of tracked `.py` files finds no identical pair; the list of top-level names defined in more than one member equals the "Named exceptions" plus CLI `main` functions |
| D2 | No unreachable function or class | `uv run vulture packages/*/src scripts --min-confidence 60` prints only items on the committed allowlist, each with a reason |
| D3 | No unused import or variable | `uv run ruff check . --select F401,F841,F811` passes with no `__init__.py` exemption |
| D4 | No unused declared dependency | deptry reports no DEP002 in any member; each tool in the root dev group is run by the check script or named in `CLAUDE.md` |
| D5 | No module that nothing runs | `uv run pytest -m "not network" --cov=packages --cov-report=term-missing`; each module at 0% is a candidate |
| D6 | No unused config | every pytest marker is used by a test; every ruff per-file-ignore and exclude path matches a tracked file; every environment variable in the `CLAUDE.md` table is read by code |
| D7 | No stale script | each file in `scripts/` is the check script, a kept script of decision 6, or a model dependent |
| D8 | No test of deleted code | after each deletion commit, `uv run pytest --collect-only -q -m ""` reports zero errors, and the test count changed only by what the ledger records |
| D9 | None of the source repositories' CI, site or packaging files | `git ls-files \| grep -E 'mkdocs\|docs\.yml\|gen_api_pages'` is empty |

A tool hit is a candidate, not a verdict. Known candidates for D4 and D6, each for the owner to
rule on: `black`, `mypy`, `ipython` and `jupyter` in the dev group, the `[tool.black]` and
`[tool.mypy]` tables, and the ruff exclude path `specs/completed/bls-stats-stage1-probes`, which
does not exist.

## Evidence rule for deletions

A candidate is removed only if all three hold:

1. **No static reference.** A search for its name across tracked files finds only its own
   definition and its own tests.
2. **No dynamic reference.** It is not named in a string import, an entry point, a Typer command
   registration, a config-driven lookup, a pytest fixture or marker, a script, or the CI workflow.
3. **No user outside the repository.** The runner checkout runs `bls-stats` commands, so every
   `bls-stats` command, option and exit code is public-facing. So are both other CLIs and every
   name a member's `__init__.py` exports.

Anything public-facing or uncertain goes to the owner with its evidence. It is not removed.

**Duplicates that differ.** Before two copies are merged, the plan shows the owner their diff and
each copy's callers. The owner names the correct behavior. This applies to the three small
helpers: `_first_friday` (`nfp_ingest`, `nfp_vintages`), `_offset_month` (`nfp_ingest`,
`nfp_lookups`) and `_request_with_retry` (`nfp_download`, `nfp_vintages`). The lower member in
the graph owns the merged copy, under a public name.

**The ledger** is `specs/monorepo-deletion-ledger.md`. One row per removal or per kept exception:
the item, its category, the tool hit, the search command and its result for each of the three
conditions, the verdict, who gave it, and the commit. A test that moves gets a row with its old
and new path.

## Baseline

Recorded in `specs/monorepo-baseline.md`, before any further change:

- the three result tables above;
- the outcome of every test id in this repository, for the default suite and for one full run
  with `slow` included (`uv run pytest -m "not network"`);
- a SHA-256 for each golden output:
  - the four files that `scripts/export_snapshot_fixture.py` writes, which must also equal the
    committed fixture in `[removed]/tests/golden/snapshot_contract/`;
  - the tables the producer parses from its committed fixture archive under
    `bls_stats/tests/fixtures/`;
  - the posterior summary of one short fit of the reference model on the synthetic data, with a
    fixed seed, on CPU in float64 (local only, A16);
  - the help text of the three CLIs and of each of their subcommands.

After each phase and after each commit of phase 3:
- every test outcome is the same, apart from moves and removals that the ledger records;
- every golden hash is the same.

A pre-existing failure or skip is recorded and left alone. The one known output change, the
report text named under "State at the start", is recorded in the baseline as made before it.

## Phases

Each phase is a branch and one pull request (decision 11). Nothing is pushed without the owner's
yes. Phases 0 and 1 have no workflow yet, so their gate is local. From phase 2 on, the gate is
the local check and the workflow's run on the pull request. Each check is shown to fail once, on
a deliberate fault, before its pass is trusted.

| Phase | Work | Gate before the next phase |
|---|---|---|
| 0. Baseline | Commit the edits already made. Write `specs/monorepo-baseline.md`. Start the ledger with the named exceptions. | The baseline file is committed, and a second capture reproduces every hash |
| 1. Mechanical merge | Done by `9b4e61c`. Verify it: record in the ledger what that commit left out of the source repositories, from its message and a directory comparison. | The default suite matches the baseline |
| 2. Wiring | Write the check script and the workflow. Declare dependencies and `test` groups. Move the upward tests (A3). Make the helper importable and repoint its users (A4). Rewrite old names, paths and dangling references (decisions 7 and 8). Write the `CLAUDE.md` hierarchy. | W1 to W14 pass, W10 included; the baseline holds; the manual date review of A9 is done; the owner has set the banned-terms variable (A8); the workflow passes on this phase's pull request, and its docs path is shown on a docs-only push |
| 3. Consolidate and delete | Small commits, one category each, in this order: duplicate helper copies; the three small helpers, after the owner's rulings; the two scripts of decision 6; unused dependencies and config; vulture and coverage candidates, one member per commit; leftover docs. | After every commit: the `code` level passes and the baseline holds, so any one commit can be reverted; the workflow passes on the pull request |
| 4. Close | Run W10 once more. Complete the ledger and the backlog. Draft the pointer README text for the source repositories and hand it to the owner. | The definition of done |

## Definition of done

- The `code` level passes in a fresh clone, and the workflow passes on GitHub for one docs-only
  push and one code push.
- D1 to D9 pass.
- Every test outcome and every golden hash equals the baseline, apart from ledger rows.
- The ledger has a row for every removal, every move and every named exception.
- The backlog lists every idea that was set aside.
- The owner has the README text and the two archive steps of decision 9.

## Backlog (not in this work)

- Roadmap S5: choose between the transport copies, re-point the consumer packages, delete
  `nfp-download`.
- The 66 tests that skip for want of a store or fixtures, and the code only they reach.
- Porting model dependents into `nfp-nowcast`, stage by stage, and then deleting `[removed]`.
- Moving tests out of `src/`.
- Making mypy a hard check, or removing it.

## Left to the builder

- The check script's name, language and internal structure.
- deptry's package-name mapping and its first-party settings.
- The exact wording of each rewritten spec line, under decision 7's rules.
- The order of commits inside a category of phase 3.
- The workflow's job layout, under A13 and decision 5.
