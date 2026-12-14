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
- ``code [--fresh-clone] [--only ID[,ID...] | --except ID[,ID...]]``: ``docs``, then W1-W4, W6-W8, W10 (only with
  ``--fresh-clone``), W11, W12, W14, D1-D3, D6, D7, D9, interrogate, ``outcomes compare`` and
  ``golden compare``. Needs the synced workspace (``uv run``). It ends with a ``code`` line that
  names every failing id. ``--except`` leaves the listed ids out, and the ``code`` line then
  names them (``skipped: ...``). ``--only`` and ``--except`` cannot be combined, and an
  unknown or empty list is an error. With ``--fresh-clone``, the inner run gets the same
  ``--except``.

Each step prints ``<id> pass|fail|skipped <detail>``. The script exits 0 when nothing failed and
1 otherwise. Module-level imports are stdlib only; third-party and workspace imports happen
inside the functions that need them.

Usage:
    uv run python scripts/check.py golden capture /tmp/g.json
    uv run python scripts/check.py outcomes compare specs/monorepo-baseline/outcomes-default.tsv
    python3 scripts/check.py docs
    uv run python scripts/check.py code --only W1,D7
"""

from __future__ import annotations

import argparse
import dataclasses
import functools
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
#: The interpreter's search-path variable, built from parts so W6 cannot match this file.
SEARCH_PATH_VAR = "PYTHON" + "PATH"
SCRUBBED_NAMES = ("FORCE_COLOR", "CLICOLOR_FORCE", SEARCH_PATH_VAR)
#: A home-directory prefix. Built from parts so this file cannot match its own scan.
#: After the tilde, a letter, a dot or an underscore: a user folder or a hidden folder.
HOME_PREFIX = re.compile("/" + "Users/|/" + "home/|~/" + "[A-Za-z._]")
#: W5 home-path hits that are allowed: (path, stripped line text). The one entry is a test
#: value. The test proves that a tilde in ``NFP_BASE_DIR`` expands to the home directory, so it
#: must hold a tilde path. Built from parts so this file cannot match its own scan.
HOME_PATH_ALLOWED = {
    (
        "packages/nfp-lookups/src/nfp_lookups/tests/test_paths.py",
        'monkeypatch.setenv("NFP_BASE_DIR", "~' + '/somewhere")',
    ),
}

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


#: Significant digits kept when a float array is hashed. This is a tolerance on the two snapshot
#: ``.npz`` keys, on every machine. The synthetic draws differ in the last bits across platforms
#: (an FMA in numpy's ``normal`` on one build only): at most 16 ULP, relative 2.1e-15.
#: A relative change of 1e-9 or more to any value is caught. Near 1e-10 it is caught only
#: sometimes. At 1e-11 or less it is almost never caught.
#: The rounding does not make the hash fully platform-proof. A value within noise of a rounding
#: boundary can still flip it: about 1 value in 10**5 at 16 ULP. That is about 1e-3 for each
#: change of the data, the seed or numpy. If CI then fails on these two keys with no real
#: difference, compare the hex dump of the values. Or gate the keys on the machine fingerprint,
#: as the posterior is gated.
FLOAT_HASH_DIGITS = 10


def content_hash_npz(path: Path) -> str:
    """Hash an ``.npz`` by its arrays, not its bytes (which embed zip timestamps).

    SHA-256 over the arrays sorted by name, each contributing its name, ``dtype.str`` and shape,
    then its content. Integer and boolean arrays contribute their raw bytes. Float arrays
    contribute each element as text rounded to ``FLOAT_HASH_DIGITS`` significant digits, so the
    hash ignores last-bit noise across platforms. Every array loads with ``allow_pickle=False``.
    """
    import numpy as np

    digest = hashlib.sha256()
    with np.load(path, allow_pickle=False) as npz:
        for name in sorted(npz.files):
            array = np.ascontiguousarray(npz[name])
            for part in (name, array.dtype.str, repr(array.shape)):
                digest.update(part.encode())
                digest.update(b"\0")
            if array.dtype.kind == "f":
                text = " ".join(f"{x:.{FLOAT_HASH_DIGITS - 1}e}" for x in array.ravel().tolist())
                digest.update(text.encode())
            else:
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


def golden_compare(baseline_path: Path, limit: int | None = None) -> int:
    """Capture the goldens again and compare every key with the baseline.

    With ``limit`` set, print no ``pass`` line per key and at most ``limit`` other key lines.
    """
    baseline = json.loads(baseline_path.read_text())
    current = capture_goldens()
    failed = printed = 0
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
        if limit is None or (status != "pass" and printed < limit):
            printed += 1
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


def outcomes_compare(
    baseline_path: Path, full: bool, moves: Path | None, limit: int | None = None
) -> int:
    """Run the suite and require the baseline's outcomes, after the ledger's moves and removals.

    With ``limit`` set, print at most ``limit`` differing keys, then a count of the rest.
    """
    baseline = apply_ledger(read_tsv(baseline_path), ledger_rows(moves))
    current, counts = run_suite(full)
    failed = 0
    for key in sorted(set(baseline) | set(current)):
        before, after = baseline.get(key, "absent"), current.get(key, "absent")
        if before != after:
            failed += 1
            if limit is None or failed <= limit:
                report(f"outcomes {key}", "fail", f"{before} -> {after}")
    if limit is not None and failed > limit:
        report("outcomes", "fail", f"... and {failed - limit} more differing keys")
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
#: The workflow path is built from parts so W13 does not read it as a dangling path.
DATE_EXEMPT = ("scripts/check.py", ".github/workflows/" + "ci.yml")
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
    "specs/completed/monorepo-wiring-and-cleanup.md",
    "specs/plans/completed/33-monorepo-wiring-and-cleanup.md",
    "specs/deferred_items.md",
)
W13_EXEMPT_DIRS = ("specs/monorepo-baseline/",)
W13_SUFFIXES = (".md", ".py", ".toml", ".yml")
#: Top-level names that count even before the first file under them is tracked.
W13_EXTRA_TOP = (".github", "docs")
BACKTICKED = re.compile(r"`+([^`]+?)`+")
LINK_TARGET = re.compile(r"\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
PLACEHOLDER_CHARS = set("*?<>{}$[]…")
#: A bare word counts as a path when it starts with one of these folders and names a file.
BARE_PATH = re.compile(r"^(specs|packages|scripts|docs|\.github)/[^\s]*[^/\s]\.[A-Za-z0-9]+$")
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
            if HOME_PREFIX.search(text) and (path, text.strip()) not in HOME_PATH_ALLOWED:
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
    ``NAME=value``, without leading brackets, quotes, ``$(`` or a redirection, and without
    a markdown ``*`` or ``_`` wrapper at both ends, then ``clean_token``."""
    if "=" in word:
        word = word.rsplit("=", 1)[1]
    word = word.lstrip("([{\"'>`")
    while word.startswith("$("):
        word = word[2:].lstrip("([{\"'>`")
    if word[:1] in ("*", "_"):
        word = word.strip("*_")
    return clean_token(word)


