# nfp-nowcast roadmap

> For agentic workers: REQUIRED SKILL: derive-roadmap — resume via its
> reconcile step; route each unticked stage per its ROUTING line; never plan
> this document wholesale.

## Outcomes

Source: the owner's words, 2026-12-13. Background: specs/nfp-nowcast-methodology.md (the design), specs/nfp-nowcast-critique.md (a first-pass review of the design).

Choices made:

- The system is new. Nothing is built. The two background files are not a spec, and their text is not changed.
- The model source repository can be borrowed from, read-only. A borrowed part does not count as built: it enters through a stage like other work.
- Only CES and QCEW measure the latent state. Every other series is a covariate or a known input.
- Each stage's design session gives a written keep or reject, with a reason, for every review finding (F1 to F23) that touches its outcomes.
- The design session for O3 names at least one check that is scored against a published number with no model term in between. Candidates: a forecast of raw QCEW growth, and 12-month or third-month sums.
- A stage spec that departs from the design's observation layer gets an external critique before its plan.
- The GitHub repository is public. Nothing is pushed without the owner's yes.
- 2026-12-13: this repository is a uv monorepo. The data source repository (`bls-stats`, `nfp-download`, `nfp-ingest`, `nfp-lookups`, `nfp-vintages`) and the model source repository came in as snapshot imports, with no history, and with every reference to private data sources removed. Imported code is for possible use only: it is used only where it fits a stage spec, and it does not count as built.
- 2026-12-13: the data source repository's roadmap (`specs/bls-stats-merge-roadmap.md`) is merged here. Its unticked stages run in this file's order; that file keeps its gap analysis and ticked stages as the record. S4b is withdrawn (specs/bls-stats-drop-bed-sae.md). S5.3, S5.4 and S5.5 are dropped: S5.3 and S5.4 served the old model contract and the lost goldens, and S5.5 has no remaining consumer.
- 2026-12-13: the MkDocs site is removed (owner). Documentation is `README.md`, `ARCHITECTURE.md`, the `CLAUDE.md` files and `specs/`. Docstring coverage stays at 100% as a local `interrogate` check.

"First print" is the first published CES estimate of a month. "Design §" points into the methodology file.

| # | Outcome | Track | Rank | Cost (estimate; basis) |
|---|---|---|---|---|
| O1 | A predictive distribution of the first-print change in total private payrolls for the target month, on real CES and QCEW data (design §2.2, §5.1) | A | 2 | measured by Stage 1 |
| O2 | Distributions for the second and third prints of the same month, and for the revisions between prints (design §5.1) | B | 2 | small compute over O1 (same posterior); needs the history of CES prints by vintage |
| O3 | A distribution for latent private growth in QCEW terms (design §5.1, §5.2) | B | 1 | measured by Stage 2; same fit as O1 |
| O4 | Benchmark-universe truth and the expected benchmark drift of each month (design §5.2) | B | 4 | small compute; about one data point a year, so the owner's time on prior checks dominates |
| O5 | A predictive distribution of the government wedge: total minus private, first print (design §5.4) | A | 4 | low; the model has no latent path |
| O6 | A predictive distribution of the first-print change in total nonfarm payrolls (design §2) | A | 1 | low once O1 and O5 exist |
| O7 | Distributions for the ten supersectors and each rollup up to total private (design §5.3) | C | 1 | measured by Stage 9; the design budgets up to 4 times the O1 cost for each fit |
| O8 | A real-time backtest of the headline on archived CES vintages, against baselines and the consensus median, with the number of origins set from O1's measured cost (design §5.6) | A | 3 | origins × targets × the Stage 1 fit cost; a consensus archive may need a paid licence (review F13) |
| O9 | Keep, simplify or remove verdicts for the registered alternatives (design §5.1 to §5.6) | D | 1 | measured by Stage 8; about the O8 cost for each arm |
| O10 | A verdict on whether a faster sampler can replace the default (design §5.5) | D | 2 | high; the reference alone is 8 chains of 20,000 draws on two posteriors |
| O11 | Sector detail under the six supersectors that split (design §5.3) | C | 4 | above the O7 cost; state size grows from 10 to as many as 19 leaves |
| O12 | A real-time backtest of latent growth, as of each origin (approved 2026-12-13 as the point-in-time snapshots quality of track B) | B | 3 | about the O8 cost on the private model alone; archived QCEW vintages are thin (review F7) |
| O13 | A real-time backtest of the supersector nowcasts and the assembled private total (approved 2026-12-13 as the point-in-time snapshots quality of track C) | C | 3 | origins × the Stage 9 fit cost |
| O14 | Recovery checks on simulated data for the industry model (approved 2026-12-13 as the simulation validation suite quality of track C) | C | 2 | several Stage 9 fits on simulated data |

Tracks, in the owner's order: A, B, D, C.

- A — Headline nowcast (known progression): O1, O5, O6, O8. The ranks are by value. The build order is O1, O5, O6, O8, because O6 needs O1 and O5.
- B — Revisions and truth (research): O3, O2, O12, O4. Split from A because the headline answer stands without the later prints and the truth products.
- D — Design choices (research): O9, O10. Split because these ask which variant to run, not what the number is.
- C — Industry detail (research): O7, O14, O13, O11. Split from A because the total does not need it.

