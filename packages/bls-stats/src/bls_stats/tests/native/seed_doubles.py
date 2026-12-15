"""A seeded fixture store for binding and the routine (merge stage S2.2b C3–C5).

`log_run` writes the `fetch_log` rows of the capture run that created some vintages, so
`native.bind.seed_of` finds the program's seed among them. `archived_store`'s fifteen fixtures
were cut from plan 25's seed run (`RUN`), so one `log_run` over them seeds all four programs:
CES, JOLTS and BED at their real `T₀`s, and QCEW earlier, since the fixtures hold two of its 49
seed vintages. `write_releases` gives the store a release calendar, and `seeded_store` puts it
all together with each program's `seed` event and the release its seed declares its `t_max`
from (`SEED_RELEASES`; merge stage S2.3 C4). `PLAN_25_T0` and `PLAN_25_SIZES` are the real
root's seed, which the `real_store` tests check.
"""

from collections.abc import Iterable, Mapping, Sequence
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from bls_stats.capture.artifacts import BLS_ICS_URL, CALENDAR_PROGRAM, calendar_artifact
from bls_stats.capture.calendar import calendar_rows, write_calendar
from bls_stats.capture.ledger import Ledger, fetch_log_row, file_vintage_row
from bls_stats.native.bind import seed_of
from bls_stats.native.events import put_event
from bls_stats.registry import REGISTRY
from bls_stats.releases.calendar import EASTERN, CalendarRow
from native_doubles import archived_store

RUN = "20260923T224629.243681Z"
"""Plan 25's seed run, which created every archived fixture."""

PLAN_25_T0: dict[str, datetime] = {
    "ces": datetime(2026, 9, 23, 22, 46, 59, 324222, tzinfo=UTC),
    "jolts": datetime(2026, 9, 23, 22, 47, 43, 397748, tzinfo=UTC),
    "bed": datetime(2026, 9, 23, 22, 48, 43, 487450, tzinfo=UTC),
    "qcew": datetime(2026, 9, 23, 22, 55, 15, 669427, tzinfo=UTC),
}
"""Each program's `T₀` on the real root: the latest `first_observed_at` among its seed vintages
(plan 25, Task 11 Step 6). The fixtures' own QCEW `T₀` is earlier, 22:55:04.050144."""

PLAN_25_SIZES: dict[str, int] = {"ces": 8, "jolts": 11, "bed": 15, "qcew": 49}
"""Each program's seed vintages on the real root, 83 in all (merge stage S2.2b, C5)."""

SEED_RELEASES: tuple[tuple[str, str, datetime, date], ...] = (
    ("ces", "empsit", datetime(2026, 9, 4, 12, 30, tzinfo=UTC), date(2026, 8, 12)),
    ("jolts", "jolts", datetime(2026, 9, 1, 14, 0, tzinfo=UTC), date(2026, 7, 31)),
    ("bed", "cewbd", datetime(2026, 7, 29, 14, 0, tzinfo=UTC), date(2025, 12, 12)),
    ("qcew", "cewqtr", datetime(2026, 8, 28, 14, 0, tzinfo=UTC), date(2026, 3, 12)),
)
"""Each program's latest release at or before its `T₀`, with its `ref_date`, as the real calendar
lists it: the release each seed declares its `t_max` from (merge stage S2.3 C4)."""


def log_run(root: str, rows: Sequence[Mapping[str, Any]], run_id: str = RUN) -> None:
    """The `new_bytes` `fetch_log` rows of the run that created `rows`' vintages.

    Args:
        root: The store root.
        rows: The vintages' `file_vintage` rows; each request is logged at its vintage's
            `first_observed_at`.
        run_id: The run.
    """
    Ledger(root).append_fetch_log(
        [
            fetch_log_row(
                run_id=run_id,
                fetched_at=row["first_observed_at"],
                program=row["program"],
                artifact_key=row["artifact_key"],
                url=row["url"],
                method="GET",
                status=200,
                attempts=1,
                outcome="new_bytes",
                file_vintage_id=row["file_vintage_id"],
            )
            for row in rows
        ]
    )


def write_releases(
    root: str,
    releases: Iterable[tuple[Any, ...]],
    *,
    observed: datetime = datetime(2026, 9, 24, 15, tzinfo=UTC),
    sequence: int = 1,
) -> None:
    """A release calendar: one `bls.ics` vintage listing its releases.

    It writes the vintage's `file_vintage` row, with no blob, and overwrites
    `ledger/release_calendar` with its rows; `resolved_calendar` joins the two. A release given
    a `ref_date` is listed as the `schedule` source gives it, since `bls.ics` gives none. With no
    release it writes nothing.

    Args:
        root: The store root.
        releases: Each (program, series, instant) or (program, series, instant, ref_date), the
            instant timezone-aware; a date stands for a release with no time.
        observed: The vintage's `first_observed_at`: a later calendar needs a later one.
        sequence: The vintage's `sequence`.
    """
    listed = []
    for program, series, at, *dated in releases:
        timed = isinstance(at, datetime)
        day = at.astimezone(EASTERN).date() if timed else at
        ref = dated[0] if dated else None
        listed.append(CalendarRow(program, series, ref, day, at if timed else None))
    if not listed:
        return
    artifact = calendar_artifact(BLS_ICS_URL)
    row = file_vintage_row(
        program=CALENDAR_PROGRAM,
        artifact_key=artifact.key,
        url=BLS_ICS_URL,
        wire_sha256="0" * 64,
        content_sha256="0" * 64,
        byte_size=0,
        content_encoding=None,
        http_last_modified=None,
        etag=None,
        sequence=sequence,
        first_observed_at=observed,
    )
    Ledger(root).append_file_vintage(row)
    vintage = {
        "artifact_key": artifact.key,
        "file_vintage_id": row["file_vintage_id"],
        "first_observed_at": observed,
    }
    undated = [release for release in listed if release.ref_date is None]
    dated_rows = [release for release in listed if release.ref_date is not None]
    rows = [
        *calendar_rows(undated, source="bls_ics", **vintage),
        *calendar_rows(dated_rows, source="schedule", **vintage),
    ]
    write_calendar(root, rows)


def seeded_store(root: Path, releases: Iterable[tuple[Any, ...]] = ()) -> list[dict]:
    """The archived fixtures under `root`, created by `RUN`, with a calendar and the seed events.

    Args:
        root: An empty directory.
        releases: The calendar's releases (`write_releases`), after `SEED_RELEASES`.

    Returns:
        The fixtures' `file_vintage` rows, each still `pending`.
    """
    rows = archived_store(root)
    log_run(str(root), rows)
    write_releases(str(root), [*SEED_RELEASES, *releases])
    for program in REGISTRY:
        put_event(str(root), seed_of(str(root), program).event)
    return rows