def path_tokens(path: str, lines: list[str]) -> list[tuple[int, str, list[str]]]:
    """``(line, token, candidates)`` for each path-like word or link target in a file.

    Every word of a backticked span counts, and every word of a fenced code line. A bare
    word counts when it names a file under a known folder (``BARE_PATH``). A link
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
        for word in text.split():
            token = word_token(word)
            if BARE_PATH.match(token) and not PLACEHOLDER_CHARS & set(token):
                found.append((number, token, [token]))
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
    return head in top and ("/" in token or (token == head and head not in W13_EXTRA_TOP))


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
        seen = set()
        for number, token, candidates in path_tokens(path, lines):
            if (number, token) in seen:
                continue
            seen.add((number, token))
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
    """Run the ``docs`` level; return the exit code."""
    return 1 if docs_failures() else 0


def docs_failures() -> list[str]:
    """Run W5, W9, W13 and the secret scan; return the failing ids.

    A skipped W5 fails when ``CI`` is ``true``.
    """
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
        return failed
    report("docs", "pass", ("all passed" if not skipped else "no check failed") + skipped)
    return []


# --------------------------------------------------------------------------- code level

BASELINE_DIR = ROOT / "specs" / "monorepo-baseline"
DEFAULT_OUTCOMES = BASELINE_DIR / "outcomes-default.tsv"
BASELINE_GOLDENS = BASELINE_DIR / "goldens.json"
LOCK_PAIRS = BASELINE_DIR / "uv.lock.pairs"
LEDGER = ROOT / "specs" / "monorepo-deletion-ledger.md"
#: The test ids of the baseline collection (``specs/monorepo-baseline.md``: 1,731 rows of the full
#: run plus 29 ``network`` tests).
BASELINE_TEST_COUNT = 1760
#: At most this many offending items print per failing id; a count of the rest follows.
MAX_LISTED = 10

#: The model dependents of the spec's "Named exceptions". The list only shrinks (A5).
#: ``scripts/run_tier1_diagnostics.py`` imports no model code; it is listed by decision 6.
MODEL_DEPENDENTS = (
    "packages/nfp-ingest/src/nfp_ingest/tests/test_snapshot_model_contract.py",
    "packages/nfp-vintages/src/nfp_vintages/tests/test_parity_golden.py",
    "packages/nfp-vintages/src/nfp_vintages/tests/test_total_backtest_smoke.py",
    "scripts/export_snapshot_fixture.py",
    "scripts/run_a3_parity.py",
    "scripts/run_a4_backtest.py",
    "scripts/run_a5_backtest.py",
    "scripts/run_tier1_diagnostics.py",
)
MODEL_MEMBER = "packages/[removed]/"
#: W11, as the spec states it (git's POSIX classes, not Python's).
SEAL = r"^[[:space:]]*(from|import) ([removed]|jax|numpyro)"
#: W6. ``SEARCH_PATH_VAR`` is built from parts, so this file does not match it.
PATH_HACK = r"sys\.path\.(insert|append)|" + SEARCH_PATH_VAR
#: W6: the tests that show the resolved root is this repository's root.
ROOT_TESTS = (
    "packages/nfp-lookups/src/nfp_lookups/tests/test_paths.py",
    "packages/bls-stats/src/bls_stats/tests/core/test_config.py",
)
#: W7: each command must exit 0.
ENTRY_POINTS = (("bls-stats", "--help"), ("nfp-vintages", "--help"), ("nfp-nowcast",))
#: W1: a source key other than ``workspace`` in a ``pyproject.toml``.
NON_WORKSPACE_SOURCE = re.compile(r"\b(git|path|url)\s*=")
#: D1: the transport duplicates of the "Named exceptions". A name defined in more than one member
#: is allowed when every definition lies in one of these modules.
TRANSPORT_MODULES = (
    "packages/bls-stats/src/bls_stats/core/alfred.py",
    "packages/bls-stats/src/bls_stats/core/fred.py",
    "packages/bls-stats/src/bls_stats/core/http.py",
    "packages/bls-stats/src/bls_stats/core/impersonate.py",
    "packages/bls-stats/src/bls_stats/releases/feeds.py",
    "packages/nfp-download/src/nfp_download/alfred.py",
    "packages/nfp-download/src/nfp_download/client.py",
    "packages/nfp-download/src/nfp_download/fred.py",
    "packages/nfp-download/src/nfp_download/release_dates/feed.py",
)
#: D1: CLI entry functions, allowed in any number of members.
CLI_MAIN = "main"
#: D7: the check script and the kept scripts of decision 6; the model dependents are added.
KEPT_SCRIPTS = ("scripts/check.py", "scripts/patch_ces_alfred.py", "scripts/seed_data_s3.py")
D9_PATTERN = re.compile(r"mkdocs|docs\.yml|gen_api_pages")
#: D6: files that name environment variables without reading them (they scrub or check them).
ENV_SCAN_SKIP = ("scripts/check.py", "conftest.py")
ENV_NAME = re.compile(r"`([A-Z][A-Z0-9_]+)`")
#: The workflow folder, built from parts so W13 does not read it as a dangling path.
WORKFLOWS = "." + "github/workflows"
COLLECTED = re.compile(r"(\d+) tests? collected")
COLLECT_ERRORS = re.compile(r"(\d+) errors?\b")

_IMPORT_WALK = """
import importlib, json, pkgutil, sys