Approved by the owner, 2026-12-13: the stage partition, with the track C stage placed last, and O12 to O14 at the ranks shown.

Approved by the owner, 2026-12-13, at the roadmap merge: the merged stage order, S4b withdrawn, S5.3, S5.4 and S5.5 dropped, and the S3, S5.6 and S6.2 amendments for the lost legacy export.

## Stages

Order, merged 2026-12-13: the data source repository's stages that Stage 1 needs run first, in their own dependency order (S2.3 before S2.2c before S2.2d before S2.3b before S3; S4.1 before S4.2; S5.1 before S5.2). Stage 1 needs release-paired CES prints and QCEW through the producer, because the legacy store is lost. S5.6 follows the headline stages it does not block. S6.1 and S6.2 come before Stage 7's unattended runs. An S-stage entry keeps its data-source text; its terms (Stage n, M, P, V, R and plan numbers) resolve in specs/bls-stats-merge-roadmap.md, specs/bls-stats-merge.md and specs/bls-stats-spec-roadmap.md. The finished specs, findings and plans they cite (`specs/completed/…`, `specs/plans/completed/…`, "plan <id>, Handoff") were not imported: they live in the private data source repository at commit `b962b21`.

- [x] Stage S2.3: Classification and delta rules (Stage 6)
      Objective: Run Stage 6 over observed and seed events, with N2's and N3's findings raised in `classify`. Archive events' footprint and counters, `prints_as_of` and `qcew_revision_magnitude` are S2.3b's (Resolved at resume, 2026-09-25, at S2.3's scope check).
      Spec: Stage 6 (less `prints_as_of`); Req 10's N2 and N3 (their findings: S2.2b spec, C3 and Out of scope); P1 (Req 10 footprint columns; Req 13's counters on observed and seed rows); P8 (Req 13 and Req 16 exemptions); BLS F4 (Req 12's 14 GiB budget, as amended by plan 29); S1.1 findings §10; S1.3b spec, C1 and Out of scope (`releases/profiles.py`); S2.2 spec and plan 28, Handoff; S2.2b spec and plan 29, Handoff
      Gap closed: Stage 6's rows, less `prints_as_of`; Req 10's N2 and N3 findings; P1 and P8 in part; deferred: plan 29's M4
      Consumes: S2.2's change log and release-event table, and its two phases: `classify` reads the `VintageDiff` and passes kinds through `commit`'s `event` and counters through its `counters` (plan 28 and the S2.2 spec, Handoff); S2.2b's routine, `native.driver` (`backfill`, `reparse`, and the parse in `ingest` and `sweep`), whose one seam for `classify` is `_handle`, between `diff_vintage` and `commit`, and its calendar binding, which gives each vintage its primary kind and `geography_family` and leaves `secondary_kinds` empty (plan 29, Handoff; Resolved at resume, 2026-09-24, at S2.2's scope check); JOLTS's state series in its national vintages, and CES's monthly CPI-day `out_of_cycle` vintages (S2.2b spec, Findings and Handoff); `releases/profiles.py`, with no importer in `src/` since plan 29, and `registry.RevisionProfile` and `core.periods.shift`, which only it reads (Resolved at resume, 2026-09-24, after S1.3b, and 2026-09-25, after S2.2b); S2.1's findings ledger and classify's block effect (BLS Req 15, as amended by plan 27); the S2.2b spec's Rollout rule, which keeps every `bls-stats` writer off the real root until S2.2c (same resume)
      Produces: Stage 6's products less `prints_as_of`, with N2's and N3's findings; `footprint` and the counter rules, which S2.3b applies to archive events
      Exit: Stage 6's exit; N2's and N3's checks run in `classify`, and a fixture event that breaks either writes its finding; an `announcement` event bypasses `classify`, `footprint` and the breaker (P8); BLS V2 re-gated under Req 12's 14 GiB with `classify` and the counters in the commit, BED's full-history file included (BLS F4; plan 29, Handoff); `releases/profiles.py` is retired, and nothing imports it, with its deleted baseline tests appended to V1's kit (Conventions); plan 29's M4 Done-when
      ROUTING: brainstorming
      > Stage S2.3: COMPLETE (2026-12-14) — implemented by plan 30 (specs/plans/completed/30-bls-stats-merge-s2.3.md). V11's probe is plan 30, Task 11, and the BLS spec's V11 (A5): the JOLTS state family keeps the interim rule. Its Handoff section names what S2.2c, S2.3b and S6.1 consume: the seam's `classify`, the permanent counters S2.2c writes, and C11's CES half, which Task 11 ran.
      > Next: resume the roadmap.

