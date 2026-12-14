#!/usr/bin/env python3
"""The monorepo check script: the single definition of "passing" for the wiring and cleanup work.

Levels (subcommands):

- ``golden capture <out.json>`` / ``golden compare <baseline.json>``: content hashes of the
  golden outputs (snapshot-contract fixture, parsed producer fixtures, CLI help text, posterior
  summary).
- ``outcomes capture <out.tsv> [--full]`` / ``outcomes compare <baseline.tsv> [--full]
  [--moves <ledger.md>]``: the outcome of every test id.
- ``docs``: W5 (banned terms, home paths, early work dates), W9 (the ``CLAUDE.md`` hierarchy),
  W13 (dangling repository paths) and a secret scan. Needs git and a system Python only.

Each step prints ``<id> pass|fail|skipped <detail>``. The script exits 0 when nothing failed and
1 otherwise. Module-level imports are stdlib only; third-party and workspace imports happen
inside the functions that need them.

Usage:
    uv run python scripts/check.py golden capture /tmp/g.json
    uv run python scripts/check.py outcomes compare specs/monorepo-baseline/default.tsv
    python3 scripts/check.py docs
"""

from __future__ import annotations

import argparse
import dataclasses
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ElementTree
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPORTER = ROOT / "scripts" / "export_snapshot_fixture.py"
COMMITTED_SNAPSHOT = (
    ROOT / "packages" / "[removed]" / "src" / "[removed]" / "tests" / "golden" / "snapshot_contract"
)
SNAPSHOT_FILES = (
    "expected_arrays.npz",
    "expected_meta.json",
    "snapshot_arrays.npz",
    "snapshot_meta.json",
)
POSTERIOR_SCRIPT = (
    ROOT / "packages" / "[removed]" / "src" / "[removed]" / "tests" / "golden_posterior.py"
)
BLS_FIXTURES = ROOT / "packages" / "bls-stats" / "src" / "bls_stats" / "tests" / "fixtures"

#: LABSTAT file prefix -> the `program` argument of `parse_labstat`.
LABSTAT_PROGRAMS = {"bd": "bed", "ce": "ces", "jt": "jolts"}
#: LABSTAT fixtures the data parser does not accept, with the reason.
LABSTAT_SKIPPED = {"bd.series.sample.txt": "a series file, not a data file"}
#: Archive LABSTAT data blobs (gzipped) -> the `program` argument, as the DATA map of
#: `test_native_labstat.py` passes it.
ARCHIVE_LABSTAT = {
    "ces/ce.data.0.AllCESSeries.gz": "ces",
    "jolts/jt.data.1.AllItems.gz": "jolts",
    "bed/bd.data.1.AllItems.gz": "bed",
}
#: Archive QCEW ZIPs parsed by `parse_qcew`, as `test_native_qcew.py` reads them.
ARCHIVE_QCEW = ("qcew/2025_qtrly_singlefile.zip", "qcew/2025_q1_by_size.zip")
#: Feed file stem (before the first dot) -> the `program` argument of `parse_feed`,
#: as `test_feeds.py` passes it.
FEED_PROGRAMS = {"empsit": "ces", "jolts": "jolts", "cewbd": "bed", "cewqtr": "qcew"}

#: Typer apps walked for help text: console script -> (module, attribute).
TYPER_CLIS = {
    "bls-stats": ("bls_stats.cli", "app"),
    "nfp-vintages": ("nfp_vintages.__main__", "app"),
}
#: Console scripts captured as plain stdout of `--help` (no Click group to walk).
PLAIN_CLIS = ("nfp-nowcast",)
HELP_TERMINAL = {
    "COLUMNS": "100",
    "LINES": "50",
    "NO_COLOR": "1",
    "TERM": "dumb",
    "LC_ALL": "C.UTF-8",
    "LANG": "C.UTF-8",
}
HELP_BASE_DIR = "/nonexistent/nfp-base"
SCRUBBED_PREFIXES = ("NFP_", "BLS_", "FRED_", "AWS_")
SCRUBBED_NAMES = ("FORCE_COLOR", "CLICOLOR_FORCE", "PYTHONPATH")
#: A home-directory prefix. Built from parts so this file cannot match its own scan.
HOME_PREFIX = re.compile("/" + "Users/|/" + "home/|~/" + "[A-Z]")

POSTERIOR_KEY = "posterior"
FINGERPRINT_KEY = "posterior/fingerprint"

