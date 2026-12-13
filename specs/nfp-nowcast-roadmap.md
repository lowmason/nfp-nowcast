# nfp-nowcast roadmap

> For agentic workers: REQUIRED SKILL: derive-roadmap — resume via its
> reconcile step; route each unticked stage per its ROUTING line; never plan
> this document wholesale.

## Outcomes

Source: the owner's words, 2026-12-13. Background: specs/nfp-nowcast-methodology.md (the design), specs/nfp-nowcast-critique.md (a first-pass review of the design).

Choices made:

- The system is new. Nothing is built. The two background files are not a spec, and their text is not changed.
- ~/Projects/[removed] can be borrowed from, read-only. A borrowed part does not count as built: it enters through a stage like other work.
- Only CES and QCEW measure the latent state. Every other series is a covariate or a known input.
- Each stage's design session gives a written keep or reject, with a reason, for every review finding (F1 to F23) that touches its outcomes.
- The design session for O3 names at least one check that is scored against a published number with no model term in between. Candidates: a forecast of raw QCEW growth, and 12-month or third-month sums.
- A stage spec that departs from the design's observation layer gets an external critique before its plan.
- The GitHub repository is public. Nothing is pushed without the owner's yes.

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

## Stages

- [ ] Stage 1: Private first-print nowcast
      Objective: Produce the first-print private payroll nowcast for one real target month, end to end.
      Outcomes: O1
      Track: A
      Consumes: nothing.
      Produces: O1 draws for a real target month; a fitted private model on real CES and QCEW history; specs/nfp-nowcast-stage-1-findings.md with the result and the measured cost.
      Exit: O1 — a predictive distribution of the first-print private change for one real target month exists as a file, from published CES and QCEW data. The findings file records the wall time, the compute and the data volume of the real fit.
      Leaves out: point-in-time snapshots: Stage 6; pre-registration records: Stage 6; simulation validation suite: Stage 5; diagnostics gate: Stage 5; monthly scheduling: Stage 7.
      ROUTING: brainstorming

- [ ] Stage 2: Latent growth in QCEW terms
      Objective: Report latent private growth from the private model, with a check that a published number scores.
      Outcomes: O3
      Track: B
      Consumes: the fitted private model and the measured cost from Stage 1.
      Produces: O3 draws for real months; the result of the published-number check; specs/nfp-nowcast-stage-2-findings.md.
      Exit: O3 — a distribution of latent growth for real months exists as a file, and the findings file reports at least one check scored against a published number with no model term in between. The findings file records the measured cost of the real run.
      Leaves out: point-in-time snapshots: O12; pre-registration records: Stage 6; simulation validation suite: Stage 5; diagnostics gate: Stage 5; monthly scheduling: Stage 7.
      ROUTING: brainstorming

- [ ] Stage 3: Government wedge
      Objective: Produce the first-print government wedge nowcast for one real target month.
      Outcomes: O5
      Track: A
      Consumes: nothing.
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

- [ ] Stage 6: Headline backtest
      Objective: Score the headline in real time on archived CES vintages, against baselines and the consensus median.
      Outcomes: O8
      Track: A
      Consumes: the measured cost in specs/nfp-nowcast-stage-1-findings.md, which sets the number of origins; the assembly step (Stage 4); the diagnostics gate (Stage 5).
      Produces: point-in-time snapshots for each origin; pre-registration records; the backtest scores and draws by origin; the measured cost of the backtest.
      Exit: O8 — scores and calibration of the headline against each baseline are reported for the registered origins. Each fit uses a point-in-time snapshot that holds only data published by its origin. The pre-registration records are committed before any result.
      Leaves out: monthly scheduling: Stage 7.
      ROUTING: brainstorming

- [ ] Stage 7: Monthly scheduling
      Objective: Run the headline nowcast each month before the release, without manual steps.
      Outcomes: O6 (hardening; no new outcome)
      Track: A
      Consumes: the assembly step (Stage 4); the diagnostics gate (Stage 5); point-in-time snapshots (Stage 6).
      Produces: a monthly scheduling setup; a dated nowcast file for each release.
      Exit: O6 — one scheduled run produces the total nonfarm nowcast for a real upcoming release, before that release, and stores it with its snapshot.
      Leaves out: nothing.
      ROUTING: brainstorming

- [ ] Stage 8: Verdicts on registered alternatives
      Objective: Give a keep, simplify or remove verdict for each registered alternative, on the backtest.
      Outcomes: O9
      Track: D
      Consumes: point-in-time snapshots, pre-registration records, scores and the measured cost from Stage 6.
      Produces: a verdict for each alternative that was run; specs/nfp-nowcast-stage-8-findings.md.
      Exit: O9 — the findings file gives a verdict, with its evidence, for each alternative that was run, and names each alternative that was not run. The findings file records the measured cost of the real runs.
      Leaves out: nothing.
      ROUTING: brainstorming

- [ ] Stage 9: Supersector nowcast
      Objective: Produce nowcasts for the ten supersectors and each rollup up to total private, for one real target month.
      Outcomes: O7
      Track: C
      Consumes: the measured cost and the fitted private model from Stage 1; the diagnostics gate (Stage 5).
      Produces: O7 draws for a real target month; specs/nfp-nowcast-stage-9-findings.md.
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

When every stage is ticked and no Ranked list waits, run the derive-roadmap completion review (its section 6) over the Outcomes list. Each outcome is met only on evidence: a path and line, or a test name, with the stage plan that built it. An unmet outcome becomes a new stage or a written deferral.
