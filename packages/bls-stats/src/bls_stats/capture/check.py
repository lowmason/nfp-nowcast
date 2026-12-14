"""One artifact's check, and the capture run it belongs to (merge stages S1.3 C8–C10, S1.3b C3).

`sweep`, `ingest` and the calendar commands share this module:

- **The refusals** (`refusal`, `open_ledger`), before any request: a root that is a URI rather
  than a local path, a root that holds as-built tables (BLS F3), a system temporary directory
  on another filesystem than the root, and a ledger table that does not read.
- **The run** (`capture_run`): one client from `build_client`, closed when the run ends; the
  ledger state, read once and kept current, since the store has one writer at a time (Req 7a);
  one request hook that paces every request sent at least `PACE_SECONDS` apart, retries
  included, and counts them into `fetch_log.attempts`; and the run's `run_id`.
- **One artifact's check** (`check_artifact`):
  1. a HEAD, for every host but `www.bls.gov` (P12), whose validators equal to the baseline
     end the check `unchanged`, and anything else is `changed`;
  2. a GET into the archive (`capture.archive`) after `changed`, at every check of a
     `www.bls.gov` artifact, and at every check with `force_get`, which sends no HEAD;
  3. the writes, before the next artifact starts: the blob, then the `file_vintage` row,
     then the artifact's `fetch_log` rows in one append. An interrupted run therefore loses
     no vintage: at worst the next run repeats a GET and records it `restamp_only`.

A 404 for an artifact with no vintage is `absent`, not a failure. Every request carries Req 8's
`Accept-Encoding` pin. A check parses nothing: every vintage stays `pending` (BLS Rollout note →
Between the capture stage and Req 11).
"""

from __future__ import annotations

import logging
import os
import tempfile
from collections import Counter
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

from bls_stats.capture.archive import (
    PINNED_HEADERS,
    ArchiveError,
    Capture,
    fetch_to_temp,
    place_blob,
    response_validators,
    wire_headers,
    wire_length,
)
from bls_stats.capture.artifacts import Artifact
from bls_stats.capture.layout import as_built_tables, is_local
from bls_stats.capture.ledger import (
    Ledger,
    LedgerState,
    fetch_log_row,
    file_vintage_row,
    validators_equal,
)
from bls_stats.core.config import Settings
from bls_stats.core.http import Throttle, build_client, get, redact

PACE_SECONDS = 2.0
"""The least time between the starts of two requests, retries and redirect hops included
(S1.3 C9)."""

OUTCOME_ORDER: tuple[str, ...] = ("new_bytes", "restamp_only", "unchanged", "absent", "error")
"""The outcomes a check can end in, in the order a summary counts them."""


@dataclass(frozen=True)
class ArtifactOutcome:
    """How one artifact's check ended.

    Attributes:
        artifact: The artifact checked.
        outcome: The outcome of the check's last `fetch_log` row: `new_bytes`,
            `restamp_only`, `unchanged`, `absent` or `error`.
        byte_size: The wire bytes the check's GET received; 0 when there was none.
        new_vintage: Whether the check created a `file_vintage`.
        seconds: The check's duration on the run's clock.
    """

    artifact: Artifact
    outcome: str
    byte_size: int
    new_vintage: bool
    seconds: float


def utcnow() -> datetime:
    """The current instant in UTC: a capture run's default clock."""
    return datetime.now(UTC)


def run_id(start: datetime, suffix: str = "") -> str:
    """A run's id, from its start instant: `YYYYMMDDTHHMMSS.ffffffZ` in UTC, then `suffix`.

    Args:
        start: The run's start instant, timezone-aware.
        suffix: `""` for `sweep`; `"-ingest"`, `"-calendar-build"` or `"-calendar-refresh"`
            for the other capture commands, so `fetch_log` tells the runs apart (S1.3b C3).

    Returns:
        The id.
    """
    return start.astimezone(UTC).strftime("%Y%m%dT%H%M%S.%fZ") + suffix


