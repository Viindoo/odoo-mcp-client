#!/usr/bin/env bash
# 32-permissions-state-root.sh - Auto-allow the narrow set of Read/Edit rules the
# planning + intake pipeline needs to read and write under the machine-global
# state root ($ODOO_AI_HOME) without a per-call approval prompt, and the routine
# tools of the plugin's local servers.
#
# WHY this is a SIBLING of 30-permissions.sh, not folded into it: 30 owns the
# browser-MCP tool-permission surface (its docstring, cmd_describe, and the V-19
# three-way sync with browser_prefixes.py / browser-mcp-servers.sh are all
# browser-specific). This step owns a DIFFERENT, narrower surface - state-root
# Read/Edit rules and the local-server tool rules - so it gets its own numbered script per the repo's
# "one capability, one step script" convention (see commands/odoo-setup.md).
#
# WHY NO `Write(<path>)` RULE (do NOT re-add one): Claude Code's file-permission
# check matches PATH rules on `Edit(path)` ONLY - an `Edit(path)` rule already
# covers EVERY file-editing tool, Write included. A `Write(<path>)` rule matches
# nothing, and the CLI emits a startup warning for it on every session:
#   "Permission allow rule (.claude/settings.json): Write(<path>) is not matched
#    by file permission checks - only Edit(path) rules are."
# Because this step's `apply` is re-run by hooks/ensure-state-root-permissions.sh
# on every SessionStart, a `Write(...)` entry in the rule list would make the
# warning SELF-HEALING against the user: deleting it by hand counts as a missing
# rule, the hook re-adds it, and the warning returns next launch. Tool-name rules
# (`Read(...)`, `mcp__...`) are unaffected - this constraint is specific to the
# path-matching file-permission layer.
#
# Root cause this fixes: `odoo-planner` / intake Phase P all
# read and write under $ODOO_AI_HOME on every planning/run-DAG turn. Without
# this permission pre-grant, a fresh install prompts for the SAME handful of
# Read/Edit calls on every session - not a Plan-Mode problem (see
# snippets/planning-gate-contract.md § One Plan-Mode gate per request for that fix), a
# permissions-onboarding problem. This step is the out-of-the-box experience for
# a fresh install; it does not (and cannot) change Plan Mode's own inheritance
# behavior.
#
# HARD SAFETY CONTRACT (enforced by tests/test_state_root_permissions.py -
# do NOT loosen without updating that test):
#   - Writes ONLY to permissions.allow[] - NEVER permissions.deny[]/ask[], and
#     NEVER additionalDirectories (that would widen READ scope across every
#     project's state tree for every session; Read(//$ODOO_AI_HOME/**) below
#     already achieves the needed effect with a narrower blast radius).
#   - The Edit rule covers ONLY `projects/**` under the state root - that
#     ONE surface is sufficient: the plan (SHARE, `<repo-key>/plans/`) AND the
#     per-worktree worklog (ISOLATE, `<repo-key>/worktrees/<wt-key>/worklog/`)
#     both resolve NESTED under `projects/**` (see
#     snippets/state-root-resolution.md) - there is no separate top-level
#     `worklog/` directory to grant, so no separate rule is added for one. It
#     EXCLUDES `bin/`, `venvs/`, `node_tools/`, `setup-scripts/`, `runtime/`, and
#     `instances.toml`. A sitecustomize.py under venvs/ or an edited
#     setup-scripts/*.sh is deferred code execution, not scratch data -
#     granting blanket Edit(//$ODOO_AI_HOME/**) would auto-approve that too.
#   - Never writes the Odoo Semantic rule (`mcp__plugin_odoo-semantic-mcp_odoo-semantic`, or `mcp__odoo-semantic` for a hand-registered server) - that permission's owner is
#     plugins/odoo-semantic-mcp/commands/connect.md step 5; `check` below only
#     REPORTS its absence and points there.
#
# NO BASH RULE FOR resolve_project_dir.sh (do NOT re-add one): an agent resolves the project
# directory through the odoo-local MCP tool `project_dir`; the scripts and hooks that run
# scripts/lib/resolve_project_dir.sh themselves need no permission rule. A rule nobody uses is
# clutter in the user's settings file, so `apply` writes none, for any plugin directory, and
# removes the ones that exist:
#   - every allow entry of the shape `Bash(bash <dir>/scripts/lib/resolve_project_dir.sh <arg>)`
#     or `Bash(bash <dir>/scripts/lib/resolve_project_dir.sh <arg> *)`, <arg> being `share` or
#     `isolate`, where <dir> is this plugin's own directory or - when that directory's last
#     segment is a MAJOR.MINOR.PATCH version - any MAJOR.MINOR.PATCH directory beside it,
#     whether or not that directory still exists (scripts/lib/state_root_permissions.py
#     `retired_rules`);
#   - nothing else: another plugin's rule, a rule for another script and a rule of any other
#     shape for this script (a prefix wildcard, a wildcard in the version position, another
#     argument) are the user's. A `--plugin-dir` checkout has no version segment, so it removes
#     only the entries naming its own directory.
# A session of an earlier plugin release writes these entries at its own start, for every
# version directory including this one's; the next start of this version removes them again, in
# one write.
#
# SUBSUMPTION - do NOT add a rule the user already has (do NOT let this
# regress into over-eager clutter): on a machine whose `permissions.allow[]`
# already contains a blanket like `Read` or `Edit`, the Read/Edit rules of this
# step are redundant the moment they are written. `apply` (below) checks EVERY
# rule against `config_merge.py json-rule-covered` (the Read/Edit rules) or
# `plugin_mcp_servers.py rule-covered` (the tool rules) before writing it, and
# adds NOTHING when an existing permission already grants it.
#   The two ways to be wrong here are NOT symmetric, and the bias is
#   deliberately conservative in only ONE direction: wrongly concluding
#   "already covered" silently withholds a needed permission (a missed
#   prompt with no error - BREAKS FUNCTION); wrongly concluding "not
#   covered" only writes one harmless redundant rule (visible, self-
#   correcting clutter, the LESSER failure). So
#   `json-rule-covered` recognizes coverage ONLY for a small, explicitly
#   enumerated set of forms it can prove from Claude Code's own documented
#   semantics (https://code.claude.com/docs/en/permissions) - see that
#   subcommand's docstring in config_merge.py for the exact list and the
#   citation for each. Anything else, however blanket-looking, is treated as
#   NOT covering and the rule is still added.
#     One documented form was deliberately EXCLUDED despite looking like an
#     obvious blanket: a bare relative `Read(**)` / `Edit(**)` (no `//` or
#     `~/` anchor). Per the docs, "To allow all file access, use only the
#     tool name without parentheses: `Read`, `Edit`, or `Write`" - a
#     parenthesized `(**)` pattern is a gitignore-style path glob anchored at
#     the SESSION's actual working directory at match time, not a filesystem-
#     root blanket, so it cannot be proven ahead of time to contain an
#     absolute target like `$ODOO_AI_HOME` (which is not generally nested
#     under whatever directory a session happens to start in). Treating it as
#     coverage would risk silently withholding the permission on a session
#     started elsewhere - the worse failure mode above. See
#     `test_relative_double_star_is_not_treated_as_coverage_still_added`.
#   Removal (above) and subsumption (this section) compose independently:
#   `apply` always removes the Bash rules for resolve_project_dir.sh and the
#   stale state-root pairs first, REGARDLESS of whether the current rules then
#   turn out to be covered and get skipped.
#
# EPHEMERAL STATE ROOTS - a throwaway root never gets rules, and old debris goes
# (decided by scripts/lib/state_root_permissions.py, the SSOT for both questions):
#   - A session whose $ODOO_AI_HOME is ephemeral - under a system temp directory, or
#     under the scratch directory of the default state root ($HOME/.odoo-ai/scratch) -
#     gets NO Read/Edit state-root rule: a pair per test or scratch run would pile up in
#     the user's settings file, each pointing at a root that later vanishes.
#   - `apply` also removes the plugin's OWN Read/Edit state-root pairs whose root
#     directory is gone, or lies under a system temp directory even if it still exists.
#     Only the exact pair shapes written here are recognised, an Edit(//<root>/projects/**)
#     rule being the signature; a user's own rule, and the session's own root, stay.
#   - ODOO_AI_TEMP_DIRS (an os.pathsep list) replaces the built-in system temp list; it
#     exists so tests can place a throwaway root outside the real temp directories.
#   - ODOO_AI_NO_AUTO_PERMS=1 disables all of it (nothing is written or pruned).
#
# LOCAL-SERVER TOOL RULES - besides the Read and Edit rules above, `apply` writes an exact allow
# rule `mcp__plugin_<plugin>_<server>__<tool>` for every tool the plugin's `odoo-local` and
# `odoo-media` servers register (listed by `scripts/lib/plugin_mcp_servers.py routine`, which reads
# the registrations, so a new tool is covered with no edit here), except `lease_gc`,
# `youtube_upload`, `youtube_set_privacy` and `youtube_delete`, which stay a human decision. An allow
# rule is evaluated before the auto-mode permission classifier, so a run that leases, builds, waits
# on, serves, exposes, parks or releases its own instance is never refused. Lease ownership stays
# enforced by hooks/block-unowned-lease-mutation.sh. They are written and checked for every state
# root, an ephemeral one included, are skipped when an existing allow entry already grants them
# (the exact name, or the server rule bare or with `__*`), and the removals above never touch them.
#
# ONE PROCESS, ONE WRITE: `check` and `apply` run in a single python process
# (scripts/lib/state_root_permissions.py `check` / `apply`) that reads the settings file once,
# decides every rule, removal and skip above, and - for `apply` - writes the file at most once,
# with at most one backup; it takes the settings lock only to write, deciding again under it.
# The SessionStart hook pays one interpreter start, whatever the number of local-server tools.
#
# Subcommands:
#   describe   One-line description.
#   check      Exit 0 if every rule is either already present OR already
#              covered by an existing broader permission (config_merge.py
#              json-rule-covered), AND no stale state-root pair and no Bash
#              rule for resolve_project_dir.sh remains; exit 1 otherwise - the
#              same decision `apply` acts on, so a rule `apply` legitimately
#              skips as covered never makes `check` report the setup as
#              incomplete (that mismatch would loop the SessionStart hook).
#              Also reports (non-blocking) whether the Odoo Semantic rule is
#              present, pointing at its real owner.
#   apply      Ask [Y/n] (honors ODOO_AI_NO_AUTO_PERMS=1 opt-out); removes the
#              stale state-root pairs and the Bash rules for
#              resolve_project_dir.sh; adds every rule (the Read/Edit rules,
#              the local-server tool rules) that
#              no existing permission already grants; prints what was
#              removed/added/skipped, instructs one restart when a rule was
#              added, and self-verifies.
#
# CONFIG PATH:
#   CLAUDE_SETTINGS  permissions file  ${CLAUDE_SETTINGS:-$HOME/.claude/settings.json}
#
# HARD RULES:
#   - Writes to ~/.claude/settings.json (permissions) - NOT ~/.claude.json
#     (the MCP registry).
#   - Never echoes secrets (there are none here).
#   - Idempotent: re-running adds nothing.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_LIB="$SCRIPT_DIR/../lib/state_root_permissions.py"

