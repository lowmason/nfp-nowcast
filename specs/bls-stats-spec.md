# bls-stats — CES-coded vintage store for QCEW, CES, JOLTS and BED — Design Spec

> For agentic workers: staged by `specs/bls-stats-merge-roadmap.md` — do not derive a roadmap
> from this spec. `specs/bls-stats-merge.md` M5 amends it (2026-09-22; dated notes at each
> amended requirement).

**Status: OWNER-REVIEWED (2026-09-21)** — synthesized, adversarially reviewed and owner-reviewed;
ready for roadmap derivation. **All fourteen interpretations are confirmed**: #1–#10 on 2026-09-13,
and on 2026-09-21 #11–#14, which came up while the follow-up decisions were folded in. The
follow-up decisions (F1–F10) are folded in too. All are recorded under Rollout note → Owner
decisions, and each interpretation is tagged inline as `(chosen; confirmed by owner <date>, #n)`.
This spec replaces the as-built BLS spec as the normative target. That as-built
document remains the evidence base for "implemented-as-specified" verdicts.

**Amended 2026-09-22** by `specs/bls-stats-merge.md` M5 (P1–P12): a dated note sits at each
amended requirement. The merge spec is normative where the two differ; staging is
`specs/bls-stats-merge-roadmap.md`.

**Updated 2026-09-23 by merge stage S1.1** (plan 22; the S1.1 findings record):
Req 8's enumerated artifacts and `Accept-Encoding` pin, Req 10's `bls.ics` depth, Req 11's QCEW
scope row, and the open items of Req 12 and Req 15 resolved; V1 (workstation run) and V2
discharged.

**Updated 2026-09-23 by merge stage S1.2** (plan 23): Stage 2's open questions are answered in Req 2
(the quota table's home; the SAE-only fixture) and V18 (its tracked-files form, residue check
and allowlist); Reqs 1, 2 and 6 and Req 7a's unsafe-rename part are implemented.

**Updated 2026-09-23 by merge stage S1.3** (plan 25): Stage 3's archive and sweep — Req 7b
(`doctor`), Req 8 (`fetch_log`, `file_vintage`, artifact keys, `www.bls.gov` blobs), Req 9's
sweep, Req 26's `sweep` and the Rollout note's F3 rule; Stage 3's open questions on `sequence`,
`unchanged` vs `restamp_only`, 7b vs `doctor` and `sweep`'s exit code answered.

**Updated 2026-09-23 by merge stage S1.3b** (plan 26): Stage 3's calendar and release trigger —
Req 8 (P8's announcement captured by `sweep`; the calendar's sources and their keys), Req 9 (the
trigger under whole-file capture; step 4's due-date GET), Req 10 (`ledger/release_calendar`; no
release time a code constant), Req 25 (the QCEW full-data page parsed into the calendar), Req 26
(`ingest`, `calendar build|refresh|show`, the daily cycle) and the Rollout note's F3 rule;
Stage 3's open questions on the ledger anti-join key, the freshness-gate fallback, the command
that parses the QCEW full-data page and `--dry-run` for `ingest` answered.

**Updated 2026-09-24 by merge stage S2.1** (plan 27): Stage 4's native vocabulary and findings
core — Req 3 (the Census state table's territories), Req 4 (the tag tables, QCEW's tier, the
unclassified codes), Req 5 (the by-size spellings), Req 6 (the size separation; the CE and JT
field names), Req 15 (the findings tables, block effects, the registry as data, the N1 row as P1
amends it), Req 25 (the reference package and its manifest) and Req 26 (`findings list|ack`);
Stage 4's open questions on QCEW's unclassified codes, BED's unpublished component, the by-size
keep-set and block effects outside the native and derivation stages answered.

**Updated 2026-09-24 by merge stage S2.2** (plan 28): Stage 5's change log, commit and reads,
as a library: Req 8 (`store/series_catalog_vintage`), Req 10 (the `release_event` table),
Req 11 (the scopes, the measures, typing, `current_state`, the transaction and the commit),
Req 12 and V2 (V2 on the real differ), Req 14 (the reads), Req 15 (the native commit's rules and
the N6 halt) and Req 28. Answered: Stage 5's open questions on the transaction id, `classify`'s
place, the `current_state` key, the metadata-vintage keying, the specific-print contract, and
QCEW's `oty_` and `lq_` columns.

