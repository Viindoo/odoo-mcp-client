#!/usr/bin/env bash
# remind-brief-rules.sh - PreToolUse ADVISORY on the agent-launch tool (`Agent`).
#
# WHAT: when an agent - the main agent or a subagent - launches an agent whose type belongs to this
# plugin (`odoo-ai-agents:*`) and the brief rules are not yet in the launching agent's current
# context window, the hook adds as context the section `## What a brief carries` of
# snippets/dispatch-brief.md under a one-line factual lead. The text is read from that file when the
# hook runs: the file is the only source of the rules and the hook holds no copy, so an edit to the
# section is what the next launch carries. A section that would not fit under the harness cut (10,000
# characters, past which the harness replaces a hook's text by a file path and a preview) is cut at
# a line boundary to fit.
#
# WHY: the rules are read by path, and a read file is gone after a compaction; an agent that never
# read them briefs from habit. Said at launch time they are in the context exactly when a brief is
# written.
#
# ONCE PER CONTEXT WINDOW PER AGENT: the text is emitted only when it is not already in the launching
# agent's transcript since its last compaction (hooks/advice-once.sh) - the session transcript for
# the main agent, the subagent's own transcript (hooks/lease-correlation.sh `_lease_agent_transcript`)
# for a subagent. After a compaction the rules are said again at the next launch.
#
# HARD CONTRACT: advisory only. The output carries `additionalContext` and NO permission decision of
# any kind (every value decides the call; "defer" even stops a `claude -p` run), so the launch goes
# through normal permission evaluation untouched. Fails open and silent - exit 0 with no output - on
# any uncertainty: no jq, an empty or unparsable payload, another tool, a launch of an agent type
# that is not this plugin's (a built-in agent, a fork, another plugin's agent), an unreadable
# snippet or section, no readable transcript of the launching agent (without it there is no way to
# tell whether the text is already in context, and repeating the section on every launch would
# cost more than it gives).
set -uo pipefail
_pass() { exit 0; }

command -v jq >/dev/null 2>&1 || _pass
INPUT="$(cat 2>/dev/null || true)"
[[ -n "$INPUT" ]] || _pass

[[ "$(printf '%s' "$INPUT" | jq -r '.tool_name // empty' 2>/dev/null || true)" == "Agent" ]] || _pass
SUBAGENT_TYPE="$(printf '%s' "$INPUT" | jq -r '.tool_input.subagent_type // empty | strings' 2>/dev/null || true)"
[[ "$SUBAGENT_TYPE" == odoo-ai-agents:* ]] || _pass

_HOOK_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" 2>/dev/null && pwd)" || _pass
[[ -r "$_HOOK_DIR/advice-once.sh" && -r "$_HOOK_DIR/lease-correlation.sh" ]] || _pass
# shellcheck source=/dev/null
. "$_HOOK_DIR/advice-once.sh"
# shellcheck source=/dev/null
. "$_HOOK_DIR/lease-correlation.sh"

PLUGIN_ROOT="$(cd "$_HOOK_DIR/.." 2>/dev/null && pwd)" || _pass
SNIPPET="$PLUGIN_ROOT/snippets/dispatch-brief.md"
[[ -r "$SNIPPET" ]] || _pass

# The section: its heading line up to the next `## ` heading, trailing blank lines dropped.
SECTION="$(awk '
  /^## What a brief carries[[:space:]]*$/ { on = 1 }
  on && /^## / && !/^## What a brief carries[[:space:]]*$/ { exit }
  on { print }' "$SNIPPET" 2>/dev/null || true)"
[[ -n "$SECTION" ]] || _pass

LEAD="[odoo-ai-agents] You are launching an agent of this plugin; the rules for its brief are the section \"What a brief carries\" of $SNIPPET:"
# Under the harness cut, with room for the JSON framing: cut at a line boundary.
MAX_SECTION=$((9000 - ${#LEAD}))
if (( ${#SECTION} > MAX_SECTION )); then
  SECTION="${SECTION:0:MAX_SECTION}"
  SECTION="${SECTION%$'\n'*}"
fi
CTX="$LEAD"$'\n'"$SECTION"

# The launching agent's own transcript: the subagent's when this is a subagent, else the session's.
AGENT_ID="$(printf '%s' "$INPUT" | jq -r '.agent_id // .agentId // empty' 2>/dev/null || true)"
AGENT_TYPE="$(printf '%s' "$INPUT" | jq -r '.agent_type // .agentType // empty' 2>/dev/null || true)"
if [[ -n "$AGENT_ID" || -n "$AGENT_TYPE" ]]; then
  TRANSCRIPT="$(_lease_agent_transcript "$INPUT")"
else
  TRANSCRIPT="$(printf '%s' "$INPUT" | jq -r '.transcript_path // empty' 2>/dev/null || true)"
fi
[[ -n "$TRANSCRIPT" && -r "$TRANSCRIPT" ]] || _pass

_advice_seen "$TRANSCRIPT" "$CTX" && _pass
jq -cn --arg ctx "$CTX" \
  '{hookSpecificOutput:{hookEventName:"PreToolUse", additionalContext:$ctx}}' 2>/dev/null || true
exit 0
