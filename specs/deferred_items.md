# Deferred items

## Aged-backlog acknowledgements
- 2026-09-22 — finished `s0-bls-stats-merge` with 15 items aged >45d, carried deliberately:
  they are bls-stats' own backlog (plan bls-stats-1), imported today by M16, and
  the roadmap already schedules them — "EP store wiring" and "QCEW size detail exposure"
  close at S1.2 (BLS spec Reqs 2 and 5, V18), S1.2's scope narrowing retires the CPS items,
  and the test-hardening and robustness entries are merge-roadmap stage candidates.
- 2026-09-23 — finished `s1.2-scope-narrowing` with 9 items aged >45d, carried deliberately:
  all nine are bls-stats' own backlog (plan bls-stats-1). S1.2 closed six of S0's
  fifteen; "QCEW size detail exposure" is Stage 4's (S2.1, BLS spec Req 5), not S1.2's as the
  2026-09-22 entry said, and the five test-hardening and three robustness entries remain
  derive-roadmap stage candidates (the spec's Backlog note).
- 2026-09-23 — finished `s1.3a-producer-transport` with 8 items aged >45d, carried deliberately:
  all eight are bls-stats' own backlog (plan bls-stats-1). S1.3a closed a ninth, the
  `core.http.download` failure paths. Three close in S1.3, the next stage: the `feeds.poll`
  offline test, `calendar.build`'s parse exceptions and doctor's cleanup masking. One closes in
  S2.1: QCEW size detail exposure, BLS Req 5. The other four are the quick fixes the triage
  proposed (the `reads.latest` tie-break test, the `downloaded` UTC assertion, the
  `stamp(ref=None)` test and `store maintain`'s error wrapping); they stay derive-roadmap stage
  candidates.
- 2026-09-23 — finished `s1.3-capture-sweep` with 7 items aged >45d, carried deliberately:
  all seven are bls-stats' own backlog (plan bls-stats-1), each bound to the stage
  that rewrites its code. S1.3 closed doctor's cleanup masking. The S1.3a entry's other two
  S1.3 forecasts, the `feeds.poll` offline test and `calendar.build`'s parse exceptions, moved
  to S1.3b at S1.3's scope check. QCEW size detail exposure stays S2.1's (BLS Req 5), and the
  four quick fixes are S2.2's, whose Stage 5 Gap closed line closes or retires them.
- 2026-09-24 — finished `s1.3b-calendar-ingest` with 5 items aged >45d, carried deliberately:
  all five are bls-stats' own backlog (plan bls-stats-1). S1.3b closed two of the
  seven, the `feeds.poll` offline test and `calendar.build`'s parse exceptions. QCEW size detail
  exposure stays S2.1's (BLS Req 5), and the four quick fixes are S2.2's, whose Stage 5 Gap
  closed line closes or retires them.
- 2026-09-24 — finished `s2.1-native-findings` with 4 items aged >45d, carried deliberately:
  all four are bls-stats' own backlog (plan bls-stats-1). S2.1 closed a fifth,
  QCEW size detail exposure (BLS Req 5). The four quick fixes are S2.2's, whose Stage 5 Gap
  closed line closes or retires them.

## bls-stats-1-bls-stats-architecture
Imported 2026-09-22 from `lowmason/bls-stats` `specs/deferred_items.md` (`specs/bls-stats-merge.md` M16). Accepted at that plan's completion from the final whole-branch review's triage — none block correctness; each has a verified backstop or is polish. They ride with the merge roadmap stages that own the superseded roadmap's Stages 2–5. Plan of record: `specs/plans/completed/bls-stats-1-bls-stats-architecture.md`.

### Feature work

- [x] **EP store wiring** (ARCH §12.6): melt the wide matrix to long format (`series_id`
      from occupation/industry/measure, `value` Float64) so EP shares the observations
      table; replace the interim exit-2 guards in `pipeline.py`; cover
      `fetch_matrix` control flow (cache / refresh / all-fail) in the same task.
      → done in plan 23 (EP retired by BLS Req 2)
- [x] **QCEW size detail exposure**: `parse_year_zip(by_size_zip=...)` /
      `fetch_year(with_size=True)` are implemented and reviewer-verified but no CLI flag
      requests them — add `backfill --with-size` if size breakdowns become a need.
      → done in plan 27 (Task 6: the by-size file parses from the archive, read_zip_csv renaming BY_SIZE_SPELLINGS and dropping the title columns; test_the_by_size_file_parses_beside_the_singlefile. No backfill --with-size: backfill never runs at a capture root (F3), and S2.2's seed commit parses every archived vintage)

### Test hardening

- [x] Offline `MockTransport` test for `releases.feeds.poll` (URL dedup, empsit fan-out,
      failed-feed tolerance, oldest-first sort).
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S1.3b at resume (2026-09-23, at S1.3's scope check).
      → done in plan 26 (Task 7: `test_poll_requests_each_feed_once_skips_failures_and_sorts_oldest_first`; the empsit fan-out part retired, since S1.2 left each program its own feed)
- [x] Directed tie-break test for `storage.reads.latest` opposing source-rank against
      counters (backfill with high counters vs increment with low).
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S2.2b at resume (2026-09-24, at S2.2's scope check), which split S2.2 into S2.2 (the store library) and S2.2b (the seed commit and the daily parse): it tests the as-built `storage.reads`, which S2.2b retires (Stage 5's Gap closed line: closed or retired).
      → done in plan 29 (Task 9: retired with storage/reads.py, whose tests are in V1's kit; native.reads is tested in tests/native/test_native_reads.py)
- [x] `core.http.download` failure paths (per-attempt truncation, 4xx fast-fail, retry
      exhaustion); consider deduplicating the get/download retry loops.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S1.3a, Stage 3's transport half, at resume (2026-09-23, after S1.2).
      → done in plan 24
- [x] Engine-level assertion that `downloaded` lands as `Datetime("us","UTC")` (the store
      guard catches it, but an engine test fails earlier and clearer).
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S2.2b at resume (2026-09-24, at S2.2's scope check), which split S2.2 into S2.2 (the store library) and S2.2b (the seed commit and the daily parse): it tests the as-built `downloaded` column, which S2.2b retires (Stage 5's Gap closed line: closed or retired).
      → done in plan 29 (Task 9: retired with engines/labstat.py and the as-built store, whose downloaded column the native store does not have)
- [x] `enrich.cps.fetch_metadata` manifest branches (skip-unchanged / digest-mismatch /
      refresh) via fake client + tmp_path.
      → done in plan 23 (retired with enrich/cps.py, BLS Req 2)
- [x] Config test hygiene: `delenv BLS_S3_UNSAFE_RENAME` in the two storage-options tests;
      decide the `contact_email=""` default-flag edge.
      → done in plan 23 (the variable is no longer read; an empty BLS_CONTACT_EMAIL counts as unset)
- [x] Direct unit test of `stamp()` with `ref=None` (typed-null `ref_date` path).
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S2.2b at resume (2026-09-24, at S2.2's scope check), which split S2.2 into S2.2 (the store library) and S2.2b (the seed commit and the daily parse): it tests the as-built `pipeline.stamp`, which S2.2b retires (Stage 5's Gap closed line: closed or retired).
      → done in plan 29 (Task 9: retired with pipeline.py; native.rows.stamp is S2.2's, tested in tests/native/test_native_rows.py)

### Robustness / polish

- [x] `releases.calendar.build`: catch parse-time exceptions (not just `httpx.HTTPError`)
      per source so a relaid-out live page degrades to warn-and-skip; note the dedup key
      can leave two rows per `(program, ref_date)` when archive and schedule disagree
      pre-overlay (downstream consumers are duplicate-safe).
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S1.3b at resume (2026-09-23, at S1.3's scope check).
      → done in plan 26 (Task 5: `derive_calendar` logs and skips each vintage that fails to parse, and the command exits 1 while a source's latest vintage fails; `test_a_latest_vintage_that_fails_to_parse_exits_1_and_falls_back`; the note on duplicate rows retired with the as-built `build()`)
- [x] `storage.doctor.check_conditional_put`: a cleanup `delete_object` failure in the
      `finally` masks a genuine "supported" verdict as "probe failed".
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S1.3 at resume (2026-09-23, at S1.3's scope check).
      → done in plan 25 (Task 8: a failed cleanup warns beside the probe's verdict and never changes it; `test_a_failed_probe_cleanup_warns_and_keeps_the_verdict`)
- [x] `enrich.cps.export_metadata`: pass `schema_mode="overwrite"` (mapping-schema drift);
      reconcile the ARCH §8 `downloaded` timestamp with the clockless signature.
      → done in plan 23 (retired with enrich/cps.py)
- [x] `cli store maintain`: wrap DeltaTable optimize/vacuum per program for clean error
      messages (exit code already correct).
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S2.2b at resume (2026-09-24, at S2.2's scope check), which split S2.2 into S2.2 (the store library) and S2.2b (the seed commit and the daily parse): S2.2b reworks `store maintain` (Stage 5's Gap closed line: closed or retired).
      → done in plan 29 (Task 8: store maintain compacts each table of capture.layout.TABLES, prints a failing table's error to stderr and goes on, exiting 1; test_store_maintain_reports_a_table_that_fails_and_goes_on)
- [x] README: add proxy/CA env vars (`HTTPS_PROXY`, `SSL_CERT_FILE`); complete the
      `store query` example with `--program`/`--ref-date`.
      → done in plan 23 (docs/bls-stats/getting-started.md)
- [x] Cosmetics: qcew backfill error double-prefixes the program name; `engines/qcew.py`
      URL constants duplicate registry URLs; `api_v2` docstring should note the deliberate
      no-retry divergence for POSTs.
      → done in plan 23

## 20-repo-split — 2026-09-22
- [ ] `schema_version` guard in `from_snapshot` (spec follow-up): the ingest → model
      snapshot contract is key-based and `[removed].data.from_snapshot`
      (the model source repository's `packages/[removed]/src/[removed]/data.py`) never reads
      `schema_version`, so a snapshot from a newer ingest schema is accepted silently. Deferred
      because the split was a pure move (no `src/` change). Needs a change in the model source repository, a
      frozen-fixture test there, the live twin here
      (`packages/nfp-ingest/src/nfp_ingest/tests/test_snapshot_model_contract.py`), and a
      `uv lock --upgrade-package [removed]` bump. See specs/completed/repo-split.md
      "Follow-ups". Size: plan. Done when: `from_snapshot` rejects an unsupported
      `schema_version` with a clear error, tested in both contract halves, and stats pins
      that model commit.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S5.4 at derivation (2026-09-22).
- [ ] Snapshot-contract test strength (review Minor + final-review note): both halves use
      `make_synthetic_data(error_model="ar1")`, whose `ces_vintage_map` is the identity
      `{0: 0, 1: 1, 2: 2}` (a key/value swap in `from_snapshot` is undetectable) and which
      has every cyclical indicator present (the `cyclical_none` path is untested). The
      identity map is pinned in the plan's normative seam schema, so fixing it changes both
      `synthetic_data.py` copies (stats `packages/nfp-ingest/src/nfp_ingest/tests/`, model
      `packages/[removed]/src/[removed]/tests/`), `scripts/export_snapshot_fixture.py`, and
      the committed fixture in the model source repository. Size: plan. Done when: both contract halves
      cover a non-identity vintage map and a missing-cyclical (`with_jolts=False`) case.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S5.4 at derivation (2026-09-22).
- [x] Model source repository text frozen by the pure move (review Minor + own notes): the
      `packages/[removed]/src/[removed]/parity.py` module docstring (l.9–14) names
      `scripts/generate_a3_reference.py`, `scripts/run_a3_parity.py`, and "the pytest spot
      check" without saying they live in the data source repository; the
      `tests/test_model_unit.py::TestBoundary` comment says tests "import data packages by
      design" (no longer true there); `scripts/gen_api_pages.py`'s `DocTarget` field comments
      use `nfp_ingest.vintage_store` as the example identifier. Deferred because `src/` had to
      stay byte-identical and any model-repo change needs a push. Size: quick-fix. Done when:
      a commit in the model source repository updates all three. → done 2026-09-23 (/deferred quick fix)
- [x] Dead `specs/plans/0` pointers in stats (pre-existing; found during the split): root
      `CLAUDE.md:12`, `AGENTS.md:12`, and `ARCHITECTURE.md:5,98` cite `specs/plans/0`, which
      moved to `specs/completed/0-port_and_staged_plan.md` (the model source repository's
      `packages/[removed]/CLAUDE.md` was repointed in 49a8ec4). Size: quick-fix. Done when:
      the four pointers name `specs/completed/0-port_and_staged_plan.md`. → done in plan 21
- [x] `AGENTS.md` mirror line (review Minor, both repos): each repo's `AGENTS.md` is
      `sed`-generated from `CLAUDE.md` with `CLAUDE.md` → `AGENTS.md` in "Each package has its
      own … with the internal map", but no `packages/*/AGENTS.md` exists, so that line is
      false. Size: quick-fix. Done when: both repos either add per-package `AGENTS.md`
      mirrors or stop substituting that line (and the "diff = 2" mirror check is updated).
      > This repository's half done in plan 21 (AGENTS.md is a verbatim copy of CLAUDE.md; the mirror check is cmp); the model source repository's half remains.
      → done 2026-09-23 (/deferred quick fix)
- [x] Publication-contingent items of the model source repository (review, Gate G1 = private): if the model
      repo goes public, (a) four links to the private stats repo 404 for the public —
      `README.md:10`, `ARCHITECTURE.md:7`, `docs/concepts/additive/overview.md:67`,
      `docs/concepts/additive/government-wedge.md:187` → use
      the documentation site's address; (b) `ARCHITECTURE.md` names the local path
      a home-directory path; (c) `.claude/settings.json` pre-approves two
      `mcp__ccd_session_mgmt__*` tools; (d) 35 tip files (177 lines, mostly `specs/completed/`
      and the model specs) name a commercial data vendor — the consensus benchmark and
      port/deployment details — so review them first. Size: quick-fix. Revisit if: the model source repository's
      visibility changes to public.
      → done 2026-12-13 (monorepo import): private-repo links and local paths in the docs rewritten;
      vendor mentions removed; `.claude/settings.json` kept, since it pre-approves only read-only
      session tools.
- [ ] Docs-toolchain pinning (review, optional): the model source repository's `.github/workflows/docs.yml`
      runs `uv sync --group docs` without `--frozen`/`--locked`, and its `mkdocs.yml` loads
      `katex@0` unpinned from unpkg. Size: quick-fix. Revisit if: a model docs deploy breaks
      on dependency drift or a KaTeX major release.

## 21-bls-stats-merge-s0 — 2026-09-22
- [x] V11 — archive `lowmason/bls-stats` with a README pointer, and push `main` and
      `bls-stats-archive/ideal-design-2026-08` (Task 13 of plan 21). Deferred: needs the
      owner's go-ahead to push. Size: quick-fix. Done when: `gh repo view lowmason/bls-stats
      --json isArchived` is true, its README points to this repository, and this repository
      is private. → done 2026-09-22
- [x] Review Important (plan 21 final review, #1 remainder): M13's isolation starves Polars'
      native S3 client of credentials (1747ea8) but does not choke it, and three Delta paths
      bypass the class-level chokes: `DeltaTable.create` (calls `_create_deltalake` before
      `cls(...)`), `DeltaTable.is_deltatable`, and any module-level
      `from deltalake import write_deltalake` binding. Deferred: latent — no unmarked test does
      Polars `s3://` I/O, `.env` holds no `s3://` roots, and the producer writes only through
      Polars `write_delta`/`scan_delta`, which the chokes catch. Touches `conftest.py`, the two
      isolation self-tests (`packages/nfp-vintages/src/nfp_vintages/tests/test_store_safety_net.py`,
      `packages/bls-stats/src/bls_stats/tests/test_store_isolation.py`) and M13's choke list in
      `specs/bls-stats-merge.md` (the spec owner's call). Size: plan. Done when: an unmarked
      Polars read, scan, write or sink of a non-loopback `s3://` path raises
      `StoreIsolationError`, the three Delta paths are choked at their call-site globals, and M13
      names every choked client — before S1 adds Delta write code or S6.2 puts `s3://` roots in
      `.env`, whichever comes first.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S1.2 at resume (2026-09-22); M13 amended the same day (owner).
      → done in plan 23
- [ ] Review Important (plan 21 final review, #2; pre-dates S0): `nfp-vintages`'s entry callback loads
      `<NFP_BASE_DIR>/.env` after `nfp_lookups.paths` has fixed its import-time artifact roots
      (`nfp_vintages/__init__` → `evaluation` → `nfp_lookups` → `.paths`), so an `NFP_DATA_URI`
      set only in `.env` is ignored by `nfp-vintages indicators` (the `INDICATORS_DIR` default in
      `packages/nfp-ingest/src/nfp_ingest/indicators.py`) and by `snapshot`'s indicator reads
      (`packages/nfp-ingest/src/nfp_ingest/model_data.py`). Harmless while `.env` sets no
      `NFP_DATA_URI`. Size: plan. Done when: the consumer's indicator, competitor and
      schedule roots resolve at call time (`data_location()`), or the CLI's `.env` load precedes
      the `nfp_lookups.paths` import — before S6.2 relocates `NFP_DATA_URI`.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S6.2 at resume (2026-09-22).
      > Re-sized from quick-fix to plan at the /deferred pass (2026-09-25; owner), still S6.2's: the call-time branch reaches the four import-time roots (`INDICATORS_DIR`, `COMPETITORS_DIR`, `RELEASE_DATES_PATH`, `VINTAGE_DATES_PATH`) in 12 modules across `nfp-download`, `nfp-ingest` and `nfp-vintages`, `nfp_lookups`' re-exports and 4 test files that monkeypatch them; the other branch is no cheaper, since `dotenv_path` lives in `nfp_lookups.paths`, whose import fixes the roots.
- [ ] Review Minor (plan 21 final review, #7): the isolation's loopback exemption
      (`_is_loopback` in `conftest.py`) admits any loopback host and port, not only the
      in-process double. Low risk since S0 stopped and disabled the legacy server. Size:
      quick-fix. Revisit if: an S3-compatible server runs on loopback on this machine again;
      then tighten the exemption to the `s3_double` fixture's endpoint.
- [x] Review Minor (plan 21 final review, #8): the legacy `real_store` helpers
      (`_store_available()` in `packages/nfp-ingest/src/nfp_ingest/tests/test_first_print.py`,
      `test_store_coverage.py`, `test_snapshots.py`, and
      `packages/nfp-vintages/src/nfp_vintages/tests/test_diagnostics.py`,
      `test_rebuild_gates.py`, plus `test_ingest.py`'s inline check) skip when
      `NFP_LEGACY_STORE_URI` is set but its path is missing or empty, not only when it is unset
      (M13's wording), so a moved export would silently skip ~56 tests once S0's scratch
      comparison gate is gone. Size: quick-fix. Done when: those checks skip only when the
      variable is unset and fail when it is set but unreadable.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S3 at resume (2026-09-22).
      → done 2026-09-25 (/deferred quick fix): the root `conftest.py`'s `legacy_bridge` fixture replaces the six probes; with the variable at an empty directory the 35 bridge tests error and none skips or passes
- [x] Review Minor (plan 21 final review, #9): the legacy write functions default to the
      bridge — `build_store`, `write_rebuild_store`, `append_to_vintage_store` and the
      `packages/nfp-ingest/src/nfp_ingest/capture.py` functions resolve `store_path=None` to
      `legacy_store_path()`; only the export's `chmod a-w` stops a write, and S5.6's
      `chmod -R u+w` would remove that. Size: quick-fix. Done when: those writers refuse
      `store_path=None`, or S5 deletes the legacy write half.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S5.6 at resume (2026-09-22).
      → done 2026-09-25 (/deferred quick fix): the six writers raise `ValueError` on `None` before any I/O; test_the_legacy_writers_refuse_to_default_to_the_bridge. The fix's review (I1) found `scripts/patch_ces_alfred.py` still sending `--apply` to the bridge by default: `--apply` now requires `--store`; test_apply_without_a_store_is_refused_before_any_capture
- [ ] Review Minor (plan 21 final review, #12, nit): `verify_local` in
      `scripts/export_legacy_store.py` does not flag files in the export that the manifest
      lacks; the tree is read-only and the tool retires after S6.2. Size: quick-fix. Revisit
      if: S6.2 copies the export by walking the directory rather than by the manifest.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S6.2 at resume (2026-09-22), conditional on that copy method.

## 22-bls-stats-merge-s1.1 — 2026-09-23
- [x] Retire the stage S1.1 probes: `scripts/probe_bls_www.py`, `scripts/probe_bls_flatfiles.py`
      and their tests `packages/nfp-vintages/src/nfp_vintages/tests/test_s1_1_probe_bls_www.py`
      and `test_s1_1_probe_bls_flatfiles.py`. Deferred: they record BLS V1 until stage S1.3's
      canary exists (P12, M1); they import `nfp_download`, which S5.6 deletes. The records stay in
      `specs/completed/bls-stats-merge-s1.1-results/`. Size: quick-fix. Done when: S1.3's `network`
      canary records each BLS V1 surface's status through the producer transport, and the two
      scripts and their test modules are deleted.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S1.3 at resume (2026-09-23).
      > Moved to stage S1.3a, the transport half split from S1.3, at resume (2026-09-23, after S1.2).
      → done in plan 24
- [x] Retire the BLS V2 benchmark: `scripts/bench_qcew_v2.py` and
      `packages/nfp-vintages/src/nfp_vintages/tests/test_s1_1_bench_qcew_v2.py`. Deferred: stage
      S2.2 re-checks BLS V2 on the real differ (superseded roadmap, Stage 5) and may re-run this
      harness beside it. If it does, record the fetch manifest's `dest` relative to the scratch
      root first: `v2-inputs-2026-09-23.jsonl` holds absolute workstation paths (plan 22 review
      #6). Size: quick-fix. Done when: S2.2 records BLS V2 on the real differ, and the script and
      its test module are deleted.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S2.2 at resume (2026-09-23).
      → done in plan 28 (Task 10: test_the_real_differ_commits_and_rediffs_within_budget records BLS V2 on the real differ, in the BLS spec's V2 note (A8); scripts/bench_qcew_v2.py and its test module deleted)
- [x] Pre-`T₀` QCEW by-size history (plan 22 whole-branch review): M8's inputs table names only the
      yearly singlefiles, so nothing seeds the Q1 by-size keys (agglvl 21–26 and 61–64, `own_code`
      5) before `T₀`, though Req 8 now archives `{year}_q1_by_size.zip` from 2003 (stage S1.1;
      `specs/completed/bls-stats-merge-s1.1-findings.md` §7). Size: design. Done when: M8's inputs
      table, amended at S2.4, or the S3 stage spec states whether `bls-stats seed` reconstructs
      by-size history from those ZIPs, and with which `vintage_quality`.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S2.4 at resume (2026-09-23; owner chose S2.4 over S3).
      → done in plan 31: M8's inputs table, amended at S2.4, carries the Q1 by-size row, retrospective but exact for rows from a file written for their release (D5 (a))

## 23-bls-stats-merge-s1.2 — 2026-09-23
- [x] Req 6's firm-size/establishment separation (plan 23, Planned departure 1).
      - BLS Req 6 separates BED firm-size and establishment series by `sizeclass_code`, never
        by `unitanalysis_code`, which is always `1`.
      - Plan 23 shipped the corrected field names and a `bd.series` fixture test that asserts
        `unitanalysis_code` is `1` on every row, but no separation function.
      - The reason: Req 5's size tags are stage 4's tagging. They are `bed_firm` `01`–`09`,
        `bed_size_of_change` `10`–`28` and `31`–`33`, and `all` at `00`.
      - Touches `packages/bls-stats/src/bls_stats/registry.py` (the `BD` layout) and stage
        S2.1's tag tables.
      Size: quick-fix. Done when: S2.1's BED size tagging derives `size_class_type` from
      `sizeclass_code`, and a test runs it over
      `packages/bls-stats/src/bls_stats/tests/fixtures/labstat/bd.series.sample.txt`.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S2.1 at resume (2026-09-23, after S1.2).
      → done in plan 27 (Task 5: tags/bed_size.csv maps sizeclass_code to size_class_type; test_bed_size_tags_come_from_sizeclass_code_over_the_bd_series_sample)
- [ ] Review Minor (plan 23 final review): the M13 chokes recognise only `s3://` and `s3a://`
      targets (`_S3_SCHEMES` in the root `conftest.py`), but Polars also treats a
      virtual-hosted `https://<bucket>.s3.<region>.amazonaws.com/…` URL as AWS and resolves
      credentials for it.
      - Deferred: M13's rule names `s3://` URIs; no store root, artifact root or test uses an
        https S3 URL; and a live https fetch in a test is the `network` marker's business.
      - It would take an amazonaws-host check beside `_S3_SCHEMES` in `_check_s3` and
        `_s3_targets`, with a case in each isolation self-test.
      Size: quick-fix. Revisit if: a store or artifact root, or any test, takes an https S3 URL.
- [ ] Review Minor (plan 23 final review): an unmarked `deltalake.convert_to_deltalake` of an
      `s3://` URI is starved of credentials but not refused. It calls the Rust
      `_convert_to_deltalake` directly unless `mode="ignore"` (`deltalake/writer/convert_to.py`),
      so the `DeltaTable.__init__` choke never sees it: the class plan 23 closed for
      `DeltaTable.create` and `DeltaTable.is_deltatable`.
      - Deferred: nothing in the workspace calls it.
      - It would take a `_patch_bindings` guard for `convert_to_deltalake` in the root
        `conftest.py`, as for `write_deltalake`, and a refusal test in
        `packages/bls-stats/src/bls_stats/tests/test_store_isolation.py`.
      Size: quick-fix. Revisit if: workspace code calls `deltalake.convert_to_deltalake`.
- [ ] Review Minor (plan 23 final review): no self-test proves that a guard a module bound during
      an isolated test passes through in a later `real_store` test. The root `conftest.py` relies
      on its `_ISOLATION["active"]` flag, read at call time; a regression would fail loudly in
      the `real_store` test that reached such a binding.
      - It would take an unmarked test that imports a throwaway module binding
        `write_deltalake` (so it holds the guard), and a later `real_store` test that writes
        through that binding to a `tmp_path` table.
      Size: quick-fix. Done when: a self-test shows a guard bound during isolation passes
      through in a later `real_store` test.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S6.2 at resume (2026-09-23, after S1.2; owner).
      > Every guard passes a local target whatever its flag (`_check_s3`, `_s3_targets`), so the `tmp_path` table above cannot show the pass-through: S6.2 needs a non-loopback `s3://` target it can observe without network access.

## 24-bls-stats-merge-s1.3a — 2026-09-23
- [x] Review recommendation (plan 24 final review, R1): closing a stalled `www.bls.gov` stream
      blocks until curl's stall guard fires.
      - curl_cffi's `Response.close()` sets `quit_now` and then joins the perform thread
        (`curl_cffi/requests/models.py:255-270`), which checks `quit_now` only when bytes arrive.
      - Under `build_client`'s 300 s timeout the guard is `ceil(300 + 300)` = 600 s
        (`packages/bls-stats/src/bls_stats/core/impersonate.py`, `_timeout_kwargs`). A
        `download()` that leaves a stalled `www.bls.gov` stream early, on a disk error or an
        interrupt, can therefore hang for up to 10 minutes.
      - Deferred: S1.3a streams no `www.bls.gov` artifact, and S1.3's capture plane is the first
        that will. It would take a shorter read timeout for `www.bls.gov` downloads, or closing
        the curl handle before the join.
      Size: quick-fix. Revisit if: S1.3 streams a `www.bls.gov` artifact through `download()`, or
      a capture run hangs in `close()`.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S1.3 at resume (2026-09-23, after S1.3a), conditional on S1.3 streaming a `www.bls.gov` response it can close early, through `download()` or its own archive writer: the hang is in `core.impersonate`'s stream close, which any caller reaches.
      > Re-routed at resume (2026-09-23, at S1.3's scope check), which split S1.3 into S1.3 (archive and sweep) and S1.3b (calendar and ingest). R1 stays with S1.3 if S1.3's sweep streams the revisions CSV through a writer that can close early; otherwise it goes to S1.3b.
      → done in plan 25 (Task 1: `core.impersonate.CURL_TIMEOUT_CAP` caps curl's (connect, read) pair at (30 s, 60 s), so a stalled `www.bls.gov` stream fails, and its close returns, within 90 s; `test_curl_gets_a_timeout_pair_within_the_cap`)
- [ ] Review recommendation (plan 24 final review, R2): the curl stream has no backpressure.
      curl_cffi queues every chunk in an unbounded `queue.Queue` with `put_nowait`
      (`curl_cffi/requests/utils.py:716-732`). Req 27's streaming bound (RSS under 8 GB) therefore
      holds for a `www.bls.gov` download only while the disk writer keeps up. Deferred: no S1.3a
      code streams a large `www.bls.gov` file; the revisions CSV (S1.3) and `cesvinall.zip` (S3)
      are the first. Size: quick-fix. Revisit if: a `www.bls.gov` download's peak RSS grows with
      the file's size, measured at S1.3's or S3's first large fetch.
      > Held at resume (2026-09-23, after S1.3a; owner): its trigger is not a stage. `specs/completed/bls-stats-merge-s1.1-findings.md` §1 puts every `www.bls.gov` artifact at 3.1 MB or less: `cesvinall.zip`, a `seed_input` only `bls-stats seed` fetches (P2), is the largest, and the revisions CSV is about 1 MB. No staged fetch nears Req 27's 8 GB bound.
- [x] Review recommendation (plan 24 final review, R3): a partial `dest` survives exhausted
      retries. `bls_stats.core.http.download` truncates `dest` on every attempt, but when the last
      attempt fails mid-body its bytes stay on disk; the loop it replaced did the same. Deferred:
      S1.3's raw archive owns durable artifact writes. It would take writing to a temporary name
      beside `dest` and renaming only on success. Size: quick-fix. Done when: `download()`, or
      S1.3's archive writer, writes through a temporary file, and a test shows that exhausted
      retries leave no `dest`.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S1.3 at resume (2026-09-23, after S1.3a).
      → done in plan 25 (Task 2: S1.3's archive writer, `capture.archive.fetch_to_temp`, writes through a temporary file it always removes; `test_exhausted_retries_leave_no_temporary_file_and_no_blob`)
- [x] Review recommendation (plan 24 final review, R4): clients from `build_client` are never
      closed in `packages/bls-stats/src/bls_stats/cli.py` (`calendar build` and the feed poll) or
      `pipeline.py` (ingest and backfill). Since S1.3a each also holds a lazily created curl session
      and its worker thread, which is harmless in a short CLI process. Deferred: S1.3 rewrites those
      call sites for the sweep. Size: quick-fix. Done when: every `build_client` call in `cli.py`
      and `pipeline.py` is closed by a `with` block or a `finally`.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S1.3 at resume (2026-09-23, after S1.3a).
      > Moved to stage S1.3b at resume (2026-09-23, at S1.3's scope check), which split S1.3 into S1.3 (archive and sweep) and S1.3b (calendar and ingest). S1.3b rewrites the `calendar` and `ingest` call sites that this item's Done-when names.
      → done in plan 26 (Task 7: `run_backfill` closes its client in a `with` block, and the capture commands close theirs through `capture.check.capture_run`; `test_every_build_client_in_the_cli_and_pipeline_is_closed_by_a_with`)

## 25-bls-stats-merge-s1.3 — 2026-09-23
- [x] `fetch_log` and `file_vintage` compaction (stage S1.3 design, owner #7). The sweep commits
  each artifact's rows as it finishes, which makes about 90 small Delta commits a day to
  `ledger/fetch_log`. `store maintain` compacts only the as-built observation tables. Deferred:
  S2.2 reworks `store maintain` (Stage 5's vacuum question), and delta-rs checkpoints every 100
  commits meanwhile. Size: quick-fix. Done when: `store maintain` compacts `ledger/fetch_log`
  and `ledger/file_vintage`, tested on a `tmp_path` store.
  > Folded into `specs/bls-stats-merge-roadmap.md` stage S2.2 at resume (2026-09-23, after S1.3).
  > Moved to stage S2.2b at resume (2026-09-24, at S2.2's scope check), which split S2.2 into S2.2 (the store library) and S2.2b (the seed commit and the daily parse). S2.2b reworks `store maintain`.
  → done 2026-09-25 (/deferred quick fix): `Ledger.compact`, which `store maintain` runs at a capture root, vacuuming neither table; test_store_maintain_compacts_both_tables_and_vacuums_neither
- [x] `os.fsync` before a blob moves into place (plan 25 whole-branch review; owner deferred
  2026-09-23). `capture.archive.fetch_to_temp` streams each GET into a temporary file, and
  `place_blob` moves it to its blob key by `os.replace` with no fsync. A crash just after the
  move could leave a blob whose bytes do not match its name; C3's mismatch rule then fails
  that artifact's check (`error`) at every later sweep until the blob is removed by hand.
  Deferred: rare, visible (a daily exit 1 with a WARNING naming the artifact) and recoverable
  by hand; on macOS `os.fsync` is not a full flush (`F_FULLFSYNC`), and delta-rs's commits
  carry the same exposure. Size: quick-fix. Done when: the temporary file is flushed and
  fsynced before `os.replace`, with a test that the fsync precedes the move.
  > Folded into `specs/bls-stats-merge-roadmap.md` stage S1.3b at resume (2026-09-23, after S1.3; owner): the next stage to place blobs through `capture.archive`.
  → done in plan 26 (Task 1: `capture.archive` flushes, fsyncs and F_FULLFSYNCs the temporary file before the move; `test_the_file_reaches_the_disk_before_it_moves_into_place`)

## 26-bls-stats-merge-s1.3b — 2026-09-24
- [x] `ingest`'s gate for feed entries of a release that does not rewrite the data file (plan 26
  whole-branch review, finding 1; owner deferred 2026-09-23). C9 gives a feed entry the
  earliest calendar instant over its program's series, so a state JOLTS (`jltst`) or
  preliminary-benchmark (`prebmk`) entry finds its own row, and the gate then HEADs the
  program's national data file. A release that does not rewrite that file defers daily
  (`not fresh`) until a newer release back-dates it, and a later unrelated update of the file
  passes the gate: `ce.data.0.AllCESSeries` was last modified 2026-09-11 12:30Z, a week after
  the Employment Situation (the Real Earnings update), so a deferred `prebmk` entry could be
  recorded `captured` with bytes unrelated to it. The gate tests "the file changed after the
  instant", not "the file carries this release"; C10's due-date GET, which counts `jltst`,
  has the same root, one extra GET of `jt.data.1.AllItems` per state release. Nothing reached
  L3: `jolts.rss` carried no state entry at planning, the committed feed fixtures carry
  neither, and 2026's `prebmk` (2026-08-28) precedes the Employment Situation of 2026-09-04.
  Whether a state JOLTS release rewrites `jt.data.1.AllItems` is unverified. Deferred: the
  archive is unaffected (the sweep archives whole files whatever the trigger records), and
  binding a vintage to its release is S2.2's. Size: quick-fix. Done when: `ingest` gates and
  records a `jltst` or `prebmk` entry by what that release publishes, or skips it, decided
  with S2.2's binding, and `test_a_state_jolts_entry_finds_its_own_calendar_row` serves
  a realistic national `Last-Modified` for such an entry, not one at the state instant.
  > Folded into `specs/bls-stats-merge-roadmap.md` stage S2.2 at resume (2026-09-24, after S1.3b), where the owner routed it at deferral.
  > Moved to stage S2.2b at resume (2026-09-24, at S2.2's scope check), which split S2.2 into S2.2 (the store library) and S2.2b (the seed commit and the daily parse). The binding this item names is S2.2b's, and so is `ingest`'s parse.
  → done in plan 29 (Task 5: ingest records a jltst or prebmk entry skipped, with no request, since that release publishes no data file; test_an_entry_that_publishes_no_data_file_is_skipped_with_no_request[jolts-event0-jltst] and [ces-event1-prebmk] replace test_a_state_jolts_entry_finds_its_own_calendar_row)
- [x] `ingest`'s skip of a due file compares two clocks (plan 26 re-review of its fixes, item
  a; owner deferred 2026-09-23). Since `d2b19db`, a gated release's due file is skipped when
  its last GET (our clock, the request's start) is at or after the `Last-Modified` the gate
  read (BLS's clock, to the second). A GET that received a stale cached copy after the swap,
  or clock skew wider than the gap between the swap and the GET, is still skipped, and
  `ingest` records `captured` while the archive holds the old bytes. The sweep's ordinary
  HEAD recovers them whenever the validators differ, so what remains is the timing of the
  record, and F8's same-validators corner. Deferred: S2.2 has `ingest` parse what it
  captures, and decides then what `captured` must hold. Size: quick-fix. Done when: the skip
  compares within BLS's clock, the last completed GET's recorded `http_last_modified` against
  the gate's `Last-Modified` (a stale copy carries the old one), with a test of a GET that
  received a stale copy.
  > Folded into `specs/bls-stats-merge-roadmap.md` stage S2.2 at resume (2026-09-24, after S1.3b), where the owner routed it at deferral.
  > Moved to stage S2.2b at resume (2026-09-24, at S2.2's scope check), which split S2.2 into S2.2 (the store library) and S2.2b (the seed commit and the daily parse). S2.2b has `ingest` parse what it captures.
  → done 2026-09-25 (/deferred quick fix): `LedgerState.last_get_modified`, set from the latest completed GET by its time, against the gate's `Last-Modified`; test_a_get_that_received_a_stale_copy_does_not_stand_for_the_release

## 27-bls-stats-merge-s2.1 — 2026-09-24
- [x] `closed_vocabulary`'s key half (plan 27, Planned departure 2).
      - Req 15's rule reads "Closed vocabularies and non-null key and tag columns". S2.1
        checks the six tag columns only, since the native key is S2.2's (Req 11).
      - `bls_stats.native.parse.closed_vocabulary` raises one block per code column and
        code; the key half checks the columns of Req 11's native key once S2.2 defines it.
      Size: quick-fix. Done when: S2.2's native commit raises `closed_vocabulary` on a row
      with a null key column, and a test shows it.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S2.2 at resume (2026-09-24, after S2.1), where plan 27 routed it.
      → done in plan 28 (Task 2: native.rows.closed_vocabulary_keys blocks once per key column holding a null, at the native commit's stage, and diff_vintage and commit_archive run it; test_a_null_key_column_blocks_once_per_column)
- [x] Review Minor (plan 27 final review): `findings ack` acknowledges a finding in any state.
      - `bls_stats.findings.ledger.acknowledge` sets `acknowledged` whatever the state was,
        `resolved` and `expected` included, and Req 15 does not say whether an acknowledged
        block still blocks; its N6 effect halts the program "until the finding is resolved".
      - Deferred: nothing sets `resolved` yet, and the block effects land from S2.2, so the
        finding states' transitions are S2.2's to define.
      - It would take the allowed state changes in Req 15, `acknowledge` refusing the others
        with `FindingError` (so `findings ack` exits 1 or 2), and a test of each refusal.
      Size: design. Done when: S2.2's spec states which state changes `findings ack` may make
      and whether an acknowledged block still blocks, and `acknowledge` enforces them with a
      test.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S2.2 at resume (2026-09-24, after S2.1), where plan 27 routed it. Its Done-when is met before S2.2's runner move: the daily agent then applies N6, which halts a program until its finding is resolved.
      > Moved to stage S2.2b at resume (2026-09-24, at S2.2's scope check), which split S2.2 into S2.2 (the store library) and S2.2b (the seed commit and the daily parse). S2.2 applies N6's halt as Req 15 states it; S2.2b gives the halt its way out and moves the runner, and its spec meets this Done-when before the move.
      > At resume (2026-09-25, at S2.2b's scope check) the runner move became stage S2.2c's, after S2.3. This Done-when stays S2.2b's, so it is met before the move.
      → done in plan 29 (Task 6: A7 states the transitions and that an acknowledged N6 finding still halts; acknowledge and resolve enforce them through one check; test_each_transition_is_allowed_or_refused_writing_nothing)

## 28-bls-stats-merge-s2.2 — 2026-09-24
- [ ] `qcew_revision_magnitude` has no stage (stage S2.2's brainstorming, 2026-09-24).
      - Req 15's registry lists it (warn, differ stage, owner Req 15): QCEW initial-to-final
        revision magnitudes outside bounds seeded from BLS's QCEW Revisions tables. No roadmap
        stage names it.
      - Its initial-to-final comparison needs S2.3's print labels, and nothing captures the
        Revisions tables its bounds come from.
      Size: design. Done when: S2.3's spec implements the rule, with its bounds' source
      recorded, or routes it to a named stage.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S2.3 at resume (2026-09-25, after S2.2).
      > At resume (2026-09-25, after S2.2b): `qcew/qcew-revisions.csv`, archived since the seed, gives each year, quarter, area and field its initial, four revised and final values, so S2.3's spec checks whether it is the bounds' source.
      > Moved to stage S2.3b at resume (2026-09-25, at S2.3's scope check; owner), which split S2.3: its Done-when's "S2.3's spec" now means S2.3b's. S2.3b follows S2.4, whose V3 record gives the CSV's grain.
- [x] BED's full-history commit peaks over Req 12's 8 GB budget (plan 28, Task 10).
      - V2 on the real differ: `bed/bd.data.1.AllItems` (4,562,384 cells) peaked at
        11.0–11.8 GiB, committed under a seed event. The seed diff alone peaks at 8.1 GiB,
        and the commit's delta-rs write adds a flat 2.8 GiB. C12 gates only QCEW's 2025
        singlefile.
      - The full re-diff, S2.2b's daily path, peaked at 7.1 GiB, 0.3 GiB under the budget.
      Size: design. Done when: S2.2b's seed commit and daily parse of BED run under 8 GB on
      the workstation, or Req 12 records a budget BED meets.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S2.2b at resume (2026-09-25, after S2.2). The workstation has 36 GiB, so the seed commit would run there but break BLS F4 unless Req 12 records the budget; S6.2 sizes the AWS host by the budget S2.2b leaves.
      > At resume (2026-09-25, at S2.2b's scope check) the live seed commit became stage S2.2c's, after S2.3. S2.2b's seed commit and daily parse of BED run in its rehearsal, on a scratch copy of the real archive on the workstation, and S2.2c's live commit runs under the budget S2.2b leaves.
      → done in plan 29 (Tasks 10 and 12: Req 12 records a 14 GiB budget (A4); V2 gates BED's full-history file under it, once the roll-forward merges a commit's rows as held; the rehearsal recorded BED's backfill and reparse peaks (A6))
- [x] Review Minor (plan 28 final review, M3): typed rows outside their artifact's scope fence
      are written as a `first_print` at every vintage.
      - `bls_stats.native.diff.diff_vintage` reads `current_state` within the keys of
        `authoritative_scope`, so a typed row outside them finds no state row. Only a by-size
        row at an unexpected `own_code` could be one: S2.1's parse keeps it, and
        `unknown_qcew_own_code` flags it. S1.1 findings §7 scope the by-size rows to Q1 and
        `own_code` 5.
      - Deferred at the owner's triage (plan 28, Task 12 Step 5): latent, and the guard is a
        design choice (a finding, or a state read over the vintage's own keys).
      Size: design. Done when: S2.2b's daily parse guards it, or a read-only scan of the real
      archive shows no such row.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S2.2b at resume (2026-09-25, after S2.2).
      → done in plan 29 (Task 2: diff_vintage keeps only the typed rows inside its artifact's scope; test_a_row_outside_the_fence_is_neither_diffed_nor_written_and_warns; test_the_real_by_size_vintages_hold_no_row_outside_their_fence finds none on the real root)
- [x] Review Minor (plan 28 final review, M4): `history()` is read unbounded on every diff and
      commit.
      - `bls_stats.native.tables.state_version` and `log_commits` read every Delta history
        entry of their table, so their cost grows with the number of commits.
      - Deferred at the owner's triage (plan 28, Task 12 Step 5): negligible at S2.2's scale.
      Size: quick-fix. Done when: they read a bounded window (`DeltaTable.history(limit=…)`), or
      S2.2b's `store maintain` bounds the history, before stage S6's cut-over to the bucket.
      → done 2026-09-25 (/deferred quick fix): `state_version` widens a window from one commit, and `log_commits` reads exactly the commits after the absorbed version; test_the_version_reads_take_a_bounded_window_of_history
- [x] Scan the real catalog headers before S2.2b's first live `commit_catalog` (plan 28 final
      review).
      - The fixtures hold 10 of the 31 catalog artifacts (CES 2 of 7, JOLTS 4 of 10, BED 4 of
        14). A header with an empty or repeated name, a ragged record, or a UTF-8 byte-order mark
        in the others would fail its vintage or mis-key its first field:
        `bls_stats.native.catalog.read_catalog` does not strip a BOM.
      - Deferred at the owner's triage (plan 28, Task 12 Step 5): S2.2 read only V2's two files
        from the real root.
      Size: quick-fix. Done when: a read-only scan of the real root's catalog vintages shows each
      reads, or `read_catalog` handles what it finds, with a test.
      > Left to S2.2b at the /deferred pass (2026-09-25; owner): its Done-when reads the real root.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S2.2b at resume (2026-09-25, after S2.2).
      > At resume (2026-09-25, at S2.2b's scope check) the first live `commit_catalog` became stage S2.2c's. S2.2b's rehearsal commits the real catalogs first, into scratch, so the scan stays S2.2b's and precedes both.
      → done in plan 29 (Task 2: test_every_real_catalog_vintage_reads reads every real catalog vintage through read_catalog; Task 12 Step 4 ran it before the rehearsal's first commit_catalog)

## deferred-quick-fixes — 2026-09-25
The recommendations of the review of the /deferred pass's five quick fixes (`ce72f35..9870619`,
branch `s2.2-native-store`). None is a defect in those fixes.

- [x] Nothing schedules `store maintain` (the quick fixes' review). From 2026-09-25 it compacts
      `ledger/file_vintage` and `ledger/fetch_log` at a capture root, but the runner's launchd
      agent runs only the daily three (`calendar refresh`, `ingest`, `sweep`), no crontab line
      runs it, and the runner is pinned at `b50a254`, before the code. The ledger's small files
      accumulate until the runner runs it. Size: quick-fix. Done when: S2.2b's runner move
      schedules `store maintain` from the runner (weekly, per `docs/bls-stats/cli.md`), or its
      spec records why not.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S2.2b at resume (2026-09-25, after S2.2).
      > Moved to stage S2.2c at resume (2026-09-25, at S2.2b's scope check), which took S2.2b's live steps: the runner move this Done-when names is S2.2c's. S2.2b's spec designs the schedule S2.2c installs, or records why not.
      > Designed by stage S2.2b (C12): the Sunday line in the daily agent's loop, which S2.2c's runner move installs.
      → done 2026-12-15: plan 32 (the Sunday line, installed with the promotion to `bf04cfd`).
- [x] A forced GET that receives a stale copy still records its release `captured` (the quick
      fixes' review). From 2026-09-25 a gated release's due file is GET again when its last GET
      recorded a `Last-Modified` before the gate's, but that forced GET may itself receive a stale
      copy, and `ingest` then records `captured` over the old bytes.
      `LedgerState.last_get_modified` makes the check a comparison of the forced GET's own
      `Last-Modified` with the gate's (`bls_stats.capture.ingest`). Size: quick-fix. Done when:
      S2.2b's spec decides what `captured` must hold and `ingest` checks it, with a test of a
      forced GET that receives a stale copy.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S2.2b at resume (2026-09-25, after S2.2).
      → done in plan 29 (Task 5: C9 decides what captured holds; a forced GET that receives a stale copy defers the release, and a fresh copy the next day captures it; test_a_forced_get_that_receives_a_stale_copy_defers_the_release)
- [ ] `history()` labels its entries from the handle's snapshot (the quick fixes' review; it
      predates them). `DeltaTable.history(limit)` numbers its entries down from the version the
      handle opened at, so a commit landing between `DeltaTable(uri)` and `history()` shifts the
      labels, and `bls_stats.native.tables.log_commits` could drop a commit that belongs in its
      window. Req 7a's single writer makes it unreachable today. Size: quick-fix. Revisit if: a
      second writer can commit to a native table between the open and the read, as at stage S6's
      cut-over, where the single writer holds by convention.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S6.2 at resume (2026-09-25, after S2.2), conditional on its cut-over letting a second writer commit to a native table.

## 29-bls-stats-merge-s2.2b — 2026-09-25
- [ ] No command abandons a failed vintage (stage S2.2b's brainstorming, 2026-09-25).
      - The routine holds a failed data vintage's later vintages `pending` until it is
        `parsed` (S2.2b spec C4), so a vintage whose bytes no code fix can parse holds its
        artifact for good.
      - Deferred: every failure seen so far is a code fix away, and abandoning a print is an
        owner decision with no rule yet.
      Size: design. Revisit if: a failed vintage cannot be parsed by any fix.
      > Held at resume (2026-09-25, after S2.2b; owner): no stage reaches its trigger. S2.2c's live parse is where it could first fire.
- [x] Review Minor (plan 29 final review, M1): a skipped `prebmk` or `jltst` entry can still
      mark an older data release `missed`.
      - `bls_stats.capture.ingest`'s `newest` is computed over every polled release, including
        the ones C8 now records `skipped`, so a `deferred` data release older than such an entry
        in the same poll is recorded `missed` as back-dated.
      - Predates this branch; C8's "publishes no data file" now makes it inconsistent with a
        skipped entry counting toward `newest`.
      - Deferred at the owner's triage (plan 29, Task 13 Step 5): low impact, since the file is
        still captured by `sweep` and bound regardless of the `missed` label.
      Size: quick-fix. Done when: `newest` excludes `skipped` releases, or the back-dating rule
      is shown correct including them, with a test.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S2.2c at resume (2026-09-25, after S2.2b; owner), met before its runner move: the move first runs C8's `skipped` entries live, and a `missed` is permanent.
      → done 2026-09-26 (/deferred quick fix): `newest` leaves out every release the calendar says publishes no data file, in the poll or already `skipped`, by the skip's own check (`_Trigger._non_data_series`); test_an_entry_that_publishes_no_data_file_back_dates_nothing. `specs/bls-stats-spec.md`'s Back-dated bullet (Req 9's S1.3b amendment) predates `skipped`; its next amendment can state the exception
- [x] Review Minor (plan 29 final review, M2): `findings.ledger._transition` reads a finding's
      state, then writes with a predicate on `finding_id` alone, not also the state it read.
      - The read-then-write is not atomic, though a single writer (Req 7a) makes this moot today.
      - A duplicate finding id would make `held["state"].item()` raise a bare `ValueError`
        rather than a clean refusal, but `record` already prevents a duplicate id.
      - Deferred at the owner's triage (plan 29, Task 13 Step 5): no reachable failure today.
      Size: quick-fix. Done when: the write's predicate also checks the state read.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S6.2 at resume (2026-09-25, after S2.2b; owner), with `history()`'s labels and on their condition: the cut-over lets a second writer commit to a native table.
      → done 2026-09-26 (/deferred quick fix): the write's predicate also checks the state read, and `_transition` refuses with `FindingError` (exit 1) when the update sets no row, so a second writer's change in between is neither overwritten nor reported done; test_a_state_changed_between_the_read_and_the_write_is_refused, which also shows the refusal commits nothing. The fix's review (Minor 2) found `add_policy` with the same race: it now marks only findings still `open` at its write; test_a_policy_marks_only_findings_still_open_when_it_writes
- [ ] Review Minor (plan 29 final review, M3): `native.bind._event`'s `(event,) = existing`
      would raise a plain `ValueError`, not `BindError`, if a release ever had two events; the
      CLI maps only `BindError` to exit 2.
      - Unreachable by construction: once a release has an event, no second one is created for
        it.
      - Deferred at the owner's triage (plan 29, Task 13 Step 5): no known path reaches it.
      Size: quick-fix. Revisit if: a bare `ValueError` from `_event` is seen outside a test.
      > Held at resume (2026-09-25, after S2.2b; owner): unreachable by construction, so no stage reaches its trigger.
- [x] Review Minor (plan 29 final review, M4): `docs/bls-stats/concepts/vintage-model.md`'s
      out-of-cycle join text omits the "not before `kt_prev(A)`" condition that `native.bind`
      (`bind.py:351`) and A3 both carry.
      - Deferred at the owner's triage (plan 29, Task 13 Step 5): a docs-accuracy gap, not a
        behavior bug.
      Size: quick-fix. Done when: the page's out-of-cycle paragraph states the condition.
      > Folded into `specs/bls-stats-merge-roadmap.md` stage S2.3 at resume (2026-09-25, after S2.2b; owner): its docs edit this page, which names S2.3 on four lines.
      → closed as moot in plan 30 (2026-12-14): the MkDocs site and the docs folder were removed on 2026-12-13, so the page no longer exists; `native.bind` and A3 carry the condition

## 30-bls-stats-merge-s2.3 — 2026-12-14
- [ ] Isolation fixture's six `monkeypatch.undo()` sites (plan 30 final review):
      `tests/native/test_native_commands.py` ×2, `test_native_commit.py` ×3 and `test_native_n6.py` ×1
      call `monkeypatch.undo()`, which also undoes the root conftest's isolation, since the test shares
      its `monkeypatch`.
      - Not a live breach: every later call passes a tmp root, and the CLI tests re-point `NFP_STORE_URI` first.
      Size: quick-fix. Done when: the isolation fixture patches through its own `MonkeyPatch`, and no test calls `monkeypatch.undo()` on the shared one.

## 31-bls-stats-merge-s2.4 — 2026-09-27
- [ ] Retire S2.4's archive-search tools (plan 31, Planned departure 2):
      `packages/bls-stats/src/bls_stats/tests/archive_search.py`, `wayback_search.py` and their
      test modules reproduce V13's record in `specs/completed/bls-stats-merge-s2.4-results/`,
      which S3's stage spec reads. Size: quick-fix. Done when: the S3 stage spec is written,
      and the four files are deleted.
- [ ] The Wayback Machine's QCEW captures as an M8 source (plan 31, D4): the distinct,
      complete singlefile and by-size captures in
      `specs/completed/bls-stats-merge-s2.4-results/wayback.tsv` would make 2024 Q1–Q4 and
      2025 Q3–Q4 exact per industry and give 26 more quarters some exact prints
      (`quarters.tsv`'s `verdict_industry_wayback`). Proving each complete and reading it needs
      a download from `web.archive.org`, with the owner's leave: the distinct complete bodies
      unlike the seed's are 37 singlefiles of 80–322 MB (5.9 GB in all) and 39 by-size files of
      0.8–2.6 MB. Size: design. Revisit if: a backtest needs as-published per-industry QCEW
      before `T₀` beyond the terminal prints.

## legacy-export-loss — 2026-12-13
- [ ] The legacy export is lost (owner, 2026-12-13: "It no longer exists"). A folder under the owner's home directory
      held the bridge (`store`), the history gate's `store-prev` and the golden
      fixtures `golden/a1`–`a3`. No copy survives: not under `data/`, not in Time Machine, not
      on a mounted volume. The repository `.env` now leaves `NFP_LEGACY_STORE_URI` and
      `NFP_GOLDEN_*` unset, so the bridge and golden tests skip. What it blocks:
      (a) `nfp-vintages status` and `nfp-vintages snapshot` have no store until S5 re-points the consumer
      at the producer; (b) the fidelity references of V5a, V5b and V8, and the A1–A3 golden
      gates, have nothing to compare against; (c) S6.2's copy of the export to the bucket has
      nothing to copy; (d) `scripts/export_legacy_store.py verify` and its docs
      (`docs/architecture/storage-contract.md`, `packages/nfp-vintages/CLAUDE.md`) describe an
      export that is gone. Size: design. Done when: the roadmap's S5 and S6.2 entries and the
      V5a, V5b and V8 verifications are re-scoped without the export (derive-roadmap resume),
      and the docs that describe it are updated.

## 33-monorepo-wiring-and-cleanup — 2026-12-14
- [ ] Roadmap S5 transport choice. The consumer and the producer keep two copies of the FRED,
      ALFRED and HTTP clients. S5 chooses one copy, re-points the consumer packages at it and
      deletes `nfp-download`. Size: plan. Done when: `packages/nfp-download` is gone and no
      `nfp_*` package imports a second transport. See also the feed-parser item below.
- [ ] The feed-parser pair. `nfp_download.release_dates.feed` and `bls_stats.releases.feeds` both
      define `parse_feed`. They are one more transport duplicate and the check script accepts them
      as a named exception. S5 picks one parser and deletes the other. It extends the S5 item above.
      Size: quick-fix. Done when: one `parse_feed` remains and the D1 named exception is removed.
- [ ] The 66 skipped tests. They skip for want of a store or fixtures. Some code is reached only
      by them. Decide for each test: give it a fixture, move it to the new store, or delete it with
      the code it alone reaches. Size: design. Done when: the default suite skips no test for a
      missing store, or each remaining skip has a written reason.
- [x] Remove the model dependents. Eight files imported the model package from outside it.
      Size: design. → done 2026-12-14 (owner decision): the model package, its eight
      dependents and their tests left the repository, and its history was rewritten without
      them. No file imports `jax` or `numpyro` (W11).
- [ ] Move the tests out of `src/`. Each package keeps its tests under `src/<package>/tests/`
      today. A shipped wheel therefore carries them. Size: plan. Done when: every package keeps its
      tests outside `src/` and the check script and the CI paths follow.
- [ ] Choose a type checker or none. mypy was removed in this work because nothing ran it. Pick a
      checker and make it a hard check in `scripts/check.py`, or record that the repository has
      no type checker. Size: design. Done when: the choice is recorded in an ADR and the check
      script and `CLAUDE.md` agree with it.
- [ ] Trim the vulture allowlist. The root `[tool.vulture]` table keeps 19 public names. They are
      9 in `nfp-download`, 4 store-vocabulary constants in `bls-stats` and 6 in `nfp-ingest`.
      Remove each name when S5 re-points or dissolves its package. Size: quick-fix. Done when: the
      `ignore_names` list holds no name from those three groups.
- [ ] Narrow the vulture allowlist. `ignore_names` is global. A future unused name equal to an
      allowlisted name stays hidden. Consider a per-path allowlist or a vulture whitelist file.
      Size: quick-fix. Done when: an unused name that matches an allowlisted name in another
      package is reported.
- [ ] Line length has no enforcement. The root and four package `CLAUDE.md` files say ruff lints at
      line length 100. The ruff `ignore` list holds E501, so no tool checks line length. Choose
      `ruff format` or enforce E501. Size: plan. Done when: the docs and the tools agree, and the
      CI run enforces the choice.
- [ ] Remove `date_list`. It is an unused parameter of the nested `_qcew_series_with_meta` in
      `nfp_ingest.model_data`. Removing it changes a signature, so do it in a task that allows
      behavior changes. Size: quick-fix. Done when: the parameter and its `ignore_names` entry are
      gone and the suite passes.
- [ ] Review the snapshot golden tolerance. The snapshot golden hashes float arrays rounded to 10
      significant digits. That is a relative tolerance of about 1e-10. It lets the Linux CI runner
      match the Mac. The owner may prefer to gate those two golden keys on the machine
      fingerprint, as the posterior golden is gated. Size: design. Done when: the owner chooses
      and the check script follows the choice.
- [ ] Protect `BANNED_TERMS`. It is a repository variable. Repository variables reach
      `pull_request` runs from forks. A fork pull request that edits `scripts/check.py` could print
      the list. Set "Require approval for all outside collaborators", or move the list to a
      secret. Size: quick-fix. Done when: a fork pull request cannot read the list.
- [ ] Check ledger table shape. Add a ledger check to `scripts/check.py` that every table row has
      exactly 9 cells. Several rows held an unescaped pipe in a pattern during this work. Size:
      quick-fix. Done when: a row with 8 or 10 cells fails the check.
- [ ] Confirm two edited ADRs. The bodies of Accepted ADRs 0001 and 0002 were edited in place under
      decision 7 of this work. An Accepted record should change only by supersession. The owner
      confirms the edits or supersedes the two records. Size: quick-fix. Done when: the owner
      has ruled and the records match the ruling.
- [ ] Decide where the baseline comparisons live after plan 33. The default `code` level runs
      `outcomes compare`, `golden compare`, W14 and the W8 test count. Each one fails on an
      intended change until someone re-baselines (`specs/monorepo-baseline.md`,
      "Re-baselining"). The owner decides whether they stay in the default `code` level or move
      to an explicit level. Size: design. Done when: the owner has chosen, and `scripts/check.py`,
      the CI workflow and `CLAUDE.md` follow the choice.
- [ ] Match the banned list to decision 8. Decision 8 of `specs/completed/monorepo-wiring-and-cleanup.md`
      allows no vendor name anywhere. The banned list checks the old project names and six
      payroll terms only. Other commercial data vendors are not machine-checked. The owner
      decides whether to add vendor patterns to the list or to amend decision 8 to say that
      vendors are not machine-checked. Size: quick-fix. Done when: the list and decision 8 agree.
- [ ] Rule on banning the old consumer command name. Under decision 7, the final fix of plan 33
      renamed each use of it in `specs/`. A use that named the command became `nfp-vintages`. A
      use that named an old repository, bucket or file became plain words. It also reworded three home-directory paths that started
      with a lowercase letter or a dot, and widened the W5 home-path pattern to catch them. No
      banned term covers the old command name, so it can come back. The owner decides whether to
      add it to the banned list. Size: quick-fix. Done when: the owner has ruled and the banned
      list agrees with the ruling.

## 32-bls-stats-merge-s2.2c — 2026-12-15
- [ ] The first Sunday `store maintain` on the live root (plan 32). The agent runs it after `sweep`
      on Sundays from 2026-12-15, but no Sunday cycle had run at completion. See
      `packages/bls-stats/CLAUDE.md`, "The daily agent". Size: quick-fix. Done when: a Sunday
      cycle's log shows `store maintain exit 0` with one `<table>: compacted` line per table.
- [ ] Test `promote_runner.sh run` off `main` (plan 32's final review). The only "off main" test
      runs from a directory that is not a git repository. No test runs `run` from a clean
      repository on another branch or on a detached HEAD, so a mutant that weakens the branch
      check survives. See `packages/bls-stats/src/bls_stats/tests/test_live_root_scripts.py` and
      `scripts/promote_runner.sh`. Size: quick-fix. Done when: two tests, after `git switch -c
      other` and after `git checkout --detach`, expect `STOP: run the live steps from main`, and
      the baseline is re-baselined for the two new tests.
      > Owner, 2026-12-15: try to incorporate this in the next stage.
- [ ] Harden `paused()` in `scripts/promote_runner.sh` (plan 32's final review, a Declined to judge
      line). It treats any `launchctl print` failure as "not loaded", so `run` and `move` would
      go ahead if `launchctl` failed for another reason while the agent was loaded. In the
      documented flow, `pause` has just proven the label. Size: quick-fix. Revisit if: a
      `launchctl print` failure other than "could not find service" is seen in a live run.
      > Owner, 2026-12-15: try to incorporate this in the next stage.
- [x] Confirm the night's go-ahead (plan 32, Task 6 Step 12). The owner gave a standing delegation
      in chat, and the executor read it as the explicit yes the step asks for. The owner confirms
      that reading. Size: quick-fix. Done when: the owner has ruled, and the plan's deviation note
      under Step 12 agrees.
      → done 2026-12-15: the owner confirmed the reading in chat. The deviation note under Step 12 stands as written.