count, failures = 0, []

def walk(name):
    global count
    try:
        module = importlib.import_module(name)
    except BaseException as exc:
        failures.append(name + ": " + (type(exc).__name__ + ": " + str(exc)).splitlines()[0])
        return
    count += 1
    for info in pkgutil.iter_modules(getattr(module, "__path__", None) or []):
        if info.name != "tests":
            walk(name + "." + info.name)

for package in sys.argv[1:]:
    walk(package)
print(json.dumps({"count": count, "failures": failures}))
"""


def finish(step: str, problems: list[str], detail: str = "") -> str:
    """Print up to ``MAX_LISTED`` problems of a step, then its result line; return the status."""
    for problem in problems[:MAX_LISTED]:
        report(step, "fail", problem)
    if len(problems) > MAX_LISTED:
        report(step, "fail", f"... and {len(problems) - MAX_LISTED} more")
    status = "fail" if problems else "pass"
    report(step, status, detail or f"{len(problems)} problems")
    return status


def proc(command: list[str], cwd: Path = ROOT, env: dict[str, str] | None = None):
    """Run a command and return the completed process, whatever its exit code."""
    return subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, check=False)


def uv_run(*args: str, cwd: Path = ROOT, env: dict[str, str] | None = None):
    """``uv run --frozen <args>``: the locked environment, and ``uv.lock`` is never rewritten."""
    return proc(["uv", "run", "--frozen", *args], cwd=cwd, env=env)


def tail(text: str) -> str:
    """The last non-empty line of a command's output, for a one-line detail."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return lines[-1] if lines else ""


def load_toml(path: Path) -> dict:
    """Parse a TOML file (``tomllib`` is imported here: the ``docs`` level needs no 3.11)."""
    import tomllib

    return tomllib.loads(path.read_text())


def pyproject_paths() -> list[Path]:
    """The root ``pyproject.toml`` and each member's."""
    return [ROOT / "pyproject.toml"] + [
        ROOT / "packages" / member / "pyproject.toml" for member in members()
    ]


def relative(path: Path) -> str:
    """A path relative to the repository root."""
    return path.relative_to(ROOT).as_posix()


def member_package(member: str) -> str | None:
    """The import package of a member: the one folder under ``src/`` with an ``__init__.py``."""
    src = ROOT / "packages" / member / "src"
    found = sorted(p.parent.name for p in src.glob("*/__init__.py"))
    return found[0] if len(found) == 1 else None


def dependency_name(requirement: str) -> str:
    """The normalized project name at the start of a requirement string."""
    match = re.match(r"[A-Za-z0-9][A-Za-z0-9._-]*", requirement.strip())
    return re.sub(r"[-_.]+", "-", match.group(0)).lower() if match else ""


