"""Req 2's removal, checked (Req 28; BLS V18, as implemented at merge stage S1.2).

BLS V18's grep runs over git-tracked files only, so stale bytecode and untracked files never
count. `packages/bls-stats/v18-allowlist.txt` exempts a whole tracked file, or one exact line
of one. Beside V18, a residue pattern and a file-name check cover what V18's pattern and
paths miss. The registry, CLI and config tests hold stage 2's structural exit checks.
"""

import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[5]
ALLOWLIST = REPO / "packages" / "bls-stats" / "v18-allowlist.txt"
V18_PATHS = ("packages/bls-stats/src", "README.md")
V18_PATTERN = re.compile(r"\b(sae|cps|oews|ep)\b", re.IGNORECASE)
RESIDUE_PATHS = (
    *V18_PATHS,
    "packages/bls-stats/pyproject.toml",
    "packages/bls-stats/CLAUDE.md",
    "pyproject.toml",
    "CLAUDE.md",
    "AGENTS.md",
    "ARCHITECTURE.md",
)
RESIDUE_PATTERN = re.compile(
    r"BLS_METADATA_CACHE|BLS_S3_UNSAFE_RENAME|cps_metadata|bls-stats metadata|xlsxwriter"
    r"|fastexcel|\b(?:sm|ln|oe)\.[a-z]|\boesm\d|\b(?:laus|ocwage)\.rss\b"
    r"|nationalMatrix|industry-occupation",
    re.IGNORECASE,
)
DROPPED_PATH_TOKENS = frozenset({"sae", "cps", "oews", "ep", "sm", "ln", "oe"})


def _tracked(paths: tuple[str, ...]) -> list[str]:
    out = subprocess.run(
        ["git", "ls-files", "-z", "--", *paths], cwd=REPO, capture_output=True, check=True
    ).stdout.decode()
    return [path for path in out.split("\0") if path and (REPO / path).is_file()]


def _allowlist() -> tuple[set[str], set[tuple[str, str]]]:
    files, lines = set(), set()
    for raw in ALLOWLIST.read_text().splitlines():
        if not raw.strip() or raw.startswith("#"):
            continue
        path, _, line = raw.partition("\t")
        if line:
            lines.add((path, line.strip()))
        else:
            files.add(path)
    return files, lines


def _hits(pattern: re.Pattern[str], paths: tuple[str, ...]) -> list[str]:
    files, lines = _allowlist()
    hits = []
    for path in _tracked(paths):
        if path in files:
            continue
        text = (REPO / path).read_bytes().decode("utf-8", errors="replace")
        for number, line in enumerate(text.splitlines(), start=1):
            if pattern.search(line) and (path, line.strip()) not in lines:
                hits.append(f"{path}:{number}: {line.strip()}")
    return hits


def test_v18_finds_no_dropped_program_in_tracked_files() -> None:
    assert _hits(V18_PATTERN, V18_PATHS) == []


def test_no_dropped_program_residue_beyond_v18() -> None:
    assert _hits(RESIDUE_PATTERN, RESIDUE_PATHS) == []


def test_no_tracked_path_names_a_dropped_program() -> None:
    named = [
        path
        for path in _tracked(V18_PATHS)
        if DROPPED_PATH_TOKENS & set(re.split(r"[/._-]", path.lower()))
    ]
    assert named == []


def test_every_allowlist_entry_still_matches() -> None:
    files, lines = _allowlist()
    tracked = set(_tracked(RESIDUE_PATHS))
    assert files <= tracked
    for path, line in lines:
        assert path in tracked, path
        text = (REPO / path).read_text()
        assert line in {candidate.strip() for candidate in text.splitlines()}, (path, line)
