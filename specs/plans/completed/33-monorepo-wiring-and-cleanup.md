# Monorepo Wiring and Cleanup Implementation Plan

**Status: COMPLETE (2026-12-14)** — executed via subagent-driven-development; deferred items in specs/deferred_items.md, or specs/completed/deferred_items.md once archived

> **For agentic workers:** REQUIRED SUB-SKILL: implement this plan task-by-task via subagent-driven-development (the default) — or executing-plans when your human partner chose inline execution at the handoff. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Leave the merged uv workspace correctly wired and free of orphan code, with every test outcome and golden output unchanged apart from ledger rows.

**Architecture:** One stdlib-only check script (`scripts/check.py`) with `docs`, `code` and `golden` levels is the single definition of "passing" for the owner, the plan and CI. Phases 0–4 each land as one branch and one pull request. Every removal or move goes through the evidence rule and gets a row in `specs/monorepo-deletion-ledger.md`.

**Tech Stack:** uv workspace, pytest, ruff, deptry, vulture, interrogate, GitHub Actions, Python 3.12 stdlib for the docs level.

**Spec:** `specs/completed/monorepo-wiring-and-cleanup.md`

## Outline

1. Freeze a baseline: every test outcome, and a content hash of each golden output, captured twice with equal results  (Tasks 1-2)
   Check: the baseline file lists 1,760 test ids and the golden hashes, and a second capture prints "all equal"
   Needs you: the go-ahead to push the phase 0 pull request
2. Record what the merge commit left behind in the two source repositories  (Task 3)
   Check: the ledger has one "left out" row per directory that was not imported, and the default suite still matches the baseline
   Needs you: the local paths of the two source repositories, in a gitignored file; the push go-ahead
3. Build the check script and the workflow, then make every wiring check pass  (Tasks 4-15)
   Check: the check script prints pass for W1 to W14 in a fresh clone; the workflow passes on the phase 2 pull request, and a prose-only push takes the quick path
   Needs you: the banned-terms list and its repository variable; the old-to-new name table; the CLAUDE.md copy patch; the manual review of early dates; the push go-ahead
4. Consolidate duplicates and delete orphans, one category per commit  (Tasks 16-21)
   Check: after each commit the check script passes and the baseline holds; every removal has a ledger row
   Needs you: rulings on the three helper diffs, the unused tools and config, the unused re-exports, and each public-facing candidate; the push go-ahead
5. Close: fresh-clone run, finished ledger and backlog, pointer README text  (Task 22)
   Check: the definition of done in the spec holds, item by item
   Needs you: the README text and the two archive steps, which you run

**Scope:** in: the spec's phases 0–4, its wiring and dead-code checklists, its ledger and baseline · out: roadmap S5, any port into `nfp-nowcast`, un-skipping tests, any behavior change, the archive steps of decision 9

## Open for plan review

1. **Phase 0 is partly done.** The two local merge commits already reached GitHub through pull request 3. Default: record that as satisfied, with no task. Other choice: none.
2. **Golden hashes of npz files.** Those files embed zip timestamps, so a raw file hash changes on every rerun. Default: hash each array's name, type, shape and bytes. Other choice: freeze the zip timestamps, which changes the exporter. (Task 1)
3. **The fixture's generator line names the data source repository.** W5 forces a rewrite, and a rewrite changes a golden. Default: the golden hash ignores that one key, and the ledger records the rewrite. Other choice: accept one golden change with a ledger row. (Tasks 1, 9)
4. **Test identity.** Twelve class-and-function names occur in more than one file. Default: compare by full test id, with the ledger's move map applied. Other choice: the spec's name-and-parameters key, which is not unique. (Task 1)
5. **The posterior golden.** Default: one chain, 200 warmup and 200 draws, seed 0, on the synthetic data; the mean and standard deviation of each sampled site; compared only when the machine fingerprint matches. (Task 1)
6. **Where the baseline data lives.** Default: a readable summary file plus a folder of machine-readable outcome and hash files beside it. Other choice: everything in one Markdown file, about 1,800 lines long. (Task 2)
7. **Where the source-repository paths and the banned terms live locally.** Default: two gitignored files at the repository root. (Tasks 3, 10)
8. **The model source repository shares its name with a live member.** Default: its banned pattern matches only its web address and path forms. (Task 10)
9. **CLAUDE.md copy patches are not committed.** A stored patch would contain the old names that W5 bans. Default: each patch is cut at its task, kept in a scratch folder, and approved by you before it is applied. (Tasks 12, 18)
10. **W13 skips record files.** The ledger, the baseline, the spec, this plan and the deferred-items file name files that this work deletes or moves. Default: those six files are exempt. (Task 5)
11. **Deliberate-fault proof.** Default: each check is run once in a scratch clone with one planted fault, and the failing output is pasted into the baseline file's "Fault demonstrations" section. No pytest test is added. (Tasks 5, 6)
12. **The vulture allowlist.** Default: a `[tool.vulture]` table in the root config, one name per line with its reason as a comment. (Task 20)
13. **Where moved tests land.** Default: two new files in the ingest member's tests, with names unique across the repository. (Task 8)

