# bls-stats merge, Stage S2.2c — The Live Seed Commit, Reparse and First Promotion Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: implement this plan task-by-task via subagent-driven-development (the default) — or executing-plans when your human partner chose inline execution at the handoff. Steps use checkbox (`- [ ]`) syntax for tracking.

> Roadmap: specs/nfp-nowcast-roadmap.md, Stage S2.2c — on plan completion, tick the stage and re-validate later stages against what shipped.

> 2026-12-13 (owner approved this note): nfp-nowcast is to be the repository of record, so the runner moves to an nfp-nowcast checkout, not the nfp-stats one. This plan's absolute paths name the nfp-stats checkouts. Before executing, rewrite them for the new checkout, using placeholders (`<checkout>`, `<runner-dir>`) in any text that is committed. The `alt-nfp` CLI is now `nfp-vintages`.

> 2026-12-13 (owner): the MkDocs site is removed: `docs/`, `mkdocs.yml`, the docs workflow and `scripts/gen_api_pages.py` are gone. Skip every step that edits `docs/` or runs `mkdocs build`. `interrogate` at 100% stays, as a local check (`uv run interrogate -c pyproject.toml packages`).

**Goal:** Split the live root from the development store (ADR 0001). Then run S2.2b's live
procedure on the live root as S2.2c's promotion (ADR 0002):
- seed each program at plan 25's `T₀`;
- parse every pending vintage since;
- move the runner to the merge, whose daily cycle then parses, with `store maintain` on Sundays.

Then check the first scheduled cycle and record it, as L6's was.

**Why S2.2c is planned now.** The roadmap puts S2.2c after S2.3's completion and a resume. The
owner (2026-09-28) had it planned before S2.3 completes, with no roadmap resume in between, as
plan 31 ran S2.4 ahead. This plan is committed on `main` before the runner's 11:00 ET cycle of
2026-09-29. Its code goes on a worktree branch, which merges only after plan 30's Completion.
Plan 30's Task 11 runs after that cycle and sets the JOLTS state rule the seed's counters follow.
Its outcome is a named input (below), which Task 4 reads, not a value this plan assumes.

**Revised 2026-09-28**, the same day, over the first draft (`7fd9cb4`):
- **ADRs 0001 and 0002.** The owner's two records (Proposed, accepted with this plan: I6) make
  the dev-store split this plan's first code and first live change, and the runner's move the
  first promotion (Owner decisions).
- **The review.** An Opus review of the first draft found 1 Critical, 3 Important and 11 Minor
  issues. All are folded in (Findings 15).

**Architecture:** Four parts.
1. **The branch** (Tasks 0–3, 5 and 6), in `.claude/worktrees/s2.2c-live`:
   - the split's two scripts, `scripts/refresh_dev_store.sh` and `scripts/promote_runner.sh`,
     test-first;
   - the `real_store` tests that read `ledger/release_event`, which the Exit requires and M13
     and the root `pyproject.toml`'s marker text say this stage adds;
   - the docs, in two commits: the split's (M10, P10, the root `CLAUDE.md`'s table, `cli.md`'s
     runner), then the seeded root and the promoted runner in the present tense;
   - the whole-branch review;
   - a full rehearsal on a dev-store clone at the branch's tip. It seeds and reparses all four
     programs through S2.3's `classify` and counters, and measures each peak against Req 12's
     14 GiB.
