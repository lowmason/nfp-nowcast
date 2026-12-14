# Real-time CES–QCEW vintage store — specification (critique revisions)

> For agentic workers: staged by `specs/bls-stats-merge-roadmap.md` — do not derive a
> roadmap from this spec. `specs/bls-stats-merge.md` M6 re-homes each requirement
> (2026-09-22).

| Field | Value |
| --- | --- |
| **Status** | Synthesized from three external reviews of the methodology description; awaiting maintainer review, then roadmap derivation |
| **Describes** | `specs/nfp-vintage-store-methodology.md` (components C1–C9). This spec is normative for the store; the description stays the explanatory record and is amended by R15 |
| **Couples to** | `alt-[removed]-spec.md` (**MS**) and `alt-[removed]-revisions.md` (**MR**) in the [removed] repository (not imported here), the store's consumer. Where a critique point is a modeling decision those documents already made, it is recorded as resolved downstream, not re-decided here |
| **Scope band** | Point-in-time correctness of the store and the contract it hands the model. New modeling structure is out of scope |
| **Disposition** | 39 merged points triaged: 32 accepted (25 become requirements, 4 of them carrying `(open)`; 6 resolved downstream; 1 already shipped), 2 agreements needing no action, 5 rejected; 0 needed user adjudication |

This specification changes how the store identifies, dates, labels, and hands
over what it already holds. It adds one new source (the preliminary benchmark
announcement) and one new derived output (the benchmark wedge as a dated pin).
It does not change what is stored as a value: levels only, as published. Every
requirement cites its origin in the description and in the reviews; rejected
points are recorded in Appendix A with their rationale so a returning objection
can be answered from the record.

## Design provenance

This spec synthesizes one description and three reviews:

- **Description** — `specs/nfp-vintage-store-methodology.md`, reviewed at commit
  `8b15ae4`. Its sections are not numbered, so it is cited by component
  (**M C4**), component step or limitation (**M C4 lim1**), component open
  question (**M C4.Q1**), structural relation (**M R3**), cross-component
  assumption (**M A7**), and system-level open question (**M Q-S3**).
- **Reviews** — `specs/nfp-vintage-store-review-claude.md` (**CL**),
  `…-review-gemini.md` (**GM**), and `…-review-chatgpt.md` (**CG**). None was
  produced through the describe-critique prompt, so none carries C-numbers. CL
  numbers its findings F1–F15 and answers every open question in its §E; those
  are cited as **CL-F9** and **CL-E C2.Q1**, its factual audit as **CL-§D**, and
  its unresolved items as **CL-§G**. GM is unnumbered; its points are numbered
  **GM-1…GM-16** here in order of appearance (Appendix A.2 names each section).
  CG is numbered **CG-1…CG-12** by its judgment-table rows and sections.
  Findings were merged across reviews into deduplicated points **V1–V39**;
  requirements cite the merged point, and Appendix A.2 maps every merged point
  back to its origins.
- **Model spec** — `alt-[removed]-spec.md` cited as **MS §n** and
  `alt-[removed]-revisions.md` (both in the [removed] repository, not imported here) cited as **MR Rn**. These are the store's
  consumer and were approved before this synthesis; they decide every point
  that is a modeling choice.

**None of the three reviews was adjudicated interactively.** CL says so in its
first line. GM records no push-back. CG is a self-declared surrogate: it reports
that it could not run the Chat round-trip, and only its chat summary was saved,
not the full artifact it links. All adjudication was carried during synthesis.
Reliability differs: CL is the most complete (findings, a factual audit of the
description's BLS claims, answers to all 27 open questions, author-year
sources). CG is sound where checkable — its store-identity finding was true at
the reviewed commit — and its release-event schema matches MR R7. GM is a
research report whose sources are uneven (several trade blogs and a state
agency report beside the scholarly ones); its points are weighted as supporting
where CL or CG raise the same point, and on their own only where primary-sourced
to BLS notices (GM-13).

**Staleness.** The description moved after the reviews, in two places, both
fixes the reviews hit: PR #18 (`c63e595`) keyed benchmark restatements by their
generation so incremental maintenance no longer collapses them, and PR #19
(`cd72f24`) masked restatements from the as-of operator and gave them no
cross-generation growth. The method is otherwise unchanged, so the reviews
still target the live method. V4 is recorded as already shipped; the masking
is cited where it settles a point.

## Motivation

The description was written to expose four questions, in priority order: the
growth convention against annual re-basing, the single-vintage administrative
leg and its noise schedule, the diagonal against the full triangle, and the
dating convention. All three reviews answer all four the same way, and the
answers are not independent.

The administrative leg's defect is a filtration violation, not a calibration
problem: a value that incorporates revisions published after D passes the
knowability gate because the gate reads only a first-publication stamp, and no
multiplier on its standard deviation removes information the value already
contains. The growth convention's defect is a consistency violation with the
model spec: the splice month of every cohort carries the whole benchmark wedge
into a growth observation, which MS §7.6 forbids, because benchmark information
is to enter through pins and the administrative leg. The dating defect and the
identity defect are one defect: print ordinal, provenance, and basis are baked
into the row key and inferred by calendar arithmetic, so the schedule rule,
the pairing tolerance, "first written wins", rank-as-ordinal, and the hand
override for the 2025 shutdown are all patches on a missing release ledger —
the ledger MR R7 already requires of this store.

Three further items are new to the reviews and survive verification as errors:
the administrative noise multiplier is defined as a ratio whose denominator is
zero; the boundary-month inflation factor has no derivation; and the
preliminary benchmark announcement, a dated public estimate of the wedge the
model must infer, is absent from the information set even though MS §7.6
already consumes it as a pin.

## Core principle

The store records publication events and the values they carried, and derives
everything else. Knowability is decided by the event that made a value public,
never by arithmetic on a reference month. Attributes the model needs — print
ordinal, benchmark basis, provenance, revision tier, vintage quality — are
derived from the event and travel with the value as metadata. The store never
resolves a modeling question by withholding data: it hands over every
as-published print, tagged, and leaves masking, binding, and weighting to the
model spec. The one exception is the benchmark wedge, which the store removes
from growth observations because its consumer's spec says where that
information enters.

