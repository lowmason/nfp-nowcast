# Architecture decision records

One decision per record, numbered permanently. A record's Context is a snapshot as of its date.
Once a record is `Accepted` it is immutable except for its Status line: a decision changes by a
new record that supersedes it, and the old one's Status becomes `Superseded by NNNN`. A record
whose decision no longer applies, with nothing replacing it, becomes `Deprecated` and stays here
as history.

| # | Decision | Status | Date |
|---|---|---|---|
| [0001](0001-split-the-live-root-from-the-dev-store.md) | Split the live root from the dev store | Accepted | 2026-09-28 |
| [0002](0002-promote-the-runner-at-every-stage-exit.md) | Promote the runner at every stage Exit | Accepted | 2026-09-28 |
