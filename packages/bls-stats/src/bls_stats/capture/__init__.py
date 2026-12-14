"""The capture plane (BLS Req 7d, 8, 9 and 10; merge stages S1.3 and S1.3b).

`layout` names the store paths the capture plane writes and holds BLS F3's layout guard;
`archive` writes raw blobs; `ledger` keeps `file_vintage`, `fetch_log` and the helpers of the
declared-schema tables; `artifacts` lists what each command covers; `check` is the one artifact
check that `sweep`, `ingest` and the calendar commands share; `calendar` keeps
`ledger/release_calendar` and runs `calendar build|refresh`; `ingest` keeps
`ledger/ingest_ledger` and runs the release trigger; `sweep` runs the daily sweep. This module
imports nothing, so `storage` can import `capture.layout` without an import cycle.
"""
