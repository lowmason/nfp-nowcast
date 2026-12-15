# bls-stats

The BLS producer of this workspace. It came here as a snapshot import
(`specs/bls-stats-merge.md` M1, M2).

## Overview

`bls-stats` captures BLS program files and lands every print in a Delta Lake vintage store at
`NFP_STORE_URI`. It is headed for a single role: BLS capture, the native observation store, the
seed path and the CES-coded layer (`specs/bls-stats-spec.md`, as amended by
`specs/bls-stats-merge.md` M5, P1–P12). The `nfp-*` packages become its consumers in stage S5.

- **It imports no `nfp_*` package — ever.** It carries its own registry, series-ID grammar,
  release calendar and reference data.
- **Docstrings are Google style.**

## Key Commands

```bash
uv run bls-stats --help                      # sweep, ingest, backfill, reparse, calendar, gaps, store, findings, doctor
uv run bls-stats findings list               # warn and block findings (read-only)
uv run bls-stats doctor                      # pre-flight: env, deltalake, store, bucket checks (skipped locally), BLS
uv run bls-stats calendar show --program ces # the resolved release calendar (read-only)
# sweep, ingest, calendar build|refresh, backfill, reparse, findings ack|resolve and store
# maintain write the store. Against the live root, which stage S2.2c seeded, only the agent's
# cycle and the two paused routes run them (The daily agent, below). Here they read and write
# data/dev-store, the clone .env names.
uv run pytest packages/bls-stats             # offline suite (addopts deselects network and slow)
uv run python packages/bls-stats/src/bls_stats/tests/capture_fixtures.py [feeds|calendar|labstat|bd-series]   # refresh live fixtures (network)
```

## The daily agent

launchd runs the runner worktree, `<runner-dir>`, a detached checkout of this repository, at
11:00 America/New_York. Its plist's `ProgramArguments` are `/bin/sh`, `-c` and this line, with
`<runner-dir>` filled in. It runs `store maintain` on Sundays, after `sweep`:

```sh
B=<runner-dir>/.venv/bin/bls-stats; worst=0; for c in "calendar refresh" ingest sweep; do $B $c; rc=$?; echo "$c exit $rc"; if [ $rc -gt $worst ]; then worst=$rc; fi; done; if [ "$(date +%u)" = 7 ]; then $B store maintain; rc=$?; echo "store maintain exit $rc"; if [ $rc -gt $worst ]; then worst=$rc; fi; fi; exit $worst
```

A write to the live root outside the cycle runs between `scripts/promote_runner.sh pause` and
`scripts/promote_runner.sh resume`, with the agent paused, by one of two routes (ADR 0002):

- a stage's live steps run through `scripts/promote_runner.sh run`, from the main checkout's
  committed code on `main`, before `move`;
- any other write, for example the way out of an N6 halt, runs from the runner's own
  `.venv/bin/bls-stats`.

## Configuration (P10)

- `load_settings()` (`core/config.py`) reads `os.environ` only.
- `FRED_API_KEY` fills `Settings.fred_api_key`, which the FRED and ALFRED clients read.
- The CLI entry callback (`cli.main`) loads `<NFP_BASE_DIR>/.env` once. `.project.env` is
  retired.
- `NFP_STORE_URI` is the store root. Its default is `data/store` under `base_dir()`
  (`NFP_BASE_DIR`, else the workspace root).
- `AWS_ENDPOINT_URL` is retired. Tests pass the in-process double's endpoint programmatically,
  through `Settings.endpoint_url`.
- The metadata-cache and unsafe-rename variables retired in stage S1.2 (BLS Req 2, Req 7a).

## Transport (P12)

- `core.http.build_client` mounts `core.impersonate.ImpersonatingTransport` at `www.bls.gov`.
  - Every request to that host goes through curl_cffi impersonating Chrome, with Chrome's own
    headers.
  - Every other host keeps httpx and the descriptive User-Agent.
  - No call site chooses; `tests/core/test_transport_routing.py` proves the routing.
  - Cookies that `www.bls.gov` sets stay in the curl session's jar, and none reach the httpx
    hosts.
- One retry policy (Req 27): a 4xx, 429 included, fails fast, and a 5xx or a transport error
  retries with backoff.
- `api_key` and `registrationkey` values are redacted from `core.http`'s log lines and error
  messages, and from httpx's own request log line (a filter on the `httpx` logger). A raised
  `HTTPStatusError` still holds them in `request.url`; never log that.
- `core/fred.py` and `core/alfred.py` are the FRED and ALFRED clients.
  - ALFRED resolution keys on BLS series IDs.
  - The `nfp-download` copies stay in use until S5.6.
- BLS V1's canary is `tests/core/test_bls_v1_canary.py`, marked `network`. Stage S6.2 re-runs
  it from the AWS host.

## Capture (stages S1.3 and S1.3b)

