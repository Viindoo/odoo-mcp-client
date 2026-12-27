#!/usr/bin/env bash
# check-setup-deps.sh - SessionStart readiness probe for odoo-ai-agents visual stack.
# Never installs, never blocks the session; writes nothing except to retire the plugin's own Python
# when that no longer starts (scripts/lib/shared_python.sh).
# Prints a one-block hint (<=4 lines) when deps are missing; stays silent when all is well.
# Its SessionStart context is the orchestration digest, the configured response language when set,
# and, on an unattended session, one sentence saying so and where the gates are described.
# Always exits 0.
set -uo pipefail
# shellcheck source=../scripts/lib/shared_python.sh
. "${BASH_SOURCE[0]%/*}/../scripts/lib/shared_python.sh" 2>/dev/null || true

missing=()

# (a) node >= 20
if command -v node >/dev/null 2>&1; then
  _node_major=$(node --version 2>/dev/null | sed 's/^v//' | cut -d. -f1 || echo 0)
  if [ "${_node_major:-0}" -lt 20 ] 2>/dev/null; then
    missing+=("node>=20 (found v${_node_major})")
  fi
else
  missing+=("node>=20 (not in PATH)")
fi

# (b) the Playwright Chromium pagecast launches, revision-exact. Setup step 20 records the
# `Install location:` paths it verified for the pinned playwright; this re-checks that record (no
# npx - too slow here): missing, written for another pinned version, or a location that lost its
# INSTALLATION_COMPLETE marker all mean setup must run again. Another revision's chromium-*
# directory never counts. Silent when the check itself cannot run (no python3, an error).
_plugin_lib="$(cd "$(dirname "${BASH_SOURCE[0]}")/../scripts/lib" 2>/dev/null && pwd)"
# The interpreter of every python read below: `sys.executable` of the `python3` on PATH, so a
# version-manager shim (about forty processes per call) runs once, not once per read. Empty when
# there is no python3; the reads are then skipped. When the plugin's own Python is the one that no
# longer starts, the host's python3 takes its place here and in every later hook.
_py=""
if command -v python3 >/dev/null 2>&1; then
  _py="$(python3 -c 'import sys; print(sys.executable)' 2>/dev/null)"
  if [ -z "${_py}" ] && use_shared_python 2>/dev/null && ! prove_shared_python; then
    missing+=("the plugin's own Python (it no longer starts)")
    _py="$(python3 -c 'import sys; print(sys.executable)' 2>/dev/null)"
  fi
  [ -n "${_py}" ] && [ -x "${_py}" ] || _py=python3
fi
if [ -n "${_py}" ] && [ -f "${_plugin_lib}/browser_mcp_servers.py" ]; then
  _pw_reason="$("${_py}" "${_plugin_lib}/browser_mcp_servers.py" chromium-record check 2>/dev/null)"
  case "${_pw_reason}" in
    missing|outdated|incomplete)
      missing+=("playwright-browsers (${_pw_reason} - run /odoo-ai-agents:odoo-setup browser)") ;;
  esac
fi

# (c) ffmpeg in PATH
command -v ffmpeg >/dev/null 2>&1 || missing+=("ffmpeg (not in PATH)")

# (d) chrome-devtools MCP wired in at least one CLI config.
# Claude Code itself is already wired by virtue of this plugin bundling its own
# .mcp.json (the eager chrome-devtools loads when the plugin is installed) - so a
# running Claude Code session that executes this hook is by definition wired.
# We do NOT check ~/.claude.json: step 10 intentionally never writes there to
# avoid duplicate-skip notes. We only check cross-runtime CLIs (Codex / Gemini)
# where step 10 writes the registry.
_browser_mcp_wired=true  # Claude is always wired via bundled .mcp.json
_codex_cfg="${CODEX_CONFIG:-${HOME}/.codex/config.toml}"
_gemini_cfg="${GEMINI_SETTINGS:-${HOME}/.gemini/settings.json}"
if [ -f "${_codex_cfg}" ] && ! grep -q "chrome-devtools" "${_codex_cfg}" 2>/dev/null; then
  _browser_mcp_wired=false
fi
if [ -f "${_gemini_cfg}" ] && ! grep -q "chrome-devtools" "${_gemini_cfg}" 2>/dev/null; then
  _browser_mcp_wired=false
fi

${_browser_mcp_wired} || missing+=("chrome-devtools MCP (not wired in Codex/Gemini - run setup)")

# (e) browser MCP registrations whose launch differs from what setup writes today (an older pin,
# no state-root flag, a moved state root). Read-only: scripts/lib/browser_mcp_servers.py drift
# prints "<runtime> <server>" per drifted registration and "<runtime> ?" for a config it could
# not read (drift unknown there, never "none").
_drifted=()
_unread=()
if [ -n "${_py}" ] && [ -f "${_plugin_lib}/browser_mcp_servers.py" ]; then
  while read -r _rt _srv; do
    [ -n "${_rt}" ] && [ -n "${_srv}" ] || continue
    if [ "${_srv}" = "?" ]; then _unread+=("${_rt}"); else _drifted+=("${_rt}:${_srv}"); fi
  done < <("${_py}" "${_plugin_lib}/browser_mcp_servers.py" drift 2>/dev/null || true)
fi
_join() { local out="" item; for item in "$@"; do out="${out:+${out}, }${item}"; done; printf '%s' "${out}"; }
if [ "${#_drifted[@]}" -gt 0 ]; then
  echo "i  browser MCP flags outdated ($(_join "${_drifted[@]}")) - run /odoo-ai-agents:odoo-setup browser, then restart the session." >&2
