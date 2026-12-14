# 0001. Split the live root from the dev store

- **Status:** Accepted
- **Date:** 2026-09-28
- **Deciders:** Lowell Mason (owner)
- **Blast radius:** the runner's environment (`~/Projects/alt-nfp-stats-runner`, the launchd agent
  `com.alt-nfp-stats.sweep`); the repository-root `.env`; `specs/bls-stats-merge.md` M10's
  `NFP_STORE_URI` row and P10's default, and the root `CLAUDE.md`'s env table; two scripts; the
  rehearsal and probe wording of every later plan. No `packages/*/src/` change.

## Context

As of 2026-09-28.

- The producer already runs in two checkouts. The launchd agent runs `calendar refresh`, `ingest`
  and `sweep` at 11:00 ET from the worktree `~/Projects/alt-nfp-stats-runner`, pinned at `b50a254`
  (before S2.1). Development runs on `main` in `~/Projects/alt-nfp-stats`.
- Both resolve **one** `.env`: the runner's is a symlink to the main checkout's (since
  2026-09-23), and each CLI's entry callback loads it with `load_dotenv(base_dir() / ".env")`,
  `override=False`. So every `bls-stats` command in the dev checkout defaults to the **live root**,
  `data/store` (6.7 GB; 93 `pending` vintages), unless the command overrides `NFP_STORE_URI`.
- The one-writer rule (merge roadmap, S1.3 resume): `run_sweep` reads the ledger once per run and
  takes no lock, so a second writer would reuse a `sequence`. Every live write must run outside
  the agent's slot or with the agent paused.
- The cost has been paid stage by stage. S2.2, S2.2b, S2.3 and S2.4 each carried "writes nothing
  to the real root" as an Exit clause. S2.2b designed refusals (the F3 guard, the capture-root
  refusals of `backfill` and `gaps`, `doctor`'s `store_uri` check, the `.env` Finding) and a
  per-plan APFS clone for its rehearsal. Plans 30 and 31 re-ran a real-root guard at every
  checkpoint. Plan 31 ran in a worktree to keep the main checkout free for plan 30's live probe.
  The runner has lagged `main` by five stages, four of them producer code, so nothing since S2.1,
  the findings ledger included, has run live.
- What the live run produces is captures, which cannot be re-fetched later: S2.4 spent a stage
  reconstructing QCEW's past from the Wayback Machine. Pausing the runner is not an option.
- An APFS `cp -c -R` clone of the root shares blocks, takes seconds, and passes `open_vintage`'s
  blob guard (plan 29). Delta's log is append-only, and a data file is written before the log
  entry that names it, so a clone taken while nothing writes the root is a consistent snapshot,
  each table as of its last log entry. `cp -c -R` clones file by file, so one taken during a
  write can be torn.
- The next stage, S2.2c, already owns the first live write to the root and the runner move, and
  has no stage spec: it routes to writing-plans.

## Decision

We will give the development checkout its own store. The repository-root `.env` names
`data/dev-store`, a copy-on-write clone of the live root that `scripts/refresh_dev_store.sh`
recreates on demand (clone to a sibling, then two renames, the old clone aside and the new one
into place, so the path never holds a half-made clone, though for an instant it holds none;
print the clone's newest `first_observed_at`; refuse to run inside the agent's slot or while a
cycle runs). The code's default is unchanged, `data/store` under `NFP_BASE_DIR`, which in the
main checkout, and through a worktree's `data/store` link, is still the live root, so no
development checkout relies on it. Otherwise the live root is named only by the runner's own
`.env`, a copy rather than a symlink, and by `scripts/promote_runner.sh`, which sets
`NFP_STORE_URI` explicitly, pauses the agent, runs a stage's live steps, moves the runner
worktree and resumes. A worktree that must write clones its own dev store. S2.2c's plan makes
the split its first task and its runner move the first promotion.

## Consequences

- **Positive:** no development command reaches the live root by default, so the refusals and the
  guard become a second line of defence rather than the only one; a rehearsal or a probe is
  "refresh, then run", not a per-plan clone design; the one-writer rule is enforced by the
  promotion script instead of by scheduling; two sessions need not share a writable root, because
  a worktree that must write clones its own and names it in every command.
- **Negative:** a stale clone is a new failure mode, since a probe can read yesterday's captures;
  `refresh` therefore prints the clone's newest capture instant and plan steps say "refresh, then
  probe". The `real_store` tests read the clone, the same bytes when it is fresh, and "did anything
  write the real root" is checked at promotion instead of at every checkpoint. The API keys live
  in two `.env` files. M10's `NFP_STORE_URI` row, P10's default and `CLAUDE.md`'s table need an
  amendment, dated by this record, which S2.2c's plan applies with the split.
- **Neutral / follow-on:** the two scripts; the M10/P10 amendment and the `CLAUDE.md` row; ADR
  0002 on the runner's cadence. Plan 30's Task 11 runs first, on the root as the plan wrote it,
  before anything changes.

## Alternatives considered

- **Two repositories** — rejected: the runner is already a pinned worktree, so a fork duplicates
  the spec and plan history and leaves the store shared.
- **A shadow runner**, running `main`'s daily cycle on the dev store — rejected for now: it needs
  a capture-sync command that does not exist, or a second BLS fetcher (one polite client per
  contact email, and `www.bls.gov` fingerprints), and the lag it would cover closes at S2.2c.
- **Pausing the runner until S2.2c** — rejected: captures are unrecoverable.
- **Moving the live root to AWS now** (S6) — rejected as the fix for this: it is a full stage, and
  the local split has the same shape (live = bucket URI, dev = local sync), so it carries over.
- **Convention only**, no Exit may gate on a future release — adopted as well (ADR 0002), but it
  addresses the merge-blocking symptom, not the tax on every stage.

## Trade-offs & reversibility

A two-way door: delete the clone, re-point `.env`, restore the symlink; minutes. What is traded is
a clone that can go stale for a `.env` default that keeps development commands off the live
root (the code's own default, `data/store`, still names it). Revisit at S6.2, when
the live root becomes an `s3://` URI and the dev store a local sync from the bucket, and if a
shadow runner is ever wanted, since the sync command would then be the missing piece.