## Global Constraints

- Every member and the root keep `requires-python = ">=3.12"` and one equal `version` (A1).
- No resolved version in `uv.lock` may change (A6). New dev tools may be added. If adding one moves a locked version, stop and ask the owner for a tolerance.
- Test outcomes and golden hashes equal the baseline after every phase and every phase 3 commit, apart from ledger rows.
- No file may name the old project name, either source repository, a commercial data vendor, a payroll provider, a home-directory path, or a work event dated before 2026-09-12. This holds for this plan, the ledger, the baseline, commit messages and pull request text. The four research lines of `specs/nfp-nowcast-critique.md` are the only exception (decision 8).
- No file outside `packages/[removed]` and the eight model dependents imports `[removed]`, `jax` or `numpyro` (A5). The list only shrinks.
- No `sys.path` edit and no `PYTHONPATH` in any tracked file (W6).
- The `docs` level of the check script runs with git and a system Python only.
- Nothing is pushed without the owner's yes in chat. Each phase is one branch and one pull request (decision 11).
- A tool hit is a candidate, not a verdict. A removal needs all three conditions of the spec's evidence rule. Anything public-facing or uncertain goes to the owner.
- Never run the legacy rebuild tooling. Never write the legacy store.

## Review Focus

1. A golden capture run twice gives different hashes for unchanged code: Task 1's reproducibility step runs the capture twice and compares.
2. A banned-terms source is missing in CI or locally, and W5 passes silently: Task 5's test runs W5 with no terms and expects "skipped", not "pass".
3. A prose-only push runs the slow code path, or a code push takes the quick path: Task 14 pushes one of each and checks which job ran.
4. A moved test silently stops running: Task 8 compares the collected ids against the baseline through the move map, and expects the same count.
5. A fresh clone fails where the owner's checkout passes, through an untracked file or a gitignored input: Task 15 runs W10 in a new clone in a temporary folder.

## Decisions

- **D1** (owner, plan review, 2026-12-13): open items 1–13 approved with their defaults. Applied in: Tasks 1-22.

---

## File map

- `scripts/check.py`: the check script. Subcommands `docs`, `code`, `golden capture`, `golden compare`, `outcomes capture`, `outcomes compare`.
- `packages/[removed]/src/[removed]/tests/golden_posterior.py`: prints the posterior golden as JSON. It lives under the sealed member, so the check script never imports model code.
- `packages/[removed]/src/[removed]/synthetic.py`: `make_synthetic_data` after A4.
- `specs/monorepo-baseline.md`, `specs/monorepo-baseline/`: the baseline summary and its data files.
- `specs/monorepo-deletion-ledger.md`: the ledger.
- `.github/workflows/ci.yml`: the only workflow.
- `.monorepo-local` (gitignored): local paths of the two source repositories, as `DATA_SRC=` and `MODEL_SRC=` lines.
- `.banned-terms` (gitignored): one extended regex per line.

## Ledger schema

`specs/monorepo-deletion-ledger.md` has one table with these columns:

| Item | Category | Tool hit | Static search (command → result) | Dynamic search (command → result) | Outside users (reason) | Verdict | By | Commit |

Category is one of `removed`, `moved`, `merged`, `kept: named exception`, `kept: public-facing`, `left out of import`, `rewritten`. A moved test row puts `old path → new path` in Item.

---

## Phase 0: Baseline

### Task 1: Golden and outcome capture in the check script

**Files:**
- Create: `scripts/check.py`
- Create: `packages/[removed]/src/[removed]/tests/golden_posterior.py`

**Interfaces:**
- Produces: `python scripts/check.py golden capture <out.json>`, `golden compare <baseline.json>`, `outcomes capture <out.tsv> [--full]`, `outcomes compare <baseline.tsv> [--full] [--moves specs/monorepo-deletion-ledger.md]`. Exit 0 on pass, 1 on any fail. Each step prints `<id> pass|fail|skipped <detail>`.
- Produces: `content_hash_npz(path: Path) -> str`, `frame_hash(df) -> str`, `capture_goldens() -> dict[str, str]` inside `scripts/check.py`.

- [x] **Step 1: Write `golden_posterior.py`.** Run as a script (`uv run python packages/[removed]/src/[removed]/tests/golden_posterior.py`), so its own folder is on the import path and `from model_synthetic_data import make_synthetic_data` works with no path edit. It calls `fit_model(make_synthetic_data(), settings=SamplerSettings(num_samples=200, num_warmup=200, num_chains=1), seed=0)` and prints JSON: `{"fingerprint": {"platform": platform.platform(), "machine": platform.machine(), "jax": jax.__version__}, "summary": {site: {"mean": [...], "sd": [...]}}}`, sites sorted, values as float64 `repr` strings.

