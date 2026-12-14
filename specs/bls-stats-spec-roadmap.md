# bls-stats roadmap

> **Superseded for staging (2026-09-22)** by `specs/bls-stats-merge-roadmap.md`, derived from
> `specs/bls-stats-merge.md`. Do not resume, route or plan from this file: its stage
> definitions remain the reference for "Stage n", which the merge roadmap runs as the
> cycles inside its stages S1, S2, S4 and S6.

Source: `specs/bls-stats-spec.md` (owner-reviewed 2026-09-21). Derived 2026-09-21 against the code
on `main` before any stage (offline suite: 149 passed, 2 skipped). This replaces the 12-stage
roadmap of the superseded ideal-design lineage (branch `bls-stats-archive/ideal-design-2026-08` @ 7837922 in this repository, imported by `specs/bls-stats-merge.md` M2 from `lowmason/bls-stats` `archive/ideal-design-2026-08` @ 663ba80).
Of that lineage, only its Stage-1 findings carry forward
(the stage 1 findings record), and only their host-independent facts.

## Gap analysis

Paths are under `packages/bls-stats/src/bls_stats/` unless they start with `packages/bls-stats/src/bls_stats/tests/` or `pyproject`. No
`> Deviation:` note in `specs/plans/completed/` covers any row.

| Req | Verdict | Evidence (path:line, plan id, or "none found") | Note |
|---|---|---|---|
| 1 | implemented-differently | `registry.py:173-297`; `packages/bls-stats/src/bls_stats/tests/test_registry.py::test_eight_programs` | The four programs are right, but sae/cps/oews/ep are still registered. JOLTS state under `jolts` matches. |
| 2 | missing | V18 grep: 172 matches in 36 files; no allowlist | Nothing removed yet. The API engine is kept as specified. The quota-table target is unspecified. |
| 3 | missing | none found (no geography tags); `engines/qcew.py:99-101` and `engines/labstat.py:72` keep every area | Territories, counties and CSAs survive. There is no region/division table. |
| 4 | missing | none found (no `industry_type`, tag tables or composites) | QCEW keeps every agglvl; CES keeps every series (`registry.py:179-181`). |
| 5 | missing | `engines/qcew.py:129` and `pipeline.py:152` (by-size parse never called) | The by-size parse raises `ComputeError` at `engines/qcew.py:106` on Req 5's column spellings (synthetic ZIP). No size tags exist. |
| 6 | implemented-differently | `registry.py:137,144` | Widths are correct (34,464 local IDs decode); field names are not; no size-code separation. |
| 7 | implemented-differently | `core/config.py:92-95`; `storage/doctor.py:143`; `storage/delta.py:55-57` | Delta and conditional put match. Still divergent: `BLS_S3_UNSAFE_RENAME` remains; no versioning or Object Lock checks; `_doctor/` probe path; the layout is not 7d's; no `store cutover`. 7c is out-of-repo (owner's bucket provisioning). |
| 8 | missing | `engines/labstat.py:124-128`, `engines/qcew.py:150-155` (fetch-parse-delete) | No archive, hashes, `fetch_log`, `file_vintage` or catalog vintages. |
| 9 | implemented-differently | `releases/feeds.py:165-201`; `pipeline.py:455-486` | The trigger matches (kept by owner decision). There is no `sweep`, and `ingest` still parses and appends in the same run. |
| 10 | implemented-differently | `cli.py:133-161`; `registry.py:115,185`; `engines/labstat.py:148`; `releases/calendar.py:19-25` | No `bls.ics`, `scheduled_at` or `release_event`; release times are code constants; the vintage stamp is a Date. |
| 11 | implemented-differently | `storage/delta.py:55-87`; `engines/qcew.py:117`; the vintage replay test | Per-release snapshots with no differ, `current_state` or `authoritative_scope`. QCEW stays wide and drops `oty_`/`lq_`. The `ref_date` rules match. |
| 12 | missing | `pipeline.py:455-483`; `engines/qcew.py:49-69` | No scope filter; each whole year is loaded first; RSS is never measured; V2 open. |
| 13 | implemented-differently | `releases/profiles.py:84-123`; `releases/feeds.py:103-104` | A fetch window plus `is_benchmark`. No footprints, no `prints_as_of`, no severity rules. The CES routine rule and no-cascade match. |
| 14 | implemented-differently | `pipeline.py:492-600`; `storage/reads.py:34-65` | Backfill stamps the run date, which is the alternative declined in #12. No `strict` mode or `T₀`; argmax is over `release_date`/source. A missed print stays missed, as specified. |
| 15 | missing | none found (no findings, rule registry or errata); `pipeline.py:91-137` | The row-count and null-rate checks exist but fail the event instead of warning. |
| 16 | missing | none found | — |
| 17 | missing | none found | V3 open. |
| 18 | missing | none found (no CES-coded code) | Consumer side is out-of-repo (an owner project outside this repository, contract not yet adopted). |
| 19 | missing | none found | `ce.industry` is never fetched. |
| 20 | missing | none found | — |
| 21 | missing | none found | Input ready: native `disclosure_code` is kept verbatim (`engines/qcew.py:27-34`). |
| 22 | missing | none found | — |
| 23 | missing | none found | Needs Reqs 8, 10, 11. |
| 24 | missing | none found | — |
| 25 | missing | none found in repo | Sources are out-of-repo in the classification-codes and geographic-codes data. `states.csv` has no URL/sha256 and types DC as `district`. |
| 26 | implemented-differently | `cli.py` (13 commands) | The seven kept commands exist. `ingest`, `backfill` and `calendar refresh` diverge. The eight added commands are missing and `metadata` is still present. the CLI doc page cadence differs. The scheduler is out-of-repo. |
| 27 | implemented-as-specified | `pyproject.toml:5-10`; `core/http.py:34,69-94,128-157`; `core/config.py:41-57` | All eleven items match. Minor gaps: `calendar.build` hard-codes its throttle, and some sleeps aren't injected. |
| 28 | implemented-differently | `pyproject.toml:44-50` | Markers and the offline default run match. Most listed tests are missing, and the as-of test uses fixed dates. |