OUTCOMES = ("passed", "skipped", "failed", "error")
SUMMARY_COUNT = re.compile(r"(\d+) (passed|skipped|failed|errors?|deselected|xfailed|xpassed)")


class CheckError(RuntimeError):
    """A capture could not run, or produced output that cannot be trusted."""


def report(step: str, status: str, detail: str = "") -> None:
    """Print one step's result line: ``<id> pass|fail|skipped <detail>``."""
    print(f"{step} {status} {detail}".rstrip(), flush=True)


def sha256(data: bytes | str) -> str:
    """SHA-256 hex digest of bytes, or of a string's UTF-8 encoding."""
    if isinstance(data, str):
        data = data.encode()
    return hashlib.sha256(data).hexdigest()


# --------------------------------------------------------------------------- golden hashes


def content_hash_npz(path: Path) -> str:
    """Hash an ``.npz`` by its arrays, not its bytes (which embed zip timestamps).

    SHA-256 over the arrays sorted by name, each contributing its name, ``dtype.str``, shape and
    raw bytes. Every array loads with ``allow_pickle=False``.
    """
    import numpy as np

    digest = hashlib.sha256()
    with np.load(path, allow_pickle=False) as npz:
        for name in sorted(npz.files):
            array = np.ascontiguousarray(npz[name])
            for part in (name, array.dtype.str, repr(array.shape)):
                digest.update(part.encode())
                digest.update(b"\0")
            digest.update(array.tobytes())
            digest.update(b"\0")
    return digest.hexdigest()


def content_hash_json(path: Path) -> str:
    """Hash a JSON file's content, sorted, without its top-level ``generator`` key."""
    obj = json.loads(path.read_text())
    if isinstance(obj, dict):
        obj.pop("generator", None)
    return sha256(json.dumps(obj, sort_keys=True))


def content_hash(path: Path) -> str:
    """Content hash of a snapshot-contract file, by its suffix."""
    if path.suffix == ".npz":
        return content_hash_npz(path)
    if path.suffix == ".json":
        return content_hash_json(path)
    raise CheckError(f"no content hash for {path.name}")


def frame_hash(df) -> str:
    """Hash a Polars frame: its schema, then its rows sorted by every column, as CSV."""
    return sha256(str(df.schema) + "\n" + df.sort(df.columns).write_csv())


def records_hash(items: list) -> str:
    """Hash a list of dataclass records, order-free: the sorted JSON of each ``asdict``."""
    rows = sorted(
        json.dumps(dataclasses.asdict(item), sort_keys=True, default=str) for item in items
    )
    return sha256(json.dumps(rows))


def snapshot_goldens() -> dict[str, str]:
    """Hash the four files the snapshot exporter writes, and check them against the commit."""
    goldens: dict[str, str] = {}
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        run([sys.executable, str(EXPORTER), str(out)])
        written = sorted(p.name for p in out.iterdir())
        if written != sorted(SNAPSHOT_FILES):
            raise CheckError(f"the exporter wrote {written}, expected {sorted(SNAPSHOT_FILES)}")
        equal = True
        for name in SNAPSHOT_FILES:
            goldens[f"snapshot/{name}"] = content_hash(out / name)
            equal &= goldens[f"snapshot/{name}"] == content_hash(COMMITTED_SNAPSHOT / name)
    goldens["snapshot/equals_committed"] = "true" if equal else "false"
    return goldens


def bls_goldens() -> dict[str, str]:
    """Hash what the producer's parsers make of its committed fixtures."""
    from bls_stats.native.labstat import parse_labstat
    from bls_stats.native.qcew import parse_qcew
    from bls_stats.releases.feeds import parse_feed
    from bls_stats.releases.ics import parse_ics

    goldens: dict[str, str] = {}
    for path in sorted((BLS_FIXTURES / "labstat").glob("*.txt")):
        if path.name in LABSTAT_SKIPPED:
            report(f"golden bls/labstat/{path.name}", "skipped", LABSTAT_SKIPPED[path.name])
            continue
        program = LABSTAT_PROGRAMS[path.name.split(".")[0]]
        goldens[f"bls/labstat/{path.name}"] = frame_hash(parse_labstat(path, program))
    qcew = BLS_FIXTURES / "qcew" / "2025_qtrly_singlefile_sample.zip"
    goldens[f"bls/qcew/{qcew.name}"] = frame_hash(parse_qcew(qcew))
    for path in sorted((BLS_FIXTURES / "feeds").glob("*.xml")):
        program = FEED_PROGRAMS[path.name.split(".")[0]]
        goldens[f"bls/feeds/{path.name}"] = records_hash(parse_feed(path.read_bytes(), program))
    ics = BLS_FIXTURES / "calendar" / "bls.ics"
    goldens[f"bls/calendar/{ics.name}"] = records_hash(parse_ics(ics.read_bytes()))
    archive = BLS_FIXTURES / "archive"
    with tempfile.TemporaryDirectory() as tmp:
        for name, program in sorted(ARCHIVE_LABSTAT.items()):
            data = Path(tmp) / "data"
            data.write_bytes(gzip.decompress((archive / name).read_bytes()))
            goldens[f"bls/archive/{name}"] = frame_hash(parse_labstat(data, program))
    for name in ARCHIVE_QCEW:
        goldens[f"bls/archive/{name}"] = frame_hash(parse_qcew(archive / name))
    return goldens


