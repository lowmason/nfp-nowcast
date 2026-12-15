"""The live root's two scripts: the dev-store refresh script and the runner promotion script
(ADRs 0001 and 0002; merge stage S2.2c).

Each test copies both scripts into a temporary repository and runs the copy under `/bin/bash`,
with `HOME` a temporary directory, `PROMOTE_RUNNER_DIR` a temporary runner worktree whose own
`.env` names a temporary live root, `PROMOTE_AGENT_LABEL` a made-up label, and fakes of `date`
and `launchctl` first on `PATH`. So every path a script derives, from its own location or from
`HOME`, is temporary, and no test reads the real runner, agent or store (M13). The refresh
script clones with `cp -c` on macOS and a plain `cp -R` elsewhere, so the module runs on CI's
Linux too; fakes of `uname`, `stat` and `cp` test each branch on either system.
"""

import os
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import polars as pl
import pytest
from bls_stats.capture.layout import FILE_VINTAGE, location

SCRIPTS = Path(__file__).resolve().parents[5] / "scripts"
NEWEST = datetime(2026, 9, 28, 15, 3, 4, tzinfo=UTC)
LABEL = "org.example.sweep"
GIT_ENV = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
"""Every git command in these tests, the scripts' included, reads only the repository's own
configuration."""
FAKE_DATE = '#!/bin/sh\necho "$FAKE_HHMM"\n'
FAKE_LAUNCHCTL = f"""#!/bin/sh
# The agent's state is FAKE_STATE's text: empty when not loaded, - when idle, a PID mid-cycle.
state=$(cat "$FAKE_STATE")
case "$1" in
  list) if [ -n "$state" ]; then printf '%s\\t0\\t{LABEL}\\n' "$state"; fi ;;
  print) [ -n "$state" ] ;;
  bootout) : > "$FAKE_STATE"; echo "bootout $2" >> "$FAKE_STATE.log" ;;
  *) exit 64 ;;
esac
"""


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, Path]:
    """A repository holding copies of the scripts, a live root with two captures, a runner
    worktree whose `.env` names it, and the fakes. The tests' own git commands read no user or
    system configuration: no hooks path, no signing."""
    for name, value in GIT_ENV.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("HOME", str(tmp_path))
    repo, live, runner, fakes = (tmp_path / name for name in ("repo", "live", "runner", "bin"))
    (repo / "scripts").mkdir(parents=True)
    for script in ("refresh_dev_store.sh", "promote_runner.sh"):
        shutil.copy2(SCRIPTS / script, repo / "scripts" / script)
    first = datetime(2026, 9, 23, 22, 46, 59, tzinfo=UTC)
    pl.DataFrame({"first_observed_at": [first, NEWEST]}).write_delta(
        location(str(live), FILE_VINTAGE)
    )
    runner.mkdir()
    (runner / ".env").write_text(f"BLS_CONTACT_EMAIL=someone@example.com\nNFP_STORE_URI={live}\n")
    fakes.mkdir()
    for name, text in (("date", FAKE_DATE), ("launchctl", FAKE_LAUNCHCTL)):
        (fakes / name).write_text(text)
        (fakes / name).chmod(0o755)
    return {"tmp": tmp_path, "repo": repo, "live": live, "runner": runner, "fakes": fakes}


def _run(
    world: dict[str, Path],
    script: str,
    *args: str,
    hhmm: str = "1500",
    agent: str = "-",
    configured: bool = True,
) -> subprocess.CompletedProcess[str]:
    """Run the copy of `script` with `args`, at New York's `hhmm`, the agent in state `agent`;
    `configured` False drops the two seams, as a checkout with no local keys has."""
    state = world["tmp"] / "agent"
    state.write_text(agent)
    env = {
        "HOME": str(world["tmp"]),
        "PATH": f"{world['fakes']}:/usr/bin:/bin",
        "PROMOTE_RUNNER_DIR": str(world["runner"]),
        "PYTHON": sys.executable,
        "FAKE_HHMM": hhmm,
        "FAKE_STATE": str(state),
        "NFP_STORE_URI": str(world["tmp"] / "elsewhere"),
        "PROMOTE_AGENT_LABEL": LABEL,
        **GIT_ENV,
    }
    if not configured:
        del env["PROMOTE_RUNNER_DIR"], env["PROMOTE_AGENT_LABEL"]
    command = ["/bin/bash", str(world["repo"] / "scripts" / script), *args]
    return subprocess.run(command, env=env, capture_output=True, text=True, timeout=120)


def _files(root: Path) -> list[str]:
    """Every path under `root`, relative to it."""
    return sorted(str(path.relative_to(root)) for path in root.rglob("*"))


def test_refresh_clones_the_live_root_the_runners_env_names(world: dict[str, Path]) -> None:
    """A named destination becomes a separate copy of the live root, and the script prints its
    newest capture."""
    dest = world["tmp"] / "clones" / "rehearsal"
    before = _files(world["live"])
    result = _run(world, "refresh_dev_store.sh", str(dest))
    assert result.returncode == 0, result.stderr
    assert f"newest capture: {NEWEST}" in result.stdout
    assert f"dev store: {dest}, " in result.stdout
    assert _files(dest) == before == _files(world["live"])
    assert dest.stat().st_ino != world["live"].stat().st_ino and not dest.is_symlink()


