# Stage S2.3 — classification and delta rules: `footprint`, `classify` and the counters

> For agentic workers: REQUIRED NEXT SKILL: writing-plans — plan this stage spec as one plan
> (Scope check below). Staged by `specs/bls-stats-merge-roadmap.md`, Stage S2.3; do not derive a
> roadmap from it.

**Status: APPROVED (owner, 2026-09-25).** Brainstormed under Opus and approved section by
section, then on the written spec, with the changes made after the section approvals. Each owner
answer is recorded under Owner decisions.

Stage S2.3 runs Stage 6 of `specs/bls-stats-spec-roadmap.md` over observed and seed events, inside
the routine S2.2b built:
- `footprint` per program, and its structural inverse `prints_of`, with the duality property;
- each event's declared `t_max` and kinds, fixed at its first data vintage;
- `revision` and `benchmark` on every row the routine commits, the seed's included;
- the observed footprint, the Req 13 and Req 16 rules, and N2's and N3's findings;
- the retirement of `releases/profiles.py` and `registry.RevisionProfile`.

It writes nothing to the real root, and the runner stays at `b50a254`. Archive events' footprint
and counters, `prints_as_of` and `qcew_revision_magnitude` are stage S2.3b's. Stage S2.2c, after
this stage, seeds the real root with these counters (Handoff).

## Sources

Normative, in this order where they differ: this spec (its answers amend the BLS spec through the
Amendments below); `specs/bls-stats-merge.md` (P1, P4, P8); `specs/bls-stats-spec.md` (Req 10, 13,
15, 16, 28; F4; V2, V10, V11, V13).

Evidence and context:
- `specs/bls-stats-merge-roadmap.md`: the S2.3 entry, and the resume blocks after S2.2b and at
  S2.3's scope check (both 2026-09-25).
- `specs/bls-stats-spec-roadmap.md`: Stage 6 and its five open questions.
- The Handoffs of `specs/completed/bls-stats-merge-s2.2b.md` and
  `specs/plans/completed/29-bls-stats-merge-s2.2b.md`: the seam, binding's kinds, JOLTS's state
  series, CES's CPI-day vintages and the 14 GiB budget. Those of
  `specs/completed/bls-stats-merge-s2.2.md` and plan 28.