def help_env() -> dict[str, str]:
    """The environment for help capture: no project variables, a fixed dummy base, a dumb tty.

    The CLIs load ``<NFP_BASE_DIR>/.env`` in their entry callback and Typer prints option
    defaults, so any project variable or real path could leak into the text.
    """
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(SCRUBBED_PREFIXES) and key not in SCRUBBED_NAMES
    }
    env.update(HELP_TERMINAL)
    env["NFP_BASE_DIR"] = HELP_BASE_DIR
    return env


_WALK = """
import importlib, json, sys
import typer.main

def walk(command, path):
    yield path
    for name in sorted(getattr(command, "commands", {}) or {}):
        sub = command.commands[name]
        if not getattr(sub, "hidden", False):
            yield from walk(sub, [*path, name])

app = getattr(importlib.import_module(sys.argv[1]), sys.argv[2])
print(json.dumps(list(walk(typer.main.get_command(app), []))))
"""


def console_script(name: str) -> Path:
    """The workspace venv's console script for a CLI, beside the running interpreter."""
    path = Path(sys.executable).parent / name
    if not path.exists():
        raise CheckError(f"console script {name} not found beside {sys.executable}")
    return path


def help_goldens() -> dict[str, str]:
    """Hash the ``--help`` text of each CLI and each of its (sub)commands."""
    env = help_env()
    texts: dict[str, str] = {}
    for cli, (module, attr) in TYPER_CLIS.items():
        walked = run([sys.executable, "-c", _WALK, module, attr], env=env, cwd=Path("/"))
        for path in json.loads(walked):
            command = [str(console_script(cli)), *path, "--help"]
            texts[" ".join([cli, *path])] = run(command, env=env, cwd=Path("/"))
    for cli in PLAIN_CLIS:
        texts[cli] = run([str(console_script(cli)), "--help"], env=env, cwd=Path("/"))
    leaks = sorted(key for key, text in texts.items() if HOME_PREFIX.search(text))
    if leaks:
        raise CheckError(f"help text names a home directory: {leaks}")
    return {f"help/{key}": sha256(text) for key, text in sorted(texts.items())}


def posterior_goldens() -> dict[str, str]:
    """Hash the posterior summary script's JSON, with its fingerprint stored beside the hash."""
    env = dict(os.environ, JAX_PLATFORMS="cpu")
    stdout = run([sys.executable, str(POSTERIOR_SCRIPT)], env=env)
    try:
        payload = json.loads(stdout)
    except json.JSONDecodeError as exc:
        raise CheckError(f"the posterior script printed more than its JSON: {exc}") from exc
    return {
        POSTERIOR_KEY: sha256(json.dumps(payload, sort_keys=True)),
        FINGERPRINT_KEY: json.dumps(payload["fingerprint"], sort_keys=True),
    }


def capture_goldens() -> dict[str, str]:
    """Capture every golden key: snapshot, producer fixtures, help text and posterior."""
    goldens: dict[str, str] = {}
    for part in (snapshot_goldens, bls_goldens, help_goldens, posterior_goldens):
        goldens.update(part())
    return dict(sorted(goldens.items()))


def golden_capture(out: Path) -> int:
    """Write the golden hashes to ``out`` as JSON."""
    goldens = capture_goldens()
    out.write_text(json.dumps(goldens, indent=2, sort_keys=True) + "\n")
    if goldens["snapshot/equals_committed"] != "true":
        report("golden snapshot/equals_committed", "fail", "export differs from committed fixture")
        return 1
    report("golden capture", "pass", f"{len(goldens)} keys -> {out}")
    return 0