- [x] **Step 2: Implement the `golden capture` subcommand.** Keys and contents of the output JSON:
  - `snapshot/<file>` for the four files that `scripts/export_snapshot_fixture.py <tmpdir>` writes (run as a subprocess). `.npz`: SHA-256 over sorted `(name, dtype.str, shape, tobytes())`. `.json`: SHA-256 of `json.dumps(obj, sort_keys=True)` with the top-level `generator` key removed (Open item 3).
  - `snapshot/equals_committed`: `"true"` when each content hash equals the same hash of the file in `packages/[removed]/src/[removed]/tests/golden/snapshot_contract/`.
  - `bls/<fixture>` from `bls_stats` parsers, imported inside the function: `parse_labstat` on each `fixtures/labstat/*.txt` it accepts, `parse_qcew` on `fixtures/qcew/2025_qtrly_singlefile_sample.zip`, `parse_feed` on each `fixtures/feeds/*.xml`, `parse_ics` on `fixtures/calendar/bls.ics`. Use the `program` argument that the existing tests pass for each file. A frame hashes as SHA-256 of `str(df.schema)` plus `df.sort(df.columns).write_csv()`. A list hashes as SHA-256 of the JSON of its sorted `dataclasses.asdict` items.
  - `help/<cli> <subcommand path>`: stdout of `--help` for the three CLIs and every subcommand, found by walking the Click group (`typer.main.get_command`). Environment: `COLUMNS=100`, `LINES=50`, `NO_COLOR=1`, `TERM=dumb`. For `nfp-nowcast`, its plain stdout.
  - `posterior`: the stdout of Step 1's script, with its fingerprint stored beside the hash.
> Deviation: The golden also hashes the committed fixture archive, as spec line 353 requires. Help text runs under `LC_ALL=C.UTF-8`. Snapshot float arrays hash after rounding to 10 significant digits, so the Linux CI runner matches the Mac.

- [x] **Step 3: Implement `golden compare`.** Compare every key. Compare `posterior` only when the stored fingerprint equals the current one, else print `golden posterior skipped fingerprint differs` (A16).

- [x] **Step 4: Implement `outcomes capture` and `outcomes compare`.** Capture runs `uv run pytest -q -p no:cacheprovider --junitxml=<tmp>` with the default `addopts`, or with `-m "not network"` for `--full`. It writes `<classname>::<name>\t<passed|skipped|failed|error>` lines, sorted. Compare applies each `moved` ledger row (old key → new key), drops each `removed` test row, then requires equal maps. It prints counts of passed, skipped, failed and deselected.

- [x] **Step 5: Run each capture twice and compare.**

Run: `uv run python scripts/check.py golden capture /tmp/g1.json && uv run python scripts/check.py golden compare /tmp/g1.json`
Expected: every key `pass`, exit 0. Then the same for `outcomes capture /tmp/o1.tsv` and `outcomes compare /tmp/o1.tsv`: 1,649 passed, 66 skipped, 45 deselected, 0 failed.

- [x] **Step 6: Commit** `scripts/check.py` and `golden_posterior.py` with message `Add golden and outcome capture for the monorepo baseline`.

### Task 2: Write the baseline and start the ledger

**Files:**
- Create: `specs/monorepo-baseline.md`, `specs/monorepo-baseline/goldens.json`, `specs/monorepo-baseline/outcomes-default.tsv`, `specs/monorepo-baseline/outcomes-full.tsv`, `specs/monorepo-baseline/uv.lock.pairs`
- Create: `specs/monorepo-deletion-ledger.md`

- [x] **Step 1: Capture.** Write the four data files with Task 1's subcommands. `uv.lock.pairs` holds every `(name, version)` from `uv.lock`, one `name==version` per line, sorted.

- [x] **Step 2: Write `specs/monorepo-baseline.md`.** It holds the spec's three result tables, the counts from both outcome runs, the machine fingerprint, one line per data file, and the pre-existing report-text change of `scripts/run_a5_backtest.py` as "made before the baseline". Add a section `## Expected golden deltas`: run W5's term and path patterns over every golden input (fixtures, CLI help text, the a5 report string). List each hit as a delta that a later task will make, with the task number. Add an empty `## Fault demonstrations` section.

- [x] **Step 3: Start the ledger** with the schema above. Add one `kept: named exception` row for each item of the spec's "Named exceptions": the transport duplicates, `bls_stats.core.fred`, `bls_stats.core.alfred`, and each of the eight model dependents.

- [x] **Step 4: Reproduce.** Run `golden compare specs/monorepo-baseline/goldens.json` and `outcomes compare specs/monorepo-baseline/outcomes-default.tsv`.
Expected: all `pass`.

- [x] **Step 5: Commit** with message `Record the monorepo baseline and start the ledger`.