- The daily cycle is `calendar refresh`, `ingest`, then `sweep`. Each captures through one
  shared check (`capture/check.py`): a HEAD except on `www.bls.gov`, a GET into the archive
  (`capture/archive.py`, under `raw/blob/`), then `ledger/file_vintage` and `ledger/fetch_log`
  (`capture/ledger.py`). `ingest` and `sweep` end by binding, diffing and committing every
  `pending` vintage of each seeded program (`native.driver.parse_pending`; merge stage S2.2b
  C7); a program with no `seed` event is left `pending`. `calendar build|refresh` mark each
  `_calendar` vintage `parsed` or `failed` instead, with no event (C7).
  - `sweep` (`capture/sweep.py`) checks Req 8's 84 artifacts (`capture/artifacts.py`), with the
    due-date GET the calendar decides.
  - `ingest` (`capture/ingest.py`) polls the feeds, gates each release on the calendar's
    `scheduled_at`, captures its due files, and records its status in `ledger/ingest_ledger`.
  - `calendar build|refresh` (`capture/calendar.py`) capture `bls.ics` and the calendar's pages
    under the pseudo-program `_calendar`, and rebuild `ledger/release_calendar` from every
    archived vintage. `releases/calendar.py` and `releases/ics.py` parse them.
- No release time is a code constant (Req 10, invariant 27): the gate's instant is the
  calendar's, and `tests/capture/test_release_times.py` scans for one.
- A local root holding `ledger/` or `raw/` is a capture root (`capture/layout.py`, BLS F3):
  - the capture commands refuse a root holding as-built tables, a URI root, and a temporary
    directory on another filesystem (`capture/check.py`);
  - `backfill`, `reparse` and `gaps` require a capture root instead, and exit 2 at any other,
    before any request (merge stage S2.2b C5, C6, C11). `LayoutError` and `VintageStore`
    retired with the as-built store (C15).
- Each program's `T₀` is fixed once `backfill` seeds it: the latest `first_observed_at` among
  the vintages of its earliest `new_bytes` `fetch_log` run (`native.bind.seed_of`; merge stage
  S2.2b C5). Stage S2.2c seeded the live root at plan 25's `T₀`s. The agent's cycle writes it,
  and so do the two routes that run with the agent paused (The daily agent, above). Nothing
  else writes it, because a second writer would break Req 7a's single-writer rule. This
  checkout's `.env` names `data/dev-store`, a clone of the live root that `scripts/refresh_dev_store.sh`
  recreates, and only the runner's own `.env` names the live root (ADR 0001). A sweep here
  still downloads about 7.1 GB.
- `capture/__init__.py` imports nothing, so `storage` can import `capture.layout` without a
  cycle.

## Package Structure

```
src/bls_stats/
├── cli.py            # typer app (thin adapters) + the .env entry callback
├── registry.py       # program registry (feeds, URLs, series grammar)
├── capture/          # layout, archive, ledger, artifacts, check, sweep (S1.3); calendar, ingest (S1.3b)
├── core/             # config, http (client, P12 routing, retry), impersonate, fred, alfred, periods, series_id
├── engines/          # api_v2; qcew (read_zip_csv, BY_SIZE_SPELLINGS: native/qcew.py's ZIP reader —
│                     # the rest, and labstat.py entire, retired at S2.2b, C15)
├── native/           # tags (vocabularies, code→tag tables), labstat, qcew, parse and its checks (S2.1);
│                     # events (release_event), rows (typing, row checks), tables (the log, current_state,
│                     # the roll-forward), diff (scopes, the differ), commit (commit, commit_archive, N6,
│                     # the halt, mark_vintage), catalog (series_catalog_vintage), reads (S2.2); bind
│                     # (roles, release series, the binding rule) and driver (the routine: seed, parse,
│                     # parse_pending — the commands' one dispatch) (S2.2b); footprint (footprint,
│                     # prints_of), classify (declaring, the rules), counters, and the breaker in
│                     # commit (S2.3)
├── findings/         # rules (Req 15's registry), ledger (finding, finding_policy, acknowledge, resolve) (S2.1, S2.2b)
├── reference/        # vendored data: Census state table, tag tables, MANIFEST.tsv (Req 25; S2.1)
├── releases/         # calendar page parsers, ics (bls.ics), feeds
├── storage/          # doctor (pre-flight checks); delta, reads and backend retired at S2.2b (C15)
└── tests/            # the offline suite (moved here from the repository-root tests/ in S0)
```

## Tests

- Tests live in `src/bls_stats/tests/`; fixtures are in `tests/fixtures/`.
- Two modules were renamed on entry, because their basenames collided with consumer modules:
  `releases/test_release_calendar.py` and `core/test_core_http.py`.
- The workspace `conftest.py` isolates unmarked tests from every store (M13).
- `test_store_isolation.py` is V3's producer-side self-test.
- The S3 tests (`storage/test_doctor.py`) run unmarked against the loopback `s3_double` fixture;
  `storage/test_delta.py` retired with `storage/delta.py` (merge stage S2.2b, C15).
- `tests/fixtures/archive/` holds archived blobs cut from the real root's pinned vintages by
  `tests/archive_fixtures.py` (read-only; run manually), with `vintages.json` naming each.
  `tests/native/native_doubles.py` lays them down as a store. The blobs are allowlisted in
  `v18-allowlist.txt`: V18's grep reads their compressed bytes.
- Test basenames are unique across the workspace (pytest's prepend import mode); this is why
  `native/test_native_labstat.py` was not named `test_labstat.py`, which used to collide with
  `engines/test_labstat.py` before that module retired (merge stage S2.2b, C15).
- `tests/native/store_doubles.py` derives later vintages of an archived fixture, byte for byte
  deterministic, for the native store's tests (S2.2). `native/test_native_v2.py` is BLS V2
  through the seam: `real_store` and `slow`, it copies one vintage and the calendar out of the
  live root and measures the seed commit and the daily re-diff in a subprocess (S2.3).
