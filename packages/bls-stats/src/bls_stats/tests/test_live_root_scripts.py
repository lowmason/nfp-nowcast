"""The live root's two scripts: the dev-store refresh script and the runner promotion script
(ADRs 0001 and 0002; merge stage S2.2c).

Each test copies both scripts into a temporary repository and runs the copy under `/bin/bash`,
with `HOME` a temporary directory, `PROMOTE_RUNNER_DIR` a temporary runner worktree whose own
`.env` names a temporary live root, `PROMOTE_AGENT_LABEL` a made-up label, and fakes of `date`
and `launchctl` first on `PATH`. So every path a script derives, from its own location or from
`HOME`, is temporary, and no test reads the real runner, agent or store (M13). `cp -c` needs
APFS, as the scripts do.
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
def world(tmp_path: Path) -> dict[str, Path]:
    """A repository holding copies of the scripts, a live root with two captures, a runner
    worktree whose `.env` names it, and the fakes."""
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