fi
if [ "${#_unread[@]}" -gt 0 ]; then
  echo "i  browser MCP flags not checked ($(_join "${_unread[@]}") config unreadable) - if captures are refused, run /odoo-ai-agents:odoo-setup browser, then restart the session." >&2
fi

# (e2) Claude Code's temp directory is the system one and that is memory-backed: setup step
# 36-claude-tmpdir can move it into the state root. Said only when the step has something to
# propose (nothing set by the user, no opt-out) AND the filesystem is memory-backed, so a user
# whose temp directory is on disk is never nagged. Local reads only (settings file, mount table).
if [ -n "${_py}" ] && [ -f "${_plugin_lib}/claude_tmp.py" ]; then
  # shellcheck source=../scripts/lib/run_bounded.sh
  . "${_plugin_lib}/run_bounded.sh" 2>/dev/null || run_bounded() { shift; "$@"; }
  _tmp_facts="$(run_bounded 3 "${_py}" "${_plugin_lib}/claude_tmp.py" measure 2>/dev/null || true)"
  if [ "$(sed -n 's/^ACTION=//p' <<<"${_tmp_facts}")" = "propose" ] \
     && [ "$(sed -n 's/^CURRENT_TEMP_MEMORY_BACKED=//p' <<<"${_tmp_facts}")" = "yes" ]; then
    echo "i  Claude Code's temp directory is memory-backed and never emptied - run" \
      "/odoo-ai-agents:odoo-setup tmp to move it to disk, then restart the session." >&2
  fi
fi

# (f) the one-line result of the upgrade pass the odoo-media server ran when the plugin version
# changed (it moved earlier values into the plugin configuration): shown once, then removed.
_state_home="${ODOO_AI_HOME:-${HOME}/.odoo-ai}"
_upgrade_notice="${_state_home%/}/state/upgrade-notice.txt"
if [ -f "${_upgrade_notice}" ]; then
  echo "i  $(head -c 1000 "${_upgrade_notice}")" >&2
  rm -f -- "${_upgrade_notice}"
fi

# Emit the human dep hint on STDERR (visible console nudge; does not collide with the
# JSON we put on stdout for SessionStart context injection).
if [ "${#missing[@]}" -gt 0 ]; then
  _list=$(IFS=", "; echo "${missing[*]}")
  echo "i  Odoo visual stack incomplete: ${_list}." >&2
  echo "   Run /odoo-ai-agents:odoo-setup to complete the installation." >&2
fi

# SessionStart context injection: always surface the orchestration digest so the
# planning/main agent knows up front which skills spawn subagents (never forbids a
# legitimate spawn) and how to pick the `model` of every agent it launches. Small payload, plugin-local,
# no machine-specific data. SSOT: docs/reference/orchestration-digest.txt (generated).
_plugin_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." 2>/dev/null && pwd)"
_digest_file="${_plugin_root}/docs/reference/orchestration-digest.txt"
_ctx=""
if [ -f "${_digest_file}" ]; then
  _ctx="$(cat "${_digest_file}")"
  # The digest names files as ${CLAUDE_PLUGIN_ROOT}/...; the hook knows the real root, so resolve
  # it here and the main agent receives paths it can open directly.
  _ctx="${_ctx//\$\{CLAUDE_PLUGIN_ROOT\}/${_plugin_root}}"
fi

# One line naming the response language the user configured in Claude Code (settings key
# `language`, which hooks are not given): written documents fall back to it when the user's own
# messages do not reveal a language. Added on every SessionStart source; nothing when unset.
_project_dir="${CLAUDE_PROJECT_DIR:-}"
if [ -z "${_project_dir}" ] && [ ! -t 0 ] && command -v jq >/dev/null 2>&1; then
  # bounded read: a caller that leaves stdin open must not stall the session
  # shellcheck source=../scripts/lib/run_bounded.sh
  . "${_plugin_lib}/run_bounded.sh" 2>/dev/null || run_bounded() { shift; "$@"; }
  _project_dir="$(run_bounded 2 cat 2>/dev/null | jq -r '.cwd // empty' 2>/dev/null || true)"
fi
if [ -n "${_py}" ] && [ -f "${_plugin_lib}/response_language.py" ]; then
  _lang="$("${_py}" "${_plugin_lib}/response_language.py" "${_project_dir:-$PWD}" 2>/dev/null | head -n 1 || true)"
  if [ -n "${_lang}" ]; then
    _ctx="${_ctx:+${_ctx}$'\n'}Configured response language: ${_lang}."
  fi
fi

# One sentence when the harness says no human is present (hooks/teammate-wait.sh `_tw_unattended`,
# the one place that decides it): a gate there cannot wait for an answer. Nothing on an attended
# session. Added on every SessionStart source.
_hook_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" 2>/dev/null && pwd)"
if [ -r "${_hook_dir}/teammate-wait.sh" ]; then
  # shellcheck source=teammate-wait.sh
  . "${_hook_dir}/teammate-wait.sh" 2>/dev/null || true
  if declare -F _tw_unattended >/dev/null 2>&1 && _tw_unattended; then
    _ctx="${_ctx:+${_ctx}$'\n'}This session runs unattended: no human can answer a question. Gates follow ${_plugin_root}/snippets/planning-gate-contract.md section Unattended runs."
  fi
fi

if [ -n "${_ctx}" ]; then
  if command -v jq >/dev/null 2>&1; then
    jq -cn --arg ctx "${_ctx}" \
      '{hookSpecificOutput: {hookEventName: "SessionStart", additionalContext: $ctx}}'
  else
    # Fallback when jq is unavailable: emit as a plain console hint (no structured inject).
    printf '%s\n' "${_ctx}" >&2
  fi
fi

exit 0
