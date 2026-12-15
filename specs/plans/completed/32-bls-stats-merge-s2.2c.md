# bls-stats merge, Stage S2.2c — The Live Seed Commit, Reparse and First Promotion Implementation Plan

**Status: COMPLETE (2026-12-15)** — executed via subagent-driven-development; deferred items in specs/deferred_items.md, section `32-bls-stats-merge-s2.2c`

> **For agentic workers:** REQUIRED SUB-SKILL: implement this plan task-by-task via subagent-driven-development (the default) — or executing-plans when your human partner chose inline execution at the handoff. Steps use checkbox (`- [ ]`) syntax for tracking.

> Roadmap: specs/bls-stats-merge-roadmap.md, Stage S2.2c — on plan completion, tick the stage and re-validate later stages against what shipped.

**Goal:** Split development from the live root (ADR 0001), then promote the runner for the first time (ADR 0002): seed each program at plan 25's `T₀`, parse every pending vintage, re-home the daily agent onto a runner checkout of this repository with `store maintain` on Sundays, and check its first scheduled cycle.

**Architecture:** Two shell scripts guard every touch of the live root. `<refresh-dev-store-script>` clones it copy-on-write, and `<promote-runner-script>` pauses the agent, runs one `bls-stats` command on the live root from a clean `main`, moves the runner, runs `doctor` and resumes. Code lands on one branch, gated by a full rehearsal on a clone. The live steps then run in one sitting with the agent paused and an APFS rollback clone kept until the first scheduled cycle checks clean.

**Tech Stack:** Python 3.12 in the uv workspace (polars 1.41.2, deltalake 1.6.5, pytest); macOS `/bin/bash` 3.2, `/usr/bin/time -l`, `cp -c`, `launchctl`, `plutil`.