In code, not in the spec (to keep, remove or fold into the spec in the stage that owns each):
- `ingest`/`backfill --dry-run`, `ingest --program`, and `backfill --start/--end` with `filter_published` (Stages 3, 5).
- The env vars `BLS_STORE_URI`, `BLS_API_KEY`, `BLS_LOG_LEVEL` (Stage 3).
- The `downloaded` column and write-time dtype gates (`storage/delta.py:10-17,76-81`) (Stage 5).
- The government-lapse overlay (`releases/calendar.py:163-219`) and the orphaned `find_gaps` (Stage 3).
- The `Store` protocol, written for an unbuilt Parquet backend (`storage/backend.py:11-61`) (Stage 5).
- The CE and JT series-ID layout field names (Stage 4).
- The raw `client.get` in `packages/bls-stats/src/bls_stats/tests/capture_fixtures.py:52-53` (Stage 2).

## Open questions

Each question is resolved in the spec cycle of the stage named, and the answer amends the spec.

- **Stage 1:**
  - QCEW artifact grain and `authoritative_scope`. The singlefile is a whole-year artifact (Stage-1 findings §4; V2).
  - The enumerated in-scope artifact list (Req 8). It must cover:
    - which `.data.*` files the differ reads (full-history vs `.Current`), and how far back `.Current` reaches against Req 13's reaches;
    - the QCEW years archived and swept;
    - the mapping files;
    - the revisions-CSV and QCEW full-data schedule URLs;
    - how far back `bls.ics` history goes (Req 17's `scheduled_at`).
  - The pinned `Accept-Encoding` value (Req 8). Stage-1 findings §1 show HEAD and Range sizes diverging under one ETag.
  - *Answered 2026-09-23 by merge stage S1.1 (plan 22): `specs/bls-stats-spec.md` Req 8, 10, 11, 12 and 15; the S1.1 findings record §9.*
- **Stage 2:**
  - The quota-table target artifact (Req 2).
  - V18's blind spots and the allowlist file name.
  - The SAE-only sample fixture, `sm.data.sample.txt`.
  - *Answered 2026-09-23 by merge stage S1.2 (plan 23): `specs/bls-stats-spec.md` Req 2 and V18.*
- **Stage 3:**
  - What the ledger anti-join keys on once the slot fetch plan retires. Also AB §7.4's back-dated "never fetched" rule vs a sweep that captures everything.
  - `--dry-run` under archive-before-parse.
  - The scope of `file_vintage.sequence`.
  - `unchanged` vs `restamp_only`.
  - The freshness-gate fallback when no `scheduled_at` exists.
  - Which command parses the QCEW full-data schedule page (Req 25).
  - 7b's additions vs "`doctor` kept as built".
  - Exit code for `sweep`.
  - *Answered 2026-09-23 by merge stage S1.3 (plan 25): the scope of `file_vintage.sequence`, `unchanged` vs `restamp_only`, 7b's additions vs "`doctor` kept as built", `sweep`'s exit code, and `--dry-run` for `sweep` (it takes none) — `specs/bls-stats-spec.md` Req 7b, 8, 9 and 26. The ledger anti-join key, the freshness-gate fallback, the command that parses the QCEW full-data schedule page and `--dry-run` for `ingest` are stage S1.3b's.*
  - *Answered 2026-09-23 by merge stage S1.3b (plan 26): the ledger anti-join key and AB §7.4's back-dated rule, the freshness-gate fallback, the command that parses the QCEW full-data schedule page, and `--dry-run` for `ingest` (it takes none) — `specs/bls-stats-spec.md` Req 9, 25 and 26.*
- **Stage 4:**
  - QCEW unclassified codes: `999999` sits at agglvl 18/58, outside the kept levels, and `999`/`9999` are unlisted.
  - What tagging BED's "unpublished unclassified component" means.
  - By-size keep-set 21–26 vs V14's 25–28.
  - Block effects outside the native and derivation stages (N6 post-commit, the revisions-CSV guard).
  - *Answered 2026-09-24 by merge stage S2.1 (plan 27): QCEW's unclassified codes, BED's unpublished component, the by-size keep-set (21–26 and 61–64, as specified) and the block effects outside the native and derivation stages — `specs/bls-stats-spec.md` Req 4 and 15. Req 6 folds in the in-code CE and JT series-ID layout field names.*
- **Stage 5:**
  - The Delta application-transaction id keyed on `file_vintage_id` vs scope-widening re-parses.
  - Where `classify` sits relative to diff and commit.
  - `current_state` key = log key minus `knowledge_time`.
  - Consumer impact of redefining `release_date`.
  - The metadata-vintage keying tension (Req 8).
  - `store maintain`'s 7-day vacuum vs Req 23's "prior build reachable through table history".
  - The specific-print contract vs unchanged republications writing no row.
  - QCEW `oty_`/`lq_` columns dropped at parse (Req 11).
  - The tolerance values behind N2 (Req 10).
  - *Answered 2026-09-24 by merge stage S2.2 (plan 28): the transaction id against scope-widening re-parses, where `classify` sits, the `current_state` key, the metadata-vintage keying tension, the specific-print contract, and QCEW's `oty_`/`lq_` columns — `specs/bls-stats-spec.md` Req 8, 11 and 14. `release_date` is the merge's (M7); `store maintain`'s vacuum and N2's tolerance values are stage S2.2b's.*
  - *Answered 2026-09-25 by merge stage S2.2b (plan 29): N2's tolerance values (6 hours for every program) and `store maintain`'s vacuum against Req 23 (compaction only, and `ces/` tables with delta-rs's log cleanup off) — `specs/bls-stats-spec.md` Req 10 and 23.*
- **Stage 6:**
  - QCEW's fifth-print counters: (rev 4, bm 0) or (rev 3, bm 1)?
  - Seed and reconstructed counters, and where the benchmark count starts.
  - `prints_of` is undefined.
  - Where invariant 16's "final" label lives.
  - The breaker's denominator (Req 16; blocks V13).
  - *Answered 2026-12-14 by merge stage S2.3 (plan 30): all five, in `specs/bls-stats-spec.md` Req 13 (QCEW's fifth print, the seed's counters and where the count starts, `prints_of`, the final label) and Req 16 (the denominator).*
- **Stage 7:**
  - Native vs CES-coded inputs: Req 21 says "never CES-coded cells", but Req 22 sums CES-coded state rows.
  - `99000000` vs the roster rule (Req 19).
  - The NAICS existence check vs QCEW aggregate codes `10`, `101`, `102`, `1011`–`1029`, `99` (Req 24).
  - `ces/current_state`.
  - The CES-coded `deleted` trigger.
  - Persons vs thousands in the AWW recompute and in reconciliations.
  - The rebuild trigger, and where build metadata lives.
  - Offline S3 test double vs the `real_store` marker.
- **Stage 10:**
  - The errata match anchor date.
  - Rate-monitor grain (combined baseline or per program).
  - Daily order and retroactive matching.
- **Stage 11:**
  - Reconstructed rows' `change_kind`/`prev_value`, and N6's ordering.
  - *V3, Stage 11's Exit item, recorded 2026-09-27 by merge stage S2.4 (plan 31): `specs/bls-stats-spec.md` Req 17 and V3. The open question above is not S2.4's.*
- **Stage 12:**
  - Object Lock scope: default retention is bucket-wide, not per `raw/` prefix, and would lock Delta files that vacuum and cut-over re-runs remove.
  - 7c's delete-deny and lifecycle rules have no verifier in 7b.

## Stages

The order follows the spec's Rollout note: V1 and V2 first, Req 2 early, capture before the change
log. The evidence supports that order: `ingest` currently parses and appends in the same run, so
capture must remove that writer before the change log replaces it. It departs from the spec's
section order in two places:
- Classification (Req 13) comes right after the store, because `classify` sits in the commit path.
- The CES-coded stages come before errata and the revisions CSV. Neither feeds the CES-coded
  layer, and CES identities and reconciliations test native correctness end to end.

Stages 10–11 may run any time after Stage 6, and Stage 12 any time after Stage 5 once the bucket
exists.

- [ ] Stage 1: Ground truth for capture and store (investigation)
      Objective: Settle host access, the QCEW artifact grain and the full in-scope artifact list before capture is built.
      Spec: V1, V2; Req 8 (in-scope artifacts); Req 11 (`authoritative_scope`); Req 12; Rollout note → Sequencing
      Gap closed: 12 (V2 part), 15 (V1 part); fixes inputs to 8, 9, 10, 11
      Consumes: nothing; host-independent facts in the stage 1 findings record
      Produces: a written finding and the spec updated with V1 (workstation), V2, Req 11's QCEW scope row and Req 8's enumerated artifact list
      Exit: V1 and V2 recorded; peak RSS and wall time recorded per candidate QCEW path; Req 11's QCEW row and Req 8's artifact list filled in; Stage 1's open questions answered in the spec
      ROUTING: writing-plans

- [ ] Stage 2: Scope narrowing
      Objective: Remove every dropped program and dropped mechanism, so later stages build on four programs.
      Spec: Reqs 1, 2, 6; Req 7a (`BLS_S3_UNSAFE_RENAME`); Req 26 (Removed); Req 28 (Reqs 2, 6); V18
      Gap closed: 1, 2, 6; 7 (unsafe-rename part); 26 (`metadata`); deferred: EP store wiring, `enrich.cps` items, unsafe-rename config test, cosmetics, README proxy/CA
      Consumes: nothing
      Produces: a four-program registry; the corrected BD layout; no dropped-program code, tests, fixtures, docs or env vars
      Exit: V18's grep returns nothing outside the allowlist, and so does a check for `SM`/`LN`/`OE`/`EP` layout keys, `ANNUAL`/`NONE`/`MAY_12`, `metadata`, `BLS_METADATA_CACHE`, `BLS_S3_UNSAFE_RENAME` and SAE fixtures; the registry test asserts four programs; a `bd.series` fixture parses at width 28 with the corrected names; the offline suite passes
      ROUTING: writing-plans

- [ ] Stage 3: Capture plane on the interim local store
      Objective: Archive every in-scope artifact daily before any parse, from the owner's workstation.
      Spec: Req 7 (7a interim store, 7b, 7d); Req 8; Req 9; Req 10 (calendar: `bls.ics`, `scheduled_at`, `full_data_available_date`, no release-time constants); Req 26 (`sweep`, `calendar refresh`, `ingest`); Rollout note → Between the capture stage and Req 11
      Gap closed: 7 (7a/7b/7d), 8, 9, 10 (calendar part); deferred: `feeds.poll` offline test, `core.http.download` failure paths, `calendar.build` parse exceptions, doctor cleanup masking
      Consumes: Stage 1's artifact list and V1 result; Stage 2's registry
      Produces: `raw/` blobs, `fetch_log`, `file_vintage` rows left `pending`, `release_calendar` with `scheduled_at`; a daily cycle under a local scheduler; `ingest` without the as-built writer
      Exit: one live cycle on the workstation leaves a HEAD `fetch_log` row for every listed artifact and at least one `unchanged` or `restamp_only`; a changed artifact yields a new `file_vintage` whose blob sha256 equals its key; no observation row is written; `doctor` on the local store warns naming the interim state; the no-release-time-constant test passes
      ROUTING: brainstorming

- [ ] Stage 4: Native vocabulary and findings core
      Objective: Give every in-scope native row closed-vocabulary tags, and give every stage somewhere to record warn and block findings.
      Spec: Reqs 3, 4, 5; Req 15 (findings table, `finding_policy`, rule registry, block effects); Req 25 (Census state table); Req 26 (`findings list`, `findings ack`)
      Gap closed: 3, 4, 5, 15 (core part), 25 (state-table part); deferred: QCEW size detail exposure
      Consumes: Stage 3's archive as parse input; Stage 2's registry
      Produces: versioned code→tag tables per program; geography and size tagging; a working by-size parse; `ledger/finding` and `finding_policy` with their CLI
      Exit: every in-scope row parsed from archived fixtures of all four programs carries non-null tags; a by-size file with Req 5's column spellings parses; an unknown QCEW `own_code` writes a warn finding that `findings list` shows; `findings ack` changes its state
      ROUTING: writing-plans

- [ ] Stage 5: Native change-log store
      Objective: Parse archived vintages into the append-only change log with as-of reads, seeded from the first capture cycle.
      Spec: Reqs 11, 12, 14; Req 10 (`release_event`, `knowledge_time`, N2, N3); Req 8 (re-parse binding, `series_catalog_vintage`); Req 26 (`backfill`, `reparse`, `ingest`, `store info|maintain|query`); Req 28 (as-of property, strict trap); V2 re-checked on the real differ
      Gap closed: 10 (release events), 11, 12, 14, 26 (backfill/reparse/store); deferred: `reads.latest` tie-break test, `downloaded` dtype assertion, `stamp()` null-ref test, `store maintain` error wrapping (closed or retired)
      Consumes: Stage 3's pending vintages and calendar; Stage 4's tags and findings; Stage 1's QCEW scope decision
      Produces: `store/observation`, `store/current_state` and `release_event` (`seed`, `routine`, `out_of_cycle`); `as_of`/`latest`/`prints` over the log; the as-built per-release tables retired
      Exit: `backfill` seeds each program from the first cycle's vintages with `T₀` per #12; `reparse --program P --pending` parses the rest; the as-of property test and strict trap pass; a `deleted` row outside the declared scope blocks; the N6 check passes after each commit; peak RSS stays under 8 GB on a QCEW year
      ROUTING: brainstorming

- [ ] Stage 6: Classification and delta rules
      Objective: Classify each release event and assign counters from footprints, with the mass-change breaker at warn.
      Spec: Req 13; Req 16; Req 10 (`secondary_kinds`, `geography_family`, footprint columns); Req 28 (duality property)
      Gap closed: 13, 16
      Consumes: Stage 5's change log and release events
      Produces: `classify` and `footprint` per program, including the JOLTS state family; `revision`/`benchmark` counters; `prints_as_of`
      Exit: the duality property test passes; a benchmark outside M01 (CES, JOLTS national) or Q1 (BED) blocks; a QCEW quarter labelled final before its print count blocks; footprint divergence writes a warn; an injected mass revision trips the breaker at warn
      ROUTING: brainstorming

- [ ] Stage 7: CES-coded foundation, CES and JOLTS
      Objective: Stand up the CES-coded contract, reference data and vintage semantics, and prove them on the two sources without suppression.
      Spec: Reqs 18, 19, 20, 23, 24, 25; Req 21 (CES national, JOLTS); Req 22 (JOLTS); Req 26 (`ces derive`, `ces query`); Req 28 (CES-coded tests for these)
      Gap closed: 18, 19, 20, 23, 24, 25 (mapping part), 21 (CES, JOLTS), 22 (JOLTS)
      Consumes: Stage 5's change log, `current_state` and release events; Stage 4's tags
      Produces: `reference/` with MANIFEST; `mapping_version` artifacts; `ces/observation`; incremental and replay derivation; rebuild; `ces_as_of`; the derived-geography machinery
      Exit: CES and JOLTS CES-coded rows pass write-time validation; an injected identity violation warns; incremental derivation equals full replay on a multi-release fixture; a rebuild replaces its `source`; JOLTS derived divisions stay within region tolerance; the MANIFEST sha256 matches every vendored file
      ROUTING: brainstorming

- [ ] Stage 8: CES-coded QCEW
      Objective: Build QCEW's CES-coded panel with size classes and derived divisions and regions.
      Spec: Req 21 (QCEW, QCEW by size); Req 22 (QCEW); V6, V8, V14 (remaining shares), V17; Req 28 (Req 21/22 QCEW tests)
      Gap closed: 21 (QCEW), 22 (QCEW)
      Consumes: Stage 7's foundation; Stage 5's QCEW native rows, including by-size
      Produces: `source = qcew` rows for national, state, division and region, plus Q1 size rows
      Exit: V17 passes; the Req 28 2024 Q4 state-fixture assertions pass; derived divisions sum to US000 exactly with no suppression; V6, V8 and V14 recorded
      ROUTING: writing-plans

- [ ] Stage 9: CES-coded BED
      Objective: Build BED's CES-coded panel with its unit rescaling, scope deviations and derived geography.
      Spec: Req 21 (BED); Req 22 (BED); Req 28 (BED tests)
      Gap closed: 21 (BED), 22 (BED)
      Consumes: Stage 7's foundation; Stage 5's BED native rows
      Produces: `source = bed` rows, including firm-size relabels
      Exit: national `05000000` rescales `300xxx` persons before subtracting; a national establishment relabel lands ×1000 as `count`; a missing member series makes a cell not derivable; the BED NSA reconciliation stays within its bounds on fixture data
      ROUTING: writing-plans

- [ ] Stage 10: Errata watching
      Objective: Detect announced corrections and flag unexplained mutations.
      Spec: Req 15 (errata watching, rate monitor, degradability); Req 9 (armed-window unconditional GET); Req 26 (`errata refresh`); Req 28 (QCEW replacement golden test); V16
      Gap closed: 15 (errata part), 9 (armed windows)
      Consumes: Stage 6's classification; Stage 3's sweep
      Produces: `errata_row`, arming, matching, `unexplained_mutation` and the rate monitor
      Exit: the QCEW replacement golden test passes and its paired case yields `unexplained_mutation`; an errata fetch failure warns without stopping ingest; V16 passes on the workstation
      ROUTING: writing-plans

- [ ] Stage 11: QCEW revisions CSV
      Objective: Reconstruct pre-`T₀` QCEW revisions and reconcile every later QCEW release against BLS's revision records.
      Spec: Req 17; Req 10 (`full_data_available_date`); Req 14 (non-strict reads); V3
      Gap closed: 17
      Consumes: Stage 5's seed and store; Stage 3's archived schedule page and calendar
      Produces: `reconstructed` rows visible only to non-strict reads; per-release reconciliation findings
      Exit: V3 recorded in Req 17; reconstructed rows appear only with `strict=False` and never in the CES-coded layer; an empty or column-short CSV blocks; a mismatch against captured values warns
      ROUTING: writing-plans

- [ ] Stage 12: Cut-over to S3
      Objective: Move the durable store to the AWS S3 bucket and the daily cycle to an AWS host.
      Spec: Req 7 (7a, 7b; 7c as prerequisite); Req 26 (`store cutover`); Rollout note → Cut-over from local to S3; V15, V19; V1 and V16 reruns
      Gap closed: 7 (cut-over part, 7b on S3)
      Consumes: Stages 3–5 at minimum; a bucket provisioned per 7c (out-of-repo)
      Produces: the S3 store as the durable store; the AWS-hosted daily cycle
      Exit: V15 and V19 pass; V1 and V16 pass from the AWS host
      ROUTING: brainstorming

Post-rollout monitoring (V10, V11, V13) is not a stage and does not gate completion.

## Stage-spec stamp

Every stage spec's Rollout note carries this line, and writing-plans copies it verbatim into the
stage plan's header:

> Roadmap: specs/bls-stats-spec-roadmap.md, Stage N — on plan completion, tick the stage and
> re-validate later stages against what shipped.

On completion the stamp becomes authoritative:

> Stage N: COMPLETE (YYYY-MM-DD) — implemented by plan <id> (path).
> Next: resume the roadmap.

## Completion

Retire this roadmap only after a conformance audit of the accumulated system:
- Re-run the gap rubric over every numbered requirement of `specs/bls-stats-spec.md`, with
  evidence per verdict (implementing stage and plan, Deviation notes, `specs/deferred_items.md`
  entries).
- Each unmet requirement either becomes a new stage (the roadmap stays live) or is consciously
  deferred with a written why.
- Optionally, re-run describe-critique-methodology's Describe mode and diff it against the spec.
