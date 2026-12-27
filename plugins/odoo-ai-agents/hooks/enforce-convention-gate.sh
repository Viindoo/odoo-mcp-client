#!/usr/bin/env bash
# enforce-convention-gate.sh - PreToolUse HARD DENY on `SubagentHandback`, and SubagentStop gate for
# a report that travels as the final message: an agent that writes Odoo source does not report DONE
# while its change breaks a convention a script decides.
#
# WHY: the conventions for comments, docstrings and tests are written down, and both the agent that
# writes the code and the reviewer that reads the diff miss breaches of them. A script decides the
# ones scripts/lib/convention_gate.py holds, and the hand-back is the one moment no writing agent
# skips. SubagentHandback delivers the report the moment it runs, before SubagentStop, so the check
# sits on the call itself; SubagentStop covers the agent that reports in its final message.
#
# ACTS ONLY WHEN all hold:
#   - the caller is a subagent of type odoo-coder, odoo-frontend-coder or odoo-test-writer (bare, or
#     with the odoo-ai-agents: prefix);
#   - the report's status is DONE: the one its closed continuation block declares
#     (hooks/final-report.sh, as the neighbouring gates read it), else the first word of its first
#     non-empty line. The report is the message being handed back; on SubagentStop the final report of
#     hooks/final-report.sh, and only when no hand-back delivered one for the current request;
#   - the stop is no wait: a stop while an agent it launched still runs, on a surface that wakes it for
#     that agent (hooks/teammate-wait.sh), ends no dispatch, so it passes and uses up no refusal;
#   - this gate has not refused this agent since its launcher's latest request: its refusal, led by
#     _CONVENTION_GATE_MARK, is in the agent's transcript (the error result of the refused hand-back,
#     or the block feedback of a stop). A second report passes whatever it holds: the owner of the
#     round runs the same script on the integrated change.
#
# THEN:
#   - the report names no result file - no `convention-gate: <absolute path>` anywhere in a line, or a
#     path that is no file: refuse, and give the command to run. Text after the path is ignored;
#   - it names the script's JSON result: run the script again on the `worktree` and `base` (or `diff`)
#     and the `paths` it records - the recorded verdict is a claim, the tree is the truth. BLOCK:
#     refuse with the [BLOCK] lines (at most 40 lines and 6,000 characters, the rest counted). PASS:
#     allow. A result written under --whole is run again without it: its extra lines are the round's
#     to check.
#
# CONTRACT: PreToolUse carries agent_id / agent_type and the SESSION transcript_path; the agent's own
# transcript is resolved by hooks/lease-correlation.sh _lease_agent_transcript. PreToolUse answers
# with permissionDecision "deny", SubagentStop with {"decision":"block"}; a stop a hook already
# continued (stop_hook_active) passes. FAILS OPEN on every uncertainty: no jq or python3, an
# unreadable payload, transcript or helper, a transcript reader that fails, a result file that is not
# the script's JSON, the script exiting 2 or running out of time. The exit code is ALWAYS 0.

set -uo pipefail
# shellcheck source=../scripts/lib/shared_python.sh
. "${BASH_SOURCE[0]%/*}/../scripts/lib/shared_python.sh" 2>/dev/null || true
_pass() { exit 0; }

command -v jq >/dev/null 2>&1 || _pass
command -v python3 >/dev/null 2>&1 || _pass
INPUT="$(cat 2>/dev/null || true)"
[[ -n "$INPUT" ]] || _pass

_field() { printf '%s' "$INPUT" | jq -r "$1"' // empty | if type == "string" then . else tojson end' 2>/dev/null || true; }

EVENT="$(_field .hook_event_name)"
case "$EVENT" in
  PreToolUse) [[ "$(_field .tool_name)" == "SubagentHandback" ]] || _pass ;;
  SubagentStop) [[ "$(_field .stop_hook_active)" != "true" ]] || _pass ;;
  *) _pass ;;
esac

AGENT_TYPE="$(_field '.agent_type // .agentType')"
case "${AGENT_TYPE#odoo-ai-agents:}" in
  odoo-coder|odoo-frontend-coder|odoo-test-writer) ;;
  *) _pass ;;