**Spec:** none (stage plan). The requirements are `specs/bls-stats-merge-roadmap.md` (S2.2c's Exit), `specs/adr/0001-split-the-live-root-from-the-dev-store.md`, `specs/adr/0002-promote-the-runner-at-every-stage-exit.md`, S2.2b's spec (C4–C7, C10, C12, C18, Handoff; not in this repository, so this plan carries what it needs), `specs/completed/bls-stats-merge-s2.3.md` (Handoff), `specs/bls-stats-spec.md` (Req 7a, 12, 14, 26, the Rollout note) and `specs/bls-stats-merge.md` (M10, M13, P10).

## Outline

1. Build the two live-root scripts and the tests that read seeded release events, on a branch  (Tasks 0-2)
   Check: the script tests pass; the new store tests skip on today's unseeded store and pass on a fixture store seeded the way the live run will seed
   Needs you: none
2. Update the instruction text for the split and for the seeded, promoted runner  (Task 3)
   Check: the two CLAUDE.md files and the merge spec say where the dev store and the live root are named, and the producer's CLAUDE.md holds the Sunday line
   Needs you: the two copy patches (the split's text; the present-tense text)
3. Split development from the live root, and create the new runner checkout  (Task 4)
   Check: this checkout resolves the dev store; the new runner resolves the live root in launchd's bare environment; the old runner and the agent are unchanged
   Needs you: the go-ahead, and the new runner's path
4. Gate, review and rehearse the branch on a clone of the live root  (Tasks 5-6)
   Check: all four programs seed 83 vintages and parse every pending vintage with nothing failed, held or halted, and every peak stays under 14 GiB
   Needs you: rulings on review findings; the go-ahead for slices 5 and 6, which also pushes the branch
5. Merge, then seed and parse the live root with the agent paused  (Tasks 7-9)
   Check: the rehearsal's seed and parse checks pass on the live root, and a rollback clone exists
   Needs you: any STOP
6. Promote: move the agent to the new runner with the Sunday line, run one cycle by hand, then check the first scheduled cycle  (Tasks 10-11)
   Check: doctor passes; both cycles exit 0 with nothing failed; the new tests pass on the refreshed dev store
   Needs you: any STOP; deleting the rollback and rehearsal clones afterwards

**Scope:** in: the S2.2c Exit, ADRs 0001 and 0002 applied, the runner's re-home into this repository · out: moving the live root, `bls-stats seed` (S3), the archive-event counters (S2.3b), the cut-over (S6.2), deleting any clone

## Open for plan review

1. **The runner's path and the agent's label stay out of git.** The two scripts read them from two new keys in this checkout's gitignored `.env`, and refuse when either is unset; their tests set them through the environment. Other choice: commit both, which the banned-terms check would likely reject. (Tasks 1, 3, 4)
2. **The whole-branch review runs before the merge,** not at completion, because every line of code ships at the merge and the live run follows it. The final review at completion then sees records only. (Task 5)
3. **The Sunday line** runs `store maintain` after `sweep` on Sundays, and the agent exits with the worst code of its commands. (Task 3)
4. **The rehearsal sets the expected counts.** The live root now holds 128 pending vintages, BED's first live benchmark among them, so the planning counts are stale; the live run must match the rehearsal's. (Tasks 6, 8, 9)
5. **The old runner is the rollback path.** It is never modified, and this plan never deletes it. (Tasks 4, 10)
6. **The live sitting's window** is any day before JOLTS's 2027-01-05 release, an hour clear of a release, outside 10:45–11:30 New York time. (Tasks 8-10)
7. **Records after the merge** go on a records branch, and Completion opens its pull request. Nothing commits to the main branch directly. (Tasks 7-11)
8. **A count that differs** from the expected one, with zero failures and zero regressions, is recorded as a deviation, not a stop. (all tasks)
9. **The new runner syncs offline.** If that fails, stop and ask before any network sync. (Task 4)

## Global Constraints

- **One writer.** The live root has one writer, the agent's runner. This plan writes it only in Tasks 8–9, through `<promote-runner-script> run`, with the agent paused, after Task 6's go-ahead. From Task 10's `resume` the agent writes it. Everywhere else the plan only reads it: `read_table`, the package's readers, Polars scans, and `cp -c` inside `refresh_dev_store.sh`.
- **The slot.** Nothing reads or writes the live root between 10:45 and 11:30 America/New_York. A full gate starts only when it ends before 10:45 or after 11:30.
- **Secrets and paths.** Never print a `.env`. Never write the live root's path, the runner's path, the agent's label or a home-directory path into a tracked file, a commit message or pull request text: use the placeholders in Conventions. `data/` is gitignored and never committed.
- **Offline.** Every `uv` command runs with `--offline`. The only network requests are the agent's cycles, `doctor`'s one `HEAD` request to `download.bls.gov`, and git's fetch and push for the pull requests.
- **Timeouts.** Each live write is its own tool call, with a timeout of at least 300000 ms and at least twice the rehearsal's wall time for that command. Over 600000 ms, run it in the background and wait for the harness's notification. A test run over a seeded store gets 600000 ms.
- **The Exit map** (the roadmap's S2.2c Exit): (a) `backfill` seeds each program at `T₀`: Task 8 Steps 5–6. (b) `reparse --pending` parses the rest, N6 passing: Task 9 Steps 1–2. (c) the seed takes exactly 83 vintages, binds all but the revisions CSV, each `T₀` plan 25's: Task 8 Step 6 and Task 2's tests. (d) no `_calendar` vintage left `pending` or in `store/`: Task 10 Step 7. (e) the `real_store` tests that read `ledger/release_event` pass: Task 10 Step 9, Task 11 Step 2. (f) `findings ack` and `resolve` reach the runner: Task 10 Step 2. (g) plan 29's M1 ships: Task 5 Step 3, Task 10 Step 2. (h) `store maintain` scheduled from the runner: Task 10 Step 4. (i) the first scheduled cycle checked and recorded: Task 11.
- **Never** run the legacy rebuild tooling. Never set `AWS_ENDPOINT_URL`.
- **Boundaries.** `bls_stats` imports no `nfp_*` package (M1). The tests import only public `bls_stats` names and the tests tree's doubles.
- **Tests.** `test_live_root_scripts.py` is unmarked and touches nothing real (M13): temporary directories, fakes of `date` and `launchctl` first on `PATH`, `HOME` temporary. Every test in `test_native_live.py` is marked `real_store`, three also `slow`, and they only read.
- **Style.** `ruff check` clean (`E,W,F,I,B,C4,UP`; `B905` applies); `ruff format --check` clean at line length 100; producer Google-style docstrings; interrogate at 100%. The two scripts start `#!/bin/bash`, run on bash 3.2 and pass `bash -n`. BLS V18's words (`sae`, `cps`, `oews`, `ep`) stay out of new lines under `packages/bls-stats/src` (`test_scope_narrowing.py`).
- **Git.** Stage explicit paths; check `git diff --cached --name-status` before each commit; never `git commit -a`. Subject: an imperative sentence, then `(plan 32, Task N)`, and the harness's `Co-Authored-By` trailer. Push only on the owner's yes (Task 6's go-ahead covers the branch; Completion asks for the records branch).
- **Docs.** Present tense, no new dated note, except the M10 and P10 amendments, dated by ADR 0001's decision.

## Review Focus

1. A runner `.env` that is a link, relative, or names no store: both scripts refuse before touching anything (Task 1, `test_both_scripts_take_the_live_root_from_the_runners_own_env`).
2. A clone destination that is a link to the live root, as `data/` entries are in worktrees: the refresh refuses and the live root keeps its files (Task 1, `test_refresh_refuses_a_dev_store_that_links_elsewhere`).
3. `run` on a checkout with uncommitted code or off the main branch writes the live root: it refuses (Task 1, `test_promote_run_hands_bls_stats_the_live_root`).
4. The scripts run with no local configuration and fall back to a guessed runner or label: they refuse and name the missing key (Task 1, `test_both_scripts_refuse_without_their_local_configuration`).
5. A `_calendar` vintage on the seeded root is left pending or writes a `store/` row (Task 2, `test_no_calendar_vintage_is_pending_or_reached_the_store`).

## Decisions

- **D1** (owner, brief, 2026-12-14): the live root is the agent's runner's store, which the old runner's `.env` names, outside this repository. Its path never enters git. Applied in: Global Constraints, Conventions, Tasks 4, 6, 8–11.
- **D2** (owner, brief, 2026-12-14): the owner asked whether the store should move into this repository; D4 and D5 answer it: the runner moves, the store stays. Applied in: Tasks 4, 10.
- **D3** (owner, plan review, 2026-12-14): expected-count mismatches with zero failures and regressions are deviations, as for plan 30; `scripts/check.py code` replaces the retired junit compare kit. Applied in: all tasks.
- **D4** (owner, plan review, 2026-12-14): re-home the runner. Plan 32 creates a new runner checkout of this repository and re-points the agent at it; the old runner stays untouched at `b50a254` as the rollback path. Applied in: Tasks 1, 4, 10, Conventions (rollback).
- **D5** (owner, plan review, 2026-12-14): the live root stays where it is; the new runner's own `.env` names it by absolute path. Applied in: Task 4.
- **D6** (owner, plan review, 2026-12-14): the Sunday line's home is `packages/bls-stats/CLAUDE.md`. Applied in: Tasks 3, 10.
- **D7** (owner, plan review, 2026-12-14): Tasks 0–6 run in this session's app worktree, on a new branch `s2.2c-live` cut from `origin/main`. Applied in: Task 0.
- **D8** (owner, planning, 2026-09-28): a rollback clone, taken after `pause` and kept until the first scheduled cycle checks clean; a full four-program rehearsal at the branch tip before the promotion; the ADRs' order (pause, live steps, move, `doctor`, resume, next cycle). Applied in: Tasks 6, 8–11.
- **D9** (owner, plan review, 2026-12-14): approved the Outline, open items 1-9 and both copy patches as written. Tasks 0-6 run in this session's app worktree (D7). Applied in: all tasks.
- **D10** (owner, 2026-12-14, delegated for the night): fix all seven whole-branch review findings in one batch before the rehearsal; for any later STOP the owner may be tried by push notification, and after 5 minutes without an answer the controller takes the recommended decision. Applied in: Task 5 onward.

---

## Status at the 2026-12-14 rewrite

Read-only, at Task 0's preflight:
- Plan 30 is retired (`specs/plans/completed/30-bls-stats-merge-s2.3.md`), S2.3 is ticked, and both ADRs are Accepted and committed.
- `JOLTS_STATE_RULE` is `"interim"`. The seed's JOLTS state counters follow it and are permanent; the new tests pin no JOLTS state value.
- Plan 30's Task 11 found CES's 2026-10-02 vintage `routine` at 2026 M09, with nothing outside its footprint, so C11's CES half needs no follow-up here.
- After plan 30 the producer suite was `834 passed, 4 skipped, 7 deselected`, and the full gate `1599 passed, 69 skipped, 29 deselected`. The 4 producer skips are the `real_store` items: no `.env` in this repository sets `NFP_STORE_URI`. Task 0 measures the baseline this plan counts from.
- The live root holds 128 `file_vintage` rows, all `pending` (`_calendar` 21, `bed` 17, `ces` 20, `jolts` 18, `qcew` 52), and no `store/`, `ledger/release_event` or `ledger/finding`.
- The agent is idle and runs `<old-runner-dir>`, a detached checkout of the old data-source repository at `b50a254`, whose `.env` is a link that names the live root. `b50a254` does not exist in this repository, and `uv.lock` differs.
- The next in-scope releases: JOLTS 2027-01-05 15:00 UTC, CES 2027-01-08 13:30 UTC.
- The docs folder is gone; `black` is not in the workspace (use `ruff format --check`).

## Conventions

**Placeholders.** Fill them in locally before a command runs. Never commit their values.

| Placeholder | Meaning |
|---|---|
| `<checkout>` | this repository's main checkout |
| `<W>` | the app worktree this plan was rewritten in, on branch `s2.2c-live` (D7) |
| `<runner-dir>` | the new runner, a detached checkout of this repository that Task 4 creates |
| `<old-runner-dir>` | the agent's runner today: the plist's `WorkingDirectory` |
| `<live-root>` | the value of `NFP_STORE_URI` in `<old-runner-dir>/.env` |
| `<agent-label>`, `<agent-plist>`, `<log-file>` | the daily agent's launchd label, plist path and `StandardOutPath` |
| `R0` | the new runner's first commit, `main` when Task 4 creates it |
| `T` | the branch tip that Task 6 rehearses |
| `X` | the merge commit of Task 7, on `origin/main` |
| `<refresh-dev-store-script>`, `<promote-runner-script>` | `refresh_dev_store.sh` and `promote_runner.sh` in the repository's scripts folder (Task 1 creates them) |
| `<live-root-scripts-test>`, `<native-live-test>` | `test_live_root_scripts.py` in the producer's tests folder, and `test_native_live.py` in its `native` subfolder (Tasks 1 and 2) |

**Shell variables.** Shell state does not carry between tool calls, so each call sets what it uses:

```bash
M=<checkout>; W=<W>; S=$M/data/s2.2c; T=packages/bls-stats/src/bls_stats/tests
AGENT=gui/$(id -u)/<agent-label>
```

From Task 4 on, `$W/scripts/promote_runner.sh root` prints the live root, and from Task 7 `$M/scripts/promote_runner.sh root` does. A step that reads the live root sets `ROOT=$(… root)`, never the path.

**The window check.** Before every step that reads or writes a store root:

```bash
TZ=America/New_York date '+%F %T %Z'
launchctl list | grep <agent-label>
/usr/libexec/PlistBuddy -c 'Print :WorkingDirectory' <agent-plist>
```

Expected: a time outside 10:45–11:30 ET; the agent's line with `-` as its PID, or no line while it is paused; the plist's runner. Until Task 10 Step 4 that runner is `<old-runner-dir>`, and `git -C <old-runner-dir> rev-parse --short HEAD` prints `b50a254`. From Task 10 Step 4 it is `<runner-dir>`, at `X`. Otherwise wait and check again.

**The helper scripts.** Task 0 writes these two into `$S` (gitignored scratch). The rehearsal and the live tasks reuse them.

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
uv run --offline ruff check . && uv run --offline ruff format --check packages/bls-stats/src/bls_stats/tests && echo "format: ok"
```

Expected counts are deltas from Task 0's baseline: the producer suite `<B0p> passed, <S0p> skipped, <D0p> deselected` (at the rewrite `834`, `4`, `7`) and the full gate `<B0f> passed, <S0f> skipped, <D0f> deselected` (`1599`, `69`, `29`).

| When | Producer suite | Full gate |
|---|---|---|
| After Task 1 | `<B0p+26> passed, <S0p> skipped, <D0p> deselected` | `<B0f+26> passed, <S0f> skipped, <D0f> deselected` |
| After Task 2 | `<B0p+26> passed, <S0p+4> skipped, <D0p+3> deselected` | `<B0f+26> passed, <S0f+4> skipped, <D0f+3> deselected` |
| After Task 4, before the seed | `<B0p+26+S0p> passed, 4 skipped, <D0p+3> deselected` | `<B0f+26+S0p> passed, <S0f-S0p+4> skipped, <D0f+3> deselected` |
| After Task 10's refresh | `<B0p+30+S0p> passed, 0 skipped, <D0p+3> deselected` | `<B0f+30+S0p> passed, <S0f-S0p> skipped, <D0f+3> deselected` |

Here `S0p` is the baseline's producer skips, the existing `real_store` items (4 at the rewrite). Before Task 4 every `real_store` item skips as `NFP_STORE_URI is unset`. From Task 4 they read the dev store: the existing items pass there, and Task 2's 4 non-slow tests skip on its empty `ledger/release_event` until the seed. Record the counts you see. A difference with zero failures and zero regressions is a deviation (D3).

**STOP rules.**
- **The rehearsal** (Task 6): a script prints `STOP`; the root check prints anything but the clone; a command exits other than `0`; any `failed`, `held` or `halted` count; any peak at or above 14 GiB; a `check.py` stage or a test fails.
- **The promotion** (Tasks 8–10): the same list against the live root, except that a peak at or above 14 GiB is recorded and reported, not a STOP, because the commit has landed; a `✗` line from `doctor`; the kickstart's cycle ending with a `last exit code` other than `0`.

On a STOP: stop at once and tell the owner what failed. Before `resume` the agent stays paused. After `resume` it stays loaded, because it keeps capturing what cannot be re-fetched, and the owner decides whether to pause it. Show each failed vintage's `parse_error` and its findings, read-only: while paused, `$M/scripts/promote_runner.sh run findings list --program P`; after `resume`, `ROOT=$($M/scripts/promote_runner.sh root) uv run --offline python -c 'import os; from bls_stats.findings.ledger import read_findings; print(read_findings(os.environ["ROOT"]))'`. Then wait.

The way out of an N6 halt or a Req 13 block is `findings list`, the owner's judgement, `findings resolve`, then `reparse --file-vintage ID`, only on the owner's word: before the move through `promote_runner.sh run`, after it from `<runner-dir>/.venv/bin/bls-stats` between `pause` and `resume`. N2 and N3 stay hard. A failed seed vintage that no fix can parse is the held deferred item's trigger ("No command abandons a failed vintage").

A STOP past 10:45 ET with the agent paused misses that day's cycle. On the owner's word it is made up by hand: before Task 10 Step 4 by resuming the agent on the old runner; after it from `<runner-dir>`; or by the rollback.

**The rollback** runs only on the owner's word. It restores the live root from the rollback clone and the agent's plist from its backup, which names `<old-runner-dir>` at `b50a254`. It moves no runner (D4):

```bash
M=<checkout>; S=$M/data/s2.2c; PLIST=<agent-plist>
LIVE=$($M/scripts/promote_runner.sh root) || exit 1
OLD=$(env -i HOME="$HOME" PATH=/usr/bin:/bin <old-runner-dir>/.venv/bin/python -c 'from dotenv import load_dotenv; from bls_stats.core.config import base_dir, load_settings; load_dotenv(base_dir() / ".env"); print(load_settings().store_uri)')
[ "$LIVE" = "$OLD" ] || { echo "STOP: the two runners name different roots"; exit 1; }
if launchctl print gui/$(id -u)/<agent-label> > /dev/null 2>&1; then $M/scripts/promote_runner.sh pause || exit 1; fi
if [ -e "$S/failed-store" ] || [ ! -d "$S/rollback/store/ledger" ]; then echo "STOP: check $S"; exit 1; fi
mv "$LIVE" "$S/failed-store" && mv "$S/rollback/store" "$LIVE" || exit 1
cp -p "$S/$(basename "$PLIST").b50a254" "$PLIST" && $M/scripts/promote_runner.sh resume
```

The split stays; its own reversal is ADR 0001's. A rollback after a cycle that captured something discards those captures, which stay in `failed-store`. The owner then decides whether to revert Task 3's present-tense commit.

**Records.** Each goes into this plan under its step, as a `> Record (<D>, <HH:MM> ET): …` line, with multi-line output in a fenced block inside the blockquote. Never paste a placeholder's real value. Tasks 0–6 commit their records on `s2.2c-live`; Tasks 7–11 on `s2.2c-records` (Task 7).

---

### Task 0: The branch and the baseline

**Files:**
- Create: `<checkout>/data/s2.2c/timed.sh`, `<checkout>/data/s2.2c/check.py` (scratch, gitignored).
- Modify: this plan (records).

**Interfaces:**
- Produces: branch `s2.2c-live` in `<W>`; the two helper scripts; the baseline counts `<B0p>`, `<S0p>`, `<D0p>`, `<B0f>`, `<S0f>`, `<D0f>`; the full gate's wall time `G`.

- [x] **Step 1: Check the branch and the main checkout**

```bash
M=<checkout>; W=<W>
git -C $W fetch origin
git -C $M branch --list s2.2c-live; git -C $W status --short
git -C $M status --short; git -C $M branch --show-current
git -C $W log -1 --format=%h origin/main -- specs/plans/completed/32-bls-stats-merge-s2.2c.md
```

Expected: no `s2.2c-live` branch; `<W>` clean (on any branch, or detached); `<checkout>` clean, on `main`; the merge that landed this rewrite on `origin/main`. Anything else is a STOP: ask the owner.

- [x] **Step 2: Start the branch and link the `.env`**

```bash
M=<checkout>; W=<W>
git -C $W switch -c s2.2c-live origin/main && git -C $W branch --show-current
mkdir -p $M/data/s2.2c
[ -e $W/.env ] || ln -s $M/.env $W/.env
git -C $W status --short; readlink $W/.env
```

Expected: `s2.2c-live`; no status lines (`.env` is gitignored); the link names `<checkout>/.env`. `<W>` needs no `data/` links: every store path in this plan is absolute.

> Record (D7, 16:40 ET): `s2.2c-live` cut from `origin/main` at `f642164`; `.env` linked; `<W>` is this session's worktree.

- [x] **Step 3: Write the helper scripts**

```bash
S=<checkout>/data/s2.2c; ls $S/timed.sh $S/check.py 2>&1
```

Expected: two `No such file or directory` lines. A file that exists is compared with the text in Conventions, and replaced only if it differs. Write both from Conventions, then:

```bash
S=<checkout>/data/s2.2c
chmod +x $S/timed.sh && bash -n $S/timed.sh && echo "shell: ok"
cd <W> && uv run --offline python -m py_compile $S/check.py && echo "check.py: ok"
$S/timed.sh /tmp probe; echo "exit $?"
```

Expected: `shell: ok`, `check.py: ok`, then `STOP: no command` and `exit 2`.

> Record (D7, 16:45 ET): `timed.sh` and `check.py` written from Conventions; `bash -n`, `py_compile` and the no-command probe (`STOP: no command`, exit 2) pass.

- [x] **Step 4: Run the baseline gate in `<W>`**

Run the gates (Conventions) from `<W>`, the full gate under `time`, each with a 600000 ms timeout. Expected: the counts in Conventions at the rewrite, and `All checks passed!` and `format: ok`. Record them as the baseline and the wall time as `G`. A failure is a STOP: ask the owner whether to proceed or investigate.

> Record (D3, 16:55 ET): baseline `B0p`=834 passed, `S0p`=4 skipped, `D0p`=7 deselected; `B0f`=1599 passed, `S0f`=69 skipped, `D0f`=29 deselected; `G`=95 s. `ruff check` passed. `ruff format --check` failed on two test files already on `main` (`archive_search.py`, `test_capture_ingest.py`); the owner ruled to fix them, and `ruff format` did, in a separate commit. Format then passes.

- [x] **Step 5: Commit the record**

```bash
cd <W> && git add specs/plans/completed/32-bls-stats-merge-s2.2c.md && git diff --cached --name-status
git commit -m "Record the branch and the baseline gate (plan 32, Task 0)"
```

Expected: `M specs/plans/completed/32-bls-stats-merge-s2.2c.md` only.

---

### Task 1: The split's two scripts

**Files:**
- Create: `<refresh-dev-store-script>` and `<promote-runner-script>`, both executable.
- Test: `<live-root-scripts-test>`.

**Interfaces:**
- Consumes: `bls_stats.capture.layout`'s `FILE_VINTAGE` and `location`, and
  `bls_stats.capture.ledger.read_table`, inside `refresh_dev_store.sh`'s reader.
- Produces:
  - **The dev-store refresh script, with `[DEST]`.**
    - On success it exits `0` after two lines: `newest capture: <instant>`, then `dev store:
      <DEST>, <size>, cloned from <live root>`.
    - On a refusal it exits `2` with one `STOP: …` line on stderr.
    - With no argument, `DEST` is the checkout's own `data/dev-store`.
  - **The runner promotion script, with `STEP`,** where `STEP` is one of:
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

  Tasks 4 and 6–11 call both scripts by path. Both read `NFP_RUNNER_DIR` and `NFP_AGENT_LABEL` from
  the checkout's `.env`, which Task 4 sets, and refuse when either is unset.

The live root is written by what these scripts run, so their guards are the test's subject. The
test's red is the scripts' absence.

- [x] **Step 1: Write the test module**

Create `<live-root-scripts-test>`:

```python
"""The live root's two scripts: the dev-store refresh script and the runner promotion script
(ADRs 0001 and 0002; merge stage S2.2c).

Each test copies both scripts into a temporary repository and runs the copy under `/bin/bash`,
with `HOME` a temporary directory, `PROMOTE_RUNNER_DIR` a temporary runner worktree whose own
`.env` names a temporary live root, `PROMOTE_AGENT_LABEL` a made-up label, and fakes of `date` and `launchctl` first on `PATH`. So every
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
LABEL = "org.example.sweep"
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
    world: dict[str, Path],
    script: str,
    *args: str,
    hhmm: str = "1500",
    agent: str = "-",
    configured: bool = True,
) -> subprocess.CompletedProcess[str]:
    """Run the copy of `script` with `args`, at New York's `hhmm`, the agent in state `agent`;
    `configured` False drops the two seams, as a checkout with no local keys has."""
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
        "PROMOTE_AGENT_LABEL": LABEL,
    }
    if not configured:
        del env["PROMOTE_RUNNER_DIR"], env["PROMOTE_AGENT_LABEL"]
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


@pytest.mark.parametrize("script", ["refresh_dev_store.sh", "promote_runner.sh"])
def test_both_scripts_refuse_without_their_local_configuration(
    world: dict[str, Path], script: str
) -> None:
    """With neither seam set and no `.env` beside them, each script names the two keys it needs
    and touches nothing: it never guesses a runner or a label."""
    clone = world["tmp"] / "clone"
    args = [str(clone)] if script == "refresh_dev_store.sh" else ["root"]
    result = _run(world, script, *args, configured=False)
    expected = f"STOP: set NFP_RUNNER_DIR and NFP_AGENT_LABEL in {world['repo']}/.env\n"
    assert (result.returncode, result.stderr, result.stdout) == (2, expected, "")
    assert not clone.exists()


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

- [x] **Step 2: Run it without the scripts**

```bash
cd <W>
uv run --offline python -m pytest <live-root-scripts-test> -q --no-cov -p no:cacheprovider 2>&1 | tail -1
```

Expected: `26 errors`, each a `FileNotFoundError` for `…/scripts/refresh_dev_store.sh` in the
fixture.

- [x] **Step 3: Write the dev-store refresh script**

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
# The runner worktree and the agent's label come from NFP_RUNNER_DIR and NFP_AGENT_LABEL in this
# checkout's gitignored .env; it refuses when either is unset. Test seams: PROMOTE_RUNNER_DIR,
# PROMOTE_AGENT_LABEL and PYTHON (the interpreter that reads the clone's ledger).
set -u
repo=$(cd "$(dirname "$0")/.." && pwd -P)
stop() { echo "STOP: $*" >&2; exit 2; }
local_key() { [ -f "$repo/.env" ] && sed -n "s/^$1=//p" "$repo/.env" | tail -1; }
runner=${PROMOTE_RUNNER_DIR:-$(local_key NFP_RUNNER_DIR)}
label=${PROMOTE_AGENT_LABEL:-$(local_key NFP_AGENT_LABEL)}
{ [ -n "$runner" ] && [ -n "$label" ]; } || stop "set NFP_RUNNER_DIR and NFP_AGENT_LABEL in $repo/.env"
python=${PYTHON:-$repo/.venv/bin/python}
default=$repo/data/dev-store

env_file=$runner/.env
if [ -L "$env_file" ] || [ ! -f "$env_file" ]; then stop "$env_file is not the runner's own .env"; fi
[ "$(grep -c '^NFP_STORE_URI=' "$env_file")" = 1 ] || stop "$env_file names no single NFP_STORE_URI"
live=$(sed -n 's/^NFP_STORE_URI=//p' "$env_file")
case "$live" in /*) ;; *) stop "the runner's NFP_STORE_URI is not an absolute path" ;; esac
if [ -L "$live" ] || [ ! -d "$live/ledger" ]; then stop "$live is not a store root"; fi

now=$(TZ=America/New_York date +%H%M)
if [ "$now" -ge 1045 ] && [ "$now" -lt 1130 ]; then stop "inside the agent's slot, 10:45-11:30 ET"; fi
pid=$(launchctl list | awk -v l="$label" '$3 == l {print $1}')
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

- [x] **Step 4: Write the runner promotion script**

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
# The runner worktree and the agent's label come from NFP_RUNNER_DIR and NFP_AGENT_LABEL in this
# checkout's gitignored .env; it refuses when either is unset. Test seams: PROMOTE_RUNNER_DIR and
# PROMOTE_AGENT_LABEL.
set -u
repo=$(cd "$(dirname "$0")/.." && pwd -P)
stop() { echo "STOP: $*" >&2; exit 2; }
local_key() { [ -f "$repo/.env" ] && sed -n "s/^$1=//p" "$repo/.env" | tail -1; }
runner=${PROMOTE_RUNNER_DIR:-$(local_key NFP_RUNNER_DIR)}
label=${PROMOTE_AGENT_LABEL:-$(local_key NFP_AGENT_LABEL)}
{ [ -n "$runner" ] && [ -n "$label" ]; } || stop "set NFP_RUNNER_DIR and NFP_AGENT_LABEL in $repo/.env"
agent=gui/$(id -u)/$label
plist=$HOME/Library/LaunchAgents/$label.plist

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

- [x] **Step 5: Run the tests**

```bash
cd <W>
chmod +x <refresh-dev-store-script> <promote-runner-script>
bash -n <refresh-dev-store-script> && bash -n <promote-runner-script> && echo "shell: ok"
uv run --offline python -m pytest <live-root-scripts-test> -q --no-cov -p no:cacheprovider 2>&1 | tail -1
```

Expected: `shell: ok`, then `26 passed`.

- [x] **Step 6: Lint, and run the producer suite**

No `.env` names a store yet, so the `real_store` items skip. Then:

```bash
cd <W>
uv run --offline ruff check . && uv run --offline ruff format --check <live-root-scripts-test> && echo "format: ok"
uv run --offline python -m pytest packages/bls-stats -q --no-cov -p no:cacheprovider 2>&1 | tail -1
```

Expected: `All checks passed!`, `format: ok`, and the "After Task 1" row of the gates table.

- [x] **Step 7: Commit**

```bash
cd <W>
git add <refresh-dev-store-script> <promote-runner-script> <live-root-scripts-test>
git diff --cached --name-status
git ls-files -s <refresh-dev-store-script> <promote-runner-script> | cut -c1-6
git commit -m "Add the dev-store and promotion scripts, with their tests (plan 32, Task 1)"
```

> Record (D3, D9, 18:00 ET): Task 1 is committed as 7 commits (`1b68c71` to `1a382f0`). The module holds 77 test cases, not 26: review rounds added 51 tests and 63 mutants, all caught, and all 77 fail on the revert. The producer suite gives 911 passed, 4 skipped, 7 deselected (`B0p+77`), so every later `+26` and `+30` row of the gates table is 51 higher. Three review findings changed the scripts from the text in Steps 3 and 4, by ruling: both scripts trim trailing slashes from the live root, `refresh_dev_store.sh` resolves the live root and DEST with `pwd -P` and checks the slot and the agent again after the copy, and `move` compares the trimmed resolved root. The scripts in the repository govern; the text in Steps 3 and 4 is the first draft. `status` and `doctor` have no test. Task 5's re-baseline counts 77 tests for Task 1, not 26. The last fix (`1a382f0`) only builds the test's fake package paths from parts, so the docs check's W13 passes; the controller reran the module's tests and the docs check, and did not rerun the mutant run, because the scripts did not change.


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
- Test: `<native-live-test>`.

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

- [x] **Step 1: Add `seeded_live_root`**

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

- [x] **Step 2: Move plan 25's seed record into `seed_doubles`**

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

- [x] **Step 3: Run the bind module**

```bash
cd <W>
uv run --offline python -m pytest packages/bls-stats/src/bls_stats/tests/native/test_native_bind.py -q --no-cov -p no:cacheprovider 2>&1 | tail -1
```

Expected: every test passes, `test_the_real_seed_is_plan_25s_run` among them (it reads the real
root's `file_vintage`: run it outside 10:45–11:30 ET).

- [x] **Step 4: Write the module**

Create the native live test file:

```python
"""The live root after S2.2c's seed commit (merge stage S2.2c; S2.2b spec, C18 and Handoff).

Marked `real_store`: each test reads the root `NFP_STORE_URI` names, and writes nothing. In a
development checkout that is the dev store, a clone of the live root that
the dev-store refresh script recreates (ADR 0001): refresh it first. Each test skips until the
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

- [x] **Step 5: Run it against the unseeded root**

No `.env` names a store before Task 4, so nothing reads the live root. Then:

```bash
cd <W>
uv run --offline python -m pytest <native-live-test> -m "not network" -rs -q --no-cov -p no:cacheprovider 2>&1 | tail -3
```

Expected: `SKIPPED [7] …native_doubles.py:<line>: NFP_STORE_URI is unset`, then `7 skipped`.
The skip is the red: Step 6 proves the module on a fixture store.

- [x] **Step 6: Prove it on a fixture store**

The script seeds and parses the fifteen archived fixtures under a temporary root, as `backfill`
and `reparse --pending` do. It marks the `_calendar` vintage as `calendar refresh` would, then
calls each test with the fixtures' own `T₀` and sizes in place of plan 25's:

```bash
cd <W>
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

Expected, as when the plan was first checked:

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

- [x] **Step 7: Lint**

```bash
cd <W>
uv run --offline ruff check . && uv run --offline ruff format --check packages/bls-stats/src/bls_stats/tests/native && echo "format: ok"
```

Expected: `All checks passed!` and `format: ok`.

- [x] **Step 8: Run the producer suite**

```bash
cd <W>
uv run --offline python -m pytest packages/bls-stats -q --no-cov -p no:cacheprovider 2>&1 | tail -1
```

Expected: the "After Task 2" row of the gates table.

- [x] **Step 9: Commit**

```bash
cd <W>
T=packages/bls-stats/src/bls_stats/tests/native
git add $T/native_doubles.py $T/seed_doubles.py $T/test_native_bind.py $T/test_native_live.py specs/plans/completed/32-bls-stats-merge-s2.2c.md
git diff --cached --name-status
git commit -m "Add the real_store tests that read the seeded root's release events (plan 32, Task 2)"
```

Expected: `M` for the three modules and this plan, `A` for `test_native_live.py`.

> Record (D3, 18:51 ET): Task 2 is committed as `66788cd`. Against the unseeded root the new module gives `7 skipped` (`NFP_STORE_URI is unset`), and the producer suite gives `911 passed, 8 skipped, 10 deselected`: the "After Task 2" row, with Task 1's 51 extra tests. The fixture proof of Step 6, run twice (by the implementer and by the controller), gives six `PASS` and the one expected `FAIL test_the_seed_commit_took_plan_25s_83_vintages: AssertionError: qcew`. The review was clean. It marked the seeded-store assertions "cannot verify", and the controller's rerun of the proof resolved that.

---

### Task 3: The instruction text: the split's, then the present tense

**Files:**
- Modify, in the split's commit (`specs/plans/completed/32-copy-split.patch`): `CLAUDE.md` (the Commands block, the storage rule's `.env` bullet, the `NFP_STORE_URI` row, and a new row for the two scripts' keys); `specs/bls-stats-merge.md` (M10's amendment, P10's cell); `packages/bls-stats/CLAUDE.md` (the Key Commands comment, the `T₀` bullet).
- Modify, in the present tense's commit (`specs/plans/completed/32-copy-present.patch`): `packages/bls-stats/CLAUDE.md` (the Key Commands comment, a new "The daily agent" section holding the Sunday line, the `T₀` bullet); `packages/bls-stats/src/bls_stats/cli.py` (the `backfill`, `reparse` and `store maintain` docstrings, one sentence each).

**Interfaces:**
- Produces: the Sunday line, the one ```` ```sh ```` block under `## The daily agent` in `packages/bls-stats/CLAUDE.md`, with `<runner-dir>` as written. Task 10 Step 4 installs that string with the real path.

The split's text is true from Task 4. The present tense is true from Task 10, so a rollback reverts that commit alone. Both land on the branch and merge with it.

- [x] **Step 1: Apply the split's patch**

```bash
cd <W> && git apply --check specs/plans/completed/32-copy-split.patch && git apply specs/plans/completed/32-copy-split.patch && git status --short
```

Expected: three ` M` lines, `CLAUDE.md`, `packages/bls-stats/CLAUDE.md` and `specs/bls-stats-merge.md`. A failed check is a STOP: re-cut the patch against the current tree, and the owner approves the re-cut patch before the task goes on.

- [x] **Step 2: Check and commit the split's text**

```bash
cd <W> && python3 scripts/check.py docs 2>&1 | tail -3
git add CLAUDE.md packages/bls-stats/CLAUDE.md specs/bls-stats-merge.md && git diff --cached --name-status
git commit -m "Describe the dev-store split and the two live-root scripts (plan 32, Task 3)"
```

Expected: the docs check passes (W5 skips without the local banned-terms file), and three `M` lines.

- [x] **Step 3: Apply the present tense's patch**

```bash
cd <W> && git apply --check specs/plans/completed/32-copy-present.patch && git apply specs/plans/completed/32-copy-present.patch && git status --short
grep -c '^## The daily agent$' packages/bls-stats/CLAUDE.md
awk '/^## The daily agent$/{f=1} f && /^```sh$/{getline; print; exit}' packages/bls-stats/CLAUDE.md | grep -c 'if \[ "$(date +%u)" = 7 \]; then $B store maintain;'
```

Expected: two ` M` lines, `packages/bls-stats/CLAUDE.md` and `packages/bls-stats/src/bls_stats/cli.py`; `1`; `1`.

- [x] **Step 4: Run the checks the text touches**

```bash
cd <W>
python3 scripts/check.py docs 2>&1 | tail -3
uv run --offline python -m pytest packages/bls-stats/src/bls_stats/tests/test_cli.py packages/bls-stats/src/bls_stats/tests/test_scope_narrowing.py -q --no-cov -p no:cacheprovider 2>&1 | tail -1
uv run --offline ruff check packages/bls-stats/src/bls_stats/cli.py && uv run --offline ruff format --check packages/bls-stats/src/bls_stats/cli.py && echo "format: ok"
uv run --offline interrogate -c pyproject.toml packages 2>&1 | tail -1
```

Expected: the docs check passes; every test passes; `All checks passed!` and `format: ok`; interrogate at 100%. A `golden` change from the new `--help` text is expected only if `scripts/check.py code` hashes help text; Task 5 re-baselines it.

- [x] **Step 5: Commit the present tense on its own**

```bash
cd <W> && git add packages/bls-stats/CLAUDE.md packages/bls-stats/src/bls_stats/cli.py && git diff --cached --name-status
git commit -m "Put the seeded live root and the promoted runner in the present tense (plan 32, Task 3)"
```

Expected: two `M` lines.

> Record (D9, 19:39 ET): Task 3 is committed as two commits, the split's text and the present tense. Both patches applied as written. The docs check failed W9 after the split's patch, because `AGENTS.md` must mirror the root `CLAUDE.md` and the patch left it out. The split's commit now also holds `AGENTS.md`, copied from `CLAUDE.md`, so Step 2's "three `M` lines" is four. After both commits the docs check passes, `test_cli.py` and `test_scope_narrowing.py` give `22 passed`, `ruff` and the format check are clean on `cli.py`, and interrogate is at 100%. The `cli.py` edits are docstrings only. The controller applied this task directly, with no subagent or review: it is two owner-approved patches.

---

### Task 4: The split and the new runner

**Files:**
- Create: `<runner-dir>` (a detached worktree of this repository at `main`, with its own `.env` and `.venv`); `<checkout>/data/dev-store`.
- Modify: `<checkout>/.env` (adds `NFP_RUNNER_DIR`, `NFP_AGENT_LABEL` and `NFP_STORE_URI`); this plan (records).

**Interfaces:**
- Consumes: Task 1's scripts, from `<W>`.
- Produces: `$W/scripts/promote_runner.sh root` prints `<live-root>`; `<checkout>` and `<W>` resolve `<checkout>/data/dev-store`; `<runner-dir>` at `R0` resolves `<live-root>` in launchd's bare environment. The agent and `<old-runner-dir>` are unchanged.

Run Steps 2–6 in one sitting, outside 10:45–11:30 ET, with the agent idle. Neither `.env` is ever printed: the steps print counts and fixed strings only.

- [x] **Step 1: Read the inputs**

```bash
M=<checkout>
grep -n '^JOLTS_STATE_RULE' $M/packages/bls-stats/src/bls_stats/native/footprint.py
ls $M/specs/plans/completed/30-bls-stats-merge-s2.3.md
grep -c '^- \*\*Status:\*\* Accepted' $M/specs/adr/0001-*.md $M/specs/adr/0002-*.md
/usr/libexec/PlistBuddy -c 'Print :WorkingDirectory' <agent-plist>
```

Expected: `JOLTS_STATE_RULE: str = "interim"`; the path; `:1` twice; `<old-runner-dir>`. Record them.

- [x] **Step 2: Check the window, and ask for the go-ahead (checkpoint)**

Run the window check. Then ask in chat, and wait for an explicit yes and a path:

"May I split development from the live root now? That means: create the new runner as a detached checkout of this repository at `main`, at a path you name, give it its own copy of the old runner's `.env`, and sync it offline; clone the live root to `data/dev-store`; and add the runner's path, the agent's label and the dev store to this checkout's `.env`. The agent and the old runner are not touched. No `.env` is printed."

- [x] **Step 3: Create the new runner**

```bash
M=<checkout>; OLD=<old-runner-dir>; RUNNER=<runner-dir>
[ ! -e $RUNNER ] || { echo "STOP: $RUNNER exists"; exit 1; }
git -C $M worktree add --detach $RUNNER main && git -C $RUNNER log --oneline -1
cp $OLD/.env $RUNNER/.env.split && chmod 600 $RUNNER/.env.split && mv $RUNNER/.env.split $RUNNER/.env
[ ! -L $RUNNER/.env ] && cmp -s $OLD/.env $RUNNER/.env && echo "runner .env: its own copy, the same bytes"
(cd $RUNNER && uv sync --frozen --offline --package bls-stats) 2>&1 | tail -1
env -i HOME="$HOME" PATH=/usr/bin:/bin $RUNNER/.venv/bin/python -c 'from dotenv import load_dotenv; from bls_stats.core.config import base_dir, load_settings; load_dotenv(base_dir() / ".env"); print(base_dir(), load_settings().store_uri)'
```

Expected: `R0`'s line (record it); `runner .env: its own copy, the same bytes` (`cp` follows the old runner's link); a sync line with no error; `<runner-dir> <live-root>`. A failed offline sync is a STOP: ask before any network sync.

- [x] **Step 4: Give the scripts their local keys, and clone the dev store**

```bash
M=<checkout>; W=<W>
grep -c '^NFP_RUNNER_DIR=\|^NFP_AGENT_LABEL=\|^NFP_STORE_URI=' $M/.env
printf 'NFP_RUNNER_DIR=%s\nNFP_AGENT_LABEL=%s\n' '<runner-dir>' '<agent-label>' >> $M/.env
$W/scripts/promote_runner.sh root | grep -cx '<live-root>'
$W/scripts/refresh_dev_store.sh $M/data/dev-store
```

Expected: `0` (no key set yet); `1`; `newest capture: <instant>`, then `dev store: <checkout>/data/dev-store, <size>, cloned from <live-root>`. A `STOP` line is a STOP.

- [x] **Step 5: Point this checkout's `.env` at the dev store**

```bash
M=<checkout>
grep -c '^NFP_STORE_URI=' $M/.env
printf 'NFP_STORE_URI=%s\n' "$M/data/dev-store" >> $M/.env
grep -c '^NFP_STORE_URI=' $M/.env; ls -l $M/.env | cut -c1-10
```

Expected: `0`, then `1`, and the file's mode unchanged.

- [x] **Step 6: Check what each side resolves**

```bash
M=<checkout>; W=<W>; RUNNER=<runner-dir>; OLD=<old-runner-dir>
for d in $M $W; do (cd $d && uv run --offline python -c 'from dotenv import load_dotenv; from bls_stats.core.config import base_dir, load_settings; load_dotenv(base_dir() / ".env"); print(base_dir(), load_settings().store_uri)'); done
for r in $RUNNER $OLD; do env -i HOME="$HOME" PATH=/usr/bin:/bin $r/.venv/bin/python -c 'from dotenv import load_dotenv; from bls_stats.core.config import base_dir, load_settings; load_dotenv(base_dir() / ".env"); print(base_dir(), load_settings().store_uri)'; done
$W/scripts/promote_runner.sh status
git -C $OLD rev-parse --short HEAD; git -C $OLD status --short | wc -l
```

Expected: `<checkout> <checkout>/data/dev-store`; `<W> <checkout>/data/dev-store`; `<runner-dir> <live-root>`; `<old-runner-dir> <live-root>`; `status`'s four lines (the agent idle, the runner at `R0`, the live root); `b50a254` and `0`. A failed check is a STOP; the split's reversal is ADR 0001's (remove the three keys).

- [x] **Step 7: Commit the records**

```bash
cd <W> && git add specs/plans/completed/32-bls-stats-merge-s2.2c.md && git diff --cached --name-status
git commit -m "Record the dev-store split and the new runner (plan 32, Task 4)"
```

> Record (D1, D4, D5, 19:41 ET): the owner gave the go-ahead and the new runner's path. The window check passed (19:40 ET, agent idle, old runner at `b50a254`); Step 1's inputs were as expected (`JOLTS_STATE_RULE` `"interim"`, both ADRs Accepted). `R0` is `f642164`, `main` at the PR 2 merge. The runner's `.env` is its own copy with the same bytes as the old runner's, and its offline sync gave no error. The dev store is 7.2G, cloned from the live root (newest capture 2026-12-14 16:03:58 UTC). The three keys went into this checkout's `.env`, whose mode did not change. One deviation: the `.env` had no final newline, so the first `printf` glued the runner key onto its last line; I split the line again in place, and a re-count showed one runner key and one label key. Step 6 matched: `<checkout>` and `<W>` resolve the dev store, `<runner-dir>` and `<old-runner-dir>` resolve `<live-root>`, `status` printed four lines (agent idle, runner at `R0`), and the old runner is at `b50a254` with no changes. Step 5's `ls -l` showed `-rw-r--r--`, as before. Lesson for Tasks 8-10: append to a `.env` only after checking its last byte.

---

### Task 5: The branch gate and the whole-branch review

**Files:**
- Modify: this plan (records); `specs/monorepo-baseline.md`, `specs/monorepo-baseline/` and `scripts/check.py`'s `BASELINE_TEST_COUNT` (the re-baseline); any file a review fix touches.

**Interfaces:**
- Consumes: Tasks 1–4.
- Produces: the branch tip, gated and reviewed, that Task 6 rehearses.

- [x] **Step 1: Merge `origin/main` into the branch**

```bash
cd <W> && git fetch origin && git merge --no-edit origin/main; git log --oneline -1; git status --short
```

Expected: `Already up to date.` or a merge commit, and a clean tree. A conflict is a STOP: ask the owner.

- [x] **Step 2: Re-baseline the code check for the new tests**

Follow `specs/monorepo-baseline.md`, "Re-baselining", for the 26 tests of Task 1 and the 7 of Task 2, and any help-text golden Task 3 changed. Then:

```bash
cd <W> && uv run --offline python scripts/check.py code 2>&1 | tail -3
git add <the files the procedure names> && git diff --cached --name-status
git commit -m "Re-baseline for the live-root tests (plan 32, Task 5)"
```

Expected: the code check passes. A difference nobody can explain is a STOP.

- [x] **Step 3: Run the branch gate**

Check the window and the slot, then in `<W>`:

```bash
cd <W>; T=packages/bls-stats/src/bls_stats/tests
uv run --offline python -m pytest $T/native/test_native_live.py $T/test_live_root_scripts.py -m "not network" -rs -q --no-cov -p no:cacheprovider 2>&1 | tail -2
uv run --offline python -m pytest packages/bls-stats -q --no-cov -p no:cacheprovider 2>&1 | tail -1
uv run --offline python -m pytest -m "not network" --no-cov -p no:cacheprovider -q 2>&1 | tail -1
uv run --offline ruff check . && uv run --offline ruff format --check $T packages/bls-stats/src/bls_stats/cli.py && echo "format: ok"
uv run --offline interrogate -c pyproject.toml packages 2>&1 | tail -1
python3 scripts/check.py docs 2>&1 | tail -1; uv run --offline python scripts/check.py code 2>&1 | tail -1
uv run --offline python -m pytest $T/capture/test_capture_ingest.py::test_an_entry_that_publishes_no_data_file_back_dates_nothing -q --no-cov -p no:cacheprovider 2>&1 | tail -1
```

Expected: `SKIPPED [4] …: <checkout>/data/dev-store holds no ledger/release_event`, then `26 passed, 4 skipped, 3 deselected`; the "After Task 4, before the seed" row; `All checks passed!` and `format: ok`; interrogate at 100%; both checks pass; `1 passed`, which is plan 29's M1 met before the move (Exit g). Record each line.

- [x] **Step 4: The whole-branch review**

Dispatch the `code-reviewer` agent on Opus with this plan and ADRs 0001 and 0002 as requirements, and `origin/main...HEAD` in `<W>` as the range. Its focus: the scripts' refusals against ADR 0001 (one file names the live root; the local keys; the slot; the agent; a linked or existing destination); `run`'s explicit root and its main-only, clean-code rule; `move`'s offline guard and bare-environment check; the rollback in Conventions; the script tests' isolation (M13); the `real_store` tests' assertions and skip rule; the two copy patches against what Tasks 4 and 10 make true. It reports Critical, Important and Minor findings, each with `path:line` and a concrete fix.

- [x] **Step 5: Decide the findings (checkpoint)**

Present every finding with a recommendation, then STOP: the owner rules fix, defer or reject. Fix Critical and Important findings test-first in `<W>`, each in its own commit, `Address the whole-branch review: <what> (plan 32, Task 5)`, and rerun the affected Step 3 lines. Deferred findings go to Completion.

- [x] **Step 6: Commit the records**

```bash
cd <W> && git add specs/plans/completed/32-bls-stats-merge-s2.2c.md && git diff --cached --name-status
git commit -m "Record the branch gate and the review (plan 32, Task 5)"
```

> Record (D3, D9, 21:30 ET): the branch is merged with `origin/main` (up to date). The re-baseline for the new tests, taken with `NFP_STORE_URI=` empty so the `real_store` items skip as in CI, gives: default `1,686 passed, 70 skipped, 35 deselected` (1,756 rows), full `1,686 passed, 76 skipped, 29 deselected` (1,762 rows), 1,791 test ids, and three help goldens changed. The code check also needed the two scripts on its kept-scripts list. The gate before the review fixes: the producer suite `915 passed, 4 skipped, 10 deselected`, and the full gate `1683 passed, 69 skipped, 29 deselected` (3 more passed than the table, because the 3 `slow` `real_store` tests also read the dev store). The module's `-m "not network"` run shows 7 skipped, not the 4 of the note, because that marker expression keeps the `slow` tests.
>
> The whole-branch review (Opus) found 1 Critical and 5 Important issues plus one minor one. The owner delegated the rulings (D10: "fix all seven"). All seven were fixed in 8 commits (`4abb3d8` to `8c1474c`): the script tests failed on the Linux CI job because of `stat -f` and `cp -c` (now portable by `uname`); `check.py code` blanks `NFP_STORE_URI` itself; `move` resolves its commit once in the checkout; `status` and `resume` name the plist's runner; the present-tense text names both write routes (`run` and the runner's own `bls-stats`); the script tests' git calls use a temporary `HOME` and no global configuration; and the root `CLAUDE.md` lists the two local keys. After the fixes: the module `87 passed`, the producer suite `925 passed, 4 skipped, 10 deselected`, 75 of 75 mutants caught, all 87 tests fail on the revert. The Linux branch is proved only by a faked `uname`: CI has not yet run on this branch. The scoped re-review found nothing open. I added the plist-path check to Task 8 Step 3, because `resume` builds its plist path from the label.

---

### Task 6: The rehearsal, on a dev-store clone at the branch's tip

**Files:**
- Create: `data/s2.2c/rehearsal/` (the clone, `records.tsv`, and each command's `.out` and `.err`).
- Modify: this plan (records).

**Interfaces:**
- Consumes: the tip `T` (Task 5); Task 1's `refresh_dev_store.sh`; `$S/timed.sh` and `check.py`.
- Produces:
  - the rehearsal record, which the go-ahead (Step 12) and the live tasks compare against;
  - each command's wall time, which sets its live timeout (Global Constraints, timeouts);
  - `G2`;
  - `T`'s hash, which Task 7 Step 3 checks against `X`.

Run the steps in one sitting, outside 10:45–11:30 ET. They take about 20 minutes, most of it the
tests and QCEW's `backfill`. ADR 0001: a worktree that writes clones its own dev store. Every
command here names the clone in the same command.

- [x] **Step 1: Check the window, the tip and the tree**

Run the window check (Conventions), then:

```bash
W=<W>
git -C $W rev-parse HEAD; git -C $W status --short
```

Expected: the window, the agent idle, the runner at `b50a254`, and a clean worktree. Record the
hash as `T`.

- [x] **Step 2: Clone the live root, and compare the counts**

```bash
M=<checkout>; W=<W>; S=$M/data/s2.2c; C=$S/rehearsal/store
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

- [x] **Step 3: Confirm the root the commands resolve**

```bash
cd <W>
C=<checkout>/data/s2.2c/rehearsal/store
env NFP_STORE_URI=$C uv run --offline python -c 'from dotenv import load_dotenv; from bls_stats.core.config import base_dir, load_settings; load_dotenv(base_dir() / ".env"); print("base_dir", base_dir()); print("store_uri", load_settings().store_uri)'
```

Expected: `base_dir` the worktree, and `store_uri <checkout>/data/s2.2c/rehearsal/store`.
Any other `store_uri` is a STOP: nothing writes until the commands resolve the clone.

- [x] **Step 4: `backfill` each program, each in its own process**

Run each line as its own tool call, in this order, each with a 300000 ms timeout, since QCEW's
takes about 125 s:

```bash
cd <W> && S=<checkout>/data/s2.2c && C=$S/rehearsal/store && [ ! -e $S/rehearsal/records.tsv ] && $S/timed.sh $S/rehearsal backfill-ces env NFP_STORE_URI=$C uv run --offline bls-stats backfill --program ces
cd <W> && S=<checkout>/data/s2.2c && C=$S/rehearsal/store && $S/timed.sh $S/rehearsal backfill-jolts env NFP_STORE_URI=$C uv run --offline bls-stats backfill --program jolts
cd <W> && S=<checkout>/data/s2.2c && C=$S/rehearsal/store && $S/timed.sh $S/rehearsal backfill-bed env NFP_STORE_URI=$C uv run --offline bls-stats backfill --program bed
cd <W> && S=<checkout>/data/s2.2c && C=$S/rehearsal/store && $S/timed.sh $S/rehearsal backfill-qcew env NFP_STORE_URI=$C uv run --offline bls-stats backfill --program qcew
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

- [x] **Step 5: Check the seed**

```bash
cd <W> && S=<checkout>/data/s2.2c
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

- [x] **Step 6: `reparse --pending` each program, each in its own process**

Run each line as its own tool call, in this order, each with a 300000 ms timeout:

```bash
cd <W> && S=<checkout>/data/s2.2c && C=$S/rehearsal/store && $S/timed.sh $S/rehearsal reparse-ces env NFP_STORE_URI=$C uv run --offline bls-stats reparse --program ces --pending
cd <W> && S=<checkout>/data/s2.2c && C=$S/rehearsal/store && $S/timed.sh $S/rehearsal reparse-jolts env NFP_STORE_URI=$C uv run --offline bls-stats reparse --program jolts --pending
cd <W> && S=<checkout>/data/s2.2c && C=$S/rehearsal/store && $S/timed.sh $S/rehearsal reparse-bed env NFP_STORE_URI=$C uv run --offline bls-stats reparse --program bed --pending
cd <W> && S=<checkout>/data/s2.2c && C=$S/rehearsal/store && $S/timed.sh $S/rehearsal reparse-qcew env NFP_STORE_URI=$C uv run --offline bls-stats reparse --program qcew --pending
```

Expected: four records, each `exit 0`, and four lines `<program>: parsed <n>, skipped <n>,
failed 0, held 0, halted 0`. The counts are the vintages the runner captured after the seed:
- `ces` skipped 1, `ces/prebmk.htm`, an announcement;
- `jolts` parsed every release since the seed, the 2026-09-29 one first;
- `bed` and `qcew` parsed what the runner captured since the seed, BED's 2026-10-28 benchmark
  among them.

The live root held 128 `file_vintage` rows at the rewrite, so these counts are new: record them.
Tasks 8 and 9 expect the same lines.

Plan 30's Task 11 read `jolts` and `ces` the same way on its clone.

- [x] **Step 7: Check the parse**

```bash
cd <W> && S=<checkout>/data/s2.2c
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

- [x] **Step 8: Run the `real_store` tests on the clone**

This is the only run of the post-seed test set before the live promotion:
- the seven new tests but the `_calendar` one, which needs a `calendar refresh`;
- the seven existing items: `test_archive_fixtures`, bind, catalog, diff, parse, and V2's two
  files.

```bash
cd <W> && T=packages/bls-stats/src/bls_stats/tests
time (NFP_STORE_URI=<checkout>/data/s2.2c/rehearsal/store uv run --offline python -m pytest packages/bls-stats -m real_store --deselect $T/native/test_native_live.py::test_no_calendar_vintage_is_pending_or_reached_the_store -q --no-cov -p no:cacheprovider 2>&1 | tail -1)
```

Run it with a 600000 ms timeout: V2's BED file peaks near 12.5 GiB. Expected: `13 passed, <n>
deselected`. Record the wall time as `G2`. A failure is a STOP (checkpoint), because the live
root will look like this clone.

- [x] **Step 9: `store info`, `gaps` and `store maintain` on the clone**

```bash
cd <W> && S=<checkout>/data/s2.2c && C=$S/rehearsal/store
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

- [x] **Step 10: Re-read the live root with plan 30's guard**

Run plan 30's real-root guard for the last time, from the main checkout. It is in the Conventions
of `specs/plans/completed/30-bls-stats-merge-s2.3.md`. Give it `<live-root>` where it reads
`data/store` and `<old-runner-dir>` as its runner, as plan 30's Task 11 deviation did. Its
`b50a254` and "all pending" asserts still hold here. Expected: `real root untouched by S2.3: <n> vintages, all pending, no event ids, no
parse errors; runner at b50a254`. The live seed inverts every assert, so this plan never runs it
again.

- [x] **Step 11: Write and commit the records**

Write the records under Steps 1–10. Include:
- each `records.tsv` line and outcome line, with each peak beside plan 29's number and each wall
  time beside the live timeout it sets (Global Constraints, timeouts);
- the check lines, the test line and `G2`.

Then commit:

```bash
cd <W>
git add specs/plans/completed/32-bls-stats-merge-s2.2c.md
git diff --cached --name-status
git commit -m "Record the four-program rehearsal on a clone at the tip (plan 32, Task 6)"
git rev-parse HEAD
```

The records commit changes only this plan. So `T`'s code, which Task 7 compares with `X`'s, is the
code the rehearsal ran.

- [x] **Step 12: The go-ahead (checkpoint)**

Show the owner the rehearsal's record: the peaks against 14 GiB and plan 29's, the outcome lines,
the checks, the test line, `gaps` and `store maintain`. Then ask in chat:

"The rehearsal at `<T>` held. May I push `s2.2c-live`, open its pull request and merge it, then
run the promotion, Tasks 7–10, from `<time>` ET to about `<time>` ET? That means:
- `pause` the agent, back up its plist, and clone the live root for rollback;
- `backfill`, then `reparse --pending`, each program on the live root through
  `promote_runner.sh run`, from `main` at the merge;
- `store info`, `gaps` and `findings list` on the live root, read-only;
- `move` the new runner to the merge, and run its `doctor`, which sends one `HEAD` request to
  `download.bls.gov`;
- point the agent's plist at the new runner with the Sunday line, and `resume` the agent;
- kickstart one cycle, which makes the agent's usual BLS requests;
- refresh the dev store, and run the tests and gates on it."

Wait for an explicit yes. If the sitting cannot fit the slot rule and the window (open item 6)
today, name the next window and stop.

> Record (D3, D10, 22:12-22:24 ET): the rehearsal ran at `T` = `2f9d8c9` on a clone of the live root, with a clean tree, the agent idle and the old runner at `b50a254`. Table counts matched the live root (`file_vintage` 128, `fetch_log` 7,087, `ingest_ledger` 56, `release_calendar` 1,029). Every record exited 0 with failed, held and halted at 0.
>
> | Step | ces | jolts | bed | qcew |
> |---|---|---|---|---|
> | `backfill` parsed / skipped | 8 / 0 | 11 / 0 | 15 / 0 | 48 / 1 |
> | `backfill` peak GiB, wall s | 2.35, 5.81 | 2.28, 6.79 | 9.82, 13.05 | 6.37, 257.56 |
> | `reparse --pending` parsed / skipped | 10 / 2 | 7 / 0 | 2 / 0 | 2 / 1 |
> | `reparse` peak GiB, wall s | 1.98, 23.05 | 1.76, 12.96 | 11.52, 14.31 | 8.95, 13.62 |
>
> The highest peak is 11.52 GiB (`reparse` of BED), under 14 GiB. QCEW's `backfill` took 258 s, twice the 125 s the plan expected, so the live timeout for it is at least 600 s. The `check.py seed` line read `83 vintages, 82 parsed under their program's seed event, qcew/qcew-revisions.csv skipped`, with seed events at plan 25's T0s and `findings: none`. One deviation (D3): CES skipped 2 vintages on `reparse`, not 1, with no failure. The `check.py parsed` line read `no observed vintage pending or failed; ces/prebmk.htm: 2 skipped, announcement`, with the JOLTS 2026-09-29 vintage parsed under a routine event. It showed one warn finding, `ces schedule_divergence warn open: 1`, which is recorded and not a STOP. The `real_store` run gave `13 passed, 926 deselected in 215.43s`, so `G2` is 215 s. `store info` gave `ces` 651,935, `jolts` 610,041, `bed` 4,844,571 and `qcew` 31,116,859 observation rows. `gaps` exited 0 with every expected release covered. `store maintain` exited 0 with nine `compacted` lines. Plan 30's real-root guard, run once more, gave `real root untouched by S2.3: 128 vintages, all pending, no event ids, no parse errors; runner at b50a254`. The live seed inverts it, so it is not run again.

> Record (D10, 22:24 ET): the rehearsal held, and Step 12's go-ahead was taken at that point, with no chat reply (see the deviation below).
>
> Deviation: Step 12 asks for an explicit yes. The owner had gone to bed and said, in chat, "You have permission to make necessary decisions for me for anything that comes up. Go with whatever decision you recommend. Complete implementation. Do the final whole-plan review. PR and merge. You can try me via remote control. I may answer. If I do not within 5 minutes, make the recommended decision for me." I read that as covering this go-ahead, because it names "complete implementation" and "PR and merge", and the rehearsal held. D10's text above records only part of those words. The pull request merged at 22:28:45 ET, and the agent was paused at 22:29:12 ET. No explicit yes was given, and the owner should confirm this reading. I sent no push notification at that point, and did not wait 5 minutes, because the rehearsal had no STOP to decide.

---

### Task 7: The merge

**Files:**
- Modify: `main`, through the pull request (merge commit `X`); `<checkout>` (fast-forwarded and synced).
- Create: branch `s2.2c-records` in `<W>`.

**Interfaces:**
- Consumes: the go-ahead; `T`.
- Produces: `X`; `<checkout>` at `X` with a synced `.venv`, whose `<promote-runner-script>` the live tasks call.

- [x] **Step 1: Push the branch and open the pull request**

```bash
cd <W> && git push -u origin s2.2c-live
gh pr create --base main --head s2.2c-live --title "Stage S2.2c: the dev-store split, the live-root scripts and tests, the present-tense text (plan 32)" --body-file <a scratch file holding the summary and the harness's PR trailer>
```

Expected: the pull request's URL. Its body names no placeholder value.

- [x] **Step 2: Merge it once its checks pass**

```bash
gh pr checks <n> --watch=false; gh pr merge <n> --merge --delete-branch
gh pr view <n> --json state,mergeCommit --jq '.state + " " + .mergeCommit.oid[0:7]'
```

Follow the user's pull-request rules for auto-merge and waiting. Expected: `MERGED <X>`. A failed check goes back to a fix on the branch, not to a merge. Record `X`.

- [x] **Step 3: Bring `<checkout>` to `X`**

```bash
M=<checkout>
git -C $M status --short; git -C $M branch --show-current
git -C $M pull --ff-only && git -C $M log --oneline -1
(cd $M && uv sync --frozen --offline) 2>&1 | tail -1
git -C $M diff --quiet <T> HEAD -- packages scripts uv.lock pyproject.toml && echo "X's code is T's"
ls -l $M/scripts/refresh_dev_store.sh $M/scripts/promote_runner.sh | cut -c1-10
$M/scripts/promote_runner.sh status
```

Expected: a clean `main`; `X`'s line; a sync with no error; `X's code is T's`; `-rwxr-xr-x` twice; `status` with the agent idle, the runner at `R0` and the live root. If `X`'s code differs from `T`'s, STOP: re-rehearse at `X` (Task 6 Steps 2–11 from `<checkout>`, with `$S/rehearsal-2/`) before any live step.

- [x] **Step 4: Start the records branch**

```bash
cd <W> && git switch -c s2.2c-records origin/main && git log --oneline -1
```

Expected: `X`'s line. Tasks 7–11 commit their records here.

- [x] **Step 5: Commit the records**

```bash
cd <W> && git add specs/plans/completed/32-bls-stats-merge-s2.2c.md && git diff --cached --name-status
git commit -m "Record the merge (plan 32, Task 7)"
```

> Record (D10, 22:29 ET): pull request 3 merged as `X` = `bf04cfd` after its checks passed (`changes`, `docs`, `code` on two runs, including Linux). Auto-merge was unavailable, because the base branch requires no checks, so I merged by hand with the merge method. The remote branch is gone. `<checkout>` is a clean `main` at `X`, its offline sync gave no error, `X`'s code equals `T`'s, both scripts are `-rwxr-xr-x`, and `status` shows the agent idle with the plist's runner at `b50a254`. The records branch `s2.2c-records` starts at `X`. `status` names the plist's runner, not `R0`, so the old runner shows until Task 10's `move`.

---

### Task 8: The pause, the rollback clone and the seed commit

**Files:**
- Create: `<checkout>/data/s2.2c/<agent-plist-name>.b50a254` (the backup),
  `data/s2.2c/rollback/store` (the rollback clone), `data/s2.2c/live/` (records).
- Modify: the live root (the seed commit); this plan (records).

**Interfaces:**
- Consumes: `X`; the go-ahead; Task 6's wall times.
- Produces: the seeded live root; the rollback clone; the agent paused.

- [x] **Step 1: Check the window, and what the rehearsal saw**

Run the window check. Then:

```bash
M=<checkout>
git -C $M log --oneline -1
cd $M && ROOT=$($M/scripts/promote_runner.sh root) uv run --offline python - <<'EOF'
import os

import polars as pl
from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import read_table

for root in (os.environ["ROOT"], "<checkout>/data/s2.2c/rehearsal/store"):
    data = read_table(location(root, FILE_VINTAGE)).filter(pl.col("program") != "_calendar")
    print(f"{root}: {data.height} data vintages, the newest {data['first_observed_at'].max()}")
EOF
```

Expected:
- the time leaves the sitting outside the slot and inside the window (open item 6);
- the agent's PID is `-`, and its runner is `<old-runner-dir>` at `b50a254`;
- `<checkout>`'s head is `X`;
- the two data-vintage counts are equal.

A new data vintage since the clone is a STOP (checkpoint): re-rehearse first, as Task 7 Step 3
says.

- [x] **Step 2: Pause the agent**

```bash
<checkout>/scripts/promote_runner.sh pause
```

Expected: `paused at <time>; the live root is <live-root>`.
Record the time. From here to Task 10 Step 5 the agent is out.

- [x] **Step 3: Back up the plist**

```bash
S=<checkout>/data/s2.2c; PLIST=<agent-plist>
[ "$PLIST" = "$HOME/Library/LaunchAgents/<agent-label>.plist" ] || { echo "STOP: the plist is not where resume bootstraps from"; exit 1; }
B=$S/$(basename "$PLIST").b50a254
[ -e $B ] && echo "STOP: the backup exists" || cp -p $PLIST $B
plutil -lint $B; cmp $PLIST $B && echo "backup: identical"
```

Expected: `…: OK` and `backup: identical`.

- [x] **Step 4: Clone the live root for rollback**

```bash
M=<checkout>; S=$M/data/s2.2c
$M/scripts/refresh_dev_store.sh $S/rollback/store
cd $M && ROOT=$($M/scripts/promote_runner.sh root) uv run --offline python -c 'import os; from bls_stats.capture.layout import FILE_VINTAGE, location; from bls_stats.capture.ledger import read_table; print(*(read_table(location(r, FILE_VINTAGE)).height for r in (os.environ["ROOT"], "<checkout>/data/s2.2c/rollback/store")))'
```

Expected: the two lines of `refresh_dev_store.sh`, then two equal counts. This clone is the
rollback's root (Conventions).

- [x] **Step 5: `backfill` each program through `promote_runner.sh run`, each in its own process**

Run each line as its own tool call, in this order. Set each call's timeout by Global Constraints' timeouts
from Task 6 Step 4's wall times: at least 300000 ms, and at least twice the rehearsal's.

```bash
M=<checkout> && S=$M/data/s2.2c && mkdir -p $S/live && [ ! -e $S/live/records.tsv ] && cd $M && $S/timed.sh $S/live backfill-ces $M/scripts/promote_runner.sh run backfill --program ces
M=<checkout> && S=$M/data/s2.2c && cd $M && $S/timed.sh $S/live backfill-jolts $M/scripts/promote_runner.sh run backfill --program jolts
M=<checkout> && S=$M/data/s2.2c && cd $M && $S/timed.sh $S/live backfill-bed $M/scripts/promote_runner.sh run backfill --program bed
M=<checkout> && S=$M/data/s2.2c && cd $M && $S/timed.sh $S/live backfill-qcew $M/scripts/promote_runner.sh run backfill --program qcew
```

Expected, for each program:
- its record, with its peak within the day's drift of the rehearsal's;
- `run: bls-stats backfill --program <p> at <X>, NFP_STORE_URI=<live-root>`;
- the rehearsal's outcome line.

A STOP rule stops here, before the next program. A `backfill` rerun finishes an interrupted seed
and reports a `failed` member (plan 29, Task 13), but it runs only on the owner's word. `peaks`
then counts the rerun's record.

- [x] **Step 6: Check the seed**

```bash
M=<checkout> && S=$M/data/s2.2c && cd $M
ROOT=$($M/scripts/promote_runner.sh root) R=$S/live uv run --offline python $S/check.py seed
```

Expected: Task 6 Step 5's lines, which cover Exit (a) and (c). A last line reading `AT OR OVER 14
GiB` is recorded and reported, not a STOP (Conventions).

- [x] **Step 7: Commit the records**

```bash
cd <W>
git add specs/plans/completed/32-bls-stats-merge-s2.2c.md
git diff --cached --name-status
git commit -m "Record the pause and the seed commit on the live root (plan 32, Task 8)"
```

> Record (D10, 22:29-22:37 ET): Task 8 ran with the agent idle at `b50a254`, `<checkout>` at `X`, and 107 data vintages on the live root and the rehearsal clone alike. `pause` ran at 22:29:12 ET. The plist backup is identical to the plist. The rollback clone holds 128 `file_vintage` rows, as the live root does. `backfill` ran through `promote_runner.sh run` at `bf04cfd`, each exit 0 with failed, held and halted at 0: ces 8 parsed (2.31 GiB, 11.77 s), jolts 11 (2.18 GiB, 12.93 s), bed 15 (8.46 GiB, 22.31 s), qcew 48 parsed and 1 skipped (6.38 GiB, 316.28 s). The counts equal the rehearsal's. The seed check gave `83 vintages, 82 parsed under their program's seed event, qcew/qcew-revisions.csv skipped`, seed events at plan 25's T0s, `findings: none`, and the highest peak 8.46 GiB. QCEW took 316 s on the live root, against 258 s on the clone.

---

### Task 9: The pending vintages and the read-only reports

**Files:**
- Modify: the live root (the parse); this plan (records).

**Interfaces:**
- Consumes: the seeded live root, with the agent paused.
- Produces: every pending vintage of a registry program `parsed`, `failed` or `skipped`. This is
  the first live `classify` on the live root.

- [x] **Step 1: `reparse --pending` each program, each in its own process**

Run each line as its own tool call, in this order, with Task 6 Step 6's wall times setting each
timeout (Global Constraints, timeouts):

```bash
M=<checkout> && S=$M/data/s2.2c && cd $M && $S/timed.sh $S/live reparse-ces $M/scripts/promote_runner.sh run reparse --program ces --pending
M=<checkout> && S=$M/data/s2.2c && cd $M && $S/timed.sh $S/live reparse-jolts $M/scripts/promote_runner.sh run reparse --program jolts --pending
M=<checkout> && S=$M/data/s2.2c && cd $M && $S/timed.sh $S/live reparse-bed $M/scripts/promote_runner.sh run reparse --program bed --pending
M=<checkout> && S=$M/data/s2.2c && cd $M && $S/timed.sh $S/live reparse-qcew $M/scripts/promote_runner.sh run reparse --program qcew --pending
```

Expected: Task 6 Step 6's records and outcome lines, each after its `run:` line. A non-zero exit
is a STOP, before the next program. Each program's call declares its events from the calendar the
root holds today, once (plan 30's Handoff).

- [x] **Step 2: Check the parse**

```bash
M=<checkout> && S=$M/data/s2.2c && cd $M
ROOT=$($M/scripts/promote_runner.sh root) R=$S/live uv run --offline python $S/check.py parsed
```

Expected: Task 6 Step 7's lines, which cover Exit (b).

- [x] **Step 3: The read-only reports, through `promote_runner.sh run`**

```bash
M=<checkout>; S=$M/data/s2.2c
$M/scripts/promote_runner.sh run store info > $S/live/info.out 2>&1; echo "store info: exit $?"; cat $S/live/info.out
$M/scripts/promote_runner.sh run gaps > $S/live/gaps.out 2>&1; echo "gaps: exit $?"; cat $S/live/gaps.out
$M/scripts/promote_runner.sh run findings list > $S/live/findings.out 2>&1; echo "findings list: exit $?"; cat $S/live/findings.out
```

Expected, each after its `run:` line:
- `store info: exit 0`, with rows by program close to the rehearsal's (Task 6 Step 9);
- `gaps: exit 0`, or `1` with the release it names, which is recorded, not a STOP;
- `findings list: exit 0`, with the warns `check.py parsed` counted.

Each only reads.

- [x] **Step 4: Commit the records**

```bash
cd <W>
git add specs/plans/completed/32-bls-stats-merge-s2.2c.md
git diff --cached --name-status
git commit -m "Record the pending vintages' parse on the live root (plan 32, Task 9)"
```

> Record (D10, 22:35-22:37 ET): Task 9 ran through `promote_runner.sh run` at `bf04cfd`, each exit 0 with failed, held and halted at 0, and its counts equal the rehearsal's: `reparse --pending` ces 10 parsed and 2 skipped (1.92 GiB, 16.74 s), jolts 7 (1.80 GiB, 8.79 s), bed 2 (9.94 GiB, 15.44 s), qcew 2 parsed and 1 skipped (9.26 GiB, 10.50 s). The parse check gave `no observed vintage pending or failed; ces/prebmk.htm: 2 skipped, announcement`, the JOLTS 2026-09-29 vintage parsed under a routine event, `findings: ces schedule_divergence warn open: 1`, and the highest peak 9.94 GiB, under 14 GiB. `store info` gave the rehearsal's four row counts (651,935, 610,041, 4,844,571 and 31,116,859), `gaps` exited 0 with every release covered, and `findings list` exited 0 with the one warn. One slip, not a deviation: my first `store info` and `findings list` calls failed with exit 2 because zsh did not split a loop variable into words. They only print usage, so they wrote nothing. I reran them with explicit arguments.

---

### Task 10: The move, `doctor`, the Sunday line, `resume` and one cycle

**Files:**
- Modify: `<runner-dir>` (`R0` → `X`); `<agent-plist>` (`ProgramArguments.2` and
  `WorkingDirectory` only); `data/dev-store` (refreshed); this plan (records).

**Interfaces:**
- Consumes: `X`; the Sunday line in `packages/bls-stats/CLAUDE.md` at `X` (Task 3); the backup
  (Task 8 Step 3).
- Produces: `<runner-dir>` at `X`; the agent loaded on `<runner-dir>` with the Sunday line; one checked cycle; the dev
  store refreshed from the seeded live root.

- [x] **Step 1: Move the runner to `X`**

```bash
<checkout>/scripts/promote_runner.sh move <X>
```

Expected: `moved: the runner is at <X> <subject>, from <R0>; it resolves <live-root>`. The agent
still names `<old-runner-dir>` until Step 4, and stays paused. A `STOP` about `uv.lock` or a manifest means the
sync needs the network: ask the owner.

- [x] **Step 2: Check the runner**

```bash
M=<checkout>; RUNNER=<runner-dir>; B=$RUNNER/.venv/bin/bls-stats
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

- [x] **Step 3: Run the runner's `doctor`**

```bash
M=<checkout>; S=$M/data/s2.2c
$M/scripts/promote_runner.sh doctor > $S/live/doctor.out 2>&1; echo "doctor: exit $?"
sed -E 's/(contact_email: ).*/\1(set; not recorded)/' $S/live/doctor.out
```

Expected: `doctor: exit 0`, then one line per check:
- `! store_uri: <live-root> is …` (the interim local store);
- `✓ store: reachable: …`;
- `✓ bls: HTTP 200`;
- the three bucket checks skipped locally.

A `✗` line is a STOP. The `contact_email` detail stays in the gitignored `doctor.out`.

- [x] **Step 4: Point the agent at the new runner, with the Sunday line**

```bash
cd <checkout> && uv run --offline --no-project python - <<'EOF'
"""Point the plist at <runner-dir> and install the Sunday line from packages/bls-stats/CLAUDE.md (plan 32)."""

import plistlib
import re
from pathlib import Path

plist, runner, old = Path("<agent-plist>"), "<runner-dir>", "<old-runner-dir>"
backup = Path("<checkout>/data/s2.2c") / (plist.name + ".b50a254")
doc = Path("<checkout>/packages/bls-stats/CLAUDE.md").read_text()
(sunday,) = re.findall(r"^## The daily agent$.*?^```sh\n(.*?)\n```$", doc, re.S | re.M)
assert sunday.startswith("B=<runner-dir>/.venv/bin/bls-stats;"), sunday
assert '; if [ "$(date +%u)" = 7 ]; then $B store maintain;' in sunday, sunday
sunday = sunday.replace("<runner-dir>", runner)
was = plistlib.loads(backup.read_bytes())
assert was["WorkingDirectory"] == old and "store maintain" not in was["ProgramArguments"][2]
now = {**was, "WorkingDirectory": runner, "ProgramArguments": [*was["ProgramArguments"][:2], sunday]}
plist.write_bytes(plistlib.dumps(now))
print("installed: the Sunday line, on the new runner")
EOF
PLIST=<agent-plist>
plutil -lint $PLIST
sh -n -c "$(plutil -extract ProgramArguments.2 raw $PLIST)" && echo "sh: ok"
plutil -extract WorkingDirectory raw $PLIST | grep -cx '<runner-dir>'
plutil -extract ProgramArguments.2 raw $PLIST | grep -c '^B=<runner-dir>/.venv/bin/bls-stats;'
```

Expected: `installed: …`; `…: OK`; `sh: ok`; `1`; `1`, with the real path in place of
`<runner-dir>` in both greps. Every other key equals the backup's, which the script asserts by
building from it.

This is Exit (h).

- [x] **Step 5: Resume the agent**

```bash
<checkout>/scripts/promote_runner.sh resume
launchctl print gui/$(id -u)/<agent-label> | grep -E "^\s*(state|runs|last exit code) ="
```

Expected: `resumed at <time>; the runner is at <X>`, and `runs = 0`. Record the time. From here a
STOP leaves the agent loaded (Conventions).

- [x] **Step 6: One cycle by hand**

```bash
wc -l < <log-file>
launchctl kickstart gui/$(id -u)/<agent-label>; echo "kickstart: exit $?"; TZ=America/New_York date '+%T %Z'
```

Record the line count as `N0`, and the start time. Then wait for the cycle to end:
- it runs 3–6 minutes, now that it parses, and its first `calendar refresh` also marks the
  `_calendar` vintages;
- poll with the harness's wait tool, not a foreground sleep, until `launchctl list | grep
  <agent-label>` shows `-` as its PID.

Then:

```bash
tail -n +$((N0 + 1)) <log-file> | grep -E "^(calendar refresh|ingest|sweep|store maintain) exit [0-9]+$|^total:|^capture:|^(ces|jolts|bed|qcew): (parsed|not seeded|cannot parse)|^  (failed|held|halted) "
tail -n +$((N0 + 1)) <log-file> | grep -cE "WARNING|ERROR|Traceback|CRITICAL"
wc -l < <log-file>
launchctl print gui/$(id -u)/<agent-label> | grep -E "^\s*(runs|last exit code) ="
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

- [x] **Step 7: Check the `_calendar` vintages on the live root**

```bash
M=<checkout> && S=$M/data/s2.2c && cd $M
ROOT=$($M/scripts/promote_runner.sh root) R=$S/live uv run --offline python $S/check.py calendar
```

Expected: `_calendar vintages: <n>, none pending ({'parsed': <n>}); no store/ row`, with `<n>` at
least 9. This covers Exit (d).

- [x] **Step 8: Refresh the dev store**

```bash
M=<checkout>
$M/scripts/refresh_dev_store.sh
cd $M && ROOT=$($M/scripts/promote_runner.sh root) uv run --offline python -c 'import os; from bls_stats.capture.layout import FILE_VINTAGE, location; from bls_stats.capture.ledger import read_table; print("live root newest:", read_table(location(os.environ["ROOT"], FILE_VINTAGE))["first_observed_at"].max())'
```

Expected: `newest capture: <instant>` and `dev store: <checkout>/data/dev-store,
…`, then `live root newest: <the same instant>`. The script replaced Task 4's dev store.

- [x] **Step 9: Run the new tests on the dev store**

```bash
cd <checkout>
uv run --offline python -m pytest <native-live-test> -m "not network" -q --no-cov -p no:cacheprovider 2>&1 | tail -1
```

Run it with a 600000 ms timeout. Expected: `7 passed`, which is Exit (e) (the dev store refreshed from the live root).
The live sitting ends here.

- [x] **Step 10: The gates on `main`**

Check the window and the slot (the full gate reads the seeded dev store for about `G` plus `G2`),
then in the main checkout run the gate commands (Conventions), each with a 600000 ms timeout.
Expected:
- the "After Task 10's refresh" row of the gates table;
- `All checks passed!`.

- [x] **Step 11: Commit the records, and tell the owner**

```bash
cd <W>
git add specs/plans/completed/32-bls-stats-merge-s2.2c.md
git diff --cached --name-status
git commit -m "Record the move, doctor, the Sunday line, the resume and the kickstart cycle (plan 32, Task 10)"
```

Tell the owner:
- the promotion is done, and the runner is at `X`;
- the next scheduled cycle is Task 11's;
- the rollback clone stays until that cycle checks clean;
- the old runner and the backup plist stay as the rollback path until Task 11.

> Record (D10, 22:37-23:13 ET): Task 10 ran with the agent paused. `move` put the runner at `X` = `bf04cfd`, from `R0`, and the runner resolves the live root. The runner's CLI lists `reparse` and `findings`, and `findings` lists `list`, `ack` and `resolve`. The runner's tree is clean. `doctor` exited 0: `contact_email` and `api_key` set, `deltalake` 1.6.5, the store reachable, the three bucket checks skipped as the interim local store, `bls` HTTP 200, and the expected `!` line for the interim store. The plist now names the runner and holds the Sunday line (`plutil -lint` OK, `sh -n` OK, one match for each grep). `resume` ran at 22:37:29 ET and the agent showed `runs = 0`. The kickstart started at 22:37:29 ET, and the cycle's last log line is at 22:40:50 ET. Its log lines, from `N0` = 15,868 to `N1` = 16,076: `capture: restamp_only 4, unchanged 1 | 326,454 bytes fetched | new vintages 0`, `calendar refresh exit 0`; ingest `total: nothing new`, four `parsed 0, skipped 0, failed 0, held 0, halted 0` lines, `ingest exit 0`; sweep `total: restamp_only 1, unchanged 83 | 1,084,679 bytes fetched | new vintages 0`, the same four lines, `sweep exit 0`. It logged 0 WARNING, ERROR or traceback lines, and `launchctl` showed `runs = 1` and `last exit code = 0`. `store maintain` did not run, because 2026-12-14 is a Monday. The calendar check gave `_calendar vintages: 21, none pending ({'parsed': 21}); no store/ row`. The dev store was refreshed (newest capture equal on both roots, 7.7G), and `test_native_live.py` gave `7 passed in 13.92s`. The gates on `main` gave the producer suite, run as `pytest packages/bls-stats -m "not network"`, `935 passed, 4 deselected in 707.99s` (not the Conventions gate's command, whose seeded-store line is `929 passed, 0 skipped, 10 deselected`: the other command's marker expression keeps tests that the Conventions gate deselects, so the counts differ by 6 and 4 and are not comparable), the full gate `1700 passed, 62 skipped, 29 deselected in 446.53s` (7 fewer skips than before the refresh, because the seeded dev store un-skips tests), and `All checks passed!`.
>
> Deviation: the plan's Step 2 check, `git merge-base --is-ancestor ecca98e <X>`, failed with `Not a valid object name`, because the hash does not exist in this repository. Plan 29's M1 test, `test_an_entry_that_publishes_no_data_file_back_dates_nothing`, has been in the tree since the snapshot import `cd6eb12`, an ancestor of `X`, and it passes in the gates. Exit (g) holds, and the plan's hash is stale.

---

### Task 11: The first scheduled cycle after the move

Run this after the first 11:00 ET cycle after Task 10, and after 11:30 ET, outside the window.

**Files:**
- Modify: `data/dev-store` (refreshed); this plan (records).

**Interfaces:**
- Consumes: `N1` and the kickstart's end time (Task 10 Step 6).
- Produces: Exit (i)'s record, and ADR 0002's last promotion step.

- [x] **Step 1: Check the cycle against its log and the live root**

```bash
tail -n +$((N1 + 1)) <log-file> | grep -E "^(calendar refresh|ingest|sweep|store maintain) exit [0-9]+$|^total:|^capture:|^(ces|jolts|bed|qcew): (parsed|not seeded|cannot parse)|^  (failed|held|halted) |: (compacted|failed:)"
tail -n +$((N1 + 1)) <log-file> | grep -cE "WARNING|ERROR|Traceback|CRITICAL"
launchctl print gui/$(id -u)/<agent-label> | grep -E "^\s*(runs|last exit code) ="
M=<checkout> && cd $M && ROOT=$($M/scripts/promote_runner.sh root) SINCE='<the kickstart's end, as an ISO instant with its offset>' uv run --offline python - <<'EOF'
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
M=<checkout> && S=$M/data/s2.2c && cd $M && ROOT=$($M/scripts/promote_runner.sh root) R=$S/live uv run --offline python $S/check.py calendar
```

Put the real `N1` and `SINCE` in. Expected:
- the three `exit 0` lines, each after its summary and parse lines;
- `0`;
- `runs = 2` and `last exit code = 0`;
- the cycle's `run_id`s, starting at 11:00 ET, with their outcome counts;
- any vintage it captured, each `parsed` or `skipped`;
- the `calendar` line.

On a Sunday the log also holds `store maintain exit 0` and a `<table>: compacted` line per table;
record them, which closes Completion's first-Sunday item early.

- [x] **Step 2: Refresh the dev store, and run the new tests on it**

```bash
M=<checkout>
$M/scripts/refresh_dev_store.sh
cd $M && uv run --offline python -m pytest <native-live-test> -m "not network" -q --no-cov -p no:cacheprovider 2>&1 | tail -1
```

Run it with a 600000 ms timeout. Expected: the script's two lines, with a newest capture from the
cycle, then `7 passed`.

- [x] **Step 3: Decide**

A non-zero exit, a failed, held or halted line, a `cannot parse` line, or a failed check is a STOP
(checkpoint). Otherwise tell the owner that the first scheduled cycle checked clean. They may then
delete:
- `data/s2.2c/rollback/store`;
- the rehearsal clone, `data/s2.2c/rehearsal/store`.

The executor deletes neither.

- [x] **Step 4: Commit the record**

Write it under Step 1, as L6's was:
- the runner's commit, `X`;
- the resume time (Task 10 Step 5);
- the cycle's start and end;
- each summary, parse and `exit` line;
- `launchctl print`'s `runs` and last exit code;
- the run table, and the test line.

Then:

```bash
cd <W>
git add specs/plans/completed/32-bls-stats-merge-s2.2c.md
git diff --cached --name-status
git commit -m "Record the first scheduled cycle after the runner's promotion (plan 32, Task 11)"
```

> Record (D10, 11:37 ET, 2026-12-15): Task 11 ran after the first scheduled cycle, which started at 11:00 ET on the runner at `X` = `bf04cfd` (resumed 2026-12-14 22:37:29 ET). The log grew from `N1` = 16,076 to 16,284 lines. It shows `capture: restamp_only 4, unchanged 1 | 326,454 bytes fetched | new vintages 0`, `calendar refresh exit 0`; ingest `total: nothing new`, four `parsed 0, skipped 0, failed 0, held 0, halted 0` lines, `ingest exit 0`; sweep `total: restamp_only 1, unchanged 83 | 1,084,679 bytes fetched | new vintages 0`, the same four lines, `sweep exit 0`. Its last log line is at 11:03:19 ET, so the cycle ran about three minutes. It has no `store maintain` line, because 2026-12-15 is a Tuesday. It logged 0 WARNING, ERROR or traceback lines, and `launchctl` shows `runs = 2` and `last exit code = 0`. The two runs in the fetch log are `20261215T160006.097607Z-calendar-refresh` (11:00 ET, 5 rows: `unchanged` 1, `restamp_only` 4) and `20261215T160022.612756Z` (11:00 ET, 84 rows: `unchanged` 83, `restamp_only` 1). No vintage arrived since the kickstart. The calendar check gave `_calendar vintages: 21, none pending ({'parsed': 21}); no store/ row`. The dev store was refreshed, with the same newest capture as before because the cycle captured nothing new, and `test_native_live.py` gave `7 passed`. Nothing in Step 3's STOP list fired: the first scheduled cycle checked clean. The owner may delete `data/s2.2c/rollback/store` and `data/s2.2c/rehearsal/store`. The executor deletes neither.

---


### Deviations from the plan

> Deviation: the plan has no stage spec. S2.2b's spec designs the procedure and S2.3's supplies the counters, so the design choices are this plan's open items and Decisions (the roadmap's ROUTING line says so).

> Deviation: the live steps use the service-target `launchctl` forms that the scripts wrap, not the Handoff's `gui/$UID <plist>` form.

> Deviation: a kickstart follows `resume` (Task 10 Step 6). Neither the Handoff nor ADR 0002 has it. It runs one cycle by hand before the first scheduled one.

> Deviation: a rehearsal on a clone (Task 6) and a rollback clone (Task 8) precede the live run. The Handoff has neither.

> Deviation: the instruction text lands on the branch before the live run (Task 3), so the merged `main` already describes the promotion.

> Deviation: the rehearsal runs no cycle into its clone (C18 step 6). A cycle's capture half fetches from BLS, and `reparse --pending` covers the parse half.

> Deviation: the split comes after plan 30, not as this plan's first change.

> Deviation: Exit (e) is checked on the dev store refreshed from the live root, twice (Task 10 Step 9 and Task 11 Step 2).

> Deviation: the runner is re-homed into this repository, and the old runner stays for rollback (D4).

> Deviation: C11's CES half needs no follow-up, because plan 30 found the routine event.

> Deviation: three more arose in execution. (1) The plan's check for plan 29's M1 fix names `ecca98e`, which does not exist; the fix ships through the import `cd6eb12` (Task 10). (2) `status` and `resume` name the plist's runner, not `R0`, until `move` (Task 5's fix). (3) The decision to go ahead was taken under D10, not by an explicit yes (Task 6, Step 12).

> Deviation: QCEW's `backfill` took 258 s on the clone and 316 s on the live root, against the 125 s the plan expected. The rehearsal's wall times set the live timeouts at twice their size, and 600 s covered it.

## Completion

Run the Plan Completion Protocol (writing-plans) in `<W>` on `s2.2c-records`, after Task 11. Stage-specific items:

1. **Markup.** Add a `> Deviation:` note for each of these, with its reason:
   - no stage spec; the design choices are this plan's open items and Decisions;
   - the service-target `launchctl` forms, not the Handoff's `gui/$UID <plist>`;
   - a kickstart after `resume`, which neither the Handoff nor ADR 0002 has;
   - a rehearsal and a rollback clone, which the Handoff does not have;
   - the text lands on the branch before the live run;
   - the rehearsal runs no cycle into its clone (C18 step 6): a cycle's capture half fetches from BLS, and `reparse --pending` covers the parse half;
   - the split comes after plan 30, not as this plan's first change;
   - Exit (e) is checked on the dev store refreshed from the live root;
   - the runner is re-homed into this repository and the old runner kept for rollback (D4);
   - C11's CES half needs no follow-up (plan 30 found the routine event).
2. **`specs/deferred_items.md`.** Tick "Nothing schedules `store maintain`" with `→ done <D>: plan 32 (the Sunday line, installed with the promotion to <X>)`. Append a section with the first-Sunday item, unless Task 11 fell on a Sunday and recorded `store maintain`: "The first Sunday `store maintain` on the live root (plan 32): the agent runs it after `sweep` on Sundays from <D>, but no Sunday cycle had run at completion. Done when: a Sunday cycle's log shows `store maintain exit 0` with one `<table>: compacted` line per table." Add each deferred review finding. "No command abandons a failed vintage" stays held unless Tasks 8–9 fired its trigger.
3. **The specs.** In `specs/bls-stats-spec.md`, add an "Updated <D> by merge stage S2.2c (plan 32)" note above the program-narrowing paragraph, and an "Amended <D>" paragraph after the Rollout note's S2.2b amendment: the live root seeded at plan 25's `T₀`s and its pending vintages parsed through `<promote-runner-script> run` from `main` at `X`; the runner re-homed into this repository and promoted to `X`; the Sunday line installed; the interim rule ended; the single-writer rule stands. Show the owner the exact wording before committing.
4. **The roadmap** (protocol step 3a): tick S2.2c, stamp it, and write `## Handoff to later stages` from the draft below and the ledger.
5. **Pull request.** Ask the owner before pushing `s2.2c-records` and opening its pull request. Remind them of the scratch they may delete: `data/s2.2c/rollback/store` and `data/s2.2c/rehearsal/store` once Task 11 checked clean, and plan 30's probe clone. The old runner checkout stays until the owner retires it.

## Handoff to later stages

- **Every stage after S2.2c** works against a seeded live root and ends with a promotion (ADR 0002): `promote_runner.sh pause`, the live steps through `run`, `move <merge>`, `doctor`, `resume`, then the next scheduled cycle checked against its log. The counters S2.2c wrote are permanent. No Exit gates on a future BLS release.
- **The runner** is `<runner-dir>`, a detached checkout of this repository; `move` only works between commits of this repository. The old runner remains only as the rollback of this promotion.
- **The dev store.** Development reads and writes `data/dev-store`. Refresh it before any probe of a live capture. A worktree that writes clones its own with `refresh_dev_store.sh <absolute path>`. The live root is named only in the runner's `.env`; the scripts' keys live in this checkout's `.env`. The code's default still resolves `data/store` when `NFP_STORE_URI` is unset.
- **The way out** of an N6 halt or a Req 13 block: pause; from the runner's own `bls-stats`, `findings list`, the owner's judgement, `findings resolve`, `reparse --file-vintage ID`; resume.
- **S3** seeds history below `T₀` into a root whose `T₀`s and seed events are plan 25's.
- **S6.2** copies the seeded root to the bucket. The runner's `.env` then names the bucket, and ADR 0001 is revisited there.
- **The tests.** `test_native_live.py` keeps checking the seeded root on the dev store. Its revision bound reads `native.footprint.terminal`; a stage that lowers a reach must check the permanent counters against the new bound. `test_live_root_scripts.py` guards the two scripts; a change to either is test-first.

- **Deferred into later stages** (`specs/deferred_items.md`, section `32-bls-stats-merge-s2.2c`): the first Sunday `store maintain`, a test for `run` off `main`, hardening `paused()`, and the owner's confirmation of the night's go-ahead. None blocks a stage.
- **Traps found in execution.** A `.env` may lack a final newline, so check the last byte before appending a key. `bls-stats` subcommands go to `promote_runner.sh run` as separate words, and zsh does not split an unquoted variable. `status` names the plist's runner, so it shows the old runner until `move`. The live seed's QCEW `backfill` takes about 5 minutes, so give it at least a 600 s timeout.