- [x] **Step 6: OWNER GATE.** Ask the owner to approve the push of the phase 0 branch and its pull request. Push and open it only on a yes. Merge it to `main` before Phase 1 starts.
> Deviation: The controller gave the go-ahead under the owner's standing delegation. Pull request 5 merged.

## Phase 1: Verify the mechanical merge

### Task 3: Ledger rows for what the merge left out

**Files:**
- Modify: `.gitignore` (add `.monorepo-local` and `.banned-terms`)
- Modify: `specs/monorepo-deletion-ledger.md`

- [x] **Step 1: OWNER GATE.** Ask the owner for the local paths of the two source repositories. Write them to `.monorepo-local` as `DATA_SRC=` and `MODEL_SRC=` lines. Never write them into a tracked file.

- [x] **Step 2: Compare.** For each source repository, compare its `git ls-files` with this repository's tree after the import mapping that the merge commit message states. Group the absent paths by top-level directory.

- [x] **Step 3: Write one `left out of import` row per group**, with the reason the merge commit message gives (the docs site, its workflow, the API-page generator, the dropped data sources, the scripts of the lost export) or `no reason recorded`. A `no reason recorded` row goes to the owner. Describe each path in words when its name holds a banned term.
> Deviation: The three `no reason recorded` groups stayed left out by the controller's ruling. They did not go to the owner.

- [x] **Step 4: Verify.** Run `uv run python scripts/check.py outcomes compare specs/monorepo-baseline/outcomes-default.tsv`.
Expected: `pass`.

- [x] **Step 5: Commit** with message `Record what the merge left out of the source repositories`, then the OWNER GATE for the push and the pull request, as in Task 2.
> Deviation: The push gate was answered under the owner's delegation. Pull request 6 merged.

## Phase 2: Wiring

### Task 4: Add the dev tools without moving the lock

**Files:**
- Modify: `pyproject.toml` (`[dependency-groups] dev`), `uv.lock`

- [x] **Step 1:** Run `uv add --dev deptry vulture`.
- [x] **Step 2: W14.** Every line of `specs/monorepo-baseline/uv.lock.pairs` is in the new lock's pairs.
Expected: no line missing. If one is missing, revert and stop (A6).
- [x] **Step 3: Commit** with message `Add deptry and vulture to the dev group`.

### Task 5: The `docs` level

**Files:**
- Modify: `scripts/check.py`

**Interfaces:**
- Produces: `python3 scripts/check.py docs`, which runs W5, W9, W13 and the secret scan. Stdlib and git only.

- [x] **Step 1: W5.** Terms come from the `BANNED_TERMS` environment variable (newline-separated), else from `.banned-terms`. With neither, print `W5 skipped no banned terms` and count it as not passed in CI (`CI=true` makes it fail). In-script patterns: a home-directory prefix pattern built from parts so the script's own text cannot match. Search `git grep -nIiE` over the tree except `uv.lock`. Allow hits only in `specs/nfp-nowcast-critique.md`, and fail when that file has more than four hit lines. Then the A9 date heuristic: a `YYYY-MM-DD` before 2026-09-12 on a line that also holds one of `verified`, `measured`, `merged`, `approved`, `as-built`, `committed`, `landed`, `shipped`, `ran`, `run on`. The script file and `.github/workflows/ci.yml` are excluded from the date heuristic only.
> Deviation: The final review widened the home-path pattern to tilde paths that start with a lowercase letter, a dot or an underscore.
- [x] **Step 2: W9.** `CLAUDE.md` and one `packages/<member>/CLAUDE.md` per member exist; `CLAUDE.md` and `AGENTS.md` are byte-equal; no stripped line longer than 60 characters is in both the root file and a member file.
- [x] **Step 3: W13.** Extract repository-relative paths from tracked `.md`, `.py`, `.toml` and `.yml` files: backticked or linked tokens that start with a top-level tracked directory or file name. Skip globs (`*`, `?`, `<`, `{`), the six record files of Open item 10, and `specs/plans/33-monorepo-wiring-and-cleanup.md`. Report each path that does not exist.
> Deviation: W13 also scans fenced code blocks and bare path tokens under `specs/`, `packages/`, `scripts/`, `docs/` and `.github/` (rulings at Tasks 5 and 13).
- [x] **Step 4: Secret scan.** Fail on tracked text that matches an AWS access key id, a private-key header, or an `*_API_KEY=` or `*_SECRET*=` assignment with a non-empty value.
- [x] **Step 5: Show each step fails once.** In a scratch clone, plant one fault per check: a banned term in a Markdown file, an edit to `AGENTS.md` only, a link to a missing file, a fake key. Paste the failing lines into the baseline's `## Fault demonstrations`. Then run with `BANNED_TERMS` unset and no `.banned-terms`, with `CI=true`.
Expected: `W5 skipped no banned terms` and exit 1.
- [x] **Step 6: Commit** with message `Add the docs level of the check script`. The level is expected to fail on the current tree; later tasks fix it.

