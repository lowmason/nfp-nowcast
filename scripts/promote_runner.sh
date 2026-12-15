#!/bin/bash
# promote_runner.sh STEP: the runner's promotion, one step per call (ADRs 0001 and 0002).
#
#   status       the time in New York, the agent's line, the agent's runner's commit and the
#                live root
#   root         print the live root: NFP_STORE_URI in the runner worktree's own .env
#   pause        boot the agent out; refused inside 10:45-11:30 ET and while a cycle runs
#   run ARGS...  one bls-stats command on the live root, from this checkout's committed code on
#                main, with the agent paused
#   move COMMIT  check the runner out at COMMIT, resolved in this checkout, and sync it offline,
#                with the agent paused
#   doctor       the runner's `bls-stats doctor` in launchd's bare environment: it reads the
#                store root and sends one HEAD request to download.bls.gov
#   resume       lint the agent's plist and bootstrap it
#
# The agent's runner is the plist's WorkingDirectory, which status and resume read: before a move
# and after a rollback it is the old runner, not NFP_RUNNER_DIR.
#
# A stage's promotion is pause, its live steps through run, move, doctor and resume, then a check
# of the next scheduled cycle against its log. A refusal prints STOP and exits 2.
#
# The runner worktree and the agent's label come from NFP_RUNNER_DIR and NFP_AGENT_LABEL in this
# checkout's gitignored .env; it refuses when either is unset. Test seams: PROMOTE_RUNNER_DIR and
# PROMOTE_AGENT_LABEL.
set -u
repo=$(cd "$(dirname "$0")/.." && pwd -P)
stop() { echo "STOP: $*" >&2; exit 2; }
trim() {
  local path=$1
  while [ "${#path}" -gt 1 ] && [ "${path%/}" != "$path" ]; do path=${path%/}; done
  echo "$path"
}
local_key() { [ -f "$repo/.env" ] && sed -n "s/^$1=//p" "$repo/.env" | tail -1; }
runner=${PROMOTE_RUNNER_DIR:-$(local_key NFP_RUNNER_DIR)}
label=${PROMOTE_AGENT_LABEL:-$(local_key NFP_AGENT_LABEL)}
{ [ -n "$runner" ] && [ -n "$label" ]; } || stop "set NFP_RUNNER_DIR and NFP_AGENT_LABEL in $repo/.env"
agent=gui/$(id -u)/$label
plist=$HOME/Library/LaunchAgents/$label.plist