@functools.cache
def collect_tests() -> tuple[int, int, int, str]:
    """``uv run pytest --collect-only -q -m ""`` once: (exit code, tests, errors, summary)."""
    done = uv_run("pytest", "--collect-only", "-q", "-m", "", "-p", "no:cacheprovider", "--no-cov")
    summary = tail(done.stdout)
    collected = COLLECTED.search(summary)
    errors = COLLECT_ERRORS.search(summary)
    return (
        done.returncode,
        int(collected.group(1)) if collected else -1,
        int(errors.group(1)) if errors else 0,
        summary,
    )


def check_w1() -> str:
    """W1: ``uv lock --check``; no git/path/url source; each member dependency is a workspace one."""
    problems = []
    lock = proc(["uv", "lock", "--check"])
    if lock.returncode != 0:
        problems.append(f"uv lock --check exited {lock.returncode}: {tail(lock.stderr)}")
    names = {load_toml(path)["project"]["name"] for path in pyproject_paths()[1:]}
    for path in pyproject_paths():
        for number, line in enumerate(path.read_text().splitlines(), 1):
            if NON_WORKSPACE_SOURCE.search(line):
                problems.append(f"{relative(path)}:{number} non-workspace source")
        data = load_toml(path)
        sources = data.get("tool", {}).get("uv", {}).get("sources", {})
        requirements = list(data.get("project", {}).get("dependencies", []))
        for group in data.get("dependency-groups", {}).values():
            requirements += [item for item in group if isinstance(item, str)]
        for name in sorted({dependency_name(item) for item in requirements} & names):
            if not sources.get(name, {}).get("workspace"):
                problems.append(f"{relative(path)} {name} has no workspace = true source")
    return finish("W1", problems)


def check_w2() -> str:
    """W2: one tracked ``uv.lock``; one ``requires-python``; ``.python-version`` satisfies it."""
    from packaging.specifiers import SpecifierSet

    problems = []
    locks = [path for path in tracked_files() if path.endswith("uv.lock")]
    if locks != ["uv.lock"]:
        problems.append(f"tracked lockfiles: {locks}")
    ranges = {relative(path): load_toml(path)["project"].get("requires-python")
              for path in pyproject_paths()}
    if len(set(ranges.values())) != 1:
        problems += [f"{path} requires-python {value}" for path, value in sorted(ranges.items())]
    pinned = ROOT / ".python-version"
    if not pinned.is_file():
        problems.append(".python-version missing")
    else:
        version = pinned.read_text().strip()
        for spec in set(ranges.values()):
            if spec and not SpecifierSet(spec).contains(version, prereleases=True):
                problems.append(f".python-version {version} does not satisfy {spec}")
    return finish("W2", problems, f"requires-python {sorted(set(map(str, ranges.values())))}")


def deptry_issues(member: str, tests: bool) -> list[str]:
    """deptry's issue lines for a member's source (tests excluded) or for its tests.

    Options given on the command line replace the member's ``[tool.deptry]`` values, so the
    lists passed here are merged with that table.
    """
    config = ROOT / "packages" / member / "pyproject.toml"
    table = load_toml(config).get("tool", {}).get("deptry", {})
    package = member_package(member)
    command = ["deptry", "--config", relative(config), "--no-ansi"]
    if tests:
        folder = ROOT / "packages" / member / "src" / str(package) / "tests"
        if package is None or not folder.is_dir():
            return []
        excludes = [item for item in table.get("exclude", []) if "tests" not in item]
        for item in excludes or [r"\.venv"]:
            command += ["--exclude", item]
        for item in sorted(set(table.get("known_first_party", [])) | {package}):
            command += ["--known-first-party", item]
        ignores = sorted(set(table.get("ignore", [])) | {"DEP002"})
        groups = sorted(set(table.get("non_dev_dependency_groups", [])) | {"test"})
        command += ["--ignore", ",".join(ignores), "--non-dev-dependency-groups", ",".join(groups)]
        command.append(relative(folder))
    else:
        for item in [*table.get("extend_exclude", []), ".*/tests/"]:
            command += ["--extend-exclude", item]
        command.append(f"packages/{member}/src")
    done = uv_run(*command)
    output = done.stdout + done.stderr
    issues = [line for line in output.splitlines() if re.search(r": DEP\d{3} ", line)]
    if done.returncode not in (0, 1) or (done.returncode == 1 and not issues):
        issues.append(f"deptry exited {done.returncode}: {tail(output)}")
    return issues


def check_w3() -> str:
    """W3: deptry on each member's source, and on its tests with the ``test`` group as non-dev."""
    problems = []
    for member in members():
        for tests in (False, True):
            label = "tests" if tests else "src"
            problems += [f"{member} {label}: {issue}" for issue in deptry_issues(member, tests)]
    groups = counts_by(problems, lambda problem: problem.split(":", 1)[0].replace(" ", "/"))
    return finish("W3", problems, f"{len(problems)} deptry issues ({groups})")