## Indicators

Every requirement carries two annotations so that roadmap derivation can
sequence on cost and risk rather than on document order.

**Importance** — `High` / `Medium` / `Low`, judged by the consequence of *not*
implementing it. **Store impact** — where the change lands: `schema` (row
identity or fields), `build` (bulk reconstruction), `capture` (live or archive
extension), `read path` (as-of operator, growth, targets, snapshot), `source`
(a new input), `docs`. Since 2026-09-22 each indicator line also carries its
**Merge** disposition (`specs/bls-stats-merge.md` M6). The former **Rebuild**
indicator is retired: the consumer performs no rebuild.

Two properties of the set follow. R1, R2, R3 and R7 are supplied by the producer
(`specs/bls-stats-merge.md` M6). **Every other requirement is read-path or
capture work** that can be staged behind a derived diagonal view (R6), so the
legacy model keeps running until the model spec's Phase 2 consumes the new
output.

---

## Requirements

### A. Release ledger, identity, and dating

**R1. Release ledger and release-keyed identity.** The store SHALL maintain a
release ledger: one entry per publication event of each source, carrying an
identifier, the source, the actual publication timestamp, the release type
(monthly, quarterly, benchmark, correction), the benchmark generation β the
release published on (survey), and, for a correction, the entry it supersedes.
Every stored row SHALL be keyed by (series, reference month, release
identifier) in place of the current key of source, adjustment, node, month,
ordinal, provenance, and size cell with the date added for restatements only.
Print ordinal r, provenance b, and basis SHALL be derived from ledger
membership: r counts the releases that have carried month p up to and including
this one, counted from the release that first published p, so two adjacent
months MAY share an ordinal within one release (October and November 2025 in
the 16 December 2025 release). A restatement is an ordinary row of a benchmark
release; its generation is the release's. A BLS correction is a new ledger
entry whose rows coexist with the originals; "first written wins" applies only
to a re-send of the same release with a different value, which remains a
reported conflict. Archive-sourced rows (C3) map their archived vintage date to
the ledger entry it identifies; the calendar-derived date is retained as a
derived attribute for audit. *(V1, V4, V6, V7; M C2 lim3, C3 lim1, lim4, C6
lim1, C9 lim2; M C6.Q1, Q-S7; CL-F9, CL-F13, CL-E C3.Q1; CG-3, CG-4; GM-10;
aligns MR R7.)*

