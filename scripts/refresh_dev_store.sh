#!/bin/bash
# refresh_dev_store.sh [DEST]: clone the live root to DEST, copy-on-write (ADR 0001).
#
# The live root is the path NFP_STORE_URI names in the runner worktree's own .env, the one file
# that names it. DEST is absolute. Its default, data/dev-store in this checkout, is the store the
# repository-root .env names, and the script replaces it: it clones to a sibling, moves the old
# clone aside and renames the new one into place, so DEST never holds a half-made clone. Any other
# DEST, a rehearsal's or a rollback's clone, must not exist yet; in a worktree, whose data/ entries
# link to the main checkout's, name one. It refuses inside the agent's slot, 10:45-11:30
# America/New_York, and while the agent runs a cycle, and it ends by printing the clone's newest
# capture instant, so a stale clone shows. It checks the slot and the agent again after the copy,
# and discards the clone when either refuses. It trims trailing slashes from the live root and
# DEST, and resolves DEST's parent with pwd -P before it tests whether DEST is inside the live root.
# On macOS the clone is cp -c, APFS's copy-on-write; elsewhere, as on CI's Linux, where the tests
# also run, it is a plain cp -R, and inodes come from stat -c.
#
# The runner worktree and the agent's label come from NFP_RUNNER_DIR and NFP_AGENT_LABEL in this
# checkout's gitignored .env; it refuses when either is unset. Test seams: PROMOTE_RUNNER_DIR,
# PROMOTE_AGENT_LABEL and PYTHON (the interpreter that reads the clone's ledger).
set -u
repo=$(cd "$(dirname "$0")/.." && pwd -P)
stop() { echo "STOP: $*" >&2; exit 2; }
trim() {
  local path=$1
  while [ "${#path}" -gt 1 ] && [ "${path%/}" != "$path" ]; do path=${path%/}; done
  echo "$path"
}
# resolve DIR: DIR with its deepest existing ancestor resolved by pwd -P; fails on a . or ..
# segment below that ancestor.
resolve() {
  local path=$1 rest=
  while [ ! -d "$path" ]; do
    case ${path##*/} in . | ..) return 1 ;; esac
    rest=/${path##*/}$rest
    path=${path%/*}
    [ -n "$path" ] || path=/
  done
  echo "$(cd "$path" && pwd -P)$rest"
}
# inode PATH: PATH's inode number; clone SRC DEST: copy SRC to DEST, copy-on-write on macOS.
if [ "$(uname)" = Darwin ]; then
  inode() { stat -f %i "$1"; }
  clone() { cp -c -R "$1" "$2"; }
else
  inode() { stat -c %i "$1"; }
  clone() { cp -R "$1" "$2"; }
fi
local_key() { [ -f "$repo/.env" ] && sed -n "s/^$1=//p" "$repo/.env" | tail -1; }
runner=${PROMOTE_RUNNER_DIR:-$(local_key NFP_RUNNER_DIR)}
label=${PROMOTE_AGENT_LABEL:-$(local_key NFP_AGENT_LABEL)}
{ [ -n "$runner" ] && [ -n "$label" ]; } || stop "set NFP_RUNNER_DIR and NFP_AGENT_LABEL in $repo/.env"
python=${PYTHON:-$repo/.venv/bin/python}
default=$repo/data/dev-store

env_file=$runner/.env
if [ -L "$env_file" ] || [ ! -f "$env_file" ]; then stop "$env_file is not the runner's own .env"; fi
[ "$(grep -c '^NFP_STORE_URI=' "$env_file")" = 1 ] || stop "$env_file names no single NFP_STORE_URI"
live=$(trim "$(sed -n 's/^NFP_STORE_URI=//p' "$env_file")")
case "$live" in /*) ;; *) stop "the runner's NFP_STORE_URI is not an absolute path" ;; esac
if [ -L "$live" ] || [ ! -d "$live/ledger" ]; then stop "$live is not a store root"; fi
live_real=$(cd "$live" && pwd -P) || stop "cannot resolve $live"

# window: print why the agent's window refuses a read of the live root, or nothing.
window() {
  local now pid
  now=$(TZ=America/New_York date +%H%M)
  if [ "$now" -ge 1045 ] && [ "$now" -lt 1130 ]; then echo "inside the agent's slot, 10:45-11:30 ET"; return; fi
  pid=$(launchctl list | awk -v l="$label" '$3 == l {print $1}')
  case "$pid" in "" | -) ;; *) echo "the agent is running a cycle (PID $pid)" ;; esac
}
why=$(window)
[ -z "$why" ] || stop "$why"

dest=$(trim "${1:-$default}")
case "$dest" in /*) ;; *) stop "$dest is not an absolute path" ;; esac
case "${dest##*/}" in . | ..) stop "$dest is not a plain path" ;; esac
parent=$(resolve "$(dirname "$dest")") || stop "$dest is not a plain path"
case "${parent%/}/${dest##*/}/" in "$live_real"/*) stop "$dest is inside the live root" ;; esac
if [ -e "$dest" ] || [ -L "$dest" ]; then
  [ "$dest" = "$default" ] || stop "$dest exists"
  if [ -L "$dest" ] || [ ! -d "$dest/ledger" ]; then stop "$dest is not a dev store"; fi
  [ "$(inode "$dest")" != "$(inode "$live")" ] || stop "$dest is the live root"
fi
new=$dest.new.$$
old=$dest.old.$$
mkdir -p "$(dirname "$dest")" || stop "cannot make $(dirname "$dest")"
clone "$live" "$new" || stop "cp failed: remove the partial clone $new"
if [ -L "$new" ] || [ ! -d "$new/ledger" ]; then stop "$new is not a real directory"; fi
[ "$(inode "$new")" != "$(inode "$live")" ] || stop "$new shares the live root's inode"
why=$(window)
if [ -n "$why" ]; then
  rm -rf "$new"
  stop "$why"
fi
if [ -e "$dest" ]; then
  mv "$dest" "$old" || stop "cannot move $dest aside"
  mv "$new" "$dest" || stop "cannot rename $new: the previous clone is $old"
  rm -rf "$old"
else
  mv "$new" "$dest" || stop "cannot rename $new to $dest"
fi
"$python" - "$dest" << 'EOF' || stop "cannot read $dest's ledger"
import sys

from bls_stats.capture.layout import FILE_VINTAGE, location
from bls_stats.capture.ledger import read_table

vintages = read_table(location(sys.argv[1], FILE_VINTAGE))
print("newest capture:", None if vintages is None else vintages["first_observed_at"].max())
EOF
echo "dev store: $dest, $(du -sh "$dest" | cut -f1), cloned from $live"
