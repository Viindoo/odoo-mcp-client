#!/usr/bin/env bash
# browser-mcp-servers.sh - shell API over scripts/lib/browser_mcp_servers.py, the SSOT for the
# six browser MCP families' pins, flags and state-root flags. SOURCED (not executed) by the setup
# steps 10-browser-mcp.sh (Codex/Gemini), 12-browser-mcp-optin.sh (Claude user scope) and
# 20-browser-deps.sh (package + Chromium pre-install). Every value comes from the python SSOT;
# nothing is pinned here.
#
# Sourcing needs no interpreter: when python3 cannot run, the values below are empty and the
# caller's own require_python3 preflight reports it before any of them is used.
#
#   BROWSER_MCP_{CHROME,PLAYWRIGHT,PAGECAST}_PIN   exact package pins (env-overridable)
#   BROWSER_MCP_BROWSER_PLAYWRIGHT_VERSION         the playwright whose Chromium pagecast launches
#   BROWSER_MCP_EAGER_SERVER                       the family bundled in .mcp.json
#   BROWSER_MCP_ALL_SERVERS / BROWSER_MCP_OPTIN_SERVERS   family arrays
#   browser_mcp_npx_args <server>   pin + base flags, one per line (no state-root flags)
#   browser_mcp_spec <server>       JSON {"command","args","env"} with resolved state-root flags

# shellcheck source=shared_python.sh
. "$(dirname "${BASH_SOURCE[0]}")/shared_python.sh" 2>/dev/null || true
_BROWSER_MCP_PY="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/browser_mcp_servers.py"
# The interpreter of the calls below; a step that has preflighted one assigns it after sourcing.
_BROWSER_MCP_PYTHON=python3

# The pin overrides are passed through explicitly so an unexported shell assignment still wins.
_browser_mcp_py() {
    BROWSER_MCP_CHROME_PIN="${BROWSER_MCP_CHROME_PIN:-}" \
    BROWSER_MCP_PLAYWRIGHT_PIN="${BROWSER_MCP_PLAYWRIGHT_PIN:-}" \
    BROWSER_MCP_PAGECAST_PIN="${BROWSER_MCP_PAGECAST_PIN:-}" \
    PLAYWRIGHT_PIN="${PLAYWRIGHT_PIN:-}" \
        "$_BROWSER_MCP_PYTHON" "$_BROWSER_MCP_PY" "$@"
}

browser_mcp_npx_args() { _browser_mcp_py npx-args "$1"; }
browser_mcp_spec() { _browser_mcp_py spec "$1"; }

# Every value in ONE interpreter start.
_browser_mcp_facts="$(_browser_mcp_py shell-facts 2>/dev/null || true)"
BROWSER_MCP_CHROME_PIN=""
BROWSER_MCP_PLAYWRIGHT_PIN=""
BROWSER_MCP_PAGECAST_PIN=""
BROWSER_MCP_BROWSER_PLAYWRIGHT_VERSION=""
BROWSER_MCP_EAGER_SERVER=""
BROWSER_MCP_ALL_SERVERS=()
BROWSER_MCP_OPTIN_SERVERS=()
while IFS=' ' read -r _browser_mcp_key _browser_mcp_value; do
    case "$_browser_mcp_key" in
        chrome-pin) BROWSER_MCP_CHROME_PIN="$_browser_mcp_value" ;;
        playwright-pin) BROWSER_MCP_PLAYWRIGHT_PIN="$_browser_mcp_value" ;;
        pagecast-pin) BROWSER_MCP_PAGECAST_PIN="$_browser_mcp_value" ;;
        browser-playwright-version) BROWSER_MCP_BROWSER_PLAYWRIGHT_VERSION="$_browser_mcp_value" ;;
        eager) BROWSER_MCP_EAGER_SERVER="$_browser_mcp_value" ;;
        all) BROWSER_MCP_ALL_SERVERS+=("$_browser_mcp_value") ;;
        optin) BROWSER_MCP_OPTIN_SERVERS+=("$_browser_mcp_value") ;;
    esac
done <<<"$_browser_mcp_facts"
unset _browser_mcp_facts _browser_mcp_key _browser_mcp_value
