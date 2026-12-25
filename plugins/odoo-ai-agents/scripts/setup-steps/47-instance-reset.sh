#!/usr/bin/env bash
# 47-instance-reset.sh - Reset instances.toml: backup then clear (--reset; --hard wipes all).
#
# This step is ROUTED EXPLICITLY (not via the `all` glob loop): the setup
# command's --reset runs `apply --hard` (backup, then an empty registry). The
# plain `apply` below is a hand-run prune. The `check` subcommand always
# exits 0 so the step is treated as satisfied by the automatic loop.
#
# Subcommands:
#   describe         One-line description.
#   check            Always exits 0 (treated as satisfied; real entry is via apply).
#   apply [--hard]   Back up instances.toml, then rewrite it (one write, under the file's lock,
#                    keeping a symlinked file a symlink):
#                      default  - keep instances whose every addons_path entry
#                                 exists on disk (drop dead/junk entries).
#                      --hard   - write a header-comment-only file with 0 instances.
#
# CONFIG:
#   ODOO_AI_INSTANCES  full-path override for instances.toml (tests / custom)
#   ODOO_AI_HOME       machine-global state dir    (default $HOME/.odoo-ai)
#   ODOO_AI_BACKUP_TS  fixed timestamp for deterministic test backups (optional)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INSTANCES_IO="$SCRIPT_DIR/../lib/instances_io.py"

# shellcheck source=../lib/resolve_instances.sh
source "$SCRIPT_DIR/../lib/resolve_instances.sh"

# ---------------------------------------------------------------------------
# describe
# ---------------------------------------------------------------------------
cmd_describe() {
    echo "Reset instances.toml: backup then clear (--reset; --hard wipes all)"
}

# ---------------------------------------------------------------------------
# check - always satisfied (routing is via apply / explicit flag)
# ---------------------------------------------------------------------------
cmd_check() {
    return 0
}

# ---------------------------------------------------------------------------
# _all_paths_exist - return 0 if every addons_path entry exists on disk
# ---------------------------------------------------------------------------
_all_paths_exist() {
    local paths_joined="$1"
    local p
    _addons_path_to_array _chk_paths "$paths_joined"
    for p in ${_chk_paths[@]+"${_chk_paths[@]}"}; do
        [[ -n "$p" ]] || continue
        [[ -d "$p" ]] || return 1
    done
    return 0
}

# ---------------------------------------------------------------------------
# apply [--hard]
# ---------------------------------------------------------------------------
cmd_apply() {
    local hard=0
    while [[ $# -gt 0 ]]; do
        case "$1" in
            --hard) hard=1; shift ;;
            *) echo "Unknown argument: $1" >&2; return 2 ;;
        esac
    done

    # Resolve the target path (explicit override or machine-global).
    local toml
    toml="$(_write_instances_target)"

    # --- Step 1: load and report existing instances (read-only) ---
    local existing_count=0
    local kept_count=0
    local dropped_count=0

    if [[ -f "$toml" && -f "$INSTANCES_IO" ]]; then
        # Use instances_io.py to list all instances; tolerate parse errors.
        local series_list
        series_list="$(python3 - "$toml" "$INSTANCES_IO" <<'PY' 2>/dev/null || true
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[2])))
import instances_io

path = sys.argv[1]
try:
    instances = instances_io.load_instances(path)
except Exception as e:
    sys.stderr.write(f"parse error: {e}\n")
    sys.exit(0)

for it in instances:
    series = it.get("series", it.get("version", "?"))
    paths = it.get("addons_path", [])
    if isinstance(paths, str):
        paths = [paths]
    paths_str = instances_io.join_addons_path(paths)
    print(f"{series}\t{paths_str}")
PY
)"
        if [[ -n "$series_list" ]]; then
            while IFS=$'\t' read -r series paths_joined; do
                existing_count=$((existing_count + 1))
                if _all_paths_exist "$paths_joined"; then
                    kept_count=$((kept_count + 1))
                    echo "  keep   [[instance]] series=$series (paths ok)"
                else
                    dropped_count=$((dropped_count + 1))
                    echo "  drop   [[instance]] series=$series (dead path)"
                fi
            done <<< "$series_list"
        fi
    fi

    # --- Step 2: back up and write the clean file, in one write under the file's lock ---
    # hard   - header comment only, 0 instances
    # prune  - the instances whose every addons_path entry exists
    # empty  - nothing usable to keep (no file, or no instance could be read)
    local mode="empty"
    if [[ "$hard" -eq 1 ]]; then
        mode="hard"
    elif [[ -f "$toml" && -f "$INSTANCES_IO" && -n "${series_list:-}" ]]; then
        mode="prune"
    fi
    TEST_BACKUP_TS="${ODOO_AI_BACKUP_TS:-${TEST_BACKUP_TS:-}}" \
        python3 - "$toml" "$mode" "$SCRIPT_DIR/../lib" <<'PY'