- **(chosen)** release-keyed identity with derived attributes.
- **(rejected)** the patched key that adds the date for restatements only
  (PR #18). It fixed the generation collapse (V4, shipped) but keeps every
  other calendar-derived attribute in the key and cannot represent a
  correction; it is superseded here, not reverted.

> **Importance:** High · **Store impact:** schema · **Merge (2026-09-22):** *Supplied by the producer (`ledger/release_event`, BLS Req 10; P1; P4; P5), with departures recorded at R1: rows are keyed by `knowledge_time` (BLS Req 11, Req 18) with `release_event_id` as a row attribute, so identity is release-keyed where events are unique per instant, which P1 guarantees for archive events and the consumer assumes for live ones by treating rows at one `knowledge_time` as one release; there is no supersedes link (a correction row takes the ordinal of the row it corrects and supersedes it by `knowledge_time`, P4; NFP Verification 6 holds without a link); β lives on rows (P4), not on the event; a re-send with a different value is written under an `out_of_cycle` event and flagged `unexplained_mutation` unless an errata row matches, in which case it carries `correction` (BLS Req 15); the audit copy of the calendar-derived date is dropped. R1's one-based wording ("up to and including this one") is read zero-based per P4.* — `specs/bls-stats-merge.md` M6

**R2. Dating by carrier release; conservative fallback.** Every row's
publication date SHALL be the actual timestamp of the ledger entry that carried
it. For survey ordinal r of month p that is the release that first published
month p+r, not the first-print date offset by r months. Where the archived
schedule has no entry, the fallback SHALL be knowability-conservative — the
latest plausible release date for that slot, never the first of the month — and
every fallback-dated row SHALL be flagged so as-of outputs can report their
share. The C9 pairing tolerance of 15 days SHALL be retired: partners are
same-release rows by construction. *(V2, V3; M C1 step 2, step 5, C1 lim1–2,
C1.Q1–Q2, C9 lim2; CL-F13, CL-E C1.Q1–Q2; GM-9; CG-3.)*

- **(chosen)** structural dating from the ledger.
- **(rejected)** the schedule rule with a tolerance window: stamps land −3 to
  +5 days off, and a first-of-month fallback admits values early, which the
  administrative leg is not protected against.

> **Importance:** High · **Store impact:** build, read path · **Merge (2026-09-22):** *Supplied by the producer: `knowledge_time` resolution (BLS Req 10) plus P1 for archive-dated rows. The consumer reports, by joining `release_event`, the share of fallback-dated rows (`release_kind = archive` with `calendar_fallback`) and, separately, of live `late_artifact` rows.* — `specs/bls-stats-merge.md` M6

**R3. Benchmark basis and generation recorded on every print.** Every survey
row SHALL carry the benchmark basis it was published on: the generation of the
most recent benchmark release at or before its own release, including the three
real-time prints published inside a benchmark release. The store SHALL record a
restatement row for every benchmark generation that re-published a month,
whether or not the value changed, so "restated to an identical value" is
distinct from "not restated". *(V5, V6; M C2 step 2, C2 lim2, lim4, C2.Q1–Q2;
CL-E C2.Q1–Q2; CG-3; MR R7's `benchmark_basis` field.)*

- **(chosen)** an explicit basis attribute derived from the ledger.
- **(rejected)** inferring basis from dates downstream — the description's
  C2 lim4 names this as the current reader's burden.

> **Importance:** High (prerequisite for R4) · **Store impact:** schema · **Merge (2026-09-22):** *Supplied by the producer: `benchmark_generation` on every `ces/` row (P4) and `republished` rows (P5). The generation's name in text is the QCEW data year consumed (BLS Req 13).* — `specs/bls-stats-merge.md` M6

### B. Growth construction and benchmark information

**R4. Basis-consistent cohort growth; no wedge in the growth observation.** The
cohort convention — same ordinal, consecutive months — is retained, as MR R9
requires. But a growth observation SHALL never difference two levels published
on different benchmark bases. At each cohort's splice month (the month whose
ordinal-r print is published inside the benchmark release: January for r = 0,
December for r = 1, November for r = 2) the store SHALL either (a) subtract the
exact same-ordinal basis shift of month p−1, when the store holds p−1 at
ordinal r on both bases — true for r = 2, where the restatement and the third
print coexist — or (b) mask the observation and flag it as an unresolved
splice, when no same-ordinal pair exists (r = 0 and r = 1). Every growth
observation SHALL carry its basis and a splice flag. A proxy for the
missing-ordinal shift (the same release's nearest ordinal-2 shift) MAY be
evaluated as a variant and promoted only if it improves the first-print
nowcast on rolling origins. *(V8, V11; M C7 step 5, C7 lim1–2, C7.Q1, Q-S1;
CL-F3, CL-E C7.Q1, CL-E S1; GM-11, GM-12; CG-2. Conforms to MS §7.6: benchmark
information enters through pins and the administrative leg, not monthly
growth; MR R18 asks for the residual to be measured.)*

- **(chosen)** basis-consistent growth with exact subtraction where the pair
  exists and masking where it does not.
- **(rejected)** within-release growth as the model's observation (V9): it
  mixes ordinals 0 and 1, which removes the per-ordinal error semantics MR R9
  retains, and the headline is already reconstructed exactly from same-release
  levels (MS §7.4).
- **(rejected)** revision-cohort growth with the splice absorbed into noise —
  the current behavior, whose own diagnostic shows one wedge counted three
  times at a February origin.
- **(rejected, deferred)** modeling on levels with a level-shift intervention
  (V10): a model-spec change MR defers; the levels-only store already
  supports it with no store work.

> **Importance:** High · **Store impact:** read path (growth is derived, never stored) · **Merge (2026-09-22):** *Consumer, with a departure recorded at R4: the cohort key is (`source`, `geographic_type`, `geographic_code`, `industry_type`, `industry_code`, `seasonally_adjusted`, `print_ordinal`, `benchmark_generation`), and R4(a)'s same-ordinal pair on both bases is realised as the benchmark event's row for p−1 when that row's `print_ordinal` is at or above the program's routine print count (a restatement) together with its `prev_value` (the same ordinal on β−1); when the benchmark event is itself a routine carriage for p−1 (as after a shutdown), the case routes to R4(b)'s masked splice.* — `specs/bls-stats-merge.md` M6

**R5. Benchmark wedge observations: final and preliminary.** The store SHALL
expose, per node and generation β, the final benchmark wedge as an observation
dated at the benchmark release: the March level of year β−1 as restated by β,
minus the level on the prior basis at the same ordinal, on the NSA series
(the benchmark basis), with the SA restatement recorded alongside because MR
R15 requires the pin basis to be stated and converted explicitly. The store
SHALL ingest the preliminary benchmark announcement — published each August or
September by supersector — as a dated wedge observation at its announcement
date. This is a new source; no code path reads it today. Both SHALL be
delivered as pin rows keyed to the March reference month, each carrying its own
announcement date, so the as-of operator admits each at its own date. *(V11,
V12; M R3, C7.Q2; CL-F5, CL-E C7.Q2; GM-12; MS §7.6; MR R15.)*

- **(chosen)** store-supplied dated pins, final and preliminary.
- **(rejected)** leaving the preliminary announcement out of the information
  set: it is one strong dated signal per year on the hardest month to
  nowcast, and MS §7.6 already consumes it.

> **Importance:** High · **Store impact:** source, read path · **Merge (2026-09-22):** *Consumer for the final wedge: from `revised` or `republished` rows under an event with `benchmark` in `secondary_kinds`, dated at that event; the restated March is that of the data year that names generation β (BLS Req 13: the benchmark carried by January of Y is the Y−1 benchmark). Producer for the preliminary source, live and archived (P8, M8; both from S4).* — `specs/bls-stats-merge.md` M6

### C. As-of operator output

**R6. Every knowable print, release-derived ranks, state carry.** For each
series and month the as-of operator SHALL emit every real-time print knowable
at D — ordinals 0, 1, and 2 with provenance 0 — as three full-history slot
arrays with availability masks (MS §7.2), with growth per R4. Rank SHALL be
release-derived (R1), not recency-derived, so an origin at which a scheduled
release did not occur yields masks rather than an interior-gap error, and the
operator SHALL apply an explicit state-carry rule at such origins as MR R7
requires. The single-observation diagonal SHALL remain available as a derived
selection of the slot arrays, for the legacy model and for parity testing.
Restatements stay masked from the slots (PR #19; MS §7.2). *(V13, V16; M C6
steps 1–5, C6 lim1–4, C6.Q1, Q-S2, Q-S7; CL-F4, CL-E C6.Q1, CL-E S2, CL-E S7;
GM-1, GM-10; CG-3, CG-12; MS §7.2; MR R7.)*

- **(chosen)** three slots with masks; diagonal as a derived view.
- **(rejected)** one diagonal observation per month as the only output: it
  discards the second prints that carry the residual predictive content for
  the first-to-second move (CL-F4).
- **(rejected)** every triangle cell as an independent observation (V15): the
  representation is MS §7.2's three slots; revision innovations are derivable
  from them (CG-12).
- **(rejected)** restatements as growth observations of the latent level
  (V14): MS §7.6 and MR R18 route benchmark information through pins.

> **Importance:** High · **Store impact:** read path, snapshot contract · **Merge (2026-09-22):** *Consumer, unchanged in substance, built from `ces_log` (M4). Ordinals are `print_ordinal` (P4); ledger membership is the row set (P5); slot k at `D` holds the latest row with `print_ordinal = k` and `knowledge_time ≤ D`; an origin at which no release occurred has no event and no row, hence a mask; NFP's "provenance b = 0" is `print_ordinal` below the program's routine print count (3 for CES), not the store's `provenance` column, and rows at or above that count are masked from the slots (a slot row may carry a later `benchmark_generation` than its neighbours, which R4's basis check handles). The diagonal stays available as a derived view. After an `out_of_cycle` correction the corrected row takes the ordinal of the row it corrects and supersedes it in the slot by `knowledge_time` (P4), so the consumer's slot test covers NFP Verification 6 beside V4.* — `specs/bls-stats-merge.md` M6

### D. Administrative leg, point in time

**R7. Vintage quality; exact and retrospective tracks.** Every administrative
row SHALL carry a vintage-quality label: `exact` when the value is proven
published by its ledger release (captured at the release, or dated by an
archive), `retrospective` when the value is the current value at acquisition
stamped with an earlier first-publication date. Knowability for the **exact
track** SHALL use the row's transaction time (acquisition or archive date), so a
retrospective row never enters an exact as-of set for a historical D. A
**pseudo-real-time track** MAY admit retrospective rows at their
first-publication date, carrying the label to the model so it can apply a
final-vintage scale and a signed lookahead bias term (model-side), and every
backtest artifact SHALL name the track it ran. `(open — resolved by
verification, not argument)`: whether any public archive supplies genuine
per-industry as-published administrative values for 2017 onward. If one does,
historical quarters SHALL be re-ingested as exact rows and the retrospective
track shrinks to what remains; if none does, bootstrapped history is
retrospective by construction and is labeled so. *(V17; M A7, C4 step 7, C4
lim1–2, C4.Q1, C8 lim2, C8.Q2, Q-S3; CL-F2, CL-E C4.Q1, CL-E C8.Q2, CL-E S3;
GM-3, GM-7; CG-1.)*

- **(chosen)** a label and two tracks, with the exact track gated on
  transaction time.
- **(rejected)** synthesizing per-industry vintages by projecting survey
  levels with administrative growth or by scaling with national revision
  ratios (V18): it replaces an unobserved fact with model output — the
  description's own rejected alternative, and CG-1 concurs.
- **(rejected)** continuing to stamp near-final values as first publications
  under first-publication multipliers: a multiplier cannot remove information
  the value already contains.

> **Importance:** High · **Store impact:** schema (label), read path · **Merge (2026-09-22):** *Supplied by the producer (P3), with a departure recorded at R7: the exact track is gated by the quality filter, not by transaction time, and knowability on both tracks is `knowledge_time`, which for `exact` rows is a publication instant or, for rows flagged `calendar_fallback` or `late_artifact` and for seed rows, a later bound on it; NFP R7's and Verification 5's "transaction time" read on `knowledge_time`. The pseudo-real-time track is `strict=False` with the label carried into the snapshot; every backtest artifact names its track (V8). R7's open marker is discharged by M8's source table together with BLS V3 and this spec's V13.* — `specs/bls-stats-merge.md` M6

**R8. Live capture appends every revision.** Live capture SHALL append each
published revision of an administrative quarter as a new row under the release
that carried it, ordinal derived from ledger membership, instead of freezing
the first publication. The quarter-dependent rank rule C6 inherited from a
multi-vintage design is replaced by R6's release-derived selection. *(V19; M C3
lim2, C3.Q2, C6 step 4, C6 lim5; CL-E C3.Q2; GM-7.)*