def check_w4() -> str:
    """W4: every non-test module of every member imports; the collection reports zero errors."""
    problems = []
    packages = [package for package in map(member_package, members()) if package]
    with tempfile.TemporaryDirectory() as tmp:
        env = help_env()
        env["NFP_BASE_DIR"] = tmp
        done = proc([sys.executable, "-c", _IMPORT_WALK, *packages], cwd=Path(tmp), env=env)
    try:
        walked = json.loads(tail(done.stdout))
    except json.JSONDecodeError:
        walked = {"count": 0, "failures": [f"import walk exited {done.returncode}: "
                                           f"{tail(done.stderr)}"]}
    problems += walked["failures"]
    code, count, errors, summary = collect_tests()
    if code != 0 or errors:
        problems.append(f"pytest --collect-only exited {code}: {summary}")
    return finish("W4", problems, f"{walked['count']} modules imported; {summary}")


def check_w6() -> str:
    """W6: no ``sys.path`` edit or search-path variable; the root tests pass."""
    problems = []
    done = proc(["git", "grep", "-nE", PATH_HACK, "--", "*.py", "*.toml", "*.yml"])
    problems += [line.split(":", 2)[0] + ":" + line.split(":", 2)[1] + " path hack"
                 for line in done.stdout.splitlines()]
    missing = [path for path in ROOT_TESTS if not (ROOT / path).is_file()]
    if missing:
        problems += [f"no root test: {path} missing" for path in missing]
        return finish("W6", problems)
    tests = uv_run("pytest", "-q", "-p", "no:cacheprovider", "--no-cov", *ROOT_TESTS)
    if tests.returncode != 0:
        problems.append(f"root tests exited {tests.returncode}: {tail(tests.stdout)}")
    return finish("W6", problems, f"root tests: {tail(tests.stdout)}")


def check_w7() -> str:
    """W7: each console entry point runs and exits 0."""
    problems = []
    for command in ENTRY_POINTS:
        done = uv_run(*command, env=help_env())
        if done.returncode != 0:
            problems.append(f"{' '.join(command)} exited {done.returncode}")
    return finish("W7", problems, f"{len(ENTRY_POINTS)} entry points")


def removed_test_rows() -> int:
    """The ledger's ``removed`` rows whose Item is a test id (it holds ``::``)."""
    return sum(1 for item, category in ledger_rows(LEDGER)
               if category == "removed" and "::" in item)


def check_w8() -> str:
    """W8: one ruff config; ``ruff check .`` passes; one workflow; the test count holds.

    The count rule: the collected count plus the ledger's removed test rows equals the
    baseline's 1,760. A moved test keeps its count, so moved rows do not enter it.
    """
    problems = []
    for path in pyproject_paths()[1:]:
        if "[tool.ruff" in path.read_text():
            problems.append(f"{relative(path)} has a [tool.ruff] table")
    problems += [f"{path} is tracked" for path in tracked_files()
                 if os.path.basename(path) in ("ruff.toml", ".ruff.toml")]
    ruff = uv_run("ruff", "check", ".", "--output-format", "concise")
    if ruff.returncode != 0:
        problems.append(f"ruff check . exited {ruff.returncode}: {tail(ruff.stdout)}")
    workflows = [path for path in tracked_files() if path.startswith(WORKFLOWS + "/")]
    if len(workflows) != 1:
        problems.append(f"{len(workflows)} tracked workflow files, expected 1")
    code, count, errors, summary = collect_tests()
    removed = removed_test_rows()
    if count + removed != BASELINE_TEST_COUNT:
        problems.append(f"{count} collected + {removed} removed in the ledger "
                        f"!= {BASELINE_TEST_COUNT} in the baseline")
    return finish("W8", problems, f"{count} tests collected, {removed} removed in the ledger")


def check_w10(skip: list[str] | None = None) -> str:
    """W10: in a new clone of HEAD: ``uv sync --frozen``, the ``code`` level, the package build.

    Only committed work is cloned. ``.banned-terms`` is copied in; ``.monorepo-local`` is not.
    ``skip`` is passed on to the inner ``code`` run as ``--except``.
    """
    head = git("rev-parse", "HEAD").strip()
    env = {key: value for key, value in os.environ.items() if key != "VIRTUAL_ENV"}
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        clone = Path(tmp) / "repo"
        steps = [
            ["git", "clone", "--quiet", "--no-checkout", str(ROOT), str(clone)],
            ["git", "-C", str(clone), "checkout", "--quiet", "--detach", head],
        ]
        for command in steps:
            done = proc(command, cwd=Path(tmp), env=env)
            if done.returncode != 0:
                return finish("W10", [f"{' '.join(command[:3])} exited {done.returncode}"])
        if BANNED_TERMS_FILE.is_file():
            (clone / BANNED_TERMS_FILE.name).write_bytes(BANNED_TERMS_FILE.read_bytes())
        for command in (
            ["uv", "sync", "--frozen"],
            ["uv", "run", "--frozen", "python", "scripts/check.py", "code"]
            + (["--except", ",".join(skip)] if skip else []),
            ["uv", "build", "--all-packages"],
        ):
            done = proc(command, cwd=clone, env=env)
            label = " ".join(command)
            if done.returncode == 0:
                report("W10", "pass", label)
                continue
            failing = re.search(r"^code fail failed: (.*)$", done.stdout, re.MULTILINE)
            detail = failing.group(1) if failing else tail(done.stderr or done.stdout)
            problems.append(f"{label} exited {done.returncode}: {detail}")
            if command[1] == "sync":
                break
    return finish("W10", problems, f"clone of {head[:7]}")