2. **The split** (Task 4, after plan 30's Completion):
   - the runner's `.env` becomes its own copy, naming the live root;
   - `data/dev-store` is cloned from the live root;
   - the main checkout's `.env` names the dev store.

   From then on no development command reaches the live root by default.
3. **The promotion** (Tasks 7–10, on `main`, in one sitting, on the owner's go-ahead):
   - merge the branch, giving `X`;
   - `pause` the agent, and clone the live root for rollback;
   - `backfill` and `reparse --pending` each program through `promote_runner.sh run`, from the
     main checkout at `X`;
   - `move` the runner to `X`, run its `doctor`, install the Sunday line, and `resume`;
   - kickstart one cycle and check it;
   - refresh the dev store and run the gates on it.
4. **The first scheduled cycle** (Task 11), checked against its log the next day (the Exit's last
   clause and ADR 0002's). Completion follows it.

   C11's CES half is a follow-up after Completion, on `main`, once 2026-10-02's cycle has run
   (ADR 0002).

**Tech Stack:** Python 3.12 in the uv workspace: polars 1.41.2, deltalake 1.6.5 and pytest. The
two scripts run under macOS's `/bin/bash` 3.2. macOS supplies `/usr/bin/time -l`, `cp -c` (APFS
clones), `launchctl` and `plutil`. The runner is a detached worktree with its own `.venv`
(bls-stats alone).

**Task count:** Tasks 0–11 plus Completion: thirteen items, under the owner's limit of 14 (the
14-task rule). The C11 follow-up is not a task: it runs after Completion.

**Requirements:**
- `specs/bls-stats-merge-roadmap.md`: the S2.2c entry, whose Exit this plan meets clause by clause
  (Global Constraints → Exit map); the resume notes after S2.2b (Task 13's two behaviours; M1 met
  before the move); the 14-task rule and the Stage-spec stamp.
- `specs/adr/0001-split-the-live-root-from-the-dev-store.md` and
  `specs/adr/0002-promote-the-runner-at-every-stage-exit.md` (the owner's; Owner decisions).
- `specs/completed/bls-stats-merge-s2.2b.md`:
  - C4, whose exit codes the live commands share;
  - C5, the seed and `backfill`;
  - C6, `reparse`;
  - C7, `_calendar` marking;
  - C10, the findings transitions and N6's way out;
  - C12, `store maintain` and the Sunday line;
  - C18, the rehearsal steps this plan's rehearsal mirrors (Planned departure 7);
  - Handoff, the live procedure;
  - Rollout note.
- Plan 29 (`specs/plans/completed/29-bls-stats-merge-s2.2b.md`): the Handoff; Task 12's rehearsal
  record (the numbers to compare against); Task 13's review fixes.
- The S2.3 spec and plan 30, at their `completed/` paths once plan 30 retires: the Handoff (the
  permanent counters, declaring is once, the state rule, the way out, C11's CES half) and Task
  11's records.
- `specs/bls-stats-spec.md`: Req 7a (one writer), Req 12 and F4 (14 GiB), Req 14 (the seed, #12),
  Req 26 (the commands and the schedule, as amended), the Rollout note (between the capture stage
  and Req 11; A10 as applied).
- `specs/bls-stats-merge.md`: M10 and P10 (amended here, Task 3), M13 as amended (the `real_store`
  skip rule), P1 and P2.
- `specs/deferred_items.md`: the quick-fix review's "Nothing schedules `store maintain`"; plan
  29's M1 (done 2026-09-26); "No command abandons a failed vintage" (held).
- `docs/bls-stats/cli.md`, "Scheduling the daily cycle": the runner worktree, the agent and the
  Sunday line.

## Owner decisions

The brief (owner, 2026-09-28) is normative:
- **Early start.** S2.2c is planned now, before S2.3 completes, without a roadmap resume after
  S2.3, as plan 31 ran S2.4. This plan is committed on `main` before 2026-09-29 11:00 ET. Any
  test code goes on a worktree branch merged after plan 30's Completion. Plan 30's Task 11
  (`JOLTS_STATE_RULE`, C10 and C11) runs on `main` after the 2026-09-29 11:00 ET cycle, and its
  outcome is a named input.
- **Reads of the real root** go only through `read_table` and `open_vintage`, outside 10:45–11:30
  ET (owner default 12 says how the tests, checks and clones read it). No `bls-stats` command
  runs against it except this plan's live steps, on the owner's go-ahead.
- **Network and downloads.** No network except as approved. The only requests are:
  - the agent's own cycles: Task 10's kickstart and the scheduled ones;
  - `doctor`'s one `HEAD` request to `download.bls.gov` (Task 10), which the go-ahead names.
- **Git.** Stage explicit paths, check `git diff --cached --name-status` before each commit, and
  push nothing.

The owner's answers at planning (2026-09-28), all the recommended options:
1. **Runner target: `main` after S2.3's Completion.** Here that is `X`, the merge of this plan's
   branch into `main` once plan 30 has completed. Its code is S2.3's completed `main` with this
   plan's scripts, tests and docstrings.
2. **Rollback: yes, kept until the first cycle.** An APFS clone of the live root, taken right
   after `pause` and before the live `backfill`. It is kept until the first cycle after the move
   checks clean, and then the owner deletes it. This plan reads that cycle as the first scheduled
   one (Task 11), the later of the kickstart and it.
3. **Rehearsal: full, at the target commit.** All four programs, `backfill` then `reparse
   --pending` through `classify`, on a dev-store clone, at the code the runner moves to. Each peak
   is measured against 14 GiB. ADR 0002 makes this rehearsal mandatory before every promotion.
4. **Timing: before CES's 2026-10-02 release.** The live procedure runs on the afternoon of
   2026-09-29 or on 2026-09-30, right after plan 30's Completion.

**ADRs 0001 and 0002** (owner, 2026-09-28; Proposed at planning, Accepted with this plan, I6):
- **0001, the split.**
  - The repository-root `.env` names `data/dev-store`, a copy-on-write clone of the live root.
    `scripts/refresh_dev_store.sh` recreates it: it clones to a sibling, renames, prints the
    newest `first_observed_at`, and refuses inside the agent's slot.
  - The live root is named only by the runner's own `.env`, a copy rather than a link, and by
    `scripts/promote_runner.sh`. That script sets `NFP_STORE_URI` explicitly, pauses the agent,
    runs a stage's live steps, moves the runner and resumes.
  - A worktree that must write clones its own dev store.
  - "S2.2c's plan makes the split its first task and its runner move the first promotion."
  - Plan 30's Task 11 runs first, on the root as that plan wrote it.
- **0002, the promotion.**
  - Every stage from S2.2c on ends with a promotion, in this order:
    1. pause the agent;
    2. run the stage's live steps;
    3. move the runner to the stage's merge, and `uv sync` it;
    4. run `bls-stats doctor`;
    5. resume;
    6. check the next scheduled cycle against its log.
  - No Exit gates on a future BLS release. A probe of a future capture is a follow-up on `main`
    that gates the stage's record, never its merge.
  - The rehearsal on the dev store before each promotion stays mandatory.

How this plan applies them:
- **The split.** The two scripts are Task 1, the plan's first code. The split's environment
  change is Task 4, the first step after plan 30's gate (Planned departure 8).
  - `promote_runner.sh` reads the live root from the runner's `.env`, the one file that holds
    the path. So does `refresh_dev_store.sh`.
  - Both scripts refuse a runner `.env` that is a link. Before the split it links to the
    development checkout's.
- **The promotion** follows 0002's order.
  - The live steps run before the move, from the main checkout at `X`, through
    `promote_runner.sh run`.
  - The first draft moved the runner first (its Planned departure 2). That order is dropped.
- **`doctor`** runs in the promotion. Its one `HEAD` request is named in the go-ahead.
- **Reads after the split.**
  - The gates and the `real_store` tests read the dev store, refreshed right before them
    (0001's "refresh, then probe").
  - The live root is read directly only by `check.py` and Task 11's run-table query, each with
    `ROOT=$(scripts/promote_runner.sh root)`.
- **C11's CES half** is a follow-up after Completion (Planned departure 6).

## Named inputs

Plan 30 and the owner settle these after this plan is written. Task 4 Steps 1–2 read each one and
record it; no step assumes a value.
- **I1, the JOLTS state rule:** `JOLTS_STATE_RULE` in
  `packages/bls-stats/src/bls_stats/native/footprint.py` on `main`, `"interim"` or `"national"`
  (plan 30, Task 11 Step 7). The seed's JOLTS state counters follow it and are permanent. The
  new tests pin no JOLTS state value, so they hold under either rule.
- **I2, the baseline counts:** plan 30's final gate records.
  - The producer suite, `<Bp> passed, <Dp> deselected`, from Task 11 Step 7 or Task 12.
  - The full gate, `<Bf> passed, <Sf> skipped, <Df> deselected`, from Task 12 Step 2.

  At planning (`07f015c`) they were `838 passed, 7 deselected` and `1734 passed, 1 skipped, 29
  deselected`. Every expected count in this plan is written as a delta from them.
- **I3, C11's CES half:** whether plan 30's Task 11 Step 6 recorded `ces: no routine event: C11's
  CES half goes to S2.2c (Handoff)`. Its 2026-09-28 record predicts it did. If so, the follow-up
  after Completion runs the check; if not, there is no follow-up.
- **I4, plan 30 retired:**
  - `specs/plans/completed/30-bls-stats-merge-s2.3.md` and
    `specs/completed/bls-stats-merge-s2.3.md` exist on `main`;
  - the roadmap's S2.3 entry is ticked.
- **I5, JOLTS's 2026-09-29 vintage:** captured by the runner, as plan 30's Task 11 Step 1 records.
  Plan 30 cannot complete without it (C10), and this plan's `parsed` check (Conventions) asserts
  its routine event.
- **I6, the ADRs accepted.** The owner commits, on `main`:
  - `specs/adr/0001-…` and `0002-…`, each with `- **Status:** Accepted`;
  - `specs/adr/README.md`'s index, saying so;
  - the root `CLAUDE.md`'s `decisions:` line.

  At planning all four were uncommitted, and both records Proposed. Task 4 needs I6 before it
  changes anything. Task 7's merge needs the owner's `CLAUDE.md` edit committed, because this
  branch edits the same file and `git merge` refuses to overwrite a local change.

## Owner defaults

The executor applies these unless the owner overrides them when reviewing this plan.

1. **A worktree for the branch.**
   - Where: `.claude/worktrees/s2.2c-live`, on the branch `s2.2c-live`, off `main`.
   - Its `data/` is a real directory of per-entry symlinks to the main checkout's `data/*`, and
     its `.env` a symlink to the main checkout's.
     - Both are gitignored: `.gitignore`'s `data/` matches directories only, so a bare `data`
       symlink would show as untracked.
     - The links let the full gate run there (plan 31's pattern).
     - The `.env` link names whatever the main checkout's `.env` names: the live root before Task
       4, the dev store after.
   - Tasks 0–3 may start as soon as this plan is committed. Task 4 waits for plan 30's Completion
     and I6.
2. **The live steps run through `promote_runner.sh run`,** from the main checkout at `X`, before
   the move (ADR 0002's order). `run`:
   - refuses unless the agent is paused, and unless the checkout is on `main` with no uncommitted
     code;
   - sets `NFP_STORE_URI` to the live root the runner's `.env` names, whatever the caller's
     environment says.

   After the promotion, an ad hoc write to the live root is the runner's own
   `.venv/bin/bls-stats`, between `pause` and `resume`. That covers the way out of a halt, and
   any `store maintain` that a Sunday missed. It runs the promoted code, where `run` would run
   whatever `main` holds.
3. **`launchctl`'s service-target forms,** as `docs/bls-stats/cli.md` gives them, inside the
   script:
   - `launchctl bootout gui/$(id -u)/com.alt-nfp-stats.sweep`;
   - `launchctl bootstrap gui/$(id -u) <plist>`;
   - `launchctl kickstart gui/$(id -u)/com.alt-nfp-stats.sweep`, the one form a plan step runs
     itself.
4. **`uv sync --frozen --offline --package bls-stats`** for the runner, as L6 ran it, inside
   `move`.
   - `move` refuses when `uv.lock` or a package's `pyproject.toml` changed since the runner's
     commit.
   - At planning neither had changed since `b50a254` (Findings 10).
5. **One kickstart after `resume`.**
   - As L6 did, Task 10 runs one hand cycle. It checks launchd's own environment, and its
     `calendar refresh` marks the `_calendar` vintages the same day.
   - The first scheduled cycle is checked the next day (Task 11), which is the Exit's clause and
     ADR 0002's.
6. **Stores and scratch.**
   - `data/dev-store` is the dev store the root `.env` names. `refresh_dev_store.sh` with no
     argument replaces it.
   - The rehearsal clone, `data/s2.2c/rehearsal/store`, and the rollback clone,
     `data/s2.2c/rollback/store`, are named destinations. The script refuses one that exists.
   - Other scratch goes under the main checkout's `data/s2.2c/` (gitignored):
     - the two helper scripts;
     - the `records.tsv` files, with each command's `.out` and `.err`;
     - the plist's backup.
   - The executor deletes neither named clone: the owner does.
   - Planning left `data/s2.2c/research/`, which execution reads none of.
7. **Durable tests and point-in-time checks stay apart.**
   - `test_native_live.py` asserts what stays true on the seeded root. The `check.py` stages
     assert what holds only at the moment (Conventions).
   - N6 is checked twice, on purpose:
     - the test asserts that no N6 finding is held unresolved, so a break later judged and
       resolved does not fail the suite for good;
     - the `seed` stage asserts that none exists at all, as C18 did.
8. **The docs land on the branch, in two commits.**
   - The split's commit is true from Task 4. The present-tense commit is true from Task 10, so a
     rollback of the promotion reverts that one alone.
   - Both merge right after the rehearsal's go-ahead.
   - The docs are in the present tense, with no new dated note (plan 30's rule 12). The S2.2b
     notes lose their "nothing has run" sentences, and `cli.md`'s plist becomes the Sunday line.
   - M10 and P10 take a dated amendment, with the ADR's decision date (Task 3).
   - The other specs take dated amendments at Completion, once the date and `X` are known.
9. **C11's CES half is a follow-up after Completion,** run after the 2026-10-02 cycle
   (ADR 0002). A deferred item tracks it.
10. **The first Sunday `store maintain`** (2026-10-04 at the earliest) is recorded later, as a
    deferred item, because nothing here waits for a Sunday. The rehearsal runs `store maintain`
    once on its clone.
11. **Offline by default.** Every `uv` command runs with `--offline`.
12. **How the live root is read.** The brief's rule is `read_table` and `open_vintage`, and the
    helper scripts keep to `read_table`. Some reads go further:
    - the tests (Task 2) read through the package's own readers, `native.tables`,
      `native.events`, `native.reads` and `findings.ledger`, which wrap `read_table` or scan the
      same Delta tables with Polars;
    - `check.py` scans `store/observation` and `store/current_state` with Polars;
    - the clones copy the root with `cp -c`, inside `refresh_dev_store.sh`;
    - plan 30's real-root guard (Task 6 Step 10) reads `ledger/file_vintage` with
      `pl.read_delta`, as that plan wrote it;
    - before Task 4, the tests read the live root through the `.env`. After it, the tests read
      the dev store, and only `check.py`, the clones and Task 11's query read the live root.

    Every one only reads, and never between 10:45 and 11:30 ET.
13. **The scripts' tests touch nothing real.**
    - The scripts have two test seams, `PROMOTE_RUNNER_DIR` and `PYTHON`.
    - Each test copies the scripts into a temporary repository and sets `HOME` to a temporary
      directory. It puts fakes of `date` and `launchctl` first on `PATH`.
    - So no test reaches the real runner, agent or store (M13), and the tests are unmarked.
14. **Timeouts for the live writes.**
    - Each live write is its own tool call.
    - Its timeout is at least 300000 ms, and at least twice the rehearsal's wall time for that
      command.
    - If that exceeds 600000 ms, run the call in the background and wait for the harness's
      notification.
    - A test run over a seeded store gets 600000 ms.

## Owner checkpoints

These are STOP steps: ask, and wait for an explicit answer. A live STOP (Tasks 8–10) leaves the
agent paused until the owner answers, or loaded if the STOP comes after `resume` (Conventions →
STOP rules).

| Where | Question |
|---|---|
| Task 0 Step 1 | This plan is not committed on `main`, or `s2.2c-live` or its worktree already exists. How to proceed? |
| Task 0 Step 5 | The baseline gate is not clean. Proceed, or investigate first? |
| Task 3 Steps 2 and 4 | A docs anchor did not match once. Show the anchor and the file's current lines. |
| Task 4 Step 1 | Plan 30 is not complete (I4), or the ADRs are not accepted and committed (I6). Stop here: Task 4 resumes when both hold, and the session does not wait. |
| Task 4 Step 3 | **The split's go-ahead.** May I give the runner its own `.env`, clone `data/dev-store`, and point the main checkout's `.env` at it now? |
| Task 4 Steps 4–7 | A split check fails. Diagnose with the owner; the split's own reversal is ADR 0001's (re-point `.env`, restore the link). |
| Task 5 Step 1 | `git merge main` into the branch conflicts. How to resolve? |
| Task 5 Step 4 | A review finding needs a decision: fix, defer or reject. |
| Task 6, any step | A rehearsal STOP (Conventions → STOP rules). Show the record: how to proceed? |
| Task 6 Step 12 | **The go-ahead.** May `s2.2c-live` merge into `main` and the promotion (Tasks 7–10) run now? This covers the plist edit, `doctor`'s `HEAD` request and the kickstart's BLS requests. |
| Task 7 Step 3 | `X`'s code differs from the rehearsed tip's. Re-rehearse at `X`? |
| Task 8 Step 1 | A data vintage landed on the live root since the rehearsal's clone. Re-rehearse first? |
| Tasks 8–10, any step | A live STOP (Conventions → STOP rules). Diagnose with the owner. The way out and the rollback run only on the owner's word. |
| Task 11 Step 3 | The first scheduled cycle is not clean. How to proceed? |
| Follow-up Step 3 | CES's event is not `routine`, or its declared `t_max` is not 2026 M09. How is it recorded? |

Push nothing. The owner pushes when they choose.

## Planned departures

At completion, record each of these as a `> Deviation (n):` note, with its reason.

1. **No stage spec.** S2.2b's spec designs the procedure and S2.3's supplies the counters, so the
   plan copies the stamp line into its header, as S0's did, and its design choices are the Owner
   defaults.
2. **The service-target `launchctl` forms** (owner default 3), not the Handoff's `gui/$UID
   <plist>`.
3. **A kickstart after `resume`** (owner default 5), which neither the Handoff nor ADR 0002 has.
   The scheduled cycle is still checked, in Task 11.
4. **A rehearsal and a rollback clone** (the owner's answers 2 and 3), which the Handoff does not
   have.
5. **The docs land on the branch before the live run** (owner default 8). M10 and P10 take their
   amendment there, dated by ADR 0001's decision, and the other specs at Completion.
6. **C11's CES half is a follow-up after Completion** (owner default 9). Plan 30's Handoff gave it
   to S2.2c. ADR 0002 lets a probe of a future capture gate only the stage's record.
7. **The rehearsal runs no cycle into its clone** (C18 step 6).
   - Why not: a cycle's capture half fetches from BLS, and the clone's captures would be
     discarded.
   - What covers the parse half: it is `reparse --pending`'s code, which the rehearsal runs.
   - What covers the capture half: `ingest.py`'s capture changes since plan 29's rehearsal
     (`ecca98e`, `e2396ac`) are fixture-tested.
   - So the kickstart is the first cycle at `X`, and it runs on the seeded live root. Its failure
     is a STOP, with the rollback as the way back.
   - C18 step 7's `gaps` does join the rehearsal (Task 6 Step 9).
8. **The split comes after plan 30's Completion, not first.** ADR 0001 asks for two things:
   - that S2.2c's plan make the split its first task;
   - that plan 30's Task 11 run first, on the root as it stands.

   To meet both, the scripts are this plan's first code (Task 1), and the environment change its
   first step after plan 30's gate (Task 4).
9. **Exit (e) is checked on the dev store,** refreshed from the live root after the kickstart,
   whose newest capture then equals the live root's (Task 10 Step 8). ADR 0001: the `real_store`
   tests read the clone, "the same bytes when it is fresh".

## Findings at planning (2026-09-28)

Planning read the real root read-only, from 09:08 to 10:08 EDT, with the agent idle. The revision
(10:15–10:50 EDT) read no store, only `.env`'s key names and one line's form, without printing
either. The code in Tasks 1–3 was checked in throwaway detached worktrees of `07f015c` and
`7fd9cb4`, both since removed.

1. **The real root** held 93 `file_vintage` rows, all `pending`, none with an event:
   - `_calendar` 9, `ces` 9 (including `ces/prebmk.htm`), `jolts` 11, `bed` 15 and `qcew` 49;
   - `fetch_log` 1,007 rows, `ingest_ledger` 48 and `release_calendar` 764;
   - no `store/`, `ledger/release_event` or `ledger/finding`.

   Other state:
   - The agent was idle (`-	0	com.alt-nfp-stats.sweep`), with `runs = 4` and `last exit code
     = 0`.
   - The runner was at `b50a254`, with a clean tree and `.env` a symlink to the main checkout's.
   - The plist's `ProgramArguments.2` is `cli.md`'s three-command line, byte for byte, with `YOU`
     → `lowell`. The Sunday line is not installed.
2. **The last three scheduled cycles** (2026-09-25, -26 and -27) each ran about 3 min 10 s, from
   11:00:02–05 EDT, with `calendar refresh`, `ingest` and `sweep` each `exit 0`. The log has no
   WARNING, ERROR or traceback.
3. **The new `real_store` tests** (Task 2):
   - `ruff` and `black` clean.
   - On the unseeded real root: `7 skipped`, each for `…/data/store holds no
     ledger/release_event`.
   - The producer suite: `838 passed, 4 skipped, 10 deselected`, which is I2's
     `838 passed, 7 deselected` plus the four new tests that are not slow, skipped, and the three
     slow ones, deselected.
   - On a fixture store seeded and parsed as `backfill` and `reparse` do (Task 2 Step 6's
     script): 6 passed. `test_the_seed_commit_took_plan_25s_83_vintages` failed as designed, at
     `qcew`, since the fifteen fixtures hold no revisions CSV.
4. **The seven existing producer `real_store` items pass against a seeded root.** Run against
   S2.2b's rehearsal clone, which was seeded on 2026-09-25: `7 passed` in 101 s.
   - V2 copies the live vintage's row as it is. A seeded row's `parse_state` and
     `release_event_id` do not disturb it.
   - The others read `file_vintage` and the blobs only.
5. **The seed's declared `t_max` is exact.** For each of `SEED_RELEASES`, `native_period` then
   `ref_date` returns the calendar's own `ref_date`: `ces` M08 2026-08-12, `jolts` M07
   2026-07-31, `bed` Q04 2025-12-12, `qcew` Q01 2026-03-12. So test 1 pins `t_max_ref_date`.
6. **The docs** (Task 3):
   - `split: 12 edits in 5 files`, then `flip: 22 edits in 9 files`: 11 files in all, each anchor
     matching once at `7fd9cb4`.
   - Afterwards:
     - no "not yet", "nothing has run", "after stage S2.3" or "names the same root" phrase is
       left;
     - no `ln -s` of the `.env`;
     - the only new lines over 100 characters are table rows and the plist string, which cannot
       wrap.
   - Plan 30's Task 11 Step 7 may rewrite `vintage-model.md`'s counters paragraph (lines
     104–108, under the national rule only). This plan edits that page's note at lines 3–7, and
     anchors by text.
7. **The clone hazard.**
   - In a worktree, `data/store` is a symlink, and `cp -c -R data/store DEST` copies the link,
     not the directory (tested). A rehearsal on such a "clone" would write the live root.
   - `refresh_dev_store.sh` takes the live root from the runner's `.env`, an absolute path. It
     refuses a destination that exists (except its own default) or that is a link, and checks
     that the clone is a real directory with its own inode.
   - Its default is the checkout's own `data/dev-store`, so in a worktree the destination is
     named.
8. **The numbers to compare against.**
   - Plan 29's rehearsal (S2.2b's code):
     - `backfill` 2.51 / 2.29 / 10.36 / 6.49 GiB for `ces`, `jolts`, `bed` and `qcew`, with
       QCEW's taking 125.38 s;
     - `reparse --pending` 0.19–0.29 GiB, but those were no-ops.
   - V2 through S2.3's seam: BED's seed commit 11.14–11.26 GiB, and its daily re-diff
     12.02–12.57 GiB, about 1.4 GiB under the budget.
   - macOS's peak-RSS reading of one unchanged commit has moved 2–2.5 GiB between days.
   - BED's and QCEW's `backfill` have never run under S2.3's code, so the rehearsal (Task 6) is
     their first measurement, and its wall times set the live timeouts (owner default 14).
9. **The calendar.**
   - JOLTS releases 2026-09-29 at 14:00 UTC (reference 2026-08-31), and CES 2026-10-02 at 12:30
     UTC (reference 2026-09-12). No in-scope release falls between them.
   - The next Sunday is 2026-10-04.
   - BED's 2026-10-28 release is the first live benchmark, which the moved runner's daily parse
     takes.
10. **The runner move needs no network.**
    - `uv.lock` and every `packages/*/pyproject.toml` are unchanged from `b50a254` to
      `07f015c`; only the root `pyproject.toml`'s marker text changed.
    - `bls_stats.core.config.base_dir()` resolves from the installed package's location, so the
      runner's commands load the runner's `.env` whatever the working directory.
11. **The environment** (read without printing either `.env`):
    - The runner's `.env` is a symlink to the main checkout's.
    - The main checkout's `.env` sets `NFP_STORE_URI` to the live root's absolute path (checked by
      equality), and `NFP_BASE_DIR` is unset.
    - At `b50a254`, `bls_stats.core.config` has `base_dir` and `load_settings`, so Task 4's
      bare-environment check runs on the unmoved runner.
12. **The code's default still names the live root.**
    - With `NFP_STORE_URI` unset, a command in the main checkout resolves `data/store` under
      `base_dir()`, the live root.
    - ADR 0001 changes no source, so the split's guard is the `.env`. The two scripts refuse a
      linked or relative runner `.env`.
    - A worktree whose `.env` link is missing would resolve its own `data/store` link to the live
      root. That was true before the split too.
    - No consumer source reads `NFP_STORE_URI` (`nfp_lookups.paths.STORE_DIR` is a constant), so
      the split moves no consumer test.
13. **`doctor`** reads the store root without creating it, and sends one `HEAD` request to
    `https://download.bls.gov/pub/time.series/jt/`.
    - It exits `0` unless a check fails.
    - It warns (`!`) on a local store and on an unset API key.
    - It prints the contact address on its `contact_email` line, so Task 10 records that line
      masked.
14. **The scripts.**
    - Prototyped in scratch, then checked in the `7fd9cb4` worktree in their tracked paths.
    - `bash -n` is clean on `/bin/bash` 3.2, and the 24 tests pass in 4–9 s.
    - Before the scripts exist, the module errors 24 times on `FileNotFoundError`, which is Task
      1's red.
    - Each of two mutations fails its test: dropping the runner-`.env` link guard, and dropping
      the export of the live root to `bls-stats`.
    - With the docs applied:
      - `test_scope_narrowing.py` and `test_cli.py` pass;
      - `ruff` and `black` are clean;
      - `interrogate` is at 100%, and `mkdocs build --strict` is clean.
15. **The review of the first draft** (`7fd9cb4`, Opus, read-only) found 1 Critical, 3 Important
    and 11 Minor issues. All are folded in:
    - **Critical:** the rollback now pauses the agent through the script, which guards the slot,
      before it moves anything (Conventions → The rollback).
    - **Important:**
      - the ADRs: this revision;
      - one call per live write, with owner default 14's timeouts;
      - the rehearsal's dropped cycle is Planned departure 7, and `gaps` joins it.
    - **Minor:**
      - the I3 and I5 greps read `> ` record lines only;
      - `peaks` keeps each program's last record, so an owner-approved rerun counts;
      - the log greps include `<program>: cannot parse:`;
      - a live peak at or over 14 GiB is a record, not a STOP;
      - the post-seed gate's time is `G` plus the rehearsal's test time (`G2`);
      - a re-rehearsal at `X` uses `rehearsal-2/`, from the main checkout;
      - Task 2 checks the window;
      - the window rule's reach is set by Timing;
      - the deselect note is corrected;
      - the `.env` link's removal is guarded;
      - this revision lands on `main` before Task 0, so the worktree's copy carries it.

## Out of scope

- Any change to `packages/*/src` outside the producer's tests tree, except the three `cli.py`
  docstrings (Task 3). No change to `NFP_STORE_URI`'s default in code (ADR 0001).
- `bls-stats seed` (S3), the archive-event counters (S2.3b) and the cut-over (S6.2).
- Deleting any clone or leftover scratch (`data/s2.2c/*/store`, `data/s2.2b/rehearsal/`,
  `data/s2.3/probe/`): the owner's. `refresh_dev_store.sh` replaces only `data/dev-store`, by
  design.
- `findings ack` or `findings resolve` on the live root, and `reparse --file-vintage`, except on
  the owner's word at a STOP.
- Plan 30's steps. `specs/plans/30-…` and its spec are read only, and Task 4 reads them at their
  `completed/` paths.
- Accepting and committing the ADRs, and the owner's other uncommitted work: the owner's (I6).
- The roadmap's conventions (the promotion line and the Exit rule, ADR 0002): the next roadmap
  resume.

## Global Constraints

- **Plan name and completion.**
  - This plan has no stage spec.
  - At completion it retires to `specs/plans/completed/`, and S2.2c is ticked on the roadmap,
    with the stamp's COMPLETE line under its ROUTING line.
  - Do **not** retire `specs/bls-stats-merge.md`, `specs/bls-stats-merge-roadmap.md`,
    `specs/bls-stats-spec.md`, `specs/bls-stats-spec-roadmap.md` or `specs/nfp-vintage-store.md`.
- **Names.**
  - "Req n", "Vn" and "Fn" are the BLS spec's; "Pn" and "Mn" are the merge spec's; "Cn" are a
    stage spec's, and the stage is named where it matters.
  - `X` is the merge commit of Task 7, and `T` the branch's tip when Task 6 rehearses it.
  - The live root is `/Users/lowell/Projects/alt-nfp-stats/data/store`, which the runner's `.env`
    names. The dev store is `/Users/lowell/Projects/alt-nfp-stats/data/dev-store`.
- **The live root has one writer.**
  - The writer is the runner, `~/Projects/alt-nfp-stats-runner`, which launchd runs daily at
    11:00 ET.
  - This plan writes the live root only in Tasks 8–9, through `promote_runner.sh run`, with the
    agent paused, after Task 6 Step 12's go-ahead. From Task 10's `resume` the agent writes it.
  - Task 4 changes two `.env` files and creates the dev store. It writes no store root.
  - Everywhere else the plan only reads the live root:
    - `read_table` and `open_vintage`;
    - the package's readers (`native.tables`, `native.events`, `native.reads`,
      `findings.ledger`);
    - Polars scans of its Delta tables;
    - `cp -c`, inside `refresh_dev_store.sh`.

    Nothing reads it between 10:45 and 11:30 ET.
  - No `bls-stats` command runs against it but through `promote_runner.sh run` or `doctor`, and
    the agent's cycles. The rehearsal's commands name their clone in each command.
- **The Exit map.** The roadmap's S2.2c Exit, clause by clause:
  - (a) `backfill` seeds each program at `T₀` per #12: Task 8 Steps 5–6.
  - (b) `reparse --pending` parses the rest, the N6 check passing after each commit: Task 9 Steps
    1–2.
  - (c) The seed takes exactly the 83 vintages, binds all but the revisions CSV, and each `T₀`
    equals plan 25's: Task 8 Step 6, and tests 1–2 (Task 10 Step 9).
  - (d) No `_calendar` vintage is left `pending` or writes a `store/` row: Task 10 Step 7, and
    test 3.
  - (e) The `real_store` tests that read `ledger/release_event` pass: Task 10 Step 9 and Task 11
    Step 2, on the dev store refreshed from the live root (Planned departure 9).
  - (f) `findings ack` and `findings resolve` reach the runner: Task 10 Step 2.
  - (g) Plan 29's M1, met before the move (`ecca98e`): Task 10 Step 2 checks that `X` carries
    it.
  - (h) `store maintain` scheduled from the runner: Task 10 Step 4.
  - (i) The first scheduled cycle after the move, checked and recorded: Task 11.

  ADR 0002's promotion: pause (Task 8 Step 2), the live steps (Tasks 8–9), `move`, `doctor` and
  `resume` (Task 10 Steps 1, 3 and 5), and the next scheduled cycle (Task 11).
- **Timing.**
  - No read of the live root between 10:45 and 11:30 ET. That covers the gates before Task 4,
    whose `real_store` tests read it, and the clones and the checks.
  - The live sitting runs from `pause` through the refreshed test run (Task 8 Step 2 to Task 10
    Step 9). It takes about 45–60 minutes. Its window is:
    - between 2026-09-29 11:30 ET and 2026-10-02 07:30 ET, an hour clear of JOLTS's and CES's
      releases (L2's rule);
    - starting after 11:30 ET, or by 09:30 ET so that it ends before 10:45.
  - A full gate starts only when it will end before 10:45 ET, or after 11:30 ET. Before the seed
    it takes Task 0's measured wall time `G`, and after the seed `G` plus `G2` (Task 6 Step 8).
- **Boundaries.** `bls_stats` imports no `nfp_*` package (M1). The tests import only public
  `bls_stats` names and the tests tree's doubles.
- **Tests.**
  - The new modules are `test_live_root_scripts.py` and `test_native_live.py`. Each basename is
    unique across the workspace (checked at planning).
  - `test_live_root_scripts.py` is unmarked: it runs the scripts on temporary directories and
    fakes (owner default 13).
  - Every test in `test_native_live.py` is marked `real_store`, and three are also `slow`. They
    read the root `NFP_STORE_URI` names and write nothing (M13 as amended at merge stage S2.1).
- **Git discipline.**
  - Tasks 0–6 commit on `s2.2c-live`. Task 7 merges it.
  - From Task 7 on, the commits on `main` hold records and specs only, no code. So Task 5's
    review covers every line of code this plan ships.
  - Stage explicit paths only, and check `git diff --cached --name-status` against the step's
    list before committing. Never use `git commit -a`, and never stage the owner's uncommitted
    files.
  - Subject style: an imperative sentence, then `(plan 32, Task N)`. End every message with your
    harness's `Co-Authored-By` trailer.
  - Push nothing.
- **Storage and secrets.**
  - Neither `.env` is ever printed. Task 4 edits the main checkout's in place and prints only
    counts and fixed strings.
  - `data/` is gitignored, and nothing from it enters git.
  - The legacy rebuild tooling is never run, and `AWS_ENDPOINT_URL` is never set.
- **Style.**
  - Ruff clean (`E,W,F,I,B,C4,UP`; `B905` applies).
  - Black clean at line length 100.
  - Docstrings in the producer's Google style where they have sections.
  - The two scripts are `#!/bin/bash`, safe on bash 3.2, and pass `bash -n`.
  - Keep BLS V18's words (`sae`, `cps`, `oews`, `ep`, standalone and case-insensitive) out of
    every new line under `docs/bls-stats`, `packages/bls-stats/src`, `README.md` and `mkdocs.yml`.
    `test_scope_narrowing.py` greps them.
  - Docs in the present tense, with no new dated note.

## Conventions

**Shell variables.** Every call sets what it uses, since shell state does not carry between tool
calls:

```bash
M=/Users/lowell/Projects/alt-nfp-stats           # the main checkout
W=$M/.claude/worktrees/s2.2c-live                # the branch's worktree
T=packages/bls-stats/src/bls_stats/tests
S=$M/data/s2.2c                                  # scratch (gitignored)
RUNNER=/Users/lowell/Projects/alt-nfp-stats-runner
PLIST=$HOME/Library/LaunchAgents/com.alt-nfp-stats.sweep.plist
LOG=$HOME/Library/Logs/alt-nfp-stats-sweep.log
AGENT=gui/$(id -u)/com.alt-nfp-stats.sweep
```

Once Task 4 has run, `$W/scripts/promote_runner.sh root` prints the live root, and from Task 7
`$M/scripts/promote_runner.sh root` does. Steps that read the live root set
`ROOT=$(… root)` rather than spell the path.

**The window check.** Before every step that reads or writes a store root:

```bash
TZ=America/New_York date '+%F %T %Z'
launchctl list | grep com.alt-nfp-stats.sweep
git -C /Users/lowell/Projects/alt-nfp-stats-runner rev-parse --short HEAD
```

Expected:
- a time outside 10:45–11:30 ET;
- the agent's line with `-` as its PID, or no line while it is paused;
- the runner's commit: `b50a254` until Task 10 Step 1, then `X`.

Otherwise wait, and check again. The live sitting is timed to stay out of the window (Timing).

**The helper scripts.** Task 0 Step 4 writes these two into `$S`. They are scratch, reused by the
rehearsal and the live tasks. The tracked scripts are Task 1's.

`$S/timed.sh`:

```bash
#!/bin/bash
# timed.sh OUT LABEL COMMAND...: one command under /usr/bin/time -l, recorded in OUT/records.tsv
# (plan 32, Conventions). The command names its own store root: `env NFP_STORE_URI=<clone> uv run
# --offline bls-stats ...` in the rehearsal, `<checkout>/scripts/promote_runner.sh run ...` live.
set -u
out=${1:?}; label=${2:?}; shift 2
[ $# -gt 0 ] || { echo "STOP: no command" >&2; exit 2; }
/usr/bin/time -l "$@" > "$out/$label.out" 2> "$out/$label.err"
code=$?
rss=$(awk '/maximum resident set size/ {print $1}' "$out/$label.err")
real=$(awk '/ real / {print $1}' "$out/$label.err")
printf '%s\texit %s\tpeak %.2f GiB\t%s s\n' "$label" "$code" "$(echo "$rss / 1073741824" | bc -l)" \
  "$real" | tee -a "$out/records.tsv"
grep -m 1 '^run: ' "$out/$label.err"
cat "$out/$label.out"
exit "$code"
```

`/usr/bin/time -l uv run …` reports the Python child's peak, and only `maximum resident set size`
is read (plan 29, Findings). `promote_runner.sh run` `exec`s `bls-stats`, so its peak is the
command's.

`$S/check.py`:

```python
"""Plan 32's point-in-time checks on a store root, `$ROOT`, by stage: `seed`, `parsed` or `calendar`.

`seed` follows the backfills, `parsed` the reparses, and `calendar` the first cycle after the move,
whose `calendar refresh` marks the `_calendar` vintages. Each reads `$ROOT` through `read_table`
and Polars scans only, and `$R/records.tsv`, and asserts; `peaks` reports a peak against Req 12's
14 GiB, which is a STOP in the rehearsal and a record live. Adapted from plan 29's C18 script (Task
12), with S2.3's declared events and counters; test_native_live.py holds the durable checks.
"""

import os
import sys
from datetime import UTC, date, datetime
from pathlib import Path

import polars as pl
from bls_stats.capture.layout import (
    CURRENT_STATE,
    FETCH_LOG,
    FILE_VINTAGE,
    FINDING,
    OBSERVATION,
    RELEASE_EVENT,
    location,
)
from bls_stats.capture.ledger import read_table

root, stage = os.environ["ROOT"], sys.argv[1]
assert root.startswith("/"), root
RUN = "20260923T224629.243681Z"  # plan 25's seed run
T0 = {  # plan 25's record (Task 11 Step 6)
    "bed": datetime(2026, 9, 23, 22, 48, 43, 487450, tzinfo=UTC),
    "ces": datetime(2026, 9, 23, 22, 46, 59, 324222, tzinfo=UTC),
    "jolts": datetime(2026, 9, 23, 22, 47, 43, 397748, tzinfo=UTC),
    "qcew": datetime(2026, 9, 23, 22, 55, 15, 669427, tzinfo=UTC),
}
REVISIONS = "qcew/qcew-revisions.csv"
JOLTS = ("jolts/jt.data.1.AllItems", datetime(2026, 9, 29, 14, tzinfo=UTC), date(2026, 8, 31))
vintages = read_table(location(root, FILE_VINTAGE))
events = read_table(location(root, RELEASE_EVENT))
findings = read_table(location(root, FINDING))


def peaks(command: str) -> None:
    """Each program's last record for `command`: exit 0, and the highest peak against 14 GiB."""
    lines = (Path(os.environ["R"]) / "records.tsv").read_text().splitlines()
    records = [line.split("\t") for line in lines]
    last = {row[0]: row for row in records if row[0].startswith(f"{command}-")}
    rows = list(last.values())
    assert len(rows) == 4 and all(row[1] == "exit 0" for row in rows), rows
    top = max(float(row[2].split()[1]) for row in rows)
    verdict = "under 14 GiB" if top < 14 else "AT OR OVER 14 GiB"
    print(f"{command}: four programs, each exit 0, the highest peak {top:.2f} GiB, {verdict}")


def summary() -> None:
    if findings is None:
        print("findings: none")
        return
    counts = findings.group_by("program", "rule_id", "severity", "state").len().sort(pl.all())
    for program, rule, severity, state, n in counts.iter_rows():
        print(f"findings: {program} {rule} {severity} {state}: {n}")


if stage == "seed":
    fetches = read_table(location(root, FETCH_LOG))
    members = fetches.filter((pl.col("run_id") == RUN) & (pl.col("outcome") == "new_bytes"))
    seed = vintages.join(members.select("file_vintage_id").unique(), on="file_vintage_id")
    seeds = events.filter(pl.col("release_kind") == "seed")
    assert sorted(seeds["program"]) == sorted(T0), seeds["program"].to_list()
    for program, t0 in T0.items():
        (row,) = seeds.filter(pl.col("program") == program).iter_rows(named=True)
        assert row["knowledge_time"] == t0, (program, row["knowledge_time"])
        assert row["t_max_ref_date"] is not None, program  # declared from the calendar (S2.3 C4)
    ids = dict(seeds.select("program", "release_event_id").iter_rows())
    bound = seed.filter(pl.col("artifact_key") != REVISIONS)
    assert (seed.height, bound.height) == (83, 82), (seed.height, bound.height)
    assert set(bound["parse_state"]) == {"parsed"}, bound["parse_state"].value_counts()
    assert all(ids[p] == e for p, e in bound.select("program", "release_event_id").iter_rows())
    (csv,) = seed.filter(pl.col("artifact_key") == REVISIONS).iter_rows(named=True)
    assert (csv["parse_state"], csv["release_event_id"]) == ("skipped", None), csv
    rules = [] if findings is None else findings["rule_id"].to_list()
    assert "n6_prev_value_chain" not in rules, rules
    nulls = (
        pl.scan_delta(location(root, OBSERVATION))
        .select(pl.col("revision", "benchmark").null_count())
        .collect(engine="streaming")
        .row(0)
    )
    assert nulls == (0, 0), nulls
    declared = dict(seeds.select("program", "t_max_ref_date").iter_rows())
    print(f"seed: 83 vintages, 82 parsed under their program's seed event, {REVISIONS} skipped")
    print("seed events at plan 25's T0s, declared " + ", ".join(f"{p} {d}" for p, d in declared.items()))
    print("no n6_prev_value_chain finding; no store/observation row with a null counter")
    summary()
    peaks("backfill")
elif stage == "parsed":
    observed = vintages.filter(
        pl.col("program").is_in(list(T0)) & (pl.col("artifact_class") == "observed")
    )
    left = observed.filter(pl.col("parse_state").is_in(["pending", "failed"]))
    assert left.is_empty(), left.select("artifact_key", "sequence", "parse_state", "parse_error")
    prebmk = vintages.filter(pl.col("artifact_key") == "ces/prebmk.htm")
    kinds = prebmk.join(events, on="release_event_id", how="left")
    assert prebmk.height >= 1 and kinds.height == prebmk.height
    assert set(kinds["parse_state"]) == {"skipped"}, kinds["parse_state"].to_list()
    assert set(kinds["release_kind"]) == {"announcement"}, kinds["release_kind"].to_list()
    key, released, ref = JOLTS
    jolts = vintages.filter(
        (pl.col("artifact_key") == key) & (pl.col("first_observed_at") >= released)
    ).sort("first_observed_at")
    assert jolts.height, f"no {key} vintage from the 2026-09-29 release"
    (first,) = jolts.head(1).join(events, on="release_event_id").iter_rows(named=True)
    got = (first["parse_state"], first["release_kind"], first["t_max_ref_date"])
    assert got == ("parsed", "routine", ref), got
    print(f"no observed vintage pending or failed; ces/prebmk.htm: {prebmk.height} skipped, announcement")
    print(f"{key} of 2026-09-29: parsed under a routine event declared at {ref}")
    summary()
    peaks("reparse")
elif stage == "calendar":
    calendar = vintages.filter(pl.col("program") == "_calendar")
    assert calendar.height and "pending" not in set(calendar["parse_state"]), calendar.height
    for table in (OBSERVATION, CURRENT_STATE):
        rows = pl.scan_delta(location(root, table)).filter(pl.col("program") == "_calendar")
        assert rows.select(pl.len()).collect().item() == 0, table
    states = dict(calendar.group_by("parse_state").len().iter_rows())
    print(f"_calendar vintages: {calendar.height}, none pending ({states}); no store/ row")
else:
    raise SystemExit(f"unknown stage {stage!r}")
```

**The gates.** Each runs from the checkout it names. Time the full gate with `time`.

```bash
uv run --offline python -m pytest packages/bls-stats -q --no-cov -p no:cacheprovider 2>&1 | tail -1
uv run --offline python -m pytest -m "not network" --no-cov -p no:cacheprovider -q 2>&1 | tail -1
uv run --offline ruff check .
```

The expected counts are deltas from Task 0's baseline (`<B0p>`, `<D0p>`; `<B0f>`, `<S0f>`,
`<D0f>`), and from Task 5 on from I2's (`<Bp>`, `<Dp>`; `<Bf>`, `<Sf>`, `<Df>`):

| When | Producer suite | Full gate |
|---|---|---|
| After Task 1 | `<B0p+24> passed, <D0p> deselected` | `<B0f+24> passed, <S0f> skipped, <D0f> deselected` |
| Before the seed (Tasks 5–6) | `<Bp+24> passed, 4 skipped, <Dp+3> deselected` | `<Bf+24> passed, <Sf+7> skipped, <Df> deselected` |
| After Task 10's refresh | `<Bp+28> passed, <Dp+3> deselected` | `<Bf+31> passed, <Sf> skipped, <Df> deselected` |

**STOP rules.**
- **The rehearsal** (Task 6):
  - a script prints `STOP`;
  - the root check prints anything but the clone;
  - a command exits other than `0`;
  - any `failed`, `held` or `halted` count;
  - any peak at or above 14 GiB;
  - a `check.py` stage or a test fails.
- **The promotion** (Tasks 8–10):
  - the same list against the live root, except that a peak at or above 14 GiB is recorded and
    reported, not a STOP: the commit has landed;
  - a `✗` line from `doctor`;
  - the kickstart's cycle ending with a `last exit code` other than `0`.

  Then:
  - stop at once, and tell the owner what failed;
  - before `resume` the agent stays paused;
  - after `resume` it stays loaded, because it keeps capturing, which cannot be re-fetched. The
    owner decides whether to `pause` it;
  - show each failed vintage's `parse_error` and its findings, read-only:
    - while paused, `$M/scripts/promote_runner.sh run findings list --program P`;
    - after `resume`, `ROOT=$($M/scripts/promote_runner.sh root) uv run --offline python -c
      'import os; from bls_stats.findings.ledger import read_findings;
      print(read_findings(os.environ["ROOT"]))'`;
  - wait.

  The way out of an N6 halt or a Req 13 block is `findings list`, the owner's judgement, `findings
  resolve`, then `reparse --file-vintage ID`. It runs only on the owner's word:
  - before the move, through `promote_runner.sh run`;
  - after it, from the runner's own `bls-stats`, between `pause` and `resume`.

  N2 and N3 stay hard, and need a code or data fix. A failed seed vintage no fix can parse is the
  held deferred item's trigger ("No command abandons a failed vintage").
- **A STOP past 10:45 ET** with the agent paused leaves the day's cycle missed. On the owner's
  word it is made up by hand:
  - before the move, by resuming the unmoved runner;
  - after it, from the runner itself (`cli.md`);
  - or by the rollback.

**The rollback** runs only on the owner's word. It pauses the agent if it is loaded, and
`pause` refuses inside the slot and mid-cycle:

```bash
M=/Users/lowell/Projects/alt-nfp-stats; S=$M/data/s2.2c; PLIST=$HOME/Library/LaunchAgents/com.alt-nfp-stats.sweep.plist
LIVE=$($M/scripts/promote_runner.sh root) || exit 1
[ "$LIVE" = "$M/data/store" ] || { echo "STOP: the runner's .env names $LIVE"; exit 1; }
if launchctl print gui/$(id -u)/com.alt-nfp-stats.sweep > /dev/null 2>&1; then $M/scripts/promote_runner.sh pause || exit 1; fi
if [ -e "$S/failed-store" ] || [ ! -d "$S/rollback/store/ledger" ]; then echo "STOP: check $S"; exit 1; fi
mv "$LIVE" "$S/failed-store" && mv "$S/rollback/store" "$LIVE" || exit 1
$M/scripts/promote_runner.sh move b50a254 || exit 1
cp -p "$S/com.alt-nfp-stats.sweep.plist.b50a254" "$PLIST" && $M/scripts/promote_runner.sh resume
```

- It restores the live root as the rollback clone took it, the runner at `b50a254` and the
  three-command agent. The split stays. Its own reversal is ADR 0001's: re-point `.env`, and
  restore the link.
- A rollback after a cycle that captured something discards those captures, which stay in
  `failed-store`. The next `sweep` captures the current files again, but not any print that has
  since been replaced.
- The owner then decides whether to `git revert` Task 3's present-tense commit on `main`.

**Records.**
- Each goes into this plan under its step, as a `> Record (<D>, <HH:MM> ET): …` line, with
  multi-line output in a fenced block inside the blockquote.
- Commit the records at the end of each task, with this plan the only staged path.

---

### Task 0: The worktree and the baseline

**Files:**
- Create: `.claude/worktrees/s2.2c-live` (a worktree on the new branch `s2.2c-live`);
  `data/s2.2c/timed.sh` and `check.py` (scratch).
- Modify: this plan (records).

**Interfaces:**
- Produces:
  - the branch and worktree that Tasks 1–6 work in;
  - the two helper scripts;
  - the baseline counts (`<B0p>`, `<D0p>`, `<B0f>`, `<S0f>`, `<D0f>`);
  - the full gate's wall time `G`, which the Timing constraint uses.

- [ ] **Step 1: Check the plan, the branch and the main checkout**

```bash
M=/Users/lowell/Projects/alt-nfp-stats
git -C $M log -1 --format='%h %s' -- specs/plans/32-bls-stats-merge-s2.2c.md
git -C $M branch --list s2.2c-live
ls -d $M/.claude/worktrees/s2.2c-live 2>&1
git -C $M status --short
```

Expected:
- the commit of this plan's last revision;
- no branch;
- `No such file or directory`;
- only the owner's uncommitted entries (at planning, ` M CLAUDE.md` and `?? specs/adr/`), or none
  once the owner has committed them (I6).

Record the last list. Anything else is a STOP (checkpoint).

- [ ] **Step 2: Check the window**

Run the window check (Conventions). The baseline gates below read the live root.

- [ ] **Step 3: Create the worktree**

```bash
M=/Users/lowell/Projects/alt-nfp-stats; W=$M/.claude/worktrees/s2.2c-live
git -C $M worktree add -b s2.2c-live $W main
mkdir $W/data && for e in $M/data/*; do ln -s "$e" "$W/data/$(basename "$e")"; done
ln -s $M/.env $W/.env
git -C $W status --short; ls -la $W/data | head -4; readlink $W/data/store
```

Expected: `git status` prints nothing, and `$W/data/store` links to
`/Users/lowell/Projects/alt-nfp-stats/data/store`. That link is why every clone in this plan names
its destination and takes the live root from the runner's `.env` (Findings 7).

- [ ] **Step 4: Write the helper scripts**

```bash
S=/Users/lowell/Projects/alt-nfp-stats/data/s2.2c
ls $S/timed.sh $S/check.py 2>&1
```

Expected: two `No such file or directory` lines. A file that exists is compared with the text in
Conventions, and replaced only if it differs.

Write `$S/timed.sh` and `$S/check.py` with the texts in Conventions, then:

```bash
S=/Users/lowell/Projects/alt-nfp-stats/data/s2.2c
chmod +x $S/timed.sh && bash -n $S/timed.sh && echo "shell: ok"
cd /Users/lowell/Projects/alt-nfp-stats && uv run --offline python -m py_compile $S/check.py && echo "check.py: ok"
$S/timed.sh /tmp probe; echo "exit $?"
```

Expected: `shell: ok`, `check.py: ok`, then `STOP: no command` and `exit 2`.

- [ ] **Step 5: Run the baseline gate in the worktree**

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live
uv run --offline python -m pytest packages/bls-stats -q --no-cov -p no:cacheprovider 2>&1 | tail -1
time (uv run --offline python -m pytest -m "not network" --no-cov -p no:cacheprovider -q 2>&1 | tail -1)
uv run --offline ruff check .
```

Expected:
- the producer suite and the full gate at `main`'s counts: at planning `838 passed, 7 deselected`
  and `1734 passed, 1 skipped, 29 deselected`, and I2's once plan 30 has completed;
- `All checks passed!`.

Record the counts as the baseline, and the full gate's wall time as `G`. A failure is a STOP
(checkpoint).

- [ ] **Step 6: Commit the record**

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live
git add specs/plans/32-bls-stats-merge-s2.2c.md
git diff --cached --name-status
git commit -m "Record the worktree and the baseline gate (plan 32, Task 0)"
```

Expected: `M specs/plans/32-bls-stats-merge-s2.2c.md` only.

---

### Task 1: The split's two scripts

**Files:**
- Create: `scripts/refresh_dev_store.sh` and `scripts/promote_runner.sh`, both executable.
- Create: `packages/bls-stats/src/bls_stats/tests/test_live_root_scripts.py`.

**Interfaces:**
- Consumes: `bls_stats.capture.layout`'s `FILE_VINTAGE` and `location`, and
  `bls_stats.capture.ledger.read_table`, inside `refresh_dev_store.sh`'s reader.
- Produces:
  - **`scripts/refresh_dev_store.sh [DEST]`.**
    - On success it exits `0` after two lines: `newest capture: <instant>`, then `dev store:
      <DEST>, <size>, cloned from <live root>`.
    - On a refusal it exits `2` with one `STOP: …` line on stderr.
    - With no argument, `DEST` is the checkout's own `data/dev-store`.
  - **`scripts/promote_runner.sh STEP`,** where `STEP` is one of:
    - `status`;
    - `root`, which prints the live root and nothing else;
    - `pause`;
    - `run ARGS...`, which prints `run: bls-stats ARGS at <short head>, NFP_STORE_URI=<live
      root>` on stderr, then `exec`s `bls-stats`;
    - `move COMMIT`, whose last line is `moved: the runner is at <commit line>, from <old>; it
      resolves <live root>`;
    - `doctor`;
    - `resume`.

    A refusal exits `2` with one `STOP: …` line.

  Tasks 4 and 6–11 call both scripts by path.

The live root is written by what these scripts run, so their guards are the test's subject. The
test's red is the scripts' absence.

- [ ] **Step 1: Write the test module**

Create `packages/bls-stats/src/bls_stats/tests/test_live_root_scripts.py`:

```python
"""The live root's two scripts: `scripts/refresh_dev_store.sh` and `scripts/promote_runner.sh`
(ADRs 0001 and 0002; merge stage S2.2c).

Each test copies both scripts into a temporary repository and runs the copy under `/bin/bash`,
with `HOME` a temporary directory, `PROMOTE_RUNNER_DIR` a temporary runner worktree whose own
`.env` names a temporary live root, and fakes of `date` and `launchctl` first on `PATH`. So every
path a script derives, from its own location or from `HOME`, is temporary, and no test reads the
real runner, agent or store (M13). `cp -c` needs APFS, as the scripts do.
"""

import os
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import polars as pl
import pytest
from bls_stats.capture.layout import FILE_VINTAGE, location

SCRIPTS = Path(__file__).resolve().parents[5] / "scripts"
NEWEST = datetime(2026, 9, 28, 15, 3, 4, tzinfo=UTC)
LABEL = "com.alt-nfp-stats.sweep"
FAKE_DATE = '#!/bin/sh\necho "$FAKE_HHMM"\n'
FAKE_LAUNCHCTL = f"""#!/bin/sh
# The agent's state is FAKE_STATE's text: empty when not loaded, - when idle, a PID mid-cycle.
state=$(cat "$FAKE_STATE")
case "$1" in
  list) if [ -n "$state" ]; then printf '%s\\t0\\t{LABEL}\\n' "$state"; fi ;;
  print) [ -n "$state" ] ;;
  bootout) : > "$FAKE_STATE"; echo "bootout $2" >> "$FAKE_STATE.log" ;;
  *) exit 64 ;;
esac
"""


@pytest.fixture
def world(tmp_path: Path) -> dict[str, Path]:
    """A repository holding copies of the scripts, a live root with two captures, a runner
    worktree whose `.env` names it, and the fakes."""
    repo, live, runner, fakes = (tmp_path / name for name in ("repo", "live", "runner", "bin"))
    (repo / "scripts").mkdir(parents=True)
    for script in ("refresh_dev_store.sh", "promote_runner.sh"):
        shutil.copy2(SCRIPTS / script, repo / "scripts" / script)
    first = datetime(2026, 9, 23, 22, 46, 59, tzinfo=UTC)
    pl.DataFrame({"first_observed_at": [first, NEWEST]}).write_delta(
        location(str(live), FILE_VINTAGE)
    )
    runner.mkdir()
    (runner / ".env").write_text(f"BLS_CONTACT_EMAIL=someone@example.com\nNFP_STORE_URI={live}\n")
    fakes.mkdir()
    for name, text in (("date", FAKE_DATE), ("launchctl", FAKE_LAUNCHCTL)):
        (fakes / name).write_text(text)
        (fakes / name).chmod(0o755)
    return {"tmp": tmp_path, "repo": repo, "live": live, "runner": runner, "fakes": fakes}


def _run(
    world: dict[str, Path], script: str, *args: str, hhmm: str = "1500", agent: str = "-"
) -> subprocess.CompletedProcess[str]:
    """Run the copy of `script` with `args`, at New York's `hhmm`, the agent in state `agent`."""
    state = world["tmp"] / "agent"
    state.write_text(agent)
    env = {
        "HOME": str(world["tmp"]),
        "PATH": f"{world['fakes']}:/usr/bin:/bin",
        "PROMOTE_RUNNER_DIR": str(world["runner"]),
        "PYTHON": sys.executable,
        "FAKE_HHMM": hhmm,
        "FAKE_STATE": str(state),
        "NFP_STORE_URI": str(world["tmp"] / "elsewhere"),
    }
    command = ["/bin/bash", str(world["repo"] / "scripts" / script), *args]
    return subprocess.run(command, env=env, capture_output=True, text=True, timeout=120)


def _files(root: Path) -> list[str]:
    """Every path under `root`, relative to it."""
    return sorted(str(path.relative_to(root)) for path in root.rglob("*"))


def test_refresh_clones_the_live_root_the_runners_env_names(world: dict[str, Path]) -> None:
    """A named destination becomes a separate copy of the live root, and the script prints its
    newest capture."""
    dest = world["tmp"] / "clones" / "rehearsal"
    before = _files(world["live"])
    result = _run(world, "refresh_dev_store.sh", str(dest))
    assert result.returncode == 0, result.stderr
    assert f"newest capture: {NEWEST}" in result.stdout
    assert f"dev store: {dest}, " in result.stdout
    assert _files(dest) == before == _files(world["live"])
    assert dest.stat().st_ino != world["live"].stat().st_ino and not dest.is_symlink()


def test_refresh_replaces_only_the_default_dev_store(world: dict[str, Path]) -> None:
    """With no argument the script makes `data/dev-store` and, run again, replaces it, leaving
    no sibling behind; any other destination that exists is refused."""
    default = world["repo"] / "data" / "dev-store"
    assert _run(world, "refresh_dev_store.sh").returncode == 0
    (world["live"] / "ledger" / "later").write_text("a capture after the first clone")
    result = _run(world, "refresh_dev_store.sh")
    assert result.returncode == 0, result.stderr
    assert (default / "ledger" / "later").exists()
    assert os.listdir(default.parent) == ["dev-store"]
    taken = world["tmp"] / "taken"
    taken.mkdir()
    refused = _run(world, "refresh_dev_store.sh", str(taken))
    assert (refused.returncode, refused.stderr) == (2, f"STOP: {taken} exists\n")


def test_refresh_refuses_a_dev_store_that_links_elsewhere(world: dict[str, Path]) -> None:
    """A `data/dev-store` that is a link, as in a worktree or to the live root, is never
    replaced."""
    default = world["repo"] / "data" / "dev-store"
    default.parent.mkdir()
    default.symlink_to(world["live"])
    result = _run(world, "refresh_dev_store.sh")
    assert (result.returncode, result.stderr) == (2, f"STOP: {default} is not a dev store\n")
    assert default.is_symlink() and _files(world["live"])


@pytest.mark.parametrize(
    ("hhmm", "agent", "stop"),
    [
        ("1044", "-", None),
        ("1045", "-", "inside the agent's slot, 10:45-11:30 ET"),
        ("1129", "", "inside the agent's slot, 10:45-11:30 ET"),
        ("1130", "", None),
        ("0930", "4242", "the agent is running a cycle (PID 4242)"),
    ],
)
def test_refresh_keeps_out_of_the_agents_slot(
    world: dict[str, Path], hhmm: str, agent: str, stop: str | None
) -> None:
    """The script refuses from 10:45 to 11:30 New York time and while a cycle runs."""
    dest = world["tmp"] / f"clone-{hhmm}"
    result = _run(world, "refresh_dev_store.sh", str(dest), hhmm=hhmm, agent=agent)
    if stop is None:
        assert result.returncode == 0, result.stderr
    else:
        assert (result.returncode, result.stderr, dest.exists()) == (2, f"STOP: {stop}\n", False)


@pytest.mark.parametrize("script", ["refresh_dev_store.sh", "promote_runner.sh"])
@pytest.mark.parametrize(
    ("env", "stop"),
    [
        (None, "{runner}/.env is not the runner's own .env"),
        ("NFP_STORE_URI=data/store\n", "the runner's NFP_STORE_URI is not an absolute path"),
        ("BLS_CONTACT_EMAIL=someone@example.com\n", "{runner}/.env names no single NFP_STORE_URI"),
        ("NFP_STORE_URI={tmp}/nowhere\n", "{tmp}/nowhere is not a store root"),
    ],
)
def test_both_scripts_take_the_live_root_from_the_runners_own_env(
    world: dict[str, Path], script: str, env: str | None, stop: str
) -> None:
    """Before the split the runner's `.env` is a link to the development checkout's, which
    names the dev store; each script then refuses, as it does a relative or missing root."""
    target = world["runner"] / ".env"
    if env is None:
        linked = world["tmp"] / "development.env"
        linked.write_text(target.read_text())
        target.unlink()
        target.symlink_to(linked)
    else:
        target.write_text(env.format(tmp=world["tmp"]))
    args = [str(world["tmp"] / "clone")] if script == "refresh_dev_store.sh" else ["root"]
    result = _run(world, script, *args)
    expected = "STOP: " + stop.format(runner=world["runner"], tmp=world["tmp"]) + "\n"
    assert (result.returncode, result.stderr, result.stdout) == (2, expected, "")


def test_promote_root_prints_the_live_root(world: dict[str, Path]) -> None:
    """`root` prints the path the runner's `.env` names, and nothing else."""
    result = _run(world, "promote_runner.sh", "root")
    assert (result.returncode, result.stdout) == (0, f"{world['live']}\n")


def test_promote_pause_boots_the_idle_agent_out(world: dict[str, Path]) -> None:
    """`pause` boots out the agent's service target and confirms it is gone."""
    result = _run(world, "promote_runner.sh", "pause")
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("paused at ")
    assert (world["tmp"] / "agent").read_text() == ""
    log = (world["tmp"] / "agent.log").read_text()
    assert log == f"bootout gui/{os.getuid()}/{LABEL}\n"


@pytest.mark.parametrize(
    ("hhmm", "agent", "stop"),
    [
        ("1100", "-", "inside the agent's slot, 10:45-11:30 ET"),
        ("1500", "4242", "the agent is running a cycle (PID 4242)"),
        ("1500", "", "the agent is not loaded"),
    ],
)
def test_promote_pause_refuses_the_slot_a_cycle_and_an_unloaded_agent(
    world: dict[str, Path], hhmm: str, agent: str, stop: str
) -> None:
    """`pause` boots nothing out inside the slot, mid-cycle, or when there is nothing to pause."""
    result = _run(world, "promote_runner.sh", "pause", hhmm=hhmm, agent=agent)
    assert (result.returncode, result.stderr) == (2, f"STOP: {stop}\n")
    assert not (world["tmp"] / "agent.log").exists()


@pytest.mark.parametrize("step", [["run", "store", "info"], ["move", "HEAD"]])
def test_promote_writes_nothing_while_the_agent_is_loaded(
    world: dict[str, Path], step: list[str]
) -> None:
    """`run` and `move` refuse until `pause` has booted the agent out (Req 7a)."""
    result = _run(world, "promote_runner.sh", *step, agent="-")
    assert (result.returncode, result.stderr) == (2, "STOP: the agent is loaded: pause it first\n")


def test_promote_run_hands_bls_stats_the_live_root(world: dict[str, Path]) -> None:
    """`run` executes this checkout's `bls-stats` with `NFP_STORE_URI` set to the live root,
    whatever the caller's environment says, and only from a clean `main`."""
    repo = world["repo"]
    fake = repo / ".venv" / "bin" / "bls-stats"
    fake.parent.mkdir(parents=True)
    fake.write_text('#!/bin/sh\necho "NFP_STORE_URI=$NFP_STORE_URI args=$*"\n')
    fake.chmod(0o755)
    refused = _run(world, "promote_runner.sh", "run", "store", "info", agent="")
    assert (refused.returncode, refused.stderr) == (2, "STOP: run the live steps from main\n")
    git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run([*git, "init", "-q", "-b", "main"], check=True)
    subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "start"], check=True)
    result = _run(world, "promote_runner.sh", "run", "store", "info", agent="")
    assert result.returncode == 0, result.stderr
    assert result.stdout == f"NFP_STORE_URI={world['live']} args=store info\n"
    assert result.stderr.startswith("run: bls-stats store info at ")
    (repo / "packages").mkdir()
    (repo / "packages" / "edit.py").write_text("")
    dirty = _run(world, "promote_runner.sh", "run", "store", "info", agent="")
    assert (dirty.returncode, dirty.stderr) == (
        2,
        "STOP: this checkout's code has uncommitted changes\n",
    )
```

- [ ] **Step 2: Run it without the scripts**

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live
uv run --offline python -m pytest packages/bls-stats/src/bls_stats/tests/test_live_root_scripts.py -q --no-cov -p no:cacheprovider 2>&1 | tail -1
```

Expected: `24 errors`, each a `FileNotFoundError` for `…/scripts/refresh_dev_store.sh` in the
fixture.

- [ ] **Step 3: Write `scripts/refresh_dev_store.sh`**

```bash
#!/bin/bash
# refresh_dev_store.sh [DEST]: clone the live root to DEST, copy-on-write (ADR 0001).
#
# The live root is the path NFP_STORE_URI names in the runner worktree's own .env, the one file
# that names it. DEST is absolute. Its default, data/dev-store in this checkout, is the store the
# repository-root .env names, and the script replaces it: it clones to a sibling, moves the old
# clone aside and renames the new one into place, so DEST never holds a half-made clone. Any other
# DEST, a rehearsal's or a rollback's clone, must not exist yet; in a worktree, whose data/ entries
# link to the main checkout's, name one. It refuses inside the agent's slot, 10:45-11:30
# America/New_York, and while the agent runs a cycle, and it ends by printing the clone's newest
# capture instant, so a stale clone shows.
#
# Test seams: PROMOTE_RUNNER_DIR (the runner worktree) and PYTHON (the interpreter that reads the
# clone's ledger).
set -u
repo=$(cd "$(dirname "$0")/.." && pwd -P)
runner=${PROMOTE_RUNNER_DIR:-$HOME/Projects/alt-nfp-stats-runner}
python=${PYTHON:-$repo/.venv/bin/python}
default=$repo/data/dev-store
stop() { echo "STOP: $*" >&2; exit 2; }

env_file=$runner/.env
if [ -L "$env_file" ] || [ ! -f "$env_file" ]; then stop "$env_file is not the runner's own .env"; fi
[ "$(grep -c '^NFP_STORE_URI=' "$env_file")" = 1 ] || stop "$env_file names no single NFP_STORE_URI"
live=$(sed -n 's/^NFP_STORE_URI=//p' "$env_file")
case "$live" in /*) ;; *) stop "the runner's NFP_STORE_URI is not an absolute path" ;; esac
if [ -L "$live" ] || [ ! -d "$live/ledger" ]; then stop "$live is not a store root"; fi

now=$(TZ=America/New_York date +%H%M)
if [ "$now" -ge 1045 ] && [ "$now" -lt 1130 ]; then stop "inside the agent's slot, 10:45-11:30 ET"; fi
pid=$(launchctl list | awk '$3 == "com.alt-nfp-stats.sweep" {print $1}')
case "$pid" in "" | -) ;; *) stop "the agent is running a cycle (PID $pid)" ;; esac

dest=${1:-$default}
case "$dest" in /*) ;; *) stop "$dest is not an absolute path" ;; esac
case "$dest/" in "$live"/*) stop "$dest is inside the live root" ;; esac
if [ -e "$dest" ] || [ -L "$dest" ]; then
  [ "$dest" = "$default" ] || stop "$dest exists"
  if [ -L "$dest" ] || [ ! -d "$dest/ledger" ]; then stop "$dest is not a dev store"; fi
  [ "$(stat -f %i "$dest")" != "$(stat -f %i "$live")" ] || stop "$dest is the live root"
fi
new=$dest.new.$$
old=$dest.old.$$
mkdir -p "$(dirname "$dest")" || stop "cannot make $(dirname "$dest")"
cp -c -R "$live" "$new" || stop "cp failed: remove the partial clone $new"
if [ -L "$new" ] || [ ! -d "$new/ledger" ]; then stop "$new is not a real directory"; fi
[ "$(stat -f %i "$new")" != "$(stat -f %i "$live")" ] || stop "$new shares the live root's inode"
if [ -e "$dest" ]; then
  mv "$dest" "$old" || stop "cannot move $dest aside"
  mv "$new" "$dest" || stop "cannot rename $new: the previous clone is $old"
  rm -rf "$old"
else
  mv "$new" "$dest" || stop "cannot rename $new to $dest"
fi
"$python" - "$dest" << 'EOF' || stop "cannot read $dest's ledger"
import sys

from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import read_table

vintages = read_table(location(sys.argv[1], FILE_VINTAGE))
print("newest capture:", None if vintages is None else vintages["first_observed_at"].max())
EOF
echo "dev store: $dest, $(du -sh "$dest" | cut -f1), cloned from $live"
```

- [ ] **Step 4: Write `scripts/promote_runner.sh`**

```bash
#!/bin/bash
# promote_runner.sh STEP: the runner's promotion, one step per call (ADRs 0001 and 0002).
#
#   status       the time in New York, the agent's line, the runner's commit and the live root
#   root         print the live root: NFP_STORE_URI in the runner worktree's own .env
#   pause        boot the agent out; refused inside 10:45-11:30 ET and while a cycle runs
#   run ARGS...  one bls-stats command on the live root, from this checkout's committed code on
#                main, with the agent paused
#   move COMMIT  check the runner out at COMMIT and sync it offline, with the agent paused
#   doctor       the runner's `bls-stats doctor` in launchd's bare environment: it reads the
#                store root and sends one HEAD request to download.bls.gov
#   resume       lint the agent's plist and bootstrap it
#
# A stage's promotion is pause, its live steps through run, move, doctor and resume, then a check
# of the next scheduled cycle against its log. A refusal prints STOP and exits 2.
#
# Test seam: PROMOTE_RUNNER_DIR (the runner worktree).
set -u
repo=$(cd "$(dirname "$0")/.." && pwd -P)
runner=${PROMOTE_RUNNER_DIR:-$HOME/Projects/alt-nfp-stats-runner}
label=com.alt-nfp-stats.sweep
agent=gui/$(id -u)/$label
plist=$HOME/Library/LaunchAgents/$label.plist
stop() { echo "STOP: $*" >&2; exit 2; }

live_root() {
  local env_file=$runner/.env value
  if [ -L "$env_file" ] || [ ! -f "$env_file" ]; then stop "$env_file is not the runner's own .env"; fi
  [ "$(grep -c '^NFP_STORE_URI=' "$env_file")" = 1 ] || stop "$env_file names no single NFP_STORE_URI"
  value=$(sed -n 's/^NFP_STORE_URI=//p' "$env_file")
  case "$value" in /*) ;; *) stop "the runner's NFP_STORE_URI is not an absolute path" ;; esac
  if [ -L "$value" ] || [ ! -d "$value/ledger" ]; then stop "$value is not a store root"; fi
  echo "$value"
}
paused() { ! launchctl print "$agent" > /dev/null 2>&1; }
in_slot() {
  local now
  now=$(TZ=America/New_York date +%H%M)
  [ "$now" -ge 1045 ] && [ "$now" -lt 1130 ]
}
agent_line() { launchctl list | awk -v l="$label" '$3 == l'; }

step=${1:-}
[ $# -gt 0 ] && shift
case "$step" in
  status)
    live=$(live_root) || exit 2
    echo "time: $(TZ=America/New_York date '+%F %T %Z')"
    echo "agent: $(agent_line | tr '\t' ' ')"
    echo "runner: $(git -C "$runner" log --oneline -1)"
    echo "live root: $live"
    ;;
  root)
    live_root
    ;;
  pause)
    live=$(live_root) || exit 2
    if in_slot; then stop "inside the agent's slot, 10:45-11:30 ET"; fi
    if paused; then stop "the agent is not loaded"; fi
    pid=$(agent_line | awk '{print $1}')
    [ "$pid" = - ] || stop "the agent is running a cycle (PID $pid)"
    launchctl bootout "$agent" || stop "bootout failed"
    paused || stop "the agent is still loaded"
    echo "paused at $(TZ=America/New_York date '+%F %T %Z'); the live root is $live"
    ;;
  run)
    [ $# -gt 0 ] || stop "run needs a bls-stats command"
    live=$(live_root) || exit 2
    paused || stop "the agent is loaded: pause it first"
    [ "$(git -C "$repo" branch --show-current 2> /dev/null)" = main ] || stop "run the live steps from main"
    [ -z "$(git -C "$repo" status --porcelain -- packages uv.lock pyproject.toml)" ] ||
      stop "this checkout's code has uncommitted changes"
    echo "run: bls-stats $* at $(git -C "$repo" rev-parse --short HEAD), NFP_STORE_URI=$live" >&2
    export NFP_STORE_URI=$live
    exec "$repo/.venv/bin/bls-stats" "$@"
    ;;
  move)
    [ $# = 1 ] || stop "move needs one commit"
    live=$(live_root) || exit 2
    paused || stop "the agent is loaded: pause it first"
    git -C "$repo" cat-file -e "$1^{commit}" 2> /dev/null || stop "$1 is not a commit"
    [ -z "$(git -C "$runner" status --porcelain)" ] || stop "the runner's tree is not clean"
    from=$(git -C "$runner" rev-parse HEAD)
    git -C "$repo" diff --quiet "$from" "$1" -- uv.lock 'packages/*/pyproject.toml' ||
      stop "uv.lock or a package manifest changed since ${from:0:7}: the sync needs the network"
    git -C "$runner" checkout --quiet --detach "$1" || stop "checkout failed"
    (cd "$runner" && uv sync --frozen --offline --package bls-stats) || stop "uv sync failed at $1"
    got=$(env -i HOME="$HOME" PATH=/usr/bin:/bin "$runner/.venv/bin/python" -c 'from dotenv import load_dotenv; from bls_stats.core.config import base_dir, load_settings; load_dotenv(base_dir() / ".env"); print(load_settings().store_uri)')
    [ "$got" = "$live" ] || stop "in launchd's bare environment the runner resolves $got"
    echo "moved: the runner is at $(git -C "$runner" log --oneline -1), from ${from:0:7}; it resolves $live"
    ;;
  doctor)
    live_root > /dev/null || exit 2
    env -i HOME="$HOME" PATH=/usr/bin:/bin "$runner/.venv/bin/bls-stats" doctor
    ;;
  resume)
    live_root > /dev/null || exit 2
    paused || stop "the agent is already loaded"
    plutil -lint "$plist" > /dev/null || stop "$plist does not lint"
    launchctl bootstrap "gui/$(id -u)" "$plist" || stop "bootstrap failed"
    [ -n "$(agent_line)" ] || stop "the agent is not listed"
    echo "resumed at $(TZ=America/New_York date '+%F %T %Z'); the runner is at $(git -C "$runner" rev-parse --short HEAD)"
    ;;
  *)
    stop "usage: promote_runner.sh status|root|pause|run ARGS...|move COMMIT|doctor|resume"
    ;;
esac
```

- [ ] **Step 5: Run the tests**

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live
chmod +x scripts/refresh_dev_store.sh scripts/promote_runner.sh
bash -n scripts/refresh_dev_store.sh && bash -n scripts/promote_runner.sh && echo "shell: ok"
uv run --offline python -m pytest packages/bls-stats/src/bls_stats/tests/test_live_root_scripts.py -q --no-cov -p no:cacheprovider 2>&1 | tail -1
```

Expected: `shell: ok`, then `24 passed`.

- [ ] **Step 6: Lint, and run the producer suite**

Check the window, since the producer suite's `real_store` items read the live root, then:

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live
uv run --offline ruff check . && uv run --offline black --check -q packages/bls-stats/src/bls_stats/tests/test_live_root_scripts.py && echo "black: ok"
uv run --offline python -m pytest packages/bls-stats -q --no-cov -p no:cacheprovider 2>&1 | tail -1
```

Expected: `All checks passed!`, `black: ok`, and the "After Task 1" row: `<B0p+24> passed,
<D0p> deselected`.

- [ ] **Step 7: Commit**

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live
git add scripts/refresh_dev_store.sh scripts/promote_runner.sh packages/bls-stats/src/bls_stats/tests/test_live_root_scripts.py
git diff --cached --name-status
git ls-files -s scripts/refresh_dev_store.sh scripts/promote_runner.sh | cut -c1-6
git commit -m "Add the dev-store and promotion scripts, with their tests (plan 32, Task 1)"
```

Expected: `A` for the three files, and `100755` twice.

---

### Task 2: The `real_store` tests that read `ledger/release_event`

**Files:**
- Modify: `packages/bls-stats/src/bls_stats/tests/native/native_doubles.py` (module docstring,
  the import at line 22, and a new `seeded_live_root` after `live_root`).
- Modify: `packages/bls-stats/src/bls_stats/tests/native/seed_doubles.py` (module docstring; the
  constants `PLAN_25_T0` and `PLAN_25_SIZES` after `RUN`).
- Modify: `packages/bls-stats/src/bls_stats/tests/native/test_native_bind.py` (the import at line
  30; the local `PLAN_25_T0` at lines 407–412 and the literal sizes at 420–425 removed).
- Create: `packages/bls-stats/src/bls_stats/tests/native/test_native_live.py`.

**Interfaces:**
- Consumes (all on `main` today):
  - `capture.layout`'s `FILE_VINTAGE`, `RELEASE_EVENT`, `SERIES_CATALOG_VINTAGE` and `location`;
  - `capture.ledger.read_table`;
  - `capture.artifacts.CALENDAR_PROGRAM`;
  - `findings.ledger.read_findings(root, program=None, state=None)`;
  - `native.bind`'s `REVISIONS_CSV_KEY` and `seed_of(root, program) -> Seed`, where `Seed` has
    `run_id`, `members`, `t0` and `event`;
  - `native.commit.check_halt(root, program)`, which raises `ProgramHalted`;
  - `native.counters.counters(event, events, *, state_rule)`, whose result has `.revision`;
  - `native.events`' `ReleaseEvent.from_row` and `release_events(root, program)`;
  - `native.footprint`'s `FAMILY`, `STATE_RULES` and `terminal(program, family, period, *,
    state_rule)`;
  - `native.reads.as_of(root, when, program)`;
  - `native.tables`' `scan_log(root)` and `scan_state(root)`;
  - `registry.REGISTRY`.
- Produces:
  - `native_doubles.seeded_live_root() -> str`;
  - `seed_doubles.PLAN_25_T0: dict[str, datetime]` and `PLAN_25_SIZES: dict[str, int]`;
  - seven tests.

  Tasks 5, 6, 10 and 11 run the module by path. Task 6 Step 8 deselects one test by its node id:
  `…/test_native_live.py::test_no_calendar_vintage_is_pending_or_reached_the_store`.

The tests read a store root, so their red is the skip. They skip on today's unseeded root, and
Step 6 proves they can pass, and fail, on a fixture store seeded as `backfill` seeds.

- [ ] **Step 1: Add `seeded_live_root`**

In `packages/bls-stats/src/bls_stats/tests/native/native_doubles.py`, replace the module
docstring's last paragraph:

```python
`mapping_file` reads a copied LABSTAT mapping or series file, and `live_root` is the
`real_store` tests' root: `NFP_STORE_URI`'s, which they only read.
"""
```

with:

```python
`mapping_file` reads a copied LABSTAT mapping or series file. `live_root` is the `real_store`
tests' root, `NFP_STORE_URI`'s, which they only read, and `seeded_live_root` is the same root once
merge stage S2.2c has seeded it.
"""
```

Replace the import:

```python
from bls_stats.capture.layout import FILE_VINTAGE, location
```

with:

```python
from bls_stats.capture.layout import FILE_VINTAGE, RELEASE_EVENT, location
```

and append after `live_root`, at the end of the module:

```python


def seeded_live_root() -> str:
    """The live store root once merge stage S2.2c's seed commit has run, or skip the test.

    It skips as `live_root` does, and when the root holds no `ledger/release_event`, the table
    S2.2c's `real_store` tests read (M13 as amended at merge stage S2.1).
    """
    root = live_root()
    if read_table(location(root, RELEASE_EVENT)) is None:
        pytest.skip(f"{root} holds no ledger/release_event")
    return root
```

- [ ] **Step 2: Move plan 25's seed record into `seed_doubles`**

In `packages/bls-stats/src/bls_stats/tests/native/seed_doubles.py`, replace the module docstring's
middle:

```python
were cut from plan 25's seed run (`RUN`), so one `log_run` over them seeds all four programs at
their real `T₀`s. `write_releases` gives the store a release calendar, and `seeded_store` puts it
all together with each program's `seed` event and the release its seed declares its `t_max`
from (`SEED_RELEASES`; merge stage S2.3 C4).
"""
```

with:

```python
were cut from plan 25's seed run (`RUN`), so one `log_run` over them seeds all four programs:
CES, JOLTS and BED at their real `T₀`s, and QCEW earlier, since the fixtures hold two of its 49
seed vintages. `write_releases` gives the store a release calendar, and `seeded_store` puts it
all together with each program's `seed` event and the release its seed declares its `t_max`
from (`SEED_RELEASES`; merge stage S2.3 C4). `PLAN_25_T0` and `PLAN_25_SIZES` are the real
root's seed, which the `real_store` tests check.
"""
```

After:

```python
RUN = "20260923T224629.243681Z"
"""Plan 25's seed run, which created every archived fixture."""
```

insert:

```python

PLAN_25_T0: dict[str, datetime] = {
    "ces": datetime(2026, 9, 23, 22, 46, 59, 324222, tzinfo=UTC),
    "jolts": datetime(2026, 9, 23, 22, 47, 43, 397748, tzinfo=UTC),
    "bed": datetime(2026, 9, 23, 22, 48, 43, 487450, tzinfo=UTC),
    "qcew": datetime(2026, 9, 23, 22, 55, 15, 669427, tzinfo=UTC),
}
"""Each program's `T₀` on the real root: the latest `first_observed_at` among its seed vintages
(plan 25, Task 11 Step 6). The fixtures' own QCEW `T₀` is earlier, 22:55:04.050144."""

PLAN_25_SIZES: dict[str, int] = {"ces": 8, "jolts": 11, "bed": 15, "qcew": 49}
"""Each program's seed vintages on the real root, 83 in all (merge stage S2.2b, C5)."""
```

`seed_doubles.py` already imports `UTC` and `datetime`.

In `packages/bls-stats/src/bls_stats/tests/native/test_native_bind.py`, replace:

```python
from seed_doubles import RUN, log_run
```

with:

```python
from seed_doubles import PLAN_25_SIZES, PLAN_25_T0, RUN, log_run
```

Delete the module's own constant and the blank lines after it:

```python
PLAN_25_T0 = {
    "ces": datetime(2026, 9, 23, 22, 46, 59, 324222, tzinfo=UTC),
    "jolts": datetime(2026, 9, 23, 22, 47, 43, 397748, tzinfo=UTC),
    "bed": datetime(2026, 9, 23, 22, 48, 43, 487450, tzinfo=UTC),
    "qcew": datetime(2026, 9, 23, 22, 55, 15, 669427, tzinfo=UTC),
}


```

and in `test_the_real_seed_is_plan_25s_run` replace:

```python
    assert {program: len(seed.members) for program, seed in seeds.items()} == {
        "ces": 8,
        "jolts": 11,
        "bed": 15,
        "qcew": 49,
    }
```

with:

```python
    assert {program: len(seed.members) for program, seed in seeds.items()} == PLAN_25_SIZES
```

`test_native_bind.py` still uses `datetime` and `UTC` elsewhere, so its imports stay.

- [ ] **Step 3: Run the bind module**

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live
uv run --offline python -m pytest packages/bls-stats/src/bls_stats/tests/native/test_native_bind.py -q --no-cov -p no:cacheprovider 2>&1 | tail -1
```

Expected: every test passes, `test_the_real_seed_is_plan_25s_run` among them (it reads the real
root's `file_vintage`: run it outside 10:45–11:30 ET).

- [ ] **Step 4: Write the module**

Create `packages/bls-stats/src/bls_stats/tests/native/test_native_live.py`:

```python
"""The live root after S2.2c's seed commit (merge stage S2.2c; S2.2b spec, C18 and Handoff).

Marked `real_store`: each test reads the root `NFP_STORE_URI` names, and writes nothing. In a
development checkout that is the dev store, a clone of the live root that
`scripts/refresh_dev_store.sh` recreates (ADR 0001): refresh it first. Each test skips until the
root holds `ledger/release_event`, which S2.2c's seed commit creates (`seeded_live_root`; M13 as
amended at merge stage S2.1). The two counter tests read every live row of `store/observation`,
one program at a time on Polars' streaming engine, and the `as_of` test reads CES's seed, so
those three are also `slow`.

No test pins a JOLTS state-family value. The state rule is plan 30's Task 11's
(`native.footprint.JOLTS_STATE_RULE`), and the state counters the seed wrote under it are
permanent, so each check holds under either rule in `STATE_RULES`.

`test_no_calendar_vintage_is_pending_or_reached_the_store` holds once the moved runner's first
`calendar refresh` has marked the `_calendar` vintages the runner at `b50a254` captured. Against
the live root itself, run the module outside the daily cycle's 10:45–11:30 ET window: a cycle
writes several tables in turn.
"""

from datetime import timedelta

import polars as pl
import pytest
from bls_stats.capture.artifacts import CALENDAR_PROGRAM
from bls_stats.capture.layout import FILE_VINTAGE, SERIES_CATALOG_VINTAGE, location
from bls_stats.capture.ledger import read_table
from bls_stats.findings.ledger import read_findings
from bls_stats.native.bind import REVISIONS_CSV_KEY, seed_of
from bls_stats.native.commit import check_halt
from bls_stats.native.counters import counters
from bls_stats.native.events import ReleaseEvent, release_events
from bls_stats.native.footprint import FAMILY, STATE_RULES, terminal
from bls_stats.native.reads import as_of
from bls_stats.native.tables import scan_log, scan_state
from bls_stats.registry import REGISTRY
from native_doubles import seeded_live_root
from seed_doubles import PLAN_25_SIZES, PLAN_25_T0, RUN, SEED_RELEASES

N6 = "n6_prev_value_chain"
LIVE = ("observed", "seed")
"""The provenances a live commit writes; S3's `reconstructed` rows are not live."""
DECLARED = {program: ref_date for program, _, _, ref_date in SEED_RELEASES}
"""Each seed's declared `t_max`, as a `ref_date`: its program's latest release at or before `T₀`."""


def _seed_event(root: str, program: str) -> ReleaseEvent:
    """The program's one `seed` event, as stored."""
    seeds = release_events(root, program).filter(pl.col("release_kind") == "seed")
    assert seeds.height == 1, (program, seeds.height)
    return ReleaseEvent.from_row(seeds.row(0, named=True))


@pytest.mark.real_store
def test_each_program_has_one_seed_event_at_plan_25s_t0() -> None:
    """`backfill` put one `seed` event per program, at plan 25's `T₀` (S2.2b C5; #12), with the
    `t_max` the calendar declares and no footprint (S2.3 C2, C4)."""
    root = seeded_live_root()
    for program in REGISTRY:
        event, seed = _seed_event(root, program), seed_of(root, program)
        assert seed.run_id == RUN, program
        assert event.release_event_id == seed.event.release_event_id, program
        assert (event.knowledge_time, event.first_observed_at) == (PLAN_25_T0[program],) * 2
        assert (event.knowledge_time_source, event.knowledge_time_flags) == ("seed", ()), program
        assert (event.scheduled_at, event.geography_family) == (None, seed.event.geography_family)
        assert event.t_max_ref_date == DECLARED[program], program
        assert (event.expected_footprint, event.observed_footprint) == (None, None), program


@pytest.mark.real_store
def test_the_seed_commit_took_plan_25s_83_vintages() -> None:
    """82 seed vintages are `parsed` under their program's seed event, and the revisions CSV is
    `skipped` with no event (P2)."""
    root = seeded_live_root()
    vintages = read_table(location(root, FILE_VINTAGE))
    sizes = {}
    for program in REGISTRY:
        seed = seed_of(root, program)
        members = vintages.filter(pl.col("file_vintage_id").is_in(list(seed.members)))
        bound = members.filter(pl.col("artifact_key") != REVISIONS_CSV_KEY)
        assert set(bound["parse_state"]) == {"parsed"}, (program, bound["parse_state"].to_list())
        assert set(bound["release_event_id"]) == {seed.event.release_event_id}, program
        csv = members.filter(pl.col("artifact_key") == REVISIONS_CSV_KEY)
        expected = [("skipped", None)] if program == "qcew" else []
        assert csv.select("parse_state", "release_event_id").rows() == expected, program
        sizes[program] = members.height
    assert sizes == PLAN_25_SIZES and sum(sizes.values()) == 83


@pytest.mark.real_store
def test_no_calendar_vintage_is_pending_or_reached_the_store() -> None:
    """`calendar refresh` marked every `_calendar` vintage, with no event, and none wrote a
    `store/` row (S1.3b spec, Handoff; S2.2b C7)."""
    root = seeded_live_root()
    vintages = read_table(location(root, FILE_VINTAGE))
    calendar = vintages.filter(pl.col("program") == CALENDAR_PROGRAM)
    pending = calendar.filter(pl.col("parse_state") == "pending")
    assert calendar.height
    assert pending.is_empty(), pending.select("artifact_key", "sequence").rows()
    assert calendar["release_event_id"].null_count() == calendar.height
    ids = calendar["file_vintage_id"].to_list()
    written = (pl.col("program") == CALENDAR_PROGRAM) | pl.col("file_vintage_id").is_in(ids)
    catalogs = pl.scan_delta(location(root, SERIES_CATALOG_VINTAGE))
    for table in (scan_log(root), scan_state(root), catalogs):
        assert table.filter(written).select(pl.len()).collect().item() == 0


@pytest.mark.real_store
def test_no_n6_finding_holds_a_program() -> None:
    """N6 passed after each commit: no `n6_prev_value_chain` finding is held in a state but
    `resolved`, so `check_halt` refuses no program (S2.2 C9; S2.2b C10)."""
    root = seeded_live_root()
    findings = read_findings(root)
    holding = findings.filter((pl.col("rule_id") == N6) & (pl.col("state") != "resolved"))
    assert holding.is_empty(), holding.select("program", "file_vintage_id", "state").rows()
    for program in REGISTRY:
        check_halt(root, program)  # raises ProgramHalted


@pytest.mark.real_store
@pytest.mark.slow
def test_the_seed_rows_carry_the_seed_events_counters() -> None:
    """Each seed row is a `first_print` at `T₀` with `benchmark` 0 and the `revision` its seed
    event's declared `t_max` gives under one state rule (S2.3 C5); no live row precedes `T₀`."""
    root = seeded_live_root()
    for program in REGISTRY:
        event, t0 = _seed_event(root, program), PLAN_25_T0[program]
        log = scan_log(root).filter(pl.col("program") == program)
        expected = {rule: counters(event, [], state_rule=rule).revision for rule in STATE_RULES}
        checked = (
            log.filter(pl.col("release_event_id") == event.release_event_id)
            .select(
                rows=pl.len(),
                seed=(pl.col("provenance") == "seed").all(),
                at_t0=(pl.col("knowledge_time") == t0).all(),
                first=(pl.col("change_kind") == "first_print").all(),
                benchmark=pl.col("benchmark").eq_missing(0).all(),
                **{rule: pl.col("revision").eq_missing(e).all() for rule, e in expected.items()},
            )
            .collect(engine="streaming")
            .row(0, named=True)
        )
        assert checked["rows"], program
        assert all(checked[name] for name in ("seed", "at_t0", "first", "benchmark")), checked
        assert any(checked[rule] for rule in STATE_RULES), (program, checked)
        earlier = log.filter(pl.col("provenance").is_in(LIVE) & (pl.col("knowledge_time") < t0))
        assert earlier.select(pl.len()).collect(engine="streaming").item() == 0, program


@pytest.mark.real_store
@pytest.mark.slow
def test_every_live_rows_counters_lie_within_its_programs_reach() -> None:
    """Req 13's counters on every `observed` and `seed` row (S2.3 C5): both set; `revision` from
    0 to the cell's terminal revision under either state rule; `benchmark` from 0 to the number
    of the program's `routine` events that carry `benchmark`."""
    root = seeded_live_root()
    for program in REGISTRY:
        carried = pl.col("secondary_kinds").list.contains("benchmark")
        events = release_events(root, program)
        annual = events.filter((pl.col("release_kind") == "routine") & carried).height
        cells = (
            scan_log(root)
            .filter((pl.col("program") == program) & pl.col("provenance").is_in(LIVE))
            .group_by(family=FAMILY, quarter=(pl.col("ref_date").dt.month() - 1) // 3 + 1)
            .agg(
                unset=pl.col("revision").null_count() + pl.col("benchmark").null_count(),
                low=pl.min_horizontal(pl.col("revision").min(), pl.col("benchmark").min()),
                revision=pl.col("revision").max(),
                benchmark=pl.col("benchmark").max(),
            )
            .collect(engine="streaming")
        )
        assert cells.height, program
        for cell in cells.iter_rows(named=True):
            period = (2000, cell["quarter"])  # only QCEW's terminal revision reads the quarter
            reach = max(
                terminal(program, cell["family"], period, state_rule=rule) for rule in STATE_RULES
            )
            assert (cell["unset"], cell["low"] >= 0) == (0, True), (program, cell)
            assert cell["revision"] <= reach and cell["benchmark"] <= annual, (program, cell)


@pytest.mark.real_store
@pytest.mark.slow
def test_ces_as_of_t0_reads_the_seed() -> None:
    """`as_of` at CES's `T₀` is the seed's rows, and just before it no live row (Req 14; P3).

    CES only: a four-program `as_of` run, dominated by QCEW's 30.6M seed rows, peaked at
    10.2 GiB on S2.2b's rehearsal clone, and CES alone at 0.51 GiB."""
    root = seeded_live_root()
    event, t0 = _seed_event(root, "ces"), PLAN_25_T0["ces"]
    live = pl.col("provenance") != "reconstructed"
    known = as_of(root, t0, "ces").filter(live).group_by("release_event_id").len().collect()
    seeded = scan_log(root).filter(
        (pl.col("program") == "ces") & (pl.col("release_event_id") == event.release_event_id)
    )
    assert known.rows() == [(event.release_event_id, seeded.select(pl.len()).collect().item())]
    before = as_of(root, t0 - timedelta(microseconds=1), "ces").filter(live)
    assert before.select(pl.len()).collect().item() == 0
```

- [ ] **Step 5: Run it against the unseeded root**

Check the window: before Task 4 the `.env` names the live root. Then:

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live
uv run --offline python -m pytest packages/bls-stats/src/bls_stats/tests/native/test_native_live.py -m "not network" -rs -q --no-cov -p no:cacheprovider 2>&1 | tail -3
```

Expected: `SKIPPED [7] …native_doubles.py:<line>: /Users/lowell/Projects/alt-nfp-stats/data/store
holds no ledger/release_event`, then `7 skipped`. A skip for `NFP_STORE_URI is unset` means `.env`
did not load: check the worktree's `.env` link.

- [ ] **Step 6: Prove it on a fixture store**

The script seeds and parses the fifteen archived fixtures under a temporary root, as `backfill`
and `reparse --pending` do. It marks the `_calendar` vintage as `calendar refresh` would, then
calls each test with the fixtures' own `T₀` and sizes in place of plan 25's:

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live
FX=$(mktemp -d -t s22c-fx) && echo "$FX" && FX="$FX" uv run --offline python - <<'EOF'
"""Plan 32's fixture proof: the new module against a fixture store seeded as backfill seeds."""

import os
import sys
import traceback
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, "packages/bls-stats/src/bls_stats/tests/native")
root = os.environ["FX"]
os.environ["NFP_STORE_URI"] = root

import polars as pl
from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import read_table
from bls_stats.native import driver
from bls_stats.native.commit import mark_vintage
from bls_stats.registry import REGISTRY
from native_doubles import archived_store
from seed_doubles import SEED_RELEASES, log_run, write_releases

log_run(root, archived_store(Path(root)))
write_releases(root, list(SEED_RELEASES))
for program in REGISTRY:
    driver.seed(root, program)
    driver.parse(root, program, "pending")
vintages = read_table(location(root, FILE_VINTAGE))
for vintage_id in vintages.filter(pl.col("program") == "_calendar")["file_vintage_id"]:
    mark_vintage(root, vintage_id, state="parsed")  # as calendar refresh marks it

import test_native_live as live

live.PLAN_25_T0 = {**live.PLAN_25_T0, "qcew": datetime(2026, 9, 23, 22, 55, 4, 50144, tzinfo=UTC)}
live.PLAN_25_SIZES = {"ces": 3, "jolts": 5, "bed": 5, "qcew": 2}  # the fixtures' seed
for name in sorted(n for n in dir(live) if n.startswith("test_")):
    try:
        getattr(live, name)()
        print(f"PASS {name}")
    except AssertionError as error:
        print(f"FAIL {name}: {traceback.format_exception_only(error)[-1].strip()[:90]}")
EOF
```

Expected, as at planning:

```text
PASS test_ces_as_of_t0_reads_the_seed
PASS test_each_program_has_one_seed_event_at_plan_25s_t0
PASS test_every_live_rows_counters_lie_within_its_programs_reach
PASS test_no_calendar_vintage_is_pending_or_reached_the_store
PASS test_no_n6_finding_holds_a_program
FAIL test_the_seed_commit_took_plan_25s_83_vintages: AssertionError: qcew
PASS test_the_seed_rows_carry_the_seed_events_counters
```

The one FAIL is the fixtures' lack of a revisions CSV, so the test's QCEW clause sees none. That
is a red for the right reason. Then remove the fixture root by the literal path the script
printed: `rm -rf /var/folders/…/s22c-fx.<suffix>`.

- [ ] **Step 7: Lint**

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live
uv run --offline ruff check . && uv run --offline black --check -q packages/bls-stats/src/bls_stats/tests/native && echo "black: ok"
```

Expected: `All checks passed!` and `black: ok`.

- [ ] **Step 8: Run the producer suite**

Check the window, then:

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live
uv run --offline python -m pytest packages/bls-stats -q --no-cov -p no:cacheprovider 2>&1 | tail -1
```

Expected: Task 1's producer count, with `4 skipped` and three more deselected (at planning,
`862 passed, 4 skipped, 10 deselected`).

- [ ] **Step 9: Commit**

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live
T=packages/bls-stats/src/bls_stats/tests/native
git add $T/native_doubles.py $T/seed_doubles.py $T/test_native_bind.py $T/test_native_live.py specs/plans/32-bls-stats-merge-s2.2c.md
git diff --cached --name-status
git commit -m "Add the real_store tests that read the seeded root's release events (plan 32, Task 2)"
```

Expected: `M` for the three modules and this plan, `A` for `test_native_live.py`.

---

### Task 3: The docs: the split's, then the present tense

**Files:**
- Create: `data/s2.2c/docs_flip.py` (scratch).
- Modify, in the split's commit:
  - `CLAUDE.md`: the Commands block, the storage rule's `.env` bullet, and the `NFP_STORE_URI`
    row;
  - `specs/bls-stats-merge.md`: M10's amendment, and P10's cell;
  - `docs/bls-stats/cli.md`: the runner worktree's setup and bullets;
  - `docs/bls-stats/getting-started.md`: the `NFP_STORE_URI` row, and the retired cron note;
  - `packages/bls-stats/CLAUDE.md`: the Key Commands comment's last line, and the `T₀` bullet's
    tail.
- Modify, in the present tense's commit:
  - `docs/bls-stats/cli.md`, `index.md` and `getting-started.md`;
  - `docs/bls-stats/concepts/storage.md`, `pipeline.md`, `change-log.md` and `vintage-model.md`;
  - `packages/bls-stats/CLAUDE.md`;
  - `packages/bls-stats/src/bls_stats/cli.py`: the `backfill`, `reparse` and `store maintain`
    docstrings, one sentence each.

**Interfaces:**
- Produces: `cli.md`'s plist whose `ProgramArguments` string is the Sunday line, with `YOU`. Task
  10 Step 4 installs exactly that string, with `YOU` → `lowell`.

What stays as written:
- `cli.md`'s runner bullets on the permanent single-writer rule, and its reparse and findings
  sections;
- `storage.md`'s schedule paragraph, "installed at stage S2.2c", which becomes true;
- the root `pyproject.toml`'s marker text and M13, which name the tests Task 2 adds;
- every dated spec note but M10's and P10's, which Completion amends.

- [ ] **Step 1: Write the edit script**

Write `$S/docs_flip.py` (with `S=/Users/lowell/Projects/alt-nfp-stats/data/s2.2c`):

```python
"""Plan 32 Task 3's docs, in two parts, `split` first, each its own commit.

`split` describes ADR 0001's dev store and the two scripts, and amends M10, P10 and the root
`CLAUDE.md`'s table. `flip` puts the seeded root and the promoted runner in the present tense.
Each (path, old, new) replaces exactly one occurrence; nothing is written unless all match.
Run from the checkout's root: `python docs_flip.py split|flip`.
"""

import sys
from pathlib import Path

ROOT = Path.cwd()
SUNDAY = (
    'B=/Users/YOU/Projects/alt-nfp-stats-runner/.venv/bin/bls-stats; worst=0; for c in "calendar '
    'refresh" ingest sweep; do $B $c; rc=$?; echo "$c exit $rc"; if [ $rc -gt $worst ]; then '
    'worst=$rc; fi; done; if [ "$(date +%u)" = 7 ]; then $B store maintain; rc=$?; echo "store '
    'maintain exit $rc"; if [ $rc -gt $worst ]; then worst=$rc; fi; fi; exit $worst'
)
DAILY = (
    'B=/Users/YOU/Projects/alt-nfp-stats-runner/.venv/bin/bls-stats; worst=0; for c in "calendar '
    'refresh" ingest sweep; do $B $c; rc=$?; echo "$c exit $rc"; if [ $rc -gt $worst ]; then '
    "worst=$rc; fi; done; exit $worst"
)
CLI, PY = "docs/bls-stats/cli.md", "packages/bls-stats/src/bls_stats/cli.py"
CONCEPTS, GUIDE = "docs/bls-stats/concepts", "docs/bls-stats/getting-started.md"
CLAUDE, ROOT_CLAUDE, MERGE = "packages/bls-stats/CLAUDE.md", "CLAUDE.md", "specs/bls-stats-merge.md"
AMENDED = "*Amended 2026-09-28 by ADR 0001 (owner), applied at merge stage S2.2c (plan 32):*"

SPLIT = [
    (
        ROOT_CLAUDE,
        "uv run bls-stats --help                   # producer CLI: sweep, ingest, backfill, reparse,"
        " calendar, gaps, store, findings, doctor\n",
        "uv run bls-stats --help                   # producer CLI: sweep, ingest, backfill, reparse,"
        " calendar, gaps, store, findings, doctor\n"
        "scripts/refresh_dev_store.sh              # re-clone data/dev-store from the live root"
        " (ADR 0001)\n"
        "scripts/promote_runner.sh status          # the runner's promotion, one step per call"
        " (ADR 0002)\n",
    ),
    (
        ROOT_CLAUDE,
        "  - There is one gitignored `.env` at the repository root. The root `conftest.py` loads it\n"
        "    once, and so does each CLI's entry callback (`<NFP_BASE_DIR>/.env`).\n",
        "  - There is one gitignored `.env` at the repository root. The root `conftest.py` loads it\n"
        "    once, and so does each CLI's entry callback (`<NFP_BASE_DIR>/.env`). The runner worktree\n"
        "    keeps its own copy, the one file that names the live root (ADR 0001).\n",
    ),
    (
        ROOT_CLAUDE,
        "  | `NFP_STORE_URI` | producer | `data/store` under `NFP_BASE_DIR` | The producer store: the"
        " interim local root now, an AWS S3 bucket after the S6 cut-over. |\n",
        "  | `NFP_STORE_URI` | producer | `data/store` under `NFP_BASE_DIR`; the repository `.env` sets"
        " `data/dev-store` | The producer store. Development reads and writes `data/dev-store`, a"
        " clone of the live root that `scripts/refresh_dev_store.sh` recreates. The live root, the"
        " interim local `data/store` now and an AWS S3 bucket after the S6 cut-over, is named only in"
        " the runner's own `.env`; a write to it outside the agent's cycle runs with the agent paused"
        " by `scripts/promote_runner.sh` (ADRs 0001 and 0002). |\n",
    ),
    (
        MERGE,
        "  fallback; scratch goes to temporary directories.\n\n**M11 — Operations.**\n",
        "  fallback; scratch goes to temporary directories.\n"
        "\n"
        f"{AMENDED} the\n"
        "default of `NFP_STORE_URI` is unchanged, and no development checkout relies on it. The\n"
        "repository-root `.env` sets `data/dev-store` under `NFP_BASE_DIR`, a copy-on-write clone of\n"
        "the live root that `scripts/refresh_dev_store.sh` recreates. The live root, `data/store`\n"
        "under the main checkout until S6.2, is named only in the runner worktree's own `.env`, a\n"
        "copy rather than a link, which that script and `scripts/promote_runner.sh` read; a write to\n"
        "it outside the agent's cycle runs with the agent paused\n"
        "(`specs/adr/0001-split-the-live-root-from-the-dev-store.md` and\n"
        "`specs/adr/0002-promote-the-runner-at-every-stage-exit.md`).\n"
        "\n"
        "**M11 — Operations.**\n",
    ),
    (
        MERGE,
        "`BLS_API_KEY` and `BLS_LOG_LEVEL` are unchanged. |",
        "`BLS_API_KEY` and `BLS_LOG_LEVEL` are unchanged. "
        f"{AMENDED} the default stays `data/store` under `NFP_BASE_DIR`; the repository-root `.env`"
        " sets `data/dev-store`, a clone of the live root, and only the runner worktree's own `.env`"
        " names the live root (M10 as amended). |",
    ),
    (
        CLI,
        "ln -s ~/Projects/alt-nfp-stats/.env .env    # the checkout's NFP_STORE_URI and BLS_CONTACT_EMAIL\n",
        "cp -p ~/Projects/alt-nfp-stats/.env .env    # its own copy: then set NFP_STORE_URI to the live root\n",
    ),
    (
        CLI,
        "- `<commit>` is the `main` commit the runner runs. Move it forward deliberately after each\n"
        "  merge, so a development branch never runs against the real archive:\n"
        "  `git -C ~/Projects/alt-nfp-stats-runner checkout --detach <commit>`, then the `uv sync` above.\n",
        "- `<commit>` is the `main` commit the runner runs. Each stage's Exit moves it to the stage's\n"
        "  merge with `scripts/promote_runner.sh`, one step per call (ADR 0002): `pause` boots the\n"
        "  agent out; `run` runs the stage's live steps, if it has any, from the main checkout at that\n"
        "  merge; `move <commit>` checks the runner out there and runs the `uv sync` above, offline;\n"
        "  `doctor` runs the runner's `bls-stats doctor`; `resume` bootstraps the agent. The next\n"
        "  scheduled cycle is then checked against its log.\n",
    ),
    (
        CLI,
        "- The runner is the real root's only writer, one command at a time (BLS Req 7a). The\n"
        "  development checkout's `.env` names the same root, so run `sweep`, `ingest`,\n"
        "  `calendar build|refresh`, `backfill`, `reparse`, `findings ack|resolve` or `store maintain`\n"
        "  there only with `NFP_STORE_URI` pointed at a scratch path in the same command.\n",
        "- The runner is the real root's only writer, one command at a time (BLS Req 7a), and its own\n"
        "  `.env` is the one file that names the live root. The development checkout's `.env` names\n"
        "  `data/dev-store`, a copy-on-write clone of the live root that `scripts/refresh_dev_store.sh`\n"
        "  recreates, so every command there reads and writes the clone (ADR 0001). The script refuses\n"
        "  to clone inside the agent's slot, and prints the clone's newest capture, so a stale clone\n"
        "  shows.\n",
    ),
    (
        GUIDE,
        "| `NFP_STORE_URI` | `data/store` under `NFP_BASE_DIR` | Store root: a local path (the interim"
        " durable store) or `s3://bucket/prefix`. `doctor` warns on a local path. |\n",
        "| `NFP_STORE_URI` | `data/store` under `NFP_BASE_DIR` | Store root: a local path (the interim"
        " durable store) or `s3://bucket/prefix`. `doctor` warns on a local path. The repository's"
        " `.env` sets `data/dev-store`, a clone of the live root; only the runner's own `.env` names"
        " the live root. |\n",
    ),
    (
        GUIDE,
        "    checkout. `ingest` now runs in the daily cycle from the runner worktree alone: the\n"
        "    development checkout's `.env` names the same root, which takes one writer at a time.\n",
        "    checkout. `ingest` now runs in the daily cycle from the runner worktree alone, the live\n"
        "    root's one writer; the development checkout's `.env` names a clone of it.\n",
    ),
    (
        CLAUDE,
        "# moves. Here, run any of them only with NFP_STORE_URI at a scratch path.\n",
        "# moves. Here they read and write data/dev-store, the clone .env names (ADR 0001).\n",
    ),
    (
        CLAUDE,
        "  checkout: this checkout's `.env` names the same root, and a second writer would break Req 7a's\n"
        "  single-writer rule. Run a capture command here only with `NFP_STORE_URI` at a scratch path in\n"
        "  the same command; a sweep there still downloads about 7.1 GB.\n",
        "  checkout: this checkout's `.env` names `data/dev-store`, a clone of the live root that\n"
        "  `scripts/refresh_dev_store.sh` recreates, and only the runner's own `.env` names the live\n"
        "  root (ADR 0001). A sweep here still downloads about 7.1 GB.\n",
    ),
]

FLIP = [
    (
        CLI,
        "| Once per program, at a capture root; the real root's is stage S2.2c's |",
        "| Once per program, at a capture root; the real root's ran at stage S2.2c |",
    ),
    (
        CLI,
        "| Ad hoc; a store writer, at a capture root |",
        "| Ad hoc; a store writer at a capture root: on the live root, from the runner with the agent"
        " paused |",
    ),
    (
        CLI,
        "| Weekly, inside the daily loop on Sundays (stage S2.2c installs it) |",
        "| Weekly, inside the daily loop on Sundays |",
    ),
    (
        CLI,
        "after `sweep` on Sundays, compacting every table of the store layout and vacuuming none — stage\n"
        "S2.2c installs that line with the runner's move.\n"
        "\n"
        '!!! warning "The runner is not here yet (merge stage S2.2b, 2026-09-25)"\n'
        "    This page describes what this branch ships: the parse inside `ingest` and `sweep`,\n"
        "    `ingest`'s `skipped` and stale-copy `deferred` statuses, `calendar build|refresh` marking\n"
        "    `_calendar` vintages, and the native `backfill`, `reparse`, `store` and `findings` commands.\n"
        "    The runner worktree that writes the real root ([below](#scheduling-the-daily-cycle)) is\n"
        "    still checked out at `b50a254`, before this stage: its `ingest` and `sweep` only capture;\n"
        "    its `backfill`, `gaps` and `store` commands are the as-built ones (`backfill` and `gaps`\n"
        "    refuse a capture root, the opposite of what this page describes); and it has no `reparse`,\n"
        "    which arrives with this stage, and no `findings` commands at all, which arrived with stage\n"
        "    S2.1, after it. Stage S2.2c moves the runner past this stage, after stage S2.3.\n",
        "after `sweep` on Sundays, compacting every table of the store layout and vacuuming none. The\n"
        "runner has run this cycle against the real root since stage S2.2c seeded it\n"
        "([Scheduling the daily cycle](#scheduling-the-daily-cycle)).\n",
    ),
    (
        CLI,
        "delta-rs's own log-cleanup schedule. It writes the store: against the real root only the runner\n"
        "runs it, outside the daily cycle, on the schedule below.\n",
        "delta-rs's own log-cleanup schedule. It writes the store: against the real root only the runner\n"
        "runs it, on Sundays after the daily cycle's `sweep` ([below](#scheduling-the-daily-cycle)).\n",
    ),
    (
        CLI,
        "stage S1.3's Live STOP), and ran `sweep` alone until stage S1.3b.\n",
        "stage S1.3's Live STOP), and ran `sweep` alone until stage S1.3b. From stage S2.2c, which\n"
        "seeded the real root, `ingest` and `sweep` also parse what they capture, and on Sundays\n"
        "`store maintain` follows `sweep`.\n",
    ),
    (
        CLI,
        "  to clone inside the agent's slot, and prints the clone's newest capture, so a stale clone\n"
        "  shows.\n",
        "  to clone inside the agent's slot, and prints the clone's newest capture, so a stale clone\n"
        "  shows.\n"
        "- `reparse` and `findings ack|resolve` run against the live root by hand, with the agent\n"
        "  paused: `scripts/promote_runner.sh pause`, then the runner's own\n"
        "  `~/Projects/alt-nfp-stats-runner/.venv/bin/bls-stats`, then\n"
        "  `scripts/promote_runner.sh resume`. Stage S2.2c seeded the live root once, running\n"
        "  `backfill` and `reparse` through `scripts/promote_runner.sh run` from `main` at the commit\n"
        "  the runner then moved to.\n",
    ),
    (
        CLI,
        "- The agent runs the three commands through one `/bin/sh -c`, each whatever the one before\n"
        "  exited. The shell appends `<command> exit <code>` to the log after each, then exits with the\n"
        "  worst code, which `launchctl print` reports as the last exit code.\n",
        "- The agent runs the three commands through one `/bin/sh -c`, each whatever the one before\n"
        "  exited, then `store maintain` on Sundays. The shell appends `<command> exit <code>` to the\n"
        "  log after each, then exits with the worst code, which `launchctl print` reports as the last\n"
        "  exit code.\n",
    ),
    (CLI, f"    <string>{DAILY}</string>\n", f"    <string>{SUNDAY}</string>\n"),
    (
        CLI,
        "**The Sunday line (stage S2.2c, not yet installed).** `store maintain` runs weekly, inside this\n"
        "same loop, right after `sweep`, but only on Sundays (`date +%u` is `7`) — so it never runs\n"
        "beside a cycle, keeping one writer at a time (Req 7a). Stage S2.2c adds this to the `-c` string\n"
        "above, once it also moves the runner's commit forward past this stage:\n"
        "\n"
        "```text\n"
        f"{SUNDAY}\n"
        "```\n"
        "\n"
        "Until then, the runner's plist is the one above, unchanged: no schedule runs `store maintain`\n"
        "against the real root, and the command it would run there is still the as-built one — this\n"
        "stage's `store maintain`, over the native store layout, has not run against the real root at\n"
        "all yet.\n",
        "**The Sunday line.** The `-c` string's last clause runs `store maintain` weekly, inside this\n"
        "same loop, right after `sweep`, but only on Sundays (`date +%u` is `7`) — so it never runs\n"
        "beside a cycle, keeping one writer at a time (Req 7a). The shell reads `date +%u` when the loop\n"
        "runs, so a Sunday cycle that a sleeping Mac runs after midnight skips that week's compaction;\n"
        "run `store maintain` by hand from the runner, with the agent paused, to make it up.\n",
    ),
    (
        "docs/bls-stats/index.md",
        "    every seeded program's captured vintages — the flow below is current. Nothing has run\n"
        "    against the real root yet: it holds only `pending` vintages until stage S2.2c seeds it and\n"
        "    moves the runner, after stage S2.3.\n",
        "    every seeded program's captured vintages — the flow below is current.\n",
    ),
    (
        f"{CONCEPTS}/storage.md",
        "    (C15); `store maintain` now compacts every table below. Nothing has run against the real root\n"
        "    yet — stage S2.2c seeds it and moves the runner, after stage S2.3.\n",
        "    (C15); `store maintain` now compacts every table below.\n",
    ),
    (
        f"{CONCEPTS}/pipeline.md",
        "    this page used to describe, which retired with it (C15). The routine runs for real today,\n"
        "    tested on fixture stores and rehearsed on a scratch clone — nothing has run against the real\n"
        "    root yet: stage S2.2c seeds it and moves the runner, after stage S2.3.\n",
        "    this page used to describe, which retired with it (C15). The runner's daily cycle runs it on\n"
        "    the real root, which stage S2.2c seeded.\n",
    ),
    (
        f"{CONCEPTS}/change-log.md",
        "    retired. Nothing has run against the real root yet — stage S2.2c seeds it and moves the\n"
        "    runner, after stage S2.3.\n",
        "    retired. The runner's daily cycle writes it on the real root, which stage S2.2c seeded.\n",
    ),
    (
        f"{CONCEPTS}/vintage-model.md",
        "    as-built observation store this page used to describe is retired (C15). Binding, diffing and\n"
        "    committing run for real, on fixture stores; nothing has run against the real root yet —\n"
        "    stage S2.2c seeds it and moves the runner, after stage S2.3.\n",
        "    as-built observation store this page used to describe is retired (C15). Binding, diffing and\n"
        "    committing run for real, on the real root since stage S2.2c seeded it.\n",
    ),
    (
        GUIDE,
        "    This sequence is proven on fixtures and rehearsed on a scratch clone of the real root, but\n"
        "    has not run against the real root itself: it still holds only `pending` vintages, under the\n"
        "    runner's checkout at `b50a254`, which predates this stage. Stage S2.2c runs `backfill` and\n"
        "    `reparse` there, after stage S2.3, then moves the runner\n"
        "    ([Scheduling the daily cycle](cli.md#scheduling-the-daily-cycle)). Until then, run any\n"
        "    `bls-stats` write here only with `NFP_STORE_URI` at a scratch path in the same command.\n",
        "    This sequence is proven on fixtures and rehearsed on a scratch clone of the real root, and\n"
        "    stage S2.2c ran it on the real root through `scripts/promote_runner.sh`\n"
        "    ([Scheduling the daily cycle](cli.md#scheduling-the-daily-cycle)). Only the runner writes\n"
        "    the real root; here `.env` names `data/dev-store`, a clone of it.\n",
    ),
    (
        GUIDE,
        "it never runs beside a cycle; stage S2.2c installs that line with the runner's move. It compacts\n"
        "every table of the store layout that exists, and vacuums none.\n",
        "it never runs beside a cycle. It compacts every table of the store layout that exists, and vacuums\n"
        "none.\n",
    ),
    (
        CLAUDE,
        "# sweep, ingest, calendar build|refresh, findings ack|resolve and store maintain write the store on\n"
        "# an ongoing basis: only the runner runs them against the real root (docs/bls-stats/cli.md).\n"
        "# backfill and reparse seed and catch up the real root once, at stage S2.2c, before the runner\n"
        "# moves. Here they read and write data/dev-store, the clone .env names (ADR 0001).\n",
        "# sweep, ingest, calendar build|refresh, backfill, reparse, findings ack|resolve and store\n"
        "# maintain write the store: only the runner runs them against the live root, which stage S2.2c\n"
        "# seeded (docs/bls-stats/cli.md). Here they read and write data/dev-store, the clone .env names.\n",
    ),
    (
        CLAUDE,
        "  S2.2b C5). The real root has not been seeded yet — it holds only `pending` vintages until\n"
        "  stage S2.2c. Only the scheduled runner writes it (`docs/bls-stats/cli.md`), never a development\n",
        "  S2.2b C5). Stage S2.2c seeded the real root at plan 25's `T₀`s. Only the scheduled runner\n"
        "  writes it (`docs/bls-stats/cli.md`), never a development\n",
    ),
    (
        PY,
        "    left behind. It writes the store: against the real root only stage S2.2c runs it. Exit\n"
        "    code: `0` when every named program is seeded; `1` when a seed vintage failed or a program\n"
        "    is halted; `2` when it cannot start: not a capture root, a ledger table that does not read,\n"
        "    or a named program with no capture.\n",
        "    left behind. It writes the store: stage S2.2c ran it against the real root, through\n"
        "    `scripts/promote_runner.sh`. Exit code: `0` when every named program is seeded; `1` when a\n"
        "    seed vintage failed or a program is halted; `2` when it cannot start: not a capture root, a\n"
        "    ledger table that does not read, or a named program with no capture.\n",
    ),
    (
        PY,
        "    a `seed_input` vintage exits 2 before any write. It writes the store: against the real root\n"
        "    only stage S2.2c runs it. Exit code: `0` when every selected vintage ends `parsed` or\n"
        "    `skipped`, or none is selected; `1` when some fail or are held or halted; `2` when all fail,\n"
        "    the program is halted or has no `seed` event, or it cannot start.\n",
        "    a `seed_input` vintage exits 2 before any write. It writes the store: against the real root\n"
        "    it runs from the runner, with the agent paused. Exit code: `0` when every selected vintage\n"
        "    ends `parsed` or `skipped`, or none is selected; `1` when some fail or are held or halted;\n"
        "    `2` when all fail, the program is halted or has no `seed` event, or it cannot start.\n",
    ),
    (
        PY,
        "    created with the cleanup off. It writes the store: against the real root only the runner\n"
        "    runs it, outside the daily cycle. Exits `1` when a table fails, after one stderr line\n"
        "    naming it and the error; `0` otherwise.\n",
        "    created with the cleanup off. It writes the store: against the real root only the runner\n"
        "    runs it, on Sundays after the daily cycle's `sweep`. Exits `1` when a table fails, after\n"
        "    one stderr line naming it and the error; `0` otherwise.\n",
    ),
]

part = sys.argv[1]
edits = {"split": SPLIT, "flip": FLIP}[part]
texts: dict[str, str] = {}
for path, old, new in edits:
    text = texts.setdefault(path, (ROOT / path).read_text())
    assert text.count(old) == 1, (path, old[:70], text.count(old))
    texts[path] = text.replace(old, new)
for path, text in texts.items():
    (ROOT / path).write_text(text)
print(f"{part}: {len(edits)} edits in {len(texts)} files")
```

- [ ] **Step 2: Apply the split's edits**

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live
uv run --offline --no-project python /Users/lowell/Projects/alt-nfp-stats/data/s2.2c/docs_flip.py split
git grep -n "names the same root\|ln -s ~/Projects/alt-nfp-stats/.env" -- docs packages CLAUDE.md | wc -l
git diff --stat | tail -1
```

Expected: `split: 12 edits in 5 files`, `0`, and `5 files changed`. An `AssertionError` names the
anchor that did not match once. If plan 30 or the owner changed that text, STOP (checkpoint),
showing the anchor and the file's current lines.

- [ ] **Step 3: Commit the split's docs**

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live
git add CLAUDE.md specs/bls-stats-merge.md docs/bls-stats/cli.md docs/bls-stats/getting-started.md packages/bls-stats/CLAUDE.md
git diff --cached --name-status
git commit -m "Describe the dev store and the runner's promotion, and amend M10 and P10 (plan 32, Task 3)"
```

Expected: `M` for the five files.

- [ ] **Step 4: Apply the present tense's edits**

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live
uv run --offline --no-project python /Users/lowell/Projects/alt-nfp-stats/data/s2.2c/docs_flip.py flip
```

Expected: `flip: 22 edits in 9 files`. A mismatch is Step 2's STOP.

- [ ] **Step 5: Check what is left, and the Sunday line**

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live
git grep -nE "S2\.2c (seeds|installs|runs|moves|adds)|not yet installed|runner is not here|has not been seeded|othing has run|until stage S2\.2c|only stage S2\.2c" -- docs packages | wc -l
git grep -n "after stage S2\.3" -- docs | wc -l
line=$(grep -o '<string>B=/Users/YOU/[^<]*</string>' docs/bls-stats/cli.md | sed -e 's#^<string>##' -e 's#</string>$##')
echo "$line" | grep -c 'store maintain'; sh -n -c "$line" && echo "sh: ok"
git diff --stat | tail -1
```

Expected:
- `0` and `0`: the second is S2.3 C14's seven "unchanged lines", which flip here;
- `1`, then `sh: ok`;
- `9 files changed`.

- [ ] **Step 6: Run the docs gates and the affected tests**

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live
T=packages/bls-stats/src/bls_stats/tests
uv run --offline --group docs interrogate -c pyproject.toml packages 2>&1 | tail -1
uv run --offline --group docs mkdocs build --strict --site-dir "$(mktemp -d)" 2>&1 | tail -2
uv run --offline python -m pytest $T/test_scope_narrowing.py $T/test_cli.py $T/test_live_root_scripts.py -q --no-cov -p no:cacheprovider 2>&1 | tail -1
uv run --offline ruff check . && uv run --offline black --check -q packages/bls-stats/src/bls_stats/cli.py && echo "black: ok"
```

Expected:
- `RESULT: PASSED (minimum: 100.0%, actual: 100.0%)`;
- a build with no warning, since removing the warning box removes no heading anchor;
- the three modules passing;
- `All checks passed!` and `black: ok`.

- [ ] **Step 7: Commit the present tense on its own**

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live
git add docs/bls-stats/cli.md docs/bls-stats/index.md docs/bls-stats/getting-started.md docs/bls-stats/concepts/storage.md docs/bls-stats/concepts/pipeline.md docs/bls-stats/concepts/change-log.md docs/bls-stats/concepts/vintage-model.md packages/bls-stats/CLAUDE.md packages/bls-stats/src/bls_stats/cli.py
git diff --cached --name-status
git commit -m "Describe the seeded root and the promoted runner in the present tense (plan 32, Task 3)"
```

Expected: `M` for the nine files. Record the commit's hash: a rollback reverts this commit alone.

---

### Task 4: Plan 30's outcome and the split

**Files:**
- Modify: the runner's `.env` (a link becomes its own copy); the main checkout's `.env`
  (`NFP_STORE_URI` → `data/dev-store`).
- Create: `data/dev-store` (the dev store).
- Modify: this plan (records).

**Interfaces:**
- Consumes: I1–I6; Task 1's scripts, from the worktree.
- Produces: the split.
  - `$W/scripts/promote_runner.sh root` prints the live root.
  - The main checkout, and the worktree through its `.env` link, resolve the dev store.
  - The runner, in launchd's bare environment, still resolves the live root.

Run Steps 3–7 in one sitting, outside 10:45–11:30 ET, with the agent idle.

- [ ] **Step 1: Check that plan 30 is complete (I4), and the ADRs accepted (I6)**

```bash
M=/Users/lowell/Projects/alt-nfp-stats
ls $M/specs/plans/completed/30-bls-stats-merge-s2.3.md $M/specs/completed/bls-stats-merge-s2.3.md
grep -n "^- \[x\] Stage S2.3:" $M/specs/bls-stats-merge-roadmap.md
grep -c '^- \*\*Status:\*\* Accepted' $M/specs/adr/0001-split-the-live-root-from-the-dev-store.md $M/specs/adr/0002-promote-the-runner-at-every-stage-exit.md
git -C $M ls-files specs/adr | wc -l
git -C $M status --short
```

Expected:
- both paths, and the ticked entry;
- `…0001-…md:1` and `…0002-…md:1`;
- `3`;
- a status with no `CLAUDE.md` and no `specs/adr/` entry.

Otherwise STOP (checkpoint): Task 4 resumes when both hold. Do not wait in the session.

- [ ] **Step 2: Read the named inputs**

```bash
M=/Users/lowell/Projects/alt-nfp-stats; PLAN30=$M/specs/plans/completed/30-bls-stats-merge-s2.3.md
grep -n '^JOLTS_STATE_RULE' $M/packages/bls-stats/src/bls_stats/native/footprint.py
grep -n "^> " $PLAN30 | grep "passed" | tail -6
grep -n "^> " $PLAN30 | grep "C11's CES half goes to S2.2c\|ces: routine event at" | tail -4
grep -n "^> " $PLAN30 | grep "jolts/jt.data.1.AllItems: captured at" | tail -2
```

Expected:
- **I1:** the line `JOLTS_STATE_RULE: str = "interim"` or `"national"`.
- **I2:** plan 30's final producer and full-gate records. Read them in context if the grep is
  ambiguous: Task 12 Step 2 for the full gate, and Task 11 Step 7 or Task 12 for the producer
  suite.
- **I3:** Task 11 Step 6's record, with `ces: no routine event: C11's CES half goes to S2.2c
  (Handoff)` (the follow-up runs) or a `ces: routine event at …` line (no follow-up). Read the
  record in context: a match elsewhere in a record's text is not it.
- **I5:** JOLTS's capture record.

Write them as `> Record` lines under this step. Fill in the gates table's `<Bp>`, `<Dp>`, `<Bf>`,
`<Sf>` and `<Df>` from I2.

- [ ] **Step 3: Check the window, and ask for the split's go-ahead (checkpoint)**

Run the window check (Conventions). Expected: the agent's line with `-`, and the runner at
`b50a254`. Then ask in chat:

"Plan 30 is complete and the ADRs are accepted. May I split the live root from the dev store
now: give the runner its own `.env`, clone `data/dev-store` from the live root, and point the
main checkout's `.env` at it? Neither `.env` is printed."

Wait for an explicit yes. I6's acceptance may be days old; this step's yes is for now.

- [ ] **Step 4: Give the runner its own `.env`**

```bash
M=/Users/lowell/Projects/alt-nfp-stats; RUNNER=/Users/lowell/Projects/alt-nfp-stats-runner
[ -L $RUNNER/.env ] && [ "$(readlink $RUNNER/.env)" = "$M/.env" ] && echo "runner .env: a link to the main checkout's"
cp -p $M/.env $RUNNER/.env.split && mv $RUNNER/.env.split $RUNNER/.env
[ ! -L $RUNNER/.env ] && cmp -s $M/.env $RUNNER/.env && echo "runner .env: its own copy, the same bytes"
ls -l $RUNNER/.env | cut -c1-10
env -i HOME="$HOME" PATH=/usr/bin:/bin $RUNNER/.venv/bin/python -c 'from dotenv import load_dotenv; from bls_stats.core.config import base_dir, load_settings; load_dotenv(base_dir() / ".env"); print(base_dir(), load_settings().store_uri)'
```

Expected:
- `runner .env: a link to the main checkout's`;
- `runner .env: its own copy, the same bytes`;
- `-rw-------`;
- `/Users/lowell/Projects/alt-nfp-stats-runner /Users/lowell/Projects/alt-nfp-stats/data/store`.

The `mv` replaces the link in one rename, so the runner never lacks a `.env`.

- [ ] **Step 5: Clone the dev store**

```bash
M=/Users/lowell/Projects/alt-nfp-stats; W=$M/.claude/worktrees/s2.2c-live
$W/scripts/promote_runner.sh root
$W/scripts/refresh_dev_store.sh $M/data/dev-store
```

Expected:
- `/Users/lowell/Projects/alt-nfp-stats/data/store`;
- `newest capture: <instant>`;
- `dev store: /Users/lowell/Projects/alt-nfp-stats/data/dev-store, <size>, cloned from
  /Users/lowell/Projects/alt-nfp-stats/data/store`.

The worktree's copy of the script defaults to the worktree's own `data/dev-store`, so the main
checkout's is named. A `STOP` line is a STOP (checkpoint).

- [ ] **Step 6: Point the main checkout's `.env` at the dev store**

```bash
cd /Users/lowell/Projects/alt-nfp-stats && uv run --offline --no-project python - <<'EOF'
"""Point the main checkout's NFP_STORE_URI at data/dev-store (ADR 0001), printing none of .env."""

import re
from pathlib import Path

env = Path("/Users/lowell/Projects/alt-nfp-stats/.env")
live = "NFP_STORE_URI=/Users/lowell/Projects/alt-nfp-stats/data/store"
dev = "NFP_STORE_URI=/Users/lowell/Projects/alt-nfp-stats/data/dev-store"
text, n = re.subn(rf"(?m)^{re.escape(live)}$", dev, env.read_text())
assert n == 1, f"{n} lines matched"  # a count, never the file's text
env.write_text(text)  # the same inode, so the same mode
print("root .env: NFP_STORE_URI names data/dev-store")
EOF
```

Expected: `root .env: NFP_STORE_URI names data/dev-store`.

- [ ] **Step 7: Check what each side resolves**

```bash
M=/Users/lowell/Projects/alt-nfp-stats; W=$M/.claude/worktrees/s2.2c-live; RUNNER=/Users/lowell/Projects/alt-nfp-stats-runner
diff <(grep -v '^NFP_STORE_URI=' $M/.env) <(grep -v '^NFP_STORE_URI=' $RUNNER/.env) > /dev/null && echo "the two .env files differ only in NFP_STORE_URI"
ls -l $M/.env | cut -c1-10
for d in $M $W; do (cd $d && uv run --offline python -c 'from dotenv import load_dotenv; from bls_stats.core.config import base_dir, load_settings; load_dotenv(base_dir() / ".env"); print(base_dir(), load_settings().store_uri)'); done
env -i HOME="$HOME" PATH=/usr/bin:/bin $RUNNER/.venv/bin/python -c 'from dotenv import load_dotenv; from bls_stats.core.config import base_dir, load_settings; load_dotenv(base_dir() / ".env"); print(base_dir(), load_settings().store_uri)'
$W/scripts/promote_runner.sh status
```

Expected:
- `the two .env files differ only in NFP_STORE_URI`, and `-rw-------`;
- `/Users/lowell/Projects/alt-nfp-stats /Users/lowell/Projects/alt-nfp-stats/data/dev-store`;
- `/Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live /Users/lowell/Projects/alt-nfp-stats/data/dev-store`;
- `/Users/lowell/Projects/alt-nfp-stats-runner /Users/lowell/Projects/alt-nfp-stats/data/store`;
- `status`'s four lines: the time, `agent: - 0 com.alt-nfp-stats.sweep`, the runner at
  `b50a254`, and the live root.

From here every gate and `real_store` test in a development checkout reads the dev store.

- [ ] **Step 8: Commit the records**

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live
git add specs/plans/32-bls-stats-merge-s2.2c.md
git diff --cached --name-status
git commit -m "Record plan 30's outcome and the dev-store split (plan 32, Task 4)"
```

---

### Task 5: The branch gate and the whole-branch review

**Files:**
- Modify: this plan (records); any file a review fix touches.

**Interfaces:**
- Consumes: `main` after plan 30's Completion and I6; the split (Task 4).
- Produces: the branch's tip, reviewed and gated. Task 6 rehearses it.

- [ ] **Step 1: Merge `main` into the branch**

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live
git merge --no-edit main
git log --oneline -1; git status --short
```

Expected: a merge commit and a clean tree. No conflict is expected:
- the owner's `CLAUDE.md` line (I6) sits apart from Task 3's lines;
- plan 30 touched other lines than this branch did. Under the national rule it rewrote
  `vintage-model.md` lines 104–108, apart from Task 3's lines 3–7.

A conflict is a STOP (checkpoint).

- [ ] **Step 2: Run the branch gate**

Check the window and Timing, then in the worktree:

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live
T=packages/bls-stats/src/bls_stats/tests
uv run --offline python -m pytest $T/native/test_native_live.py $T/test_live_root_scripts.py -m "not network" -rs -q --no-cov -p no:cacheprovider 2>&1 | tail -2
uv run --offline python -m pytest packages/bls-stats -q --no-cov -p no:cacheprovider 2>&1 | tail -1
uv run --offline python -m pytest -m "not network" --no-cov -p no:cacheprovider -q 2>&1 | tail -1
uv run --offline ruff check . && uv run --offline black --check -q $T packages/bls-stats/src/bls_stats/cli.py && echo "black: ok"
uv run --offline --group docs interrogate -c pyproject.toml packages 2>&1 | tail -1
uv run --offline --group docs mkdocs build --strict --site-dir "$(mktemp -d)" 2>&1 | tail -2
uv run --offline python -m pytest $T/capture/test_capture_ingest.py::test_an_entry_that_publishes_no_data_file_back_dates_nothing -q --no-cov -p no:cacheprovider 2>&1 | tail -1
```

Expected:
- `SKIPPED [7] …: /Users/lowell/Projects/alt-nfp-stats/data/dev-store holds no
  ledger/release_event`, then `24 passed, 7 skipped`;
- the gates table's "Before the seed" row, with I2's counts;
- `All checks passed!` and `black: ok`;
- interrogate at 100%, and a clean strict build;
- `1 passed`: plan 29's M1, met before the move (Exit g).

Record each line.

- [ ] **Step 3: The whole-branch review**

Dispatch the `code-reviewer` agent on Opus. Give it:
- this plan and ADRs 0001 and 0002 as the requirements;
- the range `main...HEAD` in the worktree;
- the focus:
  - the scripts' refusals against ADR 0001: one file names the live root; the slot; the agent;
    a linked or existing destination;
  - `run`'s explicit root and its main-only, clean-code rule;
  - `move`'s offline guard and bare-environment check;
  - the rollback text in Conventions;
  - the script tests' isolation (M13, owner default 13);
  - the `real_store` tests' assertions against Findings 3–5 and owner default 7, and the skip
    rule against M13;
  - the two docs commits against what Task 4 and Tasks 8–10 make true, and the M10 and P10
    amendments;
  - the three docstrings.

It reports findings as Critical, Important or Minor. Each needs `path:line` and a concrete fix.

- [ ] **Step 4: Decide the findings**

Present every finding with a recommendation, then STOP (checkpoint): fix, defer or reject.
- Fix Critical and Important findings test-first, in the worktree, each in its own commit
  `Address the whole-branch review: <what> (plan 32, Task 5)`.
- Rerun the affected checks of Step 2.
- Deferred findings go to Completion's deferred items.

- [ ] **Step 5: Commit the records**

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live
git add specs/plans/32-bls-stats-merge-s2.2c.md
git diff --cached --name-status
git commit -m "Record the branch gate and the review (plan 32, Task 5)"
```

---

### Task 6: The rehearsal, on a dev-store clone at the branch's tip

**Files:**
- Create: `data/s2.2c/rehearsal/` (the clone, `records.tsv`, and each command's `.out` and `.err`).
- Modify: this plan (records).

**Interfaces:**
- Consumes: the tip `T` (Task 5); Task 1's `refresh_dev_store.sh`; `$S/timed.sh` and `check.py`.
- Produces:
  - the rehearsal record, which the go-ahead (Step 12) and the live tasks compare against;
  - each command's wall time, which sets its live timeout (owner default 14);
  - `G2`;
  - `T`'s hash, which Task 7 Step 3 checks against `X`.

Run the steps in one sitting, outside 10:45–11:30 ET. They take about 20 minutes, most of it the
tests and QCEW's `backfill`. ADR 0001: a worktree that writes clones its own dev store. Every
command here names the clone in the same command.

- [ ] **Step 1: Check the window, the tip and the tree**

Run the window check (Conventions), then:

```bash
W=/Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live
git -C $W rev-parse HEAD; git -C $W status --short
```

Expected: the window, the agent idle, the runner at `b50a254`, and a clean worktree. Record the
hash as `T`.

- [ ] **Step 2: Clone the live root, and compare the counts**

```bash
M=/Users/lowell/Projects/alt-nfp-stats; W=$M/.claude/worktrees/s2.2c-live; S=$M/data/s2.2c; C=$S/rehearsal/store
$W/scripts/refresh_dev_store.sh $C || exit 1
cd $M && ROOT=$($W/scripts/promote_runner.sh root) C=$C uv run --offline python - <<'EOF'
import os

from bls_stats.capture.layout import FETCH_LOG, FILE_VINTAGE, INGEST_LEDGER, RELEASE_CALENDAR, location
from bls_stats.capture.ledger import read_table

tables = {"file_vintage": FILE_VINTAGE, "fetch_log": FETCH_LOG, "ingest_ledger": INGEST_LEDGER,
          "release_calendar": RELEASE_CALENDAR}
for root in (os.environ["ROOT"], os.environ["C"]):
    print(*(f"{name} {read_table(location(root, t)).height}" for name, t in tables.items()), sep=", ")
EOF
```

Expected:
- `newest capture: <instant>`, then `dev store: …/data/s2.2c/rehearsal/store, <size>, cloned
  from …/data/store`;
- two equal lines, the live root's and then the clone's. At planning they were `file_vintage
  93, fetch_log 1007, ingest_ledger 48, release_calendar 764`, and the runner grows them.

A `STOP: … exists` line means an earlier attempt left its clone: ask the owner before anything is
removed.

- [ ] **Step 3: Confirm the root the commands resolve**

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live
C=/Users/lowell/Projects/alt-nfp-stats/data/s2.2c/rehearsal/store
env NFP_STORE_URI=$C uv run --offline python -c 'from dotenv import load_dotenv; from bls_stats.core.config import base_dir, load_settings; load_dotenv(base_dir() / ".env"); print("base_dir", base_dir()); print("store_uri", load_settings().store_uri)'
```

Expected: `base_dir` the worktree, and `store_uri /Users/lowell/Projects/alt-nfp-stats/data/s2.2c/rehearsal/store`.
Any other `store_uri` is a STOP: nothing writes until the commands resolve the clone.

- [ ] **Step 4: `backfill` each program, each in its own process**

Run each line as its own tool call, in this order, each with a 300000 ms timeout, since QCEW's
takes about 125 s:

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live && S=/Users/lowell/Projects/alt-nfp-stats/data/s2.2c && C=$S/rehearsal/store && [ ! -e $S/rehearsal/records.tsv ] && $S/timed.sh $S/rehearsal backfill-ces env NFP_STORE_URI=$C uv run --offline bls-stats backfill --program ces
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live && S=/Users/lowell/Projects/alt-nfp-stats/data/s2.2c && C=$S/rehearsal/store && $S/timed.sh $S/rehearsal backfill-jolts env NFP_STORE_URI=$C uv run --offline bls-stats backfill --program jolts
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live && S=/Users/lowell/Projects/alt-nfp-stats/data/s2.2c && C=$S/rehearsal/store && $S/timed.sh $S/rehearsal backfill-bed env NFP_STORE_URI=$C uv run --offline bls-stats backfill --program bed
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live && S=/Users/lowell/Projects/alt-nfp-stats/data/s2.2c && C=$S/rehearsal/store && $S/timed.sh $S/rehearsal backfill-qcew env NFP_STORE_URI=$C uv run --offline bls-stats backfill --program qcew
```

The first line's `[ ! -e … ]` refuses a `records.tsv` an earlier attempt left. Expected, each
program's record then its outcome line:

```text
backfill-ces	exit 0	peak <GiB> GiB	<s> s
ces: parsed 8, skipped 0, failed 0, held 0, halted 0
backfill-jolts	exit 0	peak <GiB> GiB	<s> s
jolts: parsed 11, skipped 0, failed 0, held 0, halted 0
backfill-bed	exit 0	peak <GiB> GiB	<s> s
bed: parsed 15, skipped 0, failed 0, held 0, halted 0
backfill-qcew	exit 0	peak <GiB> GiB	<s> s
qcew: parsed 48, skipped 1, failed 0, held 0, halted 0
```

Plan 29 read 2.51, 2.29, 10.36 and 6.49 GiB on S2.2b's code. S2.3's seam adds `classify` and the
counters, so BED's may come in near V2's 11.1–11.3 GiB seed commit. A STOP rule (Conventions)
stops here.

- [ ] **Step 5: Check the seed**

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live && S=/Users/lowell/Projects/alt-nfp-stats/data/s2.2c
ROOT=$S/rehearsal/store R=$S/rehearsal uv run --offline python $S/check.py seed
```

Expected:

```text
seed: 83 vintages, 82 parsed under their program's seed event, qcew/qcew-revisions.csv skipped
seed events at plan 25's T0s, declared ces 2026-08-12, jolts 2026-07-31, bed 2025-12-12, qcew 2026-03-12
no n6_prev_value_chain finding; no store/observation row with a null counter
findings: none
backfill: four programs, each exit 0, the highest peak <GiB> GiB, under 14 GiB
```

The `declared` order follows the table. The seed runs only N2 and N3, which block, so `findings:
none` is expected. A warn finding would be printed instead, and it is not a STOP.

- [ ] **Step 6: `reparse --pending` each program, each in its own process**

Run each line as its own tool call, in this order, each with a 300000 ms timeout:

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live && S=/Users/lowell/Projects/alt-nfp-stats/data/s2.2c && C=$S/rehearsal/store && $S/timed.sh $S/rehearsal reparse-ces env NFP_STORE_URI=$C uv run --offline bls-stats reparse --program ces --pending
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live && S=/Users/lowell/Projects/alt-nfp-stats/data/s2.2c && C=$S/rehearsal/store && $S/timed.sh $S/rehearsal reparse-jolts env NFP_STORE_URI=$C uv run --offline bls-stats reparse --program jolts --pending
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live && S=/Users/lowell/Projects/alt-nfp-stats/data/s2.2c && C=$S/rehearsal/store && $S/timed.sh $S/rehearsal reparse-bed env NFP_STORE_URI=$C uv run --offline bls-stats reparse --program bed --pending
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live && S=/Users/lowell/Projects/alt-nfp-stats/data/s2.2c && C=$S/rehearsal/store && $S/timed.sh $S/rehearsal reparse-qcew env NFP_STORE_URI=$C uv run --offline bls-stats reparse --program qcew --pending
```

Expected: four records, each `exit 0`, and four lines `<program>: parsed <n>, skipped <n>,
failed 0, held 0, halted 0`. The counts are the vintages the runner captured after the seed:
- `ces` skipped 1, `ces/prebmk.htm`, an announcement;
- `jolts` parsed the 2026-09-29 release's vintages, the first live `classify`;
- `bed` and `qcew` parsed 0, unless the runner captured more.

Plan 30's Task 11 read `jolts` and `ces` the same way on its clone.

- [ ] **Step 7: Check the parse**

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live && S=/Users/lowell/Projects/alt-nfp-stats/data/s2.2c
ROOT=$S/rehearsal/store R=$S/rehearsal uv run --offline python $S/check.py parsed
```

Expected:

```text
no observed vintage pending or failed; ces/prebmk.htm: 1 skipped, announcement
jolts/jt.data.1.AllItems of 2026-09-29: parsed under a routine event declared at 2026-08-31
findings: <program> <rule> warn <state>: <n>    (one line per group, or "findings: none")
reparse: four programs, each exit 0, the highest peak <GiB> GiB, under 14 GiB
```

Warn findings, such as `jolts_state_prior_period_change` or `schedule_divergence`, are recorded,
not STOPs.

- [ ] **Step 8: Run the `real_store` tests on the clone**

This is the only run of the post-seed test set before the live promotion:
- the seven new tests but the `_calendar` one, which needs a `calendar refresh`;
- the seven existing items: `test_archive_fixtures`, bind, catalog, diff, parse, and V2's two
  files.

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live && T=packages/bls-stats/src/bls_stats/tests
time (NFP_STORE_URI=/Users/lowell/Projects/alt-nfp-stats/data/s2.2c/rehearsal/store uv run --offline python -m pytest packages/bls-stats -m real_store --deselect $T/native/test_native_live.py::test_no_calendar_vintage_is_pending_or_reached_the_store -q --no-cov -p no:cacheprovider 2>&1 | tail -1)
```

Run it with a 600000 ms timeout: V2's BED file peaks near 12.5 GiB. Expected: `13 passed, <n>
deselected`. Record the wall time as `G2`. A failure is a STOP (checkpoint), because the live
root will look like this clone.

- [ ] **Step 9: `store info`, `gaps` and `store maintain` on the clone**

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live && S=/Users/lowell/Projects/alt-nfp-stats/data/s2.2c && C=$S/rehearsal/store
NFP_STORE_URI=$C uv run --offline bls-stats store info > $S/rehearsal/info.out 2>&1; echo "store info: exit $?"; cat $S/rehearsal/info.out
NFP_STORE_URI=$C uv run --offline bls-stats gaps > $S/rehearsal/gaps.out 2>&1; echo "gaps: exit $?"; cat $S/rehearsal/gaps.out
NFP_STORE_URI=$C uv run --offline bls-stats store maintain > $S/rehearsal/maintain.out 2>&1; echo "store maintain: exit $?"; cat $S/rehearsal/maintain.out
```

Expected:
- `store info: exit 0`, with each program's rows. At S2.2b's rehearsal they were `ces` 642,329,
  `jolts` 604,333, `bed` 4,562,384 and `qcew` 30,621,432, before JOLTS's 2026-09-29 vintage.
- `gaps: exit 0`, or `1` with the releases it names, which is recorded, not a STOP (C18 step 7).
- `store maintain: exit 0`, with one `<table>: compacted` line per table that exists, in
  `capture.layout.TABLES` order: 8 at S2.2b's rehearsal, and 9 or 10 now if `classify` wrote
  `ledger/finding` or `finding_policy`.

This is the Sunday line's command, run once on the S2.3 layout before the live root's first
Sunday.

- [ ] **Step 10: Re-read the live root with plan 30's guard**

Run plan 30's real-root guard for the last time, from the main checkout. It is in the Conventions
of `specs/plans/completed/30-bls-stats-merge-s2.3.md`. It reads `data/store` by its path, not
through `.env`, so the split leaves it valid, and its `b50a254` and "all pending" asserts still
hold here. Expected: `real root untouched by S2.3: <n> vintages, all pending, no event ids, no
parse errors; runner at b50a254`. The live seed inverts every assert, so this plan never runs it
again.

- [ ] **Step 11: Write and commit the records**

Write the records under Steps 1–10. Include:
- each `records.tsv` line and outcome line, with each peak beside plan 29's number and each wall
  time beside the live timeout it sets (owner default 14);
- the check lines, the test line and `G2`.

Then commit:

```bash
cd /Users/lowell/Projects/alt-nfp-stats/.claude/worktrees/s2.2c-live
git add specs/plans/32-bls-stats-merge-s2.2c.md
git diff --cached --name-status
git commit -m "Record the four-program rehearsal on a clone at the tip (plan 32, Task 6)"
git rev-parse HEAD
```

The records commit changes only this plan. So `T`'s code, which Task 7 compares with `X`'s, is the
code the rehearsal ran.

- [ ] **Step 12: The go-ahead (checkpoint)**

Show the owner the rehearsal's record: the peaks against 14 GiB and plan 29's, the outcome lines,
the checks, the test line, `gaps` and `store maintain`. Then ask in chat:

"The rehearsal at `<T>` held. May I merge `s2.2c-live` into `main` and run the promotion now,
Tasks 7–10, from `<time>` ET to about `<time>` ET? That means:
- `pause` the agent, back up its plist, and clone the live root for rollback;
- `backfill`, then `reparse --pending`, each program on the live root through
  `promote_runner.sh run`, from `main` at the merge;
- `store info`, `gaps` and `findings list` on the live root, read-only;
- `move` the runner to the merge, and run its `doctor`, which sends one `HEAD` request to
  `download.bls.gov`;
- install the Sunday line and `resume` the agent;
- kickstart one cycle, which makes the agent's usual BLS requests;
- refresh the dev store, and run the tests and gates on it."

Wait for an explicit yes. If the sitting cannot fit the Timing constraint today, name the next
window and stop.

---

### Task 7: The merge

**Files:**
- Modify: `main` (the merge commit `X`).

**Interfaces:**
- Consumes: the go-ahead; `T`.
- Produces: `X`, the commit the runner moves to; `main`'s copies of the two scripts.

- [ ] **Step 1: Check the main checkout**

```bash
M=/Users/lowell/Projects/alt-nfp-stats
git -C $M branch --show-current; git -C $M status --short; git -C $M diff --cached --name-status
```

Expected: `main`; no entry for any file the branch changes, `CLAUDE.md` above all (I6); nothing
staged. Anything else is a STOP (checkpoint).

- [ ] **Step 2: Merge**

```bash
M=/Users/lowell/Projects/alt-nfp-stats
git -C $M merge --no-ff s2.2c-live -m "Merge stage S2.2c: the dev-store split, the release-event tests and the present-tense docs (plan 32)"
git -C $M log --oneline -1
```

Expected: a merge commit. Record its short hash as `X`.

- [ ] **Step 3: Check that `X` runs the rehearsed code**

```bash
M=/Users/lowell/Projects/alt-nfp-stats
git -C $M diff --quiet <T> HEAD -- packages scripts uv.lock pyproject.toml && echo "X's code is T's"
```

Expected: `X's code is T's`. Otherwise `main` gained code after Task 5 Step 1, which is a STOP
(checkpoint). Re-rehearse at `X` before any live step:
- run Task 6 Steps 2–11 from the main checkout, with `$M` for `$W` in every path;
- use `$S/rehearsal-2/` for `$S/rehearsal/`, so the first rehearsal's clone and records stay.

- [ ] **Step 4: Remove the worktree and the branch**

```bash
M=/Users/lowell/Projects/alt-nfp-stats; W=$M/.claude/worktrees/s2.2c-live
find $W/data -maxdepth 1 -type l -delete && rmdir $W/data && [ -L $W/.env ] && rm $W/.env
git -C $M worktree remove --force $W && git -C $M branch -d s2.2c-live
git -C $M worktree list
```

Expected: the list without `s2.2c-live`. `--force` covers the worktree's untracked `.venv`, and
the links go first, by type, so nothing they point at is touched.

- [ ] **Step 5: Check `main`'s scripts**

```bash
M=/Users/lowell/Projects/alt-nfp-stats
ls -l $M/scripts/refresh_dev_store.sh $M/scripts/promote_runner.sh | cut -c1-10
$M/scripts/promote_runner.sh status
```

Expected: `-rwxr-xr-x` twice, then `status`'s four lines, with the runner at `b50a254` and the
live root `/Users/lowell/Projects/alt-nfp-stats/data/store`.

---

### Task 8: The pause, the rollback clone and the seed commit

**Files:**
- Create: `data/s2.2c/com.alt-nfp-stats.sweep.plist.b50a254` (the backup),
  `data/s2.2c/rollback/store` (the rollback clone), `data/s2.2c/live/` (records).
- Modify: the live root (the seed commit); this plan (records).

**Interfaces:**
- Consumes: `X`; the go-ahead; Task 6's wall times.
- Produces: the seeded live root; the rollback clone; the agent paused.

- [ ] **Step 1: Check the window, and what the rehearsal saw**

Run the window check. Then:

```bash
M=/Users/lowell/Projects/alt-nfp-stats
git -C $M log --oneline -1
cd $M && ROOT=$($M/scripts/promote_runner.sh root) uv run --offline python - <<'EOF'
import os

import polars as pl
from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import read_table

for root in (os.environ["ROOT"], "/Users/lowell/Projects/alt-nfp-stats/data/s2.2c/rehearsal/store"):
    data = read_table(location(root, FILE_VINTAGE)).filter(pl.col("program") != "_calendar")
    print(f"{root}: {data.height} data vintages, the newest {data['first_observed_at'].max()}")
EOF
```

Expected:
- the time leaves the sitting inside Timing;
- the agent's PID is `-`, and the runner is at `b50a254`;
- `main`'s head is `X`, or a records commit on it;
- the two data-vintage counts are equal.

A new data vintage since the clone is a STOP (checkpoint): re-rehearse first, as Task 7 Step 3
says.

- [ ] **Step 2: Pause the agent**

```bash
/Users/lowell/Projects/alt-nfp-stats/scripts/promote_runner.sh pause
```

Expected: `paused at <time>; the live root is /Users/lowell/Projects/alt-nfp-stats/data/store`.
Record the time. From here to Task 10 Step 5 the agent is out.

- [ ] **Step 3: Back up the plist**

```bash
S=/Users/lowell/Projects/alt-nfp-stats/data/s2.2c; PLIST=$HOME/Library/LaunchAgents/com.alt-nfp-stats.sweep.plist
[ -e $S/com.alt-nfp-stats.sweep.plist.b50a254 ] && echo "STOP: the backup exists" || cp -p $PLIST $S/com.alt-nfp-stats.sweep.plist.b50a254
plutil -lint $S/com.alt-nfp-stats.sweep.plist.b50a254; cmp $PLIST $S/com.alt-nfp-stats.sweep.plist.b50a254 && echo "backup: identical"
```

Expected: `…: OK` and `backup: identical`.

- [ ] **Step 4: Clone the live root for rollback**

```bash
M=/Users/lowell/Projects/alt-nfp-stats; S=$M/data/s2.2c
$M/scripts/refresh_dev_store.sh $S/rollback/store
cd $M && ROOT=$($M/scripts/promote_runner.sh root) uv run --offline python -c 'import os; from bls_stats.capture.layout import FILE_VINTAGE, location; from bls_stats.capture.ledger import read_table; print(*(read_table(location(r, FILE_VINTAGE)).height for r in (os.environ["ROOT"], "/Users/lowell/Projects/alt-nfp-stats/data/s2.2c/rollback/store")))'
```

Expected: the two lines of `refresh_dev_store.sh`, then two equal counts. This clone is the
rollback's root (Conventions).

- [ ] **Step 5: `backfill` each program through `promote_runner.sh run`, each in its own process**

Run each line as its own tool call, in this order. Set each call's timeout by owner default 14
from Task 6 Step 4's wall times: at least 300000 ms, and at least twice the rehearsal's.

```bash
M=/Users/lowell/Projects/alt-nfp-stats && S=$M/data/s2.2c && mkdir -p $S/live && [ ! -e $S/live/records.tsv ] && cd $M && $S/timed.sh $S/live backfill-ces $M/scripts/promote_runner.sh run backfill --program ces
M=/Users/lowell/Projects/alt-nfp-stats && S=$M/data/s2.2c && cd $M && $S/timed.sh $S/live backfill-jolts $M/scripts/promote_runner.sh run backfill --program jolts
M=/Users/lowell/Projects/alt-nfp-stats && S=$M/data/s2.2c && cd $M && $S/timed.sh $S/live backfill-bed $M/scripts/promote_runner.sh run backfill --program bed
M=/Users/lowell/Projects/alt-nfp-stats && S=$M/data/s2.2c && cd $M && $S/timed.sh $S/live backfill-qcew $M/scripts/promote_runner.sh run backfill --program qcew
```

Expected, for each program:
- its record, with its peak within the day's drift of the rehearsal's;
- `run: bls-stats backfill --program <p> at <X>, NFP_STORE_URI=/Users/lowell/Projects/alt-nfp-stats/data/store`;
- the rehearsal's outcome line.

A STOP rule stops here, before the next program. A `backfill` rerun finishes an interrupted seed
and reports a `failed` member (plan 29, Task 13), but it runs only on the owner's word. `peaks`
then counts the rerun's record.

- [ ] **Step 6: Check the seed**

```bash
M=/Users/lowell/Projects/alt-nfp-stats && S=$M/data/s2.2c && cd $M
ROOT=$($M/scripts/promote_runner.sh root) R=$S/live uv run --offline python $S/check.py seed
```

Expected: Task 6 Step 5's lines, which cover Exit (a) and (c). A last line reading `AT OR OVER 14
GiB` is recorded and reported, not a STOP (Conventions).

- [ ] **Step 7: Commit the records**

```bash
cd /Users/lowell/Projects/alt-nfp-stats
git add specs/plans/32-bls-stats-merge-s2.2c.md
git diff --cached --name-status
git commit -m "Record the pause and the seed commit on the live root (plan 32, Task 8)"
```

---

### Task 9: The pending vintages and the read-only reports

**Files:**
- Modify: the live root (the parse); this plan (records).

**Interfaces:**
- Consumes: the seeded live root, with the agent paused.
- Produces: every pending vintage of a registry program `parsed`, `failed` or `skipped`. This is
  the first live `classify` on the live root.

- [ ] **Step 1: `reparse --pending` each program, each in its own process**

Run each line as its own tool call, in this order, with Task 6 Step 6's wall times setting each
timeout (owner default 14):

```bash
M=/Users/lowell/Projects/alt-nfp-stats && S=$M/data/s2.2c && cd $M && $S/timed.sh $S/live reparse-ces $M/scripts/promote_runner.sh run reparse --program ces --pending
M=/Users/lowell/Projects/alt-nfp-stats && S=$M/data/s2.2c && cd $M && $S/timed.sh $S/live reparse-jolts $M/scripts/promote_runner.sh run reparse --program jolts --pending
M=/Users/lowell/Projects/alt-nfp-stats && S=$M/data/s2.2c && cd $M && $S/timed.sh $S/live reparse-bed $M/scripts/promote_runner.sh run reparse --program bed --pending
M=/Users/lowell/Projects/alt-nfp-stats && S=$M/data/s2.2c && cd $M && $S/timed.sh $S/live reparse-qcew $M/scripts/promote_runner.sh run reparse --program qcew --pending
```

Expected: Task 6 Step 6's records and outcome lines, each after its `run:` line. A non-zero exit
is a STOP, before the next program. Each program's call declares its events from the calendar the
root holds today, once (plan 30's Handoff).

- [ ] **Step 2: Check the parse**

```bash
M=/Users/lowell/Projects/alt-nfp-stats && S=$M/data/s2.2c && cd $M
ROOT=$($M/scripts/promote_runner.sh root) R=$S/live uv run --offline python $S/check.py parsed
```

Expected: Task 6 Step 7's lines, which cover Exit (b).

- [ ] **Step 3: The read-only reports, through `promote_runner.sh run`**

```bash
M=/Users/lowell/Projects/alt-nfp-stats; S=$M/data/s2.2c
$M/scripts/promote_runner.sh run store info > $S/live/info.out 2>&1; echo "store info: exit $?"; cat $S/live/info.out
$M/scripts/promote_runner.sh run gaps > $S/live/gaps.out 2>&1; echo "gaps: exit $?"; cat $S/live/gaps.out
$M/scripts/promote_runner.sh run findings list > $S/live/findings.out 2>&1; echo "findings list: exit $?"; cat $S/live/findings.out
```

Expected, each after its `run:` line:
- `store info: exit 0`, with rows by program close to the rehearsal's (Task 6 Step 9);
- `gaps: exit 0`, or `1` with the release it names, which is recorded, not a STOP;
- `findings list: exit 0`, with the warns `check.py parsed` counted.

Each only reads.

- [ ] **Step 4: Commit the records**

```bash
cd /Users/lowell/Projects/alt-nfp-stats
git add specs/plans/32-bls-stats-merge-s2.2c.md
git diff --cached --name-status
git commit -m "Record the pending vintages' parse on the live root (plan 32, Task 9)"
```

---

### Task 10: The move, `doctor`, the Sunday line, `resume` and one cycle

**Files:**
- Modify: the runner's checkout (`b50a254` → `X`);
  `~/Library/LaunchAgents/com.alt-nfp-stats.sweep.plist` (`ProgramArguments.2` only);
  `data/dev-store` (refreshed); this plan (records).

**Interfaces:**
- Consumes: `X`; `cli.md`'s plist string at `X` (Task 3); the backup (Task 8 Step 3).
- Produces: the runner at `X`; the agent loaded with the Sunday line; one checked cycle; the dev
  store refreshed from the seeded live root.

- [ ] **Step 1: Move the runner to `X`**

```bash
/Users/lowell/Projects/alt-nfp-stats/scripts/promote_runner.sh move <X>
```

Expected: `moved: the runner is at <X> <subject>, from b50a254; it resolves
/Users/lowell/Projects/alt-nfp-stats/data/store`. A `STOP` about `uv.lock` or a manifest means the
sync needs the network: ask the owner.

- [ ] **Step 2: Check the runner**

```bash
M=/Users/lowell/Projects/alt-nfp-stats; RUNNER=/Users/lowell/Projects/alt-nfp-stats-runner; B=$RUNNER/.venv/bin/bls-stats
$B --help | grep -cE "│ (reparse|findings) "
$B findings --help | grep -cE "│ (list|ack|resolve) "
git -C $M merge-base --is-ancestor ecca98e <X> && echo "plan 29's M1 ships"
git -C $RUNNER status --short | wc -l
```

Expected:
- `2`: the runner's CLI has `reparse` and `findings` (typer lists each command in a box row);
- `3`: `list`, `ack` and `resolve`, which is Exit (f);
- `plan 29's M1 ships`, which is Exit (g);
- `0`.

- [ ] **Step 3: Run the runner's `doctor`**

```bash
M=/Users/lowell/Projects/alt-nfp-stats; S=$M/data/s2.2c
$M/scripts/promote_runner.sh doctor > $S/live/doctor.out 2>&1; echo "doctor: exit $?"
sed -E 's/(contact_email: ).*/\1(set; not recorded)/' $S/live/doctor.out
```

Expected: `doctor: exit 0`, then one line per check:
- `! store_uri: /Users/lowell/Projects/alt-nfp-stats/data/store is …` (the interim local store);
- `✓ store: reachable: …`;
- `✓ bls: HTTP 200`;
- the three bucket checks skipped locally.

A `✗` line is a STOP. The `contact_email` detail stays in the gitignored `doctor.out`.

- [ ] **Step 4: Install the Sunday line**

```bash
uv run --offline --no-project python - <<'EOF'
"""Replace the plist's three-command line with cli.md's Sunday line, YOU -> lowell (plan 32)."""

import plistlib
import re
from pathlib import Path

plist = Path.home() / "Library/LaunchAgents/com.alt-nfp-stats.sweep.plist"
backup = Path("/Users/lowell/Projects/alt-nfp-stats/data/s2.2c/com.alt-nfp-stats.sweep.plist.b50a254")
docs = Path("/Users/lowell/Projects/alt-nfp-stats/docs/bls-stats/cli.md").read_text()
(sunday,) = re.findall(r"<string>(B=/Users/YOU/[^<]*)</string>", docs)
sunday = sunday.replace("/Users/YOU/", "/Users/lowell/")
assert '; if [ "$(date +%u)" = 7 ]; then $B store maintain;' in sunday, sunday
text = plist.read_text()
(old,) = re.findall(r"<string>(B=/Users/lowell/[^<]*)</string>", text)
assert "store maintain" not in old, "the Sunday line is already installed"
plist.write_text(text.replace(f"<string>{old}</string>", f"<string>{sunday}</string>"))
now, was = plistlib.loads(plist.read_bytes()), plistlib.loads(backup.read_bytes())
assert now["ProgramArguments"] == [*was["ProgramArguments"][:2], sunday]
assert {**now, "ProgramArguments": None} == {**was, "ProgramArguments": None}
print("installed:", sunday)
EOF
PLIST=$HOME/Library/LaunchAgents/com.alt-nfp-stats.sweep.plist
plutil -lint $PLIST
sh -n -c "$(plutil -extract ProgramArguments.2 raw $PLIST)" && echo "sh: ok"
diff /Users/lowell/Projects/alt-nfp-stats/data/s2.2c/com.alt-nfp-stats.sweep.plist.b50a254 $PLIST | grep -c '^[<>]'
```

Expected:
- `installed:` and the Sunday line, naming `/Users/lowell/Projects/alt-nfp-stats-runner/.venv/bin/bls-stats`;
- `…: OK` and `sh: ok`;
- `2`: one line out, one line in, the file's formatting kept.

This is Exit (h).

- [ ] **Step 5: Resume the agent**

```bash
/Users/lowell/Projects/alt-nfp-stats/scripts/promote_runner.sh resume
launchctl print gui/$(id -u)/com.alt-nfp-stats.sweep | grep -E "^\s*(state|runs|last exit code) ="
```

Expected: `resumed at <time>; the runner is at <X>`, and `runs = 0`. Record the time. From here a
STOP leaves the agent loaded (Conventions).

- [ ] **Step 6: One cycle by hand**

```bash
wc -l < ~/Library/Logs/alt-nfp-stats-sweep.log
launchctl kickstart gui/$(id -u)/com.alt-nfp-stats.sweep; echo "kickstart: exit $?"; TZ=America/New_York date '+%T %Z'
```

Record the line count as `N0`, and the start time. Then wait for the cycle to end:
- it runs 3–6 minutes, now that it parses, and its first `calendar refresh` also marks the
  `_calendar` vintages;
- poll with the harness's wait tool, not a foreground sleep, until `launchctl list | grep
  com.alt-nfp-stats.sweep` shows `-` as its PID.

Then:

```bash
tail -n +$((N0 + 1)) ~/Library/Logs/alt-nfp-stats-sweep.log | grep -E "^(calendar refresh|ingest|sweep|store maintain) exit [0-9]+$|^total:|^capture:|^(ces|jolts|bed|qcew): (parsed|not seeded|cannot parse)|^  (failed|held|halted) "
tail -n +$((N0 + 1)) ~/Library/Logs/alt-nfp-stats-sweep.log | grep -cE "WARNING|ERROR|Traceback|CRITICAL"
wc -l < ~/Library/Logs/alt-nfp-stats-sweep.log
launchctl print gui/$(id -u)/com.alt-nfp-stats.sweep | grep -E "^\s*(runs|last exit code) ="
TZ=America/New_York date '+%T %Z'
```

Put the real `N0` in the `tail`s. Expected:
- `capture: …` then `calendar refresh exit 0`;
- ingest's `total: …`, four lines `<program>: parsed <n>, skipped 0, failed 0, held 0, halted
  0`, and `ingest exit 0`;
- sweep's `total: …`, four such lines, and `sweep exit 0`;
- on a weekday, no `store maintain` line;
- `0` WARNING, ERROR or traceback lines;
- `runs = 1` and `last exit code = 0`.

Record the new line count as `N1`, and the end time. Task 11 reads from `N1` on.

- [ ] **Step 7: Check the `_calendar` vintages on the live root**

```bash
M=/Users/lowell/Projects/alt-nfp-stats && S=$M/data/s2.2c && cd $M
ROOT=$($M/scripts/promote_runner.sh root) R=$S/live uv run --offline python $S/check.py calendar
```

Expected: `_calendar vintages: <n>, none pending ({'parsed': <n>}); no store/ row`, with `<n>` at
least 9. This covers Exit (d).

- [ ] **Step 8: Refresh the dev store**

```bash
M=/Users/lowell/Projects/alt-nfp-stats
$M/scripts/refresh_dev_store.sh
cd $M && ROOT=$($M/scripts/promote_runner.sh root) uv run --offline python -c 'import os; from bls_stats.capture.layout import FILE_VINTAGE, location; from bls_stats.capture.ledger import read_table; print("live root newest:", read_table(location(os.environ["ROOT"], FILE_VINTAGE))["first_observed_at"].max())'
```

Expected: `newest capture: <instant>` and `dev store: /Users/lowell/Projects/alt-nfp-stats/data/dev-store,
…`, then `live root newest: <the same instant>`. The script replaced Task 4's dev store.

- [ ] **Step 9: Run the new tests on the dev store**

```bash
cd /Users/lowell/Projects/alt-nfp-stats
uv run --offline python -m pytest packages/bls-stats/src/bls_stats/tests/native/test_native_live.py -m "not network" -q --no-cov -p no:cacheprovider 2>&1 | tail -1
```

Run it with a 600000 ms timeout. Expected: `7 passed`, which is Exit (e) (Planned departure 9).
The live sitting ends here.

- [ ] **Step 10: The gates on `main`**

Check the window and Timing (the full gate reads the seeded dev store for about `G` plus `G2`),
then in the main checkout run the gate commands (Conventions), each with a 600000 ms timeout.
Expected:
- the "After Task 10's refresh" row of the gates table: `<Bp+28> passed, <Dp+3> deselected` and
  `<Bf+31> passed, <Sf> skipped, <Df> deselected`;
- `All checks passed!`.

- [ ] **Step 11: Commit the records, and tell the owner**

```bash
cd /Users/lowell/Projects/alt-nfp-stats
git add specs/plans/32-bls-stats-merge-s2.2c.md
git diff --cached --name-status
git commit -m "Record the move, doctor, the Sunday line, the resume and the kickstart cycle (plan 32, Task 10)"
```

Tell the owner:
- the promotion is done, and the runner is at `X`;
- the next scheduled cycle is Task 11's;
- the rollback clone stays until that cycle checks clean;
- if I3 handed C11's CES half over, its follow-up comes after 2026-10-02's cycle, after
  Completion.

---

### Task 11: The first scheduled cycle after the move

Run this after the first 11:00 ET cycle after Task 10, and after 11:30 ET, outside the window.

**Files:**
- Modify: `data/dev-store` (refreshed); this plan (records).

**Interfaces:**
- Consumes: `N1` and the kickstart's end time (Task 10 Step 6).
- Produces: Exit (i)'s record, and ADR 0002's last promotion step.

- [ ] **Step 1: Check the cycle against its log and the live root**

```bash
tail -n +$((N1 + 1)) ~/Library/Logs/alt-nfp-stats-sweep.log | grep -E "^(calendar refresh|ingest|sweep|store maintain) exit [0-9]+$|^total:|^capture:|^(ces|jolts|bed|qcew): (parsed|not seeded|cannot parse)|^  (failed|held|halted) |: (compacted|failed:)"
tail -n +$((N1 + 1)) ~/Library/Logs/alt-nfp-stats-sweep.log | grep -cE "WARNING|ERROR|Traceback|CRITICAL"
launchctl print gui/$(id -u)/com.alt-nfp-stats.sweep | grep -E "^\s*(runs|last exit code) ="
M=/Users/lowell/Projects/alt-nfp-stats && cd $M && ROOT=$($M/scripts/promote_runner.sh root) SINCE='<the kickstart's end, as an ISO instant with its offset>' uv run --offline python - <<'EOF'
import os
from datetime import datetime
from zoneinfo import ZoneInfo

import polars as pl
from bls_stats.capture.layout import FETCH_LOG, FILE_VINTAGE, location
from bls_stats.capture.ledger import read_table

root, since = os.environ["ROOT"], datetime.fromisoformat(os.environ["SINCE"])
runs = (
    read_table(location(root, FETCH_LOG))
    .filter(pl.col("fetched_at") > since)
    .group_by("run_id")
    .agg(pl.col("fetched_at").min().alias("start"), pl.len().alias("rows"), pl.col("outcome"))
    .sort("start")
)
for run_id, start, rows, outcomes in runs.iter_rows():
    counts = dict(pl.Series(outcomes).value_counts().iter_rows())
    print(f"{run_id}  {start.astimezone(ZoneInfo('America/New_York')):%Y-%m-%d %H:%M} ET  rows {rows}  {counts}")
new = read_table(location(root, FILE_VINTAGE)).filter(pl.col("first_observed_at") > since)
states = {(p, s): n for p, s, n in new.group_by("program", "parse_state").len().iter_rows()}
print("vintages since the kickstart:", states or 0)
EOF
M=/Users/lowell/Projects/alt-nfp-stats && S=$M/data/s2.2c && cd $M && ROOT=$($M/scripts/promote_runner.sh root) R=$S/live uv run --offline python $S/check.py calendar
```

Put the real `N1` and `SINCE` in. Expected:
- the three `exit 0` lines, each after its summary and parse lines;
- `0`;
- `runs = 2` and `last exit code = 0`;
- the cycle's `run_id`s, starting at 11:00 ET, with their outcome counts;
- any vintage it captured, each `parsed` or `skipped`;
- the `calendar` line.

On a Sunday the log also holds `store maintain exit 0` and a `<table>: compacted` line per table;
record them, which closes owner default 10's deferred item early.

- [ ] **Step 2: Refresh the dev store, and run the new tests on it**

```bash
M=/Users/lowell/Projects/alt-nfp-stats
$M/scripts/refresh_dev_store.sh
cd $M && uv run --offline python -m pytest packages/bls-stats/src/bls_stats/tests/native/test_native_live.py -m "not network" -q --no-cov -p no:cacheprovider 2>&1 | tail -1
```

Run it with a 600000 ms timeout. Expected: the script's two lines, with a newest capture from the
cycle, then `7 passed`.

- [ ] **Step 3: Decide**

A non-zero exit, a failed, held or halted line, a `cannot parse` line, or a failed check is a STOP
(checkpoint). Otherwise tell the owner that the first scheduled cycle checked clean. They may then
delete:
- `data/s2.2c/rollback/store`;
- the rehearsal clone, `data/s2.2c/rehearsal/store`.

The executor deletes neither.

- [ ] **Step 4: Commit the record**

Write it under Step 1, as L6's was:
- the runner's commit, `X`;
- the resume time (Task 10 Step 5);
- the cycle's start and end;
- each summary, parse and `exit` line;
- `launchctl print`'s `runs` and last exit code;
- the run table, and the test line.

Then:

```bash
cd /Users/lowell/Projects/alt-nfp-stats
git add specs/plans/32-bls-stats-merge-s2.2c.md
git diff --cached --name-status
git commit -m "Record the first scheduled cycle after the runner's promotion (plan 32, Task 11)"
```

---

## Completion

Run these after Task 11, in this order, on `main`.

1. **The Plan Completion Protocol** (writing-plans):
   - **Gate.** Batch the questions for any stalled step or deferred finding.
   - **Markup.**
     - Tick every step.
     - Add a `> Deviation (n):` note for each of Planned departures 1–9, and a `> Deviation:`
       note for any other deviation.
     - Add the status line under the title: `**Status: COMPLETE (<D>)** — executed via <skill>;
       deferred items in specs/deferred_items.md`.
   - **`specs/deferred_items.md`.**
     - Tick the quick-fix review's item, "Nothing schedules `store maintain` (the quick fixes'
       review)…", with `- [x]`, and add under its notes:

       ```markdown
             → done in plan 32 (Task 10: the runner's agent runs `store maintain` after `sweep` on Sundays, the `cli.md` loop, installed <D> with the runner's promotion to `<X>`)
       ```

     - Append a `## 32-bls-stats-merge-s2.2c — <D>` section.
       - Add this item, unless Task 11 fell on a Sunday and recorded it:

         ```markdown
         - [ ] The first Sunday `store maintain` on the live root (plan 32, owner default 10):
               the runner's agent runs it after `sweep` on Sundays from <D>, but no Sunday cycle
               had run when plan 32 completed. Its native compaction has run only on the
               rehearsal's clone (Task 6 Step 9). Size: quick-fix. Done when: the first Sunday
               cycle's log shows `store maintain exit 0` with a `<table>: compacted` line per
               table, and a `> Record` of it is appended to
               `specs/plans/completed/32-bls-stats-merge-s2.2c.md`, Task 11.
         ```

       - Add this item when I3 handed C11's CES half over:

         ```markdown
         - [ ] C11's CES half on the live root (plan 32, owner default 9; ADR 0002): plan 30's
               Task 11 found no routine CES event and handed the check to S2.2c; the first is
               2026-10-02's, which the promoted runner's daily parse takes. Size: quick-fix.
               Done when: the follow-up in
               `specs/plans/completed/32-bls-stats-merge-s2.2c.md` has run on a dev store
               refreshed after that cycle, and its `> Record` is appended there.
         ```

       - Add any deferred review finding, each in the Deferred-item schema.
     - "No command abandons a failed vintage" stays held unless Tasks 8–9 fired its trigger.
   - **Stats.** Run `uv run --no-project --python 3.13 python
     ~/.claude/skills/writing-plans/scripts/deferred_stats.py` and report its summary line.
     - With 20 or more open items, or any aged tail, bring the triage proposal: steps 1–4 of the
       rubric.
     - `/deferred` acts on the owner's selection.
2. **The specs.**
   - In `specs/bls-stats-spec.md`, insert above the line `bls-stats narrows from eight BLS
     programs to four: QCEW, CES national, JOLTS and BED. It gains the`:

     ```markdown
     **Updated <D> by merge stage S2.2c** (plan 32): Stage 5's live exits — the real root seeded at
     plan 25's `T₀`s (Req 14) and its pending vintages parsed (Req 26's `reparse`), then the runner
     promoted to `<X>`, whose daily cycle parses (Req 9, Req 26); `store maintain`'s Sunday line
     installed (Req 26's Schedule); the Rollout note's interim rule ended.

     ```

   - Append this paragraph after the Rollout note's S2.2b amendment, the one that ends
     "`backfill` and `gaps` now require a capture root.":

     ```markdown

     *Amended <D> by merge stage S2.2c (plan 32):* stage S2.2c ran `backfill` and `reparse
     --pending` on the real root through `scripts/promote_runner.sh` from `main` at `<X>`, then
     promoted the runner there, so the interim rule above has ended. The single-writer rule
     stands: only the runner writes the real root (Req 7a; `docs/bls-stats/cli.md`), and a write
     outside its cycle runs with the agent paused. A development checkout's `.env` names
     `data/dev-store`, a clone of the real root (`specs/bls-stats-merge.md` M10 as amended; ADRs
     0001 and 0002).
     ```

3. **The roadmap.**
   - In `specs/bls-stats-merge-roadmap.md`, tick `- [x] Stage S2.2c`.
   - Add these lines under its ROUTING line:

     ```markdown
           > Stage S2.2c: COMPLETE (<D>) — implemented by plan 32 (specs/plans/completed/32-bls-stats-merge-s2.2c.md). Task 4 split the live root from the dev store (ADR 0001); the rehearsal is Task 6; the live seed and parse Tasks 8–9, and the first promotion (ADR 0002) Tasks 8–11, with the runner at `<X>`; the first scheduled cycle's record Task 11 (the Exit's last clause). C11's CES half is a follow-up there, gating the record only. Its Handoff section names what later stages consume: the seeded root and its permanent counters, the promotion at every Exit, the dev store, the way out, and the rollback clone's lifetime.
           > Next: resume the roadmap; the resume adds ADR 0002's promotion line and Exit rule to the conventions.
     ```

   - Re-validating the later stages is derive-roadmap's resume step, in a later session. It reads
     this plan's Handoff section.
4. **Commits.**
   - Record the completion first:

     ```bash
     cd /Users/lowell/Projects/alt-nfp-stats
     git add specs/plans/32-bls-stats-merge-s2.2c.md specs/deferred_items.md specs/bls-stats-merge-roadmap.md specs/bls-stats-spec.md
     git diff --cached --name-status
     git commit -m "Record stage S2.2c's completion: plan markup, deferred items, spec notes, roadmap tick (plan 32)"
     ```

   - Then retire the plan. There is no stage spec to retire:

     ```bash
     git mv specs/plans/32-bls-stats-merge-s2.2c.md specs/plans/completed/
     git commit -m "chore(specs): retire plan 32"
     ```

   - The plan has no relative link to re-point (checked at planning).
5. **Memory.** Update the project memory's merge-spec note: S2.2c complete, the runner at `<X>`,
   the dev store split, the rollback clone's state, and the follow-up if any.
6. **Push nothing.** The owner pushes. Nothing is left to merge: the branch merged at Task 7.
   Remind the owner of the scratch they may delete:
   - `data/s2.2c/rollback/store` and `data/s2.2c/rehearsal/store`, once Task 11 checked clean;
   - S2.2b's `data/s2.2b/rehearsal/` and plan 30's `data/s2.3/probe/`.

---

## Follow-up: C11's CES half, after 2026-10-02's cycle

Run this only when I3 says plan 30 handed C11's CES half to S2.2c. It runs after Completion, on
`main`, after 2026-10-02's 11:00 ET cycle and after 11:30 ET. Record it in the retired plan,
`specs/plans/completed/32-bls-stats-merge-s2.2c.md`, under this heading. ADR 0002: it gates the
stage's record, not its merge or its Completion. It reads only the dev store, refreshed first.

- [ ] **Step 1: Refresh the dev store**

```bash
/Users/lowell/Projects/alt-nfp-stats/scripts/refresh_dev_store.sh
```

Expected: a `newest capture:` at or after 2026-10-02 15:00 UTC, the cycle's. An earlier instant
means no cycle has run since the release: wait for the next one. Do not wait in the session.

- [ ] **Step 2: Check the capture and the parse**

```bash
cd /Users/lowell/Projects/alt-nfp-stats && uv run --offline python - <<'EOF'
from datetime import UTC, datetime

import polars as pl
from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import read_table

vintages = read_table(location("/Users/lowell/Projects/alt-nfp-stats/data/dev-store", FILE_VINTAGE))
ces = vintages.filter(
    (pl.col("artifact_key") == "ces/ce.data.0.AllCESSeries")
    & (pl.col("first_observed_at") >= datetime(2026, 10, 2, 12, 30, tzinfo=UTC))
)
print(ces.select("first_observed_at", "parse_state", "release_event_id").rows())
EOF
```

Expected: at least one row, the first `parsed` with an event id. `[]` means the cycle has not
captured it yet: wait for the next cycle.

- [ ] **Step 3: Run C11's check**

This is plan 30's Task 11 Step 6 `check`, pointed at the refreshed dev store. It reads only.

```bash
cd /Users/lowell/Projects/alt-nfp-stats && uv run --offline python - <<'EOF'
"""C11's CES half, on the dev store refreshed after 2026-10-02's cycle (plan 32, follow-up).

For the first `routine` event of CES, and of JOLTS national for comparison: its kind, its
declared `t_max`, and the cells observed outside its expected footprint. It reads only.
"""

from bls_stats.core.periods import ref_date
from bls_stats.native.bind import stored_events
from bls_stats.native.footprint import native_period, period_code

ROOT = "/Users/lowell/Projects/alt-nfp-stats/data/dev-store"


def first_routine(program, family):
    events = [
        e
        for e in stored_events(ROOT, program).values()
        if e.release_kind == "routine" and e.geography_family == family
    ]
    return min(events, key=lambda e: e.knowledge_time, default=None)


def check(program, event):
    t_max = native_period(program, event.t_max_ref_date)
    outside = event.footprint_divergence or ()
    print(
        f"{program}: {event.release_kind} event at {event.knowledge_time:%Y-%m-%d %H:%M} UTC, "
        f"declared {t_max[0]} {period_code(program, t_max)} ({event.t_max_ref_date}); "
        f"{len(outside)} cells observed outside the expected footprint"
    )
    for cell in outside:
        family = f"{cell.geography_family} " if cell.geography_family else ""
        print(f"  outside: {family}{cell.seasonality} {cell.period_code} {cell.ref_date}: {cell.revisions} revisions")
    return t_max


ces = first_routine("ces", None)
if ces is None:
    raise SystemExit("STOP: no routine CES event on the dev store")
t_max = check("ces", ces)
assert (t_max, ces.t_max_ref_date) == ((2026, 9), ref_date("ces", 2026, 9)), t_max
jolts = first_routine("jolts", "national")
if jolts is not None:
    check("jolts", jolts)
EOF
```

Expected:
- `ces: routine event at 2026-10-02 12:30 UTC, declared 2026 M09 (2026-09-12); <n> cells
  observed outside the expected footprint`, with an `  outside: …` line per cell;
- JOLTS's line, as Task 9 committed it.

Cells outside a footprint are recorded, not fixed: each reach is a lower bound (C11). A missing
CES event, a kind other than `routine`, or a declared `t_max` other than 2026 M09 is a STOP
(checkpoint).

- [ ] **Step 4: Record it, and tick the deferred item**

Append the record under this heading in the retired plan. Tick the deferred item "C11's CES half
on the live root" with `→ done <D>`. Then:

```bash
cd /Users/lowell/Projects/alt-nfp-stats
git add specs/plans/completed/32-bls-stats-merge-s2.2c.md specs/deferred_items.md
git diff --cached --name-status
git commit -m "Record C11's CES half after the promoted runner's first CES parse (plan 32, follow-up)"
```

---

## Handoff to later stages

- **Every stage after S2.2c** works against a seeded live root, and ends with a promotion (ADR
  0002).
  - The counters S2.2c wrote are permanent (S2.3's Handoff), and every event it declared keeps
    its `t_max`.
  - A promotion is `promote_runner.sh pause`, the stage's live steps through `run`, `move
    <merge>`, `doctor`, `resume`, then the next scheduled cycle checked against its log.
  - Each stage spec's Exit names its promotion. The roadmap's conventions gain the promotion line
    and the Exit rule at the next resume.
  - No Exit gates on a future BLS release.
- **The dev store.**
  - Development reads and writes `data/dev-store`. Refresh it before any probe of a live capture,
    and read its newest capture instant.
  - A worktree that writes clones its own, with `refresh_dev_store.sh <absolute path>`.
  - The live root is named only in the runner's `.env`. The code's default still resolves
    `data/store` when `NFP_STORE_URI` is unset (Findings 12).
- **The way out** of an N6 halt or a Req 13 block:
  - `promote_runner.sh pause`;
  - from the runner's own `bls-stats`: `findings list`, the owner's judgement, `findings
    resolve`, then `reparse --file-vintage ID`;
  - `promote_runner.sh resume`.

  N2 and N3 stay hard. BED's 2026-10-28 release, the first live benchmark, reaches the daily parse
  this way if its `benchmark_reference_period` blocks.
- **S3** seeds history below `T₀` into a root whose `T₀`s and seed events are plan 25's, as this
  plan recorded them.
- **S6.2** copies the seeded root to the bucket. The rollback clone is gone by then, the owner's
  once Task 11 checked clean. The runner's `.env` then names the bucket, and ADR 0001 is
  revisited there.
- **The tests.**
  - `test_native_live.py` keeps checking the seeded root in both local tiers, on the dev store.
  - Its revision bound reads `native.footprint.terminal` as it stands. A stage that lowers a reach
    (V10, or V11's annual half) must check the permanent counters against the new bound.
  - `test_live_root_scripts.py` guards the two scripts. A change to either script is test-first.
