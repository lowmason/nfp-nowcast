# bls-stats merge roadmap

> Merged 2026-12-13 into specs/nfp-nowcast-roadmap.md, the live roadmap. This file is the
> record: its gap analysis and ticked stages stand; its unticked stages moved there, and
> S4b, S5.3, S5.4 and S5.5 were withdrawn or dropped (see that file's Choices made).

Source: `specs/bls-stats-merge.md` (owner-approved 2026-09-22). Derived 2026-09-22 against
alt-nfp-stats `main` at `a842e85` (code as of `fb46029`: 893 tests collected, 868 without
`network`) and bls-stats `main` at `4366a0a` (code as of `4ff11b1`). This roadmap supersedes the
staging of `specs/bls-stats-spec-roadmap.md`, whose stage definitions remain the reference for
"Stage n", and of `specs/nfp-vintage-store.md`. S0 moved the BLS spec and the superseded roadmap
into `specs/` (M16). Resumed 2026-09-22 after S0, against `main` at `5b25df6`: the later stages
were re-validated against plan 21 (Resolved at resume, below). Resumed 2026-09-23 after S1.1,
against `main` at `c369042`, and re-validated against plan 22 and its findings; the order is
unchanged. Resumed again 2026-09-23 after S1.2, against `main` at `cd96cdf`, and re-validated
against plan 23; S1.3's transport half now runs first, as S1.3a. Resumed 2026-09-23 after S1.3a,
against `main` at `1110e51`, and re-validated against plan 24; the order and the partition are
unchanged. Resumed again 2026-09-23 at S1.3's brainstorming scope check, against `main` at
`73eaf41`: S1.3 splits into S1.3 (archive and sweep) and S1.3b (calendar and ingest), and the
later stages were re-validated against the split. Resumed 2026-09-23 after S1.3, against `main` at
`eae5a4f`, and re-validated against plan 25; the order is unchanged, and S2.1 may now start beside
S1.3b. Resumed 2026-09-24 after S1.3b, against `main` at `5ef2fee`, and re-validated against plan 26
and L6's record; the order is unchanged, S2.4 may now start, and a 14-task scope rule stands.
Resumed again 2026-09-24 after S2.1, against `main` at `1dfe1fd`, and re-validated against plan 27;
the order is unchanged, and two BLS verifications no stage owned, V9 and V18's suite half, have
homes. Resumed again 2026-09-24 at S2.2's brainstorming scope check, against `main` at `5de0432`:
S2.2 splits into S2.2 (the store library) and S2.2b (the seed commit and the daily parse), and the
later stages were re-validated against the split. Resumed 2026-09-25 after S2.2, against `main` at
`015ecf4`, and re-validated against plan 28 and the /deferred pass merged with it; the order and
the partition are unchanged. Resumed again 2026-09-25 at S2.2b's brainstorming scope check, against
`main` at `a1d490e`: S2.2b's live steps become S2.2c, which follows S2.3, and the later stages were
re-validated against the split. Resumed again 2026-09-25 after S2.2b, against `main` at `f5a8583`,
and re-validated against plan 29 and its stage spec; the order and the partition are unchanged.
Resumed again 2026-09-25 at S2.3's brainstorming scope check, against `main` at `0bb144f`: S2.3's
archive path, `prints_as_of` and `qcew_revision_magnitude` become S2.3b, which follows S2.3 and S2.4
and precedes S3, and the later stages were re-validated against the split.

## Gap analysis

`bls:` is `~/Projects/bls-stats/` (`packages/bls-stats/` after S0); consumer module paths are under
`packages/<package>/src/`. "Old row n" is row n of the superseded roadmap's gap table, which stands
as evidence because `git diff 4ff11b1 4366a0a` touches only `TODO.md`. The Note column names the
stages that close each row.

| Req | Verdict | Evidence (path:line, plan id, or "none found") | Note |
|---|---|---|---|
| M1 | missing | `pyproject.toml:31-32` (four `nfp-*` members); `nfp_download` imported by 7 `nfp-ingest` and 3 `nfp-vintages` modules and 2 scripts | no `packages/bls-stats`. S0, S1.3a, S5.6 |
| M2 | missing | bls `main` at `4366a0a`, clean; `archive/ideal-design-2026-08` at `663ba80`; no `origin/gh-pages`; no root `LICENSE` | clean-tree bullet discharged. S0 |
| M3 | implemented-differently | `nfp_vintages/__main__.py:61-66` (`status --store`), `:172` (`update`), `:217` (`watch`), no `indicators`; bls `src/bls_stats/cli.py:22,25` (`metadata`), no `seed` | S0, S3, S5.6 |
| M4 | missing | the consumer reads its own store (`nfp_lookups/paths.py:152`, `nfp_ingest/vintage_store.py`); the three producer tables are absent (old rows 10, 18) | S4.1, S5.1 |
| M5 | missing | no "Amended by" note in the BLS spec | notes at S0; P rows below |
| P1 | missing | no `release_event` in bls `src` (old row 10) | S2.1, S2.2, S2.2b, S2.2c, S2.3, S3 |
| P2 | missing | no archive or `file_vintage` (old row 8) | S2.2, S2.2b, S2.2c, S3, S6.1, S6.2 |
| P3 | missing | no strict mode, `T₀` or `vintage_quality` (old row 14) | S2.2, S3, S4.1 |
| P4 | missing | no CES-coded layer (old row 18) | S4.1 |
| P5 | missing | as P4 | S4.1 |
| P6 | missing | as P4 (old rows 23–25) | S4.1, S4.2 |
| P7 | missing | as P4 | S4.1 |
| P8 | missing | no announcement artifact, event kind or table | S1.3b, S2.2, S2.2b, S2.3, S4.1, S6.1, S6.2 |
| P9 | missing | text amendment; no note | S0; behaviour via M8 |
| P10 | implemented-differently | bls `src/bls_stats/core/config.py:11,57` (the settings loader loads `.project.env`), `:60` (`BLS_STORE_URI`, cwd-relative default), `:65` (`AWS_ENDPOINT_URL`); no `FRED_API_KEY` | S0 |
| P11 | missing | no `seed` in bls `cli.py`; bls `pyproject.toml:50` keys `real_store` on `AWS_ENDPOINT_URL`; no in-process S3 double | S0, S3, S6.2 |
| P12 | implemented-differently | bls `src/bls_stats/core/http.py:12,35` (plain `httpx` for every host); the impersonating session is `nfp_download/client.py` | S1.1, S1.3a |
| M6 (fold-in) | missing | no "Merge (2026-09-22)" note; `specs/nfp-vintage-store.md:3-4` still routes to its own roadmap | S0 |
| M6 (consumer R4–R6, R9–R15) | implemented-differently | `-1.0` sentinel (`nfp_ingest/first_print.py:79`), 15-day window (`:50`), interior-hole path (`nfp_ingest/vintage_store.py:146`), fixed schedule (`nfp_lookups/revision_schedules.py`) | schedule-dated, recency-ranked. S5.1–S5.6 |
| M7 | implemented-differently | `nfp_lookups/schemas.py:128` (`ownership`), `:132` (`vintage_date`); 2-digit codes (`nfp_lookups/industry.py`) | S4.1, S4.2, S5.1, S5.3 |
| M8 | implemented-differently | the consumer's rebuild path: `nfp_vintages/rebuild_store.py`, `nfp_vintages/rebuild_gates.py`, `nfp_ingest/ces_builder.py`, `nfp_ingest/ces_alfred.py`, `scripts/bootstrap_store.py`; no `bls-stats seed` | writes the legacy store, schedule-dated. S2.4, S3, S4.1 |
| M9 | implemented-differently | Hive Parquet on the legacy object store (`nfp_lookups/paths.py:98-152`), canonical guard (`:71`), `scripts/mirror_store.py`, `scripts/_t8_promote.py`; the producer is on Delta | two stores. S1.3, S5.6, S6.2 |
| M10 | implemented-differently | dotenv loaded at `conftest.py:12`, `nfp_vintages/__main__.py:36` and bls `.project.env`; `AWS_ENDPOINT_URL` read at `nfp_lookups/paths.py:111,138,165`; `NFP_LEGACY_STORE_URI` read only at `nfp_vintages/tests/test_rebuild_gates.py:1698` and unset in `.env` | S0, S1.2, S6.2 |
| M11 | implemented-differently | forward capture through `update` and `watch`; `status` computes its own calendar (`nfp_vintages/store_status.py:90,115`) | S0, S5.6; producer cycle via S1.3, S1.3b, S2.2b, S2.2c, S6.1 |
| M12 | missing | legacy server up (`127.0.0.1:9000` health 200 on 2026-09-22); no export | the export must run while it is up. S0, S5.6, S6.2 |
| M13 | implemented-differently | `conftest.py:70-99` blanks `AWS_*` and `NFP_STORE_URI` only; s3fs choke only (`:26-68`); no Delta or `boto3` choke, self-test, seam test or `addopts` (`pyproject.toml:102-110`); bls tests at the repository root, two basename collisions (`test_calendar.py`, `test_http.py`) | S0, S1.2, S4.1, S5.1 |
| M14 | implemented-differently | `pyproject.toml:81` (`extend-exclude` lacks the probes path), `:84` (`select` matches); no `moto[server]`, `deltalake`, `boto3`, `fastexcel`, `curl_cffi` or root `LICENSE`; bls `select` lacks `W`, `C4` | S0, S1.3a |
| M15 | missing | `scripts/gen_api_pages.py:20-22` (no `bls_stats`); V10's two names hit 18 and 20 files in its search scope | S0, S5.6 |
| M16 | missing | the BLS spec, roadmap, reviews, deferred items and completed trees are still in bls; `specs/plans/19-alfred_ces_frontier_patch.md` is still active | S0 |

**In code, not in the spec.** `BEA_API_KEY` and `CENSUS_API_KEY` are in `.env` and read by nothing
in either repository; keep or drop them when S0 documents `.env` (M10 lists read variables only).
The superseded roadmap's producer list rides with its stages.

**Deferred items.** From `specs/deferred_items.md` (20-repo-split): the dead `specs/plans/0`
pointers and this repository's half of the `AGENTS.md` mirror line fold into S0; the
`schema_version` guard and snapshot-contract test strength fold into S5.4; the three
alt-[removed] items (text frozen by the pure move, publication-contingent items, docs-toolchain
pinning) are not staged here. The bls-stats items ride with the stages the superseded roadmap
assigned them (Stages 2–5). `specs/plans/19-alfred_ces_frontier_patch.md` is not a stage: M16
retires it in S0.

**Resolved at derivation (owner, 2026-09-22).** The superseded roadmap's stages run as the cycles
inside S1, S2, S4 and S6, and V13 is its own investigation cycle, S2.4. Clauses that amend
`store cutover` (P2's cut-over step 5, P8's cut-over #13 and step 4, both BLS V19 clauses, P11's
cut-over double tests) land with Stage 12, and P2's and P8's Req 15 exemptions with Stage 10, both
in S6. The two V9-seam deferred items fold into S5.4, and the spec's Out of scope carries the dated
amendment.

**Resolved at resume (owner, 2026-09-22, after S0).** Plan 21's deferred review items fold in:
- #1, M13's choke gaps, which are due before S1 adds Delta writers, goes into S1.2. M13 carries
  the dated amendment.
- #8 goes into S3, #9 into S5.6, and #2 and #12 into S6.2.
- #7 stays deferred, because its trigger is not a stage.

S1.1 records BLS V1 with a probe on the consumer's impersonating session. S1.3 owns V1's permanent
canary, which S6.2 re-runs. S0's other carry-forwards are cited at the stages that consume them.

**Resolved at resume (owner, 2026-09-23, after S1.1).** "S1.1 findings" below is
`specs/completed/bls-stats-merge-s1.1-findings.md`. Its §10 routes consequences to S1.3, S2.2,
S2.3, S2.4, S3 and S6.1, and its §8 to S4.1; each entry cites the sections it consumes.
- Plan 22's deferred items fold in: probe retirement into S1.3, the V2 benchmark's retirement into
  S2.2, and pre-`T₀` by-size history into S2.4.
- S0's M16 fold-in had left BLS V18's grep on pre-move paths. It was re-pointed at this resume.
- `~/Projects/logging-employment` is the separate owner project of BLS F2 and Out of scope; the
  superseded gap table calls it `impute-suppressed-stats`. It imputes suppressed state
  private-logging (`5/1133`) employment by size class: 2017–2024 today, and 2025 on per the owner.
  - Today it fetches its own QCEW, by-size and CBP inputs: national `113310` by size at agglvl 28,
    and all sizes at agglvl 18, 55 and 58. Agglvl 28, 18 and 58 lie outside Req 12's keep-sets, so
    S2.1 weighs it in Stage 4's by-size keep-set question.
  - S2.4 weighs it as a pre-`T₀` by-size consumer. Once it adopts Req 18's contract, it reads
    S4.2's state rows.
  - On S1.1's 2025 data, national `5/1133` is disclosed every quarter and 14–15 of 48 state cells
    are not; national `113310` is suppressed in 5 of its 6 Q1 size classes.

**Resolved at resume (owner, 2026-09-23, after S1.2).**
- S1.3 is split. Its transport half runs first as S1.3a and routes to writing-plans, because P12
  and Appendix A determine it. S1.3 keeps its ID, the capture plane and brainstorming.
  - Evidence: plan 23, which only deleted code, ran to 3,594 lines and paused mid-execution for a
    context compaction. S1.3 has a larger surface and Stage 3's eight open questions.
  - Earlier text that gives S1.3 BLS V1's canary or the probe retirement now means S1.3a: the two
    resume blocks above, S1.1's entry, BLS V1's 2026-09-23 note, the probe item's body, S1.1
    findings §10 and plan 22. Every other citation of S1.3 still means the capture plane.
- Plan 23's deferred items fold in:
  - Req 6's separation into S2.1.
  - The guard pass-through self-test into S6.2, the first stage whose `real_store` tests reach a
    non-loopback `s3://` root. Every guard passes a local target whatever its flag (the root
    `conftest.py`'s `_check_s3` and `_s3_targets`), so a `tmp_path` table cannot show it.
  - The https-S3-URL and `convert_to_deltalake` Minors stay deferred: their triggers are not
    stages, as for #7.

**Resolved at resume (owner, 2026-09-23, after S1.3a).**
- Plan 24's deferred items fold in:
  - R3 and R4 go into S1.3.
  - R1 goes into S1.3 if that stage streams a `www.bls.gov` response it can close early, whether
    through `download()` or its own archive writer. The hang is in the transport's stream close
    (`core.impersonate`), not in `download()`.
  - R2 is held, because its trigger is not a stage. S1.1 findings §1 puts every `www.bls.gov`
    artifact at 3.1 MB or less, far under Req 27's 8 GB bound. The largest is `cesvinall.zip`,
    a `seed_input` the sweep never fetches (P2).
- S1.3 stays whole, although plan 24 ran to 3,520 lines for the transport half alone.
  - Req 9's freshness gate takes its instant from Req 10's calendar, so any seam is a design
    call.
  - If brainstorming's scope check splits the capture plane, the split comes back through this
    roadmap before any stage spec is written.
- What S1.3a shipped carries forward to three stages:
  - **S1.3.** A `www.bls.gov` response carries curl's decoded body, with the wire headers only in
    its `wire_headers` extension. S1.3 decides what Req 8's archive and `content_sha256` take for
    such an artifact (plan 24, Out of scope).
  - **S3.** The producer's ALFRED client is keyed by BLS series ID (Appendix A, amended
    2026-09-23).
    - Under Req 27 a 429 fails fast, where the consumer copy backed off. S3 therefore paces its
      own ALFRED volume (plan 24, Planned departure 1; `specs/completed/alfred_ces_vintages.md`
      §8).
    - The extraction rule is not in the client. It ports with M8.
  - **S5.6.** `bls_stats.core.fred.fetch_fred_series` matches the `nfp-download` copy: the same
    arguments, the same `RuntimeError` without a key, and the same schema. The indicator change
    therefore stays an import edit (Appendix A). One behaviour differs: a 429 now fails that
    indicator instead of retrying.
- S1.3a's aged-tail acknowledgement left four bls-stats-1 quick fixes as stage candidates. They
  are already S2.2's: Stage 5's Gap closed line names them, "closed or retired".
  - the `reads.latest` tie-break test;
  - the `downloaded` UTC assertion;
  - the `stamp(ref=None)` test;
  - `store maintain`'s error wrapping.

**Resolved at resume (owner, 2026-09-23, at S1.3's scope check).**
- S1.3 is split again, sweep first. S1.3 keeps its ID, its routing and its stamp line, and runs
  Stage 3's archive and sweep. The calendar and release-trigger half becomes S1.3b, also routed
  to brainstorming.
  - Evidence: brainstorming's scope check trimmed S1.3 to its own work and still counted 15 tasks
    (Task 0–14). The largest plan so far is plan 21, at 14 tasks and 5,228 lines. Plans 22–24 ran
    4,765, 3,594 and 3,520 lines, and plan 23 paused for a context compaction.
  - The coupling that kept S1.3 whole is the freshness gate, which takes its instant from the
    calendar. Both now ship in S1.3b.
  - The sweep goes first because it needs only the archive, and every day without it loses
    vintages. JOLTS and BED have no archive source before `T₀`.
  - The cost: Req 9's sweep lands in two parts. Until S1.3b adds the due-date unconditional GET,
    a replacement that keeps its validators is missed. That is the risk class BLS F8 accepts.
- **The seed's first daily cycle** (BLS Rollout note → Between the capture stage and Req 11; BLS
  owner decision #12) is S1.3's first live sweep.
  - Its vintages seed each program at S2.2, and `T₀` is the latest `first_observed_at` among them.
  - Every later vintage, S1.3b's included, is therefore observed after `T₀`.
- **No as-built writer runs from that sweep on** (BLS F3). S1.3's spec decides how.
- The interim root did not exist at this resume. S1.3's first run creates the 7d layout, and no
  as-built data needs migrating.
- Stage 3's open questions:
  - S1.3 answers the scope of `file_vintage.sequence`, `unchanged` vs `restamp_only`, 7b's
    additions vs "`doctor` kept as built", and `sweep`'s exit code.
  - S1.3b answers three more:
    - the ledger anti-join key, with AB §7.4's back-dated rule;
    - the freshness-gate fallback;
    - which command parses the QCEW full-data schedule page.
  - S1.3b also answers `--dry-run` under archive-before-parse. S1.3 answers it for `sweep` if the
    sweep takes the flag.
- Deferred items:
  - S1.3 takes `doctor`'s cleanup masking and plan 24's R3.
  - R1 goes into S1.3 if its sweep streams the revisions CSV through a writer that can close
    early. Otherwise it goes into S1.3b.
  - S1.3b takes the `feeds.poll` offline test and `calendar.build`'s parse exceptions.
  - S1.3b also takes plan 24's R4, whose Done-when names the `cli.py` and `pipeline.py` call sites
    that S1.3b rewrites.
- Earlier text that gives S1.3 the calendar, `ingest`'s capture or the P8 announcement now means
  S1.3b:
  - BLS Req 8's announcement row;
  - S1.1 findings §3's `bls.ics` sentence and §10's P8 bullet;
  - plan 22's P8 notes, and plan 24's out-of-scope calendar bullet;
  - the deferred items above;
  - the `ingest` half of the "from roadmap stage S1.3" pointers in root `CLAUDE.md` and
    `AGENTS.md`, `docs/cli-reference.md` and `docs/get-started/`.

  Every other citation of S1.3 still means the archive and sweep.

**Resolved at resume (owner, 2026-09-23, after S1.3).**
- **The seed** is one run, `20260923T224629.243681Z` at `5a02928`, with no re-run (plan 25, Task
  11 Step 6). S2.2's entry carries it and each program's `T₀`.
- **One writer on the real root.**
  - Since L6, the launchd agent `com.alt-nfp-stats.sweep` sweeps the root daily at 11:00 ET from
    `~/Projects/alt-nfp-stats-runner`, which is detached at `main` (`eae5a4f`).
  - The interim store is single-writer (Req 7a). `run_sweep` reads the ledger once per run and
    takes no lock (`capture/sweep.py:108`), so an overlapping writer would reuse a `sequence` and
    break S1.3 spec C5.
  - Every later live step that writes the root runs outside the agent's slot or with the agent
    paused: S1.3b's live cycle, S2.2's seed commit and `reparse`, S3's `seed`, and S4's
    rebuilds. Each stage designs how.
- **Blob encoding.** A flat-file blob holds the wire bytes, and a reader undoes
  `file_vintage.content_encoding` (S1.3 spec C5). 34 of the seed's 83 blobs are gzip.
  - S2.1 reads them first, because Stage 4 parses archived fixtures.
  - S2.2, S2.4 and S3 read them too.
- **The F3 guard** (S1.3 spec C10):
  - `ingest` and `calendar build|refresh` exit 2 at the capture root until S1.3b, and `backfill`
    until S2.2.
  - A `state/` prefix at the root makes the daily sweep exit 2. The as-built calendar writes
    `state/release_calendar` (`storage/delta.py:163`).
- **Shipped early.** S1.3 shipped `file_vintage.artifact_class`, with every seed row `observed`
  (S1.3 spec C5). S2.2 now consumes it; it no longer produces it.
- **A download.bls.gov trait S1.1 did not see** (plan 25, Task 11 Step 8).
  - `ce.period`, `ce.seasonal` and `jt.industry` carry a different `ETag` per representation.
  - Their HEAD can therefore read `changed` while the GET reads `unchanged` or `restamp_only`,
    and no vintage follows.
  - S1.1 findings §5's single-`ETag` finding holds for the other 31 gzip-served artifacts.
- **The S1.3 spec's Handoff** (`specs/completed/bls-stats-merge-s1.3.md`, "Handoff to later
  stages") is cited from each stage it names.
- **Plan 25's deferred items fold in:**
  - the ledger compaction into S2.2;
  - `os.fsync` into S1.3b, the next stage to place blobs (owner).

  Plan 25 closed R1 and R3, so S1.3b's R1 clause is dropped.
- **S2.1 may start any time after S1.3** (owner). It consumes nothing from S1.3b: Req 25's state
  table is vendored, not captured.

**Resolved at resume (owner, 2026-09-24, after S1.3b).**
- **L6 is confirmed against S1.3b's Produces.** The runner is detached at `b50a254`, the merge of
  PR #25, and the agent's plist runs `calendar refresh`, `ingest`, then `sweep`. Its kickstart
  exited 0 (plan 26, After the merge). The first scheduled three-command cycle is 2026-09-25 at
  11:00 ET.
- **The real root after L6**, read at this resume:
  - 93 vintages, all `observed` and `pending`: the seed's 83, nine `_calendar` vintages with a
    `sequence` of their own, and `ces/prebmk.htm` at `ces` sequence 9;
  - `ledger/ingest_ledger` with 48 rows, one `captured` and eleven `missed` per program;
  - `ledger/release_calendar` with 764 rows.

  Neither `_calendar` nor `ces/prebmk.htm` is a native parse input. The calendar is derived from
  `_calendar`, and S4.1 parses P8's announcement.
- **One writer on the real root** now covers the whole cycle. `ingest` and `calendar
  build|refresh` write the root too (BLS Rollout note → Between the capture stage and Req 11,
  amended by the S1.3b spec's A7).
  - The runner moves only on the owner's go-ahead, outside the agent's slot, as at L6.
  - S2.2 is the first stage whose code writes `store/`, so its runner move is the first to change
    what the agent writes. The runner stays at `b50a254` until then, and S2.2 designs that move's
    order against the seed commit.
- **The after-S1.3 F3 bullet is superseded in part.** The as-built calendar's writer of
  `state/release_calendar` retired with `build()` (S1.3b spec C1).
  - `state/` survives only for `backfill` and `gaps` on as-built roots: `vintage/ledger.py`,
    `filter_published`, `CALENDAR_SCHEMA` and `VintageStore`'s `state/` reads.
  - Both commands still exit 2 at a capture root until S2.2.
- **The S1.3b spec's Handoff** (`specs/completed/bls-stats-merge-s1.3b.md`, "Handoff to later
  stages") is cited from each stage it names. Three consequences it does not name:
  - S2.3 retires `releases/profiles.py`, whose `expand` has had no caller since S1.3b (S1.3b spec
    C1 and Out of scope).
  - S2.4's V13 decides what each single-column era's date on the QCEW full-data page means (BLS
    Req 25, amended by the S1.3b spec's A5).
  - S6.1's `errata refresh` joins the daily cycle (BLS Req 26, amended by the S1.3b spec's A6).
    That edits the agent's plist, as L6 did.
- **Plan 26's deferred items fold into S2.2**, where the owner routed them at deferral (plan 26,
  Task 11 Step 7: "1 defer" and "(a) Defer it to S2.2"): the gate for `jltst` and `prebmk` entries,
  and the due-file skip's two clocks.
- **The scope rule** (owner) stands for every remaining stage.
  - A stage that counts more than 14 tasks, at brainstorming's scope check or at planning, stops.
    It returns through this roadmap before any stage spec or plan is written.
  - S1.3 and S1.3b applied it. S2.2 is the likeliest trigger: Stage 5's nine open questions, its
    P1, P2, P3 and P8 clauses, and eight deferred items.
- **S2.4 may start any time**, since its precondition is met (Parallel starts). The owner routed
  S2.1 next, and S2.4 stays startable beside it. S2.4 gates only S3's spec: P3 closes
  `vintage_quality` at `exact` and `retrospective`, so S2.4 cannot change S2.2's schema.

**Resolved at resume (owner, 2026-09-24, after S2.1).**
- **The real root after S2.1**, read at this resume: `ledger/` holds `fetch_log`, `file_vintage`,
  `ingest_ledger` and `release_calendar`, and no findings table, so S2.1 wrote nothing there
  (plan 27, Owner default 4). The runner is still at `b50a254`, and the agent's last exit was 0.
- **Plan 27's Handoff** (`specs/plans/completed/27-bls-stats-merge-s2.1.md`, "Handoff to later
  stages") is cited from each stage it names: S2.2, S2.4, S3 and the S4 stages.
  - Its S2.4 line names V13 and V14. V13 is the merge spec's. BLS V14 stays Stage 8's, and so
    S4.2's (plan 27, Owner default 11).
- **Shipped early.** Stage 7 produces `reference/` with its MANIFEST. S2.1 created it as
  `bls_stats.reference`, with `MANIFEST.tsv`, the state table and the code→tag tables (BLS Req
  25, as amended by plan 27). S4.1 extends it and builds `mapping_version` over it.
- **Block effects are data** (`findings.rules.BLOCK_EFFECTS`; BLS Req 15, as amended by plan 27).
  Each stage applies its own: S2.2 the native commit, differ and N6; S2.3 classify; S3 the
  revisions-CSV guard; S4.1 derivation and the mapping build.
- **One writer on the real root** now covers `findings ack`, which writes `ledger/finding`: on the
  real root it runs from the runner, outside the daily cycle (BLS Req 26, as amended by plan 27).
- **N6 needs a way out before the runner moves.** Once the runner moves past S2.2, the daily agent
  applies N6, which halts a program until its finding is resolved. Nothing sets `resolved` yet,
  and `findings ack` acts in any state. S2.2's Exit therefore meets plan 27's `findings ack` item
  before that move.
- **Plan 27's deferred items fold into S2.2**, where plan 27 routed them: `closed_vocabulary`'s
  key half, and which state changes `findings ack` may make. S2.2 now carries ten deferred items
  beside Stage 5's eight open questions (M7 answers its ninth), and the scope rule stands.
- **Two BLS verifications had no stage** (owner):
  - **BLS V9**, the BED `300519` content break, goes to S4b. It gates nothing, since no CES-coded
    construction uses `300519`, and plan 27 routed it to the S4 stages (Owner default 11,
    Handoff). S2.1's table note marks the break unconfirmed until V9 passes (BLS Req 4, as
    amended by plan 27).
  - **BLS V18's suite half**, "the Req 28 suite passes offline", goes to the Completion audit.
    S1.2 discharged the removal half (plan 23), and the suite half can pass only once the last
    stage's Req 28 tests exist.
- **S2.2 is next** (owner), through brainstorming. S2.4 stays startable beside it.

**Resolved at resume (owner, 2026-09-24, at S2.2's scope check).**
- **S2.2 is split, library first** (owner). S2.2 keeps its ID, its routing and its stamp line, and
  runs Stage 5's change log, commit and reads as a library tested on fixtures. The seed commit,
  the daily parse and the runner move become S2.2b, also routed to brainstorming.
  - Evidence: brainstorming's scope check counted about 20 items (18–21, Task 0 through
    Completion). With every item that could move to another stage set aside (`gaps`, the `store`
    commands and compaction, the as-built retirement, V2), the core still counted about 17. The
    largest plan so far is plan 26, at 13 tasks and 11,169 lines.
  - The seam is the library's interface: diff and commit a vintage under a given release event,
    and read the log. S2.2 changes no command and writes nothing to the real root, as S2.1 did,
    so the runner stays at `b50a254` through it.
  - The live steps stay one sequence, in S2.2b: the seed commit, `reparse` of the pending
    vintages, then the runner move, designed against the seed commit (Resolved at resume,
    2026-09-24, after S1.3b).
  - The series catalog stays with the differ: a LABSTAT full-history file's `authoritative_scope`
    is the in-scope series of the matching `<prefix>.series` vintage (BLS Req 11).
  - (Rejected) Seed first. Its first half, the store core with a live seed commit, counted 14–15
    items, and the live work would have split across two windows.
- **Stage 5's open questions** (M7 answers the fourth, on `release_date`):
  - S2.2 answers the application-transaction id against scope-widening re-parses, the
    `current_state` key, the metadata-vintage keying tension, the specific-print contract against
    unchanged republications, and QCEW's `oty_` and `lq_` columns. It also answers where
    `classify` sits relative to diff and commit, because its interface must leave S2.3 room there.
  - S2.2b answers `store maintain`'s 7-day vacuum against Req 23's reachable history, and the
    tolerance values behind N2.
- **Deferred items.**
  - S2.2 takes plan 22's V2-benchmark retirement and plan 27's `closed_vocabulary` key half.
  - S2.2b takes plan 25's ledger compaction, plan 26's two `ingest` items and plan 27's
    `findings ack` states. It also takes Stage 5's four bls-stats-1 quick fixes. Three test
    as-built code that S2.2b retires (`storage.reads.latest`, the `downloaded` column and
    `pipeline.stamp`); the fourth is `store maintain`'s error wrapping, and S2.2b reworks
    `store maintain`.
- **N6 across the seam.** S2.2 applies N6's block effect as Req 15 states it (as amended by plan
  27): the vintage is marked `failed`, and the program commits nothing more until the finding is
  `resolved`. S2.2b gives the halt its way out, the `findings ack` states, including whether an
  `acknowledged` block still blocks, before the runner moves.