**Updated 2026-09-25 by merge stage S2.2b** (plan 29): Stage 5's commands, on fixtures and in a
rehearsal on a scratch clone of the real root: Req 8 (the parse states), Req 9 (the due release,
`ingest`'s `skipped` status and what `captured` holds, the parse in `ingest` and `sweep`), Req 10
(binding and the tolerance), Req 12, F4 and V2 (the 14 GiB budget), Req 15 (the findings
transitions, N6's way out and the scope fence), Req 23 (table history), Req 26 (`backfill`,
`reparse`, `findings resolve`, `gaps`, `store info|query|maintain` and the schedule) and the
Rollout note. Answered: Stage 5's open questions on N2's tolerance values and on `store
maintain`'s vacuum against Req 23.

**Updated 2026-09-27 by merge stage S2.4** (plan 31;
the S2.4 findings record): Req 17's open items answered and V3
discharged (the revisions CSV's grain, attribution and dates); Req 25's single-column eras given
their meaning.

**Updated 2026-12-14 by merge stage S2.3** (plan 30): Stage 6 over observed and seed events:
Req 10 (the declared `t_max_*`, the kinds and the three footprint columns), Req 13 (`footprint`,
`prints_of` and the counters), Req 15 (the rules' conditions, and the way out of the Req 13
blocks), Req 16 (the breaker's denominator), Req 28 (the duality property) and V11 (the state
family's routine half). Answered: Stage 6's five open questions.

**Updated 2026-12-15 by merge stage S2.2c** (plan 32): Stage 5's live steps. The seed commit,
`reparse` and the first promotion ran on the live root. The Rollout note's interim rule ended, and
the dev-store split (ADR 0001) and the promotion procedure (ADR 0002) now govern the live root.

bls-stats narrows from eight BLS programs to four: QCEW, CES national, JOLTS and BED. It gains the
capability the repo exists for: **CES-coded panels of QCEW, JOLTS and BED**, with CES national as
the anchor. The panels are keyed on CES's own 8-digit industry codes, carry size classes, and cover
four geography types: national, census region, census division and state. They are stored
point-in-time in an AWS S3 bucket, with a local-filesystem store as the interim durable store
until the cut-over (Req 7a). Underneath, capture is hardened to the ideal design's "Tier 2 core":

- a raw byte archive;
- a full-file differ over an append-only change log;
- a findings table;
- errata-driven mutation watching;
- release times taken from the calendar.

BLS publishes almost no region or division cells. Those are derived here from same-release state
rows, labelled derived, and carry completeness metadata.

## Design provenance

This spec folds several inputs into one target: three first-pass reviews, an adjudicated merge of
them, an ideal design, an as-built description, owner decisions, and four verified research passes.
The three reviews answered one research brief once, with no push-back. The merge (**R**) adjudicated
their conflicts and checked them against primary BLS sources, so this spec triages against R and
does not reopen claims R refuted. Locators:

- **R §n** — the merged spec review. The merged review:
  - conflict register §2;
  - verification log §2.5;
  - write-time invariants §16, numbered 1–27 and cited in this spec as "invariant N";
  - gaps §17, ranked 1–15.

  R §6.1's "monthly JOLTS state release" is superseded by the annual cadence W-size observed; see
  Req 13.
- **C / F / G** — the raw reviews `specs/bls-stats-spec-review-{chatgpt,fable,gemini}.md`. Cited
  only through R.
- **I §n / I Pn / I Nn** — the ideal-spec record. Principles P1–P9;
  invariants N1–N6 and the 11a/11a′ split are in its §14.2.
- **AB §n** — the as-built BLS spec. The as-built system; the code
  is unchanged since the as-built snapshot.
- **U** — owner decisions in the 2026-09-13 synthesis session and the owner review session that
  followed it:
  - four programs, with a closed geography and industry vocabulary "though this varies by
    product";
  - size classes required; the column is spelled `geographic_type`;
  - "the point of this repo is to have CES-coded versions of QCEW and JOLTS", with BED included;
  - storage is an AWS S3 bucket;
  - **Q1(b)** derived region/division layer inside this repo;
  - **Q2(b)** CES national only (no CES State & Area);
  - **Q3(a)** remove the dropped programs' code;
  - **Q4** Tier 2 core automation;
  - **Q-A(a)** `bls-stats-aggregation` is superseded;
  - **Q-B** "I only care about total, total private, the domains 6, 7, and 8, supersectors, and
    sectors for CES";
  - **Q-C(a)** CES-coded QCEW starts in 2011.
  - **Owner review session** (2026-09-13, completed 2026-09-21). Its answers are recorded under
    Rollout note → Owner decisions; the record's F1–F10 labels are its own, not the F review
    locator above:
    - #1–#10: the ten interpretations, confirmed as written;
    - #11–#14: four that came up during the fold-in, confirmed 2026-09-21 (#13 as one
      `store cutover` command);
    - F1–F2: both layers are products; imputation of suppressed cells is downstream only;
    - F3–F4: no deployed as-built store exists; the system runs on the owner's workstation, then on
      an AWS host;
    - F5–F8: an interim local durable store, `doctor` on a local store, the cut-over to S3, and the
      daily runner;
    - F9–F10: the owner asked the BLS QCEW program the V5 and V14 questions, which BLS answered
      by phone on 2026-09-18; a QCEW `-` row is a true zero from 2004 (V4).
- **T# / A#** — the session's triage rows (T1–T73) and addendum rows (A1–A19), with the owner's
  verbatim answers. They are preserved in the spec triage record; where a row
  conflicts with this spec, the spec governs.
- **W-size / W-add / W-prior / W-naics** — four research passes run 2026-09-13 against live BLS
  files and local prior art. Each was followed by an independent adversarial verification pass,
  and the corrections from those passes are applied here. The four passes:
  - W-size: the size-class publication matrix.
  - W-add: whether state rows add up to census divisions and regions.
  - W-prior: CES-coding prior art in `bls-stats-aggregation` and the consumer's `nfp-lookups`.
  - W-naics: exposure to NAICS vintage changes at CES depths.

  Their journals live only in the session, so every load-bearing finding is restated inline. This
  spec, not the journal, carries them forward.
- **SR** — this draft's own six-lens adversarial review with skeptic verification (2026-09-13). Its
  data checks against local BLS files are restated inline where they changed a requirement.

Markers: **(chosen)** and **(rejected)** record settled alternatives.
**(open — resolved by verification, not argument)** marks a fact about BLS or about a host that
runs the daily cycle that checking will settle; each is discharged by a named Verification bullet
(V#).

## Motivation — the real gaps

1. **The repo's purpose is not in the repo.** bls-stats has no CES-coding code at all
   (W-prior §1d). The only producer, `bls-stats-aggregation`, is superseded (Q-A) and has defects
   this spec must not repeat (W-prior §4):
   - Total nonfarm is QCEW covered total, so 00 ≠ 05 + 90 by exactly 1,292,779 jobs on its 2024
     fixture: NAICS 11 plus NAICS 99.
   - An `employment > 0` filter drops suppressed cells, so sums run silently low.
   - No group-by key carries a vintage, so two releases of one quarter add together.
   - Puerto Rico and the Virgin Islands are emitted as states.
   - Code `42` means wholesale in one table and retail in another.
   - Any unmapped area is labelled `state`.
2. **The scope is twice what the owner wants** (U; AB §3).
3. **Size classes are unreachable.** The QCEW by-size parser exists but no command reaches it
   (AB §18.4). JOLTS size and BED firm-size series are modelled nowhere (W-prior §3).
4. **As-of correctness has the holes the reviews found.**
   - Nothing is checksummed or archived. An in-place file replacement announced only through the
     errata channel, such as the QCEW files of 2025-12-19 replaced on 2026-01-07 under a
     "Corrections Pending" notice and then an Errata Notice, is either missed or overwrites
     history (R §9.6, §2.D1; invariants 2 and 7).
   - Release times are hardcoded constants (AB §3.3, against invariant 27).
   - The structured errata table goes unwatched (R §2.5.3b).
5. **Date conventions collide exactly where the CES-coded panel joins programs.** CES uses the
   12th of the month. JOLTS uses the last business day. QCEW stamps one quarter-end date and leaves
   monthly employment in wide columns (AB §4.2; W-prior §2 item 9).
6. **A downstream consumer hit null `geographic_type` values** and wrote a second reader to work
   around them. The only local mechanism found was null-filling of missing columns on read
   (W-prior §4.5). The producer has to make that impossible at write time.

## Core principle

> **Amended by `specs/bls-stats-merge.md` P3 (2026-09-22): P3 — observation-store sentence. The M5 row is normative.**

Two layers, one honesty rule. Both layers are products: the observation store is a first-class
product, and CES-coded QCEW, JOLTS and BED are derived from it as the final product.

- The **observation store** holds only what BLS published, as it stood each time it was observed.
- The **CES-coded layer** holds only two kinds of value: a relabel of a published cell, or exact
  arithmetic over disclosed published cells from the same release and the same geography. Every
  row says which kind it is, what it is missing, and where its scope departs from CES.

A value that cannot be built honestly is absent, or null with a reason. It is never approximated
silently. (I P7, P8; W-add; A3.)

## Requirements

### A. Scope

**Req 1 — Programs.** The registry holds exactly four programs:

| Key | Program |
|---|---|
| `qcew` | QCEW |
| `ces` | CES national, LABSTAT `ce` |
| `jolts` | JOLTS, LABSTAT `jt`, national **and** state |
| `bed` | BED, LABSTAT `bd` |

Sources: T1–T4 and U. The alternatives:
- (rejected, Q2(b)) CES State & Area.
- (rejected, T6) CPS, OEWS, ECI, ECEC and EP.
- (chosen; confirmed by owner 2026-09-13, #9) JOLTS state stays under the `jolts` key, because
  state and national series share the `jt` artifacts and release events bind to artifacts
  (invariant 23). Req 13 gives the state release its own classification.
- (rejected, R §6.1; I §1.2) A separate JOLTS-STATE program.

**Req 2 — Remove the dropped programs' code** (Q3(a); T6, T73). In one change set, delete the
`sae`, `cps`, `oews` and `ep` registry entries and everything that serves only them.

Whole files and groups to delete:
- `engines/ep.py`, `engines/oews.py`, `enrich/cps.py`;
- the `metadata` CLI group and the `BLS_METADATA_CACHE` variable;
- the EP, OEWS and CPS test files;
- the EP and OEWS fixture folders (including `make_fixture.py`);
- the dropped-program parts of `packages/bls-stats/src/bls_stats/tests/capture_fixtures.py`;
- the `SM`, `LN`, `OE` and `EP` series-ID layouts;
- the docs pages, README and mkdocs entries for those programs;
- the CPS dimension-table layout (AB §15, §9.1).

Parts of shared modules to remove:
- the pipeline's `ep`/`oews` branches;
- dropped-program branches, enum members and table entries in the release feeds, the period and
  `ref_date` rules (`ANNUAL`/`NONE` frequencies, `MAY_12`/`NONE` rules), the registry, reads, the
  slot ledger, the LABSTAT engine, and config;
- their shared tests.

The API utility engine is kept as built (AB §16), with its quota table rewritten for the four
remaining programs. This closes the "EP store wiring" deferred item. Discharged by V18.

*Answered 2026-09-23 at merge stage S1.2 (plan 23; owner, 2026-09-23):*
- The rewritten quota table lives in the `bls_stats.engines.api_v2` module docstring. It keeps
  AB §16's counts for `jolts`, `ces` and `bed`; `bed` alone (690 queries on a release
  day) is now the decisive row. `qcew` is not counted: its source is the yearly CSV ZIP, and the
  API's `en` series are out of scope.
- The SAE-only fixture `sm.data.sample.txt` and its test gave way to a BED flat-file sample,
  `packages/bls-stats/src/bls_stats/tests/fixtures/labstat/bd.data.sample.txt`, cut from stage
  S1.1's local probe copy of `bd.data.0.Current`. It covers BED's quarterly parse, which had no
  test.

(rejected) Freezing the dropped code in place. That leaves drift that derive-roadmap would have to
carry as in-code-but-not-in-spec.

**Req 3 — Geography scope and codes** (U; T7; W-add; W-prior §4.4). The closed geography
vocabulary is:

| `geographic_type` | `geographic_code` |
|---|---|
| `national` | `00` |
| `region` | Census region code, `1`–`4` |
| `division` | Census division code, `1`–`9` |
| `state` | 2-digit state FIPS for the 50 states and DC |

Region and division codes are the Census codes in the vendored state table (Req 25). Every join
and key uses the pair (`geographic_type`, `geographic_code`), never the code alone; region and
division codes overlap by design. The native store keeps each program's own geography columns
(`area_fips`, `state_code`) alongside the tags.

In-scope published geography by program:

| Program | Published geography in scope |
|---|---|
| QCEW | US000; 50 states + DC (`SS000`) |
| CES | national only |
| JOLTS | national; the four regions (`NE`/`MW`/`SO`/`WE` → `1`/`2`/`3`/`4`); 50 states + DC |
| BED | national; 50 states + DC |

- (chosen; confirmed by owner 2026-09-13, #4) Territories — Puerto Rico `72` and the Virgin
  Islands `78` — are excluded from the scope filter (Req 12). The raw archive keeps them, so the
  exclusion is reversible. US000 excludes them, and adding them overshoots it by exactly their own
  values (W-add QCEW Q1b).
- (rejected) Tagging territories as `state`, which leaks them into rollups.
- (rejected) Assigning Puerto Rico to South Atlantic as `nfp-lookups` does, which is not Census
  practice.
- (rejected) Zero-padded division codes `01`–`09`.

*Amended 2026-09-24 by merge stage S2.1 (plan 27):* the vendored state table (Req 25) lists six
territories, each with no region or division: American Samoa `60`, Guam `66`, the Northern
Mariana Islands `69`, Puerto Rico `72`, the U.S. Minor Outlying Islands `74` and the U.S. Virgin
Islands `78`. The scope filter keeps the 51 codes the table assigns, so no territory is ever
tagged, whatever a program publishes; `bd.series` holds `72` and `78`.

**Req 4 — Industry scope and native `industry_type`** (U; T9, T10, T69; Q-B; A6).

**Native tag vocabulary.** Native rows carry `industry_type` ∈ {`total`, `total_private`,
`domain`, `supersector`, `sector`, `subsector`, `industry_group`, `unclassified`}.
- Tags come from an explicit per-program code→tag table: data files, versioned, unit-tested.
  They never come from `display_level` or code shape, because CES display level is not NAICS depth
  and JOLTS and BED use pseudo-codes and mixed tiers (W-size; W-naics).
- The table can carry a per-code note. BED `300519` carries its NAICS 2022 content-break note;
  see V9.

**Unclassified codes.** QCEW `1029`, `99` and `999999`, and BED's unpublished unclassified
component, are tagged `unclassified`.

**Composites** (A6). A composite is a published code whose membership matches no single CES node.
The JOLTS composites are:

| Code | Content | Tag |
|---|---|---|
| `480099` | transportation, warehousing and utilities: CES 43 + 44 | `sector` |
| `920000` | state + local government: CES 92 + 93 | `sector` |
| `923000` | state and local government education | `subsector` |
| `929000` | state and local government, excluding education | `subsector` |

Each carries `composite = true`. `110099`, `510099` and `540099` are **not** composites; they are
exactly CES supersectors 10, 55 and 60 and are tagged `supersector`.

**What each program keeps:**
- **QCEW:**
  - agglvl 10–16 national and 50–56 state, with every ownership code published at those levels:
    `0` at 10/50 and `1`, `2`, `3`, `5` at 11–16/51–56 (W-size);
  - agglvl 21–26 national and 61–64 state from the by-size archive (Req 5).
  - (open — resolved by verification, not argument) Whether `own_code 4`'s absence is structural.
    Until V8 passes, an unknown `own_code` at those levels is stored verbatim and raises a warn
    finding, not a block. Discharged by V8.
- **CES:** series whose industry code is in the Req 19 node set, all data types, SA and NSA.
- **JOLTS:** all 28 `jt.industry` codes.
- **BED:** all `bd.industry` codes at in-scope geographies, with the level-2 tier tagged code by
  code (W-size).

**How Q-B is applied.** (chosen; confirmed by owner 2026-09-13, #1) Q-B limits the **CES-coded**
layer and native CES to total → sector.
- This supersedes T9's "CES rows at 4 digits or shallower" for native CES.
- QCEW's native 3-digit and 4-digit cells, and BED's national 3-digit cells, stay in the native
  store, because the original scope listed subsectors and industry groups "though this varies by
  product" (U). They are also construction inputs (Req 21).
- (rejected) Truncating native QCEW and BED to sector depth. That drops the inputs for logging,
  private households, and durable/nondurable goods.
- (rejected) Keeping native CES at 3- and 4-digit depth per T9 and T12. The owner declined this
  alternative on 2026-09-13 (#1).

*Amended 2026-09-24 by merge stage S2.1 (plan 27), answering Stage 4's first three questions (owner,
2026-09-24):*
- **The tag tables** are `tags/` in `bls_stats.reference` (Req 25), one per program and code
  column: `ces_industry`, `jolts_industry`, `bed_industry` and `qcew_industry` by
  `industry_code`; `qcew_agglvl` by `agglvl_code`; `qcew_size` by `size_code`; `jolts_size` and
  `bed_size` by `sizeclass_code`; and `jolts_region` by `state_code`. `bls_stats.native.tags`
  refuses a table whose key is null or repeats, or whose types leave their vocabulary.
- **QCEW's tier comes from `agglvl_code`**, BLS's own assignment of each level
  (`tags/qcew_agglvl.csv`, checked against BLS's agglevel titles), and `tags/qcew_industry.csv`
  overrides it for the unclassified codes. Industry `10` is `total` at every `own_code`, and
  ownership stays in `own_code`. So `total_private` never tags a QCEW row: it tags the published
  total-private codes, CES `05000000`, JOLTS `100000` and BED `000000`.
- **Unclassified codes** (the first two questions). This supersedes the "Unclassified codes"
  paragraph above.
  - QCEW's are the codes of its unclassified chain that the kept levels publish: `1029`
    (agglvl 13 and 53), `99` (14 and 54), `999` (15 and 55) and `9999` (16 and 56). `999999`,
    published only at agglvl 18 and 58, leaves the list; it and `99999` join only if a later
    keep-set reaches agglvl 17–18 or 57–58. Req 20's `99000000` residual still reads only
    `1029` and `99`.
  - No BED row is tagged `unclassified`: BED publishes no unclassified code. Its unpublished
    component lies inside `000000` and `200000`, and `200000` keeps its `domain` tag with a
    table note that it includes the component (V7). Req 20's BED national `99000000` residual
    row, derived at Stage 9, is the component's CES-coded treatment.
- **The by-size keep-set** (the third question) stays agglvl 21–26 national and 61–64 state.
  The logging consumer's inputs outside it, national `113310` by size at agglvl 28 and all sizes
  at 18 and 58, equalled `1133` at agglvl 26, 16 and 56 row for row in 2025, which the keep-set
  holds; NAICS 2012, 2017 and 2022 give `1133` the single 6-digit child `113310`. V14 measures
  suppression at agglvl 25–28 from the archived by-size ZIPs, not from the store.
- **Single-sector supersectors** are tagged `supersector` natively: CES `20000000`, `50000000`
  and `80000000`, JOLTS `230000`, `510000` and `810000`, and BED `100020`, `200050` and
  `200100`. The CES-coded layer also writes each one's sector row (Req 19's identities).
- **BED `300519`**'s table note states V9's content break as V9 states it, marked unconfirmed
  until V9 passes.
- **Every period is kept**, the annual rows included: Req 12's filter is Reqs 3–5 alone.

**Req 5 — Size classes** (U; A9; W-size). Size schemes stay native, with no cross-program
harmonization of breakpoints.

| `size_class_type` | Codes | Published at |
|---|---|---|
| `qcew_establishment` | `1`–`9`, verbatim, unpadded | Q1 only, `own_code 5` only. National agglvl 21–26; state agglvl 61–64 (no state 3- or 4-digit). The by-size archive has no size `0` row, so the all-sizes value comes from the quarterly singlefile. |
| `jolts_establishment` | `01`–`06` | National, total private (`100000`) only, monthly, SA and NSA. Never an M13 row. |
| `bed_firm` | `01`–`09` | National, total private (`000000`) only. Employment element only, data classes 01–06, levels and rates. |
| `bed_size_of_change` | `10`–`28`, `31`–`33` | National total private only. Native store only, never CES-coded (A9). |

- **Size class 1.** QCEW code `1` ("fewer than 5 employees") includes private establishments with
  zero employment in March (BLS QCEW program, by phone, 2026-09-18; V5). This changes only the
  code's label and documentation, not any construction.
- **All-sizes rows** carry `size_class_type = all` and `size_class_code = 00` in every layer.
- **CES national publishes no size dimension.** Its sample-stratification cells are not published
  codes and must not appear (W-size).
- **The QCEW by-size CSV spells two columns differently.** It names `qtrly_estabs_count` and
  `oty_qtrly_estabs_count_chg`; the parser normalizes them to the singlefile names (W-size).
- **What a missing QCEW size row means depends on the file year** (W-size, verifier-corrected):

  | File year | Missing row | `N` row |
  |---|---|---|
  | 1990–2000 | may be withheld data; there is no `N` flag at all | — |
  | 2001–2003 | a true zero when every size row present is disclosed | shows 0 establishments |
  | 2004 onward | zero establishments | keeps its establishment count |

  The native store records the rows exactly as published. CES-coded QCEW starts in 2011 (Req 24),
  inside the 2004+ regime.
- **Finalized Q1 by-size files.** When BLS finalizes a Q1 by-size file, a disclosure review adds
  suppression to size-class cells, and that suppression is final (BLS QCEW program, by phone,
  2026-09-18; V14).
  - The finalized 2025 Q1 file (updated 2026-08-21) is the first case observed (Req 21). Later Q1
    files, 2026 Q1 included, are expected to get the same treatment when finalized.
  - The native store appends the newly suppressed cells as `suppressed` rows (Req 11). Warn
    findings the finalization raises may be marked `expected` through `finding_policy` (Req 15).
    Examples are `unexplained_mutation`, when the update lands outside a due release, and the
    Req 16 breaker.

*Amended 2026-09-24 by merge stage S2.1 (plan 27):* the by-size CSV spells **four** columns
differently, not two: `qtrly_estabs_count`, `lq_qtrly_estabs_count`,
`oty_qtrly_estabs_count_chg` and `oty_qtrly_estabs_count_pct_chg`. The parser renames them to
the singlefile's `qtrly_estabs`, `lq_qtrly_estabs`, `oty_qtrly_estabs_chg` and
`oty_qtrly_estabs_pct_chg` (`bls_stats.engines.qcew.BY_SIZE_SPELLINGS`). The file also carries
five `*_title` columns the singlefile lacks, `area_title`, `own_title`, `industry_title`,
`agglvl_title` and `size_title`, which the parser drops, so both files read to the singlefile's
columns. The size tags come from `tags/qcew_size.csv`: `0` is `all` with code `00`, and `1`–`9`
are `qcew_establishment`, verbatim. The native parse reads the by-size file from the archive, so
`backfill` gains no `--with-size`: `backfill` never runs at a capture root (F3), and stage
S2.2's seed commit parses every archived vintage.

**Req 6 — BD series-ID layout fix** (A12; W-size). The `BD` layout is 28 characters. The field
positions and widths in AB §5 are correct, but two field names are wrong; the corrected field list
is:

| Field | Width |
|---|---|
| `prefix` | 2 |
| `seasonal` | 1 |
| `msa_code` | 5 |
| `state_code` | 2 |
| `county_code` | 3 |
| `industry_code` | 6 |
| `unitanalysis_code` | 1 |
| `dataelement_code` | 1 |
| `sizeclass_code` | 2 |
| `dataclass_code` | 2 |
| `ratelevel_code` | 1 |
| `periodicity_code` | 1 |
| `ownership_code` | 1 |

- The as-built `area_code:10` is actually `msa_code:5 + state_code:2 + county_code:3`.
- The as-built `record_type` is actually `periodicity_code`.
- The verifier rebuilt all 34,464 IDs from the `bd.series` columns and every one matched.

Handling rules:
- **Firm-size and establishment series are separated by `sizeclass_code`.** `unitanalysis_code` is
  always `1`, so it cannot tell them apart. This is new.
- **Whitespace is stripped before an ID's width is measured.** IDs sit in space-padded fields (BD
  is padded to 30 characters, with CRLF line endings), and a stripped ID is accepted at its layout
  width. This is already as built (`core/series_id.py`); the field-name correction and the size-code
  separation are the new parts.

*Amended 2026-09-24 by merge stage S2.1 (plan 27):* the separation is built. `tags/bed_size.csv`
maps `sizeclass_code` to `size_class_type`: `00` to `all`, `01`–`09` to `bed_firm`, and
`10`–`28` and `31`–`33` to `bed_size_of_change`. A test runs it over every series of
`bd.series.sample.txt`. The CE and JT layouts are named for their `.series` columns too,
closing the superseded roadmap's in-code item: CE is `prefix` 2, `seasonal` 1, `industry_code`
8 and `data_type_code` 2, and JT is `prefix` 2, `seasonal` 1, `industry_code` 6, `state_code`
2, `area_code` 5, `sizeclass_code` 2, `dataelement_code` 2 and `ratelevel_code` 1. The native
parse decodes each series ID into those columns.

### B. Capture and custody

**Req 7 — AWS S3 storage** (U; I §1.4, §9.1, §17.4; AB §2, §9.6, §14.4). Four parts, classified
separately.

**7a — Table format and commits.**
- The durable store is an AWS S3 bucket from the cut-over (Rollout note → Cut-over from local to
  S3). V15 and V19 gate the cut-over.
- Every table is Delta Lake. On S3, commits use S3's native conditional writes (`If-None-Match`).
- A local filesystem store stays available for tests, and as the interim durable store until the
  cut-over.
  - **Interim local store.** Until the cut-over, a local-filesystem store on the single host
    running the daily cycle is the durable store, using the 7d layout under a local root.
  - It has no versioning, Object Lock or conditional-put guarantees, so it is single-writer and the
    raw archive's immutability holds by convention only.
  - The S3 rules in this part (conditional writes; no unsafe-rename fallback) are unchanged and
    apply from the cut-over.
- The single-writer `BLS_S3_UNSAFE_RENAME` fallback and its storage-option derivation are removed.
  - (rejected) Keeping it: its one use was S3-compatible stores that lack conditional writes, and
    the target is AWS S3.
- `AWS_ENDPOINT_URL` stays for test doubles only.

> **Amended by `specs/bls-stats-merge.md` P10 (2026-09-22): P10 — the store root is `NFP_STORE_URI`; `AWS_ENDPOINT_URL` retired. The M5 row is normative.**

**7b — `doctor` bucket checks.** On an S3 store, each of the three bucket checks below (conditional
put, versioning, Object Lock) is a hard fail, with no fallback.
- **Conditional put.** `doctor` writes a probe object twice with `If-None-Match` under
  `<prefix>/ops/doctor/`, never under `raw/`. The second write must be rejected; the probe is then
  deleted.
- **Versioning.** Read-only check that bucket versioning is enabled.
- **Object Lock.** Read-only check that Object Lock is configured on `raw/`.
- **Local store** (tests, and the interim durable store of 7a). `doctor` emits a warning naming the
  interim state and skips the conditional-put, versioning and Object Lock checks.

*Amended 2026-09-23 by merge stage S1.3 (plan 25), answering Stage 3's "7b's additions vs
`doctor` kept as built":* `doctor` is kept as a command, exiting non-zero on any failed check;
its checks are this part's. On a local store it warns, naming the interim durable store of 7a,
reports the conditional-put, versioning and Object Lock checks skipped, and never creates a root
that does not exist yet. On an S3 store the conditional-put probe key is
`<prefix>/ops/doctor/probe-<uuid>`, versioning must read `Enabled`, and Object Lock is checked at
bucket level (`ObjectLockEnabled`), the level S3 configures; whether `raw/` objects carry
retention stays Stage 12's open question. A failed probe cleanup is a warning and never changes
the conditional-put verdict.

**7c — Bucket policy** (out of repo; verified by 7b). Versioning; Object Lock in governance mode on
`raw/`; no `DeleteObject` on `raw/` for the runtime role; no lifecycle expiry on `raw/` (I §17.4).

**7d — Layout** (I §9.2, trimmed to Tier 2). Each prefix is created by the requirement named
beside it, and 7d is classified per prefix. Until the cut-over, the interim local store (7a) uses the
same layout under a local root in place of `s3://<bucket>/<prefix>/`:

> **Amended by `specs/bls-stats-merge.md` P8 (2026-09-22): P8 — the `ledger/benchmark_announcement/` line. The M5 row is normative.**

```
s3://<bucket>/<prefix>/
  raw/blob/sha256=<hh>/<hh>/<wire_sha256>             # Req 8 — immutable; object-locked on S3
  ops/doctor/                                           # Req 7b — probe objects only
  ledger/fetch_log/          dt=<YYYY-MM-DD>/           # Req 8
  ledger/file_vintage/       program=<p>/               # Req 8
  ledger/release_event/      program=<p>/               # Req 10
  ledger/release_calendar/                              # Req 10
  ledger/ingest_ledger/                                 # AB §11 slot ledger, retained (Req 9)
  ledger/errata_row/                                    # Req 15
  ledger/finding/            program=<p|_global>/       # Req 15
  ledger/finding_policy/                                # Req 15
  store/series_catalog_vintage/ program=<p>/            # Req 8 — parsed <prefix>.series and mapping files
  store/observation/         program=<p>/ref_year=<yyyy>/   # Req 11
  store/current_state/       program=<p>/ref_year=<yyyy>/   # Req 11
  ces/observation/           source=<s>/ref_year=<yyyy>/    # Reqs 18, 23
  ces/current_state/         source=<s>/ref_year=<yyyy>/    # Reqs 18, 23
```

Discharged by V15, which runs at the cut-over because it needs the bucket.

**Req 8 — Raw archive; archive before parse** (I P1, P2, §7.3, §7.4, §8.4; T42, T31; invariants
2, 6, 7; T29).

> **Amended by `specs/bls-stats-merge.md` P1, P2, P8, P12 (2026-09-22): P1 — binding rule; P2 — in-scope artifacts, `file_vintage` columns, binding on re-parse; P8 — in-scope artifacts, binding rule; P12 — transport. The M5 row is normative.**

**What is captured.** Every GET of an in-scope artifact streams to the archive before any parse,
keyed by the SHA-256 of the bytes as received (`wire_sha256`). In-scope artifacts:
- data files;
- `<prefix>.series` and the mapping files (`ce.industry`, `jt.*`, `bd.*`);
- the QCEW singlefile and by-size archives;
- the QCEW revisions CSV;
- the QCEW "Schedule of News Releases and Full Data Availability" page (Req 17).

**Enumerated in-scope artifacts** (stage S1.1, 2026-09-23; the S1.1 findings record
§4–§8). Transport follows P12: `www.bls.gov` through the Chrome-impersonating session, every other
host through `httpx` with the descriptive User-Agent. Class and capturing command follow P2.

| Program | Artifact | URL | Class | Captured by |
|---|---|---|---|---|
| `ces` | full-history data file | `https://download.bls.gov/pub/time.series/ce/ce.data.0.AllCESSeries` | `observed` | `ingest`, `sweep` |
| `ces` | series and mapping files | `https://download.bls.gov/pub/time.series/ce/` + `ce.series`, `ce.datatype`, `ce.footnote`, `ce.industry`, `ce.period`, `ce.seasonal`, `ce.supersector` | `observed` | `ingest`, `sweep` |
| `jolts` | full-history data file | `https://download.bls.gov/pub/time.series/jt/` + `jt.data.1.AllItems` | `observed` | `ingest`, `sweep` |
| `jolts` | series and mapping files | `https://download.bls.gov/pub/time.series/jt/` + `jt.series`, `jt.area`, `jt.dataelement`, `jt.footnote`, `jt.industry`, `jt.period`, `jt.ratelevel`, `jt.seasonal`, `jt.sizeclass`, `jt.state` | `observed` | `ingest`, `sweep` |
| `bed` | full-history data file | `https://download.bls.gov/pub/time.series/bd/` + `bd.data.1.AllItems` | `observed` | `ingest`, `sweep` |
| `bed` | series and mapping files | `https://download.bls.gov/pub/time.series/bd/` + `bd.series`, `bd.county`, `bd.dataclass`, `bd.dataelement`, `bd.footnote`, `bd.industry`, `bd.msa`, `bd.ownership`, `bd.periodicity`, `bd.ratelevel`, `bd.seasonal`, `bd.sizeclass`, `bd.state`, `bd.unitanalysis` | `observed` | `ingest`, `sweep` |
| `qcew` | quarterly singlefile ZIP, years 2003 to the current year | `https://data.bls.gov/cew/data/files/{year}/csv/{year}_qtrly_singlefile.zip` | `observed`; the yearly files `bls-stats seed` fetches are `seed_input` (P2, M8) | `ingest`, `sweep` |
| `qcew` | Q1 by-size ZIP, years 2003 to the current year | `https://data.bls.gov/cew/data/files/{year}/csv/{year}_q1_by_size.zip` | `observed` | `ingest`, `sweep` |
| `qcew` | revisions CSV | `https://www.bls.gov/cew/revisions/qcew-revisions.csv` | `observed`; the first cycle's vintage is adopted as `seed_input` (P2) | `ingest`, `sweep` |
| `qcew` | full-data schedule page (Req 17) | `https://www.bls.gov/cew/release-calendar.htm` | `observed` | `calendar build`, `calendar refresh` |
| all | release calendar (Req 10) | `https://www.bls.gov/schedule/news_release/bls.ics` | `observed` | `calendar refresh` |
| all | per-program schedule pages (Req 10's fallback) | `https://www.bls.gov/schedule/news_release/{empsit,jolts,cewbd}.htm` | `observed` | `calendar build`, `calendar refresh` |
| all | archive index pages and the news releases they link (P2, M8) | `https://www.bls.gov/bls/news-release/{empsit,jolts,cewqtr,cewbd}.htm` | `observed` | `calendar build` |
| `ces` | preliminary benchmark announcement (P8) | `https://www.bls.gov/news.release/prebmk.htm` | `observed` | `ingest` (capture at S1.3; parsed at S4.1) |
| `ces` | vintage triangles | `cesvinall.zip`, linked from `https://www.bls.gov/web/empsit/cesvindata.htm` | `seed_input` | `bls-stats seed` (M8) |
| `qcew` | web-archive captures of the full-data schedule page | per capture URL | `seed_input` | `bls-stats seed` (M8) |
| `ces` | web-archive captures of the preliminary-benchmark page | per capture URL | `seed_input` | `bls-stats seed` (M8, S4.1) |
| `ces` | ALFRED responses | the request URL, credentials removed | `seed_input` | `bls-stats seed` (M8) |

The `seed_input` rows name sources only: `bls-stats seed` enumerates their vintages (M8), and V13
(stage S2.4) amends their reach. The release feeds (`https://www.bls.gov/feed/*.rss`) are Req 9's
trigger, not archived artifacts.

*Amended 2026-09-23 by merge stage S1.3 (plan 25):* the `artifact_key` of an artifact `sweep`
captures is `<program>/<file name>`, the file name being the URL's last path segment:
`ces/ce.data.0.AllCESSeries`, `qcew/2025_q1_by_size.zip`, `qcew/qcew-revisions.csv`. A later
stage whose file names collide extends the scheme; `seed_input` artifacts keep P2's keys.

*Amended 2026-09-23 by merge stage S1.3b (plan 26):* P8's preliminary benchmark announcement,
`https://www.bls.gov/news.release/prebmk.htm`, is captured by `sweep`, not `ingest`: every sweep
GETs it, as every `www.bls.gov` artifact, under the key `ces/prebmk.htm`. The calendar's
sources — `bls.ics`, the per-program schedule pages, the archive index pages and the QCEW
full-data schedule page — are filed under the pseudo-program `_calendar`, so no program's
`file_vintage` partition or `sequence` holds a calendar page. Each takes the key
`_calendar/<URL path>`, the URL's path without its leading slash, such as
`_calendar/schedule/news_release/empsit.htm` and `_calendar/bls/news-release/empsit.htm`. Their
vintages stay `pending`; the calendar is derived from them (Req 10).

Change detection keys on `content_sha256`, the hash after transfer decoding. The flat-file profile
pins `Accept-Encoding: gzip`, so a CDN recompression cannot manufacture a vintage *(value
set by stage S1.1, 2026-09-23; findings §5)*. `www.bls.gov` artifacts are fetched with the
impersonating session's own headers and no pin (P12); `content_sha256` covers them.

*Amended 2026-09-23 by merge stage S1.3 (plan 25):* on the flat-file hosts a blob holds the wire
bytes as received, gzip-encoded under the pin. The impersonating session hands over curl's
decoded body, so a `www.bls.gov` blob holds decoded bytes and its `wire_sha256` equals its
`content_sha256`; `fetch_log` takes that response's wire `Content-Encoding` and `Content-Length`
from the transport's `wire_headers` extension. A GET whose content equals the artifact's latest
vintage writes nothing under `raw/`.

**`fetch_log`.** One row per HTTP interaction, including HEAD requests and failures: URL, method,
status, `Last-Modified`, `ETag`, content length, content encoding, hashes, and an outcome of
`unchanged` / `restamp_only` / `new_bytes` / `error`.

*Amended 2026-09-23 by merge stage S1.3 (plan 25), answering Stage 3's "`unchanged` vs
`restamp_only`":* a row is one request as the capturing command issues it; retries under Req 27
are counted in its `attempts`, not written as rows. Columns: `run_id`; `fetched_at` (the
request's start, UTC) and `dt` (its UTC date, the partition); `program`, `artifact_key`, `url`,
`method`; `status` (null on a transport failure) and `attempts`; `http_last_modified`, `etag`,
and the wire `content_length` and `content_encoding`; for a GET, `wire_sha256`,
`content_sha256`, `byte_size` and the `file_vintage_id` created or matched; `outcome`; `error`.
Each row's `outcome` describes its own request:
- `unchanged`: a HEAD whose validators equal the artifact's baseline, or a GET whose content
  equals the artifact's latest vintage and whose validators equal the baseline;
- `changed`: a HEAD whose validators differ from the baseline, that carries neither validator,
  or whose artifact has no baseline; a GET follows;
- `restamp_only`: a GET whose content equals the latest vintage while its validators differ from
  the baseline, or whose artifact has no baseline;
- `new_bytes`: a GET whose content differs from the latest vintage, or whose artifact has no
  vintage; it creates a `file_vintage`;
- `absent`: a 404 for an artifact with no vintage, such as the current QCEW year's files before
  BLS publishes them; not a failure;
- `error`: the request failed — a 404 for an artifact that has a vintage, any other 4xx, a 5xx or
  transport failure that outlasted Req 27's retries, or a local archiving failure.

An artifact's baseline is its most recent row with outcome `unchanged`, `restamp_only` or
`new_bytes`, the last check that completed. A `changed`, `absent` or `error` row is never the
baseline, so a GET that failed is repeated at the next sweep.

**`file_vintage`** keeps I §7.4 minus its slot link. Columns:

| Column | Notes |
|---|---|
| `file_vintage_id`, `program`, `artifact_key`, `url` | identity |
| `wire_sha256`, `content_sha256`, `blob_key`, `byte_size` | bytes |
| `http_last_modified`, `etag` | server validators |
| `sequence` | monotonic |
| `first_observed_at` | first capture instant |
| `release_event_id` | set at commit |
| `parse_state` | `pending`, `parsed`, `failed`, `skipped` |
| `parse_error` | text |

- A new `content_sha256` under a URL creates a new `file_vintage`.
- `blob_key` is the 7d `raw/blob/…` key relative to the store root, so a copied row resolves under
  any root.
- **Release-event binding on re-parse.** (chosen; confirmed by owner 2026-09-21, #11) `reparse`
  reuses a vintage's existing `release_event_id`
  and does not re-classify it or re-run errata matching for it. Only a vintage with a null
  `release_event_id` is classified and gets a new release event (Req 10).
  - Rows written under a bound event take `knowledge_time` from that event and `provenance` from
    its kind. A `seed` event (`knowledge_time_source = seed`) writes `provenance = seed` and
    `knowledge_time = T₀` (Req 14), except Req 17's `reconstructed` rows, which take
    `knowledge_time` by the Req 17 rule (N1). Any other event writes `provenance = observed`.
- A parse or validation failure leaves the bytes archived and the vintage `failed`. It never blocks
  the next capture.
- (rejected) The as-built fetch-parse-delete path (AB §14.3), which leaves nothing to re-parse.

*Amended 2026-09-23 by merge stage S1.3 (plan 25), answering Stage 3's scope of
`file_vintage.sequence`:*
- `sequence` is numbered per program, 1, 2, 3, … in capture order with no gaps: a new vintage
  takes the program's highest `sequence` plus one. It orders a program's vintages for `reparse`
  and breaks `knowledge_time` ties in Req 14's argmax.
- `file_vintage_id` is the hexadecimal SHA-256 of `artifact_key|content_sha256|first_observed_at`,
  the instant written in ISO 8601 UTC with microseconds.
- `first_observed_at` is the start of the GET that captured the bytes; `http_last_modified` and
  `etag` are that GET's.
- The table gains `content_encoding` (string, null for identity): the encoding of the blob's
  bytes, which a parse undoes. It is the response's `Content-Encoding` on the flat-file hosts
  and null for `www.bls.gov` blobs.
- "A new `content_sha256` under a URL" means one that differs from the artifact's latest vintage,
  its highest `sequence`. A file that reverts to earlier bytes therefore gets a new vintage,
  whose `blob_key` may name the earlier blob.

**Metadata is vintage data.** Parsed `<prefix>.series` and mapping files land in
`store/series_catalog_vintage`, keyed by `file_vintage_id`. A catalog change is committed under the
same file vintage as the values it describes (invariant 6; I §8.4).

*Amended 2026-09-24 by merge stage S2.2 (plan 28), answering Stage 5's metadata-vintage keying
tension:*
- `store/series_catalog_vintage` holds one row per field of each record of a `<prefix>.series`
  or mapping vintage, all strings but `record_number`, an Int32: `program`, `file_vintage_id`, `artifact_key`,
  `record_number` (the record's line), `record_key` (the file's first column), `field` and
  `value`.
- It is keyed by the catalog's own `file_vintage_id`, and the release it belongs to is that
  vintage's `release_event_id`, as for any vintage. Above, "committed under the same file vintage as
  the values it describes" reads "committed under the same release event".
- It plays no part in Req 11's `authoritative_scope`. Its readers are Req 13's catalog diff and
  the store's reproducibility.

*Amended 2026-09-25 by merge stage S2.2b (plan 29):* the parse states.
- A vintage of a program's first capture run binds to the program's `seed` event (Req 14). The
  first cycle's revisions CSV is `skipped`, with no event (P2).
- `_calendar` vintages are parsed into `ledger/release_calendar` by `calendar build|refresh`,
  which mark each `parsed` or `failed`, with no event.
- `ces/prebmk.htm`'s vintages are `skipped` with their `announcement` event until stage S4.1
  parses them (P8). A later revisions-CSV vintage is `skipped` with its QCEW event; Req 17
  reconciles it.
- `release_event_id` is set when a vintage is bound, not at commit. The parse binds every unbound
  vintage of a program up to the latest one it selects, in `sequence` order, before it commits
  anything, so a `pending` vintage may carry one.
- A data vintage waits while an earlier vintage of its artifact is neither `parsed` nor
  `skipped`, so a failed vintage holds its artifact's later vintages `pending` until it is
  `parsed`, and no later print commits before an earlier one. Capture is never held.
- A vintage the parse cannot finish is marked `failed`, with its event and the error.

**Req 9 — Release triggers and change detection** (AB §7, §12.2, §12.3; I §6.1 and the §6.2
baseline sweep; T40 via R §17 gaps 1 and 14; T44 and T45 under Q4).

> **Amended by `specs/bls-stats-merge.md` P1, P2, P8 (2026-09-22): P1 — `gaps`; P2 — sweep scope, parse-diff-commit-derive; P8 — the `out_of_cycle` sentence, parse-diff-commit-derive. The M5 row is normative.**

**The daily trigger stays as built** (owner, 2026-09-21). Feed poll, ledger anti-join, freshness
gate and empty-slice deferral are retained as specified in AB §7.1–7.5, §12.2 and §12.3, as the
signal that a release is due. The as-built slot fetch plan and per-release writer do not survive
that: capture fetches whole artifacts (Req 8), and parsing waits for Req 11 (Rollout note →
Between the capture stage and Req 11).

**A daily HEAD sweep is added** (`sweep`). It covers every in-scope artifact regardless of feed
state, and is what makes a silent mutation detectable (I §6, truth-table row 7):
1. If `Last-Modified` or `ETag` changed → GET, archive, hash.
2. If the hash is new → new `file_vintage`.
3. If the hash is unchanged → record `restamp_only`, create nothing.
4. On the due date and each day of an armed errata window (Req 15), the sweep also runs one
   unconditional GET and hash of the program's data artifacts, ignoring validators.

*Amended 2026-09-23 by merge stage S1.3 (plan 25), answering P12's HEAD question:* the sweep
covers each artifact whose Req 8 row names `sweep`, the QCEW ZIPs from 2003 through the current
UTC year, one program at a time in registry order. Steps 1–3 read:
1. An artifact not served by `www.bls.gov` is HEADed and its validators compared with its
   baseline (Req 8, `fetch_log`): equal → `unchanged`; otherwise `changed`, and step 2 runs.
2. GET, archive and hash; the outcome is `new_bytes` (a new `file_vintage`), `restamp_only` or
   `unchanged` (Req 8).
3. A `www.bls.gov` artifact is never HEADed (P12); step 2 runs for it at every sweep, so its
   change detection rests on `content_sha256`.

A 404 for an artifact with no vintage is `absent`, not a failure. Each artifact's blob, then its
`file_vintage` row, then its `fetch_log` rows are written before the next artifact starts, so an
interrupted sweep loses no vintage. Requests start at least 2 s apart. Step 4's due-date GET
lands at stage S1.3b and its armed-window GET at stage S6.1.

*Amended 2026-09-23 by merge stage S1.3b (plan 26), answering Stage 3's ledger anti-join key and
freshness-gate fallback:* the trigger runs as `ingest`, under whole-file capture.
- **Ledger.** `ledger/ingest_ledger` holds a row per status event of each release the feeds
  announce, keyed on (`program`, `release_date`), the date in the entry's archive link (AB
  §7.2), with the entry's reference period as `ref_date`; the slot plan's `revision` and
  `benchmark` are gone. A release's status is its latest row: `captured` and `missed` are final,
  and `deferred` is retried every run (AB §7.3).
- **Back-dated** (AB §7.4, unchanged): a release older than a newer release of its program in
  the same poll, or than a `captured` one in the ledger, is recorded `missed` and never fetched.
  The sweep archives the file whatever the trigger does, and a vintage binds to its release
  through the calendar (Req 10), so no release is credited with a later one's bytes. A
  `deferred` release becomes `missed` when a newer release of its program is `captured` (AB
  §7.5).
- **Freshness gate** (AB §12.2): for `ces`, `jolts` and `bed`, a HEAD of the program's
  full-history data file is fresh when its `Last-Modified` is at or after the release's
  `scheduled_at` in the calendar. A release the calendar gives no `scheduled_at` is `deferred`,
  as one with no `Last-Modified` is. `qcew` is not gated: its files' `Last-Modified` runs about a
  week ahead of the release.
- **Capture.** A fresh or ungated release's files are captured through the archive (Req 8): the
  due set of step 4 by GET, ignoring validators; for `ces`, `jolts` and `bed`, also the
  `<prefix>.series` and mapping files by the sweep's check; for `qcew`, also the revisions CSV.
  When every check completes, the release is `captured`; otherwise nothing is recorded, and the
  next run retries it. Empty-slice deferral waits for Req 11, since capture parses nothing.
- The feed GETs and the gate's HEAD are the trigger's requests, not captures: they are logged,
  and write no `fetch_log` row.

*Amended 2026-09-23 by merge stage S1.3b (plan 26):* step 4's due-date GET runs at the first
`sweep` or `ingest` that starts at or after a program's latest `scheduled_at` in the calendar,
over every series but the preliminary benchmark announcement's. It GETs, ignoring validators,
each artifact of the program's due set that has no GET since that instant with an outcome other
than `error`. The due set is a LABSTAT program's full-history data file, or QCEW's singlefiles
and Q1 by-size ZIPs of the release date's year and the year before. A day the workstation sleeps
through therefore gets its GET at the next run, and `ingest`'s capture satisfies it, so a cycle
GETs a due file once. The armed-window GET lands at stage S6.1.

*Amended 2026-09-25 by merge stage S2.2b (plan 29):*
- **Ledger.** A release's status may also be `skipped`, which is final: the release publishes no
  data file.
- **Freshness gate.** A release's instant is the earliest `scheduled_at` over its program's data
  series: `empsit`, `jolts`, `cewbd`, `cewqtr` and `cewqtr_full`. An entry whose day has calendar
  rows for its program, none of a data series (a `prebmk` or `jltst` release), is `skipped` with
  no request. The sweep archives what it publishes, and Req 10's binding places it.
- **Capture.** A gated release is `captured` only when each file of its due set has a latest GET
  that recorded a `Last-Modified` at or after the one its gate read. A stale copy leaves it
  `deferred`, and the next run retries it.

While the daily cycle runs on the owner's workstation, a day it is asleep or offline weakens this
detection; Req 26 states that accepted interim risk.

**How a new file vintage is handled.** Whatever produced it — a feed event, the sweep, or an armed
errata window — it is parsed, diffed and committed (Req 11), then derived (Req 23), in the same
run. Until Req 11 ships, `ingest` and `sweep` stop after capture and new vintages stay
`parse_state = pending` (Rollout note → Between the capture stage and Req 11).
- A **due release** is a release-calendar `scheduled_at` for that program within tolerance of the
  vintage's `first_observed_at` (Req 10).
- A vintage with no due release has primary kind `out_of_cycle` and goes through the errata match
  (Req 15).

*Amended 2026-09-25 by merge stage S2.2b (plan 29):*
- A vintage's due release is the one Req 10's binding matches: the latest release of its
  artifact's series scheduled after its artifact's previous event, or `T₀`, and at or before
  the vintage's `first_observed_at`. A first observation later than tolerance still binds to it,
  flagged `late_artifact` (Req 10). A vintage that matches no release, or one it cannot join,
  is `out_of_cycle`.
- From this stage, `ingest` and `sweep` parse every pending vintage of each seeded program after
  capturing (Req 26). A program with no `seed` event is not parsed, and the real root is seeded
  at stage S2.2c.

**Rejected at Tier 2:**
- the I §4 release-slot lifecycle state machine;
- the I §6.2 per-slot polling ladder;
- the I §6.3 notices overlay;
- the I §4.4 coverage monitor. AB §13 `gaps` stays the coverage audit.

**Req 10 — Calendar, `knowledge_time` and release events** (R §2.5.3d, §2.B1, §9.5; invariants
3, 8, 17, 23, 27; I §4.2, §8.1, §8.2, N2, N3; T22, T37; AB §8).

> **Amended by `specs/bls-stats-merge.md` P1, P8 (2026-09-22): P1 — `archive` release events, `knowledge_time_source`, `calendar_fallback`; P8 — the `announcement` kind. The M5 row is normative.**

**Where scheduled times come from.**
- `calendar refresh` reads `https://www.bls.gov/schedule/news_release/bls.ics`, which carries dates
  and times. Per-program schedule and archive pages are the fallback (AB §8.2).
  - *History depth, stage S1.1, 2026-09-23 (findings §3): `bed` 2025-01-29 to 2026-10-28, `ces`
    2025-01-10 to 2026-12-04, `jolts` 2025-01-07 to 2026-12-01 (state releases 2025-01-17 to
    2026-07-22), `qcew` 2025-02-19 to 2026-12-02; every start is timed, `TZID=US-Eastern`. That
    covers every QCEW release from 2025-06-04 that Req 17's era rule dates by `scheduled_at`, while
    the file still holds 2025; once a later vintage has rolled past it, M8's archived calendar
    supplies those instants.*
- The calendar gains `scheduled_at`, stored as a UTC instant plus the `America/New_York` zone.
- For QCEW releases before 2025-06-04, it also gains `full_data_available_date`, taken from the
  QCEW "Schedule of News Releases and Full Data Availability" page (R §9.5). This satisfies
  invariant 17 for the releases Req 17 reconstructs. A QCEW calendar row from that era without it
  is a news-release date only, and is labelled that way.
- The registry's constant `release_time_et` is removed, and a test asserts that no release time is
  a code constant (invariant 27).
- The freshness gate's embargo instant (AB §12.2) comes from the calendar.

*Amended 2026-09-23 by merge stage S1.3b (plan 26):* the calendar is `ledger/release_calendar`,
derived from the archive (Req 8).
- `calendar refresh` captures `bls.ics`, the schedule pages and the QCEW full-data schedule
  page; `calendar build` captures the schedule pages, the archive index pages and that page.
  Either then rebuilds the table from every archived calendar vintage, one row per release per
  vintage: `program`; `series`, the BLS release code (`empsit`, `prebmk`, `jolts`, `jltst`,
  `cewbd`, `cewqtr`, `cewqtr_full`); `ref_date`; `release_date`; `scheduled_at`, in UTC; `zone`
  (`America/New_York`); `full_data_available_date`; `source`; `artifact_key`;
  `file_vintage_id`; `first_observed_at`. A vintage that fails to parse contributes no rows, and
  fails the command when it is the latest of one of the command's sources.
- The resolved calendar keys on (`program`, `series`, `release_date`). Within one source
  artifact, the latest parsed vintage whose date range covers a release decides whether it
  stands: a release a later vintage drops from inside its own range is gone, and one the file has
  rolled past persists from the older vintage. Across sources, `scheduled_at` comes from
  `bls.ics`, else a schedule page or the QCEW page; `ref_date` from the pages;
  `full_data_available_date` from the QCEW page.
- The feeds are no longer a calendar source. The registry's `release_time_et` is removed, so the
  gate's instant is the calendar's `scheduled_at`. The government-lapse overlay retires:
  `bls.ics` and the archive pages carry the revised dates.

**How `knowledge_time` is resolved for observed releases** (I §8.2, simplified):
1. If a calendar `scheduled_at` exists and `first_observed_at` falls within tolerance,
   `knowledge_time = scheduled_at`.
2. If the artifact appears earlier than tolerance, `knowledge_time = scheduled_at` and the release
   is flagged `early_artifact`.
3. If it appears later than tolerance, or no calendar time exists, `knowledge_time =
   first_observed_at`, flagged `late_artifact` when a schedule existed.
- Tolerance is the sweep resolution plus a per-program grace.

*Amended 2026-09-25 by merge stage S2.2b (plan 29), answering Stage 5's tolerance values
(owner):*
- The tolerance is 6 hours for every program, a registry value. A cycle at 11:00 US Eastern
  first observes an 08:30 or 10:00 release 1 to 2.5 hours later, and 6 hours absorbs a late
  morning. A release first captured on a later day resolves to its `first_observed_at`
  (Req 26).
- Binding (`bls_stats.native.bind`) matches each observed vintage to a release before resolving
  it. Each artifact matches its program's series: CES's data file and catalogs `empsit`;
  `ces/prebmk.htm` `prebmk`; JOLTS's `jolts` and `jltst`; BED's `cewbd`; QCEW's files and its
  revisions CSV `cewqtr` and `cewqtr_full`. In `sequence` order, a vintage `v` of artifact `A`,
  first observed at `f`, where `kt_prev(A)` is the `knowledge_time` of the event bound to `A`'s
  latest bound vintage, or `T₀`:
  1. matches `r`, the latest release of `A`'s series with `kt_prev(A) < scheduled_at ≤ f`;
  2. joins `r`'s event when it has one and `knowledge_time ≤ f ≤ knowledge_time + tolerance`;
  3. else creates it, at `scheduled_at` when `f ≤ scheduled_at + tolerance`, and otherwise at `f`,
     flagged `late_artifact`;
  4. else joins an `out_of_cycle` event of the program within tolerance before `f`, not before
     `kt_prev(A)` and holding no vintage of `A`, or creates one at `max(f, kt_prev(A))`. An
     announcement creates its own `announcement` event there instead.

  The rule runs over a program's vintages in `sequence` order and never skips one; each binding
  is persisted before any commit, and a vintage whose `release_event_id` is set keeps it (Req 8).
- There is no look-ahead: no vintage binds to a release scheduled after its first observation.
  Step 2 of the resolution above (`early_artifact`) is therefore unreachable, and every observed
  event's `knowledge_time` lies within tolerance before each of its vintages' `first_observed_at`,
  so N2 holds by construction.
- A release with no calendar time matches no vintage: its vintage binds `out_of_cycle` at its
  `first_observed_at`, the instant step 3 gives, and `gaps` lists the release uncovered.
- `geography_family` is `state` for a JOLTS event matched to a `jltst` release, `national` for
  any other JOLTS event, and null for the other programs.
- An event's clocks are those of the vintage that created it, and its `t_max_*` is the newest
  over its data vintages.

**Block rules on `knowledge_time`.**
- `knowledge_time ≤ first_observed_at + tolerance`, except on the `early_artifact` branch (N2).
- Feed timestamps, errata due dates and cadence estimates never set it (N3; R §17 gap 5; AB §7.2).
- A release binds to the data artifact, never to the news release (invariant 23).

**Clocks** (adapted from invariant 3). The declared and observed clocks stay separate columns:
`scheduled_at`, `full_data_available_date`, `first_observed_at` and `http_last_modified`.
- `bls_notice_date` is omitted, because the notices channel is out of scope (T57).
- `knowledge_time` is stored beside them as the resolved value, with `knowledge_time_source` ∈
  {`scheduled`, `full_data_schedule`, `observed`, `seed`}.

**`release_event`** (I §8.1, trimmed). Columns:

| Column | Values / notes |
|---|---|
| `release_event_id`, `program` | identity |
| `release_kind` | primary kind: `seed`, `routine`, `out_of_cycle` |
| `secondary_kinds` | subset of {`benchmark`, `annual_revision`, `correction`} |
| `geography_family` | `national` (includes JOLTS regions) or `state`; JOLTS only |
| `t_max_period_code`, `t_max_ref_date` | newest period carried |
| `knowledge_time`, `knowledge_time_source` | as above |
| `knowledge_time_flags` | subset of {`early_artifact`, `late_artifact`} |
| `scheduled_at`, `first_observed_at`, `http_last_modified` | clocks |
| `expected_footprint`, `observed_footprint`, `footprint_divergence` | footprint check |

Dropped from I §8.1: slot link, notice fields, and `unchanged_republication`. A restamp is recorded
only in `fetch_log`.

*Amended 2026-09-24 by merge stage S2.2 (plan 28):* the table is `ledger/release_event`,
partitioned by `program`, with the kinds, sources and flags P1 and P8 add.
- Its `release_event_id` is the hexadecimal SHA-256 of `program|release_kind|knowledge_time`,
  with the instant in ISO 8601 UTC with microseconds. That is P1's (`program`, `knowledge_time`)
  pair for an `archive` event, and P8's triple for an archived announcement.
- An event is written by upsert on its id. Its `knowledge_time_source` never changes. Its other
  columns may, as further inputs bind to it (P1) or as `classify` assigns its kinds.
- `expected_footprint`, `observed_footprint` and `footprint_divergence` are added with
  `footprint` (Req 13, stage S2.3); until then they are absent.
- `release_events(program)` reads the table in `knowledge_time` order.

*Amended 2026-09-25 by merge stage S2.3 (plan 30):* an event is declared once, at its first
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
  expected ones. Each is a list of structs.

### C. Native observation store

**Req 11 — Change log, current state, differ** (I §8.3, §9.3, §5.2 `authoritative_scope`, N4, N6;
invariants 4, 9, 15, 22; T30, T34, T48).

> **Amended by `specs/bls-stats-merge.md` P2, P3 (2026-09-22): P2 — transaction id, `current_state` roll-forward and differ, N6; P3 — `vintage_quality`. The M5 row is normative.**

**Table shape.**
- `store/observation` is an append-only change log. It replaces the as-built per-release snapshot
  tables (AB §6.3, §9).
- **Key:** (`program`, `unit_key`, `measure_code`, `ref_date`, `period_code`, `knowledge_time`).
- `unit_key` is `series_id` for LABSTAT programs. For QCEW it is (`area_fips`, `own_code`,
  `industry_code`, `agglvl_code`, `size_code`).
- `measure_code` is `value` for LABSTAT programs, since each series has one measure. For QCEW it is
  the normalized singlefile column name (`month1_emplvl`, `qtrly_estabs`, `total_qtrly_wages`, …),
  with one row per published measure column (T12).

**Columns:**

| Group | Columns |
|---|---|
| Identity | the key columns; the native code columns; `geographic_type` / `geographic_code` / `industry_type` / `size_class_type` / `size_class_code` (Reqs 3–5) |
| Value | `seasonality`; `value` (Float64, null when suppressed); `footnote_codes`; `disclosure_code` (QCEW: an open text enum — `''`, `N`, `-`, and unknown values stored verbatim); `suppressed` |
| Change | `change_kind` ∈ {`first_print`, `revised`, `footnote_only`, `suppressed`, `unsuppressed`, `deleted`, `reinstated`}; `prev_value` |
| Vintage | `knowledge_time`; `release_date` (the ET calendar date of `knowledge_time`, keeping the AB §9.2 name); `revision` and `benchmark` (Req 13); `file_vintage_id`; `release_event_id`; `provenance` ∈ {`observed`, `seed`, `reconstructed`} |

**Differ rules.**
- `store/current_state` holds one row per key and is partitioned like the log.
- Diff in the artifact's native wide form, then melt only changed cells.
- Compare parsed numerics, never strings (invariant 22).
- A footnote flip writes a `footnote_only` row even when the value is unchanged (invariant 9).
- Suppression appends a null `suppressed` row and never nulls history (invariant 15).
- `ref_date` keeps the AB §4.2 rules for the native layer (A13). Annual-average periods (`M13`,
  `Q05`, `A01`) stay excluded as built (AB §17.1).
  - (rejected) I §5.4's first-of-period dates and retained annual averages: the raw archive already
    preserves reconstructibility.

**`authoritative_scope`** (N4) — each artifact declares what it can delete:

| Artifact | Authoritative for |
|---|---|
| Full-history LABSTAT files (`ce.data.0.AllCESSeries`, `jt.data.1.AllItems`, `bd.data.1.AllItems`) | every in-scope series in the matching `<prefix>.series` vintage, across the file's full period span |
| `.Current` files | the series present, over the file's min-to-max period window |
| QCEW `{year}_qtrly_singlefile.zip` and `{year}_q1_by_size.zip` (V2, stage S1.1, 2026-09-23) | for the singlefile, every in-scope all-sizes key (Req 12: `size_code` 0, agglvl 10–16 at US000 and 50–56 at the 50 states and DC) of that calendar year, across every quarter the file carries; for the by-size ZIP, every in-scope size key (agglvl 21–26 and 61–64, `own_code` 5) of Q1 of that year |

- **Block:** a `deleted` row outside the artifact's declared scope.
- **Warn:** an artifact with no declared scope. It emits zero `deleted` rows.

**Commit ordering** (I §8.3):
1. `observation` commits first. The append is idempotent: Delta's application-transaction id is
   keyed on `file_vintage_id`.
2. `current_state` records the log version it was built from, and is rolled forward before any
   diff when it lags.
3. After each commit, a window check asserts that every `revised` row's `prev_value` equals the
   preceding row's `value` for that key (N6, block).

(rejected) Keeping the AB per-release snapshots: they cannot represent a correction to an
already-ingested release, and they re-store unchanged windows at every benchmark.

*Amended 2026-09-24 by merge stage S2.2 (plan 28), answering Stage 5's questions on the
transaction id, `classify`'s place, the `current_state` key, and QCEW's `oty_` and `lq_`
columns:*
- **Scope.** The full-history LABSTAT row of the `authoritative_scope` table reads: every
  in-scope series of its program, across the file's full period span. The `<prefix>.series` catalog
  plays no part, so a series BLS drops from the data file is `deleted`, and one that returns is
  `reinstated`.
- **Measures.** A QCEW row stores the measures that are functions of the cell's own published
  levels in the same period: `qtrly_estabs`, `month1_emplvl`, `month2_emplvl`, `month3_emplvl`,
  `total_qtrly_wages`, `taxable_qtrly_wages`, `qtrly_contributions` and `avg_wkly_wage`. The
  location quotients (`lq_*`) and the over-the-year changes (`oty_*`) compare a cell with
  another cell or period. They are dropped with their disclosure codes; the archive keeps them.
- **Typing.**
  - QCEW's `unit_key` is its five unit columns joined by `|`.
  - A LABSTAT `-` and a QCEW `N` are a null `value` with `suppressed` true. QCEW `''` and `-`
    rows keep the published number.
  - `footnote_codes` and `disclosure_code` are stored as published.
  - `period_code` is LABSTAT's period, and `Q0n` for QCEW quarter n.
- **`current_state`** is keyed on the log key less `knowledge_time`.
  - It holds each key's latest `observed` or `seed` row, and a `deleted` row stays as a
    tombstone.
  - It records, in its commit metadata, the `store/observation` version it has absorbed.
- **The transaction.** The writer checks the application-transaction id before appending: Delta
  records it but does not refuse a second append. A recorded id means the vintage is committed,
  so an in-place re-parse appends nothing. A change of scope is applied by rebuilding `store/`
  from the archive into empty tables, bound to the existing release events.
- **The commit** runs in two phases. The diff writes nothing, apart from a lagging
  `current_state`'s roll-forward. The diff refuses a vintage whose release event is earlier than a row of its
  scope's `current_state`, unless the vintage's transaction is already recorded. `classify`
  (Req 13) sits between the diff and the commit. The
  commit then:
  1. upserts the release event;
  2. appends to `store/observation`;
  3. rolls `current_state` forward;
  4. runs N6;
  5. records the findings;
  6. marks the vintage `parsed`.

**Req 12 — Scope filter before diff** (T13, T68; AB §2, §14.3; I §20.4). The order is parse →
scope filter (Reqs 3–5) → diff → commit.
- The archive keeps the unfiltered bytes, so widening scope later is a re-parse of archived
  vintages. That only reaches vintages captured after `T₀`.
- **Memory budget.** Peak RSS stays under 8 GB on whichever host runs the daily cycle: the owner's
  workstation now, and an AWS host after the cut-over (Rollout note → Cut-over from local to S3).
  The budget is portable and does not depend on the host's installed memory (AB §2).
- (open — resolved by verification, not argument) Which QCEW artifact to use per quarter: the full
  quarterly singlefile plus the Q1 by-size ZIP, the per-area slices, or the per-industry slices.
  This settles QCEW's `authoritative_scope` and the memory cost of the differ. V2 benchmarks on the
  owner's workstation against the 8 GB budget. The artifact choice and its Req 11
  `authoritative_scope` entry are required regardless of how much memory the host has. Discharged
  by V2.
  *Resolved 2026-09-23 by V2 (stage S1.1; findings §7): the yearly singlefile with the Q1 by-size
  ZIP, one calendar year at a time, read as a lazy scan with the scope filter pushed down. On the
  owner's workstation, one year (2025) took 2.45 s at 2.71 GiB peak RSS on the chosen path; the
  as-built eager parse peaked at 8.23 GiB, over the budget.*
- If V2 selects the singlefile, it is processed one calendar year at a time.

*Amended 2026-09-24 by merge stage S2.2 (plan 28):* the differ streams as V2 chose. It reads one
yearly ZIP at a time through the lazy scan, and holds one artifact's in-scope frame and its
scope's `current_state`. V2's re-check on the real differ is recorded at V2.

*Amended 2026-09-25 by merge stage S2.2b (plan 29; owner):* the budget is 14 GiB. Peak RSS stays
under 14 GiB on whichever host runs the cycle, one-time commits included, a seed's and a
rebuild's among them. BED's full-history commit peaks at 11.0–11.8 GiB, and its daily re-diff at
7.1 GiB, so 8 GB held on no host (V2). Above, "under 8 GB" reads "under 14 GiB".

**Req 13 — Delta rules, read backward from `t_max`** (I P4, P5, §5.3, §14.2; R §4.2–4.3,
§6.2–6.3, §8.2–8.3, §9.2; R §2.C1, C3, C4, C6; T19, T27, T33, T35).

> **Amended by `specs/bls-stats-merge.md` P1, P4, P8 (2026-09-22): P1 — footprint and counters for `archive` events; P4 — for `ces/` only; P8 — `announcement` exempt from `classify` and `footprint`. The M5 row is normative.**

**What is authored.** For each program:
- `classify(t_max, geography family, observed footprint, catalog diff, matched errata)` returns a
  primary kind plus secondary kinds (Req 10).
- `footprint(kinds, t_max)` returns NSA and SA period ranges with a stage per period.

| Program | Routine | Annual event (additional reach) |
|---|---|---|
| `ces` | `t_max` 1st preliminary · `t_max−1` 2nd · `t_max−2` 3rd/final | `t_max` = M01 of Y: NSA Apr(Y−2)…Dec(Y−1); SA Jan(Y−5)…Dec(Y−1). The national 21-month NSA span is derived, not quoted (R §2.5.4); see below. |
| `jolts`, national family | `t_max` preliminary · `t_max−1` final; concurrent SA may move older SA values | `t_max` = M01: SA **and** NSA Jan(Y−5)…Dec(Y−1) |
| `jolts`, state family | see below | aligned through Q4(Y−1) (R §6.3) |
| `bed` | `t_max` only; diff the whole file every release | `t_max` = Q1: NSA Q1(Y−1)…Q4(Y−1); SA Q1(Y−5)…Q4(Y−1) |
| `qcew` | per release, active snapshot: Q1 → 5 quarters (its own plus four finalizing Y−1); Q2 → 2; Q3 → 3; Q4 → 4. Per reference quarter, print counts: Q1 = 5, Q2 = 4, Q3 = 3, Q4 = 2. | none — QCEW is the frame; the Q1 release finalizes Y−1 |

- **CES national span.** (open — resolved by verification, not argument) Whether the 21-month NSA
  span holds for national CES. Until then it is a lower bound with warn severity. Discharged by V10.
- **JOLTS state release.** The state release became annual: the last one, 2026-07-22, carried 2025
  monthly estimates while national series ran to 2026M07 (W-size). The calendar carries it as its
  own `jolts` entry.
  - `classify` picks the family from that calendar entry and from the geography of the changed
    keys.
  - A state event's newest month is M12(Y−1).
  - (open — resolved by verification, not argument) The state footprint and its classification.
    Until then the state family uses `t_max` with `lower_bound` semantics and a warn finding on any
    prior-period change. Discharged by V11.

**Severity** (R §2.D8; I P5):
- Every reach is a **lower bound**. Divergence between expected and observed footprint is a warn
  finding, never a block.
- Blocks:
  - the benchmark reference-period rule: M01 for CES and for the JOLTS national family
    (invariant 12); Q1 for BED (extension per R §8.3 and I §5.3);
  - the rule that a QCEW quarter is never labelled final before its print count (invariant 16).
- Warns:
  - routine cardinality (I §14.2 invariant 11a′, which downgrades R §16 invariant 11's assert half,
    because shutdown resumptions legitimately skip or combine periods);
  - reach lower bounds (invariant 13).
- (rejected) I §14.2 invariant 11a's stage-vocabulary assert. Tier 2 persists no stage-label column,
  and QCEW stage labelling is covered by invariant 16.

**Counters.** `revision` and `benchmark` on a written row are assigned from the footprint at the
release that wrote it (AB §6.2 semantics).
- The read helper `prints_as_of(program, ref period, D)` computes the structural print index at
  `D` from committed release events. It exists because in a change log an unchanged republication
  writes no row.
- A property test holds `t ∈ footprint(r) ⟺ r ∈ prints_of(t)` (I §5.3).
- `benchmark` is a count, not a label. Wherever a benchmark is named in text (finding detail,
  logs), the name is the QCEW data year it consumes: the benchmark carried by January of Y is the
  Y−1 benchmark. A name is never derived from the reference month (R §2.C6; T19).

**No cross-program cascade** (invariant 10; R §2.D4). A CES benchmark never rewrites JOLTS rows,
and a QCEW correction never rewrites BED rows. Each program changes only on its own release.

*Amended 2026-12-14 by merge stage S2.3 (plan 30), answering Stage 6's five open questions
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
- The JOLTS state family follows V11 (its routine half, recorded 2026-12-14). It declares no
  annual event until a post-`T₀` M01 release is observed.
- `registry.RevisionProfile` and `releases/profiles.py` are retired. The reaches are authored in
  `bls_stats.native.footprint`.

**Req 14 — Seed, provenance and as-of reads** (I §3, §10.1, §11.1, §11.2, N1; AB §6.4, §6.5, §10;
T28, T51; T52 rejected).

> **Amended by `specs/bls-stats-merge.md` P1, P3, P9 (2026-09-22): P1 — Seed; N1 second and third bullets; Reads; P3 — quality-filtered reads; P9 — Legacy store. The M5 row is normative.**

**Seed.**
- (chosen; confirmed by owner 2026-09-21, #12) `backfill` commits each program's full published
  history, from the vintages the first daily cycle archived (Req 26), as one `release_kind = seed`
  release event: `provenance = seed`, `knowledge_time = T₀`, `knowledge_time_source = seed`.
- A program's `T₀` is the `knowledge_time` of its seed event.

**N1** (block, adapted from I §11.2, because Tier 2 has no knowability table).
- Seed rows take `knowledge_time = T₀`.
- Reconstructed rows take `knowledge_time` only by the Req 17 rule.
- No seed or reconstructed row ever takes `knowledge_time` from a news-release date, whether
  scraped or from the calendar.
- (rejected, T52) Reconstructing pre-`T₀` publication dates from news-release archives (I §11.3,
  §9.4).

**Reads.**
- `as_of(D, program, strict=True)` returns nothing when `D < T₀`. When `D ≥ T₀` it admits
  `observed` and `seed` rows.
- `strict=False` also admits `reconstructed` rows.
- Ordering is an explicit argmax over (`knowledge_time`, `file_vintage.sequence`). Rows with
  `change_kind = deleted` are dropped after the argmax.
- The AB §10 latest and specific-print helpers keep their contracts, re-expressed over the change
  log.
- A missed live print stays missed and is never filled from a later vintage (AB §6.5).

*Amended 2026-09-24 by merge stage S2.2 (plan 28), answering Stage 5's specific-print
question:*
- Req 11's key rules out two rows of one key at one `knowledge_time`, so the argmax is over
  `knowledge_time` alone. `file_vintage.sequence` never breaks a tie, and a read joins no
  `file_vintage`.
- `latest(program, strict)` is `as_of` with no upper bound.
- The specific print keeps AB §10's contract. `prints(program, revision, benchmark, strict)`
  returns every row whose counters equal those given. A counter left out skips its filter, and a
  null counter never matches.
- A print that republished a value unchanged wrote no row, so it has none. Its value is `as_of`
  at that release's `knowledge_time`, and whether the print occurred is `prints_as_of`'s
  (Req 13).

**Legacy store.** No deployed as-built store exists. The as-built code was never deployed anywhere
reachable, so there are no live-captured prints to import. The new store starts from a fresh seed.
- Pre-`T₀` history is the seed plus Req 17's reconstructed QCEW rows.
- Pre-`T₀` vintages from external vintage sources (for example ALFRED or BLS's published vintage
  files) are not ingested; see Out of scope.
- V12 is discharged (owner answer, 2026-09-13).

### D. Tier 2 automation

**Req 15 — Findings, rule registry, errata watching** (I §14.1, §12.1–12.3; R §2.5.3b, c, e;
invariants 1, 24, 25; T24, T25, T28, T38, T56, T61 under Q4).

> **Amended by `specs/bls-stats-merge.md` P1, P2, P8, P12 (2026-09-22): P1 — N1 row; P2 — exhaustiveness sentence; `seed_input` vintages; P8 — errata exemption; P12 — Degradability. The M5 row is normative.**

**Findings table.**
- `finding` rows: rule id, severity (`warn` | `block`), stage, program (or `_global`), file
  vintage, release event, subject, detail, and state (`open` / `acknowledged` / `resolved` /
  `expected`).
- `finding_policy` may mark a **warn** rule as `expected` for a program and window. Blocks cannot
  be policy-suppressed.

*Amended 2026-09-24 by merge stage S2.1 (plan 27):* the tables are `ledger/finding`, partitioned by
`program`, and `ledger/finding_policy` (`bls_stats.findings.ledger`). Neither exists until its
first row.
- `finding_id` is the sha256 of the rule, program, file vintage, release event and subject. A
  re-parse that raises the same finding appends nothing, and a state `findings ack` set survives
  it. So `subject` never holds a count; `detail` does.
- `observed_at` is the file vintage's `first_observed_at`, or the instant the finding was raised
  when it has no vintage.
- A policy names one warn rule, one program and a window of dates, both ends included. A finding
  falls in the window when its `observed_at`, read as a US Eastern date, does. A warn finding a
  policy covers is recorded `expected`, and adding a policy marks the matching `open` findings
  `expected`. Policies are added through the Python API: Req 26 names no command for them.

**What a block does depends on its stage:**
- **Native-stage block** (capture, classify, differ, native commit): aborts that file vintage's
  commit and marks it `failed`. The bytes are already archived. Recovery: fix, then
  `reparse --file-vintage ID` (Req 26).
- **Derivation-stage block**: aborts only the CES-coded write for that (`source`,
  `release_event`). The native commit and `parse_state` are untouched. Recovery: fix, then
  `ces derive --source S`.
- Either counts as a failed event for exit codes.
- (rejected, T60) I §14.2's per-commit override command, incidents and triage CLI.

*Amended 2026-09-24 by merge stage S2.1 (plan 27), answering Stage 4's fourth question (owner,
2026-09-24):* every block aborts the smallest unit its stage guards, marks the vintage it read
`failed`, counts as a failed event, and never rewrites a committed row. The two effects above
are that rule at their stages. The others:
- **N6** (post-commit, when the rows are already in the log): the vintage is marked `failed`,
  and the program commits nothing more until the finding is resolved.
- **The revisions-CSV guard** (QCEW reconstruction): only the reconstruction or reconciliation
  that reads that CSV vintage aborts, and the vintage is marked `failed`.
- **Mapping build**: the build aborts, so no new `mapping_version` is written.
- **CI**: the test suite fails.

`bls_stats.findings.rules.BLOCK_EFFECTS` records each stage's effect. The stages that apply
them land from merge stage S2.2.

**Rule registry.** This table is exhaustive; a rule stated in another requirement is listed here.

| Rule | Severity | Stage | Owner |
|---|---|---|---|
| Temporal order: the reference period's end, computed from `ref_date` and `period_code`, is ≤ `first_observed_at` (native) or ≤ `knowledge_time` (CES-coded) (invariant 1) | block | native commit; derivation | 15 |
| New content hash → new `file_vintage`, never an overwrite (invariant 2) | block | capture | 8 |
| Key uniqueness (invariant 4) | block | native commit; CES write | 11, 18 |
| N1 `knowledge_time` source for seed and reconstructed rows (seed and archive events) | block | native commit | 14, 17 |
| N2 `knowledge_time ≤ first_observed_at + tolerance`, except `early_artifact` | block | classify | 10 |
| N3 no `knowledge_time` from feed timestamps, errata due dates or cadence | block | classify | 10 |
| N4 `deleted` row outside declared scope | block | differ | 11 |
| N4 artifact with no declared scope | warn | differ | 11 |
| N6 `prev_value` chain | block | post-commit | 11 |
| Closed vocabularies and non-null key and tag columns | block | native commit; CES write | 4, 18 |
| Unknown QCEW `own_code` (until V8) | warn | native commit | 4 |
| Benchmark reference period: CES and JOLTS national M01 (invariant 12); BED Q1 | block | classify | 13 |
| QCEW quarter not labelled final before its print count (invariant 16) | block | classify | 13 |
| Release times come from the calendar (invariant 27) | block (CI test) | CI | 10 |
| Revisions CSV empty or missing expected columns | block | QCEW reconstruction | 17 |
| `scope_deviation` code outside the Req 20 list | block | derivation | 20 |
| Construction hard limits (Req 21) | block | mapping build; derivation | 21 |
| CES-coded input-time rule | block | derivation | 23 |
| NAICS-coded input missing from its vintage structure file | block | mapping build | 24 |
| Schedule vs observation divergence (`early_artifact` / `late_artifact`; invariant 8) | warn | classify | 10 |
| Routine cardinality (invariant 11a′) | warn | classify | 13 |
| Footprint divergence and reach lower bounds (invariant 13) | warn | differ | 13 |
| JOLTS state prior-period change (until V11) | warn | classify | 13 |
| Row-count band ±20% and null-rate ceiling 5% (AB §12.4) | warn | native commit | 15 |
| QCEW initial-to-final revision magnitude outside bounds seeded from BLS's QCEW Revisions **tables**, never the page's prose ±1% / ±0.1% (R §2.5.3e; T25) | warn | differ | 15 |
| Errata rate outside [0.3×, 3×] (invariant 25) | warn | scheduled | 15 |
| Errata fetch failure | warn | scheduled | 15 |
| `unexplained_mutation` | warn | classify | 15 |
| Revisions CSV mismatch against captured values (invariant 26) | warn | QCEW release | 17 |
| Mass-change breaker (N5) | warn, then block after V13 | native commit | 16 |
| CES partition identities | warn | derivation | 19 |
| Derived-geography reconciliations | warn | derivation | 22 |

QCEW revision-magnitude bounds: R §2.5.3e records establishment revisions reaching −2.1%, and
employment and wages around 0.1–0.5%. V13's first-year calibration refines these alongside the
breaker threshold.

*Amended 2026-09-24 by merge stage S2.1 (plan 27):* the registry is data. `bls_stats.findings.rules`
holds this table's 32 rows in order, each with the stable id a finding names, and the ledger
refuses a finding whose rule, program or stage the registry does not name. Stage S2.1 runs two
rules at native commit, over each parsed vintage (`bls_stats.native.parse`):
- `closed_vocabulary` checks the six tag columns: one block per code column and code whose rows
  carry a null tag, or a type outside its vocabulary. Its key half, the non-null key columns,
  lands with stage S2.2's native key.
- `unknown_qcew_own_code` raises one warn per (`agglvl_code`, `own_code`) that
  `tags/qcew_agglvl.csv` does not list for the level, and keeps the rows verbatim.

*Amended 2026-09-24 by merge stage S2.2 (plan 28):* the native commit runs:
- `closed_vocabulary`'s key half, where a null key column blocks;
- `key_uniqueness`;
- `temporal_order`, against the vintage's `first_observed_at`;
- `n1_knowledge_time_source`: the event's kind, its source and the rows' provenance agree;
- `row_count_band`.

The differ runs both N4 rules, and `n6_prev_value_chain` runs after each commit, over P2's three
chains.
- `row_count_band`'s band compares a routine or out-of-cycle commit's in-scope cells with
  `current_state`'s live cells in the same scope, over the periods both carry. Its null rate
  counts null values that are not suppressed.
- A commit stamps every finding it records with the release event it runs under, so a finding's
  id is the same at every re-run.
- N6's block is applied as stated above: the vintage is marked `failed`, and every commit of the
  program is refused while its `n6_prev_value_chain` finding is not `resolved`. That includes
  `acknowledged`, until stage S2.2b defines the transitions `findings ack` may make.

*Amended 2026-09-25 by merge stage S2.2b (plan 29; owner):*
- `findings ack` moves a finding from `open` to `acknowledged` only. `findings resolve` moves one
  from `open` or `acknowledged` to `resolved`. Each refuses every other state, `expected` (a
  policy's) and `resolved` (final) among them, and writes nothing.
- An `acknowledged` `n6_prev_value_chain` finding still halts its program; a `resolved` one does
  not. A finding raised again keeps its id, so nothing reopens a `resolved` one.
- After `findings resolve`, a re-parse of the vintage that broke the chain appends nothing and
  marks it `parsed`: its rows stay in the log, and the break stays on record in the finding. A
  later break is a new finding and halts again.
- `unknown_qcew_own_code`'s rows are kept by the parse, and the differ writes none outside its
  artifact's scope: it diffs only the rows inside the scope.

*Amended 2026-09-25 by merge stage S2.3 (plan 30; owner):* `classify` runs between the diff and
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
- `benchmark_shape` and `mass_change` are registry values, 0.5 for every program until V13.
- *Amended 2026-12-14 by merge stage S2.3 (plan 30; owner), Planned departure 3:* `benchmark_reference_period`'s first case counts each seasonality's live series separately, and fires when any seasonality's share is over `benchmark_shape` (JOLTS counts NSA only). A family-wide count cannot fire for a revision of every SA series' history, which is under half of BED's series.

**Errata watching.**
- A daily `errata refresh` parses the table at `https://www.bls.gov/errata/` (static HTML, every
  row in the page). Columns: Date Added · Program · Product Type · Title · Description ·
  Correction Status.
- Each row lands as `errata_row` (I §12.1): `row_key` = sha256(date_added | program_raw | title),
  `row_hash` over all fields, the parsed `correction_due_date`, `first_seen_at` / `last_seen_at`,
  and `state` ∈ {`new`, `armed`, `matched`, `closed`, `unmappable`}.
- **Arming.** A `Database` row for an in-scope program is `armed`. Arming records an expectation
  window from `correction_due_date` to 14 days after it (or from `date_added` if there is no due
  date). It adds only the Req 9 unconditional GET on the due date and each day of the window; it
  adds no other polling.
- **Matching.** Every new file vintage — armed or not, due or not — is matched against `Database`
  rows for its program within ±14 days:
  - match → `correction` is added to `secondary_kinds` and the row becomes `matched`, then
    `closed`;
  - no match on an `out_of_cycle` vintage → warn finding `unexplained_mutation`.
- `News release` rows are recorded and never armed.
- An edited row (changed `row_hash`) is re-evaluated.
- Unmappable programs → `unmappable`, and are not dropped.

**Errata rate monitor** (invariant 25).
- The baseline is V1's recount (stage S1.1, 2026-09-23; findings §2): all product types for the
  four in-scope programs, CES 13, JOLTS 7, QCEW 5, BED 4. That is 29 rows over 6.44 years
  (2020-04-03 to 2026-09-11), about 4.5 a year. It replaces R §2.5.3c's counts (CES 12,
  JOLTS 7, QCEW 5, BED 4; 28 rows in about 6.5 years).
- The trailing-365-day count covers `errata_row` rows **of every product type** for those programs.
  A count outside [0.3×, 3×] the baseline raises a warn finding.
- (chosen) A 365-day window.
- (rejected) I §12.4's 90-day window, which at about one expected row per quarter is noise.
- (rejected) I §12.4's reading of the counts as database-only.

**Degradability** (I P9). An errata fetch failure is a warn finding and never stops ingest.
- (rejected, T47) A headless-browser fetcher. Every `www.bls.gov` request by the research passes on
  2026-09-13 returned HTTP 200 with the descriptive User-Agent (W-size; W-add), not the 403 R
  §2.5.3g recorded. One SR reviewer's GET of `/errata/` on the same day returned 403.
- (open — resolved by verification, not argument) Which of those holds from each host that runs the
  daily cycle: the owner's workstation now, and the AWS host after the cut-over, since a 403 can
  depend on egress IP. Discharged by V1.
  *Workstation: recorded 2026-09-23 by V1 (stage S1.1; findings §1): 5 of 5 surfaces returned a
  genuine 200 on the impersonating session; under P12 no status reopens T47. AWS host:
  stage S6.2.*

**Req 16 — Mass-change circuit breaker** (I §12.9, N5; T58). A `routine` release whose revised-row
share exceeds a per-program threshold raises a finding.
- The share is computed per (program, geography family): JOLTS national and state separately.
- Its eventual severity is **block** (N5).
- (open — resolved by verification, not argument) The threshold, and whether to promote the breaker
  from warn to block. It runs at **warn** until V13 calibrates it against the first year of observed
  routine footprints.

> **Amended by `specs/bls-stats-merge.md` P8 (2026-09-22): P8 — `announcement` exempt. The M5 row is normative.**

*Amended 2026-09-25 by merge stage S2.3 (plan 30), answering Stage 6's fifth open question
(owner):*
- The share is a vintage's revisions of existing cells outside its event's expected footprint
  and JOLTS's SA tolerance, over the live `current_state` cells in its scope outside them.
- It is computed per (program, geography family), with JOLTS rows split by their own geography.
  A family with no such live cell is not evaluated.
- An ordinary routine or benchmark release scores near 0, and an undeclared precision change
  near 1 (I §12.9).
- The threshold is 0.5 for every program until V13.

**Req 17 — QCEW revisions CSV** (R §2.5.3a, §2.B1, §9.5; I §11.4 B3a, §9.4; invariants 17, 26;
T21, T39, T53). BLS publishes a CSV of national and state QCEW revision records, updated after each
release, back to 2017 Q1.

> **Amended by `specs/bls-stats-merge.md` P1, P2, P3, P6 (2026-09-22): P1 — #8 sentence; P2 — At seed; P3 — strictness; P6 — reconstructed rows feed the CES-coded layer. The M5 row is normative.**

**At seed, records commit as `provenance = reconstructed`.** Their `knowledge_time` depends on the
release era:

| Release | `knowledge_time` |
|---|---|
| on or after 2025-06-04 | the calendar `scheduled_at` instant |
| before 2025-06-04 | the end of day (America/New_York) of that release's `full_data_available_date` (Req 10), never the news-release date; widening a date toward the earlier direction is forbidden (I §8.2 step 3) |

- A record whose release has no recoverable full-data date is not committed.
- (chosen; confirmed by owner 2026-09-13, #8) This uses one reference page, archived as an
  artifact. It is a scoped exception to T52, which rejected reconstructing dates from news-release
  archives, not reading this schedule page.
- Reconstructed rows are visible only to non-strict native reads (Req 14). They never feed the
  CES-coded layer (Req 23).

**At every QCEW release after `T₀`,** the store's own captured values are reconciled against the
CSV's corresponding records. A mismatch is a warn finding: the store missed or corrupted a vintage.

**Guard.** A fetched CSV that is empty, or lacks the expected columns, is a block. Otherwise a
silent 404 reads as a clean reconciliation.

**Open items.** (open — resolved by verification, not argument) Three facts to establish:
- the CSV's grain: which industries, ownerships and measures it carries;
- whether each record can be attributed to a specific release;
- whether the full-data schedule page, or its Wayback captures, covers every release from 2017 Q1.

These decide which native keys get reconstructed rows. Discharged by V3.

*Answered 2026-09-27 by merge stage S2.4 (plan 31; the S2.4 findings record
§3–§4):*
- **Grain.** Each record is a (year, quarter, area, field) cell: the US, the 50 states, DC, Puerto
  Rico and the Virgin Islands, and five fields, which are `qtrly_estabs`, the three months'
  `month<k>_emplvl` and `total_qtrly_wages`. Its latest print equals the singlefile's total-covered
  row (own 0, industry 10, agglvl 10 for the US and 50 for a state, size 0). No industry, ownership
  or size below the total is carried.
- **Attribution.** A record names no release, but its print columns are Req 13's prints of its
  quarter: "Initial Value" is revision 0 and each "… Revised Value" the next, to the terminal
  revision; "Not yet published" marks a later release and "Not applicable" a print past the
  terminal one; "Final Value" repeats the terminal print. Every cell from 2017 Q1 matched this,
  so each is attributed to its release.
- **Dates.** The schedule page gives a full-data date for every release from 2017 Q1 to 2024 Q4,
  and from 2025 a single date, which is both (Req 25).
- **Native keys receiving reconstructed rows:** the 52 total-covered `unit_key`s
  `{area_fips}|0|10|{10|50}|0` of the US, the 50 states and DC, in the five measures, at every
  print from 2017 Q1 whose release precedes `T₀`. The territories' records are outside Req 3's
  scope filter, and the raw archive keeps them.

### E. CES-coded layer

**Req 18 — CES-coded contract** (A2, A13, A14; U; W-prior §1c, §4.5, §4.9).

> **Amended by `specs/bls-stats-merge.md` P3, P4, P5, P7 (2026-09-22): P3 — `vintage_quality`, strict reads; P4 — `release_event_id`, `print_ordinal`, `benchmark_generation`; P5 — `republished` rows; P7 — the `construction` rename. The M5 row is normative.**

**Columns.** `ces/observation` is an append-only change log. Its key and write semantics are below;
Req 23 covers rebuilds.

| Group | Column | Values |
|---|---|---|
| Identity | `source` | `ces`, `qcew`, `jolts`, `bed` |
| | `geographic_type`, `geographic_code` | Req 3 |
| | `industry_type` | `total`, `total_private`, `domain`, `supersector`, `sector`, `unclassified` (Req 20) |
| | `industry_code` | 8-digit CES code, as a string |
| | `measure` | Req 21 vocabulary |
| | `seasonally_adjusted` | Boolean |
| | `size_class_type` | `all`, `qcew_establishment`, `jolts_establishment`, `bed_firm` |
| | `size_class_code` | Req 5, verbatim |
| Period | `ref_date` | the 12th of the reference month |
| | `period_code` | `M01`–`M12`, or `Q01`–`Q04` for quarterly measures |
| Value | `value` | Float64, nullable |
| | `unit` | `thousands`, `count`, `dollars`, `percent` |
| Construction | `provenance` | `published` for a relabel, `derived` for arithmetic |
| | `construction_id` | the construction used |
| | `n_inputs`, `n_suppressed` | Int32 |
| | `suppressed_members` | list of strings |
| | `establishment_completeness` | Float64, QCEW only: the share of the construction's input establishments that sit in disclosed cells |
| | `scope_deviation` | list of codes (Req 20) |
| | `not_derivable_reason` | null, or `input_suppressed`, `input_series_absent`, `national_cell_suppressed`, `equals_suppressed_cell` |
| Vintage | `knowledge_time`, `release_date` | as Req 11 |
| | `input_release_event_ids` | list |
| | `mapping_version`, `naics_vintage`, `ces_roster_release` | strings |
| | `change_kind` | `first_print`, `revised` (value changed), `metadata_only` (completeness, scope deviation or `construction_id` changed, same value), `not_derivable` (value → null with reason), `derivable` (null → value), `deleted` |
| | `prev_value` | as Req 11 |

**Key:** (`source`, `geographic_type`, `geographic_code`, `industry_type`, `industry_code`,
`measure`, `seasonally_adjusted`, `size_class_type`, `size_class_code`, `ref_date`, `period_code`,
`knowledge_time`).
- `industry_type` is part of the key, so supersectors that are single sectors emit both a
  `supersector` row and a `sector` row with the same code (Req 19).
- The N6 `prev_value` check applies to `revised` rows.

**Write-time validation (block).** Every key and tag column is non-null and inside its closed
vocabulary, and every code column is a string that keeps its leading zeros. This makes the
downstream null-`geographic_type` defect impossible at the producer.

**Downstream contract** (Rollout note → Owner decisions, F2). `scope_deviation`,
`suppressed_members` and `not_derivable_reason` are consumed by a downstream imputation of
suppressed QCEW state `5/1133` cells that lives outside this repo (Out of scope). Their names, types
and code vocabularies are kept stable for that consumer. Req 21's adjustment-terms rule states how a
term dropped because its cell is undisclosed appears in them. Imputed values never enter either layer
(Core principle).

**Date rules** (A13). Monthly measures sit on the 12th of their month. QCEW's `month1`–`month3`
employment unpivots to three monthly rows. Quarterly measures (QCEW establishments and wages, BED
flows) sit on the 12th of the quarter's third month with a `Qnn` period code.

**Unit rules** (A14; SR). Every input is rescaled **before** it enters a construction:

| Source | Employment-type levels and flows | Establishment counts |
|---|---|---|
| QCEW | persons ÷ 1000 → `thousands` | as published → `count` |
| CES | already `thousands` | — |
| JOLTS | already `thousands` | — |
| BED national `000000`, `100xxx`, `200xxx` | already `thousands` (series titles: "rounded to the nearest thousands") | published in thousands → ×1000 → `count` |
| BED national `300xxx` | persons ÷ 1000 → `thousands` | raw counts → `count` |
| BED state (all codes) | persons ÷ 1000 → `thousands` | raw counts → `count` |

Also: wages are `dollars` and rates are `percent`. The ÷ 1000 is applied without rounding.

(rejected) The `nfp-lookups` `VINTAGE_STORE_SCHEMA` vocabulary. It collides (`55` is both sector
and supersector; `42` differs across tables), its government ownership and 07/90–93 nodes are
reserved but unimplemented, its region/division vocabulary is unused and places Puerto Rico in
division 05, its size schemes are QCEW-only, and it is a plain dtype dict with no key, nullability
or validator (W-prior §1c).

**CES-coded QCEW is covered employment in CES structure, not a CES benchmark equivalent.** It omits
noncovered employment that CES adds at benchmark. Consumers must not read it as CES.

**Req 19 — CES industry partition** (Q-B; A7; ce.industry).

**Node set.** The nodes are taken from the `ce.industry` roster pinned by the mapping version
(Req 25):

| `industry_type` | Nodes |
|---|---|
| `total` | `00000000` total nonfarm |
| `total_private` | `05000000` |
| `domain` | `06000000` goods-producing, `07000000` service-providing, `08000000` private service-providing |
| `supersector` | `10000000`, `20000000`, `30000000`, `40000000`, `50000000`, `55000000`, `60000000`, `65000000`, `70000000`, `80000000`, `90000000` |
| `sector` | `10113300` logging, `10210000` mining, `20000000` construction, `31000000` durable goods, `32000000` nondurable goods, `41420000` wholesale, `42000000` retail, `43000000` transportation and warehousing, `44220000` utilities, `50000000` information, `55520000` finance and insurance, `55530000` real estate, `60540000`, `60550000`, `60560000`, `65610000`, `65620000`, `70710000`, `70720000`, `80000000` other services, `90910000` federal, `90920000` state government, `90930000` local government |
| `unclassified` | `99000000` — QCEW and BED national only (Req 20) |

- (chosen) The 23 sector rows are a partition of **CES** total nonfarm: 20 private and 3
  government. For sources that publish unclassified inside their totals (QCEW, BED national), the
  partition is the 23 sectors plus `99000000`.
- (rejected) Taking `display_level = 3` nodes only. That is not a partition: logging sits at
  display level 5, and construction, information and other services have no level-3 child.
- `part` nodes (for example `20238001`) and anything below sector are excluded.
- A node absent from the pinned roster is not emitted.

**Identities** (warn). `[s]` marks a supersector row where the same code also has a sector row;
`[u]` terms appear only where that source emits `99000000`.

- `00000000 = 05000000 + 90000000`
- `05000000 = 06000000 + 08000000`
- `07000000 = 08000000 + 90000000`
- `06000000 = 10000000 + 20000000[s] + 30000000`
- `08000000 = 40000000 + 50000000[s] + 55000000 + 60000000 + 65000000 + 70000000 + 80000000[s] + 99000000[u]`
- `10000000 = 10113300 + 10210000`
- `30000000 = 31000000 + 32000000`
- `40000000 = 41420000 + 42000000 + 43000000 + 44220000`
- `55000000 = 55520000 + 55530000`
- `60000000 = 60540000 + 60550000 + 60560000`
- `65000000 = 65610000 + 65620000`
- `70000000 = 70710000 + 70720000`
- `90000000 = 90910000 + 90920000 + 90930000`
- `20000000[supersector] = 20000000[sector]`; the same holds for `50000000` and `80000000`.

**Tolerance** (SR):
1. Expand both sides to their native construction inputs.
2. Cancel inputs that appear on both sides.
3. Tolerance = Σ 0.5 × *u*, in thousands, over the remaining inputs.

*u* is each input's published rounding unit, inferred per series from the captured values:

| Input | *u* |
|---|---|
| integer-thousand series (JOLTS, BED national `000000`/`100xxx`/`200xxx`, CES aggregates) | 1 |
| one-decimal CES series | 0.1 |
| QCEW, and BED persons/count series | 0 |

The tolerance is exact (0) when no rounded inputs remain. An identity with any null term is skipped,
not failed.

**Req 20 — CES scope rules** (A4, A5; W-prior §3, §4.2, §4.10; W-naics; SR).

**What CES excludes and how QCEW constructions adjust for it.** CES nonfarm excludes NAICS 11
except logging `1133`, and excludes private households `814`. `ce.industry` has no NAICS 11 or 814
node. QCEW constructions therefore adjust:
- **Subtract NAICS 11 and add back 1133** where the node's QCEW base contains NAICS 11: `00`, `05`,
  `06`, `10`.
- **Subtract 814** where the base contains NAICS 81: `00`, `05`, `07`, `08`, `80`.

Req 21 lists each case.

**Government** is by ownership, whatever the NAICS code. For QCEW that is `own_code` 1/2/3; for
JOLTS, `900000` and `910000`. BED has no government.

**Unclassified employment stays inside the totals, as the source publishes it.** It is also emitted
as its own residual row, `industry_type = unclassified`, `industry_code = 99000000`, so the `08`
identity closes. The `99` supersector prefix is unused in `ce.industry`.
- **QCEW:** `1029` / `99`.
- **BED national:** `200000` includes unclassified establishments, which BED does not publish
  separately. SR checked this against local `bd` data: goods-producing closes exactly against its
  three components in every period, while service-providing exceeds its ten sectors by +9k to
  +125k (NSA). V7 is discharged.
- **BED state:** there is no residual row, because state service-providing is unpublished.

(chosen; confirmed by owner 2026-09-13, #2) This residual row extends the owner's industry
vocabulary by one value.

**Scope deviations.** (chosen; confirmed by owner 2026-09-13, #3) Where the only available
construction departs from CES scope by a known component, the row is emitted with a
`scope_deviation` code rather than dropped. (rejected) Marking such cells not derivable. The
closed code list:
- `excludes_logging_1133`
- `includes_private_households_814`
- `includes_agriculture` — NAICS 11 other than logging included
- `includes_forestry_1131_1132`
- `excludes_naics_521`

Req 21 enumerates where each arises. A code outside this list is a block.

**Req 21 — Per-source constructions** (A3, A6, A7, A9; W-add; W-prior §1–§4; W-size; SR).

> **Amended by `specs/bls-stats-merge.md` P7 (2026-09-22): P7 — `construction = relabel`. The M5 row is normative.**

**How a construction is chosen.**
- Each node has alternatives in preference order. The first whose inputs are all **available and
  disclosed** wins, and its `construction_id` is recorded.
- Inputs are always **native cells**, never other CES-coded cells. That keeps completeness
  accounting exact.
- Preference: a relabel of a scope-identical published cell; then the shallowest published cells
  (fewest inputs); then sums before differences at equal depth.
  - (chosen; confirmed by owner 2026-09-13, #10, refining A3's published → sum → difference order
    per W-prior §4.1) Shallowest cells first, because deep cells suppress far more often.

**What counts as an available input** (QCEW; SR; W-add Q2b; W-size).
- From reference year 2004, a missing row at an in-scope aggregation level is a **true zero**, as
  long as the same area and ownership's total row (industry `10`) is present in that release. An
  establishment with any employment always produces a row, `N` or disclosed. It counts toward
  `n_inputs` and not toward `n_suppressed`.
  - (chosen; confirmed by owner 2026-09-13, #6) For example, DC and Delaware have no private `1133`
    row in 2024 Q4, and their logging is zero.
- An `N` row is undisclosed.
- (chosen; owner, 2026-09-21, F10) From reference year 2004, a `-` row is a **true zero**, like a
  missing row. BLS describes the dash as a placeholder for a cell that does not exist in that
  quarter but may in another quarter of the same year (V4). It counts toward `n_inputs` and not
  toward `n_suppressed`.
  - The zero is provisional. BLS says a `-` cell has no reviewed data yet, and it expects a later
    review to bring in non-negative employment (by phone, 2026-09-18). A later vintage that fills
    the cell arrives as an ordinary revision (Req 11).

**When no alternative qualifies.**
- If some alternative has every input **present** but not all disclosed, write a row with null
  value. It carries the first such alternative's `construction_id`, `n_inputs`, `n_suppressed` and
  `suppressed_members`, with `not_derivable_reason = input_suppressed`.
- If no alternative has every input present, emit nothing. The construction table records that
  node as unavailable at that geography, size depth and period.
- A suppressed national relabel is written null with `national_cell_suppressed`.

**Construction switches.** Within one `mapping_version`, a later release can make a different
alternative qualify, for example when an input becomes disclosed. Where that changes the value,
append a `revised` row at that release's `knowledge_time`, carrying the new `construction_id`. A
`mapping_version` change is a rebuild (Req 23), not an append.

**Hard limits (block):**
- no differencing across geographies (national minus states, or region minus divisions);
- no SA/NSA mixing;
- no summing or differencing of rates;
- no `N` input treated as zero (a `-` input from 2004 is a true zero; see above);
- no construction whose value is by definition equal to a same-geography, same-release cell BLS
  published as `N` (`equals_suppressed_cell`). The construction tables are authored so that no
  alternative is definitionally equal to a cell other than its relabel source. This is why
  `90000000` has no `0/10 − 5/10` alternative: that equals the ownership-8 total, which BLS
  suppresses for some states.

**QCEW** (NSA only).
- **Measures:**
  - `employment`: `month1`–`month3_emplvl`;
  - `establishments`: `qtrly_estabs`;
  - `total_wages`: `total_qtrly_wages`;
  - `avg_weekly_wage`: always recomputed as total wages ÷ mean(month1..3 employment) ÷ 13, from
    unrounded persons, rounded to whole dollars. Published AWW is never summed or averaged.
- **Location quotients and over-the-year percentages** stay native only (W-add QCEW Q3).
- **Establishment counts** from `N` rows are exact from 2004 (W-size), so `establishments` can stay
  derivable when employment is not.

**QCEW notation.** `o/X` means ownership `o`, industry `X`, at the agglvl matching the geography and
depth:
- national 10–16 (by size 21–26);
- state 50–56 (by size 61–64).

`5/1133` is 4-digit and `5/814` is 3-digit. Durable goods is the 3-digit set {321, 327, 331, 332,
333, 334, 335, 336, 337, 339}. Nondurable goods is {311, 312, 313, 314, 315, 316, 322, 323, 324, 325,
326}.

**Adjustment terms** (Req 20). Some nodes are a **base** expression plus **adjustment terms**:
`+5/1133` (logging), `−5/11` (agriculture), `−5/814` (private households).
- Base inputs must be available and disclosed.
- When an adjustment term's cell is unavailable at that depth, or undisclosed, the term is dropped
  and its deviation is recorded:

  | Term dropped | `scope_deviation` recorded |
  |---|---|
  | `+5/1133` | `excludes_logging_1133` |
  | `−5/814` | `includes_private_households_814` |
  | `−5/11` | `includes_agriculture`; `+5/1133` is dropped with it, since logging sits inside 11 |

- (chosen; confirmed by owner 2026-09-21, #14) A term dropped because its cell is undisclosed lists
  that cell in `suppressed_members` and is not counted in `n_suppressed`. The row's value is not
  nulled; the deviation is carried by `scope_deviation`. A term dropped because its cell is
  unavailable at that depth is listed in neither. This is the downstream contract of Req 18.

- (open — resolved by verification, not argument) How often state `5/1133` at agglvl 56 is
  disclosed. It decides how often state headline rows carry `excludes_logging_1133`. In 2024 Q4 it
  was `N` for 11 states and absent (zero) for 3. Discharged by V6.

| Node | Base alternatives · adjustment terms |
|---|---|
| `00000000` | `0/10` · `−5/11 +5/1133 −5/814` |
| `05000000` | `5/10` · `−5/11 +5/1133 −5/814` |
| `06000000` | `5/101` · `−5/11 +5/1133` |
| `07000000` | `0/10 − 5/101` · `−5/814` |
| `08000000` | `5/102` · `−5/814` |
| `10000000` | `5/21` · `+5/1133`; else `5/1011` · `−5/11 +5/1133` |
| `10113300` | `5/1133` |
| `10210000` | `5/21` |
| `20000000` (both types) | `5/1012`; else `5/23` |
| `30000000` | `5/1013` |
| `31000000` | Σ durable goods; else `5/1013 − Σ nondurable goods` |
| `32000000` | Σ nondurable goods; else `5/1013 − Σ durable goods` |
| `40000000` | `5/1021` |
| `41420000` · `42000000` · `43000000` · `44220000` | `5/42` · `5/44-45` · `5/48-49` · `5/22` |
| `50000000` (both types) | `5/1022`; else `5/51` |
| `55000000` · `55520000` · `55530000` | `5/1023` · `5/52` · `5/53` |
| `60000000` · `60540000` · `60550000` · `60560000` | `5/1024` · `5/54` · `5/55` · `5/56` |
| `65000000` · `65610000` · `65620000` | `5/1025` · `5/61` · `5/62` |
| `70000000` · `70710000` · `70720000` | `5/1026` · `5/71` · `5/72` |
| `80000000` supersector | `5/1027` · `−5/814` |
| `80000000` sector | `5/81` · `−5/814` |
| `90000000` | `1/10 + 2/10 + 3/10` |
| `90910000` · `90920000` · `90930000` | `1/10` · `2/10` · `3/10` |
| `99000000` | `5/1029`; else `5/99` |

**QCEW by size** (Q1 only; private nodes and `99000000` only; no 00, 07 or 90 nodes).
- **Same table.** It uses the same table over the size aggregation levels. Inputs not published at
  that depth are unavailable.
- **State × size.** State agglvl 61–64 have no 3-digit or 4-digit cells, so `10113300`, `31000000`
  and `32000000` are not emitted. `05`, `06`, `08`, `10` and `80` resolve with their adjustment
  terms dropped.
- **National by size.** In 2024 Q1, `1133`@26 was disclosed for sizes 1–5, `N` for 6–7 and absent
  for 8–9. `814`@25 was disclosed for 1–5, `N` for 6 and 9 and absent for 7–8 (SR).
- **2025 Q1 file.** It shows 44.3% (agglvl 23) and 53.9% (agglvl 24) national suppression, against
  0% in 2024 and 2026 (W-size). BLS attributes it to the disclosure review at finalization, and it
  is final (Req 5; V14). Its cells resolve to nulls or dropped terms by the same rules, and so will
  the cells of each later finalized Q1 file.

**JOLTS** (SA and NSA).
- **Measures:** levels in thousands — `job_openings` (JO), `hires` (HI), `quits` (QU),
  `layoffs_discharges` (LD), `other_separations` (OS), `total_separations` (TS). Their `_rate` twins
  (ratelevel `R`, percent) appear on relabel rows only.
- **Kept native only:** R1, R2 and UO.
- **Relabels** (`provenance = published`):

  | JOLTS code | CES node |
  |---|---|
  | `000000` | `00000000` |
  | `100000` | `05000000` |
  | `110099` | `10000000` |
  | `230000` | `20000000` (both types) |
  | `300000` | `30000000` |
  | `320000` | `31000000` |
  | `340000` | `32000000` |
  | `400000` | `40000000` |
  | `420000` | `41420000` |
  | `440000` | `42000000` |
  | `510000` | `50000000` (both types) |
  | `510099` | `55000000` |
  | `520000` | `55520000` |
  | `530000` | `55530000` |
  | `540099` | `60000000` |
  | `600000` | `65000000` |
  | `610000` | `65610000` |
  | `620000` | `65620000` |
  | `700000` | `70000000` |
  | `710000` | `70710000` |
  | `720000` | `70720000` |
  | `810000` | `80000000` (both types) |
  | `900000` | `90000000` |
  | `910000` | `90910000` |

- **Derived, levels only** (A6; alternatives in preference order):
  - `06000000`: `110099 + 230000 + 300000`
  - `07000000`: `000000 − 110099 − 230000 − 300000`; else `400000 + 510000 + 510099 + 540099 +
    600000 + 700000 + 810000 + 900000`
  - `08000000`: `100000 − 110099 − 230000 − 300000`; else `400000 + 510000 + 510099 + 540099 +
    600000 + 700000 + 810000`
- **Unavailable, not emitted:** `10113300`, `10210000`, `43000000`, `44220000`, `60540000`,
  `60550000`, `60560000`, `90920000`, `90930000`. Composites `480099`, `920000`, `923000` and
  `929000` stay native only (Req 4).
- **Geography:** regions and states are total nonfarm only (`00000000`). National size classes
  `01`–`06` apply at `05000000`.

**BED** (levels NSA for derived rows; SA also on relabels).
- **Measures:** `<dataclass>_<element>`. Data classes: `gross_job_gains`, `expansions`,
  `openings`, `gross_job_losses`, `contractions`, `closings`, `births`, `deaths`. Elements:
  `employment` or `establishments`. `_rate` twins appear on relabels only.
- **Nulls:** a `-` value is null. Deaths run three quarters behind the gross flows, and births are
  `-` for the first three quarters of history (W-add BED).
- **Births and deaths availability.** The national `300xxx` tier publishes data classes 01–06 only.
  Births and deaths therefore exist only on nodes built solely from `000000`/`100xxx`/`200xxx`
  cells. National level-2 codes do carry them.
- **Scope:** BED total private includes agriculture and unclassified establishments and excludes
  private households.
- **State series:** BED publishes state series only for `000000`, `100020`, `100030`, `200010`,
  `200020`, `200030` and `200050`–`200100`, and many states lack some of these (W-add BED
  VERIFY; SR).

| CES node | National | State |
|---|---|---|
| `05000000` | `000000 − 300111 − 300112 − 300114 − 300115` [`includes_forestry_1131_1132`] | `000000` [`includes_agriculture`] |
| `06000000` | `100000 −` the same four [`includes_forestry_1131_1132`] | unavailable |
| `08000000` | `200000` | unavailable |
| `99000000` | `200000 − Σ(200010 … 200100)` (NSA) | unavailable |
| `10000000` | `300113 + 300211 + 300212 + 300213` [`includes_forestry_1131_1132`] | unavailable |
| `10210000` | `300211 + 300212 + 300213` | unavailable |
| `20000000` (both types) · `30000000` | `100020` · `100030` | `100020` · `100030` |
| `31000000` / `32000000` | Σ durable / Σ nondurable goods (`300`-prefixed) | unavailable |
| `40000000` | `200010 + 200020 + 200030 + 200040` | unavailable (`200040` not published by state) |
| `41420000` · `42000000` · `43000000` | `200010` · `200020` · `200030` | same codes |
| `44220000` | `200040` | unavailable |
| `50000000` (both) · `55000000` · `60000000` · `65000000` · `70000000` · `80000000` (both) | `200050` · `200060` · `200070` · `200080` · `200090` · `200100` | same codes |
| `55520000` | `300522 + 300523 + 300524 + 300525` [`excludes_naics_521`] | unavailable |
| `55530000` · `60540000` · `60550000` · `60560000` | `300531+300532+300533` · `300541` · `300551` · `300561+300562` | unavailable |
| `65610000` · `65620000` · `70710000` · `70720000` | `300611` · `300621+…+300624` · `300711+300712+300713` · `300721+300722` | unavailable |
| `10113300`, `00000000`, `07000000`, `90000000`–`90930000` | unavailable | unavailable |

- **Firm size:** national `000000` × sizes `01`–`09` relabels to `05000000` with
  `size_class_type = bed_firm` [`includes_agriculture`].

**CES national** (SA and NSA). `employment`, datatype `01` all employees, is relabelled one-to-one
for every partition node (`provenance = published`). Other datatypes stay native.

**Req 22 — Derived geography** (Q1(b); W-add; T72; A18).

**How derivation works.**
- Divisions and regions are sums of **CES-coded state rows** for the 50 states plus DC, using the
  vendored Census membership (Req 25). Territories never enter.
- National rows are always the published national cell, never a sum.
- Each derived cell records `n_inputs`, `n_suppressed`, `suppressed_members`, and, for QCEW,
  `establishment_completeness`.
- A member with a null value makes the derived value null (`input_suppressed`), and its
  `establishments` value is still derived exactly.
- A member *series* absent for the period (no CES-coded state row) makes the cell not derivable
  (`input_series_absent`), which is a different case from a null member *value*.
- Scope deviations propagate as the union of the members' deviations.

**Per-source eligibility:**

| Source | Derive | Measures | Seasonality | Notes |
|---|---|---|---|---|
| QCEW | divisions and regions | `employment`, `establishments`, `total_wages`; `avg_weekly_wage` recomputed from derived levels | NSA | Size: Q1 only, from state agglvl 61–64 rows. Derivability is evaluated per period from disclosure codes. In the 2025–2026 files observed, ownership 2 and 3 state totals were `N` for DC, SD and WY, so their `90920000`, `90930000` and `90000000` rows, and those rows for the divisions and regions containing them, were not derivable. |
| JOLTS | divisions only; regions are published | levels `job_openings`, `hires`, `quits`, `layoffs_discharges`, `total_separations` | NSA and SA (BLS rakes states to regions in both) | Total nonfarm only. No `other_separations` (not published for states); no rates. State inputs come from the annual state release, so derived divisions end up to about 12 months before national and regional series (currently 2025M12 against 2026M07; A18, Req 13). |
| BED | divisions and regions | data classes `gross_job_gains` … `closings` (01–06), both elements | NSA only (SA is not additive) | Nodes with state rows only (Req 21); every member series must exist for the period. No births or deaths (residuals up to about 3.8k exceed rounding). No DC series exists before 2000 Q1, which is before the CES-coded BED start (Req 24). |
| CES | none | — | — | national only |

**Reconciliation findings** (warn; W-add, verifier-corrected):
- **QCEW** — the sum of the nine derived divisions against the published national cell.
  - Compared in integer persons (and establishment counts) before scaling.
  - Runs only where every division has `n_suppressed = 0`, and the members' and national cell's
    `scope_deviation` sets are equal.
  - Skipped, with no finding, when the national cell is `N`.
  - Must be exact; establishments match exactly from 2004 regardless of suppression.
- **JOLTS** — the sum of a region's derived divisions minus the published region stays within
  ±0.5 × (n_states + 1) thousand: Northeast ±5.0, Midwest ±6.5, South ±9.0, West ±7.0.
- **BED NSA** — the 51-state sum against national.
  - Runs only for periods and codes where all 51 member series exist, which in practice means total
    private and a few sectors.
  - Compared in persons and establishment counts, after rescaling national values of both elements
    from thousands.
  - Stays within ±500 per component and ±1,000 for gross job gains and losses. These bounds are
    verified for total private, 2000 Q1–2025 Q4 only.

Rejected alternatives:
- (rejected) Deriving JOLTS regions: they duplicate published series that differ by up to ±4
  thousand.
- (rejected) Deriving rates from implied denominators: they carry false precision.
- (rejected) Building divisions from county rows: county-built divisions drop the statewide `XX999`
  rows (3.6% of U.S. employment) and county-level complementary suppression.

**Req 23 — CES-coded vintage semantics** (Q1(b); I P7, §10.1; invariants 5, 10; W-add Q5; SR).

> **Amended by `specs/bls-stats-merge.md` P3, P5, P6, P7 (2026-09-22): P3 — `strict` on `ces_as_of`; `ces_log`; P5 — write rule; the carrying event's `knowledge_time`; P6 — rows of every provenance feed the layer; P7 — `relabel` and `derived`. The M5 row is normative.**

**When derivation runs.**
- **Incremental derivation** runs per committed release event of the source program. When that
  event is the newest committed event for its program, it reads native `current_state`.
- **Replay** is used otherwise, and always by `ces derive --rebuild`. Derivation replays
  `store/observation` release event by release event, through the Req 14 argmax at each event's
  `knowledge_time`. An out-of-order event (for example a reparse of an older vintage) re-derives
  forward from that event.

**Input rules.**
- Only `observed` and `seed` native rows feed the CES-coded layer. Reconstructed rows never do,
  so no CES-coded row carries a `knowledge_time` before the source program's `T₀`.
- A cell's `knowledge_time` is the latest `knowledge_time` among its inputs.
- **Block:** no input may carry a `knowledge_time` later than the cell's.
- All inputs of one cell come from one source program, so a QCEW release re-derives only
  `source = qcew` cells (invariant 10).
- The target CES roster is fixed by `mapping_version`, not by the latest CES release (Req 25). A
  CES roster change therefore never alters QCEW, JOLTS or BED output outside a rebuild.
- Writes follow change-log semantics with the Req 18 `change_kind` vocabulary. A row is written
  only when the value, completeness, `scope_deviation` or `construction_id` changes.

**Reads.**
- `ces_as_of(D, filters)` returns the latest row per key with `knowledge_time ≤ D`, including both
  `published` and `derived` rows.
  - (chosen; confirmed by owner 2026-09-13, #5) Derived rows are included by default: the CES-coded
    layer is a derived product, and excluding them would make the default read nearly empty.
  - (rejected) Q1(b)'s literal "excluded from strict as-of reads" applied to this table. It is
    honored where it was aimed: strict native reads (Req 14) never see CES-coded rows, which live
    in separate tables.

**Rebuilds.** A `mapping_version` change triggers a rebuild.
- The rebuild **replaces** the rows of each affected `source` with a replace-where on `source`.
- It is exempt from the append-only rule and the N6 check.
- It preserves input-derived `knowledge_time` values.
- It records the prior Delta table version in the new build's metadata, so the prior build stays
  reachable through table history.

*Amended 2026-09-25 by merge stage S2.2b (plan 29), answering Stage 5's `store maintain` vacuum
question (owner):* `store maintain` compacts and never vacuums, so no build's files are removed.
delta-rs also expires a table's log at each checkpoint, by default every 100 commits for entries
older than 30 days, after which an older version no longer loads. Each `ces/` table is therefore
created with `delta.enableExpiredLogCleanup = false`, and the prior build stays reachable for as
long as the table lives.

- The cut-over (`store cutover`; Rollout note → Cut-over from local to S3) also rebuilds `ces/`
  into an empty S3 table after re-parsing `store/`. It records no prior version, and builds made on
  the interim local store are not carried.
- A rebuild is not a BLS vintage and never creates one.

**Req 24 — NAICS vintage handling and CES-coded start dates** (A8; Q-B; Q-C(a); W-naics; SR).

> **Amended by `specs/bls-stats-merge.md` P6 (2026-09-22): P6 — CES NAICS-adoption table; `naics_vintage` labels 2002 and 2007. The M5 row is normative.**

**Which NAICS vintage applies.** `naics_vintage` comes from an explicit lookup:

| Program | Keyed on | Rule |
|---|---|---|
| QCEW | reference period | reference years 2011–2016 → 2012; 2017–2021 → 2017; 2022 onward → 2022. The vintage applies from Q1 of the year; NAICS 2012 began with 2011 data. |
| BED | reference period | follows QCEW by reference quarter (2022 from 2022 Q1) |
| CES | release | NAICS 2022 for every release from 2023-02-03, back to each series' start |
| JOLTS | reference period | downloadable history is effectively single-vintage NAICS 2022 (switched with January 2023 data) |

**Why one construction table serves 2012, 2017 and 2022.**
- No NAICS 2012→2017 or 2017→2022 link crosses a CES sector (W-naics).
- The 3-digit inputs used here — QCEW manufacturing and `814`; BED `300113`, `300211`–`300213`,
  manufacturing, `300522`–`300525`, `300531`–`300533`, `300541`, `300551`, `300561`–`300562`,
  `300611`, `300621`–`300624`, `300711`–`300713`, `300721`–`300722` — lie outside the retail and
  information subsectors that 2022 rebuilt.

**Checks on the mapping build.**
- It asserts that every **NAICS-coded** input exists in its vintage's structure file: QCEW NAICS
  codes and BED `300xxx`. BED and JOLTS pseudo-codes are exempt.
- Bare-code joins across vintages are forbidden.
- The 2022 timing mismatch changes no construction here and is recorded only: QCEW and BED coded
  2022 in NAICS 2022, while CES releases until 2023-02-03 were NAICS 2017.

**CES-coded start dates:**

| Source | Starts |
|---|---|
| QCEW | 2011 Q1 |
| BED | 2011 Q1, national and state |
| JOLTS | 2000M12 |
| CES | each series' start |

- (chosen; confirmed by owner 2026-09-13, #7) BED follows Q-C's 2011 start, because BED did not
  re-code its history and the 1992–2010 quarters are NAICS 2002/2007-coded.
- (rejected) A 1992 Q3 BED start, which needs NAICS 2002 and 2007 structures and concordances.
- (rejected, Q-C) A 1990 QCEW start, for the same reason.
- (rejected, Q-B) Subsector and industry-group CES nodes, and the allocation weights their pre-2022
  history would need.

Native ingest may hold earlier QCEW and BED periods; no CES-coded rows are emitted for them.

**Req 25 — Vendored reference data and mapping artifacts** (A15; W-add; W-naics).

> **Amended by `specs/bls-stats-merge.md` P2, P6 (2026-09-22): P2 — default release time-of-day file; P6 — CES NAICS-adoption table. The M5 row is normative.**

**What is vendored.** A `reference/` data package in the repo, with a `MANIFEST` recording each
file's upstream source URL, retrieval date and sha256:
- NAICS 2012, 2017 and 2022 structure files, plus the 2012→2017 and 2017→2022 concordances.
- The Census state table: 50 states plus DC, with region and division codes, and territories
  unassigned.

The files are authored from the classification-codes and geographic-codes reference datasets.
Runtime never reads a path outside the package.

*Amended 2026-09-24 by merge stage S2.1 (plan 27):* the package is `bls_stats.reference`.
- `MANIFEST.tsv` has the columns `file`, `sha256`, `source_url`, `retrieved` and
  `source_sha256`, and a file's `sha256` is its version. A file authored from several upstreams
  lists them space-separated, in the same order in `source_url` and `source_sha256`.
- The state table is `census_states.csv`, authored from Census's `state.txt` and `reg_div.txt`.
  `sources/` holds both verbatim, for an offline cross-check, and BLS's QCEW agglevel and size
  titles files, against which `tags/qcew_agglvl.csv` and `tags/qcew_size.csv` are checked.
- The code→tag tables (Req 4) are `tags/`. Each LABSTAT table cites the `download.bls.gov`
  mapping file it was built from, with that file vintage's `content_sha256`.
- The NAICS files arrive with the stages that read them (Reqs 21 and 24).

**Mapping artifacts.** Each `mapping_version` pins a set of versioned data files:
- the per-program code→tag tables (Req 4);
- the construction tables (Req 21);
- the node set (Req 19);
- the `ce.industry` file vintage it was built from.

`ces_roster_release` on every CES-coded row records that vintage. A roster change enters only
through a new `mapping_version` and a rebuild (Req 23).

**Reference artifact.** The QCEW "Schedule of News Releases and Full Data Availability" page is
captured through Req 8 like any other artifact, and parsed into the calendar (Req 10).

*Amended 2026-09-23 by merge stage S1.3b (plan 26), answering Stage 3's "which command parses
the QCEW full-data schedule page":* `calendar build` and `calendar refresh` both capture it and
parse it into `ledger/release_calendar` (Req 10), rebuilding the calendar from the archive;
`bls-stats seed` writes no calendar row (M8). Its dual-column tables (2017–2024) give each
release's news-release date and time and its `full_data_available_date`. Its single-column
tables (2012–2016, and 2025 on) are recorded as labeled — a release date and time, with no
full-data date — and V13 (stage S2.4) decides what each era's single date means.

*Amended 2026-09-27 by merge stage S2.4 (plan 31; owner, 2026-09-27), answering A5's "what each era's
single date means" (V13):* the 2012–2016 tables' single date is the news release's and the full
data's, published the same day until 2018-05-23; from 2025 the page's note says both are
published the same date, so the single date is the release's `scheduled_at` and its
`full_data_available_date` (Req 17's era rule). `calendar build` keeps recording them as labeled;
M8's seed path reads them this way.

### F. Operations

**Req 26 — CLI** (AB §13; T62).

> **Amended by `specs/bls-stats-merge.md` P2, P11 (2026-09-22): P2 — `reparse` row; `backfill`; P11 — `seed` added. The M5 row is normative.**

**Kept as built:** `calendar build|show`, `gaps`, `store info|maintain|query`, and `doctor`. Three
kept commands change behaviour:
- `backfill` now seeds from archived vintages. It commits each program's seed from the file
  vintages the first daily cycle archived, binds them to the seed event and marks them `parsed`
  (Reqs 8, 14).
- `ingest` now runs capture → parse → diff → commit → CES derivation for each event (Reqs 8, 11,
  23). For a QCEW release event, it also fetches the revisions CSV and runs the Req 17
  reconciliation.
- `calendar refresh` now also re-reads `bls.ics` (Req 10).

**Added:**

| Command | Owning Req | Purpose |
|---|---|---|
| `sweep` | 9, 15 | The daily HEAD baseline and armed errata windows. New file vintages found in the same run go through the `ingest` pipeline. |
| `reparse (--file-vintage ID \| --program P --pending \| --program P --failed)` | 8, 11 | re-parse archived vintages; a vintage whose `release_event_id` is already set binds to that event and creates no new one, and one with a null `release_event_id` is classified and gets a new release event (Req 8). |
| `errata refresh` | 15 | parse the errata table |
| `findings list [--program P] [--state S]` | 15 | list findings |
| `findings ack ID --reason TEXT` | 15 | acknowledge a finding |
| `ces derive [--source S] [--rebuild]` | 21–23 | run or rebuild CES derivation |
| `ces query --source S [filters] [--as-of D]` | 18, 23 | read the CES-coded layer |
| `store cutover --to URI` | 7a | the one-time move from the interim local store to the AWS S3 bucket (Rollout note → Cut-over from local to S3): checks the target, drains local `pending` vintages, copies the archive and ledger, rebuilds `store/` and `ces/` on the target, runs the V19 comparison and writes a cut-over report. Exits non-zero on any failure, and changes the local store only by the drain. |

**Removed:** `metadata` (Req 2).

**Exit codes and exclusions.**
- Exit codes keep AB §12.7 semantics, and a block finding counts as a failed event.
- (rejected, T62) I §15's command groups and its 10/20/30 exit codes.

*Amended 2026-09-23 by merge stage S1.3 (plan 25), answering Stage 3's exit code for `sweep`:*
`sweep` takes no options, `--dry-run` included. It exits `0` when no artifact's check ends in
`error` (`absent` is not an error), `1` when some but not all do, and `2` when all do or it
cannot start. Until stage S1.3b the daily cycle is `sweep` alone; `calendar refresh` and
`ingest` join it at S1.3b, and `errata refresh` at S6.1.

*Amended 2026-09-23 by merge stage S1.3b (plan 26), answering Stage 3's `--dry-run` under
archive-before-parse:*
- `ingest [--program P]` runs Req 9's trigger and captures through the archive. Until stage S2.2
  it parses nothing, and it takes no `--dry-run`: at this stage a dry run would differ from a
  real run only by the ingest ledger's rows. It exits `0` when no release failed, deferrals and a
  run with nothing new included; `1` when some did; and `2` when every release it tried to
  capture failed, every feed failed, or it cannot start.
- `calendar build` and `calendar refresh` capture their sources and rebuild
  `ledger/release_calendar` (Req 10). Each exits `0` when every source was captured and the
  latest vintage of each parsed; `1` when a check failed or a source's latest vintage did not
  parse; and `2` when every check failed or it cannot start. `calendar show --program P` prints
  the resolved calendar.
- The daily cycle is `calendar refresh`, `ingest`, `sweep`, each run whatever the one before
  exited; `errata refresh` joins at stage S6.1.

*Amended 2026-09-24 by merge stage S2.1 (plan 27):*
- `findings list [--program P] [--state S]` prints a header, then one tab-separated line per
  finding, oldest first, or `no findings`. It only reads. It exits `0`, or `2` on an unknown
  program or state.
- `findings ack ID --reason TEXT` exits `0` when it acknowledged the finding, `1` when the root
  holds no such finding, and `2` when the id is not 64 lowercase hex digits or the reason is
  empty. It writes nothing unless it exits `0`. It writes `ledger/finding`, so against the real
  root it runs from the runner, outside the daily cycle (Req 7a's single writer).

*Amended 2026-09-25 by merge stage S2.2b (plan 29):*
- `backfill [--program P]` seeds each named program, all four by default, and prints `already
  seeded` for one whose `seed` event exists with every seed vintage `parsed` or `skipped`. A
  `failed` seed vintage is reported and not retried, whether or not the same run also finishes a
  `pending` member an interrupted earlier run left behind; `reparse --program P --failed`
  retries it. It takes no range and no `--dry-run`, and requires a capture root. It exits `0`
  when every named program is seeded, `1` when a seed vintage failed or a program is halted, and
  `2` when it cannot start.
- `reparse` exits `0` when every selected vintage ends `parsed` or `skipped`, `1` when some fail
  or are held behind a failed vintage of their artifact, and `2` when all fail, the program is
  halted or has no `seed` event, or it cannot start. It refuses a `_calendar` vintage.
- `ingest` and `sweep` parse every pending vintage of each seeded program after capturing; a
  failed, held or halted outcome, or a program whose parse could not run, makes their exit code
  at least `1`. `ingest`'s release statuses gain `skipped` (Req 9). `calendar build|refresh` mark
  each `_calendar` vintage `parsed` or `failed`.
- Added: `findings resolve ID --reason TEXT` (Req 15) moves a finding to `resolved`. It exits `0`
  when it did, `1` when the root holds no such finding or refuses the change, and `2` when the
  id is malformed or the reason empty, writing nothing unless it exits `0`. `findings ack` exits
  `1` also on a refused change. Both are real-root writers, run from the runner outside the
  cycle.
- `gaps [--program P] [--strict] [--as-of-date D]` audits the calendar's releases after each
  program's `T₀` against `ledger/release_event`: an expected release is covered by an event with
  its `scheduled_at`, and an uncovered one prints with its ingest-ledger status. It exits `1` on
  an uncovered release whose status is `captured` or none, on any under `--strict`, or with no
  calendar, and `2` when it cannot start.
- `store info` and `store query` read the native tables and `native.reads`. `store maintain`
  compacts every table of the layout and vacuums none, and exits `1` when a table fails.
- **Schedule.** `store maintain` runs weekly inside the daily agent's loop, after `sweep` on
  Sundays, so it never runs beside a cycle (Req 7a). Stage S2.2c installs it with the runner's
  move.

**Schedule.** The cadence is documented in the CLI doc page; the scheduler that invokes it is out of
repo.
- daily, in order: `calendar refresh`, `ingest`, `sweep`, `errata refresh`;
- weekly: `store maintain`.

**Where the cycle runs.** Until the cut-over, a local scheduler on the owner's workstation runs it
against the interim local store (Req 7a). At the cut-over it moves to an AWS host that writes to the
bucket (Rollout note → Cut-over from local to S3).
- A single scheduled process is still assumed, and it holds across the cut-over: the local process
  is stopped before anything is copied.
- Days the workstation is asleep or offline are only partly covered. If a file's validators
  changed, the next `sweep` hashes the full file, so a file replaced once inside the gap still
  yields its new vintage. A file replaced twice inside the gap loses its middle vintage, and a
  replacement that leaves validators unchanged is caught only by a later due-date or armed-window
  unconditional GET (Req 9). This is an accepted interim risk.
  - A release first observed after such a gap resolves to `knowledge_time = first_observed_at` with
    `late_artifact` (Req 10), later than its scheduled time but never earlier.
- (rejected, T63) The two-lease and tick-loop scheduler.

**Req 27 — Retained cross-cutting behavior** (AB §2, §14.1, §14.2, §14.5). These are unchanged:
- Python ≥ 3.12; `uv` + `hatchling`; `polars` only; `httpx`; `typer`.
- The descriptive User-Agent carrying `BLS_CONTACT_EMAIL`.
- 4xx fails fast; 5xx retries with backoff.
- Streaming downloads.
- A dotenv file loaded explicitly.
- Injected clocks and sleeps.
- Structured WARNING-or-above logging for every skipped or failed sub-unit.

> **Amended by `specs/bls-stats-merge.md` P10, P12 (2026-09-22): P10 — dotenv item — the repository-root `.env`, loaded once by each CLI entry callback; `AWS_ENDPOINT_URL` retired; AB §14.2's defaults resolve under `NFP_BASE_DIR`; `FRED_API_KEY` joins the configuration table; P12 — transport. The M5 row is normative.**

**Req 28 — Testing** (I §18; AB §17.2; R §9.6). The default run is offline and fast, with the AB
marker vocabulary (`network`, `slow`, `real_store`). Each test below is tagged with its owning
requirement.

> **Amended by `specs/bls-stats-merge.md` P3, P6, P11 (2026-09-22): P3 — strict trap; as-of property per mode; P6 — the reconstructed-rows test replaced; P11 — markers and test location per M13; the S3 double tests run unmarked. The M5 row is normative.**

**Removal and parsing**
- **(Req 2)** No test, fixture, doc page or registry entry for a dropped program remains; see V18.
- **(Req 6)** Every `bd.series` fixture ID parses at width 28 with the corrected field names.

**Capture, release events and seed**
- **(Req 7)** `doctor` against a local store warns, naming the interim state, and skips the
  conditional-put, versioning and Object Lock checks. Against an S3 test double, a failed
  conditional-put probe is a hard fail.
- **(Req 7a)** `store cutover` from a local store to an S3 test double copies every blob with its
  hash checked, copies the ledger tables row-for-row, and rebuilds `store/` and `ces/` equal by
  value (V19). An injected mismatch exits non-zero, is written to the cut-over report, and leaves
  the local store unchanged.
- **(Reqs 8, 10, 15)** QCEW replacement golden test (I §18.2.1; T64). Fixture:
  - a store with `T₀` before 2025-12-19;
  - a calendar `scheduled_at` for the 2025-12-19 release;
  - both files captured as `observed` with injected `first_observed_at`;
  - an `errata_row` (Program QCEW, Product Type Database) dated within ±14 days of 2026-01-07.

  Assertions:
  - two file vintages and two release events, the second with `correction` in `secondary_kinds`;
  - `as_of(2025-12-20)` returns the **defective** values.

  A paired case without the errata row yields `unexplained_mutation`.
- **(Req 10)** Fixture artifacts observed inside, before and after tolerance resolve to
  `scheduled_at`; to `scheduled_at` with `early_artifact`; and to `first_observed_at` with
  `late_artifact`.
- **(Req 10)** No release time is a code constant.
- **(Req 14)** As-of property: for random D, `as_of` returns exactly the row with the maximum
  `knowledge_time ≤ D`, computed independently.
- **(Req 14)** Strict trap: `as_of(T₀ + ε, strict=True)` returns the full seed row count
  (I §18.1).
- **(Req 13)** Delta-rule duality property.
- **(Req 15)** Temporal-order property (invariant 1) over native and CES-coded rows.

*Amended 2026-09-24 by merge stage S2.2 (plan 28):* the as-of property and the strict trap run
as P3 words them, over a fixture store holding observed and seed rows and archive rows of both
qualities; their `D`s come from a seeded generator. A crash-replay test shows that a commit whose
append is recorded converges on its next run without a second append.

**CES-coded layer**
- **(Req 18)** A null `geographic_type` is rejected at write.
- **(Req 18)** `unique(key)` holds on the CES-coded layer fed two releases of one quarter.
- **(Req 19)** An injected identity violation raises a warn finding.
- **(Req 20)** An unlisted `scope_deviation` code blocks.
- **(Req 21)** A 2024 Q4 QCEW state fixture:
  - `00000000 = 05000000 + 90000000` exactly;
  - DC `05000000` derives with absent `5/1133` counted as zero;
  - a `-` input counts as a true zero, toward `n_inputs` and not `n_suppressed`;
  - a state with `N` `5/1133` yields `05000000` with `excludes_logging_1133`;
  - a suppressed sector input yields a null row with `input_suppressed` and the correct
    `n_suppressed`, never a low sum;
  - `90000000` has no difference alternative.
- **(Req 21)** BED national `05000000` rescales `300xxx` persons before subtracting. A national
  BED establishment relabel lands ×1000 in unit `count`.
- **(Req 22)** Derived divisions sum to US000 exactly with no suppression; territories are absent
  from every rollup.
- **(Req 22)** JOLTS derived divisions stay within region tolerance.
- **(Req 22)** A missing BED member series makes a cell not derivable.
- **(Req 23)** Incremental derivation equals full replay on a multi-release fixture.
- **(Req 23)** A rebuild replaces the rows of its `source`.
- **(Req 23)** Reconstructed native rows never produce CES-coded rows.
- **(Req 24)** An input code missing from its vintage structure file fails the mapping build.
- **(Req 25)** `MANIFEST` sha256 matches every vendored file.

**Network canary**
- **(Req 15)** A `network`-marked test reports the status that `www.bls.gov` and
  `download.bls.gov` return under the configured User-Agent (I §18.3).
  *Merge stage S1.3a (plan 24): this is BLS V1's canary. Under P12 its `www.bls.gov` requests carry the impersonating session's own headers, not the configured User-Agent.*

## Verification — observable outcomes

**Discharge before or as stage 1**
- [x] **V1 — `www.bls.gov` access** (Req 15). A `network` canary records HTTP status for `bls.ics`,
      `/errata/`, the QCEW full-data schedule page, one schedule page and one archive page under the
      configured User-Agent. It runs from each host that runs the daily cycle, because a 403 can
      depend on egress IP: from the owner's workstation now, and again from the AWS host at the
      cut-over, before that host's first scheduled run.
      - 200 settles "no headless fetcher needed" for that host. A 403 reopens T47 and I §7.2.
      - With access confirmed, the errata table is recounted by program × Product Type, and the
        Req 15 baseline is reset from that recount.
      *Amended by `specs/bls-stats-merge.md` P12 (2026-09-22): P12 — a 403 no longer reopens T47 or I §7.2. The M5 row is normative.*
      *Workstation run discharged 2026-09-23 (stage S1.1, plan 22; findings §1–§2): 5 of 5 surfaces genuine 200s on the impersonating session, and 200s from `download.bls.gov`, `data.bls.gov` and `api.bls.gov` (no 403 or 429; on those hosts the only 404s are the CSV-slice years before 2014, and on `www.bls.gov` only `/schedule/news_release/cewqtr.htm`, which does not exist); the errata recount reset Req 15's baseline. The AWS-host run is stage S6.2's; stage S1.3 owns the `network` canary.*
      *Canary landed 2026-09-23 (merge stage S1.3a, plan 24): `packages/bls-stats/src/bls_stats/tests/core/test_bls_v1_canary.py`, marked `network`, requests the five surfaces through `bls_stats.core.http.build_client` (the impersonating session, P12) and one URL on each httpx host (`download.bls.gov`, `data.bls.gov`, `api.bls.gov`); it records every status, then asserts each genuine. First run, from the workstation on 2026-09-23: 8 of 8 genuine. Stage S6.2 re-runs it from the AWS host.*
- [x] **V2 — QCEW artifact choice** (Req 12). On the owner's workstation, measure peak RSS and wall
      time for one year's parse + scope filter + diff against a seeded `current_state`, against
      Req 12's 8 GB peak-RSS budget. Measure it for the singlefile, per-area slice and per-industry
      slice paths. The choice and its `authoritative_scope` are written into Req 11's scope table.
      That output is required regardless of how much memory the host has: without it, QCEW has no
      declared scope and emits no `deleted` rows (Req 11).
      *Discharged 2026-09-23 (stage S1.1, plan 22; findings §7): the yearly singlefile with the Q1 by-size ZIP, one calendar year at a time, read as a lazy scan, written into Req 11's scope table.*
      *Re-checked 2026-09-24 on the real differ (merge stage S2.2, plan 28):* the 2025 singlefile, read from the real archive into a scratch store, was committed and diffed again at a peak RSS of 4.20 GiB in 11.5 s. BED's full-history file peaked at 11.39 GiB in 7.1 s. QCEW's peak is under the 8 GB budget; BED's is over it, and is recorded, not gated (merge stage S2.2 C12). The test is `packages/bls-stats/src/bls_stats/tests/native/test_native_v2.py::test_the_real_differ_commits_and_rediffs_within_budget`, marked `real_store` and `slow`. The S1.1 benchmark script is retired.
      *Re-gated 2026-09-25 (merge stage S2.2b, plan 29):* the test gates both files under Req 12's 14 GiB budget. The rehearsal on a scratch clone of the real root recorded each program's peak: `backfill` 2.51 / 2.29 / 10.36 / 6.49 GiB, and `reparse --pending` 0.29 / 0.19 / 0.19 / 0.19 GiB, for `ces`, `jolts`, `bed` and `qcew`.
- [x] **V12 — Legacy as-built store contents** (Req 14). Discharged 2026-09-13 by owner answer. The
      as-built code was never deployed anywhere reachable, so no store holds live-captured prints
      to import, and the new store starts from a fresh seed (Req 14). Pre-`T₀` vintage history
      could come only from external vintage sources, which this spec does not ingest (Out of
      scope).
      *Amended by `specs/bls-stats-merge.md` P9 (2026-09-22): P9 — the closing sentence on external vintage sources struck. The M5 row is normative.*

**Dischargeable inside a build stage**
- [x] **V3 — QCEW revisions CSV** (Req 17). The CSV is fetched, and three things are recorded:
      its columns, industries, ownerships, measures and period span; whether each record names its
      release; and whether the full-data schedule page (or Wayback) gives a full-data date for every
      release from 2017 Q1. The set of native keys that receive reconstructed rows is written into
      Req 17.
      *Discharged 2026-09-27 by merge stage S2.4 (plan 31): Req 17's answered open items, from the
      seed's CSV (the S2.4 findings record §3).*
- [x] **V4 — QCEW `-` disclosure code** (Req 21). Discharged 2026-09-21 by owner decision (F10):
      from reference year 2004 a `-` row is a true zero.
      - BLS's QCEW Questions and Answers page (checked 2026-09-13) describes a dash in 2001-forward
        CSV files as a placeholder for a cell that does not exist in that quarter but may in
        another quarter of the same year. `N` marks suppression.
      - In the rebuilt 1990–2000 NAICS files a dash can also mean suppressed.
      - The file layouts list only blank and `N` for `disclosure_code`, and local 1990, 2010 and
        2011 annual singlefiles hold no `-` row.
      - BLS QCEW program, by phone, 2026-09-18: a `-` cell has no reviewed data yet, and a later
        review is expected to bring in non-negative employment. This is consistent with F10; a
        later fill is an ordinary revision.
- [x] **V5 — QCEW size class 1 and zero-employment establishments** (Req 5). Discharged 2026-09-18
      by the BLS QCEW program, by phone: size class 1 includes private establishments with zero
      employment in March. Recorded against `qcew_establishment` code `1`; no construction changes.
- [ ] **V6 — Logging and private-household disclosure** (Req 21). Two rates are recorded:
      - per state, for the latest two Q1 files, the disclosure rate of `5/1133` at agglvl 56;
      - per size class 1–9, the presence and disclosure of `814`@25 and `1133`@26.

      The absent-row-as-zero rule is confirmed by establishment closure against the parent total in
      the same files.
- [x] **V7 — BED `200000` and unclassified establishments** (Req 20). Discharged 2026-09-13 by SR
      on local `bd` data. `100000` equals the sum of its three components in every period. `200000`
      exceeds the sum of `200010`–`200100` by +9k to +125k (NSA). The technical note says total
      private includes an unpublished unclassified sector.
- [ ] **V8 — QCEW `own_code 4` absence is structural** (Req 4). Singlefiles for 2011, 2016, 2021 and
      2026 show no `own_code 4` rows at agglvl 10–16 and 50–56. The ownership vocabulary then
      closes at {0, 1, 2, 3, 5}, and unknown codes become a block.
      - BLS's ownership titles (checked 2026-09-13) say code 4, International Government, has no
        published NAICS-coded data; from 1995 those units are counted as private.
      - The close applies at in-scope aggregation levels only. Codes 8 and 9 appear at agglvl
        94–96 (local 2010 and 2011 annual singlefiles), which the Req 12 scope filter drops.
- [ ] **V9 — BED `300519` content break** (Req 4). BED series `300519` changes content at 2022 Q1:
      NAICS 2017 519 before, roughly 516 + 519 after. The break is confirmed against an archived
      pre-October-2022 `bd.industry` or by the BED program. It is recorded as a note on `300519` in
      the BED code→tag table. No CES-coded construction uses `300519`.
- [ ] **V14 — 2025 Q1 by-size suppression anomaly** (Reqs 5, 21). Suppression share by agglvl (23,
      24, 25–28, 61–64) is recorded for the current 2025 Q1 by-size vintage against the 2024 and
      2026 files. The BLS question is answered, and the answer is recorded against Req 5. What
      remains is the suppression share at agglvl 25–28 and 61–64; 23 and 24 are already recorded
      (Req 21).
      - BLS QCEW program, by phone, 2026-09-18:
        - the 2026-08-21 update was a disclosure review at finalization, which added suppression to
          the size-class cells;
        - the suppression is final for 2025 Q1;
        - 2026 Q1 is expected to get the same treatment when it is finalized;
        - the 2026 Q1 by-size file is released, and its link on the downloadable-files page is
          pending.
      - Not asked: the 2024 Q1 file (last modified 2025-09-02) shows none of this suppression, so
        whether the review began with 2025 Q1 is unknown.
      - HTTP `Last-Modified` on 2026-09-13: the 2025 Q1 by-size ZIP is 2026-08-21 13:00 UTC, and
        the 2026 Q1 by-size ZIP is 2026-08-21 15:32 UTC. BLS's downloadable-files page did not link
        the 2026 file that day. The 2024 Q1 ZIP is 2025-09-02.
      - BLS posted no notice or erratum about either file, and its Handbook says disclosure methods
        are not published. The question therefore asks whether the final 2025 Q1 vintage reflects
        a disclosure review at finalization.
- [ ] **V16 — One live daily cycle** (Reqs 8, 9, 10, 15). `calendar refresh` + `ingest` + `sweep` +
      `errata refresh` run against live BLS with zero block findings. `fetch_log` shows a HEAD for
      every in-scope artifact and at least one `unchanged` or `restamp_only` outcome. It runs twice:
      - on the owner's workstation against the interim local store, where `doctor` warns about the
        interim state and skips its bucket checks (Req 7b);
      - again from the AWS host after the cut-over, against the bucket.
- [ ] **V17 — CES-coded state panel** (Reqs 18–22). `ces query --source qcew --as-of <date>` for a
      2024 Q4 state returns total, total private, all domains, all supersectors, all 23 sectors and
      `99000000`, each with non-null tags. Rows whose inputs are suppressed show a null value,
      `n_suppressed > 0` and a `not_derivable_reason`.
- [ ] **V18 — Offline suite and removal** (Reqs 2, 28). The Req 28 suite passes offline, and
      `grep -rniE '\b(sae|cps|oews|ep)\b' packages/bls-stats/src the bls-stats docs folder README.md mkdocs.yml`
      returns zero matches outside a committed allowlist file.
      *Paths re-pointed by `specs/bls-stats-merge.md` M16 (2026-09-23, at the merge roadmap's resume after S1.1, owner; S0's fold-in missed this list): `src` and `tests` are `packages/bls-stats/src`, which also holds the moved `packages/bls-stats/src/bls_stats/tests/capture_fixtures.py`; `docs` is the bls-stats docs folder; `README.md` and `mkdocs.yml` are the workspace's merged files.*
      *Removal half discharged 2026-09-23 at merge stage S1.2 (plan 23; owner, 2026-09-23):* the grep
      runs over git-tracked files only, so stale bytecode and untracked files never count, as
      the Req 28 test `packages/bls-stats/src/bls_stats/tests/test_scope_narrowing.py`.
      - The allowlist file is `packages/bls-stats/v18-allowlist.txt`. It holds one entry per
        line: a tracked path (the whole file), or a path, a tab and one exact line. Every entry
        must still match.
      - Beside V18, the same test checks V18's blind spots. A residue pattern covers
        `BLS_METADATA_CACHE`, `BLS_S3_UNSAFE_RENAME`, `cps_metadata`, `bls-stats metadata`,
        `xlsxwriter`, `fastexcel`, the `sm.`/`ln.`/`oe.` file prefixes, `oesm`, the `laus` and
        `ocwage` feeds, `nationalMatrix` and `industry-occupation`.
      - The residue pattern runs over V18's paths plus both `pyproject.toml` files,
        `packages/bls-stats/CLAUDE.md` and the root `CLAUDE.md`, `AGENTS.md` and
        `ARCHITECTURE.md`. A third check covers tracked file names.
      - The registry, CLI and config tests assert Stage 2's structural exit: the program,
        `Frequency`, `RefDateRule` and `SERIES_LAYOUTS` sets, no `metadata` command, and both
        retired variables ignored.

**Discharge at the cut-over** (gated on the AWS S3 bucket; Rollout note → Cut-over from local to S3)
- [ ] **V15 — `doctor` on the AWS S3 bucket** (Req 7). The conditional-put probe is rejected on
      its second write, versioning is enabled, and Object Lock is configured on `raw/`. It runs once
      the bucket is provisioned per Req 7c, as cut-over step 1.
- [ ] **V19 — Cut-over equivalence** (Req 7a; Rollout note → Cut-over from local to S3). After
      `store cutover` copies the archive and ledger and rebuilds `store/` and `ces/`, the S3 store
      matches the interim local store:
      - each copied ledger table has the local row count, and per-vintage `parse_state` matches;
      - `store/` and `ces/` match by value, not row count: native `as_of` with `strict=True` and
        `strict=False`, and `ces_as_of`, at every committed release event's `knowledge_time`, plus
        `store/current_state`. Native rows compare on Req 11's Identity and Value columns and
        `provenance`; CES-coded rows on Req 18's Identity, Period, Value and Construction columns.
        The returned row's `knowledge_time`, `change_kind` and `prev_value` are excluded: which
        change-log row carries a value depends on commit order (a Req 15 recovery or a Req 12 scope
        widening commits an older vintage late), and the local `ces/` was built incrementally.
        Timing is still checked: a row bound to the wrong release event changes the value read at
        some committed event's `knowledge_time`;
      - every finding in the cut-over report matches a copied `finding` row on rule id, file
        vintage, release event and subject;
      - every copied `file_vintage.blob_key` resolves to a copied object.
      *Amended by `specs/bls-stats-merge.md` P2, P8 (2026-09-22): P2 — covers reconstructed rows; P8 — `benchmark_announcement` row counts. The M5 row is normative.*

      The local store stays read-only until V19 passes.

V1 and V16 also rerun from the AWS host once V19 passes; their first runs, from the owner's
workstation, discharge their earlier groups.

**Post-rollout monitoring** (does not gate roadmap retirement; interim rules already specified)
- [ ] **V10 — CES national 21-month NSA span** (Req 13). The observed footprint of the first
      post-`T₀` CES benchmark is compared with Apr(Y−2)…Dec(Y−1), and the lower-bound outcome is
      recorded. Interim: lower bound, warn.
- [ ] **V11 — JOLTS state footprint and classification** (Req 13). The first post-`T₀` annual state
      release is diffed against the prior state vintage. Its observed footprint, cadence and
      classification replace the `t_max` lower bound. Interim: warn.
      *Routine half recorded 2026-12-14 by merge stage S2.3 (plan 30):* at the 2026-09-29 release, whose declared `t_max` is 2026 M08, the national rows' newest period is 2026 M08 (SA) and 2026 M08 (NSA), and the state rows' 2025 M12 (SA) and 2025 M12 (NSA). The state periods it changed: SA none; NSA none. The state family keeps the interim rule. The annual half waits for the first post-`T₀` M01 release.
- [ ] **V13 — Mass-change threshold** (Reqs 15, 16). A year of observed routine footprints per
      (program, geography family) yields a threshold and its would-have-fired count on routine
      releases. The threshold, the QCEW revision-magnitude bounds, and the warn → block promotion
      decision are recorded together in Req 16. Promotion is skipped for any family whose threshold
      would have fired on a routine release. Interim: warn.

## Out of scope

> **Amended by `specs/bls-stats-merge.md` P1, P9 (2026-09-22): P1 — T52 bullet: except the archive events of P1/M8; P9 — T55 narrowed; the external-vintage-source bullet removed; the `bls-stats-aggregation` bullet's migration half is the merge spec. The M5 row is normative.**

- CES State & Area, CPS, OEWS, ECI, ECEC and EP (Q2(b); T6).
- Metro, county and territory geography (U; Req 3).
- CES-coded subsectors and industry groups, and any NAICS allocation weights (Q-B).
- CES-coded QCEW and BED before 2011, and NAICS 2002/2007 reference data (Q-C; Req 24).
- Everything the ideal design has that Tier 2 excludes (Q4):
  - the notices channel, methodology and expected-loss markers (T57);
  - the dependency watch-list (T59);
  - reconstruction of pre-`T₀` release dates from news-release archives (T52);
  - incidents, the triage CLI and per-commit overrides (T60);
  - the two-lease scheduler (T63);
  - the headless browser (T47);
  - the release-slot state machine and polling ladder;
  - the scheduled replay-verification job (T50). Its as-of guarantees are carried by Req 28
    property tests instead.
- ALFRED and Philadelphia Fed cross-checks (T55); the CES State & Area revisions file (T54).
- Backfilling pre-`T₀` vintages from external vintage sources (ALFRED, BLS's published vintage
  files). Pre-`T₀` history is the seed plus Req 17's reconstructed QCEW rows (Req 14; V12).
- Derived rates of any kind; derived SA for BED; QCEW location quotients and over-the-year
  percentages in the CES-coded layer; BED births and deaths in derived geography.
  - The addendum's open check on BED births/deaths residuals is discharged by this exclusion
    (Req 22).
- BED's annual age-by-size research workbooks (W-size), and the LABSTAT `en` QCEW database.
  - The addendum's open check on `en` size coverage is discharged by this exclusion.
- A harmonized cross-program size scheme.
- Imputing suppressed cells, such as QCEW state `5/1133`. Imputation is downstream only: a separate
  consumer reads `scope_deviation`, `suppressed_members` and `not_derivable_reason` from CES-coded
  rows (Req 18), and bls-stats never ingests imputed values (Core principle).
- Retiring the `bls-stats-aggregation` repository and migrating downstream consumers such as
  the consumer packages. This spec supersedes that repo's role; its retirement is separate work.
- Deployment infrastructure: bucket IAM, versioning and Object Lock provisioning (verified by
  Req 7b), provisioning the AWS host, and the scheduler configuration that runs the Req 26
  cadence, on the owner's workstation now and on the AWS host after the cut-over.

## Rollout note

**Roadmap.** `specs/bls-stats-spec-roadmap.md` (derived 2026-09-21) partitions this spec into
twelve stages. Each stage exits to brainstorming or writing-plans per its ROUTING line.

**Sequencing.**
- The ideal design's capture-first rule holds (I §19 M0; T67). Every day without the raw archive
  and HEAD sweep is a day of vintages that can never be observed, and the archive can be re-parsed
  by code written later. derive-roadmap should therefore stage Reqs 7–9 ahead of the change-log
  store rewrite (Req 11).
- Req 2's removal is cheap and shrinks every later stage, so it belongs early.
- V1 (its workstation run) and V2 change early stage parameters and should be discharged first, as
  investigation stages if needed:
  - V1 decides whether HTML surfaces need a fallback;
  - V2 decides the QCEW artifact and its `authoritative_scope`.
- The capture stage (Reqs 7–9) runs against the interim local store (Req 7a), so capture does not
  wait for the bucket.
- The cut-over to the AWS S3 bucket is its own later stage, once the bucket exists. V15 and V19 gate
  it.

**Between the capture stage and Req 11.** Captured vintages stay `parse_state = pending` until Req
11. No as-built writer runs in between (Owner decisions, F3). At Req 11, for each program:
- `backfill` commits the seed from the vintages archived by the first daily cycle of the capture
  stage, binds them to the seed event and marks them `parsed`, with `T₀` equal to the latest
  `first_observed_at` among them (Reqs 14, 26).
- `reparse --program P --pending` then parses the program's remaining pending vintages, all
  observed after `T₀`, in `sequence` order.

*Amended 2026-09-23 by merge stage S1.3 (plan 25):* the store layout enforces F3. A local root
that holds `ledger/` or `raw/` is a capture root: the as-built store refuses every write there,
and `ingest`, `backfill` and `calendar build|refresh` exit 2 before any request, until stages
S1.3b and S2.2 replace them. `sweep` refuses a root that holds as-built tables (`state/` or
`<program>/observations`). The first daily cycle is stage S1.3's seed sweep with its
same-window re-runs, whose `run_id`s plan 25 records: the vintages those runs created are the
seed, and `T₀` per program is the latest `first_observed_at` among them. The next sweep is the
second cycle, and every later vintage is observed after `T₀`.

*Amended 2026-09-23 by merge stage S1.3b (plan 26):* `ingest` and `calendar build|refresh` now
write a capture root, and refuse, as `sweep` does, a root that is a URI, a root that holds
as-built tables, and a temporary directory on another filesystem. `backfill` still exits 2 at a
capture root until stage S2.2, and so does `gaps`, whose as-built tables never exist there.

*Amended 2026-09-25 by merge stage S2.2b (plan 29):* stage S2.2b ships `backfill` and `reparse`
as this paragraph describes, tested on fixtures and rehearsed on a scratch clone of the real
root. Stage S2.2c runs them on the real root after stage S2.3, then moves the runner. Until then,
no `bls-stats` writer runs from `main` outside pytest unless `NFP_STORE_URI` names a scratch
path in the same command. `backfill` and `gaps` now require a capture root.

*Amended 2026-12-15 by merge stage S2.2c (plan 32):* the live root was seeded at plan 25's `T₀`s,
and its pending vintages were parsed, through `scripts/promote_runner.sh run` from `main` at the
merge of plan 32 (`bf04cfd`). The runner was re-homed into this repository and promoted to that
commit, and the daily agent now runs the Sunday `store maintain` line. The interim rule above
ended with that promotion. The single-writer rule stands: the live root has one writer, the
agent, and any other write runs with the agent paused (ADR 0002).

**Cut-over from local to S3** (Req 7a; Owner decisions, F7 and #13). The interim local store gives
way to the AWS S3 bucket through one command, `store cutover --to URI` (Req 26).
- (chosen; owner, 2026-09-13, F7) The interim `store/` and `ces/` tables are discarded and rebuilt
  from the archive.
- (rejected) Relocating the interim `store/` and `ces/` tables as they stand.
- (chosen; confirmed by owner 2026-09-21, #13) The ledger tables — `fetch_log`, `file_vintage`,
  `release_event`, `release_calendar`, `ingest_ledger`, `errata_row`, `finding` and
  `finding_policy` — are copied row-for-row. They hold observation clocks (`first_observed_at`,
  `http_last_modified`, fetch outcomes), release-event `knowledge_time` and finding state that the
  archived bytes cannot recover. Local Delta table history is not carried.
- (rejected) Rebuilding the ledger tables from the archive as well: the bytes carry none of those
  clocks or that state.
- (chosen; confirmed by owner 2026-09-21, #13) One command does the copy, the rebuild and the
  comparison, so the move is testable offline against an S3 test double (Req 28).
- (rejected, 2026-09-21) `--cutover` flags on `reparse` and `ces derive`, with manual copy and
  comparison steps.

> **Amended by `specs/bls-stats-merge.md` P2, P8 (2026-09-22): P2 — step 5; P8 — #13 and step 4. The M5 row is normative.**

Before the command runs, the bucket is provisioned per Req 7c, and the operator stops the local
scheduled process so there is a single writer. Moving the scheduler is out of repo (Req 26).

`store cutover --to URI` then runs, in order:
1. **Target check.** `doctor`'s S3 checks run against the target (V15). Any failure aborts before
   anything is copied.
2. **Drain.** `reparse --program P --pending` runs on the local store for each program, as an
   ordinary run, until no vintage is `pending`. Every copied vintage is then `parsed`, `failed` or
   `skipped`.
3. **Archive.** Every `raw/blob` object is copied, and each copied object's sha256 must equal its
   key. An object already present under its key is verified rather than rewritten, so a re-run
   never needs to delete from `raw/` (Req 7c).
4. **Ledger.** The ledger tables are copied row-for-row. The one exception: `file_vintage.parse_state`
   is set to `pending` for vintages copied as `parsed`. `failed` and `skipped` vintages keep their
   copied state and findings.
5. **Rebuild.** For each program, the `pending` vintages are re-parsed into an empty
   `store/observation` and `store/current_state`:
   - in ascending `file_vintage.sequence`, seed event first;
   - each bound to its copied release event by Req 8's re-parse rule, so no release event is
     created and seed rows come back as `seed` at `T₀`.

   `ces/` is then rebuilt into an empty table (Req 23).
   - The rebuild writes only `store/`, `ces/` and `file_vintage.parse_state` / `parse_error`. It
     writes no `finding`, `release_calendar`, `errata_row` or `release_event` row, and skips Req 9's
     same-run derivation. The ledger copies are authoritative.
   - Re-parsing the seed event's revisions-CSV vintage regenerates Req 17's `reconstructed` rows,
     with `full_data_available_date` taken from the copied `release_calendar`. Later revisions-CSV
     vintages are only reconciled.
   - Findings the rebuild raises go to the cut-over report, a file written outside the store.
6. **Compare** (V19). Four comparisons, and the command exits non-zero on any mismatch:
   - the copied ledger tables, by per-table row count;
   - per-vintage `parse_state`;
   - `store/` and `ces/`, by value at every committed release event's `knowledge_time`;
   - the cut-over report, against the copied `finding` rows.

After V19 passes, the daily cycle moves to the AWS host. V1 reruns from that host before its first
scheduled run, and V16 reruns from it against the bucket.
- The local store stays read-only until V19 passes. The command changes it only by the step 2
  drain.
- If the command fails, the local scheduled process restarts against the local store. Once the
  cause is fixed, a re-run empties the target's `ledger/`, `store/` and `ces/` prefixes and starts
  again from step 1. `raw/` objects already copied are verified in place.
- The cut-over window avoids program due dates. A release first observed after the window, beyond
  tolerance, resolves as `late_artifact` (Req 10).

**Owner decisions.** Recorded at the owner review sessions of 2026-09-13 and 2026-09-21. The F1–F10
labels belong to this record, not to the F review locator in Design provenance.

> **Amended by `specs/bls-stats-merge.md` P1, P9 (2026-09-22): P1 — #8 widened to three sources; P9 — F3's closing sentence struck. The M5 row is normative.**

**Confirmations.** #1–#10 were confirmed exactly as written on 2026-09-13. #11–#14 came up while the
follow-up decisions were folded in, and were confirmed on 2026-09-21. Each is tagged inline as
`(chosen; confirmed by owner <date>, #n)`, and any rejected alternatives beside it are kept.
1. **Q-B applies to CES-coded outputs and native CES** (Req 4); native QCEW and BED keep subsectors
   and industry groups. Declined: native CES at 3-/4-digit depth per T9.
2. **Unclassified residual row `99000000`** for QCEW and BED national (Req 20), extending the
   industry vocabulary by one value. (No alternative was listed.)
3. **Scope-deviation rows are emitted** (Reqs 20–21), so A4's exclusion of agriculture is not met
   for BED. Declined: marking such cells not derivable.
4. **Territories are excluded from ingest scope** (Req 3); the raw archive keeps them. Declined:
   tagging territories as `state`.
5. **CES-coded reads include derived rows by default** (Req 23). Declined: Q1(b)'s literal
   "excluded from strict as-of reads" applied to the CES-coded table.
6. **A missing QCEW input row is a true zero** from 2004 when its area/ownership total row is
   present (Req 21). (No alternative was listed.)
7. **CES-coded BED starts 2011 Q1** (Req 24), extending Q-C to BED. Declined: a 1992 Q3 BED start.
8. **Pre-2025-06-04 reconstructed QCEW rows take full-data dates** from BLS's dual-column schedule
   page (Req 17), a scoped exception to T52; rows without a recoverable date are not committed.
   (No alternative was listed.)
9. **JOLTS state stays under the `jolts` key** (Req 1). Declined: R §6.1's separate JOLTS-STATE
   program.
10. **Constructions order shallowest and fewest inputs first** (Req 21). Declined: A3's published →
    sum → difference order without regard to depth; sums before differences still breaks ties at
    equal depth.
11. **Re-parse binds to existing release events** (Req 8; Req 26 `reparse`). Declined:
    re-classifying on every re-parse, which creates a new release event each time.
12. **The seed comes from the first capture cycle** (Req 14), with `T₀` the latest
    `first_observed_at` among its vintages. Declined: `T₀` at the Req 11 `backfill` run, which hides
    every capture-stage vintage from strict reads.
13. **Cut-over mechanics** (Cut-over from local to S3; Reqs 23, 26; V19), confirmed with one change.
    A single `store cutover` command replaces the proposed `--cutover` flags on `reparse` and
    `ces derive` and the manual copy steps. Ledger tables are copied row-for-row, and V19 compares
    `store/` and `ces/` by value. Declined: the flags with manual steps.
14. **A dropped undisclosed adjustment term** is listed in `suppressed_members`, is not counted in
    `n_suppressed`, and leaves the row's value intact (Req 21). Declined: counting it in
    `n_suppressed`.

**Follow-up decisions.**
- **F1 — Both layers are products** (on #5; Core principle). The native observation store stays a
  first-class product; CES-coded QCEW, JOLTS and BED are derived from it as the final product.
- **F2 — Imputation is downstream only** (on #3; Req 18; Out of scope). A separate owner project
  imputes suppressed QCEW state `5/1133` cells from `scope_deviation`, `suppressed_members` and
  `not_derivable_reason`, so those columns are a contract to keep stable; how a dropped term
  appears in them is stated in Req 21. bls-stats never ingests imputed values; the Core principle's
  honesty rule is unchanged.
- **F3 — No deployed as-built store exists** (V12; Reqs 8, 10, 14; Out of scope). The new store
  starts from a fresh seed; the legacy-import `release_kind` and the legacy `parse_state` are
  removed; the as-built transition is replaced by the pending-parse rule above. Pre-`T₀` vintage
  backfill from external vintage sources is out of scope.
- **F4 — Host** (Reqs 12, 15; V1, V2). The system runs on the owner's workstation now and on an AWS
  host after the cut-over. Peak RSS stays under 8 GB on whichever host runs the cycle, and V2's
  artifact choice and `authoritative_scope` entry are required regardless of host memory.
  *Amended 2026-09-25 by merge stage S2.2b (plan 29):* the budget is Req 12's 14 GiB. Stage S6.2 sizes the AWS host to hold it, at 16 GiB.
- **F5 — Interim local durable store** (Reqs 7a, 7d). Until the cut-over, a local-filesystem store in
  the Req 7d layout on the single host running the daily cycle is the durable store. It is
  single-writer, and the raw archive's immutability holds by convention only. The S3 rules apply
  from the cut-over.
- **F6 — `doctor` on a local store** (Reqs 7b, 28). A local store gets a warning naming the
  interim state and skipped bucket checks; on S3, the conditional-put, versioning and Object Lock
  checks are hard fails with no fallback.
- **F7 — Cut-over from local to S3** (Cut-over from local to S3 above; Req 23; V15). Interim
  `store/` and `ces/` tables are discarded and rebuilt from the archive rather than relocated. How
  the ledger tables cross over, the `store cutover` command and the V19 comparison came later, as
  #13.
- **F8 — Daily runner** (Reqs 9, 26; V1, V15, V16; Sequencing). A local scheduler on the owner's
  workstation runs the cycle until the cut-over, then an AWS host does; the scheduler stays out of
  repo. The owner accepts, as an interim risk, that a file replaced twice while the workstation is
  asleep or offline loses its middle vintage (Req 26).
- **F9 — BLS questions** (V14; also V5). The owner emailed the BLS QCEW program, which answered by
  phone on 2026-09-18. V5 is discharged, and V14's question is answered (Req 5). BLS's comments on
  `-` agree with F10.
- **F10 — The `-` disclosure code** (2026-09-21; Req 21; V4). A QCEW `-` row is a placeholder for an
  expected future value. From reference year 2004 it is treated as a true zero, and V4 is
  discharged.

**Backlog.** `specs/deferred_items.md` entries "EP store wiring" and "QCEW size detail exposure"
close under Reqs 2 and 5. Its test-hardening and robustness entries remain stage candidates for
derive-roadmap.
