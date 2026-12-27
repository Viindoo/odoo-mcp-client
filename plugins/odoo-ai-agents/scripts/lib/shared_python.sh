# shared_python.sh - SOURCED helper (POSIX sh, bash 3.2): the plugin's own Python.
#
# The hooks, setup steps and scripts run `python3`. Sourcing this file puts the shared environment
# first on PATH, so that `python3` is one interpreter of a known minimum version on every host;
# where there is no usable environment PATH is left as the host has it.
#
#   <state root>/python/bin/python3   the interpreter (<state root> = $ODOO_AI_HOME, else ~/.odoo-ai)
#   <state root>/python/ready         written when the build is complete; removed to retire it
#
# USABLE means both are there: `ready` a file, `python3` executable. The link of an interpreter
# that was uninstalled dangles, so it is not executable. The rule starts no process, because it
# runs in every hook. setup-steps/02-python.sh builds the environment, scripts/mcp/launch.sh starts
# the MCP servers on it, and every installed plugin version and runtime on the machine shares it.
#
# The environment holds the standard library only, and its `bin` holds `python3` only: no other
# command of the host is shadowed. Whatever runs for the USER - an Odoo server, an Odoo
# environment, a check that can use Pillow, lxml or docutils of the host - runs on the host's own
# python3: `host_python3`, or `use_host_path` in a subshell.
#
#   use_shared_python      put the environment first on PATH; 1 and the host's PATH when unusable
#   use_host_path          take the environment off PATH
#   host_python3           print the host's python3 (the bare name when there is none)
#   prove_shared_python    start it once: 0 when it runs; else retire it, leave PATH, return 1
#
# Tests: tests/test_shared_python.py.

SHARED_PYTHON_DIR="${ODOO_AI_HOME:-${HOME:-}/.odoo-ai}"
case "$SHARED_PYTHON_DIR" in /*) ;; *) SHARED_PYTHON_DIR="$PWD/$SHARED_PYTHON_DIR" ;; esac
SHARED_PYTHON_DIR="${SHARED_PYTHON_DIR%/}/python"

use_host_path() {
    _sp_path=":${PATH:-}:"
    case "$_sp_path" in *":$SHARED_PYTHON_DIR/bin:"*) ;; *) return 0 ;; esac
    while :; do
        case "$_sp_path" in
            *":$SHARED_PYTHON_DIR/bin:"*)
                _sp_head=${_sp_path%%":$SHARED_PYTHON_DIR/bin:"*}
                _sp_path=$_sp_head:${_sp_path#*":$SHARED_PYTHON_DIR/bin:"} ;;
            *) break ;;
        esac
    done
    _sp_path=${_sp_path#:}
    PATH=${_sp_path%:}
    export PATH
}

use_shared_python() {
    use_host_path
    [ -f "$SHARED_PYTHON_DIR/ready" ] && [ -x "$SHARED_PYTHON_DIR/bin/python3" ] || return 1
    PATH="$SHARED_PYTHON_DIR/bin${PATH:+:$PATH}"
    export PATH
}

host_python3() {
    ( use_host_path; command -v python3 2>/dev/null || echo python3 )
}

prove_shared_python() {
    use_shared_python || return 1
    # -E: the question is whether the environment runs, not what this session's PYTHON* say.
    "$SHARED_PYTHON_DIR/bin/python3" -E -c '' </dev/null >/dev/null 2>&1 && return 0
    rm -f "$SHARED_PYTHON_DIR/ready" 2>/dev/null
    use_host_path
    return 1
}

use_shared_python || :