- [x] Stage S2.2c: Native change-log store: the live seed commit, reparse and runner move (Stage 5)
      Objective: Run S2.2b's live procedure on the real root as one sequence after S2.3: the seed commit, `reparse` of the pending vintages, then the runner's move to the merge, whose daily cycle parses.
      Spec: S2.2b spec (its live procedure and Handoff); plan 29 (Handoff; Task 12's rehearsal record; Task 13's review fixes); S2.3 spec, Handoff; Stage 5 (Exit's `backfill` and `reparse` clauses); BLS Req 14 (Seed); BLS Rollout note → Between the capture stage and Req 11; BLS Req 26 (`findings ack|resolve` and `store maintain` from the runner, as amended by plans 27 and 29); BLS F4 (Req 12's 14 GiB budget, as amended by plan 29); Resolved at resume, 2026-09-25, at S2.2b's scope check and after S2.2b
      Gap closed: Stage 5's live exits; P1 and P2 in part (the seed on the real root); M11 in part (the producer cycle parses); deferred: the quick-fix review's `store maintain` schedule, plan 29's M1
      Consumes: S2.2b's commands, live procedure and rehearsal record, with the two behaviours plan 29's Task 13 settled: a `backfill` rerun reports a `failed` seed vintage and still finishes an interrupted seed, and `parse_pending` reports one program's exception without stopping the others (Resolved at resume, 2026-09-25, after S2.2b); S2.3's `classify`, footprint and counters in S2.2b's routine (`native.driver`), so the live rows and events carry them; the seed's 83 `pending` vintages and each program's `T₀`, as S2.2b's entry records them (plan 25, Task 11 Step 6), and every vintage captured since, still `pending`; `main` past the runner in `ingest`'s due-file skip, `store maintain`'s compaction, `findings list|ack|resolve` and the S2.2b and S2.3 code, all shipped by this stage's runner move (Resolved at resume, 2026-09-25, after S2.2); one writer on the real root, the live steps running outside the agent's slot or with it paused (Resolved at resume, 2026-09-23, after S1.3); the runner at `b50a254` until this stage's move, on the owner's go-ahead (Resolved at resume, 2026-09-24, after S1.3b)
      Produces: on the real root, the seed events and `T₀` per program, then the events of every vintage since, and `store/observation`, `store/current_state` and `store/series_catalog_vintage` with S2.3's counters; every pending vintage `parsed`, `failed` or `skipped`; the runner moved to the merge, its daily cycle parsing; `store maintain` scheduled from the runner, unless S2.2b's spec records why not
      Exit: `backfill` seeds each program from the first cycle's vintages with `T₀` per #12, and `reparse --program P --pending` parses the rest, the N6 check passing after each commit; the seed commit takes exactly the seed run's 83 vintages, binding all but the revisions CSV, which it marks `skipped` (P2), and each program's `T₀` equals plan 25's record; no `_calendar` vintage is left `pending` or writes a `store/` row (S1.3b spec, Handoff); the `real_store` tests that read `ledger/release_event` pass on the real root; `findings ack` and `findings resolve`, with their transitions, reach the runner with the move (S2.2b spec, C10; Resolved at resume, 2026-09-24, after S2.1); plan 29's M1 Done-when, met before the move; the quick-fix review's `store maintain` Done-when; the first scheduled cycle after the move checked against its log, and the check recorded, as L6's was
      ROUTING: writing-plans (S2.2b's spec designs the procedure and S2.3's supplies the counters, so S2.2c has no stage spec: its plan copies the stamp line into its header, as S0's did; Stage-spec stamp)
      > Stage S2.2c: COMPLETE (2026-12-15) — implemented by plan 32 (specs/plans/completed/32-bls-stats-merge-s2.2c.md). The rehearsal and the live runs are plan 32, Tasks 6 to 11. Its Handoff section names what every later stage, S3 and S6.2 consume: the promotion procedure, the dev store and the runner.
      > Next: resume the roadmap.

- [ ] Stage S2.2d: Program scope — drop BED
      Objective: Producer and consumer cover the same three programs, CES national, JOLTS and QCEW: BED leaves the producer, SAE leaves the consumer, JOLTS joins the consumer client.
      Spec: specs/bls-stats-drop-bed-sae.md (owner-approved 2026-12-13); plan 32, Handoff (Resolved at resume, 2026-12-15, after S2.2c)
      Gap closed: that spec's Goals; S4b withdrawn; deferred, folded in at the owner's request of 2026-12-15 (`specs/deferred_items.md`, section `32-bls-stats-merge-s2.2c`): the test of `promote_runner.sh run` off `main`, and the hardening of `paused()` (Resolved at resume, 2026-12-15, after S2.2c)
      Consumes: S2.2c's live root and runner, which is now `bf04cfd`, a detached checkout of this repository, so the spec's "pinned at `b50a254`" is stale; the promotion procedure of ADR 0002 and the dev store (`data/dev-store`, refreshed before any probe of a live capture); the permanent counters S2.2c wrote, whose revision bound reads `native.footprint.terminal` (plan 32, Handoff; Resolved at resume, 2026-12-15, after S2.2c)
      Produces: the spec's Part A and Part B; the runner promoted past this stage; the two folded quick fixes
      Exit: that spec's Verification, its last bullet read across the promotion this stage ends with (`pause`, the live steps, `move <merge>`, `doctor`, `resume`, then the first scheduled cycle checked against its log); the two tests of `run` off `main`, after `git switch -c other` and after `git checkout --detach`, expect `STOP: run the live steps from main`, with the baseline re-baselined; `paused()` no longer reads a `launchctl print` failure other than "could not find service" as "not loaded" (Resolved at resume, 2026-12-15, after S2.2c)
      ROUTING: writing-plans

- [ ] Stage S2.3b: Archive-event counters, `prints_as_of` and the QCEW revision-magnitude rule (Stage 6)
      Objective: Give S3's archive events Req 13's footprint and native counters with no `classify` call, add `prints_as_of` over committed release events, and implement `qcew_revision_magnitude` with bounds from the archived revisions CSV (Resolved at resume, 2026-09-25, at S2.3's scope check).
      Spec: Stage 6 (`prints_as_of`); P1 (Req 13's footprint and native counters for `archive` events); BLS Req 13 (`prints_as_of`); BLS Req 15 (`qcew_revision_magnitude`); BLS Req 17 and BLS V3's record (S2.4: the CSV's grain); S2.3 spec, Handoff; S2.2 spec and plan 28, Handoff
      Gap closed: Stage 6's `prints_as_of`; P1 in part (archive counters); deferred: plan 28's `qcew_revision_magnitude`
      Consumes: S2.3's `footprint` and counter rules, with P1 as S2.3's spec leaves it, applied to `archive` events whose kinds are `routine`, plus `benchmark` at M01 (P1); `commit_archive`, whose rows carry the `revision` and `benchmark` S3 fills (plan 28, Handoff); S2.4's V3 record of the revisions CSV's grain; the archived `qcew/qcew-revisions.csv` (Resolved at resume, 2026-09-25, after S2.2b); S2.2's `ledger/release_event` and reads; S2.1's findings ledger; the runner, which carries the magnitude rule only from its next move (Resolved at resume, 2026-09-25, at S2.3's scope check)
      Produces: the footprint and counters of an `archive` event, as the function S3 applies; `prints_as_of`; `qcew_revision_magnitude` in the daily parse, with its bounds' source recorded; the revisions-CSV reader that S3's Stage 11 work reuses
      Exit: on fixtures, an `archive` event gets an `expected_footprint` per seasonality and Req 13 counters with no `classify` call, and a CES archive event at M01 carries `benchmark` (P1); `prints_as_of` returns the structural print index at `D` from committed events, archive events included (Req 13); plan 28's `qcew_revision_magnitude` Done-when; the rule reaches the runner with its next move, S2.2c's or one after this stage's merge on the owner's go-ahead
      ROUTING: brainstorming

- [ ] Stage S3: Seed path
      Objective: `bls-stats seed` reconstructs pre-`T₀` CES and QCEW history as archive events, proven by the migrated gates against the legacy export and published ground truth.
      Spec: M8 (less the announcements source); P1 (Req 17); P2 (Req 15 exhaustiveness sentence, Req 17, Req 25, Req 26); P3 (Req 17); P11 (`seed`); Rollout note (old Stage 11); Appendix A migrate rows; S1.1 findings §3, §6, §10; S1.3b spec, Handoff; plan 27, Handoff; S2.2 spec and plan 28, Handoff; S2.2b spec, Handoff (its bullet on later revisions-CSV vintages); S2.3b spec, Handoff
      Gap closed: M8, P1, P2, P3 and M3 in part; P11 (`seed`); old row 17
      Consumes: S2.2's store, with its commit of `archive` events (P1, P2), whose `commit_archive` relies on M8's order: each key's `exact` rows before its first `retrospective` row, and every archive instant below `T₀` (plan 28, Handoff, I2); S2.2c's seed events and `T₀` on the real root (Resolved at resume, 2026-09-24, at S2.2's scope check, and 2026-09-25, at S2.2b's scope check); S2.3's footprint and counters, which S2.3b's function applies to its archive events for `commit_archive`, and S2.3b's revisions-CSV reader (Resolved at resume, 2026-09-25, at S2.3's scope check); Req 12's 14 GiB budget, which covers its one-time archive commits (BLS F4, as amended by plan 29; Resolved at resume, 2026-09-25, after S2.2b); the later revisions-CSV vintages, each `skipped` and bound to its QCEW event, which Stage 11's reconciliation selects by artifact (S2.2b spec, Handoff, where it names S4.2; same resume); S2.4's amended inputs table; S1.3's archive, with its blob encoding and one writer at a time (Resolved at resume, 2026-09-23, after S1.3); S1.3b's `calendar build`, which captures through Req 8 and which M8 extends; S1.3a's FRED and ALFRED clients, ALFRED keyed by BLS series ID and failing fast on a 429, so S3 paces its own volume (Resolved at resume, 2026-09-23, after S1.3a); S0's M12 export (the bridge and `store-prev`), with the history gate's S0 result against the latter as S3's reference (plan 21, Task 2 Deviation), read through the root `legacy_bridge` fixture, which errors, not skips, when the bridge is set but unreadable (Resolved at resume, 2026-09-25, after S2.2); S2.1's `open_vintage`, archived-fixture pattern and revisions-CSV guard effect (plan 27, Handoff; BLS Req 15, as amended by plan 27); the M12 export and `store-prev` are lost (specs/deferred_items.md, legacy-export-loss), so S3 reads no export (Resolved at resume, 2026-12-13, at the roadmap merge)
      Produces: archive events and `reconstructed` rows for every M8 source but announcements; `release_calendar` rows from the archived news-release calendar with embargo-line times; the seed report at a recorded path; the seven gates as `real_store` tests in `nfp-vintages` with the test-only adapter (both retired at S5.6)
      Exit: V5a, V6; Stage 11's CSV-guard and reconciliation exits; a second `bls-stats seed` run commits nothing (M8); the gates that compared against the lost legacy export (the history gate, and V5a's export half) compare against published ground truth only, ALFRED and BLS (Resolved at resume, 2026-12-13, at the roadmap merge)
      ROUTING: brainstorming

- [ ] Stage S4.1: CES-coded foundation, CES and JOLTS (Stage 7)
      Objective: Run Stage 7 with the merge's CES-coded contract and the preliminary benchmark announcement.
      Spec: Stage 7; P3 (Req 18, Req 23); P4; P5; P6; P7; P8 (parser and table); M8 (announcements source); M4 (producer reads); M13 (fixture-store writer); S1.1 findings §8; S1.3b spec, Handoff; plan 27, Handoff; S2.2 spec and plan 28, Handoff; S2.2b spec, Handoff
      Gap closed: Stage 7's rows; P4, P5, P7; P3, P6, P8, M4, M7, M8 and M13 in part
      Consumes: S3's seeded store, one writer at a time (Resolved at resume, 2026-09-23, after S1.3); S2.2's reads, `as_of`, `latest`, `prints` and `release_events`, each taking the root, and `store/series_catalog_vintage` (plan 28 and the S2.2 spec, Handoff); S2.2c's ledger on the real root, and S2.3's counters; S2.1's tags, the `bls_stats.reference` package and manifest it delivered early, and the derivation and mapping-build block effects (plan 27, Handoff; BLS Req 15 and 25, as amended by plan 27); S1.3b's `prebmk` calendar series and the swept `ces/prebmk.htm` vintages, the 2026-09-24 one bound to an observed `announcement` event at its own `first_observed_at`, while M8's archive path dates 2026's announcement at 2026-08-28, so S4.1 decides which event its rows take; `ces/` tables created with delta-rs's log cleanup off (A8) (S2.2b spec, Handoff)
      Produces: `ces/observation` with the P3–P7 columns, built by `ces derive --rebuild` over seeded and observed rows; live and archived `ledger/benchmark_announcement` rows; `ces_log`, strict `ces_as_of`, `release_events` and `benchmark_announcements`; the fixture-store writer, the producer half of the seam test
      Exit: Stage 7's exit; V5b's CES-national half; V7 against the seeded store and the fixture store, and again after `store maintain` on the fixture; the captured and archived announcements yield `ledger/benchmark_announcement` rows under `announcement` events (P8, M8)
      ROUTING: brainstorming

- [ ] Stage S4.2: CES-coded QCEW (Stage 8)
      Objective: Run Stage 8 over seeded and observed QCEW rows.
      Spec: Stage 8; P6 (QCEW from 2011 Q1); V5b (QCEW national); M7 (the scope-adjusted `00` and `05` constructions); plan 27, Handoff
      Gap closed: Stage 8's rows; P6 and M7 in part
      Consumes: S4.1's foundation and readers; S3's QCEW archive rows; S2.2c's native rows, by-size included, written through S2.2's store by S2.2b's commands; the `unknown_qcew_own_code` warn until BLS V8, and BLS V14's read of the archived by-size ZIPs (plan 27, Handoff; BLS Req 4, as amended by plan 27)
      Produces: `source = qcew` rows for national, state, division, region and Q1 size
      Exit: Stage 8's exit; V5b's QCEW-national half; V7 re-run with QCEW cells
      ROUTING: writing-plans

- [ ] Stage S5.1: Consumer reader, vocabulary and slots
      Objective: A consumer as-of operator over the producer's reads, in M7's vocabulary, emits NFP R6's slot arrays and the derived diagonal beside the legacy reader.
      Spec: M4; M7; M6 R6, R10; M13 (seam contract test); Appendix A (`vintage_store.py` read half, `panel.py`, `schemas.py`, `size_classes.py`)
      Gap closed: M6 R6, R10; M4, M7 and M13 in part
      Consumes: S4.1's tables, readers and fixture-store writer; S4.2's QCEW rows; the bridge still serving the model path
      Produces: the new reader and M7 panel schema; slot arrays with masks and state carry; the derived diagonal; the two-sided seam contract test
      Exit: V4, correction case included; the consumer's slot test (NFP Verification 6, 10); the fan-out test rewritten on `print_ordinal` and `benchmark_generation` (NFP Verification 7)
      ROUTING: brainstorming

- [ ] Stage S5.2: Growth, wedge and targets
      Objective: Basis-consistent growth, final and preliminary pins, and same-release targets on the new reader.
      Spec: M6 R4, R5, R13; V14; Appendix A (`first_print.py`, `wedge_data.py`)
      Gap closed: M6 R4, R5, R13
      Consumes: S5.1's reader and slots; S4.1's benchmark events and announcements
      Produces: growth observations carrying basis and splice flag; final and preliminary pin rows; per-ordinal targets paired by `release_event_id`
      Exit: NFP Verification 8 and 9 tests pass; V14
      ROUTING: writing-plans

- [ ] Stage 1: Private first-print nowcast
      Objective: Produce the first-print private payroll nowcast for one real target month, end to end.
      Outcomes: O1
      Track: A
      Consumes: S4.2's QCEW rows; S5.1's reader; S5.2's growth and same-release targets (Resolved at resume, 2026-12-13, at the roadmap merge).
      Produces: O1 draws for a real target month; a fitted private model on real CES and QCEW history; the stage 1 findings record with the result and the measured cost.
      Exit: O1 — a predictive distribution of the first-print private change for one real target month exists as a file, from published CES and QCEW data. The findings file records the wall time, the compute and the data volume of the real fit.
      Leaves out: point-in-time snapshots: Stage 6; pre-registration records: Stage 6; simulation validation suite: Stage 5; diagnostics gate: Stage 5; monthly scheduling: Stage 7.
      ROUTING: brainstorming


- [ ] Stage 2: Latent growth in QCEW terms
      Objective: Report latent private growth from the private model, with a check that a published number scores.
      Outcomes: O3
      Track: B
      Consumes: the fitted private model and the measured cost from Stage 1.
      Produces: O3 draws for real months; the result of the published-number check; the stage 2 findings record.
      Exit: O3 — a distribution of latent growth for real months exists as a file, and the findings file reports at least one check scored against a published number with no model term in between. The findings file records the measured cost of the real run.
      Leaves out: point-in-time snapshots: O12; pre-registration records: Stage 6; simulation validation suite: Stage 5; diagnostics gate: Stage 5; monthly scheduling: Stage 7.
      ROUTING: brainstorming


- [ ] Stage 3: Government wedge
      Objective: Produce the first-print government wedge nowcast for one real target month.
      Outcomes: O5
      Track: A
      Consumes: S5.2's same-release targets (Resolved at resume, 2026-12-13, at the roadmap merge).
      Produces: O5 draws for the Stage 1 target month; a fitted wedge model on real history.
      Exit: O5 — a predictive distribution of the wedge for one real target month exists as a file, from published first-print totals.
      Leaves out: point-in-time snapshots: Stage 6; pre-registration records: Stage 6; simulation validation suite: Stage 5; diagnostics gate: Stage 5; monthly scheduling: Stage 7.
      ROUTING: brainstorming


- [ ] Stage 4: Total nonfarm headline
      Objective: Combine the private and wedge draws into the total nonfarm first-print nowcast.
      Outcomes: O6
      Track: A
      Consumes: O1 draws (Stage 1); O5 draws (Stage 3).
      Produces: O6 draws for a real target month; the assembly step that later stages reuse.
      Exit: O6 — a predictive distribution of the first-print total nonfarm change for one real target month exists as a file, and private plus wedge equals the total in every draw.
      Leaves out: point-in-time snapshots: Stage 6; pre-registration records: Stage 6; simulation validation suite: Stage 5; diagnostics gate: Stage 5; monthly scheduling: Stage 7.
      ROUTING: brainstorming


- [ ] Stage 5: Validation hardening
      Objective: Add the simulation validation suite and the diagnostics gate to the private and wedge models.
      Outcomes: O1, O5, O6 (hardening; no new outcome)
      Track: A
      Consumes: the fitted models of Stages 1 and 3; the assembly step of Stage 4.
      Produces: a simulation validation suite; a diagnostics gate that every later fit passes through.
      Exit: O1, O5, O6 — the simulation validation suite passes on data simulated from each model, and the diagnostics gate accepts the real fits of Stages 1 and 3 and rejects a deliberately failing fit.
      Leaves out: point-in-time snapshots: Stage 6; pre-registration records: Stage 6; monthly scheduling: Stage 7.
      ROUTING: brainstorming


- [ ] Stage S5.6: Legacy retirement
      Objective: Re-point `nfp-vintages status` at the producer and delete the legacy path, `nfp-download` and the retired `nfp-lookups` tables.
      Spec: Rollout note (S5 row, deletions); M1; M3 (`status`, `--store`); M9 (consumer guards and mirror); M11; M12 (bridge); M15 (S5 part); M6 R15; Appendix A retire rows; plan 29, Handoff (what C15 left)
      Gap closed: M6 R15; M1, M3, M9, M11, M12 and M15 in part; plan 29's C15 leftovers (Resolved at resume, 2026-09-25, after S2.2b)
      Consumes: every other S5 exit met; S1.3a's FRED client, signature-compatible with the `nfp-download` copy it replaces (Resolved at resume, 2026-09-23, after S1.3a); V1's kit with every stage's recorded removals (Conventions above); the export `chmod a-w`, so any deletion needs `u+w` first (plan 21 owner default 2); "every other S5 exit met" means S5.1 and S5.2, since S5.3, S5.4 and S5.5 are dropped (Resolved at resume, 2026-12-13, at the roadmap merge)
      Produces: `status` over `ledger/release_event`, `ledger/finding` and `gaps`; the indicators importing the FRED client from `bls_stats`; `nfp-lookups` holding consumer reference data only; no legacy reader, `NFP_LEGACY_STORE_URI`, bridge, root `legacy_bridge` fixture, gates, adapter or `nfp-download`; none of plan 29's C15 leftovers (`core.http.download`, `core.periods.reference_periods` unless S2.3 retired it, and the as-built fixtures), with `core.config.storage_options` kept for `doctor`
      Exit: V10 re-run; `git grep` over the tracked files outside `specs/` finds none of the deleted modules, scripts or variable, nor plan 29's C15 leftovers; the dependency graph matches M1; NFP Verification 17; the suite passes with retired tests counted here (V1); `nfp-vintages snapshot` runs with `NFP_LEGACY_STORE_URI` unset (moved from the dropped S5.3); deletions of the bridge, gates and fixtures that the export loss already left empty are dropped (Resolved at resume, 2026-12-13, at the roadmap merge)
      ROUTING: writing-plans

- [ ] Stage 6: Headline backtest
      Objective: Score the headline in real time on archived CES vintages, against baselines and the consensus median.
      Outcomes: O8
      Track: A
      Consumes: the measured cost in the stage 1 findings record, which sets the number of origins; the assembly step (Stage 4); the diagnostics gate (Stage 5); S4.1's strict `ces_as_of` for the point-in-time snapshots (Resolved at resume, 2026-12-13, at the roadmap merge).
      Produces: point-in-time snapshots for each origin; pre-registration records; the backtest scores and draws by origin; the measured cost of the backtest.
      Exit: O8 — scores and calibration of the headline against each baseline are reported for the registered origins. Each fit uses a point-in-time snapshot that holds only data published by its origin. The pre-registration records are committed before any result.
      Leaves out: monthly scheduling: Stage 7.
      ROUTING: brainstorming


- [ ] Stage S6.1: Errata watching (Stage 10)
      Objective: Run Stage 10 with the merge's errata exemptions.
      Spec: Stage 10; P2 and P8 (Req 15 exemptions); S1.1 findings §2, §10; S1.3 spec, Handoff; S1.3b spec, Handoff; S2.2b spec, Handoff; BLS Req 26 (as amended by the S1.3b spec's A6)
      Gap closed: Stage 10's rows; P2 and P8 in part
      Consumes: S2.3's classification; S1.3's sweep, `file_vintage` with `artifact_class`, and per-request `fetch_log` outcomes, where a `changed` HEAD can be a representation flip (Resolved at resume, 2026-09-23, after S1.3); S1.3b's due-date GET, and its daily cycle, whose plist `errata refresh` joins (Resolved at resume, 2026-09-24, after S1.3b); S2.2's `announcement` kind and S2.2b's binding, which creates its events; CES's CPI-day rewrites and catalog-only changes, `out_of_cycle` events about monthly, which the errata match reads and which raise `unexplained_mutation` when unmatched (S2.2b spec, Findings and Handoff); S2.1's findings ledger, whose `finding_policy` marks expected warns (BLS Req 15, as amended by plan 27)
      Produces: Stage 10's products
      Exit: Stage 10's exit; `seed_input` and announcement vintages never raise `unexplained_mutation`, and no `archive` event carries `correction`
      ROUTING: writing-plans

- [ ] Stage S6.2: Cut-over to AWS S3 (Stage 12)
      Objective: Run Stage 12 and relocate the consumer artifacts and the golden export to the bucket.
      Spec: Stage 12; P2 (cut-over step 5, BLS V19); P8 (cut-over #13 and step 4, BLS V19); P11 (cut-over double tests); M9; M10 (golden overrides); M12 (bucket copy); Appendix A (`seed_data_s3.py`); S1.3 spec, Handoff; S1.3b spec, Handoff; S2.2 spec, Handoff (step 5); S2.2b spec and plan 29, Handoff; BLS F4 (Req 12's 14 GiB budget, as amended by plan 29)
      Gap closed: Stage 12's rows; M9, M10, M12, P2, P8 and P11 in part; deferred: plan 21 review #2, a plan since the /deferred pass, and #12 if the copy walks the export tree; plan 23's guard pass-through self-test; the quick-fix review's `history()` labels and plan 29's M2, if the cut-over lets a second writer commit to a native table
      Consumes: S3's seeded store; the cut-over's step 5 through S2.2b's routine (`native/driver.py`) on empty tables, bound to the copied events, with nothing vacuumed, which leaves Stage 12's Object Lock question to the cut-over's re-runs alone (S2.2 and S2.2b specs, Handoff); Req 12's 14 GiB budget, which the AWS host holds at 16 GiB, measured on the host itself, since macOS's peak-RSS reading of one commit drifts 2–2.5 GiB between days (BLS F4, as amended by plan 29; plan 29, Handoff; Resolved at resume, 2026-09-25, after S2.2 and after S2.2b); S1.3's and S1.3b's local-only capture (`sweep`, `ingest` and `calendar build|refresh` refuse any URI root: plan 25 Deviation 1, the S1.3b spec's A7; blobs move into place by `os.replace`), which lacks the S3 write path for `raw/` and the ledger, the two S1.3b tables included (S1.3 and S1.3b specs, Out of scope); S2.1's two findings tables, which write through S1.3's `capture.ledger` writer, and `findings ack`, which refuses no URI root (plan 27); the workstation's daily agent, which must not write beside the AWS host (one writer at a time: Resolved at resume, 2026-09-23, after S1.3); a bucket provisioned per BLS Req 7c (out of repo); the M12 export and its verifier the legacy-store export script (plan 21 Deviation 10; it retires after S6.2); S1.3a's BLS V1 canary; S5.3's re-baselined goldens, if S5.3 has shipped
      Produces: the bucket as the durable store; consumer artifacts and the golden export at their bucket prefixes
      Exit: Stage 12's exit (BLS V15; BLS V19 covering reconstructed rows and `benchmark_announcement` row counts; BLS V1 and V16 from the AWS host); the M12 inventory re-verified object by object at the bucket; the golden overrides re-pointed; plan 21 review #2's Done-when, met before `NFP_DATA_URI` moves; plan 23's pass-through Done-when, shown on a non-loopback `s3://` target with no network access (Resolved at resume, 2026-09-23, after S1.2); the export copy, its object-by-object re-verification and the golden re-pointing are dropped, since the export is lost (Resolved at resume, 2026-12-13, at the roadmap merge)
      ROUTING: brainstorming

- [ ] Stage 7: Monthly scheduling
      Objective: Run the headline nowcast each month before the release, without manual steps.
      Outcomes: O6 (hardening; no new outcome)
      Track: A
      Consumes: the assembly step (Stage 4); the diagnostics gate (Stage 5); point-in-time snapshots (Stage 6); S6.1's errata watching and S6.2's AWS store (Resolved at resume, 2026-12-13, at the roadmap merge).
      Produces: a monthly scheduling setup; a dated nowcast file for each release.
      Exit: O6 — one scheduled run produces the total nonfarm nowcast for a real upcoming release, before that release, and stores it with its snapshot.
      Leaves out: nothing.
      ROUTING: brainstorming


- [ ] Stage 8: Verdicts on registered alternatives
      Objective: Give a keep, simplify or remove verdict for each registered alternative, on the backtest.
      Outcomes: O9
      Track: D
      Consumes: point-in-time snapshots, pre-registration records, scores and the measured cost from Stage 6.
      Produces: a verdict for each alternative that was run; the stage 8 findings record.
      Exit: O9 — the findings file gives a verdict, with its evidence, for each alternative that was run, and names each alternative that was not run. The findings file records the measured cost of the real runs.
      Leaves out: nothing.
      ROUTING: brainstorming


- [ ] Stage 9: Supersector nowcast
      Objective: Produce nowcasts for the ten supersectors and each rollup up to total private, for one real target month.
      Outcomes: O7
      Track: C
      Consumes: the measured cost and the fitted private model from Stage 1; the diagnostics gate (Stage 5).
      Produces: O7 draws for a real target month; the stage 9 findings record.
      Exit: O7 — a predictive distribution for each of the ten supersectors and each rollup exists as a file for one real target month, and the rollups sum exactly within each draw. The findings file records the measured cost of the real fit, beside the Stage 1 cost.
      Leaves out: point-in-time snapshots: O13; simulation validation suite: O14; pre-registration records: Stage 6; monthly scheduling: Stage 7.
      ROUTING: brainstorming

## Ranked list — Track B

1. O2 — small compute over O1 (same posterior); needs the history of CES prints by vintage.
2. O12 — about the O8 cost on the private model alone; archived QCEW vintages are thin (review F7).
3. O4 — small compute; about one data point a year, so the owner's time on prior checks dominates.

## Ranked list — Track D

1. O10 — high; the reference alone is 8 chains of 20,000 draws on two posteriors. Re-rank if Stage 1 measures a slow fit.

## Ranked list — Track C

1. O14 — several Stage 9 fits on simulated data.
2. O13 — origins × the Stage 9 fit cost.
3. O11 — above the O7 cost; state size grows from 10 to as many as 19 leaves.

## Stage-spec stamp

Every stage spec's Rollout note carries this line, which writing-plans copies verbatim into the stage plan's header:

> Roadmap: specs/nfp-nowcast-roadmap.md, Stage N — on plan completion, tick the
> stage and re-validate later stages against what shipped.

## Completion

The S-stages carry the stamp above with their S-IDs (`Stage S2.3`, …). Before this roadmap retires, also run the completion audit of specs/bls-stats-merge-roadmap.md (its Completion section) over its specs.

When every stage is ticked and no Ranked list waits, run the derive-roadmap completion review (its section 6) over the Outcomes list. Each outcome is met only on evidence: a path and line, or a test name, with the stage plan that built it. An unmet outcome becomes a new stage or a written deferral.