- **S2.2's checks against the real archive** read the real root and write only scratch. The real
  root holds no `ledger/release_event` until S2.2b's seed, so a check that skipped on its absence
  would skip every time and pass. S2.2's `real_store` checks therefore key their skip on
  `ledger/file_vintage`, the table they read (M13, as amended by plan 27). The native-store tests
  that M13's amendment and the root `pyproject.toml`'s marker text give S2.2, which read
  `ledger/release_event`, are S2.2b's.
- **The seed's count.** The seed run's 83 vintages include `qcew/qcew-revisions.csv`, QCEW
  `sequence` 49, which `backfill` marks `skipped` and binds to no seed event (P2). QCEW's recorded
  `T₀` is that vintage's `first_observed_at`: the BLS Rollout note (as amended by S1.3) takes `T₀`
  over every vintage the seed runs created. S2.2b's Exit reads accordingly.
- **S2.3 follows S2.2b.** Stage 5 precedes Stage 6, and S2.3 puts `classify` into the pipeline
  S2.2b builds (`reparse`, and the parse in `ingest` and `sweep`), taking `geography_family` from
  S2.2b's calendar binding.
- **Rows ahead of S2.3's counters.** S2.2b's seed commit and daily parse write rows and release
  events before S2.3 exists: no Req 13 `revision` or `benchmark`, and no `secondary_kinds`. The
  seed's counters are Stage 6's open question. The log is append-only, so such rows stay that way
  unless `store/` is rebuilt from the archive; the same held before the split. S2.2b's
  brainstorming decides it:
  - either its live steps wait for S2.3, which changes S2.2b's Exit and comes back through this
    roadmap;
  - or they write interim rows, rebuilt from the archive once S2.3 ships.