def golden_compare(baseline_path: Path) -> int:
    """Capture the goldens again and compare every key with the baseline."""
    baseline = json.loads(baseline_path.read_text())
    current = capture_goldens()
    failed = 0
    for key in sorted(set(baseline) | set(current)):
        if key == FINGERPRINT_KEY:
            continue
        if key == POSTERIOR_KEY and baseline.get(FINGERPRINT_KEY) != current.get(FINGERPRINT_KEY):
            report("golden posterior", "skipped", "fingerprint differs")
            continue
        if key not in current:
            status, detail = "fail", "missing from this capture"
        elif key not in baseline:
            status, detail = "fail", "not in the baseline"
        elif baseline[key] != current[key]:
            status, detail = "fail", f"{baseline[key]} -> {current[key]}"
        else:
            status, detail = "pass", ""
        failed += status == "fail"
        report(f"golden {key}", status, detail)
    report("golden compare", "fail" if failed else "pass", f"{failed} failed")
    return 1 if failed else 0


# --------------------------------------------------------------------------- test outcomes


def run_suite(full: bool) -> tuple[dict[str, str], dict[str, int]]:
    """Run the suite once; return ``{test key: outcome}`` and the summary line's counts."""
    with tempfile.TemporaryDirectory() as tmp:
        junit = Path(tmp) / "junit.xml"
        command = ["uv", "run", "pytest", "-q", "-p", "no:cacheprovider", f"--junitxml={junit}"]
        if full:
            command += ["-m", "not network"]
        proc = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
        if proc.returncode not in (0, 1) or not junit.exists():
            sys.stderr.write(proc.stdout[-4000:] + proc.stderr[-4000:])
            raise CheckError(f"pytest exited {proc.returncode}")
        outcomes = parse_junit(junit)
    counts = parse_summary(proc.stdout)
    rows = sum(counts.get(name, 0) for name in OUTCOMES)
    if rows != len(outcomes):
        raise CheckError(f"junit holds {len(outcomes)} test ids; the summary counts {rows}")
    return outcomes, counts


def parse_junit(path: Path) -> dict[str, str]:
    """Map each ``<classname>::<name>`` in a JUnit XML file to its worst outcome."""
    rank = {"passed": 0, "skipped": 1, "failed": 2, "error": 3}
    outcomes: dict[str, str] = {}
    for case in ElementTree.parse(path).getroot().iter("testcase"):
        key = f"{case.get('classname')}::{case.get('name')}"
        tags = {child.tag for child in case}
        outcome = (
            "error" if "error" in tags
            else "failed" if "failure" in tags
            else "skipped" if "skipped" in tags
            else "passed"
        )
        if key not in outcomes or rank[outcome] > rank[outcomes[key]]:
            outcomes[key] = outcome
    return outcomes


def parse_summary(stdout: str) -> dict[str, int]:
    """Counts from pytest's final summary line (``errors`` folded into ``error``)."""
    lines = [line for line in stdout.splitlines() if SUMMARY_COUNT.search(line)]
    if not lines:
        raise CheckError("no pytest summary line found")
    counts: dict[str, int] = {}
    for number, word in SUMMARY_COUNT.findall(lines[-1]):
        counts["error" if word.startswith("error") else word] = int(number)
    return counts


def count_line(outcomes: dict[str, str], counts: dict[str, int]) -> str:
    """``passed=… skipped=… failed=… error=… deselected=…`` for a run."""
    tally = dict.fromkeys(OUTCOMES, 0)
    for outcome in outcomes.values():
        tally[outcome] += 1
    tally["deselected"] = counts.get("deselected", 0)
    return " ".join(f"{name}={number}" for name, number in tally.items())


def write_tsv(path: Path, outcomes: dict[str, str]) -> None:
    """Write ``<key>\\t<outcome>`` lines, sorted by key."""
    path.write_text("".join(f"{key}\t{outcomes[key]}\n" for key in sorted(outcomes)))


def read_tsv(path: Path) -> dict[str, str]:
    """Read a ``<key>\\t<outcome>`` file."""
    outcomes: dict[str, str] = {}
    for line in path.read_text().splitlines():
        if line.strip():
            key, outcome = line.rsplit("\t", 1)
            outcomes[key] = outcome
    return outcomes


