#!/usr/bin/env bash
# steer-compaction.sh - PreCompact hook.
#
# Two jobs, both before the context is replaced by a summary:
#   1. STEER. Its stdout is the instruction the harness gives the summarizer: the body of the
#      `## Compact Instructions` section of ODOO-AI-ETHOS.md under the plugin root, read when the
#      hook runs - the file is the one source of the text and the hook holds no copy. No readable
#      section prints nothing.
#   2. HAND OVER. It records, for recover-after-compaction.sh, the plugin skills this session's main
#      agent invoked and the run this session owns, with its open fix round if any
#      (hooks/compaction-state.sh), in a small state
#      file under the plugin state root. The post-compaction hook cannot rely on the transcript
#      alone: it is the same session's file but may not yet hold the records of the compaction in
#      progress.
#
# Contract: never blocks a compaction, always exits 0, prints the instruction even when the state
# cannot be recorded (no jq, no state root, unreadable payload or transcript). The text is cut at a
# line boundary under the harness cut (10,000 characters); plain stdout (PreCompact stdout is the
# summarizer's instruction).
set -uo pipefail

_input="$(cat 2>/dev/null || true)"

_hook_dir="$(cd -P "$(dirname "${BASH_SOURCE[0]}")" 2>/dev/null && pwd -P)" || _hook_dir=""
_root="${CLAUDE_PLUGIN_ROOT:-${_hook_dir}/..}"

# The section body: the lines after its heading up to the next `## ` heading or `---` rule,
# surrounding blank lines dropped.
_steer_text() {
  local file="${_root}/ODOO-AI-ETHOS.md" text
  [[ -r "${file}" ]] || return 0
  text="$(awk '
    on && (/^## / || /^---[[:space:]]*$/) { exit }
    on { print }
    /^## Compact Instructions[[:space:]]*$/ { on = 1 }' "${file}" 2>/dev/null || true)"
  text="${text#"${text%%[![:space:]]*}"}"
  text="${text%"${text##*[![:space:]]}"}"
  if (( ${#text} > 9000 )); then
    text="${text:0:9000}"
    text="${text%$'\n'*}"
  fi
  printf '%s' "${text}"
}

_record_state() {
  command -v jq >/dev/null 2>&1 || return 0
  local sid transcript cwd file
  sid="$(printf '%s' "${_input}" | jq -r '.session_id // empty' 2>/dev/null || true)"
  transcript="$(printf '%s' "${_input}" | jq -r '.transcript_path // empty' 2>/dev/null || true)"
  cwd="$(printf '%s' "${_input}" | jq -r '.cwd // empty' 2>/dev/null || true)"
  [[ -n "${sid}" ]] || return 0
  [[ -n "${_hook_dir}" ]] || return 0
  export CLAUDE_PLUGIN_ROOT="${_root}"
  [[ -r "${_hook_dir}/compaction-state.sh" ]] || return 0
  # shellcheck source=/dev/null
  . "${_hook_dir}/compaction-state.sh"
  file="$(_cs_file "${sid}")"
  [[ -n "${file}" ]] || return 0
  _cs_write "${file}" "$(_cs_build_state "${transcript}" "${cwd}")"
}
_record_state >/dev/null 2>&1 || true

_text="$(_steer_text)"
[[ -n "${_text}" ]] && printf '%s\n' "${_text}"
exit 0