def refusal(root: str) -> str | None:
    """Why no capture command may start at `root`, or `None` (S1.3 C2, C9, C10; S1.3b C11).

    Args:
        root: The store root, `Settings.store_uri`.

    Returns:
        The reason: a root that is a URI rather than a local path, since nothing writes one
        before stage S6.2; a root that holds as-built tables (BLS F3); or a system temporary
        directory on another filesystem than the root, or than its nearest existing ancestor.
    """
    if not is_local(root):
        return f"{root} is not a local path; capture writes local roots only until stage S6.2"
    tables = as_built_tables(root)
    if tables:
        return (
            f"{root} holds as-built tables ({', '.join(tables)}); no as-built writer shares a "
            "capture root (BLS F3), so move them aside by hand"
        )
    temp = tempfile.gettempdir()
    anchor = _nearest_existing(Path(root))
    if _device(temp) != _device(anchor):
        return (
            f"the temporary directory {temp} is on another filesystem than {root} (checked at "
            f"{anchor}); point TMPDIR at a directory on the root's filesystem"
        )
    return None


def open_ledger(root: str, command: str, log: logging.Logger) -> tuple[Ledger, LedgerState] | None:
    """Run the refusals, then read the ledger state once: a capture command's start.

    Args:
        root: The store root, `Settings.store_uri`.
        command: The command's name, for the log line, such as `"sweep"`.
        log: The command's logger.

    Returns:
        The ledger and its state, or `None` when the run cannot start, after one ERROR line:
        a refusal, or a ledger table that does not read. The caller then exits 2.
    """
    reason = refusal(root)
    if reason is not None:
        log.error("%s refused: %s", command, reason)
        return None
    ledger = Ledger(root)
    try:
        return ledger, ledger.read_state()
    except Exception as exc:  # any table that does not read: the run cannot start
        log.error("%s cannot start: the ledger under %s does not read: %s", command, root, exc)
        return None


@dataclass
class CaptureRun:
    """One capture run's shared state (S1.3b C3).

    Attributes:
        root: The local store root.
        run_id: The run's id (`run_id`).
        client: The run's one client; its request hook paces and counts every request.
        meter: That hook.
        ledger: The ledger under `root`.
        state: The ledger state, read once at the start and kept current.
        clock: The run's clock.
        sleep: The run's sleep, for the pacing and the retry backoff.
        log: The command's logger, which each check's lines go to.
    """

    root: str
    run_id: str
    client: httpx.Client
    meter: _Meter
    ledger: Ledger
    state: LedgerState
    clock: Callable[[], datetime]
    sleep: Callable[[float], None]
    log: logging.Logger


@contextmanager
def capture_run(
    settings: Settings,
    ledger: Ledger,
    state: LedgerState,
    *,
    start: datetime,
    log: logging.Logger,
    suffix: str = "",
    clock: Callable[[], datetime] = utcnow,
    sleep: Callable[[float], None],
    transport: httpx.BaseTransport | None = None,
    www_transport: httpx.BaseTransport | None = None,
) -> Iterator[CaptureRun]:
    """Open a capture run: its client, closed when the block ends, and its request hooks.

    Args:
        settings: Resolved settings; `store_uri` is the root.
        ledger: The ledger `open_ledger` returned.
        state: The state `open_ledger` read.
        start: The run's start instant, which names it.
        log: The command's logger.
        suffix: The command's `run_id` suffix.
        clock: The run's clock.
        sleep: The run's sleep, for the pacing and the retry backoff.
        transport: Transport for every host but `www.bls.gov`; `None` uses httpx's own.
        www_transport: Transport for `www.bls.gov`; `None` uses the impersonating session.

    Yields:
        The run.
    """
    meter = _Meter(Throttle(PACE_SECONDS, clock=lambda: clock().timestamp(), sleep=sleep), clock)
    with build_client(settings, transport=transport, www_transport=www_transport) as client:
        client.event_hooks = {"request": [meter], "response": [meter.received]}
        yield CaptureRun(
            settings.store_uri,
            run_id(start, suffix),
            client,
            meter,
            ledger,
            state,
            clock,
            sleep,
            log,
        )


