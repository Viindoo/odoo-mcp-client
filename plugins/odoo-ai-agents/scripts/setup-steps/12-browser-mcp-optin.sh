#!/usr/bin/env bash
# 12-browser-mcp-optin.sh - Wire the FIVE opt-in browser MCP families into Claude Code at USER
# scope, on demand, with this machine's state-root flags.
#
# Only ONE browser family is EAGER: the plugin's bundled .mcp.json starts the headless
# `chrome-devtools` through scripts/mcp/browser_mcp_launch.py, which resolves the state root at
# every launch. The other five - `chrome-devtools-headed`, `playwright`, `playwright-headed`,
# `pagecast`, `pagecast-headed` - are OPT-IN so a plain session never launches five browser npx
# processes it does not need. This step is that opt-in for the plugin-installed Claude path.
#
# Each family is registered as
#   claude mcp add --scope user <server> [-e KEY=VALUE] -- npx -y <pin> <flags> <state-root flags>
# with the spec scripts/lib/browser_mcp_servers.py resolves ON THIS MACHINE NOW (the state root
# from scripts/lib/paths.py): a user-scope entry carries resolved values only, never a plugin
# cache path. A family registered with any other command, args or env (an older pin, no
# state-root flag, a moved $ODOO_AI_HOME) is DRIFT: `check` reports it and `apply` removes and
# re-adds that entry (never merges - a merged args list keeps the stale flag); when the add fails,
# the removed entry is restored and the step fails. Restart Claude Code
# afterwards: MCP does not hot-reload. Tool PERMISSIONS need no change here - browser_prefixes.py
# allow-lists all six families from a static SSOT.
#
# OPT-OUT for a browser-free host: to also stop the eager chrome-devtools from loading, add it
# to `disabledMcpjsonServers` in Claude settings, e.g.
#   { "disabledMcpjsonServers": ["chrome-devtools"] }
# Do NOT run this step on such a host (it is opt-in and does nothing unless run).
#
# Subcommands (registry contract, shared by every setup step):
#   describe   Print a one-line human description of what this step does.
#   check      Exit 0 if there is nothing to do (Claude CLI absent, or all five opt-in families
#              registered at user scope exactly as specified); exit 1 if any is missing or
#              drifted.
#   apply      Register the missing families and re-register the drifted ones. Idempotent,
#              never sudo. Exit 1 when any family could not be wired.
#
# CONFIG / OVERRIDES (for tests / non-default installs):
#   CLAUDE_BIN          Claude CLI binary            ${CLAUDE_BIN:-claude}
#   CLAUDE_CONFIG_DIR   Claude's config dir; the user-scope registry is its .claude.json
#                       (default: ~/.claude.json)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=../lib/browser-mcp-servers.sh
. "$SCRIPT_DIR/../lib/browser-mcp-servers.sh"

CLAUDE_BIN="${CLAUDE_BIN:-claude}"

_have_claude() { command -v "$CLAUDE_BIN" >/dev/null 2>&1; }

# ---------------------------------------------------------------------------
# describe
# ---------------------------------------------------------------------------
cmd_describe() {
    echo "Wire the 5 opt-in browser MCP families (chrome-devtools-headed, playwright[-headed], pagecast[-headed]) into Claude at user scope with this machine's state-root flags; re-register drifted entries (chrome-devtools is eager via bundled .mcp.json)"
}

# ---------------------------------------------------------------------------
# check
# ---------------------------------------------------------------------------
cmd_check() {
    # No Claude CLI -> cannot (and need not) wire; nothing to do.
    _have_claude || return 0
    local plan
    plan="$(_browser_mcp_py claude-plan)" || return 1
    case $'\n'"$plan" in
        *$'\n'"drift "*) return 1 ;;
    esac
    return 0
}

# ---------------------------------------------------------------------------
# apply
# ---------------------------------------------------------------------------
# _claude_register <server> <previous entry JSON or empty> - (re-)register one family with the
# arguments in the caller's `add_args`; non-zero when it could not be wired.
_claude_register() {
    local s="$1" previous="$2"
    # Claude refuses to add a name that exists, so a drifted entry is removed first; its JSON is
    # kept so a failed add restores it instead of leaving the family unregistered.
    if [[ -n "$previous" ]]; then
        if ! "$CLAUDE_BIN" mcp remove --scope user "$s" >/dev/null; then
            echo "  x claude: could not remove drifted $s (user scope) - left as it was" >&2
            return 1
        fi
        echo "  claude: removed drifted $s (user scope)"
    fi
    # The server name goes BEFORE -e: --env takes several KEY=VALUE pairs and would read a
    # name that follows it as one more.
    if "$CLAUDE_BIN" mcp add --scope user "$s" "${add_args[@]}"; then
        echo "  claude: added $s (user scope) -> ${add_args[*]}"
        return 0
    fi
    echo "  x claude: could not add $s (user scope)" >&2
    if [[ -n "$previous" ]]; then
        if "$CLAUDE_BIN" mcp add-json --scope user "$s" "$previous" >/dev/null; then
            echo "  claude: restored the previous $s registration (still drifted)" >&2
        else
            echo "  x claude: could not restore the previous $s registration: $previous" >&2
        fi
    fi
    return 1
}

cmd_apply() {
    if ! _have_claude; then
        echo "  claude CLI not found on PATH - skipping Claude opt-in wiring."
        echo "  Install/expose the 'claude' CLI, then re-run this step to enable the visual/doc browser families."
        return 0
    fi
    echo "Wiring opt-in browser MCP families into Claude (user scope)..."
    local plan s="" line previous="" failed=0
    local -a add_args
    plan="$(_browser_mcp_py claude-plan)" || {
        echo "  x cannot resolve the launch spec for ${BROWSER_MCP_OPTIN_SERVERS[0]}" >&2
        return 1
    }
    # The plan is read on fd 3, so the claude CLI keeps this script's own stdin.
    while IFS= read -r line <&3; do
        case "$line" in
            "matched "*) echo "  claude: ${line#matched } already registered as specified - skip" ;;
            "drift "*) s="${line#drift }"; add_args=(); previous="" ;;
            "arg "*) add_args+=("${line#arg }") ;;
            "previous "*) previous="${line#previous }" ;;
            end) _claude_register "$s" "$previous" || failed=1 ;;
        esac
    done 3<<<"$plan"
    if [[ "$failed" -ne 0 ]]; then
        echo "x some opt-in browser MCP families were not wired (see above); re-run this step." >&2
        return 1
    fi
    echo "ok opt-in browser MCP families wired. Restart Claude Code - MCP does not hot-reload."
}

# ---------------------------------------------------------------------------
# dispatch
# ---------------------------------------------------------------------------
# --- interpreter preflight ------------------------------------------------------------------
# The launch spec and the drift comparison are computed in python. SSOT:
# scripts/lib/require_python.sh. `describe` and the usage arm are pure text.
_REQ_PY="$SCRIPT_DIR/../lib/require_python.sh"
if [[ -r "$_REQ_PY" ]]; then
    # shellcheck source=/dev/null
    . "$_REQ_PY"
    case "${1:-}" in
        describe|-h|--help|"") ;;
        *) require_python3 "$(basename "$0") ${1:-}" json || exit 2
           _BROWSER_MCP_PYTHON="$PROVEN_PYTHON3" ;;
    esac
fi

case "${1:-}" in
    describe) cmd_describe ;;
    check)    cmd_check ;;
    apply)    cmd_apply ;;
    *) echo "Usage: $(basename "$0") {describe|check|apply}" >&2; exit 2 ;;
esac