- Earlier text that gives S2.2 the seed commit, binding, `reparse`, the daily parse, `gaps`, the
  `store` commands, the runner move or the `findings ack` states now means S2.2b:
  - the resume blocks above: at S1.3's scope check (the seed's vintages), after S1.3a (the four
    quick fixes), after S1.3 (the seed, the one-writer list, F3's `backfill`, the compaction),
    after S1.3b (the runner move, `backfill` and `gaps`, plan 26's items) and after S2.1 (N6's
    way out, the `findings ack` item);
  - S1.3's COMPLETE line;
  - S1.1 findings §10's bullet on out-of-cycle batch rewrites;
  - the S1.3 spec's Handoff bullets for S2.2, but the one on the blob encoding, and the S1.3b
    spec's;
  - plan 27's Handoff bullets on `open_vintage` for `reparse`, the as-built `backfill` and
    `findings ack`;
  - in the BLS spec, Req 5's `backfill` sentence, Req 26's `ingest` amendment and the Rollout
    note's two F3 amendments;
  - M13's amendment by plan 27 and the root `pyproject.toml`'s `real_store` marker text, as above;
  - the pointers to stage S2.2 in `docs/bls-stats/` and `packages/bls-stats/CLAUDE.md`, and in
    the docstrings and messages of `cli.py`, `pipeline.py`, `capture/layout.py`,
    `capture/ledger.py`, `releases/calendar.py` and `storage/delta.py`, with `test_cli.py`'s
    `gaps` refusal test;
  - the deferred items above.

  Every other citation of S2.2 still means the store library.
- **S2.2 is next**, through brainstorming. S2.4 stays startable beside it.

**Resolved at resume (owner, 2026-09-25, after S2.2).**
- **The real root after S2.2**, read at this resume, is as after S1.3b but for `fetch_log`: 93
  vintages, all `observed` and `pending`; 48 `ingest_ledger` and 764 `release_calendar` rows; 734
  `fetch_log` rows. It has no `store/`, `ledger/release_event` or `ledger/finding`. The runner is
  at `b50a254`, and the agent's last exit was 0. The first scheduled three-command cycle (2026-09-25,
  11:00 ET) had not yet run.
