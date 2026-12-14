# 0002. Promote the runner at every stage Exit

- **Status:** Accepted
- **Date:** 2026-09-28
- **Deciders:** Lowell Mason (owner)
- **Blast radius:** the merge roadmap's conventions and every stage entry from S2.2c on (each Exit
  gains a promotion line); the runner promotion script (ADR 0001); the runner worktree.

## Context

As of 2026-09-28.

- "The runner checkout" is the second checkout of this repository that runs the daily capture. The
  specs name it by this phrase and never by a path. Its location is outside the repository.
- The runner is pinned at `b50a254` (2026-09-24, the merge of S1.3b) and moves only on the
  owner's go-ahead: at S2.2c, an optional move after S2.3b's merge, then S6. Since the pin, S2.1
  (the findings ledger), S2.2 (the native store), S2.2b (the commands and the parse in the
  cycle), S2.3 (`classify` and the counters) and S2.4 have merged. None runs live. The gap is
  four stages of producer code, since S2.4 added only tests, and grows with each merge.
- The pin was deliberate. S2.2b's scope check took option A, no row written ahead of S2.3's
  counters, because events are never rewritten (cut-over step 5). That is an ordering constraint
  between two stages, not a reason to freeze the runner across all of them.
- The cost of the gap: S2.2c is a whole stage of accumulated live steps (the seed commit,
  `reparse`, the move) whose failure modes compound; `findings ack|resolve` cannot run from the
  runner, so an N6 halt has no live resolution; each stage's Exit tests what *would* run live
  rather than what does; a probe of a live capture (plan 30's Task 11) waits on BLS's calendar and
  was placed inside an Exit, where it blocked a reviewed, green merge.
- ADR 0001 makes a promotion a scripted, paused, explicit write to the live root.

## Decision

We will end every stage from S2.2c on with a promotion: pause the agent, run the stage's live
steps if it has any, move the runner worktree to the stage's merge commit, `uv sync` it, run
`bls-stats doctor`, resume, and check the next scheduled cycle against its log, as L6's was. A
stage's Exit lists its promotion. No Exit gates on a future BLS release: a probe of a future
capture is a follow-up on `main` that gates the stage's record, never its merge.

## Consequences

- **Positive:** the live/dev gap is at most one stage; the live cycle exercises each stage's code
  within a day of its merge, so a defect is found against one stage's diff rather than four;
  findings become resolvable live as soon as S2.2c ships; the big-bang cut-over becomes S2.2c's
  one-time seed plus routine moves.
- **Negative:** every stage must be safe to run live at its Exit (its gates already test that, but
  the promotion makes it binding); one more owner go-ahead per stage; a stage that changes what
  the cycle writes must still order its rows correctly (option A's reasoning), now checked per
  stage instead of deferred to a cut-over. A broken promotion is repaired by moving the runner
  back. If the stage changed the store's schema, the repair is a fix forward or a restore from a
  clone of the live root taken after the pause, as S2.2c's promotion takes one, and the restore
  discards every capture since. Events are never rewritten, so a bad live write cannot be
  corrected in place, and the rehearsal on the dev store before each promotion stays mandatory.
- **Neutral / follow-on:** the roadmap's conventions gain the promotion line and the Exit rule;
  S2.2c's plan carries the first promotion; each later stage's Exit names its own.

## Alternatives considered

- **Keep pinning until designated cut-overs** (S2.2c, then S6) — rejected: the gap reopens
  after S2.2c's move and grows with every merge until S6, which then inherits the compound live
  sequence.
- **Promote on a calendar** (weekly) — rejected: the unit of tested change is a stage, and a
  weekly move could ship half of one.
- **A shadow runner instead of promotion** — rejected in ADR 0001.

## Trade-offs & reversibility

A two-way door for the code, since the runner is a worktree and moves back in one command; a
one-way door for the rows a promoted stage's cycle writes. What is traded is one more go-ahead per
stage for a live cycle that never lags by more than one. Revisit at S6.2, the AWS cut-over,
when the runner leaves the workstation for the AWS host and a promotion becomes a deploy.
