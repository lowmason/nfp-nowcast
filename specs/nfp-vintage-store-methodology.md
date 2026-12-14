# Real-time CES–QCEW vintage store — methodology

> For agentic workers: when specs/nfp-vintage-store-critique.md exists beside this
> file, REQUIRED SKILL: describe-critique-methodology (synthesize mode) —
> do not draft a spec directly.

## Purpose and scope

This document describes, in mathematics and prose and independent of any
implementation, how a real-time ("vintage") store of U.S. payroll employment is
built and read. The store holds two public sources:

- the monthly **establishment survey** (the BLS Current Employment Statistics
  program, CES), and
- the quarterly **administrative census** of establishments covered by
  unemployment insurance (the BLS Quarterly Census of Employment and Wages,
  QCEW).

It covers the national private-industry hierarchy plus a total-nonfarm anchor,
for reference months from 2017 onward. The administrative source is re-expressed
on the survey's industry taxonomy, so both sources observe the same industry
nodes.

The store has one purpose: **for any date $D$, reconstruct the information an
analyst actually held on $D$, and attach to each observation the metadata a
Bayesian state-space nowcast needs** — which print it is, what revision state it
is in, and a measurement-scale multiplier. The same store also defines the
**published first-print change** that the nowcast is scored against. A downstream
model consumes the output. That model is out of scope here, except where the
store hands it a measurement convention.

**Out of scope.** These are consumers or neighbors of the store and are not
described:

- the nowcasting model;
- cyclical indicators;
- the government-sector forecast;
- seasonal adjustment (seasonally adjusted series are ingested as published,
  never computed);
- sub-national geography.

**Where review is most wanted, in priority order:**

1. the growth-observation convention and its interaction with annual benchmark
   re-basing (C7);
2. the single-vintage treatment of the administrative source (C4) and the fixed
   noise-multiplier schedule it feeds (C8);
3. the choice of information set: one "diagonal" observation per month versus the
   full real-time revision triangle (C6);
4. the dating convention that decides knowability (C1).

**State at time of writing (2026-09-21).**

- The survey leg covers reference months 2017-01 through 2026-01. Its latest
  publication date is 2026-02-11, the February 2026 benchmark release.
- The administrative leg covers 2017-Q1 through 2025-Q4. Its latest publication
  date is 2026-06-02.
- An archive-based extension of the survey leg past 2026-01 (C3) has been designed
  and validated but not yet applied.

## Component inventory