def check_w11() -> str:
    """W11: only ``packages/[removed]`` and the model dependents import the model stack."""
    files = git("grep", "-lE", SEAL, "--", "*.py", ok=(0, 1)).split()
    problems = [f"{path} imports the model stack" for path in files
                if not path.startswith(MODEL_MEMBER) and path not in MODEL_DEPENDENTS]
    return finish("W11", problems, f"{len(files)} importing files")


def check_w12() -> str:
    """W12: every ``version`` in the eight ``pyproject.toml`` files is equal."""
    versions = {relative(path): load_toml(path)["project"].get("version")
                for path in pyproject_paths()}
    problems = []
    if len(set(versions.values())) != 1:
        problems = [f"{path} version {value}" for path, value in sorted(versions.items())]
    return finish("W12", problems, f"versions {sorted(set(map(str, versions.values())))}")


def check_w14() -> str:
    """W14: every ``name==version`` pair of the baseline's lockfile is in ``uv.lock``."""
    lock = load_toml(ROOT / "uv.lock")
    pairs = {f"{package['name']}=={package['version']}"
             for package in lock.get("package", []) if "version" in package}
    baseline = [line.strip() for line in LOCK_PAIRS.read_text().splitlines() if line.strip()]
    problems = [f"{pair} no longer locked" for pair in baseline if pair not in pairs]
    return finish("W14", problems, f"{len(baseline)} baseline pairs, {len(pairs)} locked")


def bare_init(path: Path) -> bool:
    """Whether an ``__init__.py`` is empty or holds only a docstring and ``__all__``."""
    import ast

    if path.name != "__init__.py":
        return False
    try:
        body = ast.parse(path.read_text()).body
    except SyntaxError:
        return False
    for node in body:
        docstring = isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
        names = getattr(node, "targets", None) or [getattr(node, "target", None)]
        all_list = isinstance(node, (ast.Assign, ast.AnnAssign)) and any(
            isinstance(name, ast.Name) and name.id == "__all__" for name in names
        )
        if not (docstring or all_list):
            return False
    return True


def check_d1() -> str:
    """D1: no identical pair of tracked ``.py`` files; no top-level name in two members.

    The hash scan skips empty files and bare ``__init__.py`` files. The name scan reads non-test
    source only (``src/<pkg>``, ``tests`` folders skipped). A duplicate name passes when it is
    ``main`` or every copy lies in the transport modules. A tracked file missing from the working
    tree (deleted, not yet staged) is skipped; a file that does not parse is a problem.
    """
    import ast

    problems = []
    by_hash: dict[str, list[str]] = {}
    for path in tracked_files():
        full = ROOT / path
        if not (path.endswith(".py") and full.is_file()):
            continue
        data = full.read_bytes()
        if data.strip() and not bare_init(full):
            by_hash.setdefault(sha256(data), []).append(path)
    problems += [f"identical: {' '.join(paths)}" for paths in by_hash.values() if len(paths) > 1]
    defined: dict[str, set[tuple[str, str]]] = {}
    for path in tracked_files():
        parts = path.split("/")
        if not (path.endswith(".py") and len(parts) > 3 and parts[0] == "packages"
                and parts[2] == "src" and "tests" not in parts and (ROOT / path).is_file()):
            continue
        try:
            body = ast.parse((ROOT / path).read_text()).body
        except SyntaxError as exc:
            problems.append(f"{path}:{exc.lineno} does not parse")
            continue
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                defined.setdefault(node.name, set()).add((parts[1], path))
    for name, places in sorted(defined.items()):
        if len({member for member, _ in places}) < 2 or name == CLI_MAIN:
            continue
        paths = sorted(path for _, path in places)
        if all(path in TRANSPORT_MODULES for path in paths):
            continue
        problems.append(f"{name} defined in {' '.join(paths)}")
    return finish("D1", problems)


def vulture_reasonless(names: list[str], text: str) -> list[str]:
    """The allowlisted names with no ``#`` reason after the name on its own line of ``text``."""
    missing = []
    for name in names:
        quoted = re.compile(r"[\"']" + re.escape(name) + r"[\"']")
        lines = [line for line in text.splitlines() if quoted.search(line)]
        if not any("#" in line[quoted.search(line).end():] for line in lines):
            missing.append(name)
    return missing


def counts_by(problems: list[str], key) -> str:
    """``key=count`` for each group of problems, sorted by key: a per-group tally for a detail."""
    tally: dict[str, int] = {}
    for problem in problems:
        tally[key(problem)] = tally.get(key(problem), 0) + 1
    return " ".join(f"{name}={number}" for name, number in sorted(tally.items()))