def test_refresh_replaces_only_the_default_dev_store(world: dict[str, Path]) -> None:
    """With no argument the script makes `data/dev-store` and, run again, replaces it, leaving
    no sibling behind; any other destination that exists is refused."""
    default = world["repo"] / "data" / "dev-store"
    assert _run(world, "refresh_dev_store.sh").returncode == 0
    (world["live"] / "ledger" / "later").write_text("a capture after the first clone")
    result = _run(world, "refresh_dev_store.sh")
    assert result.returncode == 0, result.stderr
    assert (default / "ledger" / "later").exists()
    assert os.listdir(default.parent) == ["dev-store"]
    taken = world["tmp"] / "taken"
    taken.mkdir()
    refused = _run(world, "refresh_dev_store.sh", str(taken))
    assert (refused.returncode, refused.stderr) == (2, f"STOP: {taken} exists\n")


def test_refresh_refuses_a_dev_store_that_links_elsewhere(world: dict[str, Path]) -> None:
    """A `data/dev-store` that is a link, as in a worktree or to the live root, is never
    replaced."""
    default = world["repo"] / "data" / "dev-store"
    default.parent.mkdir()
    default.symlink_to(world["live"])
    result = _run(world, "refresh_dev_store.sh")
    assert (result.returncode, result.stderr) == (2, f"STOP: {default} is not a dev store\n")
    assert default.is_symlink() and _files(world["live"])


@pytest.mark.parametrize(
    ("hhmm", "agent", "stop"),
    [
        ("1044", "-", None),
        ("1045", "-", "inside the agent's slot, 10:45-11:30 ET"),
        ("1129", "", "inside the agent's slot, 10:45-11:30 ET"),
        ("1130", "", None),
        ("0930", "4242", "the agent is running a cycle (PID 4242)"),
    ],
)
def test_refresh_keeps_out_of_the_agents_slot(
    world: dict[str, Path], hhmm: str, agent: str, stop: str | None
) -> None:
    """The script refuses from 10:45 to 11:30 New York time and while a cycle runs."""
    dest = world["tmp"] / f"clone-{hhmm}"
    result = _run(world, "refresh_dev_store.sh", str(dest), hhmm=hhmm, agent=agent)
    if stop is None:
        assert result.returncode == 0, result.stderr
    else:
        assert (result.returncode, result.stderr, dest.exists()) == (2, f"STOP: {stop}\n", False)


@pytest.mark.parametrize("script", ["refresh_dev_store.sh", "promote_runner.sh"])
@pytest.mark.parametrize(
    ("env", "stop"),
    [
        (None, "{runner}/.env is not the runner's own .env"),
        ("NFP_STORE_URI=data/store\n", "the runner's NFP_STORE_URI is not an absolute path"),
        ("BLS_CONTACT_EMAIL=someone@example.com\n", "{runner}/.env names no single NFP_STORE_URI"),
        ("NFP_STORE_URI={tmp}/nowhere\n", "{tmp}/nowhere is not a store root"),
    ],
)
def test_both_scripts_take_the_live_root_from_the_runners_own_env(
    world: dict[str, Path], script: str, env: str | None, stop: str
) -> None:
    """Before the split the runner's `.env` is a link to the development checkout's, which
    names the dev store; each script then refuses, as it does a relative or missing root."""
    target = world["runner"] / ".env"
    if env is None:
        linked = world["tmp"] / "development.env"
        linked.write_text(target.read_text())
        target.unlink()
        target.symlink_to(linked)
    else:
        target.write_text(env.format(tmp=world["tmp"]))
    args = [str(world["tmp"] / "clone")] if script == "refresh_dev_store.sh" else ["root"]
    result = _run(world, script, *args)
    expected = "STOP: " + stop.format(runner=world["runner"], tmp=world["tmp"]) + "\n"
    assert (result.returncode, result.stderr, result.stdout) == (2, expected, "")


@pytest.mark.parametrize("script", ["refresh_dev_store.sh", "promote_runner.sh"])
def test_both_scripts_refuse_without_their_local_configuration(
    world: dict[str, Path], script: str
) -> None:
    """With neither seam set and no `.env` beside them, each script names the two keys it needs
    and touches nothing: it never guesses a runner or a label."""
    clone = world["tmp"] / "clone"
    args = [str(clone)] if script == "refresh_dev_store.sh" else ["root"]
    result = _run(world, script, *args, configured=False)
    expected = f"STOP: set NFP_RUNNER_DIR and NFP_AGENT_LABEL in {world['repo']}/.env\n"
    assert (result.returncode, result.stderr, result.stdout) == (2, expected, "")
    assert not clone.exists()


def test_promote_root_prints_the_live_root(world: dict[str, Path]) -> None:
    """`root` prints the path the runner's `.env` names, and nothing else."""
    result = _run(world, "promote_runner.sh", "root")
    assert (result.returncode, result.stdout) == (0, f"{world['live']}\n")


def test_promote_pause_boots_the_idle_agent_out(world: dict[str, Path]) -> None:
    """`pause` boots out the agent's service target and confirms it is gone."""
    result = _run(world, "promote_runner.sh", "pause")
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("paused at ")
    assert (world["tmp"] / "agent").read_text() == ""
    log = (world["tmp"] / "agent.log").read_text()
    assert log == f"bootout gui/{os.getuid()}/{LABEL}\n"