| # | Component (by methodological role) | Estimand / output | Consumes |
|---|---|---|---|
| C1 | Publication calendar — the knowability clock | Publication-date function $\pi_{s}(p,r)$ for every source, month, ordinal, and benchmark generation | Archived BLS release schedules; fallback lag rules |
| C2 | Survey print reconstruction | As-published survey levels $Y^{a}_{i,p}(r,b,\beta)$ with dates: the three real-time prints and every distinct benchmark restatement, for both adjustment states | BLS survey vintage-history ("triangle") files; C1 |
| C3 | Frontier extension | Survey and administrative rows published after the bulk files end, plus reports of conflicting values | A public real-time archive (the St. Louis Fed's ALFRED); BLS current-estimate snapshots; C1, C4, C5 |
| C4 | Administrative-census concordance | Administrative levels $Q_{i,p}$ on the survey's private tree plus a total-covered anchor; monthly; one stored vintage per month | Published administrative aggregates by ownership, aggregation level, and industry; C1 |
| C5 | Establishment-size cross-product | First-quarter administrative levels by node × size bucket under four nested schemes, with an unsuppressed all-sizes total | Published first-quarter size-class aggregates; C4 |
| C6 | As-of information-set operator | $\mathcal{I}(D)$ and one observation per series-month (the real-time diagonal) | The store $\mathcal{S}$; C7 |
| C7 | Growth-observation construction | Log-growth observations under the revision-cohort convention | $\mathcal{I}(D)$ |
| C8 | Measurement-scale schedule | A print-ordinal index for each survey observation and a fixed noise multiplier for each administrative observation | C6 output; nominal revision tables |
| C9 | Headline first-print target | The within-release change $h_{i,p}$ that BLS announces, used as the scoring truth | The uncensored store $\mathcal{S}$ |

All symbols are defined in the Notation section below.

## Composition

The components do not compose predictive densities. They build one **relation**
(the store) and two **maps** defined on it.

**The store.** $\mathcal{S}$ is a finite set of rows
$\omega=(s,a,i,p,v,r,b,z,y)$, formed as a union of disjoint parts:

$$\mathcal{S}=\mathcal{S}_{\mathsf{S}}\cup\mathcal{S}_{\mathsf{A}}\cup\mathcal{S}_{Z}.$$

- $\mathcal{S}_{\mathsf{S}}$ comes from C2 and is extended by C3.
- $\mathcal{S}_{\mathsf{A}}$ comes from C4 and is extended by C3's administrative
  capture.
- $\mathcal{S}_{Z}$ comes from C5.

Rows hold **levels only**; growth is never stored. The store is built in bulk —
rebuilt from public sources, validated, then promoted deliberately — and extended
incrementally between rebuilds by the rule

$$\mathcal{S}\sqcup_{\kappa}\mathcal{N}=\mathcal{S}\cup\{\omega\in\mathcal{N}:\kappa(\omega)\notin\kappa(\mathcal{S})\}.$$

If an incoming row's identity already exists with a different level, it is
reported as a conflict and never applied ("first written wins"). Periodic
consolidation deduplicates on $\kappa$ and keeps the earliest $v$. Because a
restatement's identity includes its date, both rules keep every benchmark
generation of a month distinct.

**Structural relations the store asserts.**

(R1) *Additive closure, NSA only.* Take any node $i$ of $\mathcal{T}$ whose
children are all carried by leg $s$, and fix any vintage coordinate of that leg:
$(r,b,\beta)$ for the survey, $(r,v)$ for the administrative census. Then

$$y(s,\mathrm{NSA},i,p,\cdot)=\sum_{j\in\operatorname{ch}(i)}y(s,\mathrm{NSA},j,p,\cdot).$$

Seasonally adjusted aggregates are adjusted independently of their children, so
they do not nest. The anchor $i_{\mathrm{N}}$ lies outside $\mathcal{T}$: total
nonfarm equals total private plus government, and government is not stored.

(R2) *Cross-leg universe relation.*

$$U_{i,p}=(1+\rho_{i})\,E_{i,p},\qquad \rho_{i}<0\ \text{approximately constant in }p.$$

Because $\rho_{i}$ is roughly constant, $\Delta\log U_{i,p}\approx\Delta\log
E_{i,p}$ in growth space, and both legs observe the same latent growth.

(R3) *Benchmark dependence.* Benchmark generation $\beta$ (the February release of
year $\beta$) replaces the survey's March level of year $\beta-1$ with,
approximately, the administrative count plus non-covered employment:

$$Y^{\mathrm{NSA}}_{i,p^{\mathrm{M}}_{\beta-1}}(2,1,\beta)\approx U_{i,p^{\mathrm{M}}_{\beta-1}}+\nu_{i,p^{\mathrm{M}}_{\beta-1}}.$$

The gap between this benchmark and the prior estimate is distributed linearly
("wedged back") over the eleven preceding months, and months after March are
re-estimated from the new level. Benchmark restatements are therefore largely a
function of the administrative leg — they are **not** independent evidence.

(R4) *Knowability.*

$$\mathcal{I}(D)=\{\omega\in\mathcal{S}:\ v(\omega)\le D,\ p(\omega)<D,\ y(\omega)>0\}.$$

(R5) *Observation map* (C6–C8). For target node $i^{*}$,
$\mathcal{O}(D)=\Phi_{i^{*}}(\mathcal{I}(D))$ bundles:

- one survey growth vector per adjustment state, each with a per-observation
  print-ordinal index;
- one administrative growth vector, with a noise multiplier and an interior/boundary
  flag per observation.

(R6) *Target map* (C9). $h_{i^{*},p}=H_{i^{*}}(\mathcal{S})$ is computed on the
**uncensored** store.

A nowcast issued at $D$ conditions on $\mathcal{O}(D)$ and is scored against
$h_{i^{*},p}$ for months not yet first-published at $D$. The system is correct
only if:

- (R4) never admits a value that was unpublished at $D$; and
- $\Phi$ and $H$ share conventions wherever they are meant to (C7 against C9).

## Cross-component assumptions

1. **Common reference period.** Both legs count jobs in the pay period that
   includes the 12th of the month, dated as $p$ on day 12. The administrative
   program's three monthly counts per quarter use the same pay-period definition.
   *If this fails,* growth is phase-shifted between the two legs.
2. **Common units.** Administrative counts (jobs) are divided by 1000 to match the
   survey's thousands. Both sources count jobs, not persons. Levels are kept at
   published precision: survey levels are published in rounded thousands.
   *If this fails:* any revision smaller than the published precision is
   invisible, so two distinct prints can carry equal values.
3. **Common classification.** The administrative leg is mapped onto the survey's
   industry tree using:
   - one NAICS-2022 concordance for all years;
   - an ownership filter that reproduces the survey's private/government split;
   - two structural exceptions (C4).

   The survey's internal sector codes for trade and transportation are recoded to
   NAICS identifiers. A node's identity is the pair (level, code), because code 55
   names both a supersector (Financial activities) and a sector (Management of
   companies). *This fails if* NAICS 2017→2022 reclassification moved employment
   across the pulled cells for 2017–2021 reference months, or if the survey's
   ownership assignment differs from the administrative ownership code for some
   establishments.
4. **Stable universe gap** — relation (R2). Observed medians of $\rho_{i}$:

   | Node | Median $\rho_{i}$ | Note |
   |---|---|---|
   | Total private | ≈ −2.5% | |
   | Private services | ≈ −2.9% | |
   | Other Services | ≈ −22.5% | Driven by UI-exempt religious and membership organizations, which the survey includes and the census does not |
   | Total-nonfarm anchor | ≈ −1.8% | Shallower: the administrative total adds UI-covered agriculture and fully covered government |

   *If this fails* — through coverage law, program changes, or a shift in
   composition between covered and non-covered employers within a node —
   administrative growth picks up a spurious term $\Delta\log(1+\rho_{i,p})$ that
   is read as employment change.
5. **One dating convention.** Every row's $v$ comes from the calendar (C1),
   including rows whose values come from an external archive (C3). One clock
   decides knowability. *This fails where* the calendar is itself approximate:
   later survey ordinals are dated by a schedule rule, not by the release that
   actually carried them, and historically land −3 to +5 days off (C1).
6. **Conditional independence of observations.** Downstream, each survey and
   administrative growth observation is treated as an independent noisy
   measurement of latent growth, given the latent path. The store's design strains
   this in three places:
   - (a) SA and NSA survey observations of the same month come from the same sample
     and differ only by a seasonal component — and both are handed over;
   - (b) each survey cohort's benchmark splice month (C7) carries the wedge, which by
     (R3) is roughly (administrative-based level − prior estimate) — information
     the administrative leg also delivers;
   - (c) consecutive cohort growths share a level, so the error
     $e_{p}(r)-e_{p-1}(r)$ telescopes and induces first-order moving-average
     correlation within a cohort.

   *To the degree these dependencies are material,* information is counted twice
   and posteriors are overconfident.
7. **Single-vintage administrative leg with an ordinal-driven noise scale.**
   - The stored administrative value is the latest revision for bootstrapped
     history, but the first publication for quarters captured live.
   - In both cases the ordinal label is 0 and the noise multiplier is the
     first-publication one (C4, C8).

   *This fails* on two counts: as-of purity (the value can carry lookahead) and
   calibration (the noise scale does not match the value's actual revision state).
8. **Scope.** National geography only; reference months from 2017-01; the private
   tree plus a total anchor. Government, total service-providing, and seasonal
   adjustment are all outside. Nothing internal breaks, but this bounds the
   history available to calibrate C8 and the downstream model.

## Notation

| Symbol | Meaning | Domain / units |
|---|---|---|
| $s$ | Source leg | $\{\mathsf{S},\mathsf{A}\}$ |
| $\mathsf{S}$ | The monthly establishment survey (CES) | leg label |
| $\mathsf{A}$ | The quarterly administrative census of UI-covered establishments (QCEW) | leg label |
| $a$ | Adjustment state of a series | $\{\mathrm{NSA},\mathrm{SA}\}$; the administrative leg is NSA only |
| $\mathcal{T}$ | The private industry tree: total private → 2 domains (goods-producing; private service-providing) → 10 supersectors → sectors | rooted tree |
| $\mathcal{T}_{s}$ | Nodes carried by leg $s$. Survey: 29 (total private, 2 domains, 10 supersectors, 16 sectors). Administrative: 33 (adds sector rows for Logging, Construction, Information, Other Services) | subset of $\mathcal{T}$ |
| $i$, $j$ | Industry nodes; a node's identity is the pair (level, code) | $\mathcal{T}\cup\{i_{\mathrm{N}}\}$ |
| $i_{\mathrm{P}}$ | Root of $\mathcal{T}$: total private | node |
| $i_{\mathrm{N}}$ | Anchor node, all ownerships, outside $\mathcal{T}$: total nonfarm (survey) or total covered (administrative) | node |
| $i^{*}$ | Target node of a nowcast: $i_{\mathrm{P}}$ for the private track, $i_{\mathrm{N}}$ for the total track | node |
| $\operatorname{ch}(i)$ | Children of $i$ in $\mathcal{T}$ | set of nodes |
| $p$ | Reference month: the pay period including the 12th, dated at day 12 | monthly, $p\ge$ 2017-01 |
| $p^{\mathrm{M}}_{Y}$ | The March reference month of year $Y$ (the benchmark month) | month |
| $q(p)$ | Calendar quarter containing $p$ | $\{1,2,3,4\}$ |
| $m(p)$ | Position of $p$ within its quarter; $m=2$ is *interior*, $m\in\{1,3\}$ is *boundary* | $\{1,2,3\}$ |
| $v$ | Publication (vintage) date attached to a stored value | calendar date |
| $r$ | Print ordinal: survey first/second/third print; administrative revision count | survey $\{0,1,2\}$; administrative $\{0,\dots,K_{q}\}$, stored as $\{0\}$ |
| $K_{q}$ | Nominal number of revisions of administrative quarter $q$ | $K_{1}=4$, $K_{2}=3$, $K_{3}=2$, $K_{4}=1$ |
| $b$ | Provenance flag: $0$ = a real-time print from the monthly cycle; $1$ = a benchmark restatement of an already-printed month | $\{0,1\}$ |
| $\beta$ | Benchmark generation of a restatement: the year whose February release carried it | year |
| $z$ | Establishment-size cell: none, or a (scheme, bucket) pair (C5) | — |
| $y$ | Stored employment level | thousands of jobs, $>0$ |
| $\omega$ | One stored row $(s,a,i,p,v,r,b,z,y)$ | — |
| $\mathcal{S}$ | The store, a finite set of rows | — |
| $\mathcal{S}_{\mathsf{S}}$, $\mathcal{S}_{\mathsf{A}}$, $\mathcal{S}_{Z}$ | The store's survey, administrative, and size-cell parts | subsets of $\mathcal{S}$ |
| $\kappa(\omega)$ | Row identity for incremental maintenance: $(s,a,i,p,r,b,z)$ for a real-time print ($b=0$); a restatement ($b=1$) adds its date $v$, which identifies its generation $\beta$. Never includes $y$ | tuple |
| $\mathcal{N}$ | A batch of incoming rows | set of rows |
| $\mathcal{S}\sqcup_{\kappa}\mathcal{N}$ | Identity-keyed append: add the rows of $\mathcal{N}$ whose identity $\kappa$ is not already in $\mathcal{S}$ (defined in Composition) | set of rows |
| $\oplus$ | Calendar-month offset: $d\oplus n$ is the same day-of-month, $n$ months later | — |
| $E_{i,p}$ | True employment in the survey universe (all nonfarm payroll jobs) | thousands |
| $U_{i,p}$ | True employment in the administrative universe (UI-covered jobs) | thousands |
| $\nu_{i,p}$ | Non-covered employment added to administrative counts when the survey is benchmarked | thousands |
| $\rho_{i}$ | Definitional coverage residual $U_{i,p}/E_{i,p}-1$, assumed constant in $p$ | fraction, $<0$ |
| $\rho_{i,p}$ | The same residual allowed to vary by month | fraction |
| $\Delta$ | First difference across consecutive reference months: $\Delta f_{p}=f_{p}-f_{p-1}$ | operator |
| $Y^{a}_{i,p}(r,b,\beta)$ | Survey published level; $\beta$ appears only when $b=1$ | thousands |
| $Q_{i,p}$ | Administrative level of node $i$ after concordance | thousands |
| $c$ | An administrative source cell at the national area: (ownership code, aggregation level, industry code) | — |
| $n_{c,p}$ | Published administrative count for cell $c$, month $p$ | jobs |
| $\mathcal{C}(i)$ | Concordance: the set of cells summed to form node $i$ | set of cells |
| $\pi_{s}(p,r)$ | Publication-date function (C1) | date |
| $\pi^{\beta}_{\mathsf{S}}$ | Publication date of benchmark generation $\beta$ | date |
| $D$ | As-of date, always day 12 of a month | date |
| $\mathcal{I}(D)$ | Information set as of $D$ | subset of $\mathcal{S}$ |
| $k$ | Recency rank of month $p$ within one series of $\mathcal{I}(D)$; $k=1$ is the newest month | positive integer |
| $\hat{r}_{p}(D)$ | Ordinal selected for month $p$ at as-of $D$ | $\{0,1,2\}$ |
| $x^{a}_{i,p}(r,b)$ | Survey cohort log-growth, $\log Y^{a}_{i,p}(r,b)-\log Y^{a}_{i,p-1}(r,b)$ | log points |
| $x^{\mathsf{A}}_{i,p}$ | Administrative log-growth, $\log Q_{i,p}-\log Q_{i,p-1}$ | log points |
| $\tilde{x}_{i,p}$ | Within-release (headline) log-growth, $\log Y_{i,p}(0,0)-\log Y_{i,p-1}(1,0)$, both from the release that first publishes $p$ | log points |
| $h_{i,p}$ | Headline first-print change (C9) | thousands |
| $e^{a}_{i,p}(r)$ | Survey log-level error of ordinal $r$: $\log Y^{a}_{i,p}(r,0)-\log E_{i,p}$. Written $e_{p}(r)$ when the other indices are fixed. Likewise $Y$, $x$, and $e$ drop the superscript $a$ when the adjustment state is fixed | log points |
| $W_{\beta}$ | Benchmark wedge of generation $\beta$, as it enters a cohort's splice month | thousands |
| $\lambda_{q,r}$ | Administrative noise multiplier for quarter $q$, ordinal $r$ | $\ge1$ |
| $\eta_{r}$ | Boundary-month inflation factor, applied from 2020-01 | $\ge1$ |
| $\mu_{r}$ | Nominal survey noise multiplier (reference table; not imposed) | $\ge1$ |
| $\sigma^{\mathsf{A}}_{\mathrm{int}}$, $\sigma^{\mathsf{A}}_{\mathrm{bdy}}$ | Base scales of administrative growth errors for interior and boundary months (estimated downstream) | log points |
| $\sigma^{a}_{r}$ | Scale of survey growth errors for ordinal $r$ (estimated downstream) | log points |
| $\mathcal{O}(D)$ | Observation bundle handed to the model at $D$ | — |
| $\Phi_{i}$, $H_{i}$ | Observation map and target map for node $i$ | maps |
| $\delta$ | Pairing tolerance for same-release partners (C9) | 15 days |
| $\gamma$ | Plausibility window for archive first appearances (C3) | ≈ 70 days |

## Per-component descriptions

### C1 — Publication calendar (the knowability clock)

#### Notation

Uses the shared table, plus:

| Symbol | Meaning | Domain / units |
|---|---|---|
| $\pi^{\mathrm{lag}}_{s}(p,r)$ | Fallback publication date from a nominal lag table | date (first of a month) |

#### Problem formulation and data-generating story

Every stored value must carry the date it became public, because the as-of
operator (C6) decides knowability by comparing $v$ with $D$ and nothing else. BLS
publishes an archive of release schedules:

- one survey release per month, normally the first Friday, carrying the first
  print of the prior month plus revisions to the two months before it;
- one administrative release per quarter, about five to six months after the
  quarter ends.

The quantity to estimate is the function $\pi_{s}(p,r)$: the date on which ordinal
$r$ of month $p$ from source $s$ was released. For benchmark restatements it is
$\pi^{\beta}_{\mathsf{S}}$.

#### Estimation / inference procedure

1. **Survey first print.** $\pi_{\mathsf{S}}(p,0)$ is the actual release date of
   the release that first published $p$, taken from the archived schedule (2008
   onward). Months not covered use a first-Friday-of-the-next-month rule with
   holiday adjustment.

   One special case is overridden by hand. During the 2025 federal shutdown,
   October 2025 never had its own release; its first print came out together with
   November's in a delayed release. That month is assigned that release's date.
2. **Survey later ordinals.**
   $\pi_{\mathsf{S}}(p,r)=\pi_{\mathsf{S}}(p,0)\oplus r$ for $r\in\{1,2\}$. This is
   a *schedule rule*, not a lookup of the release that actually carried the print.
   Structurally, that release is the one first-publishing month $p+r$.
3. **Benchmark restatements.** $\pi^{\beta}_{\mathsf{S}}$ is the release date of
   the first print of January of year $\beta$, which is when the annual benchmark
   for March of year $\beta-1$ is published.
4. **Administrative first publication.** $\pi_{\mathsf{A}}(p,0)$ is the actual
   release date for quarter $q(p)$, taken from the archived schedule (from 2007-Q3
   onward). Otherwise a lag rule applies: 5 months after quarter end for Q1–Q3 and
   6 months for Q4 on the modern schedule (2016 onward), 7 months before that.

   Nominal later dates $\pi_{\mathsf{A}}(p,0)\oplus r$ are defined but unused,
   because only $r=0$ is stored (C4).
5. **Fallback.** If the calendar is unavailable, $\pi^{\mathrm{lag}}_{s}$ is
   returned: the first day of the month a fixed number of months after the
   reference period.
   - Survey: 1, 2, and 3 months for $r=0,1,2$; 13 months for a benchmark.
   - Administrative: a lag per quarter and ordinal.

#### Assumptions and limitations

1. The archived schedule is complete and correct over the store's horizon. *If it
   is not,* the fallback supplies first-of-month dates. These are **earlier** than
   the real release, so they admit values too early (optimistic knowability).
   Survey releases usually precede day 12, so the survey is usually safe. The
   administrative leg is not guaranteed safe.
2. Later survey ordinals are dated by schedule rule. Historically the stamps are
   off by −3 to +5 days, and only 20 of 271 checked first prints share an exact
   date with their same-release second-print partner. At day-12 horizons this
   rarely flips a knowability decision, but it forces C9 to use a tolerance window
   when pairing prints from one release.
3. The rule assumes exactly one release per month, each carrying one new first
   print. Shutdown-compressed schedules break this. The one known case is
   overridden by hand; future cases need the same treatment.

#### Evaluation criteria

- **Coverage:** the fraction of stored $(p,r)$ dated by exact lookup rather than by
  fallback. The target is 100% over the store's horizon.
- **Agreement:** how closely the schedule-derived later-ordinal stamps match the
  structurally correct stamp $\pi_{\mathsf{S}}(p+r,0)$. Report the share that
  match exactly and the distribution of day errors.
- **Invariance:** no as-of decision at any day-12 horizon should change when
  schedule-derived stamps are replaced by structural ones.

#### Open questions for the reviewer

1. Should later ordinals be dated structurally — by the release that carried them,
   $\pi_{\mathsf{S}}(p+r,0)$ — instead of by schedule rule? Is there a better
   primary source of release timestamps for historical revisions?
2. The fallback dates at the first of the month, which errs toward admitting
   values early. Would a knowability-conservative fallback (the latest plausible
   release date) be the better default?

### C2 — Survey print reconstruction

#### Notation

Uses the shared table only. This component populates $Y^{a}_{i,p}(r,b,\beta)$
with dates $\pi_{\mathsf{S}}(p,r)$ and $\pi^{\beta}_{\mathsf{S}}$.

#### Problem formulation and data-generating story

For each series (a node and an adjustment state), the survey publishes a first
print of month $p$ in the release that follows $p$. It publishes second and third
prints in the next two monthly releases; these revise the estimate as more sample
reports arrive. Conceptually,

$$\log Y^{a}_{i,p}(r,0)=\log E_{i,p}+e^{a}_{i,p}(r),$$

with error variance expected to shrink in $r$.

Once a year, the February release re-bases the published history on a new
benchmark (R3):

- **NSA levels** are restated from April two years earlier onward, by
  wedge-back and re-estimation. A month is typically restated by one or two
  successive benchmarks.
- **SA levels** are restated over several years, because seasonal factors are
  re-estimated. A month can be restated by many successive benchmarks — up to nine
  distinct restatements per month in the stored SA history.

The same release also carries three real-time prints, all already on the new
basis: the first print of January, the second print of December, and the third
print of November.

BLS publishes this history as a vintage-history ("triangle") matrix per series.
Each row is a monthly release, labeled by the reference month whose first print
it carries. Each column is a reference month. Cell (release, $p$) is the level of
$p$ as published in that release.

The quantity to estimate is the set of as-published values: the three real-time
prints $Y(0,0)$, $Y(1,0)$, $Y(2,0)$, plus one restatement $Y(2,1,\beta)$ for every
benchmark generation $\beta$ that changed the month's value. Each comes with its
publication date.

#### Estimation / inference procedure

1. **Real-time prints.** For each column $p$, start at the release labeled $p$.
   The first three non-null cells, reading down, become $(r,b)=(0,0),(1,0),(2,0)$,
   dated $\pi_{\mathsf{S}}(p,r)$.
2. **Benchmark restatements.** For each year $\beta$ from the year after $p$'s
   year up to the latest release year, read cell (January-$\beta$ release, $p$). Emit a row
   $(r,b,\beta)=(2,1,\beta)$, dated $\pi^{\beta}_{\mathsf{S}}$, whenever the value
   differs from the previously emitted restatement; the first value is always
   emitted. The value and the date come from the **same** release, so no row
   carries a value earlier than it was published. Rows whose date is after the
   build date are dropped.
3. **Taxonomy.** Each published series is mapped to its node. Survey-internal
   sector codes are recoded to NAICS identifiers (wholesale, retail, and
   transportation). Government and total service-providing series are discarded;
   the total-nonfarm series becomes the anchor $i_{\mathrm{N}}$. Both adjustment
   states are built by the same rules and share the same cohort set and dates.
4. **Coverage.** Reference months from 2017-01 onward.

$b$ is **provenance-keyed, not basis-keyed.** $b=1$ means "restated by a
benchmark after the month's real-time print cycle", not "on a post-benchmark
basis". The three real-time prints published inside a benchmark release are
already on the new basis but keep $b=0$. This produces the once-a-year basis
change inside every $b=0$ cohort that C7 analyzes.

#### Assumptions and limitations

1. Reading the first three non-null cells as the three real-time prints assumes
   the matrix records every release and that each release carries exactly one new
   first print. A missing release, or a release carrying two months' first prints
   (the 2025 shutdown), shifts the ordinals.
2. Values are published in rounded thousands, so revisions smaller than the
   rounding are invisible. Restatements are emitted only when the value changes,
   so "no row for $\beta$" can mean either "restated to an identical value" or
   "not restated". That is harmless for levels, but lossy as a record of which
   benchmarks touched a month.
3. The identity $\kappa$ records a restatement's generation only through its date
   $v$; there is no explicit $\beta$ field. Incremental maintenance keeps every
   generation distinct as long as each generation keeps a single date. A
   restatement re-sent under a different date — for example after a calendar
   correction — would register as a new generation rather than as a conflict.
4. The basis of each real-time print is not recorded. A reader cannot tell which
   benchmark basis a $b=0$ print was published on without reconstructing it from
   dates.
5. The bulk files currently end at the February 2026 release. Everything later
   depends on C3.

#### Evaluation criteria

- **Same-source reproduction.** Every stored value equals the literal matrix cell,
  within 0.5 thousand and with no relative slack, across all four cohort types.
- **Consistency with a prior independent store.** Hard criterion on the
  benchmark-free cohorts $(0,0)$ and $(1,0)$: 0 of 2,520 overlapping values
  diverged. Soft criterion on the benchmark cohorts, where the prior store was
  shown (against the primary matrix) to carry a lookahead mis-dating.
- **External ground truth.** Reconstructed first prints of total nonfarm were
  compared with the real-time archive's initial-release series in a 15-month
  spot-check: 14 matched exactly. The exception (April 2020) differed by 0.18%.
- **No-lookahead property.** No restatement is dated before its benchmark release.

#### Open questions for the reviewer

1. Should every real-time print also carry the benchmark basis it was published on
   (a basis index alongside $b$)? That would let downstream consumers build
   basis-consistent growth without guessing from dates (see C7).
2. Is "one row per distinct restated value" the right granularity? Or should the
   store record every benchmark generation, whether or not the value changed?

### C3 — Frontier extension

#### Notation

Uses the shared table, plus $\gamma$ (plausibility window) and $\mathcal{N}$
(incoming batch).

#### Problem formulation and data-generating story

The bulk vintage-history files stop at a fixed release; today that is the
February 2026 benchmark release. The store has to reach the publication frontier
between rebuilds. Two sources can supply it, and their semantics differ:

- **(a) A real-time archive** that snapshots each published series at every
  release. Each archived vintage holds the whole published history as of that
  vintage date. But a series' **first** archived vintage also carries its entire
  back-history. As a result, a naive "first appearance" can mislabel a value
  published years later as a first print. One service-sector aggregate first
  appears in the archive 2,984 days after its reference month, against 37 days for
  the headline total.
- **(b) The current published snapshot.** This holds one value per
  (node, month, adjustment) as published *now*, with no revision history.

For the administrative leg, the frontier is the newest quarter whose first
publication is at or before $D$.

#### Estimation / inference procedure

**Archive substitution (survey).**

1. For each node and adjustment state, resolve an archive series identifier.
   Aggregates exist only under legacy aliases; fine sectors use systematic
   identifiers. Verify each series' title and adjustment against the node's
   concept before use. Verification is a hard requirement: two alias mappings were
   found to be wrong.
2. Fetch all archived vintages. Order the vintages by date. The 1st, 2nd, and 3rd
   *appearances* of month $p$ become $(0,0)$, $(1,0)$, $(2,0)$, taken as
   published. There is no value deduplication, because a revision below published
   precision leaves the value unchanged but is still a distinct print.
3. **Plausibility guard:** accept a first appearance as a first print only if its
   vintage date lies within $\gamma$ of $p$.
4. Keep only cohorts with $\pi_{\mathsf{S}}(p,r)$ after the store's current
   frontier and not after today.
5. **Take values from the archive but dates from the calendar (C1).** Every row in
   the store then shares one dating convention.

**Live capture (both legs).**

- **Survey.** Triggered by release-feed events or on a schedule. At run date $D$,
  fetch the current snapshot. Label each month with the latest calendar
  $(v,r)$ in each benchmark track: on a benchmark release day, one month then
  yields both its ordinary second print and its restatement. Keep rows with
  $v\le D$ and append. This path covers the anchor nodes and supersectors; domains
  and sectors extend only through archive substitution.
- **Administrative.** Find the newest quarter with $\pi_{\mathsf{A}}(\cdot,0)\le D$.
  If any month of it is already stored, stop. Otherwise fetch that quarter, run the
  concordance (C4) and, for Q1, the size cross-product (C5), then append with
  $r=0$.

**Maintenance.** Rows are appended by $\mathcal{S}\sqcup_{\kappa}\mathcal{N}$. A row whose
identity already exists with a different level is reported for human review and
never applied. Every step is idempotent: re-running a capture appends nothing.

#### Assumptions and limitations

1. **Live labeling assumes timely capture.** Labeling a snapshot value with the
   "latest ordinal per calendar" assumes the capture runs between consecutive
   releases. A late capture can store a later print under an earlier ordinal's
   label.
2. **Administrative live capture freezes the first publication.** The quarter is
   captured once, with its genuine first-publication value, and is never updated
   by later revisions until the next rebuild. So in the administrative leg, $r=0$
   means "first publication" for live-captured quarters but "latest value" for
   bootstrapped quarters — two meanings under one label (cross-component
   assumption 7).
3. **Archive and bulk values are close but not identical.** On the 2017+ overlap
   they agree on about 98% of values; the residual falls at benchmark boundaries
   and COVID months. At the seam, the first-written value wins and any divergence
   is only reported.
4. **Live labeling records only a month's first restatement.** The calendar dates
   one restatement per month, at its first benchmark, so the live leg stamps every
   restatement it captures with that date. A month's first restatement is appended
   correctly. A later benchmark's restatement of an older month arrives under that
   month's existing first-generation identity, so it is reported as a conflict and
   never applied; later generations enter only through a rebuild.

#### Evaluation criteria

- **Oracle reproduction.** Archive first appearances reproduce the archive's own
  initial-release series exactly: 281 of 281 months for long-history series, and
  183 of 183 for series whose archive begins in 2011.
- **Agreement with bulk-built cohorts** on the overlap: about 98%, with every
  divergence explained (benchmark boundary or COVID month).
- **Idempotence.** A second run appends zero rows.
- **Conflicts.** The count of conflict reports is recorded, and each one is
  adjudicated.

#### Open questions for the reviewer

1. Should frontier rows take the archive's **actual** vintage dates instead of
   calendar dates, trading one uniform convention for per-row truth?
2. What should the administrative revision policy be for live capture? Options:
   capture every revision as a new ordinal; overwrite with the latest value; or
   freeze the first publication (current behavior).

### C4 — Administrative-census concordance

#### Notation

Uses the shared table (in particular $c$, $n_{c,p}$, $\mathcal{C}(i)$, $Q_{i,p}$,
$\rho_{i}$, $K_{q}$).

#### Problem formulation and data-generating story

For every establishment covered by state UI or the federal-employee program, the
administrative program counts the jobs in the pay period that includes the 12th of
each month. It publishes these counts quarterly: three monthly counts per quarter,
by area, ownership, aggregation level, and industry.

Its universe is UI-covered jobs, $U$. The survey's universe is all nonfarm payroll
jobs, $E$. By (R2) the two differ definitionally, and the survey's benchmark is
built from $U$ plus non-covered employment (R3).

Each quarter's values are revised in later releases of the same year, $K_{q}$
times nominally. But **per-industry revision history is not published**: the
public interface serves only current values, and revision history exists only for
national totals.

The quantity to estimate is $Q_{i,p}$ for every $i\in\mathcal{T}_{\mathsf{A}}$
plus the total-covered anchor, expressed on the survey's taxonomy.

#### Estimation / inference procedure

1. **Cells.** Use the national area only.
   - For the private tree, use private ownership. This removes government-owned
     establishments that sit inside otherwise-private industries (the postal
     service, public schools, public hospitals, municipal utilities) and so
     reproduces the survey's private/government split without any carve-out.
   - For the anchor, use the total-covered aggregate (all ownerships, all
     industries).
2. **Sector leaves.**
   - 17 sectors are direct pulls at the national-by-NAICS-sector level. This
     includes the range-coded sectors: retail 44–45 and transportation 48–49.
   - Logging (NAICS 1133, 4-digit) stands in for sector "11".
   - Durable goods is the sum of 10 manufacturing 3-digit subsectors; nondurable
     goods is the sum of the remaining 11.
3. **Supersectors.** Nine are direct pulls of the administrative supersector
   aggregate. **Exception:** Mining and Logging = Mining (21) + Logging (1133). The
   administrative natural-resources aggregate includes all of agriculture, but the
   survey carries only logging.
4. **Domains and root.**
   - Goods-producing = the sum of supersectors 10, 20, 30.
   - Private service-providing = the sum of supersectors 40, 50, 55, 60, 65, 70,
     80.
   - Total private = goods + services.

   The administrative domain aggregates are deliberately not used, because they
   fold in unclassified and public-administration cells.
5. **Monthly expansion.** Each quarter's three monthly counts become months
   $m=1,2,3$ of $q$, dated day 12, and are converted with
   $Q_{i,p}=\tfrac{1}{1000}\sum_{c\in\mathcal{C}(i)}n_{c,p}$. Every sum is over a
   measure, never over a rate.
6. **Per-vintage aggregation.** Every sum is taken within one publication vintage;
   a sum never mixes vintages.
7. **The single-vintage decision.** Per-industry revision history is unavailable,
   so each $(i,p)$ is stored **once**, with $r=0$ and $v=\pi_{\mathsf{A}}(p,0)$
   (the first-publication date) but carrying the value current at acquisition (the
   latest revision). Revision uncertainty is carried by the noise schedule (C8),
   not by stored revision rows.

   A rejected alternative was to synthesize per-industry vintages by scaling
   industries with the national total's published revision ratios.
8. **Classification.** One NAICS-2022 concordance is applied to every year.

#### Assumptions and limitations

1. **Value lookahead.** At as-of $D$, a bootstrapped month's value reflects every
   revision published up to acquisition — some of them after $D$. For a month
   whose first publication precedes $D$, the size of this per-industry lookahead is
   unquantified. It is bounded by the magnitude of administrative revisions, which
   is measurable only at the national total.
2. **Mixed semantics** once live capture begins (see C3, limitation 2).
3. **Universe gap.** Relation (R2) is assumed stable. The anchor maps total
   covered (which includes UI-covered agriculture) onto total nonfarm (which
   excludes farms); its residual is shallower than the private residual.
4. **Classification drift.** A single NAICS-2022 concordance is harmless at these
   aggregation levels only if the 2017→2022 changes stay within the pulled cells.
   This has not been verified cell by cell.
5. **Shared within-quarter errors.** Monthly counts within a quarter come from one
   report per establishment, so their errors are correlated within the quarter.
   The three months are not independent draws.

#### Evaluation criteria

- **Same-source reproduction.** Reconstructed aggregates equal the published
  administrative aggregates to within 0.05 thousand (50 jobs), with **no relative
  slack**. A relative tolerance of $10^{-4}$ would admit about 13,000 jobs at the
  total-private level.
- **Definitional-residual bands.** For each monitored series, compute
  $Q_{i,p}/Y^{\mathrm{NSA}}_{i,p}-1$ against the survey's latest published
  (benchmark-restated) level. Exclude 2020–2021, and exclude implausibly collapsed
  months, but only inside a date-scoped window at the incomplete frontier. The
  median over the remaining months must fall within these per-series bands:

  | Series | Expected median | Band (half-width) |
  |---|---|---|
  | Total private | −2.5% | ±2 pp |
  | Private services | −2.9% | ±2 pp |
  | Other Services (supersector and sector) | −22.5% | ±8 pp |
  | Total anchor | −1.8% | ±1.2 pp |

  The bands are per-series by design. A uniform band wide enough for the −22.5%
  series would admit a 0% residual on the shallow series — the exact signature of
  a coverage bug that erases the definitional gap. For the same reason, the anchor
  band is narrower than the anchor's own magnitude. Three further checks are hard
  failures:
  - a positive median beyond +1 pp;
  - any single clean month more than 15 pp below its expected residual (a median
    would absorb a one-month collapse);
  - a series left with no clean months after exclusions.
- **Additive closure (R1).** Holds for NSA levels within 1.0 thousand.
- **Re-seeding.** The expected residuals are empirical. They must be re-seeded
  whenever the concordance or the covered universe changes.

#### Open questions for the reviewer

1. Is storing the latest value under a first-publication stamp (and letting C8
   inflate its noise) defensible? The alternatives: synthetic per-industry vintages
   from national-total revision ratios; modeling administrative revisions as a
   latent process; or restricting the administrative leg to values provably
   knowable at $D$.
2. Should $\rho_{i}$ be modeled as time-varying — for example, by estimating
   non-covered employment from the survey's benchmark restatements — instead of
   being assumed constant?

### C5 — Establishment-size cross-product

#### Notation

Uses the shared table, plus:

| Symbol | Meaning | Domain / units |
|---|---|---|
| $u$ | Native establishment size class, by March employment: 1–4, 5–9, 10–19, 20–49, 50–99, 100–249, 250–499, 500–999, 1000+ | $\{1,\dots,9\}$ |
| $\mathcal{G}$ | Size schemes: total (1 bucket), small (3 buckets), medium (5 buckets), large (9 buckets = the native classes) | set |
| $M_{g,t}$ | Native classes in bucket $t$ of scheme $g$ | subset of $\{1,\dots,9\}$ |
| $\chi_{c,u,p}$ | Withheld indicator: the cell failed confidentiality rules and was published as zero | $\{0,1\}$ |

#### Problem formulation and data-generating story

For first-quarter data only, the administrative program publishes employment by
establishment size class. Each establishment is classed by its March employment.
Cells that fail confidentiality rules are withheld. The unsuppressed all-sizes
totals remain available from the aggregates used in C4.

The quantity to estimate is, for each node and each Q1 month, the employment in
every bucket of every scheme, plus an all-sizes total consistent with (R1). The
current model does not consume this dimension, and no planned consumer remains.

#### Estimation / inference procedure

1. Pull national private cells by native size class from the size tables. Use only
   the by-industry-detail aggregation family: a parallel family carries the same
   industry codes and would double-count.
2. Drop withheld cells ($\chi=1$) — their zero is not a real zero. Apply the same
   concordance $\mathcal{C}(i)$ separately within each native class.
3. Roll up by nesting:
   - **medium:** $\{1\text{–}4\}$, $\{5\}$, $\{6\}$, $\{7\}$, $\{8,9\}$;
   - **small:** $\{1\text{–}5\}$, $\{6,7\}$, $\{8,9\}$;
   - **total:** all nine classes.
4. **Override** the all-sizes bucket's value with the unsuppressed all-sizes level
   from C4. The bucket sum drops withheld cells, so it undercounts — unevenly by
   industry, which would break (R1) at Q1 months. Individual buckets are *not*
   forced to sum to the override: under suppression they legitimately do not.
5. Q1 months carry only size rows; no separate unsized row is stored. The all-sizes
   series is therefore selected as "unsized, or the total bucket".

#### Assumptions and limitations

1. A size class assigned from March employment is applied to January and February.
2. Size is measured at the establishment level, not the firm level.
3. Dropping withheld cells biases every bucket downward, unevenly by industry and
   size. The bias is concentrated in fine sectors (manufacturing subsectors,
   logging); the supersector level is unsuppressed.
4. Size data exist for Q1 only, so there is no within-year size dynamics.

#### Evaluation criteria

- The all-sizes Q1 level equals the C4 level exactly.
- No size rows appear outside Q1.
- The headline is never double-counted.
- **Diagnostic only:** for each supersector, each Q1 all-sizes level should be
  within 5% of the interpolation of its calendar-adjacent non-Q1 neighbors.

#### Open questions for the reviewer

1. Should withheld cells be imputed — for example, by constrained raking of the
   buckets to the unsuppressed totals — instead of dropped?

### C6 — As-of information-set operator

#### Notation

Uses the shared table (in particular $D$, $\mathcal{I}(D)$, $k$, $\hat{r}_{p}(D)$,
$\mathcal{O}(D)$).

#### Problem formulation and data-generating story

A real-time analyst at $D$ sees, for each series:

- the newest month at its first print;
- the month before at its second print;
- older months at their third print — or at a restated level, if a benchmark has
  intervened;
- the administrative counts published by $D$.

The quantity to estimate is (a) the information set $\mathcal{I}(D)$ and (b) a
single observation per (series, month), matching the prints an analyst would use.
The design choice is to use the **real-time diagonal** of the revision triangle,
not the full triangle.

#### Estimation / inference procedure

**Layer 1 — the information set and the diagonal.**

1. Form $\mathcal{I}(D)$ by (R4), restricted to national geography, all-sizes
   rows, and real-time prints: benchmark restatements ($b=1$) are masked, per the
   model's rule that benchmark information enters only through the
   administrative leg and annual pins.
2. Compute cohort growth on $\mathcal{I}(D)$ (C7) **before** any selection. The
   first month of each cohort has no growth and drops out. So the store's first
   reference month, 2017-01, never carries a survey observation.
3. Within each survey series $(a,i)$, rank months by recency. $k$ is a dense rank,
   with $k=1$ the newest month. Then select:

   $$\hat{r}_{p}(D)=\begin{cases}0 & k=1\\ 1 & k=2\\ 2 & k\ge 3\end{cases},\qquad b=0.$$

   The rule never prescribes a benchmark restatement, and step 1 has already masked
   them, so none can be selected. Benchmark-quality information is meant to enter
   only through the administrative leg. A fallback applies to any month with no
   prescribed row: it takes that month's highest available print ordinal. A month
   with no print at all is not filled. If it is interior, step 5 rejects it as a
   gap.
4. **Administrative leg:** a quarter-dependent map from rank to revision
   (inherited from a multi-vintage design), with a fallback to the highest
   available revision. Under C4's single-vintage decision, every month resolves to
   its only stored row.
5. **Fail-fast checks.** Selection stops with an error unless all of these hold:
   - exactly one row per (series, month);
   - no interior gaps in the month sequence;
   - every level positive and finite;
   - every growth finite.

   A warning, not an error, is raised when a survey series lacks exactly one first
   print and exactly one second print.

**Layer 2 — extraction for target node $i^{*}$.**

6. Re-apply $v\le D$ as a defensive check, then restrict to $i^{*}$. The model's
   monthly grid is the set of months at which any source observes $i^{*}$.
7. **Survey.** For each adjustment state, each month's observation is the selected
   growth, and its ordinal index is $\hat{r}_{p}(D)$. Ordinals are re-indexed to
   the contiguous set actually present, so the model estimates no scale for an
   absent ordinal. Rows marked as restatements are excluded here as well (defense
   in depth: layer 1 already masks them).
8. **Administrative.** The observation is the single growth per month, plus the
   multipliers from C8 and the interior/boundary flag $m(p)$.
9. Other inputs (cyclical indicators) are censored by fixed
   publication lags and are outside this description.
10. The output $\mathcal{O}(D)$ is deterministic. It is pinned by a content hash
    over the arrays and metadata, never over serialized file bytes.

#### Assumptions and limitations

1. **Rank stands in for ordinal.** Equating rank with print ordinal requires
   exactly one new month per release. A shutdown-compressed schedule leaves an
   interior hole in the as-of slice. At $D$ = 2026-01-12 the gap check fails, and
   this is treated as an expected failure rather than repaired.
2. **The day-12 horizon** assumes the release carrying the prior month's first
   print happens before day 12 of the as-of month. Ordinary schedules satisfy this;
   delayed releases do not.
3. **The diagonal discards information by design:**
   - the earlier prints of every month at $k\ge3$;
   - every benchmark restatement.

   Deep history enters the model as third prints on their *original* basis. The
   model never sees the survey's own restated history.
4. **Growth is computed before selection.** So the $k=1$ observation is the
   difference of two first prints from two different releases (C7).
5. **The administrative rank rule is inert.** It is indexed by month rank, while
   administrative revisions happen by quarter. It would be ill-posed for a genuinely
   multi-vintage administrative store; under the single-vintage decision it has no
   effect.
6. **Restatement cohorts are not growth series.** A restatement cohort ($b=1$) can
   hold several benchmark generations of the same month. Differencing it would mix
   within-month gaps between generations with genuine month-on-month changes, so
   restatements get no cohort growth at all (C7, limitation 4). Layer 1 masks them
   (step 1). Outside the as-of operator, the unconditioned panel keeps each month's
   latest restatement as a level only.

#### Evaluation criteria

- **No lookahead.** Every selected row has $v\le D$. This should be tested as a
  property over random $D$.
- **Diagonal structure.** Exactly one first print and one second print per survey
  series.
- **Restatement masking.** No as-of output contains a benchmark restatement, and no
  output depends on the stored order of a month's benchmark generations.
- **Integrity.** One row and one vintage per (series, month); no non-positive
  levels.
- **Determinism.** The same $D$ gives an identical content hash.
- **Regression stability.** The as-of output stays stable against a pinned
  baseline, and is re-baselined only deliberately, when a correctness change lands.

#### Open questions for the reviewer

1. Should selection be driven by **release events** (the ordinal each row actually
   carries at $D$) instead of by recency rank? Event-driven selection survives
   irregular schedules.
2. Should benchmark restatements enter as observations of $E$ with their own error
   scale, instead of relying on the administrative leg alone to carry benchmark
   information? (See system question 2.)

### C7 — Growth-observation construction (the cohort convention)

#### Notation

Uses the shared table (in particular $x^{a}_{i,p}(r,b)$, $\tilde{x}_{i,p}$,
$e^{a}_{i,p}(r)$, $W_{\beta}$).

#### Problem formulation and data-generating story

The downstream model observes growth, not levels. So a convention has to define
which two levels are differenced. BLS announces
$\tilde{x}_{i,p}$: month $p$'s first print differenced against month $p-1$'s
second print, **both taken from the release that first publishes $p$**. The store
instead supplies the **revision-cohort** growth $x^{a}_{i,p}(r,b)$: consecutive
months at the same ordinal and provenance. That difference is taken across **two
different releases**.

#### Estimation / inference procedure

1. **Survey.** For each (adjustment, node, ordinal, provenance) cohort, sort by $p$
   and set $x^{a}_{i,p}(r,b)=\log Y^{a}_{i,p}(r,b)-\log Y^{a}_{i,p-1}(r,b)$. This is
   done on $\mathcal{I}(D)$ **before** selection (C6).
2. **Administrative.** $x^{\mathsf{A}}_{i,p}=\log Q_{i,p}-\log Q_{i,p-1}$, on the
   single vintage.
3. **Identity linking the two conventions.** For the first print:

   $$x_{i,p}(0,0)=\tilde{x}_{i,p}+\big[\log Y_{i,p-1}(1,0)-\log Y_{i,p-1}(0,0)\big].$$

   Cohort growth is the headline plus the revision to $p-1$ between its first and
   second prints.
4. **Error semantics (the rationale).** Cohort growth has error
   $e_{p}(r)-e_{p-1}(r)$: one error process per ordinal. That is what gives a
   per-ordinal scale $\sigma^{a}_{r}$ (C8) a coherent meaning. The headline mixes
   ordinals: $e_{p}(0)-e_{p-1}(1)$.
5. **The benchmark splice.** Each $b=0$ cohort changes basis at exactly one
   reference month per year. That is the month published inside the benchmark
   release: January for the first-print cohort, December for the second, November
   for the third. The splice month's growth absorbs the whole wedge $W_{\beta}$.

   Measured on the pre-rebuild store (national total nonfarm, SA, 2003–2026, 271
   months with both conventions available):
   - cohort first-print growth differs from the published headline by more than
     100,000 jobs in 19% of months, and by more than 50,000 in 45%;
   - at $D$ = 2025-02-12, the three newest survey observations are −449,000
     (November, third print), −354,000 (December, second print), and −467,000
     (January, first print) — one benchmark wedge counted three times;
   - because $k\ge3$ selects original third prints, every as-of set carries a
     permanent wedge-sized third-print observation each November.

   The rebuild keeps the convention unchanged.

#### Assumptions and limitations

1. The benchmark basis is assumed constant within a cohort. It is not: the basis
   changes once a year in each cohort. The wedge enters as a large observation
   under a Normal likelihood and is absorbed into $\sigma^{a}_{r}$, which inflates
   the estimated noise for every observation of that ordinal.
2. For seasonally adjusted series, the splice also carries the re-estimation of
   seasonal factors.
3. Input and target use different conventions. The model is fed cohort growth but
   scored against the headline change (C9). It is therefore asked to predict a
   quantity whose error structure differs from the one its likelihood assumes.
4. For restatement cohorts ($b=1$) the definition is ill-posed, because one month
   can carry several benchmark generations (C6, limitation 6). Restatements are
   therefore given no cohort growth. A within-generation convention, which
   differences each restatement against the prior month as of the same benchmark
   release, would be well-defined. It is not adopted, because the model does not
   consume restatements as growth observations (C6, open question 2).

#### Evaluation criteria

- Cohort growth reproduces differences of stored levels exactly.
- A headline reconstruction from the same levels reproduces published headline
  changes: +73,000 (July 2025), +143,000 (January 2025), and +130,000 (January
  2026, a benchmark month).
- The frequency and size of cohort-versus-headline gaps are tracked as a standing
  diagnostic.

#### Open questions for the reviewer

1. Which convention should the model observe?
   - revision-cohort (current);
   - within-release headline;
   - **basis-consistent cohort**: difference only within one benchmark basis, and
     at splice months either drop the observation or subtract the known wedge.
2. The wedge is observable at the benchmark release, from the restatements.
   Should it instead be modeled as a known intervention (a level shift with a known
   date and magnitude)?

### C8 — Measurement-scale schedule

#### Notation

Uses the shared table (in particular $\lambda_{q,r}$, $\eta_{r}$, $\mu_{r}$,
$\sigma^{\mathsf{A}}_{\mathrm{int}}$, $\sigma^{\mathsf{A}}_{\mathrm{bdy}}$,
$\sigma^{a}_{r}$, $m(p)$), plus:

| Symbol | Meaning | Domain / units |
|---|---|---|
| $\varsigma^{\mathsf{A}}_{p}$ | Effective standard deviation of administrative growth observation $p$ | log points |

#### Problem formulation and data-generating story

A print that will still be revised is noisier than a final one. The data layer
decides how much of that heteroskedasticity to hand over as **fixed** structure,
and how much to leave for the model to estimate.

- **Survey:** everything is left to estimation, indexed by ordinal.
- **Administrative:** fixed multipliers are imposed on an estimated base scale.

#### Estimation / inference procedure

1. **Survey.** The data layer supplies each observation's ordinal index. The model
   estimates a separate $\sigma^{a}_{r}$ for each ordinal and each adjustment
   state. A nominal reference schedule $\mu_{r}$ = 3.0, 2.0, 1.5 for $r$ = 0, 1, 2
   (relative to a benchmarked 1.0) exists but is **not imposed**.
2. **Administrative.** Each observation's standard deviation is

   $$\varsigma^{\mathsf{A}}_{p}=\sigma^{\mathsf{A}}_{m(p)}\cdot\lambda_{q(p),r}\cdot\big(\eta_{r}\ \text{if}\ p\ge\text{2020-01 and}\ m(p)\ne2,\ \text{else}\ 1\big),$$

   Here $\sigma^{\mathsf{A}}_{m(p)}$ is the interior scale for $m=2$ and the
   boundary scale otherwise. Both are estimated downstream. The multipliers scale
   the standard deviation, not the variance:

   | Quarter | $r=0$ | $r=1$ | $r=2$ | $r=3$ | $r=4$ |
   |---|---|---|---|---|---|
   | Q1 | 25 | 20 | 15 | 5 | 1 |
   | Q2 | 17 | 4 | 1.2 | 1 | — |
   | Q3 | 17 | 4 | 1 | — | — |
   | Q4 | 17 | 1 | — | — | — |

   $\eta_{r}$ = 5.0, 3.5, 2.0 for $r$ = 0, 1, 2, and 1 otherwise.
3. **Calibration, as documented.** $\lambda_{q,r}$ is the ratio of revision
   root-mean-square error at ordinal $r$ to that of the final vintage, estimated
   on 2017+ data excluding 2020–2021.
   - Q1 uses its own revision profile, which is January-heavy and stays large
     through the third revision.
   - Q2–Q4 follow third-month ratios.
   - The only public administrative revision history is at the national total, so
     the multipliers are applied to every industry on the assumption that they
     transfer.
   - $\eta_{r}$ was inherited from the predecessor system with no recorded
     derivation.
4. **Under the single-vintage decision (C4)**, every administrative observation
   has $r=0$. Its multiplier is therefore 25 (Q1) or 17 (Q2–Q4). A boundary month
   from 2020 onward is multiplied again by 5, giving effective multipliers of 125
   and 85 — while the stored value is, for bootstrapped history, the near-final
   latest revision.

#### Assumptions and limitations

1. **Transfer.** Relative standard deviations estimated on the national total are
   assumed to apply to every industry and every year.
2. **Semantic mismatch** (cross-component assumption 7). The multiplier encodes
   first-publication noise, while the value is (for bootstrapped history) near-final
   and carries lookahead. The multiplier therefore sets the administrative leg's
   effective weight directly: that weight comes from the schedule, not from the
   value's revision state. The multiplier also does nothing to address the
   *direction* of lookahead bias.
3. **Seam structure.** The interior/boundary split assumes the error structure of
   within-quarter monthly counts differs by position. Months within a quarter are
   treated as independent even though they share an establishment report
   (C4, limitation 5).
4. **Undocumented factor.** The post-2020 boundary inflation is a fixed factor
   without a documented derivation.

#### Evaluation criteria

- **Calibration of the schedule.** At the national total, the revision standard
  deviation predicted by $\lambda$ should match realized revisions.
- **Posterior predictive calibration.** Probability-integral-transform uniformity
  of administrative observations, by quarter and by within-quarter position.
- **Sensitivity.** Nowcast accuracy under ablations of $\lambda$ and $\eta$ (set to
  1; halved; doubled).

#### Open questions for the reviewer

1. Should fixed multipliers give way to estimated scales — hierarchical by quarter
   and position, with the national-total revision history as prior information?
2. Given near-final stored values, is the right treatment a final-vintage scale
   ($\lambda=1$) plus an explicit bias or lookahead term? Or should the values be
   replaced with genuinely as-of values, making the first-publication multiplier
   correct?
3. What is the literature's best treatment of the administrative "seam" between
   quarters in monthly growth?

### C9 — Headline first-print target

#### Notation

Uses the shared table (in particular $h_{i,p}$, $\delta$, $\pi_{\mathsf{S}}$).

#### Problem formulation and data-generating story

The product scores itself against what BLS **announces** for month $p$: the change
reported in the release that first publishes $p$. The quantity to estimate is

$$h_{i,p}=Y_{i,p}(0,0)-Y_{i,p-1}(\text{partner}),$$

in thousands. It is taken on the NSA or SA series matching the track: the private
track uses $i_{\mathrm{P}}$, the total track $i_{\mathrm{N}}$.

#### Estimation / inference procedure

1. The partner is $p-1$'s second print $(1,0)$, which is published alongside $p$'s
   first print. Pairing is **structural** — $(p,0)$ with $(p-1,1)$ — not a match on
   dates, because historical stamps misalign (C1).
2. The partner must satisfy $v\le\pi_{\mathsf{S}}(p,0)+\delta$, with $\delta$ = 15
   days. The window is larger than the largest within-release stagger of
   schedule-derived stamps (about 7 days) and smaller than the smallest gap between
   releases (about 24 days, during the 2025 shutdown). It admits a co-released
   print and nothing genuinely later.
3. **Benchmark months.** Where the second print is absent or shadowed, fall back
   to $p-1$'s latest published level — the highest $(b,r,v)$ — within the window.
   In a benchmark month that is the restatement published the same day.
4. Months whose release slot was skipped (the shutdown) have no target and are
   unscorable.
5. The target is computed on the uncensored store. It defines truth; it is not an
   input, so the as-of operator does not apply.

#### Assumptions and limitations

1. Structural pairing assumes one release per month. Shutdown make-up releases put
   two same-ordinal prints in one release; the structural rule handles these, but
   only as validated case by case.
2. **The tolerance window is a patch for approximate dating (C1).** Under
   structural dating it would be unnecessary.
3. **Convention mismatch with the model input** (C7, limitation 3).

#### Evaluation criteria

- Reproduction of published headline changes (the examples in C7).
- Coverage: in the pre-rebuild store, 271 of 273 first-print months had a partner.
  One miss sat at the history edge. The other was a benchmark month where the
  second print was shadowed; the fallback recovers it correctly.
- Agreement with the real-time archive's initial-release series (see C2).

#### Open questions for the reviewer

1. Is the first print the right scoring truth for a nowcast? Or should a
   later-revised, basis-consistent truth be scored alongside it — for example,
   differences of one latest-published level series?

## Open questions for the reviewer

These are system-level questions. Component-level questions appear in each
component's section.

1. **Growth convention and benchmark re-basing (C7).** How do state-of-the-art
   real-time nowcasting systems treat annual benchmark re-basing inside a revision
   history? Options include:
   - revision-cohort growth with splices absorbed into noise (current);
   - within-release growth;
   - basis-consistent growth with explicit level-shift interventions;
   - modeling on levels, so the wedge is a revision to a state rather than a growth
     outlier.

   Which is best supported for a Bayesian state-space nowcast of the first print?
2. **Diagonal versus full triangle (C6).** Real-time methods exist that use the
   whole vintage history rather than one value per month. Examples: a state-space
   model with news, noise, and spillover revision dynamics (Jacobs and van Norden
   2011); VAR estimation that uses revised and unrevised data together, assuming
   agency estimates become efficient after a finite lag (Kishor and Koenig 2012). Is discarding
   earlier prints and all restatements a material loss? And is the diagonal an
   adequate sufficient summary when the downstream model is a state-space filter?
3. **Administrative revisions (C4, C8).** Given that per-industry revision history
   is not public, what is the best-supported way to keep the administrative leg
   point-in-time correct? How material is the lookahead in the current
   single-vintage treatment likely to be, relative to the size of administrative
   revisions?
4. **Measurement-scale design (C8).** Fixed multipliers transferred from the
   national total versus estimated scales. And is the seam-based interior/boundary
   partition the right structure for monthly administrative growth errors?
5. **Dependence between observations** (cross-component assumption 6). Three
   dependencies:
   - handing both SA and NSA survey growth for the same month;
   - the benchmark splice duplicating administrative information;
   - moving-average correlation within cohorts.

   Which of these should the data layer resolve — by withholding, differencing, or
   flagging — and which should the model resolve?
6. **Universe gap** — relation (R2). Is a constant $\rho_{i}$ adequate for
   growth-space use? Does the literature on reconciling survey and administrative
   employment (benchmarking, non-covered employment) suggest a time-varying
   treatment, or an explicit non-covered component?
7. **Dating and horizon (C1, C6).** Schedule-derived versus actual release
   timestamps; a day-12 as-of convention; rank-based versus event-based selection.
   What is the best-practice construction of a real-time information set when
   release schedules are irregular?
8. **Validation design.** Current acceptance rests on four checks: reproduction of
   published values to the unit, definitional-residual bands, additive closure, and
   as-of integrity. External ground truth is a real-time archive. What other
   independent ground truths should be used? Candidate examples: published revision
   statistics for the survey (first-to-third-print and benchmark revision
   magnitudes), and academic real-time data sets for payroll employment. Which
   properties of a real-time store are conventionally tested that this design does
   not test?
9. **Classification drift.** Is a single NAICS-2022 concordance over 2017+
   acceptable at these aggregation levels, or is a vintage-aware concordance the
   standard?