CLAUDE_SETTINGS="${CLAUDE_SETTINGS:-$HOME/.claude/settings.json}"
# The interpreter the preflight below proves (scripts/lib/require_python.sh PROVEN_PYTHON3).
PROVEN_PYTHON3=python3

# Resolve the plugin root: prefer the harness-provided $CLAUDE_PLUGIN_ROOT (set
# when this step is dispatched from within the plugin's own command/hook
# context - mirrors commands/odoo-setup.md's own STEPS_DIR resolution); fall
# back to computing it from this script's own location so a direct/standalone
# invocation (tests, manual `bash 32-....sh apply`) still resolves correctly.
# The Bash rules removed are those naming this directory and, for a versioned
# directory, its sibling versions (NO BASH RULE FOR resolve_project_dir.sh above).
if [[ -n "${CLAUDE_PLUGIN_ROOT:-}" ]]; then
    PLUGIN_ROOT="${CLAUDE_PLUGIN_ROOT%/}"
else
    PLUGIN_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
fi

# Resolve the state root exactly like scripts/lib/resolve_project_dir.sh's own
# Tier-1 root convention: $ODOO_AI_HOME, defaulting to $HOME/.odoo-ai. The rules
# themselves (Read/Edit in the `//<abs-path>` form, Edit on `projects/**` only, no
# `Write(<path>)` rule - see the notes above) are spelled by the python helper.
ODOO_AI_HOME="${ODOO_AI_HOME:-$HOME/.odoo-ai}"
ODOO_AI_HOME="${ODOO_AI_HOME%/}"