esac

_HOOK_DIR="${BASH_SOURCE[0]%/*}"
for _lib in lease-correlation.sh final-report.sh teammate-wait.sh; do
  [[ -r "$_HOOK_DIR/$_lib" ]] || _pass
  # shellcheck source=/dev/null
  . "$_HOOK_DIR/$_lib"
done
PLUGIN_ROOT="${CLAUDE_PLUGIN_ROOT:-${_HOOK_DIR%/hooks}}"
GATE="$PLUGIN_ROOT/scripts/lib/convention_gate.py"
[[ -r "$GATE" ]] || _pass

TRANSCRIPT="$(_lease_agent_transcript "$INPUT")"
[[ "$EVENT" == "SubagentStop" ]] && TRANSCRIPT="$(_hook_transcript "$INPUT")"
[[ -n "$TRANSCRIPT" ]] || _pass

# How this gate finds its own refusal in the transcript.
_CONVENTION_GATE_MARK='[convention gate]'

# One read answers both questions below; a reader that fails answers neither, and the report passes.
_tl_prepare "$TRANSCRIPT" --view dispatch calls "${_DISPATCH_QUERY[@]}" \
  --view refusals calls --else "$_CONVENTION_GATE_MARK" "${_DISPATCH_QUERY[@]}" "$_CONVENTION_GATE_MARK" || _pass

if [[ "$EVENT" == "PreToolUse" ]]; then
  REPORT="$(_field .tool_input.message)"
else
  _handback_delivered "$TRANSCRIPT" && _pass
  if ! _tw_unattended && [[ -n "$(_tw_own_live_teammates "$INPUT" "$(_field '.agent_id // .agentId')" "$TRANSCRIPT")" ]]; then
    _pass
  fi
  REPORT="$(_final_report_text "$TRANSCRIPT" "$(_hook_last_message "$INPUT")")"
fi

STATUS="$(_continuation_status_key "$(_continuation_status "$(_continuation_block "$REPORT")")")"
if [[ -z "$STATUS" ]]; then
  STATUS="$(printf '%s\n' "$REPORT" | awk '
    NF { sub(/^[^A-Za-z0-9]+/, ""); sub(/[^A-Za-z0-9_].*$/, ""); print; exit }' 2>/dev/null || true)"
fi
[[ "$STATUS" == "DONE" ]] || _pass