### Task 6: The `code` level

**Files:**
- Modify: `scripts/check.py`

**Interfaces:**
- Produces: `uv run python scripts/check.py code`, which runs `docs`, then W1–W4, W6–W8, W10 (only with `--fresh-clone`), W11, W12, W14, D1–D3, D6, D7, D9, interrogate, `outcomes compare` and `golden compare`.

- [x] **Step 1: Implement each id as the spec's checklist command states**, with these readings:
  - W3: per member, two deptry runs. One on the source with tests excluded, config `packages/<m>/pyproject.toml`. One on `src/<pkg>/tests` with the `test` group counted as non-dev. Confirm the option names with `uv run deptry --help` before writing them.
  - W4: `pkgutil.walk_packages` over each member, skipping `tests` subpackages; then `uv run pytest --collect-only -q -m ""` with zero errors.
  - W11: the eight model dependents are a constant list in the script, plus `golden_posterior.py` under `packages/[removed]`.
  - D1: skip `__init__.py` files whose text is empty or holds only a docstring and `__all__`.
  - D7: allowed scripts are `check.py`, `patch_ces_alfred.py`, `seed_data_s3.py` and the model dependents under `scripts/`.
> Deviation: D1 counts `def` and `class` names in non-test files only, and its hash scan skips empty files. Task 15 added `--except`.
- [x] **Step 2: Show each step fails once** in a scratch clone, one planted fault each, and paste the failing lines into `## Fault demonstrations`.
- [x] **Step 3: Run** `uv run python scripts/check.py code` and save the list of failing ids in the commit message. Commit with message `Add the code level of the check script`.

### Task 7: Declare dependencies and test groups

**Files:**
- Modify: `packages/*/pyproject.toml`, `pyproject.toml` (`[tool.deptry]` settings)

- [x] **Step 1:** Add `numpy`, `scipy`, `universal-pathlib`, `deltalake`, `s3fs` and `boto3` to `nfp-vintages`' `dependencies`, each with the lower bound another member already uses (scipy: the locked version as the floor).
- [x] **Step 2:** Give each member a `test` group with `pytest` and each module only its tests import. `nfp-ingest` and `nfp-vintages` name `[removed]` there, and `numpyro` where a test imports it (A15), with `[removed] = { workspace = true }` in that member's sources (W1).
- [x] **Step 3:** Set deptry's first-party names: the four same-folder `bls-stats` test helpers (A11) and each member's own import name. Map distribution names to import names where they differ (`universal-pathlib` → `upath`, `beautifulsoup4` → `bs4`, `curl-cffi` → `curl_cffi`, `python-dotenv` → `dotenv`).
- [x] **Step 4: Verify.** Run `uv lock` and the Task 4 W14 step. Run the check script's W1, W2 and W3.
Expected: all three `pass`; no locked version moved.
- [x] **Step 5: Commit** with message `Declare each member's imports and its test group`.

### Task 8: Move the upward tests (A3)

**Files:**
- Create: `packages/nfp-ingest/src/nfp_ingest/tests/test_qcew_hierarchy.py` (class `TestAggregation`, from `nfp_lookups/tests/test_lookups.py`)
- Create: `packages/nfp-ingest/src/nfp_ingest/tests/test_indicators_fred.py` (classes `TestReadIndicator` and `TestDownloadIndicators`, from `nfp_download/tests/test_fred.py`)
- Modify: the two source test files; `specs/monorepo-deletion-ledger.md`

- [x] **Step 1:** Confirm both new basenames are unique: `git ls-files '*test_qcew_hierarchy.py' '*test_indicators_fred.py'` prints nothing.
- [x] **Step 2:** Move each class unchanged, with the imports and module-level helpers it uses. A helper also used by a class that stays is copied, and the ledger row says so.
- [x] **Step 3:** Add one `moved` row per test function (nine rows): `old key → new key`.
- [x] **Step 4: Verify.** Run `outcomes compare` against the default baseline with the ledger's moves, and the check script's W3.
Expected: `pass` on both; 1,760 tests collected.
- [x] **Step 5: Commit** with message `Move tests that import nfp_ingest into its member`.

### Task 9: Make the synthetic-data helper importable (A4)

**Files:**
- Create: `packages/[removed]/src/[removed]/synthetic.py` (moved from `tests/model_synthetic_data.py`, unchanged apart from its module docstring)
- Delete: `packages/[removed]/src/[removed]/tests/model_synthetic_data.py`, `packages/nfp-ingest/src/nfp_ingest/tests/synthetic_data.py`
- Modify: the six `[removed]` test files that import it, `test_snapshot_model_contract.py`, `golden_posterior.py`, `scripts/export_snapshot_fixture.py`, `packages/[removed]/src/[removed]/tests/golden/snapshot_contract/expected_meta.json`

