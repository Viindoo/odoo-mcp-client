#!/usr/bin/env bash
# recover-after-compaction.sh - SessionStart hook for the `compact` source only.
#
# A compaction replaces the transcript with a summary. The harness attaches the invoked skills
# again after the summary, most recent first and within a budget, so the skill that was invoked
# first can be the one that is missing; files read by path are not restored. This notice says so,
# names the subagent-launching plugin skills the session invoked and the run it was running, so the
# agent invokes the skill that runs its work again when its body is gone and reads the run file
# instead of working from the summary of it. While that run has an open fix round, it also names the
# round's ruling and the round contract (snippets/fix-round.md), both files read by path.
#
# WHERE THE FACTS COME FROM, in order: the state file steer-compaction.sh (PreCompact) wrote for
# this session; else the session transcript read here (hooks/compaction-state.sh); else the fixed
# sentences alone (no jq, an unreadable or empty payload, no usable transcript). The notice is four
# sentences, each omitted when its fact is unknown: the compaction and what it does not restore
# (always); the skills the session invoked, earliest first; the run in progress with its node,
# approach and autonomy (each part omitted when unknown); the holds and limits the summary keeps
# (always). A run with an open fix round adds one sentence right after the run sentence.
#
# Contract: context only, never blocks, always exits 0; silent on any other source (the matcher
# in hooks.json already limits it to `compact`; the check below keeps it true on a harness that
# ignores matchers). The notice stays well under the harness cut on any input: the skill list is
# capped and each skill name, the run's approach and the round's ruling path are bounded.
set -uo pipefail

_input="$(cat 2>/dev/null || true)"
_source=""
if command -v jq >/dev/null 2>&1; then
  _source="$(printf '%s' "${_input}" | jq -r '.source // empty' 2>/dev/null || true)"
else
  case "${_input}" in *'"source"'*'"compact"'*) _source="compact" ;; esac
fi
[ "${_source}" = "compact" ] || exit 0

_head="[odoo-ai-agents] The context was compacted. Files read by path are not restored, and a skill invoked early may not be attached again."
_tail="A lease, instance handle, worktree or open page the summary names is still held: release it through the owning skill when the run ends. A limit the human stated applies as the summary quotes it."

_state=""
if command -v jq >/dev/null 2>&1; then
  _hook_dir="$(cd -P "$(dirname "${BASH_SOURCE[0]}")" 2>/dev/null && pwd -P)"
  _root="${CLAUDE_PLUGIN_ROOT:-${_hook_dir%/*}}"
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
  _built="$(printf '%s' "${_state}" | jq -r --arg head "${_head}" --arg tail "${_tail}" --arg root "${_root:-}" --argjson cap "${_CS_MAX_SKILLS:-6}" '
    (.skills // [] | map(select(type == "string" and test("^[A-Za-z0-9_:-]{1,100}$"))) | .[:$cap]) as $skills
    | (.run | if type == "object" then . else null end) as $run
    | [ $head,
        (if ($skills | length) > 0 then
           "Skills this session invoked, earliest first: \($skills | join(", ")). When the body of the one that runs your work is not in your context, invoke it again with the Skill tool before the next step, then read the file of the phase you resume at."
         else empty end),
        (if $run != null and (($run.id // "") != "") and (($run.path // "") != "") then
           "Run in progress: \($run.id) at \($run.path)"
           + (if ($run.cursor // "") != "" then ", node \($run.cursor)" else "" end)
           + (if ($run.approach // "") != "" then " (\($run.approach))" else "" end)
           + (if ($run.autonomy // "") != "" then ", autonomy \($run.autonomy)" else "" end)
           + " - read the run file before the next step."
         else empty end),
        (if $run != null and (($run.id // "") != "") and (($run.path // "") != "") then
           $run.round | objects | select(.n | type == "number")
           | "Fix round \(.n) is open"
             + (if (.ruling // "") != "" then " (ruling: \(.ruling))" else "" end)
             + ": read \($root)/snippets/fix-round.md and the ruling before its next step."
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