- **(chosen)** capture every revision.
- **(rejected)** freeze the first publication: leaves ordinal 0 with two
  meanings across the bootstrap seam.
- **(rejected)** overwrite with the latest value: re-introduces lookahead.

> **Importance:** Medium · **Store impact:** capture · **Merge (2026-09-22):** *Supplied by the producer: BLS Req 11's append-only log and `ingest`. The consumer's forward capture is removed (M3).* — `specs/bls-stats-merge.md` M6

### E. Measurement metadata and the adjustment contract

**R9. Metadata replaces the fixed schedule.** The store SHALL hand the model,
per administrative observation: the revision tier actually held (the ordinal
under R8, or the vintage-quality label under R7), the month position within
the quarter, the quarter identifier, and a cross-quarter seam indicator — one
when month p and month p−1 lie in different quarters — distinct from position.
The undocumented post-2020 boundary inflation factor SHALL be retired from the
hand-off. The multiplier table SHALL be re-derived on the public national and
state revision series under an explicit, well-posed definition — root mean
square of the revision from tier r to final, divided by a stated final-vintage
growth-error scale, never by the final vintage's revision against itself — and
delivered only as documented reference information, not imposed; scale
estimation by tier and position is the model's (MS §5.2's administrative row
carries revision-tier and month-position variance). *(V20, V21, V22, V23; M C8
steps 2–4, C8 lim1–4, C8.Q1–Q3, Q-S4; CL-F1, CL-F11, CL-F12, CL-E C8.Q1–Q3,
CL-E S4; GM-6; CG-5, CG-10.)*

- **(chosen)** metadata plus a re-derived reference prior.
- **(rejected)** fixed multipliers transferred from the national total to
  every industry and year: unverifiable from any published statistic.
- **(rejected)** months 1 and 3 as the only seam structure: the growth seam
  between quarterly packages falls at month 1 alone; position may still carry
  its own empirical factor.

Within-quarter shared-report covariance (V23) is model-side and deferred by
MR; this requirement supplies the quarter identifier it would need.

> **Importance:** Medium-High · **Store impact:** read path, snapshot contract, docs · **Merge (2026-09-22):** *Consumer, unchanged. Tier is `print_ordinal` for `exact` rows and `vintage_quality` for `retrospective` rows; month position, quarter identifier and seam indicator are computed from `ref_date` and `period_code`. The multiplier table is re-derived from public revision series as documentation only.* — `specs/bls-stats-merge.md` M6

**R10. Both adjustment states delivered, tagged; duplication resolved
downstream.** The store SHALL continue to deliver seasonally adjusted and
not-seasonally-adjusted survey observations for the same month, each tagged
with its adjustment state and, for the adjusted series, its seasonal-factor
vintage — the release, since adjustment is concurrent — so the model can mask
the adjusted duplicate of an active unadjusted row or bind their errors (MS
§9.6; MR R10, R29). The store SHALL NOT withhold a leg. *(V24; M A6a, Q-S5;
CL-F7, CL-E S5; GM-15; CG-6.)*