- **Two Handoffs** are cited from each stage they name: plan 28's
  (`specs/plans/completed/28-bls-stats-merge-s2.2.md`) and the S2.2 spec's
  (`specs/completed/bls-stats-merge-s2.2.md`), each "Handoff to later stages". Between them they
  name S2.2b, S2.3, S3, S4.1 and S6.2. Their calls and refusals are not restated here.
- **`015ecf4` carries more than plan 28.** It also merged the /deferred pass (2026-09-25): five
  quick fixes, and the fixes of their review.
  - S2.2b loses plan 25's compaction and plan 26's two clocks, and plan 28's M4 is done.
  - S3 loses plan 21 review #8. Its gates now run under the root `conftest.py`'s `legacy_bridge`
    fixture, which errors, not skips, when the bridge is set but unreadable.
  - S5.6 loses plan 21 review #9: the six legacy writers refuse `store_path=None`, and
    `scripts/patch_ces_alfred.py`'s `--apply` needs `--store`.
  - Plan 28 changed no command, but `main` has moved past the runner in two daily-cycle or runner
    commands: `ingest` skips a gated release's due file on BLS's clock (`1dab2c0`), and `store
    maintain` compacts the ledger at a capture root (`b3589ba`). S2.2b's runner move ships both
    beside its own code.
  - The runner also predates S2.1, so it has no `findings list|ack` (`6544ef4`). `findings ack`
    runs from the runner on the real root, so it cannot run there until S2.2b's move.
- **One writer on the real root** now covers `store maintain` at a capture root. It writes the
  ledger, so on the real root it runs from the runner, outside the daily cycle, as `findings ack`
  does (`docs/bls-stats/cli.md`). Nothing schedules it yet.
- **Deferred items.**
  - S2.2b takes plan 28's three, BED's memory, M3's scope fence and the catalog-header scan. It
    also takes two of the quick-fix review's recommendations, `store maintain`'s schedule and a
    forced GET's `captured`. Each Done-when names S2.2b.
  - S2.3 takes plan 28's `qcew_revision_magnitude`, whose Done-when names S2.3's spec.
  - The review's third, `history()`'s labels, goes into S6.2 if its cut-over lets a second writer
    commit to a native table. The item names the cut-over as where the single writer holds by
    convention only.
  - bls-stats-1's `store maintain` error wrapping stays S2.2b's: `b3589ba` added the compaction
    without it.
  - Plan 21 review #2, re-sized to a plan at the /deferred pass, stays S6.2's, which makes S6.2 a
    scope-rule candidate.
- **BED's memory** (BLS F4; plan 28, Handoff). Req 12's 8 GB holds on whichever host runs the
  cycle. The workstation has 36 GiB, so BED's 11–12 GiB seed commit would run there but break F4,
  unless Req 12 records a budget BED meets. S2.2b decides, by its deferred item. S6.2 sizes the
  AWS host by the budget S2.2b leaves.
- **The scope rule.** S2.2b is its likeliest trigger. It carries:
  - Stage 5's command clauses and its two open questions;
  - the rows-ahead-of-S2.3 decision;
  - eleven deferred items, three of which retire with the as-built code.

  Brainstorming's scope check counts it. If the count calls for a split, the rows-ahead decision
  is the natural seam, and the split comes back here before any stage spec is written.
- **S2.2b is next** (owner), through brainstorming. S2.4 stays startable beside it.

