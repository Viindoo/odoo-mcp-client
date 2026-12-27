#!/usr/bin/env bash
# ensure-auto-mode.sh - SessionStart keeper of the auto-mode entries written by
# scripts/setup-steps/34-auto-mode.sh in the user's settings file.
#
# WHY a hook: a plugin cannot ship `autoMode` or `permissions`, and the version tag and the
# machine facts in the entries change between sessions. After the owner approved the step once,
# this hook converges the settings to the installed version's entries (the step prunes its own
# tagged entries and writes the current set, never touching the user's own) and says so in one
# line - but only while the rule wording is the one the owner approved. The approved wording is
# the rules revision recorded in the entries; a plugin version with another revision (or entries
# without one) writes nothing here and points the owner at the setup step, which shows the
# changed entries and records the new approval.
#
# Contract: idempotent, never blocks the session, always exits 0.
#   - ODOO_AI_NO_AUTO_PERMS=1 (the opt-out the sibling ensure hooks honour) -> do nothing.
#   - Step script absent (partial install) -> silent.
#   - The settings carry NO tagged autoMode.environment entry (the owner never approved the
#     step on this machine) -> write nothing; one advice line to run
#     /odoo-ai-agents:odoo-setup auto-mode.
#   - Approved and current -> silent.
#   - Drifted in version tag or machine facts only (same rules revision) -> `apply`
#     non-interactively, then one line naming the update.
#   - Drifted and the rules revision differs from the approved one -> write nothing; one advice
#     line to run /odoo-ai-agents:odoo-setup auto-mode.
#   - A settings file that is not valid JSON is never written (it reads as not approved).
#   - CLAUDE_SETTINGS, ODOO_AI_HOME and ODOO_AI_INSTANCES are honoured.
#   - Every decision above and the write are one python process
#     (scripts/lib/auto_mode_facts.py `converge`, the same write as the step's `apply`): the
#     machine facts are derived once and the settings file is written at most once.
set -uo pipefail
# shellcheck source=../scripts/lib/shared_python.sh
. "${BASH_SOURCE[0]%/*}/../scripts/lib/shared_python.sh" 2>/dev/null || true

if [ "${ODOO_AI_NO_AUTO_PERMS:-0}" = "1" ]; then
  exit 0
fi

_plugin_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." 2>/dev/null && pwd)"
_step="${_plugin_root}/scripts/setup-steps/34-auto-mode.sh"
_facts="${_plugin_root}/scripts/lib/auto_mode_facts.py"
_settings="${CLAUDE_SETTINGS:-${HOME}/.claude/settings.json}"

if [ ! -f "${_step}" ] || [ ! -f "${_facts}" ]; then
  exit 0
fi

_emit() {
  echo "i  $1" >&2
  if command -v jq >/dev/null 2>&1; then
    jq -cn --arg ctx "$1" \
      '{hookSpecificOutput: {hookEventName: "SessionStart", additionalContext: $ctx}}'
  fi
}

_out="$(python3 "${_facts}" converge "${_settings}" </dev/null 2>&1)"
_rc=$?
# The outcome is the last line (a write prints its backup line before it).
_nl='
'
if [ "${_rc}" -eq 0 ]; then
  case "${_out##*${_nl}}" in
    current) exit 0 ;;
    unapproved)
      _emit "odoo-ai-agents: auto mode is not configured for this machine yet - run /odoo-ai-agents:odoo-setup auto-mode once to review and approve the entries (routine development stays unblocked, protected branches keep a human gate)."
      exit 0 ;;
    wording)
      _emit "odoo-ai-agents: this plugin version changed the wording of the auto-mode rules; nothing was written - run /odoo-ai-agents:odoo-setup auto-mode to review the changed entries."
      exit 0 ;;
    updated)
      _emit "odoo-ai-agents: the auto-mode entries in Claude settings were updated to this plugin version; start a new session for them to take effect."
      exit 0 ;;
  esac
fi
_emit "odoo-ai-agents: could not update the auto-mode entries (rc=${_rc}); run /odoo-ai-agents:odoo-setup auto-mode. Detail: ${_out}"
exit 0