- **(chosen)** deliver both, tagged.
- **(rejected)** an unadjusted-only hand-off: a modeling decision the model
  spec made differently, and a loss of as-published data.

> **Importance:** Medium · **Store impact:** snapshot contract, docs · **Merge (2026-09-22):** *Consumer, unchanged; `seasonally_adjusted` is on the row and the factor vintage is the row's `release_event_id`, for `republished` rows included.* — `specs/bls-stats-merge.md` M6

### F. Precision, classification, and targets

**R11. Published precision preserved and recorded.** `(open — resolved by
verification, not argument)`: whether the survey vintage files carry
one-decimal precision (hundreds of jobs) for sub-supersector series, as the CES
flat files do. If they do, the store SHALL preserve it — the triangle parser
already reads levels as floating point — record precision per node, and hand
the model a rounding floor per observation; the description's "rounded
thousands" statement becomes per-node. If they do not, the floor is half a
thousand for every node and the statement stands. *(V27; M A2, C2 lim2; CL-F8,
CL-§G.)*

> **Importance:** Medium · **Store impact:** verification, read path · **Merge (2026-09-22):** *Consumer for the read path, verification via V6: the consumer records per-node precision from the seed report and hands the model a rounding floor per observation in the snapshot. Values are Float64, compared numerically and never rounded except BLS Req 21's average-weekly-wage recompute (whole dollars). The description change is R15's.* — `specs/bls-stats-merge.md` M6

**R12. Classification bridge across the NAICS 2022 conversion.** `(open —
resolved by verification, not argument)`: whether the 2017-to-2022
reclassification moved employment across any cell the concordance pulls, at
the store's aggregation levels, and when the administrative program converted
its own history. Where a pulled cell is affected, the store SHALL apply a
vintage-aware concordance — the classification each leg actually published
under at each release — with an explicit bridge at the conversion release.
Where every pulled cell is invariant, the single concordance stands with the
check recorded. The definitional-residual bands of C4 SHALL be tested for a
break at the conversion. *(V28; M A3, C4 step 8, C4 lim4, Q-S9; CL-F14, CL-E
S9, CL-§G; GM-16; CG-7.)*

- **(chosen)** verify, then bridge where needed.
- **(rejected)** assuming invariance untested: the survey's conversion
  reclassified a material share of employment, and pre-conversion real-time
  prints were published under the old classification.

> **Importance:** Medium · **Store impact:** lookups, conditional build · **Merge (2026-09-22):** *Supplied by the producer on R12's invariance branch: BLS Req 24's recorded finding that no NAICS 2012→2017 or 2017→2022 link crosses a CES sector is the recorded check for every cell the producer derives, and `naics_vintage` (Req 24 as amended by P6) labels the classification each row was published under; QCEW before 2011 Q1 is native-only. NFP Verification 3's residual-band break test stays a consumer test, and a break would need a Req 24 amendment outside P1–P12.* — `specs/bls-stats-merge.md` M6

**R13. Targets: the published change where carried; per-ordinal;
basis-consistent truth alongside.** The headline target SHALL remain the
within-release first-print change. `(open — resolved by verification, not
argument)`: whether the survey vintage files carry the published
over-the-month change directly. If so, the store SHALL ingest it as the
canonical target and assert equality with the difference of stored levels,
treating a mismatch as a finding rather than tolerating it; if not, the level
difference stands with its reproduction tests. The store SHALL also expose the
same-release change at ordinals 1 and 2 — the second- and final-print targets
of MS §7.1 — and a basis-consistent later truth, the difference of the
latest-published level series, as a diagnostic truth scored alongside the
first print. Pairing is same-release by construction (R1); the benchmark-month
fallback becomes the same-release restatement row. *(V29, V30; M C9 steps 1–3,
C9.Q1, M R6; CL-E C9.Q1; CG-8; MS §7.1, §7.4.)*

- **(chosen)** the published change when carried, else the level difference,
  plus per-ordinal and basis-consistent truths.
- **(rejected)** a single first-print truth with no revised-truth diagnostic:
  it cannot detect a systematic first-print bias.

> **Importance:** Medium · **Store impact:** read path · **Merge (2026-09-22):** *Consumer, with a departure recorded at R13: its ingest-as-canonical branch is not taken (the producer stores levels only, BLS Req 11, Req 18); NFP Verification 4's equality check runs once in the seed report (M8) and any mismatch is recorded there, not as a `ledger/finding` row; the level difference is the canonical target on both branches. Pairing is same-release by `release_event_id` where the event carries p−1 (ordinals 0 and 1 under every routine event; every ordinal under a benchmark event, where the partner is the restatement row); where it does not (the ordinal-2 target under a routine event, whose footprint stops at `t_max−2`), the partner is p−1's latest row with `knowledge_time` ≤ the event's, read by `ces_as_of` at that instant, which is its ordinal-2 row on the same basis.* — `specs/bls-stats-merge.md` M6

### G. Size cells and documentation

**R14. Suppressed size cells imputed by constrained raking.** Withheld size
cells SHALL be imputed by constrained raking of bucket values to the
unsuppressed all-sizes total per node and to the unsuppressed size-class totals
across nodes, replacing the drop-and-override rule, and imputed cells SHALL be
flagged. The dimension is unconsumed today, so this is Low and self-contained.
*(V34; M C5 steps 2–4, C5 lim3, C5.Q1; CL-E C5.Q1; GM-5.)*

- **(chosen)** raking to known margins.
- **(rejected)** dropping withheld cells: biases every bucket downward,
  unevenly by industry and size.

> **Importance:** Low · **Store impact:** build · **Merge (2026-09-22):** *Moves from "store build" to `nfp-ingest`, over BLS Req 18's stable downstream contract columns `scope_deviation`, `suppressed_members` and `not_derivable_reason`, plus `n_suppressed` and `establishment_completeness`, which this consumer also reads. The separate logging-imputation repository reads the same contract for a different purpose; both are consumers and neither feeds the producer.* — `specs/bls-stats-merge.md` M6