live_root() {
  local env_file=$runner/.env value
  if [ -L "$env_file" ] || [ ! -f "$env_file" ]; then stop "$env_file is not the runner's own .env"; fi
  [ "$(grep -c '^NFP_STORE_URI=' "$env_file")" = 1 ] || stop "$env_file names no single NFP_STORE_URI"
  value=$(trim "$(sed -n 's/^NFP_STORE_URI=//p' "$env_file")")
  case "$value" in /*) ;; *) stop "the runner's NFP_STORE_URI is not an absolute path" ;; esac
  if [ -L "$value" ] || [ ! -d "$value/ledger" ]; then stop "$value is not a store root"; fi
  echo "$value"
}
paused() { ! launchctl print "$agent" > /dev/null 2>&1; }
in_slot() {
  local now
  now=$(TZ=America/New_York date +%H%M)
  [ "$now" -ge 1045 ] && [ "$now" -lt 1130 ]
}
agent_line() { launchctl list | awk -v l="$label" '$3 == l'; }
# agent_runner: the plist's WorkingDirectory, the checkout the agent runs.
agent_runner() {
  local dir
  dir=$(plutil -extract WorkingDirectory raw "$plist" 2> /dev/null) || dir=
  [ -n "$dir" ] || stop "$plist names no WorkingDirectory"
  echo "$dir"
}

step=${1:-}
[ $# -gt 0 ] && shift
case "$step" in
  status)
    live=$(live_root) || exit 2
    dir=$(agent_runner) || exit 2
    echo "time: $(TZ=America/New_York date '+%F %T %Z')"
    echo "agent: $(agent_line | tr '\t' ' ')"
    echo "runner: $(git -C "$dir" log --oneline -1)"
    echo "live root: $live"
    ;;
  root)
    live_root
    ;;
  pause)
    live=$(live_root) || exit 2
    if in_slot; then stop "inside the agent's slot, 10:45-11:30 ET"; fi
    if paused; then stop "the agent is not loaded"; fi
    pid=$(agent_line | awk '{print $1}')
    [ "$pid" = - ] || stop "the agent is running a cycle (PID $pid)"
    launchctl bootout "$agent" || stop "bootout failed"
    paused || stop "the agent is still loaded"
    echo "paused at $(TZ=America/New_York date '+%F %T %Z'); the live root is $live"
    ;;
  run)
    [ $# -gt 0 ] || stop "run needs a bls-stats command"
    live=$(live_root) || exit 2
    paused || stop "the agent is loaded: pause it first"
    [ "$(git -C "$repo" branch --show-current 2> /dev/null)" = main ] || stop "run the live steps from main"
    [ -z "$(git -C "$repo" status --porcelain -- packages uv.lock pyproject.toml)" ] ||
      stop "this checkout's code has uncommitted changes"
    echo "run: bls-stats $* at $(git -C "$repo" rev-parse --short HEAD), NFP_STORE_URI=$live" >&2
    export NFP_STORE_URI=$live
    exec "$repo/.venv/bin/bls-stats" "$@"
    ;;
  move)
    [ $# = 1 ] || stop "move needs one commit"
    live=$(live_root) || exit 2
    paused || stop "the agent is loaded: pause it first"
    target=$(git -C "$repo" rev-parse --verify --quiet "$1^{commit}") || stop "$1 is not a commit"
    [ -z "$(git -C "$runner" status --porcelain)" ] || stop "the runner's tree is not clean"
    from=$(git -C "$runner" rev-parse HEAD)
    git -C "$repo" diff --quiet "$from" "$target" -- uv.lock 'packages/*/pyproject.toml' ||
      stop "uv.lock or a package manifest changed since ${from:0:7}: the sync needs the network"
    git -C "$runner" checkout --quiet --detach "$target" || stop "checkout failed"
    (cd "$runner" && uv sync --frozen --offline --package bls-stats) || stop "uv sync failed at $target"
    got=$(env -i HOME="$HOME" PATH=/usr/bin:/bin "$runner/.venv/bin/python" -c 'from dotenv import load_dotenv; from bls_stats.core.config import base_dir, load_settings; load_dotenv(base_dir() / ".env"); print(load_settings().store_uri)')
    [ "$(trim "$got")" = "$live" ] || stop "in launchd's bare environment the runner resolves $got"
    echo "moved: the runner is at $(git -C "$runner" log --oneline -1), from ${from:0:7}; it resolves $live"
    ;;
  doctor)
    live_root > /dev/null || exit 2
    env -i HOME="$HOME" PATH=/usr/bin:/bin "$runner/.venv/bin/bls-stats" doctor
    ;;
  resume)
    live_root > /dev/null || exit 2
    paused || stop "the agent is already loaded"
    plutil -lint "$plist" > /dev/null || stop "$plist does not lint"
    dir=$(agent_runner) || exit 2
    head=$(git -C "$dir" rev-parse --short HEAD 2> /dev/null) || stop "$dir is not a git checkout"
    launchctl bootstrap "gui/$(id -u)" "$plist" || stop "bootstrap failed"
    [ -n "$(agent_line)" ] || stop "the agent is not listed"
    echo "resumed at $(TZ=America/New_York date '+%F %T %Z'); the runner is at $head"
    ;;
  *)
    stop "usage: promote_runner.sh status|root|pause|run ARGS...|move COMMIT|doctor|resume"
    ;;
esac