def check_artifact(
    run: CaptureRun, artifact: Artifact, *, force_get: bool = False, note: str = ""
) -> ArtifactOutcome:
    """One artifact's check (S1.3 C8): a HEAD, a GET when needed, then the writes in order.

    Args:
        run: The capture run.
        artifact: The artifact to check.
        force_get: Send no HEAD, and GET regardless of validators (S1.3b C3). The GET row's
            outcome follows C6 as for any GET: `new_bytes`, `restamp_only`, `unchanged`,
            `absent` or `error`.
        note: Words for the check's INFO line after the artifact's key, such as
            `"due-date GET"`.

    Returns:
        How the check ended. Its rows are written, and folded into `run.state`.
    """
    started = run.clock()
    rows: list[dict[str, Any]] = []
    vintage: dict[str, Any] | None = None
    if artifact.headable and not force_get:
        rows.append(_head(run, artifact))
    if not rows or rows[-1]["outcome"] == "changed":
        get_row, vintage = _get(run, artifact)
        rows.append(get_row)
    if vintage is not None:
        run.ledger.append_file_vintage(vintage)  # the blob is already in place
    run.ledger.append_fetch_log(rows)
    run.state.record(rows, vintage)
    outcome = rows[-1]["outcome"]
    fetched = sum(row["byte_size"] or 0 for row in rows)
    seconds = (run.clock() - started).total_seconds()
    if outcome == "error":
        run.log.warning("%s: error: %s", artifact.key, rows[-1]["error"])
    noted = f"{note}, " if note else ""
    run.log.info("%s: %s%s, %d bytes, %.1f s", artifact.key, noted, outcome, fetched, seconds)
    return ArtifactOutcome(artifact, outcome, fetched, vintage is not None, seconds)


def summary_line(label: str, outcomes: Sequence[ArtifactOutcome]) -> str:
    """One summary line over some checks' outcomes.

    Args:
        label: The line's label, such as a program.
        outcomes: The checks' outcomes.

    Returns:
        The counts by final outcome, the bytes fetched and the new vintages, as
        `ces: new_bytes 8 | 1,024 bytes fetched | new vintages 8`.
    """
    counts = Counter(outcome.outcome for outcome in outcomes)
    tally = ", ".join(f"{name} {counts[name]}" for name in OUTCOME_ORDER if counts[name])
    fetched = sum(outcome.byte_size for outcome in outcomes)
    new = sum(outcome.new_vintage for outcome in outcomes)
    return f"{label}: {tally} | {fetched:,} bytes fetched | new vintages {new}"


def _nearest_existing(path: Path) -> Path:
    """`path`, or its nearest ancestor that exists: a new root's stand-in (S1.3 C9)."""
    path = path.absolute()
    while not path.exists():
        path = path.parent
    return path


def _device(path: str | Path) -> int:
    return os.stat(path).st_dev


class _Meter:
    """A capture client's request hook: it paces every request sent and counts them per row.

    httpx calls it before each request goes out: each attempt under Req 27's retry policy, and
    each redirect hop, which BLS's flat-file hosts do not issue. A row's `fetched_at` is the
    first send after `begin`, once the pacing wait is over, and its `attempts` is the count.
    Its `received` response hook keeps the latest response, whose status and headers an
    archiving failure's row records (S1.3 C6).
    """

    def __init__(self, throttle: Throttle, clock: Callable[[], datetime]) -> None:
        self._throttle, self._clock = throttle, clock
        self.started_at: datetime | None = None
        self.requests = 0
        self.response: httpx.Response | None = None

    def begin(self) -> None:
        self.started_at, self.requests, self.response = None, 0, None

    def __call__(self, request: httpx.Request) -> None:
        self._throttle.wait()
        if self.started_at is None:
            self.started_at = self._clock()
        self.requests += 1

    def received(self, response: httpx.Response) -> None:
        self.response = response


def _head(run: CaptureRun, artifact: Artifact) -> dict[str, Any]:
    """Step 1: HEAD, and compare the validators with the artifact's baseline."""
    run.meter.begin()
    try:
        response = get(
            run.client, artifact.url, method="HEAD", headers=PINNED_HEADERS, sleep=run.sleep
        )
    except httpx.HTTPError as exc:
        return _failed(run, artifact, "HEAD", exc)
    fields = _response_fields(response)
    baseline = run.state.baselines.get(artifact.key)
    equal = validators_equal(fields["http_last_modified"], fields["etag"], baseline)
    return _row(run, artifact, "HEAD", outcome="unchanged" if equal else "changed", **fields)


