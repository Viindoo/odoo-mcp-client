#!/usr/bin/env bash
# recover-after-compaction.sh - SessionStart hook for the `compact` source only.
#
# A compaction replaces the transcript with a summary. The harness attaches the invoked skills
# again after the summary (a long one cut short there is read in full from its path); files read by
# path are not restored. This notice says so and names what the session had read and what it was
# running, so the agent re-reads the file that governs its next step instead of working from the
# summary of it. It names no skill to invoke again.
#
# WHERE THE FACTS COME FROM, in order: the state file steer-compaction.sh (PreCompact) wrote for
# this session; else the session transcript read here (hooks/compaction-state.sh); else the fixed
# sentences alone (no jq, an unreadable or empty payload, no usable transcript). The notice is four
# sentences, two of them fixed: the compaction and what survives it; the plugin instruction files
# the session had read (omitted when none); the run in progress with its node, approach and
# autonomy (each part omitted when unknown, the sentence when no run is owned); the holds and
# limits the summary keeps.
#
# Contract: context only, never blocks, always exits 0; silent on any other source (the matcher
# in hooks.json already limits it to `compact`; the check below keeps it true on a harness that
# ignores matchers). The notice stays well under the harness cut on any input: the file list is
# capped and each path and the run's approach are bounded.
set -uo pipefail

_input="$(cat 2>/dev/null || true)"
_source=""
if command -v jq >/dev/null 2>&1; then
  _source="$(printf '%s' "${_input}" | jq -r '.source // empty' 2>/dev/null || true)"
else
  case "${_input}" in *'"source"'*'"compact"'*) _source="compact" ;; esac
fi
[ "${_source}" = "compact" ] || exit 0

_head="[odoo-ai-agents] The context was compacted. Skills invoked before it are attached again after the summary; one cut short there is read in full from its path. Files read by path are not restored."
_tail="A lease, instance handle, worktree or open page the summary names is still held: release it through the owning skill when the run ends. A limit the human stated applies as the summary quotes it."

_state=""
if command -v jq >/dev/null 2>&1; then
  _hook_dir="$(cd -P "$(dirname "${BASH_SOURCE[0]}")" 2>/dev/null && pwd -P)"
  export CLAUDE_PLUGIN_ROOT="${CLAUDE_PLUGIN_ROOT:-${_hook_dir}/..}"
  if [ -r "${_hook_dir}/compaction-state.sh" ]; then
    # shellcheck source=/dev/null
    . "${_hook_dir}/compaction-state.sh"
    _sid="$(printf '%s' "${_input}" | jq -r '.session_id // empty' 2>/dev/null || true)"
    _state="$(_cs_read "$(_cs_file "${_sid}")")"
    if [ -z "${_state}" ]; then
      _transcript="$(printf '%s' "${_input}" | jq -r '.transcript_path // empty' 2>/dev/null || true)"
      _cwd="$(printf '%s' "${_input}" | jq -r '.cwd // empty' 2>/dev/null || true)"
      _state="$(_cs_build_state "${_transcript}" "${_cwd}")"
    fi
  fi
fi

_ctx="${_head} ${_tail}"
if [ -n "${_state}" ]; then
  _built="$(printf '%s' "${_state}" | jq -r --arg head "${_head}" --arg tail "${_tail}" --argjson cap "${_CS_MAX_FILES:-20}" '
    (.files // [] | map(select(type == "string" and length > 0 and length <= 300)) | .[-$cap:]) as $files
    | (.run | if type == "object" then . else null end) as $run
    | [ $head,
        (if ($files | length) > 0 then
           "Plugin instruction files this session had read: \($files | join(", ")). Read one again before the next step it governs."
         else empty end),
        (if $run != null and (($run.id // "") != "") and (($run.path // "") != "") then
           "Run in progress: \($run.id) at \($run.path)"
           + (if ($run.cursor // "") != "" then ", node \($run.cursor)" else "" end)
           + (if ($run.approach // "") != "" then " (\($run.approach))" else "" end)
           + (if ($run.autonomy // "") != "" then ", autonomy \($run.autonomy)" else "" end)
           + " - read the run file before the next step."
         else empty end),
        $tail ] | join(" ")' 2>/dev/null || true)"
  [ -n "${_built}" ] && _ctx="${_built}"
fi

if command -v jq >/dev/null 2>&1; then
  jq -cn --arg ctx "${_ctx}" \
    '{hookSpecificOutput: {hookEventName: "SessionStart", additionalContext: $ctx}}'
else
  printf '%s\n' "${_ctx}"
fi
exit 0
