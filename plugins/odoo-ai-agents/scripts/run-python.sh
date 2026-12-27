#!/bin/sh
# run-python.sh - run one Python program of the plugin on the plugin's own Python (POSIX sh,
# bash 3.2). .mcp.json and gemini-extension.json start the MCP servers through it.
#
#   sh <plugin>/scripts/run-python.sh <program.py> [args...]
#
# The interpreter is the shared environment when it runs (scripts/lib/shared_python.sh), else the
# host's python3. A host python3 older than an MCP server needs is the server's own answer
# (PYTHON_TOO_OLD). The program REPLACES this process, with the arguments, the environment and the
# PATH the caller gave. stdout may be an MCP channel: nothing here writes to it.

if [ $# -eq 0 ]; then
    echo "usage: run-python.sh <program.py> [args...]" >&2
    exit 2
fi
_caller_path="${PATH:-}"
_python=python3
_lib="$(CDPATH='' cd -- "$(dirname -- "$0")/lib" 2>/dev/null && pwd)/shared_python.sh"
if [ -r "$_lib" ]; then
    # shellcheck source=lib/shared_python.sh
    . "$_lib"
    if prove_shared_python; then
        _python="$SHARED_PYTHON_DIR/bin/python3"
    else
        _python="$(host_python3)"
    fi
    PATH="$_caller_path"
fi
if ! command -v "$_python" >/dev/null 2>&1; then
    echo "odoo-ai-agents: there is no Python to run $1 on. Run /odoo-ai-agents:odoo-setup, which prepares one, then restart the session." >&2
    exit 127
fi
exec "$_python" "$@"