**R15. Description corrections.** The methodology description SHALL be
amended: the multiplier definition (R9's well-posed form); the precision
statement (R11's outcome); the administrative release-lag wording ("about five
months to the news release, full data about two weeks later, within six
months" rather than a fixed five or six); relation R2 and assumption A4
restated as approximately constant, with time variation carried downstream by
the model's scope-wedge state and administrative seasonal scale (MS §7.5);
assumption A6 restated to say which dependencies the model resolves (adjusted
versus unadjusted, and the same-month common error: MS §9.6, MR R10, R29) and
which the store removes (the splice wedge: R4). *(V20, V26, V27, V39; CL-§D,
CL-F1, CL-F6, CL-F8; GM-14.)*

> **Importance:** Low · **Store impact:** docs · **Merge (2026-09-22):** *Docs, unchanged.* — `specs/bls-stats-merge.md` M6

### Ranked summary

| Importance | Requirements | Character |
| --- | --- | --- |
| **High** (7) | R1, R2, R3, R4, R5, R6, R7 | A filtration violation, a model-spec violation, or a missing contract the model spec already assumes |
| **Medium** (6) | R8, R9, R10, R11, R12, R13 | Real defects with bounded blast radius, or metadata the model needs to do what its spec says |
| **Low** (2) | R14, R15 | Self-contained improvements and documentation |

R1, R2, R3 and R7 are supplied by the producer (`specs/bls-stats-merge.md` M6). R4 depends
on R3; R5's final wedge is derivable once R3 lands and its preliminary source is
independent; R6 depends on R1 for release-derived rank and on R4 for its growth.
R9, R10, R13 are read-path and contract work that can proceed against the
current store behind the derived diagonal.

---

## Verification

Each bullet names an observable outcome. The four `(open)` markers are
discharged by bullets 1–4; bullet 1 blocks the design branch of R7 and R8.

1. **Administrative archive search** *(discharges R7's open)* — public sources
   for as-published per-industry administrative values from 2017 onward are
   enumerated and checked: web-archive captures of the quarterly files, the
   BLS national and state revision dataset, and academic real-time datasets.
   The result is recorded per quarter as exact-recoverable or not, and it
   selects R7's branch. **This SHALL be obtained before R7 and R8 are
   designed.**
   *Discharged 2026-09-27 by `specs/bls-stats-merge.md` V13 (merge stage S2.4, plan 31;
   `specs/completed/bls-stats-merge-s2.4-findings.md` §8): the BLS revisions CSV recovers
   as-published total-covered values from 2017 Q1. Per industry, the archived singlefiles hold each
   year's terminal prints as published for 2017 and 2019–2025, and 2026 Q1's first print; Wayback
   captures would add prints for 39 quarters, raising 32 quarters' verdicts, but only through
   downloads not made; no academic dataset adds any. R7's chosen branch stands, its exact track the
   CSV's cells and those prints (D5).*
2. **Vintage-file precision** *(discharges R11's open)* — the survey vintage
   files are inspected by series for decimal places and compared with the flat
   files; per-node precision is recorded and the rounding floor set from it.
3. **Classification invariance** *(discharges R12's open)* — a cell-by-cell
   2017-to-2022 comparison at every pulled cell is recorded, together with the
   administrative program's own conversion date; either the residual bands
   show no break at the conversion or the bridge is applied and the bands
   re-seeded.
4. **Published-change columns** *(discharges R13's open)* — the vintage files
   are inspected for over-the-month change fields; if present, equality with
   the level difference holds for every first-print month, or each mismatch
   is explained and recorded.
5. **Release ledger** — every stored row resolves to exactly one ledger entry;
   every ledger date is an archived release timestamp or a flagged
   conservative fallback; the random-D no-lookahead property holds on
   transaction time for both legs; October and November 2025 both sit at
   ordinal 0 in the 16 December 2025 release, and the headline pairing
   reproduces both archived headlines (MR R61's fixture).
6. **Correction and supersession** — a synthetic correction enters as a new
   ledger entry; the original row persists; the as-of operator returns the
   corrected value only for D at or after the correction date.
7. **Generations** — every benchmark generation that touched a month is a
   distinct row, value-changed or not; consolidation leaves the generation
   count unchanged; the PR #18 fan-out test stays green under the new key.
8. **Basis-consistent growth** — no growth observation differences levels of
   two bases; at every splice month the exact-subtraction cases match the
   restatement-derived shift to the published unit and the masked cases carry
   the splice flag; the three-times-counted wedge at a February origin (M C7
   step 5) is absent from the slot arrays; the cohort-versus-headline gap
   diagnostic is re-measured and reported.
9. **Pins** — for every generation the final wedge row equals the March
   restatement difference at the same ordinal on the unadjusted series and is
   dated at the benchmark release; the preliminary wedge row is dated at its
   announcement and matches the published preliminary figure per supersector;
   an as-of set before either date contains neither.
10. **Slot output** — for sampled D the three slot arrays hold exactly the
    prints the ledger says were knowable, masks elsewhere; the derived
    diagonal equals the legacy as-of output on the pre-shutdown window; the
    A2 golden is re-baselined once, deliberately, with every difference
    explained.
11. **Administrative tracks** — no exact-track as-of set contains a
    retrospective row; every backtest artifact names its track; labeled rows
    carry the label into the snapshot.
12. **Measurement metadata** — every administrative observation carries tier,
    position, quarter, and seam flag; the boundary inflation factor is absent
    from the snapshot; the re-derived multiplier at the national total matches
    realized revision root-mean-square error within its stated tolerance and
    its definition has a nonzero denominator.
13. **Published revision statistics as ground truth** — the store's
    reconstructed first-to-second, second-to-third, and benchmark revisions
    for total nonfarm reproduce the BLS revision tables for every month in the
    horizon at published precision; reconstructed first prints match the
    real-time archive's initial-release series for every month from 2017
    onward, extending the 15-month spot check.
14. **Shutdown replay** — adversarial replays at the 2025 and 2018–19 shutdown
    origins produce masked slots and state carry, no interior-gap failure,
    and no value dated before its release.
15. **Both adjustment states** — every adjusted row carries its factor
    vintage; the snapshot delivers both legs tagged; the model's
    duplicate-masking rule finds the fields it needs.
16. **Size raking** — imputed buckets sum to the unsuppressed margins; imputed
    cells are flagged; additive closure holds at first-quarter months; no size
    rows appear outside the first quarter.
17. **Description amended** — R15's changes are in the description and the
    decoupling checker reports no new smuggled identifiers.

## Out of scope

Deferred or resolved elsewhere, with origins retained so a returning point can
be answered from the record:

- **Level-space measurement** — modeling on levels with a level-shift
  intervention, and the moving-average correlation that differencing induces
  *(V10, V25; CL-F3, CL-F15; CG-2, CG-9)*. Model-side; MR defers the
  level-space equation. The levels-only store already supports it with no
  store work.
- **Within-quarter error covariance or quarter-as-constraint** *(V23;
  CL-F12)* — model-side; R9 supplies the quarter identifier and seam flag.
- **Binding adjusted and unadjusted errors, or a stochastic seasonal**
  *(V24; CL-F7; GM-15; CG-6)* — MS §9.6, MR R10, R29; R10 here is the contract
  side.
- **Time-varying coverage residual** *(V26; CL-F6; GM-14)* — MS §7.5's
  scope-wedge state and the administrative seasonal scale; R15 restates the
  description's assumption.
- **Informative priors from published survey standard errors and revision
  tables** *(V31; CL-F10)* — MR R56. Verification bullet 13 uses the same
  tables as ground truth for the store, which is the store's side of it.
- **News-versus-noise and forecast-rationality tests** *(V33; GM-2)* — MS
  §13.5's revision audit and MR R13; R6's slot arrays are their input.
- **Birth-death methodology regime and response-rate covariates** *(V36, V37;
  GM-13, GM-8)* — MR R8 and R10.
- **Restatements as observations of the latent level** *(V14)* — rejected;
  Appendix A.1.
- **Household survey** *(V38; GM-15)* — agreement that it stays out.
- Indicator censoring, the government forecast, seasonal
  adjustment, and sub-national geography, as the description scopes them.

## Rollout note

**Verification bullet 1 comes first.** The administrative archive search
decides whether R7 has an exact historical track at all, and R8's capture
design follows from the same answer. Roadmap derivation SHALL place that search
ahead of R7 and R8 and SHALL not stage either on an assumed branch.

The consumer performs no rebuild; the one re-baseline of golden A1 and golden A2
happens in stage S5 against the producer's store, with every difference attributed
(`specs/bls-stats-merge.md` V8).

**The legacy model keeps running.** R6's derived diagonal preserves the current
as-of output until the model spec's Phase 2 (MS §13.5) consumes the slot arrays.
The snapshot contract version SHALL bump when the new fields land; the model
package imports nothing from the store, so this contract is the whole coupling
and SHALL be tested from both sides.

**Sequencing that follows from the requirements.** R1 SHALL precede R2, R3,
R6's release-derived rank, and R7's label. R3 SHALL precede R4, and R4 SHALL
precede R6's growth. R5's final wedge follows R3; its preliminary source is
independent and MAY be staged early. R9, R10, and R13 are read-path and
contract work that MAY proceed against the current store. Bullets 2–4 are
cheap file inspections and SHOULD run early so R11–R13 know their branch.

**Coupling to the model spec.** MR R7 (the ledger), MR R9 (the cohort
convention retained), MR R15 and MS §7.6 (pins), MS §7.2 (slot arrays), and MR
R61 (archived-release fixtures) all assume this store. The roadmap SHOULD stage
R1, R5, and R6 so that MR R61's Phase-0 fixtures can run against it.

**Decision point, not a requirement** *(V17)*: once R7 is in place, historical
evaluation has two admissible tracks — exact, which drops the administrative
leg wherever bootstrapped history is retrospective, and pseudo-real-time,
which admits labeled retrospective rows. Which track headlines an accuracy
verdict is the maintainer's call; this spec only requires that both be reported
with the label.

---

## Appendix A — Critique disposition

### A.1 Rejected

| # | Point | Source | Rationale |
| --- | --- | --- | --- |
| V9 | Feed the model within-release (headline) growth instead of cohort growth | CL-F3, CG-2 | MR R9 retains cohort growth for per-ordinal error semantics and reconstructs the headline exactly from same-release levels (MS §7.4); the wedge problem is solved by basis consistency (R4), not by mixing ordinals |
| V10 | Model on levels with a known-date level-shift intervention | CL-F3, CL-F15, CG-2, CG-9 | A model-spec change MR defers (Out of scope: level-space equation); the store already holds levels only, so nothing store-side blocks it later |
| V14 | Let benchmark restatements enter as observations of the latent level with their own scale | CL-F4, CL-E C6.Q2 | MS §7.6 routes benchmark information through pins and the administrative leg; MR R18 asks the residual to be measured; PR #19 masks restatements accordingly. R5 supplies the pins instead |
| V15 | Ingest the full revision triangle as a stacked vector of independent observations | GM-1 | The chosen representation is MS §7.2's three full-history slots with masks (R6); revision innovations are derivable from them, and CG-12 warns against treating every cell as an independent measurement |
| V18 | Synthesize point-in-time administrative values by projecting survey levels with administrative growth, or by scaling industries with national revision ratios | GM-4 | Replaces an unobserved historical fact with model output; the description rejected the ratio form and CG-1 concurs. R7 labels what is known instead |

### A.2 Merged-point disposition

Verdicts: **accept** (becomes a requirement), **accept · downstream** (already
decided by MS/MR; recorded in Out of scope), **accept · shipped** (landed before
synthesis), **agree** (no action), **reject** (A.1). GM points are named by the
section of the Gemini review they come from.

| # | Point | Origins | Verdict | Where |
| --- | --- | --- | --- | --- |
| V1 | Identity should be release-keyed (bitemporal); ordinal, basis, provenance derived; corrections representable | CL-F9; CG-3 (release events first-class); GM-10 (as-of operator and shutdowns); M C6.Q1, Q-S7 | accept | R1 |
| V2 | Date later ordinals by the release that carried them | CL-F13; GM-9 (schedule rules vs structural timestamps); CG-3; M C1.Q1 | accept | R2 |
| V3 | Knowability-conservative fallback, not first-of-month | CL-F13; GM-9; M C1.Q2 | accept | R2 |
| V4 | Row key cannot preserve multiple benchmark generations | CG-4; CL-F9; M C2 lim3 (pre-fix) | accept · shipped (PR #18 `c63e595`; description `2d0a6a5`) | R1 supersedes |
| V5 | Record the benchmark basis on every real-time print | CL-E C2.Q1; CG-3 schema; M C2.Q1; MR R7 | accept | R3 |
| V6 | Record every generation that touched a month, value-changed or not | CL-E C2.Q2; M C2.Q2 | accept | R3 |
| V7 | Archive rows: actual vintage date as transaction time, calendar date derived | CL-E C3.Q1; M C3.Q1 | accept | R1 |
| V8 | The splice month carries the whole wedge into growth; use basis-consistent growth | CL-F3; GM-11 (cohort convention vs headline target), GM-12 (benchmark splice distortion); CG-2; M C7 lim1, C7.Q1, Q-S1 | accept | R4 |
| V9 | Within-release growth as the model's observation | CL-F3 alternative; CG-2 | reject | A.1 |
| V10 | Model on levels with a level-shift intervention | CL-F3, CL-F15; CG-2, CG-9 | reject (deferred by MR) | A.1, Out of scope |
| V11 | The wedge is observable at the benchmark release; model it as a known dated intervention | CL-E C7.Q2; GM-12; M C7.Q2; MS §7.6 | accept | R5 |
| V12 | The preliminary benchmark announcement is an ignored dated information event | CL-F5; MS §7.6; MR R15 | accept | R5 |
| V13 | The diagonal discards prints the target needs; hand over every knowable print | CL-F4; GM-1 (diagonal vs full triangle); CG-12; M C6 lim3, Q-S2; MS §7.2 | accept | R6 |
| V14 | Restatements as observations of the latent level | CL-F4; CL-E C6.Q2; M C6.Q2 | reject | A.1 |
| V15 | Full triangle as stacked independent observations | GM-1 | reject | A.1 |
| V16 | Rank-as-ordinal fails under irregular schedules; select by release event; carry state when no release | GM-10; CL-E C6.Q1, S7; CG-3; M C6 lim1–2; MR R7 | accept | R6 |
| V17 | Single-vintage administrative leg: lookahead value, first-publication date and scale | CL-F2; GM-3 (single-vintage lookahead bias); CG-1; M A7, C4 lim1, C4.Q1, C8.Q2, Q-S3 | accept `(open)` | R7 |
| V18 | Synthesize per-industry vintages by projection or national ratios | GM-4 (synthesizing early benchmark estimates) | reject | A.1 |
| V19 | Live capture should append every revision as a new ordinal | CL-E C3.Q2; GM-7 (frontier extension, mixed semantics); M C3.Q2 | accept | R8 |
| V20 | The multiplier definition divides by a zero | CL-F1; CG-5 | accept | R9, R15 |
| V21 | Fixed transferred multipliers should give way to estimated scales; retire the undocumented boundary factor | CL-F11; GM-6 (measurement-scale schedule); CG-5; M C8.Q1, Q-S4 | accept (store: metadata; estimation downstream) | R9 |
| V22 | The growth seam is at month 1 alone; flag cross-quarter separately from position | CG-10; M C8.Q3 | accept | R9 |
| V23 | Within-quarter counts share a report; model the covariance or the quarter constraint | CL-F12; M C4 lim5, C8.Q3 | accept (metadata) · downstream (covariance) | R9, Out of scope |
| V24 | Adjusted and unadjusted observations double-count sampling error | CL-F7; GM-15 (observation dependence); CG-6; M A6a, Q-S5 | accept · downstream (MS §9.6, MR R10, R29); withholding rejected | R10, Out of scope |
| V25 | Cohort differencing induces moving-average correlation | CL-F15; CG-9; M A6c | accept · downstream (with V10) | Out of scope |
| V26 | A constant coverage residual fails at seasonal and within-quarter frequencies | CL-F6; GM-14 (universe gap); M A4, C4.Q2, Q-S6 | accept · downstream (MS §7.5) | R15, Out of scope |
| V27 | Sub-supersector series are published to one decimal; record precision and a rounding floor | CL-F8; M A2 | accept `(open)` | R11 |
| V28 | One NAICS-2022 concordance over 2017+ is not vintage-accurate | CL-F14; GM-16 (classification drift); CG-7; M A3, C4 lim4, Q-S9 | accept `(open)` | R12 |
| V29 | Ingest the published over-the-month change as the canonical target | CG-8 | accept `(open)` | R13 |
| V30 | Score a basis-consistent later truth alongside the first print; per-ordinal targets | CL-E C9.Q1; M C9.Q1; MS §7.1 | accept | R13 |
| V31 | Use published survey standard errors and revision tables as priors | CL-F10; M Q-S8 | accept · downstream (MR R56); store side is Verification 13 | Out of scope |
| V32 | Event-oriented validation: per-event filtration test, shutdown replay, published-change reproduction, no-unflagged-wedge, track-stratified backtests, bridge closure, correction test | CG-11; CL-E S8; GM-2; M Q-S8 | accept | Verification 5–14 |
| V33 | Forecast-rationality and news-versus-noise tests | GM-2 (measurement error dynamics) | accept · downstream (MS §13.5, MR R13); enabled by R6 | Out of scope |
| V34 | Impute withheld size cells by constrained raking | CL-E C5.Q1; GM-5 (suppressed cells); M C5.Q1 | accept | R14 |
| V35 | March-assigned establishment size versus firm-level binning (withdrawn 2026-12-13) | CL-E C5.Q2; M C5.Q2 | agree, no action | Out of scope |
| V36 | The birth-death model overhaul is a structural break in first-print variance | GM-13 (2026 birth-death overhaul) | accept · downstream (MR R8) | Out of scope |
| V37 | Track response-rate metadata as a covariate | GM-8 (response-rate degradation) | accept · downstream (MR R8, R10) | Out of scope |
| V38 | Excluding the household survey is sound | GM-15 | agree, no action | Out of scope |
| V39 | Description wording: administrative release lag; multiplier definition; precision; residual constancy | CL-§D, CL-F1, CL-F8, CL-F6 | accept | R15 |