def _get(run: CaptureRun, artifact: Artifact) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """Step 2: GET into the archive, and compare the content with the latest vintage."""
    run.meter.begin()
    capture: Capture | None = None
    try:
        with fetch_to_temp(run.client, artifact.url, sleep=run.sleep) as capture:
            return _archive(run, artifact, capture)
    except (httpx.HTTPError, ArchiveError, OSError) as exc:
        return _failed(run, artifact, "GET", exc, capture), None


def _archive(
    run: CaptureRun, artifact: Artifact, capture: Capture
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """A capture against the artifact's latest vintage: a blob and a vintage when it is new."""
    fields = _capture_fields(capture)
    latest = run.state.latest.get(artifact.key)
    if latest is not None and latest.content_sha256 == capture.content_sha256:
        baseline = run.state.baselines.get(artifact.key)
        equal = validators_equal(capture.http_last_modified, capture.etag, baseline)
        fields["file_vintage_id"] = latest.file_vintage_id  # matched, not created
        outcome = "unchanged" if equal else "restamp_only"
        return _row(run, artifact, "GET", outcome=outcome, **fields), None
    place_blob(capture, run.root)
    vintage = file_vintage_row(
        program=artifact.program,
        artifact_key=artifact.key,
        url=artifact.url,
        wire_sha256=capture.wire_sha256,
        content_sha256=capture.content_sha256,
        byte_size=capture.byte_size,
        content_encoding=capture.content_encoding,
        http_last_modified=capture.http_last_modified,
        etag=capture.etag,
        sequence=run.state.next_sequence(artifact.program),
        first_observed_at=_started(run),
    )
    fields["file_vintage_id"] = vintage["file_vintage_id"]
    return _row(run, artifact, "GET", outcome="new_bytes", **fields), vintage


def _failed(
    run: CaptureRun,
    artifact: Artifact,
    method: str,
    exc: Exception,
    capture: Capture | None = None,
) -> dict[str, Any]:
    """The row of a request that failed: `absent` for a 404 with no vintage, else `error`."""
    if isinstance(exc, httpx.HTTPStatusError):
        fields: dict[str, Any] = {"status": exc.response.status_code}
    elif capture is not None:  # the body arrived, and archiving it failed
        fields = _capture_fields(capture)
    elif isinstance(exc, httpx.TransportError) or run.meter.response is None:
        fields = {"status": None}  # a transport failure, mid-body included, has no status (C6)
    else:  # the response arrived, and its body did not archive (C3)
        fields = _response_fields(run.meter.response)
    if fields["status"] == 404 and artifact.key not in run.state.latest:
        return _row(run, artifact, method, outcome="absent", **fields)
    error = redact(f"{type(exc).__name__}: {exc}")
    return _row(run, artifact, method, outcome="error", error=error, **fields)


def _response_fields(response: httpx.Response) -> dict[str, Any]:
    """A row's response columns: the status, the validators, and the wire length and encoding."""
    last_modified, etag = response_validators(response)
    return {
        "status": response.status_code,
        "http_last_modified": last_modified,
        "etag": etag,
        "content_length": wire_length(response),
        "content_encoding": wire_headers(response).get("content-encoding"),
    }


def _capture_fields(capture: Capture) -> dict[str, Any]:
    """A GET row's response and body columns, from its capture."""
    return {
        "status": capture.status,
        "http_last_modified": capture.http_last_modified,
        "etag": capture.etag,
        "content_length": capture.wire_content_length,
        "content_encoding": capture.wire_content_encoding,
        "wire_sha256": capture.wire_sha256,
        "content_sha256": capture.content_sha256,
        "byte_size": capture.byte_size,
    }


def _row(run: CaptureRun, artifact: Artifact, method: str, **fields: Any) -> dict[str, Any]:
    """The `fetch_log` row of the request the meter has just counted."""
    return fetch_log_row(
        run_id=run.run_id,
        fetched_at=_started(run),
        program=artifact.program,
        artifact_key=artifact.key,
        url=artifact.url,
        method=method,
        attempts=run.meter.requests,
        **fields,
    )


def _started(run: CaptureRun) -> datetime:
    """The current request's start: its first send, or now if none was sent."""
    return run.meter.started_at or run.clock()