# ---------------------------------------------------------------------------
# describe
# ---------------------------------------------------------------------------
cmd_describe() {
    echo "Auto-allow the state-root Read/Edit rules (planning + intake Phase P) in Claude permissions"
}

# ---------------------------------------------------------------------------
# check
# ---------------------------------------------------------------------------
cmd_check() {
    if [[ ! -f "$ROOT_LIB" ]]; then
        echo "x lib not found at $ROOT_LIB - cannot read permissions. Install the plugin fully." >&2
        return 1
    fi
    "$PROVEN_PYTHON3" "$ROOT_LIB" check "$CLAUDE_SETTINGS" "$PLUGIN_ROOT" "$ODOO_AI_HOME"
}

# ---------------------------------------------------------------------------
# apply
# ---------------------------------------------------------------------------
cmd_apply() {
    # Opt-out: respect a user who turned auto-permissioning off (same escape
    # hatch as hooks/ensure-browser-permissions.sh).
    if [[ "${ODOO_AI_NO_AUTO_PERMS:-0}" == "1" ]]; then
        echo "Skipped state-root permission auto-allow (ODOO_AI_NO_AUTO_PERMS=1). Re-run: /odoo-ai-agents:odoo-setup permissions"
        return 0
    fi

    if [[ ! -f "$ROOT_LIB" ]]; then
        echo "x lib not found at $ROOT_LIB - cannot edit permissions. Install the plugin fully." >&2
        return 1
    fi

    # Confirmation gate (mirrors 30-permissions.sh / connect.md step 5). Honour
    # non-interactive mode: if stdin is not a TTY, proceed (the calling agent
    # gates upstream).
    local reply="Y"
    if [[ -t 0 ]]; then
        printf 'Auto-allow state-root planning permissions in %s? [Y/n] ' "$CLAUDE_SETTINGS"
        read -r reply || reply="Y"
        reply="${reply:-Y}"
    fi
    case "$reply" in
        n|N|no|No|NO|skip)
            echo "Skipped state-root permission auto-allow. You can re-run: /odoo-ai-agents:odoo-setup permissions"
            return 0
            ;;
    esac

    "$PROVEN_PYTHON3" "$ROOT_LIB" apply "$CLAUDE_SETTINGS" "$PLUGIN_ROOT" "$ODOO_AI_HOME"
}

# ---------------------------------------------------------------------------
# dispatch
# ---------------------------------------------------------------------------
# --- interpreter preflight ------------------------------------------------------------------
# Same shape as 30-permissions.sh: the settings file is parsed and rewritten through python,
# so a broken interpreter silently produces an unchanged file rather than an error.
# SSOT: scripts/lib/require_python.sh. `describe` and the usage arm are pure text and stay
# runnable on a host with no python at all.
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
    apply)    cmd_apply ;;
    *) echo "Usage: $(basename "$0") {describe|check|apply}" >&2; exit 2 ;;
esac