@pytest.mark.parametrize(
    ("hhmm", "agent", "stop"),
    [
        ("1100", "-", "inside the agent's slot, 10:45-11:30 ET"),
        ("1500", "4242", "the agent is running a cycle (PID 4242)"),
        ("1500", "", "the agent is not loaded"),
    ],
)
def test_promote_pause_refuses_the_slot_a_cycle_and_an_unloaded_agent(
    world: dict[str, Path], hhmm: str, agent: str, stop: str
) -> None:
    """`pause` boots nothing out inside the slot, mid-cycle, or when there is nothing to pause."""
    result = _run(world, "promote_runner.sh", "pause", hhmm=hhmm, agent=agent)
    assert (result.returncode, result.stderr) == (2, f"STOP: {stop}\n")
    assert not (world["tmp"] / "agent.log").exists()


@pytest.mark.parametrize("step", [["run", "store", "info"], ["move", "HEAD"]])
def test_promote_writes_nothing_while_the_agent_is_loaded(
    world: dict[str, Path], step: list[str]
) -> None:
    """`run` and `move` refuse until `pause` has booted the agent out (Req 7a)."""
    result = _run(world, "promote_runner.sh", *step, agent="-")
    assert (result.returncode, result.stderr) == (2, "STOP: the agent is loaded: pause it first\n")


def test_promote_run_hands_bls_stats_the_live_root(world: dict[str, Path]) -> None:
    """`run` executes this checkout's `bls-stats` with `NFP_STORE_URI` set to the live root,
    whatever the caller's environment says, and only from a clean `main`."""
    repo = world["repo"]
    fake = repo / ".venv" / "bin" / "bls-stats"
    fake.parent.mkdir(parents=True)
    fake.write_text('#!/bin/sh\necho "NFP_STORE_URI=$NFP_STORE_URI args=$*"\n')
    fake.chmod(0o755)
    refused = _run(world, "promote_runner.sh", "run", "store", "info", agent="")
    assert (refused.returncode, refused.stderr) == (2, "STOP: run the live steps from main\n")
    git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run([*git, "init", "-q", "-b", "main"], check=True)
    subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "start"], check=True)
    result = _run(world, "promote_runner.sh", "run", "store", "info", agent="")
    assert result.returncode == 0, result.stderr
    assert result.stdout == f"NFP_STORE_URI={world['live']} args=store info\n"
    assert result.stderr.startswith("run: bls-stats store info at ")
    (repo / "packages").mkdir()
    (repo / "packages" / "edit.py").write_text("")
    dirty = _run(world, "promote_runner.sh", "run", "store", "info", agent="")
    assert (dirty.returncode, dirty.stderr) == (
        2,
        "STOP: this checkout's code has uncommitted changes\n",
    )


def _main_checkout(world: dict[str, Path]) -> None:
    """Make the temporary repository a clean `main` with a fake `bls-stats` in its `.venv`."""
    repo = world["repo"]
    fake = repo / ".venv" / "bin" / "bls-stats"
    fake.parent.mkdir(parents=True)
    fake.write_text('#!/bin/sh\necho "NFP_STORE_URI=$NFP_STORE_URI args=$*"\n')
    fake.chmod(0o755)
    git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run([*git, "init", "-q", "-b", "main"], check=True)
    subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "start"], check=True)


@pytest.mark.parametrize("script", ["refresh_dev_store.sh", "promote_runner.sh"])
def test_both_scripts_refuse_two_store_roots_in_the_runners_env(
    world: dict[str, Path], script: str
) -> None:
    """A runner `.env` that names `NFP_STORE_URI` twice names no single live root."""
    target = world["runner"] / ".env"
    target.write_text(f"NFP_STORE_URI={world['live']}\nNFP_STORE_URI={world['live']}\n")
    args = [str(world["tmp"] / "clone")] if script == "refresh_dev_store.sh" else ["root"]
    result = _run(world, script, *args)
    expected = f"STOP: {target} names no single NFP_STORE_URI\n"
    assert (result.returncode, result.stderr, result.stdout) == (2, expected, "")


@pytest.mark.parametrize("script", ["refresh_dev_store.sh", "promote_runner.sh"])
def test_both_scripts_refuse_a_live_root_that_is_a_link(
    world: dict[str, Path], script: str
) -> None:
    """A live root that is a link to a store is not a store root, though its `ledger/` exists."""
    link = world["tmp"] / "linked-live"
    link.symlink_to(world["live"])
    (world["runner"] / ".env").write_text(f"NFP_STORE_URI={link}\n")
    clone = world["tmp"] / "clone"
    args = [str(clone)] if script == "refresh_dev_store.sh" else ["root"]
    result = _run(world, script, *args)
    assert (result.returncode, result.stderr) == (2, f"STOP: {link} is not a store root\n")
    assert not clone.exists()


@pytest.mark.parametrize("script", ["refresh_dev_store.sh", "promote_runner.sh"])
def test_both_scripts_read_their_keys_from_the_checkouts_env(
    world: dict[str, Path], script: str
) -> None:
    """With no seam set, the runner and the label come from the checkout's own `.env`."""
    (world["repo"] / ".env").write_text(
        f"NFP_RUNNER_DIR={world['runner']}\nNFP_AGENT_LABEL={LABEL}\n"
    )
    clone = world["tmp"] / "clone"
    args = [str(clone)] if script == "refresh_dev_store.sh" else ["root"]
    result = _run(world, script, *args, configured=False)
    assert result.returncode == 0, result.stderr
    if script == "promote_runner.sh":
        assert result.stdout == f"{world['live']}\n"
    else:
        assert clone.is_dir()


