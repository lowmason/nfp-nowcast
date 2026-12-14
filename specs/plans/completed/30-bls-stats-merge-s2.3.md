# bls-stats merge, Stage S2.3 — Classification and Delta Rules: `footprint`, `classify` and the Counters Implementation Plan

**Status: COMPLETE (2026-12-14)** — executed via subagent-driven-development; deferred items in specs/deferred_items.md

> **For agentic workers:** REQUIRED SUB-SKILL: implement this plan task-by-task via subagent-driven-development (the default) — or executing-plans when your human partner chose inline execution at the handoff. Steps use checkbox (`- [ ]`) syntax for tracking.

> Roadmap: specs/nfp-nowcast-roadmap.md, Stage S2.3 — on plan completion, tick the stage and re-validate later stages against what shipped.

> 2026-12-13 (owner): the MkDocs site is removed: the docs folder, `mkdocs.yml`, the docs workflow and the API-page generator script are gone. Skip every step that edits the docs folder or runs `mkdocs build`. `interrogate` at 100% stays, as a local check (`uv run interrogate -c pyproject.toml packages`).

**Goal:** Run Stage 6 over observed and seed events, inside the routine S2.2b built, tested on
fixture stores and probed on a scratch clone of the real root, writing nothing to the real root:
- `footprint` and its structural inverse `prints_of`, with the duality sweep (C2, C3);
- each event's declared `t_max`, kinds and footprints, fixed at its first data vintage (C4, C6);
- `revision` and `benchmark` on every row the routine commits, the seed's included (C5);
- the rules: N2, N3, the two Req 13 blocks and their way out, the warns and the breaker (C7, C8);
- the seam, `diff_vintage` → `classify` → `commit` (C9);
- V11's probe and the real-vintage footprint check, on a clone (C10, C11);
- V2 re-gated through the seam under 14 GiB (C12);
- the retirement of `releases/profiles.py` and `registry.RevisionProfile` (C13);
- the docs, M4 and the amendments A0–A6 (C14).

The runner stays at `b50a254`. Stage S2.2c, after this stage, seeds the real root with these
counters, which are permanent (Handoff).

**Architecture:**
1. **The footprint (Task 1).** `native/footprint.py` is pure: `footprint(program, kinds, t_max,
   family)` returns the cells a release stages, each a `Cell` with its `revision` and `window`
   flag; `prints_of(program, family, seasonality, period)` inverts it by its own arithmetic;
   `terminal`, `annual_period`, `tolerated` (JOLTS's SA tolerance), `native_period`,
   `period_code` and the row expression `FAMILY` support both. `JOLTS_STATE_RULE` is the state
   family's rule, `interim` until V11's probe sets it (Task 11).
2. **The event's columns (Task 2).** `capture.ledger.StructArray` declares a list of structs,
   mapped to Polars and to Delta. `ledger/release_event` gains `expected_footprint`,
   `observed_footprint` and `footprint_divergence`, and `ReleaseEvent.from_row` reads a stored row.
3. **The counters (Task 3).** `native.counters.counters(event, events)` gives `Counters(revision,
   benchmark)`, two column expressions, and `commit(root, diff, event, counters)` applies them to
   the rows it appends, with no join (C5).
4. **Declaring and the seam (Task 4).** `native.classify.classify(root, diff)` declares the
   vintage's event at its first data vintage and returns `Classification(event, findings,
   counters)`. `native.driver._handle` runs `diff_vintage`, `classify`, then `commit`, and
   `driver.newest_t_max` retires. `VintageDiff.newest` is each (family, seasonality)'s newest
   `ref_date`.
5. **The rules (Tasks 5–7).** In `classify`: N2, N3, `schedule_divergence` and
   `routine_cardinality` (Task 5); `benchmark_reference_period` and `qcew_final_label`, and
   `commit`'s way out through `findings.rules.RELEASED_BY_RESOLVE` (Task 6); the observed
   footprint, `footprint_divergence` and `jolts_state_prior_period_change`, and `commit`'s
   `mass_change_breaker` (Task 7). The registry gains `benchmark_shape` and `mass_change`, and
   the diff `live_series` and `live_cells`, from the `current_state` read it already makes.
6. **The retirements (Task 8).** `releases/profiles.py`, `RevisionProfile` and
   `ProgramSpec.profile` go, with V1's kit; `releases.feeds` reads `annual_period` (Planned
   departure 1).
7. **V2 (Task 9)** measures the seed commit and the daily re-diff through the seam.
8. **The docs, M4 and A1, A3, A4 (Task 10).**
9. **The probe (Task 11).** C10 and C11 on an APFS clone of the real root, once the runner has
   captured the 2026-09-29 JOLTS release; the state rule it sets; A0, A2, A5 and A6.

Imports run one way. `capture.calendar` imports `native.commit`, so nothing on `commit`'s chain
(`counters`, `diff`, `events`, `footprint`, `findings.rules`) imports `classify`, `bind` or
`capture.calendar`: the breaker and the way out live in `commit`, and `classify` imports them all.
`native.driver` imports `classify`. `native.footprint` imports only `core.periods` and
`registry`, so `native.events` and `releases.feeds` import it without a cycle.

**Tech Stack:** Python 3.12 in the uv workspace:
- polars 1.41.2 and deltalake 1.6.5, with no pyarrow: S2.2's tables, and a Delta
  `array<struct<…>>` column;
- pytest, with fixture stores under `tmp_path`, and a bounded exhaustive sweep for the duality
  property (the repository has no property-testing library);
- macOS's `/usr/bin/time -l` and APFS clones (`cp -c`) in the probe.

**Task count:** Tasks 0–12 plus Completion: thirteen tasks, under the owner's limit of 14 (the
14-task rule). They are the stage spec's Scope check items, reordered:
- the spec's item 8, C10's probe and C11's check, runs as Task 11. It needs the runner's
  2026-09-29 JOLTS capture, so it runs late, after the retirements (Task 8), V2 (Task 9) and the
  docs (Task 10), and is never an idle wait (owner, at planning; C10);
- items 9, 10 and 11 become Tasks 8, 9 and 10, and item 12 the final gate, Task 12.

The recorded seam, if a task is added during execution: the breaker and the profiles retirement
move to S2.3b, through derive-roadmap. It was not needed at planning.

**Requirements:**
- `specs/completed/bls-stats-merge-s2.3.md`, the approved stage spec: owner decisions #1–8 and the nine
  changes approved on the written spec; C1–C14; Testing, Amendments (A0–A6), Exit, Out of scope,
  Handoff to later stages and the Rollout note.
- `specs/bls-stats-merge-roadmap.md`: the S2.3 entry; the resume blocks after S2.2b and at S2.3's
  scope check (2026-09-25); the 14-task rule, the Conventions (V1's kit) and the Stage-spec stamp.
- plan 29, its Handoff: the seam, binding's kinds,
  JOLTS's state series, CES's CPI-day vintages and the 14 GiB budget.
- `specs/bls-stats-merge.md`: P1, P4, P8 and M13.
- `specs/bls-stats-spec.md`: Reqs 10, 13, 15, 16 and 28; F4; V2, V10, V11 and V13.
- `specs/deferred_items.md`: plan 29's M4.

## Owner decisions

The stage spec's eight decisions (owner, 2026-09-25) and the nine changes approved on the written
spec are normative, and this plan asks no new question before execution:

| # | Decision (stage spec) | Applied in |
|---|---|---|
| 1 | Seed counters are structural, and `benchmark` counts per (period, seasonality) | Task 3: `counters`; Task 4: the seed through the seam; A2 |
| 2 | A row its event's footprint does not carry takes the structural counters of the footprint in force | Task 3: `revision` is clamped to `[0, terminal]` |
| 3 | QCEW's fifth print is (4, 0): no annual event, and "final" is the terminal revision | Task 1: `terminal`; Task 6: `qcew_final_label`; A2 |
| 4 | BED's Q1 kind is `benchmark` | Task 1: `annual_period`; Task 4: the kinds; A1 |
| 5 | The JOLTS state family: V11's probe of the 09-29 vintage sets it | Task 1: `STATE_RULES`; Task 11; A5 |
| 6 | The breaker's denominator: revisions outside the footprint, over live cells outside it | Task 7: `commit`'s breaker; A4 |
| 7 | An event's `t_max` is declared by the calendar, before any vintage commits | Task 4: `classify`'s declaration; A1 |
| 8 | A resolved Req 13 block commits as classified; N2 and N3 stay hard | Task 6: `RELEASED_BY_RESOLVE`; A3 |
| — | Which events each rule runs for: the seed N2 and N3 only; `schedule_divergence` for `out_of_cycle` too | Tasks 5–7: `classify._rules`; A3 |
| — | N3 reads persisted clocks only | Task 5: `_n3`; A3 |
| — | The breaker never evaluates QCEW | Task 7; A4 |
| — | C10's rule: state's newest period equals national's, and every state change lies within national's reach | Task 11's probe script |
| — | The seed fails without a calendar release at or before `T₀` | Task 4: `DeclarationError` |
| — | A resolved Req 13 block commits as classified, its deeper cells keeping their count | Task 6 |
| — | The diff's `current_state` read gains `seasonality` and `geographic_type` | Tasks 6 and 7; Task 9 measures it |
| — | Testing gains a BED case at a non-Q1 release, and a JOLTS concurrent-SA case | Task 6 |
| — | The Handoff's QCEW early-posting route (2026-12-02) | Handoff |

## Owner defaults

The executor applies these unless the owner overrides them when reviewing this plan. Each settles
something the stage spec leaves open.

1. **No worktree.** Work on the branch `s2.3-classify` in the main checkout. `.env` and `data/`
   are bound to it, and Task 11 clones the real root from it.
2. **Scratch.**
   - Junit files, logs and the probe's records go under `data/s2.3/`, which is gitignored. The
     probe's clone is `data/s2.3/probe/store`, on the real root's APFS volume.
   - Planning left `data/s2.3/planning/`: the dry-run tooling and its notes. Execution reads
     none of it.
3. **Offline.** Every `uv` command runs with `--offline`, and nothing in this plan makes a network
   request: the probe's root check reads `load_settings`, not `doctor`.
4. **The real root is only read.**
   - The `real_store` tests read it at every producer gate, and V2 at Task 9 and the full gate.
   - The probe clones it, and the guard re-reads it at every gate.
   - No `bls-stats` writer runs outside pytest unless `NFP_STORE_URI` names a scratch path in the
     same command (the Rollout note): `.env` names the real root, and `load_dotenv` never
     overrides a variable the command sets.
5. **Declaring** (C4).
   - A JOLTS national event's `expected_footprint` also holds the state family's cells, since the
     state rows ride its vintage: under the interim rule, `t_max` alone at each seasonality's
     newest state period in the vintage; under the national rule, national's stages.
   - The `t_max` in force at an event is the newest declared `t_max_*` among the program's other
     `seed`, `routine` and `out_of_cycle` events of its family whose `knowledge_time` is at or
     before its own.
   - A declaration that fails raises `DeclarationError`, which the routine records as the
     vintage's `failed` detail.
6. **The fixtures.** `seed_doubles.write_releases` takes a release's `ref_date` as an optional
   fourth element, listed under the calendar's `schedule` source, since `bls.ics` gives none.
   `seeded_store` adds `SEED_RELEASES`, the real pre-`T₀` release of each program, so every
   fixture seed declares. `test_native_commands.py` and `capture/test_sweep.py` give their seeds a
   pre-`T₀` release the same way.
7. **`benchmark_reference_period`'s (a)** is evaluated per seasonality, over the family's live
   series of that seasonality (Planned departure 3).
8. **The way out** is a registry tuple, `findings.rules.RELEASED_BY_RESOLVE`, beside the rules it
   names (C1's "the rules' conditions"). `commit` skips a block whose finding the ledger holds
   `resolved` and whose rule it names.
9. **`qcew_final_label`** checks each quarter of the vintage's rows: a quarter is written final
   when `t_max` is at least its terminal revision past it, and its prints before the event are its
   seed prints plus the earlier `routine` events whose `expected_footprint` holds it.
10. **The breaker** skips an event with no `expected_footprint`, one committed without `classify`,
    as S2.2's own `commit` tests do.
11. **`StructArray`** declares its Delta array `contains_null=True` (Findings).
12. **The docs** are rewritten in the present tense, with no new dated note. Beyond C14's list,
    `pipeline.md`'s data step and `cli.md`'s `findings resolve` change with the seam and C8, and
    two docstrings that name S2.3 for work it does not do take S2.3b and S6.1 (Planned departure
    4).
13. **The amendments.** Task 10 applies A1, A3 and A4. A0 and A6 name V11's routine half and Req
    13's answers, so Task 11 applies them with A2 and A5, once the probe has run. A5 is one line in
    V11's checklist item, and A6 one item of Stage 6's open questions, as plan 29's notes are.
14. **The state rule** follows the probe's record by C10's test, which Task 11's script computes.
    Under the national rule, Task 11 sets `JOLTS_STATE_RULE = "national"`; under the interim rule
    it only records the outcome. The suite passes under either rule (checked at planning).
15. **The plan commit.** Task 0 expects this plan committed on `main`.

## Owner checkpoints

These are STOP steps: ask, and wait for an explicit answer.

| Where | Question |
|---|---|
| Task 0 Step 1 | This plan is not committed on `main`. Commit it now? |
| Task 0 Step 2 | The real root holds a table that only S2.2b's or S2.3's code writes, or a vintage that is not `pending`, or the runner has moved. How did it get there? |
| Task 0 Step 4 | The baseline gate on `main` is not clean. Proceed, or investigate first? |
| Task 9 Step 3 | V2's peak is at or above 14 GiB for a file, so the Exit fails. How to proceed? |
| Task 11 Step 1 | The runner has not yet captured the 2026-09-29 JOLTS release. Resume Task 11 after the runner's 11:00 ET cycle on 2026-09-29 (never an idle wait). |
| Task 11, any step | A probe check fails: a seed or re-parse does not exit 0, a peak is at or above 14 GiB, or the JOLTS vintage does not classify `routine` at its declared `t_max`. How to proceed? |
| Task 12 Step 5 | A review finding needs a decision: fix, defer or reject. |
| Completion step 5 | May `s2.3-classify` merge into `main` locally, or should it go through a pull request? |

There is no amendments checkpoint: the stage spec applies A0–A6 verbatim, dated the day each is
applied, and A5 takes the probe's record.

A failing real-root guard at any gate is a STOP too: tell the owner at once.

Push nothing. The owner pushes when they choose.

## Planned departures

At completion, record each of these as a `> Deviation (n):` note, with its reason.

1. **`releases.feeds` reads `footprint.annual_period`** (Task 8).
   - C13 retires `ProgramSpec.profile`, and the roadmap's resume held that only
     `releases/profiles.py` read it. `releases.feeds.parse_feed` read it too:
     `spec.profile.benchmark_rule` set `Release.is_benchmark`.
   - `_is_benchmark(program, ref_period)` now asks whether a feed release publishes its family's
     annual period, a JOLTS feed being national's. CES's and JOLTS's M01 and BED's Q1 are
     unchanged; a QCEW Q1 release is no longer a benchmark, since QCEW has no annual event (C4).
   - Nothing in `src/` reads `is_benchmark` once `profiles.py` retires.
2. **The probe runs as Task 11**, where the stage spec's Scope check numbers it 8, and C10 says
   "Task 8". The owner asked at planning that it run late; C10 asks for "a late task once the
   runner has captured the vintage, never as an idle wait".
3. **`benchmark_reference_period`'s (a) is evaluated per seasonality** (Task 6).
   - C7 counts "more than the `benchmark_shape` share of the family's live series". The Testing
     section's BED case, "a revision of every series' SA history blocks", cannot pass on a
     family-wide count: BED's fixture holds 1,015 SA series beside 1,096 NSA ones, so every SA
     series is 0.48 of the family.
   - The rule therefore counts each seasonality's live series separately, and blocks when any
     seasonality's share is over the threshold; JOLTS counts NSA only, as C7 says.
4. **The docs reach beyond C14's list** (Task 10). `pipeline.md`'s data step said the event's
   `t_max_*` becomes the newer of its own and the diff's, and `cli.md` called `findings resolve`
   N6's way out only; both changed with this stage. `native/reads.py` named `prints_as_of`
   "stage S2.3" and `native/catalog.py` "S2.3's catalog diff", which S2.3b and S6.1 now own.

> Deviation (1) (2026-12-14): taken as planned. `releases.feeds._is_benchmark` asks whether a release publishes its family's annual period (Task 8).
> Deviation (2) (2026-12-14): taken as planned. The probe ran as Task 11, late, after the runner captured both vintages.
> Deviation (3) (2026-12-14): taken as planned. `benchmark_reference_period`'s first case counts per seasonality (Task 6); A3 carries it.
> Deviation (4) (2026-12-14): changed by owner decision. The MkDocs site and the docs folder were removed on 2026-12-13, so Task 10's edits to doc pages, Task 11 Step 7's doc-page edit, and every `mkdocs build` were skipped. The `native/` docstring changes stand.
> Deviation (2026-12-14): Task 12 ran in a worktree on `claude/cool-driscoll-d99e20`, not on `main` in the main checkout, after the repository's history was rewritten. The model package was removed and the baseline re-set (1,697 ids), so the plan's counts, `data/s0-baseline/compare_junit.py` and `allowed_removals.txt` no longer exist. The full gate is `pytest -m "not network"` plus `uv run python scripts/check.py code`; `black` is not installed, so `ruff format --check` stands in.

## Findings at planning (2026-09-25)

- **The real root**, read only at 18:36, 20:11 and 20:39 EDT, each time with the agent idle:
  - 93 vintages (`_calendar` 9, `bed` 15, `ces` 9, `jolts` 11, `qcew` 49), all `pending`, with no
    `release_event_id` and no `parse_error`; the latest `first_observed_at` is `ces/prebmk.htm`'s,
    2026-09-24 16:06 UTC;
  - no `store/`, `ledger/release_event`, `ledger/finding` or `ledger/finding_policy`;
  - `file_vintage 93, fetch_log 825, ingest_ledger 48, release_calendar 764`;
  - the runner at `b50a254`.
- **The resolved calendar** gives each release the `ref_date` the declaration reads (C4): CES's
  `empsit` 09-04 (`ref_date` 2026-08-12), 10-02 (2026-09-12) and 11-06 (2026-10-12); JOLTS's
  `jolts` 09-01 (2026-07-31) and 09-29 at 14:00 UTC (2026-08-31), and `jltst` 07-22 with none;
  BED's `cewbd` 07-29 (2025-12-12) and 10-28 (2026-03-12); QCEW's `cewqtr` 08-28 (2026-03-12) and
  12-02 (2026-06-12). The releases at or before each `T₀` are `seed_doubles.SEED_RELEASES`
  (Task 4).
- **JOLTS's state rows lag national's.** The real `jolts/jt.data.1.AllItems` of 2026-09-23 holds
  state rows through 2025 M12, SA and NSA, against national's 2026 M07. Unless the 2026-09-29 file
  closes that gap, C10's condition fails and the interim rule stands (Task 11).
- **Delta's append cannot write non-null struct elements** (owner default 11). deltalake 1.6.5's
  append cannot cast a polars `List(Struct)`, whose elements are always nullable, into an array
  declared non-null ("Unsupported CAST … LargeList(non-null Struct)"); a merge can. `put_event`
  merges, but `create_table` and `write_table` append, so `StructArray` declares its elements
  nullable. `array<string>` keeps its non-null elements.
- **`releases.feeds` read `RevisionProfile`** (Planned departure 1). `parse_feed` set
  `Release.is_benchmark` from `spec.profile.benchmark_rule`, which the roadmap's resume after S2.2b
  missed. With `footprint.annual_period` in its place, CES's, JOLTS's and BED's feed benchmarks are
  unchanged, and a QCEW Q1 release is no longer one.
- **BED's fixture splits its series by seasonality** (Planned departure 3): 1,015 SA series and
  1,096 NSA. A revision of every SA series' history is 0.48 of the family, under the 0.5
  threshold, so a family-wide share could not block the Testing section's BED case.
- **The breaker needs a declared event** (owner default 10). S2.2's own `commit` tests commit
  `routine` events with no `classify`, so no `expected_footprint`: the first breaker raised on
  them (5 failed, 10 errors) until it skipped such an event.
- **V2 through the seam,** on the dry run's code (Task 9), reading the real root and writing
  `tmp_path`:

  | File | Cells | Seed | Seed commit | Daily re-diff |
  |---|---|---|---|---|
  | `qcew/2025_qtrly_singlefile.zip` | 1,177,728 | Q01 | 3.321 GiB at 4.1 s | 3.935 GiB at 10.1 s |
  | `bed/bd.data.1.AllItems` | 4,562,384 | Q04 | 10.056 GiB at 4.3 s | 11.806 GiB at 7.2 s |

  S2.2b's BED readings were 11.1–11.5 GiB, so the seam's reads cost a few hundred MiB. macOS's
  peak-RSS readings of one unchanged commit have moved by 2–2.5 GiB between days (plan 29), so
  the plan gives the budget, not a reading, as the gate.
- **Task 11, rehearsed** at 20:17 EDT on an APFS clone of the real root, with the dry run's code
  and stand-ins derived into the clone for the two captures: a JOLTS vintage at 2026-09-29 14:05
  UTC advancing national M07 to M08, with revised values and one state NSA cell (2025 M12)
  revised; and a CES vintage at 2026-10-02 12:35 UTC advancing M08 to M09, with revised values.

  | Run | Exit | Peak | Time | Output |
  |---|---|---|---|---|
  | `backfill --program jolts` | 0 | 2.39 GiB | 1.96 s | parsed 11 |
  | `backfill --program ces` | 0 | 2.44 GiB | 2.25 s | parsed 8 |
  | `reparse --program jolts --pending` | 0 | 1.49 GiB | 0.80 s | parsed 1 |
  | `reparse --program ces --pending` | 0 | 1.74 GiB | 1.30 s | parsed 1, skipped 1 |

  The probe found JOLTS `routine` at 2026-09-29 14:00 UTC, declared 2026 M08, and CES `routine` at
  2026-10-02 12:30 UTC, declared 2026 M09, each with 0 cells outside its footprint; the stand-ins
  kept the state rows at 2025 M12, so `rule: interim`. The amendment script, run on a copy of the
  dry run's specs with that record, applied A0, A2, A5 and A6 (`2 files changed, 31
  insertions(+)`). The guard held after, and the clone was deleted.
- **The state rule's flip.** With `JOLTS_STATE_RULE = "national"`, the dry run's final tree passes
  the producer suite at the same count as under `interim`: no test pins the default, and the
  state-warn test holds under either rule.
- **Mutation checks.** Dropping `_observe`'s exclusion of the vintage's own entries fails the
  re-run test, and staging the interim state cells at national's `t_max` fails the state warn's
  quiet case (Task 7).
- **The gates.**
  - On `main` at `a8ac645`, the producer suite gave `737 passed, 7 deselected`, and the full gate
    `1633 passed, 1 skipped, 29 deselected` with `REGRESSIONS: 0` and
    `legacy real_store: baseline passed 55; now passed 56`. V1's kit held 77 lines.
  - With S2.3 (the dry run's final tree), the producer suite gave `808 passed, 7 deselected`, and
    the full gate, run in a worktree of the dry run's final commit with the main checkout's
    `.env` linked in, gave `1704 passed, 1 skipped, 29 deselected` in 190 s, with
    `REGRESSIONS: 0`, `NEW FAILURES: 0` and the same legacy line.
  - V1's kit gains 7 lines (Task 8). `compare_junit` read them for the run above, and without them
    it reports the seven as regressions.
  - The producer gate's `ruff` and `black` lines pass at every task's commit of the dry run. On
    its final tree the docs gate passes (interrogate 519 of 519; `mkdocs build --strict`).
  - Task 12's eleven node ids: `23 passed`. Its boundary greps print nothing but
    `footprint.py`'s two imports, and the `-P` control counts 97 files.
- **The environment.**
  - `git grep -E` ignores `\b` on this Mac, and prints 0 where `-P` finds matches; the plan's
    greps use `-P`, each with a positive control.
  - The tool shell is zsh, where a word that starts with `=` is an expansion: quote such strings.
  - `/usr/bin/time -l uv run …` reports the Python child's peak.

## Out of scope

- **S2.3b:** archive events' footprint and counters (P1's program-wide count), `prints_as_of` and
  `qcew_revision_magnitude`.
- **S2.2c:** the live seed, `reparse` and the runner move; the first live `classify`.
- **S4.1 and S4b:** P4's `print_ordinal` and `benchmark_generation` on `ces/`.
- **S6.1:** `correction` from errata, the catalog diff and `unexplained_mutation`.
- **V10, V11's annual half and V13:** they wait for post-`T₀` annual releases and a year of
  footprints.
- **Re-classifying a committed event,** beyond C8's way out.
- **`Release.is_benchmark`** stays, though nothing in `src/` reads it once `profiles.py` retires
  (Planned departure 1).
- **Any write to the real root, and any new `network` test.**

## Global Constraints

- **Plan name and completion.**
  - This plan implements `specs/completed/bls-stats-merge-s2.3.md`. At completion both retire: the plan to
    `specs/plans/completed/`, and the spec to `specs/completed/`, marked complete at its top.
  - S2.3 is ticked on the roadmap with the stamp's COMPLETE line under its ROUTING line.
  - Do **not** retire any of these; the roadmap's Completion section governs them:
    - `specs/bls-stats-merge.md`;
    - `specs/bls-stats-merge-roadmap.md`;
    - `specs/bls-stats-spec.md`;
    - `specs/bls-stats-spec-roadmap.md`;
    - `specs/nfp-vintage-store.md`.
- **Normative order:**
  1. the stage spec, its owner decisions #1–8 and the nine changes approved on the written spec;
  2. `specs/bls-stats-merge.md`;
  3. `specs/bls-stats-spec.md`.
- **Names.**
  - "C1"–"C14" are the stage spec's requirements, and A0–A6 its amendments.
  - "Req n", "Fn" and "Vn" are the BLS spec's. "P1", "M13" and the like are the merge spec's.
  - "Stage 6" is the superseded roadmap's.
- **The real root has one writer,** the runner checkout, at `b50a254`,
  which launchd runs daily at 11:00 ET (S2.2b's Rollout rule, which this stage keeps).
  - This plan only reads the real root, `data/store`. The runner does not move in this stage;
    S2.2c moves it.
  - No `bls-stats` writer runs outside pytest unless `NFP_STORE_URI` names a scratch path in the
    same command. The repository `.env` names the real root, and the CLI loads it.
  - The probe (Task 11) writes only its APFS clone, outside the 11:00 window, while the agent is
    idle. C10 and C11 read the real root and write only the clone.
- **The layout.** S2.3 creates no table. `ledger/release_event` gains three columns, created with
  the table: the real root has no `ledger/release_event`, and S2.2c creates it, so nothing
  migrates.
- **Explicit roots.** Every public function outside `cli.py` takes the store root as an argument.
  None reads `Settings.store_uri` or the environment.
- **Boundaries.**
  - `bls_stats` imports no `nfp_*` package (M1).
  - The layers run one way (Architecture), and no module imports another package's
    underscore-private name.
  - After Task 8, nothing imports `bls_stats.releases.profiles` or names `RevisionProfile`: they
    are gone.
- **Tests.**
  - Every new test is offline, unmarked, and runs against `tmp_path` under the root
    `conftest.py`'s isolation (M13), but V2 (Task 9), marked `real_store` and `slow`.
  - The new modules are `tests/native/test_native_footprint.py`, `test_native_counters.py` and
    `test_native_classify.py`.
  - Each basename is unique across the workspace, checked at planning. pytest runs in prepend
    import mode, with no `__init__.py` under `tests/`.
  - There is no `hypothesis`: the duality property is a bounded exhaustive sweep.
- **Git discipline.**
  - Execution works on the local branch `s2.3-classify`, created from `main`.
  - Stage explicit paths only, and check `git diff --cached --name-status` against the task's
    file list before committing. Never use `git commit -a`.
  - Subject style: an imperative sentence, then `(plan 30, Task N)`.
  - End every message with your harness's `Co-Authored-By` trailer.
  - Push nothing.
- **Storage and secrets.**
  - `.env` is never printed.
  - `data/` is gitignored, and nothing from it enters git.
  - The legacy rebuild tooling is never run, and `AWS_ENDPOINT_URL` is never set.
- **Style.**
  - Ruff clean: rules `E,W,F,I,B,C4,UP`. `B905` applies, so every `zip` takes `strict=True`.
  - Ruff ignores `E501`, leaving line length to black at 100. Every file this plan changes is
    black-clean, and the producer gate checks them. `main` itself is not black-clean, so the gate
    never runs black tree-wide.
  - `bls_stats` docstrings are Google style.
    - `interrogate` must stay at 100% over `packages/`, and `mkdocs build --strict` must pass at
      Tasks 8, 10 and 12.
    - New docstrings use no mkdocstrings cross-reference brackets, because `--strict` fails on an
      unresolved one.
  - Keep BLS V18's words out of new producer code, docs and test data: `test_scope_narrowing.py`
    greps tracked files for the standalone words `sae`, `cps`, `oews` and `ep`, case-insensitive,
    and for residue such as `sm.`, `ln.` or `oe.` followed by a letter.
- **Amendments.** Task 10 applies A1, A3 and A4, and Task 11 applies A0, A2, A5 and A6, verbatim,
  each after any existing notes at its place.
  - `YYYY-MM-DD` becomes the day each is applied, and `NN` becomes 30.
  - A5's `‹…›` placeholders take the probe's record and the rule it sets.

## File structure

| Path | Change | Task |
|---|---|---|
| `$P/native/footprint.py`, `$P/tests/native/test_native_footprint.py` | create | 1 |
| `$P/capture/ledger.py`, `$P/tests/capture/test_capture_ledger.py` | modify: `StructArray` | 2 |
| `$P/native/events.py`, `$P/tests/native/test_native_events.py` | modify: the footprint columns, `ObservedCell`, `from_row` | 2 |
| `$P/native/bind.py` | modify: `stored_events` reads with `from_row` (2); a docstring (4) | 2, 4 |
| `$P/native/counters.py`, `$P/tests/native/test_native_counters.py` | create | 3 |
| `$P/native/commit.py` | modify: the counter contract (3); a docstring (4); the way out (6); the breaker (7) | 3, 4, 6, 7 |
| `$P/tests/native/test_native_commit.py`, `$P/tests/native/test_native_reads.py` | modify | 3 |
| `$P/native/classify.py`, `$P/tests/native/test_native_classify.py` | create (4); modify | 4–7 |
| `$P/native/diff.py` | modify: `newest` (4); `live_series` (6); `live_cells` (7) | 4, 6, 7 |
| `$P/native/driver.py`, `$P/tests/native/test_native_driver.py` | modify: the seam; `newest_t_max` retired | 4, 5 |
| `$P/tests/native/seed_doubles.py`, `$P/tests/native/test_native_commands.py`, `$P/tests/capture/test_sweep.py` | modify: a pre-`T₀` release per program | 4 |
| `$P/findings/rules.py` | modify: `RELEASED_BY_RESOLVE` | 6 |
| `$P/registry.py` | modify: `benchmark_shape` (6); `mass_change` (7); the profile retired (8) | 6–8 |
| `$P/releases/profiles.py`, `$P/tests/releases/test_profiles.py` | delete | 8 |
| `$P/releases/feeds.py`, `$P/tests/releases/test_feeds.py`, `$P/tests/test_registry.py` | modify | 8 |
| `$P/tests/native/test_native_v2.py` | modify: through the seam | 9 |
| the bls-stats docs folder (`cli.md`, `concepts/`) | modify: `release-detection.md`'s benchmark bullet (8); the pages (10) | 8, 10 |
| `packages/bls-stats/CLAUDE.md`, `$P/native/reads.py`, `$P/native/catalog.py` | modify: the module map; two docstrings | 10 |
| `specs/bls-stats-spec.md`, `specs/bls-stats-spec-roadmap.md` | modify: A1, A3, A4 (10); A0, A2, A5, A6 (11) | 10, 11 |
| `$P/native/footprint.py`, the vintage-model doc page | modify: the state rule the probe sets | 11 |
| `data/s0-baseline/allowed_removals.txt` (gitignored) | append: V1's kit | 8 |
| `specs/bls-stats-merge-roadmap.md`, `specs/deferred_items.md` | modify: completion | Completion |
| this plan, `specs/completed/bls-stats-merge-s2.3.md` | completion markup; retire | Completion |

## Conventions

**Shell variables.** Every command runs from the repository root, with:

```bash
P=packages/bls-stats/src/bls_stats
```

Task 11 sets `C`, the probe's clone, as `C=$PWD/data/s2.3/probe/store`: an absolute path, since
the CLI resolves `NFP_STORE_URI` as given. Shell state does not carry from one tool call to the
next, so every call that uses `$P` or `$C` sets it first.

**Placeholders filled at run time.**
- `<D>` is the date the step runs, from `date +%F`.
- `<skill>` is the execution skill: `subagent-driven-development` or `executing-plans`.
- `<N>` is `before` or `final`, in junit file names.
- `<n>` is a count the runner grows, such as the real root's vintages.
- `<GiB>` is a peak the probe or V2 measures, and `<s>` a wall time in seconds.

**The file forms.** A task writes files in five forms, each spliced at planning from the dry
run's code:
- "Create `<path>`:", then the whole file;
- "Replace the whole of `<path>` with:", then the whole file, for a test rewritten through
  (Task 9);
- "In `<path>`, replace:", a block, "with:", and a block: an exact edit, whose first block occurs
  once in the file;
- a `git rm` of the files a task deletes (Task 8);
- a command that writes the files: Tasks 10 and 11's amendment scripts ("Produce … with this
  script:"), and V1's kit (Task 8).

Task 11's edits depend on the probe's outcome, so they are alternatives, each introduced "Under the
… rule, in `<path>` replace:". Exactly one applies, by hand.

**The red filter.** A step that runs a task's new tests before its code keeps pytest's error
lines and summary:

```bash
2>&1 | grep -E "^E +[a-zA-Z.]*Error|^[0-9]+ (error|failed|passed)"
```

The Expected lines drop the path pytest prints after a module's name, which differs per checkout.

**The real-root guard.** Every gate runs it:

```bash
uv run --offline python - <<'EOF'
"""The real root is untouched (S2.2b's Rollout rule, which S2.3 keeps), the runner at b50a254."""

import subprocess
from pathlib import Path

import polars as pl

root = Path("data/store")
for rel in ("store", "ledger/release_event", "ledger/finding", "ledger/finding_policy"):
    assert not (root / rel).exists(), f"{rel} exists under the real root"
vintages = pl.read_delta(str(root / "ledger/file_vintage"))
assert set(vintages["parse_state"]) == {"pending"}, set(vintages["parse_state"])
assert vintages["release_event_id"].null_count() == vintages.height
assert vintages["parse_error"].null_count() == vintages.height
runner = Path("<runner-dir>")
head = subprocess.run(
    ["git", "-C", str(runner), "rev-parse", "--short", "HEAD"],
    capture_output=True,
    text=True,
    check=True,
).stdout.strip()
assert head == "b50a254", f"the runner is at {head}"
print(
    f"real root untouched by S2.3: {vintages.height} vintages, all pending, no event ids,"
    f" no parse errors; runner at {head}"
)
EOF
```

Expected: `real root untouched by S2.3: <n> vintages, all pending, no event ids, no parse errors;
runner at b50a254`, with `<n>` ≥ 93. Anything else is a STOP: this branch's code wrote the real
root, or the runner moved, so tell the owner at once. The probe writes only its clone, so the
guard holds after Task 11 too.

**The producer gate.** Run it after every producer task, once the task's files are staged: V18
reads `git ls-files`, so an unstaged new file escapes it.

```bash
uv run --offline python -m pytest packages/bls-stats -q --no-cov -p no:cacheprovider 2>&1 | tail -1
uv run --offline ruff check packages/bls-stats
git diff --name-only --diff-filter=AM main -- '*.py' | xargs uv run --offline black --check -q --line-length 100 --target-version py312
```

Then run the real-root guard. Expected:
- the count the task names, with no failures;
- ruff prints `All checks passed!`;
- black prints nothing and exits 0;
- the guard's line.

A count that differs is reconciled before the commit. The run loads the repository `.env`, so the
`real_store` tests read the real root (owner default 4), and pass. V2's test is `slow`, which the
default run deselects.

**The docs gate.** Run it at Tasks 8, 10 and 12:

```bash
uv run --offline --group docs interrogate -c pyproject.toml packages
DISABLE_MKDOCS_2_WARNING=true uv run --offline --group docs mkdocs build --strict 2>&1 | tail -3
```

Expected:
- interrogate reports `PASSED` at 100%;
- mkdocs ends `Documentation built in …`. `site/` is gitignored.

**The full gate.** Run it at Task 0 and Task 12. `<N>` is `before` at Task 0 and `final` at
Task 12.

```bash
uv run --offline python -m pytest -m "not network" --no-cov -p no:cacheprovider -q \
  --junitxml=data/s2.3/after-task-<N>.xml 2>&1 | tail -3
uv run --offline python data/s0-baseline/compare_junit.py data/s2.3/after-task-<N>.xml --scope all
```

Then run the real-root guard. Expected:
- `REGRESSIONS: 0` and `NEW FAILURES: 0`;
- `legacy real_store: baseline passed 55; now passed 56`, the same at both tasks;
- the guard's line.

The run needs the real `.env`: its `NFP_LEGACY_STORE_URI` names the bridge, for the legacy
`real_store` tests, and its `NFP_STORE_URI` the real root, for the producer's and V2.
- It includes the `slow` tests. V2 adds about 20 s, and BED's pass peaks near 11.8 GiB in its own
  subprocess.
- `compare_junit` reads V1's kit, `data/s0-baseline/allowed_removals.txt`, which Task 8 extends:
  every baseline test Task 8 retires is an allowed removal, and any other missing test is a
  regression.

**Planning counts (2026-09-25, `main` at `a8ac645`).** A dry run implemented Tasks 1–10 on a
clone of `main`, one commit per task, and every file block in this plan is spliced from it.
Rebuilding a fresh tree from this plan's blocks alone reproduced the dry run's final tree byte for
byte. Task 11 was rehearsed on a clone of the real root, with stand-ins for the runner's captures
(Findings). The producer suite gave, after each task:

| Task | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| passed | 737 | 756 | 763 | 777 | 783 | 791 | 803 | 812 | 808 | 808 | 808 |
| deselected | 7 | 7 | 7 | 7 | 7 | 7 | 7 | 7 | 7 | 7 | 7 |

Each run loaded the repository `.env`, as the producer gate does, so the four `real_store`
tests ran; without it each count is four lower, with `4 skipped`. Task 8 retires eight tests,
`test_profiles.py`'s seven and the registry's profile test, and adds the feed test's four
cases. Task 9 changes V2 only, which the default run deselects, and Task 10 changes docs and
docstrings. Task 11 leaves the count as it is, under either state rule.

---

### Task 0: Preflight, the branch and the baselines

**Files:**
- Create (gitignored scratch): `data/s2.3/`, beside planning's `data/s2.3/planning/`.

**Interfaces:**
- Produces: the branch `s2.3-classify`, and `data/s2.3/after-task-before.xml`.

- [x] **Step 1: Confirm a clean `main` with this plan committed**

```bash
git status --short
git branch --show-current
git log --oneline -1 -- specs/plans/completed/30-bls-stats-merge-s2.3.md
git log --oneline a8ac645..HEAD
```

Expected:
- `git status --short` prints nothing, and the branch is `main`;
- this plan has a commit (`docs(specs): plan 30 — bls-stats merge stage S2.3`);
- the last command lists only this plan's commit, or commits that touch no file this plan
  changes.

If this plan is untracked or uncommitted, STOP and ask the owner to approve the commit on `main`
(checkpoint).

- [x] **Step 2: Confirm the real root is untouched, and the runner has not moved**

```bash
launchctl list | grep <agent-label>
ls data/store data/store/ledger
```

Then run the real-root guard (Conventions).

Expected:
- `launchctl` prints the agent's line. Its first field is `-` while no cycle runs; a PID means
  the 11:00 cycle is running, so wait for it to end and run this step again;
- `ls` shows `ledger` and `raw` under the root, with no `store`. Under `ledger/` it shows
  `fetch_log`, `file_vintage`, `ingest_ledger` and `release_calendar`;
- `real root untouched by S2.3: <n> vintages, all pending, no event ids, no parse errors; runner
  at b50a254`, with `<n>` ≥ 93.

Anything else is a STOP (checkpoint). The routine writes `store/`, `ledger/release_event` and the
findings tables, and marks vintages; nothing may have run it against the real root.

- [x] **Step 3: Create the branch and the scratch directory**

```bash
git switch -c s2.3-classify
mkdir -p data/s2.3
git check-ignore -q data/s2.3 && echo ignored
```

Expected: `Switched to a new branch 's2.3-classify'`, then `ignored`.

- [x] **Step 4: Run the full gate as the baseline**

Run the full gate (Conventions) with `<N>` = `before`.

Expected: `1633 passed, 1 skipped, 29 deselected`, then the gate's lines: `REGRESSIONS: 0`,
`NEW FAILURES: 0`, `legacy real_store: baseline passed 55; now passed 56`, and the guard's line. If
the gate is not clean, STOP (checkpoint).

- [x] **Step 5: Record the producer count and V1's kit**

```bash
uv run --offline python -m pytest packages/bls-stats -q --no-cov -p no:cacheprovider 2>&1 | tail -1
wc -l < data/s0-baseline/allowed_removals.txt
```

Expected: `737 passed, 7 deselected`, and `77`, the kit's line count at planning. Task 8 appends
the seven baseline tests it retires, so the kit ends at 84.

---

### Task 1: `footprint` and `prints_of`, with the duality sweep (C2, C3)

`native/footprint.py` is pure: it reads no store and imports only `core.periods` and `registry`.
- **`footprint(program, kinds, t_max, family, *, state_rule)`** returns the cells a release stages
  (C2's table): one `Cell` per (family, seasonality, period), with its `revision` counted back from
  `t_max` and a `window` flag on an annual event's cells beyond the routine reach. `kinds` is `()`
  or `("benchmark",)`, and the window needs `benchmark` at the family's annual period.
- **`prints_of(program, family, seasonality, period, *, state_rule)`** returns every release that
  stages the cell, as `Print`s, by its own inverse arithmetic: never by searching `footprint`
  (C3).
- **The helpers.** `terminal` is the last routine stage, per quarter for QCEW; `annual_period` is
  M01 or Q1 for CES, JOLTS's national family and BED, and `None` for QCEW and JOLTS's state
  family; `tolerated` is JOLTS's SA tolerance, a rule and never a stored cell; `native_period` and
  `period_code` convert between a calendar `ref_date` and a `(year, number)` period; `FAMILY` is
  the row expression for a row's family.
- **The state family** stages by `STATE_RULES`' `interim` rule (`t_max` alone, terminal 0) or
  `national` rule (national's stages and tolerance). `JOLTS_STATE_RULE` is `interim` until V11's
  probe sets it (Task 11).

The tests pin C2's table at a sample `t_max` per rule, the tolerance, the conversions and a cell's
prints, and sweep the duality property over 2015–2030 for every program, family and seasonality
(C3). The sweep is bounded and exhaustive: the repository has no property-testing library.

**Files:**
- Create: `$P/native/footprint.py`
- Create: `$P/tests/native/test_native_footprint.py`

**Interfaces:**
- Consumes: `core.periods.Period`, `ref_date` and `shift`; `registry.REGISTRY` and `Frequency`.
- Produces, in `native.footprint`:
  - `STATE_RULES = ("interim", "national")`; `JOLTS_STATE_RULE: str`; `SEASONALITIES: dict[str,
    tuple[str, ...]]`; `FAMILIES: dict[str, tuple[str | None, ...]]`; `FAMILY: pl.Expr`;
  - `Cell(geography_family: str | None, seasonality: str, period_code: str, ref_date: date,
    revision: int, window: bool)`, frozen;
  - `Print(t_max: Period, kinds: tuple[str, ...], revision: int, window: bool)`, frozen;
  - `footprint(program, kinds, t_max, family, *, state_rule=JOLTS_STATE_RULE) -> tuple[Cell,
    ...]`;
  - `prints_of(program, family, seasonality, period, *, state_rule=JOLTS_STATE_RULE) ->
    tuple[Print, ...]`;
  - `terminal(program, family, period, *, state_rule=JOLTS_STATE_RULE) -> int`;
  - `annual_period(program, family) -> int | None`;
  - `tolerated(program, family, seasonality, period, t_max, *, state_rule=JOLTS_STATE_RULE) ->
    bool`;
  - `native_period(program, day: date) -> Period` and `period_code(program, period) -> str`.

- [x] **Step 1: Write the failing tests**

Create `packages/bls-stats/src/bls_stats/tests/native/test_native_footprint.py`:

```python
"""The footprint and its inverse (merge stage S2.3 C2, C3): each program's routine and annual
stages, the JOLTS SA tolerance, and the duality property over 2015–2030 (Req 28).

The sweep is bounded and exhaustive, since the dev group has no property-testing library: every
`t_max` in the span with each of its kinds, against `prints_of` over every period in the span.
"""

from datetime import date

import pytest
from bls_stats.core.periods import Period, shift
from bls_stats.native.footprint import (
    SEASONALITIES,
    STATE_RULES,
    Cell,
    Print,
    annual_period,
    footprint,
    native_period,
    period_code,
    prints_of,
    terminal,
    tolerated,
)

FAMILIES = [
    ("ces", None, "interim"),
    ("jolts", "national", "interim"),
    ("jolts", "state", "interim"),
    ("jolts", "state", "national"),
    ("bed", None, "interim"),
    ("qcew", None, "interim"),
]
"""Every (program, family), with the JOLTS state family under each of V11's rules."""


def _stages(cells: tuple[Cell, ...], seasonality: str) -> list[tuple[str, int, int, bool]]:
    """One seasonality's cells as (period, year, revision, window), oldest first."""
    return [
        (c.period_code, c.ref_date.year, c.revision, c.window)
        for c in cells
        if c.seasonality == seasonality
    ]


def _months(first: Period, last: Period, revision: int) -> list[tuple[str, int, int, bool]]:
    """A run of window cells of a monthly program, from `first` to `last` inclusive."""
    out, period = [], first
    while period <= last:
        out.append((f"M{period[1]:02d}", period[0], revision, True))
        period = shift("ces", *period, 1)
    return out


def test_ces_stages_three_months_and_its_m01_release_its_benchmark_window() -> None:
    routine = footprint("ces", (), (2026, 8), None)
    assert {c.geography_family for c in routine} == {None}
    for seasonality in ("S", "U"):
        assert _stages(routine, seasonality) == [
            ("M06", 2026, 2, False),
            ("M07", 2026, 1, False),
            ("M08", 2026, 0, False),
        ]
    annual = footprint("ces", ("benchmark",), (2027, 1), None)
    tail = [("M11", 2026, 2, False), ("M12", 2026, 1, False), ("M01", 2027, 0, False)]
    assert _stages(annual, "U") == _months((2025, 4), (2026, 10), 2) + tail
    assert _stages(annual, "S") == _months((2022, 1), (2026, 10), 2) + tail
    assert footprint("ces", (), (2027, 1), None) == tuple(c for c in annual if not c.window)


def test_jolts_national_stages_two_months_and_its_m01_release_its_window() -> None:
    routine = footprint("jolts", (), (2026, 8), "national")
    for seasonality in ("S", "U"):
        assert _stages(routine, seasonality) == [("M07", 2026, 1, False), ("M08", 2026, 0, False)]
    assert routine[-1].ref_date == date(2026, 8, 31)  # JOLTS's last business day
    annual = footprint("jolts", ("benchmark",), (2027, 1), "national")
    tail = [("M12", 2026, 1, False), ("M01", 2027, 0, False)]
    for seasonality in ("S", "U"):
        assert _stages(annual, seasonality) == _months((2022, 1), (2026, 11), 1) + tail


@pytest.mark.parametrize(
    ("rule", "stages"),
    [
        ("interim", [("M08", 2026, 0, False)]),
        ("national", [("M07", 2026, 1, False), ("M08", 2026, 0, False)]),
    ],
)
def test_the_jolts_state_family_follows_the_rule_v11_sets(rule, stages) -> None:
    for kinds, t_max in (((), (2026, 8)), (("benchmark",), (2027, 1))):
        cells = footprint("jolts", kinds, t_max, "state", state_rule=rule)
        assert not any(c.window for c in cells)  # no state annual event yet
        assert {c.geography_family for c in cells} == {"state"}
    cells = footprint("jolts", (), (2026, 8), "state", state_rule=rule)
    assert _stages(cells, "S") == _stages(cells, "U") == stages
    assert terminal("jolts", "state", (2026, 8), state_rule=rule) == len(stages) - 1
    with pytest.raises(ValueError, match="state rule 'provisional'"):
        footprint("jolts", (), (2026, 8), "state", state_rule="provisional")


def test_bed_stages_its_quarter_and_its_q1_release_its_benchmark_window() -> None:
    assert _stages(footprint("bed", (), (2026, 3), None), "U") == [("Q03", 2026, 0, False)]
    annual = footprint("bed", ("benchmark",), (2026, 1), None)
    quarters = [(f"Q0{q}", 2025, 0, True) for q in (1, 2, 3, 4)]
    assert _stages(annual, "U") == [*quarters, ("Q01", 2026, 0, False)]
    older = [(f"Q0{q}", year, 0, True) for year in range(2021, 2025) for q in (1, 2, 3, 4)]
    assert _stages(annual, "S") == [*older, *quarters, ("Q01", 2026, 0, False)]
    assert annual[-1].ref_date == date(2026, 3, 12)


@pytest.mark.parametrize(
    ("t_max", "stages"),
    [
        (
            (2027, 1),
            [
                ("Q01", 2026, 4),
                ("Q02", 2026, 3),
                ("Q03", 2026, 2),
                ("Q04", 2026, 1),
                ("Q01", 2027, 0),
            ],
        ),
        ((2026, 2), [("Q01", 2026, 1), ("Q02", 2026, 0)]),
        ((2026, 3), [("Q01", 2026, 2), ("Q02", 2026, 1), ("Q03", 2026, 0)]),
        ((2026, 4), [("Q01", 2026, 3), ("Q02", 2026, 2), ("Q03", 2026, 1), ("Q04", 2026, 0)]),
    ],
)
def test_qcew_stages_its_year_to_date_and_its_q1_release_the_prior_year(t_max, stages) -> None:
    cells = footprint("qcew", ("benchmark",), t_max, None)  # QCEW declares no annual event
    assert SEASONALITIES["qcew"] == ("U",)
    assert [(c.period_code, c.ref_date.year, c.revision) for c in cells] == stages
    assert not any(c.window for c in cells)


def test_each_terminal_revision_and_annual_period() -> None:
    assert [terminal("qcew", None, (2026, q)) for q in (1, 2, 3, 4)] == [4, 3, 2, 1]
    assert terminal("ces", None, (2026, 5)) == 2
    assert terminal("jolts", "national", (2026, 5)) == 1
    assert terminal("bed", None, (2026, 2)) == 0
    assert annual_period("ces", None) == annual_period("jolts", "national") == 1
    assert annual_period("bed", None) == 1
    assert annual_period("qcew", None) is None
    assert annual_period("jolts", "state") is None


def test_the_jolts_sa_tolerance_is_a_rule_the_stored_footprint_leaves_out() -> None:
    t_max = (2026, 8)
    staged = {(c.seasonality, c.period_code) for c in footprint("jolts", (), t_max, "national")}
    assert ("S", "M06") not in staged
    assert tolerated("jolts", "national", "S", (2026, 6), t_max)
    assert tolerated("jolts", "national", "S", (2019, 1), t_max)
    assert not tolerated("jolts", "national", "S", (2026, 7), t_max)  # staged, not tolerated
    assert not tolerated("jolts", "national", "U", (2026, 6), t_max)  # NSA is not adjusted
    assert not tolerated("ces", None, "S", (2026, 5), t_max)
    assert not tolerated("jolts", "state", "S", (2026, 6), t_max, state_rule="interim")
    assert tolerated("jolts", "state", "S", (2026, 6), t_max, state_rule="national")


def test_calendar_ref_dates_convert_to_native_periods() -> None:
    assert native_period("ces", date(2026, 8, 12)) == (2026, 8)
    assert native_period("jolts", date(2026, 8, 31)) == (2026, 8)
    assert native_period("bed", date(2025, 12, 12)) == (2025, 4)
    assert native_period("qcew", date(2026, 3, 12)) == (2026, 1)
    assert period_code("ces", (2026, 8)) == "M08"
    assert period_code("qcew", (2026, 1)) == "Q01"


def test_prints_of_lists_a_cells_routine_and_benchmark_prints() -> None:
    assert prints_of("ces", None, "U", (2025, 3)) == (
        Print((2025, 3), (), 0, False),
        Print((2025, 4), (), 1, False),
        Print((2025, 5), (), 2, False),
        Print((2026, 1), ("benchmark",), 2, True),
    )
    assert prints_of("ces", None, "S", (2026, 11)) == (
        Print((2026, 11), (), 0, False),
        Print((2026, 12), (), 1, False),
        Print((2027, 1), (), 2, False),
        Print((2027, 1), ("benchmark",), 2, False),  # a routine slot keeps its stage
        *(Print((year, 1), ("benchmark",), 2, True) for year in range(2028, 2032)),
    )
    assert prints_of("qcew", None, "U", (2026, 2)) == tuple(
        Print(t_max, (), revision, False)
        for revision, t_max in enumerate([(2026, 2), (2026, 3), (2026, 4), (2027, 1)])
    )


def _span(program: str) -> list[Period]:
    """Every period from 2015's first to 2030's last."""
    per_year = 12 if program in ("ces", "jolts") else 4
    return [(year, number) for year in range(2015, 2031) for number in range(1, per_year + 1)]


def _kinds(program: str, family: str | None, t_max: Period) -> list[tuple[str, ...]]:
    """A `t_max`'s kinds: routine alone, and routine plus benchmark at the annual period."""
    if t_max[1] == annual_period(program, family):
        return [(), ("benchmark",)]
    return [()]


@pytest.mark.parametrize(("program", "family", "rule"), FAMILIES)
def test_footprint_and_prints_of_are_dual_over_2015_to_2030(program, family, rule) -> None:
    assert rule in STATE_RULES
    periods = _span(program)
    inside = set(periods)
    staged, printed = set(), set()
    for t_max in periods:
        for kinds in _kinds(program, family, t_max):
            for cell in footprint(program, kinds, t_max, family, state_rule=rule):
                assert cell.geography_family == family
                period = native_period(program, cell.ref_date)
                if period in inside:
                    cell_key = (cell.seasonality, period)
                    staged.add((t_max, kinds, cell_key, cell.revision, cell.window))
    for seasonality in SEASONALITIES[program]:
        for period in periods:
            for release in prints_of(program, family, seasonality, period, state_rule=rule):
                if release.t_max in inside:
                    cell_key = (seasonality, period)
                    printed.add(
                        (release.t_max, release.kinds, cell_key, release.revision, release.window)
                    )
    assert staged == printed
    assert len(staged) > len(periods)
```

- [x] **Step 2: Run them to see them fail**

```bash
P=packages/bls-stats/src/bls_stats
uv run --offline python -m pytest $P/tests/native/test_native_footprint.py -q --no-cov -p no:cacheprovider 2>&1 | grep -E "^E +[a-zA-Z.]*Error|^[0-9]+ (error|failed|passed)"
```

Expected: a collection error:

```text
E   ModuleNotFoundError: No module named 'bls_stats.native.footprint'
1 error
```

- [x] **Step 3: Write `native.footprint`**

Create `packages/bls-stats/src/bls_stats/native/footprint.py`:

```python
"""Req 13's footprint and its structural inverse (BLS Req 13; merge stage S2.3 C2, C3).

Pure: it reads no store and no clock. A period is a `core.periods` pair, `(year, month)` or
`(year, quarter)`, and a cell is one (`geography_family`, `seasonality`, period) of a program.

**`footprint(program, kinds, t_max, family)`** is what a `routine` release stages: each cell with
its `revision`, counted back from `t_max`, and a `window` flag.
- **The routine stages** are `t_max` and the periods before it down to the reach: CES `t_max−2`,
  JOLTS's national family `t_max−1`, BED `t_max` alone, and QCEW the year to date, which its Q1
  release extends back to the prior year's Q1. The JOLTS state family's reach is the rule V11's
  probe sets (C10): `national` takes national's stages, and `interim` stages `t_max` alone.
- **The terminal revision** is the last routine stage: CES 2, JOLTS 1 (0 for the state family
  under `interim`), BED 0, and QCEW per quarter, Q1 4, Q2 3, Q3 2 and Q4 1. "Final" means the
  terminal revision (invariant 16).
- **An annual event** (`benchmark` among its kinds, at the family's annual period: M01, or Q1
  for BED) also stages its window, each cell at the terminal revision with `window` set. The
  window starts where the routine stages end, so a routine slot keeps its stage. QCEW and the
  JOLTS state family declare no annual event.
- **JOLTS's concurrent adjustment** may move SA cells older than `t_max−1` at a routine national
  release. `tolerated` says which: they are not staged, since a JOLTS release does not carry
  them (P1), and no rule counts them.

Every reach is a lower bound (Req 13): a change outside a footprint is a warn, never a block.

**`prints_of(program, family, seasonality, period)`** is the inverse: every release that stages a
cell, computed by its own arithmetic rather than by searching `footprint`. The duality property
(Req 28) is that the two agree.
"""

from dataclasses import dataclass
from datetime import date

import polars as pl

from bls_stats.core.periods import Period, ref_date, shift
from bls_stats.registry import REGISTRY, Frequency

STATE_RULES: tuple[str, ...] = ("interim", "national")
"""The JOLTS state family's rules (C10): Req 13's interim rule, which stages `t_max` alone, or
national's routine stages and SA tolerance."""

JOLTS_STATE_RULE: str = "interim"
"""The JOLTS state family's rule, which V11's probe sets (C10): the interim rule until it does."""

SEASONALITIES: dict[str, tuple[str, ...]] = {
    "ces": ("S", "U"),
    "jolts": ("S", "U"),
    "bed": ("S", "U"),
    "qcew": ("U",),
}
"""Each program's seasonalities: a row's `seasonality`, `S` or `U`; QCEW's rows are all `U`."""

FAMILIES: dict[str, tuple[str | None, ...]] = {
    "ces": (None,),
    "jolts": ("national", "state"),
    "bed": (None,),
    "qcew": (None,),
}
"""Each program's geography families: JOLTS's two, and none for the other programs."""

FAMILY: pl.Expr = (
    pl.when(pl.col("program") != "jolts")
    .then(pl.lit(None, pl.String))
    .when(pl.col("geographic_type") == "state")
    .then(pl.lit("state"))
    .otherwise(pl.lit("national"))
)
"""A native row's geography family: `state` for a JOLTS row whose `geographic_type` is `state`,
`national` for any other JOLTS row, and null for the other programs."""

_ROUTINE = {("ces", None): 3, ("jolts", "national"): 2, ("bed", None): 1}
_ANNUAL = {("ces", None), ("jolts", "national"), ("bed", None)}
# Each annual window's first and last period, as offsets from the annual release's `t_max`.
_WINDOWS = {
    ("ces", None, "U"): (-21, -3),
    ("ces", None, "S"): (-60, -3),
    ("jolts", "national", "U"): (-60, -2),
    ("jolts", "national", "S"): (-60, -2),
    ("bed", None, "U"): (-4, -1),
    ("bed", None, "S"): (-20, -1),
}


@dataclass(frozen=True)
class Cell:
    """One cell a release stages (C2), as `expected_footprint` stores it.

    Attributes:
        geography_family: `national` or `state` for JOLTS; `None` for the other programs.
        seasonality: `S` or `U`.
        period_code: The native period, such as `M08` or `Q01`.
        ref_date: The period's `ref_date`.
        revision: Its stage at the release: 0 at `t_max`, counting back.
        window: Whether it is an annual event's window cell rather than a routine stage.
    """

    geography_family: str | None
    seasonality: str
    period_code: str
    ref_date: date
    revision: int
    window: bool


@dataclass(frozen=True)
class Print:
    """One release that stages a cell (C3).

    Attributes:
        t_max: The release's `t_max`.
        kinds: Its secondary kinds: none, or `benchmark`.
        revision: The cell's stage there.
        window: Whether the cell is one of its window cells.
    """

    t_max: Period
    kinds: tuple[str, ...]
    revision: int
    window: bool


def footprint(
    program: str,
    kinds: tuple[str, ...],
    t_max: Period,
    family: str | None,
    *,
    state_rule: str = JOLTS_STATE_RULE,
) -> tuple[Cell, ...]:
    """The cells a `routine` release of one family stages (C2).

    Args:
        program: A registry program.
        kinds: The release's secondary kinds. Its window is staged when they hold `benchmark`
            and `t_max` is the family's annual period.
        t_max: The release's `t_max`.
        family: A family of the program (`FAMILIES`).
        state_rule: The JOLTS state family's rule (`STATE_RULES`).

    Returns:
        Each seasonality's cells, by seasonality and then `ref_date`.

    Raises:
        ValueError: The state rule is not one of `STATE_RULES`.
    """
    cells = []
    annual = "benchmark" in kinds and t_max[1] == annual_period(program, family)
    last = terminal(program, family, t_max, state_rule=state_rule)
    for seasonality in SEASONALITIES[program]:
        for stage in range(_stages(program, family, t_max, state_rule)):
            period = shift(program, *t_max, -stage)
            cells.append(_cell(program, family, seasonality, period, stage, False))
        if annual:
            first, final = _WINDOWS[(program, family, seasonality)]
            for offset in range(first, final + 1):
                period = shift(program, *t_max, offset)
                cells.append(_cell(program, family, seasonality, period, last, True))
    return tuple(sorted(cells, key=lambda cell: (cell.seasonality, cell.ref_date)))


def prints_of(
    program: str,
    family: str | None,
    seasonality: str,
    period: Period,
    *,
    state_rule: str = JOLTS_STATE_RULE,
) -> tuple[Print, ...]:
    """Every release that stages one cell, by `footprint`'s inverse arithmetic (C3).

    A routine release stages the cell at each `t_max` from its period to its terminal revision.
    At the family's annual period that release is listed twice, with and without `benchmark`.
    An annual release also stages it in each window that holds it.

    Args:
        program: A registry program.
        family: A family of the program.
        seasonality: `S` or `U`.
        period: The cell's period.
        state_rule: The JOLTS state family's rule.

    Returns:
        The releases, by `t_max`, then kinds.

    Raises:
        ValueError: The state rule is not one of `STATE_RULES`.
    """
    last = terminal(program, family, period, state_rule=state_rule)
    annual = annual_period(program, family)
    prints = []
    for stage in range(last + 1):
        t_max = shift(program, *period, stage)
        prints.append(Print(t_max, (), stage, False))
        if t_max[1] == annual:
            prints.append(Print(t_max, ("benchmark",), stage, False))
    if annual is not None:
        first, final = _WINDOWS[(program, family, seasonality)]
        # The cell lies in the window of `t` when t + first ≤ period ≤ t + final.
        low, high = shift(program, *period, -final), shift(program, *period, -first)
        for year in range(low[0], high[0] + 1):
            if low <= (year, annual) <= high:
                prints.append(Print((year, annual), ("benchmark",), last, True))
    return tuple(sorted(prints, key=lambda release: (release.t_max, release.kinds)))


def terminal(
    program: str, family: str | None, period: Period, *, state_rule: str = JOLTS_STATE_RULE
) -> int:
    """A cell's terminal revision: its last routine stage (C2).

    Args:
        program: A registry program.
        family: A family of the program.
        period: The cell's period: QCEW's terminal revision depends on its quarter.
        state_rule: The JOLTS state family's rule.

    Returns:
        CES 2, JOLTS 1 (the state family 0 under `interim`), BED 0, and QCEW `5 − quarter`.

    Raises:
        ValueError: The state rule is not one of `STATE_RULES`.
    """
    _check(state_rule)
    if program == "qcew":
        return 5 - period[1]
    if family == "state" and state_rule == "interim":
        return 0
    return _ROUTINE[(program, "national" if family == "state" else family)] - 1


def annual_period(program: str, family: str | None) -> int | None:
    """The period number of a family's annual event, M01 or Q1 (C4); `None` when it has none.

    Args:
        program: A registry program.
        family: A family of the program.

    Returns:
        1 for CES, the JOLTS national family and BED; `None` for QCEW and the JOLTS state family.
    """
    return 1 if (program, family) in _ANNUAL else None


def tolerated(
    program: str,
    family: str | None,
    seasonality: str,
    period: Period,
    t_max: Period,
    *,
    state_rule: str = JOLTS_STATE_RULE,
) -> bool:
    """Whether JOLTS's concurrent adjustment may move a cell at a routine national release (C2).

    Args:
        program: A registry program.
        family: The cell's family.
        seasonality: The cell's seasonality.
        period: The cell's period.
        t_max: The release's `t_max`.
        state_rule: The JOLTS state family's rule: the state family shares national's tolerance
            only under `national`.

    Returns:
        Whether the cell is a JOLTS SA cell older than `t_max−1`, of the national family or of
        the state family under `national`.

    Raises:
        ValueError: The state rule is not one of `STATE_RULES`.
    """
    _check(state_rule)
    if program != "jolts" or seasonality != "S":
        return False
    if family == "state" and state_rule == "interim":
        return False
    return period < shift(program, *t_max, -1)


def native_period(program: str, day: date) -> Period:
    """The native period a `ref_date` falls in: its month, or its quarter.

    Args:
        program: A registry program.
        day: A `ref_date`, such as a calendar release's or an event's `t_max_ref_date`.

    Returns:
        `(year, month)` for a monthly program, `(year, quarter)` for a quarterly one.
    """
    if REGISTRY[program].frequency == Frequency.MONTHLY:
        return day.year, day.month
    return day.year, (day.month - 1) // 3 + 1


def period_code(program: str, period: Period) -> str:
    """A period's native `period_code`: `M01`–`M12`, or `Q01`–`Q04`.

    Args:
        program: A registry program.
        period: The period.

    Returns:
        The code.
    """
    letter = "M" if REGISTRY[program].frequency == Frequency.MONTHLY else "Q"
    return f"{letter}{period[1]:02d}"


def _stages(program: str, family: str | None, t_max: Period, state_rule: str) -> int:
    """How many routine stages a release of `t_max` has: QCEW's depend on its quarter."""
    if program == "qcew":
        return 5 if t_max[1] == 1 else t_max[1]
    return terminal(program, family, t_max, state_rule=state_rule) + 1


def _cell(
    program: str,
    family: str | None,
    seasonality: str,
    period: Period,
    revision: int,
    window: bool,
) -> Cell:
    code, day = period_code(program, period), ref_date(program, *period)
    return Cell(family, seasonality, code, day, revision, window)


def _check(state_rule: str) -> None:
    if state_rule not in STATE_RULES:
        raise ValueError(f"state rule {state_rule!r} is not one of {STATE_RULES}")
```

- [x] **Step 4: Run the tests to see them pass**

```bash
P=packages/bls-stats/src/bls_stats
uv run --offline python -m pytest $P/tests/native/test_native_footprint.py -q --no-cov -p no:cacheprovider 2>&1 | tail -1
```

Expected: `19 passed`.

- [x] **Step 5: Stage and run the producer gate**

```bash
P=packages/bls-stats/src/bls_stats
git add $P/native/footprint.py $P/tests/native/test_native_footprint.py
```

Run the producer gate (Conventions). Expected: `756 passed, 7 deselected`, and the gate's
other lines.

- [x] **Step 6: Commit**

```bash
git diff --cached --name-status
git commit -m "Stage each release's footprint and its inverse, prints_of (plan 30, Task 1)"
```

---

### Task 2: The event's footprint columns, and the ledger's struct type (C4, C6)

`ledger/release_event` gains its three footprint columns, each a list of structs, created with the
table (C6). The real root has no `ledger/release_event` (Task 0 Step 2), and S2.2c creates it
after this stage, so the columns are declared with the others and need no migration. The clones
under `data/s2.2b/` hold the old schema; they are the owner's, and this plan never opens them.
- **`capture.ledger.StructArray(fields)`** declares `array<struct<…>>` with its fields, in
  `Columns`' own form. Its Delta type declares the elements nullable (owner default 11): deltalake
  1.6.5's append cannot cast a polars list of structs, whose elements are always nullable, into a
  non-null-element array, and `create_table` and `write_table` append (Findings). `array<string>`
  keeps its non-null elements.
- **`native.events`** declares `FOOTPRINT_CELL` (Task 1's `Cell`) and `OBSERVED_CELL`
  (`ObservedCell`: one data vintage's first prints and revisions of one cell), and
  `FOOTPRINT_KINDS`, the kinds that carry each column: `expected_footprint` and
  `footprint_divergence` on `routine`, `observed_footprint` on `routine` and `out_of_cycle`.
  `check_event` refuses a column set on any other kind.
- **`ReleaseEvent`** gains the three fields, each `None` by default, and `from_row`, the inverse of
  `row`, which `bind.stored_events` now calls. A `routine` event's divergence is empty, not null,
  when it has none; Task 7 writes it.

**Files:**
- Modify: `$P/capture/ledger.py`, `$P/native/events.py`, `$P/native/bind.py`
- Modify: `$P/tests/capture/test_capture_ledger.py`, `$P/tests/native/test_native_events.py`

**Interfaces:**
- Consumes: Task 1's `native.footprint.Cell`.
- Produces:
  - `capture.ledger.StructArray(fields: Columns)`, frozen; `Columns` is now
    `tuple[tuple[str, str | StructArray, bool], ...]`;
  - `native.events.FOOTPRINT_CELL` and `OBSERVED_CELL`, each a `StructArray`;
  - `native.events.FOOTPRINT_KINDS: dict[str, tuple[str, ...]]`;
  - `native.events.ObservedCell(file_vintage_id: str, geography_family: str | None,
    seasonality: str, period_code: str, ref_date: date, first_prints: int, revisions: int)`,
    frozen;
  - `ReleaseEvent.expected_footprint: tuple[Cell, ...] | None`, `observed_footprint:
    tuple[ObservedCell, ...] | None` and `footprint_divergence: tuple[ObservedCell, ...] | None`,
    each defaulting to `None`;
  - `ReleaseEvent.from_row(row: Mapping[str, Any]) -> ReleaseEvent`.

- [x] **Step 1: Write the failing tests**

In `packages/bls-stats/src/bls_stats/tests/capture/test_capture_ledger.py`, replace:

```python

import hashlib
import json
from datetime import UTC, datetime, timedelta

import polars as pl
import pytest
```

with:

```python

import hashlib
import json
from datetime import UTC, date, datetime, timedelta

import polars as pl
import pytest
```

In `packages/bls-stats/src/bls_stats/tests/capture/test_capture_ledger.py`, replace:

```python
    Baseline,
    Ledger,
    LedgerState,
    create_table,
    fetch_log_row,
    file_vintage_id,
```

with:

```python
    Baseline,
    Ledger,
    LedgerState,
    StructArray,
    create_table,
    fetch_log_row,
    file_vintage_id,
```

In `packages/bls-stats/src/bls_stats/tests/capture/test_capture_ledger.py`, replace:

```python
    table = read_table(uri).select(name for name, _, _ in columns)
    assert table.schema == polars_schema(columns)
    assert table.to_dicts() == [row]
```

with:

```python
    table = read_table(uri).select(name for name, _, _ in columns)
    assert table.schema == polars_schema(columns)
    assert table.to_dicts() == [row]


def test_a_struct_array_keeps_its_field_types_and_a_null_apart_from_an_empty_list(
    tmp_path,
) -> None:
    """Merge stage S2.3 C6: `array<struct<…>>`, declared per column with its fields."""
    cell = StructArray(
        (
            ("family", "string", True),
            ("ref_date", "date", False),
            ("revision", "short", False),
            ("window", "boolean", False),
        )
    )
    columns = (("id", "string", False), ("cells", cell, True))
    uri = str(tmp_path / "table")
    create_table(uri, columns)
    one = {"family": None, "ref_date": date(2026, 8, 12), "revision": 2, "window": True}
    rows = [
        {"id": "null", "cells": None},
        {"id": "empty", "cells": []},
        {"id": "two", "cells": [one, {**one, "family": "state", "window": False}]},
    ]
    write_table(uri, columns, rows)
    table = read_table(uri).sort("id")
    assert table.schema == polars_schema(columns)
    assert polars_schema(columns)["cells"] == pl.List(
        pl.Struct(
            {"family": pl.String, "ref_date": pl.Date, "revision": pl.Int16, "window": pl.Boolean}
        )
    )
    assert table.to_dicts() == [rows[1], rows[0], rows[2]]
    (field,) = [
        f for f in json.loads(DeltaTable(uri).schema().to_json())["fields"] if f["name"] == "cells"
    ]
    assert field["type"]["containsNull"] is True  # deltalake 1.6.5 appends no non-null struct
    struct = field["type"]["elementType"]
    assert [(f["name"], f["type"], f["nullable"]) for f in struct["fields"]] == list(cell.fields)
```

In `packages/bls-stats/src/bls_stats/tests/native/test_native_events.py`, replace:

```python
"""`ledger/release_event` (merge stage S2.2 C3) on a `tmp_path` root."""

import hashlib
import json
from dataclasses import replace
from datetime import UTC, date, datetime

import pytest
from bls_stats.capture.layout import RELEASE_EVENT, location
from bls_stats.native.events import (
    RELEASE_EVENT_COLUMNS,
    EventConflict,
    EventError,
    ReleaseEvent,
    put_event,
    release_events,
)
from deltalake import DeltaTable

T = datetime(2026, 10, 2, 12, 30, tzinfo=UTC)  # 08:30 in New York
```

with:

```python
"""`ledger/release_event` (merge stage S2.2 C3; S2.3 C2, C6) on a `tmp_path` root."""

import hashlib
import json
from dataclasses import replace
from datetime import UTC, date, datetime

import polars as pl
import pytest
from bls_stats.capture.layout import RELEASE_EVENT, location
from bls_stats.capture.ledger import StructArray
from bls_stats.native.events import (
    RELEASE_EVENT_COLUMNS,
    EventConflict,
    EventError,
    ObservedCell,
    ReleaseEvent,
    put_event,
    release_events,
)
from bls_stats.native.footprint import footprint
from deltalake import DeltaTable

T = datetime(2026, 10, 2, 12, 30, tzinfo=UTC)  # 08:30 in New York
```

In `packages/bls-stats/src/bls_stats/tests/native/test_native_events.py`, replace:

```python
)


def _declared(uri: str) -> list[tuple[str, str, bool]]:
    """A Delta table's schema as its log holds it, its string arrays written `array<string>`."""
    fields = json.loads(DeltaTable(uri).schema().to_json())["fields"]
    return [
        (f["name"], f["type"] if isinstance(f["type"], str) else "array<string>", f["nullable"])
        for f in fields
    ]


def test_the_table_reads_back_in_its_declared_schema(tmp_path) -> None:
```

with:

```python
)


def _declared(uri: str) -> list[tuple[str, object, bool]]:
    """A Delta table's schema as its log holds it, each type in its declared form."""
    fields = json.loads(DeltaTable(uri).schema().to_json())["fields"]
    return [(f["name"], _kind(f["type"]), f["nullable"]) for f in fields]


def _kind(kind: str | dict) -> object:
    """A field's type: a primitive's name, `array<string>`, or a `StructArray`."""
    if isinstance(kind, str):
        return kind
    element = kind["elementType"]
    if isinstance(element, str):
        return f"array<{element}>"
    return StructArray(tuple((f["name"], f["type"], f["nullable"]) for f in element["fields"]))


def test_the_table_reads_back_in_its_declared_schema(tmp_path) -> None:
```

In `packages/bls-stats/src/bls_stats/tests/native/test_native_events.py`, replace:

```python
    assert not (tmp_path / "ledger").exists()


def test_release_events_reads_one_program_in_knowledge_time_order(tmp_path) -> None:
    root = str(tmp_path)
    seed = ReleaseEvent("ces", "seed", datetime(2026, 9, 23, 22, 46, tzinfo=UTC), "seed")
```

with:

```python
    assert not (tmp_path / "ledger").exists()


def test_the_footprint_columns_round_trip_their_types_and_a_null_apart_from_empty(
    tmp_path,
) -> None:
    root = str(tmp_path)
    observed = ObservedCell("a" * 64, None, "S", "M09", date(2026, 9, 12), 149, 0)
    event = replace(
        ROUTINE,
        expected_footprint=footprint("ces", (), (2026, 9), None),
        observed_footprint=(
            observed,
            replace(observed, period_code="M08", ref_date=date(2026, 8, 12)),
        ),
        footprint_divergence=(),
    )
    seed = ReleaseEvent("ces", "seed", datetime(2026, 9, 23, 22, 46, tzinfo=UTC), "seed")
    for each in (event, event, seed):  # a re-merge of the same event changes nothing
        put_event(root, each)
    stored = release_events(root, "ces")
    assert stored["release_event_id"].to_list() == [seed.release_event_id, event.release_event_id]
    assert [ReleaseEvent.from_row(row) for row in stored.iter_rows(named=True)] == [seed, event]
    assert stored["footprint_divergence"].to_list() == [None, []]  # null for a seed, empty here
    cell = stored.schema["expected_footprint"].inner
    assert (cell.to_schema()["revision"], cell.to_schema()["ref_date"]) == (pl.Int16, pl.Date)
    assert cell.to_schema()["window"] == pl.Boolean
    assert stored.schema["observed_footprint"].inner.to_schema()["revisions"] == pl.Int64


@pytest.mark.parametrize(
    ("kind", "column"),
    [
        ("seed", "expected_footprint"),
        ("seed", "observed_footprint"),
        ("out_of_cycle", "expected_footprint"),
        ("out_of_cycle", "footprint_divergence"),
        ("announcement", "observed_footprint"),
    ],
)
def test_only_the_kinds_that_carry_a_footprint_column_may_set_it(tmp_path, kind, column) -> None:
    event = ReleaseEvent("ces", kind, T, "scheduled", **{column: ()})
    with pytest.raises(EventError, match=f"{column} is null on a {kind} event"):
        put_event(str(tmp_path), event)
    assert not (tmp_path / "ledger").exists()
    if kind == "out_of_cycle":  # its data vintages' changes are recorded
        put_event(str(tmp_path), replace(event, **{column: None}, observed_footprint=()))


def test_release_events_reads_one_program_in_knowledge_time_order(tmp_path) -> None:
    root = str(tmp_path)
    seed = ReleaseEvent("ces", "seed", datetime(2026, 9, 23, 22, 46, tzinfo=UTC), "seed")
```

- [x] **Step 2: Run them to see them fail**

```bash
P=packages/bls-stats/src/bls_stats
uv run --offline python -m pytest $P/tests/capture/test_capture_ledger.py $P/tests/native/test_native_events.py -q --no-cov -p no:cacheprovider 2>&1 | grep -E "^E +[a-zA-Z.]*Error|^[0-9]+ (error|failed|passed)"
```

Expected: two collection errors:

```text
E   ImportError: cannot import name 'StructArray' from 'bls_stats.capture.ledger'
E   ImportError: cannot import name 'StructArray' from 'bls_stats.capture.ledger'
2 errors
```

- [x] **Step 3: Declare the struct type and the three columns**

In `packages/bls-stats/src/bls_stats/capture/ledger.py`, replace:

```python
`release_calendar` and `ingest_ledger`, and stage S2.1's `finding` and `finding_policy` are
written through the same functions (`create_table`, `write_table`, `read_table`). Stage S2.2's
native tables are declared the same way, with four more types, a list of strings among them,
and a partition by two columns (`bls_stats.native`).
"""

from __future__ import annotations
```

with:

```python
`release_calendar` and `ingest_ledger`, and stage S2.1's `finding` and `finding_policy` are
written through the same functions (`create_table`, `write_table`, `read_table`). Stage S2.2's
native tables are declared the same way, with four more types, a list of strings among them,
and a partition by two columns (`bls_stats.native`). Stage S2.3 adds a list of structs
(`StructArray`), for `ledger/release_event`'s footprints.
"""

from __future__ import annotations
```

In `packages/bls-stats/src/bls_stats/capture/ledger.py`, replace:

```python
import polars as pl
from deltalake import DeltaTable, Field, Schema
from deltalake.exceptions import TableNotFoundError
from deltalake.schema import ArrayType, PrimitiveType

from bls_stats.capture.layout import FETCH_LOG, FILE_VINTAGE, blob_key, location

Columns = tuple[tuple[str, str, bool], ...]
"""A table's declared columns: `(name, Delta type, nullable)` for each column. The type is a Delta
primitive type's name, or `array<string>`: a list of non-null strings (merge stage S2.2)."""

FILE_VINTAGE_COLUMNS: Columns = (
    ("file_vintage_id", "string", False),
```

with:

```python
import polars as pl
from deltalake import DeltaTable, Field, Schema
from deltalake.exceptions import TableNotFoundError
from deltalake.schema import ArrayType, PrimitiveType, StructType

from bls_stats.capture.layout import FETCH_LOG, FILE_VINTAGE, blob_key, location


@dataclass(frozen=True)
class StructArray:
    """`array<struct<…>>`: a list of structs, declared with its fields (merge stage S2.3 C6).

    Its elements are declared nullable in Delta, though no writer writes a null one: a polars
    list's elements are always nullable, and deltalake 1.6.5 cannot cast a list of such structs
    to non-null ones on an append.

    Attributes:
        fields: The struct's fields, declared as a table's columns are: name, Delta primitive
            type, nullable.
    """

    fields: Columns


Columns = tuple[tuple[str, str | StructArray, bool], ...]
"""A table's declared columns: `(name, Delta type, nullable)` for each column. The type is a Delta
primitive type's name; `array<string>`, a list of non-null strings (merge stage S2.2); or a
`StructArray`, a list of structs (merge stage S2.3)."""

FILE_VINTAGE_COLUMNS: Columns = (
    ("file_vintage_id", "string", False),
```

In `packages/bls-stats/src/bls_stats/capture/ledger.py`, replace:

```python
        columns: The table's declared columns.

    Returns:
        Each column's polars type, in order: a timestamp is microseconds in UTC, and
        `array<string>` a list of strings.
    """
    return pl.Schema({name: _POLARS[kind] for name, kind, _ in columns})


def empty_table(columns: Columns) -> pl.DataFrame:
```

with:

```python
        columns: The table's declared columns.

    Returns:
        Each column's polars type, in order: a timestamp is microseconds in UTC,
        `array<string>` a list of strings, and a `StructArray` a list of structs.
    """
    return pl.Schema({name: _polars_type(kind) for name, kind, _ in columns})


def empty_table(columns: Columns) -> pl.DataFrame:
```

In `packages/bls-stats/src/bls_stats/capture/ledger.py`, replace:

```python
        return None


def _delta_type(kind: str) -> PrimitiveType | ArrayType:
    """A declared type's Delta type: `array<string>` is a list of non-null strings."""
    if kind == "array<string>":
        return ArrayType(PrimitiveType("string"), contains_null=False)
    return PrimitiveType(kind)
```

with:

```python
        return None


def _polars_type(kind: str | StructArray) -> pl.DataType:
    """A declared type's polars type."""
    if isinstance(kind, StructArray):
        return pl.List(pl.Struct({name: _POLARS[field] for name, field, _ in kind.fields}))
    return _POLARS[kind]


def _delta_type(kind: str | StructArray) -> PrimitiveType | ArrayType:
    """A declared type's Delta type: an `array<string>` holds no null element, and a
    `StructArray`'s elements are declared nullable (see `StructArray`)."""
    if isinstance(kind, StructArray):
        fields = [Field(n, PrimitiveType(t), nullable=null) for n, t, null in kind.fields]
        return ArrayType(StructType(fields), contains_null=True)
    if kind == "array<string>":
        return ArrayType(PrimitiveType("string"), contains_null=False)
    return PrimitiveType(kind)
```

In `packages/bls-stats/src/bls_stats/native/events.py`, replace:

```python

Each row is one release event: its primary kind (P1's `archive` and P8's `announcement`
included) and secondary kinds, its instant `knowledge_time` with that instant's source and
flags, and its clocks. The table is partitioned by `program`. Its three footprint columns are
not declared: stage S2.3 adds them with `DeltaTable.alter.add_columns`, and older rows read them
as null.

- **The id** is the hex SHA-256 of `program|release_kind|knowledge_time`, with the instant in
  ISO 8601 UTC with microseconds, as `file_vintage_id` writes it. For an `archive` event that is
  P1's (`program`, `knowledge_time`) pair, and for an archived `announcement` P8's triple.
- **`put_event`** upserts one event by its id, through a Delta merge. A row that already holds
  the id keeps its `knowledge_time_source`: a different one raises `EventConflict`. Every other
  column takes the new value, so an event's clocks and kinds may change as more inputs bind to it
  (P1) or as stage S2.3's `classify` assigns its kinds.
- **`release_events`** reads one program's events in `knowledge_time` order (M4).

Binding a vintage to an event, and deciding the event's kind and instant, is
`bls_stats.native.bind`'s: this module writes the events its callers give it.
"""

import hashlib
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any
from zoneinfo import ZoneInfo
```

with:

```python

Each row is one release event: its primary kind (P1's `archive` and P8's `announcement`
included) and secondary kinds, its instant `knowledge_time` with that instant's source and
flags, and its clocks. The table is partitioned by `program`.

Its three footprint columns (merge stage S2.3 C2, C6) are lists of structs, created with the
table:
- `expected_footprint`: the cells a `routine` event stages (`native.footprint.Cell`);
- `observed_footprint`: what each data vintage of a `routine` or `out_of_cycle` event changed,
  per cell (`ObservedCell`);
- `footprint_divergence`: the observed cells a `routine` event revised outside its footprint.

Each is null on the kinds that carry none, and a `routine` event's divergence is empty, not
null, when it has none.

- **The id** is the hex SHA-256 of `program|release_kind|knowledge_time`, with the instant in
  ISO 8601 UTC with microseconds, as `file_vintage_id` writes it. For an `archive` event that is
  P1's (`program`, `knowledge_time`) pair, and for an archived `announcement` P8's triple.
- **`put_event`** upserts one event by its id, through a Delta merge. A row that already holds
  the id keeps its `knowledge_time_source`: a different one raises `EventConflict`. Every other
  column takes the new value, so an event's clocks, kinds and footprints may change as more
  inputs bind to it (P1) and as its data vintages are classified (merge stage S2.3 C4, C6).
- **`release_events`** reads one program's events in `knowledge_time` order (M4), and
  `ReleaseEvent.from_row` turns a row back into an event.

Binding a vintage to an event, and deciding the event's kind and instant, is
`bls_stats.native.bind`'s: this module writes the events its callers give it.
"""

import hashlib
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime
from typing import Any
from zoneinfo import ZoneInfo
```

In `packages/bls-stats/src/bls_stats/native/events.py`, replace:

```python
from deltalake import DeltaTable

from bls_stats.capture.layout import RELEASE_EVENT, location
from bls_stats.capture.ledger import Columns, create_table, empty_table, polars_schema, read_table
from bls_stats.registry import REGISTRY

RELEASE_KINDS: tuple[str, ...] = ("seed", "routine", "out_of_cycle", "archive", "announcement")
```

with:

```python
from deltalake import DeltaTable

from bls_stats.capture.layout import RELEASE_EVENT, location
from bls_stats.capture.ledger import (
    Columns,
    StructArray,
    create_table,
    empty_table,
    polars_schema,
    read_table,
)
from bls_stats.native.footprint import Cell
from bls_stats.registry import REGISTRY

RELEASE_KINDS: tuple[str, ...] = ("seed", "routine", "out_of_cycle", "archive", "announcement")
```

In `packages/bls-stats/src/bls_stats/native/events.py`, replace:

```python
GEOGRAPHY_FAMILIES: tuple[str, ...] = ("national", "state")
"""`geography_family`'s values, which only a `jolts` event carries (Req 10)."""

RELEASE_EVENT_COLUMNS: Columns = (
    ("release_event_id", "string", False),
    ("program", "string", False),
```

with:

```python
GEOGRAPHY_FAMILIES: tuple[str, ...] = ("national", "state")
"""`geography_family`'s values, which only a `jolts` event carries (Req 10)."""

FOOTPRINT_CELL = StructArray(
    (
        ("geography_family", "string", True),
        ("seasonality", "string", False),
        ("period_code", "string", False),
        ("ref_date", "date", False),
        ("revision", "short", False),
        ("window", "boolean", False),
    )
)
"""`expected_footprint`'s element: one cell a release stages (merge stage S2.3 C2)."""

OBSERVED_CELL = StructArray(
    (
        ("file_vintage_id", "string", False),
        ("geography_family", "string", True),
        ("seasonality", "string", False),
        ("period_code", "string", False),
        ("ref_date", "date", False),
        ("first_prints", "long", False),
        ("revisions", "long", False),
    )
)
"""The element of `observed_footprint` and `footprint_divergence`: one data vintage's changes to
one cell (merge stage S2.3 C6)."""

FOOTPRINT_KINDS: dict[str, tuple[str, ...]] = {
    "expected_footprint": ("routine",),
    "observed_footprint": ("routine", "out_of_cycle"),
    "footprint_divergence": ("routine",),
}
"""The kinds of event that carry each footprint column; every other kind's is null (S2.3 C2, C6)."""

RELEASE_EVENT_COLUMNS: Columns = (
    ("release_event_id", "string", False),
    ("program", "string", False),
```

In `packages/bls-stats/src/bls_stats/native/events.py`, replace:

```python
    ("scheduled_at", "timestamp", True),
    ("first_observed_at", "timestamp", True),
    ("http_last_modified", "timestamp", True),
)
"""`ledger/release_event`'s declared columns (C3), in order: name, Delta type, nullable."""

_EASTERN = ZoneInfo("America/New_York")
_CLOCKS = ("scheduled_at", "first_observed_at", "http_last_modified")
```

with:

```python
    ("scheduled_at", "timestamp", True),
    ("first_observed_at", "timestamp", True),
    ("http_last_modified", "timestamp", True),
    ("expected_footprint", FOOTPRINT_CELL, True),
    ("observed_footprint", OBSERVED_CELL, True),
    ("footprint_divergence", OBSERVED_CELL, True),
)
"""`ledger/release_event`'s declared columns (C3; S2.3 C2, C6), in order: name, Delta type,
nullable."""

_EASTERN = ZoneInfo("America/New_York")
_CLOCKS = ("scheduled_at", "first_observed_at", "http_last_modified")
```

In `packages/bls-stats/src/bls_stats/native/events.py`, replace:

```python


@dataclass(frozen=True)
class ReleaseEvent:
    """One release event, before `put_event` writes it (Req 10, as P1 and P8 amend it).

```

with:

```python


@dataclass(frozen=True)
class ObservedCell:
    """What one data vintage changed in one cell (merge stage S2.3 C6).

    Attributes:
        file_vintage_id: The vintage.
        geography_family: The cell's family: `national` or `state` for JOLTS, else `None`.
        seasonality: `S` or `U`.
        period_code: The cell's native period, such as `M08`.
        ref_date: That period's `ref_date`.
        first_prints: Its `first_print` rows.
        revisions: Its revisions of existing cells: its `revised`, `reinstated`, `suppressed`
            and `unsuppressed` rows.
    """

    file_vintage_id: str
    geography_family: str | None
    seasonality: str
    period_code: str
    ref_date: date
    first_prints: int
    revisions: int


@dataclass(frozen=True)
class ReleaseEvent:
    """One release event, before `put_event` writes it (Req 10, as P1 and P8 amend it).

```

In `packages/bls-stats/src/bls_stats/native/events.py`, replace:

```python
        scheduled_at: The calendar's instant, if one supplied `knowledge_time`.
        first_observed_at: The capture instant of the event's input vintage.
        http_last_modified: That vintage's `Last-Modified`.
    """

    program: str
```

with:

```python
        scheduled_at: The calendar's instant, if one supplied `knowledge_time`.
        first_observed_at: The capture instant of the event's input vintage.
        http_last_modified: That vintage's `Last-Modified`.
        expected_footprint: The cells a `routine` event stages; `None` on the other kinds.
        observed_footprint: What each data vintage of a `routine` or `out_of_cycle` event
            changed, per cell; `None` on the other kinds.
        footprint_divergence: The observed cells a `routine` event revised outside its
            footprint; `None` on the other kinds.
    """

    program: str
```

In `packages/bls-stats/src/bls_stats/native/events.py`, replace:

```python
    scheduled_at: datetime | None = None
    first_observed_at: datetime | None = None
    http_last_modified: datetime | None = None

    @property
    def release_event_id(self) -> str:
```

with:

```python
    scheduled_at: datetime | None = None
    first_observed_at: datetime | None = None
    http_last_modified: datetime | None = None
    expected_footprint: tuple[Cell, ...] | None = None
    observed_footprint: tuple[ObservedCell, ...] | None = None
    footprint_divergence: tuple[ObservedCell, ...] | None = None

    @property
    def release_event_id(self) -> str:
```

In `packages/bls-stats/src/bls_stats/native/events.py`, replace:

```python
            "scheduled_at": self.scheduled_at,
            "first_observed_at": self.first_observed_at,
            "http_last_modified": self.http_last_modified,
        }


def check_event(event: ReleaseEvent) -> None:
```

with:

```python
            "scheduled_at": self.scheduled_at,
            "first_observed_at": self.first_observed_at,
            "http_last_modified": self.http_last_modified,
            "expected_footprint": _structs(self.expected_footprint),
            "observed_footprint": _structs(self.observed_footprint),
            "footprint_divergence": _structs(self.footprint_divergence),
        }

    @classmethod
    def from_row(cls, row: Mapping[str, Any]) -> "ReleaseEvent":
        """An event from a `ledger/release_event` row, the inverse of `row`.

        Args:
            row: A row keyed by `RELEASE_EVENT_COLUMNS`' names.

        Returns:
            The event as stored: its clocks, flags, `t_max_*` and footprints as `put_event`
            last wrote them.
        """
        return cls(
            program=row["program"],
            release_kind=row["release_kind"],
            knowledge_time=row["knowledge_time"],
            knowledge_time_source=row["knowledge_time_source"],
            secondary_kinds=tuple(row["secondary_kinds"]),
            geography_family=row["geography_family"],
            t_max_period_code=row["t_max_period_code"],
            t_max_ref_date=row["t_max_ref_date"],
            knowledge_time_flags=tuple(row["knowledge_time_flags"]),
            scheduled_at=row["scheduled_at"],
            first_observed_at=row["first_observed_at"],
            http_last_modified=row["http_last_modified"],
            expected_footprint=_cells(Cell, row["expected_footprint"]),
            observed_footprint=_cells(ObservedCell, row["observed_footprint"]),
            footprint_divergence=_cells(ObservedCell, row["footprint_divergence"]),
        )


def check_event(event: ReleaseEvent) -> None:
```

In `packages/bls-stats/src/bls_stats/native/events.py`, replace:

```python
    Raises:
        EventError: An unknown program, kind, source, secondary kind or flag; a geography
            family off a `jolts` event; half a `t_max` pair; a naive or non-datetime instant;
            an `archive` event carrying `correction` (P2); or an `announcement` with a `t_max`
            or a secondary kind (P8). The message names every problem found.
    """
    problems = [
        *_member("program", event.program, tuple(REGISTRY)),
```

with:

```python
    Raises:
        EventError: An unknown program, kind, source, secondary kind or flag; a geography
            family off a `jolts` event; half a `t_max` pair; a naive or non-datetime instant;
            an `archive` event carrying `correction` (P2); an `announcement` with a `t_max`
            or a secondary kind (P8); or a footprint column set on a kind that carries none
            (`FOOTPRINT_KINDS`). The message names every problem found.
    """
    problems = [
        *_member("program", event.program, tuple(REGISTRY)),
```

In `packages/bls-stats/src/bls_stats/native/events.py`, replace:

```python
        problems.append("an archive event never carries correction (P2)")
    if event.release_kind == "announcement" and (code is not None or event.secondary_kinds):
        problems.append("an announcement carries no t_max and no secondary kind (P8)")
    if problems:
        raise EventError(
            f"release event ({event.program}, {event.release_kind}): " + "; ".join(problems)
```

with:

```python
        problems.append("an archive event never carries correction (P2)")
    if event.release_kind == "announcement" and (code is not None or event.secondary_kinds):
        problems.append("an announcement carries no t_max and no secondary kind (P8)")
    for column, kinds in FOOTPRINT_KINDS.items():
        if getattr(event, column) is not None and event.release_kind not in kinds:
            problems.append(f"{column} is null on a {event.release_kind} event")
    if problems:
        raise EventError(
            f"release event ({event.program}, {event.release_kind}): " + "; ".join(problems)
```

In `packages/bls-stats/src/bls_stats/native/events.py`, replace:

```python
    return table.select(name for name, _, _ in RELEASE_EVENT_COLUMNS)


def _member(name: str, value: object, allowed: tuple[str, ...]) -> list[str]:
    return [] if value in allowed else [f"{name} {value!r} is not one of {allowed}"]

```

with:

```python
    return table.select(name for name, _, _ in RELEASE_EVENT_COLUMNS)


def _structs(cells: tuple[Cell | ObservedCell, ...] | None) -> list[dict[str, Any]] | None:
    return None if cells is None else [asdict(cell) for cell in cells]


def _cells(kind: type, values: list[dict[str, Any]] | None) -> tuple | None:
    return None if values is None else tuple(kind(**value) for value in values)


def _member(name: str, value: object, allowed: tuple[str, ...]) -> list[str]:
    return [] if value in allowed else [f"{name} {value!r} is not one of {allowed}"]

```

In `packages/bls-stats/src/bls_stats/native/bind.py`, replace:

```python
        program: A registry program.

    Returns:
        Each event as stored: its clocks, flags and `t_max_*` as `put_event` last wrote them.
    """
    events = {}
    for row in release_events(root, program).iter_rows(named=True):
        event = ReleaseEvent(
            program=row["program"],
            release_kind=row["release_kind"],
            knowledge_time=row["knowledge_time"],
            knowledge_time_source=row["knowledge_time_source"],
            secondary_kinds=tuple(row["secondary_kinds"]),
            geography_family=row["geography_family"],
            t_max_period_code=row["t_max_period_code"],
            t_max_ref_date=row["t_max_ref_date"],
            knowledge_time_flags=tuple(row["knowledge_time_flags"]),
            scheduled_at=row["scheduled_at"],
            first_observed_at=row["first_observed_at"],
            http_last_modified=row["http_last_modified"],
        )
        events[event.release_event_id] = event
    return events

```

with:

```python
        program: A registry program.

    Returns:
        Each event as stored (`ReleaseEvent.from_row`): its clocks, flags, `t_max_*` and
        footprints as `put_event` last wrote them.
    """
    events = {}
    for row in release_events(root, program).iter_rows(named=True):
        event = ReleaseEvent.from_row(row)
        events[event.release_event_id] = event
    return events

```

- [x] **Step 4: Run the tests to see them pass**

```bash
P=packages/bls-stats/src/bls_stats
uv run --offline python -m pytest $P/tests/capture/test_capture_ledger.py $P/tests/native/test_native_events.py -q --no-cov -p no:cacheprovider 2>&1 | tail -1
```

Expected: `40 passed`.

- [x] **Step 5: Stage and run the producer gate**

```bash
P=packages/bls-stats/src/bls_stats
git add $P/capture/ledger.py $P/native/events.py $P/native/bind.py $P/tests/capture/test_capture_ledger.py $P/tests/native/test_native_events.py
```

Run the producer gate (Conventions). Expected: `763 passed, 7 deselected`, and the gate's
other lines.

- [x] **Step 6: Commit**

```bash
git diff --cached --name-status
git commit -m "Declare release_event's three footprint columns as lists of structs (plan 30, Task 2)"
```

---

### Task 3: The counter expressions, and `commit`'s counter contract (C5)

`native/counters.py` computes a row's two counters as column expressions: never by a join, and
never by copying the rows (C5, C12).
- **`revision`** is the row's stage in the routine footprint at its event's `t_max_*`: the periods
  back from `t_max_*`, clamped to 0 and to the row's terminal revision (per quarter for QCEW, per
  family for JOLTS under the state rule). A `routine` event uses its own footprint; the `seed`
  event and an `out_of_cycle` event use the routine footprint at their `t_max_*`.
- **`benchmark`** counts the program's `routine` events with `benchmark` among their kinds, at or
  before the row's event by `knowledge_time`, whose `expected_footprint` marks the row's cell
  `window`: one range test per counted event's window per (family, seasonality). A stored copy of
  the row's own event is replaced by the event given, so it counts once.

`commit`'s `counters` argument becomes a `Counters`, applied to the rows appended, after the
blocks; a replay appends nothing, so its counters are never recomputed. S2.2's frame of one row
per `STATE_KEY` retires (C5), with its duplicate check and `_with_counters`' join. Task 4's
`classify` builds the expressions; a commit without them still writes null counters, which the
S2.2-era commit tests rely on. `commit_archive` is unchanged (S2.3b).

The tests pin C5's worked examples, the count's `knowledge_time` bound, JOLTS's two families under
each state rule, and a sweep over every staged cell of 2025–2026 that the expressions agree with
Task 1's `footprint`, which computes them apart.

**Files:**
- Create: `$P/native/counters.py`
- Modify: `$P/native/commit.py`
- Create: `$P/tests/native/test_native_counters.py`
- Modify: `$P/tests/native/test_native_commit.py`, `$P/tests/native/test_native_reads.py`

**Interfaces:**
- Consumes: Task 1's `FAMILY`, `JOLTS_STATE_RULE`, `native_period`, `terminal`, `footprint` and
  `annual_period`; Task 2's `ReleaseEvent.expected_footprint`.
- Produces:
  - `native.counters.Counters(revision: pl.Expr, benchmark: pl.Expr)`, frozen, with
    `apply(rows: pl.DataFrame) -> pl.DataFrame`, which sets both as `Int16` in place;
  - `native.counters.counters(event, events, *, state_rule=JOLTS_STATE_RULE) -> Counters`;
  - `native.commit.commit(root, diff, event=None, counters: Counters | None = None)`: `None`
    leaves the rows' counters null. `commit` no longer raises `ValueError` for a repeated key.

- [x] **Step 1: Write the failing tests**

Create `packages/bls-stats/src/bls_stats/tests/native/test_native_counters.py`:

```python
"""The counters (merge stage S2.3 C5): each of C5's examples, on rows without a store."""

from datetime import UTC, datetime

import polars as pl
import pytest
from bls_stats.core.periods import Period, ref_date
from bls_stats.native.counters import counters
from bls_stats.native.events import ReleaseEvent
from bls_stats.native.footprint import annual_period, footprint, period_code


def _event(
    program: str,
    kind: str,
    at: datetime,
    t_max: Period,
    kinds: tuple[str, ...] = (),
    family: str | None = None,
) -> ReleaseEvent:
    """A declared event: its `t_max_*`, and a `routine` event's kinds and expected footprint."""
    source = {"seed": "seed", "routine": "scheduled", "out_of_cycle": "observed"}[kind]
    return ReleaseEvent(
        program,
        kind,
        at,
        source,
        secondary_kinds=kinds,
        geography_family=family,
        t_max_period_code=period_code(program, t_max),
        t_max_ref_date=ref_date(program, *t_max),
        expected_footprint=footprint(program, kinds, t_max, family) if kind == "routine" else None,
    )


CES_SEED = _event("ces", "seed", datetime(2026, 9, 23, 22, 46, tzinfo=UTC), (2026, 8))
CPI_DAY = _event("ces", "out_of_cycle", datetime(2026, 10, 15, 12, 30, tzinfo=UTC), (2026, 9))
BED_Q1 = _event(
    "bed", "routine", datetime(2026, 10, 28, 14, 0, tzinfo=UTC), (2026, 1), ("benchmark",)
)
FEB_2027 = _event(
    "ces", "routine", datetime(2027, 2, 5, 13, 30, tzinfo=UTC), (2027, 1), ("benchmark",)
)
FEB_2028 = _event(
    "ces", "routine", datetime(2028, 2, 4, 13, 30, tzinfo=UTC), (2028, 1), ("benchmark",)
)
QCEW_Q1 = _event("qcew", "routine", datetime(2027, 9, 8, 14, 0, tzinfo=UTC), (2027, 1))


def _counted(
    event: ReleaseEvent,
    events: list[ReleaseEvent],
    cells: list[tuple[str, Period]],
    *,
    geography: str = "national",
    state_rule: str = "interim",
) -> list[tuple[int, int]]:
    """Each cell's (`revision`, `benchmark`) on a row the event writes."""
    program = event.program
    rows = pl.DataFrame(
        {
            "program": [program] * len(cells),
            "geographic_type": [geography] * len(cells),
            "seasonality": [seasonality for seasonality, _ in cells],
            "ref_date": [ref_date(program, *period) for _, period in cells],
        }
    )
    applied = counters(event, events, state_rule=state_rule).apply(rows)
    assert applied.schema["revision"] == applied.schema["benchmark"] == pl.Int16
    return applied.select("revision", "benchmark").rows()


EXAMPLES = {
    "a CES seed at Aug 2026": (
        CES_SEED,
        [],
        {
            ("U", (2026, 9)): (0, 0),  # newer than t_max
            ("U", (2026, 8)): (0, 0),
            ("U", (2026, 7)): (1, 0),
            ("S", (2026, 6)): (2, 0),
            ("S", (2019, 3)): (2, 0),
        },
    ),
    "a CES out-of-cycle event on CPI day, Sep 2026 in force": (
        CPI_DAY,
        [CES_SEED],
        {("S", (2026, 9)): (0, 0), ("S", (2026, 8)): (1, 0)},
    ),
    "BED's Q1 2026 benchmark": (
        BED_Q1,
        [],
        {
            ("U", (2026, 1)): (0, 0),
            ("U", (2025, 1)): (0, 1),
            ("U", (2025, 4)): (0, 1),
            ("U", (2024, 4)): (0, 0),
            ("S", (2021, 1)): (0, 1),
            ("S", (2025, 4)): (0, 1),
            ("S", (2020, 4)): (0, 0),
        },
    ),
    "CES's Jan 2027 benchmark": (
        FEB_2027,
        [CES_SEED],
        {
            ("U", (2027, 1)): (0, 0),
            ("S", (2026, 12)): (1, 0),
            ("U", (2026, 11)): (2, 0),
            ("U", (2026, 10)): (2, 1),
            ("S", (2026, 10)): (2, 1),
            ("U", (2025, 3)): (2, 0),  # outside the NSA window: a divergence warn if changed
            ("S", (2025, 3)): (2, 1),
        },
    ),
    "CES's Jan 2028 benchmark": (
        FEB_2028,
        [CES_SEED, FEB_2027],
        {("U", (2026, 12)): (2, 1), ("U", (2026, 10)): (2, 2), ("S", (2026, 10)): (2, 2)},
    ),
    "QCEW's Q1 2027 release": (
        QCEW_Q1,
        [],
        {
            ("U", (2027, 1)): (0, 0),
            ("U", (2026, 4)): (1, 0),
            ("U", (2026, 3)): (2, 0),
            ("U", (2026, 2)): (3, 0),
            ("U", (2026, 1)): (4, 0),
            ("U", (2025, 4)): (1, 0),  # beyond the reach: its quarter's terminal revision
        },
    ),
}


@pytest.mark.parametrize("name", EXAMPLES)
def test_each_of_c5s_examples(name) -> None:
    event, events, expected = EXAMPLES[name]
    assert _counted(event, events, list(expected)) == list(expected.values())


def test_the_count_takes_only_benchmark_events_up_to_the_rows_event() -> None:
    june = [("U", (2026, 6))]  # in the NSA windows of both CES benchmarks
    assert _counted(FEB_2027, [FEB_2027, FEB_2028], june) == [(2, 1)]  # a later one never counts
    assert _counted(FEB_2027, [FEB_2027], june) == [(2, 1)]  # its stored copy counts once
    assert _counted(CPI_DAY, [FEB_2027], june) == [(2, 0)]  # CPI day precedes the benchmark
    march = _event("ces", "out_of_cycle", datetime(2027, 3, 1, tzinfo=UTC), (2027, 1))
    assert _counted(march, [CES_SEED, FEB_2027], june) == [(2, 1)]  # an out-of-cycle row counts


def test_jolts_counts_each_family_by_its_own_rule() -> None:
    event = _event(
        "jolts",
        "routine",
        datetime(2027, 3, 10, 14, 0, tzinfo=UTC),
        (2027, 1),
        ("benchmark",),
        "national",
    )
    cells = [("S", (2027, 1)), ("S", (2026, 12)), ("S", (2026, 11)), ("U", (2021, 12))]
    assert _counted(event, [], cells) == [(0, 0), (1, 0), (1, 1), (1, 0)]
    state = _counted(event, [], cells, geography="state")
    assert state == [(0, 0), (0, 0), (0, 0), (0, 0)]  # interim: t_max alone, and no window
    national_rule = _counted(event, [], cells, geography="state", state_rule="national")
    assert national_rule == [(0, 0), (1, 0), (1, 0), (1, 0)]


@pytest.mark.parametrize(
    ("program", "family", "state_rule"),
    [
        ("ces", None, "interim"),
        ("jolts", "national", "interim"),
        ("jolts", "state", "interim"),
        ("jolts", "state", "national"),
        ("bed", None, "interim"),
        ("qcew", None, "interim"),
    ],
)
def test_each_staged_cells_counters_are_its_stage_and_its_window(
    program, family, state_rule
) -> None:
    """`revision` and `footprint` are computed apart: each staged cell's agree, 2025–2026."""
    per_year = 4 if program in ("bed", "qcew") else 12
    for t_max in [(year, number) for year in (2025, 2026) for number in range(1, per_year + 1)]:
        kinds = ("benchmark",) if t_max[1] == annual_period(program, family) else ()
        event = _event(program, "routine", datetime(2027, 1, 1, tzinfo=UTC), t_max, kinds, family)
        cells = footprint(program, kinds, t_max, family, state_rule=state_rule)
        rows = pl.DataFrame(
            {
                "program": [program] * len(cells),
                "geographic_type": ["state" if family == "state" else "national"] * len(cells),
                "seasonality": [cell.seasonality for cell in cells],
                "ref_date": [cell.ref_date for cell in cells],
            }
        )
        applied = counters(event, [], state_rule=state_rule).apply(rows)
        assert applied["revision"].to_list() == [cell.revision for cell in cells], t_max
        assert applied["benchmark"].to_list() == [int(cell.window) for cell in cells], t_max
```

In `packages/bls-stats/src/bls_stats/tests/native/test_native_commit.py`, replace:

```python
    commit,
    mark_vintage,
)
from bls_stats.native.diff import diff_vintage
from bls_stats.native.events import EventError, ReleaseEvent, release_events
from bls_stats.native.rows import make_finding
from bls_stats.native.tables import (
    STATE_KEY,
    log_version,
    recorded,
    scan_log,
    scan_state,
    state_version,
)
from deltalake import DeltaTable
from native_doubles import archived_store
from store_doubles import Edit, by_key, derive_vintage, labstat
```

with:

```python
    commit,
    mark_vintage,
)
from bls_stats.native.counters import Counters
from bls_stats.native.diff import diff_vintage
from bls_stats.native.events import EventError, ReleaseEvent, release_events
from bls_stats.native.rows import make_finding
from bls_stats.native.tables import log_version, recorded, scan_log, scan_state, state_version
from deltalake import DeltaTable
from native_doubles import archived_store
from store_doubles import Edit, by_key, derive_vintage, labstat
```

In `packages/bls-stats/src/bls_stats/tests/native/test_native_commit.py`, replace:

```python

def test_counters_are_written_when_given_and_null_otherwise(ces) -> None:
    root, base = ces
    seeded = diff_vintage(root, base, SEED)
    keys = seeded.rows.select(STATE_KEY).head(2)
    counters = keys.with_columns(revision=pl.lit(0), benchmark=pl.lit(2026))
    with pytest.raises(ValueError, match="counters repeat a key"):
        commit(root, seeded, counters=pl.concat([counters, counters]))
    commit(root, seeded, counters=counters)
    log = scan_log(root).collect()
    given = log.join(keys, on=list(STATE_KEY), how="semi")
    assert given.select("revision", "benchmark").rows() == [(0, 2026), (0, 2026)]
    rest = log.join(keys, on=list(STATE_KEY), how="anti")
    assert rest["revision"].null_count() == rest["benchmark"].null_count() == 147


def test_an_unchanged_vintage_appends_nothing_and_records_no_transaction(ces) -> None:
```

with:

```python

def test_counters_are_written_when_given_and_null_otherwise(ces) -> None:
    root, base = ces
    counters = Counters(revision=pl.col("ref_date").dt.month(), benchmark=pl.lit(1))
    commit(root, diff_vintage(root, base, SEED), counters=counters)
    log = scan_log(root).collect()
    assert log["revision"].to_list() == log["ref_date"].dt.month().to_list()  # per row
    assert log["benchmark"].unique().to_list() == [1]
    revised = derive_vintage(Path(root), base, _revise("212.0"), observed_at=T1)
    commit(root, diff_vintage(root, revised, R1))
    row = scan_log(root).filter(pl.col("release_event_id") == R1.release_event_id).collect()
    assert row.select("revision", "benchmark").rows() == [(None, None)]


def test_an_unchanged_vintage_appends_nothing_and_records_no_transaction(ces) -> None:
```

In `packages/bls-stats/src/bls_stats/tests/native/test_native_reads.py`, replace:

```python
import polars as pl
import pytest
from bls_stats.native.commit import commit, commit_archive
from bls_stats.native.diff import diff_vintage
from bls_stats.native.events import ReleaseEvent
from bls_stats.native.parse import parse_vintage
```

with:

```python
import polars as pl
import pytest
from bls_stats.native.commit import commit, commit_archive
from bls_stats.native.counters import Counters
from bls_stats.native.diff import diff_vintage
from bls_stats.native.events import ReleaseEvent
from bls_stats.native.parse import parse_vintage
```

In `packages/bls-stats/src/bls_stats/tests/native/test_native_reads.py`, replace:

```python
    return labstat(change)


def _counted(diff, revision: int) -> pl.DataFrame:
    return diff.rows.select(STATE_KEY).with_columns(
        revision=pl.lit(revision), benchmark=pl.lit(2026)
    )


@pytest.fixture(scope="module")
```

with:

```python
    return labstat(change)


def _counted(revision: int) -> Counters:
    return Counters(revision=pl.lit(revision), benchmark=pl.lit(2026))


@pytest.fixture(scope="module")
```

In `packages/bls-stats/src/bls_stats/tests/native/test_native_reads.py`, replace:

```python
        edit = _revisions(discontinue=discontinue)
        vintage = derive_vintage(path, base, edit, observed_at=event.knowledge_time)
        diff = diff_vintage(root, vintage, event)
        commit(root, diff, counters=_counted(diff, revision))
    return root, scan_log(root).collect().to_dicts()


```

with:

```python
        edit = _revisions(discontinue=discontinue)
        vintage = derive_vintage(path, base, edit, observed_at=event.knowledge_time)
        diff = diff_vintage(root, vintage, event)
        commit(root, diff, counters=_counted(revision))
    return root, scan_log(root).collect().to_dicts()


```

- [x] **Step 2: Run them to see them fail**

```bash
P=packages/bls-stats/src/bls_stats
uv run --offline python -m pytest $P/tests/native/test_native_counters.py $P/tests/native/test_native_commit.py $P/tests/native/test_native_reads.py -q --no-cov -p no:cacheprovider 2>&1 | grep -E "^E +[a-zA-Z.]*Error|^[0-9]+ (error|failed|passed)"
```

Expected: three collection errors:

```text
E   ModuleNotFoundError: No module named 'bls_stats.native.counters'
E   ModuleNotFoundError: No module named 'bls_stats.native.counters'
E   ModuleNotFoundError: No module named 'bls_stats.native.counters'
3 errors
```

- [x] **Step 3: Write the counters, and apply them in `commit`**

Create `packages/bls-stats/src/bls_stats/native/counters.py`:

```python
"""The counters on the rows a commit writes (BLS Req 13; merge stage S2.3 C5).

A row written under event `e` carries two counters:
- **`revision`** is the row's (family, seasonality, period) stage in the routine footprint at
  `e`'s `t_max_*`. A `routine` event uses its own footprint; the `seed` event and an
  `out_of_cycle` event use the routine footprint at their `t_max_*`. A period older than the
  reach, JOLTS's tolerated SA cells included, takes the terminal revision, and a period newer
  than `t_max_*` takes 0.
- **`benchmark`** is the number of the program's `routine` events `b` with `benchmark` among
  their kinds, at or before `e` by `knowledge_time`, whose `expected_footprint` marks the row's
  cell `window`. `e` counts when it is one. Seed and archive events never count, so a seed row is
  0, and a routine slot of a benchmark release keeps its count (AB §6.3).

Both are column expressions over `ref_date`, `seasonality` and the family (`FAMILY`):
`revision` is period arithmetic against `t_max_*`, clamped at the terminal revision (per quarter
for QCEW), and `benchmark` a sum of range tests, one per counted event's window per (family,
seasonality). `Counters.apply` adds them as two `Int16` columns, with no join and no copy of the
rows (C12).
"""

from collections.abc import Iterable
from dataclasses import dataclass

import polars as pl

from bls_stats.native.events import ReleaseEvent
from bls_stats.native.footprint import FAMILY, JOLTS_STATE_RULE, native_period, terminal
from bls_stats.registry import REGISTRY, Frequency


@dataclass(frozen=True)
class Counters:
    """The two counter expressions one commit applies to its rows (C5).

    Attributes:
        revision: The rows' `revision`.
        benchmark: The rows' `benchmark`.
    """

    revision: pl.Expr
    benchmark: pl.Expr

    def apply(self, rows: pl.DataFrame) -> pl.DataFrame:
        """The rows with their counters set.

        Args:
            rows: Rows with `ref_date`, `seasonality`, `program` and `geographic_type`.

        Returns:
            The rows, with `revision` and `benchmark` set as `Int16`, in place where the rows
            hold them.
        """
        return rows.with_columns(
            revision=self.revision.cast(pl.Int16), benchmark=self.benchmark.cast(pl.Int16)
        )


def counters(
    event: ReleaseEvent, events: Iterable[ReleaseEvent], *, state_rule: str = JOLTS_STATE_RULE
) -> Counters:
    """The counters for the rows a declared event writes (C5).

    Args:
        event: The declared event `e`: its `t_max_*`, and a `routine` event's kinds and
            `expected_footprint`, are set.
        events: The program's stored events. A stored copy of `e` is replaced by `event`.
        state_rule: The JOLTS state family's rule (`STATE_RULES`).

    Returns:
        The two expressions.

    Raises:
        ValueError: The state rule is not one of `STATE_RULES`.
    """
    held = {other.release_event_id: other for other in events}
    held[event.release_event_id] = event
    counted = [
        other
        for other in held.values()
        if other.release_kind == "routine"
        and "benchmark" in other.secondary_kinds
        and other.knowledge_time <= event.knowledge_time
    ]
    return Counters(_revision(event, state_rule), _benchmark(counted))


def _revision(event: ReleaseEvent, state_rule: str) -> pl.Expr:
    """`revision`: the periods back from `t_max_*`, from 0 up to the row's terminal revision."""
    program = event.program
    year, number = native_period(program, event.t_max_ref_date)
    day = pl.col("ref_date")
    if REGISTRY[program].frequency == Frequency.MONTHLY:
        per_year, period = 12, day.dt.month().cast(pl.Int32)
    else:
        per_year, period = 4, (day.dt.month().cast(pl.Int32) - 1) // 3 + 1
    back = (year * per_year + number) - (day.dt.year().cast(pl.Int32) * per_year + period)
    t_max = (year, number)
    if program == "qcew":
        last = period.replace_strict({q: terminal(program, None, (year, q)) for q in range(1, 5)})
    elif program == "jolts":
        state = terminal(program, "state", t_max, state_rule=state_rule)
        national = terminal(program, "national", t_max, state_rule=state_rule)
        last = pl.when(FAMILY == "state").then(state).otherwise(national)
    else:
        last = pl.lit(terminal(program, None, t_max, state_rule=state_rule))
    return back.clip(0, last)


def _benchmark(counted: list[ReleaseEvent]) -> pl.Expr:
    """`benchmark`: one range test per counted event's window per (family, seasonality)."""
    tests = [pl.lit(0, pl.Int16)]
    for other in counted:
        windows: dict[tuple[str | None, str], list] = {}
        for cell in other.expected_footprint or ():
            if cell.window:
                key = (cell.geography_family, cell.seasonality)
                windows.setdefault(key, []).append(cell.ref_date)
        for (family, seasonality), days in windows.items():
            held = (
                FAMILY.eq_missing(pl.lit(family, pl.String))
                & (pl.col("seasonality") == seasonality)
                & pl.col("ref_date").is_between(min(days), max(days))
            )
            tests.append(held.cast(pl.Int16))
    return pl.sum_horizontal(tests)
```

In `packages/bls-stats/src/bls_stats/native/commit.py`, replace:

```python

**`commit`** writes one data vintage's `VintageDiff` in Req 11's order:
0. It refuses, before any write, a halted program (`ProgramHalted`), an `event` that is not the
   diff's, `counters` that repeat a key, and a diff whose `store/observation` version the log
   has moved past (`StaleDiff`).
1. It upserts the event (`put_event`). An `event` argument replaces the diff's: this is how
   S2.3's `classify` passes the kinds it assigns.
2. If a finding blocks, it records the findings and marks the vintage `failed`, with the event's
   id and the blocking rule ids, and writes nothing to `store/`.
3. It appends the changed rows, with the counters joined on, under the Delta transaction
   `app_id = file_vintage_id`. A recorded transaction skips the append, and an empty diff
   appends nothing, so records no transaction.
4. It rolls `current_state` forward over the appended rows, merging the rows it holds rather
   than reading them back (merge stage S2.2b C13).
5. It runs N6's window check over the rows the vintage wrote (`prev_value_breaks`).
```

with:

```python

**`commit`** writes one data vintage's `VintageDiff` in Req 11's order:
0. It refuses, before any write, a halted program (`ProgramHalted`), an `event` that is not the
   diff's, and a diff whose `store/observation` version the log has moved past (`StaleDiff`).
1. It upserts the event (`put_event`). An `event` argument replaces the diff's: this is how
   S2.3's `classify` passes the kinds it assigns.
2. If a finding blocks, it records the findings and marks the vintage `failed`, with the event's
   id and the blocking rule ids, and writes nothing to `store/`.
3. It appends the changed rows, with the counters applied (`native.counters`, merge stage S2.3
   C5), under the Delta transaction `app_id = file_vintage_id`. A recorded transaction skips the
   append, and an empty diff appends nothing, so records no transaction.
4. It rolls `current_state` forward over the appended rows, merging the rows it holds rather
   than reading them back (merge stage S2.2b C13).
5. It runs N6's window check over the rows the vintage wrote (`prev_value_breaks`).
```

In `packages/bls-stats/src/bls_stats/native/commit.py`, replace:

```python
from bls_stats.capture.ledger import read_table
from bls_stats.findings.ledger import Finding, read_findings, record
from bls_stats.findings.rules import rule
from bls_stats.native.diff import COMPARED, ChainOrderError, VintageDiff, assign_changes
from bls_stats.native.events import EventError, ReleaseEvent, check_event, put_event
from bls_stats.native.parse import closed_vocabulary
```

with:

```python
from bls_stats.capture.ledger import read_table
from bls_stats.findings.ledger import Finding, read_findings, record
from bls_stats.findings.rules import rule
from bls_stats.native.counters import Counters
from bls_stats.native.diff import COMPARED, ChainOrderError, VintageDiff, assign_changes
from bls_stats.native.events import EventError, ReleaseEvent, check_event, put_event
from bls_stats.native.parse import closed_vocabulary
```

In `packages/bls-stats/src/bls_stats/native/commit.py`, replace:

```python
"""A `file_vintage` row's parse states (Req 8)."""

COUNTERS: tuple[str, ...] = ("revision", "benchmark")
"""The counters a commit joins onto its rows, by `STATE_KEY` (C8)."""

_SHA256 = re.compile(r"[0-9a-f]{64}")
_N6 = "n6_prev_value_chain"
```

with:

```python
"""A `file_vintage` row's parse states (Req 8)."""

COUNTERS: tuple[str, ...] = ("revision", "benchmark")
"""The counter columns: `commit` sets them from `native.counters` (merge stage S2.3 C5), and
`commit_archive` takes those its source gives."""

_SHA256 = re.compile(r"[0-9a-f]{64}")
_N6 = "n6_prev_value_chain"
```

In `packages/bls-stats/src/bls_stats/native/commit.py`, replace:

```python
    root: str,
    diff: VintageDiff,
    event: ReleaseEvent | None = None,
    counters: pl.DataFrame | None = None,
) -> CommitOutcome:
    """Commit one data vintage's diff (C8).

```

with:

```python
    root: str,
    diff: VintageDiff,
    event: ReleaseEvent | None = None,
    counters: Counters | None = None,
) -> CommitOutcome:
    """Commit one data vintage's diff (C8).

```

In `packages/bls-stats/src/bls_stats/native/commit.py`, replace:

```python
        diff: `diff_vintage`'s result.
        event: The event to commit under, with the kinds S2.3's `classify` assigns; `None` for
            the diff's. Its id and its `knowledge_time_source` must be the diff's.
        counters: `STATE_KEY` with `revision` and `benchmark`, at most one row per key, joined
            onto the rows; a row with no entry keeps null counters.

    Returns:
        What the commit did.
```

with:

```python
        diff: `diff_vintage`'s result.
        event: The event to commit under, with the kinds S2.3's `classify` assigns; `None` for
            the diff's. Its id and its `knowledge_time_source` must be the diff's.
        counters: The counter expressions (merge stage S2.3 C5), applied after the blocks to
            the rows appended; `None` leaves the rows' counters null.

    Returns:
        What the commit did.
```

In `packages/bls-stats/src/bls_stats/native/commit.py`, replace:

```python
        ProgramHalted: The vintage's program is halted (C9).
        EventError: `event` is not the diff's event (its id or its `knowledge_time_source`
            differs), or `ledger/release_event` refuses it.
        ValueError: `counters` repeats a key.
        StaleDiff: `store/observation` is not at the version the diff read.
    """
    vintage, event = diff.vintage, event or diff.event
```

with:

```python
        ProgramHalted: The vintage's program is halted (C9).
        EventError: `event` is not the diff's event (its id or its `knowledge_time_source`
            differs), or `ledger/release_event` refuses it.
        StaleDiff: `store/observation` is not at the version the diff read.
    """
    vintage, event = diff.vintage, event or diff.event
```

In `packages/bls-stats/src/bls_stats/native/commit.py`, replace:

```python
            f"the event's knowledge_time_source {event.knowledge_time_source!r} is not the "
            f"diff's {diff.event.knowledge_time_source!r}"
        )
    if counters is not None and counters.select(STATE_KEY).is_duplicated().any():
        raise ValueError("counters repeat a key")
    version = log_version(root)
    if version != diff.observation_version:
        raise StaleDiff(
```

with:

```python
            f"the event's knowledge_time_source {event.knowledge_time_source!r} is not the "
            f"diff's {diff.event.knowledge_time_source!r}"
        )
    version = log_version(root)
    if version != diff.observation_version:
        raise StaleDiff(
```

In `packages/bls-stats/src/bls_stats/native/commit.py`, replace:

```python
        record(root, diff.findings)
        mark_vintage(root, fvid, state="failed", error=", ".join(blocks), release_event_id=event_id)
        return CommitOutcome(fvid, event_id, "failed", False, {}, diff.findings)
    rows = _with_counters(diff.rows, counters)
    appended = bool(rows.height) and append_log(
        root, rows, app_id=fvid, metadata=_metadata(vintage, event)
    )
```

with:

```python
        record(root, diff.findings)
        mark_vintage(root, fvid, state="failed", error=", ".join(blocks), release_event_id=event_id)
        return CommitOutcome(fvid, event_id, "failed", False, {}, diff.findings)
    rows = diff.rows if counters is None else counters.apply(diff.rows)
    appended = bool(rows.height) and append_log(
        root, rows, app_id=fvid, metadata=_metadata(vintage, event)
    )
```

In `packages/bls-stats/src/bls_stats/native/commit.py`, replace:

```python
    }


def _with_counters(rows: pl.DataFrame, counters: pl.DataFrame | None) -> pl.DataFrame:
    if counters is None:
        return rows
    given = counters.select(*STATE_KEY, *(pl.col(name).cast(pl.Int16) for name in COUNTERS))
    joined = rows.drop(COUNTERS).join(given, on=list(STATE_KEY), how="left")
    return joined.select(rows.columns)


def _literal(value: str | None) -> str:
    """`value` as a SQL literal: `NULL`, or single-quoted with each quote inside it doubled."""
    return "NULL" if value is None else "'" + value.replace("'", "''") + "'"
```

with:

```python
    }


def _literal(value: str | None) -> str:
    """`value` as a SQL literal: `NULL`, or single-quoted with each quote inside it doubled."""
    return "NULL" if value is None else "'" + value.replace("'", "''") + "'"
```

- [x] **Step 4: Run the tests to see them pass**

```bash
P=packages/bls-stats/src/bls_stats
uv run --offline python -m pytest $P/tests/native/test_native_counters.py $P/tests/native/test_native_commit.py $P/tests/native/test_native_reads.py -q --no-cov -p no:cacheprovider 2>&1 | tail -1
```

Expected: `38 passed`.

- [x] **Step 5: Stage and run the producer gate**

```bash
P=packages/bls-stats/src/bls_stats
git add $P/native/counters.py $P/native/commit.py $P/tests/native/test_native_counters.py $P/tests/native/test_native_commit.py $P/tests/native/test_native_reads.py
```

Run the producer gate (Conventions). Expected: `777 passed, 7 deselected`, and the gate's
other lines.

- [x] **Step 6: Commit**

```bash
git diff --cached --name-status
git commit -m "Compute the counters as column expressions, and apply them in commit (plan 30, Task 3)"
```

---

### Task 4: Declaring events, the kinds, and the seam (C4, C9)

`native/classify.py` runs for each data vintage of a `seed`, `routine` or `out_of_cycle` event,
between `diff_vintage` and `commit` (C9). It reads `ledger/release_event`, the resolved calendar
and the diff, and writes nothing. `commit` upserts the event it returns.
- **Declaring** (C4). An event is declared once, at its first data vintage: an event whose
  `t_max_*` is set is declared, and every later vintage and re-parse reuses the declaration, even
  after the calendar changes.
  - A `routine` event's `t_max_*` is its matched release's calendar `ref_date`, as a native
    period: the release of the program's data series (`jltst` for JOLTS's state family) whose
    `scheduled_at` is the event's. Without a `ref_date` it falls back to the vintage's newest
    period in the event's family.
  - The `seed` event's is the program's latest data release with a `ref_date` at or before `T₀`,
    its `knowledge_time`. With none, the vintage fails with `DeclarationError`, which names the
    program.
  - An `out_of_cycle` event's is the `t_max` in force: the newest `t_max_*` among the program's
    other `seed`, `routine` and `out_of_cycle` events of its family at or before its
    `knowledge_time`. A vintage whose newest period is newer advances it (an early posting).
  - A `routine` event takes `benchmark` when its `t_max_*` is its family's annual period, and its
    `expected_footprint` is Task 1's `footprint`. A JOLTS national event's also holds the state
    family's cells, since the state rows ride its vintage: under the interim rule `t_max` alone
    at each seasonality's newest state period, and under the national rule national's stages.
  - Only the columns Req 10 lets `classify` set change: `t_max_*`, `secondary_kinds` and the
    footprints. `release_kind`, an input to the event's id, never does.
- **The counters** are Task 3's, over the declared event and the program's stored events.
- **The seam.** `driver._handle` runs `diff_vintage`, `classify`, then `commit` with the declared
  event and the counters; the classification's findings replace the diff's, so Tasks 5–7's rules
  join them. `VintageDiff` gains `newest`, the newest `ref_date` per (family, seasonality), which
  the state cells and the early posting read. `driver.newest_t_max` retires with its caller (C13),
  and with it the driver's two `t_max` tests, which post-date S0's baseline: they need no kit
  line.
- **Announcements** bypass declaring and the rules (P8): their vintages are `skipped`, as before.

The fixtures change with it (owner default 6). `seed_doubles.SEED_RELEASES` holds each program's
real release at or before its `T₀`, with its `ref_date`, and `seeded_store` writes them, so every
seeded fixture can declare its seed. `write_releases` takes an optional fourth element, a
release's `ref_date`, listed under the `schedule` source, since `bls.ics` gives none, and an
`observed` instant and `sequence`, for a calendar that changes. `test_sweep.py`'s JOLTS seed and
`test_native_commands.py`'s capture root gain the calendar their seeds declare from.

**Files:**
- Create: `$P/native/classify.py`
- Modify: `$P/native/diff.py`, `$P/native/driver.py`, `$P/native/commit.py`, `$P/native/bind.py`
- Create: `$P/tests/native/test_native_classify.py`
- Modify: `$P/tests/native/seed_doubles.py`, `$P/tests/native/test_native_driver.py`,
  `$P/tests/native/test_native_commands.py`, `$P/tests/capture/test_sweep.py`

**Interfaces:**
- Consumes: Task 1's `footprint`, `annual_period`, `native_period`, `period_code`, `FAMILY`,
  `SEASONALITIES`, `Cell` and `JOLTS_STATE_RULE`; Task 2's footprint fields; Task 3's `Counters`
  and `counters`; `capture.calendar.DATA_SERIES` and `resolved_calendar`; `bind.stored_events`.
- Produces:
  - `native.classify.DeclarationError(ValueError)`;
  - `native.classify.Classification(event: ReleaseEvent, findings: tuple[Finding, ...],
    counters: Counters)`, frozen;
  - `native.classify.classify(root, diff, *, state_rule=JOLTS_STATE_RULE) -> Classification`;
  - `native.diff.VintageDiff.newest: Mapping[tuple[str | None, str], date]`;
  - `native.driver.newest_t_max` is removed;
  - in `seed_doubles`: `SEED_RELEASES`, and `write_releases(root, releases, *, observed=…,
    sequence=1)`;
  - in `test_native_classify.py`, which Tasks 5–7 extend: `_et(month, day, hour, minute=0)` (a
    2026 instant in US Eastern time), `OCTOBER` (CES's 10-02 release, `ref_date` 2026-09-12),
    `_september()`, `_counted(root, event_id)`, `_vintage(root, file_vintage_id)`,
    `_event_of(root, program, vintage)`, `A` and `PREBMK`.

- [x] **Step 1: Write the failing tests, and the fixtures they declare from**

In `packages/bls-stats/src/bls_stats/tests/native/seed_doubles.py`, replace:

```python
`native.bind.seed_of` finds the program's seed among them. `archived_store`'s fifteen fixtures
were cut from plan 25's seed run (`RUN`), so one `log_run` over them seeds all four programs at
their real `T₀`s. `write_releases` gives the store a release calendar, and `seeded_store` puts it
all together with each program's `seed` event.
"""

from collections.abc import Iterable, Mapping, Sequence
```

with:

```python
`native.bind.seed_of` finds the program's seed among them. `archived_store`'s fifteen fixtures
were cut from plan 25's seed run (`RUN`), so one `log_run` over them seeds all four programs at
their real `T₀`s. `write_releases` gives the store a release calendar, and `seeded_store` puts it
all together with each program's `seed` event and the release its seed declares its `t_max`
from (`SEED_RELEASES`; merge stage S2.3 C4).
"""

from collections.abc import Iterable, Mapping, Sequence
```

In `packages/bls-stats/src/bls_stats/tests/native/seed_doubles.py`, replace:

```python

RUN = "20260923T224629.243681Z"
"""Plan 25's seed run, which created every archived fixture."""


def log_run(root: str, rows: Sequence[Mapping[str, Any]], run_id: str = RUN) -> None:
```

with:

```python

RUN = "20260923T224629.243681Z"
"""Plan 25's seed run, which created every archived fixture."""

SEED_RELEASES: tuple[tuple[str, str, datetime, date], ...] = (
    ("ces", "empsit", datetime(2026, 9, 4, 12, 30, tzinfo=UTC), date(2026, 8, 12)),
    ("jolts", "jolts", datetime(2026, 9, 1, 14, 0, tzinfo=UTC), date(2026, 7, 31)),
    ("bed", "cewbd", datetime(2026, 7, 29, 14, 0, tzinfo=UTC), date(2025, 12, 12)),
    ("qcew", "cewqtr", datetime(2026, 8, 28, 14, 0, tzinfo=UTC), date(2026, 3, 12)),
)
"""Each program's latest release at or before its `T₀`, with its `ref_date`, as the real calendar
lists it: the release each seed declares its `t_max` from (merge stage S2.3 C4)."""


def log_run(root: str, rows: Sequence[Mapping[str, Any]], run_id: str = RUN) -> None:
```

In `packages/bls-stats/src/bls_stats/tests/native/seed_doubles.py`, replace:

```python
    )


def write_releases(root: str, releases: Iterable[tuple[str, str, datetime | date]]) -> None:
    """A release calendar: one `bls.ics` vintage listing (program, series, scheduled_at) rows.

    It writes the vintage's `file_vintage` row, with no blob, and overwrites
    `ledger/release_calendar` with its rows; `resolved_calendar` joins the two. With no release
    it writes nothing.

    Args:
        root: The store root.
        releases: The releases, each instant timezone-aware; a date stands for a release with
            no time.
    """
    listed = [
        (
            CalendarRow(program, series, None, at.astimezone(EASTERN).date(), at)
            if isinstance(at, datetime)
            else CalendarRow(program, series, None, at, None)
        )
        for program, series, at in releases
    ]
    if not listed:
        return
    artifact, observed = calendar_artifact(BLS_ICS_URL), datetime(2026, 9, 24, 15, tzinfo=UTC)
    row = file_vintage_row(
        program=CALENDAR_PROGRAM,
        artifact_key=artifact.key,
```

with:

```python
    )


def write_releases(
    root: str,
    releases: Iterable[tuple[Any, ...]],
    *,
    observed: datetime = datetime(2026, 9, 24, 15, tzinfo=UTC),
    sequence: int = 1,
) -> None:
    """A release calendar: one `bls.ics` vintage listing its releases.

    It writes the vintage's `file_vintage` row, with no blob, and overwrites
    `ledger/release_calendar` with its rows; `resolved_calendar` joins the two. A release given
    a `ref_date` is listed as the `schedule` source gives it, since `bls.ics` gives none. With no
    release it writes nothing.

    Args:
        root: The store root.
        releases: Each (program, series, instant) or (program, series, instant, ref_date), the
            instant timezone-aware; a date stands for a release with no time.
        observed: The vintage's `first_observed_at`: a later calendar needs a later one.
        sequence: The vintage's `sequence`.
    """
    listed = []
    for program, series, at, *dated in releases:
        timed = isinstance(at, datetime)
        day = at.astimezone(EASTERN).date() if timed else at
        ref = dated[0] if dated else None
        listed.append(CalendarRow(program, series, ref, day, at if timed else None))
    if not listed:
        return
    artifact = calendar_artifact(BLS_ICS_URL)
    row = file_vintage_row(
        program=CALENDAR_PROGRAM,
        artifact_key=artifact.key,
```

In `packages/bls-stats/src/bls_stats/tests/native/seed_doubles.py`, replace:

```python
        content_encoding=None,
        http_last_modified=None,
        etag=None,
        sequence=1,
        first_observed_at=observed,
    )
    Ledger(root).append_file_vintage(row)
    rows = calendar_rows(
        listed,
        source="bls_ics",
        artifact_key=artifact.key,
        file_vintage_id=row["file_vintage_id"],
        first_observed_at=observed,
    )
    write_calendar(root, rows)


def seeded_store(
    root: Path, releases: Iterable[tuple[str, str, datetime | date]] = ()
) -> list[dict]:
    """The archived fixtures under `root`, created by `RUN`, with a calendar and the seed events.

    Args:
        root: An empty directory.
        releases: The calendar's releases (`write_releases`).

    Returns:
        The fixtures' `file_vintage` rows, each still `pending`.
    """
    rows = archived_store(root)
    log_run(str(root), rows)
    write_releases(str(root), releases)
    for program in REGISTRY:
        put_event(str(root), seed_of(str(root), program).event)
    return rows
```

with:

```python
        content_encoding=None,
        http_last_modified=None,
        etag=None,
        sequence=sequence,
        first_observed_at=observed,
    )
    Ledger(root).append_file_vintage(row)
    vintage = {
        "artifact_key": artifact.key,
        "file_vintage_id": row["file_vintage_id"],
        "first_observed_at": observed,
    }
    undated = [release for release in listed if release.ref_date is None]
    dated_rows = [release for release in listed if release.ref_date is not None]
    rows = [
        *calendar_rows(undated, source="bls_ics", **vintage),
        *calendar_rows(dated_rows, source="schedule", **vintage),
    ]
    write_calendar(root, rows)


def seeded_store(root: Path, releases: Iterable[tuple[Any, ...]] = ()) -> list[dict]:
    """The archived fixtures under `root`, created by `RUN`, with a calendar and the seed events.

    Args:
        root: An empty directory.
        releases: The calendar's releases (`write_releases`), after `SEED_RELEASES`.

    Returns:
        The fixtures' `file_vintage` rows, each still `pending`.
    """
    rows = archived_store(root)
    log_run(str(root), rows)
    write_releases(str(root), [*SEED_RELEASES, *releases])
    for program in REGISTRY:
        put_event(str(root), seed_of(str(root), program).event)
    return rows
```

Create `packages/bls-stats/src/bls_stats/tests/native/test_native_classify.py`:

```python
"""`classify` (merge stage S2.3 C4, C5, C9): declaring events, and the counters the seam commits.

On a seeded fixture store (`seed_doubles.seeded_store`), whose calendar lists each program's
release before `T₀` with its `ref_date` (`SEED_RELEASES`). Times are US Eastern wall-clock times
(`_et`) in 2026.
"""

from datetime import UTC, date, datetime
from typing import Any
from zoneinfo import ZoneInfo

import polars as pl
from bls_stats.capture.artifacts import PREBMK_URL
from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import Ledger, file_vintage_row, read_table
from bls_stats.findings.ledger import read_findings
from bls_stats.native import commit as committer
from bls_stats.native.bind import ANNOUNCEMENT_SERIES, seed_of, stored_events
from bls_stats.native.classify import classify
from bls_stats.native.diff import diff_vintage
from bls_stats.native.driver import parse
from bls_stats.native.events import ReleaseEvent, put_event
from bls_stats.native.footprint import footprint
from bls_stats.native.tables import scan_log
from native_doubles import archived_store
from seed_doubles import SEED_RELEASES, log_run, seeded_store, write_releases
from store_doubles import Edit, by_key, derive_vintage, labstat, qcew

EASTERN = ZoneInfo("America/New_York")
CES_DATA, JOLTS_DATA = "ces/ce.data.0.AllCESSeries", "jolts/jt.data.1.AllItems"
SINGLEFILE, BY_SIZE = "qcew/2025_qtrly_singlefile.zip", "qcew/2025_q1_by_size.zip"
PREBMK = next(iter(ANNOUNCEMENT_SERIES))
A = "CES0500000017"


def _et(month: int, day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(2026, month, day, hour, minute, tzinfo=EASTERN).astimezone(UTC)


OCTOBER = ("ces", "empsit", _et(10, 2, 8, 30), date(2026, 9, 12))


def _september() -> Edit:
    """September's CES release: every M08 series gains M09, A's M08 and M07 are revised, and A
    gains an M06, a first print older than the reach."""

    def change(record: dict[str, str]) -> Any:
        if record["period"] == "M08":
            kept = {**record, "value": "999.5"} if record["series_id"] == A else record
            return [kept, {**record, "period": "M09"}]
        if (record["series_id"], record["period"]) == (A, "M07"):
            return [{**record, "period": "M06", "value": "997.5"}, {**record, "value": "998.5"}]
        return record

    return labstat(change)


def _counted(root: str, event_id: str) -> dict[tuple[str, str, str], tuple[int, int]]:
    """Each row an event wrote: (`unit_key`, `period_code`, `change_kind`) to its counters."""
    rows = scan_log(root).filter(pl.col("release_event_id") == event_id).collect()
    return {
        (row["unit_key"], row["period_code"], row["change_kind"]): (
            row["revision"],
            row["benchmark"],
        )
        for row in rows.iter_rows(named=True)
    }


def _vintage(root: str, file_vintage_id: str) -> dict[str, Any]:
    ledger = read_table(location(root, FILE_VINTAGE))
    (row,) = ledger.filter(pl.col("file_vintage_id") == file_vintage_id).to_dicts()
    return row


def _event_of(root: str, program: str, vintage: dict[str, Any]) -> ReleaseEvent:
    bound = _vintage(root, vintage["file_vintage_id"])["release_event_id"]
    return stored_events(root, program)[bound]


def test_the_seed_declares_its_t_max_from_the_calendar_and_counts_its_rows(tmp_path) -> None:
    root, rows = str(tmp_path), seeded_store(tmp_path)
    assert parse(root, "ces", "pending").exit_code == 0
    seed = _event_of(root, "ces", by_key(rows, CES_DATA))
    assert (seed.release_kind, seed.t_max_period_code, seed.t_max_ref_date) == (
        "seed",
        "M08",
        date(2026, 8, 12),
    )
    assert (seed.secondary_kinds, seed.expected_footprint, seed.observed_footprint) == (
        (),
        None,
        None,
    )
    counted = {
        (period, counters)
        for (_, period, _), counters in _counted(root, seed.release_event_id).items()
    }
    assert counted == {("M08", (0, 0)), ("M07", (1, 0))}


def test_a_routine_event_declares_its_releases_ref_date_and_counts_its_rows(tmp_path) -> None:
    root, rows = str(tmp_path), seeded_store(tmp_path, [OCTOBER])
    parse(root, "ces", "pending")
    vintage = derive_vintage(
        tmp_path, by_key(rows, CES_DATA), _september(), observed_at=_et(10, 2, 8, 31)
    )
    assert parse(root, "ces", "pending").exit_code == 0
    event = _event_of(root, "ces", vintage)
    assert (event.release_kind, event.t_max_period_code, event.t_max_ref_date) == (
        "routine",
        "M09",
        date(2026, 9, 12),
    )
    assert event.secondary_kinds == ()
    assert event.expected_footprint == footprint("ces", (), (2026, 9), None)
    counted = _counted(root, event.release_event_id)
    assert counted[(A, "M09", "first_print")] == (0, 0)
    assert counted[(A, "M08", "revised")] == (1, 0)
    assert counted[(A, "M07", "revised")] == (2, 0)
    assert counted[(A, "M06", "first_print")] == (2, 0)  # older than the reach: its terminal


def test_a_declaration_is_reused_after_the_calendar_changes_the_release(
    tmp_path, monkeypatch
) -> None:
    root, rows = str(tmp_path), seeded_store(tmp_path, [OCTOBER])
    parse(root, "ces", "pending")
    vintage = derive_vintage(
        tmp_path, by_key(rows, CES_DATA), _september(), observed_at=_et(10, 2, 8, 31)
    )

    def dies(*args: Any, **kwargs: Any) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(committer, "append_log", dies)  # the commit dies after put_event
    assert [o.outcome for o in parse(root, "ces", "pending").outcomes] == ["failed"]
    monkeypatch.undo()
    declared = _event_of(root, "ces", vintage)
    assert declared.t_max_ref_date == date(2026, 9, 12)
    moved = (*OCTOBER[:3], date(2026, 8, 12))  # a later calendar vintage moves its ref_date
    write_releases(root, [*SEED_RELEASES, moved], observed=_et(10, 3, 9), sequence=2)
    assert [o.outcome for o in parse(root, "ces", "failed").outcomes] == ["parsed"]
    assert _event_of(root, "ces", vintage) == declared
    assert _counted(root, declared.release_event_id)[(A, "M08", "revised")] == (1, 0)


def test_qcews_two_file_event_and_its_seed_count_the_same_in_either_order(
    tmp_path_factory,
) -> None:
    release = ("qcew", "cewqtr", _et(12, 2, 10), date(2026, 6, 12))
    second_quarter = qcew(
        lambda r: [r, {**r, "qtr": "2"}] if (r["agglvl_code"], r["own_code"]) == ("10", "0") else r
    )
    wages = qcew(lambda r: {**r, "total_qtrly_wages": str(int(r["total_qtrly_wages"]) + 1)})
    edits = {SINGLEFILE: second_quarter, BY_SIZE: wages}
    stores = {}
    for order in ((SINGLEFILE, BY_SIZE), (BY_SIZE, SINGLEFILE)):
        path = tmp_path_factory.mktemp("qcew")
        root, rows = str(path), seeded_store(path, [release])
        parse(root, "qcew", by_key(rows, order[0])["file_vintage_id"])  # the seed, in this order
        parse(root, "qcew", "pending")
        for minute, key in enumerate(order, start=5):
            derive_vintage(path, by_key(rows, key), edits[key], observed_at=_et(12, 2, 10, minute))
        assert parse(root, "qcew", "pending").exit_code == 0
        log = scan_log(root).collect()
        stores[order] = log.select(
            "release_event_id",
            "unit_key",
            "measure_code",
            "period_code",
            "change_kind",
            "revision",
            "benchmark",
        ).sort(pl.all())
    first, second = stores.values()
    assert first.equals(second)
    events = {e.release_kind: e for e in stored_events(root, "qcew").values()}
    assert (events["routine"].t_max_period_code, events["routine"].t_max_ref_date) == (
        "Q02",
        date(2026, 6, 12),
    )
    assert set(first.filter(pl.col("period_code") == "Q02")["revision"]) == {3}


def test_the_seed_fails_naming_its_program_without_a_release_before_t0(tmp_path) -> None:
    root, rows = str(tmp_path), archived_store(tmp_path)
    log_run(root, rows)
    write_releases(root, [OCTOBER])  # after T₀ only
    put_event(root, seed_of(root, "ces").event)
    run = parse(root, "ces", "pending")
    (failed,) = [o for o in run.outcomes if o.outcome == "failed"]
    assert failed.artifact_key == CES_DATA
    assert failed.detail.startswith("DeclarationError: ces: the calendar declares no release")
    assert scan_log(root).collect().height == 0


def test_a_jolts_national_event_stages_the_state_rows_by_the_state_rule(tmp_path) -> None:
    at = datetime(2026, 9, 29, 14, 0, tzinfo=UTC)
    root, rows = str(tmp_path), seeded_store(tmp_path, [("jolts", "jolts", at, date(2026, 8, 31))])
    parse(root, "jolts", "pending")

    def change(record: dict[str, str]) -> Any:  # national gains M08; its California copy does not
        series = record["series_id"]
        extra = [{**record, "period": "M08"}] if record["period"] == "M07" else []
        if series[9:11] == "00":  # a national series, whose state code is 00
            extra.append({**record, "series_id": series[:9] + "06" + series[11:]})
        return [record, *extra]

    vintage = derive_vintage(tmp_path, by_key(rows, JOLTS_DATA), labstat(change), observed_at=at)
    event = ReleaseEvent(
        "jolts", "routine", at, "scheduled", geography_family="national", scheduled_at=at
    )
    diff = diff_vintage(root, vintage, event)
    national = footprint("jolts", (), (2026, 8), "national")
    interim = classify(root, diff, state_rule="interim").event
    assert interim.expected_footprint == national + footprint("jolts", (), (2026, 7), "state")
    rule = classify(root, diff, state_rule="national").event
    assert rule.expected_footprint == national + footprint(
        "jolts", (), (2026, 8), "state", state_rule="national"
    )


def test_an_announcement_bypasses_declaring_and_the_rules(tmp_path) -> None:
    """P8: an announcement's vintage is `skipped`, and its event gets no kinds, no `t_max`, no
    footprint and no finding."""
    root = str(tmp_path)
    seeded_store(tmp_path)
    parse(root, "ces", "pending")
    page = file_vintage_row(
        program="ces",
        artifact_key=PREBMK,
        url=PREBMK_URL,
        wire_sha256="1" * 64,
        content_sha256="1" * 64,
        byte_size=1,
        content_encoding=None,
        http_last_modified=None,
        etag=None,
        sequence=50,
        first_observed_at=_et(10, 2, 11, 3),
    )
    Ledger(root).append_file_vintage(page)
    assert [o.outcome for o in parse(root, "ces", "pending").outcomes] == ["skipped"]
    event = _event_of(root, "ces", page)
    assert (event.release_kind, event.secondary_kinds, event.t_max_ref_date) == (
        "announcement",
        (),
        None,
    )
    footprints = (event.expected_footprint, event.observed_footprint, event.footprint_divergence)
    assert footprints == (None, None, None)
    findings = read_findings(root, "ces")
    assert findings.filter(pl.col("release_event_id") == event.release_event_id).height == 0
```

In `packages/bls-stats/src/bls_stats/tests/native/test_native_driver.py`, replace:

```python
)
from bls_stats.native.commit import ProgramHalted, StaleDiff, mark_vintage
from bls_stats.native.diff import ChainOrderError
from bls_stats.native.driver import Outcome, ProgramRun, newest_t_max, parse, seed
from bls_stats.native.events import ReleaseEvent, put_event
from bls_stats.native.rows import make_finding
from bls_stats.native.tables import log_version, scan_log
```

with:

```python
)
from bls_stats.native.commit import ProgramHalted, StaleDiff, mark_vintage
from bls_stats.native.diff import ChainOrderError
from bls_stats.native.driver import Outcome, ProgramRun, parse, seed
from bls_stats.native.events import ReleaseEvent, put_event
from bls_stats.native.rows import make_finding
from bls_stats.native.tables import log_version, scan_log
```

In `packages/bls-stats/src/bls_stats/tests/native/test_native_driver.py`, replace:

```python
from deltalake import DeltaTable
from native_doubles import archived_store
from seed_doubles import log_run, seeded_store
from store_doubles import Edit, by_key, derive_vintage, labstat, qcew

EASTERN = ZoneInfo("America/New_York")
CES_DATA, CES_SERIES = "ces/ce.data.0.AllCESSeries", "ces/ce.series"
```

with:

```python
from deltalake import DeltaTable
from native_doubles import archived_store
from seed_doubles import log_run, seeded_store
from store_doubles import Edit, by_key, derive_vintage, labstat

EASTERN = ZoneInfo("America/New_York")
CES_DATA, CES_SERIES = "ces/ce.data.0.AllCESSeries", "ces/ce.series"
```

In `packages/bls-stats/src/bls_stats/tests/native/test_native_driver.py`, replace:

```python
    assert (kept["parse_state"], kept["release_event_id"]) == ("pending", None)


def test_an_events_t_max_is_the_newest_over_its_data_vintages(store) -> None:
    root, rows = store
    parse(root, "qcew", "pending")
    second_quarter = qcew(
        lambda r: [r, {**r, "qtr": "2"}] if (r["agglvl_code"], r["own_code"]) == ("10", "0") else r
    )
    at = _et(10, 7, 11, 2)
    newer = derive_vintage(Path(root), by_key(rows, SINGLEFILE), second_quarter, observed_at=at)
    older = derive_vintage(Path(root), by_key(rows, BY_SIZE), lambda text: text, observed_at=at)
    run = parse(root, "qcew", "pending")
    assert [o.outcome for o in run.outcomes] == ["parsed", "parsed"]
    (shared,) = {o.release_event_id for o in run.outcomes}  # one run's out-of-cycle event
    event = stored_events(root, "qcew")[shared]
    assert event.release_kind == "out_of_cycle"
    assert (event.t_max_period_code, event.t_max_ref_date) == ("Q02", date(2025, 6, 12))
    assert [o.file_vintage_id for o in run.outcomes] == [  # the older t_max commits second
        newer["file_vintage_id"],
        older["file_vintage_id"],
    ]


def test_newest_t_max_keeps_the_newer_of_the_events_and_the_diffs() -> None:
    event = ReleaseEvent("ces", "routine", _et(10, 2, 8, 30), "scheduled")
    july, august = ("M07", date(2026, 7, 12)), ("M08", date(2026, 8, 12))
    held = newest_t_max(event, august)
    assert (held.t_max_period_code, held.t_max_ref_date) == august
    assert newest_t_max(held, july) is held
    assert newest_t_max(held, None) is held
    assert newest_t_max(event, None) is event


def test_a_failed_data_vintage_holds_its_artifacts_later_vintages_and_the_others_go_on(ces) -> None:
```

with:

```python
    assert (kept["parse_state"], kept["release_event_id"]) == ("pending", None)


def test_an_out_of_cycle_events_t_max_is_the_one_in_force_advanced_by_a_newer_period(ces) -> None:
    """Merge stage S2.3 C4: the seed's M08 is in force, and an early posting of M09 advances it."""
    root, base = ces
    september = labstat(lambda r: [r, {**r, "period": "M09"}] if r["period"] == "M08" else r)
    early = derive_vintage(Path(root), base, september, observed_at=_et(10, 1, 11, 2))
    assert parse(root, "ces", "pending").exit_code == 0
    event = stored_events(root, "ces")[_vintage(root, early["file_vintage_id"])["release_event_id"]]
    assert (event.release_kind, event.t_max_period_code, event.t_max_ref_date) == (
        "out_of_cycle",
        "M09",
        date(2026, 9, 12),
    )
    assert (event.secondary_kinds, event.expected_footprint) == ((), None)
    written = scan_log(root).filter(pl.col("release_event_id") == event.release_event_id)
    counted = written.select("period_code", "revision", "benchmark").collect()
    assert set(counted.rows()) == {("M09", 0, 0)}


def test_a_failed_data_vintage_holds_its_artifacts_later_vintages_and_the_others_go_on(ces) -> None:
```

In `packages/bls-stats/src/bls_stats/tests/native/test_native_commands.py`, replace:

```python
from bls_stats.registry import REGISTRY
from deltalake import DeltaTable
from native_doubles import archived_store
from seed_doubles import log_run, seeded_store, write_releases
from store_doubles import Edit, by_key, derive_vintage, labstat
from typer.testing import CliRunner

```

with:

```python
from bls_stats.registry import REGISTRY
from deltalake import DeltaTable
from native_doubles import archived_store
from seed_doubles import SEED_RELEASES, log_run, seeded_store, write_releases
from store_doubles import Edit, by_key, derive_vintage, labstat
from typer.testing import CliRunner

```

In `packages/bls-stats/src/bls_stats/tests/native/test_native_commands.py`, replace:

```python


def _captured(root: Path) -> list[dict[str, Any]]:
    """A capture root holding the fixtures, created by the seed run, with no event yet."""
    rows = archived_store(root)
    log_run(str(root), rows)
    return rows


```

with:

```python


def _captured(root: Path) -> list[dict[str, Any]]:
    """A capture root holding the fixtures, created by the seed run, with the calendar's releases
    before each `T₀` (`SEED_RELEASES`) and no event yet."""
    rows = archived_store(root)
    log_run(str(root), rows)
    write_releases(str(root), SEED_RELEASES)
    return rows


```

In `packages/bls-stats/src/bls_stats/tests/capture/test_sweep.py`, replace:

```python
from bls_stats.native.driver import seed
from bls_stats.registry import REGISTRY
from capture_doubles import (
    DAY_1,
    LM_2,
    FakeBLS,
```

with:

```python
from bls_stats.native.driver import seed
from bls_stats.registry import REGISTRY
from capture_doubles import (
    CALENDAR_FIXTURES,
    DAY_1,
    LM_2,
    FakeBLS,
```

In `packages/bls-stats/src/bls_stats/tests/capture/test_sweep.py`, replace:

```python
    assert lines[2:] == [
        f"{program}: not seeded: its vintages stay pending" for program in REGISTRY
    ]
    assert seed(str(root), "jolts").exit_code == 0  # backfill's seed commit
    clock.next_day()
    bls.files[JOLTS_DATA.url] = Served(_jolts_body(b"1.2"), last_modified=LM_2)
```

with:

```python
    assert lines[2:] == [
        f"{program}: not seeded: its vintages stay pending" for program in REGISTRY
    ]
    schedule = (CALENDAR_FIXTURES / "jolts_schedule.html").read_bytes()
    bls.files[REGISTRY["jolts"].schedule_url] = Served(schedule)  # dates the seed's release
    refresh_calendar(root, clock, bls)
    assert seed(str(root), "jolts").exit_code == 0  # backfill's seed commit
    clock.next_day()
    bls.files[JOLTS_DATA.url] = Served(_jolts_body(b"1.2"), last_modified=LM_2)
```

- [x] **Step 2: Run them to see them fail**

```bash
P=packages/bls-stats/src/bls_stats
uv run --offline python -m pytest $P/tests/native/test_native_classify.py $P/tests/native/test_native_driver.py $P/tests/native/test_native_commands.py $P/tests/capture/test_sweep.py -q --no-cov -p no:cacheprovider 2>&1 | grep -E "^E +[a-zA-Z.]*Error|^[0-9]+ (error|failed|passed)"
```

Expected: a collection error, since `native.classify` does not exist yet; pytest stops at it,
before the other three files run:

```text
E   ModuleNotFoundError: No module named 'bls_stats.native.classify'
1 error
```

- [x] **Step 3: Write `classify`, and put it in the seam**

Create `packages/bls-stats/src/bls_stats/native/classify.py`:

```python
"""`classify`: each data vintage between the diff and the commit (BLS Reqs 10, 13; merge stage
S2.3 C4, C5, C9).

`classify(root, diff)` runs for each data vintage of a `seed`, `routine` or `out_of_cycle`
event, after `diff_vintage` and before `commit`, which upserts the event it returns. It reads
`ledger/release_event`, the resolved calendar and the diff, and writes nothing.

**Declaring** (C4). An event is declared once, at its first data vintage, and every later vintage
and re-parse reuses the declaration: an event whose `t_max_*` is set is declared, and a calendar
that has changed since is never read for it again.
- A `routine` event's `t_max_*` is its matched release's calendar `ref_date`, as a native period:
  the release of the program's data series (`jolts` for the national family, `jltst` for the
  state family) whose `scheduled_at` is the event's. A release with no `ref_date` falls back to
  the vintage's newest period in the event's family.
- The `seed` event's is the program's latest data release with a `ref_date` at or before `T₀`,
  the seed's `knowledge_time`. With none, the vintage fails (`DeclarationError`).
- An `out_of_cycle` event's is the `t_max` in force, the newest `t_max_*` among the program's
  other `seed`, `routine` and `out_of_cycle` events of its family at or before its
  `knowledge_time`. At each of its vintages it is advanced to the vintage's newest period when
  that is newer (an early posting).
- A `routine` event takes `benchmark` when its `t_max_*` is its family's annual period, and its
  `expected_footprint` is `footprint`'s. A JOLTS national event's also holds the state family's
  cells, since the state rows ride its vintage: under the interim rule, `t_max` alone at each
  seasonality's newest state period; under the national rule, national's stages (C10).
- Only the columns Req 10 lets `classify` set change: `t_max_*`, `secondary_kinds` and the
  footprints. `release_kind`, an input to the event's id, never does.

**The counters** (C5) are `native.counters.counters` over the declared event and the program's
stored events.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace

import polars as pl

from bls_stats.capture.calendar import DATA_SERIES, resolved_calendar
from bls_stats.core.periods import Period, ref_date
from bls_stats.findings.ledger import Finding
from bls_stats.native.bind import stored_events
from bls_stats.native.counters import Counters, counters
from bls_stats.native.diff import DIFF_KINDS, VintageDiff
from bls_stats.native.events import ReleaseEvent
from bls_stats.native.footprint import (
    JOLTS_STATE_RULE,
    SEASONALITIES,
    Cell,
    annual_period,
    footprint,
    native_period,
    period_code,
)


class DeclarationError(ValueError):
    """An event `classify` cannot declare (C4): a seed with no calendar release at or before
    `T₀`, or an event with no period to take."""


@dataclass(frozen=True)
class Classification:
    """What `classify` gives `commit` for one data vintage (C9).

    Attributes:
        event: The vintage's event, declared (C4).
        findings: The diff's findings.
        counters: The counter expressions for the vintage's rows (C5).
    """

    event: ReleaseEvent
    findings: tuple[Finding, ...]
    counters: Counters


def classify(root: str, diff: VintageDiff, *, state_rule: str = JOLTS_STATE_RULE) -> Classification:
    """Classify one data vintage's diff (C9): declare its event, and give its counters.

    Args:
        root: The store root.
        diff: `diff_vintage`'s result, under a `seed`, `routine` or `out_of_cycle` event.
        state_rule: The JOLTS state family's rule (`footprint.STATE_RULES`).

    Returns:
        The classification. Nothing is written.

    Raises:
        DeclarationError: The event's `t_max` cannot be declared.
    """
    events = stored_events(root, diff.event.program)
    event = _declare(root, diff, events, state_rule)
    return Classification(
        event, diff.findings, counters(event, events.values(), state_rule=state_rule)
    )


def _declare(
    root: str, diff: VintageDiff, events: Mapping[str, ReleaseEvent], state_rule: str
) -> ReleaseEvent:
    """The diff's event, declared (C4): as stored when it is, but for an early posting."""
    event = diff.event
    held, newest = _period(event), _newest(diff, event.geography_family)
    if event.release_kind == "out_of_cycle":
        base = held if held is not None else _in_force(event, events.values())
        t_max = max((p for p in (base, newest) if p is not None), default=None)
        if t_max is not None and t_max == held:
            return event
    elif held is not None:
        return event
    elif event.release_kind == "seed":
        t_max = _seed_t_max(root, event)
    else:
        t_max = _release_t_max(root, event) or newest
    if t_max is None:
        raise DeclarationError(
            f"{event.program}: the {event.release_kind} event at "
            f"{event.knowledge_time.isoformat()} has no period to declare: no calendar "
            "ref_date, no t_max in force and no dated row"
        )
    return _declared(event, t_max, diff, state_rule)


def _declared(
    event: ReleaseEvent, t_max: Period, diff: VintageDiff, state_rule: str
) -> ReleaseEvent:
    """The event with its `t_max_*`, and a `routine` event's kinds and expected footprint."""
    program, family = event.program, event.geography_family
    code, day = period_code(program, t_max), ref_date(program, *t_max)
    if event.release_kind != "routine":
        return replace(event, t_max_period_code=code, t_max_ref_date=day)
    kinds = ("benchmark",) if t_max[1] == annual_period(program, family) else ()
    cells = footprint(program, kinds, t_max, family, state_rule=state_rule)
    if program == "jolts" and family == "national":
        cells += _state_cells(diff, t_max, state_rule)
    return replace(
        event,
        secondary_kinds=kinds,
        t_max_period_code=code,
        t_max_ref_date=day,
        expected_footprint=cells,
    )


def _state_cells(diff: VintageDiff, t_max: Period, state_rule: str) -> tuple[Cell, ...]:
    """The state family's cells on a JOLTS national event (C10)."""
    if state_rule == "national":
        return footprint("jolts", (), t_max, "state", state_rule=state_rule)
    cells: list[Cell] = []
    for seasonality in SEASONALITIES["jolts"]:
        day = diff.newest.get(("state", seasonality))
        if day is not None:
            staged = footprint("jolts", (), native_period("jolts", day), "state")
            cells += [cell for cell in staged if cell.seasonality == seasonality]
    return tuple(cells)


def _in_force(event: ReleaseEvent, events: Iterable[ReleaseEvent]) -> Period | None:
    """The `t_max` in force at an event (C4)."""
    periods = [
        _period(other)
        for other in events
        if other.release_event_id != event.release_event_id
        and other.release_kind in DIFF_KINDS
        and other.geography_family == event.geography_family
        and other.knowledge_time <= event.knowledge_time
        and other.t_max_ref_date is not None
    ]
    return max(periods, default=None)


def _seed_t_max(root: str, event: ReleaseEvent) -> Period:
    """The seed's `t_max`: the latest data release with a `ref_date` at or before `T₀`."""
    calendar = resolved_calendar(root)
    dated = (
        None
        if calendar is None
        else calendar.filter(
            (pl.col("program") == event.program)
            & pl.col("series").is_in(DATA_SERIES[event.program])
            & pl.col("ref_date").is_not_null()
            & (pl.col("scheduled_at") <= event.knowledge_time)
        )
    )
    if dated is None or not dated.height:
        raise DeclarationError(
            f"{event.program}: the calendar declares no release at or before T₀ "
            f"({event.knowledge_time.isoformat()}), so the seed's t_max cannot be declared"
        )
    return native_period(event.program, dated.sort("scheduled_at")["ref_date"][-1])


def _release_t_max(root: str, event: ReleaseEvent) -> Period | None:
    """A `routine` event's matched release's `ref_date`, as a native period; `None` without."""
    calendar = resolved_calendar(root)
    if calendar is None:
        return None
    series = ("jltst",) if event.geography_family == "state" else DATA_SERIES[event.program]
    matched = calendar.filter(
        (pl.col("program") == event.program)
        & pl.col("series").is_in(series)
        & (pl.col("scheduled_at") == event.scheduled_at)
    )["ref_date"].drop_nulls()
    return native_period(event.program, matched[0]) if len(matched) else None


def _newest(diff: VintageDiff, family: str | None) -> Period | None:
    """The vintage's newest period among its rows of one family."""
    days = [day for (held, _), day in diff.newest.items() if held == family]
    return native_period(diff.event.program, max(days)) if days else None


def _period(event: ReleaseEvent) -> Period | None:
    """An event's declared `t_max_*` as a native period; `None` when it is not declared."""
    if event.t_max_ref_date is None:
        return None
    return native_period(event.program, event.t_max_ref_date)
```

In `packages/bls-stats/src/bls_stats/native/diff.py`, replace:

```python
6. gives each cell its change against its state row (`assign_changes`), and writes `deleted`
   for a live state row in scope that the vintage no longer carries.

The result, a `VintageDiff`, carries what stage S2.3's `classify` reads between the diff and
`commit`: the changed rows, `t_max` and the findings.
"""

import re
```

with:

```python
6. gives each cell its change against its state row (`assign_changes`), and writes `deleted`
   for a live state row in scope that the vintage no longer carries.

The result, a `VintageDiff`, carries what `native.classify` reads between the diff and `commit`
(merge stage S2.3 C9): the changed rows, `t_max`, the newest period per family and seasonality,
and the findings.
"""

import re
```

In `packages/bls-stats/src/bls_stats/native/diff.py`, replace:

```python
from bls_stats.capture.ledger import empty_table
from bls_stats.findings.ledger import Finding
from bls_stats.native.events import EventError, ReleaseEvent, check_event
from bls_stats.native.parse import NativeParseError, native_parser, parse_vintage
from bls_stats.native.rows import (
    PROVENANCE_BY_KIND,
```

with:

```python
from bls_stats.capture.ledger import empty_table
from bls_stats.findings.ledger import Finding
from bls_stats.native.events import EventError, ReleaseEvent, check_event
from bls_stats.native.footprint import FAMILY
from bls_stats.native.parse import NativeParseError, native_parser, parse_vintage
from bls_stats.native.rows import (
    PROVENANCE_BY_KIND,
```

In `packages/bls-stats/src/bls_stats/native/diff.py`, replace:

```python
        replay: Whether the log records the vintage's transaction, so its rows are there (C8).
        t_max: The newest period among the vintage's rows, as (`period_code`, `ref_date`);
            `None` for a vintage with no row.
        cells: The vintage's rows per period: `ref_date`, `period_code` and `cells`.
        findings: The parse's and the checks' findings, under the event.
        observation_version: The `store/observation` version the diff read; `None` before the
```

with:

```python
        replay: Whether the log records the vintage's transaction, so its rows are there (C8).
        t_max: The newest period among the vintage's rows, as (`period_code`, `ref_date`);
            `None` for a vintage with no row.
        newest: The newest `ref_date` among the vintage's rows per (geography family,
            seasonality): the family is `footprint.FAMILY`'s (merge stage S2.3 C4).
        cells: The vintage's rows per period: `ref_date`, `period_code` and `cells`.
        findings: The parse's and the checks' findings, under the event.
        observation_version: The `store/observation` version the diff read; `None` before the
```

In `packages/bls-stats/src/bls_stats/native/diff.py`, replace:

```python
    rows: pl.DataFrame
    replay: bool
    t_max: tuple[str, date] | None
    cells: pl.DataFrame
    findings: tuple[Finding, ...]
    observation_version: int | None
```

with:

```python
    rows: pl.DataFrame
    replay: bool
    t_max: tuple[str, date] | None
    newest: Mapping[tuple[str | None, str], date]
    cells: pl.DataFrame
    findings: tuple[Finding, ...]
    observation_version: int | None
```

In `packages/bls-stats/src/bls_stats/native/diff.py`, replace:

```python
        rows=rows,
        replay=replay,
        t_max=_t_max(cells),
        cells=cells,
        findings=tuple(findings),
        observation_version=version,
```

with:

```python
        rows=rows,
        replay=replay,
        t_max=_t_max(cells),
        newest=_newest(typed),
        cells=cells,
        findings=tuple(findings),
        observation_version=version,
```

In `packages/bls-stats/src/bls_stats/native/diff.py`, replace:

```python
        return None
    newest = dated.sort("ref_date").row(-1, named=True)
    return newest["period_code"], newest["ref_date"]
```

with:

```python
        return None
    newest = dated.sort("ref_date").row(-1, named=True)
    return newest["period_code"], newest["ref_date"]


def _newest(typed: pl.DataFrame) -> dict[tuple[str | None, str], date]:
    """The newest `ref_date` per (family, seasonality), over the typed rows with one."""
    groups = typed.group_by(FAMILY.alias("family"), "seasonality").agg(pl.col("ref_date").max())
    return {
        (row["family"], row["seasonality"]): row["ref_date"]
        for row in groups.drop_nulls("ref_date").iter_rows(named=True)
    }
```

In `packages/bls-stats/src/bls_stats/native/driver.py`, replace:

```python
2. **Binding.** It binds every vintage of the program up to the latest one selected, in
   `sequence` order (`native.bind.bind`), and persists each new binding before any commit: it
   puts the event (`put_event`) and sets the vintage's `release_event_id`, its state unchanged.
3. **Each selected vintage,** in `sequence` order, by its binding's form: a data vintage is diffed
   and committed under its event, the event's `t_max_*` the newest over its data vintages; a
   catalog goes through `commit_catalog`; an announcement or a revisions CSV is marked `skipped`,
   with its event or none. A vintage already `parsed` or `skipped` is left as it is: re-diffing an
   unchanged vintage after a later commit of its scope would raise `ChainOrderError` (S2.2's I3).
4. **Fail-stop.** A data vintage is `held` while an earlier vintage of its artifact is neither
   `parsed` nor `skipped`, so no later print commits before an earlier one.
5. **Exceptions.** Any exception but `ProgramHalted` marks the vintage `failed`, with its event and
```

with:

```python
2. **Binding.** It binds every vintage of the program up to the latest one selected, in
   `sequence` order (`native.bind.bind`), and persists each new binding before any commit: it
   puts the event (`put_event`) and sets the vintage's `release_event_id`, its state unchanged.
3. **Each selected vintage,** in `sequence` order, by its binding's form: a data vintage is
   diffed, classified (`native.classify`: its event declared at its first data vintage, and its
   counters; merge stage S2.3 C9) and committed under its event; a catalog goes through
   `commit_catalog`; an announcement or a revisions CSV is marked `skipped`, with its event or
   none. A vintage already `parsed` or `skipped` is left as it is: re-diffing an unchanged vintage
   after a later commit of its scope would raise `ChainOrderError` (S2.2's I3).
4. **Fail-stop.** A data vintage is `held` while an earlier vintage of its artifact is neither
   `parsed` nor `skipped`, so no later print commits before an earlier one.
5. **Exceptions.** Any exception but `ProgramHalted` marks the vintage `failed`, with its event and
```

In `packages/bls-stats/src/bls_stats/native/driver.py`, replace:

```python

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date
from typing import Any

import polars as pl
```

with:

```python

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

import polars as pl
```

In `packages/bls-stats/src/bls_stats/native/driver.py`, replace:

```python
from bls_stats.capture.ledger import read_table
from bls_stats.native.bind import BindError, Binding, bind, seed_of, stored_events
from bls_stats.native.catalog import commit_catalog
from bls_stats.native.commit import ProgramHalted, check_halt, commit, mark_vintage
from bls_stats.native.diff import diff_vintage
from bls_stats.native.events import ReleaseEvent, put_event
```

with:

```python
from bls_stats.capture.ledger import read_table
from bls_stats.native.bind import BindError, Binding, bind, seed_of, stored_events
from bls_stats.native.catalog import commit_catalog
from bls_stats.native.classify import classify
from bls_stats.native.commit import ProgramHalted, check_halt, commit, mark_vintage
from bls_stats.native.diff import diff_vintage
from bls_stats.native.events import ReleaseEvent, put_event
```

In `packages/bls-stats/src/bls_stats/native/driver.py`, replace:

```python
    vintage_id = vintage["file_vintage_id"]
    try:
        if binding.form == "data":
            stored = events[event_id]
            diff = diff_vintage(root, vintage, stored)
            event = newest_t_max(stored, diff.t_max)
            done = commit(root, diff, event)
            events[event_id] = event
        elif binding.form == "catalog":
            done = commit_catalog(root, vintage, events[event_id])
        else:
```

with:

```python
    vintage_id = vintage["file_vintage_id"]
    try:
        if binding.form == "data":
            diff = diff_vintage(root, vintage, events[event_id])
            classified = classify(root, diff)
            diff = replace(diff, findings=classified.findings)
            done = commit(root, diff, classified.event, classified.counters)
            events[event_id] = classified.event
        elif binding.form == "catalog":
            done = commit_catalog(root, vintage, events[event_id])
        else:
```

In `packages/bls-stats/src/bls_stats/native/driver.py`, replace:

```python
    if done.parse_state == "failed":
        return _outcome(binding, "failed", _parse_error(root, vintage_id))
    return _outcome(binding, "parsed")


def newest_t_max(event: ReleaseEvent, t_max: tuple[str, date] | None) -> ReleaseEvent:
    """The event with `t_max_*` the newest of its own and a diff's (C4).

    Args:
        event: The stored event.
        t_max: A diff's `t_max`: (`period_code`, `ref_date`), or `None`.

    Returns:
        The event, with the diff's `t_max_*` when its `ref_date` is later than the event's or the
        event has none.
    """
    if t_max is None or (event.t_max_ref_date is not None and event.t_max_ref_date >= t_max[1]):
        return event
    period_code, ref_date = t_max
    return replace(event, t_max_period_code=period_code, t_max_ref_date=ref_date)


def _event_id(binding: Binding) -> str | None:
```

with:

```python
    if done.parse_state == "failed":
        return _outcome(binding, "failed", _parse_error(root, vintage_id))
    return _outcome(binding, "parsed")


def _event_id(binding: Binding) -> str | None:
```

In `packages/bls-stats/src/bls_stats/native/commit.py`, replace:

```python
0. It refuses, before any write, a halted program (`ProgramHalted`), an `event` that is not the
   diff's, and a diff whose `store/observation` version the log has moved past (`StaleDiff`).
1. It upserts the event (`put_event`). An `event` argument replaces the diff's: this is how
   S2.3's `classify` passes the kinds it assigns.
2. If a finding blocks, it records the findings and marks the vintage `failed`, with the event's
   id and the blocking rule ids, and writes nothing to `store/`.
3. It appends the changed rows, with the counters applied (`native.counters`, merge stage S2.3
```

with:

```python
0. It refuses, before any write, a halted program (`ProgramHalted`), an `event` that is not the
   diff's, and a diff whose `store/observation` version the log has moved past (`StaleDiff`).
1. It upserts the event (`put_event`). An `event` argument replaces the diff's: this is how
   `native.classify` passes the event it declares (merge stage S2.3 C4).
2. If a finding blocks, it records the findings and marks the vintage `failed`, with the event's
   id and the blocking rule ids, and writes nothing to `store/`.
3. It appends the changed rows, with the counters applied (`native.counters`, merge stage S2.3
```

In `packages/bls-stats/src/bls_stats/native/commit.py`, replace:

```python
    Args:
        root: The store root.
        diff: `diff_vintage`'s result.
        event: The event to commit under, with the kinds S2.3's `classify` assigns; `None` for
            the diff's. Its id and its `knowledge_time_source` must be the diff's.
        counters: The counter expressions (merge stage S2.3 C5), applied after the blocks to
            the rows appended; `None` leaves the rows' counters null.

```

with:

```python
    Args:
        root: The store root.
        diff: `diff_vintage`'s result.
        event: The event to commit under, as `classify` declares it (merge stage S2.3 C4);
            `None` for the diff's. Its id and its `knowledge_time_source` must be the diff's.
        counters: The counter expressions (merge stage S2.3 C5), applied after the blocks to
            the rows appended; `None` leaves the rows' counters null.

```

In `packages/bls-stats/src/bls_stats/native/bind.py`, replace:

```python
of the same call create count as existing, so every call gives a vintage the same event. An
event's clocks are those of the vintage that created it. `geography_family` is `state` for a
JOLTS event matched to `jltst` and `national` for any other JOLTS event, the seed's included.
`t_max_*` is the routine's to set, from the diff.
"""

from collections import defaultdict
```

with:

```python
of the same call create count as existing, so every call gives a vintage the same event. An
event's clocks are those of the vintage that created it. `geography_family` is `state` for a
JOLTS event matched to `jltst` and `national` for any other JOLTS event, the seed's included.
`t_max_*`, `secondary_kinds` and the footprints are `native.classify`'s to set (merge stage S2.3
C4).
"""

from collections import defaultdict
```

- [x] **Step 4: Run the tests to see them pass**

```bash
P=packages/bls-stats/src/bls_stats
uv run --offline python -m pytest $P/tests/native/test_native_classify.py $P/tests/native/test_native_driver.py $P/tests/native/test_native_commands.py $P/tests/capture/test_sweep.py -q --no-cov -p no:cacheprovider 2>&1 | tail -1
```

Expected: `102 passed`.

- [x] **Step 5: Stage and run the producer gate**

```bash
P=packages/bls-stats/src/bls_stats
git add $P/native/classify.py $P/native/diff.py $P/native/driver.py $P/native/commit.py $P/native/bind.py $P/tests/native/test_native_classify.py $P/tests/native/seed_doubles.py $P/tests/native/test_native_driver.py $P/tests/native/test_native_commands.py $P/tests/capture/test_sweep.py
```

Run the producer gate (Conventions). Expected: `783 passed, 7 deselected`, and the gate's
other lines.

- [x] **Step 6: Commit**

```bash
git diff --cached --name-status
git commit -m "Declare each event at its first data vintage, and classify between diff and commit (plan 30, Task 4)"
```

---

### Task 5: N2, N3, `schedule_divergence` and `routine_cardinality` (C7)

`classify` runs C7's rules after declaring. Their findings join the diff's, so a block aborts the
commit, and each is raised under the vintage's event at its registry stage (`classify`), so its id
is the same at every re-run. The seed runs N2 and N3 only; an `out_of_cycle` event runs N2, N3 and
`schedule_divergence`; a `routine` event runs every rule. The four rule ids are registered already
(`findings/rules.py`, S2.1).
- **`n2_knowledge_time_bound`** (block): the event's `knowledge_time` is later than the vintage's
  `first_observed_at` plus the program's tolerance. No event carries `early_artifact`, since
  binding has no look-ahead.
- **`n3_no_feed_knowledge_time`** (block): the instant is not its source's recorded clock: a
  `scheduled` event's own `scheduled_at`; an `observed` event's `first_observed_at`, or another
  event's `knowledge_time` (Req 10's `max(f, kt_prev(A))`); the seed's `T₀` as `seed_of` derives
  it from `ledger/fetch_log`. Only persisted fields are read, never the live calendar (C7).
- **`schedule_divergence`** (warn), in three clauses: (a) at the event's first data vintage, it
  carries `late_artifact`; (b) the vintage carries a period newer than the event's declared
  `t_max`, or, for an `out_of_cycle` event, than the `t_max` in force (an early posting); (c) a
  CES, JOLTS or BED vintage's newest period is older than its routine event's declared `t_max`.
- **`routine_cardinality`** (warn): at a routine event's first data vintage, its declared `t_max`
  is not one period after the `t_max` in force: a skipped or combined release.

"First data vintage" is the diff's stored event having no `t_max_*` yet: the event is declared at
this vintage. The tests break N2 and N3 each on a CES routine event, fire each divergence clause
and none on time, and fire the cardinality warn on a release that skips a period. The driver's
early-posting test gains its warn, and its halt test now reads only the blocks, since the rules
may record warns beside N6's block.

**Files:**
- Modify: `$P/native/classify.py`
- Modify: `$P/tests/native/test_native_classify.py`, `$P/tests/native/test_native_driver.py`

**Interfaces:**
- Consumes: Task 4's `classify`, `_declare`, `_in_force`, `_newest` and `_period`;
  `bind.seed_of`; `rows.make_finding`; `core.periods.shift`; `REGISTRY[program].tolerance`.
- Produces: `Classification.findings` holds the diff's findings, then the rules'. In
  `classify.py`: `_rules(root, diff, event, events)` and `_finding(rule_id, diff, event, subject,
  detail, stage="classify")`, which Tasks 6 and 7 extend; `_label(program, period)`, a period as
  a finding shows it (`2026 M09`). In `test_native_classify.py`: `_august_only()`.

- [x] **Step 1: Write the failing tests**

In `packages/bls-stats/src/bls_stats/tests/native/test_native_classify.py`, replace:

```python
(`_et`) in 2026.
"""

from datetime import UTC, date, datetime
from typing import Any
from zoneinfo import ZoneInfo

import polars as pl
from bls_stats.capture.artifacts import PREBMK_URL
from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import Ledger, file_vintage_row, read_table
```

with:

```python
(`_et`) in 2026.
"""

from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import polars as pl
import pytest
from bls_stats.capture.artifacts import PREBMK_URL
from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import Ledger, file_vintage_row, read_table
```

In `packages/bls-stats/src/bls_stats/tests/native/test_native_classify.py`, replace:

```python
from bls_stats.native import commit as committer
from bls_stats.native.bind import ANNOUNCEMENT_SERIES, seed_of, stored_events
from bls_stats.native.classify import classify
from bls_stats.native.diff import diff_vintage
from bls_stats.native.driver import parse
from bls_stats.native.events import ReleaseEvent, put_event
```

with:

```python
from bls_stats.native import commit as committer
from bls_stats.native.bind import ANNOUNCEMENT_SERIES, seed_of, stored_events
from bls_stats.native.classify import classify
from bls_stats.native.commit import mark_vintage
from bls_stats.native.diff import diff_vintage
from bls_stats.native.driver import parse
from bls_stats.native.events import ReleaseEvent, put_event
```

In `packages/bls-stats/src/bls_stats/tests/native/test_native_classify.py`, replace:

```python
    assert footprints == (None, None, None)
    findings = read_findings(root, "ces")
    assert findings.filter(pl.col("release_event_id") == event.release_event_id).height == 0
```

with:

```python
    assert footprints == (None, None, None)
    findings = read_findings(root, "ces")
    assert findings.filter(pl.col("release_event_id") == event.release_event_id).height == 0


@pytest.mark.parametrize(
    ("hours", "scheduled", "rule"),
    [
        (7, 7, "n2_knowledge_time_bound"),  # 7 hours after its vintage: past the tolerance
        (-1, -2, "n3_no_feed_knowledge_time"),  # an hour before its vintage, not its schedule
    ],
)
def test_an_event_that_breaks_n2_or_n3_blocks_its_vintage(tmp_path, hours, scheduled, rule) -> None:
    root, rows = str(tmp_path), seeded_store(tmp_path)
    parse(root, "ces", "pending")
    observed = _et(10, 2, 8, 31)
    vintage = derive_vintage(tmp_path, by_key(rows, CES_DATA), _september(), observed_at=observed)
    event = ReleaseEvent(
        "ces",
        "routine",
        observed + timedelta(hours=hours),
        "scheduled",
        scheduled_at=observed + timedelta(hours=scheduled),
    )
    put_event(root, event)  # a binding the routine never makes, persisted as if it had
    fvid = vintage["file_vintage_id"]
    mark_vintage(root, fvid, state="pending", release_event_id=event.release_event_id)
    (outcome,) = parse(root, "ces", "pending").outcomes
    assert (outcome.outcome, outcome.detail) == ("failed", rule)
    assert read_findings(root, "ces").filter(pl.col("rule_id") == rule)[
        "file_vintage_id"
    ].to_list() == [fvid]
    assert scan_log(root).filter(pl.col("file_vintage_id") == fvid).collect().height == 0


def _august_only() -> Edit:
    """A CES vintage whose newest period is still M08: A's M08 revised."""
    return labstat(
        lambda r: {**r, "value": "999.5"} if (r["series_id"], r["period"]) == (A, "M08") else r
    )


@pytest.mark.parametrize(
    ("ref", "edit", "hour", "subjects"),
    [
        (date(2026, 9, 12), _september, 8, set()),  # on time, carrying its declared M09
        (date(2026, 9, 12), _september, 15, {"late artifact"}),  # seven hours late
        (date(2026, 8, 12), _september, 8, {"period after t_max"}),  # M09 past a declared M08
        (date(2026, 9, 12), _august_only, 8, {"period before t_max"}),  # M08 short of M09
    ],
)
def test_schedule_divergence_warns_on_each_clause_and_not_on_time(
    tmp_path, ref, edit, hour, subjects
) -> None:
    root, rows = str(tmp_path), seeded_store(tmp_path, [(*OCTOBER[:3], ref)])
    parse(root, "ces", "pending")
    derive_vintage(tmp_path, by_key(rows, CES_DATA), edit(), observed_at=_et(10, 2, hour, 31))
    assert parse(root, "ces", "pending").exit_code == 0  # a warn never fails the vintage
    warned = read_findings(root, "ces").filter(pl.col("rule_id") == "schedule_divergence")
    assert set(warned["subject"]) == subjects


@pytest.mark.parametrize(("ref", "fires"), [(date(2026, 9, 12), False), (date(2026, 10, 12), True)])
def test_routine_cardinality_warns_on_a_release_that_skips_a_period(tmp_path, ref, fires) -> None:
    root, rows = str(tmp_path), seeded_store(tmp_path, [(*OCTOBER[:3], ref)])
    parse(root, "ces", "pending")
    derive_vintage(tmp_path, by_key(rows, CES_DATA), _september(), observed_at=_et(10, 2, 8, 31))
    assert parse(root, "ces", "pending").exit_code == 0
    assert ("routine_cardinality" in set(read_findings(root, "ces")["rule_id"])) is fires
```

In `packages/bls-stats/src/bls_stats/tests/native/test_native_driver.py`, replace:

```python
    written = scan_log(root).filter(pl.col("release_event_id") == event.release_event_id)
    counted = written.select("period_code", "revision", "benchmark").collect()
    assert set(counted.rows()) == {("M09", 0, 0)}


def test_a_failed_data_vintage_holds_its_artifacts_later_vintages_and_the_others_go_on(ces) -> None:
```

with:

```python
    written = scan_log(root).filter(pl.col("release_event_id") == event.release_event_id)
    counted = written.select("period_code", "revision", "benchmark").collect()
    assert set(counted.rows()) == {("M09", 0, 0)}
    warned = read_findings(root, "ces").filter(pl.col("rule_id") == "schedule_divergence")
    assert warned["subject"].to_list() == ["period after t_max"]  # an early posting


def test_a_failed_data_vintage_holds_its_artifacts_later_vintages_and_the_others_go_on(ces) -> None:
```

In `packages/bls-stats/src/bls_stats/tests/native/test_native_driver.py`, replace:

```python
    for row in (prebmk, catalog, later):  # every form stops, the announcement's included
        stored = _vintage(root, row["file_vintage_id"])
        assert (stored["parse_state"], stored["release_event_id"] is not None) == ("pending", True)
    assert read_findings(root, "ces")["rule_id"].to_list() == ["n6_prev_value_chain"]


@pytest.mark.parametrize(
```

with:

```python
    for row in (prebmk, catalog, later):  # every form stops, the announcement's included
        stored = _vintage(root, row["file_vintage_id"])
        assert (stored["parse_state"], stored["release_event_id"] is not None) == ("pending", True)
    blocks = read_findings(root, "ces").filter(pl.col("severity") == "block")
    assert blocks["rule_id"].to_list() == ["n6_prev_value_chain"]


@pytest.mark.parametrize(
```

- [x] **Step 2: Run them to see them fail**

```bash
P=packages/bls-stats/src/bls_stats
uv run --offline python -m pytest $P/tests/native/test_native_classify.py $P/tests/native/test_native_driver.py -q --no-cov -p no:cacheprovider 2>&1 | grep -E "^E +[a-zA-Z.]*Error|^[0-9]+ (error|failed|passed)"
```

Expected: seven failures, each a finding the rules do not raise yet: N2 and N3 do not block,
no `schedule_divergence` clause or `routine_cardinality` warns, and the driver's early posting
records no warn:

```text
E       AssertionError: assert ('parsed', None) == ('failed', 'n...e_time_bound')
E       AssertionError: assert ('parsed', None) == ('failed', 'n...owledge_time')
E       AssertionError: assert set() == {'late artifact'}
E       AssertionError: assert set() == {'period after t_max'}
E       AssertionError: assert set() == {'period before t_max'}
E       AssertionError: assert ('routine_cardinality' in set()) is True
E       AssertionError: assert [] == ['period after t_max']
7 failed, 34 passed
```

- [x] **Step 3: Run the rules in `classify`**

In `packages/bls-stats/src/bls_stats/native/classify.py`, replace:

```python

**The counters** (C5) are `native.counters.counters` over the declared event and the program's
stored events.
"""

from collections.abc import Iterable, Mapping
```

with:

```python

**The counters** (C5) are `native.counters.counters` over the declared event and the program's
stored events.

**The rules** (C7) run after declaring, and their findings join the diff's, so a block aborts the
commit. Each is raised under the vintage's event at its registry stage, so its id is the same at
every re-run. The seed runs N2 and N3 only; an `out_of_cycle` event runs N2, N3 and
`schedule_divergence`; a `routine` event runs every rule.
- `n2_knowledge_time_bound` (block): the event's `knowledge_time` is later than the vintage's
  `first_observed_at` plus the program's tolerance. No event carries `early_artifact`, since
  binding has no look-ahead.
- `n3_no_feed_knowledge_time` (block): the instant is not its source's recorded clock: a
  `scheduled` event's own `scheduled_at`; an `observed` event's `first_observed_at`, or another
  event's `knowledge_time` (Req 10's `max(f, kt_prev(A))`); the seed's `T₀` as `seed_of` derives
  it from `ledger/fetch_log`. Only persisted fields are read, never the live calendar.
- `schedule_divergence` (warn): (a) at the event's first data vintage, it carries
  `late_artifact`; (b) the vintage carries a period newer than the event's declared `t_max`, or,
  for an `out_of_cycle` event, than the `t_max` in force (an early posting); (c) a CES, JOLTS or
  BED vintage's newest period is older than its routine event's declared `t_max`.
- `routine_cardinality` (warn): at a routine event's first data vintage, its declared `t_max` is
  not one period after the `t_max` in force: a skipped or combined release.
"""

from collections.abc import Iterable, Mapping
```

In `packages/bls-stats/src/bls_stats/native/classify.py`, replace:

```python
import polars as pl

from bls_stats.capture.calendar import DATA_SERIES, resolved_calendar
from bls_stats.core.periods import Period, ref_date
from bls_stats.findings.ledger import Finding
from bls_stats.native.bind import stored_events
from bls_stats.native.counters import Counters, counters
from bls_stats.native.diff import DIFF_KINDS, VintageDiff
from bls_stats.native.events import ReleaseEvent
```

with:

```python
import polars as pl

from bls_stats.capture.calendar import DATA_SERIES, resolved_calendar
from bls_stats.core.periods import Period, ref_date, shift
from bls_stats.findings.ledger import Finding
from bls_stats.native.bind import seed_of, stored_events
from bls_stats.native.counters import Counters, counters
from bls_stats.native.diff import DIFF_KINDS, VintageDiff
from bls_stats.native.events import ReleaseEvent
```

In `packages/bls-stats/src/bls_stats/native/classify.py`, replace:

```python
    native_period,
    period_code,
)


class DeclarationError(ValueError):
```

with:

```python
    native_period,
    period_code,
)
from bls_stats.native.rows import make_finding
from bls_stats.registry import REGISTRY


class DeclarationError(ValueError):
```

In `packages/bls-stats/src/bls_stats/native/classify.py`, replace:

```python

    Attributes:
        event: The vintage's event, declared (C4).
        findings: The diff's findings.
        counters: The counter expressions for the vintage's rows (C5).
    """

```

with:

```python

    Attributes:
        event: The vintage's event, declared (C4).
        findings: The diff's findings, then the rules' (C7).
        counters: The counter expressions for the vintage's rows (C5).
    """

```

In `packages/bls-stats/src/bls_stats/native/classify.py`, replace:

```python


def classify(root: str, diff: VintageDiff, *, state_rule: str = JOLTS_STATE_RULE) -> Classification:
    """Classify one data vintage's diff (C9): declare its event, and give its counters.

    Args:
        root: The store root.
```

with:

```python


def classify(root: str, diff: VintageDiff, *, state_rule: str = JOLTS_STATE_RULE) -> Classification:
    """Classify one data vintage's diff (C9): declare its event, run the rules, give the counters.

    Args:
        root: The store root.
```

In `packages/bls-stats/src/bls_stats/native/classify.py`, replace:

```python
    """
    events = stored_events(root, diff.event.program)
    event = _declare(root, diff, events, state_rule)
    return Classification(
        event, diff.findings, counters(event, events.values(), state_rule=state_rule)
    )


def _declare(
```

with:

```python
    """
    events = stored_events(root, diff.event.program)
    event = _declare(root, diff, events, state_rule)
    findings = (*diff.findings, *_rules(root, diff, event, events))
    return Classification(event, findings, counters(event, events.values(), state_rule=state_rule))


def _rules(
    root: str, diff: VintageDiff, event: ReleaseEvent, events: Mapping[str, ReleaseEvent]
) -> list[Finding]:
    """C7's rules for the event's kind: the seed runs N2 and N3 only."""
    first = diff.event.t_max_ref_date is None  # the event is declared at this vintage
    findings = [*_n2(diff, event), *_n3(root, diff, event, events)]
    if event.release_kind in ("routine", "out_of_cycle"):
        findings += _schedule_divergence(diff, event, events, first)
    if event.release_kind == "routine":
        findings += _routine_cardinality(diff, event, events, first)
    return findings


def _n2(diff: VintageDiff, event: ReleaseEvent) -> list[Finding]:
    """`n2_knowledge_time_bound`: the instant is later than the vintage's clock allows."""
    observed = diff.vintage["first_observed_at"]
    tolerance = REGISTRY[event.program].tolerance
    if event.knowledge_time <= observed + tolerance:
        return []
    detail = (
        f"knowledge_time {event.knowledge_time.isoformat()} is later than the vintage's "
        f"first_observed_at {observed.isoformat()} plus the tolerance {tolerance}"
    )
    return [_finding("n2_knowledge_time_bound", diff, event, "knowledge_time bound", detail)]


def _n3(
    root: str, diff: VintageDiff, event: ReleaseEvent, events: Mapping[str, ReleaseEvent]
) -> list[Finding]:
    """`n3_no_feed_knowledge_time`: the instant is not its source's recorded clock."""
    source = event.knowledge_time_source
    if source == "scheduled":
        clocks = {event.scheduled_at}
    elif source == "observed":
        others = [e for e in events.values() if e.release_event_id != event.release_event_id]
        clocks = {event.first_observed_at, *(other.knowledge_time for other in others)}
    elif source == "seed":
        seed = seed_of(root, event.program)
        clocks = {None if seed is None else seed.t0}
    else:
        clocks = set()
    if event.knowledge_time in clocks:
        return []
    detail = (
        f"a {source} knowledge_time {event.knowledge_time.isoformat()} is none of its source's "
        "recorded clocks"
    )
    return [_finding("n3_no_feed_knowledge_time", diff, event, "knowledge_time source", detail)]


def _schedule_divergence(
    diff: VintageDiff, event: ReleaseEvent, events: Mapping[str, ReleaseEvent], first: bool
) -> list[Finding]:
    """`schedule_divergence`'s three clauses (C7)."""
    findings = []
    if first and "late_artifact" in event.knowledge_time_flags:
        detail = f"the event binds late, at {event.knowledge_time.isoformat()}"
        findings.append(_finding("schedule_divergence", diff, event, "late artifact", detail))
    newest, t_max = _newest(diff, event.geography_family), _period(event)
    if newest is None:
        return findings
    program, routine = event.program, event.release_kind == "routine"
    bound = t_max if routine else _in_force(event, events.values())
    if bound is not None and newest > bound:
        detail = (
            f"the vintage carries {_label(program, newest)}, after the "
            f"{'declared' if routine else 'in-force'} t_max {_label(program, bound)}"
        )
        findings.append(_finding("schedule_divergence", diff, event, "period after t_max", detail))
    if routine and program != "qcew" and newest < t_max:
        detail = (
            f"the vintage's newest period {_label(program, newest)} is before the declared "
            f"t_max {_label(program, t_max)}"
        )
        findings.append(_finding("schedule_divergence", diff, event, "period before t_max", detail))
    return findings


def _routine_cardinality(
    diff: VintageDiff, event: ReleaseEvent, events: Mapping[str, ReleaseEvent], first: bool
) -> list[Finding]:
    """`routine_cardinality`: the declared `t_max` is not one period after the one in force."""
    held = _in_force(event, events.values())
    t_max = _period(event)
    if not first or held is None or t_max == shift(event.program, *held, 1):
        return []
    detail = (
        f"the declared t_max {_label(event.program, t_max)} is not one period after the t_max "
        f"in force, {_label(event.program, held)}"
    )
    return [_finding("routine_cardinality", diff, event, "routine cardinality", detail)]


def _finding(
    rule_id: str,
    diff: VintageDiff,
    event: ReleaseEvent,
    subject: str,
    detail: str,
    stage: str = "classify",
) -> Finding:
    return make_finding(rule_id, diff.vintage, event, subject=subject, detail=detail, stage=stage)


def _declare(
```

In `packages/bls-stats/src/bls_stats/native/classify.py`, replace:

```python
    if event.t_max_ref_date is None:
        return None
    return native_period(event.program, event.t_max_ref_date)
```

with:

```python
    if event.t_max_ref_date is None:
        return None
    return native_period(event.program, event.t_max_ref_date)


def _label(program: str, period: Period) -> str:
    """A period as a finding shows it, such as `2026 M09`."""
    return f"{period[0]} {period_code(program, period)}"
```

- [x] **Step 4: Run the tests to see them pass**

```bash
P=packages/bls-stats/src/bls_stats
uv run --offline python -m pytest $P/tests/native/test_native_classify.py $P/tests/native/test_native_driver.py -q --no-cov -p no:cacheprovider 2>&1 | tail -1
```

Expected: `41 passed`.

- [x] **Step 5: Stage and run the producer gate**

```bash
P=packages/bls-stats/src/bls_stats
git add $P/native/classify.py $P/tests/native/test_native_classify.py $P/tests/native/test_native_driver.py
```

Run the producer gate (Conventions). Expected: `791 passed, 7 deselected`, and the gate's
other lines.

- [x] **Step 6: Commit**

```bash
git diff --cached --name-status
git commit -m "Run N2, N3, schedule_divergence and routine_cardinality in classify (plan 30, Task 5)"
```

---

### Task 6: The two Req 13 blocks, and their way out (C7, C8)

`classify` adds Req 13's two blocks for a `routine` event, and `commit` releases a resolved one.
- **`benchmark_reference_period`** (block; CES, JOLTS's national family and BED):
  - (a) the declared `t_max` is not the annual period, and, in some seasonality, more than the
    program's `benchmark_shape` share of the family's live series revise a cell older than the
    routine reach and inside the annual window of `t_max`'s year. JOLTS counts NSA only, since
    its concurrent adjustment revises SA history at every release (C7). The share is per
    seasonality (owner default 7; Planned departure 3);
  - (b) exactly one of the declared `t_max` and the vintage's newest period (the diff's `t_max`)
    is the annual period.
- **`qcew_final_label`** (block; QCEW): a quarter the vintage writes at its terminal revision has
  had fewer prints before the event than that revision (owner default 9). Its prints are its seed
  prints (its stage plus one inside the seed's footprint, its print count beyond it, and none
  after the seed's `t_max`) and the stored `routine` events earlier by `knowledge_time` whose
  `expected_footprint` holds it.
- **The way out** (C8; owner default 8). `findings.rules.RELEASED_BY_RESOLVE` names the two. A
  finding of either that the ledger holds `resolved` no longer blocks, so a re-parse commits the
  vintage as classified and the finding stays on record. N2 and N3 stay hard, and N6's
  resolution stays `commit`'s halt (S2.2b C10).
- **The denominator.** `registry.ProgramSpec.benchmark_shape` is 0.5 for every program until V13
  calibrates it. `VintageDiff.live_series` counts the live `current_state` series (`unit_key`s)
  in the artifact's scope per (family, seasonality), from the read the diff already makes, which
  gains `seasonality` and `geographic_type` (C12; Task 9 measures it).

The tests block a CES benchmark-shaped revision at M03 and pass a one-series correction; block a
BED Q3 release that revises every SA series' history (the Testing section's BED case); count
JOLTS's NSA cells and not its SA ones; block a declared M01 against a vintage whose newest period
is not M01, and pass a matching one; block a QCEW quarter written final before its print count;
run only N2 and N3 on a seed; and re-parse a resolved Req 13 block to `parsed`, while a resolved
N2 still blocks.

**Files:**
- Modify: `$P/findings/rules.py`, `$P/registry.py`, `$P/native/diff.py`, `$P/native/classify.py`,
  `$P/native/commit.py`
- Modify: `$P/tests/native/test_native_classify.py`

**Interfaces:**
- Consumes: Task 1's `footprint`, `terminal`, `annual_period` and `FAMILY`; Task 5's `_rules`,
  `_finding` and `_label`; `findings.ledger.read_findings(root, program, state=…)`.
- Produces:
  - `findings.rules.RELEASED_BY_RESOLVE: tuple[str, ...] = ("benchmark_reference_period",
    "qcew_final_label")`;
  - `registry.ProgramSpec.benchmark_shape: float = 0.5`;
  - `native.diff.VintageDiff.live_series: Mapping[tuple[str | None, str], int]`;
  - `native.classify.REVISIONS = ("revised", "reinstated", "suppressed", "unsuppressed")`, the
    change kinds that revise an existing cell, which Task 7's observed footprint reads;
  - in `test_native_classify.py`: `_bumped(record)` and `_subjects(root, program, rule)`, which
    Task 7 reads.

- [x] **Step 1: Write the failing tests**

In `packages/bls-stats/src/bls_stats/tests/native/test_native_classify.py`, replace:

```python
from bls_stats.capture.artifacts import PREBMK_URL
from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import Ledger, file_vintage_row, read_table
from bls_stats.findings.ledger import read_findings
from bls_stats.native import commit as committer
from bls_stats.native.bind import ANNOUNCEMENT_SERIES, seed_of, stored_events
from bls_stats.native.classify import classify
```

with:

```python
from bls_stats.capture.artifacts import PREBMK_URL
from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import Ledger, file_vintage_row, read_table
from bls_stats.findings.ledger import read_findings, resolve
from bls_stats.native import commit as committer
from bls_stats.native.bind import ANNOUNCEMENT_SERIES, seed_of, stored_events
from bls_stats.native.classify import classify
```

In `packages/bls-stats/src/bls_stats/tests/native/test_native_classify.py`, replace:

```python
    derive_vintage(tmp_path, by_key(rows, CES_DATA), _september(), observed_at=_et(10, 2, 8, 31))
    assert parse(root, "ces", "pending").exit_code == 0
    assert ("routine_cardinality" in set(read_findings(root, "ces")["rule_id"])) is fires
```

with:

```python
    derive_vintage(tmp_path, by_key(rows, CES_DATA), _september(), observed_at=_et(10, 2, 8, 31))
    assert parse(root, "ces", "pending").exit_code == 0
    assert ("routine_cardinality" in set(read_findings(root, "ces")["rule_id"])) is fires


def _bumped(record: dict[str, str]) -> dict[str, str]:
    """A record with its value one higher; a `-` stays as it is."""
    try:
        return {**record, "value": str(float(record["value"]) + 1)}
    except ValueError:
        return record


def _subjects(root: str, program: str, rule: str) -> list[str]:
    """The subjects of one rule's findings."""
    return read_findings(root, program).filter(pl.col("rule_id") == rule)["subject"].to_list()


@pytest.mark.parametrize(("revised", "blocks"), [("every", True), ("one", False)])
def test_a_ces_benchmark_shaped_revision_at_m03_blocks_and_a_correction_does_not(
    tmp_path, revised, blocks
) -> None:
    at = datetime(2027, 4, 2, 12, 30, tzinfo=UTC)
    root, rows = str(tmp_path), seeded_store(tmp_path, [("ces", "empsit", at, date(2027, 3, 12))])
    parse(root, "ces", "pending")
    edit = labstat(lambda r: _bumped(r) if revised == "every" or r["series_id"] == A else r)
    vintage = derive_vintage(tmp_path, by_key(rows, CES_DATA), edit, observed_at=at)
    (outcome,) = parse(root, "ces", "pending").outcomes
    assert (outcome.outcome == "failed") is blocks
    assert _subjects(root, "ces", "benchmark_reference_period") == (
        ["benchmark shape"] if blocks else []
    )
    assert _event_of(root, "ces", vintage).t_max_period_code == "M03"


def test_a_bed_q3_release_revising_every_sa_series_history_blocks(tmp_path) -> None:
    at = datetime(2027, 1, 27, 15, 0, tzinfo=UTC)
    root, rows = str(tmp_path), seeded_store(tmp_path, [("bed", "cewbd", at, date(2026, 9, 12))])
    parse(root, "bed", "pending")
    edit = labstat(lambda r: _bumped(r) if r["series_id"][2] == "S" else r)
    derive_vintage(tmp_path, by_key(rows, "bed/bd.data.1.AllItems"), edit, observed_at=at)
    (outcome,) = parse(root, "bed", "pending").outcomes
    assert (outcome.outcome, outcome.detail) == ("failed", "benchmark_reference_period")


@pytest.mark.parametrize(("seasonal", "blocks"), [("S", False), ("U", True)])
def test_jolts_counts_only_nsa_cells_toward_a_benchmark_shape(tmp_path, seasonal, blocks) -> None:
    """A concurrent adjustment revises every SA series' history at a routine release, and does
    not block; the same revision of every NSA series does."""
    at = datetime(2027, 5, 4, 14, 0, tzinfo=UTC)
    release = ("jolts", "jolts", at, date(2027, 3, 31))
    root, rows = str(tmp_path), seeded_store(tmp_path, [release])
    parse(root, "jolts", "pending")
    edit = labstat(lambda r: _bumped(r) if r["series_id"][2] == seasonal else r)
    derive_vintage(tmp_path, by_key(rows, JOLTS_DATA), edit, observed_at=at)
    (outcome,) = parse(root, "jolts", "pending").outcomes
    assert (outcome.outcome == "failed") is blocks
    assert bool(_subjects(root, "jolts", "benchmark_reference_period")) is blocks


@pytest.mark.parametrize(("newest", "blocks"), [((2026, 12), True), ((2027, 1), False)])
def test_a_declared_m01_blocks_against_a_vintage_whose_newest_period_is_not(
    tmp_path, newest, blocks
) -> None:
    at = datetime(2027, 2, 5, 13, 30, tzinfo=UTC)
    root, rows = str(tmp_path), seeded_store(tmp_path, [("ces", "empsit", at, date(2027, 1, 12))])
    parse(root, "ces", "pending")
    year, month = newest
    added = {"year": str(year), "period": f"M{month:02d}"}
    edit = labstat(lambda r: [r, {**r, **added}] if r["period"] == "M08" else r)
    vintage = derive_vintage(tmp_path, by_key(rows, CES_DATA), edit, observed_at=at)
    (outcome,) = parse(root, "ces", "pending").outcomes
    assert (outcome.outcome == "failed") is blocks
    assert _subjects(root, "ces", "benchmark_reference_period") == (
        ["annual period"] if blocks else []
    )
    event = _event_of(root, "ces", vintage)
    assert (event.t_max_period_code, event.secondary_kinds) == ("M01", ("benchmark",))


@pytest.mark.parametrize(("skipped", "blocks"), [(False, False), (True, True)])
def test_qcew_final_label_blocks_a_quarter_final_before_its_print_count(
    tmp_path, skipped, blocks
) -> None:
    """The seed is at Q2 2025; the Q3 and Q4 2025 releases stage Q3; the Q1 2026 release writes
    Q3 at its terminal revision, its third print, or its second with the Q3 release skipped."""
    root, rows = str(tmp_path), archived_store(tmp_path)
    log_run(root, rows)
    seeded = ("qcew", "cewqtr", datetime(2025, 12, 3, 15, 0, tzinfo=UTC), date(2025, 6, 12))
    write_releases(root, [seeded, ("qcew", "cewqtr", _et(10, 7, 10), date(2026, 3, 12))])
    put_event(root, seed_of(root, "qcew").event)
    parse(root, "qcew", "pending")
    for quarter, day in ((3, 5), (4, 6)):  # the releases between, as stored events
        if skipped and quarter == 3:
            continue
        kt = _et(10, day, 10)
        put_event(
            root,
            ReleaseEvent(
                "qcew",
                "routine",
                kt,
                "scheduled",
                scheduled_at=kt,
                t_max_period_code=f"Q0{quarter}",
                t_max_ref_date=date(2025, 3 * quarter, 12),
                expected_footprint=footprint("qcew", (), (2025, quarter), None),
            ),
        )
    third = qcew(
        lambda r: [r, {**r, "qtr": "3"}] if (r["agglvl_code"], r["own_code"]) == ("10", "0") else r
    )
    derive_vintage(tmp_path, by_key(rows, SINGLEFILE), third, observed_at=_et(10, 7, 10, 5))
    (outcome,) = parse(root, "qcew", "pending").outcomes
    assert (outcome.outcome == "failed") is blocks
    assert _subjects(root, "qcew", "qcew_final_label") == (["final label"] if blocks else [])


def test_the_seed_runs_no_rule_but_n2_and_n3(tmp_path) -> None:
    """A QCEW seed writes final years, and raises no `qcew_final_label`: its prints would be
    the seed's own."""
    root = str(tmp_path)
    seeded_store(tmp_path)
    assert parse(root, "qcew", "pending").exit_code == 0
    assert read_findings(root, "qcew").height == 0


def test_a_resolved_req_13_block_reparses_to_parsed_as_classified(
    tmp_path,
) -> None:
    at = datetime(2027, 2, 5, 13, 30, tzinfo=UTC)
    root, rows = str(tmp_path), seeded_store(tmp_path, [("ces", "empsit", at, date(2027, 1, 12))])
    parse(root, "ces", "pending")
    december = labstat(lambda r: [r, {**r, "period": "M12"}] if r["period"] == "M08" else r)
    vintage = derive_vintage(tmp_path, by_key(rows, CES_DATA), december, observed_at=at)
    fvid = vintage["file_vintage_id"]
    assert parse(root, "ces", fvid).outcomes[0].outcome == "failed"
    (finding_id,) = read_findings(root, "ces").filter(
        pl.col("rule_id") == "benchmark_reference_period"
    )["finding_id"]
    resolve(root, finding_id, "a delayed benchmark, judged real")
    assert parse(root, "ces", fvid).outcomes[0].outcome == "parsed"
    held = read_findings(root, "ces").filter(pl.col("finding_id") == finding_id)
    assert held["state"].to_list() == ["resolved"]  # the same id, still on record
    written = scan_log(root).filter(pl.col("file_vintage_id") == fvid).collect()
    assert set(written["period_code"]) == {"M12"} and set(written["benchmark"]) == {0}


def test_a_resolved_n2_still_blocks(tmp_path) -> None:
    root, rows = str(tmp_path), seeded_store(tmp_path)
    parse(root, "ces", "pending")
    observed = _et(10, 2, 8, 31)
    vintage = derive_vintage(tmp_path, by_key(rows, CES_DATA), _september(), observed_at=observed)
    late = observed + timedelta(hours=7)
    event = ReleaseEvent("ces", "routine", late, "scheduled", scheduled_at=late)
    put_event(root, event)
    fvid = vintage["file_vintage_id"]
    mark_vintage(root, fvid, state="pending", release_event_id=event.release_event_id)
    assert parse(root, "ces", fvid).outcomes[0].outcome == "failed"
    (finding_id,) = read_findings(root, "ces")["finding_id"]
    resolve(root, finding_id, "judged harmless")
    assert (
        parse(root, "ces", fvid).outcomes[0].outcome == "failed"
    )  # binding broke: code, then reparse
```

- [x] **Step 2: Run them to see them fail**

```bash
P=packages/bls-stats/src/bls_stats
uv run --offline python -m pytest $P/tests/native/test_native_classify.py -q --no-cov -p no:cacheprovider 2>&1 | grep -E "^E +[a-zA-Z.]*Error|^[0-9]+ (error|failed|passed)"
```

Expected: six failures, each a vintage `parsed` where a Req 13 block should fail it:

```text
E       AssertionError: assert ('parsed' == 'failed'
E       AssertionError: assert ('parsed', None) == ('failed', 'b...rence_period')
E       AssertionError: assert ('parsed' == 'failed'
E       AssertionError: assert ('parsed' == 'failed'
E       AssertionError: assert ('parsed' == 'failed'
E       AssertionError: assert 'parsed' == 'failed'
6 failed, 21 passed
```

- [x] **Step 3: Write the two blocks, the denominator and the way out**

In `packages/bls-stats/src/bls_stats/findings/rules.py`, replace:

```python
4's answer on the stages Req 15 left open). Every block counts as a failed event for exit codes,
and none rewrites a committed row. Stage S2.1 records the effects; the stages that apply them
land in merge stages S2.2 to S4.
"""

from dataclasses import dataclass
```

with:

```python
4's answer on the stages Req 15 left open). Every block counts as a failed event for exit codes,
and none rewrites a committed row. Stage S2.1 records the effects; the stages that apply them
land in merge stages S2.2 to S4.

`RELEASED_BY_RESOLVE` names the block rules a `resolved` finding no longer blocks: Req 13's two,
whose way out is `findings resolve` and then a re-parse (merge stage S2.3 C8).
"""

from dataclasses import dataclass
```

In `packages/bls-stats/src/bls_stats/findings/rules.py`, replace:

```python
    "CI": "fails the test suite",
}
"""What a block does at each stage that has a block rule (Req 15; Stage 4's fourth answer)."""


@dataclass(frozen=True)
```

with:

```python
    "CI": "fails the test suite",
}
"""What a block does at each stage that has a block rule (Req 15; Stage 4's fourth answer)."""

RELEASED_BY_RESOLVE: tuple[str, ...] = ("benchmark_reference_period", "qcew_final_label")
"""The block rules whose finding, once `resolved`, no longer blocks a re-parse (merge stage S2.3
C8): the vintage commits as classified, and the finding stays on record. N2 and N3 stay hard,
and N6's resolution is `native.commit`'s halt (S2.2b C10)."""


@dataclass(frozen=True)
```

In `packages/bls-stats/src/bls_stats/registry.py`, replace:

```python
        tolerance: How long after a release's `scheduled_at` its first observation may come and
            still take that instant (BLS Req 10; merge stage S2.2b C3): 6 hours for every
            program (owner decision #2). `native.bind` reads it.
    """

    name: str
```

with:

```python
        tolerance: How long after a release's `scheduled_at` its first observation may come and
            still take that instant (BLS Req 10; merge stage S2.2b C3): 6 hours for every
            program (owner decision #2). `native.bind` reads it.
        benchmark_shape: `benchmark_reference_period`'s threshold (BLS Req 15; merge stage S2.3
            C7): the share of a family's live series whose annual-window history a non-annual
            release may revise before it blocks. 0.5 for every program until V13.
    """

    name: str
```

In `packages/bls-stats/src/bls_stats/registry.py`, replace:

```python
    null_rate_max: float = 0.05
    freshness_checked: bool = False  # ARCH §5.3 stale-file gate applies (LABSTAT bulk files)
    tolerance: timedelta = timedelta(hours=6)  # Req 10's tolerance (S2.2b owner decision #2)


# Fixed-width series-ID layouts (BEH §2.1 table), each field named for its `<prefix>.series`
```

with:

```python
    null_rate_max: float = 0.05
    freshness_checked: bool = False  # ARCH §5.3 stale-file gate applies (LABSTAT bulk files)
    tolerance: timedelta = timedelta(hours=6)  # Req 10's tolerance (S2.2b owner decision #2)
    benchmark_shape: float = 0.5  # until V13 calibrates it (S2.3 C7)


# Fixed-width series-ID layouts (BEH §2.1 table), each field named for its `<prefix>.series`
```

In `packages/bls-stats/src/bls_stats/native/diff.py`, replace:

```python
   the fence would drop for an undateable period is blocked rather than silently lost. The parse
   keeps a by-size row at an `own_code` other than 5 verbatim and warns on it
   (`unknown_qcew_own_code`); the differ writes no row outside the scope;
5. reads `current_state` for the artifact's scope only, carrying only the compared columns;
6. gives each cell its change against its state row (`assign_changes`), and writes `deleted`
   for a live state row in scope that the vintage no longer carries.

```

with:

```python
   the fence would drop for an undateable period is blocked rather than silently lost. The parse
   keeps a by-size row at an `own_code` other than 5 verbatim and warns on it
   (`unknown_qcew_own_code`); the differ writes no row outside the scope;
5. reads `current_state` for the artifact's scope only, carrying only the compared columns and
   the two `classify`'s denominators need, `seasonality` and `geographic_type` (merge stage
   S2.3 C12);
6. gives each cell its change against its state row (`assign_changes`), and writes `deleted`
   for a live state row in scope that the vintage no longer carries.

```

In `packages/bls-stats/src/bls_stats/native/diff.py`, replace:

```python
            `None` for a vintage with no row.
        newest: The newest `ref_date` among the vintage's rows per (geography family,
            seasonality): the family is `footprint.FAMILY`'s (merge stage S2.3 C4).
        cells: The vintage's rows per period: `ref_date`, `period_code` and `cells`.
        findings: The parse's and the checks' findings, under the event.
        observation_version: The `store/observation` version the diff read; `None` before the
```

with:

```python
            `None` for a vintage with no row.
        newest: The newest `ref_date` among the vintage's rows per (geography family,
            seasonality): the family is `footprint.FAMILY`'s (merge stage S2.3 C4).
        live_series: The live `current_state` series (`unit_key`s) in the artifact's scope
            before the vintage, per (geography family, seasonality) (merge stage S2.3 C7, C12).
        cells: The vintage's rows per period: `ref_date`, `period_code` and `cells`.
        findings: The parse's and the checks' findings, under the event.
        observation_version: The `store/observation` version the diff read; `None` before the
```

In `packages/bls-stats/src/bls_stats/native/diff.py`, replace:

```python
    replay: bool
    t_max: tuple[str, date] | None
    newest: Mapping[tuple[str | None, str], date]
    cells: pl.DataFrame
    findings: tuple[Finding, ...]
    observation_version: int | None
```

with:

```python
    replay: bool
    t_max: tuple[str, date] | None
    newest: Mapping[tuple[str | None, str], date]
    live_series: Mapping[tuple[str | None, str], int]
    cells: pl.DataFrame
    findings: tuple[Finding, ...]
    observation_version: int | None
```

In `packages/bls-stats/src/bls_stats/native/diff.py`, replace:

```python
        *n1_knowledge_time_source(vintage, event, PROVENANCE_BY_KIND[event.release_kind]),
        *null_rate(typed, vintage, event),
    ]
    state = scan_state(root).filter(fence).select(*STATE_KEY, *COMPARED, "change_kind").collect()
    live = state.filter(pl.col("change_kind") != "deleted")
    cells = per_period(typed, "cells")
    findings += row_count_band(cells, per_period(live, "live"), vintage, event)
```

with:

```python
        *n1_knowledge_time_source(vintage, event, PROVENANCE_BY_KIND[event.release_kind]),
        *null_rate(typed, vintage, event),
    ]
    read = (*STATE_KEY, *COMPARED, "change_kind", "seasonality", "geographic_type")
    state = scan_state(root).filter(fence).select(read).collect()
    live = state.filter(pl.col("change_kind") != "deleted")
    cells = per_period(typed, "cells")
    findings += row_count_band(cells, per_period(live, "live"), vintage, event)
```

In `packages/bls-stats/src/bls_stats/native/diff.py`, replace:

```python
        replay=replay,
        t_max=_t_max(cells),
        newest=_newest(typed),
        cells=cells,
        findings=tuple(findings),
        observation_version=version,
```

with:

```python
        replay=replay,
        t_max=_t_max(cells),
        newest=_newest(typed),
        live_series=_live_series(live),
        cells=cells,
        findings=tuple(findings),
        observation_version=version,
```

In `packages/bls-stats/src/bls_stats/native/diff.py`, replace:

```python
    return newest["period_code"], newest["ref_date"]


def _newest(typed: pl.DataFrame) -> dict[tuple[str | None, str], date]:
    """The newest `ref_date` per (family, seasonality), over the typed rows with one."""
    groups = typed.group_by(FAMILY.alias("family"), "seasonality").agg(pl.col("ref_date").max())
```

with:

```python
    return newest["period_code"], newest["ref_date"]


def _live_series(live: pl.DataFrame) -> dict[tuple[str | None, str], int]:
    """The live series (`unit_key`s) per (family, seasonality)."""
    family = FAMILY.alias("family")
    groups = live.group_by(family, "seasonality").agg(pl.col("unit_key").n_unique())
    return {
        (row["family"], row["seasonality"]): row["unit_key"] for row in groups.iter_rows(named=True)
    }


def _newest(typed: pl.DataFrame) -> dict[tuple[str | None, str], date]:
    """The newest `ref_date` per (family, seasonality), over the typed rows with one."""
    groups = typed.group_by(FAMILY.alias("family"), "seasonality").agg(pl.col("ref_date").max())
```

In `packages/bls-stats/src/bls_stats/native/classify.py`, replace:

```python
  BED vintage's newest period is older than its routine event's declared `t_max`.
- `routine_cardinality` (warn): at a routine event's first data vintage, its declared `t_max` is
  not one period after the `t_max` in force: a skipped or combined release.
"""

from collections.abc import Iterable, Mapping
```

with:

```python
  BED vintage's newest period is older than its routine event's declared `t_max`.
- `routine_cardinality` (warn): at a routine event's first data vintage, its declared `t_max` is
  not one period after the `t_max` in force: a skipped or combined release.
- `benchmark_reference_period` (block; CES, the JOLTS national family, BED): (a) the declared
  `t_max` is not the annual period, and, in some seasonality (for JOLTS, NSA only), more than the
  program's `benchmark_shape` share of the family's live series revise a cell older than the
  routine reach and inside the annual window of `t_max`'s year; (b) exactly one of the declared
  `t_max` and the vintage's newest period (the diff's `t_max`) is the annual period.
- `qcew_final_label` (block; QCEW): a quarter the vintage writes at its terminal revision has had
  fewer prints before the event than that revision. Its prints are its seed prints (the seed
  stage plus one inside the seed's footprint, the print count beyond it, 0 after the seed's
  `t_max`) and the stored `routine` events earlier by `knowledge_time` whose
  `expected_footprint` holds it. A resolved finding of either block no longer blocks
  (`findings.rules.RELEASED_BY_RESOLVE`; C8).
"""

from collections.abc import Iterable, Mapping
```

In `packages/bls-stats/src/bls_stats/native/classify.py`, replace:

```python
from bls_stats.native.diff import DIFF_KINDS, VintageDiff
from bls_stats.native.events import ReleaseEvent
from bls_stats.native.footprint import (
    JOLTS_STATE_RULE,
    SEASONALITIES,
    Cell,
```

with:

```python
from bls_stats.native.diff import DIFF_KINDS, VintageDiff
from bls_stats.native.events import ReleaseEvent
from bls_stats.native.footprint import (
    FAMILY,
    JOLTS_STATE_RULE,
    SEASONALITIES,
    Cell,
```

In `packages/bls-stats/src/bls_stats/native/classify.py`, replace:

```python
    footprint,
    native_period,
    period_code,
)
from bls_stats.native.rows import make_finding
from bls_stats.registry import REGISTRY


class DeclarationError(ValueError):
```

with:

```python
    footprint,
    native_period,
    period_code,
    terminal,
)
from bls_stats.native.rows import make_finding
from bls_stats.registry import REGISTRY

REVISIONS: tuple[str, ...] = ("revised", "reinstated", "suppressed", "unsuppressed")
"""The change kinds that revise an existing cell (C6): `footnote_only` and `deleted` do not."""


class DeclarationError(ValueError):
```

In `packages/bls-stats/src/bls_stats/native/classify.py`, replace:

```python
        findings += _schedule_divergence(diff, event, events, first)
    if event.release_kind == "routine":
        findings += _routine_cardinality(diff, event, events, first)
    return findings


```

with:

```python
        findings += _schedule_divergence(diff, event, events, first)
    if event.release_kind == "routine":
        findings += _routine_cardinality(diff, event, events, first)
        findings += _benchmark_reference_period(diff, event)
        findings += _qcew_final_label(diff, event, events)
    return findings


```

In `packages/bls-stats/src/bls_stats/native/classify.py`, replace:

```python
        f"in force, {_label(event.program, held)}"
    )
    return [_finding("routine_cardinality", diff, event, "routine cardinality", detail)]


def _finding(
```

with:

```python
        f"in force, {_label(event.program, held)}"
    )
    return [_finding("routine_cardinality", diff, event, "routine cardinality", detail)]


def _benchmark_reference_period(diff: VintageDiff, event: ReleaseEvent) -> list[Finding]:
    """`benchmark_reference_period`'s two cases (C7), for a family with an annual event."""
    program, family = event.program, event.geography_family
    annual, t_max = annual_period(program, family), _period(event)
    if annual is None:
        return []
    findings = []
    if t_max[1] != annual:
        shares = _benchmark_shares(diff, event, (t_max[0], annual))
        if shares:
            detail = (
                f"a release at {_label(program, t_max)} revises the annual window of "
                f"{t_max[0]} in " + "; ".join(shares)
            )
            findings.append(
                _finding("benchmark_reference_period", diff, event, "benchmark shape", detail)
            )
    newest = None if diff.t_max is None else native_period(program, diff.t_max[1])
    if newest is not None and (t_max[1] == annual) != (newest[1] == annual):
        detail = (
            f"of the declared t_max {_label(program, t_max)} and the vintage's newest period "
            f"{_label(program, newest)}, exactly one is the annual period"
        )
        findings.append(
            _finding("benchmark_reference_period", diff, event, "annual period", detail)
        )
    return findings


def _benchmark_shares(diff: VintageDiff, event: ReleaseEvent, annual: Period) -> list[str]:
    """Each seasonality in which more than `benchmark_shape` of the live series revise the
    annual window's cells older than the routine reach, as `S: 34 of 48 series`."""
    program, family = event.program, event.geography_family
    reach = min(cell.ref_date for cell in footprint(program, (), _period(event), family))
    window = [cell for cell in footprint(program, ("benchmark",), annual, family) if cell.window]
    revised = diff.rows.filter(
        pl.col("change_kind").is_in(REVISIONS) & FAMILY.eq_missing(pl.lit(family, pl.String))
    )
    shares = []
    for seasonality in ("U",) if program == "jolts" else SEASONALITIES[program]:
        days = [c.ref_date for c in window if c.seasonality == seasonality and c.ref_date < reach]
        live = diff.live_series.get((family, seasonality), 0)
        if not days or not live:
            continue
        held = (pl.col("seasonality") == seasonality) & pl.col("ref_date").is_between(
            min(days), max(days)
        )
        series = revised.filter(held)["unit_key"].n_unique()
        if series / live > REGISTRY[program].benchmark_shape:
            shares.append(f"{seasonality}: {series} of {live} series")
    return shares


def _qcew_final_label(
    diff: VintageDiff, event: ReleaseEvent, events: Mapping[str, ReleaseEvent]
) -> list[Finding]:
    """`qcew_final_label`: a quarter written final before its print count (C7)."""
    if event.program != "qcew" or not diff.rows.height:
        return []
    t_max = _period(event)
    seed = next((e for e in events.values() if e.release_kind == "seed"), None)
    earlier = [
        e.expected_footprint
        for e in events.values()
        if e.release_kind == "routine"
        and e.knowledge_time < event.knowledge_time
        and e.expected_footprint is not None
    ]
    short = []
    for day in sorted(diff.rows["ref_date"].unique().drop_nulls()):
        period = native_period("qcew", day)
        last = terminal("qcew", None, period)
        if (t_max[0] - period[0]) * 4 + t_max[1] - period[1] < last:
            continue  # not written at its terminal revision
        held = sum(any(cell.ref_date == day for cell in cells) for cells in earlier)
        prints = _seed_prints(seed, period) + held
        if prints < last:
            short.append(f"{_label('qcew', period)} after {prints} of its {last + 1} prints")
    if not short:
        return []
    detail = "written at the terminal revision " + "; ".join(short)
    return [_finding("qcew_final_label", diff, event, "final label", detail)]


def _seed_prints(seed: ReleaseEvent | None, period: Period) -> int:
    """A QCEW quarter's prints at the seed: its stage plus one inside the seed's footprint, its
    print count beyond it, and none after the seed's `t_max`."""
    held = None if seed is None else _period(seed)
    if held is None or period > held:
        return 0
    staged = {cell.ref_date: cell.revision for cell in footprint("qcew", (), held, None)}
    day = ref_date("qcew", *period)
    return staged[day] + 1 if day in staged else terminal("qcew", None, period) + 1


def _finding(
```

In `packages/bls-stats/src/bls_stats/native/commit.py`, replace:

```python
1. It upserts the event (`put_event`). An `event` argument replaces the diff's: this is how
   `native.classify` passes the event it declares (merge stage S2.3 C4).
2. If a finding blocks, it records the findings and marks the vintage `failed`, with the event's
   id and the blocking rule ids, and writes nothing to `store/`.
3. It appends the changed rows, with the counters applied (`native.counters`, merge stage S2.3
   C5), under the Delta transaction `app_id = file_vintage_id`. A recorded transaction skips the
   append, and an empty diff appends nothing, so records no transaction.
```

with:

```python
1. It upserts the event (`put_event`). An `event` argument replaces the diff's: this is how
   `native.classify` passes the event it declares (merge stage S2.3 C4).
2. If a finding blocks, it records the findings and marks the vintage `failed`, with the event's
   id and the blocking rule ids, and writes nothing to `store/`. A `benchmark_reference_period`
   or `qcew_final_label` finding the ledger holds `resolved` no longer blocks, so the vintage
   commits as classified (`findings.rules.RELEASED_BY_RESOLVE`; merge stage S2.3 C8).
3. It appends the changed rows, with the counters applied (`native.counters`, merge stage S2.3
   C5), under the Delta transaction `app_id = file_vintage_id`. A recorded transaction skips the
   append, and an empty diff appends nothing, so records no transaction.
```

In `packages/bls-stats/src/bls_stats/native/commit.py`, replace:

```python
from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import read_table
from bls_stats.findings.ledger import Finding, read_findings, record
from bls_stats.findings.rules import rule
from bls_stats.native.counters import Counters
from bls_stats.native.diff import COMPARED, ChainOrderError, VintageDiff, assign_changes
from bls_stats.native.events import EventError, ReleaseEvent, check_event, put_event
```

with:

```python
from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import read_table
from bls_stats.findings.ledger import Finding, read_findings, record
from bls_stats.findings.rules import RELEASED_BY_RESOLVE, rule
from bls_stats.native.counters import Counters
from bls_stats.native.diff import COMPARED, ChainOrderError, VintageDiff, assign_changes
from bls_stats.native.events import EventError, ReleaseEvent, check_event, put_event
```

In `packages/bls-stats/src/bls_stats/native/commit.py`, replace:

```python
        )
    put_event(root, event)
    fvid, event_id = vintage["file_vintage_id"], event.release_event_id
    blocks = sorted({f.rule_id for f in diff.findings if rule(f.rule_id).severity == "block"})
    if blocks:
        record(root, diff.findings)
        mark_vintage(root, fvid, state="failed", error=", ".join(blocks), release_event_id=event_id)
```

with:

```python
        )
    put_event(root, event)
    fvid, event_id = vintage["file_vintage_id"], event.release_event_id
    released = _released(root, vintage["program"], diff.findings)
    blocks = sorted(
        {
            f.rule_id
            for f in diff.findings
            if rule(f.rule_id).severity == "block" and f.finding_id not in released
        }
    )
    if blocks:
        record(root, diff.findings)
        mark_vintage(root, fvid, state="failed", error=", ".join(blocks), release_event_id=event_id)
```

In `packages/bls-stats/src/bls_stats/native/commit.py`, replace:

```python
    return [finding]


def _unresolved(root: str, program: str, findings: list[Finding]) -> bool:
    """Whether any of N6's findings is recorded in a state but `resolved` (S2.2b C10)."""
    if not findings:
```

with:

```python
    return [finding]


def _released(root: str, program: str, findings: tuple[Finding, ...]) -> set[str]:
    """The ids of the findings whose `resolved` state releases their block (S2.3 C8)."""
    ids = [f.finding_id for f in findings if f.rule_id in RELEASED_BY_RESOLVE]
    if not ids:
        return set()
    resolved = read_findings(root, program, state="resolved")
    return set(resolved.filter(pl.col("finding_id").is_in(ids))["finding_id"])


def _unresolved(root: str, program: str, findings: list[Finding]) -> bool:
    """Whether any of N6's findings is recorded in a state but `resolved` (S2.2b C10)."""
    if not findings:
```

- [x] **Step 4: Run the tests to see them pass**

```bash
P=packages/bls-stats/src/bls_stats
uv run --offline python -m pytest $P/tests/native/test_native_classify.py -q --no-cov -p no:cacheprovider 2>&1 | tail -1
```

Expected: `27 passed`.

- [x] **Step 5: Stage and run the producer gate**

```bash
P=packages/bls-stats/src/bls_stats
git add $P/findings/rules.py $P/registry.py $P/native/diff.py $P/native/classify.py $P/native/commit.py $P/tests/native/test_native_classify.py
```

Run the producer gate (Conventions). Expected: `803 passed, 7 deselected`, and the gate's
other lines.

- [x] **Step 6: Commit**

```bash
git diff --cached --name-status
git commit -m "Block Req 13's benchmark shape and QCEW final label, released by resolve (plan 30, Task 6)"
```

---

### Task 7: The observed footprint, divergence, the state warn and the breaker (C6, C7)

`classify` records what each data vintage changed, and the last three rules read it.
- **The observed footprint** (C6). For each data vintage of a `routine` or `out_of_cycle` event,
  `_observe` records its diff's `first_print` rows and its revisions of existing cells
  (`REVISIONS`), one `ObservedCell` per (family, seasonality, period). A re-run of a vintage
  replaces its own entries, so the record is idempotent; a replay, which re-diffs nothing, keeps
  them; a blocked vintage's entries stay, as what was observed, since `commit` upserts the event
  before it checks the blocks.
- **`footprint_divergence`**, on a `routine` event, holds the observed entries whose revisions fall
  outside its expected footprint and JOLTS's SA tolerance (`footprint.tolerated`). It is empty,
  not null, when there are none.
- **The two warns.** The rule `footprint_divergence` (at the differ stage) fires when the vintage
  has divergence entries, and `jolts_state_prior_period_change` when some are the state family's:
  a state cell revised beyond the state family's reach (C10), which under the interim rule is any
  state period but its newest.
- **`mass_change_breaker`** (N5; warn until V13) runs in `commit`, after the roll-forward, for a
  `routine` event that `classify` declared. Per family, it divides the vintage's revisions outside
  the footprint and the tolerance by the live cells in scope outside them, and warns above
  `ProgramSpec.mass_change`, 0.5 until V13. QCEW is never evaluated, nor a family with no such
  live cell, nor an event with no `expected_footprint`: one committed without `classify`, as
  S2.2's own `commit` tests do (owner default 10). It lives in `commit`, not `classify`, because
  `capture.calendar` imports `native.commit` (Architecture). `VintageDiff.live_cells` counts the
  live cells per (family, seasonality, `ref_date`) from the diff's `current_state` read.

Task 6's CES test at M03 now also checks the divergence warn: a correction of one series' history
warns rather than blocks (the Testing section). The new tests record a CES routine event's first
prints and revisions per cell, with no divergence; keep a blocked vintage's entries and replace
them on its re-run; warn on a revision outside the footprint and not on one inside it; warn on a
JOLTS state change beyond the state reach and not on one inside it; and trip the breaker on a
precision change (every value rescaled) but not on an ordinary release or a benchmark. The
state-warn test holds under either state rule, so Task 11's outcome leaves it true.

**Files:**
- Modify: `$P/registry.py`, `$P/native/diff.py`, `$P/native/classify.py`, `$P/native/commit.py`
- Modify: `$P/tests/native/test_native_classify.py`

**Interfaces:**
- Consumes: Task 1's `tolerated`, `FAMILIES` and `native_period`; Task 2's `ObservedCell` and the
  footprint fields; Task 6's `REVISIONS`, `_subjects` and `_bumped`; Task 4's `OCTOBER` and
  `_september`.
- Produces:
  - `registry.ProgramSpec.mass_change: float = 0.5`;
  - `native.diff.VintageDiff.live_cells: Mapping[tuple[str | None, str, date], int]`;
  - a declared `routine` event carries `observed_footprint` and `footprint_divergence`, and an
    `out_of_cycle` event `observed_footprint`;
  - `commit` records `mass_change_breaker` warns, at the `native commit` stage;
  - in `test_native_classify.py`: `NOVEMBER`, `DECEMBER`, `BENCHMARK`, `CALIFORNIA`,
    `_october()`, `_rescaled`, `_precision()` and `_benchmark()`.

- [x] **Step 1: Write the failing tests**

In `packages/bls-stats/src/bls_stats/tests/native/test_native_classify.py`, replace:

```python
"""`classify` (merge stage S2.3 C4, C5, C9): declaring events, and the counters the seam commits.

On a seeded fixture store (`seed_doubles.seeded_store`), whose calendar lists each program's
release before `T₀` with its `ref_date` (`SEED_RELEASES`). Times are US Eastern wall-clock times
```

with:

```python
"""`classify` (merge stage S2.3 C4–C9): declaring events, the counters the seam commits, the
observed footprint, the rules, the breaker and the way out.

On a seeded fixture store (`seed_doubles.seeded_store`), whose calendar lists each program's
release before `T₀` with its `ref_date` (`SEED_RELEASES`). Times are US Eastern wall-clock times
```

In `packages/bls-stats/src/bls_stats/tests/native/test_native_classify.py`, replace:

```python
    assert _subjects(root, "ces", "benchmark_reference_period") == (
        ["benchmark shape"] if blocks else []
    )
    assert _event_of(root, "ces", vintage).t_max_period_code == "M03"


```

with:

```python
    assert _subjects(root, "ces", "benchmark_reference_period") == (
        ["benchmark shape"] if blocks else []
    )
    assert _subjects(root, "ces", "footprint_divergence") == ["footprint divergence"]  # a warn
    assert _event_of(root, "ces", vintage).t_max_period_code == "M03"


```

In `packages/bls-stats/src/bls_stats/tests/native/test_native_classify.py`, replace:

```python
    assert (
        parse(root, "ces", fvid).outcomes[0].outcome == "failed"
    )  # binding broke: code, then reparse
```

with:

```python
    assert (
        parse(root, "ces", fvid).outcomes[0].outcome == "failed"
    )  # binding broke: code, then reparse


def test_the_observed_footprint_records_each_cells_first_prints_and_revisions(tmp_path) -> None:
    root, rows = str(tmp_path), seeded_store(tmp_path, [OCTOBER])
    parse(root, "ces", "pending")
    vintage = derive_vintage(
        tmp_path, by_key(rows, CES_DATA), _september(), observed_at=_et(10, 2, 8, 31)
    )
    assert parse(root, "ces", "pending").exit_code == 0
    event = _event_of(root, "ces", vintage)
    assert {cell.file_vintage_id for cell in event.observed_footprint} == {
        vintage["file_vintage_id"]
    }
    observed = {
        (c.geography_family, c.seasonality, c.period_code, c.first_prints, c.revisions)
        for c in event.observed_footprint
    }
    assert observed == {
        (None, "S", "M06", 1, 0),  # A's first print, older than the reach
        (None, "S", "M07", 0, 1),
        (None, "S", "M08", 0, 1),
        (None, "S", "M09", 36, 0),
        (None, "U", "M09", 24, 0),
    }
    assert event.footprint_divergence == ()


def test_a_blocked_vintage_keeps_its_entries_and_a_re_run_replaces_them(tmp_path) -> None:
    at = datetime(2027, 4, 2, 12, 30, tzinfo=UTC)
    root, rows = str(tmp_path), seeded_store(tmp_path, [("ces", "empsit", at, date(2027, 3, 12))])
    parse(root, "ces", "pending")
    vintage = derive_vintage(tmp_path, by_key(rows, CES_DATA), labstat(_bumped), observed_at=at)
    fvid = vintage["file_vintage_id"]
    assert parse(root, "ces", fvid).outcomes[0].outcome == "failed"  # a benchmark shape at M03
    blocked = _event_of(root, "ces", vintage).observed_footprint
    assert blocked and {cell.file_vintage_id for cell in blocked} == {fvid}
    (finding_id,) = read_findings(root, "ces").filter(
        pl.col("rule_id") == "benchmark_reference_period"
    )["finding_id"]
    resolve(root, finding_id, "a delayed benchmark, judged real")
    assert parse(root, "ces", fvid).outcomes[0].outcome == "parsed"
    assert _event_of(root, "ces", vintage).observed_footprint == blocked


NOVEMBER = ("ces", "empsit", _et(11, 6, 8, 30), date(2026, 10, 12))


def _october() -> Edit:
    """October's CES release: every M08 series gains M09 and M10, and A's M07, outside the
    footprint, is revised."""

    def change(record: dict[str, str]) -> Any:
        if record["period"] == "M08":
            return [record, {**record, "period": "M09"}, {**record, "period": "M10"}]
        if (record["series_id"], record["period"]) == (A, "M07"):
            return {**record, "value": "998.5"}
        return record

    return labstat(change)


@pytest.mark.parametrize(
    ("release", "edit", "fires"), [(OCTOBER, _september, False), (NOVEMBER, _october, True)]
)
def test_footprint_divergence_warns_on_a_revision_outside_the_footprint(
    tmp_path, release, edit, fires
) -> None:
    root, rows = str(tmp_path), seeded_store(tmp_path, [release])
    parse(root, "ces", "pending")
    observed = release[2] + timedelta(minutes=1)
    vintage = derive_vintage(tmp_path, by_key(rows, CES_DATA), edit(), observed_at=observed)
    assert parse(root, "ces", "pending").exit_code == 0
    divergence = _event_of(root, "ces", vintage).footprint_divergence
    assert [(c.seasonality, c.period_code, c.revisions) for c in divergence] == (
        [("S", "M07", 1)] if fires else []
    )
    assert _subjects(root, "ces", "footprint_divergence") == (
        ["footprint divergence"] if fires else []
    )


CALIFORNIA = "JTU100000060000001JOR"  # a national NSA series' California copy


@pytest.mark.parametrize(("period", "fires"), [("M06", True), ("M07", False)])
def test_jolts_warns_on_a_state_change_beyond_the_state_reach(tmp_path, period, fires) -> None:
    """A national event stages the state family's reach: its newest period alone under the
    interim rule, national's stages under the national one. California's NSA M06 is beyond it
    under either, and its M07 is not."""
    at = datetime(2026, 9, 29, 14, 0, tzinfo=UTC)
    root, rows = str(tmp_path), seeded_store(tmp_path, [("jolts", "jolts", at, date(2026, 8, 31))])
    parse(root, "jolts", "pending")

    def california(record: dict[str, str]) -> Any:  # every national series gains a copy
        series = record["series_id"]
        if series[9:11] != "00":
            return record
        return [record, {**record, "series_id": series[:9] + "06" + series[11:]}]

    early = datetime(2026, 9, 25, 15, 0, tzinfo=UTC)
    first = derive_vintage(
        tmp_path, by_key(rows, JOLTS_DATA), labstat(california), observed_at=early
    )
    assert parse(root, "jolts", "pending").exit_code == 0  # an out-of-cycle vintage

    def august(record: dict[str, str]) -> Any:  # national gains M08; California revises `period`
        if (record["series_id"], record["period"]) == (CALIFORNIA, period):
            return _bumped(record)
        if record["period"] == "M07" and record["series_id"][9:11] == "00":
            return [record, {**record, "period": "M08"}]
        return record

    derive_vintage(tmp_path, first, labstat(august), observed_at=at + timedelta(minutes=1))
    assert parse(root, "jolts", "pending").exit_code == 0
    assert _subjects(root, "jolts", "jolts_state_prior_period_change") == (
        ["state prior-period change"] if fires else []
    )


DECEMBER = ("ces", "empsit", _et(12, 4, 8, 30), date(2026, 11, 12))
BENCHMARK = ("ces", "empsit", datetime(2027, 2, 5, 13, 30, tzinfo=UTC), date(2027, 1, 12))


def _rescaled(record: dict[str, str]) -> dict[str, str]:
    """A record with its value in other units, as a precision change gives it; a `-` stays."""
    try:
        return {**record, "value": str(float(record["value"]) * 1000)}
    except ValueError:
        return record


def _precision() -> Edit:
    """Every value rescaled."""
    return labstat(_rescaled)


def _benchmark() -> Edit:
    """A benchmark release: every value rescaled, inside the benchmark's window, and every M08
    series gains M01 2027."""
    return labstat(
        lambda r: (
            [_rescaled(r), {**r, "year": "2027", "period": "M01"}]
            if r["period"] == "M08"
            else _rescaled(r)
        )
    )


@pytest.mark.parametrize(
    ("release", "edit", "trips"),
    [
        (DECEMBER, _precision, True),  # every cell outside the footprint moves
        (NOVEMBER, _october, False),  # one cell outside the footprint moves
        (BENCHMARK, _benchmark, False),  # every cell moves, inside the benchmark's window
    ],
)
def test_the_breaker_warns_on_a_precision_change_and_not_on_a_release(
    tmp_path, release, edit, trips
) -> None:
    root, rows = str(tmp_path), seeded_store(tmp_path, [release])
    parse(root, "ces", "pending")
    observed = release[2] + timedelta(minutes=1)
    derive_vintage(tmp_path, by_key(rows, CES_DATA), edit(), observed_at=observed)
    assert parse(root, "ces", "pending").exit_code == 0  # a warn until V13
    assert _subjects(root, "ces", "mass_change_breaker") == (["mass change"] if trips else [])
```

- [x] **Step 2: Run them to see them fail**

```bash
P=packages/bls-stats/src/bls_stats
uv run --offline python -m pytest $P/tests/native/test_native_classify.py -q --no-cov -p no:cacheprovider 2>&1 | grep -E "^E +[a-zA-Z.]*Error|^[0-9]+ (error|failed|passed)"
```

Expected: eight failures. `classify` records no observed footprint or divergence yet, so Task
6's M03 test finds no divergence warn in either case; the observed-footprint test, the
blocked-vintage test and both divergence cases fail, three of them on `None`; and neither the
state warn's M06 case nor the breaker's precision case fires:

```text
E       AssertionError: assert [] == ['footprint divergence']
E       AssertionError: assert [] == ['footprint divergence']
E       TypeError: 'NoneType' object is not iterable
E       TypeError: 'NoneType' object is not iterable
E       TypeError: 'NoneType' object is not iterable
E       AssertionError: assert [] == ['state prior-period change']
E       AssertionError: assert [] == ['mass change']
8 failed, 28 passed
```

- [x] **Step 3: Record the observed footprint, and add the three rules**

In `packages/bls-stats/src/bls_stats/registry.py`, replace:

```python
        benchmark_shape: `benchmark_reference_period`'s threshold (BLS Req 15; merge stage S2.3
            C7): the share of a family's live series whose annual-window history a non-annual
            release may revise before it blocks. 0.5 for every program until V13.
    """

    name: str
```

with:

```python
        benchmark_shape: `benchmark_reference_period`'s threshold (BLS Req 15; merge stage S2.3
            C7): the share of a family's live series whose annual-window history a non-annual
            release may revise before it blocks. 0.5 for every program until V13.
        mass_change: `mass_change_breaker`'s threshold (BLS Req 16; merge stage S2.3 C7): the
            share of a family's live cells outside a routine release's footprint that the
            release may revise before the breaker warns. 0.5 for every program until V13.
    """

    name: str
```

In `packages/bls-stats/src/bls_stats/registry.py`, replace:

```python
    freshness_checked: bool = False  # ARCH §5.3 stale-file gate applies (LABSTAT bulk files)
    tolerance: timedelta = timedelta(hours=6)  # Req 10's tolerance (S2.2b owner decision #2)
    benchmark_shape: float = 0.5  # until V13 calibrates it (S2.3 C7)


# Fixed-width series-ID layouts (BEH §2.1 table), each field named for its `<prefix>.series`
```

with:

```python
    freshness_checked: bool = False  # ARCH §5.3 stale-file gate applies (LABSTAT bulk files)
    tolerance: timedelta = timedelta(hours=6)  # Req 10's tolerance (S2.2b owner decision #2)
    benchmark_shape: float = 0.5  # until V13 calibrates it (S2.3 C7)
    mass_change: float = 0.5  # until V13 calibrates it (S2.3 C7)


# Fixed-width series-ID layouts (BEH §2.1 table), each field named for its `<prefix>.series`
```

In `packages/bls-stats/src/bls_stats/native/diff.py`, replace:

```python
            seasonality): the family is `footprint.FAMILY`'s (merge stage S2.3 C4).
        live_series: The live `current_state` series (`unit_key`s) in the artifact's scope
            before the vintage, per (geography family, seasonality) (merge stage S2.3 C7, C12).
        cells: The vintage's rows per period: `ref_date`, `period_code` and `cells`.
        findings: The parse's and the checks' findings, under the event.
        observation_version: The `store/observation` version the diff read; `None` before the
```

with:

```python
            seasonality): the family is `footprint.FAMILY`'s (merge stage S2.3 C4).
        live_series: The live `current_state` series (`unit_key`s) in the artifact's scope
            before the vintage, per (geography family, seasonality) (merge stage S2.3 C7, C12).
        live_cells: The live `current_state` cells in the artifact's scope before the vintage,
            per (geography family, seasonality, `ref_date`) (merge stage S2.3 C7, C12).
        cells: The vintage's rows per period: `ref_date`, `period_code` and `cells`.
        findings: The parse's and the checks' findings, under the event.
        observation_version: The `store/observation` version the diff read; `None` before the
```

In `packages/bls-stats/src/bls_stats/native/diff.py`, replace:

```python
    t_max: tuple[str, date] | None
    newest: Mapping[tuple[str | None, str], date]
    live_series: Mapping[tuple[str | None, str], int]
    cells: pl.DataFrame
    findings: tuple[Finding, ...]
    observation_version: int | None
```

with:

```python
    t_max: tuple[str, date] | None
    newest: Mapping[tuple[str | None, str], date]
    live_series: Mapping[tuple[str | None, str], int]
    live_cells: Mapping[tuple[str | None, str, date], int]
    cells: pl.DataFrame
    findings: tuple[Finding, ...]
    observation_version: int | None
```

In `packages/bls-stats/src/bls_stats/native/diff.py`, replace:

```python
        t_max=_t_max(cells),
        newest=_newest(typed),
        live_series=_live_series(live),
        cells=cells,
        findings=tuple(findings),
        observation_version=version,
```

with:

```python
        t_max=_t_max(cells),
        newest=_newest(typed),
        live_series=_live_series(live),
        live_cells=_live_cells(live),
        cells=cells,
        findings=tuple(findings),
        observation_version=version,
```

In `packages/bls-stats/src/bls_stats/native/diff.py`, replace:

```python
    }


def _newest(typed: pl.DataFrame) -> dict[tuple[str | None, str], date]:
    """The newest `ref_date` per (family, seasonality), over the typed rows with one."""
    groups = typed.group_by(FAMILY.alias("family"), "seasonality").agg(pl.col("ref_date").max())
```

with:

```python
    }


def _live_cells(live: pl.DataFrame) -> dict[tuple[str | None, str, date], int]:
    """The live cells per (family, seasonality, `ref_date`)."""
    groups = live.group_by(FAMILY.alias("family"), "seasonality", "ref_date").len()
    return {
        (row["family"], row["seasonality"], row["ref_date"]): row["len"]
        for row in groups.iter_rows(named=True)
    }


def _newest(typed: pl.DataFrame) -> dict[tuple[str | None, str], date]:
    """The newest `ref_date` per (family, seasonality), over the typed rows with one."""
    groups = typed.group_by(FAMILY.alias("family"), "seasonality").agg(pl.col("ref_date").max())
```

In `packages/bls-stats/src/bls_stats/native/classify.py`, replace:

```python
**The counters** (C5) are `native.counters.counters` over the declared event and the program's
stored events.

**The rules** (C7) run after declaring, and their findings join the diff's, so a block aborts the
commit. Each is raised under the vintage's event at its registry stage, so its id is the same at
every re-run. The seed runs N2 and N3 only; an `out_of_cycle` event runs N2, N3 and
```

with:

```python
**The counters** (C5) are `native.counters.counters` over the declared event and the program's
stored events.

**The observed footprint** (C6). For each data vintage of a `routine` or `out_of_cycle` event,
`classify` records what its diff changed, per (family, seasonality, period): its `first_print`
rows and its revisions of existing cells (`REVISIONS`), one `ObservedCell` per cell. A re-run of
a vintage replaces its own entries, and a replay, which re-diffs nothing, keeps them. A `routine`
event's `footprint_divergence` holds the entries whose revisions fall outside its expected
footprint and JOLTS's SA tolerance (`footprint.tolerated`); it is empty when there are none.

**The rules** (C7) run after declaring, and their findings join the diff's, so a block aborts the
commit. Each is raised under the vintage's event at its registry stage, so its id is the same at
every re-run. The seed runs N2 and N3 only; an `out_of_cycle` event runs N2, N3 and
```

In `packages/bls-stats/src/bls_stats/native/classify.py`, replace:

```python
  `t_max`) and the stored `routine` events earlier by `knowledge_time` whose
  `expected_footprint` holds it. A resolved finding of either block no longer blocks
  (`findings.rules.RELEASED_BY_RESOLVE`; C8).
"""

from collections.abc import Iterable, Mapping
```

with:

```python
  `t_max`) and the stored `routine` events earlier by `knowledge_time` whose
  `expected_footprint` holds it. A resolved finding of either block no longer blocks
  (`findings.rules.RELEASED_BY_RESOLVE`; C8).
- `jolts_state_prior_period_change` (warn; JOLTS): the vintage revises a state cell outside the
  state family's reach (C10), under the interim rule any state period but its newest.
- `footprint_divergence` (warn, at the differ stage): the vintage has divergence entries.

`mass_change_breaker` runs at native commit (`native.commit`).
"""

from collections.abc import Iterable, Mapping
```

In `packages/bls-stats/src/bls_stats/native/classify.py`, replace:

```python
from bls_stats.native.bind import seed_of, stored_events
from bls_stats.native.counters import Counters, counters
from bls_stats.native.diff import DIFF_KINDS, VintageDiff
from bls_stats.native.events import ReleaseEvent
from bls_stats.native.footprint import (
    FAMILY,
    JOLTS_STATE_RULE,
```

with:

```python
from bls_stats.native.bind import seed_of, stored_events
from bls_stats.native.counters import Counters, counters
from bls_stats.native.diff import DIFF_KINDS, VintageDiff
from bls_stats.native.events import ObservedCell, ReleaseEvent
from bls_stats.native.footprint import (
    FAMILY,
    JOLTS_STATE_RULE,
```

In `packages/bls-stats/src/bls_stats/native/classify.py`, replace:

```python
    native_period,
    period_code,
    terminal,
)
from bls_stats.native.rows import make_finding
from bls_stats.registry import REGISTRY
```

with:

```python
    native_period,
    period_code,
    terminal,
    tolerated,
)
from bls_stats.native.rows import make_finding
from bls_stats.registry import REGISTRY
```

In `packages/bls-stats/src/bls_stats/native/classify.py`, replace:

```python
        DeclarationError: The event's `t_max` cannot be declared.
    """
    events = stored_events(root, diff.event.program)
    event = _declare(root, diff, events, state_rule)
    findings = (*diff.findings, *_rules(root, diff, event, events))
    return Classification(event, findings, counters(event, events.values(), state_rule=state_rule))

```

with:

```python
        DeclarationError: The event's `t_max` cannot be declared.
    """
    events = stored_events(root, diff.event.program)
    event = _observe(diff, _declare(root, diff, events, state_rule), state_rule)
    findings = (*diff.findings, *_rules(root, diff, event, events))
    return Classification(event, findings, counters(event, events.values(), state_rule=state_rule))

```

In `packages/bls-stats/src/bls_stats/native/classify.py`, replace:

```python
        findings += _routine_cardinality(diff, event, events, first)
        findings += _benchmark_reference_period(diff, event)
        findings += _qcew_final_label(diff, event, events)
    return findings


```

with:

```python
        findings += _routine_cardinality(diff, event, events, first)
        findings += _benchmark_reference_period(diff, event)
        findings += _qcew_final_label(diff, event, events)
        findings += _divergence_rules(diff, event)
    return findings


```

In `packages/bls-stats/src/bls_stats/native/classify.py`, replace:

```python
    return staged[day] + 1 if day in staged else terminal("qcew", None, period) + 1


def _finding(
    rule_id: str,
    diff: VintageDiff,
```

with:

```python
    return staged[day] + 1 if day in staged else terminal("qcew", None, period) + 1


def _divergence_rules(diff: VintageDiff, event: ReleaseEvent) -> list[Finding]:
    """`footprint_divergence`, and for JOLTS `jolts_state_prior_period_change`, over the
    vintage's divergence entries (C6, C7)."""
    fvid = diff.vintage["file_vintage_id"]
    mine = [cell for cell in event.footprint_divergence if cell.file_vintage_id == fvid]
    if not mine:
        return []
    detail = f"{len(mine)} cells revised outside the footprint: {_cells(event.program, mine)}"
    findings = [
        _finding("footprint_divergence", diff, event, "footprint divergence", detail, "differ")
    ]
    state = [cell for cell in mine if cell.geography_family == "state"]
    if state:
        detail = (
            f"{len(state)} state cells revised beyond the state reach: {_cells('jolts', state)}"
        )
        subject = "state prior-period change"
        findings.append(_finding("jolts_state_prior_period_change", diff, event, subject, detail))
    return findings


def _cells(program: str, cells: list[ObservedCell]) -> str:
    """Up to five observed cells, as a finding shows them."""
    shown = [
        f"{cell.geography_family + ' ' if cell.geography_family else ''}{cell.seasonality} "
        f"{_label(program, native_period(program, cell.ref_date))} ({cell.revisions})"
        for cell in cells[:5]
    ]
    return ", ".join(shown) + (", …" if len(cells) > 5 else "")


def _finding(
    rule_id: str,
    diff: VintageDiff,
```

In `packages/bls-stats/src/bls_stats/native/classify.py`, replace:

```python
    return tuple(cells)


def _in_force(event: ReleaseEvent, events: Iterable[ReleaseEvent]) -> Period | None:
    """The `t_max` in force at an event (C4)."""
    periods = [
```

with:

```python
    return tuple(cells)


def _observe(diff: VintageDiff, event: ReleaseEvent, state_rule: str) -> ReleaseEvent:
    """The event with the vintage's observed footprint, and a routine event's divergence (C6)."""
    if event.release_kind not in ("routine", "out_of_cycle"):
        return event
    fvid, stored = diff.vintage["file_vintage_id"], event.observed_footprint or ()
    if diff.replay:  # the rows were appended and re-diff to nothing: the entries stand
        observed = stored
    else:
        observed = (*(c for c in stored if c.file_vintage_id != fvid), *_entries(diff))
    if event.release_kind != "routine":
        return replace(event, observed_footprint=observed)
    program, t_max = event.program, _period(event)
    staged = {(c.geography_family, c.seasonality, c.ref_date) for c in event.expected_footprint}

    def outside(cell: ObservedCell) -> bool:
        family, seasonality = cell.geography_family, cell.seasonality
        period = native_period(program, cell.ref_date)
        return (family, seasonality, cell.ref_date) not in staged and not tolerated(
            program, family, seasonality, period, t_max, state_rule=state_rule
        )

    divergence = tuple(cell for cell in observed if cell.revisions and outside(cell))
    return replace(event, observed_footprint=observed, footprint_divergence=divergence)


def _entries(diff: VintageDiff) -> tuple[ObservedCell, ...]:
    """What the vintage's diff changed per cell: its first prints and its revisions."""
    kind = pl.col("change_kind")
    changed = diff.rows.filter(kind.is_in(("first_print", *REVISIONS)))
    cells = changed.group_by(FAMILY.alias("family"), "seasonality", "period_code", "ref_date")
    counted = cells.agg(
        first_prints=(kind == "first_print").sum(), revisions=kind.is_in(REVISIONS).sum()
    )
    fvid = diff.vintage["file_vintage_id"]
    return tuple(
        ObservedCell(
            fvid,
            row["family"],
            row["seasonality"],
            row["period_code"],
            row["ref_date"],
            row["first_prints"],
            row["revisions"],
        )
        for row in counted.sort("seasonality", "ref_date", "family").iter_rows(named=True)
    )


def _in_force(event: ReleaseEvent, events: Iterable[ReleaseEvent]) -> Period | None:
    """The `t_max` in force at an event (C4)."""
    periods = [
```

In `packages/bls-stats/src/bls_stats/native/commit.py`, replace:

```python
   append, and an empty diff appends nothing, so records no transaction.
4. It rolls `current_state` forward over the appended rows, merging the rows it holds rather
   than reading them back (merge stage S2.2b C13).
5. It runs N6's window check over the rows the vintage wrote (`prev_value_breaks`).
6. It records the findings.
7. It marks the vintage `parsed` with the event's id, or `failed` when N6 found a break.

A run that dies after step 3 leaves the vintage `pending` with its transaction recorded. The
next run's `diff_vintage` finds it a replay (C7), and `commit` appends nothing and finishes.
```

with:

```python
   append, and an empty diff appends nothing, so records no transaction.
4. It rolls `current_state` forward over the appended rows, merging the rows it holds rather
   than reading them back (merge stage S2.2b C13).
5. For a `routine` event `classify` declared, it runs `mass_change_breaker` (N5; merge stage S2.3
   C7): per family, the vintage's revisions outside the event's footprint and JOLTS's SA
   tolerance, over the live cells in scope outside them. Above the program's `mass_change` share
   it warns. QCEW is never evaluated, nor a family with no such live cell, nor an event committed
   without `classify`, which carries no footprint.
6. It runs N6's window check over the rows the vintage wrote (`prev_value_breaks`).
7. It records the findings.
8. It marks the vintage `parsed` with the event's id, or `failed` when N6 found a break.

A run that dies after step 3 leaves the vintage `pending` with its transaction recorded. The
next run's `diff_vintage` finds it a replay (C7), and `commit` appends nothing and finishes.
```

In `packages/bls-stats/src/bls_stats/native/commit.py`, replace:

```python
from bls_stats.native.counters import Counters
from bls_stats.native.diff import COMPARED, ChainOrderError, VintageDiff, assign_changes
from bls_stats.native.events import EventError, ReleaseEvent, check_event, put_event
from bls_stats.native.parse import closed_vocabulary
from bls_stats.native.rows import (
    PROVENANCE_BY_KIND,
```

with:

```python
from bls_stats.native.counters import Counters
from bls_stats.native.diff import COMPARED, ChainOrderError, VintageDiff, assign_changes
from bls_stats.native.events import EventError, ReleaseEvent, check_event, put_event
from bls_stats.native.footprint import FAMILIES, native_period, tolerated
from bls_stats.native.parse import closed_vocabulary
from bls_stats.native.rows import (
    PROVENANCE_BY_KIND,
```

In `packages/bls-stats/src/bls_stats/native/commit.py`, replace:

```python
    roll_forward,
    scan_log,
)

PARSE_STATES: tuple[str, ...] = ("pending", "parsed", "failed", "skipped")
"""A `file_vintage` row's parse states (Req 8)."""
```

with:

```python
    roll_forward,
    scan_log,
)
from bls_stats.registry import REGISTRY

PARSE_STATES: tuple[str, ...] = ("pending", "parsed", "failed", "skipped")
"""A `file_vintage` row's parse states (Req 8)."""
```

In `packages/bls-stats/src/bls_stats/native/commit.py`, replace:

```python
    )
    roll_forward(root, written=(fvid, rows) if appended else None)
    broken = _n6(root, vintage, event)
    findings = (*diff.findings, *broken)
    record(root, findings)
    holding = _unresolved(root, vintage["program"], broken)
    state = "failed" if holding else "parsed"
```

with:

```python
    )
    roll_forward(root, written=(fvid, rows) if appended else None)
    broken = _n6(root, vintage, event)
    findings = (*diff.findings, *_breaker(diff, event), *broken)
    record(root, findings)
    holding = _unresolved(root, vintage["program"], broken)
    state = "failed" if holding else "parsed"
```

In `packages/bls-stats/src/bls_stats/native/commit.py`, replace:

```python
    )


def _n6(root: str, vintage: Mapping[str, Any], event: ReleaseEvent) -> list[Finding]:
    """`n6_prev_value_chain`, after the append: one block for the commit's breaks, or none."""
    breaks = prev_value_breaks(
```

with:

```python
    )


def _breaker(diff: VintageDiff, event: ReleaseEvent) -> list[Finding]:
    """`mass_change_breaker` (N5) for a `routine` event, per family (merge stage S2.3 C7)."""
    program = event.program
    if event.release_kind != "routine" or program == "qcew" or event.expected_footprint is None:
        return []  # QCEW is never evaluated, and an unclassified commit has no footprint
    fvid, t_max = diff.vintage["file_vintage_id"], native_period(program, event.t_max_ref_date)
    revised = [cell for cell in event.footprint_divergence or () if cell.file_vintage_id == fvid]
    staged = {(c.geography_family, c.seasonality, c.ref_date) for c in event.expected_footprint}
    tripped = []
    for family in FAMILIES[program]:
        live = sum(
            cells
            for (held, seasonality, day), cells in diff.live_cells.items()
            if held == family
            and (held, seasonality, day) not in staged
            and not tolerated(program, held, seasonality, native_period(program, day), t_max)
        )
        if not live:  # a family with no live cell outside the footprint is not evaluated
            continue
        revisions = sum(cell.revisions for cell in revised if cell.geography_family == family)
        if revisions / live > REGISTRY[program].mass_change:
            tripped.append(f"{family or program}: {revisions} revisions over {live} live cells")
    if not tripped:
        return []
    detail = "revisions outside the footprint exceed the mass_change share: " + "; ".join(tripped)
    finding = make_finding(
        "mass_change_breaker",
        diff.vintage,
        event,
        subject="mass change",
        detail=detail,
        stage="native commit",
    )
    return [finding]


def _n6(root: str, vintage: Mapping[str, Any], event: ReleaseEvent) -> list[Finding]:
    """`n6_prev_value_chain`, after the append: one block for the commit's breaks, or none."""
    breaks = prev_value_breaks(
```

- [x] **Step 4: Run the tests to see them pass**

```bash
P=packages/bls-stats/src/bls_stats
uv run --offline python -m pytest $P/tests/native/test_native_classify.py -q --no-cov -p no:cacheprovider 2>&1 | tail -1
```

Expected: `36 passed`.

- [x] **Step 5: Stage and run the producer gate**

```bash
P=packages/bls-stats/src/bls_stats
git add $P/registry.py $P/native/diff.py $P/native/classify.py $P/native/commit.py $P/tests/native/test_native_classify.py
```

Run the producer gate (Conventions). Expected: `812 passed, 7 deselected`, and the gate's
other lines.

- [x] **Step 6: Commit**

```bash
git diff --cached --name-status
git commit -m "Record each event's observed footprint, and warn on divergence and mass change (plan 30, Task 7)"
```

---

### Task 8: Retire `releases/profiles.py` and `RevisionProfile`; feeds read the annual period (C13)

With Tasks 1–7, the reaches are authored in `native/footprint.py`, so C13's list goes:
- **`releases/profiles.py`** and its tests, `tests/releases/test_profiles.py`;
- **`registry.RevisionProfile`**, `ProgramSpec.profile` and the four `profile=` arguments, with
  `test_registry.py`'s `test_profiles_match_spec_table`.

`releases.feeds.parse_feed` read `spec.profile.benchmark_rule` to set `Release.is_benchmark`, which
the roadmap's resume after S2.2b missed (Planned departure 1). `_is_benchmark(program,
ref_period)` now asks whether the release publishes its family's annual period
(`footprint.annual_period`), a JOLTS feed being national's. CES's and JOLTS's M01 and BED's Q1 are
unchanged; a QCEW Q1 release is no longer a benchmark, since QCEW has no annual event (C4). The new
feed test fails on QCEW's case until then. `release-detection.md`'s benchmark bullet named
`benchmark_rule`, so it changes here, beside the retirement; the module map in
`packages/bls-stats/CLAUDE.md` is Task 10's (C14 names it).

`releases.feeds` importing `native.footprint` is cycle-free only while `footprint` imports nothing
but `core.periods` and `registry` (Architecture). Seven kit lines list the retired baseline tests,
each by its node ID with its reason (C13): six of `test_profiles.py`'s, and the registry's. Its
seventh baseline test, `test_cps_single_slot`, has had its line since plan 23; the tests that
post-date S0's baseline need none.

**Files:**
- Delete: `$P/releases/profiles.py`, `$P/tests/releases/test_profiles.py`
- Modify: `$P/registry.py`, `$P/releases/feeds.py`, the release-detection doc page
- Modify: `$P/tests/releases/test_feeds.py`, `$P/tests/test_registry.py`
- Append (gitignored): `data/s0-baseline/allowed_removals.txt`

**Interfaces:**
- Consumes: Task 1's `annual_period`.
- Produces: no `registry.RevisionProfile` and no `ProgramSpec.profile`;
  `releases.feeds._is_benchmark(program: str, ref_period: int) -> bool`.

- [x] **Step 1: Write the failing test, and drop the registry's profile test**

In `packages/bls-stats/src/bls_stats/tests/releases/test_feeds.py`, replace:

```python
    releases = {(r.ref_year, r.ref_period): r for r in parse_feed(_empsit(), "ces")}
    assert releases[(2026, 1)].is_benchmark is True  # January data ⇒ CES benchmark
    assert releases[(2026, 6)].is_benchmark is False


def test_quarterly_parse_uses_link_date_despite_edited_entry() -> None:
```

with:

```python
    releases = {(r.ref_year, r.ref_period): r for r in parse_feed(_empsit(), "ces")}
    assert releases[(2026, 1)].is_benchmark is True  # January data ⇒ CES benchmark
    assert releases[(2026, 6)].is_benchmark is False


@pytest.mark.parametrize(
    ("feed", "program", "annual"),
    [
        ("empsit", "ces", {1}),
        ("jolts", "jolts", {1}),
        ("cewbd", "bed", {1}),
        ("cewqtr", "qcew", set()),
    ],
)
def test_a_feed_release_is_a_benchmark_at_its_familys_annual_period(feed, program, annual) -> None:
    """Merge stage S2.3 C4: CES's and JOLTS national's M01, BED's Q1; QCEW has no annual event,
    so its Q1 release is routine."""
    releases = parse_feed(_live(feed), program)
    assert any(r.ref_period == 1 for r in releases)  # each feed holds a first period
    assert {r.ref_period for r in releases if r.is_benchmark} == annual


def test_quarterly_parse_uses_link_date_despite_edited_entry() -> None:
```

In `packages/bls-stats/src/bls_stats/tests/test_registry.py`, replace:

```python
        assert spec.archive_url


def test_profiles_match_spec_table() -> None:  # ARCH §2.1/§2.2
    assert REGISTRY["ces"].profile.routine_slots == 3
    assert REGISTRY["ces"].profile.benchmark_window_years == 5
    assert REGISTRY["jolts"].profile.routine_slots == 2
    assert REGISTRY["qcew"].profile.routine_rule == "year_to_date"
    assert REGISTRY["bed"].profile.benchmark_window_years == 2


def test_unit_columns() -> None:  # ARCH §4.3
    assert REGISTRY["ces"].unit_columns == ("series_id",)
    assert REGISTRY["qcew"].unit_columns == (
```

with:

```python
        assert spec.archive_url


def test_unit_columns() -> None:  # ARCH §4.3
    assert REGISTRY["ces"].unit_columns == ("series_id",)
    assert REGISTRY["qcew"].unit_columns == (
```

- [x] **Step 2: Run them to see QCEW's case fail**

```bash
P=packages/bls-stats/src/bls_stats
uv run --offline python -m pytest $P/tests/releases/test_feeds.py $P/tests/test_registry.py -q --no-cov -p no:cacheprovider 2>&1 | grep -E "^E +[a-zA-Z.]*Error|^[0-9]+ (error|failed|passed)"
```

Expected: one failure, QCEW's case,
`test_a_feed_release_is_a_benchmark_at_its_familys_annual_period[cewqtr-qcew-annual3]`:

```text
1 failed, 29 passed, 1 deselected
```

- [x] **Step 3: Delete the retired module and its tests**

```bash
P=packages/bls-stats/src/bls_stats
git rm -q $P/releases/profiles.py $P/tests/releases/test_profiles.py
```

- [x] **Step 4: Retire `RevisionProfile`, and re-point the feeds and the concept page**

In `packages/bls-stats/src/bls_stats/registry.py`, replace:

```python
"""The four programs as data (Req 1; ARCH §3): specs, source URLs, layouts, revision profiles."""

from __future__ import annotations

```

with:

```python
"""The four programs as data (Req 1; ARCH §3): specs, source URLs, layouts and thresholds."""

from __future__ import annotations

```

In `packages/bls-stats/src/bls_stats/registry.py`, replace:

```python
    DAY_12 = "day_12"
    LAST_BUSINESS_DAY = "last_business_day"
    QUARTER_END_12 = "quarter_end_12"


@dataclass(frozen=True)
class RevisionProfile:
    """A program's routine/benchmark print lifecycle (ARCH §2.1, §5.3).

    Drives `releases.profiles.expand`, which maps a detected `Release` to its fetch-plan
    slots using these fields.

    Attributes:
        routine_slots: Number of prints a routine release structurally carries — e.g. CES
            carries prints for t, t-1, t-2 (`routine_slots=3`), yielding revisions 0/1/2.
            Ignored when `routine_rule` is `"year_to_date"`.
        routine_rule: `"fixed"` (routine slots = `routine_slots`, the common case) or
            `"year_to_date"` — QCEW's rule (ARCH §6.2): a routine release carries every quarter
            of the reference year up to and including the newly published one.
        benchmark_rule: Structural rule identifying a benchmark event from the release's own
            reference period, never from feed title text (ARCH §5.2): `"jan_data"` (reference
            month is January), `"q1_data"` (reference quarter is Q1), or `None` for a program
            with no benchmark event.
        benchmark_window_years: Span of the benchmark re-snapshot window (ARCH §2.2): from
            January (or Q1) of `year(newest ref_date) - benchmark_window_years` through the
            newest `ref_date`, inclusive. `None` when `benchmark_rule` is `None`. Defaults are
            empirical placeholders pending verification against real events (ARCH §12).
    """

    routine_slots: int
    routine_rule: str = "fixed"  # "fixed" | "year_to_date" (QCEW, ARCH §6.2)
    benchmark_rule: str | None = None  # "jan_data" | "q1_data" | None (ARCH §5.3)
    benchmark_window_years: int | None = None  # ARCH §2.2 defaults; verify per §12


@dataclass(frozen=True)
```

with:

```python
    DAY_12 = "day_12"
    LAST_BUSINESS_DAY = "last_business_day"
    QUARTER_END_12 = "quarter_end_12"


@dataclass(frozen=True)
```

In `packages/bls-stats/src/bls_stats/registry.py`, replace:

```python
        schedule_url: Schedule page scraped for upcoming release dates, or `None` when absent
            or unreliable (QCEW's 404s — tolerated per ARCH §5.4). A release's time comes from
            the release calendar, never from the registry (BLS Req 10; merge stage S1.3b C7).
        profile: This program's `RevisionProfile`.
        row_band: Sanity-check tolerance (ARCH §7.3): a fetched frame's row count must fall
            within this fraction of its comparator's row count.
        null_rate_max: Sanity-check ceiling (ARCH §7.3) on the `value` column's null rate.
```

with:

```python
        schedule_url: Schedule page scraped for upcoming release dates, or `None` when absent
            or unreliable (QCEW's 404s — tolerated per ARCH §5.4). A release's time comes from
            the release calendar, never from the registry (BLS Req 10; merge stage S1.3b C7).
        row_band: Sanity-check tolerance (ARCH §7.3): a fetched frame's row count must fall
            within this fraction of its comparator's row count.
        null_rate_max: Sanity-check ceiling (ARCH §7.3) on the `value` column's null rate.
```

In `packages/bls-stats/src/bls_stats/registry.py`, replace:

```python
    feed_url: str
    archive_url: str | None
    schedule_url: str | None
    profile: RevisionProfile
    row_band: float = 0.20  # ARCH §7.3 sanity band
    null_rate_max: float = 0.05
    freshness_checked: bool = False  # ARCH §5.3 stale-file gate applies (LABSTAT bulk files)
```

with:

```python
    feed_url: str
    archive_url: str | None
    schedule_url: str | None
    row_band: float = 0.20  # ARCH §7.3 sanity band
    null_rate_max: float = 0.05
    freshness_checked: bool = False  # ARCH §5.3 stale-file gate applies (LABSTAT bulk files)
```

In `packages/bls-stats/src/bls_stats/registry.py`, replace:

```python
        feed_url="https://www.bls.gov/feed/empsit.rss",
        archive_url="https://www.bls.gov/bls/news-release/empsit.htm",
        schedule_url="https://www.bls.gov/schedule/news_release/empsit.htm",
        profile=RevisionProfile(3, "fixed", "jan_data", 5),
        freshness_checked=True,
    ),
    "jolts": ProgramSpec(
```

with:

```python
        feed_url="https://www.bls.gov/feed/empsit.rss",
        archive_url="https://www.bls.gov/bls/news-release/empsit.htm",
        schedule_url="https://www.bls.gov/schedule/news_release/empsit.htm",
        freshness_checked=True,
    ),
    "jolts": ProgramSpec(
```

In `packages/bls-stats/src/bls_stats/registry.py`, replace:

```python
        feed_url="https://www.bls.gov/feed/jolts.rss",
        archive_url="https://www.bls.gov/bls/news-release/jolts.htm",
        schedule_url="https://www.bls.gov/schedule/news_release/jolts.htm",
        profile=RevisionProfile(2, "fixed", "jan_data", 5),
        freshness_checked=True,
    ),
    "bed": ProgramSpec(
```

with:

```python
        feed_url="https://www.bls.gov/feed/jolts.rss",
        archive_url="https://www.bls.gov/bls/news-release/jolts.htm",
        schedule_url="https://www.bls.gov/schedule/news_release/jolts.htm",
        freshness_checked=True,
    ),
    "bed": ProgramSpec(
```

In `packages/bls-stats/src/bls_stats/registry.py`, replace:

```python
        feed_url="https://www.bls.gov/feed/cewbd.rss",
        archive_url="https://www.bls.gov/bls/news-release/cewbd.htm",
        schedule_url="https://www.bls.gov/schedule/news_release/cewbd.htm",
        profile=RevisionProfile(1, "fixed", "q1_data", 2),
        freshness_checked=True,
    ),
    "qcew": ProgramSpec(
```

with:

```python
        feed_url="https://www.bls.gov/feed/cewbd.rss",
        archive_url="https://www.bls.gov/bls/news-release/cewbd.htm",
        schedule_url="https://www.bls.gov/schedule/news_release/cewbd.htm",
        freshness_checked=True,
    ),
    "qcew": ProgramSpec(
```

In `packages/bls-stats/src/bls_stats/registry.py`, replace:

```python
        feed_url="https://www.bls.gov/feed/cewqtr.rss",
        archive_url="https://www.bls.gov/bls/news-release/cewqtr.htm",
        schedule_url=None,  # 404s (BEH §5) — tolerated per ARCH §5.4
        profile=RevisionProfile(1, "year_to_date", "q1_data", 1),
    ),
}
```

with:

```python
        feed_url="https://www.bls.gov/feed/cewqtr.rss",
        archive_url="https://www.bls.gov/bls/news-release/cewqtr.htm",
        schedule_url=None,  # 404s (BEH §5) — tolerated per ARCH §5.4
    ),
}
```

In `packages/bls-stats/src/bls_stats/releases/feeds.py`, replace:

```python

import httpx

from bls_stats.registry import REGISTRY, Frequency

log = logging.getLogger(__name__)
```

with:

```python

import httpx

from bls_stats.native.footprint import annual_period
from bls_stats.registry import REGISTRY, Frequency

log = logging.getLogger(__name__)
```

In `packages/bls-stats/src/bls_stats/releases/feeds.py`, replace:

```python
        ref_year: Reference year of the data this release covers.
        ref_period: Reference period within `ref_year` — month (1-12) or quarter (1-4) —
            read from the entry's title and content (`_ref_period`).
        is_benchmark: Whether this release is a benchmark event, determined structurally from
            `ref_period` via the program's `benchmark_rule` (ARCH §5.2) — never from feed text.
    """

    program: str
```

with:

```python
        ref_year: Reference year of the data this release covers.
        ref_period: Reference period within `ref_year` — month (1-12) or quarter (1-4) —
            read from the entry's title and content (`_ref_period`).
        is_benchmark: Whether this release is a benchmark event: its `ref_period` is its
            family's annual period (`native.footprint.annual_period`; merge stage S2.3 C4), M01
            for CES and JOLTS, Q1 for BED and none for QCEW. It is determined structurally
            (ARCH §5.2), never from feed text.
    """

    program: str
```

In `packages/bls-stats/src/bls_stats/releases/feeds.py`, replace:

```python
    return bare[0] if bare else None


def _is_benchmark(rule: str | None, ref_period: int) -> bool:
    return rule in ("jan_data", "q1_data") and ref_period == 1


def parse_feed(xml_bytes: bytes, program: str) -> list[Release]:
```

with:

```python
    return bare[0] if bare else None


def _is_benchmark(program: str, ref_period: int) -> bool:
    """Whether a feed release publishes its family's annual period: a JOLTS feed is national's."""
    return ref_period == annual_period(program, "national" if program == "jolts" else None)


def parse_feed(xml_bytes: bytes, program: str) -> list[Release]:
```

In `packages/bls-stats/src/bls_stats/releases/feeds.py`, replace:

```python

    Args:
        xml_bytes: Raw Atom feed body.
        program: Registry key whose `frequency` and `benchmark_rule` drive parsing.

    Returns:
        `Release` events sorted by `release_date` ascending. Empty if no entry parsed.
```

with:

```python

    Args:
        xml_bytes: Raw Atom feed body.
        program: Registry key whose `frequency` drives parsing.

    Returns:
        `Release` events sorted by `release_date` ascending. Empty if no entry parsed.
```

In `packages/bls-stats/src/bls_stats/releases/feeds.py`, replace:

```python
                release_date,
                ref_year,
                ref_period,
                _is_benchmark(spec.profile.benchmark_rule, ref_period),
            )
        )
    releases.sort(key=lambda r: r.release_date)
```

with:

```python
                release_date,
                ref_year,
                ref_period,
                _is_benchmark(program, ref_period),
            )
        )
    releases.sort(key=lambda r: r.release_date)
```

In the release-detection doc page, replace:

```markdown
  occurrence of that month strictly *before* the release date — correct across year boundaries
  (a January release of December data).
- **Benchmark detection is structural, not textual.** A release is a benchmark when it
  re-publishes January (or Q1) data per the program's `benchmark_rule`, not because its title
  says "benchmark".
- A feed that fails to fetch is logged and skipped — one broken feed never blocks the others.

## Calendar: the persistent record
```

with:

```markdown
  occurrence of that month strictly *before* the release date — correct across year boundaries
  (a January release of December data).
- **Benchmark detection is structural, not textual.** A release is a benchmark when it
  publishes its family's annual period (`native.footprint.annual_period`): January for CES and
  JOLTS, the first quarter for BED, and never for QCEW. Its title saying "benchmark" does not make
  it one.
- A feed that fails to fetch is logged and skipped — one broken feed never blocks the others.

## Calendar: the persistent record
```

- [x] **Step 5: Check that nothing reads what went, and run the tests**

```bash
P=packages/bls-stats/src/bls_stats
git grep -nP "\b(RevisionProfile|benchmark_rule|routine_slots|benchmark_window_years|routine_rule)\b|releases\.profiles|\bprofile\.|profile=" -- packages/bls-stats/src scripts
git grep -lP "\bannual_period\b" -- packages/bls-stats/src | wc -l
uv run --offline python -m pytest $P/tests/releases/test_feeds.py $P/tests/test_registry.py -q --no-cov -p no:cacheprovider 2>&1 | tail -1
```

Expected:
- the first `git grep` prints nothing. `packages/bls-stats/CLAUDE.md` still names `profiles`
  until Task 10;
- the second prints `5`, a positive control for `-P`: `native/classify.py`,
  `native/footprint.py`, `releases/feeds.py`, `tests/native/test_native_counters.py` and
  `tests/native/test_native_footprint.py`. On this Mac `git grep -E` ignores `\b`, so a pattern
  that matched nothing would otherwise pass silently;
- `30 passed, 1 deselected`.

- [x] **Step 6: List the retired tests in V1's kit**

```bash
cat >> data/s0-baseline/allowed_removals.txt <<'EOF'
<profiles-test-file>::test_benchmark_counter_uses_prior_counts  # S2.3 C13: releases/profiles.py retired; benchmark counts a routine release's window cells, tested in tests/native/test_native_counters.py (plan 30)
<profiles-test-file>::test_ces_benchmark_release_one_row_per_ref_date  # S2.3 C13: releases/profiles.py retired; a benchmark release's window is native.footprint's, tested in tests/native/test_native_footprint.py (plan 30)
<profiles-test-file>::test_ces_routine_release_three_slots  # S2.3 C13: releases/profiles.py retired; CES's three routine stages are native.footprint's (plan 30)
<profiles-test-file>::test_jolts_ref_dates_use_last_business_day  # S2.3 C13: releases/profiles.py retired; JOLTS's ref_date rule is tested in tests/core/test_periods.py::test_ref_date_rules (plan 30)
<profiles-test-file>::test_qcew_q1_benchmark_pulls_prior_year  # S2.3 C13: releases/profiles.py retired; QCEW has no annual event, and its Q1 release stages the prior year (native.footprint; plan 30)
<profiles-test-file>::test_qcew_year_to_date_routine  # S2.3 C13: releases/profiles.py retired; QCEW's year to date is native.footprint's (plan 30)
packages/bls-stats/src/bls_stats/tests/test_registry.py::test_profiles_match_spec_table  # S2.3 C13: registry.RevisionProfile and ProgramSpec.profile retired; the reaches are native.footprint's (plan 30)
EOF
wc -l < data/s0-baseline/allowed_removals.txt
```

Expected: `84`.

- [x] **Step 7: Stage and run the producer gate**

```bash
P=packages/bls-stats/src/bls_stats
git add $P/registry.py $P/releases/feeds.py <the-release-detection-doc-page> $P/tests/releases/test_feeds.py $P/tests/test_registry.py
```

Run the producer gate (Conventions). Expected: `808 passed, 7 deselected`, and the gate's
other lines. Then run the docs gate (Conventions): `interrogate` stays at 100%, and `mkdocs`
builds, since no reference page documents `releases.profiles`.

- [x] **Step 8: Commit**

```bash
git diff --cached --name-status
git commit -m "Retire releases/profiles.py and RevisionProfile; feeds read the annual period (plan 30, Task 8)"
```

Expected: `git diff --cached --name-status` lists the two deletions as `D`, staged by Step 3's
`git rm`, and the five modified files as `M`.

---

### Task 9: V2 re-gated through the seam: declared, counted, under 14 GiB (C12)

V2 now runs the driver's seam, `diff_vintage`, `classify` and `commit`, so it measures what the
routine does, `classify`'s reads and the counters included (C12). Its node id stays,
`test_the_real_differ_commits_and_rediffs_within_budget`, since `specs/bls-stats-spec.md` names it
and C13 keeps a node ID where it keeps its name.
- **The parent** copies, from the live root it only reads, the artifact's latest vintage and its
  blob, the `_calendar` vintages and the release calendar into `tmp_path`, with one `fetch_log`
  row that makes the vintage its program's seed run, so `seed_of` finds the seed and its `T₀`.
- **The child**, whose `NFP_STORE_URI` is `tmp_path`, runs the seed through the seam, declared
  from the calendar; a re-diff of the vintage, a replay that finds no change; and the daily
  re-diff, a copy of the vintage a day later under a `routine` event with its `scheduled_at` (so
  N3 holds), the full join against `current_state`.
- **The asserts:** the seed is declared; both vintages are `parsed`; the seed writes every cell as
  a `first_print`; no row carries a null counter; the replay re-diffs nothing; and the peak after
  the daily re-diff, which includes the seed's, is under Req 12's 14 GiB.

This task changes a test only, so it has no red step: it re-measures the budget. The diff's
`current_state` read gained `seasonality` and `geographic_type` at Task 6, and V2 is where that
cost shows.

**Files:**
- Modify: `$P/tests/native/test_native_v2.py`

**Interfaces:**
- Consumes: Task 4's `classify` and the seam; `bind.seed_of`; `capture.calendar.read_calendar`
  and `write_calendar`; `capture.ledger.fetch_log_row`.
- Produces: `test_native_v2._scratch_root(live, root, vintage)`; V2's printed line per file, `V2
  <artifact_key>: <cells> cells, seed <period_code>; seed commit peak <GiB> GiB at <s> s; daily
  re-diff peak <GiB> GiB at <s> s`.

- [x] **Step 1: Re-gate V2 through the seam**

Replace the whole of `packages/bls-stats/src/bls_stats/tests/native/test_native_v2.py` with:

```python
"""BLS V2 through the seam (merge stages S2.2 C12, S2.3 C12): a seed commit and its re-diffs,
declared and counted, under 14 GiB.

Marked `real_store` and `slow`. The test copies one vintage's `file_vintage` row and blob, the
calendar and its `_calendar` vintages from the live root (`NFP_STORE_URI`'s), which it only
reads, into a scratch root, with a `fetch_log` row that makes the vintage its program's seed run.
A subprocess then runs the driver's seam, `diff_vintage`, `classify` and `commit`:
1. the seed: `seed_of`'s event, declared from the calendar, every cell a `first_print` with its
   counters;
2. a re-diff of the vintage: its transaction is recorded, so the diff is a replay and finds no
   change;
3. the daily re-diff: a copy of the vintage, the same blob under a new id observed a day later,
   under a `routine` event: the full join against `current_state`, which finds no change either,
   classified and committed.

The child reports its peak RSS (`ru_maxrss`: bytes on macOS, KiB on Linux) after the seed's
commit and after the daily re-diff, and the test times both. Both files, QCEW's 2025 singlefile
and BED's full-history file, must peak under Req 12's 14 GiB budget (merge stage S2.2b C13; owner
decision #4). Run with `-s` to see the measurements.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import polars as pl
import pytest
from bls_stats.capture.calendar import read_calendar, write_calendar
from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import (
    FILE_VINTAGE_COLUMNS,
    Ledger,
    create_table,
    fetch_log_row,
    read_table,
    write_table,
)
from native_doubles import live_root

BUDGET = 14 * 2**30
"""V2's peak-RSS budget, in bytes: Req 12's 14 GiB (merge stage S2.2b C13)."""

CHILD = """
import json, platform, resource, sys, time
from dataclasses import replace
from datetime import timedelta
import polars as pl
from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import Ledger, file_vintage_id, read_table
from bls_stats.native.bind import seed_of
from bls_stats.native.classify import classify
from bls_stats.native.commit import commit
from bls_stats.native.diff import diff_vintage
from bls_stats.native.events import ReleaseEvent
from bls_stats.native.tables import scan_log

def peak():
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return rss if platform.system() == "Darwin" else rss * 1024

def seam(vintage, event):
    diff = diff_vintage(root, vintage, event)
    classified = classify(root, diff)
    diff = replace(diff, findings=classified.findings)
    return diff, classified.event, commit(root, diff, classified.event, classified.counters)

root, program = sys.argv[1], sys.argv[2]
ledger = read_table(location(root, FILE_VINTAGE))
(vintage,) = ledger.filter(pl.col("program") == program).to_dicts()
start = time.perf_counter()
seeded, seed, outcome = seam(vintage, seed_of(root, program).event)
at_seed = (peak(), time.perf_counter() - start)
again = diff_vintage(root, vintage, seed)
later = vintage["first_observed_at"] + timedelta(days=1)
copy = {
    **vintage,
    "file_vintage_id": file_vintage_id(vintage["artifact_key"], vintage["content_sha256"], later),
    "sequence": vintage["sequence"] + 1,
    "first_observed_at": later,
}
Ledger(root).append_file_vintage(copy)
routine = ReleaseEvent(program, "routine", later, "scheduled", scheduled_at=later)
full, _, daily = seam(copy, routine)
at_daily = (peak(), time.perf_counter() - start)
nulls = scan_log(root).select(pl.col("revision", "benchmark").null_count()).collect().row(0)
print(json.dumps({
    "seed": at_seed,
    "daily": at_daily,
    "declared": seed.t_max_period_code,
    "parse_state": [outcome.parse_state, daily.parse_state],
    "written": dict(outcome.written),
    "null_counters": list(nulls),
    "replay": again.replay,
    "rows_again": again.rows.height,
    "rows_full": full.rows.height,
    "cells": int(full.cells["cells"].sum()),
}))
"""


def _scratch_root(live: str, root: Path, vintage: dict) -> None:
    """The vintage, its blob, the calendar and a seed run's `fetch_log` row under `root`."""
    blob = root / vintage["blob_key"]
    blob.parent.mkdir(parents=True)
    shutil.copyfile(Path(live) / vintage["blob_key"], blob)
    ledger = read_table(location(live, FILE_VINTAGE))
    calendar = ledger.filter(pl.col("program") == "_calendar").to_dicts()
    uri = location(str(root), FILE_VINTAGE)
    create_table(uri, FILE_VINTAGE_COLUMNS, "program")
    write_table(uri, FILE_VINTAGE_COLUMNS, [vintage, *calendar])
    write_calendar(str(root), read_calendar(live).to_dicts())
    run = fetch_log_row(
        run_id="v2",
        fetched_at=vintage["first_observed_at"],
        program=vintage["program"],
        artifact_key=vintage["artifact_key"],
        url=vintage["url"],
        method="GET",
        status=200,
        attempts=1,
        outcome="new_bytes",
        file_vintage_id=vintage["file_vintage_id"],
    )
    Ledger(str(root)).append_fetch_log([run])


@pytest.mark.real_store
@pytest.mark.slow
@pytest.mark.parametrize(
    "artifact_key", ["qcew/2025_qtrly_singlefile.zip", "bed/bd.data.1.AllItems"]
)
def test_the_real_differ_commits_and_rediffs_within_budget(tmp_path, artifact_key) -> None:
    live = live_root()
    ledger = read_table(location(live, FILE_VINTAGE))
    rows = ledger.filter(pl.col("artifact_key") == artifact_key).sort("sequence")
    if not rows.height:
        pytest.skip(f"{live} holds no {artifact_key} vintage")
    vintage = rows.row(-1, named=True)
    _scratch_root(live, tmp_path, vintage)
    env = {**os.environ, "NFP_STORE_URI": str(tmp_path)}  # the child never sees the live root
    child = subprocess.run(
        [sys.executable, "-c", CHILD, str(tmp_path), vintage["program"]],
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    report = json.loads(child.stdout.splitlines()[-1])
    (seed_peak, seed_seconds), (daily_peak, daily_seconds) = report["seed"], report["daily"]
    print(
        f"V2 {artifact_key}: {report['cells']} cells, seed {report['declared']}; seed commit "
        f"peak {seed_peak / 2**30:.3f} GiB at {seed_seconds:.1f} s; daily re-diff peak "
        f"{daily_peak / 2**30:.3f} GiB at {daily_seconds:.1f} s"
    )
    assert report["declared"] is not None
    assert report["parse_state"] == ["parsed", "parsed"]
    assert report["written"] == {"first_print": report["cells"]}
    assert report["null_counters"] == [0, 0]
    assert (report["replay"], report["rows_again"], report["rows_full"]) == (True, 0, 0)
    assert daily_peak < BUDGET
```

- [x] **Step 2: Stage and run the producer gate**

```bash
P=packages/bls-stats/src/bls_stats
git add $P/tests/native/test_native_v2.py
```

Run the producer gate (Conventions). Expected: `808 passed, 7 deselected`, and the gate's
other lines. V2 is `slow`, so the count is Task 8's.

- [x] **Step 3: Run V2 on the real files, three times**

```bash
P=packages/bls-stats/src/bls_stats
for i in 1 2 3; do uv run --offline python -m pytest $P/tests/native/test_native_v2.py -m "real_store and slow" -s -q --no-cov -p no:cacheprovider 2>&1 | grep -E "V2 |passed|failed|skipped"; done | tee data/s2.3/v2.log
```

Each run only reads the real root: it copies each vintage into `tmp_path`. Expected, three times:
- `V2 qcew/2025_qtrly_singlefile.zip: 1177728 cells, seed Q01; seed commit peak <GiB> GiB at <s>
  s; daily re-diff peak <GiB> GiB at <s> s`;
- `.V2 bed/bd.data.1.AllItems: 4562384 cells, seed Q04; …`, the same form, where the leading dot
  is the first test's pass;
- `2 passed in <s>s`.

At planning (Findings), QCEW's seed commit peaked at 3.321 GiB and its daily re-diff at 3.935 GiB;
BED's at 10.056 GiB and 11.806 GiB. A peak at or above 14 GiB fails the test: STOP (checkpoint),
and give the owner the three runs. A skip means the run did not load `.env`, whose
`NFP_STORE_URI` names the real root. A cell count that differs means the runner captured a newer
vintage of the file: record it, since V2 reads the latest.

Then run the real-root guard.

> Record (2026-09-25, ended 21:34 EDT): three runs, each `2 passed`, the cell counts and seeds as
> planned (`data/s2.3/v2.log`). QCEW: seed commit 3.295, 3.324 and 3.308 GiB; daily re-diff
> 3.876, 3.863 and 3.880 GiB. BED: seed commit 11.143, 11.261 and 11.218 GiB; daily re-diff
> 12.022, 12.307 and 12.568 GiB, 0.2–0.8 GiB above planning's 11.806 and inside plan 29's
> day-to-day drift, so about 1.4 GiB under the budget at its highest. The guard held after.

- [x] **Step 4: Commit**

```bash
git diff --cached --name-status
git commit -m "Re-gate V2 through diff, classify and commit, declared and counted (plan 30, Task 9)"
```

---

### Task 10: The docs in the present tense, M4, and A1, A3 and A4 (C14)

The docs say what this stage ships, in the present tense, with no new dated note (owner default
12):
- **`vintage-model.md`** (C14): the counters' table row and the paragraph that said they were null
  until S2.3; a new section, "Footprints and counters": the declared `t_max`, the kinds, the three
  footprint columns and how each counter is computed; the worked example gains its counters and a
  benchmark row; the `prints` bullet. **M4**, plan 29's deferred item: the out-of-cycle paragraph
  states "and not before `kt_prev(A)`", its Done-when.
- **`release-detection.md`** (C14): the S2.2b note's slot-expansion clause, and the section "Print
  counters: not live yet", whose paragraph named stage S2.3's `classify`, become the section
  "Footprints: what a release stages".
- **`change-log.md`** (C14): the `ledger/release_event` row, and the two-phase commit with
  `classify` between the phases, and the way out.
- **`packages/bls-stats/CLAUDE.md`** (C14): the package map, where `native/` gains footprint,
  classify, counters and the breaker, and `releases/` loses profiles; V2's line.
- **Beyond C14's list** (Planned departure 4): `pipeline.md`'s data step (diff, classify, then
  commit, and `DeclarationError` among the exceptions) and `cli.md`'s `findings resolve`, the way
  out of Req 13's blocks too; `native/reads.py` names `prints_as_of` stage S2.3b's, and
  `native/catalog.py` the catalog diff S6.1's (the stage spec's Out of scope).
- **Unchanged:** the lines saying S2.2c comes after S2.3 stay, since they stay true until S2.2c
  runs (C14).

**A1, A3 and A4** go into `specs/bls-stats-spec.md` verbatim, dated the day they are applied, by a
script (owner default 13): A1 after Req 10's `release_events` line, A3 after Req 15's differ-scope
paragraph, and A4 after Req 16's P8 note. A0, A2, A5 and A6 wait for the probe (Task 11).

**Files:**
- Modify: the vintage-model doc page, `release-detection.md`, `change-log.md` and
  `pipeline.md` beside it; the CLI doc page; `packages/bls-stats/CLAUDE.md`
- Modify: `$P/native/reads.py`, `$P/native/catalog.py`
- Modify: `specs/bls-stats-spec.md` (A1, A3, A4, by script)

**Interfaces:**
- Consumes: Tasks 1–9, whose behaviour the docs describe; the anchors `specs/bls-stats-spec.md`
  holds at `a8ac645`.
- Produces: the anchor `#footprints-and-counters` in `vintage-model.md`, which `pipeline.md`
  links, and `#footprints-what-a-release-stages` in `release-detection.md`.

- [x] **Step 1: Rewrite the concept pages and the CLI reference**

In the vintage-model doc page, replace:

```markdown
| `provenance` | `observed` (captured live), `seed` (the first commit) or `reconstructed` (from an archive) |
| `vintage_quality` | `exact`, or `retrospective` for a value an archive carried after its own release |
| `release_date` | The `America/New_York` date of `knowledge_time` |
| `revision`, `benchmark` | Nullable print counters; stage S2.3's `classify` assigns them, so every row is null today |

A republication that changes nothing writes no row: `store/observation` records changes, not
every print. That is also why a row's `revision`/`benchmark` being null today is not a gap —
nothing has assigned them yet, and `native.reads.prints` matches them by plain equality, so a
counter-filtered read returns nothing until S2.3 wires them.

## Binding and knowledge_time

```

with:

```markdown
| `provenance` | `observed` (captured live), `seed` (the first commit) or `reconstructed` (from an archive) |
| `vintage_quality` | `exact`, or `retrospective` for a value an archive carried after its own release |
| `release_date` | The `America/New_York` date of `knowledge_time` |
| `revision`, `benchmark` | Print counters: the row's stage in its release's footprint, and how many benchmark windows have held its cell — see [Footprints and counters](#footprints-and-counters) |

A republication that changes nothing writes no row: `store/observation` records changes, not
every print. A print that re-published a value unchanged has no row of its own, so whether it
occurred is read from its event's footprint, not from the log.

## Binding and knowledge_time

```

In the vintage-model doc page, replace:

```markdown
  instant* — it never creates a second event for the same release. Either way, if `v` can't
  join — or matched no release at all, a second CES print before the next release, say, or a
  QCEW file rewritten out of turn — it falls to an `out_of_cycle` event of the program instead:
  one already open within tolerance before `f` that holds no other vintage of `A`, or else a new
  one, dated `max(f, kt_prev(A))`. An announcement never falls this way: a `prebmk` vintage that
  matches nothing, or can't join what it matched, gets its own `announcement` event, dated the
  same way, instead of an `out_of_cycle` one.
- **Determinism and rebinding.** Bindings are made in `sequence` order and persisted (the event,
  then the vintage's `release_event_id`) before anything commits, so a crash mid-run, a held
  vintage, or a `reparse` days later all bind a vintage to the same event. A vintage whose
```

with:

```markdown
  instant* — it never creates a second event for the same release. Either way, if `v` can't
  join — or matched no release at all, a second CES print before the next release, say, or a
  QCEW file rewritten out of turn — it falls to an `out_of_cycle` event of the program instead:
  one already open within tolerance before `f`, and not before `kt_prev(A)`, that holds no other
  vintage of `A`, or else a new one, dated `max(f, kt_prev(A))`. An announcement never falls this
  way: a `prebmk` vintage that matches nothing, or can't join what it matched, gets its own
  `announcement` event, dated the same way, instead of an `out_of_cycle` one.
- **Determinism and rebinding.** Bindings are made in `sequence` order and persisted (the event,
  then the vintage's `release_event_id`) before anything commits, so a crash mid-run, a held
  vintage, or a `reparse` days later all bind a vintage to the same event. A vintage whose
```

In the vintage-model doc page, replace:

```markdown
reconstructed commit). See [`bls_stats.native.bind`](../../reference/bls_stats/native/bind.md)
for the rule in full, and [The routine](pipeline.md) for where binding sits in a commit.

## A worked example

Illustrative only, not tied to any store's actual `T₀` — on a store where these dates precede
`T₀`, the rows would be `seed`, not `observed`. CES March 2026 employment is published, then
revised twice:

| `knowledge_time` (ET) | `change_kind` | `provenance` | Why |
|---|---|---|---|
| 2026-04-03 08:30 | `first_print` | `observed` | the preliminary print, bound to `empsit`'s `routine` event |
| 2026-05-08 08:30 | `revised` | `observed` | revised alongside April's preliminary |
| 2026-06-05 08:30 | `revised` | `observed` | revised again alongside May's preliminary |

Each row lands once, at the release that changed it — a release that republishes a value
unchanged writes nothing for it. `store/current_state` holds only the third row until a later
release changes the value again, or drops it (`deleted`) or brings it back (`reinstated`).

## Reading it back

```

with:

```markdown
reconstructed commit). See [`bls_stats.native.bind`](../../reference/bls_stats/native/bind.md)
for the rule in full, and [The routine](pipeline.md) for where binding sits in a commit.

## Footprints and counters

[`bls_stats.native.classify`](../../reference/bls_stats/native/classify.md) runs between the
diff and the commit ([The two-phase commit](change-log.md#the-two-phase-commit)). At an event's
first data vintage it **declares** the event, and every later vintage and re-parse reuses the
declaration:

- **`t_max_*`**, the period the event's footprint and counters are computed from. A `routine`
  event's is its release's calendar `ref_date`, or the vintage's newest period when the calendar
  gives none; the `seed` event's is the program's latest release at or before `T₀`; an
  `out_of_cycle` event's is the `t_max_*` in force before it, advanced when its vintage carries a
  newer period (an early posting).
- **The kinds.** A `routine` event whose `t_max_*` is its family's annual period — M01 for CES
  and JOLTS's national family, Q1 for BED — takes the secondary kind `benchmark`. QCEW and
  JOLTS's state family have no annual event.
- **`expected_footprint`**, for a `routine` event: the cells it stages, per (geography family,
  seasonality, period), each with its `revision` counted back from `t_max_*` — three periods for
  CES, two for JOLTS's national family, one for BED, and QCEW's year to date — and, at an annual
  event, the benchmark window beyond them, flagged `window`. A JOLTS national event's also holds
  the state rows its vintage carries.
- **`observed_footprint`**, for a `routine` or `out_of_cycle` event: what each of its data
  vintages changed, per cell, as first prints and revisions of existing cells.
- **`footprint_divergence`**, for a `routine` event: the observed cells revised outside the
  expected ones, except JOLTS's seasonally adjusted cells older than `t_max − 1`, which
  concurrent adjustment may move.

The **counters** follow from the footprint
([`bls_stats.native.counters`](../../reference/bls_stats/native/counters.md)). A row's `revision`
is its cell's stage in the routine footprint at its event's `t_max_*`: 0 at `t_max_*` and after
it, and the terminal stage beyond the reach — CES 2, JOLTS 1 (its state family 0, under the
interim rule), BED 0, and QCEW's by quarter, from Q1's 4 to Q4's 1. Its `benchmark` counts the
program's `benchmark` events, up to its own, whose footprint marks its cell `window`. The count
starts at `T₀`, so every seed row's `benchmark` is 0. An `archive` row carries what its source
gives, and null otherwise, until stage S2.3b.

## A worked example

Illustrative only, not tied to any store's actual `T₀` — on a store where these dates precede
`T₀`, the rows would be `seed`, not `observed`. CES March 2026 employment is published, revised
twice, then benchmarked:

| `knowledge_time` (ET) | `change_kind` | `provenance` | `revision` | `benchmark` | Why |
|---|---|---|---|---|---|
| 2026-04-03 08:30 | `first_print` | `observed` | 0 | 0 | the preliminary print, bound to `empsit`'s `routine` event |
| 2026-05-08 08:30 | `revised` | `observed` | 1 | 0 | revised alongside April's preliminary |
| 2026-06-05 08:30 | `revised` | `observed` | 2 | 0 | revised again alongside May's preliminary, its terminal routine stage |
| 2027-02-05 08:30 | `revised` | `observed` | 2 | 1 | re-published by January 2027's release, a `benchmark` event whose window holds March 2026 |

Each row lands once, at the release that changed it — a release that republishes a value
unchanged writes nothing for it. `store/current_state` holds only the latest of these rows until
a later release changes the value again, or drops it (`deleted`) or brings it back (`reinstated`).

## Reading it back

```

In the vintage-model doc page, replace:

```markdown
  filters to `knowledge_time <= when` first, so it can never return information published after
  `when`. This is the read that makes backtests honest.
- [`prints`][bls_stats.native.reads.prints] — rows matching a specific `revision`/`benchmark`
  pair, for revision-behavior studies once S2.3 assigns them.

Each read admits `exact` rows only by default (`strict=True`); passing `strict=False` adds
`retrospective` rows — a value an archive carried after its own release. One key has at most one
```

with:

```markdown
  filters to `knowledge_time <= when` first, so it can never return information published after
  `when`. This is the read that makes backtests honest.
- [`prints`][bls_stats.native.reads.prints] — rows matching a specific `revision`/`benchmark`
  pair, for revision-behavior studies: `revision=1, benchmark=0` gives the rows each cell's first
  routine revision wrote.

Each read admits `exact` rows only by default (`strict=True`); passing `strict=False` adds
`retrospective` rows — a value an archive carried after its own release. One key has at most one
```

In the release-detection doc page, replace:

```markdown
    `ingest`'s ledger gains `skipped`, for a release that publishes no data file, and a stale
    *copy* — not just a stale file — now defers a gated release too. After capturing, `ingest`
    and `sweep` bind, diff and commit every `pending` vintage of each seeded program
    ([Capture, bind, diff and commit](pipeline.md)): the per-release slot expansion this page
    used to describe below is not live code — it is stage S2.3's `classify` to add, on top of the
    binding this stage ships.

Knowing *that* BLS released something, and matching it to the vintage it produced, is most of the
system. Detection has two live layers today — feeds and a scraped calendar — plus the binding
rule ([Binding and knowledge_time](vintage-model.md#binding-and-knowledge_time)) that stands in
for per-release slot expansion until stage S2.3 assigns real print counters.

## Feeds: the live signal

```

with:

```markdown
    `ingest`'s ledger gains `skipped`, for a release that publishes no data file, and a stale
    *copy* — not just a stale file — now defers a gated release too. After capturing, `ingest`
    and `sweep` bind, diff and commit every `pending` vintage of each seeded program
    ([Capture, bind, diff and commit](pipeline.md)). The per-release slot expansion this page
    used to describe is not live code: stage S2.3's footprint takes its place
    ([Footprints](#footprints-what-a-release-stages)).

Knowing *that* BLS released something, and matching it to the vintage it produced, is most of the
system. Detection has two live layers today — feeds and a scraped calendar — plus the binding
rule ([Binding and knowledge_time](vintage-model.md#binding-and-knowledge_time)), which gives each
vintage its release event, and that event's footprint, which says what the release stages
([Footprints](#footprints-what-a-release-stages)).

## Feeds: the live signal

```

In the release-detection doc page, replace:

```markdown
else a schedule page, else the QCEW page. See [`calendar`](../cli.md#calendar) for the full
precedence rule.

## Print counters: not live yet

Nothing in the routine currently expands a release into `(ref_date, revision, benchmark)` slots
the way this section once described. `diff_vintage` compares a whole vintage against
`current_state` directly, cell by cell, and `commit` stamps every row's `revision` and
`benchmark` from the counters it is given — none today, so both are null on every row. Assigning
them from a release's shape (routine print, benchmark window, QCEW year-to-date revision) is
stage S2.3's `classify`, which slots between `diff_vintage` and `commit`.

## Deferral: never guessing

```

with:

```markdown
else a schedule page, else the QCEW page. See [`calendar`](../cli.md#calendar) for the full
precedence rule.

## Footprints: what a release stages

Nothing expands a release into `(ref_date, revision, benchmark)` slots. `diff_vintage` compares a
whole vintage with `current_state`, cell by cell, and `classify` declares the vintage's release
event: its `t_max_*` from the release's calendar `ref_date`, the `benchmark` kind at its family's
annual period, and the footprint it stages
([`bls_stats.native.footprint`](../../reference/bls_stats/native/footprint.md)): a routine
print, a benchmark window, or QCEW's year-to-date revision. `commit` stamps each changed row's
`revision` and `benchmark` from that footprint, so the diff says what changed and the footprint
says which print each change is. See [Footprints and
counters](vintage-model.md#footprints-and-counters).

## Deferral: never guessing

```

In the change-log doc page, replace:

```markdown
| `store/observation` | the append-only change log: one row per changed cell of a native key, at a `knowledge_time` |
| `store/current_state` | each key's latest `observed` or `seed` row; a `deleted` row stays as a tombstone |
| `store/series_catalog_vintage` | the `<prefix>.series` and mapping vintages, one row per field of each record |
| `ledger/release_event` | the releases: a program, a kind, and the instant its data became public |

- A row's key is (`program`, `unit_key`, `measure_code`, `ref_date`, `period_code`,
  `knowledge_time`). `unit_key` is the series ID for CES, JOLTS and BED, and QCEW's five unit
```

with:

```markdown
| `store/observation` | the append-only change log: one row per changed cell of a native key, at a `knowledge_time` |
| `store/current_state` | each key's latest `observed` or `seed` row; a `deleted` row stays as a tombstone |
| `store/series_catalog_vintage` | the `<prefix>.series` and mapping vintages, one row per field of each record |
| `ledger/release_event` | the releases: a program, its kinds, the instant its data became public, its declared `t_max_*` and its footprints |

- A row's key is (`program`, `unit_key`, `measure_code`, `ref_date`, `period_code`,
  `knowledge_time`). `unit_key` is the series ID for CES, JOLTS and BED, and QCEW's five unit
```

In the change-log doc page, replace:

```markdown

## The two-phase commit

A data vintage is committed in two phases, with stage S2.3's `classify` between them.

1. **`diff_vintage`** parses and types the vintage, runs the row checks, and compares every
   cell with `current_state`. It writes nothing but a lagging `current_state`'s roll-forward, and
   returns a `VintageDiff`: the changed rows, the newest period (`t_max`) and the findings.
2. **`commit`** upserts the release event and, unless a finding blocks, appends the changed rows
   under a Delta application transaction keyed on the vintage. It then rolls `current_state`
   forward, checks the `prev_value` chains (N6), records the findings and marks the vintage
   `parsed`.

A run that dies after the append leaves the vintage `pending` with its transaction recorded. The
next diff finds it a replay, and the next commit appends nothing and finishes. A replay binds to
```

with:

```markdown

## The two-phase commit

A data vintage is committed in two phases, with `classify` between them.

1. **`diff_vintage`** parses and types the vintage, runs the row checks, and compares every
   cell with `current_state`. It writes nothing but a lagging `current_state`'s roll-forward, and
   returns a `VintageDiff`: the changed rows, the newest period (`t_max`), the live cells and
   series its scope holds, and the findings.
2. **`classify`** writes nothing. It declares the vintage's release event — its `t_max_*`, its
   kinds and its footprints ([Footprints and counters](vintage-model.md#footprints-and-counters))
   — and runs Req 15's classify-stage and differ-stage rules, whose findings join the diff's. It
   gives `commit` the event and the counter expressions.
3. **`commit`** upserts the release event and, unless a finding blocks, appends the changed rows,
   with their counters, under a Delta application transaction keyed on the vintage. It then rolls
   `current_state` forward, runs the mass-change breaker for a `routine` event, checks the
   `prev_value` chains (N6), records the findings and marks the vintage `parsed`.

A block aborts the commit and marks the vintage `failed`. Two blocks have a way out: once a
`benchmark_reference_period` or `qcew_final_label` finding is resolved
([`findings resolve`](../cli.md#findings-resolve)), a re-parse commits the vintage as classified.

A run that dies after the append leaves the vintage `pending` with its transaction recorded. The
next diff finds it a replay, and the next commit appends nothing and finishes. A replay binds to
```

In the pipeline doc page, replace:

```markdown
   its state unchanged) before anything commits. See
   [Binding and knowledge_time](vintage-model.md#binding-and-knowledge_time) for the rule.
3. **Each selected vintage**, in `sequence` order, dispatched by its binding's form:
      - **data** — `diff_vintage`, then `commit`, under the bound event; the event's `t_max_*`
        becomes the newer of its own and the diff's;
      - **catalog** — `commit_catalog`;
      - **announcement, or a later revisions CSV** — `mark_vintage(state="skipped")`, with the
        event;
```

with:

```markdown
   its state unchanged) before anything commits. See
   [Binding and knowledge_time](vintage-model.md#binding-and-knowledge_time) for the rule.
3. **Each selected vintage**, in `sequence` order, dispatched by its binding's form:
      - **data** — `diff_vintage`, `classify`, then `commit`, under the bound event: `classify`
        declares the event at its first data vintage and runs the rules, and `commit` writes the
        rows with their counters ([Footprints and
        counters](vintage-model.md#footprints-and-counters));
      - **catalog** — `commit_catalog`;
      - **announcement, or a later revisions CSV** — `mark_vintage(state="skipped")`, with the
        event;
```

In the pipeline doc page, replace:

```markdown
   earlier `pending` vintage, as `reparse --file-vintage` can, commits nothing out of order.
   Catalog, announcement and revisions-CSV vintages hold nothing.
5. **Exceptions.** Any exception but `ProgramHalted` — `StaleDiff`, `ChainOrderError`,
   `EventError`, `NativeParseError`, an `ArchiveError` among them — marks the vintage `failed`,
   with its bound event and the exception's class and message. `ProgramHalted`, raised when an
   N6 break earlier *in this run* reaches the next vintage, stops the program: its remaining
   selected vintages stay `pending`, bound, and are reported `halted`.

One vintage is handled at a time, and each diff is released before the next; QCEW is processed
one yearly ZIP at a time. Both keep peak memory under the 14 GiB budget
```

with:

```markdown
   earlier `pending` vintage, as `reparse --file-vintage` can, commits nothing out of order.
   Catalog, announcement and revisions-CSV vintages hold nothing.
5. **Exceptions.** Any exception but `ProgramHalted` — `StaleDiff`, `ChainOrderError`,
   `EventError`, `DeclarationError`, `NativeParseError`, an `ArchiveError` among them — marks the
   vintage `failed`, with its bound event and the exception's class and message. `ProgramHalted`,
   raised when an N6 break earlier *in this run* reaches the next vintage, stops the program: its
   remaining selected vintages stay `pending`, bound, and are reported `halted`.

One vintage is handled at a time, and each diff is released before the next; QCEW is processed
one yearly ZIP at a time. Both keep peak memory under the 14 GiB budget
```

In the CLI doc page, replace:

```markdown
| [`store query`](#store-query) | Latest / as-of / all-vintages reads | Ad hoc |
| [`findings list`](#findings-list) | List warn and block findings, by program or state | Ad hoc |
| [`findings ack`](#findings-ack) | Acknowledge a finding | Ad hoc; a store writer, run from the runner |
| [`findings resolve`](#findings-resolve) | Resolve a finding, lifting an N6 halt | Ad hoc; a store writer, run from the runner |
| [`doctor`](#doctor) | Pre-flight environment, store, bucket and BLS checks | Before first use; after env changes |

From stage S1.3b the daily cycle is `calendar refresh`, `ingest`, then `sweep`, each run
```

with:

```markdown
| [`store query`](#store-query) | Latest / as-of / all-vintages reads | Ad hoc |
| [`findings list`](#findings-list) | List warn and block findings, by program or state | Ad hoc |
| [`findings ack`](#findings-ack) | Acknowledge a finding | Ad hoc; a store writer, run from the runner |
| [`findings resolve`](#findings-resolve) | Resolve a finding, lifting an N6 halt or a Req 13 block | Ad hoc; a store writer, run from the runner |
| [`doctor`](#doctor) | Pre-flight environment, store, bucket and BLS checks | Before first use; after env changes |

From stage S1.3b the daily cycle is `calendar refresh`, `ingest`, then `sweep`, each run
```

In the CLI doc page, replace:

```markdown

`reparse --program P --pending` is how an interrupted `backfill` finishes, and, after
[`findings resolve`](#findings-resolve), how `reparse --file-vintage ID` releases an N6 fail-stop
on the vintage that broke it.

**Exit codes:** [the routine's](concepts/pipeline.md#outcomes-and-exit-codes) — `0` every
selected vintage ends `parsed` or `skipped`, or none is selected; `1` some fail, are `held` or
```

with:

```markdown

`reparse --program P --pending` is how an interrupted `backfill` finishes, and, after
[`findings resolve`](#findings-resolve), how `reparse --file-vintage ID` releases an N6 fail-stop
on the vintage that broke it, or commits a vintage a resolved Req 13 block failed.

**Exit codes:** [the routine's](concepts/pipeline.md#outcomes-and-exit-codes) — `0` every
selected vintage ends `parsed` or `skipped`, or none is selected; `1` some fail, are `held` or
```

In the CLI doc page, replace:

```markdown
and halts again. `resolve` writes `ledger/finding`: against the real root, run it from the
runner outside the daily cycle, the same as `ack`.

**Exit codes:** `0` resolved; `1` when the root holds no such finding or its state is `resolved`
or `expected`; `2` when the id is not 64 lowercase hex digits, or the reason is empty. It writes
nothing unless it exits `0`.
```

with:

```markdown
and halts again. `resolve` writes `ledger/finding`: against the real root, run it from the
runner outside the daily cycle, the same as `ack`.

It is also the way out of Req 13's two blocks, `benchmark_reference_period` and
`qcew_final_label` (merge stage S2.3 C8). Once the change is judged real and its finding
resolved, `reparse --file-vintage ID` commits the vintage as classified, and the finding stays on
record. N2 and N3 stay hard: a resolved one still blocks.

**Exit codes:** `0` resolved; `1` when the root holds no such finding or its state is `resolved`
or `expected`; `2` when the id is not 64 lowercase hex digits, or the reason is empty. It writes
nothing unless it exits `0`.
```

- [x] **Step 2: Update the package map, and re-point two docstrings**

In `packages/bls-stats/CLAUDE.md`, replace:

````markdown
│                     # the roll-forward), diff (scopes, the differ), commit (commit, commit_archive, N6,
│                     # the halt, mark_vintage), catalog (series_catalog_vintage), reads (S2.2); bind
│                     # (roles, release series, the binding rule) and driver (the routine: seed, parse,
│                     # parse_pending — the commands' one dispatch) (S2.2b)
├── findings/         # rules (Req 15's registry), ledger (finding, finding_policy, acknowledge, resolve) (S2.1, S2.2b)
├── reference/        # vendored data: Census state table, tag tables, MANIFEST.tsv (Req 25; S2.1)
├── releases/         # calendar page parsers, ics (bls.ics), feeds, profiles (S2.3's)
├── storage/          # doctor (pre-flight checks); delta, reads and backend retired at S2.2b (C15)
└── tests/            # the offline suite (moved here from the repository-root tests/ in S0)
```
````

with:

````markdown
│                     # the roll-forward), diff (scopes, the differ), commit (commit, commit_archive, N6,
│                     # the halt, mark_vintage), catalog (series_catalog_vintage), reads (S2.2); bind
│                     # (roles, release series, the binding rule) and driver (the routine: seed, parse,
│                     # parse_pending — the commands' one dispatch) (S2.2b); footprint (footprint,
│                     # prints_of), classify (declaring, the rules), counters, and the breaker in
│                     # commit (S2.3)
├── findings/         # rules (Req 15's registry), ledger (finding, finding_policy, acknowledge, resolve) (S2.1, S2.2b)
├── reference/        # vendored data: Census state table, tag tables, MANIFEST.tsv (Req 25; S2.1)
├── releases/         # calendar page parsers, ics (bls.ics), feeds
├── storage/          # doctor (pre-flight checks); delta, reads and backend retired at S2.2b (C15)
└── tests/            # the offline suite (moved here from the repository-root tests/ in S0)
```
````

In `packages/bls-stats/CLAUDE.md`, replace:

```markdown
  `native/test_native_labstat.py` was not named `test_labstat.py`, which used to collide with
  `engines/test_labstat.py` before that module retired (merge stage S2.2b, C15).
- `tests/native/store_doubles.py` derives later vintages of an archived fixture, byte for byte
  deterministic, for the native store's tests (S2.2). `native/test_native_v2.py` is BLS V2 on
  the real differ: `real_store` and `slow`, it copies one vintage out of the live root and
  measures a commit and two re-diffs in a subprocess.
```

with:

```markdown
  `native/test_native_labstat.py` was not named `test_labstat.py`, which used to collide with
  `engines/test_labstat.py` before that module retired (merge stage S2.2b, C15).
- `tests/native/store_doubles.py` derives later vintages of an archived fixture, byte for byte
  deterministic, for the native store's tests (S2.2). `native/test_native_v2.py` is BLS V2
  through the seam: `real_store` and `slow`, it copies one vintage and the calendar out of the
  live root and measures the seed commit and the daily re-diff in a subprocess (S2.3).
```

In `packages/bls-stats/src/bls_stats/native/reads.py`, replace:

```python

  An unchanged republication writes no row, so a print that republished a value unchanged has
  none. That print's value is `as_of` at its release's `knowledge_time`, and whether the print
  occurred is Req 13's `prints_as_of` (stage S2.3).
"""

from datetime import UTC, date, datetime, time
```

with:

```python

  An unchanged republication writes no row, so a print that republished a value unchanged has
  none. That print's value is `as_of` at its release's `knowledge_time`, and whether the print
  occurred is Req 13's `prints_as_of` (stage S2.3b).
"""

from datetime import UTC, date, datetime, time
```

In `packages/bls-stats/src/bls_stats/native/reads.py`, replace:

```python

    A print that republished a value unchanged wrote no row, so it returns none here. Its value
    is `as_of` at that release's `knowledge_time`, and whether it occurred is Req 13's
    `prints_as_of` (stage S2.3).

    Args:
        root: The store root.
```

with:

```python

    A print that republished a value unchanged wrote no row, so it returns none here. Its value
    is `as_of` at that release's `knowledge_time`, and whether it occurred is Req 13's
    `prints_as_of` (stage S2.3b).

    Args:
        root: The store root.
```

In `packages/bls-stats/src/bls_stats/native/catalog.py`, replace:

```python
It is keyed by the catalog's own `file_vintage_id`. The release it belongs to is that vintage's
`file_vintage.release_event_id`, so Req 8's "committed under the same file vintage as the values
it describes" reads "committed under the same release event". It plays no part in N4. Its
readers are S2.3's catalog diff and the store's reproducibility.

`commit_catalog` refuses, before it opens the blob, a halted program, a vintage that is not a
catalog and an event it does not take. It then upserts the event, writes the rows under the
```

with:

```python
It is keyed by the catalog's own `file_vintage_id`. The release it belongs to is that vintage's
`file_vintage.release_event_id`, so Req 8's "committed under the same file vintage as the values
it describes" reads "committed under the same release event". It plays no part in N4. Its
readers are S6.1's catalog diff and the store's reproducibility.

`commit_catalog` refuses, before it opens the blob, a halted program, a vintage that is not a
catalog and an event it does not take. It then upserts the event, writes the rows under the
```

- [x] **Step 3: Apply A1, A3 and A4 to `specs/bls-stats-spec.md`**

Produce the spec's three amendments with this script:

```bash
D=$(date +%F) uv run --offline python - <<'EOF'
"""A1, A3 and A4 of specs/completed/bls-stats-merge-s2.3.md, verbatim at their places (plan 30, Task 10).

Each text is the stage spec's, with `YYYY-MM-DD` read as D, the day it runs, and `NN` as 30. A text
goes after its anchor, the named place's last line, which must occur exactly once: as its own
paragraph, or, in a list (none here), as one line with the list's indent. A0, A2, A5 and A6 are Task
11's, after C10's probe.
"""

import os
from pathlib import Path

D = os.environ["D"]
S = "specs/bls-stats-spec.md"
TEXTS = {
    "A1": """*Amended YYYY-MM-DD by merge stage S2.3 (plan NN):* an event is declared once, at its first
data vintage, and every later vintage and re-parse reuses the declaration.
- `t_max_*` is the period its footprint and counters are computed from. It replaces S2.2b's
  "the newest over its data vintages":
  - a `routine` event's is its matched release's calendar `ref_date`, or the vintage's newest
    period where the release has none;
  - the `seed` event's is the program's latest release at or before `T₀`;
  - an `out_of_cycle` event's is the newest `t_max_*` of the program's earlier events, advanced
    to its vintages' newest period when that is newer.

  A vintage's newest period is recorded in `observed_footprint`.
- `secondary_kinds` gains `benchmark` for a `routine` event whose `t_max_*` is M01 (CES, the
  JOLTS national family) or Q1 (BED). No program assigns `annual_revision`.
- `expected_footprint` lists the cells a `routine` event stages (Req 13), each with its
  `revision` and `window` flag. `observed_footprint` records what each of the event's data
  vintages changed, per cell. `footprint_divergence` holds the observed cells revised outside the
  expected ones. Each is a list of structs.""",
    "A3": """*Amended YYYY-MM-DD by merge stage S2.3 (plan NN; owner):* `classify` runs between the diff and
the commit, and its findings join the diff's.
- Which events each rule runs for:
  - N2 and N3 run for `seed`, `routine` and `out_of_cycle` events, and the seed runs no other;
  - `schedule_divergence` runs for `routine` and `out_of_cycle` events;
  - the remaining rules run for `routine` events.
- N3 reads persisted clocks only: a `scheduled` instant equals the event's own `scheduled_at`,
  and no re-parse reads the live calendar.
- `benchmark_reference_period` reads the observed footprint, not the kinds. It fires in two
  cases:
  - the declared `t_max` is not M01 (Q1 for BED), and more than half the family's live series
    revise cells older than the routine reach, inside the annual window (NSA only, for JOLTS);
  - exactly one of the declared `t_max` and the vintage's newest period is the annual period.
- `qcew_final_label` fires when a QCEW row is written at its quarter's terminal revision before
  the quarter has had its print count. The count takes its seed prints and the earlier `routine`
  events whose footprint holds it.
- A resolved `benchmark_reference_period` or `qcew_final_label` finding does not block. After
  `findings resolve`, a re-parse commits the vintage as classified, and the finding stays on
  record. N2 and N3 stay hard.
- `schedule_divergence` also fires for a vintage that carries a period newer than its event's
  `t_max_*`, and, for CES, JOLTS and BED, for one whose newest period is older than its routine
  event's. `routine_cardinality` compares a routine event's `t_max_*` with the one in force
  before it.
- `footprint_divergence` counts revisions of existing cells (`revised`, `reinstated`,
  `suppressed` and `unsuppressed`) outside the expected footprint and JOLTS's SA tolerance, for
  `routine` events.
- `benchmark_shape` and `mass_change` are registry values, 0.5 for every program until V13.""",
    "A4": """*Amended YYYY-MM-DD by merge stage S2.3 (plan NN), answering Stage 6's fifth open question
(owner):*
- The share is a vintage's revisions of existing cells outside its event's expected footprint
  and JOLTS's SA tolerance, over the live `current_state` cells in its scope outside them.
- It is computed per (program, geography family), with JOLTS rows split by their own geography.
  A family with no such live cell is not evaluated.
- An ordinary routine or benchmark release scores near 0, and an undeclared precision change
  near 1 (I §12.9).
- The threshold is 0.5 for every program until V13.""",
}
# (file, anchor, text, indent): indent None puts the text in its own paragraph after the anchor.
INSERTS = (
    (S, "- `release_events(program)` reads the table in `knowledge_time` order.\n", "A1", None),
    (S, "  artifact's scope: it diffs only the rows inside the scope.\n", "A3", None),
    (
        S,
        "> **Amended by `specs/bls-stats-merge.md` P8 (2026-09-22): P8 — `announcement` exempt. "
        "The M5 row is normative.**\n",
        "A4",
        None,
    ),
)
files = {rel: Path(rel).read_text() for rel in {insert[0] for insert in INSERTS}}
for rel, anchor, key, indent in INSERTS:
    assert files[rel].count(anchor) == 1, (key, files[rel].count(anchor))
    text = TEXTS[key].replace("YYYY-MM-DD", D).replace("plan NN", "plan 30")
    if indent is None:  # its own paragraph, after the place's last line
        after = files[rel].split(anchor, 1)[1]
        insert = "\n" + text + "\n" + ("" if after.startswith("\n") else "\n")
    else:  # one line in the list the anchor ends, as the items there are
        lines = (line.strip() for line in text.removeprefix("- ").split("\n"))
        insert = indent + " ".join(lines) + "\n"
    files[rel] = files[rel].replace(anchor, anchor + insert)
for rel, text in files.items():
    Path(rel).write_text(text)
print(f"applied A1, A3, A4 dated {D}")
EOF
git diff --stat specs/bls-stats-spec.md
```

Expected: `applied A1, A3, A4 dated <D>`, then `1 file changed, 56 insertions(+)`. An anchor that
does not occur exactly once fails the script's assert before it writes: STOP and tell the owner,
since the spec changed after planning.

- [x] **Step 4: Check the stale references and M4**

```bash
git grep -nP "S2\.3's \`classify\`|until (stage )?S2\.3\b|once S2\.3\b|\(stage S2\.3\)|S2\.3's catalog diff|profiles \(S2\.3's\)|newer of its own and the diff's" -- docs packages/bls-stats
git grep -n "after stage S2\.3" -- docs | wc -l
grep -c "and not before \`kt_prev(A)\`" <the-vintage-model-doc-page>
```

Expected:
- the first `git grep` prints nothing. At `a8ac645` it prints 16 lines: docs, the package map and
  docstrings that named S2.3 for work it had not done, which Tasks 2–4, 8 and this task rewrite;
- `7`: C14's unchanged lines, each saying S2.2c comes after S2.3;
- `1`: M4's Done-when.

- [x] **Step 5: Run the docs gate**

Run the docs gate (Conventions). Expected: `interrogate` at 100%, and `mkdocs` builds with no
warning: the new anchors resolve, and `pipeline.md`'s link to `#footprints-and-counters` with
them.

- [x] **Step 6: Stage and run the producer gate**

```bash
P=packages/bls-stats/src/bls_stats
git add <the-vintage-model-doc-page> <the-release-detection-doc-page> <the-change-log-doc-page> <the-pipeline-doc-page> <the-CLI-doc-page> packages/bls-stats/CLAUDE.md $P/native/reads.py $P/native/catalog.py specs/bls-stats-spec.md
```

Run the producer gate (Conventions). Expected: `808 passed, 7 deselected`, and the gate's
other lines.

- [x] **Step 7: Commit**

```bash
git diff --cached --name-status
git commit -m "Describe footprints and counters in the present tense; apply A1, A3 and A4 (plan 30, Task 10)"
```

---

### Task 11: V11's probe and C11's check on a clone (C10, C11), the state rule, A0, A2, A5, A6

The branch's routine runs against an APFS clone of the real root, as S2.2c will run it on the root
itself. The probe reads the real root and writes only the clone, and every command names the
clone as `NFP_STORE_URI` in the same command (the Rollout note).
- **C10.** It seeds JOLTS and re-parses the runner's first post-`T₀` JOLTS vintage, the 2026-09-29
  release, then records per seasonality the state rows' newest period against national's, and
  every state period the vintage changed. National's rule applies if the state's newest period
  equals national's and every state change lies within national's routine reach (`t_max`,
  `t_max−1` and, for SA, the tolerance); otherwise the interim rule stands. The record and the
  rule are V11's routine half (A5), and the rule gates this stage's Exit, since the state counters
  S2.2c writes are permanent.
- **C11.** It seeds CES and re-parses the runner's first post-`T₀` CES vintage, the 2026-10-02
  release. Each of that vintage and C10's classifies `routine` at its declared `t_max`, and any
  observed cell outside its expected footprint is recorded, not fixed. If the CES vintage is not
  captured yet, its half goes to S2.2c's first live parse (the stage spec's Handoff); the JOLTS
  half cannot be deferred.
- **The peaks.** Each seed and re-parse runs in its own process under `/usr/bin/time -l`, and its
  peak RSS is recorded.

This task runs late, once the runner has captured the JOLTS release, and never as an idle wait
(C10; Planned departure 2). Planning rehearsed Steps 2–6 and 8–9 on a clone of 2026-09-25's root,
with stand-ins derived into the clone for the two captures (Findings), so the outputs below are
planning's where they cannot move, and forms where the captures decide them.

Every check here is a STOP when it fails (checkpoint): a seed or re-parse that does not exit 0, or
ends a vintage `failed`, `held` or `halted`; a peak at or above 14 GiB; or a JOLTS vintage that does
not classify `routine` at 2026 M08.

**Files:**
- Create (gitignored scratch): `data/s2.3/probe/`: the clone `store/`, `records.tsv`, `v11.json`
  and each command's output
- Modify: `$P/native/footprint.py`, and under the national rule
  the vintage-model doc page
- Modify: `specs/bls-stats-spec.md` (A0, A2, A5), `specs/bls-stats-spec-roadmap.md` (A6); this
  plan's `> Record` lines

**Interfaces:**
- Consumes: Tasks 1–10 on the branch; the real root, read only; the runner's 2026-09-29 JOLTS and,
  if captured, 2026-10-02 CES vintages.
- Produces: `data/s2.3/probe/records.tsv`, one tab-separated line per `backfill` and `reparse`
  run: `<command>-<program>`, `exit <code>`, `peak <GiB> GiB` and `<seconds> s`;
  `data/s2.3/probe/v11.json`: `record`, `rule`, `reasons`, and C11's `jolts` and `ces` checks,
  which A5 reads; `footprint.JOLTS_STATE_RULE` set.

- [x] **Step 1: Check the window, the agent, the runner and the captures**

```bash
TZ=America/New_York date '+%F %T %Z'
launchctl list | grep <agent-label>
git -C <runner-dir> rev-parse --short HEAD
uv run --offline python - <<'EOF'
from datetime import UTC, datetime

import polars as pl

vintages = pl.read_delta("data/store/ledger/file_vintage")
for key, release in (
    ("jolts/jt.data.1.AllItems", datetime(2026, 9, 29, 14, tzinfo=UTC)),
    ("ces/ce.data.0.AllCESSeries", datetime(2026, 10, 2, 12, 30, tzinfo=UTC)),
):
    held = vintages.filter((pl.col("artifact_key") == key) & (pl.col("first_observed_at") >= release))
    seen = held["first_observed_at"].min()
    print(f"{key}: " + (f"captured at {seen:%Y-%m-%d %H:%M} UTC" if seen else "not yet captured"))
EOF
```

Expected:
- a time outside 10:45–11:30 ET. The cycle starts at 11:00 and runs about 4 minutes, and launchd
  runs a missed cycle at wake;
- the agent's line with `-` as its PID: no cycle is running;
- `b50a254`;
- `jolts/jt.data.1.AllItems: captured at <instant> UTC`, at or after the release's 14:00 UTC;
- `ces/ce.data.0.AllCESSeries: captured at <instant> UTC`, or `not yet captured`.

If the window or the agent is wrong, wait, and run this step again. If JOLTS is `not yet
captured`, STOP (checkpoint): Tasks 0–10 stand, and Task 11 resumes after the runner's 11:00 ET
cycle on 2026-09-29, or the first cycle after it that captures the file. Do not wait in the
session: the JOLTS half gates the Exit, and Task 12 follows Task 11. If only CES is `not yet
captured`, go on: C11's CES half goes to S2.2c, and Step 6 says so.

> Record (2026-09-25, 21:37 EDT), the first attempt, after Tasks 0–10 (`02ea61e`–`fced34b` on
> `s2.3-classify`): `2026-09-25 21:37:09 EDT`; `-	0	<agent-label>`; `b50a254`;
> `jolts/jt.data.1.AllItems: not yet captured`; `ces/ce.data.0.AllCESSeries: not yet captured`.
> STOP (checkpoint): Task 11 resumes at this step after the runner's 11:00 ET cycle on
> 2026-09-29, and records its own five lines here.

> Record (2026-09-27, 18:11 EDT), the early merge: at the owner's choice, `s2.3-classify`
> (`f6ebcfc`) merged into `main` as `1a1cc8f` (`--no-ff`, over `546e7d3`, the 09-26 `/deferred`
> pass), before Task 11, and the branch is deleted. Task 11, Task 12's Steps 1–4 and 6, and
> Completion run on `main` in the main checkout, a Deviation from owner default 1 and
> Completion's "on the branch". Task 11's diff is its own commits after `1a1cc8f`, and
> Completion's step 5 merge is done. On the merged tree: `1715 passed, 1 skipped,
> 29 deselected`, `REGRESSIONS: 0`, `NEW FAILURES: 0`, `legacy real_store: baseline passed 55;
> now passed 56`, and the guard's line (junit `data/s2.3/after-merge.xml`); the producer suite
> `819`; ruff, black, interrogate at 100% and mkdocs clean; the backlog 18 open, 0 aged. From
> here Steps 1–4 expect `1715` and `819`, the `/deferred` pass's four producer tests included.

> Record (2026-09-28, 09:04 EDT), S2.4's merge: plan 31 merged into `main` as `c59880e` (pushed
> 2026-09-27), adding four modules to the producer's tests tree with 19 tests. From here Step 7
> and Task 12's Steps 2–4 expect the producer suite at `838 passed, 7 deselected` and the full
> gate at `1734 passed, 1 skipped, 29 deselected` (plan 31's final gate, `data/s2.4/gate-final.xml`:
> 1735 tests, 1 skipped; `c59880e` collects 1735), and Task 12 Step 3's `-P` control counts 101
> files, still above 90. Unless the runner captures a CES vintage first, Step 1 prints
> `ces/ce.data.0.AllCESSeries: not yet captured` (CES's release is 2026-10-02), so C11's CES half
> goes to S2.2c.

> Record (2026-12-14, 15:14 EST), the resumed attempt: `2026-12-14 15:14:55 EST` (outside 10:45–11:30 ET); `-	0	<agent-label>` (no cycle running); `b50a254`; `jolts/jt.data.1.AllItems: captured at 2026-09-29 15:00 UTC`; `ces/ce.data.0.AllCESSeries: captured at 2026-10-02 15:00 UTC`. Both captures are at or after their release instants, so the STOP above is cleared. The store held 4 JOLTS and 5 CES vintages after `T₀`.

- [x] **Step 2: Clone the real root, and compare the counts**

```bash
C=$PWD/data/s2.3/probe/store
[ -e "$C" ] && echo "STOP: $C exists"
[ -e "$C" ] || { mkdir -p data/s2.3/probe && cp -c -R data/store "$C"; }
C="$C" uv run --offline python - <<'EOF'
import os

import polars as pl

for root in ("data/store", os.environ["C"]):
    tables = ("file_vintage", "fetch_log", "ingest_ledger", "release_calendar")
    print(*(f"{t} {pl.read_delta(f'{root}/ledger/{t}').height}" for t in tables), sep=", ")
EOF
```

`cp -c` makes APFS clones, copy-on-write files, so `open_vintage`'s blob guard passes, as a
symlink would not. Expected: two equal lines, the real root's then the clone's, `file_vintage
<n>, fetch_log <n>, ingest_ledger <n>, release_calendar <n>`. At planning they were `file_vintage
93, fetch_log 825, ingest_ledger 48, release_calendar 764`; the runner grows them.
`STOP: … exists` means an earlier attempt left its clone: ask the owner before removing it.

> Record (2026-12-14): the real root is the runner's store, `<runner root>`; it and its clone both read `file_vintage 128, fetch_log 7087, ingest_ledger 56, release_calendar 1029`. Step 3's line: `store_uri <repository>/data/s2.3/probe/store`.
> Deviation (2026-12-14): `.env` does not set `NFP_STORE_URI`, so the plan's `data/store` reads `<runner root>`, and the clone's source is that path (no symlink). Task 11 runs in the worktree on `claude/cool-driscoll-d99e20`, not `main` (owner).

- [x] **Step 3: Confirm the root the commands resolve**

```bash
C=$PWD/data/s2.3/probe/store
NFP_STORE_URI="$C" uv run --offline python -c 'from dotenv import load_dotenv; from bls_stats.core.config import base_dir, load_settings; load_dotenv(base_dir() / ".env"); print("store_uri", load_settings().store_uri)'
```

It loads `.env` as the CLI's entry callback does, then reads the settings, with no network request
(owner default 3). Expected: `store_uri <repository>/data/s2.3/probe/store`. `.env` names the real
root, and `load_dotenv` does not override a variable the command sets. A line naming `data/store`
is a STOP: nothing may write until the commands resolve the clone.

- [x] **Step 4: Seed JOLTS and CES in the clone, each in its own process**

```bash
C=$PWD/data/s2.3/probe/store
R=data/s2.3/probe
timed() {  # timed <label> <bls-stats args>: one command under /usr/bin/time -l, into records.tsv
  label=$1; shift
  NFP_STORE_URI="$C" /usr/bin/time -l uv run --offline bls-stats "$@" > "$R/$label.out" 2> "$R/$label.err"
  code=$?
  rss=$(awk '/maximum resident set size/ {print $1}' "$R/$label.err")
  real=$(awk '/ real / {print $1}' "$R/$label.err")
  printf '%s\texit %s\tpeak %.2f GiB\t%s s\n' "$label" "$code" "$(echo "$rss / 1073741824" | bc -l)" "$real" | tee -a "$R/records.tsv"
  cat "$R/$label.out"
}
: > "$R/records.tsv"
for p in jolts ces; do timed "backfill-$p" backfill --program "$p"; done
```

Expected, for each program in turn, its record and its line:

```text
backfill-jolts	exit 0	peak <GiB> GiB	<s> s
jolts: parsed 11, skipped 0, failed 0, held 0, halted 0
backfill-ces	exit 0	peak <GiB> GiB	<s> s
ces: parsed 8, skipped 0, failed 0, held 0, halted 0
```

The seed is plan 25's run, so these counts do not move. At planning the peaks were 2.39 and
2.44 GiB, in about 2 s each.

> Record (2026-12-14): `backfill-jolts	exit 0	peak 2.37 GiB	4.77 s`, `jolts: parsed 11, skipped 0, failed 0, held 0, halted 0`; `backfill-ces	exit 0	peak 2.37 GiB	4.86 s`, `ces: parsed 8, skipped 0, failed 0, held 0, halted 0`.

- [x] **Step 5: Re-parse their pending vintages, each in its own process**

```bash
C=$PWD/data/s2.3/probe/store
R=data/s2.3/probe
timed() {  # as in Step 4
  label=$1; shift
  NFP_STORE_URI="$C" /usr/bin/time -l uv run --offline bls-stats "$@" > "$R/$label.out" 2> "$R/$label.err"
  code=$?
  rss=$(awk '/maximum resident set size/ {print $1}' "$R/$label.err")
  real=$(awk '/ real / {print $1}' "$R/$label.err")
  printf '%s\texit %s\tpeak %.2f GiB\t%s s\n' "$label" "$code" "$(echo "$rss / 1073741824" | bc -l)" "$real" | tee -a "$R/records.tsv"
  cat "$R/$label.out"
}
for p in jolts ces; do timed "reparse-$p" reparse --program "$p" --pending; done
```

Expected: two records, each `exit 0`, and two lines `<program>: parsed <n>, skipped <n>, failed
0, held 0, halted 0`. The counts are the vintages the runner captured after the seed: at
planning's stand-ins, `jolts` parsed 1, and `ces` parsed 1 and skipped 1, `ces/prebmk.htm`, an
announcement. Warns are expected and recorded by Step 6; a `failed`, `held` or `halted` count
above 0 is a STOP: give the owner each such vintage with its `parse_error` from
`ledger/file_vintage` and its findings (`NFP_STORE_URI="$C" uv run --offline bls-stats findings
list --program <program>`).

> Record (2026-12-14): `reparse-jolts	exit 0	peak 1.84 GiB	3.89 s`, `jolts: parsed 7, skipped 0, failed 0, held 0, halted 0`; `reparse-ces	exit 0	peak 1.96 GiB	7.77 s`, `ces: parsed 10, skipped 2, failed 0, held 0, halted 0`.
> Deviation (2026-12-14): the runner had captured 4 JOLTS and 5 CES vintages after `T₀`, not one each, so `--pending` parsed them in order. The probe's "first `routine` event" is still the 2026-09-29 JOLTS and 2026-10-02 CES vintage. Every vintage parsed; none failed, held or halted.

- [x] **Step 6: Run the probe (C10) and the check (C11)**

```bash
C=$PWD/data/s2.3/probe/store
C="$C" OUT=data/s2.3/probe/v11.json uv run --offline python - <<'EOF'
"""C10's V11 probe and C11's check, read from the clone after its re-parse (plan 30, Task 11).

It reads only the clone that C names. For JOLTS it takes the first `routine` national event and
reports:
- its declared `t_max`;
- each family's newest period per seasonality, as of the event;
- the state periods its vintage changed, from its observed footprint;
- the rule C10 sets from them;
- for C11, the cells observed outside its expected footprint.

For CES, when a `routine` event exists, it runs C11's check the same way. It writes the record to
OUT, which Step 9's amendment script reads for A5.
"""

import json
import os
from pathlib import Path
from zoneinfo import ZoneInfo

import polars as pl
from bls_stats.core.periods import shift
from bls_stats.native.bind import stored_events
from bls_stats.native.footprint import FAMILY, native_period, period_code
from bls_stats.native.tables import scan_log

C, OUT = os.environ["C"], Path(os.environ["OUT"])
NAMES = {"S": "SA", "U": "NSA"}


def label(program, period):
    return f"{period[0]} {period_code(program, period)}"


def count(n, noun):
    return f"{n} {noun}{'' if n == 1 else 's'}"


def first_routine(program, family):
    events = [
        e
        for e in stored_events(C, program).values()
        if e.release_kind == "routine" and e.geography_family == family
    ]
    return min(events, key=lambda e: e.knowledge_time, default=None)


def check(program, event):
    """C11: the event's kind, its declared `t_max`, and its cells outside the expected footprint."""
    t_max = native_period(program, event.t_max_ref_date)
    outside = event.footprint_divergence or ()
    print(
        f"{program}: {event.release_kind} event at {event.knowledge_time:%Y-%m-%d %H:%M} UTC, "
        f"declared {label(program, t_max)} ({event.t_max_ref_date}); "
        f"{len(outside)} cells observed outside the expected footprint"
    )
    for cell in outside:
        family = f"{cell.geography_family} " if cell.geography_family else ""
        where = f"{family}{cell.seasonality} {cell.period_code} {cell.ref_date}"
        print(f"  outside: {where}: {cell.revisions} revisions")
    return {
        "knowledge_time": event.knowledge_time.isoformat(),
        "kind": event.release_kind,
        "t_max": label(program, t_max),
        "outside": [
            [cell.geography_family, cell.seasonality, str(cell.ref_date), cell.revisions]
            for cell in outside
        ],
    }


event = first_routine("jolts", "national")
if event is None:
    raise SystemExit("STOP: no routine JOLTS event: the 2026-09-29 vintage was not re-parsed")
t_max = native_period("jolts", event.t_max_ref_date)
log = scan_log(C).filter(
    (pl.col("program") == "jolts") & (pl.col("knowledge_time") <= event.knowledge_time)
)
rows = log.group_by(FAMILY.alias("family"), "seasonality").agg(pl.col("ref_date").max()).collect()
newest = {
    (row["family"], row["seasonality"]): native_period("jolts", row["ref_date"])
    for row in rows.iter_rows(named=True)
}
state = [cell for cell in event.observed_footprint or () if cell.geography_family == "state"]
reach = {t_max, shift("jolts", *t_max, -1)}  # national's routine stages; SA adds the tolerance
reasons, changed = [], {}
for s in ("S", "U"):
    national, held = newest.get(("national", s)), newest.get(("state", s))
    if held != national:
        shown = "none" if held is None else label("jolts", held)
        reasons.append(f"{NAMES[s]}: the state rows' newest period, {shown}, is not national's")
    cells = sorted((c for c in state if c.seasonality == s), key=lambda c: c.ref_date)
    periods = [native_period("jolts", c.ref_date) for c in cells]
    beyond = [p for p in periods if p > t_max or (s == "U" and p not in reach)]
    if beyond:
        shown = ", ".join(label("jolts", p) for p in beyond)
        reasons.append(f"{NAMES[s]}: state changes beyond national's reach, at {shown}")
    parts = []
    for cell, period in zip(cells, periods, strict=True):
        counts = [count(cell.first_prints, "first print")] if cell.first_prints else []
        counts += [count(cell.revisions, "revision")] if cell.revisions else []
        parts.append(f"{label('jolts', period)} ({', '.join(counts)})")
    changed[s] = ", ".join(parts) or "none"
rule = "interim" if reasons else "national"
day = f"{event.knowledge_time.astimezone(ZoneInfo('America/New_York')):%Y-%m-%d}"


def shown(family, s):
    period = newest.get((family, s))
    return "none" if period is None else label("jolts", period)


record = (
    f"at the {day} release, whose declared `t_max` is {label('jolts', t_max)}, the national rows' "
    f"newest period is {shown('national', 'S')} (SA) and {shown('national', 'U')} (NSA), and the "
    f"state rows' {shown('state', 'S')} (SA) and {shown('state', 'U')} (NSA). The state periods "
    f"it changed: SA {changed['S']}; NSA {changed['U']}"
)
print(f"V11 record: {record}.")
print(f"rule: {rule}" + ("" if not reasons else " (" + "; ".join(reasons) + ")"))
jolts = check("jolts", event)
ces_event = first_routine("ces", None)
if ces_event is None:
    print("ces: no routine event: C11's CES half goes to S2.2c (Handoff)")
ces = None if ces_event is None else check("ces", ces_event)
OUT.write_text(
    json.dumps(
        {"record": record, "rule": rule, "reasons": reasons, "jolts": jolts, "ces": ces}, indent=1
    )
)
print(f"wrote {OUT}")
EOF
```

It reads only the clone. Expected, in this form:

```text
V11 record: at the 2026-09-29 release, whose declared `t_max` is 2026 M08, the national rows' newest period is <period> (SA) and <period> (NSA), and the state rows' <period> (SA) and <period> (NSA). The state periods it changed: SA <periods>; NSA <periods>.
rule: <rule>
jolts: routine event at 2026-09-29 14:00 UTC, declared 2026 M08 (2026-08-31); <n> cells observed outside the expected footprint
ces: routine event at 2026-10-02 12:30 UTC, declared 2026 M09 (2026-09-12); <n> cells observed outside the expected footprint
wrote data/s2.3/probe/v11.json
```

- `<rule>` is `national`, or `interim (<reasons>)`, one reason per failed condition;
- each `jolts:` and `ces:` line is followed by one `  outside: <cell>: <n> revisions` line per
  cell outside its footprint;
- when Step 1 found CES not yet captured, the `ces:` line is `ces: no routine event: C11's CES
  half goes to S2.2c (Handoff)`.

Planning's stand-ins gave national 2026 M08 in both seasonalities, state 2025 M12 in both, `SA
none; NSA 2025 M12 (1 revision)`, `rule: interim` (each seasonality's state newest period is not
national's), and 0 cells outside either footprint.

A `STOP: no routine JOLTS event` exit, a JOLTS event that is not `routine`, or a declared `t_max`
other than 2026 M08 is a STOP (checkpoint). Cells outside a footprint are not a STOP: each reach
is a lower bound (C11), and the record keeps them. The real JOLTS file of 2026-09-23 held state
rows through 2025 M12 against national's 2026 M07, so the interim rule stands unless the
2026-09-29 file closes that gap.

> Record (2026-12-14): the probe's output, whole:
> ```text
> V11 record: at the 2026-09-29 release, whose declared `t_max` is 2026 M08, the national rows' newest period is 2026 M08 (SA) and 2026 M08 (NSA), and the state rows' 2025 M12 (SA) and 2025 M12 (NSA). The state periods it changed: SA none; NSA none.
> rule: interim (SA: the state rows' newest period, 2025 M12, is not national's; NSA: the state rows' newest period, 2025 M12, is not national's)
> jolts: routine event at 2026-09-29 14:00 UTC, declared 2026 M08 (2026-08-31); 0 cells observed outside the expected footprint
> ces: routine event at 2026-10-02 12:30 UTC, declared 2026 M09 (2026-09-12); 0 cells observed outside the expected footprint
> wrote data/s2.3/probe/v11.json
> ```
> JOLTS classified `routine` at 2026 M08, so no STOP; the interim rule stands.

- [x] **Step 7: Set the state rule the probe found (C10)**

`JOLTS_STATE_RULE` is `native/footprint.py`'s module default; no test pins it, and the suite
passes under either rule (checked at planning). Make the one edit that matches Step 6's `rule:`
line.

Under the interim rule, in `packages/bls-stats/src/bls_stats/native/footprint.py` replace:

```python
JOLTS_STATE_RULE: str = "interim"
"""The JOLTS state family's rule, which V11's probe sets (C10): the interim rule until it does."""
```

with:

```python
JOLTS_STATE_RULE: str = "interim"
"""The JOLTS state family's rule, which V11's probe set (C10; its record is the BLS spec's V11):
Req 13's interim rule."""
```

Under the national rule, in `packages/bls-stats/src/bls_stats/native/footprint.py` replace the same
two lines with:

```python
JOLTS_STATE_RULE: str = "national"
"""The JOLTS state family's rule, which V11's probe set (C10; its record is the BLS spec's V11):
national's routine stages and SA tolerance."""
```

and, under the national rule only, in the vintage-model doc page replace:

```markdown
it, and the terminal stage beyond the reach — CES 2, JOLTS 1 (its state family 0, under the
interim rule), BED 0, and QCEW's by quarter, from Q1's 4 to Q4's 1. Its `benchmark` counts the
program's `benchmark` events, up to its own, whose footprint marks its cell `window`. The count
starts at `T₀`, so every seed row's `benchmark` is 0. An `archive` row carries what its source
gives, and null otherwise, until stage S2.3b.
```

with:

```markdown
it, and the terminal stage beyond the reach — CES 2, JOLTS 1, BED 0, and QCEW's by quarter, from
Q1's 4 to Q4's 1. Its `benchmark` counts the program's `benchmark` events, up to its own, whose
footprint marks its cell `window`. The count starts at `T₀`, so every seed row's `benchmark` is 0.
An `archive` row carries what its source gives, and null otherwise, until stage S2.3b.
```

Then stage the edit and run the producer gate (Conventions):

```bash
P=packages/bls-stats/src/bls_stats
git add $P/native/footprint.py
git add <the-vintage-model-doc-page>
```

Expected: `808 passed, 7 deselected`, the same count under either rule, and the gate's
other lines. Under the interim rule the second `git add` stages nothing.

> Record (2026-12-14): rule `interim`; `JOLTS_STATE_RULE` stays `"interim"`, with its docstring edited. Producer gate: `834 passed, 4 skipped, 7 deselected`, ruff clean.
> Deviation (2026-12-14): the plan's `808`/`838` counts predate the removal of the model package and the re-baseline. The 4 skips are the `real_store` tests, which self-skip because `.env` sets no `NFP_STORE_URI`. `black` is not in the workspace, so `ruff format --check` ran instead and passed.

- [x] **Step 8: Re-read the real root**

Run the real-root guard (Conventions). Expected: its line, with `<n>` ≥ 93 and the runner at
`b50a254`. The runner at `b50a254` writes no table S2.3's code writes, so the check holds across
the cycles it ran meanwhile. Anything else is a STOP.

> Record (2026-12-14): `real root untouched by S2.3: 128 vintages, all pending, no event ids, no parse errors; runner at b50a254`.

- [x] **Step 9: Apply A0, A2, A5 and A6, A5 with the probe's record**

Produce the four amendments with this script, which reads Step 6's `v11.json`:

```bash
D=$(date +%F) PROBE=data/s2.3/probe/v11.json uv run --offline python - <<'EOF'
"""A0, A2, A5 and A6 of specs/completed/bls-stats-merge-s2.3.md, verbatim at their places (plan 30, Task 11).

Each text is the stage spec's, with `YYYY-MM-DD` read as D, the day it runs, and `NN` as 30. A text
goes after its anchor, the named place's last line, which must occur exactly once: as its own
paragraph, or, in a list (A5 in V11's item, A6 in Stage 6's open questions), as one line with the
list's indent. A5 takes C10's record from PROBE, the probe's JSON.
"""

import json
import os
import re
from pathlib import Path

D = os.environ["D"]
S, R = "specs/bls-stats-spec.md", "specs/bls-stats-spec-roadmap.md"
TEXTS = {
    "A0": """**Updated YYYY-MM-DD by merge stage S2.3** (plan NN): Stage 6 over observed and seed events:
Req 10 (the declared `t_max_*`, the kinds and the three footprint columns), Req 13 (`footprint`,
`prints_of` and the counters), Req 15 (the rules' conditions, and the way out of the Req 13
blocks), Req 16 (the breaker's denominator), Req 28 (the duality property) and V11 (the state
family's routine half). Answered: Stage 6's five open questions.""",
    "A2": """*Amended YYYY-MM-DD by merge stage S2.3 (plan NN), answering Stage 6's five open questions
(owner):*
- `footprint` stages, per (geography family, seasonality, period), a `revision` counted back from
  `t_max`, and a `window` flag on an annual event's cells beyond the routine reach.
  - The terminal revision is the last routine stage: CES 2, JOLTS 1, BED 0, and QCEW per
    quarter (Q1 4, Q2 3, Q3 2, Q4 1). An annual event's window cells take it.
  - JOLTS's older SA cells, which concurrent adjustment may move, are tolerated but not staged.
- QCEW's fifth print is (`revision` 4, `benchmark` 0). QCEW has no annual event, and "final" is
  the terminal revision (invariant 16). BED's Q1 event is a `benchmark`.
- Counters apply the same way to seed and `out_of_cycle` rows.
  - A row takes its cell's stage in the routine footprint at its event's `t_max_*`: the terminal
    revision beyond the reach, and 0 beyond `t_max_*`.
  - `benchmark` counts, per (period, seasonality), the program's `routine` benchmark events up to
    the row's whose `expected_footprint` marks the cell `window`. A seed row is 0, and the count
    starts at `T₀`. P1's program-wide count on archive rows is stage S2.3b's.
- `prints_of(program, family, seasonality, period)` is `footprint`'s structural inverse, computed
  by its own arithmetic. The duality property is an exhaustive sweep over 2015–2030.
  `prints_as_of` is stage S2.3b's.
- The JOLTS state family follows V11 (its routine half, recorded YYYY-MM-DD). It declares no
  annual event until a post-`T₀` M01 release is observed.
- `registry.RevisionProfile` and `releases/profiles.py` are retired. The reaches are authored in
  `bls_stats.native.footprint`.""",
    "A5": """*Routine half recorded YYYY-MM-DD by merge stage S2.3 (plan NN):* ‹the probe's record: the state
and national newest periods, and the state periods that changed, per seasonality›. The state
family ‹takes national's routine stages and SA tolerance | keeps the interim rule›. The annual
half waits for the first post-`T₀` M01 release.""",
    "A6": """- *Answered YYYY-MM-DD by merge stage S2.3 (plan NN): all five, in `specs/bls-stats-spec.md`
  Req 13 (QCEW's fifth print, the seed's counters and where the count starts, `prints_of`, the
  final label) and Req 16 (the denominator).*""",
}
# (file, anchor, text, indent): indent None puts the text in its own paragraph after the anchor.
INSERTS = (
    (
        S,
        "discharged (the revisions CSV's grain, attribution and dates); Req 25's "
        "single-column eras given\ntheir meaning.\n",
        "A0",
        None,
    ),
    (
        S,
        "and a QCEW correction never rewrites BED rows. Each program changes only on its own "
        "release.\n",
        "A2",
        None,
    ),
    (S, "      classification replace the `t_max` lower bound. Interim: warn.\n", "A5", "      "),
    (R, "  - The breaker's denominator (Req 16; blocks V13).\n", "A6", "  - "),
)
# A5 takes C10's record, which Step 6 wrote, where the stage spec shows ‹…›.
PROBE = json.loads(Path(os.environ["PROBE"]).read_text())
RULES = {
    "national": "takes national's routine stages and SA tolerance",
    "interim": "keeps the interim rule",
}
TEXTS["A5"] = re.sub(r"‹the probe's record:[^›]*›", lambda _: PROBE["record"], TEXTS["A5"])
TEXTS["A5"] = re.sub(r"‹takes national's[^›]*›", lambda _: RULES[PROBE["rule"]], TEXTS["A5"])
assert "‹" not in TEXTS["A5"], TEXTS["A5"]
files = {rel: Path(rel).read_text() for rel in {insert[0] for insert in INSERTS}}
for rel, anchor, key, indent in INSERTS:
    assert files[rel].count(anchor) == 1, (key, files[rel].count(anchor))
    text = TEXTS[key].replace("YYYY-MM-DD", D).replace("plan NN", "plan 30")
    if indent is None:  # its own paragraph, after the place's last line
        after = files[rel].split(anchor, 1)[1]
        insert = "\n" + text + "\n" + ("" if after.startswith("\n") else "\n")
    else:  # one line in the list the anchor ends, as the items there are
        lines = (line.strip() for line in text.removeprefix("- ").split("\n"))
        insert = indent + " ".join(lines) + "\n"
    files[rel] = files[rel].replace(anchor, anchor + insert)
for rel, text in files.items():
    Path(rel).write_text(text)
print(f"applied A0, A2, A5, A6 dated {D}")
EOF
git diff --stat specs/bls-stats-spec.md specs/bls-stats-spec-roadmap.md
```

Expected: `applied A0, A2, A5, A6 dated <D>`, then `2 files changed, 31 insertions(+)`. A0 and A2
are their own paragraphs in `specs/bls-stats-spec.md`; A5 is one line in V11's checklist item,
with the probe's record and the rule in place of the stage spec's `‹…›`; A6 is one item of
Stage 6's open questions in `specs/bls-stats-spec-roadmap.md` (owner default 13). An anchor that
does not occur exactly once fails the script's assert before it writes: STOP and tell the owner.

> Deviation (2026-09-28, before Task 11 ran): A0's anchor was S2.2b's `**Updated 2026-09-25**`
> paragraph, then the spec header's last note. S2.4 (plan 31, `c59880e`) added its own
> `**Updated 2026-09-27**` paragraph after it, so as planned A0 would have landed between the two,
> out of date order, against the S2.3 spec's "after any existing notes there". The anchor is now
> S2.4's paragraph's last two lines, which occur exactly once; `2 files changed, 31 insertions(+)`
> is unchanged.

- [x] **Step 10: Write the records**

Write the records into this plan, as `> Record (<D>): …` lines under the steps they belong to:
- Step 1's five lines;
- Step 2's counts, and Step 3's `store_uri` line;
- Steps 4 and 5: each record and output line;
- Step 6: its output, whole;
- Step 7: the rule set, and the gate's count;
- Step 8: the guard's line.

The clone stays in place for the owner to remove.

- [x] **Step 11: Commit**

```bash
git add specs/bls-stats-spec.md specs/bls-stats-spec-roadmap.md specs/plans/completed/30-bls-stats-merge-s2.3.md
git diff --cached --name-status
git commit -m "Record V11's probe and C11's check, set the JOLTS state rule, apply A0, A2, A5 and A6 (plan 30, Task 11)"
```

Expected: `M` lines for the two specs, this plan and `footprint.py`, and under the national rule
`vintage-model.md`.

---

### Task 12: The final gate and the whole-branch review

This task checks the stage spec's Exit, items 1–8; item 9 is Completion's.

> Record (2026-09-26, 11:49–11:58 EDT), run early at `fced34b`, before Task 11, on the owner's
> instruction (a Deviation for Completion): Step 1, interrogate `PASSED` at 100% and mkdocs built;
> Step 3, every grep as expected, the `-P` control at 97, no import cycle, ruff `All checks
> passed!`; Step 4, `23 passed`; Step 2, `1704 passed, 1 skipped, 29 deselected`, `REGRESSIONS: 0`,
> `NEW FAILURES: 0`, `legacy real_store: baseline passed 55; now passed 56`, and the guard's line
> at 93 vintages (junit `data/s2.3/after-task-final-pre11.xml`, so the post-Task-11 run still
> writes `after-task-final.xml`). Step 5's review ran over `2274f1f..fced34b`. After Task 11,
> Steps 1–4 run again, then Step 6.

> Record (2026-09-26, fixes committed 12:22–12:35 EDT), Step 5's triage. The review found no
> Critical, two Important and eight Minor findings. Each was checked against the code, and the
> reviewer's two scratch probes were re-run under the root conftest. Five fixes, each its own
> commit and producer gate (`808`, `808`, `808`, `809`, `809 passed, 7 deselected`, each with the
> guard's line):
> - `c480d6c`, Minor 8: the crash test patches `append_log` in a `monkeypatch.context()`. Its
>   `undo()` also undid the root conftest's isolation, which shares the test's `monkeypatch`.
> - `fe9df27`, Minor 3: `_state_cells` passes its `state_rule`, and the test states
>   `state_rule="interim"`. Under a temporary `JOLTS_STATE_RULE = "national"`, the test failed
>   without the fix, and the producer suite passed with it (`808`).
> - `546b42a`, Minor 10: the duality sweep counts its cells. A mutant staging each `t_max` cell
>   twice passed the set comparison, and fails 6 of 6 counted.
> - `ec3b25a`, Important 2: a new test commits 2021 history out of cycle before January 2027's
>   benchmark. Under `mass_change = -1` the breaker records `0 revisions over 149 live cells`, and
>   nothing without the history. From here the producer suite is `809`, and Step 2 expects
>   `1705 passed` (a Deviation).
> - `3f4e747`, Minor 6: `vintage-model.md`'s wording of the state cells, the SA tolerance and
>   `revision=1`.
>
> Rejected, for the owner to overrule:
> - Minor 4: filtering N3's clocks to those at or before the event's is a no-op, since membership
>   already requires equality.
> - Minor 5: (b) reads the diff's `t_max`, as C7 says, and state rows never lead national's.
> - Minor 3's `commit` half: no caller passes `commit` a rule, and the driver takes the default on
>   both sides.
>
> Held for the owner (STOP): Important 1, Minor 7, Minor 9, the six earlier `monkeypatch.undo()`
> sites, and `test_native_counters.py`, which the reviewer could not read. The reviewer read the
> real root once, read-only (`pl.read_delta` of `ledger/fetch_log` and `ledger/file_vintage`),
> against its dispatch; the guard's line after it was unchanged. Steps 1, 3 and 4 re-ran after the
> five fixes: interrogate `PASSED` at 100%, mkdocs built, every grep as expected (the control at
> 97), no cycle, ruff `All checks passed!`, `23 passed`. Step 2 re-ran (12:36–12:40 EDT):
> `1705 passed, 1 skipped, 29 deselected`, `REGRESSIONS: 0`, `NEW FAILURES: 0`,
> `legacy real_store: baseline passed 55; now passed 56`, and the guard's line (junit
> `data/s2.3/after-task-final-pre11-r1.xml`).

> Record (2026-09-26, 12:45–13:05 EDT), the owner's answers at Step 5's STOP, and what they
> landed.
> - **Important 1**: the owner first chose "record the findings before `put_event`". That rewrote
>   Req 11's normative commit order (`specs/bls-stats-spec.md` l.1061, S2.2's A3: the findings
>   after N6) and failed S2.2's `test_a_commit_writes_in_its_order` in 4 of 6 cases, which the
>   question had not said. Re-asked, the owner chose to key the first data vintage on `sequence`.
>   `56c8592`: `classify._first` is "no data vintage bound to the event has an earlier
>   `sequence`", read from `ledger/file_vintage`, which the routine writes before any commit;
>   `commit` is unchanged. Two tests: a crash after `put_event` keeps `routine_cardinality` (it
>   fails under the old definition), and QCEW's by-size file raises no first-vintage warn (it fails
>   when every vintage is first). Option A's discarded edits are `data/s2.3/important1-option-a.diff`.
> - **Minor 7 and Minor 9**: at Completion, a dated per-seasonality line under A3 in
>   `specs/bls-stats-spec.md`, and a line in the Handoff on QCEW's fallback when its release has
>   no `ref_date` (the first vintage's newest period, so the order of QCEW's two files).
> - **The six earlier `monkeypatch.undo()` sites** (`test_native_commands.py` ×2,
>   `test_native_commit.py` ×3, `test_native_n6.py` ×1): a deferred item at Completion. None is a
>   live breach: every later call passes a tmp root, and the CLI tests re-point `NFP_STORE_URI`
>   first. Its fix: the isolation fixture patches through its own `MonkeyPatch`.
> - **`test_native_counters.py`**: reviewed by a new Opus reviewer, with no read denied: no
>   Critical, one Important, four Minor. Fixed:
>   - `cfc354d`, Important: the declared event replaces its undeclared stored copy. A counters
>     mutant letting the stored copy win passed every counters and classify test, and would have
>     written `benchmark` 0 on a benchmark's window cells; the new test fails under it.
>   - `e2e90e8`, Minor 1: QCEW's Q1 2027 example checks Q3, Q2 and Q1 2025 at their terminal
>     clamps too. A mutant raising Q1–Q3's terminal passed before, and fails now.
>   - `f6ebcfc`, Minor 4: `counters` passes the state rule to QCEW's per-quarter `terminal`, so an
>     unknown rule raises there too (red first, on `qcew` only).
>
>   Declined, the owner may overrule: Minor 2, since the JOLTS production pairing takes the family
>   match `test_jolts_counts_each_family_by_its_own_rule` pins; and Minor 3, since rows newer than
>   `t_max` take the same lower clip for every program.
> - The producer gates: `811`, `812`, `812`, `815 passed, 7 deselected`, each with the guard's
>   line. Steps 1, 3 and 4 re-ran after `f6ebcfc`: interrogate `PASSED` at 100%, mkdocs built,
>   every grep as expected (the control at 97), no cycle, ruff clean, `23 passed`. Step 2 re-ran
>   (13:01–13:05 EDT): `1711 passed, 1 skipped, 29 deselected`, `REGRESSIONS: 0`,
>   `NEW FAILURES: 0`, `legacy real_store: baseline passed 55; now passed 56`, and the guard's
>   line (junit `data/s2.3/after-task-final-pre11-r2.xml`). After Task 11, Steps 1–4 expect
>   `1711` and `815` unless Task 11 changes a test (a Deviation from the plan's `1704` and `808`).
>   Under a temporary `JOLTS_STATE_RULE = "national"` at `f6ebcfc`, the producer suite gave
>   `815 passed, 7 deselected`, so it still passes under either rule; the default was restored.

**Files:** none, unless review fixes land. Each fix gets its own commit and re-runs its task's
gate.

**Interfaces:**
- Consumes: Tasks 1–11.
- Produces: `data/s2.3/after-task-final.xml`, and a resolved review.

> Record (2026-12-14), after Task 11, on the worktree: Step 1, interrogate `PASSED` at 100% (mkdocs gone). Step 2, `1599 passed, 69 skipped, 29 deselected` (the skips are the bridge and golden tests, whose export is lost), and `scripts/check.py code`: `outcomes compare pass ... differing=0`, `golden compare pass`, `code pass no step failed`. Step 3, every grep as expected (the control at 101), no cycle, ruff clean. Step 4, `23 passed`. Step 5 ran on 2026-09-26. Step 6, the runner at `b50a254`, the guard's line at 128 vintages, A0–A6 at `specs/bls-stats-spec.md:6` and `specs/bls-stats-spec-roadmap.md:1`, the probe's clone present, tree clean. The kit and the doc-page checks are gone (Deviation 4).

- [x] **Step 1: Run the docs gate**

Run the docs gate (Conventions). Expected: interrogate `PASSED` at 100%; mkdocs `Documentation
built in …` (Exit 1).

- [x] **Step 2: Run the full gate**

Run the full gate (Conventions) with `<N>` = `final`.

Expected: `1704 passed, 1 skipped, 29 deselected`, then `REGRESSIONS: 0`, `NEW FAILURES: 0`,
`legacy real_store: baseline passed 55; now passed 56`, and the guard's line (Exits 1, 5 and 8).

Against Task 0's `1633 passed, 1 skipped, 29 deselected`, the producer suite gains 71 tests
(`737` to `808` in its default run); V2's two cases run in both. The gate takes about 190 s.
`compare_junit` counts the seven baseline tests Task 8 retires as allowed removals, through the
lines Task 8 added to V1's kit; without them it reports those seven as regressions.

If V2 fails, STOP, as at Task 9 Step 3.

- [x] **Step 3: Check the boundaries and lint**

```bash
P=packages/bls-stats/src/bls_stats
git grep -nP "^\s*(from|import) nfp_" -- packages/bls-stats
git grep -nP "\b(RevisionProfile|benchmark_rule|routine_slots|benchmark_window_years|routine_rule|newest_t_max)\b|releases\.profiles" -- packages/bls-stats/src scripts docs
git grep -nP "^\s*from bls_stats\.(native\.(classify|bind)|capture\.calendar)\b" -- $P/native/commit.py $P/native/counters.py $P/native/diff.py $P/native/events.py $P/native/footprint.py $P/findings/rules.py
git grep -nP "^\s*(from|import) bls_stats" -- $P/native/footprint.py
git grep -lP "^\s*(from|import) bls_stats" -- packages/bls-stats | wc -l
uv run --offline python -c "import bls_stats.cli, bls_stats.capture.calendar, bls_stats.releases.feeds, bls_stats.native.driver"
uv run --offline ruff check .
```

Expected:
- the first prints nothing: no `nfp_*` import (M1);
- the second prints nothing: nothing names a retired name (C13; Exit 6);
- the third prints nothing: nothing on `commit`'s chain imports `classify`, `bind` or
  `capture.calendar`, which imports `native.commit` (Architecture);
- the fourth prints two lines, `footprint.py`'s imports of `bls_stats.core.periods` and
  `bls_stats.registry`, its only ones, so `native.events` and `releases.feeds` import it without a
  cycle;
- the fifth, a positive control for `-P`, prints a count above 90 (97 at planning). On this Mac
  `git grep -E` mishandles `\s` and `\b`, so a pattern that matched nothing would otherwise pass
  silently;
- the import prints nothing: no cycle;
- ruff prints `All checks passed!`.

- [x] **Step 4: Run the Exit's fixture checks by name**

```bash
P=packages/bls-stats/src/bls_stats
uv run --offline python -m pytest -q --no-cov -p no:cacheprovider \
  "$P/tests/native/test_native_footprint.py::test_footprint_and_prints_of_are_dual_over_2015_to_2030" \
  "$P/tests/native/test_native_classify.py::test_a_ces_benchmark_shaped_revision_at_m03_blocks_and_a_correction_does_not" \
  "$P/tests/native/test_native_classify.py::test_a_bed_q3_release_revising_every_sa_series_history_blocks" \
  "$P/tests/native/test_native_classify.py::test_jolts_counts_only_nsa_cells_toward_a_benchmark_shape" \
  "$P/tests/native/test_native_classify.py::test_qcew_final_label_blocks_a_quarter_final_before_its_print_count" \
  "$P/tests/native/test_native_classify.py::test_footprint_divergence_warns_on_a_revision_outside_the_footprint" \
  "$P/tests/native/test_native_classify.py::test_the_breaker_warns_on_a_precision_change_and_not_on_a_release" \
  "$P/tests/native/test_native_classify.py::test_an_event_that_breaks_n2_or_n3_blocks_its_vintage" \
  "$P/tests/native/test_native_classify.py::test_an_announcement_bypasses_declaring_and_the_rules" \
  "$P/tests/native/test_native_classify.py::test_a_resolved_req_13_block_reparses_to_parsed_as_classified" \
  "$P/tests/native/test_native_classify.py::test_a_resolved_n2_still_blocks" \
  2>&1 | tail -1
```

Expected: `23 passed`. They cover the Exit's second and third items:
- "the duality sweep passes": the first;
- "a benchmark-shaped change outside M01 (CES, JOLTS national) or Q1 (BED) blocks": the second to
  fourth;
- "a QCEW quarter written final before its print count blocks": the fifth;
- "a footprint divergence writes a warn" and "an injected mass revision trips the breaker at
  warn": the sixth and seventh;
- "N2's and N3's fixture events write their findings, and an announcement bypasses `classify`,
  `footprint` and the breaker (P8)": the eighth and ninth;
- "A resolved Req 13 block re-parses to `parsed`, and a resolved N2 does not": the last two.

The other items are checked elsewhere: item 4 by Task 11's records; item 5 by V2 at Task 9 Step 3
and in Step 2's full gate; items 6 and 7 by Step 3's second `git grep`, Task 10 Step 4 and Step 6
below; item 8 by the guard at every gate.

- [x] **Step 5: The whole-branch review**

Dispatch the final whole-branch reviewer (`code-reviewer`, Opus) with:
- this plan;
- the stage spec `specs/completed/bls-stats-merge-s2.3.md`;
- `git diff main...HEAD`.

Triage each finding with receiving-code-review: fix, defer or reject, checking each against the
code before acting on it. A finding that needs a decision is a STOP (checkpoint). Each fix is its
own commit, followed by its task's gate, then this task's Steps 1–4 again: the full gate re-runs
after any fix.

- [x] **Step 6: Confirm the real root, the runner, the kit, the amendments and the tree**

```bash
git -C <runner-dir> log --oneline -1
wc -l < data/s0-baseline/allowed_removals.txt
git grep -c "plan 30" -- specs/bls-stats-spec.md specs/bls-stats-spec-roadmap.md
grep -c "and not before \`kt_prev(A)\`" <the-vintage-model-doc-page>
ls data/s2.3/probe/store
git status --short
```

Then run the real-root guard.

Expected:
- the runner is at `b50a254` (Exit 8);
- `84`, V1's kit (Exit 6);
- `specs/bls-stats-spec-roadmap.md:1` and `specs/bls-stats-spec.md:6`: A0–A6 applied (Exit 7);
- `1`: M4's Done-when (Exit 6);
- `ledger`, `raw` and `store`: the probe's clone, left for the owner;
- `git status --short` prints nothing, or only ` M specs/plans/completed/30-bls-stats-merge-s2.3.md`, this
  plan's own notes, which Completion commits;
- the guard's line.

---

## Completion

Run these after Task 12, in this order, on the branch.

> Record (2026-09-27): these run on `main`, since `s2.3-classify` merged early (Task 11 Step 1's
> records), and step 5's merge is done. Beside the Deviation notes, Completion adds Minor 7's
> dated line under A3 in `specs/bls-stats-spec.md`, Minor 9's line in the Handoff, and the
> deferred item for the six earlier `monkeypatch.undo()` sites (Task 12's records).

1. **The Plan Completion Protocol** (writing-plans):
   - **Gate.** Batch the questions for any stalled step or unfixed finding.
   - **Markup.**
     - Tick every step.
     - Add a `> Deviation (n):` note for each of Planned departures 1–4, and a `> Deviation:`
       note for any other deviation.
     - Add the status line under the title:
       `**Status: COMPLETE (<D>)** — executed via <skill>; deferred items in specs/deferred_items.md`,
       or, when nothing was deferred, `**Status: COMPLETE (<D>)** — executed via <skill>; nothing
       deferred`.
   - **`specs/deferred_items.md`.** Tick plan 29's M4 item, "Review Minor (plan 29 final review,
     M4): the vintage-model doc page's out-of-cycle join text omits…", with
     `- [x]`, and add this line under its existing notes:

     ```markdown
           → done in plan 30 (Task 10: the page's out-of-cycle paragraph states "and not before `kt_prev(A)`", the condition native.bind and A3 carry)
     ```

     `qcew_revision_magnitude`, plan 28's item, stays open: S2.3b owns it (the stage spec's Out of
     scope). Append a `## 30-bls-stats-merge-s2.3 — <D>` section only if Task 12 deferred a
     finding, each item in the Deferred-item schema.
   - **Stats.** Run
     `uv run --no-project --python 3.13 python <claude-config-dir>/skills/writing-plans/scripts/deferred_stats.py`
     and report its summary line. `<claude-config-dir>` is the Claude configuration folder under the
     owner's home directory.
     - If the backlog has 20 or more open items or any aged tail, bring the triage proposal:
       steps 1–4 of the rubric.
     - `/deferred` acts on the owner's selection.
2. **The roadmap.**
   - In `specs/bls-stats-merge-roadmap.md`, tick `- [x] Stage S2.3`.
   - Add these lines under its ROUTING line, with `<rule>` the state rule Task 11 set:

     ```markdown
           > Stage S2.3: COMPLETE (<D>) — implemented by plan 30 (specs/plans/completed/30-bls-stats-merge-s2.3.md). V11's probe is plan 30, Task 11, and the BLS spec's V11 (A5): the JOLTS state family takes the <rule> rule. Its Handoff section names what S2.2c, S2.3b and S6.1 consume: the seam's `classify`, the permanent counters S2.2c writes, and C11's CES half if Task 11 handed it over.
           > Next: resume the roadmap.
     ```

   - Re-validating the later stages is derive-roadmap's resume step, in a later session. It reads
     this plan's Handoff section.
3. **Commits.**
   - Record the completion first:

     ```bash
     git add specs/plans/completed/30-bls-stats-merge-s2.3.md specs/deferred_items.md specs/bls-stats-merge-roadmap.md
     git commit -m "Record stage S2.3's completion: plan markup, deferred items, roadmap tick (plan 30)"
     ```

   - Then retire the plan and the stage spec together (Exit 9):
     - Mark the spec complete at top: insert, above its `**Status: APPROVED (owner,
       2026-09-25).**` line,
       `**Status: COMPLETE (<D>)** — implemented by plan 30 (specs/plans/completed/30-bls-stats-merge-s2.3.md).`
       and a blank line.
     - Then move both, stage the spec's new lines, which `git mv` leaves unstaged, and commit:

       ```bash
       git mv specs/plans/completed/30-bls-stats-merge-s2.3.md specs/plans/completed/
       git mv specs/completed/bls-stats-merge-s2.3.md specs/completed/
       git add specs/completed/bls-stats-merge-s2.3.md
       git commit -m "chore(specs): retire plan 30"
       ```

       Expected: two renames, and `2 files changed, 2 insertions(+)`: the status line and its blank
       line.
   - Neither file has a relative link to re-point (checked at planning).
4. **Memory.** Nothing here writes the owner's memory. The next session's resume reads the
   roadmap.
5. **finishing-a-development-branch.**
   - OWNER CHECKPOINT: merge `s2.3-classify` into `main` locally, or open a pull request.
   - Push nothing without the owner's go-ahead.
   - S2.3 closes plan 29's M4. If the skill's aged-tail gate asks, the other items stay as the
     last acknowledgement records them.
   - The runner stays at `b50a254`: S2.2c moves it, after this stage. The probe's clone stays in
     `data/s2.3/probe/` for the owner to remove.

---

## Handoff to later stages

The stage spec's Handoff section stands. This plan adds what the build settled.
- **S2.2c** (the live procedure):
  - **The numbers to compare against** are Task 11's records: JOLTS's and CES's `backfill` and
    `reparse --pending` on the clone, each in its own process, and V2's through the seam (Task 9).
    At planning V2's daily re-diff peaked at 3.935 GiB for QCEW's 2025 file and 11.806 GiB for
    BED's full history, against S2.2b's 11.1–11.5 GiB for BED: the seam's reads cost a few hundred
    MiB, and BED's commit stays the budget's tightest point.
  - **Declaring is once.** `classify` declares each event at its first data vintage from the
    calendar as it then stands, and every later vintage and re-parse reuses the declaration. So
    S2.2c's first live `reparse` declares each pending event from the calendar the runner holds
    that day, and a later calendar change never moves a committed event's `t_max`.
  - **The state rule** is Task 11's, in `native.footprint.JOLTS_STATE_RULE`. The state counters
    S2.2c writes follow it and are permanent. V11's annual half, at the first post-`T₀` M01
    release, sets the state family's annual reach (the stage spec's Handoff).
  - **The way out** of Req 13's blocks is `findings resolve`, then `reparse --file-vintage`
    (the CLI doc page). N2 and N3 stay hard, so a vintage they block needs a code or data
    fix, not a resolve.
- **S2.3b:**
  - `native.footprint.footprint` and `prints_of` are pure, and `native.counters.counters(event,
    events)` builds the two expressions from an event's `t_max_*`, kinds and `expected_footprint`.
    An archive event gets its footprint and counters from them with no `classify` call; P1's
    program-wide `benchmark` among archive events is S2.3b's to add, apart from the per-period
    count here.
  - `commit_archive` is unchanged, and the breaker lives in `commit`, so an archive commit runs
    neither `classify`'s rules nor the breaker.
- **The roadmap's resume after S2.2b** held that `registry.RevisionProfile` had no reader outside
  its module. `releases.feeds.parse_feed` read it, through `spec.profile.benchmark_rule`, to set
  `Release.is_benchmark`; Task 8 re-pointed it at `footprint.annual_period` (Planned departure 1).
  derive-roadmap's next resume records the correction. Nothing in `src/` reads `is_benchmark` now.
- **QCEW without a `ref_date`** (Minor 9): when a QCEW release gives no `ref_date`, its declared `t_max` falls back to the first vintage's newest period, so the order of its two files decides it.
- **The imports** stay one way: `native.footprint` imports only `core.periods` and `registry`,
  since `native.events` and `releases.feeds` import it, and nothing on `native.commit`'s chain
  imports `classify`, `bind` or `capture.calendar`, which imports `native.commit`.
- **The thresholds.** `registry.ProgramSpec.benchmark_shape` and `mass_change` are 0.5 for every
  program until V13 calibrates them; the breaker warns, and V13 decides its promotion to a block.
- **The 2026-12-02 QCEW release** (the stage spec's Handoff): `qcew_final_label` counts a quarter's
  seed prints and the stored `routine` events whose `expected_footprint` holds it (owner default
  9). An `out_of_cycle` 12-02 is not counted, so the quarters the 2027 Q1 release (about 2027-09)
  writes final would each be a print short, and block.