def check_d2() -> str:
    """D2: vulture at 60% finds nothing beyond the ``[tool.vulture]`` allowlist.

    vulture reads that table itself from the root ``pyproject.toml``; this step only checks
    that each allowlisted name carries a reason. With no table there is no allowlist.
    """
    pyproject = ROOT / "pyproject.toml"
    table = load_toml(pyproject).get("tool", {}).get("vulture")
    paths = sorted(relative(path) for path in ROOT.glob("packages/*/src")) + ["scripts"]
    done = uv_run("vulture", *paths, "--min-confidence", "60")
    hits = [line for line in done.stdout.splitlines() if "% confidence)" in line]
    problems = list(hits)
    if done.returncode not in (0, 3) or (done.returncode == 3 and not hits):
        problems.append(f"vulture exited {done.returncode}: {tail(done.stderr or done.stdout)}")
    if table is not None:
        names = list(table.get("ignore_names", []))
        problems += [f"pyproject.toml ignore_names {name} has no reason comment"
                     for name in vulture_reasonless(names, pyproject.read_text())]
    allowlist = "no [tool.vulture] allowlist" if table is None else "[tool.vulture] allowlist"
    groups = counts_by(hits, lambda hit: "/".join(hit.split("/")[:2]) if hit.startswith(
        "packages/") else hit.split("/", 1)[0])
    return finish("D2", problems, f"{len(hits)} vulture hits ({groups}); {allowlist}")


def check_d3() -> str:
    """D3: ruff F401, F841 and F811 pass, and no per-file-ignore exempts ``__init__.py``."""
    problems = []
    ruff = uv_run("ruff", "check", ".", "--select", "F401,F841,F811", "--output-format", "concise")
    if ruff.returncode != 0:
        problems += [line for line in ruff.stdout.splitlines() if re.search(r":\d+:\d+: F", line)]
        problems.append(f"ruff exited {ruff.returncode}: {tail(ruff.stdout)}")
    lint = load_toml(ROOT / "pyproject.toml").get("tool", {}).get("ruff", {}).get("lint", {})
    for pattern, codes in lint.get("per-file-ignores", {}).items():
        if pattern.endswith("__init__.py") and any(code.startswith("F") for code in codes):
            problems.append(f"pyproject.toml per-file-ignores exempts {pattern} from {codes}")
    return finish("D3", problems)


def ruff_glob_matches(pattern: str, files: list[str]) -> bool:
    """Whether a ruff path pattern matches a tracked file (no slash: match the basename)."""
    import fnmatch

    pattern = pattern.rstrip("/")
    for path in files:
        target = path if "/" in pattern else os.path.basename(path)
        if fnmatch.fnmatch(target, pattern) or path.startswith(pattern + "/"):
            return True
    return False


def claude_md_variables() -> list[str]:
    """The variable names in the first column of the root ``CLAUDE.md`` variable table."""
    names: list[str] = []
    in_table = False
    for line in (ROOT / "CLAUDE.md").read_text().splitlines():
        stripped = line.strip()
        if stripped.startswith("| Variable |"):
            in_table = True
            continue
        if in_table and not stripped.startswith("|"):
            break
        if in_table and not stripped.startswith("|---"):
            names += ENV_NAME.findall(stripped.strip("|").split("|", 1)[0])
    return names


def check_d6() -> str:
    """D6: each pytest marker is used; each ruff ignore or exclude path matches a tracked file;
    each variable of the ``CLAUDE.md`` table is named by a ``.py`` file that reads it."""
    problems = []
    config = load_toml(ROOT / "pyproject.toml")
    texts = {path: "\n".join(lines) for path, lines in tracked_text().items()
             if path.endswith(".py")}
    markers = config.get("tool", {}).get("pytest", {}).get("ini_options", {}).get("markers", [])
    for marker in markers:
        name = marker.split(":", 1)[0].strip()
        used = re.compile(r"\bmark\." + re.escape(name) + r"\b")
        if not any(used.search(text) for text in texts.values()):
            problems.append(f"pytest marker {name} is used by no test")
    ruff = config.get("tool", {}).get("ruff", {})
    patterns = [("per-file-ignores", p) for p in ruff.get("lint", {}).get("per-file-ignores", {})]
    patterns += [(key, p) for key in ("exclude", "extend-exclude") for p in ruff.get(key, [])]
    files = tracked_files()
    for key, pattern in patterns:
        if not ruff_glob_matches(pattern, files):
            problems.append(f"ruff {key} {pattern} matches no tracked file")
    readers = {path: text for path, text in texts.items()
               if path not in ENV_SCAN_SKIP}
    for name in claude_md_variables():
        named = re.compile(r"\b" + re.escape(name) + r"\b")
        if not any(named.search(text) for text in readers.values()):
            problems.append(f"CLAUDE.md variable {name} is read by no .py file")
    return finish("D6", problems)


def check_d7() -> str:
    """D7: each file in ``scripts/`` is the check script, a kept script or a model dependent."""
    allowed = set(KEPT_SCRIPTS) | {path for path in MODEL_DEPENDENTS if path.startswith("scripts/")}
    problems = [f"{path} is not a kept script" for path in tracked_files()
                if path.startswith("scripts/") and path not in allowed]
    return finish("D7", problems)


def check_d9() -> str:
    """D9: no documentation-site or site-workflow file of the source repositories is tracked."""
    problems = [f"{path} is tracked" for path in tracked_files() if D9_PATTERN.search(path)]
    return finish("D9", problems)