**Resolved at resume (owner, 2026-09-25, at S2.2b's scope check).**
- **The real root**, read at 01:33 ET before the first scheduled three-command cycle (2026-09-25,
  11:00 ET), is as after S2.2: 93 vintages, all `observed` and `pending`, and no `store/`,
  `ledger/release_event` or `ledger/finding`. The runner is at `b50a254`, and the agent's last exit
  was 0.
- **S2.2b is split, live steps last** (owner). S2.2b keeps its ID, its routing and its stamp line.
  It runs Stage 5's commands on fixtures, with a rehearsal on a scratch copy of the real archive,
  writes nothing to the real root, and leaves the runner at `b50a254`. The seed commit, `reparse`
  of the pending vintages and the runner move become S2.2c, which follows S2.3.
  - Evidence: brainstorming's scope check counted the entry at 16 tasks (Task 0–15), with an
    honest range of 16–18. Thirteen build and test the commands, and the last three are the live
    steps. Without them S2.2b counts about 14 (13–16): how the rehearsal's scratch copy
    references about 7 GB of blobs is S2.2b's design, and may add a task.
  - **This answers the rows-ahead question** (at S2.2's scope check): no row is written ahead of
    S2.3's counters. S2.2c's live rows and events carry S2.3's counters and kinds from the start.
  - Waiting loses nothing, because capture comes first. Binding reads the clocks recorded at
    capture (`first_observed_at`, `http_last_modified`) and the calendar's `scheduled_at`, and plan
    25 fixes each program's `T₀` whenever the seed commits. The calendar read is its resolved
    current view; the archived `bls.ics` and page vintages keep an as-of view recoverable, should
    binding need one (S1.3b spec, Handoff).
  - (Rejected) Interim rows now, rebuilt from the archive once S2.3 ships. BED's 2026-10-28
    release (Q1 2026) is its annual event, and its event would be written without
    `annual_revision` and its rows without counters. The cut-over's step 5 rebinds to copied
    events and writes no `release_event` row, so it would not repair them. S2.3 would need a
    reclassify-and-rebuild path no stage plans, and a second live run at BED's scale (11–12 GiB),
    and S2.2b would still have split.
  - The cost: the runner stays at `b50a254` through S2.3. Pending vintages accumulate, as the
    capture-first rule intends, and the ledger's small files grow without `store maintain`.
    `ingest`'s due-file skip (`1dab2c0`) and `findings list|ack` (`6544ef4`) reach the runner at
    S2.2c's move, and nothing commits before it.
- **The fallback seam.** If writing-plans counts more than 14 for S2.2b, the stage still stops and
  returns here, and the return takes this seam: `gaps` and `store info|query` move to S2.2c, the
  first stage to read the live store they report on.
- **Keeping off the real root through S2.3.** Once S2.2b merges, `main` carries a `backfill` and a
  `reparse` that can seed, while this checkout's `.env` names the real root, and S2.3 runs in that
  window. S2.2b's spec decides how its commands stay off the real root until S2.2c. S1.3's Rollout
  note is the precedent: no `bls-stats` writer runs outside pytest unless `NFP_STORE_URI` points
  at a scratch path in the same command.
- **S2.2b's real-archive checks** read the real root and write only scratch, as S2.2's V2 check
  did, so their `real_store` skip keys on `ledger/file_vintage` (M13, as amended by plan 27). The
  `real_store` tests that read `ledger/release_event` are S2.2c's, since the real root holds none
  until its seed. S2.2b's spec re-points the marker text and M13's sentence, as S2.2's A10 did.
- **S2.2c's place.** It follows S2.3, whose counters its live rows carry, and precedes S3, whose
  `archive` events sit below the seed's `T₀` on the real root. Neither S2.3 nor S2.4 writes the
  real root, so the live sequence stays whole, in S2.2c. S2.2c routes to writing-plans: S2.2b's
  spec designs the live procedure and S2.3's supplies the counters, so it has no stage spec of its
  own, as S0 had none (Stage-spec stamp). If S2.3 changes what the live steps need, S2.2c's resume
  re-routes it.
- **Deferred items.** S2.2c takes the quick-fix review's `store maintain` schedule, whose Done-when
  names the runner move. S2.2b keeps the other ten:
  - plan 27's `findings ack` states, met before S2.2c's move;
  - plan 28's BED memory. Its seed commit and daily parse run in S2.2b's rehearsal, on the
    workstation. S2.2c's live commit runs under the budget S2.2b leaves, and S6.2 sizes the AWS
    host by that budget;
  - plan 28's catalog-header scan, which precedes the rehearsal's first `commit_catalog`, and so
    S2.2c's.
- Earlier text that gives S2.2b the live seed commit, the live `reparse`, the runner move or the
  `real_store` tests that read `ledger/release_event` now means S2.2c:
  - the resume blocks above: after S1.3 (the one-writer list's seed commit and `reparse`), after
    S1.3b (the runner move, whose order S2.2b's spec still designs), after S2.1 (the move that
    `findings ack` precedes), at S2.2's scope check (the live sequence, the `release_event` tests
    and the seed's count) and after S2.2 (the move that ships `1dab2c0` and `b3589ba`, and
    `findings ack` on the runner);
  - the S2.2 spec's opening paragraph and its Handoff's Tests bullet, and plan 28's Handoff and
    Completion step 5;
  - the root `pyproject.toml`'s `real_store` marker text, and M13's sentence on S2.2b's
    native-store tests;
  - the deferred items above.

  Every other citation of S2.2b still means the commands, on fixtures and in the rehearsal.
- **S2.2b is next**, through brainstorming, from its scope check. S2.4 stays startable beside it.

**Resolved at resume (owner, 2026-09-25, after S2.2b).**
- **The real root after S2.2b**, read at this resume (16:06 ET, after the day's 11:00 cycle, whose
  three commands exited 0 with no new vintage), is as at S2.2b's scope check but for `fetch_log`:
  93 vintages, all `observed` and `pending`, none bound; 48 `ingest_ledger` and 764
  `release_calendar` rows; 825 `fetch_log` rows over 15 runs, the count plan 29's rehearsal took
  when it cloned the root (Task 12 Step 2). It has no `store/`, `ledger/release_event` or
  `ledger/finding`, and the runner is at `b50a254`.
- **Two Handoffs** are cited from each stage they name: plan 29's
  (`specs/plans/completed/29-bls-stats-merge-s2.2b.md`) and the S2.2b spec's
  (`specs/completed/bls-stats-merge-s2.2b.md`), each "Handoff to later stages". Between them they
  name S2.2c, S2.3, S4.1, S4.2, S5, S6.1 and S6.2; the S4.2 bullet goes to S3 and S5's to S5.6
  (below). Their procedures and numbers are not restated here.
- **N2's and N3's findings are S2.3's.** S2.2b's binding makes N2 hold by construction and takes
  every instant from N3's sources, but raising their findings is `classify`'s (S2.2b spec, C3 and
  Out of scope). The ticked S2.2b entry's "N2 and N3" means the binding. S2.3's Spec, Gap closed
  and Exit take the findings.
- **What S2.3 starts from.**
  - `classify`'s one seam is `native.driver._handle`, between `diff_vintage` and `commit` (plan 29,
    Handoff). Binding sets each event's primary kind and `geography_family` and leaves
    `secondary_kinds` empty (`native.bind`). `ledger/release_event` declares `secondary_kinds`; its
    three footprint columns are S2.3's to add (S2.2 spec, #6).
  - JOLTS's national vintage carries the state series, so `jltst` may never bind again, and CES
    gets an `out_of_cycle` vintage about monthly, on CPI day (S2.2b spec, Findings and Handoff).
  - `releases/profiles.py` has had no importer in `src/` since plan 29 retired `pipeline.py`. Only
    `registry.py`'s docstrings name it, and `tests/releases/test_profiles.py` tests it. Its
    retirement leaves two names with no reader outside their modules: `registry.RevisionProfile`,
    each program's print lifecycle, which `tests/test_registry.py` pins, and `core.periods.shift`.
    `core.periods.reference_periods` has had none since plan 29 (C15). S2.3's spec decides whether
    its footprint reads them or retires them.
  - `qcew/qcew-revisions.csv`, archived since the seed and fetched in full every run, gives each
    year, quarter, area and field its initial, four revised and final values.
    `qcew_revision_magnitude`'s item says nothing captures the source of its bounds, so S2.3's spec
    checks whether this CSV is that source; S3's Stage 11 reconciliation reads the same file. A
    newly captured artifact would reach the daily cycle only with S2.2c's runner move, so its
    capture would start late.
- **The budget reaches S2.3.** Req 12's 14 GiB covers one-time commits (BLS Req 12, as amended by
  plan 29). BED's full-history commit reads 11.1–11.5 GiB, about 2.5 GiB under it, and macOS's
  peak-RSS reading of one unchanged commit moved 2–2.5 GiB between days (plan 29, Handoff).
  `classify` and the counters join the commit path, so S2.3's Exit re-gates BLS V2 with them, BED's
  full-history file included, and its spec decides how to measure against that drift. S3's archive
  commits run under the same budget.
- **Keeping off the real root through S2.3.** `main` now carries a `backfill` that can seed, and
  this checkout's `.env` names the real root. The S2.2b spec's Rollout rule therefore holds until
  S2.2c: no `bls-stats` writer runs outside pytest unless `NFP_STORE_URI` names a scratch path in
  the same command.
- **What plan 29 retired.**
  - The after-S1.3b bullet on `state/` is superseded. `vintage/ledger.py`, `filter_published`,
    `CALENDAR_SCHEMA` and `VintageStore` retired with plan 29's C15, and `backfill` and `gaps` read
    the native store. `state` survives only in the F3 guard (`capture.layout.as_built_tables`),
    which refuses it.
  - "Pipeline" in S2.3's and S2.2c's entries meant S2.2b's routine, `native.driver`, and now says
    so.
  - **Plan 29's C15 leftovers go to S5.6** (owner): `core.http.download`,
    `core.periods.reference_periods` (unless S2.3 retires it), and the as-built fixtures
    `labstat/ce.data.sample.txt`, `labstat/bd.data.sample.txt` and
    `qcew/2025_qtrly_singlefile_sample.zip` with its `make_fixture.py`. None has a production
    caller. The Handoff also lists `core.config.storage_options`, but `storage.doctor.check_store`
    calls it under `bls-stats doctor`, so it stays.
- **The revisions-CSV reconciliation is S3's.** The S2.2b spec gives it to S4.2 (C2's table, Out of
  scope and Handoff), but the merge spec absorbs the old Stage 11 into S3, whose reconciliation
  exits stand (Rollout note). Its Handoff bullet on the later revisions-CSV vintages goes to S3.
- **S2.2c** takes plan 29's Handoff: the numbers to compare against (Task 12's records and A6),
  each program's `backfill` and `reparse --pending` in its own process, and the Sunday line from
  `docs/bls-stats/cli.md`. Plan 29's Task 13 settled two behaviours its live steps meet: a
  `backfill` rerun reports a `failed` seed vintage and still finishes an interrupted seed, and
  `parse_pending` reports one program's exception without stopping the others. The move ships
  `findings resolve` (C10) beside `findings list|ack`.
- **Deferred items** (owner). Plan 29 closed ten and added five.
  - M4, `vintage-model.md`'s out-of-cycle join text → S2.3, whose docs edit that page: it names
    S2.3 on four lines.
  - M1, `ingest`'s `newest` counting `skipped` entries → S2.2c, met before the move. The move first
    runs C8's `skipped` entries live, and a `missed` is permanent.
  - M2, `findings.ledger._transition`'s write predicate → S6.2, with `history()`'s labels, if its
    cut-over lets a second writer commit.
  - M3 and "No command abandons a failed vintage" are held (Revisit-if). S2.2c's live parse is where
    the second's trigger could first fire.
  - S2.3 keeps plan 28's `qcew_revision_magnitude`.
- **The scope rule.** S2.3 is a candidate. It carries Stage 6's five open questions; Req 13, Req 16
  and Req 10's kinds and footprint columns; P1's archive path and P8's exemptions; N2's and N3's
  findings; `qcew_revision_magnitude`; the profiles retirement; the V2 re-gate; and M4.
  Brainstorming's scope check counts it. If it splits, the split returns here before any stage
  spec, along the recorded seam (owner):
  - S2.3 keeps what S2.2c needs: `classify`, footprint and counters for observed events, the
    seed's included, with N2, N3, the breaker and the V2 re-gate;
  - a new S2.3b, before S3, takes P1's archive events, which only S3 consumes.
- **S2.3 is next** (owner), through brainstorming, in the session that ran this resume. S2.4 stays
  startable beside it.

