#!/usr/bin/env bash
# 38-project-state.sh - Show the per-repository state directories and remove the ones the operator chooses.
#
# Every repository the plugin works in keeps its state in $ODOO_AI_HOME/projects/<key>/, where the
# key is a hash of the repository's path. The resolver records that path inside the directory
# (`.source-path`), so scripts/lib/project_state.py can say which directories belong to a
# repository that no longer exists. Nothing is removed without the operator's say.
#
# Subcommands:
#   describe   One-line description.
#   check      Exit 0 when nothing is to do; 1 when a directory holds no file or its repository is
#              gone (there is something to propose).
#   propose    Print the measurement as KEY=VALUE lines, one PROJECT= row per directory (tab
#              separated: key, source status, files, bytes, source) and one sentence (QUESTION=)
#              for the agent to put to the user. Writes nothing.
#   apply      Remove with consent. Selectors (repeatable, combinable): --empty (no file other than
#              the record), --gone (recorded repository not found), --key <key> (that directory,
#              whatever it holds; the only way to remove one whose repository is unknown or on a
#              volume that may be unplugged). Consent: `--yes` (the agent asked and the user
#              agreed), or the answers at the [y/N] prompts on a terminal. On a terminal with no
#              selector it asks about each directory that is empty or gone; with --yes and no
#              selector it removes only the empty ones. Prints RESULT=removed|declined|unchanged
#              and COUNT=<removed>.
#
# CONFIG PATHS:
#   ODOO_AI_HOME   the state root (default ~/.odoo-ai)
#
# HARD RULES:
#   - Removes only direct children of <state root>/projects, never following a symlink out.
#   - A directory whose repository is unknown, or may sit on an unplugged volume
#     (`maybe-unmounted`), is removed only when named with --key.
#   - Idempotent: when nothing is empty or gone, check exits 0 and apply removes nothing.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LIB="$SCRIPT_DIR/../lib/project_state.py"

_REQ_PY="$SCRIPT_DIR/../lib/require_python.sh"
if [[ -r "$_REQ_PY" ]]; then
    # shellcheck source=/dev/null
    . "$_REQ_PY"
    case "${1:-describe}" in
        describe|-h|--help) ;;
        *) require_python3 "$(basename "$0") ${1:-}" || exit 2 ;;
    esac
fi

_rows() { python3 "$LIB" list --lines; }

# Print COUNT/EMPTY/GONE/... counters of the rows on stdin as KEY=VALUE lines.
_counts() {
    local total=0 empty=0 gone=0 maybe=0 unknown=0 key status files rest
    while IFS=$'\t' read -r key status files rest; do
        [[ -n "$key" ]] || continue
        total=$((total + 1))
        [[ "$files" == "0" ]] && empty=$((empty + 1))
        case "$status" in
            gone) gone=$((gone + 1)) ;;
            maybe-unmounted) maybe=$((maybe + 1)) ;;
            unknown) unknown=$((unknown + 1)) ;;
        esac
    done
    echo "COUNT=$total"
    echo "EMPTY=$empty"
    echo "GONE=$gone"
    echo "MAYBE_UNMOUNTED=$maybe"
    echo "UNKNOWN=$unknown"
}

_get() { sed -n "s/^$1=//p" | head -n1; }

cmd_describe() {
    echo "Show the per-repository state directories and remove the ones you choose"
}

cmd_check() {
    local counts
    counts="$(_rows | _counts)"
    [[ "$(_get EMPTY <<<"$counts")" == "0" && "$(_get GONE <<<"$counts")" == "0" ]]
}