def ledger_rows(path: Path | None) -> list[tuple[str, str]]:
    """``(item, category)`` for each row of the ledger table; none when there is no ledger."""
    if path is None or not path.exists():
        return []
    rows = []
    for line in path.read_text().splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and line.lstrip().startswith("|"):
            rows.append((cells[0].replace("`", "").strip(), cells[1].replace("`", "").strip()))
    return rows


def apply_ledger(baseline: dict[str, str], rows: list[tuple[str, str]]) -> dict[str, str]:
    """Rename each ``moved`` test key and drop each ``removed`` test key of the baseline."""
    adjusted = dict(baseline)
    for item, category in rows:
        if category == "moved" and "→" in item:
            old, new = (part.strip() for part in item.split("→", 1))
            if old in adjusted:
                adjusted[new] = adjusted.pop(old)
        elif category == "removed" and item in adjusted:
            del adjusted[item]
    return adjusted


def outcomes_capture(out: Path, full: bool) -> int:
    """Run the suite and write every test outcome to ``out``."""
    outcomes, counts = run_suite(full)
    write_tsv(out, outcomes)
    report("outcomes capture", "pass", f"{count_line(outcomes, counts)} -> {out}")
    return 0


def outcomes_compare(baseline_path: Path, full: bool, moves: Path | None) -> int:
    """Run the suite and require the baseline's outcomes, after the ledger's moves and removals."""
    baseline = apply_ledger(read_tsv(baseline_path), ledger_rows(moves))
    current, counts = run_suite(full)
    failed = 0
    for key in sorted(set(baseline) | set(current)):
        before, after = baseline.get(key, "absent"), current.get(key, "absent")
        if before != after:
            failed += 1
            report(f"outcomes {key}", "fail", f"{before} -> {after}")
    report("outcomes compare", "fail" if failed else "pass",
           f"{count_line(current, counts)} differing={failed}")
    return 1 if failed else 0


# --------------------------------------------------------------------------- docs level

#: Where the banned terms live when ``BANNED_TERMS`` is unset (gitignored, never committed).
BANNED_TERMS_FILE = ROOT / ".banned-terms"
#: The one file whose banned-term hits are allowed, and how many hit lines it may hold.
CRITIQUE = "specs/nfp-nowcast-critique.md"
CRITIQUE_MAX_LINES = 4
#: Tracked files no text scan reads.
UNSCANNED = ("uv.lock",)
#: Files the early-date heuristic skips: they hold the cut-off date and the rule itself.
DATE_EXEMPT = ("scripts/check.py", ".github/workflows/ci.yml")
CUTOFF = "2026-09-12"
DATE = re.compile(r"(?<![0-9])([0-9]{4}-[0-9]{2}-[0-9]{2})(?![0-9])")
WORK_EVENT = re.compile(
    r"\b(verified|measured|merged|approved|as-built|committed|landed|shipped|ran|run on)\b",
    re.IGNORECASE,
)

#: W9: a line this long or longer in the root file and a member file is a copy.
SHARED_LINE_MIN = 61
FENCE = re.compile(r"^(```|~~~)")

#: W13: the record files that name paths this work deletes or moves (Open item 10).
W13_EXEMPT_FILES = (
    "specs/monorepo-deletion-ledger.md",
    "specs/monorepo-baseline.md",
    "specs/monorepo-wiring-and-cleanup.md",
    "specs/plans/33-monorepo-wiring-and-cleanup.md",
    "specs/deferred_items.md",
)
W13_EXEMPT_DIRS = ("specs/monorepo-baseline/",)
W13_SUFFIXES = (".md", ".py", ".toml", ".yml")
#: Top-level names that count even before the first file under them is tracked.
W13_EXTRA_TOP = (".github",)
BACKTICKED = re.compile(r"`+([^`]+?)`+")
LINK_TARGET = re.compile(r"\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
PLACEHOLDER_CHARS = set("*?<>{}$[]…")
#: A ``:line``, ``::test`` or ``:symbol`` suffix after a path.
PATH_SUFFIX = re.compile(r":.*$")

#: Secret-scan rules. Each pattern is built from parts so this file cannot match it.
SECRET_RULES = (
    ("aws-access-key-id", re.compile(r"\b(" + "AK" + "IA|" + "AS" + r"IA)[0-9A-Z]{16}\b")),
    ("private-key-header", re.compile("-----BEGIN " + r"([A-Z]+ )?" + "PRIVATE " + "KEY-----")),
    (
        "secret-assignment",
        re.compile(
            r"\b[A-Za-z][A-Za-z0-9_]*(_API_KEY|_SECRET[A-Za-z0-9_]*)"
            + "="
            + r"[\"']?[A-Za-z0-9/+_.-]"
        ),
    ),
)


def git(*args: str, ok: tuple[int, ...] = (0,)) -> str:
    """Run ``git`` at the repository root; raise ``CheckError`` on an exit code not in ``ok``."""
    proc = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=False)
    if proc.returncode not in ok:
        raise CheckError(f"git {' '.join(args[:2])} exited {proc.returncode}: {proc.stderr}")
    return proc.stdout


