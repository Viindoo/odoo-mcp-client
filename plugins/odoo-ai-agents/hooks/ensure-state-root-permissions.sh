#!/usr/bin/env bash
# ensure-state-root-permissions.sh - SessionStart self-apply of the narrow
# state-root Read/Edit permission rules into ~/.claude/settings.json
# so the planning pipeline (odoo-planner / intake Phase P)
# runs without a per-call approval prompt for its routine $ODOO_AI_HOME reads
# and writes.
#
# WHY a hook (not just docs): same rationale as ensure-browser-permissions.sh -
# a plugin cannot declare tool/path permissions in its manifest, so settings.json
# self-apply on SessionStart is the only durable, automatic path.
#
# Contract: idempotent, never blocks the session, always exits 0.
#   - Escape hatch: export ODOO_AI_NO_AUTO_PERMS=1 to disable (no-op) - the SAME
#     variable ensure-browser-permissions.sh honours, so one opt-out covers both.
#   - Delegates the actual work to
#     scripts/setup-steps/32-permissions-state-root.sh (the SSOT for the rule
#     list + idempotent, backed-up writes; it also honours the opt-out itself,
#     so this hook's own check is a defensive, redundant-by-design belt-and-
#     braces guard, not the only enforcement point). One `apply` run decides
#     and writes in a single python process; on a converged file it writes
#     nothing and the hook stays silent.
#   - A throwaway state root ($ODOO_AI_HOME under a system temp directory or under the
#     default root's scratch directory) is never granted rules, and the plugin's own
#     earlier rules for a root that is gone (or sits under a system temp directory) are
#     removed - the step script owns both decisions (see its EPHEMERAL STATE ROOTS note).
#   - The step also removes the Bash rules for scripts/lib/resolve_project_dir.sh (see its
#     NO BASH RULE FOR resolve_project_dir.sh note); a start that only removes rules is silent.
#     The new-session notice below is shown only when a rule was really added.
#   - Honours CLAUDE_SETTINGS (the step script reads it) for tests / non-default
#     homes - never hard-codes the path.
set -uo pipefail

# Opt-out: respect a user who turned auto-permissioning off.
if [ "${ODOO_AI_NO_AUTO_PERMS:-0}" = "1" ]; then
  exit 0
fi

_plugin_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." 2>/dev/null && pwd)"
_perms="${_plugin_root}/scripts/setup-steps/32-permissions-state-root.sh"

# Plugin not fully installed (step script absent) -> stay silent, do nothing.
[ -f "${_perms}" ] || exit 0

# Apply non-interactively: idempotent, writes (with one backup) only when a rule is
# missing or stale, and writes nothing in the steady state after the first apply.
_out="$(bash "${_perms}" apply </dev/null 2>&1)"
_rc=$?

if [ "${_rc}" -eq 0 ]; then
  # Already converged, pruned stale rules, or an ephemeral root that gets none: nothing to
  # announce.
  case "${_out}" in
    *"allow-listed in"*) ;;
    *) exit 0 ;;
  esac
  _msg="odoo-ai-agents: state-root planning permissions were added to Claude settings; start a new session for them to take effect."
else
  _msg="odoo-ai-agents: could not auto-allow state-root planning permissions (rc=${_rc}). Run /odoo-ai-agents:odoo-setup permissions. Detail: ${_out}"
fi

# Visible console nudge (stderr) + structured SessionStart context (stdout, jq only).
echo "i  ${_msg}" >&2
if command -v jq >/dev/null 2>&1; then
  jq -cn --arg ctx "${_msg}" \
    '{hookSpecificOutput: {hookEventName: "SessionStart", additionalContext: $ctx}}'
fi

exit 0