**Resolved at resume (owner, 2026-09-25, at S2.3's scope check).**
- **The real root** is as this day's resume after S2.2b read it; no cycle has run since.
- **S2.3 is split: the live path first, then S2.3b** (owner).
  - Evidence: brainstorming's scope check counted the whole stage at 14–16 items (tasks plus
    Completion), and plans here have grown by about one item at planning. P1's archive path alone,
    the recorded seam, is about half a task, because it applies the counter code with fixed kinds,
    so moving only it left S2.3 at 13–15. Moving `prints_as_of` and `qcew_revision_magnitude` too,
    neither of which S2.2c needs, brings S2.3 to 12–13.
  - S2.3 keeps its ID, its routing and its stamp line. It takes what S2.2c needs: `classify`,
    `footprint` with `prints_of` and the duality property, and the counters for observed and seed
    events. It also takes N2's and N3's findings, the other classify-stage rules,
    `footprint_divergence`, the JOLTS state family, the breaker, the wiring into `native.driver`,
    the profiles retirement, the V2 re-gate and M4.
  - S2.3b is new, and routes to brainstorming. It takes three pieces:
    - P1's footprint and counters for `archive` events;
    - `prints_as_of`;
    - `qcew_revision_magnitude`, whose bounds method (the statistic, the grain, and how the CSV's
      Area and Field map to native keys) needs design.

    It follows S2.3 and S2.4, whose V3 record gives the CSV's grain, and precedes S3. It may run
    beside S2.2c.
- **Who builds the archive counters.** The S2.2 spec's Out of scope gives "P1's native counters on
  archive rows" to S3, and this roadmap gave them to S2.3. S2.3b builds the function, the footprint
  and counters of an `archive` event, tested on fixtures. S3 applies it through `commit_archive`,
  whose rows carry `revision` and `benchmark` (plan 28, Handoff).
- **P1's two benchmark counts.** P1 counts `benchmark` on archive rows program-wide: the program's
  archive benchmark events up to the row's `knowledge_time`. Req 13, after AB §6.2, counts per
  reference period. P1 leaves observed and seed rows to Req 13, and S2.3's spec decides them.
  Unifying the two would amend P1, which is an owner decision. S2.3b applies P1 as S2.3's spec
  leaves it.
- **The magnitude rule reaches the daily cycle with the runner's next move.** It runs at the differ
  stage of the daily parse, so whichever comes later ships it: S2.2c's move, or a move after
  S2.3b's merge on the owner's go-ahead. It first fires at the 2027 Q1 release. That release first
  finalizes 2026's quarters live, and 2026 Q1's seed row is its initial print.
- **The planning fallback seam.** If writing-plans counts more than 14 items for S2.3, the breaker
  and the profiles retirement move to S2.3b. S2.2c's rows need neither: the breaker only warns
  until V13 calibrates it on the observed footprints S2.3 records.
- **Deferred items.** `qcew_revision_magnitude` moves to S2.3b, and its Done-when's "S2.3's spec"
  now means S2.3b's. M4 stays with S2.3.
- **Earlier text now means S2.3b** where it gives S2.3 the archive path, `prints_as_of` or
  `qcew_revision_magnitude`:
  - the resume blocks after S2.2 (its `qcew_revision_magnitude` bullet) and after S2.2b (its
    `qcew/qcew-revisions.csv`, deferred-items and scope-rule bullets);
  - the S2.2 spec's Owner decision #8, its `prints_as_of` pointers, and its Out of scope and
    Handoff bullets for S2.3;
  - `native/reads.py`'s two `prints_as_of` docstrings;
  - the deferred item above.

  Every other citation of S2.3 still means the live path.
- **S2.3 is next**, through brainstorming, from its scope check, in this session. S2.4 stays
  startable beside it, and now also precedes S2.3b.

## Stages

The order is the Rollout note's (S0–S6, normative), with the superseded roadmap's own order inside
S1, S2, S4 and S6. Six orders are derived here, from dependencies. S1.3a comes before S1.3,
because the capture plane fetches through the transport. S1.3 comes before S1.3b, because the
calendar captures its pages through S1.3's archive, and the capture-first rule puts the sweep in
the earlier half. S2.2 comes before S2.2b, because S2.2b's commands commit through S2.2's store.
S2.2c comes after S2.3, because its live rows carry S2.3's counters, and before S3, whose archive
events sit below the seed's `T₀`. S2.3b comes after S2.3, whose footprint and counter rules it
applies to archive events, and after S2.4, whose V3 record gives the revisions CSV's grain; it comes
before S3, which commits the archive events it counts. In S5, the reader comes before anything that
reads it.
R4, R5 and R13 come before the V8 switch, whose model path uses them. V8 comes
before V9, because the consumer runs on the derived diagonal between them (M6's NFP Rollout
paragraph). Every S5 exit comes before the deletions (Rollout table, S5 row). That S5 order follows
NFP's ranking (High R4–R6, then Medium R9–R13, then Low R14), except that two Medium items move
forward: R10 rides with the reader that carries it, and R13 joins the High group because V14's
headline pairing and V8's model path need it. MR R61's Phase-0 fixtures can run from S5.2 (NFP
Rollout note → Coupling).

**Conventions.** "Stage n" is stage n of the superseded roadmap. Its Objective, Consumes, Produces
and Exit stand as amended by S0's fold-in notes. An entry here states only the merge's delta and
routes as Stage n did. Each merge clause rides with the stage that owns the BLS requirement it
amends, except for the S6 clauses above. The merge answers three of the superseded roadmap's open
questions:
- Stage 5's `release_date` question (M7).
- Stage 7's offline double (P11, M13).
- Stage 11's reconstructed `change_kind` and N6 order (P2).

**V1's kit.** `data/s0-baseline/` (gitignored; plan 21, Conventions) holds the pre-move test
baselines.
- A stage that deletes or renames a test that passed there appends its node ID, with a reason, to
  the kit's `allowed_removals.txt`. This is how V1 counts the removal at the stage that retires it.
- S5.6's V1 re-run compares the suite against the kit.

**Parallel starts.**
- S2.1 may start any time after S1.3.
- S2.4 may start any time: S1.3 archived the revisions CSV and the Q1 by-size ZIPs, and S1.3b the
  QCEW full-data schedule page (L3, 2026-09-24).
- S2.3b may start once S2.3 and S2.4 are complete, beside S2.2c.
- S4b runs beside S5.
- S5.5 may run any time after S5.1, but before S5.6.
- S6.1 may start any time after S2.
- S6.2 may start any time after S3, once the bucket exists.

The bridge lives from S0 to S5.6. No stage deletes an exported file before S6.2 has copied and
re-verified the export at the bucket: M12 sends every prefix there, including `store` (S5.6's
bridge) and `golden/a3` (retired at S5.3).

- [x] Stage S0: Repository move and workspace integration
      Objective: Fold bls-stats into the workspace as `packages/bls-stats` and retire the legacy object store behind a read-only bridge, with no other behaviour change.
      Spec: Rollout note (S0 row; Git discipline); M1 (membership), M2, M3 (`update`, `watch`, `indicators`), M5 and M6 (fold-in notes), M10 with P10, M12 (export, bridge, stop), M13 (less the seam test), M14, M15, M16; P11 (markers, `doctor` double); Appendix A (bls-stats on entry; `paths.py` S0 part)
      Gap closed: M2, M5, M6 (fold-in), M16, P9, P10; M1, M3, M10, M11, M12, M13, M14, M15 and P11 in part; deferred: dead `specs/plans/0` pointers, `AGENTS.md` mirror line (this repository)
      Consumes: bls-stats `main` at `4366a0a`, clean; the legacy server up until V12 passes; read access to alt-[removed]
      Produces: `packages/bls-stats` with its history and relocated tests; the moved specs with dated P1–P12 and M6 notes, plan 19 retired; the M12 export inventoried locally, its `store` prefix the read-only bridge at `NFP_LEGACY_STORE_URI` with `store-prev-20260618` beside it and the golden overrides on the export; `.env` per M10, with no `AWS_ENDPOINT_URL` and `NFP_STORE_URI` at the interim local root, so no `s3://alt-nfp/…` URI reaches real AWS; the legacy server stopped
      Exit: V1, V2, V3, V10, V12 (V12 before the legacy server stops); every P1–P12 and M6 fold-in note present at the requirement it amends, and the moved specs at their `bls-stats-` paths (M5, M6, M16); V11 only after the owner's go-ahead to push
      ROUTING: writing-plans
      > Stage S0: COMPLETE (2026-09-22) — implemented by plan 21 (specs/plans/completed/21-bls-stats-merge-s0.md). V11 discharged 2026-09-22 after the owner's go-ahead (pushed; bls-stats archived).
      > Next: resume the roadmap.

- [x] Stage S1.1: Ground truth for capture and store (Stage 1)
      Objective: Run Stage 1's investigation from the merged workspace, reading BLS V1 under P12.
      Spec: Stage 1; P12 (BLS V1)
      Gap closed: Stage 1's rows; P12 in part
      Consumes: S0's workspace and relocated BLS spec; P12's impersonating session, which until S1.3 exists only in `nfp_download.client`, so the V1 probe runs outside `bls_stats` (M1)
      Produces: Stage 1's finding and spec updates; BLS V1 recorded by that probe (the permanent canary is S1.3's)
      Exit: Stage 1's exit, with BLS V1 recorded per host and no T47 branch (P12)
      ROUTING: writing-plans
      > Stage S1.1: COMPLETE (2026-09-23) — implemented by plan 22 (specs/plans/completed/22-bls-stats-merge-s1.1.md).
      > Next: resume the roadmap.