def tracked_files() -> list[str]:
    """Every path in the git index, repository-relative."""
    return [path for path in git("ls-files", "-z").split("\0") if path]


def tracked_text() -> dict[str, list[str]]:
    """The lines of each tracked text file, skipping binaries (a NUL byte) and ``UNSCANNED``."""
    texts: dict[str, list[str]] = {}
    for path in tracked_files():
        full = ROOT / path
        if path in UNSCANNED or not full.is_file():
            continue
        data = full.read_bytes()
        if b"\0" in data[:8000]:
            continue
        texts[path] = data.decode("utf-8", errors="replace").splitlines()
    return texts


def banned_terms() -> list[str] | None:
    """The banned-term regexes from ``BANNED_TERMS`` or ``.banned-terms``; ``None`` if neither."""
    raw = os.environ.get("BANNED_TERMS")
    if raw is None and BANNED_TERMS_FILE.is_file():
        raw = BANNED_TERMS_FILE.read_text()
    if raw is None:
        return None
    terms = [line.strip() for line in raw.splitlines()]
    return [term for term in terms if term and not term.startswith("#")] or None


def grep_hits(pattern: str, label: str) -> list[tuple[str, int]]:
    """``(path, line)`` of each tracked-text line ``git grep -nIiE`` matches, outside uv.lock.

    The pattern is private. On a git error the ``CheckError`` names only ``label``, never the
    pattern or git's stderr (which quotes it).
    """
    excludes = [f":!{path}" for path in UNSCANNED]
    command = ["git", "grep", "-nIiE", "-z", "-e", pattern, "--", ".", *excludes]
    proc = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
    if proc.returncode not in (0, 1):
        raise CheckError(f"{label} invalid pattern")
    hits = []
    for record in proc.stdout.split("\n"):
        if record:
            path, line, _ = record.split("\0", 2)
            hits.append((path, int(line)))
    return hits


def check_w5(texts: dict[str, list[str]]) -> tuple[int, bool]:
    """W5: banned terms, home-directory paths and early work dates. Returns (fails, skipped).

    Banned-term hits print as ``file:line banned-term-<n>`` and never echo the term.
    """
    fails = 0
    terms = banned_terms()
    if terms is None:
        report("W5", "skipped", "no banned terms")
    else:
        critique_lines: set[int] = set()
        for number, term in enumerate(terms, 1):
            label = f"banned-term-{number}"
            try:
                hits = grep_hits(term, label)
            except CheckError as exc:
                fails += 1
                report("W5", "fail", str(exc))
                continue
            for path, line in hits:
                if path == CRITIQUE:
                    critique_lines.add(line)
                    continue
                fails += 1
                report("W5", "fail", f"{path}:{line} {label}")
        if len(critique_lines) > CRITIQUE_MAX_LINES:
            fails += 1
            listed = ",".join(str(line) for line in sorted(critique_lines))
            report("W5", "fail", f"{CRITIQUE}:{listed} {len(critique_lines)} hit lines, "
                   f"at most {CRITIQUE_MAX_LINES} allowed")
    for path, lines in sorted(texts.items()):
        for number, text in enumerate(lines, 1):
            if HOME_PREFIX.search(text):
                fails += 1
                report("W5", "fail", f"{path}:{number} home-path")
            if path in DATE_EXEMPT or not WORK_EVENT.search(text):
                continue
            if any(date < CUTOFF for date in DATE.findall(text)):
                fails += 1
                report("W5", "fail", f"{path}:{number} early-work-date")
    status = "fail" if fails else "skipped" if terms is None else "pass"
    report("W5", status, f"{fails} hits" + ("; banned terms not checked" if terms is None else ""))
    return fails, terms is None