# "1" when the transcript holds a refusal of this gate given after the launcher's latest request,
# "0" when it holds none, nothing when it cannot be read.
_refused_since_request() {
  jq -rRs --arg mark "$_CONVENTION_GATE_MARK" "$_FR_JQ_RECORDS$_FR_JQ_DELIVERED"'
    | def refusal:
        ((.origin | type) != "object")
        and ((.atype == "hook_blocking_error" and (.fbtext | contains($mark)))
             or (.role == "user" and .meta and (.content | blocktext | contains($mark)))
             or ([ .content | (if type == "array" then .[] else empty end)
                   | select(type == "object" and .type == "tool_result" and .is_error == true)
                   | . as $r | select($sends | any(.id == ($r.tool_use_id // "") and .id != ""))
                   | .content | blocktext | contains($mark) ] | any));
      if ($R | any(.i > $disp and refusal)) then "1" else "0" end
  ' < <(_tl_view refusals "$TRANSCRIPT") 2>/dev/null || true
}
[[ "$(_refused_since_request)" == "0" ]] || _pass

if [[ "$EVENT" == "PreToolUse" ]]; then
  CLOSING="This SubagentHandback was NOT delivered: your caller has received nothing. Then call SubagentHandback again with your full report."
else
  CLOSING="$(_subagent_note_tail "$TRANSCRIPT" "$INPUT")"
fi

_refuse() {
  local reason="$_CONVENTION_GATE_MARK $1 $CLOSING"
  if [[ "$EVENT" == "PreToolUse" ]]; then
    jq -cn --arg r "$reason" \
      '{hookSpecificOutput:{hookEventName:"PreToolUse", permissionDecision:"deny", permissionDecisionReason:$r}}'
  else
    jq -cn --arg r "$reason" '{decision:"block", reason:$r}'
  fi
  exit 0
}

# What the check covers depends on who wrote it: the coder owns the node and commits; the two agents it
# shares a tree with answer for their own files.
case "${AGENT_TYPE#odoo-ai-agents:}" in
  odoo-coder) SCOPE="--base <the commit your work started from>" ;;
  *) SCOPE="--paths <the files you wrote>" ;;
esac
COMMAND="python3 \"$GATE\" --worktree \"<WORKTREE_PATH>\" $SCOPE --out \"<ISOLATE_DIR>/convention-gate.json\""

# The file the last `convention-gate: <absolute path>` of the report names, wherever it stands in a line
# and whatever follows it: the longest start of the rest of the line that is a file.
RESULT="$(printf '%s\n' "$REPORT" | python3 -I -c '
import os, re, sys
found = ""
for line in sys.stdin.buffer.read().decode("utf-8", "replace").splitlines():
    for part in re.split(r"convention-gate:", line, flags=re.I)[1:]:
        rest = re.match(r"[\s`*\"\x27(\[<]*(/.*)", part)
        words = re.split(r"(\s+)", rest.group(1))[:60] if rest else []
        for end in range(len(words), 0, -2):
            path = "".join(words[:end])
            path = next((p for p in (path, re.sub(r"[`*\"\x27)\]>.,;:]+$", "", path)) if os.path.exists(p)
                         and not os.path.isdir(p)), "")
            if path:
                found = path
                break
print(found)' 2>/dev/null || true)"
if [[ -z "$RESULT" ]]; then
  _refuse "Your report says DONE and names no convention check of your change. Run it, with your own WORKTREE_PATH and ISOLATE_DIR:"$'\n'"  $COMMAND"$'\n'"Fix every [BLOCK] line, fix or justify every [WARN] line, run it again, and add this line to your report: convention-gate: <absolute path of the --out file>."
fi

[[ -f "$RESULT" && -r "$RESULT" ]] || _pass
# One value per line; a value that is not a one-line string counts as absent.
LIMITS=()
{
  IFS= read -r WORKTREE && IFS= read -r BASE && IFS= read -r DIFF || _pass
  while IFS= read -r _limit; do LIMITS+=("--paths=$_limit"); done
} < <(jq -r '
  def single: type == "string" and length > 0 and (test("[\n\r]") | not);
  def one: if single then . else "" end;
  if type == "object" and .schema == "convention-gate/1"
     and (.paths == null or ((.paths | type) == "array" and (.paths | all(.[]; single))))
  then (.worktree | one), (.base | one), (.diff | one), (.paths // [] | .[]) else empty end' "$RESULT" 2>/dev/null || true)

ARGS=()
if [[ -n "$DIFF" ]]; then
  ARGS=("--diff=$DIFF")
  [[ -n "$WORKTREE" ]] && ARGS+=("--worktree=$WORKTREE")
elif [[ -n "$WORKTREE" && -n "$BASE" ]]; then
  ARGS=("--worktree=$WORKTREE" "--base=$BASE")
else
  _pass
fi

OUTPUT="$(run_bounded 20 python3 -I "$GATE" "${ARGS[@]}" ${LIMITS[@]+"${LIMITS[@]}"} 2>/dev/null)"
[[ $? -eq 1 ]] || _pass
# The harness cuts a hook output over 10,000 characters, so the list is bounded and its rest counted.
HITS="$(printf '%s\n' "$OUTPUT" | awk '
  /^\[BLOCK\] / {
    n++
    line = substr($0, 1, 400)
    if (!full && shown < 40 && size + length(line) + 1 <= 5950) { print line; shown++; size += length(line) + 1 }
    else full = 1
  }
  END { if (n > shown) printf "+%d more [BLOCK] line(s): run the command for all of them\n", n - shown }' 2>/dev/null || true)"
[[ -n "$HITS" ]] || _pass

_refuse "Your report says DONE and your change breaks conventions a script decides:"$'\n'"$HITS"$'\n'"Fix each line your change wrote, then run the check again:"$'\n'"  $COMMAND"$'\n'"A line your change did not write, or an exception the rule itself grants, is named in your report with its reason. Your report keeps its convention-gate line."