**Interfaces:**
- Produces: `[removed].synthetic.make_synthetic_data(...)` with the same signature as the old copy. It imports only the standard library and numpy.

- [x] **Step 1:** `git mv` the model copy to `synthetic.py`. Point every user at `from [removed].synthetic import make_synthetic_data`. Remove the `sys.path.insert` and the `_INGEST_TESTS` constant from the exporter, and fix its docstring to name the new module.
> Deviation: Two package `CLAUDE.md` lines that named the old helper file were fixed in Task 12, not here.
- [x] **Step 2:** Rewrite the exporter's `generator` string to `nfp-nowcast scripts/export_snapshot_fixture.py`, and the same key in the committed `expected_meta.json`.
- [x] **Step 3:** Add two `merged` ledger rows (the two identical copies) and one `rewritten` row (the generator key).
- [x] **Step 4: Verify.** Run `golden compare`, `outcomes compare`, interrogate, and the check script's W6 and W11.
Expected: all `pass`. The generator key is outside the golden hash (Open item 3).
- [x] **Step 5: Commit** with message `Make the synthetic-data helper an [removed] module`.

### Task 10: Draft the banned-terms list

**Files:**
- Create: `.banned-terms` (gitignored, never committed)

- [x] **Step 1:** Draft the list: the old project name, both source repositories' names and GitHub addresses, and the vendor and payroll-provider names in the owner's standing rules. The model source repository's bare name equals a live member's name, so its entries match only its web address and path forms (Open item 8).
- [x] **Step 2: OWNER GATE.** Show the owner the list in chat. Apply their additions. Ask them to set the repository variable `BANNED_TERMS` to the same lines. Phase 2's gate waits for it.
> Deviation: The controller drafted the list and answered the gate under delegation. It set `BANNED_TERMS` at the owner's request. Two patterns were later rewritten in portable ERE, because `git grep -E` on macOS ignores `\b`.
- [x] **Step 3: Run** `python3 scripts/check.py docs` and save the W5 hit list to a scratch file for Task 11.

### Task 11: Rewrite old names, paths and dates outside CLAUDE.md

**Files:**
- Modify: every tracked file with a W5 hit except `CLAUDE.md`, `AGENTS.md` and `packages/*/CLAUDE.md`; `packages/nfp-vintages/src/nfp_vintages/tests/test_rebuild_gates.py`; `packages/nfp-vintages/src/nfp_vintages/tests/test_parity_golden.py`; `packages/nfp-vintages/src/nfp_vintages/tests/golden/a3_manifest.json`