cmd_propose() {
    local rows counts
    rows="$(_rows)"
    counts="$(_counts <<<"$rows")"
    printf '%s\n' "$counts"
    local key status files bytes mtime source
    while IFS=$'\t' read -r key status files bytes mtime source; do
        [[ -n "$key" ]] || continue
        printf 'PROJECT=%s\t%s\t%s\t%s\t%s\n' "$key" "$status" "$files" "$bytes" "$source"
    done <<<"$rows"
    if [[ "$(_get EMPTY <<<"$counts")" != "0" || "$(_get GONE <<<"$counts")" != "0" ]]; then
        echo "QUESTION=$(_get EMPTY <<<"$counts") project state folder(s) hold no file and" \
            "$(_get GONE <<<"$counts") belong to a repository that is not found any more: remove" \
            "them? Folders whose repository is unknown ($(_get UNKNOWN <<<"$counts")) or may be on" \
            "an unplugged disk ($(_get MAYBE_UNMOUNTED <<<"$counts")) are never removed unless you" \
            "name them."
    fi
}

_removed_count() {
    # stdin: remove JSON; prints the number of actions that were done
    { grep -o '"done": true' || true; } | wc -l | tr -d ' '
}

cmd_apply() {
    local yes=0 empty=0 gone=0 keys=() arg
    while [[ $# -gt 0 ]]; do
        arg="$1"
        case "$arg" in
            --yes) yes=1 ;;
            --empty) empty=1 ;;
            --gone) gone=1 ;;
            --key) shift; [[ $# -gt 0 ]] || { echo "--key needs a value" >&2; return 2; }; keys+=("$1") ;;
            *) echo "Unknown argument: $arg" >&2; return 2 ;;
        esac
        shift
    done
    local selectors=$((empty + gone + ${#keys[@]}))
    local rows key status files bytes mtime source
    rows="$(_rows)"
    local chosen=()
    if [[ "$selectors" -eq 0 ]]; then
        if [[ "$yes" -eq 1 ]]; then
            empty=1
        elif [[ -t 0 ]]; then
            exec 3<&0   # the loop below reads the rows from stdin; the answers come from the terminal
            while IFS=$'\t' read -r key status files bytes mtime source; do
                [[ -n "$key" ]] || continue
                [[ "$files" == "0" || "$status" == "gone" ]] || continue
                printf '%s  files=%s bytes=%s source=%s (%s)\nRemove? [y/N] ' \
                    "$key" "$files" "$bytes" "$source" "$status"
                local reply=""
                read -r reply <&3 || reply=""
                if [[ "$reply" =~ ^[Yy] ]]; then chosen+=("$key"); fi
            done <<<"$rows"
            if [[ ${#chosen[@]} -eq 0 ]]; then
                echo "RESULT=declined"; echo "COUNT=0"; return 0
            fi
            keys=("${chosen[@]}")
            yes=1
        else
            echo "RESULT=declined"; echo "COUNT=0"
            echo "Nothing removed: no consent (run 'apply --yes' after the user agreed)."
            return 0
        fi
    fi
    if [[ "$yes" -ne 1 ]]; then
        if [[ -t 0 ]]; then
            printf 'Remove the selected project state folders? [y/N] '
            local answer=""
            read -r answer || answer=""
            [[ "$answer" =~ ^[Yy] ]] || { echo "RESULT=declined"; echo "COUNT=0"; return 0; }
        else
            echo "RESULT=declined"; echo "COUNT=0"
            echo "Nothing removed: no consent (run 'apply --yes' after the user agreed)."
            return 0
        fi
    fi
    local args=(remove)
    [[ "$empty" -eq 1 ]] && args+=(--empty)
    [[ "$gone" -eq 1 ]] && args+=(--gone)
    for key in ${keys[@]+"${keys[@]}"}; do args+=(--key "$key"); done
    local out count
    out="$(python3 "$LIB" "${args[@]}")" || return $?
    count="$(_removed_count <<<"$out")"
    if [[ "$count" == "0" ]]; then echo "RESULT=unchanged"; else echo "RESULT=removed"; fi
    echo "COUNT=$count"
}

main() {
    local sub="${1:-describe}"
    shift || true
    case "$sub" in
        describe) cmd_describe ;;
        check)    cmd_check "$@" ;;
        propose)  cmd_propose "$@" ;;
        apply)    cmd_apply "$@" ;;
        *) echo "usage: $0 describe|check|propose|apply [--yes] [--empty] [--gone] [--key <key>]" >&2; return 2 ;;
    esac
}

main "$@"
