# Monorepo deletion ledger

One row per removal or per kept exception, for the work in `specs/monorepo-wiring-and-cleanup.md`.
A tool hit is a candidate, not a verdict. A removal needs all three conditions of the spec's
evidence rule. A moved test puts `old path → new path` in Item.

Category is one of:

- `removed`
- `moved`
- `merged`
- `kept: named exception`
- `kept: public-facing`
- `left out of import`
- `rewritten`

The rows below record the spec's "Named exceptions" (decision of the owner, in the spec).

| Item | Category | Tool hit | Static search (command → result) | Dynamic search (command → result) | Outside users (reason) | Verdict | By | Commit |
|---|---|---|---|---|---|---|---|---|
| `nfp_download` and `bls_stats.core` FRED, ALFRED and HTTP-session clients (the transport duplicates) | kept: named exception | named exception, spec "Named exceptions" | n/a (accepted in the spec) | n/a (accepted in the spec) | Rewrites with different behavior; roadmap stage S5 chooses between them. Both stay. | kept | owner (spec approval) | n/a (kept) |
| `bls_stats.core.fred` | kept: named exception | named exception, spec "Named exceptions" | n/a (accepted in the spec) | n/a (accepted in the spec) | No caller outside `bls_stats.core`; it is S5's destination. Vulture hits are allowlisted with this reason. | kept | owner (spec approval) | n/a (kept) |
| `bls_stats.core.alfred` | kept: named exception | named exception, spec "Named exceptions" | n/a (accepted in the spec) | n/a (accepted in the spec) | No caller outside `bls_stats.core`; it is S5's destination. Vulture hits are allowlisted with this reason. | kept | owner (spec approval) | n/a (kept) |
| `packages/nfp-ingest/src/nfp_ingest/tests/test_snapshot_model_contract.py` (model dependent) | kept: named exception | named exception, spec "Named exceptions" | n/a (accepted in the spec) | n/a (accepted in the spec) | Imports `[removed]` from outside its member. On the list of eight model dependents; the list only shrinks. | kept | owner (spec approval) | n/a (kept) |
| `packages/nfp-vintages/src/nfp_vintages/tests/test_parity_golden.py` (model dependent) | kept: named exception | named exception, spec "Named exceptions" | n/a (accepted in the spec) | n/a (accepted in the spec) | Imports `[removed]` from outside its member. On the list of eight model dependents; the list only shrinks. | kept | owner (spec approval) | n/a (kept) |
| `packages/nfp-vintages/src/nfp_vintages/tests/test_total_backtest_smoke.py` (model dependent) | kept: named exception | named exception, spec "Named exceptions" | n/a (accepted in the spec) | n/a (accepted in the spec) | Imports `[removed]` from outside its member. On the list of eight model dependents; the list only shrinks. | kept | owner (spec approval) | n/a (kept) |
| `scripts/export_snapshot_fixture.py` (model dependent) | kept: named exception | named exception, spec "Named exceptions" | n/a (accepted in the spec) | n/a (accepted in the spec) | Imports `[removed]` from outside its member. On the list of eight model dependents; the list only shrinks. | kept | owner (spec approval) | n/a (kept) |
| `scripts/run_a3_parity.py` (model dependent) | kept: named exception | named exception, spec "Named exceptions" | n/a (accepted in the spec) | n/a (accepted in the spec) | Imports `[removed]` from outside its member. On the list of eight model dependents; the list only shrinks. | kept | owner (spec approval) | n/a (kept) |
| `scripts/run_a4_backtest.py` (model dependent) | kept: named exception | named exception, spec "Named exceptions" | n/a (accepted in the spec) | n/a (accepted in the spec) | Imports `[removed]` from outside its member. On the list of eight model dependents; the list only shrinks. | kept | owner (spec approval) | n/a (kept) |
| `scripts/run_a5_backtest.py` (model dependent) | kept: named exception | named exception, spec "Named exceptions" | n/a (accepted in the spec) | n/a (accepted in the spec) | Imports `[removed]` from outside its member. On the list of eight model dependents; the list only shrinks. | kept | owner (spec approval) | n/a (kept) |
| `scripts/run_tier1_diagnostics.py` (model dependent) | kept: named exception | named exception, spec "Named exceptions" | n/a (accepted in the spec) | n/a (accepted in the spec) | Reads the old model's backtest output and imports no model code. It is on the list by decision 6, not by the import seal. | kept | owner (spec approval) | n/a (kept) |