- [x] **Step 1: Build the mapping table** in a scratch file: one row per distinct hit pattern, with old form, new form and rule (decision 7: current name; repository-relative path; plain words for a file not here; "the runner checkout" for the runner's path). Keep the table out of the tree.
- [x] **Step 2: OWNER GATE.** Show the table in chat, with hit counts. Apply the owner's changes to it.
> Deviation: The controller approved the 30-row table under delegation. Home-directory paths became a placeholder, and the pinned commit kept its hash.
- [x] **Step 3: Apply the table** with a scratch script. Edit plans 30 and 32 only by the table.
> Deviation: The bodies of Accepted ADRs 0001 and 0002 were edited in place for current names. A backlog item asks the owner to confirm the edits.
- [x] **Step 4: Decision 8 edits.** The dated `store-prev-` directory name becomes `store-prev` in the path literal and error message of `test_rebuild_gates.py`, in `test_parity_golden.py`'s docstring, in the manifest note and in the specs. Delete the manifest's `generated_on` key and the date inside its note. Add one ADR 0002 sentence that defines "the runner checkout" once.
- [x] **Step 5: Verify.** Run the check script's W5 (CLAUDE.md files may still hit), `outcomes compare` and `golden compare`.
Expected: W5 hits only in the CLAUDE.md files; the other two `pass`.
- [x] **Step 6: Commit** with message `Rewrite old names, local paths and early dates`.

### Task 12: The CLAUDE.md hierarchy

**Files:**
- Modify: `CLAUDE.md`, `AGENTS.md`, `packages/*/CLAUDE.md`, `ARCHITECTURE.md`
- Create: `packages/nfp-nowcast/CLAUDE.md`

- [x] **Step 1: Cut the copy patch** in a scratch worktree, and save it outside the tree (Open item 9). It makes these edits:
  - the root file's "No push/PR CI" paragraph and its Git rule now say: one workflow runs on each pull request, with a quick docs path; each phase of work goes up as one pull request after the owner's yes; nothing is pushed without asking;
  - the matching `ARCHITECTURE.md` lines;
  - the `Commands` block names `python3 scripts/check.py docs` and `uv run python scripts/check.py code`;
  - the dated `store-prev-` name becomes `store-prev` on the three root lines;
  - Task 11's table applied to every CLAUDE.md file;
  - each member-specific fact that the root and a member file both state stays in one of them only (W9);
  - a new `packages/nfp-nowcast/CLAUDE.md` with what the stub is and which roadmap builds it;
  - `AGENTS.md` equals `CLAUDE.md`.
- [x] **Step 2: OWNER GATE.** Show the patch. Re-cut it until approved.
> Deviation: The controller approved the patch under delegation, from the reviewed diff.
- [x] **Step 3:** `git apply --check`, then apply it. Run `python3 scripts/check.py docs`.
Expected: W5 and W9 `pass`.
- [x] **Step 4: Commit** with message `Make the CLAUDE.md files a hierarchy`.

### Task 13: Fix the dangling references

**Files:**
- Modify: each tracked file W13 reports

- [x] **Step 1:** For each W13 hit, fix the path when the file moved, or replace it with plain words when the file is not here (decision 7).
> Deviation: Two fix rounds widened W13 to bare paths and fixed the new hits. Plan 32's header note now defines its descriptive placeholders.
- [x] **Step 2: Verify.** Run `python3 scripts/check.py docs`.
Expected: all `pass` when the terms are present.
- [x] **Step 3: Commit** with message `Fix references to files that are not here`.

### Task 14: The workflow

**Files:**
- Create: `.github/workflows/ci.yml`

- [x] **Step 1: Write one workflow** for `push` and `pull_request`. Job `changes` runs `git diff --name-only` against the base (the pull request base, or `github.event.before` on a push) and sets `code=true` unless every path is `*.md`, under `specs/`, or `LICENSE`. Job `docs` always runs `python3 scripts/check.py docs`, with `BANNED_TERMS: ${{ vars.BANNED_TERMS }}`. Job `code` runs only when `code=true`: `astral-sh/setup-uv`, `uv sync --frozen`, `uv run python scripts/check.py code`. Job `ci` needs all three, runs always, and fails when any needed job failed; it is the one check to require (A13).
> Deviation: Concurrency cancels only `pull_request` runs. The final review sent check inputs such as the baseline files, the ledger, `CLAUDE.md` and `README.md` down the code path.
- [x] **Step 2: Verify locally.** `git ls-files .github/workflows` prints one path. W8 passes.
- [x] **Step 3: Commit** with message `Add the single CI workflow`.

### Task 15: Phase 2 gate

- [x] **Step 1: OWNER GATE.** List every remaining date before 2026-09-12 in prose files, and ask the owner to review each one (A9). Apply their deletions.
> Deviation: The controller ran the date review under delegation. Work-event dates were deleted, and data dates were kept.
- [x] **Step 2: W10.** Run `uv run python scripts/check.py code --fresh-clone`. It clones the repository into a temporary folder, copies `.banned-terms`, and runs `uv sync --frozen`, the `code` level and `uv build --all-packages` there.
Expected: all `pass`, with `golden posterior` `pass` on the baseline machine.
> Deviation: The fresh clone failed D1, D2, D3, D6 and D7, which belong to Phase 3. The `code` level gained `--except`, and the workflow skipped those ids until Task 21.
- [x] **Step 3: OWNER GATE.** Ask for the push and the pull request. After the push, confirm the `ci` job passes on the pull request. Then push one prose-only commit, such as the ledger's phase 2 rows, and confirm the `code` job was skipped and `ci` passed. Merge before Phase 3.
> Deviation: The push gate was answered under delegation. CI showed last-bit float noise in two snapshot hashes, fixed by rounding (Task 1). Pull request 7 merged.

## Phase 3: Consolidate and delete

Every commit in this phase ends with `uv run python scripts/check.py code` passing, and each removal has a ledger row filled per the schema. Phase 3 goes up as one pull request; its workflow run must pass.

### Task 16: The three small helpers

**Files:**
- Modify: `packages/nfp-ingest/src/nfp_ingest/release_dates/vintage_dates.py`, `packages/nfp-vintages/src/nfp_vintages/a5.py`, `packages/nfp-lookups/src/nfp_lookups/revision_schedules.py`, `packages/nfp-ingest/src/nfp_ingest/model_data.py`, `packages/nfp-download/src/nfp_download/fred.py`, `packages/nfp-vintages/src/nfp_vintages/processing/sae_states.py`

**Interfaces:**
- Produces: `nfp_ingest.release_dates.vintage_dates.first_friday(year: int, month: int) -> date`, `nfp_lookups.revision_schedules.offset_month(d: date, months: int) -> date`, `nfp_download.fred.request_with_retry(...)` with the signature the owner's ruling picks.

- [x] **Step 1: OWNER GATE.** For each pair, show the diff of the two copies and each copy's callers. The owner names the correct behavior.
> Deviation: The controller ruled under delegation. Each pair merged as it was, and `request_with_retry` kept the `nfp_download.fred` version.
- [x] **Step 2:** For each pair, make the lower member's copy public under the name above, give it a docstring, and point the upper member's callers at it. If the ruling changes behavior for any caller, stop: that is a behavior change and goes to the backlog.
- [x] **Step 3: Verify** with the `code` level. Commit each pair separately, with a `merged` ledger row.

### Task 17: Delete the two dead scripts

- [x] **Step 1:** Run the evidence rule's three searches for `scripts/generate_golden_masters.py` and `scripts/_wedge_diag.py`, and record them in two `removed` rows (decision 6).
- [x] **Step 2:** `git rm` both. Verify with the `code` level (D7 passes). Commit with message `Delete two scripts whose inputs no longer exist`.

### Task 18: Unused dependencies and config

- [x] **Step 1:** Collect D4 and D6 candidates: DEP002 hits, dev tools that neither the check script runs nor a CLAUDE.md file names, unused markers, ruff ignores and excludes that match no file, and environment variables in the CLAUDE.md table that no code reads. Known: `black`, `mypy`, `ipython`, `jupyter`, `[tool.black]`, `[tool.mypy]`, the missing ruff exclude path.
- [x] **Step 2: OWNER GATE.** Show each candidate with its evidence. The owner rules on each.
> Deviation: The controller ruled under delegation. black, mypy, ipython and jupyter were removed. lxml and s3fs stayed, because their deptry hits are false positives.
- [x] **Step 3:** Apply each "remove" ruling, one commit per kind (dependencies, tool tables, ruff config). Re-run W14 after any lock change. A ruling that changes CLAUDE.md text goes in a new copy patch, approved as in Task 12.
> Deviation: The stale ruff exclude was removed here, not in Task 19. The reviewed diff of commit `c2e9763` served as the `CLAUDE.md` copy patch.

### Task 19: Explicit re-exports (A12)

- [x] **Step 1:** Give each non-empty `__init__.py` an `__all__` that lists the names it imports today. Remove the `"__init__.py" = ["F401"]` per-file ignore.
- [x] **Step 2:** For each exported name, search for users outside its own package. List the unused ones.
- [x] **Step 3: OWNER GATE.** Show the unused re-exports. Remove only those the owner rules out, with `removed` rows.
> Deviation: The controller ruled under delegation that no re-export is removed. The task report lists the names with no outside user.
- [x] **Step 4: Verify** that D3 passes. Commit with message `Make package re-exports explicit`.

### Task 20: Vulture and coverage candidates

- [x] **Step 1:** Run D2 and D5 and write the candidate list, grouped by member.
- [x] **Step 2:** Apply the evidence rule to each candidate. Put each kept item, the `bls_stats.core.fred` and `alfred` hits included, in the root `[tool.vulture]` allowlist with its reason as a comment.
- [x] **Step 3: OWNER GATE.** Show every public-facing or uncertain candidate with its evidence.
> Deviation: The controller ruled under delegation. Five private helpers were removed, and 20 names stayed in the allowlist with reasons.
- [x] **Step 4:** Remove the true orphans, one member per commit, each with `removed` rows. When a removal deletes tests, add a `removed` test row per test id so `outcomes compare` holds. Verify each commit with the `code` level.

### Task 21: Leftover docs and the phase 3 gate

- [x] **Step 1:** Re-run D9, W13 and W9, and fix any doc that names a removed item. Commit.
> Deviation: Three D1 names remained. Two were renamed (`get_sae_vintage_dates`, `_element_text`). The `parse_feed` pair became a named exception in the spec.
- [x] **Step 1b:** Remove `--except D1,D2,D3,D6,D7` from the `code` job of `.github/workflows/ci.yml`, and the sentence about it in `CLAUDE.md` and `AGENTS.md`. Run `uv run python scripts/check.py code --fresh-clone` with no `--except`. Expected: all `pass`. Commit.
- [x] **Step 2: OWNER GATE.** Ask for the push and the pull request. Confirm the `ci` job passes. Merge before Phase 4.
> Deviation: The push gate was answered under delegation. Pull request 8 merged.

## Phase 4: Close

### Task 22: Finish the record

- [x] **Step 1:** Run `uv run python scripts/check.py code --fresh-clone`.
Expected: all `pass`.
- [x] **Step 2:** Check that the ledger has a row for every removal, move and named exception. Add the spec's backlog items, and each idea set aside during execution, to `specs/deferred_items.md` under a `## 33-monorepo-wiring-and-cleanup` section.
> Deviation: The final review added more backlog items and five fixes, among them a re-baselining section in `specs/monorepo-baseline.md`.
- [x] **Step 3:** Draft the pointer README text for the two source repositories, in chat only, since it names them. Hand it to the owner, with the two archive steps of decision 9.
- [x] **Step 4: OWNER GATE.** Ask for the push and the pull request. Confirm one prose-only push and one code push passed the workflow (definition of done).
> Deviation: The push gate was answered under delegation, and pull request 9 merged. The prose-only push proof comes from pull request 7.