def members() -> list[str]:
    """Workspace members: the directories directly under ``packages/`` that hold tracked files."""
    names = {path.split("/")[1] for path in tracked_files()
             if path.startswith("packages/") and path.count("/") >= 2}
    return sorted(names)


def long_lines(path: Path) -> set[str]:
    """The stripped lines of a file at least ``SHARED_LINE_MIN`` long, fence markers excluded."""
    lines = (line.strip() for line in path.read_text().splitlines())
    return {line for line in lines if len(line) >= SHARED_LINE_MIN and not FENCE.match(line)}


def check_w9() -> int:
    """W9: root and member ``CLAUDE.md`` exist, ``AGENTS.md`` mirrors the root, no copied lines."""
    fails = 0
    root, agents = ROOT / "CLAUDE.md", ROOT / "AGENTS.md"
    for path in (root, agents):
        if not path.is_file():
            fails += 1
            report("W9", "fail", f"{path.name} missing")
    if root.is_file() and agents.is_file() and root.read_bytes() != agents.read_bytes():
        fails += 1
        report("W9", "fail", "AGENTS.md differs from CLAUDE.md")
    root_lines = long_lines(root) if root.is_file() else set()
    for member in members():
        path = ROOT / "packages" / member / "CLAUDE.md"
        relative = f"packages/{member}/CLAUDE.md"
        if not path.is_file():
            fails += 1
            report("W9", "fail", f"{relative} missing")
            continue
        text = path.read_text().splitlines()
        shared = long_lines(path) & root_lines
        for number, line in enumerate(text, 1):
            if line.strip() in shared:
                fails += 1
                report("W9", "fail", f"{relative}:{number} line also in CLAUDE.md")
    report("W9", "fail" if fails else "pass", f"{fails} problems")
    return fails


def w13_exempt(path: str) -> bool:
    """Whether W13 skips a file: one of the record files of Open item 10."""
    return path in W13_EXEMPT_FILES or path.startswith(W13_EXEMPT_DIRS)


def clean_token(token: str) -> str:
    """Strip quotes, backticks, trailing punctuation, an escape such as a literal ``\\n``, a
    ``#anchor`` and a ``:line``, ``::test`` or ``:name`` suffix."""
    token = token.split("\\", 1)[0].strip("\"'`")
    token = token.split("#", 1)[0]
    return PATH_SUFFIX.sub("", token).rstrip(".,;)]}\"'`")


def word_token(word: str) -> str:
    """A path candidate from one shell or prose word: the value of ``--flag=value`` or
    ``NAME=value``, without leading brackets, quotes or a redirection, then ``clean_token``."""
    if "=" in word:
        word = word.rsplit("=", 1)[1]
    return clean_token(word.lstrip("([{\"'>`"))


def path_tokens(path: str, lines: list[str]) -> list[tuple[int, str, list[str]]]:
    """``(line, token, candidates)`` for each path-like word or link target in a file.

    Every word of a backticked span counts, and every word of a fenced code line. A link
    target is tried both from the file's folder and from the root.
    """
    found = []
    fenced = False
    folder = os.path.dirname(path)
    for number, text in enumerate(lines, 1):
        if FENCE.match(text.strip()):
            fenced = not fenced
            continue
        spans = [text] if fenced else BACKTICKED.findall(text)
        for span in spans:
            for word in span.split():
                token = word_token(word)
                found.append((number, token, [token]))
        if fenced:
            continue
        for target in LINK_TARGET.findall(text):
            if ":" in target.split("/", 1)[0]:
                continue
            token = clean_token(target)
            if token:
                local = os.path.normpath(os.path.join(folder, token))
                found.append((number, token, [token, local]))
    return found


def is_repo_path(token: str, top: set[str]) -> bool:
    """Whether a token names a repository path: it starts with a top-level tracked name."""
    if not token or "://" in token or token.startswith(("/", "~")):
        return False
    if PLACEHOLDER_CHARS & set(token):
        return False
    head = token.split("/", 1)[0]
    return head in top and (token == head or "/" in token)


def path_exists(candidate: str, files: set[str], dirs: set[str]) -> bool:
    """Whether a path is a tracked file, or a folder some tracked file lies under."""
    candidate = candidate.rstrip("/")
    return candidate in files or candidate in dirs