import os
import re
import sys

toml, mode, lib = sys.argv[1:4]
sys.path.insert(0, lib)
import config_merge  # the plugin's one lock, backup and atomic write of a user's file

HARD = "# instances.toml - reset (--hard); re-run setup step 40 to re-populate.\n"
EMPTY = "# instances.toml - reset; re-run setup step 40 to re-populate.\n"
CLEANED = "# instances.toml - cleaned; re-run setup step 40 to re-populate.\n"
LEGACY = re.compile(r"^\[\s*instance\.(?P<key>.+?)\s*\]$")


def parse_value(raw):
    raw = raw.split("#", 1)[0].strip()
    if raw.startswith("[") and raw.endswith("]"):
        items = []
        for part in raw[1:-1].split(","):
            part = part.strip().strip('"').strip("'")
            if part:
                items.append(part)
        return items
    if (raw.startswith('"') and raw.endswith('"')) or (
            raw.startswith("'") and raw.endswith("'")):
        return raw[1:-1]
    if re.fullmatch(r"-?\d+", raw):
        return int(raw)
    return raw


def load_raw_blocks(path):
    """(preamble lines, [(body lines, addons_path list)]) of the [[instance]] blocks."""
    with open(path, encoding="utf-8") as fh:
        lines = fh.readlines()
    preamble, blocks = [], []
    body, paths, in_block = [], [], False
    for line in lines:
        stripped = line.strip()
        if stripped == "[[instance]]" or LEGACY.match(stripped):
            if in_block:
                blocks.append((body, paths))
            body, paths, in_block = [], [], True
            continue
        if not in_block:
            preamble.append(line)
            continue
        body.append(line)
        if "=" in line and line.partition("=")[0].strip() == "addons_path":
            val = parse_value(line.partition("=")[2])
            if val:
                paths = val if isinstance(val, list) else [val]
    if in_block:
        blocks.append((body, paths))
    return preamble, blocks


def pruned(path):
    preamble, blocks = load_raw_blocks(path)
    out = [line for line in preamble if not line.strip().startswith("#")]
    for body, paths in blocks:
        if all(os.path.isdir(p) for p in paths if p):
            out.append("\n[[instance]]\n")
            out.extend(body)
    if all(not line.strip() for line in out):
        return CLEANED
    return "".join(out).lstrip("\n")


with config_merge.locked_target(toml):
    if os.path.isfile(toml):
        print("  backup -> %s" % config_merge._backup(toml))
    else:
        print("  (no existing instances.toml - nothing to back up)")
    text = {"hard": lambda: HARD, "prune": lambda: pruned(toml), "empty": lambda: EMPTY}[mode]()
    config_merge._atomic_replace(toml, text)
PY

    if [[ "$hard" -eq 1 ]]; then
        echo "ok instances.toml wiped (--hard); 0 instances remain -> $toml"
    else
        # Re-count kept after write.
        local kept_after=0
        kept_after="$(grep -cE '^\[\[instance\]\]' "$toml" 2>/dev/null || true)"
        kept_after="${kept_after:-0}"
        echo "ok instances.toml cleaned: $kept_after instance(s) kept, $dropped_count dropped -> $toml"
    fi
}

# ---------------------------------------------------------------------------
# dispatch
# ---------------------------------------------------------------------------
# --- interpreter preflight ------------------------------------------------------------------
# A step that cannot run python must report THAT, not an empty catalog. Every catalog read below
# goes through `python3` with its stderr suppressed, which is right for an absent optional fact
# and wrong for a broken interpreter - the two become indistinguishable, and the operator is shown
# a downstream symptom instead of the cause. SSOT: scripts/lib/require_python.sh.
# `describe` and the usage arm are pure text, so they stay runnable on a host with no python.
_REQ_PY="$SCRIPT_DIR/../lib/require_python.sh"
if [[ -r "$_REQ_PY" ]]; then
    # shellcheck source=/dev/null
    . "$_REQ_PY"
    case "${1:-}" in
        describe|-h|--help|"") ;;
        *) require_python3 "$(basename "$0") ${1:-}" || exit 2 ;;
    esac
fi

case "${1:-}" in
    describe) cmd_describe ;;
    check)    cmd_check ;;
    apply)    shift; cmd_apply "$@" ;;
    *) echo "Usage: $(basename "$0") {describe|check|apply [--hard]}" >&2; exit 2 ;;
esac