def check_interrogate() -> str:
    """Docstring coverage: ``interrogate -c pyproject.toml packages`` at 100%."""
    done = uv_run("interrogate", "-c", "pyproject.toml", "packages")
    problems = []
    if done.returncode != 0:
        for line in done.stdout.splitlines():
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) == 5 and cells[2].isdigit() and int(cells[2]) and cells[0] != "TOTAL":
                problems.append(f"{cells[0]} {cells[2]} missing")
        problems.append(f"interrogate exited {done.returncode}")
    result = re.search(r"RESULT: .*?\)", done.stdout)
    return finish("interrogate", problems, result.group(0) if result else tail(done.stdout))


def check_outcomes() -> str:
    """The default suite's outcomes equal the baseline's, after the ledger's moves."""
    code = outcomes_compare(DEFAULT_OUTCOMES, False, LEDGER, limit=MAX_LISTED)
    return "fail" if code else "pass"


def check_golden() -> str:
    """The golden hashes equal the baseline's."""
    return "fail" if golden_compare(BASELINE_GOLDENS, limit=MAX_LISTED) else "pass"


#: The ``code`` level's steps after ``docs``, in order. W10 runs only with ``--fresh-clone``.
CODE_STEPS = (
    ("W1", check_w1),
    ("W2", check_w2),
    ("W3", check_w3),
    ("W4", check_w4),
    ("W6", check_w6),
    ("W7", check_w7),
    ("W8", check_w8),
    ("W10", check_w10),
    ("W11", check_w11),
    ("W12", check_w12),
    ("W14", check_w14),
    ("D1", check_d1),
    ("D2", check_d2),
    ("D3", check_d3),
    ("D6", check_d6),
    ("D7", check_d7),
    ("D9", check_d9),
    ("interrogate", check_interrogate),
    ("outcomes", check_outcomes),
    ("golden", check_golden),
)
CODE_IDS = ("docs",) + tuple(name for name, _ in CODE_STEPS)


def step_error(exc: Exception) -> str:
    """``<ExceptionType>: <first line of the message>`` for a step that raised."""
    message = str(exc).splitlines()[0] if str(exc) else ""
    return f"{type(exc).__name__}: {message}" if message else type(exc).__name__


def code(fresh_clone: bool, only: str | None, skip: str | None = None) -> int:
    """Run the ``code`` level: ``docs``, then each step; print the failing ids; return the code.

    ``only`` is a comma-separated list of ids. W10 runs when ``fresh_clone`` is set or
    ``only`` names it. ``skip`` is a comma-separated list of ids to leave out. It fails closed:
    ``only`` with ``skip``, an empty list and an unknown id are all errors. The final line names
    the skipped ids.
    """
    if only is not None and skip is not None:
        report("code", "fail", "--only and --except cannot be used together")
        return 1
    chosen = None if only is None else [part.strip() for part in only.split(",") if part.strip()]
    skipped = None if skip is None else [part.strip() for part in skip.split(",") if part.strip()]
    if (chosen is not None and not chosen) or (skipped is not None and not skipped):
        report("code", "fail", "no ids given")
        return 1
    unknown = sorted((set(chosen or []) | set(skipped or [])) - set(CODE_IDS))
    if unknown:
        report("code", "fail", f"unknown ids: {' '.join(unknown)}; known: {' '.join(CODE_IDS)}")
        return 1
    skipped = skipped or []
    failed: list[str] = []
    if "docs" not in skipped and (chosen is None or "docs" in chosen):
        try:
            failed += docs_failures()
        except Exception as exc:  # noqa: BLE001 - report every step, then carry on
            report("docs", "fail", step_error(exc))
            failed.append("docs")
    for name, step in CODE_STEPS:
        if (chosen is not None and name not in chosen) or name in skipped:
            continue
        if name == "W10" and not fresh_clone and chosen is None:
            report("W10", "skipped", "runs only with --fresh-clone")
            continue
        try:
            status = step(skipped) if name == "W10" else step()
        except Exception as exc:  # noqa: BLE001 - report every step, then carry on
            report(name, "fail", step_error(exc))
            status = "fail"
        if status == "fail":
            failed.append(name)
    note = f" (skipped: {' '.join(skipped)})" if skipped else ""
    if failed:
        report("code", "fail", f"failed: {' '.join(failed)}{note}")
        return 1
    report("code", "pass", f"no step failed{note}")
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

    code_level = levels.add_parser("code", help="docs, then every other wiring and dead-code step")
    code_level.add_argument("--fresh-clone", action="store_true",
                            help="also run W10 in a new clone of HEAD")
    code_level.add_argument("--only", metavar="ID[,ID...]",
                            help=f"run only these ids: {','.join(CODE_IDS)}")
    code_level.add_argument("--except", dest="skip", metavar="ID[,ID...]",
                            help=f"run every step except these ids (not with --only): "
                                 f"{','.join(CODE_IDS)}")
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
        ("code", None): lambda: code(args.fresh_clone, args.only, args.skip),
    }
    action = getattr(args, "action", None)
    try:
        return handlers[(args.level, action)]()
    except CheckError as exc:
        report(" ".join(part for part in (args.level, action) if part), "fail", str(exc))
        return 1


if __name__ == "__main__":
    sys.exit(main())