def check_w13(texts: dict[str, list[str]]) -> int:
    """W13: every repository-relative path in a tracked ``.md/.py/.toml/.yml`` file exists."""
    files = set(tracked_files())
    dirs = {"/".join(path.split("/")[:depth])
            for path in files for depth in range(1, path.count("/") + 1)}
    top = {path.split("/", 1)[0] for path in files} | set(W13_EXTRA_TOP)
    fails = 0
    for path, lines in sorted(texts.items()):
        if not path.endswith(W13_SUFFIXES) or w13_exempt(path):
            continue
        for number, token, candidates in path_tokens(path, lines):
            named = [c for c in candidates if is_repo_path(c, top)]
            if named and not any(path_exists(c, files, dirs) for c in named):
                fails += 1
                report("W13", "fail", f"{path}:{number} {token}")
    report("W13", "fail" if fails else "pass", f"{fails} missing paths")
    return fails


def check_secrets(texts: dict[str, list[str]]) -> int:
    """The secret scan: AWS key ids, private-key headers, non-empty key or secret assignments.

    Prints ``file:line rule`` only; the matched value is never echoed.
    """
    fails = 0
    for path, lines in sorted(texts.items()):
        for number, text in enumerate(lines, 1):
            for rule, pattern in SECRET_RULES:
                if pattern.search(text):
                    fails += 1
                    report("secrets", "fail", f"{path}:{number} {rule}")
    report("secrets", "fail" if fails else "pass", f"{fails} hits")
    return fails


def docs() -> int:
    """Run W5, W9, W13 and the secret scan. A skipped W5 fails when ``CI`` is ``true``."""
    texts = tracked_text()
    w5_fails, w5_skipped = check_w5(texts)
    failed = [
        name
        for name, fails in (
            ("W5", w5_fails),
            ("W9", check_w9()),
            ("W13", check_w13(texts)),
            ("secrets", check_secrets(texts)),
        )
        if fails
    ]
    in_ci = os.environ.get("CI", "").lower() == "true"
    if w5_skipped and in_ci and "W5" not in failed:
        failed.append("W5")
    skipped = " (W5 skipped: no banned terms)" if w5_skipped else ""
    if failed:
        report("docs", "fail", f"failed: {' '.join(failed)}{skipped}")
        return 1
    report("docs", "pass", ("all passed" if not skipped else "no check failed") + skipped)
    return 0


# --------------------------------------------------------------------------- plumbing


def run(command: list[str], env: dict[str, str] | None = None, cwd: Path = ROOT) -> str:
    """Run a command; return its stdout, or raise ``CheckError`` with its stderr on failure."""
    proc = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise CheckError(f"{' '.join(command[:3])} exited {proc.returncode}:\n{proc.stderr}")
    return proc.stdout


def parser() -> argparse.ArgumentParser:
    """The command-line parser: one subparser per level, one sub-subparser per action."""
    top = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    levels = top.add_subparsers(dest="level", required=True)

    golden = levels.add_parser("golden", help="golden output hashes")
    golden_actions = golden.add_subparsers(dest="action", required=True)
    golden_actions.add_parser("capture").add_argument("out", type=Path)
    golden_actions.add_parser("compare").add_argument("baseline", type=Path)

    outcomes = levels.add_parser("outcomes", help="test outcomes")
    outcome_actions = outcomes.add_subparsers(dest="action", required=True)
    capture = outcome_actions.add_parser("capture")
    capture.add_argument("out", type=Path)
    capture.add_argument("--full", action="store_true", help='run with -m "not network"')
    compare = outcome_actions.add_parser("compare")
    compare.add_argument("baseline", type=Path)
    compare.add_argument("--full", action="store_true", help='run with -m "not network"')
    compare.add_argument("--moves", type=Path, help="the ledger whose moved/removed rows apply")

    levels.add_parser("docs", help="W5, W9, W13 and the secret scan (git and stdlib only)")
    return top


def main(argv: list[str] | None = None) -> int:
    """Dispatch to the chosen level and action; return the exit code."""
    args = parser().parse_args(argv)
    handlers = {
        ("golden", "capture"): lambda: golden_capture(args.out),
        ("golden", "compare"): lambda: golden_compare(args.baseline),
        ("outcomes", "capture"): lambda: outcomes_capture(args.out, args.full),
        ("outcomes", "compare"): lambda: outcomes_compare(args.baseline, args.full, args.moves),
        ("docs", None): docs,
    }
    action = getattr(args, "action", None)
    try:
        return handlers[(args.level, action)]()
    except CheckError as exc:
        report(" ".join(part for part in (args.level, action) if part), "fail", str(exc))
        return 1


if __name__ == "__main__":
    sys.exit(main())