- `specs/completed/bls-stats-specs-ideal.md` §5.2–5.3 (the delta-rule table, the footprint's
  shape, the duality property) and §12.9 (the breaker's purpose);
  `specs/completed/bls-stats-spec-asbuilt.md` §6.2–6.4 (the counters' semantics);
  `specs/completed/bls-stats-spec-review.md`, invariant 16.
- `specs/deferred_items.md`: plan 29's M4.
- The real root, read at brainstorming (Findings).

## Scope check

Run 2026-09-25, after the design sections were approved. Counted at plan 29's granularity, the
stage is 13 items, Task 0–12:
0. preflight, the branch and the baselines;
1. `footprint` and `prints_of`, with the duality sweep (C2, C3);
2. the event's columns and the ledger's struct type (C4, C6);
3. the counters and `commit`'s counter contract (C5);
4. declaring events, the kinds and the seam (C4, C9);
5. N2, N3, `schedule_divergence` and `routine_cardinality` (C7);
6. the two Req 13 blocks and their way out (C7, C8);
7. the observed footprint, divergence, the state warn and the breaker (C6, C7);
8. V11's probe and the real-vintage footprint check (C10, C11);
9. the retirements and V1's kit (C13);
10. V2's re-gate (C12);
11. the amendments and the docs, M4 included (C14, Amendments);
12. the final gate and the whole-branch review.

**If writing-plans' task list exceeds 14, it stops, and the stage returns through derive-roadmap
before any plan is written** (the owner's rule). The seam, recorded at the roadmap's resume at
S2.3's scope check: the breaker and the profiles retirement move to S2.3b.

## Findings at brainstorming (2026-09-25)

Read-only probes of the real root (`data/store`). Nothing was written to it.
- **The calendar declares each release's period.**
  - Every `empsit`, `jolts`, `cewbd` and `cewqtr` release from 2026-07 to 2026-12 carries a
    `ref_date`. CES's is the 12th, JOLTS's the month's last business day, and BED's and QCEW's
    the 12th of the quarter's last month. `jltst` (2026-07-22) and `prebmk` carry none.
  - The latest releases at or before each program's `T₀` are CES 2026-09-04 (Aug 2026), JOLTS
    2026-09-01 (Jul 2026), BED 2026-07-29 (Q4 2025) and QCEW 2026-08-28 (Q1 2026). These are the
    newest periods the seed vintages carry.
- **QCEW's ZIPs predate their release.**
  - `2025_qtrly_singlefile.zip` and `2026_qtrly_singlefile.zip` are `Last-Modified` 2026-08-21, a
    week before the 2026-08-28 release. Both were first captured at `T₀`, so when they became
    public is unknown.
  - Binding has no look-ahead, so a file that is public before its release binds `out_of_cycle`.
    The first post-`T₀` QCEW release, 2026-12-02, will show which happens.
- **Some events hold several data vintages.**
  - QCEW's Q1 release binds two year-files to one event: Y+1's, which is new, and Y's, which it
    finalizes.
  - QCEW's seed commits 49 vintages under one event.
  - `native.driver.newest_t_max` advances an event's `t_max_*` from the vintages committed so far,
    so staging taken from it depends on vintage order.
- **JOLTS state rows ride the national vintage** (S2.2b Findings). The 09-01 vintage holds 1,175
  state series beside 885 national ones, both through 2026M07. `jltst` may never bind again.
- **CES's CPI-day vintage** binds `out_of_cycle` about monthly. It holds Real Earnings, mostly the
  first print of `t_max`.
- **`registry.RevisionProfile` contradicts Req 13.**
  - CES: it has one 5-year window, where Req 13 gives NSA 21 months and SA 5 years.
  - BED: it has 2 years, where Req 13 gives SA 5 years.
  - QCEW: it has a one-year benchmark, where Req 13 gives none.
  - Only `releases/profiles.py` reads it, and nothing has imported that module since plan 29.
- **`commit`'s `counters` argument** takes one row per `STATE_KEY`, joined onto the rows. A join
  gathers every column. BED's seed commit, 4.56 million rows, already peaks at 11.0–11.8 GiB.
- **The ledger's types have no struct.** `array<string>` is the only nested type.
- **Delta's MERGE round-trips nested columns.** A scratch probe (deltalake 1.6.5, Polars 1.41.2)
  merged `list<struct>` columns the way `put_event` does. The types were kept (Int16, Date,
  Boolean), a null list stayed distinct from an empty one, and a re-merge was idempotent.
- **The real root has no `ledger/release_event`.** S2.2c creates it, after this stage, so the new
  columns need no migration. The scratch clones under `data/s2.2b/` hold the old schema and are
  disposable.

## Owner decisions (2026-09-25)

| # | Question | Chosen | Declined |
|---|---|---|---|
| 1 | Seed counters, and how `benchmark` counts on seed and observed rows (Stage 6's second question) | Structural. A seed row takes its period's stage in the routine footprint at the seed's `t_max`, the terminal revision beyond the reach, and `benchmark` 0. `benchmark` counts per (period, seasonality): AB §6.2, as Req 13 cites it (C5) | program-wide, P1's and P4's rule; null seed counters (AB §6.4) |
| 2 | Counters on a row that its event's footprint does not carry | Structural, from the footprint in force (C5) | the key's prior counters; null |
| 3 | QCEW's fifth-print counters (Stage 6's first question) | (4, 0). QCEW has no annual event, and "final" is the terminal revision (C2) | (3, 1), AB's model |
| 4 | BED's Q1 kind | `benchmark` (C4) | `annual_revision` |
| 5 | The JOLTS state family | Verified: V11's probe of the 09-29 vintage sets it, before S2.2c (C10) | Req 13's interim rule kept; national's footprint adopted unverified |
| 6 | The breaker's denominator (Stage 6's fifth question) | Revisions outside the footprint, over live cells outside it (C7) | share of live cells; share of live series (I §12.9) |
| 7 | Where an event's `t_max` comes from | Declared by the calendar, before any vintage commits (C4) | observed, pre-scanned; a hybrid |
| 8 | A way out of the Req 13 blocks | `findings resolve`, then a re-parse, commits the vintage as classified. N2 and N3 stay hard (C8) | every classify block hard |

Stage 6's third and fourth questions are answered in the design. `prints_of` is `footprint`'s
structural inverse (C3). "Final" is the terminal revision, checked against committed carriages
(C2, C7).

Approved with the design sections:
- structure, the seam and counters as expressions (C1, C5, C9);
- the footprints (C2);
- the counters (C5);
- declaring events, the rules and the way out (C4, C7, C8);
- `prints_of`, the retirements and the record (C3, C13, C14, Amendments);
- the testing, the scope count and the handoffs.

## Changed after the section approvals

These changes were made at the spec's self-review and its independent review (2026-09-25). The
owner approved them on the written spec (2026-09-25), confirming #3 as written:
1. **Which events each rule runs for** (C7's new column).
   - The seed runs N2 and N3 only.
   - The Req 13 blocks, `routine_cardinality`, divergence, the state warn and the breaker run for
     `routine` events.
   - `schedule_divergence` runs for `out_of_cycle` events too.
   - Without this, `qcew_final_label` would have blocked the seed's 49 QCEW vintages.
2. **N3 reads persisted clocks only** (C7). A `scheduled` instant must equal the event's own
   `scheduled_at`, not a release of the live calendar. N3 stays hard (C8), so a calendar that later
   dropped or moved a release would otherwise fail every re-parse, the cut-over's included.
3. **The breaker never evaluates QCEW** (C7).
   - Decision #6's option text said a precision change scores near 1 in every program. QCEW has no
     live cell outside the footprint to count.
   - QCEW's precision defense becomes S2.3b's `qcew_revision_magnitude`, and V13 records the
     coverage.
   - Confirmed by the owner, who declined a within-footprint QCEW check in this stage.
4. **C10's rule is broader than decision #5's option text** ("revise `t_max−1` only"). State takes
   national's footprint when its newest period equals national's and every state change lies within
   national's routine reach, SA tolerance included.
5. **The seed fails without a calendar release** at or before `T₀` (C4), since its `t_max` cannot
   be declared.
6. **A resolved Req 13 block commits as classified** (C8). A benchmark delayed to March therefore
   never steps its cells' count, permanently.
7. **The diff's `current_state` read gains `seasonality` and `geographic_type`** (C12), for the
   breaker's and `benchmark_reference_period`'s denominators. V2's re-gate measures the cost.
8. **Testing** gains a BED case at a non-Q1 release, and a JOLTS case whose concurrent SA revision
   of every series does not trip `benchmark_reference_period`.
9. **The Handoff** gains the QCEW early-posting route (2026-12-02).

## Requirements

### C1 — Structure

- **New modules** in `bls_stats.native`:
  - `native/footprint.py` is pure. It holds each program's reach (C2), `footprint`, `terminal`,
    `annual_period`, `prints_of` (C3), and the conversion from a calendar `ref_date` to a native
    period;
  - `native/classify.py` declares an event (C4), records the observed footprint (C6), and runs the
    classify-stage and differ-stage rules (C7). It reads `ledger/release_event`, the resolved
    calendar and the diff, and writes nothing;
  - `native/counters.py` holds the counter expressions (C5).
- **Changed:**
  - `native/events.py`: the event's three footprint fields and their columns (C4, C6);
  - `capture/ledger.py`: a struct type (C6);
  - `native/commit.py`: the counter contract (C5), the breaker (C7) and the way out (C8);
  - `native/driver.py`: the seam (C9);
  - `findings/rules.py`: the rules' conditions (C7);
  - `bls_stats.registry`: each program gains the thresholds `benchmark_shape` and `mass_change`
    (C7), and `RevisionProfile` and `ProgramSpec.profile` retire (C13).
- **Retired:** C13.
- Every function takes the store root as an argument, as S2.2's do. Every new public symbol has a
  Google-style docstring (`interrogate` at 100%).

### C2 — The footprint

`footprint(program, kinds, t_max, family)` returns the cells a release stages, per
(`geography_family`, `seasonality`, period). Each cell carries its `revision` and a `window` flag.
Req 13's table, as decided here (Y is `t_max`'s year, and every range includes its ends):

| Program (family) | Routine stages (`revision`) | Terminal | Annual event: window-only cells (terminal `revision`, `window`) |
|---|---|---|---|
| `ces` | `t_max` 0 · `t_max−1` 1 · `t_max−2` 2 | 2 | `t_max` = M01: NSA Apr(Y−2)…Oct(Y−1); SA Jan(Y−5)…Oct(Y−1) |
| `jolts`, national | `t_max` 0 · `t_max−1` 1 | 1 | `t_max` = M01: SA and NSA Jan(Y−5)…Nov(Y−1) |
| `jolts`, state | set by V11's probe (C10) | (C10) | none declared (C10) |
| `bed` | `t_max` 0 | 0 | `t_max` = Q1: NSA Q1(Y−1)…Q4(Y−1); SA Q1(Y−5)…Q4(Y−1) |
| `qcew` | Q1 release: Q1(Y) 0, Q4(Y−1) 1, Q3(Y−1) 2, Q2(Y−1) 3, Q1(Y−1) 4 · Q2: Q2 0, Q1 1 · Q3: Q3 0, Q2 1, Q1 2 · Q4: Q4 0, Q3 1, Q2 2, Q1 3 | per quarter: Q1 4, Q2 3, Q3 2, Q4 1 | none |

- **Terminal and final.** The terminal revision is the last routine stage. "Final" (invariant 16)
  means the terminal revision. QCEW has no annual event, so its `benchmark` is always 0 (#3).
- **The window.** An annual event's window starts where its routine stages end. The routine slots
  keep their stage and their count (AB §6.3): CES's Nov(Y−1) and Dec(Y−1), JOLTS's Dec(Y−1) and
  BED's Q1(Y).
- **JOLTS's concurrent adjustment.** At a routine national release, SA cells older than `t_max−1`
  may move.
  - They are tolerated: neither divergence nor the breaker counts them (C7).
  - They are not staged: a JOLTS release does not carry them (P1), and they are not prints.
- **Seasonality and family.**
  - Seasonality is the row's `seasonality`, `S` or `U`; QCEW's rows are all `U`.
  - The family is `state` for a JOLTS row whose `geographic_type` is `state`, `national` for any
    other JOLTS row, and null for the other programs.
- **Every reach is a lower bound** (Req 13). A change outside the reach is a warn (C7), never a
  block. CES's NSA span stays a lower bound until V10.
- **No special cases.**
  - Annual-average periods (M13, Q05, A01) never reach the store, because typing drops them.
  - QCEW's by-size rows take Q1's stage at whichever release carries them.
- **Stored form.** An event's `expected_footprint` is the list of cells it stages, one struct per
  cell: `geography_family` (string, nullable), `seasonality` and `period_code` (strings), `ref_date`
  (date), `revision` (short) and `window` (boolean).
  - The JOLTS SA tolerance is a rule, not a stored cell.
  - It is null for `seed`, `out_of_cycle` and `announcement` events, which carry nothing (P1).
  - It is stored, not recomputed: if V10 or V11 later amends a reach, a past event keeps the
    footprint its counters used.
- `core.periods.shift` and `core.periods.ref_date` supply the period arithmetic.

### C3 — `prints_of` and the duality property

- **What it returns.** `prints_of(program, family, seasonality, period)` returns every release that
  stages the cell: the release's `t_max` and kinds, and the cell's `revision` and `window` there.
- **How it is computed.** By its own inverse arithmetic, never by searching `footprint`. CES's
  routine prints, for example, are at `t_max` ∈ {t, t+1, t+2}, and its benchmark prints are at M01
  of each Y whose window holds t.
- **The duality property** (Req 28). Take every program and family, each seasonality, every `t_max`
  from 2015-01 to 2030-12 with each of its kinds, and every period in that span. Then a cell is in
  `footprint(kinds, t_max)` exactly when that release is in `prints_of(cell)`, with the same
  `revision` and `window`.
  - The kinds are `routine` alone, and `routine` plus `benchmark` at the annual period.
  - The test is a bounded exhaustive sweep of pure arithmetic, since the repository has no
    property-testing library.
- `prints_of` is pure and reads no event. S2.3b's `prints_as_of` applies it to committed events
  (Handoff).

### C4 — Declaring an event

An event is declared once, when the routine handles its first data vintage. The declaration is
persisted with the event (`put_event`) and reused by every later vintage and every re-parse. It is
never re-derived from a calendar that has changed since. An event whose `t_max_*` is set is
declared.
- **`t_max_*`** is the period the event's footprint and counters are computed from. This amends
  S2.2b's "the newest over its data vintages". A vintage's own newest period is recorded in its
  observed footprint (C6), and `driver.newest_t_max` retires.
  - **A `routine` event:** its matched release's calendar `ref_date`, as a native period. The
    matched release is the one in the program's series whose `scheduled_at` is the event's; for
    JOLTS, that is `jolts` for the national family and `jltst` for the state family. A release
    with no `ref_date` (`jltst`) falls back to the vintage's newest period.
  - **The `seed` event:** the program's latest release with a `ref_date` at or before `T₀`; for
    JOLTS, a `jolts` release. With none, each seed vintage fails, naming the program, since its
    counters cannot be assigned.
  - **An `out_of_cycle` event:** the `t_max` in force, meaning the newest `t_max_*` among the
    program's earlier `seed`, `routine` and `out_of_cycle` events. It is advanced to its
    vintages' newest period when that is newer (an early posting, C7).
- **Kinds** (`secondary_kinds`), for a `routine` event only:
  - `benchmark` when its declared `t_max` is its program's annual period: M01 for CES and the JOLTS
    national family, and Q1 for BED (#4). QCEW never gets it;
  - no program assigns `annual_revision`, and `correction` is S6.1's, from errata;
  - Req 13's other inputs, the catalog diff and matched errata, are read by S6.1. S2.3's kinds do
    not depend on them.
- **`expected_footprint`:** `footprint(kinds, t_max_*)` for a `routine` event (C2), and null
  otherwise.
- **Announcements** bypass declaring, the kinds, the footprints and every rule of C7 (P8). Their
  vintages are `skipped` (S2.2b C4) and write no row.
- `release_kind`, which is an input to the event's id, never changes. Declaring sets only the
  columns Req 10 lets `classify` set (as S2.2 amended it).

### C5 — Counters

A row written under event `e` carries two counters (#1, #2):
- **`revision`** is the row's (family, seasonality, period) stage in the routine footprint at
  `e`'s `t_max_*`.
  - A `routine` event uses its own footprint. The `seed` event and an `out_of_cycle` event use the
    routine footprint at their `t_max_*`.
  - A period older than the reach, JOLTS's tolerated SA cells included, takes the terminal
    revision. A period newer than `t_max_*` takes 0.
- **`benchmark`** is the number of the program's `routine` events `b` that meet three conditions:
  `benchmark` is among `b`'s kinds, `b`'s `knowledge_time` is at or before `e`'s, and `b`'s
  `expected_footprint` marks the row's cell `window`. `e` itself counts when it meets them.
  - Seed and `archive` events never count, so a seed row is 0 and the count starts at `T₀`.
  - A routine slot of a benchmark release keeps its count (AB §6.3).
  - It counts per (period, seasonality) and family.

Examples, each also a test:

| Event | Rows → (`revision`, `benchmark`) |
|---|---|
| CES seed, `t_max` Aug 2026 | Aug 2026 (0, 0) · Jul (1, 0) · Jun (2, 0) · older (2, 0) |
| CES `out_of_cycle` on CPI day, 2026-10-15, in force Sep 2026 | Sep Real Earnings, first print (0, 0) · Aug, revised (1, 0) |
| BED routine, 2026-10-28, Q1 2026, `benchmark` | Q1 2026 (0, 0) · NSA Q1–Q4 2025 (0, 1) · SA Q1 2021–Q4 2025 (0, 1) |
| CES routine, Feb 2027, `t_max` Jan 2027, `benchmark` | Jan 2027 (0, 0) · Dec 2026 (1, 0) · Nov 2026 (2, 0) · Oct 2026 SA and NSA (2, 1) · NSA Mar 2025, if changed, (2, 0) with a divergence warn |
| CES routine, Feb 2028, `benchmark` | Dec 2026 (2, 1) · Oct 2026 (2, 2) |
| QCEW routine, the Q1 2027 release | Q1 2027 (0, 0) · Q4 2026 (1, 0) · Q3 (2, 0) · Q2 (3, 0) · Q1 2026 (4, 0) |

- **Computation.** `counters.py` gives `commit` two column expressions over `ref_date`,
  `period_code`, `seasonality` and the family.
  - `revision` is period arithmetic against `t_max_*`, clamped at the terminal revision (per
    quarter for QCEW).
  - `benchmark` is a sum of range tests: one per earlier benchmark event's window cells per
    (family, seasonality), plus `e`'s own.
  - They add two `Int16` columns with `with_columns`. There is no join, and no copy of the rows
    (C12).
- **`commit`'s contract.** `commit(root, diff, event, counters)` takes the expressions in place of
  S2.2's frame of one row per `STATE_KEY`, which retires.
  - Counters are applied after the blocks, to the rows appended.
  - A replay appends nothing, so its counters are never recomputed.
  - `commit_archive` is unchanged (S2.3b).

### C6 — The observed footprint

- **What is recorded.** For each data vintage of a `routine` or `out_of_cycle` event, `classify`
  records what its diff changed, per (family, seasonality, period):
  - `first_prints`, its `first_print` rows;
  - `revisions`, its revisions of existing cells: `revised`, `reinstated`, `suppressed` and
    `unsuppressed` rows.

  `footnote_only` and `deleted` rows are not a period's revision; N4 covers deletes.
- **`observed_footprint`** holds those entries, one struct per (vintage, cell): `file_vintage_id`,
  the cell's four fields, `first_prints` and `revisions` (long).
  - A re-run of a vintage replaces its own entries, so the record is idempotent.
  - A blocked vintage's entries stay, as what was observed.
- **`footprint_divergence`**, for a `routine` event, holds the entries whose `revisions` fall
  outside the staged cells and the JOLTS SA tolerance. It is empty when there are none, and null
  for other kinds.
- Both are null for `seed` and `announcement` events.
- **The struct type.** `capture/ledger.py`'s types gain `array<struct<…>>`, declared per column
  with its fields and mapped to Polars and to Delta. `ledger/release_event` gains
  `expected_footprint`, `observed_footprint` and `footprint_divergence`, created with the table
  (Findings).

### C7 — The rules

`classify` runs the classify-stage and differ-stage rules for each data vintage, between
`diff_vintage` and `commit`.
- Its findings join the diff's, so a block aborts the commit (Req 15's native-stage effect).
- The breaker runs at native commit.
- Announcements run none of these rules (P8).
- Each finding is raised under the vintage's event, so its id is the same at every re-run.

| Rule | Severity, stage | Runs for | Fires when | Its input beyond the declaration |
|---|---|---|---|---|
| `n2_knowledge_time_bound` | block, classify | `seed`, `routine`, `out_of_cycle` | the event's `knowledge_time` is later than the vintage's `first_observed_at` plus the program's tolerance; no event carries `early_artifact` | the vintage's clock |
| `n3_no_feed_knowledge_time` | block, classify | `seed`, `routine`, `out_of_cycle` | the instant does not equal its source's recorded clock. `scheduled` requires the event's own `scheduled_at`. `observed` requires the event's `first_observed_at`, or an earlier event's `knowledge_time` (Req 10's `max(f, kt_prev(A))`). `seed` requires `T₀` as `seed_of` derives it from `ledger/fetch_log`. Only persisted fields are read, never the live calendar, so a later calendar vintage cannot fail a re-parse | the event's and the fetch log's clocks |
| `benchmark_reference_period` | block, classify | `routine`: CES, the JOLTS national family, BED | (a) The declared `t_max` is not the annual period, and more than the `benchmark_shape` share of the family's live series (`unit_key`s) in scope revise a cell older than the routine reach and inside the annual window of `t_max`'s year, the window that year's M01 (BED: Q1) release stages; for JOLTS, NSA cells only. (b) Exactly one of the declared `t_max` and the vintage's newest period (the diff's `t_max`) is the annual period | the observed footprint |
| `qcew_final_label` | block, classify | `routine`: QCEW | A QCEW row is written at its quarter's terminal revision, but the quarter's prints before this event number fewer than its print count less one. Those prints are its seed prints plus the stored `routine` events earlier by `knowledge_time` whose `expected_footprint` holds it. Seed prints are the seed stage plus one within the seed's reach, the print count beyond the reach, and 0 after the seed's `t_max` | committed carriages |
| `schedule_divergence` | warn, classify | `routine`, `out_of_cycle` | Any of: (a) once per event, at its first data vintage, the event carries `late_artifact`; (b) a vintage carries a period newer than its event's declared `t_max`, or, for `out_of_cycle`, newer than the `t_max` in force (an early posting); (c) a CES, JOLTS or BED vintage's newest period is older than its routine event's declared `t_max` | the calendar, the rows |
| `routine_cardinality` | warn, classify | `routine` | Once per event: its declared `t_max` is not one period after the `t_max` in force before it. That is a skipped or combined release, such as 2025-12-16's October and November | the calendar |
| `jolts_state_prior_period_change` | warn, classify | `routine`: JOLTS | state rows change beyond the state family's reach (C10) | the per-row family |
| `footprint_divergence` | warn, differ | `routine` | the vintage has `footprint_divergence` entries (C6) | the observed footprint |
| `mass_change_breaker` | warn, native commit | `routine` | Per family: the vintage's `revisions` outside the staged cells and the JOLTS tolerance, divided by the live cells in its scope outside them, exceed the `mass_change` threshold. A family with no such live cell is not evaluated | `current_state`'s live cells |

- **The seed runs N2 and N3 only.** Every older seed row sits at its terminal revision, so a seed
  run of `qcew_final_label` would ask for the prints before the seed itself, which is circular.
- **An `out_of_cycle` event** runs N2, N3 and `schedule_divergence`. Its corrections are S6.1's
  (`unexplained_mutation`).

- **Thresholds.** `benchmark_shape` and `mass_change` are registry values, 0.5 for every program
  until V13 calibrates both (Req 16).
- **Why (a) counts series.** A benchmark misplaced to M03 revises about 77 of about 1,000 months
  per CES series, which is too few cells for a cell share to see. But it revises nearly every
  series, where a correction revises a handful.
- **The breaker never evaluates QCEW.** Every QCEW year-file that changes at a release lies wholly
  inside its event's footprint, so it has no live cell outside the footprint to count. Req 16 runs
  the breaker for routine events only, so an out-of-cycle QCEW rewrite is left to S6.1's
  `unexplained_mutation`.
  - I §12.9's precision defense for QCEW is therefore S2.3b's `qcew_revision_magnitude`. A
    precision change moves QCEW's revisions far outside the bounds seeded from BLS's revisions
    tables.
  - V13 records QCEW's coverage with the thresholds. This was changed after the section
    approvals, and the owner confirmed it on the written spec (Changed after the section
    approvals, #3).
- **QCEW and `schedule_divergence`.** Clause (c) does not apply to QCEW: at the release of Q1(Y+1),
  Y's file carries only Y.

### C8 — The way out of the Req 13 blocks

- **A resolved Req 13 finding does not block.** This applies to a `benchmark_reference_period` or
  `qcew_final_label` finding that the ledger holds `resolved`, extending S2.2b C10's rule for N6
  (Req 15).
  - After `findings resolve`, `reparse --file-vintage ID` raises the same finding under the same
    id and commits the vintage as classified. The finding stays on record.
  - A new break is a new finding, and it blocks.
- **N2 and N3 stay hard.** A resolved `n2_knowledge_time_bound` or `n3_no_feed_knowledge_time`
  finding still blocks. Either one means binding broke, and the fix is code, then `reparse`
  (Req 15's recovery).
- **What "as classified" means.** A resolved Req 13 block commits the rows with the counters as
  classified. A benchmark delayed to March, for example, commits as a routine release: its deeper
  cells take the terminal revision and keep their prior count, and the finding records it.

### C9 — The seam

`native.driver._handle`, for a data vintage (S2.2b C4):
1. `diff_vintage(root, vintage, stored)`.
2. `classify`. It declares the event if this is its first data vintage (C4), records the vintage's
   observed footprint (C6) and runs C7's rules. It returns the event, the findings and the counter
   expressions.
3. `commit(root, diff with classify's findings, event, counters)`. It upserts the event (kinds,
   footprints, `t_max_*`), applies the blocks (C8), appends with the counters, then runs the
   breaker and N6.

- **The seed** runs the same seam. Its event is declared (C4) and its rows counted (C5), with no
  kinds, no expected footprint and no divergence. Of C7's rules it runs only N2 and N3.
- **Catalog vintages** are unchanged (`commit_catalog`). An event whose first vintage is a catalog
  is declared at its first data vintage.
- **One vintage at a time,** each diff released before the next (V2).

### C10 — The JOLTS state family and V11's probe

- **The probe** runs as Task 8, before S2.2c.
  - On a scratch clone of the real root, it seeds JOLTS and re-parses the runner's first post-`T₀`
    JOLTS vintage (the 2026-09-29 release).
  - Per seasonality, it records the state rows' newest period against national's, and every state
    period that changed.
- **The rule it sets.**
  - National's rule applies if state's newest period equals national's and every state change lies
    within national's routine reach: `t_max`, `t_max−1` and, for SA, the concurrent-adjustment
    tolerance. The state family then takes national's routine stages and tolerance, and
    `jolts_state_prior_period_change` fires only for state changes beyond them.
  - Otherwise Req 13's interim rule stands. The state family stages `t_max` alone (terminal 0), at
    the state rows' own newest period, and the warn fires on any prior-period change.
- **No state annual event yet.** Under either rule, the state family declares no annual event. At
  an M01 national release, state cells get no `window` and their deep changes warn, until a
  post-`T₀` M01 release is observed (V11's annual half).
- **Its record.** The probe's record and the rule it sets are V11's routine half, recorded in the
  BLS spec (A5).
- **It gates this stage's Exit,** because the state counters S2.2c writes are permanent. It runs as
  a late task once the runner has captured the vintage, never as an idle wait.

### C11 — The real-vintage footprint check

- On the same clone, it seeds CES and re-parses the runner's first post-`T₀` CES vintage (the
  2026-10-02 release).
- Each of that vintage and C10's JOLTS vintage classifies `routine` with its declared `t_max`, and
  its observed footprint lies inside the expected one. Any cell outside is recorded, not fixed,
  since every reach is a lower bound.
- If the CES vintage is not yet captured when the task runs, its half is recorded at S2.2c's first
  live parse instead (Handoff). The JOLTS half cannot be deferred (C10).
- The clone's peak RSS for each seed and re-parse is recorded.

### C12 — The budget

- **The re-gate.** BLS V2 re-gates under Req 12's 14 GiB with the declaration and the counters in
  the commit, BED's full-history file included. `native/test_native_v2.py` (`real_store`, `slow`)
  measures BED's full-history seed commit and its daily re-diff in a subprocess, as plan 29 did,
  and records both.
- **What stays cheap.**
  - The counter expressions add columns without a join (C5).
  - The observed footprint is a group-by over the changed rows.
- **What the diff reads.** The breaker's and `benchmark_reference_period`'s denominators count live
  cells and series per (family, seasonality, period). They come from the `current_state` read the
  diff already makes, which gains two columns: `seasonality` and `geographic_type`.

### C13 — Retirements

- `releases/profiles.py` and `tests/releases/test_profiles.py`.
- `registry.RevisionProfile`, `ProgramSpec.profile`, the four `profile=` arguments, and
  `tests/test_registry.py::test_profiles_match_spec_table`.
- `native.driver.newest_t_max` (C4). S2.2b's test of "`t_max_*` the newest over an event's data
  vintages" is rewritten to C4's rule.
- `core.periods.shift` stays, as C2's arithmetic.
- **V1's kit.** Each deleted test's node ID is appended to `data/s0-baseline/allowed_removals.txt`
  with its reason (the roadmap's Conventions). A rewritten test keeps its node ID where it keeps
  its name.

### C14 — Deferred items and docs

- **M4** (plan 29's final review): `docs/bls-stats/concepts/vintage-model.md`'s out-of-cycle
  paragraph states the "not before `kt_prev(A)`" condition, which is its Done-when.
- **Docs,** in the present tense for what this stage ships:
  - `docs/bls-stats/concepts/vintage-model.md`: the counters (its three lines that name S2.3), the
    kinds, the declared `t_max` and the three footprint columns;
  - `docs/bls-stats/concepts/release-detection.md`: its slot-expansion note, and the paragraph
    ending "is stage S2.3's `classify`", become the footprint and the counters;
  - `docs/bls-stats/concepts/change-log.md`: the two-phase commit, with `classify` between the
    phases;
  - `packages/bls-stats/CLAUDE.md`: the package map, where `native/` gains footprint, classify and
    counters, and `releases/` loses profiles.
- **Unchanged lines.** Lines saying S2.2c comes after S2.3 stay, since they remain true until S2.2c
  runs.

## Testing

The plan follows `develop-testing-strategy`: each invariant below gets one focused test at the
cheapest layer that can falsify it.
- **Every test but C12's is offline and unmarked.** It runs under the root `conftest.py`'s
  isolation (M13), against a `tmp_path` root.
- **Fixture stores** take S2.1's archived fixtures and S2.2's derived-vintage helper
  (`tests/native/store_doubles.py`), with `ledger/release_calendar` rows that carry `ref_date`s.

**The footprint and the duality property (C2, C3):**
- each program's routine and annual stages, per C2's table, at a sample `t_max` per rule;
- the JOLTS SA tolerance, which the stored footprint leaves out;
- the duality sweep, 2015–2030, over every program, family and seasonality.

**Declaring and the counters (C4, C5):**
- each of C5's examples;
- QCEW's two-file Q1 event gives identical counters in both vintage orders, and so does the seed's
  QCEW order;
- a declaration is persisted and reused: after a calendar vintage changes the release's
  `ref_date`, a re-parse gives the same `t_max_*` and counters;
- an out-of-cycle vintage carrying a newer period advances `t_max_*` and warns;
- the seed fails, naming its program, when the calendar declares no release at or before `T₀`.

**The rules and the way out (C7, C8):**
- N2 and N3: a fixture event that breaks each writes its block finding and fails the vintage;
- `benchmark_reference_period`:
  - (a) a derived CES vintage at `t_max` M03 that revises every series' SA history blocks, while
    one that corrects a few series only warns (divergence);
  - (a) at a BED Q3 release, a revision of every series' SA history blocks;
  - (a) a JOLTS routine release whose concurrent adjustment revises every series' older SA cells
    does not block, since only NSA cells count for JOLTS;
  - (b) a declared M01 against a vintage whose newest period is M12 blocks;
- the seed runs no rule but N2 and N3: a QCEW seed of final years writes no `qcew_final_label`
  finding;
- `qcew_final_label`: with the Q3 release skipped, the Q1 release's Q3 row blocks; with none
  skipped, it passes;
- `schedule_divergence`, `routine_cardinality`, `jolts_state_prior_period_change` and
  `footprint_divergence`: one case that fires and one that stays quiet, each;
- the breaker: a derived vintage with every value rescaled (a precision change) trips it at warn,
  while an ordinary routine release and a benchmark release do not;
- P8: an announcement's event gets no kinds, no footprints and no finding from C7;
- the way out: a resolved Req 13 block re-parses to `parsed` with its finding still `resolved`,
  and a resolved N2 still fails.

**`real_store`:** C12's V2 is `real_store` and `slow`. C10's probe and C11's check are one-off runs
on a scratch clone, recorded in the plan and in the BLS spec (A5), not tests.

No new `network` test is added.

Commands, all local (there is no push CI):
- `uv run pytest --no-cov` (the default offline tier);
- `uv run pytest -m "not network" --no-cov` (the full local run, C12's test included);
- `uv run ruff check .`;
- `uv run --group docs interrogate -c pyproject.toml packages`;
- `uv run --group docs mkdocs build --strict`.

## Amendments

The plan applies each text verbatim at the named place, after any existing notes there. In each
text, `YYYY-MM-DD` is the day the plan applies it and `NN` is the plan's number. A5 also takes
C10's record where it shows `‹…›`. Nothing else in a text changes.

**A0 — `specs/bls-stats-spec.md`, header**, after the "Updated 2026-09-25 by merge stage S2.2b"
paragraph:

> **Updated YYYY-MM-DD by merge stage S2.3** (plan NN): Stage 6 over observed and seed events:
> Req 10 (the declared `t_max_*`, the kinds and the three footprint columns), Req 13 (`footprint`,
> `prints_of` and the counters), Req 15 (the rules' conditions, and the way out of the Req 13
> blocks), Req 16 (the breaker's denominator), Req 28 (the duality property) and V11 (the state
> family's routine half). Answered: Stage 6's five open questions.

**A1 — Req 10**, after the "Amended 2026-09-24 by merge stage S2.2 (plan 28)" note that ends
"`release_events(program)` reads the table in `knowledge_time` order.":

> *Amended YYYY-MM-DD by merge stage S2.3 (plan NN):* an event is declared once, at its first
> data vintage, and every later vintage and re-parse reuses the declaration.
> - `t_max_*` is the period its footprint and counters are computed from. It replaces S2.2b's
>   "the newest over its data vintages":
>   - a `routine` event's is its matched release's calendar `ref_date`, or the vintage's newest
>     period where the release has none;
>   - the `seed` event's is the program's latest release at or before `T₀`;
>   - an `out_of_cycle` event's is the newest `t_max_*` of the program's earlier events, advanced
>     to its vintages' newest period when that is newer.
>
>   A vintage's newest period is recorded in `observed_footprint`.
> - `secondary_kinds` gains `benchmark` for a `routine` event whose `t_max_*` is M01 (CES, the
>   JOLTS national family) or Q1 (BED). No program assigns `annual_revision`.
> - `expected_footprint` lists the cells a `routine` event stages (Req 13), each with its
>   `revision` and `window` flag. `observed_footprint` records what each of the event's data
>   vintages changed, per cell. `footprint_divergence` holds the observed cells revised outside the
>   expected ones. Each is a list of structs.

**A2 — Req 13**, after the "No cross-program cascade" paragraph, which ends "Each program changes
only on its own release.":

> *Amended YYYY-MM-DD by merge stage S2.3 (plan NN), answering Stage 6's five open questions
> (owner):*
> - `footprint` stages, per (geography family, seasonality, period), a `revision` counted back from
>   `t_max`, and a `window` flag on an annual event's cells beyond the routine reach.
>   - The terminal revision is the last routine stage: CES 2, JOLTS 1, BED 0, and QCEW per
>     quarter (Q1 4, Q2 3, Q3 2, Q4 1). An annual event's window cells take it.
>   - JOLTS's older SA cells, which concurrent adjustment may move, are tolerated but not staged.
> - QCEW's fifth print is (`revision` 4, `benchmark` 0). QCEW has no annual event, and "final" is
>   the terminal revision (invariant 16). BED's Q1 event is a `benchmark`.
> - Counters apply the same way to seed and `out_of_cycle` rows.
>   - A row takes its cell's stage in the routine footprint at its event's `t_max_*`: the terminal
>     revision beyond the reach, and 0 beyond `t_max_*`.
>   - `benchmark` counts, per (period, seasonality), the program's `routine` benchmark events up to
>     the row's whose `expected_footprint` marks the cell `window`. A seed row is 0, and the count
>     starts at `T₀`. P1's program-wide count on archive rows is stage S2.3b's.
> - `prints_of(program, family, seasonality, period)` is `footprint`'s structural inverse, computed
>   by its own arithmetic. The duality property is an exhaustive sweep over 2015–2030.
>   `prints_as_of` is stage S2.3b's.
> - The JOLTS state family follows V11 (its routine half, recorded YYYY-MM-DD). It declares no
>   annual event until a post-`T₀` M01 release is observed.
> - `registry.RevisionProfile` and `releases/profiles.py` are retired. The reaches are authored in
>   `bls_stats.native.footprint`.

**A3 — Req 15**, after the "Amended 2026-09-25 by merge stage S2.2b (plan 29; owner)" note that
ends "it diffs only the rows inside the scope.":

> *Amended YYYY-MM-DD by merge stage S2.3 (plan NN; owner):* `classify` runs between the diff and
> the commit, and its findings join the diff's.
> - Which events each rule runs for:
>   - N2 and N3 run for `seed`, `routine` and `out_of_cycle` events, and the seed runs no other;
>   - `schedule_divergence` runs for `routine` and `out_of_cycle` events;
>   - the remaining rules run for `routine` events.
> - N3 reads persisted clocks only: a `scheduled` instant equals the event's own `scheduled_at`,
>   and no re-parse reads the live calendar.
> - `benchmark_reference_period` reads the observed footprint, not the kinds. It fires in two
>   cases:
>   - the declared `t_max` is not M01 (Q1 for BED), and more than half the family's live series
>     revise cells older than the routine reach, inside the annual window (NSA only, for JOLTS);
>   - exactly one of the declared `t_max` and the vintage's newest period is the annual period.
> - `qcew_final_label` fires when a QCEW row is written at its quarter's terminal revision before
>   the quarter has had its print count. The count takes its seed prints and the earlier `routine`
>   events whose footprint holds it.
> - A resolved `benchmark_reference_period` or `qcew_final_label` finding does not block. After
>   `findings resolve`, a re-parse commits the vintage as classified, and the finding stays on
>   record. N2 and N3 stay hard.
> - `schedule_divergence` also fires for a vintage that carries a period newer than its event's
>   `t_max_*`, and, for CES, JOLTS and BED, for one whose newest period is older than its routine
>   event's. `routine_cardinality` compares a routine event's `t_max_*` with the one in force
>   before it.
> - `footprint_divergence` counts revisions of existing cells (`revised`, `reinstated`,
>   `suppressed` and `unsuppressed`) outside the expected footprint and JOLTS's SA tolerance, for
>   `routine` events.
> - `benchmark_shape` and `mass_change` are registry values, 0.5 for every program until V13.

**A4 — Req 16**, after its "Amended by `specs/bls-stats-merge.md` P8" note:

> *Amended YYYY-MM-DD by merge stage S2.3 (plan NN), answering Stage 6's fifth open question
> (owner):*
> - The share is a vintage's revisions of existing cells outside its event's expected footprint
>   and JOLTS's SA tolerance, over the live `current_state` cells in its scope outside them.
> - It is computed per (program, geography family), with JOLTS rows split by their own geography.
>   A family with no such live cell is not evaluated.
> - An ordinary routine or benchmark release scores near 0, and an undeclared precision change
>   near 1 (I §12.9).
> - The threshold is 0.5 for every program until V13.

**A5 — V11**, after its text, which ends "Interim: warn.":

> *Routine half recorded YYYY-MM-DD by merge stage S2.3 (plan NN):* ‹the probe's record: the state
> and national newest periods, and the state periods that changed, per seasonality›. The state
> family ‹takes national's routine stages and SA tolerance | keeps the interim rule›. The annual
> half waits for the first post-`T₀` M01 release.

**A6 — `specs/bls-stats-spec-roadmap.md`, Stage 6's open questions**, after the bullet "The
breaker's denominator (Req 16; blocks V13).":

> - *Answered YYYY-MM-DD by merge stage S2.3 (plan NN): all five, in `specs/bls-stats-spec.md`
>   Req 13 (QCEW's fifth print, the seed's counters and where the count starts, `prints_of`, the
>   final label) and Req 16 (the denominator).*

## Exit

S2.3 is complete when all of these hold:
1. The Testing section's invariants pass, and so do the full local run, ruff, `interrogate`
   (100%) and `mkdocs build --strict`.
2. Stage 6's exit holds on fixtures:
   - the duality sweep passes;
   - a benchmark-shaped change outside M01 (CES, JOLTS national) or Q1 (BED) blocks;
   - a QCEW quarter written final before its print count blocks;
   - a footprint divergence writes a warn;
   - an injected mass revision trips the breaker at warn.
3. N2's and N3's fixture events write their findings, and an announcement bypasses `classify`,
   `footprint` and the breaker (P8). A resolved Req 13 block re-parses to `parsed`, and a resolved
   N2 does not.
4. C10's probe is recorded and the state family's rule set (A5). C11's check is recorded, or its
   CES half handed to S2.2c.
5. V2 gates BED's full-history seed and daily re-diff under 14 GiB, with the counters in the commit
   (C12).
6. `releases/profiles.py` and `RevisionProfile` are retired and nothing imports them, V1's kit is
   appended (C13), and M4's Done-when holds (C14).
7. A0–A6 are applied and the docs updated (C14).
8. Nothing was written to the real root, and the runner is still at `b50a254`.
9. The completion protocol has run: the stamp on the roadmap's S2.3 entry and the tick, with this
   spec and the plan retired to `specs/completed/` and `specs/plans/completed/`.

## Out of scope

- **S2.3b:** archive events' footprint and counters (P1's program-wide count), `prints_as_of` and
  `qcew_revision_magnitude`.
- **S2.2c:** the live seed, `reparse` and the runner move; the first live `classify`.
- **S4.1 and S4b:** P4's `print_ordinal` and `benchmark_generation` on `ces/`.
- **S6.1:** `correction` from errata, the catalog diff and `unexplained_mutation`.
- **V10, V11's annual half and V13:** they wait for post-`T₀` annual releases and a year of
  footprints.
- **Re-classifying a committed event,** beyond C8's way out.
- **Any write to the real root, and any new `network` test.**

## Handoff to later stages

- **S2.2c:**
  - it seeds the real root with these counters, which are permanent;
  - its `reparse` is the first live `classify`: the pending vintages by then include JOLTS's
    09-29 and CES's 10-02 and CPI-day vintages;
  - BED's 2026-10-28 release (Q1 2026) is the first live benchmark. Captured before the runner
    moves, S2.2c's `reparse` classifies it; after, the daily parse does;
  - the way out (C8) is an operator procedure: `findings list`, judge, `findings resolve`, then
    `reparse --file-vintage`;
  - C11's CES half, if it was handed over.
- **S2.3b:**
  - `prints_as_of` applies C3's `prints_of` to committed events, from their stored `t_max_*` and
    kinds, archive events included;
  - archive events take C2's footprint and C5's `revision`, with P1's program-wide `benchmark`
    among archive events. The per-period count on seed and observed rows stays distinct (#1);
  - `qcew_revision_magnitude`.
- **S4.1 and S4b:** P4's n = 0 fallback takes `benchmark_generation` from the native `benchmark`,
  which counts per period (#1), not P4's program-wide β. They decide whether to count β from
  `ledger/release_event` for those cells too.
- **S6.1:** `correction` joins `secondary_kinds` from matched errata. A QCEW re-print within its
  print count is not a correction (invariant 16's second half). The catalog diff is read there.
- **V10 (Feb 2027), V11's annual half and V13:**
  - V10 checks CES's NSA span;
  - V11's annual half sets the state family's annual reach;
  - V13 calibrates the `benchmark_shape` and `mass_change` thresholds and decides the breaker's
    promotion.
- **The 2026-12-02 QCEW release:** whether it binds `routine`, or whether its file was public early
  and binds `out_of_cycle` (Findings).
  - If early, C4's early-posting rule stages it and `schedule_divergence` warns.
  - But `qcew_final_label` counts only routine carriages, so it would block the 2027 Q1
    finalization (about 2027-09), and P1's carriage would be empty for QCEW.
  - An `out_of_cycle` 12-02 therefore sends QCEW's binding back through the roadmap before then.

## Rollout note

> Roadmap: specs/nfp-nowcast-roadmap.md, Stage S2.3 — on plan completion, tick the stage and re-validate later stages against what shipped.

- One plan, on a local branch. It merges locally, at the owner's choice. Nothing is pushed without
  the owner's explicit go-ahead.
- **Keeping off the real root until S2.2c** (S2.2b's Rollout rule stands). No `bls-stats` writer
  runs from `main` or the plan's branch outside pytest unless `NFP_STORE_URI` names a scratch path
  in the same command. C10's and C11's runs read the real root and write only to their clone.
