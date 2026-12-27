#!/usr/bin/env bash
# 02-python.sh - Build the plugin's own Python: one environment under the state root that the
# hooks, setup steps, scripts and MCP servers of every installed plugin version run on
# (scripts/lib/shared_python.sh says where it is and when it is usable).
#
# It runs before every other step, because those need a python3, and is itself plain shell.
#
# Subcommands:
#   describe               One-line description.
#   check                  Exit 0 when the environment runs on Python 3.12 or newer; 1 to build it.
#   apply                  Build it when `check` says so. The interpreter comes from the first that
#                          works: `uv` (which downloads one when the host has none new enough); a
#                          host python3 that is new enough; a `uv` installed for this build only,
#                          from the package index with the host's python3. Exit 1 with the ways out
#                          when none does. Installs nothing outside the state root except the
#                          interpreter uv downloads into its own directory.
#   apply --no-download    What the SessionStart hook runs: only with a `uv` and an interpreter
#                          that are already on the host.
#
# SEVERAL BUILDS AT ONCE. Each build works in a directory of its own and renames the finished
# environment into place, one build at a time (a lock on the state root, which ends with its
# holder). What stands there is therefore always complete, and one that works is never replaced:
# the first build wins and the others keep its environment. A build that was killed leaves only its
# own directory, removed by a build an hour later.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=../lib/shared_python.sh
source "$SCRIPT_DIR/../lib/shared_python.sh"

MIN_MINOR=12
STATE_ROOT="${SHARED_PYTHON_DIR%/python}"
# Written by hooks/ensure-python.sh when it told the user about this step.
HINT_MARKER="$STATE_ROOT/state/python-hint"

cmd_describe() {
    echo "Build the Python the plugin's own scripts and servers run on (one per machine, under the state root)"
}

# 0 when interpreter $1 runs, is new enough and has the parts of the standard library a trimmed or
# self-built Python can lack.
_runs() {
    "$1" -I -c "import sys
if sys.version_info < (3, $MIN_MINOR): sys.exit(1)
import fcntl, hashlib, json, ssl, tomllib, venv" </dev/null >/dev/null 2>&1
}

_current() { use_shared_python && _runs "$SHARED_PYTHON_DIR/bin/python3"; }

_find_uv() {
    command -v uv 2>/dev/null && return 0
    # where uv's own installer puts it, for a client started without the login shell's PATH
    [[ -x "${HOME:-}/.local/bin/uv" ]] && printf '%s\n' "$HOME/.local/bin/uv"
}

# $1 = uv, $2 = the directory to build. A seeded environment would fetch pip.
_with_uv() {
    ( unset UV_VENV_SEED; "$1" venv --quiet --python ">=3.$MIN_MINOR" "$2" ) && _runs "$2/bin/python3"
}

_with_host_python() {
    local minor candidate
    for minor in "" 20 19 18 17 16 15 14 13 12; do
        candidate="python3${minor:+.$minor}"
        command -v "$candidate" >/dev/null 2>&1 && _runs "$candidate" || continue
        "$candidate" -m venv --without-pip "$1" && _runs "$1/bin/python3" && return 0
        rm -rf "$1"
    done
    return 1
}

# $1 = the scratch directory of this build, $2 = the directory to build.
_with_fetched_uv() {
    command -v python3 >/dev/null 2>&1 || return 1
    python3 -m venv "$1/uv" \
        && "$1/uv/bin/python" -m pip install --quiet --disable-pip-version-check uv \
        && _with_uv "$1/uv/bin/uv" "$2"
}

# Finish the environment $1 and rename it into place, unless a working one got there first; $2 is
# the scratch directory of this build. It runs on the interpreter being published: no other is
# known to exist.
_publish() {
    "$1/bin/python3" -I - "$1" "$SHARED_PYTHON_DIR" "$2" "$MIN_MINOR" <<'PY'
import fcntl
import os
import subprocess
import sys

env, final, scratch, min_minor = sys.argv[1:]
bin_dir = os.path.join(env, "bin")
link = os.path.join(bin_dir, "python3")
# `bin` goes first on PATH, so it holds `python3` alone, linked to the interpreter itself.
target = link
while os.path.islink(target) and os.path.dirname(target) == bin_dir:
    target = os.path.join(bin_dir, os.readlink(target))
if target != link:
    os.unlink(link)
    if os.path.dirname(target) == bin_dir:
        os.rename(target, link)
    else:
        os.symlink(target, link)
for name in os.listdir(bin_dir):
    if name != "python3":
        os.unlink(os.path.join(bin_dir, name))
open(os.path.join(env, "ready"), "w").close()


def works(path):
    python3 = os.path.join(path, "bin", "python3")
    if not (os.path.isfile(os.path.join(path, "ready")) and os.access(python3, os.X_OK)):
        return False
    probe = "import sys; sys.exit(sys.version_info < (3, %s))" % min_minor
    return subprocess.call([python3, "-I", "-c", probe], stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0


lock = os.open(os.path.dirname(final), os.O_RDONLY)
fcntl.flock(lock, fcntl.LOCK_EX)
if not works(final):
    if os.path.lexists(final):
        os.rename(final, os.path.join(scratch, "replaced"))
    os.rename(env, final)
PY
}

cmd_check() { _current; }

cmd_apply() {
    local download=1 work uv
    [[ "${1:-}" == "--no-download" ]] && download=""
    if _current; then
        rm -f "$HINT_MARKER"
        echo "ok The plugin's Python is ready: $SHARED_PYTHON_DIR"
        return 0
    fi
    use_host_path
    mkdir -p "$STATE_ROOT"
    find "$STATE_ROOT" -maxdepth 1 -name '.python-build.*' -mmin +60 -exec rm -rf {} + 2>/dev/null || true
    work="$(mktemp -d "$STATE_ROOT/.python-build.XXXXXX")"
    BUILD_DIR="$work"
    trap 'rm -rf "$BUILD_DIR"' EXIT
    trap 'exit 130' INT TERM HUP
    cd "$work"   # so no uv or Python setting of the caller's project applies

    uv="$(_find_uv || true)"
    if [[ -z "$download" ]]; then
        [[ -n "$uv" ]] || return 1
        export UV_PYTHON_DOWNLOADS=never
    fi
    if [[ -n "$uv" ]] && _with_uv "$uv" "$work/env"; then
        :
    elif [[ -z "$download" ]]; then
        return 1
    elif rm -rf "$work/env"; _with_host_python "$work/env"; then
        :
    elif [[ -z "$uv" ]] && _with_fetched_uv "$work" "$work/env"; then
        :
    else
        echo "x No Python 3.$MIN_MINOR or newer could be prepared for the plugin (details above). Do ONE of these, then run this again:" >&2
        echo "    - install uv (https://docs.astral.sh/uv/), which fetches a Python by itself; or" >&2
        echo "    - install Python 3.$MIN_MINOR or newer with the system's package manager." >&2
        echo "  Until then the plugin keeps running on the host's python3." >&2
        return 1
    fi
    _publish "$work/env" "$work"
    _current || { echo "x The Python built at $SHARED_PYTHON_DIR does not run." >&2; return 1; }
    rm -f "$HINT_MARKER"
    echo "ok The plugin runs on $("$SHARED_PYTHON_DIR/bin/python3" -V) at $SHARED_PYTHON_DIR"
}

case "${1:-}" in
    describe) cmd_describe ;;
    check)    cmd_check ;;
    apply)    shift; cmd_apply "$@" ;;
    *) echo "Usage: $(basename "$0") {describe|check|apply}" >&2; exit 2 ;;
esac