- [x] Stage S1.2: Scope narrowing (Stage 2)
      Objective: Run Stage 2 inside the workspace, and close M13's choke gaps before S1.3 adds Delta writers.
      Spec: Stage 2; BLS V18 (paths re-pointed 2026-09-23); M10 (`BLS_METADATA_CACHE`, `BLS_S3_UNSAFE_RENAME`); M13 (Rule, as amended 2026-09-22)
      Gap closed: Stage 2's rows and the deferred items its Gap closed line names (QCEW size detail exposure is Stage 4's); M10 and M13 in part; deferred: plan 21 review #1
      Consumes: S0's workspace, whose root dev group keeps `xlsxwriter` only for OEWS's tests (plan 21 Deviation 5); two of Stage 2's deferred items partly landed: the cosmetics item's `api_v2` note (`engines/api_v2.py:14`) and the README item's `store query` example (`docs/bls-stats/getting-started.md:84`)
      Produces: Stage 2's four-program registry, with neither retired variable read and `xlsxwriter` gone; `packages/bls-stats/CLAUDE.md`'s module map without the dropped engines (l.46–47, outside V18's paths); the amended M13 chokes with their self-tests, and root `CLAUDE.md`'s isolation line updated with its `AGENTS.md` mirror
      Exit: Stage 2's exit; plan 21 review #1's Done-when; its deleted baseline tests appended to V1's kit (Conventions)
      ROUTING: writing-plans
      > Stage S1.2: COMPLETE (2026-09-23) — implemented by plan 23 (specs/plans/completed/23-bls-stats-merge-s1.2.md).
      > Next: resume the roadmap.

- [x] Stage S1.3a: Producer transport (P12)
      Objective: Give `bls-stats` P12's transport, with the FRED and ALFRED clients in its HTTP core and BLS V1's permanent canary on it.
      Spec: P12; BLS V1 (canary); M1 (the session and clients into the HTTP core); M14 (`curl_cffi`); Appendix A (`client.py`, `fred.py`, `alfred.py`); S1.1 findings §1, §10 (the canary's surfaces)
      Gap closed: P12; M1 and M14 in part; deferred: plan 22's probe retirement, Stage 3's `core.http.download` failure paths
      Consumes: S1.1's V1 record and probes; S1.2's registry and `core.http` (its `get` gained a `headers` keyword); S0's `.env`
      Produces: the producer HTTP core with the impersonating session and the FRED and ALFRED clients (the `nfp-download` copies stay until S5.6); `curl_cffi` declared by `bls-stats`; BLS V1's `network` canary on the producer transport, which S6.2 re-runs
      Exit: a transport test routes every `www.bls.gov` URL through the impersonating session and every other host through `httpx` (P12); BLS V1's canary records each page's status through the producer transport; plan 22's probe-retirement Done-when; `core.http.download`'s failure paths tested offline; the FRED and ALFRED clients import from `bls_stats` and pass offline tests there (M1); `bls-stats`'s `pyproject.toml` declares `curl_cffi` (M14)
      ROUTING: writing-plans
      > Stage S1.3a: COMPLETE (2026-09-23) — implemented by plan 24 (specs/plans/completed/24-bls-stats-merge-s1.3a.md).
      > Next: resume the roadmap.

- [x] Stage S1.3: Capture plane: archive and sweep on the interim local store (Stage 3)
      Objective: Run Stage 3's archive and sweep at `NFP_STORE_URI`'s interim local root over S1.3a's transport, starting the raw archive with no as-built writer running.
      Spec: Stage 3 (Req 7: 7a's interim store, 7b, 7d; Req 8; Req 9's sweep, less its due-date GET; Req 26 `sweep`; Rollout note → Between the capture stage and Req 11); P12 (whether the sweep may HEAD `www.bls.gov`); M9 (interim store); Appendix A (`bls/bulk.py` as the revisions-CSV fetch reference); S1.1 findings §4–§6, §10
      Gap closed: Stage 3's rows for Req 7 (7a, 7b, 7d), Req 8 and Req 9's sweep; M9 in part; deferred: `doctor`'s cleanup masking; plan 24's R3, and R1 if S1.3 streams a `www.bls.gov` response it can close early
      Consumes: S1.3a's transport and canary, whose `www.bls.gov` responses carry curl's decoded body with the wire headers only in `wire_headers` (Resolved at resume, 2026-09-23, after S1.3a); S1.1's artifact list (BLS Req 8's enumerated table); S1.2's registry and M13 chokes, under which its Delta writers are tested; S0's `.env`; an interim root that does not exist yet (Resolved at resume, 2026-09-23, at S1.3's scope check)
      Produces: `raw/` blobs, and `fetch_log` and `file_vintage` rows with every vintage `pending`, in the 7d layout at the interim root; a daily `sweep` under the local scheduler, whose first live run is the seed's first daily cycle (same resume); the revisions CSV and Q1 by-size ZIPs archived; `doctor`'s 7b checks; no as-built writer running (BLS F3)
      Exit: Stage 3's exit with the sweep as its live cycle, less the no-release-time-constant test (S1.3b's); the revisions CSV has `fetch_log` rows; plan 24's R3 Done-when
      ROUTING: brainstorming
      > Stage S1.3: COMPLETE (2026-09-23) — implemented by plan 25 (specs/plans/completed/25-bls-stats-merge-s1.3.md). The seed's commit, run_ids and per-program T₀ are recorded in plan 25, Task 11 Step 6 (L4); the next resume carries them into S2.2's entry.
      > Next: resume the roadmap.

- [x] Stage S1.3b: Capture plane: calendar and ingest (Stage 3)
      Objective: Run Stage 3's calendar and release trigger: `bls.ics` times in the calendar, and `ingest` capturing whole artifacts through S1.3's archive, with the P8 announcement in scope.
      Spec: Stage 3 (Req 9's trigger and due-date GET; Req 10's calendar part; Req 25's reference artifact; Req 26 `calendar refresh`, `ingest`); P8 (in-scope artifact); S1.1 findings §3, §8, §10; S1.3 spec, Handoff
      Gap closed: Stage 3's rows for Req 9's trigger and due-date GET, and for Req 10's calendar part; P8 in part; deferred: the `feeds.poll` offline test, `calendar.build`'s parse exceptions, plan 24's R4, and plan 25's `os.fsync` item
      Consumes: S1.3's archive, `fetch_log`, `file_vintage` and live sweep, the seed's first daily cycle already run (Resolved at resume, 2026-09-23, at S1.3's scope check); S1.3's F3 guard, under which a `state/` prefix stops the daily sweep, the daily agent on the real root with one writer at a time, and the three artifacts whose HEAD flips representation (Resolved at resume, 2026-09-23, after S1.3); S1.3a's transport; S1.1's `bls.ics` depth (findings §3) and P8 URL (§8)
      Produces: `release_calendar` with `scheduled_at` and `full_data_available_date`; the QCEW full-data schedule page and announcement vintages archived; the daily cycle (`calendar refresh`, `ingest`, `sweep`) under the local scheduler, with the runner moved to the merge; `ingest` without the as-built writer; the sweep's due-date GET
      Exit: Stage 3's no-release-time-constant test passes; on fixtures, `ingest` captures a due release's artifacts through S1.3's archive and writes no observation row; one live cycle on the workstation writes `release_calendar` rows with `scheduled_at` for each in-scope program; the announcement and the QCEW full-data schedule page have `fetch_log` rows; the scheduled sweeps since the seed are checked against `fetch_log`'s `run_id`s and the agent's log, and the check is recorded (S1.3 spec, Handoff); plan 24's R4 and plan 25's `os.fsync` Done-whens
      ROUTING: brainstorming
      > Stage S1.3b: COMPLETE (2026-09-24) — implemented by plan 26 (specs/plans/completed/26-bls-stats-merge-s1.3b.md). L1's check of the scheduled sweeps is recorded in plan 26, Task 12 Step 3; L6, the runner's move to the three-command cycle, follows the merge, and its record lands on main.
      > Next: resume the roadmap.

- [x] Stage S2.1: Native vocabulary and findings core (Stage 4)
      Objective: Run Stage 4.
      Spec: Stage 4; P1 (Req 15's N1 row); the logging consumer (Resolved at resume, 2026-09-23, after S1.1)
      Gap closed: Stage 4's rows and deferred item; P1 in part; deferred: plan 23's Req 6 separation
      Consumes: S1.3's archive, with its blob encoding (Resolved at resume, 2026-09-23, after S1.3), and the `_calendar` and `ces/prebmk.htm` vintages S1.3b added, neither a native parse input (Resolved at resume, 2026-09-24, after S1.3b); S1.2's registry, its corrected `BD` layout and `bd.series.sample.txt`
      Produces: Stage 4's products
      Exit: Stage 4's exit; plan 23's Req 6 Done-when
      ROUTING: writing-plans
      > Stage S2.1: COMPLETE (2026-09-24) — implemented by plan 27 (specs/plans/completed/27-bls-stats-merge-s2.1.md). Its Handoff section names what S2.2 consumes: `native.parse.parse_vintage`, the findings ledger and each stage's block effect; `closed_vocabulary`'s key half is deferred to S2.2.
      > Next: resume the roadmap.

- [x] Stage S2.2: Native change-log store: the log, its commit and its reads (Stage 5)
      Objective: Run Stage 5's change log, commit and reads as a library over archived vintages, archive events and vintage quality included, tested on fixtures with no command changed.
      Spec: Stage 5 (Req 11; Req 12's order and memory budget; Req 14's N1 and Reads; Req 10's `release_event` table; Req 8's `series_catalog_vintage`; Req 28's as-of property and strict trap; V2 on the real differ); P1 (Req 8's binding rule for `archive` events; Req 10's `archive` kind and sources; Req 14's Seed and Reads); P2 (Req 11: transaction id, `current_state` roll-forward and differ, N6); P3 (`store/observation`, Req 14, Req 28); P8 (Req 10's `announcement` kind); S1.1 findings §7, §10; plan 27, Handoff; BLS Req 15 (as amended by plan 27); M13 (as amended by plan 27)
      Gap closed: Stage 5's rows for Req 11, Req 12 and Req 14's reads, Req 10's `release_event` table and Req 8's `series_catalog_vintage`; P1, P2, P3 and P8 in part; deferred: plan 22's V2-benchmark retirement, plan 27's `closed_vocabulary` key half
      Consumes: S2.1's parse, whose rows are strings in no guaranteed order and whose `SeriesWidthError` fails a vintage, with its tags, findings ledger and block effects (plan 27, Handoff; BLS Req 15, as amended by plan 27); S1.3's archive, `open_vintage` undoing the blob encoding, and `file_vintage` with `artifact_class` and `sequence`, which S2.2 reads on the real root and never writes (one writer at a time: Resolved at resume, 2026-09-23, after S1.3); S1.1's QCEW scope; `data/s1.1/` (gitignored: V2's 2025 inputs, kept for a re-run)
      Produces: `store/observation`, with Req 11's key and columns and `vintage_quality`, and `store/current_state`, behind a library that diffs a vintage against its `authoritative_scope` and commits it under a given release event, applying the block effects of the native commit, the differ and N6 (N6's way out is S2.2b's); `ledger/release_event` with its five kinds, and `archive` events committed per P1 and P2; `store/series_catalog_vintage`; strict and non-strict `as_of`, latest and specific-print reads; no command changed, nothing written to the real root, and the runner still at `b50a254` (Resolved at resume, 2026-09-24, at S2.2's scope check)
      Exit: Stage 5's library exits: the as-of property test and strict trap pass, as amended by P3; a `deleted` row outside the declared scope blocks; the N6 check passes after each commit; on fixtures, an `archive` event writes `reconstructed` rows at its own `knowledge_time` (P1), and no strict read returns a `retrospective` row (P3); BLS V2 recorded on the real differ, with peak RSS under 8 GB on a QCEW year read from the real archive into scratch, its `real_store` skip keyed on `ledger/file_vintage` (same resume); plan 22's V2-benchmark and plan 27's `closed_vocabulary` Done-whens
      ROUTING: brainstorming
      > Stage S2.2: COMPLETE (2026-09-24) — implemented by plan 28 (specs/plans/completed/28-bls-stats-merge-s2.2.md). Its Handoff section names what S2.2b, S2.3, S3 and S4.1 consume: `diff_vintage` then `commit`, `commit_catalog`, `commit_archive`, `mark_vintage`, `release_events` and the reads. BLS V2's record on the real differ, BED's included, is the BLS spec's V2 note.
      > Next: resume the roadmap.

- [x] Stage S2.2b: Native change-log store: the seed commit and the daily parse (Stage 5)
      Objective: Run Stage 5's commands over S2.2's store, on fixtures and in a rehearsal on a scratch copy of the real archive: bind each vintage to its release, commit the seed, parse the pending vintages and every later capture in the daily cycle, and retire the as-built store, writing nothing to the real root. S2.2c runs the commands live (Resolved at resume, 2026-09-25, at S2.2b's scope check).
      Spec: Stage 5 (Req 10's `knowledge_time` resolution, tolerance, N2 and N3; Req 8's binding on re-parse; Req 9's parse-diff-commit in the same run; Req 14's Seed; Req 26's `backfill`, `reparse`, `ingest` and `store info|maintain|query`; Rollout note → Between the capture stage and Req 11); P1 (Req 9's `gaps`; Req 14's Seed); P2 (Req 8's binding on re-parse, Req 9's parse-diff-commit, Req 26's `reparse` row, `backfill`); P8 (Req 8 and Req 9 exemptions); S1.1 findings §10; S1.3 spec, Handoff; S1.3b spec, Handoff; plan 27, Handoff; S2.2 spec and plan 28, Handoff; BLS Req 15 and 26 (as amended by plan 27); BLS F4 (Req 12's budget)
      Gap closed: Stage 5's rows for Req 10's release events and `knowledge_time`, Req 14's seed and Req 26's `backfill`, `reparse`, `ingest` and `store` commands, on fixtures and in the rehearsal, and its deferred items (closed or retired); P1, P2 and P8 in part; deferred: plan 26's gate for `jltst` and `prebmk` entries, plan 27's `findings ack` states, plan 28's BED memory, scope fence and catalog-header scan, and the quick-fix review's forced-GET `captured`
      Consumes: S2.2's store library, reads and `ledger/release_event`, with N6 halting a program until its finding is `resolved` (Resolved at resume, 2026-09-24, at S2.2's scope check), and its calls, refusals and V2's BED record (plan 28 and the S2.2 spec, Handoff); `main` past the runner, whose `ingest` skips a due file on BLS's clock and whose `store maintain` compacts the ledger, both shipped by S2.2c's runner move (Resolved at resume, 2026-09-25, after S2.2 and at S2.2b's scope check); the seed, S1.3's 83 `pending` vintages from run `20260923T224629.243681Z` at `5a02928`, with each program's `T₀` the latest `first_observed_at` among them, on 2026-09-23 UTC: ces `22:46:59.324222`, jolts `22:47:43.397748`, bed `22:48:43.487450`, qcew `22:55:15.669427`, the revisions CSV's (plan 25, Task 11 Step 6; Resolved at resume, 2026-09-25, after S2.2), which the rehearsal reads from the real root while writing only scratch, its `real_store` skip keyed on `ledger/file_vintage` (M13, as amended by plan 27; Resolved at resume, 2026-09-25, at S2.2b's scope check); `file_vintage` with `artifact_class` and the blob encoding, the F3 guard on `backfill`, and one writer at a time (Resolved at resume, 2026-09-23, after S1.3); S1.3b's `ledger/release_calendar`, `ledger/ingest_ledger`, `_calendar` and announcement vintages, and the capture-root refusals of `backfill` and `gaps`, with the runner at `b50a254` until S2.2c's move (Resolved at resume, 2026-09-24, after S1.3b, and 2026-09-25, at S2.2b's scope check); S2.1's findings ledger, with `findings ack` a real-root writer (Resolved at resume, 2026-09-24, after S2.1), absent from the runner until S2.2c's move (Resolved at resume, 2026-09-25, after S2.2)
      Produces: release events bound through the calendar: the seed event and `T₀` per program, then `routine`, `out_of_cycle` and `announcement` events, on fixtures and in the rehearsal; `backfill` as the seed commit, `reparse`, and `ingest` and `sweep` parsing each new vintage in the same run; `gaps` over release events; `store info|maintain|query` over the change log; the as-built store retired; the live procedure S2.2c runs (the seed commit, `reparse`, the runner move and `store maintain`'s schedule), designed, and rehearsed with a record; nothing written to the real root, and the runner still at `b50a254`
      Exit: Stage 5's command exits, on fixtures: `backfill` seeds each program from a first cycle's vintages with `T₀` per #12, and `reparse --program P --pending` parses the rest, the N6 check passing after each commit; `reparse` never selects a `seed_input` vintage (P2), and an announcement vintage is marked `skipped`, creating no `out_of_cycle` event and no `store/` row (P8). In the rehearsal: the seed commit takes exactly the seed run's 83 vintages, binding all but the revisions CSV, which it marks `skipped` (P2); each program's `T₀` equals plan 25's record; no `_calendar` vintage is left `pending` or writes a `store/` row (S1.3b spec, Handoff); each program's peak RSS is recorded against Req 12's budget as the spec leaves it (BLS F4). Plan 26's `jltst` and `prebmk`, plan 27's `findings ack`, plan 28's three and the quick-fix review's forced-GET Done-whens; Stage 5's four deferred items closed or retired; its deleted baseline tests appended to V1's kit (Conventions); nothing written to the real root, and the runner still at `b50a254`
      ROUTING: brainstorming
      > Stage S2.2b: COMPLETE (2026-09-25) — implemented by plan 29 (specs/plans/completed/29-bls-stats-merge-s2.2b.md). The rehearsal's record is plan 29, Task 12, and the BLS spec's V2 note (A6). Its Handoff section names what S2.2c, S2.3 and S6.2 consume: the live procedure, the routine's one seam for `classify`, and Req 12's 14 GiB budget with the state merge that holds it.
      > Next: resume the roadmap.

- [x] Stage S2.4: Archive search record (investigation)
      Objective: Record which QCEW quarters are exact-recoverable and amend M8's inputs table before the seed path is designed.
      Spec: V13; M8 (archive search before design; inputs table); BLS V3; BLS Req 25 (as amended by the S1.3b spec's A5); NFP Verification 1; S1.1 findings §3, §6, §10; S1.3 spec, Handoff; S1.3b spec, Handoff; plan 27, Handoff
      Gap closed: M8 in part (the inputs table's reach and grain); BLS V3; deferred: plan 22's pre-`T₀` by-size history
      Consumes: S1.3's archived revisions CSV and Q1 by-size ZIPs, all in the seed, with their blob encoding (Resolved at resume, 2026-09-23, after S1.3); S1.3b's archived QCEW schedule page, `_calendar/cew/release-calendar.htm`, and its rows in `ledger/release_calendar` (Resolved at resume, 2026-09-24, after S1.3b); S2.1's `open_vintage` and `engines.qcew.read_zip_csv` (plan 27, Handoff; the BLS V14 that line names stays S4.2's: Resolved at resume, 2026-09-24, after S2.1)
      Produces: a written per-quarter record; BLS V3's record in BLS Req 17; M8's inputs table amended, its by-size row decided; what each single-column era's date means (Req 25, A5)
      Exit: V13, recorded before the S3 stage spec is written, with each single-column era's date given its meaning (Req 25, A5); plan 22's by-size Done-when
      ROUTING: writing-plans
      > Stage S2.4: COMPLETE (2026-09-27) — implemented by plan 31 (specs/plans/completed/31-bls-stats-merge-s2.4.md). Its record is specs/completed/bls-stats-merge-s2.4-findings.md, whose §9 names what S3, S2.3b and S2.2c consume: M8's inputs table as Task 7 and Task 8 amended it (D1–D5), V3's grain of 52 total-covered `unit_key`s, and nothing for S2.2c.
      > Next: resume the roadmap.

Unticked stages: moved to specs/nfp-nowcast-roadmap.md on 2026-12-13.

## Stage-spec stamp

Every stage spec's Rollout note carries this line, and writing-plans copies it verbatim into the
stage plan's header. M16 carries the convention over. A stage that runs a superseded-roadmap stage
carries this stamp, not the superseded one's. A stage routed to writing-plans with no stage spec of
its own, as S0 was, copies the line straight into its plan header and records its COMPLETE line on
its roadmap entry.

> Roadmap: specs/bls-stats-merge-roadmap.md, Stage N — on plan completion, tick the stage and
> re-validate later stages against what shipped.

On completion the stamp becomes authoritative:

> Stage N: COMPLETE (YYYY-MM-DD) — implemented by plan <id> (path).
> Next: resume the roadmap.

`N` is the roadmap ID (S0, S1.1, …, S6.2).

## Completion

Retire this roadmap only after a conformance audit of the accumulated system:
- Re-run the gap rubric over every numbered requirement, with evidence per verdict: the
  implementing stage and plan, any Deviation notes, and any `specs/deferred_items.md` entries.
  The audit covers:
  - `specs/bls-stats-merge.md`: M1–M16 and P1–P12.
  - `specs/bls-stats-spec.md`: Req 1–28 as amended.
  - `specs/nfp-vintage-store.md`: R1–R15 as M6 disposes them, with its Verification crosswalk.
- Each unmet requirement either becomes a new stage (the roadmap stays live) or is consciously
  deferred with a written why.
- BLS V18's suite half, "the Req 28 suite passes offline", is checked here, once every stage's
  Req 28 tests exist. S1.2 discharged its removal half (plan 23); the owner placed the suite half
  here at the resume after S2.1 (2026-09-24).
- BLS post-rollout monitoring (BLS V10, V11, V13) does not gate retirement.
- The superseded roadmap retires with this one. Each spec moves to `specs/completed/` with its
  inputs; the NFP methodology description and reviews go beside the NFP spec.
- Optionally, re-run describe-critique-methodology's Describe mode and diff it against the specs.