@pytest.mark.parametrize("key", ["NFP_RUNNER_DIR", "NFP_AGENT_LABEL"])
@pytest.mark.parametrize("script", ["refresh_dev_store.sh", "promote_runner.sh"])
def test_both_scripts_refuse_when_one_key_is_missing(
    world: dict[str, Path], script: str, key: str
) -> None:
    """A checkout `.env` that sets only one of the two keys is refused, as is one with neither."""
    values = {"NFP_RUNNER_DIR": str(world["runner"]), "NFP_AGENT_LABEL": LABEL}
    del values[key]
    (world["repo"] / ".env").write_text("".join(f"{k}={v}\n" for k, v in values.items()))
    args = [str(world["tmp"] / "clone")] if script == "refresh_dev_store.sh" else ["root"]
    result = _run(world, script, *args, configured=False)
    expected = f"STOP: set NFP_RUNNER_DIR and NFP_AGENT_LABEL in {world['repo']}/.env\n"
    assert (result.returncode, result.stderr, result.stdout) == (2, expected, "")


def test_refresh_refuses_a_relative_destination(
    world: dict[str, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A destination that is not absolute is refused before anything is made. The script runs
    from the temporary directory, so a wrong version cannot clone into the checkout."""
    monkeypatch.chdir(world["tmp"])
    result = _run(world, "refresh_dev_store.sh", "clones/rehearsal")
    assert (result.returncode, result.stderr) == (
        2,
        "STOP: clones/rehearsal is not an absolute path\n",
    )
    assert not (world["tmp"] / "clones").exists()


@pytest.mark.parametrize("inside", ["", "clone"])
def test_refresh_refuses_a_destination_inside_the_live_root(
    world: dict[str, Path], inside: str
) -> None:
    """The live root itself, or a path under it, is never a destination."""
    dest = str(world["live"] / inside) if inside else str(world["live"])
    before = _files(world["live"])
    result = _run(world, "refresh_dev_store.sh", dest)
    assert (result.returncode, result.stderr) == (2, f"STOP: {dest} is inside the live root\n")
    assert _files(world["live"]) == before


@pytest.mark.parametrize(("hhmm", "ok"), [("1044", True), ("1045", False), ("1130", True)])
def test_promote_pause_keeps_to_the_slots_edges(
    world: dict[str, Path], hhmm: str, ok: bool
) -> None:
    """`pause` boots the idle agent out up to 10:44 and from 11:30, never from 10:45."""
    result = _run(world, "promote_runner.sh", "pause", hhmm=hhmm, agent="-")
    if ok:
        assert result.returncode == 0, result.stderr
    else:
        assert (result.returncode, result.stderr) == (
            2,
            "STOP: inside the agent's slot, 10:45-11:30 ET\n",
        )


@pytest.mark.parametrize("path", ["uv.lock", "pyproject.toml"])
def test_promote_run_refuses_an_uncommitted_manifest(world: dict[str, Path], path: str) -> None:
    """An uncommitted lock file or root manifest is uncommitted code too."""
    _main_checkout(world)
    (world["repo"] / path).write_text("")
    result = _run(world, "promote_runner.sh", "run", "store", "info", agent="")
    assert (result.returncode, result.stderr) == (
        2,
        "STOP: this checkout's code has uncommitted changes\n",
    )


def test_promote_run_ignores_uncommitted_files_outside_the_code(world: dict[str, Path]) -> None:
    """An untracked file under `data/` does not block `run`."""
    _main_checkout(world)
    (world["repo"] / "data").mkdir()
    (world["repo"] / "data" / "note.txt").write_text("")
    result = _run(world, "promote_runner.sh", "run", "store", "info", agent="")
    assert result.returncode == 0, result.stderr
    assert result.stdout == f"NFP_STORE_URI={world['live']} args=store info\n"


@pytest.mark.parametrize(
    ("args", "stop"),
    [
        (["run"], "run needs a bls-stats command"),
        (["move"], "move needs one commit"),
        (["move", "HEAD", "HEAD"], "move needs one commit"),
        ([], "usage: promote_runner.sh status|root|pause|run ARGS...|move COMMIT|doctor|resume"),
        (
            ["unpause"],
            "usage: promote_runner.sh status|root|pause|run ARGS...|move COMMIT|doctor|resume",
        ),
    ],
)
def test_promote_refuses_a_malformed_step(
    world: dict[str, Path], args: list[str], stop: str
) -> None:
    """A step with the wrong arguments, or no known step, is refused with the usage."""
    result = _run(world, "promote_runner.sh", *args, agent="")
    assert (result.returncode, result.stderr, result.stdout) == (2, f"STOP: {stop}\n", "")


# The fake runner repository's package, built from parts so W13 does not read these as
# dangling paths in this repository.
FAKE_PACKAGE = "/".join(("packages", "p"))
FAKE_MODULE = f"{FAKE_PACKAGE}/mod.py"
FAKE_MANIFEST = f"{FAKE_PACKAGE}/pyproject.toml"


def _git(cwd: Path, *args: str) -> str:
    """Run git in `cwd` with a throwaway identity and return its stripped output."""
    command = ["git", "-C", str(cwd), "-c", "user.name=t", "-c", "user.email=t@example.com"]
    return subprocess.run(
        [*command, *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def _commit(repo: Path, files: dict[str, str], message: str) -> str:
    """Write `files` under `repo`, commit them, and return the new commit's SHA."""
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text)
    _git(repo, "add", "-A", *files)
    _git(repo, "commit", "-q", "-m", message)
    return _git(repo, "rev-parse", "HEAD")


def _runner_world(world: dict[str, Path], changed: str = FAKE_MODULE) -> list[str]:
    """Make the repository three commits on `main`, the second changing `changed`, and the
    runner a git checkout of the first, with fakes of `uv` and the runner's interpreter."""
    repo, runner, tmp = world["repo"], world["runner"], world["tmp"]
    _git(repo, "init", "-q", "-b", "main")
    base = {".gitignore": ".env\n.venv/\n", "uv.lock": "1\n", FAKE_MANIFEST: "1\n"}
    commits = [_commit(repo, {**base, FAKE_MODULE: "1\n"}, "one")]
    commits.append(_commit(repo, {changed: "2\n"}, "two"))
    commits.append(_commit(repo, {FAKE_MODULE: "3\n"}, "three"))
    _git(runner, "init", "-q")
    _git(runner, "fetch", "-q", str(repo), "main")
    _git(runner, "checkout", "-q", "--detach", commits[0])
    python = runner / ".venv" / "bin" / "python"
    python.parent.mkdir(parents=True)
    python.write_text(f"#!/bin/sh\ncat {tmp}/resolved\n")
    python.chmod(0o755)
    (tmp / "resolved").write_text(f"{world['live']}\n")
    uv = world["fakes"] / "uv"
    uv.write_text(f'#!/bin/sh\necho "uv $*" >> {tmp}/uv.log\n[ ! -f {tmp}/uv-fails ]\n')
    uv.chmod(0o755)
    return commits


def test_promote_move_checks_the_runner_out_and_names_the_live_root(
    world: dict[str, Path],
) -> None:
    """`move` checks the runner out at the commit, syncs it offline, and ends with the runner's
    commit line, the commit it came from and the live root it resolves."""
    one, two, _ = _runner_world(world)
    result = _run(world, "promote_runner.sh", "move", two, agent="")
    assert result.returncode == 0, result.stderr
    line = _git(world["runner"], "log", "--oneline", "-1")
    assert result.stdout.splitlines()[-1] == (
        f"moved: the runner is at {line}, from {one[:7]}; it resolves {world['live']}"
    )
    assert _git(world["runner"], "rev-parse", "HEAD") == two
    assert (
        world["tmp"] / "uv.log"
    ).read_text() == "uv sync --frozen --offline --package bls-stats\n"


@pytest.mark.parametrize("changed", ["uv.lock", FAKE_MANIFEST])
def test_promote_move_refuses_a_changed_manifest_since_the_runners_commit(
    world: dict[str, Path], changed: str
) -> None:
    """A lock or package manifest that differs between the runner's commit and the target
    needs the network, so `move` refuses, even when the target is the checkout's own HEAD."""
    one, two, _ = _runner_world(world, changed)
    _git(world["repo"], "reset", "-q", "--hard", two)
    result = _run(world, "promote_runner.sh", "move", two, agent="")
    expected = (
        f"STOP: uv.lock or a package manifest changed since {one[:7]}: the sync needs the network\n"
    )
    assert (result.returncode, result.stderr) == (2, expected)
    assert _git(world["runner"], "rev-parse", "HEAD") == one


def test_promote_move_refuses_an_unclean_runner(world: dict[str, Path]) -> None:
    """A runner with an untracked or changed file is never checked out over."""
    one, two, _ = _runner_world(world)
    (world["runner"] / "stray.txt").write_text("")
    result = _run(world, "promote_runner.sh", "move", two, agent="")
    assert (result.returncode, result.stderr) == (2, "STOP: the runner's tree is not clean\n")
    assert _git(world["runner"], "rev-parse", "HEAD") == one


def test_promote_move_refuses_a_runner_that_resolves_another_root(world: dict[str, Path]) -> None:
    """In launchd's bare environment the runner must resolve the live root itself."""
    _, two, _ = _runner_world(world)
    other = world["tmp"] / "other"
    (world["tmp"] / "resolved").write_text(f"{other}\n")
    result = _run(world, "promote_runner.sh", "move", two, agent="")
    expected = f"STOP: in launchd's bare environment the runner resolves {other}\n"
    assert (result.returncode, result.stderr) == (2, expected)


def test_promote_move_refuses_a_failed_sync_and_a_missing_commit(world: dict[str, Path]) -> None:
    """`move` refuses a name that is no commit, and stops when the offline sync fails."""
    _, two, _ = _runner_world(world)
    missing = _run(world, "promote_runner.sh", "move", "nope", agent="")
    assert (missing.returncode, missing.stderr) == (2, "STOP: nope is not a commit\n")
    (world["tmp"] / "uv-fails").write_text("")
    failed = _run(world, "promote_runner.sh", "move", two, agent="")
    assert (failed.returncode, failed.stderr) == (2, f"STOP: uv sync failed at {two}\n")


FAKE_PLUTIL = """#!/bin/sh
# -lint passes a file holding <plist; -extract KEY raw prints KEY's <string>, or fails.
case "$1" in
  -lint) grep -q '<plist' "$2" ;;
  -extract) [ "$3" = raw ] || exit 64
    value=$(sed -n "s:.*<key>$2</key><string>\\(.*\\)</string>.*:\\1:p" "$4")
    [ -n "$value" ] || { echo "No value at that key path: $2" >&2; exit 1; }
    echo "$value" ;;
  *) exit 64 ;;
esac
"""


def _plist_text(working_directory: Path | None) -> str:
    """A fake plist, naming `working_directory` as its `WorkingDirectory` unless it is None."""
    key = f"<key>WorkingDirectory</key><string>{working_directory}</string>"
    return f"<plist><dict>{key if working_directory else ''}</dict></plist>\n"


def _checkout(path: Path, message: str) -> str:
    """Make `path` a git repository with one empty commit; return its short SHA."""
    path.mkdir(exist_ok=True)
    _git(path, "init", "-q")
    _git(path, "commit", "-q", "--allow-empty", "-m", message)
    return _git(path, "rev-parse", "--short", "HEAD")


def _resume_world(world: dict[str, Path]) -> Path:
    """Give the fake `launchctl` a `bootstrap` case, add a fake `plutil`, and write the agent's
    plist under the temporary `HOME`, naming a checkout, `agent-runner`, as its
    `WorkingDirectory`; return the plist's path."""
    bootstrap = (
        '  bootstrap) [ -f "$FAKE_STATE.refuse" ] && exit 5\n'
        '    [ -f "$FAKE_STATE.mute" ] || echo - > "$FAKE_STATE"\n'
        '    echo "bootstrap $2 $3" >> "$FAKE_STATE.log" ;;\n'
    )
    launchctl = FAKE_LAUNCHCTL.replace("  *) exit 64", bootstrap + "  *) exit 64")
    (world["fakes"] / "launchctl").write_text(launchctl)
    plutil = world["fakes"] / "plutil"
    plutil.write_text(FAKE_PLUTIL)
    plutil.chmod(0o755)
    agent_runner = world["tmp"] / "agent-runner"
    _checkout(agent_runner, "the agent's runner")
    plist = world["tmp"] / "Library" / "LaunchAgents" / f"{LABEL}.plist"
    plist.parent.mkdir(parents=True)
    plist.write_text(_plist_text(agent_runner))
    return plist


def test_promote_resume_bootstraps_the_agent(world: dict[str, Path]) -> None:
    """`resume` lints the plist and bootstraps it into the user's GUI domain."""
    plist = _resume_world(world)
    result = _run(world, "promote_runner.sh", "resume", agent="")
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("resumed at ")
    log = (world["tmp"] / "agent.log").read_text()
    assert log == f"bootstrap gui/{os.getuid()} {plist}\n"


@pytest.mark.parametrize(
    ("agent", "setup", "stop"),
    [
        ("-", None, "the agent is already loaded"),
        ("", "bad-plist", "{plist} does not lint"),
        ("", "agent.refuse", "bootstrap failed"),
        ("", "agent.mute", "the agent is not listed"),
        ("", "no-working-directory", "{plist} names no WorkingDirectory"),
        ("", "no-checkout", "{tmp}/agent-runner is not a git checkout"),
    ],
)
def test_promote_resume_refuses(
    world: dict[str, Path], agent: str, setup: str | None, stop: str
) -> None:
    """`resume` refuses a loaded agent, a plist that does not lint or names no checkout, a failed
    bootstrap, and an agent that is not listed after it. Only the last has bootstrapped."""
    plist = _resume_world(world)
    if setup == "bad-plist":
        plist.write_text("not a property list\n")
    elif setup == "no-working-directory":
        plist.write_text(_plist_text(None))
    elif setup == "no-checkout":
        shutil.rmtree(world["tmp"] / "agent-runner" / ".git")
    elif setup is not None:
        (world["tmp"] / setup).write_text("")
    result = _run(world, "promote_runner.sh", "resume", agent=agent)
    expected = f"STOP: {stop.format(plist=plist, tmp=world['tmp'])}\n"
    assert (result.returncode, result.stderr) == (2, expected)
    log = world["tmp"] / "agent.log"
    bootstrapped = log.exists() and "bootstrap" in log.read_text()
    assert bootstrapped == (setup == "agent.mute")


def test_promote_run_names_the_live_root_on_stderr(world: dict[str, Path]) -> None:
    """`run`'s stderr line names the commit and the live root, never the caller's store."""
    _main_checkout(world)
    result = _run(world, "promote_runner.sh", "run", "store", "info", agent="")
    short = _git(world["repo"], "rev-parse", "--short", "HEAD")
    expected = f"run: bls-stats store info at {short}, NFP_STORE_URI={world['live']}\n"
    assert (result.returncode, result.stderr) == (0, expected)


def test_refresh_refuses_a_destination_inside_a_live_root_with_a_trailing_slash(
    world: dict[str, Path],
) -> None:
    """A trailing slash on the runner's root does not hide a destination inside it."""
    (world["runner"] / ".env").write_text(f"NFP_STORE_URI={world['live']}/\n")
    dest = world["live"] / "clone"
    before = _files(world["live"])
    result = _run(world, "refresh_dev_store.sh", str(dest))
    assert (result.returncode, result.stderr) == (2, f"STOP: {dest} is inside the live root\n")
    assert _files(world["live"]) == before


def test_refresh_trims_a_trailing_slash_from_the_live_root(world: dict[str, Path]) -> None:
    """A runner root with a trailing slash still clones, and names the root without it."""
    (world["runner"] / ".env").write_text(f"NFP_STORE_URI={world['live']}/\n")
    dest = world["tmp"] / "clone"
    result = _run(world, "refresh_dev_store.sh", str(dest))
    assert result.returncode == 0, result.stderr
    assert result.stdout.endswith(f", cloned from {world['live']}\n")
    assert _files(dest) == _files(world["live"])


@pytest.mark.parametrize(
    ("dest", "stop"),
    [
        ("{live}/./clone", "{dest} is inside the live root"),
        ("{tmp}/live/../live/clone", "{dest} is inside the live root"),
        ("{tmp}/alias/clone", "{dest} is inside the live root"),
        ("{tmp}/gone/../live/clone", "{dest} is not a plain path"),
    ],
)
def test_refresh_resolves_the_destination_before_the_live_root_test(
    world: dict[str, Path], dest: str, stop: str
) -> None:
    """`.` and `..` segments, and a parent that links into the live root, do not hide a
    destination inside it; `..` below a missing directory is refused outright."""
    (world["tmp"] / "alias").symlink_to(world["live"])
    path = dest.format(live=world["live"], tmp=world["tmp"])
    before = _files(world["live"])
    result = _run(world, "refresh_dev_store.sh", path)
    assert (result.returncode, result.stderr) == (2, f"STOP: {stop.format(dest=path)}\n")
    assert _files(world["live"]) == before
    assert not (world["tmp"] / "gone").exists()


@pytest.mark.parametrize("script", ["refresh_dev_store.sh", "promote_runner.sh"])
def test_both_scripts_refuse_a_linked_live_root_with_a_trailing_slash(
    world: dict[str, Path], script: str
) -> None:
    """A trailing slash makes `[ -L ]` follow the link, so the scripts trim it first."""
    link = world["tmp"] / "linked-live"
    link.symlink_to(world["live"])
    (world["runner"] / ".env").write_text(f"NFP_STORE_URI={link}/\n")
    args = [str(world["tmp"] / "clone")] if script == "refresh_dev_store.sh" else ["root"]
    result = _run(world, script, *args)
    assert (result.returncode, result.stderr) == (2, f"STOP: {link} is not a store root\n")


def test_promote_root_trims_a_trailing_slash(world: dict[str, Path]) -> None:
    """`root` prints the runner's root without a trailing slash."""
    (world["runner"] / ".env").write_text(f"NFP_STORE_URI={world['live']}//\n")
    result = _run(world, "promote_runner.sh", "root")
    assert (result.returncode, result.stdout) == (0, f"{world['live']}\n")


def _late_fakes(world: dict[str, Path], target: str, value: str) -> None:
    """Make the fake `date` read a clock file when one exists, and add a fake `cp` that copies,
    then writes `value` to `target` under the temporary directory: the slot opens, or a cycle
    starts, while the clone is made."""
    tmp = world["tmp"]
    (world["fakes"] / "date").write_text(
        f'#!/bin/sh\nif [ -f {tmp}/clock ]; then cat {tmp}/clock; else echo "$FAKE_HHMM"; fi\n'
    )
    cp = world["fakes"] / "cp"
    cp.write_text(f'#!/bin/sh\n/bin/cp "$@" || exit $?\necho {value} > {tmp}/{target}\n')
    cp.chmod(0o755)


LATE = [
    ("clock", "1100", "inside the agent's slot, 10:45-11:30 ET"),
    ("agent", "4242", "the agent is running a cycle (PID 4242)"),
]


@pytest.mark.parametrize(("target", "value", "stop"), LATE)
def test_refresh_checks_the_slot_and_the_agent_again_after_the_copy(
    world: dict[str, Path], target: str, value: str, stop: str
) -> None:
    """A slot that opens, or a cycle that starts, during the copy discards the clone."""
    _late_fakes(world, target, value)
    dest = world["tmp"] / "clones" / "late"
    result = _run(world, "refresh_dev_store.sh", str(dest), hhmm="1040")
    assert (result.returncode, result.stderr, result.stdout) == (2, f"STOP: {stop}\n", "")
    assert not dest.exists()
    assert os.listdir(dest.parent) == []


@pytest.mark.parametrize(("target", "value", "stop"), LATE)
def test_refresh_keeps_the_old_dev_store_when_the_window_closes_mid_copy(
    world: dict[str, Path], target: str, value: str, stop: str
) -> None:
    """The default dev store is left as it was when the late check refuses."""
    default = world["repo"] / "data" / "dev-store"
    assert _run(world, "refresh_dev_store.sh").returncode == 0
    (world["live"] / "ledger" / "later").write_text("a capture after the first clone")
    _late_fakes(world, target, value)
    result = _run(world, "refresh_dev_store.sh", hhmm="1040")
    assert (result.returncode, result.stderr) == (2, f"STOP: {stop}\n")
    assert not (default / "ledger" / "later").exists()
    assert os.listdir(default.parent) == ["dev-store"]


def test_refresh_resolves_a_live_root_named_through_a_linked_parent(
    world: dict[str, Path],
) -> None:
    """A runner root named through a linked parent directory is resolved before the test, so a
    destination inside its real path is refused."""
    (world["tmp"] / "via").symlink_to(world["tmp"])
    (world["runner"] / ".env").write_text(f"NFP_STORE_URI={world['tmp']}/via/live\n")
    dest = world["live"] / "clone"
    before = _files(world["live"])
    result = _run(world, "refresh_dev_store.sh", str(dest))
    assert (result.returncode, result.stderr) == (2, f"STOP: {dest} is inside the live root\n")
    assert _files(world["live"]) == before


def test_promote_move_accepts_a_runner_root_with_a_trailing_slash(world: dict[str, Path]) -> None:
    """A runner `.env` that names the root with a trailing slash resolves the same root in the
    bare environment, so `move` compares the two without the slash and succeeds."""
    one, two, _ = _runner_world(world)
    (world["runner"] / ".env").write_text(f"NFP_STORE_URI={world['live']}/\n")
    (world["tmp"] / "resolved").write_text(f"{world['live']}/\n")
    result = _run(world, "promote_runner.sh", "move", two, agent="")
    assert result.returncode == 0, result.stderr
    line = _git(world["runner"], "log", "--oneline", "-1")
    assert result.stdout.splitlines()[-1] == (
        f"moved: the runner is at {line}, from {one[:7]}; it resolves {world['live']}"
    )


def _system_fakes(world: dict[str, Path], system: str) -> Path:
    """Add fakes of `uname`, printing `system`, and of `stat` and `cp`, which log their
    arguments and then work with portable flags on either system; return the log's path."""
    log = world["tmp"] / "tools.log"
    fakes = {
        "uname": f"#!/bin/sh\necho {system}\n",
        "stat": (
            f'#!/bin/sh\necho "stat $*" >> {log}\nfor last in "$@"; do :; done\n'
            "ls -di \"$last\" | awk '{print $1}'\n"
        ),
        "cp": (
            f'#!/bin/sh\necho "cp $*" >> {log}\n'
            'for arg in "$@"; do src=$dst; dst=$arg; done\n/bin/cp -R "$src" "$dst"\n'
        ),
    }
    for name, text in fakes.items():
        (world["fakes"] / name).write_text(text)
        (world["fakes"] / name).chmod(0o755)
    return log


@pytest.mark.parametrize(
    ("system", "stat", "cp"),
    [("Darwin", "-f %i", "-c -R"), ("Linux", "-c %i", "-R")],
    ids=["Darwin", "Linux"],
)
def test_refresh_uses_the_systems_own_stat_and_cp(
    world: dict[str, Path], system: str, stat: str, cp: str
) -> None:
    """On macOS the script reads inodes with `stat -f %i` and clones with `cp -c -R`, APFS's
    copy-on-write; elsewhere, as on CI's Linux, with `stat -c %i` and a plain `cp -R`."""
    default, live = world["repo"] / "data" / "dev-store", world["live"]
    assert _run(world, "refresh_dev_store.sh").returncode == 0
    log = _system_fakes(world, system)
    result = _run(world, "refresh_dev_store.sh")
    assert result.returncode == 0, result.stderr
    lines = log.read_text().splitlines()
    new = lines[2].rsplit(" ", 1)[-1] if len(lines) > 2 else ""
    assert new.startswith(f"{default}.new.")
    assert lines == [
        f"stat {stat} {default}",
        f"stat {stat} {live}",
        f"cp {cp} {live} {new}",
        f"stat {stat} {new}",
        f"stat {stat} {live}",
    ]
    assert _files(default) == _files(live)


@pytest.mark.parametrize(("name", "index"), [("HEAD", 2), ("@", 2), ("HEAD~1", 1)])
def test_promote_move_resolves_the_commit_in_this_checkout(
    world: dict[str, Path], name: str, index: int
) -> None:
    """A relative name such as `HEAD` means this checkout's commit, not the runner's own HEAD:
    the runner ends at the checkout's commit, and the line names it."""
    commits = _runner_world(world)
    result = _run(world, "promote_runner.sh", "move", name, agent="")
    assert result.returncode == 0, result.stderr
    assert _git(world["runner"], "rev-parse", "HEAD") == commits[index]
    line = _git(world["runner"], "log", "--oneline", "-1")
    assert result.stdout.splitlines()[-1] == (
        f"moved: the runner is at {line}, from {commits[0][:7]}; it resolves {world['live']}"
    )


def test_promote_resume_names_the_runner_the_plist_names(world: dict[str, Path]) -> None:
    """`resume` names the commit of the plist's `WorkingDirectory`, the checkout the agent runs,
    though `NFP_RUNNER_DIR` names another, as when a rollback resumes the agent on the old
    runner."""
    _resume_world(world)
    agent_runner = _git(world["tmp"] / "agent-runner", "rev-parse", "--short", "HEAD")
    new_runner = _checkout(world["runner"], "the new runner")
    assert agent_runner != new_runner
    result = _run(world, "promote_runner.sh", "resume", agent="")
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("resumed at ")
    assert result.stdout.endswith(f"; the runner is at {agent_runner}\n")


@pytest.mark.parametrize("setup", [None, "no-working-directory"])
def test_promote_status_names_the_runner_the_plist_names(
    world: dict[str, Path], setup: str | None
) -> None:
    """`status` prints the commit line of the plist's `WorkingDirectory`, not of
    `NFP_RUNNER_DIR`, and refuses a plist that names none."""
    plist = _resume_world(world)
    _checkout(world["runner"], "the new runner")
    if setup is not None:
        plist.write_text(_plist_text(None))
    result = _run(world, "promote_runner.sh", "status", agent="-")
    if setup is not None:
        expected = f"STOP: {plist} names no WorkingDirectory\n"
        assert (result.returncode, result.stderr, result.stdout) == (2, expected, "")
        return
    assert result.returncode == 0, result.stderr
    line = _git(world["tmp"] / "agent-runner", "log", "--oneline", "-1")
    assert result.stdout.splitlines()[2:] == [f"runner: {line}", f"live root: {world['live']}"]
