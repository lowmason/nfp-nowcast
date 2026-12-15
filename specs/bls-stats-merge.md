# bls-stats into nfp-nowcast — merge design spec

> For agentic workers: REQUIRED NEXT SKILL: derive-roadmap — do not plan this spec directly and do
> not split it into per-subsystem plans. This spec supersedes the staging instructions of
> `specs/bls-stats-spec-roadmap.md` and of `specs/nfp-vintage-store.md`; derive one roadmap from
> this document, which cites those two as amended.

| Field | Value |
| --- | --- |
| **Status** | Design approved section by section in brainstorming (2026-09-22); self-reviewed through four passes of five adversarially verified lenses the same day, the last a contradiction-only pass with a lifecycle walk; written spec reviewed and **approved by the owner 2026-09-22**; roadmap derived 2026-09-22 (`specs/bls-stats-merge-roadmap.md`) and its partition **approved by the owner 2026-09-22**; stage S0 complete 2026-09-22 (plan 21); stage status is kept in the roadmap |
| **Scope** | Fold the `lowmason/bls-stats` repository into this workspace as `packages/bls-stats`, make it the single BLS capture, observation-store, seed and CES-coded layer, and make the `nfp-*` packages its consumers. One store, one download path, one industry recoder |
| **Amends** | `specs/bls-stats-spec.md` (**BLS**, owner-reviewed 2026-09-21; cited as BLS Req n) and `specs/nfp-vintage-store.md` (**NFP**, awaiting review; cited as NFP Rn). Both keep their identity; this spec changes them only through the amendment lists in Reqs M5, M6 and M16 |
| **Baseline** | bls-stats `main` at `4366a0a` (2026-09-22; `4ff11b1` when this spec was drafted, advanced by M2's clean-tree commit, which deletes `TODO.md` and touches nothing else — the suite and stage claims are unchanged: offline suite 149 passed, 2 skipped; no roadmap stage started). the data source repository `main` at `fb46029` (893 tests collected by `pytest --collect-only -q`: lookups 169, download 109, ingest 335, vintages 280; 868 selected with `-m "not network"`; one active plan, plan 19 (the ALFRED CES frontier patch), whose code is merged but never applied) |

## Design provenance

This spec records the brainstorming session of 2026-09-22 between the owner and an agent, an
adversarially verified mapping pass run during it, and three self-review passes of the draft. The
mapping pass produced three maps (a partition of NFP R1–R15 across the seam; a disposition for
every module and script in the four `nfp-*` packages; an inventory of every store column and
convention the consumer reads against what the producer supplies), each refuted line by line by
an independent reviewer, then a completeness critic over all three. Each self-review pass ran five
lenses (clarity, consistency with BLS, consistency with NFP, consistency with the code, and house
style for the first three passes, a lifecycle walk of one CES and one QCEW cell for the fourth),
each refuted by an independent verifier; the passes returned 127, 113, 96 and 35 findings, all
folded in here. Findings that changed the design are restated inline where they apply. The
maps' module-level content is carried as Appendix A.

Locators:

- **BLS Req n**, **BLS Out of scope**, **BLS Rollout note**, **BLS V#** —
  `specs/bls-stats-spec.md`, at that path after stage S0 and in the bls-stats repository today.
  **BLS F#** is an owner follow-up decision F1–F10 in that spec's Rollout note → Owner decisions,
  not its C/F/G review locator. Its as-built predecessor (**AB**) is
  the as-built BLS spec after the move (renamed on the move so the path stays
  free for the current spec's own retirement).
- **NFP Rn**, **NFP Verification n**, **NFP Rollout note**, **NFP Indicators** —
  `specs/nfp-vintage-store.md`. **NFP Vn** is a merged critique point of that spec's Appendix A.2,
  never a verification bullet.
- **Roadmap** — `specs/bls-stats-spec-roadmap.md` (same move as BLS), the 12-stage roadmap derived
  2026-09-21 and superseded by this spec's Rollout note for staging purposes. Its stage contents
  remain the definition of the producer stages this spec names as "Stage n".
- **Owner decisions (2026-09-22)** — Appendix B. Each is tagged inline as `(owner, D#)`.
- **Golden A1, A2, A3** — the port's tier A1, A2 and A3 golden fixtures, held today under the
  legacy store's `golden/` prefixes (M12). Not to be confused with the amendments, which are P1–P12.
- **ALFRED design** — the finished ALFRED CES vintages spec, the record of the consumer's
  ALFRED frontier work, whose extraction rule M8 carries unchanged.
- A bare **V#** is one of this spec's own verification bullets; the producer's are always written
  **BLS V#**.

Markers: `(owner, D#)` tags the chosen alternative, whose alternatives Appendix B records;
**(rejected)** records an alternative inline where the argument is local. **(open — resolved by
verification, not argument)** marks a fact that checking will settle; each is discharged by a
named Verification bullet (V#).

## Motivation

1. **Two producers of the same thing.** Both repositories fetch BLS files, stamp them with a
   vintage, recode non-CES industry codes to CES, and push to an object store. Neither treats that
   as its purpose: BLS's purpose is CES-coded panels of QCEW, JOLTS and BED; NFP's purpose is an
   as-of operator that hands a model what was knowable on a day.
2. **Two specs about to build two of everything.** BLS has a twelve-stage roadmap with no stage
   started. NFP awaits review and mandates one store rebuild that changes row identity. Executed
   separately they would produce two capture planes, two release calendars, two series-ID
   grammars, two vocabularies (in which code `42` means wholesale on one side and retail on the
   other), two store formats and two S3 configurations.
3. **The fold-in is already on record.** The September split kept the `packages/` workspace "so
   `bls-stats` can join later as `packages/bls-stats`", and listed the fold-in as its first
   follow-up.
4. **What each side lacks, the other has.** BLS excludes pre-`T₀` history and reconstructs nothing
   but the QCEW revisions CSV; NFP reconstructs CES and QCEW vintages from 2003 out of public files
   but captures forward through a path that never ran in production. BLS's HTTP core uses plain
   `httpx` against `www.bls.gov`, which NFP learned is fingerprinted and intermittently blocked;
   NFP's answer, a Chrome-impersonating session, is the transport P12 adopts in place of the
   headless-browser branch BLS V1 would otherwise reopen.

## Core principle

**Producer and consumer, one store, one honesty rule.** The producer holds only what BLS published,
as it stood each time it was observed or as an archived vintage source records it, and derives the
CES-coded layer from that. The consumer reads the CES-coded layer and the release ledger, derives
growth and slots at read time, and never writes the store. Every row says how it entered the store
and whether its value is the one BLS published at that release.

## Requirements

### A. Shape

**M1 — Workspace membership and boundaries** `(owner, D1)`.

`packages/bls-stats` is a workspace member. Import name `bls_stats`; distribution name
`bls-stats`; console script `bls-stats`. The workspace dependency graph after the merge:

```
bls-stats ─────────────────────────────► nfp-ingest ──► nfp-vintages
  (capture, native store, seed path,         ▲
   CES-coded layer, release calendar,        │
   BLS + FRED transport, `bls-stats` CLI)    │
nfp-lookups ─────────────────────────────────┘
  (consumer reference data only)
```

- `bls-stats` imports no `nfp_*` package. It carries its own registry, series-ID grammar,
  release calendar and vendored reference data (BLS Req 25).
  - (rejected) `nfp-lookups → bls-stats`. BLS Req 3 and Req 18 already rejected the `nfp-lookups`
    geography and industry vocabularies, and a producer with no upward import is testable and
    packageable alone.
- `nfp-ingest` imports `bls_stats` and `nfp_lookups`. `nfp-vintages` imports all three.
- `nfp-download` is dissolved. Its FRED and ALFRED clients, its Chrome-impersonating
  `www.bls.gov` session, the `cesvinall` download, the per-release archived-page download and the
  embargo-line parse of archived news-release pages move into `bls-stats`'s HTTP core and seed
  path (Appendix A); the rest retires. ALFRED is a FRED API and the seed path (M8) needs it;
  keeping one FRED client behind would leave two in the workspace. `nfp-ingest`'s indicator fetch
  imports the FRED client from `bls_stats`.
  - (rejected) Keeping `nfp-download` as a FRED-only package: a one-module package that
    duplicates a client the producer must have.
- `nfp-lookups` keeps consumer reference data only: canonical paths for consumer artifacts, the
  panel schema, cyclical-indicator configuration, the government-intervention table, and the size-class
  rollups. Its industry, geography, series-ID, revision-schedule and benchmark-revision tables and
  its store and calendar schemas retire (Appendix A). Consumer code that needs BLS vocabulary
  imports it from `bls_stats`.
- No model package is in the workspace (it left on 2026-12-14). A future one imports no
  `bls_stats`.

The verification pass found no external consumer of `lowmason/bls-stats`: the only pin by that
name is in a former deployment environment's private hosting and is a different copy. The package
name is kept on merit.

**M2 — Repository, history and visibility** `(owner, D5)`.

- The bls-stats history is imported with `git filter-repo --to-subdirectory-filter
  packages/bls-stats` on a clone, then merged into this repository with
  `--allow-unrelated-histories`, the same tooling the September split used. Commit identities as
  they stand on `main` at `4ff11b1` are preserved. The public branch
  `archive/ideal-design-2026-08` (`663ba80`), which the Roadmap cites by name, is imported the
  same way as `bls-stats-archive/ideal-design-2026-08`, and the Roadmap's provenance line is
  re-pointed at it in the S0 fold-in.
- Root files the filter carries into `packages/bls-stats/` and their dispositions: `README.md`,
  the docs folder, `specs/`, `tests/` and `pyproject.toml` follow M13–M16; the nested `LICENSE`,
  `uv.lock`, `mkdocs.yml` and `.gitignore` are deleted (a root `LICENSE` is added, M14); the
  producer's fixture-capture script moves beside the relocated tests with its fixture path
  resolved from the package root (Appendix A); the member `pyproject.toml` keeps dependencies and
  the console script while tool configuration moves to the root.
- The merged repository stays private. After the merge commit lands on `main`, `lowmason/bls-stats`
  is archived read-only with its README replaced by a pointer to this repository. Its public
  history is not changed. Its local `gh-pages` branch was never pushed, so there is no public
  documentation site to retire.
  - (rejected) Deleting the public repository: nothing requires it, and the archive keeps the
    lineage citable.
  - (rejected) Keeping it live as a subtree mirror: a standing sync step that re-applies the
    public-repository content rules to every commit.
- The working tree of the bls-stats checkout must be clean before the import; its one unstaged
  deletion (`TODO.md`) is committed first. **Discharged 2026-09-22** by bls-stats `4366a0a`
  ("todo gone", pushed); the tree is clean, so S0 schedules no step for this.

**M3 — Two command-line interfaces.**

- `bls-stats` keeps the BLS Req 26 command set as amended by P11: `seed` is added (M8); nothing
  else changes. Exit codes keep BLS Req 26's semantics.
- `nfp-vintages` keeps `snapshot --as-of D [--grid-end E]` unchanged; keeps `status [--as-of D]`,
  which reads the bridge (M12) from S0 and is re-pointed at the producer's release ledger,
  findings and gap audit in S5 (M11), with its `--store URI` override removed then because the
  root comes from `NFP_STORE_URI` only; gains `indicators` (no options), which refreshes the FRED
  indicator store under `NFP_DATA_URI` (the former `update --only indicators`) and is the
  consumer's only write of source data outside the store (`snapshot` writes model-data snapshots
  under `NFP_SNAPSHOTS_URI`, M9). `update` and `watch` are removed `(owner, D2)`: forward capture
  is the producer's. Exit codes are unchanged: 0 on success, 2 on a usage error, 1 on any other
  failure.

### B. The seam

**M4 — What the consumer reads.**

The consumer reads three producer tables and nothing else in the model path:

| Table | Role for the consumer |
|---|---|
| `ces/observation` (BLS Req 18, as amended by P3, P4, P5 and P7; P6 changes what feeds it) | every CES-coded print, with ordinal, generation, release, vintage quality and construction metadata on the row |
| `ledger/release_event` (BLS Req 10, as amended by P1, P8) | the release ledger: what each release carried, when it was knowable, and whether that time was scheduled, observed, or taken from an archive |
| `ledger/benchmark_announcement` (BLS Req 7d, as added by P8) | the preliminary benchmark revision per supersector, NFP R5's preliminary pin |

- The consumer's reads are the producer's (BLS Req 23 as amended by P3): `ces_log(D, filters,
  strict)`, every `ces/observation` row with `knowledge_time ≤ D` that the mode admits, `deleted`
  rows included with their `change_kind`, from which the consumer builds NFP R6's slot arrays;
  `ces_as_of(D, filters, strict)`, the latest such row per key; and `release_events(program)` and
  `benchmark_announcements()` over the two ledger tables. Date semantics are P3's: a calendar-date
  `D` is the end of that day in `America/New_York`, which preserves the consumer's day-12
  convention.
- Diagnostics and evaluation code may read `store/observation` (native) through the producer's
  `as_of` helpers; the model path does not.
- The consumer never writes any producer table. Every writer of the store is a `bls-stats`
  command (BLS Req 26 plus `seed`, P11). `store/` and `ces/` rows are written only by `ingest`,
  `sweep`, `reparse`, `backfill`, `seed`, `ces derive` and `store cutover`, and compacted by
  `store maintain`; `raw/` by `ingest`, `sweep`, `calendar build|refresh` and `seed` (Req 8) and
  copied by `store cutover`; the ledger tables by those plus `calendar build|refresh`
  (`release_calendar`), `errata refresh` and `findings ack`; `ops/doctor/` by `doctor`.

**M5 — Amendments to the producer spec.** Each row changes the named BLS requirements; the change
is normative here and is folded into `specs/bls-stats-spec.md` in stage S0 as a dated note at each
requirement ("Amended by `specs/bls-stats-merge.md` P#"), not as a rewrite. Where a row names the
command, it writes `bls-stats seed`; the bare word `seed` in a row is Req 14's seed event and
provenance. String columns are typed "string" as Req 18 writes them.

| # | Amends | Change |
|---|---|---|
| P1 | BLS Req 8 (binding rule), Req 9 (`gaps`), Req 10, Req 13, Req 14 (Seed, N1 second and third bullets, Reads), Req 15 (N1 row), Req 17 (#8 sentence), Rollout note → Owner decisions #8, Out of scope (T52 bullet) | **Archive release events.** `release_event.release_kind` gains `archive`; `knowledge_time_source` gains `archive`; `knowledge_time_flags` gains `calendar_fallback`. Every event `bls-stats seed` writes is an `archive` event, except the `announcements` source (P8), whose events are `announcement` events dated from the archive. There is at most one `archive` event per (`program`, `knowledge_time`): its `release_event_id` is derived from that pair alone and every seed source that reaches the same release binds to it. **First written wins, per key:** a row of Req 11's key once recorded under an event is never rewritten; a later vintage of any source writes only rows for keys the event lacks (which is how the singlefile source fills behind the revisions CSV, and file Y−1 fills a Q1(Y) event behind file Y); a re-fetched vintage of the same artifact (a `cesvinall` republication) therefore adds nothing to an event its predecessor already supplied. `knowledge_time_source` is `archive` when the instant came from the archived release calendar, its fallback, or an announcement's dateline (M8; the flag distinguishes the fallback), `full_data_schedule` when it came from a QCEW full-data date, and `scheduled` for a QCEW release on or after 2025-06-04 (Req 17's era rule), with `scheduled_at` populated only when the calendar's `scheduled_at` supplied the instant and null otherwise; `first_observed_at` is the latest capture instant among the event's input vintages and `http_last_modified` is that vintage's validator, or null when the event has several inputs; the N2 block is trivially met. `t_max_period_code` and `t_max_ref_date` are the vintage's for `cesvinall` and ALFRED, and the release's quarter for QCEW. **Carriage** (used by P4, P5 and V7) is per cell and per seasonality. A `routine` or `archive` event carries a cell when the cell's (`seasonally_adjusted`, period) lies in the event's `expected_footprint`, computed per seasonality by Req 13's `footprint(kinds, t_max)`, or when the event wrote a native row for one of the cell's inputs; an `out_of_cycle`, `seed` or `announcement` event carries nothing (an `out_of_cycle` event's rows are corrections of existing carriages, P4). For an `archive` event `kinds` is `routine`, plus `benchmark` when `t_max_period_code` is M01 (Req 13), and `footprint` runs for it although `classify` does not; `expected_footprint` is null for `out_of_cycle` and `announcement` events; a quarter in a QCEW footprint carries its three monthly employment periods and its quarterly measures. `observed_footprint` keeps its Req 10 meaning and footprint divergence is not evaluated for archive events. Req 8's binding rule gains: an `archive` event writes `provenance = reconstructed` and takes `knowledge_time` from the event. Native counters on archive rows (Req 13): `revision` is assigned from the archive event's footprint exactly as for an observed release, so a `retrospective` singlefile row written at a quarter's first carriage takes `revision` 0; `benchmark` counts the program's recorded events with `benchmark` in `secondary_kinds` and `knowledge_time` ≤ the row's among archive events, and a CES archive event whose `t_max_period_code` is M01 carries `benchmark` in `secondary_kinds`; native counters on `seed` and `observed` rows keep Req 13's own rules (the Roadmap's Stage 6 question on where their count starts is Stage 6's), and continuity across `T₀` is P4's `benchmark_generation`, not the native counter. N1 is narrowed: its second bullet reads "Reconstructed rows take `knowledge_time` from their `archive` event (Req 8 as amended), whose instant comes from Req 17's era rule for QCEW and from M8's archived release calendar, its fallback or the announcement dateline for CES"; its third bullet reads "no `seed` row and no Req 17 row ever takes `knowledge_time` from a news-release date, scraped or from the calendar; an `archive` or `announcement` event may take it from `ledger/release_calendar.scheduled_at` as populated by M8's archived release calendar, from `ledger/release_calendar.full_data_available_date` as populated from the QCEW schedule page, its web-archive captures or the archived index pages' full-data column (Req 17's one-page exception and Owner decision #8 are widened to those three sources), from M8's fallback, or from an archived announcement page's dateline, and from no other news-release source". T52 stands for `observed` and `seed` rows; the Out of scope bullet citing T52 gains "except the archive events of `specs/bls-stats-merge.md` P1/M8". Req 15's N1 row reads "`knowledge_time` source for seed and reconstructed rows (seed and archive events)". Req 9's `gaps` treats neither a calendar row before the program's `T₀` nor one whose date supplied an `archive` event's instant as an expected live release. `seed` keeps Req 14's meaning and row set, the full published history at `T₀`; archive rows precede it in `knowledge_time`: `bls-stats seed` creates no event with `knowledge_time ≥ T₀`, skips the vintages that would need one and lists them in its report; at `D ≥ T₀` the Req 14 argmax returns the seed row for every key it covers, and archive rows serve reads at `D < T₀` and keys the seed lacks. |
| P2 | BLS Req 8 (in-scope artifacts; `file_vintage` columns; binding on re-parse), Req 9 (sweep scope; parse-diff-commit-derive), Req 11 (transaction id; `current_state` roll-forward and differ; N6), Req 15 (exhaustiveness sentence), Req 17 (At seed), Req 25, Req 26 (`reparse` row; `backfill`), Rollout note (cut-over step 5), BLS V19 | **Seed inputs are artifacts.** The in-scope artifact list gains the CES vintage triangle files (`cesvinall`), the per-program news-release archive index pages and the archived news-release pages they link (a seed-path source of `ledger/release_calendar` rows, Req 10), the web-archive captures of the QCEW schedule page (artifact key: the capture URL), the archived preliminary-benchmark announcement pages (P8, M8), and each ALFRED response `bls-stats seed` uses (artifact key and logged URL: the request URL with its credential parameters removed; the archived bytes are the response body); the QCEW singlefile archives are already listed. All are archived before parse. `file_vintage` gains `artifact_class` (string) ∈ {`observed`, `seed_input`}: `observed` for every vintage `ingest`, `sweep` or `calendar build|refresh` archives, `seed_input` for every vintage `bls-stats seed` fetches. A seed input's `release_event_id` stays null and its rows bind to archive events through the row-level `release_event_id`; one archive event may have several seed-input vintages. Req 9's `sweep` does not cover `seed_input` artifacts, and its parse-diff-commit-derive sentence gains "except `seed_input` artifacts, which only `bls-stats seed` fetches and parses" (a `cesvinall` republication is captured by the next `bls-stats seed --source cesvinall`, not by `sweep`). `reparse` selects `artifact_class = observed` only (Req 8's binding-on-re-parse bullet and Req 26's `reparse` row gain "except `seed_input` vintages"). Req 15's matching sentence gains "except `seed_input` vintages, which are never matched and raise no `unexplained_mutation`; an `archive` event never carries `correction`". The first cycle's QCEW revisions-CSV vintage is not bound to the seed event by `backfill` (its `parse_state` is `skipped`); `bls-stats seed --source revisions-csv` adopts that archived vintage by artifact key as `seed_input`; later CSV vintages `ingest` fetches are `observed`, reconciled only, never parsed into rows (Req 17 unchanged). Req 11's application-transaction id for seed commits is keyed on (`file_vintage_id`, `release_event_id`), one commit per (seed-input file vintage, archive event); with P1's per-key first-written-wins rule that makes `bls-stats seed` idempotent. Req 11's `current_state` roll-forward is the Req 14 argmax over (`knowledge_time`, `file_vintage.sequence`) and, like the differ, ignores `reconstructed` rows; keys only archive rows hold never enter `current_state`, so no `deleted` row can arise from them, and reconstructed rows reach `ces/` only through replay (P6). `change_kind` on archive rows is assigned in `knowledge_time` order within one chain per `vintage_quality`: the earliest archive vintage of a period in its chain writes `first_print`; a later vintage writes a row only where Req 11's differ would (a value, footnote or suppression change) against the preceding row of the same chain, with Req 11's `change_kind` and `prev_value` from that row (at a quarter's first `retrospective` carriage the preceding row of any quality); the N6 window check evaluates three chains, `exact` reconstructed rows, `retrospective` reconstructed rows, and `observed` with `seed` rows, each in `knowledge_time` order, and the seed row keeps `first_print`. `bls-stats seed`'s refusals (the missing seed event, M8's window and precedence blocks) are command errors (exit 1) outside `ledger/finding`; Req 15's exhaustiveness sentence gains "rules of `bls-stats seed` are stated in `specs/bls-stats-merge.md` M8". Req 17's "At seed" paragraph reads "At seed (`bls-stats seed --source revisions-csv`), records commit as `provenance = reconstructed` under one `archive` event per QCEW release"; Req 8's seed-event exception for Req 17 rows is deleted; cut-over step 5's sentence on re-parsing the seed event's revisions-CSV vintage reads "`store cutover` invokes `bls-stats seed` for `seed_input` vintages under their copied archive events, in a mode that writes no `release_event` rows", and BLS V19's comparison covers reconstructed rows. Req 17's post-`T₀` reconciliation is unchanged. Req 25 vendors one more file, a per-program default release time of day in `America/New_York` with MANIFEST provenance, used only where no archived page supplies a time; the invariant-27 test allowlists that file. |
| P3 | BLS Core principle (observation-store sentence), Req 11, Req 14, Req 17, Req 18, Req 23, Req 28 | **Vintage quality, strict reads and the log read.** BLS's Core principle sentence reads "The observation store holds only what BLS published, as it stood each time it was observed or as an archived vintage source records it, labelled by `vintage_quality`." `vintage_quality` ∈ {`exact`, `retrospective`} (string) is added to `store/observation` and `ces/observation` (NFP R7). `exact`: the value is the one BLS published at the row's release. `retrospective`: a later-published level stamped with an earlier release's `knowledge_time`. `observed` and `seed` rows are `exact`; `reconstructed` rows are `exact` or `retrospective` per M8's table; a CES-coded cell is `exact` when every input is `exact`, else `retrospective`. Strict reads (`as_of(D, program, strict=True)`, `ces_as_of(D, filters, strict=True)`) admit `exact` rows only, of any provenance; non-strict adds `retrospective`. Req 14's Reads sentences "When `D ≥ T₀` it admits `observed` and `seed` rows" and "`strict=False` also admits `reconstructed` rows" are replaced by that quality rule, and its clause "returns nothing when `D < T₀`" is withdrawn; Req 23's analogue sentence is replaced by P6. The quality filter is applied before the Req 14 argmax: strict returns, per key, the latest `exact` row with `knowledge_time ≤ D`; `deleted` rows are dropped after the argmax as Req 14 states. Req 17's "visible only to non-strict native reads" is struck. Req 23 gains `strict` on `ces_as_of` and a second read, `ces_log(D, filters, strict)`: every `ces/observation` row with `knowledge_time ≤ D` that the mode admits, `deleted` rows included with their `change_kind`. In every reader a calendar-date `D` means the end of that day in `America/New_York`; an instant is used as given. Req 28's strict trap reads: for every seed key `as_of(T₀ + ε, strict=True)` returns the seed row (`knowledge_time = T₀`); keys the seed lacks may return `exact` archive rows, so the count is at least the seed row count. Req 28's as-of property reads "per mode: the maximum-`knowledge_time` row ≤ `D` among the rows that mode admits". |
| P4 | BLS Req 18; Req 13 (for `ces/` only) | **Ordinal, generation and release on CES-coded rows.** `ces/observation` gains `release_event_id` (string: the source-program event under which the row was written, the event that triggered Req 23's incremental derivation or the replayed event; `input_release_event_ids` stays), `print_ordinal` (Int16) and `benchmark_generation` (Int16). A *carrying event* of a cell is a `routine` or `archive` event that carries the cell (P1). For a cell with at least one carrying event before `T₀` (every cell of a program with an archive source, M8): `print_ordinal` is NFP R1's ordinal, zero-based, the number of carrying events of the cell with `knowledge_time` before this row's. A resumption release therefore carries each skipped period at its next ordinal (October and November 2025 both at 0 under the 2025-12-16 event) and a restatement keeps counting. A row written under an `out_of_cycle` event, with or without `correction`, is not a new print: it takes the `print_ordinal` and `benchmark_generation` of the cell's latest earlier carriage row (the row it corrects) and supersedes it in NFP R6's slot by `knowledge_time`. `benchmark_generation` is NFP R3's β: the count of the program's recorded events with `benchmark` in `secondary_kinds` and `knowledge_time` ≤ the row's, applied to every cell the event carries, routine slots included; both are computed at derivation from `ledger/release_event`, which is why `ces derive --rebuild` follows seeding (P6). Under the seed event a `ces/` row is written for every cell (`first_print` where the cell has no earlier row, else `revised` or `republished` per its value): it re-observes the cell's last print, taking `print_ordinal` n − 1, where n is the number of the cell's carrying events with `knowledge_time` before `T₀`, and `benchmark_generation` as counted at `T₀`, so a live carriage after `T₀` continues the count (V14); this equals the cell's latest carriage row's counters where such a row exists. For a cell with no carrying event before `T₀` (n = 0: JOLTS, BED and any key the archives lack), `print_ordinal` and `benchmark_generation` are the input row's native `revision` and `benchmark` (Req 13, structural rather than membership-derived; a later archive source for the program replaces them through `ces derive --rebuild`), and a consumer must not build NFP R6 slots from such cells. Native `store/observation` keeps Req 13's `revision` and `benchmark`; `revision` keeps its footprint-stage meaning and differs from `print_ordinal`. Invariant: a cell's carriage rows (P5) are one per carrying event, so `print_ordinal` on a carriage row equals the number of the cell's earlier carriage rows. |
| P5 | BLS Req 18, Req 23 | **Republished rows on the CES-coded table** `(owner, D6)`. `change_kind` on `ces/observation` gains `republished`: a cell that a carrying event (P4) carries, or which the seed event re-observes (P4), and whose value, completeness, `scope_deviation` and `construction_id` are unchanged from its previous row writes a `republished` row at that event's `knowledge_time`, with `prev_value = value`, `print_ordinal` and `benchmark_generation` per P4, and the previous row's construction metadata; an `out_of_cycle` event, which carries nothing, never yields one. Req 23's write rule "A row is written only when the value, completeness, `scope_deviation` or `construction_id` changes" gains "or when P5's `republished` condition holds", and its input rule "A cell's `knowledge_time` is the latest `knowledge_time` among its inputs" reads "is the carrying event's `knowledge_time`, which is never earlier than any input's". Consequence: a cell's carriage rows correspond one-to-one to the carrying events of its period (the seed row, under a non-carrying event, stands outside that count), so NFP Verification 7's generation count is a row count; the model's ordinal is `print_ordinal`. (rejected) `republished` rows on `store/observation`: Req 11's changed-cells rule stands; QCEW republishes whole years at every release. |
| P6 | BLS Req 17, Req 23, Req 24, Req 25, Req 28 | **Reconstructed rows feed the CES-coded layer.** Req 23's "Only `observed` and `seed` native rows feed the CES-coded layer. Reconstructed rows never do, so no CES-coded row carries a `knowledge_time` before the source program's `T₀`" is replaced by "Rows of every provenance feed the CES-coded layer; a cell's `vintage_quality` follows P3; a CES-coded row may carry a `knowledge_time` before `T₀` when its inputs do." Req 23's "newest recorded event" means newest by `knowledge_time`. Derivation, incremental and replay, selects each input non-strict (the latest row of any `vintage_quality` with `knowledge_time` ≤ the event's) and labels the cell per P3; strictness is a read-time filter on `ces/` only. `bls-stats seed` runs no derivation; after seeding, `ces derive --rebuild` replays the seeded sources (stages S3–S4). Req 17's "They never feed the CES-coded layer (Req 23)" is struck. Req 28's test "(Req 23) Reconstructed native rows never produce CES-coded rows" is replaced by "(Req 23) A CES-coded cell whose inputs include a `retrospective` row is `retrospective` and is never returned by a strict read." Req 24's CES row gains: a CES release before 2023-02-03 takes the NAICS vintage in force at that release, from a vendored CES NAICS-adoption table (release date → NAICS vintage; Req 25 vendors it with MANIFEST provenance), as a label only, and `naics_vintage` may take `2002` and `2007` on CES rows as labels with no structure file vendored (BLS Out of scope unchanged); CES relabels use no NAICS structure file, so Req 24's mapping-build existence check does not apply to them. Req 24's QCEW and BED start dates (2011 Q1) are unchanged: QCEW archive rows before 2011 Q1 are native-only. |
| P7 | BLS Req 18, Req 21, Req 23 | **Construction rename** `(owner, D6)`. The `ces/observation` column `provenance` ∈ {`published`, `derived`} is renamed `construction` ∈ {`relabel`, `derived`}, so that `provenance` has one meaning across the store (Req 11's {`observed`, `seed`, `reconstructed`}). Req 21's two "`provenance = published`" annotations read "`construction = relabel`"; Req 23's read rule "including both `published` and `derived` rows" reads "both `relabel` and `derived`". |
| P8 | BLS Req 7d, Req 8 (in-scope artifacts; binding rule), Req 9, Req 10, Req 13, Req 15, Req 16, Rollout note (cut-over #13 and step 4), BLS V19 | **Preliminary benchmark announcement.** The news release BLS issues each August or September with the preliminary benchmark revision by supersector joins the in-scope artifact list (that part lands with the capture plane in S1; captured announcement vintages stay `skipped` until the parser lands in S4). For this artifact the news release is the data artifact, so invariant 23 is not engaged. It binds to its own release event of a new primary kind `announcement`: `t_max_*`, the footprints and `secondary_kinds` are null; its `knowledge_time` resolves by Req 10's observed rule (calendar `scheduled_at` within tolerance, else `first_observed_at`, flagged `late_artifact` only when a schedule existed); it is exempt from Req 13's `classify` and `footprint`, from Req 15's errata matching (no `unexplained_mutation`) and from Req 16. Req 9's sentence "A vintage with no due release has primary kind `out_of_cycle` and goes through the errata match" and its parse-diff-commit-derive sentence, and Req 8's binding rule, gain "except an `announcement` artifact, which is parsed into `ledger/benchmark_announcement` only". Archived announcement pages are also a seed source (M8, landing with this row in S4): each binds to an `announcement` event with `knowledge_time_source = archive`, identified by (`program`, `announcement`, `knowledge_time`), carrying nothing and running no footprint (P1). Its 7d line is `ledger/benchmark_announcement/  # specs/bls-stats-merge.md P8`, unpartitioned; it joins the ledger tables the cut-over copies row for row and BLS V19 compares by row count. Columns: `release_event_id` (string), `benchmark_year` (Int16: the QCEW data year consumed), `industry_type` (Req 18's vocabulary, as the announcement labels the row), `industry_code` (8-digit CES code as a string), `seasonally_adjusted` (Boolean), `value` (Float64, thousands: the published preliminary revision to March of `benchmark_year`, signed). **Key:** (`release_event_id`, `industry_type`, `industry_code`, `seasonally_adjusted`); write-time validation follows Req 18. It writes no `store/` or `ces/` row. Consumer: NFP R5's preliminary pin. |
| P9 | BLS Out of scope, Req 14 (Legacy store), BLS V12, BLS F3 | **Out of scope narrowed.** "ALFRED and Philadelphia Fed cross-checks (T55)" reads "Philadelphia Fed cross-checks (T55); ALFRED as a cross-check". The bullet "Backfilling pre-`T₀` vintages from external vintage sources (ALFRED, BLS's published vintage files)" is removed: those sources are seed-path inputs under M8. The bullet "Retiring the `bls-stats-aggregation` repository and migrating downstream consumers such as the consumer packages" keeps its first half; its second half is this spec. Req 14's Legacy-store bullets read "Pre-`T₀` history is the seed plus the archive rows `bls-stats seed` writes (`specs/bls-stats-merge.md` M8)"; BLS V12's and BLS F3's closing sentences on external vintage sources are struck. |
| P10 | BLS Req 7a; Req 27 (dotenv item; `AWS_ENDPOINT_URL`); AB §14.2 (configuration, retained by Req 27) | **Configuration.** Req 7a gains: "The store root is `NFP_STORE_URI`, a local path or `s3://bucket/prefix`, default `data/store` under `NFP_BASE_DIR`." This closes the Roadmap's Stage 3 in-code-not-in-spec item for `BLS_STORE_URI`, which is renamed. Req 27's dotenv item reads "the repository-root `.env`, loaded once by each CLI entry callback; the settings loader reads `os.environ` only"; `.project.env` retires; AB §14.2's `./data/store` default resolves under `NFP_BASE_DIR`; `FRED_API_KEY` joins the configuration table. Req 7a's "`AWS_ENDPOINT_URL` stays for test doubles only" is struck: the variable is retired (P11 passes the double's endpoint programmatically and `real_store` runs target the real root). `BLS_API_KEY` and `BLS_LOG_LEVEL` are unchanged. *Amended 2026-09-28 by ADR 0001 (owner), applied at merge stage S2.2c (plan 32):* the default stays `data/store` under `NFP_BASE_DIR`; the repository-root `.env` sets `data/dev-store`, a clone of the live root, and only the runner worktree's own `.env` names the live root (M10 as amended). |
| P11 | BLS Req 26, Req 28 | **CLI and tests.** Req 26's Added table gains `seed --program P [--source S] [--dry-run] --report PATH` (M8), owning the `archive` events of Req 14 as amended by P1 and Req 17 as amended by P2. Nothing else in Req 26 changes. Req 28's marker definitions and test location follow M13; its S3-test-double tests for `doctor` and `store cutover` run unmarked against the in-process double M14 names, bound to a loopback address and passed to the client programmatically, and the M13 choke exempts that loopback endpoint and blanks only environment-sourced values. |
| P12 | BLS Req 27, Req 15 (Degradability), BLS V1, Req 8 (transport) | **Transport.** Every `www.bls.gov` request (HTML pages and the files that host serves: `cesvinall.zip`, the QCEW revisions CSV, the P8 announcement, `bls.ics`, schedule, archive and errata pages) uses the Chrome-impersonating session unconditionally, because the host's blocking is intermittent and a passing plain fetch proves nothing; every other host (`download.bls.gov`, `data.bls.gov`, `api.bls.gov`, the FRED API) keeps `httpx` with the descriptive User-Agent carrying `BLS_CONTACT_EMAIL`, which the flat-file host requires. BLS V1 still records the status each host returns, but its 403 branch no longer reopens T47 or I §7.2. The producer's HTTP core also hosts the FRED and ALFRED clients (M1), which are Req 8 artifact transports for the seed path. |

**M6 — Re-homing of the consumer spec.** Each NFP requirement is classified once. In stage S0 the
classification is appended to the requirement's indicator line as
"· **Merge (2026-09-22):** *disposition* — `specs/bls-stats-merge.md` M6", and the **Rebuild**
indicator is retired from the Indicators section and from every requirement's line: the consumer
performs no rebuild. The same fold-in replaces NFP Indicators' sentence "One schema change carries
everything. R1 changes row identity; R2, R3, and R7's label ride on the same rebuild, and nothing
else touches stored values" and the Ranked summary's "R1, R2, R3, and R7's label share one schema
change and one rebuild" with "R1, R2, R3 and R7 are supplied by the producer
(`specs/bls-stats-merge.md` M6)".

| NFP | Disposition |
|---|---|
| R1 release ledger, release-keyed identity | Supplied by the producer (`ledger/release_event`, BLS Req 10; P1; P4; P5), with departures recorded at R1: rows are keyed by `knowledge_time` (BLS Req 11, Req 18) with `release_event_id` as a row attribute, so identity is release-keyed where events are unique per instant, which P1 guarantees for archive events and the consumer assumes for live ones by treating rows at one `knowledge_time` as one release; there is no supersedes link (a correction row takes the ordinal of the row it corrects and supersedes it by `knowledge_time`, P4; NFP Verification 6 holds without a link); β lives on rows (P4), not on the event; a re-send with a different value is written under an `out_of_cycle` event and flagged `unexplained_mutation` unless an errata row matches, in which case it carries `correction` (BLS Req 15); the audit copy of the calendar-derived date is dropped. R1's one-based wording ("up to and including this one") is read zero-based per P4. |
| R2 dating by carrier release | Supplied by the producer: `knowledge_time` resolution (BLS Req 10) plus P1 for archive-dated rows. The consumer reports, by joining `release_event`, the share of fallback-dated rows (`release_kind = archive` with `calendar_fallback`) and, separately, of live `late_artifact` rows. |
| R3 benchmark basis and generation on every print | Supplied by the producer: `benchmark_generation` on every `ces/` row (P4) and `republished` rows (P5). The generation's name in text is the QCEW data year consumed (BLS Req 13). |
| R4 basis-consistent cohort growth | Consumer, with a departure recorded at R4: the cohort key is (`source`, `geographic_type`, `geographic_code`, `industry_type`, `industry_code`, `seasonally_adjusted`, `print_ordinal`, `benchmark_generation`), and R4(a)'s same-ordinal pair on both bases is realised as the benchmark event's row for p−1 when that row's `print_ordinal` is at or above the program's routine print count (a restatement) together with its `prev_value` (the same ordinal on β−1); when the benchmark event is itself a routine carriage for p−1 (as after a shutdown), the case routes to R4(b)'s masked splice. |
| R5 benchmark wedge, final and preliminary | Consumer for the final wedge: from `revised` or `republished` rows under an event with `benchmark` in `secondary_kinds`, dated at that event; the restated March is that of the data year that names generation β (BLS Req 13: the benchmark carried by January of Y is the Y−1 benchmark). Producer for the preliminary source, live and archived (P8, M8; both from S4). |
| R6 every knowable print, release-derived ranks, state carry | Consumer, unchanged in substance, built from `ces_log` (M4). Ordinals are `print_ordinal` (P4); ledger membership is the row set (P5); slot k at `D` holds the latest row with `print_ordinal = k` and `knowledge_time ≤ D`; an origin at which no release occurred has no event and no row, hence a mask; NFP's "provenance b = 0" is `print_ordinal` below the program's routine print count (3 for CES), not the store's `provenance` column, and rows at or above that count are masked from the slots (a slot row may carry a later `benchmark_generation` than its neighbours, which R4's basis check handles). The diagonal stays available as a derived view. After an `out_of_cycle` correction the corrected row takes the ordinal of the row it corrects and supersedes it in the slot by `knowledge_time` (P4), so the consumer's slot test covers NFP Verification 6 beside V4. |
| R7 vintage quality, exact and retrospective tracks | Supplied by the producer (P3), with a departure recorded at R7: the exact track is gated by the quality filter, not by transaction time, and knowability on both tracks is `knowledge_time`, which for `exact` rows is a publication instant or, for rows flagged `calendar_fallback` or `late_artifact` and for seed rows, a later bound on it; NFP R7's and Verification 5's "transaction time" read on `knowledge_time`. The pseudo-real-time track is `strict=False` with the label carried into the snapshot; every backtest artifact names its track (V8). R7's open marker is discharged by M8's source table together with BLS V3 and this spec's V13. |
| R8 live capture appends every revision | Supplied by the producer: BLS Req 11's append-only log and `ingest`. The consumer's forward capture is removed (M3). |
| R9 metadata replaces the fixed schedule | Consumer, unchanged. Tier is `print_ordinal` for `exact` rows and `vintage_quality` for `retrospective` rows; month position, quarter identifier and seam indicator are computed from `ref_date` and `period_code`. The multiplier table is re-derived from public revision series as documentation only. |
| R10 both adjustment states, tagged | Consumer, unchanged; `seasonally_adjusted` is on the row and the factor vintage is the row's `release_event_id`, for `republished` rows included. |
| R11 published precision | Consumer for the read path, verification via V6: the consumer records per-node precision from the seed report and hands the model a rounding floor per observation in the snapshot. Values are Float64, compared numerically and never rounded except BLS Req 21's average-weekly-wage recompute (whole dollars). The description change is R15's. |
| R12 NAICS 2022 bridge | Supplied by the producer on R12's invariance branch: BLS Req 24's recorded finding that no NAICS 2012→2017 or 2017→2022 link crosses a CES sector is the recorded check for every cell the producer derives, and `naics_vintage` (Req 24 as amended by P6) labels the classification each row was published under; QCEW before 2011 Q1 is native-only. NFP Verification 3's residual-band break test stays a consumer test, and a break would need a Req 24 amendment outside P1–P12. |
| R13 targets | Consumer, with a departure recorded at R13: its ingest-as-canonical branch is not taken (the producer stores levels only, BLS Req 11, Req 18); NFP Verification 4's equality check runs once in the seed report (M8) and any mismatch is recorded there, not as a `ledger/finding` row; the level difference is the canonical target on both branches. Pairing is same-release by `release_event_id` where the event carries p−1 (ordinals 0 and 1 under every routine event; every ordinal under a benchmark event, where the partner is the restatement row); where it does not (the ordinal-2 target under a routine event, whose footprint stops at `t_max−2`), the partner is p−1's latest row with `knowledge_time` ≤ the event's, read by `ces_as_of` at that instant, which is its ordinal-2 row on the same basis. |
| R14 suppressed size cells by raking | Moves from "store build" to `nfp-ingest`, over BLS Req 18's stable downstream contract columns `scope_deviation`, `suppressed_members` and `not_derivable_reason`, plus `n_suppressed` and `establishment_completeness`, which this consumer also reads. The separate logging-imputation repository reads the same contract for a different purpose; both are consumers and neither feeds the producer. |
| R15 description corrections | Docs, unchanged. |

NFP Rollout note: the paragraph "One rebuild, deliberately promoted" is replaced in full by "The
consumer performs no rebuild; the one re-baseline of golden A1 and golden A2 happens in stage S5
against the producer's store, with every difference attributed (`specs/bls-stats-merge.md` V8)."
The paragraph "The legacy model keeps running" holds: on the bridge (M12) until V8, then on R6's
derived diagonal from the new reader; its contract-version bump is V9.

**M7 — Vocabulary crosswalk at the consumer.** The consumer adopts the producer's vocabulary
outright; no compatibility layer translates in either direction.

| Consumer today | Producer |
|---|---|
| 2-digit `industry_code` (`00`, `05`, `06`, `07`, `08`, `10`–`80`, `23`/`51`/`81`; `42` = wholesale; `07` defined but never stored) | 8-digit CES codes as strings with leading zeros (BLS Req 18–19); `41420000` wholesale, `42000000` retail; single-sector supersectors emit a `supersector` and a `sector` row with the same code |
| `industry_type` ∈ {`total`, `domain`, `supersector`, `sector`} with `05` as `total` | `industry_type` ∈ {`total`, `total_private`, `domain`, `supersector`, `sector`, `unclassified`} |
| `ownership` column | none; encoded in the node (`00000000`, `05000000`, `90000000`) |
| division codes `01`–`09`; Puerto Rico in region 3 / division 05 | division codes `1`–`9`; territories excluded (BLS Req 3) |
| `size_class_type` ∈ {`total`, `small`, `medium`, `large`}, all-sizes as null or `0` | `size_class_type` ∈ {`all`, `qcew_establishment`, `jolts_establishment`, `bed_firm`}, codes verbatim (BLS Req 5, 18); small, medium and large are consumer-side rollups over native codes `1`–`9` |
| `vintage_date` (Date, schedule-derived) | `knowledge_time` (instant) and `release_date` (ET date) on the row; `release_event_id` binds the release. The consumer's panel schema carries `release_date` in place of `vintage_date` |
| `revision`, `benchmark_revision` (panel: `revision_number`) | `print_ordinal`, `benchmark_generation` (P4), carried into the panel schema under those names, with `vintage_quality` beside them |
| `revision_number = -1` level-only restatement row | none; a restatement is a `revised` or `republished` row under a benchmark event; the basis is `benchmark_generation` |
| `-1.0` employment sentinel for shutdown-skipped slots; interior-gap error | none; an absent ordinal at `D` is a mask (NFP R6) |
| raw covered totals for `00` and `05` | scope-adjusted constructions (BLS Req 20–21): `0/10 − 5/11 + 5/1133 − 5/814` and `5/10 − 5/11 + 5/1133 − 5/814`, with `scope_deviation` when a term is undisclosed |

The last row changes stored QCEW levels and therefore the QCEW–CES coverage residual the model
absorbs. Golden A1 and golden A2 re-baseline once (V8) with that difference attributed.

**M8 — Seed path** `(owner, D2)`. The producer gains the historical reconstruction that today lives
in the consumer packages, as `bls-stats seed`. It writes native rows with
`provenance = reconstructed` under `archive` release events (P1, P2); the CES-coded layer derives
from them like any other rows (P6).

**Inputs, dating and quality.**

| Source | Program | Reach | Event grain and `knowledge_time` | `vintage_quality` |
|---|---|---|---|---|
| CES vintage triangle files (`cesvinall`) | `ces` | every monthly vintage from 2003 to `T₀` | one `archive` event per monthly vintage; the triangle's vintage row is keyed by its `t_max` month, and its release is the archived-calendar entry whose reference month is that `t_max` (the news-release title), never the calendar month of the row; a row whose own `t_max` column holds the file's `-1` sentinel is not a published vintage and is skipped and reported, and `-1` elsewhere is read as null | `exact` |
| ALFRED real-time series for CES national | `ces` | from the release after the last `cesvinall` vintage to the earlier of `T₀` and the first M01 (benchmark) release after that vintage | one `archive` event per ALFRED vintage date; the archived release calendar's `scheduled_at` on ALFRED's `realtime_start` date; where the calendar has no entry, the end of that day in `America/New_York`, flagged `calendar_fallback` | `exact` |
| QCEW yearly singlefiles | `qcew` | every year from 2003 through the year before `T₀`, and the file of the year of `T₀` for the rows that ride the revisions-CSV source's events; CES-coded from 2011 Q1 (BLS Req 24) | one `archive` event per (yearly file vintage, quarterly release of that year), carrying Req 13's active snapshot for that release (Q1 → five quarters, Q2 → two, Q3 → three, Q4 → four), the earlier quarters' values coming from their own years' files; `knowledge_time` is that release's full-data instant per Req 17's era rule: from 2012 Q1, the schedule page's full-data date, or its single date where it gives one (Req 25, V13); before 2012 Q1, the news-release date the archived news-release index page gives, in its table (2007 Q3–2011 Q4) or in its links' file names (2003 Q1–2007 Q2), read as the same-day full-data date (V13), all captured through Req 8; a quarter with no recoverable date is not committed (Req 17). Releases of the year of `T₀` that precede `T₀` get their events from the revisions CSV only, and the per-industry rows those events take from a file last written for them (the 2025 file's terminal prints, the 2026 file's first print) ride them, as the by-size rows do | `retrospective` (the file holds the latest level, not the first print), but `exact` for the rows an event takes from a file last written for that event's release: each year's terminal prints from 2017's and 2019–2025's files, and 2026 Q1's first print (V13) |
| QCEW revisions CSV | `qcew` | every record from 2017 Q1 in Req 3's scope: each is attributed to a release by its print column (BLS V3); the grain is the total-covered cell (own 0, industry 10, agglvl 10 or 50, size 0) of the US, the 50 states and DC, in five measures: 52 `unit_key`s (Req 17). The CSV's Puerto Rico and Virgin Islands records stay in the raw archive only (Req 3) | one `archive` event per QCEW release; Req 17's era rule | `exact` |
| QCEW Q1 by-size files (`{year}_q1_by_size.zip`) | `qcew` | Q1 of every year from 2003 through the year of `T₀` (`own_code` 5; agglvl 21–26 and 61–64) | no event of its own: a year's Q1 rows ride the singlefile source's event for each release that carries that Q1 (Req 13's five prints: its year's four releases and the next year's Q1 release), or the revisions-CSV source's for a release in the year of `T₀` | `retrospective`, but `exact` for the rows an event takes from a file last written for that event's release: Q1's terminal print from 2017's and 2019–2025's files, on the next year's Q1-release event, and 2026 Q1's first print, on its own (V13) |
| Archived preliminary-benchmark announcement pages (web-archive captures of BLS's preliminary-benchmark page, one per year) | `ces` | every capture from the earliest available; lands in S4 with P8 | one `announcement` event per capture (P8); the instant is the end of the page's dateline day in `America/New_York`, flagged `calendar_fallback`; writes `ledger/benchmark_announcement` rows only | — |

*Amended 2026-09-27 at merge stage S2.4 (plan 31; owner, 2026-09-27):* V13's record
(the S2.4 findings record) sets the QCEW rows. The revisions CSV's grain
is BLS V3's, 52 total-covered `unit_key`s, and its cells are `exact` from 2017 Q1. The singlefiles
are dated before 2012 by their news releases, read as the same-day full-data date. The Q1 by-size
files ride the singlefile source's events that carry their Q1. A row an event takes from a file last
written for its release is `exact`: each year's terminal prints from 2017 to 2025 but 2018, and 2026
Q1's first print; other per-industry values stay `retrospective` before `T₀` (NFP Verification 1).
The Wayback captures are recorded, not a source (D4).

- **Precedence and order.** Every source requires the program's seed event (`T₀`, Req 14): an
  invocation with no seed event is a block (exit 1) and commits nothing. `--source revisions-csv`
  commits before `--source qcew-bulk` for any year from 2017: `bls-stats seed --source qcew-bulk`
  refuses years from 2017 unless the revisions-CSV source is committed for the program, and where
  a committed `exact` row exists for a (cell, release) it writes no singlefile row for that key, so
  the retrospective track shrinks to what remains (NFP R7); `--source revisions-csv` refuses where
  a `retrospective` row already exists at a key it would write. The ALFRED window starts at the
  release after the last `cesvinall` vintage, and a later `cesvinall` vintage writes nothing for a
  key an ALFRED vintage already committed (P1's per-key rule), so `cesvinall` and ALFRED never both
  supply one (key, release). Req 11's key is unchanged and a Req 14 argmax never sees two rows of
  one key at one `knowledge_time`.
- **Archived release calendar.** Release dates for `cesvinall`, ALFRED and announcement vintages
  come from the news-release archive index pages BLS keeps per program, scraped by the producer's
  existing calendar builder (`calendar build`) under P12's transport and captured through Req 8
  (P2), and parsed into `ledger/release_calendar` with `scheduled_at`; `calendar build` also
  captures the linked news-release pages and takes the time of day from their embargo line (new
  parsing: the migrated parse yields the date today), else from the vendored default-release-time
  file (P2), never from a code constant. `calendar build` writes those rows; `bls-stats seed`
  writes no `release_calendar` row, and a fallback-dated event carries `calendar_fallback` with a
  null `scheduled_at`. For a `cesvinall` vintage no calendar entry covers, the fallback is the end
  of the last calendar day of the month following its `t_max` month in `America/New_York`; an
  ALFRED vintage's fallback is its row's day-end rule; an announcement's is its dateline (inputs
  table); never the first of the month. This is the scoped exception P1 names.
  - (rejected) ALFRED as the full CES history: fine sectors and domain `08` have no ALFRED archive
    before 2011-03, and `cesvinall` reaches 2003.
  - (rejected) Synthesising per-industry QCEW vintages from national revision ratios (NFP Appendix
    A.1's rejection of merged point V18 stands).
- **ALFRED extraction rule** (verified in the ALFRED design, carried unchanged):

  | Parameter | Value |
  |---|---|
  | ordinals kept | 0, 1, 2 = first, second, third appearance of a reference month in vintage order; no value de-duplication |
  | first-appearance bound | a reference month is kept only when its first appearance is at most 70 days after `ref_date`; otherwise all three ordinals of that month are back-history artifacts and are dropped |
  | series resolution | alias-first, title-verified |

  The rule yields ordinals 0–2 only, so the window ends before the first benchmark release (reach
  column); a benchmark release inside a requested window is a block. BLS republishes `cesvinall`
  after each benchmark, so the window is expected to be empty once that republication is seeded.
  - (rejected) Extracting benchmark restatements from ALFRED's real-time intervals: more
    machinery for a window that closes on its own each February.
- **Command.** `bls-stats seed --program P [--source S] [--dry-run] --report PATH`.
  `P` ∈ {`ces`, `qcew`}; `S` ∈ {`cesvinall`, `alfred`, `qcew-bulk`, `revisions-csv`,
  `announcements`}, omitted meaning every source for `P`; any other `P`, or an `S` that is not a
  source of `P`, is a usage error (exit 2). `--report PATH` (a local path or URI) is required and
  receives the seed report (below); under `--dry-run` it receives instead, per source, the events
  the run would create (existing events marked as such) with their `knowledge_time` and quality,
  the row counts per event, and the vintages skipped for `knowledge_time ≥ T₀`; a dry run archives
  its inputs through Req 8 (idempotent by hash) and commits nothing. The command writes `raw/` and
  `ledger/fetch_log` through Req 8, `store/observation`, `ledger/release_event`,
  `ledger/file_vintage` and, for the announcement source, `ledger/benchmark_announcement`, nothing
  else; it is idempotent per key and event (P1, P2); it never touches `store/current_state`,
  `ledger/release_calendar` or `ces/`. Exit codes follow BLS Req 26.
- **Gates.** The seven rebuild gates the consumer built for its store rebuild (history
  consistency, CES fidelity, gap fill, reconstruction accuracy, QCEW fidelity, Q1 continuity,
  vintage integrity) migrate as the verification of `bls-stats seed` at S3. They run as
  `real_store`-marked tests hosted in `nfp-vintages`' tests (which import `bls_stats`), with the
  seeded store as their subject. Six keep the references they have today (the `cesvinall`
  triangles and the QCEW singlefiles re-parsed by the migrated parsers, and internal
  consistency); the history-consistency gate alone takes a legacy store, the `store-prev`
  export beside the bridge (M12), and its rebuilt-schema self-skip is removed. S3 adds a test-only
  adapter that reads `store/observation` through `bls_stats` and emits the frame the gates expect
  (the consumer's legacy column names and 2-digit codes); it is the one exception to M7's
  no-compatibility-layer rule and retires with the gates and the bridge at S5. Their S3 run is
  V5a's record.
- **Seed report.** The report records, per source and node, the decimal precision observed in
  the archived files (NFP Verification 2) and whether the vintage files carry over-the-month change
  columns and, if so, the result of the equality check against the level difference (NFP
  Verification 4). `(open — resolved by verification, not argument)` whether the CES triangle
  files carry one-decimal precision for sub-supersector series. Discharged by V6, which records
  where the S3 run's report is kept.
- **Archive search before design.** NFP Verification 1 (the search for as-published per-industry
  administrative values from 2017 onward) is discharged by BLS V3 plus a recorded search of
  web-archive captures of the quarterly singlefiles and of academic real-time datasets, at S2's
  exit and before stage S3 is planned (NFP Rollout note). Discharged by V13.
  *Discharged 2026-09-27 by V13 (merge stage S2.4, plan 31).*

### C. Storage, configuration and operations

**M9 — One store** `(owner, D2, D3)`.

- The durable store is one AWS S3 bucket and one prefix, in the BLS Req 7d layout, every table
  Delta Lake, commits by conditional write. Nothing else in Req 7 changes (P8 adds one ledger
  table; P10 the store-root variable and the retirement of `AWS_ENDPOINT_URL`).
- Consumer artifacts keep their own roots, relocated to the same bucket under distinct prefixes by
  the rewritten upload script (Appendix A): `NFP_SNAPSHOTS_URI` (model-data snapshots),
  and `NFP_DATA_URI` (indicators, competitors, intermediate).
- Until the bucket exists, the producer's interim local-filesystem store applies (BLS Req 7a),
  under the root named by `NFP_STORE_URI`, which both sides resolve the same way (M10).
- **One cut-over procedure.** The producer's `store cutover --to URI` (BLS Req 26) is the only
  move of the store between locations. The consumer's scratch-then-promote copy, its
  canonical-store guards and its mirror script retire; rebuilds of the CES-coded layer go through
  Delta replace-where with a recorded prior version (BLS Req 23).
- No vendor-specific object store is used anywhere `(owner, D4)`.

**M10 — Configuration.**

- One gitignored `.env` at the repository root, loaded once by the root `conftest.py` and once by
  each CLI's entry callback; the producer's settings loader reads `os.environ` only and no longer
  loads a dotenv file itself (P10). The producer's `.project.env` retires.
- The producer resolves its local fallbacks against `NFP_BASE_DIR`, not the working directory.
- Variables, with the side that reads each:

| Variable | Read by | Default | Notes |
|---|---|---|---|
| `NFP_STORE_URI` | both | `data/store` under `NFP_BASE_DIR` | the store root: a local path or `s3://bucket/prefix`. Replaces `BLS_STORE_URI` (P10) |
| `NFP_BASE_DIR` | both | repository root | root for local fallbacks |
| `NFP_SNAPSHOTS_URI` | consumer | `data/snapshots` under `NFP_BASE_DIR` | unchanged |
| `NFP_DATA_URI` | consumer | `data` under `NFP_BASE_DIR` (`indicators/`, `competitors/`, `intermediate/` beneath it) | unchanged |
| `NFP_CONSENSUS_PATH` | consumer | `competitors/consensus.parquet` under `NFP_DATA_URI` | consensus-file override; unchanged |
| `NFP_LEGACY_STORE_URI` | consumer: the legacy reader, `nfp-vintages status` until S5, and the seed gates | none; tests self-skip | repurposed (it names the pre-rebuild store in one gate test today) to the exported `store` prefix (M12); the history gate reads its sibling `store-prev` directory. Lives from S0 to the end of S5 |
| `NFP_GOLDEN_URI`, `NFP_GOLDEN_A2_URI`, `NFP_GOLDEN_A3_URI` | consumer tests | today the legacy bucket's `golden/a1`, `golden/a2`, `golden/a3`; from S0 the M12 export path | test-only overrides; re-pointed at the bucket's golden prefix after cut-over; `NFP_GOLDEN_A3_URI` retires with golden A3 in S5 |
| `NFP_A3_PARITY` | consumer tests | unset (the A3 parity spot check self-skips) | opt-in for the A3 parity run; retires with golden A3 in S5 |
| `BLS_CONTACT_EMAIL` | producer | warns if unset | already the same name on both sides |
| `BLS_API_KEY` | producer | none | API v2 utility engine |
| `FRED_API_KEY` | producer | none | ALFRED seed source and FRED indicators |
| `BLS_LOG_LEVEL` | producer | `INFO` | unchanged |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | both | none | bucket credentials |
| `AWS_REGION` | both | `us-east-1` | bucket region |

- `AWS_ENDPOINT_URL` is retired in S0 (P10). `BLS_METADATA_CACHE` and `BLS_S3_UNSAFE_RENAME` are
  still read at S0 and are removed by BLS Req 2 and Req 7a in stage S1; they are not carried into
  `.env` documentation.
- The former container storage rule in `CLAUDE.md` ("no code writes under `./data`") is restated
  as its real content: persistent artifacts resolve through the env URIs above, each with a local
  fallback; scratch goes to temporary directories.

*Amended 2026-09-28 by ADR 0001 (owner), applied at merge stage S2.2c (plan 32):* the
default of `NFP_STORE_URI` is unchanged, and no development checkout relies on it. The
repository-root `.env` sets `data/dev-store` under `NFP_BASE_DIR`, a copy-on-write clone of
the live root that `scripts/refresh_dev_store.sh` recreates. The live root, a local
directory outside the repository until S6.2, is named only in the runner worktree's own
`.env`, a copy rather than a link, which that script and `scripts/promote_runner.sh` read. A
write to it outside the agent's cycle runs with the agent paused
(`specs/adr/0001-split-the-live-root-from-the-dev-store.md` and
`specs/adr/0002-promote-the-runner-at-every-stage-exit.md`).

**M11 — Operations.**

- The producer's cycle is BLS Req 26's: daily `calendar refresh`, `ingest`, `sweep`,
  `errata refresh`; weekly `store maintain`. It runs on the owner's workstation against the interim
  local store, then on an AWS host after cut-over. The scheduler is out of repo.
- The consumer runs on demand: `nfp-vintages snapshot`, `nfp-vintages indicators`, the backtest harness
  scripts, and `nfp-vintages status`, which from S5 reports coverage from `ledger/release_event`, open
  findings from `ledger/finding`, and expected-but-unobserved releases from the producer's `gaps`
  audit (Req 9 as amended by P1). It no longer computes a release calendar of its own.

**M12 — Legacy object store decommission and the bridge** `(owner, D4)`.

- Before the legacy local object store is stopped, every prefix of the consumer's bucket is
  exported to local disk and, once the bucket exists, to the bucket: `store`,
  `store-prev`, `store-rebuild`, `golden/a1`, `golden/a2`, `golden/a3` and every
  `golden/*-rebuild` and `golden/*-prev-*` prefix, `snapshots`, `indicators`, `competitors`,
  `intermediate`, `backtests`. The producer's probe buckets on the same server (`bls-stats-main`,
  holding doctor-probe objects only, and the empty `bls-stats-old`) are discarded, not exported.
  The export is inventoried (prefix, object count, bytes) and verified object by object (V12).
  The server's on-disk format is not directly readable, so the export must run while it is up.
- The exported `store` prefix becomes a **read-only bridge** at the local path named by
  `NFP_LEGACY_STORE_URI` (M10), with `store-prev` exported beside it: the consumer's
  existing reader and `nfp-vintages status` point at the bridge from S0 until stage S5's new reader
  passes V8. Then the legacy reader, the variable, the bridge and the gates are deleted together.
- The export is also V5a's fidelity reference for the seeded store, beside the external ground
  truth V5a names, and the `store-prev` export is the history gate's legacy store (M8).

### D. Tests, tooling and documentation

**M13 — Test isolation and markers.**

- **Rule:** a test not marked `real_store` cannot reach the store root, local or `s3://`, nor any
  other `s3://` URI, through any client. The root `conftest.py` enforces it for unmarked tests by
  pointing `NFP_STORE_URI` and `NFP_BASE_DIR` at a per-test temporary directory (never merely
  deleting them, since the local default would otherwise be the interim durable store), by
  blanking environment-sourced `AWS_*`, `NFP_LEGACY_STORE_URI` and every other `NFP_*_URI` (which
  fails closed for the producer's call-time resolver given M10's once-only `.env` load), and by
  class-level chokes on the s3fs call funnel, on Delta table open and write, and on `boto3`
  client creation, each raising the isolation error. In S0 the consumer's path rewrite (Appendix
  A) removes the import-time bridge constant: the legacy reader resolves `NFP_LEGACY_STORE_URI`
  at call time, so the per-test blank fails it closed even for a local bridge, and the chokes
  cover the remaining `s3://` artifact roots. A self-test proves each choke, that an unmarked
  test's default producer store root is the temporary directory, and that an unmarked call of the
  legacy reader with its default path raises the isolation error (V3). The choke exempts the
  loopback in-process double of P11.
  *Amended 2026-09-22 at roadmap resume (owner):* the chokes also cover Polars' native S3 I/O,
  so an unmarked read, scan, write or sink of a non-loopback `s3://` path raises the isolation
  error. They also cover three Delta entry points that the class-level chokes miss, choked at
  their call-site globals:
  - `DeltaTable.create`;
  - `DeltaTable.is_deltatable`;
  - a module-level `write_deltalake` binding.

  The choked clients are therefore s3fs, Delta, `boto3` and Polars. This closes the deferred
  item "plan 21 final review, #1 remainder" in stage S1.2, before S1.3 adds Delta writers.

  *Amended 2026-09-23 at merge stage S1.2 (plan 23; owner, 2026-09-23):* `DeltaTable.create` and
  `DeltaTable.is_deltatable` are guarded as class attributes, the lookup every call site makes,
  even through a `from deltalake import DeltaTable` binding. Only `write_deltalake` and Polars'
  credential funnel are guarded in every module global bound to them.
- **Markers** (one set): `network` (live BLS, FRED or Census servers), `slow` (full-size files or
  long-running, including MCMC smoke), `real_store` (read-only; needs a live store root: the root
  named by `NFP_STORE_URI`, whether the interim local root or an `s3://` URI, self-skipping when
  the variable is unset or the root holds no `ledger/release_event`, or, for the legacy consumer
  tests of S0–S5, `NFP_LEGACY_STORE_URI`, self-skipping when unset). The root `pyproject.toml`
  sets `addopts = "-m 'not network and not slow'"`; the documented full local run is
  `uv run pytest -m "not network" --no-cov`.

  *Amended 2026-09-24 at merge stage S2.1 (plan 27; owner default at planning):* a producer
  `real_store` test self-skips when `NFP_STORE_URI` is unset or its root lacks the table the test
  reads. Stage S2.1's tests read the capture plane's `ledger/file_vintage`: the fixtures'
  provenance, and the native parse over the latest live vintages. The native-store tests that
  stage S2.2c adds read `ledger/release_event`, and stage S2.2's V2 check and stage S2.2b's
  real-archive checks read `ledger/file_vintage`. The root `pyproject.toml`'s marker text says the
  same.
- **Seam contract test**, in `nfp-ingest`'s tests, two-sided like the snapshot contract test: the
  producer's writer lays down a fixture store in a temporary directory with every P3–P7 column; the
  consumer's reader must accept it and reproduce a known panel, and a synthetic `out_of_cycle`
  correction event on the fixture must leave the original row in place and make `ces_as_of`
  return the corrected value only at or after the correction (NFP Verification 6). A change to
  either side that breaks the other fails here first (V4).
- The producer's tests move from the repository-root `tests/` of bls-stats to
  `packages/bls-stats/src/bls_stats/tests/`, the workspace convention, under the existing
  `interrogate` exclusion and ruff per-file-ignores for `packages/*/src/*/tests/**`. Two producer
  test modules whose basenames collide with consumer test modules are renamed on entry
  (Appendix A), because the workspace runs pytest in prepend import mode with no `__init__.py`
  under `tests/`. The producer's dotenv tests are replaced by a test of the entry callback (P10).

**M14 — Tooling.** One root `pyproject.toml`:

| Tool | Setting | Value | Note |
|---|---|---|---|
| ruff | `select` | `E,W,F,I,B,C4,UP` | the producer's open `C4` findings are fixed on entry |
| ruff | `line-length` | 100 | |
| ruff | `extend-exclude` | `["docs", <the stage 1 probes folder>]` | |
| black | `line-length` | 100 | |
| interrogate | `fail-under` | 100 over `packages/` | applies to `packages/bls-stats` from the first docs deploy |
| workspace lock | adds | `deltalake`, `boto3`, `fastexcel` | |
| dev group | adds | `moto[server]` | P11's in-process S3 double |
| `bls-stats` dependencies | adds | `curl_cffi` | with the migrated session; `lxml`, `beautifulsoup4` and `python-dotenv` are already declared there and already locked through `nfp-download` and `nfp-vintages` |
| `polars` | pin | reconciled | |
| `s3fs`, `universal-pathlib` | kept | | the consumer's artifact roots (snapshots, indicators, competitors, the consensus file) reach the bucket through them, so the s3fs choke stays too |
| root | `LICENSE` | MIT | added |

*Amended 2026-09-23 at merge stage S1.2 (plan 23):* `fastexcel` served only the OEWS engine and left
the lock with it (BLS Req 2), as did the dev group's `xlsxwriter` (plan 21 Deviation 5).

**M15 — Documentation.**

> Amended 2026-12-13 (owner): there is no MkDocs site. the docs folder, `mkdocs.yml`, the docs workflow and the API-page generator were removed. The bullets below on `CLAUDE.md`, `AGENTS.md`, `ARCHITECTURE.md` and the READMEs still hold.

- One MkDocs site, this repository's. The producer's pages become a `bls-stats/` section; the
  API-page generator adds `bls_stats` to its package list and index text, emits
  `options: docstring_style: google` under the directive for `bls_stats` targets so the
  producer's Google-style docstrings are rendered rather than converted, and at S5 drops
  `nfp_download` and updates the `nfp_lookups` line for the retired tables.
- `CLAUDE.md`, `AGENTS.md` and `ARCHITECTURE.md` are rewritten in stage S0 for the new graph and
  rules: no legacy object store, no linear chain, private repository, the M10 storage rule, no
  `update`/`watch`, the two CLIs, the seam. `packages/bls-stats` gets a `CLAUDE.md` like the other
  members. Every page under the docs folder, `README.md`, each member `CLAUDE.md` and every docstring that
  names the former deployment environment or the legacy object-store vendor is rewritten in S0 to
  the M10 storage rule and the M12 bridge; `specs/completed/` is exempt as record.
- The two `README.md`s merge; the producer's install, configure and bootstrap sections move under
  its docs section.

### E. Specs and plans

**M16 — Spec bookkeeping.**

- This spec is normative for the merge and is the input to derive-roadmap. It amends BLS and NFP
  through M5, M6 and this requirement only; every other requirement here cites one of those.
- In stage S0: `specs/bls-stats-spec.md`, `specs/bls-stats-spec-roadmap.md`, the three raw spec
  reviews `specs/bls-stats-spec-review-*.md`, `specs/deferred_items.md`, and the
  `specs/completed/` and `specs/plans/completed/` trees of bls-stats move into this repository's
  `specs/` tree. Every moved file or directory keeps or gains the `bls-stats-` prefix (for example,
  in the completed folder, `audit_5-7-26.md` becomes `bls-stats-audit_5-7-26.md`,
  the `stage1-probes` folder becomes `bls-stats-stage1-probes`, and the as-built spec becomes
  `bls-stats-spec-asbuilt.md`); numbered plans become
  `specs/plans/completed/bls-stats-<n>-….md` so this repository's numbered plan sequence is
  untouched. The two `deferred_items.md` files merge under dated section headings; the raw reviews
  go to `specs/completed/`. Every path cited inside a moved file (the BLS spec's AB and C/F/G
  locators among them) is re-pointed to its post-move location in the same fold-in.
- Each M5 amendment is recorded at its BLS requirement as a dated note "Amended by
  `specs/bls-stats-merge.md` P#"; each M6 disposition as the indicator-line note M6 describes.
- `specs/bls-stats-spec-roadmap.md` is marked superseded for staging in its header and its
  provenance line is re-pointed at the imported archive branch (M2); its stage definitions remain
  the reference for "Stage n" in this spec's Rollout note. NFP's header instruction to derive its
  own roadmap is replaced by a pointer to this spec.
- plan 19 (the ALFRED CES frontier patch) retires to `specs/plans/completed/` with the note:
  code merged, never applied to the store, superseded by M8's ALFRED frontier source.
- The stage-spec stamp convention of the superseded roadmap carries over to the new roadmap.

## Verification — observable outcomes

- [ ] **V1 — Test parity** (M13; S0). Every test that passed in either repository before the move
      passes after it, as amended for the S0 rename and the dotenv relocation (P10) and with the
      consumer's legacy `real_store` tests re-pointed at the bridge; tests deleted with retired
      code are counted at the stage that retires it (M3's `update` and `watch` tests at S0, the
      rest at S5).
      *S0 run passed 2026-09-22 (plan 21); re-run at S5.*
- [x] **V2 — Both CLIs run** (M1, M3; S0). `uv run bls-stats --help` and `uv run nfp-vintages --help`
      both succeed from the workspace root after `uv sync --locked`.
      *Discharged 2026-09-22 (S0, plan 21).*
- [x] **V3 — Isolation self-test** (M13, M5 P11; S0). An unmarked test that attempts an `s3://`
      read or write through s3fs, through the Delta client or through `boto3` fails closed with the
      isolation error; an unmarked test's default producer store root is a per-test temporary
      directory; an unmarked call of the consumer's legacy reader with its default path raises the
      isolation error; the loopback double of P11 is reachable.
      *Discharged 2026-09-22 (S0, plan 21).*
- [ ] **V4 — Seam contract test** (M13; S5). The two-sided seam contract test passes, including
      its correction case.
- [ ] **V5a — Seed fidelity** (M8; S3). The seven migrated gates pass against the seeded store.
      Value fidelity is checked by the native counter, independent of dating: for every bridge row
      keyed (series, month, `revision` r, `benchmark_revision` 0), the native archive row with
      Req 13 `revision` r has the same value for CES national under a strict read and for the raw
      QCEW national covered totals (native `0/10` and `5/10` at the national aggregation level,
      the cells the bridge stores as `00` and `05`) under a non-strict read; months first published
      across a shutdown resumption, where the footprint-stage counter and the bridge's rank
      diverge, are listed as expected divergences. Dating drift is bounded and listed: for every
      bridge row, the producer's `knowledge_time` for the same print lies within −3 to +5 days of
      the bridge's `vintage_date`, and every row outside that band is listed with its cause.
      Against external ground truth (NFP Verification 13): the reconstructed first-to-second,
      second-to-third and benchmark revisions for CES total nonfarm reproduce the BLS revision
      tables for every month in the horizon at published precision, and reconstructed first prints
      match ALFRED's initial-release series for every month from 2017.
- [ ] **V5b — CES-coded fidelity** (M4, M7, M5 P4, M5 P6; S4). By ordinal: for every bridge row
      keyed (series, month, `revision` r, `benchmark_revision` 0), the `ces/` row with
      `print_ordinal` r has the same value, under a strict `ces_log` for CES national, and under a
      non-strict `ces_log` for QCEW national up to exactly the M7 construction change, cell by
      cell; a strict read at any `D < T₀` holds only revisions-CSV-backed QCEW cells, and at
      `D ≥ T₀` those plus the seed and observed cells.
- [ ] **V6 — Seed report** (M8; S3). The seed report of the S3 run is kept at a recorded path; it
      contains the precision inventory and the published-change column inspection; NFP R11's and
      R13's open questions are answered in Appendix B from it.
- [ ] **V7 — Ledger and carriage properties** (M5 P1–P5; S4 against the seeded store and the M13
      fixture; re-run with `source = bed` at S4b and once more after a `store maintain` on the
      fixture). Every `store/` and `ces/` row's `release_event_id` resolves to exactly one ledger
      row. Every `archive` event either has a `release_calendar` row that supplied its instant, or
      carries `calendar_fallback`, or has a full-data origin. For every `ces/observation` cell and
      every carrying event (P4) of that cell, exactly one row exists with that `release_event_id`
      (seed and `out_of_cycle` rows stand outside the count). For random `D`, strict and
      non-strict, no row `ces_log(D)` returns has `knowledge_time > D`, and no strict read returns
      a `retrospective` row.
- [ ] **V8 — Golden re-baseline** (M6, M7; S5). Golden A1 and golden A2 are re-baselined once, and
      every difference is attributed to one of: the M7 construction change, the P1 and NFP R2
      dating change, the M7 vocabulary change, NFP R4's basis-consistent growth, NFP R6's
      release-derived ordinal and slot selection. The rewritten backtest scripts write the track
      label into their artifacts and a test asserts it. Golden A3 is retired with its harness.
- [ ] **V9 — Snapshot contract** (M6 Rollout note; S5). The snapshot contract test passes on both
      sides with a bumped contract version; the frozen fixture in the model source repository is regenerated and
      this repository's lock records the model commit.
- [ ] **V10 — Docs gate** (M15; S0, again at S5). The docs deploy gate (strict build, 100%
      docstring coverage over `packages/`) passes with `packages/bls-stats` included, and a
      case-insensitive search for the former deployment environment's and the legacy store
      vendor's names over `docs`, `packages/*/src`, `scripts`, `README.md`, `CLAUDE.md`,
      `AGENTS.md`, `ARCHITECTURE.md` and `mkdocs.yml` returns nothing.
      *S0 run passed 2026-09-22 (plan 21); re-run at S5.*
- [x] **V11 — Old repository archived** (M2; S0). `lowmason/bls-stats` is archived; its README
      points here; this repository is private.
      *Discharged 2026-09-22 (S0, plan 21).*
- [x] **V12 — Legacy export inventory** (M12; S0). The export inventory is recorded and every
      object is present at its export location before the legacy server is stopped.
      *Discharged 2026-09-22 (S0, plan 21).*
- [x] **V13 — Archive search record** (M8; S2's exit, before S3 is planned). BLS V3's fetch and
      grain record and the M8 archive search are recorded per quarter as exact-recoverable or not
      (NFP Verification 1), and the M8 inputs table is amended to what they found before the S3
      stage spec is written.
      *Discharged 2026-09-27 (S2.4, plan 31): the S2.4 findings record §8
      records every quarter from 2003 Q1 at three grains, and M8's inputs table is amended.*
- [ ] **V14 — Ordinal and shutdown replay** (M6 R6; S5). October and November 2025 both carry
      `print_ordinal` 0 under the 2025-12-16 event and the headline pairing reproduces both
      archived headlines (NFP Verification 5); a period first published inside the ALFRED window
      continues its ordinal count across `T₀`; adversarial replays at the 2025 and 2018–19
      shutdown origins produce masked slots and state carry, no interior-gap failure, and no value
      dated before its release (NFP Verification 14). NFP Verification 3, 8, 9, 12, 15 and 16 are
      S5 exit criteria beside this bullet (crosswalk).

**NFP Verification crosswalk.** Every NFP bullet is discharged by one of the following.

| NFP Verification | Discharged by |
|---|---|
| 1 administrative archive search | V13 |
| 2 vintage-file precision | V6 |
| 3 classification invariance | BLS Req 24's recorded invariance finding and conversion timing (M6 R12) for the cell-by-cell half; the consumer's own residual-band test at S5, over `naics_vintage` (P6), for the break test |
| 4 published-change columns | V6 |
| 5 release ledger | V7 (row-to-ledger resolution, ledger dates, random-`D` no-lookahead on `ces_log`) and V14 (the ordinal-0 and headline-pairing cases); the native leg by BLS Req 28's as-of property |
| 6 correction and supersession | V4's correction case, the consumer's slot test at S5 (M6 R6) and BLS Req 28's QCEW replacement golden test (Stage 10, S6) |
| 7 generations | V7 (P5 makes the generation count a row count; the after-`store maintain` re-run covers consolidation); the legacy fan-out test is rewritten against `print_ordinal` and `benchmark_generation` at S5 |
| 8 basis-consistent growth | the consumer's own test at S5; its differences are attributed in V8 |
| 9 pins | the consumer's own test at S5, with P8's live and archived announcements in place from S4 (M8) |
| 10 slot output | V8 and the consumer's slot test at S5; the bullet's equality with the legacy as-of output holds up to the differences V8 attributes |
| 11 administrative tracks | V7 (no strict read returns `retrospective`), V8 (artifacts name their track) and the snapshot label test at S5 |
| 12 measurement metadata | the consumer's own test at S5 |
| 13 published revision statistics as ground truth | V5a |
| 14 shutdown replay | V14 |
| 15 both adjustment states | the consumer's own test at S5 (`release_event_id` as factor vintage) |
| 16 size raking | the consumer's own test at S5, after Stage 8's size rows |
| 17 description amended | docs at S5 |

## Out of scope

- Making the merged repository public, and the content review that would require.
- The separate downstream imputation repository and its contract beyond keeping BLS Req 18's
  downstream columns stable.
- Any change to the model package or its spec beyond the snapshot contract version bump (V9).
  *Amended 2026-09-22 at roadmap derivation (owner):* V9's stage also carries two
  `specs/deferred_items.md` items: the `schema_version` guard in `from_snapshot` and the
  snapshot-contract test strength. The guard is what makes the bump observable to the model.
- Bucket IAM, versioning and Object Lock provisioning (BLS Req 7c), the AWS host, and the
  scheduler.
- Everything BLS's Out of scope keeps, less P9's narrowing of the T55 bullet, its removal of the
  external-vintage-source bullet, its claiming of the consumer migration half of the
  `bls-stats-aggregation` bullet, and P1's exception on the T52 bullet. Retiring
  `bls-stats-aggregation` itself stays out of scope.
- Everything NFP's Out of scope keeps.
- Re-opening any critique point either spec records as rejected.
- Updating agent memory notes for the new paths (a follow-up, as after the split).

## Rollout note

**Roadmap.** derive-roadmap partitions this spec. The order below is normative; stage boundaries
inside S5 are the roadmap's to draw. Stages are S0–S6 to keep them apart from the requirement
labels M1–M16. Derived 2026-09-22 as `specs/bls-stats-merge-roadmap.md`, with three owner answers
at derivation:
- The superseded roadmap's stages run as the cycles inside S1, S2, S4 and S6, and V13 is its own
  investigation cycle inside S2.
- Clauses that amend `store cutover` (P2, P8, P11) or the errata matcher (P2, P8) land with
  Stage 12 or Stage 10 in S6, not in S3 or S4.
- The Out of scope amendment on V9.

**Two rules govern the order.** BLS's capture-first rule holds: every day without the raw archive is
a day of vintages that can never be observed, so the producer's capture plane starts before any
consumer read-path change. The consumer stays runnable throughout on the bridge (M12) until its new
read path passes V8.

| Stage | Content | Depends on |
|---|---|---|
| S0 | Repository move and workspace integration: M1's membership and dependency graph (imports unchanged; `nfp-download` and the retired `nfp-lookups` tables are deleted in S5), M2 with its root-file dispositions, M3's removal of `update` and `watch` and addition of `indicators`, M10 with P10 (the env-file name, the dotenv load relocated to an entry callback, the variable rename, `NFP_BASE_DIR` resolution and the retirement of `AWS_ENDPOINT_URL` with the programmatic test double are the only producer `src/` changes), the consumer's store-root re-pointing from `NFP_STORE_URI` to `NFP_LEGACY_STORE_URI` resolved at call time (the legacy reader, `nfp-vintages status` and `snapshot` defaults, the legacy `real_store` tests; M12, M13), M12's export and shutdown with the bridge, M13–M16, and the dated fold-in notes of P1–P12 at their BLS requirements and of M6 at NFP R1–R15. No other `src/` behaviour changes; the `C4` fixes are lint-only. Exit: V1, V2, V3, V10, V11, V12. | nothing |
| S1 | Producer Stages 1–3 as defined in the superseded roadmap (investigation; scope narrowing; capture plane on the interim local store, whose in-scope list includes the QCEW revisions CSV that `ingest` fetches), plus P12 and P8's in-scope-artifact part. The raw archive starts here. Exit: those stages' own exits. | S0 |
| S2 | Producer Stages 4–6 as defined, plus P1, P3's `store/observation` and Req 14 parts, P2's Req 8, Req 9 and Req 11 parts, and P8's exemptions (announcement vintages stay `skipped`). Exit: those stages' own exits with the amended tests; V13. | S1 |
| S3 | Seed path (M8 less its announcements source; the rest of P2; P11's `seed`). Exit: V5a, V6. | S2 (V13 recorded) |
| S4 | Producer Stages 7–8 as defined (CES-coded foundation with CES and JOLTS; CES-coded QCEW with derived geography), plus P3's Req 18 and Req 23 parts, P4–P8, and M8's announcements source. Exit: V5b, V7. | S3 |
| S4b | Producer Stage 9 (BED) as defined. Exit: Stage 9's roadmap exit; V7 re-run with `source = bed`. | S4; independent of S5 |
| S5 | Consumer rewrite: M4, M6 and M7 on the consumer side; M3's `status` re-pointing and `--store` removal; M11's consumer side. Exit: V4, V8, V9, V10, V14 and NFP Verification 3, 8, 9, 12, 15 and 16; then the legacy reader, `NFP_LEGACY_STORE_URI`, the bridge, the gates, `nfp-download` and the retired `nfp-lookups` tables are deleted. | S4 |
| S6 | Producer Stages 10 and 12 as defined: errata watching; cut-over to the AWS S3 bucket, which also relocates consumer artifacts and the golden export (M9, M12). Exit: Stage 10's and Stage 12's roadmap exits (BLS V15, BLS V19; BLS V1 and BLS V16 re-run from the AWS host); consumer artifact roots and the golden export present at their bucket prefixes with the M12 inventory re-verified object by object; the golden overrides re-pointed at the bucket. | Stage 10 after S2; cut-over after S3 and a provisioned bucket |

**Sequencing that follows from the requirements.** `bls-stats seed` needs Stage 5's store and
Stage 6's counter and footprint machinery (not its `classify` step, which archive events bypass),
and every seed source needs the program's seed event, so S3 follows S2. P3's label and Req 11's log
are identical on both branches of NFP R7, so S2 may ship them before V13; the branch-dependent
part (M8) waits on V13, which is how NFP's Rollout note's rule is honoured. The consumer needs
`ces/` for QCEW national, so S5 follows S4's Stage 8. The bridge exists from S0 and is deleted at
the end of S5. V8's re-baseline reads the golden export at its local path until the cut-over moves
it to the bucket. V1 through V3 are cheap and gate S0's exit.

**The old Stage 11** (QCEW revisions CSV) is absorbed into S3; it is not a separate stage. Its
`strict=False`-only and never-CES-coded clauses are overridden by M8, P3 and P6; its CSV guard and
reconciliation exits stand and are S3's.

**Git discipline.** The owner works on `main` without pull requests and pushes nothing without
asking. The S0 move happens on a local branch, is reviewed, and merges to `main` locally; the
archive of the public repository (V11) happens only after the owner's go-ahead to push.

---

## Appendix A — Module and script disposition inventory

Evidence from the verified mapping pass of 2026-09-22, corrected per the session (marked †).
Dispositions: **keep** (consumer-side; "column edit" or "import edit" names the one change),
**rewrite** (consumer-side, rewritten against the producer tables), **migrate** (its role moves
into `bls-stats`; code moves where noted), **retire** (superseded, nothing carried). Each retired
`nfp-lookups` module is also removed from that package's `__init__.py` re-exports.

### bls-stats (on entry)

| Path | Disposition | Note |
|---|---|---|
| `tests/releases/test_calendar.py` | rename | `test_release_calendar.py` (basename collides with a consumer test module) |
| `tests/core/test_http.py` | rename | `test_core_http.py` (same) |
| the fixture-capture script | move | beside the relocated tests, fixture path resolved from the package root |
| `LICENSE`, `uv.lock`, `mkdocs.yml`, `.gitignore` | delete | the root carries each (M2, M14) |

### nfp-lookups

| Module | Disposition | Note |
|---|---|---|
| `government.py` | keep | government-wedge reference data |
| `indicator_config.py` | keep | cyclical-indicator configuration (renamed and narrowed 2026-12-13) |
| `paths.py` | rewrite | in S0 the import-time store constant gives way to a call-time resolver of `NFP_LEGACY_STORE_URI` (M13); in S5 the store half retires (store location, canonical-store guard, calendar artifact paths, the local scratch constants of the rebuild path) and the legacy resolver with it; consumer artifact roots stay |
| `schemas.py` | rewrite | `PANEL_SCHEMA` stays with M7's column names; the store, per-program vintage and publication-calendar schemas retire |
| `size_classes.py` | rewrite | consumer rollups over native codes; the all-sizes predicate follows M7 |
| `industry.py` | retire | role moves to the producer's Req 19–21 and Req 25 artifacts, already authored against it as prior art |
| `geography.py` | retire | role moves to the producer's Req 25 state table; this table's Puerto Rico assignment was rejected in BLS Req 3 |
| `series_ids.py` | retire | the producer's series-ID grammar already exists |
| `revision_schedules.py` | retire | vintage-date helpers superseded by the release ledger; fixed multipliers retired by NFP R9 |
| `benchmark_revisions.py` | retire | no importer beyond the package re-export; NFP R5 supplies the wedge from the store |

### nfp-download (dissolved)

| Module | Disposition | Note |
|---|---|---|
| `alfred.py` | migrate (code) | ALFRED resolution tables and fetch primitives → producer HTTP core, for M8 |
| `fred.py` | migrate (code) | FRED series client → producer HTTP core; `nfp-ingest` indicators import it |
| `client.py` | migrate (code) | the Chrome-impersonating session for `www.bls.gov` → producer HTTP core (P12) |
| `bls/bulk.py` | migrate (code) | `cesvinall` download → M8; the singlefile download already exists in the producer; the revisions-CSV fetch is part of `ingest`'s Req 8 capture and lands with the S1 capture plane (this module's fetch is its reference), its Req 17 parse and reconciliation in S3 |
| `release_dates/scraper.py` | migrate (role) | its per-release archived-page download moves into `calendar build`'s Req 8 capture of the linked news-release pages (M8); the index scrape itself the producer already has |
| `release_dates/parser.py` | migrate (role) | its embargo-line parse yields the release date today; it is extended to capture the embargoed time for M8's `scheduled_at` (new work) |
| `bls/_http.py`, `bls/_programs.py`, `bls/ces_national.py`, `bls/ces_state.py`, `bls/qcew.py` | retire | LABSTAT, API and QCEW-slice transports the producer already has; CES State & Area is out of scope |
| `release_dates/config.py`, `release_dates/feed.py` | retire | URLs the producer's registry carries; the feed poll the producer already has |

*Amended 2026-09-23 at merge stage S1.3a (plan 24; owner, 2026-09-23):* `client.py`, `fred.py` and `alfred.py` have producer copies in `bls_stats.core` (`impersonate`, `fred`, `alfred`); the originals stay in use until S5.6. The producer's ALFRED tables are keyed by BLS series ID, not by the consumer's `(industry_type, industry_code)` (M7): resolution is alias-first over the 60 covered all-employee series, and title verification is keyed by the 8-digit CES industry code.

### nfp-ingest

| Module | Disposition | Note |
|---|---|---|
| `indicators.py` | keep (import edit) | FRED indicator store under `NFP_DATA_URI`; the FRED client import moves to `bls_stats`; driven by `nfp-vintages indicators` (M3) |
| `snapshots.py` | keep | the snapshot contract; never retire |
| `vintage_store.py` | rewrite | read half only: the consumer's as-of operator over the producer's `ces_log` and ledger readers (M4), per NFP R6; the write half (append, compaction, store identity) retires |
| `panel.py` | rewrite | sources CES and QCEW from the producer through the new reader |
| `model_data.py` | rewrite | never retire; selection moves to `print_ordinal`, `benchmark_generation` and the R6 slots; noise multipliers per R9; the rounding floor per observation (R11) |
| `compositing.py` | rewrite | region × supersector weights from the producer's derived regions (today it returns no weights against the national-only store) |
| `first_print.py` | rewrite | partner selection by `print_ordinal` and `release_event_id`, with M6 R13's rule for the partner a routine event does not carry; the 15-day window retires |
| `wedge_data.py` | rewrite | same-release guard becomes equality of `release_event_id` (M6 R13's rule for the uncarried partner) |
| `payroll.py` | rewrite (thin) | default store root only |
| `size_class.py` | rewrite | native `1`–`9` plus `all`; rollups consumer-side |
| `ces_builder.py` | migrate (code) | `cesvinall` triangle parse → M8 |
| `ces_alfred.py` | migrate (code) | ALFRED extraction rule → M8 |
| `release_dates/vintage_dates.py` | migrate (role) | release-date fan-out with shutdown overrides → the archived release calendar of M8 |
| `qcew_crosswalk.py` † | retire | its CES-coding is superseded by the producer's Req 21 constructions |
| `capture.py`, `qcew_acquire.py`, `releases.py`, `tagger.py` | retire | forward capture and its stamping; the producer's `ingest` and `sweep` |
| `ces_national.py`, `ces_state.py`, `qcew.py`, `aggregate.py` | retire | pre-rebuild ingestion paths; derived geography is the producer's Req 22 |

### nfp-vintages

| Module | Disposition | Note |
|---|---|---|
| `assembly.py`, `wedge_diagnostics.py`, `scoreboard.py`, `competitors/consensus.py` | keep | evaluation-side; `consensus.py` keeps reading `ownership` from the consensus contract file, which is not a store column |
| `views.py`, `competitors/naive.py` | keep (column edit) | filter on the panel's M7 column names (`release_date`, `print_ordinal`) in place of `vintage_date`, `revision_number` |
| `__main__.py` | rewrite | `snapshot` stays; `status` re-pointed and `--store` removed at S5; `indicators` added; `update` and `watch` removed (M3) |
| `a5.py` | rewrite | release date for a reference month from `ledger/release_event` |
| `diagnostics.py` | rewrite | reads `ces/observation` |
| `processing/qcew_bulk.py` † | migrate (role) | only its revisions-CSV ingestion is producer content, and that is BLS Req 17; its singlefile parse and CES-coding are superseded by the producer's year parser and Req 21 |
| `rebuild_gates.py` | migrate (code) | the seven gates → M8's S3 verification, hosted in this package's tests with a test-only adapter over `store/observation`, retired with the bridge at S5; six keep their raw-file references, the history gate's rebuilt-schema self-skip is removed and its legacy store is the `store-prev` export beside the bridge |
| `rebuild_store.py` | migrate (role) | compose-and-write → `bls-stats seed` |
| `calendar.py` | migrate (role) | calendar advance → the producer's `calendar refresh` |
| `build_store.py`, `store_status.py`, `evaluation.py` | retire | legacy build chain; status re-implemented per M11 at S5; fixed multipliers per R9 |
| `processing/combine.py`, `processing/sae_states.py`, `processing/ces_triangular.py` | retire | intermediate concatenation; CES State (disabled); dead code superseded by `ces_builder.py` |

### scripts/

| Script | Disposition | Note |
|---|---|---|
| `run_tier1_diagnostics.py` | keep | |
| `gen_api_pages.py` | keep (edit) | add `bls_stats` to the package list and index text; emit `options: docstring_style: google` for `bls_stats` targets; update its test; at S5 drop `nfp_download` and update the `nfp_lookups` line |
| `regen_golden_rebuild.py`, `stage_goldens_rebuild.py` | rewrite | the one re-baseline (V8) against the golden export path of M12 (local until the cut-over, then the bucket's golden prefix) |
| `seed_data_s3.py` | rewrite | consumer artifacts only (the M9 relocation); the calendar artifacts are the producer's |
| `bootstrap_store.py` | migrate (role) | → `bls-stats seed` |
| `mirror_store.py`, `_t8_promote.py` | retire | hive mirror and promote; the producer's `store cutover` |
| `generate_golden_masters.py`, `generate_a2_golden.py`, `generate_a3_reference.py`, `run_a3_parity.py` | retire | bound to the frozen reference checkout, which no longer exists; golden A3 retires |
| `patch_ces_alfred.py`, `_wedge_diag.py` | retire | one-shot operations on the legacy store |

## Appendix B — Owner decisions, 2026-09-22

| # | Decision | Alternatives recorded |
|---|---|---|
| D1 | Layered producer/consumer: `bls-stats` is the single capture, store, seed and CES-coded layer; `nfp-ingest` and `nfp-vintages` consume it. | Absorbing bls-stats' capabilities into the `nfp-*` packages with no `bls-stats` package; moving bls-stats in as-is with two of everything. |
| D2 | One store, provenance-labelled; the historical reconstruction migrates into the producer as the seed path; the consumer's forward capture retires. | Two stores (observed and reconstructed) unioned at read time. |
| D3 | Delta Lake for every table. | Hive Parquet; Delta producer with a Parquet export for the consumer. |
| D4 | No local vendor object store from here on; after the interim local-filesystem store of BLS Req 7a, AWS S3 is the only durable store. | — (stated by the owner) |
| D5 | `lowmason/bls-stats` archived read-only after the move; the merged repository stays private. | Delete it; keep it live as a subtree mirror. |
| D6 | The design as recorded in Requirements A–E approved as presented, including P5 (`republished` rows on `ces/observation` only; presented in the session as "A4") and P7 (the `construction` rename; presented as "A6"). | — |

Open questions answered here when their bullets discharge: NFP R11's precision question (V6);
NFP R13's published-change question (V6); the M8 inputs table's reach and grain (V13).
