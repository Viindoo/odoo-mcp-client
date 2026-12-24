#!/usr/bin/env bash
# 34-auto-mode.sh - Teach Claude Code's auto-mode classifier what is routine on this machine,
# so development is not interrupted, while keeping a human gate on the protected branches.
#
# WHY a setup step: a plugin cannot ship `permissions` or `autoMode` (its manifest settings
# only accept `agent` and `subagentStatusLine`), and the classifier reads `autoMode.*` ONLY
# from the user's own settings file. The sanctioned path is a step that writes that file
# after the owner consents - the same path steps 30 and 32 take.
#
# What it writes (user settings, every entry tagged `odoo-ai-agents@<version>: ` with the version
# of the plugin that wrote it, so a later version prunes this plugin's entries and never touches
# yours):
#   autoMode.allow        what is routine development inside the trusted roots
#   autoMode.soft_deny    pushing straight to / deleting a protected branch, merging a PR
#                         without the user's confirmation
#   autoMode.environment  organization, fork owner, trusted roots (named here once; the allow
#                         entries refer to them), purpose, protected branches, and the rules
#                         revision of the approved wording
#   permissions.ask       `git push` rules naming each protected branch (always prompt)
# Each autoMode array keeps "$defaults" as its first element, so the built-in defaults stay.
# It NEVER writes hard_deny, permissions.allow or a bypass mode.
#
# This step is where the owner reviews the wording: `propose` prints every entry and `apply` records
# the rules revision with them. The SessionStart hook (hooks/ensure-auto-mode.sh) re-runs `apply`
# by itself only while the recorded revision equals this plugin version's.
#
# Several plugin versions can run on one machine and each converges the same file at its start.
# A version writes an array only when no entry of a NEWER version is in it (scripts/lib/
# auto_mode_facts.py `newer`), and prunes every entry of an older or unversioned tag first, so an
# older session never replaces what a newer one wrote. Releases from before the version tag only
# prune and write entries tagged `odoo-ai-agents: ` (no `@`): a versioned entry survives their
# start, and once the entries of such a release are gone they find no approval marker and write
# nothing.
#
# Every value is derived from the machine (scripts/lib/auto_mode_facts.py): trusted roots
# from the instance catalog's addons_path rows, organization and fork owner (a non-origin
# remote the user pushes to, never a fetch-only upstream) from the git remotes of those repositories, protected branches from the remote's default branch plus
# every `<major>.0` branch. Git is only read.
#
# Subcommands:
#   describe   One-line description.
#   check      Exit 0 when every entry is present and no stale tagged entry remains (also
#              under the opt-out, or when nothing can be derived); exit 1 otherwise.
#   propose    Print the derived facts and every entry apply would write; exit 1 when
#              nothing can be derived (names what is missing).
#   apply      Ask [Y/n] per group (non-interactive stdin counts as yes), prune this
#              plugin's tagged entries, then union the current set - every chosen group in
#              ONE write with at most one backup (auto_mode_facts.py `apply`, which derives
#              the machine facts once). Idempotent.
#
# CONFIG:
#   CLAUDE_SETTINGS     ${CLAUDE_SETTINGS:-$HOME/.claude/settings.json}
#   ODOO_AI_HOME        state root, ODOO_AI_INSTANCES: catalog override
#   ODOO_AI_NO_AUTO_PERMS=1   opt-out: nothing is written
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LIB="$SCRIPT_DIR/../lib/config_merge.py"
FACTS="$SCRIPT_DIR/../lib/auto_mode_facts.py"

CLAUDE_SETTINGS="${CLAUDE_SETTINGS:-$HOME/.claude/settings.json}"
# The interpreter the preflight below proves (scripts/lib/require_python.sh PROVEN_PYTHON3).
PROVEN_PYTHON3=python3

cmd_describe() {
    echo "Teach auto mode what is routine here (trusted roots, git, instances) and guard protected branches"
}

cmd_check() {
    [[ "${ODOO_AI_NO_AUTO_PERMS:-0}" == "1" ]] && return 0
    "$PROVEN_PYTHON3" "$FACTS" check "$CLAUDE_SETTINGS"
}

cmd_propose() {
    "$PROVEN_PYTHON3" "$FACTS" propose
}

cmd_apply() {
    if [[ "${ODOO_AI_NO_AUTO_PERMS:-0}" == "1" ]]; then
        echo "Skipped auto-mode setup (ODOO_AI_NO_AUTO_PERMS=1). Re-run: /odoo-ai-agents:odoo-setup auto-mode"
        return 0
    fi
    if [[ ! -f "$LIB" || ! -f "$FACTS" ]]; then
        echo "x helper library not found next to this step - install the plugin fully." >&2
        return 1
    fi
    # Refuses a non-JSON settings file before asking anything, prints the proposal, asks per
    # group on a terminal, then writes once.
    "$PROVEN_PYTHON3" "$FACTS" apply "$CLAUDE_SETTINGS"
}

# --- interpreter preflight (same shape as 30/32) -------------------------------------------
_REQ_PY="$SCRIPT_DIR/../lib/require_python.sh"
if [[ -r "$_REQ_PY" ]]; then
    # shellcheck source=/dev/null
    . "$_REQ_PY"
    case "${1:-}" in
        describe|-h|--help|"") ;;
        *) require_python3 "$(basename "$0") ${1:-}" json || exit 2 ;;
    esac
fi

case "${1:-}" in
    describe) cmd_describe ;;
    check)    cmd_check ;;
    propose)  cmd_propose ;;
    apply)    cmd_apply ;;
    *) echo "Usage: $(basename "$0") {describe|check|propose|apply}" >&2; exit 2 ;;
esac
