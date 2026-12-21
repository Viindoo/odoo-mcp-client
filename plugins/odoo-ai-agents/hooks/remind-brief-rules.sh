#!/usr/bin/env bash
# remind-brief-rules.sh - PreToolUse ADVISORY on the agent-launch tool (`Agent`).
#
# WHAT: when an agent - the main agent or a subagent - launches an agent whose type belongs to this
# plugin (`odoo-ai-agents:*`), the hook adds as context what the launching agent's context window
# does not yet hold of snippets/dispatch-brief.md, each under a one-line factual lead:
#   - the section `## What a brief carries` (once per window);
#   - the one row of the table `## Family deltas` whose first cell lists the launched agent in
#     backticks (once per agent type per window; no row when the table does not name the agent).
# The text is read from that file when the hook runs: the file is the only source of the rules and
# the hook holds no copy, so an edit is what the next launch carries. The section is cut at a line
# boundary so that everything stays under the harness cut (10,000 characters, past which the
# harness replaces a hook's text by a file path and a preview).
#
# WHY: the rules are read by path, and a read file is gone after a compaction; an agent that never
# read them briefs from habit. Said at launch time they are in the context exactly when a brief is
# written.
#
# ONCE PER CONTEXT WINDOW PER AGENT: a text is emitted only when it is not already in the launching
# agent's transcript since its last compaction (hooks/advice-once.sh) - the session transcript for
# the main agent, the subagent's own transcript (hooks/lease-correlation.sh `_lease_agent_transcript`)
# for a subagent. Hooks of the launches of one turn run concurrently and the transcript does not yet
# hold what a sibling said, so each text is also claimed in a marker directory under the plugin
# state root, keyed by session, launching agent and compaction count (`_advice_claim`): of N
# concurrent launches the first to claim a text says it. Without a session id or a state root the
# transcript check alone applies.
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

# The row of the table `## Family deltas` whose first cell lists the launched agent in backticks.
AGENT_NAME="${SUBAGENT_TYPE#odoo-ai-agents:}"
ROW="$(awk -v agent="$AGENT_NAME" '
  /^## Family deltas[[:space:]]*$/ { on = 1; next }
  on && /^## / { exit }
  on && /^\|/ { split($0, c, "|"); if (index(c[2], "`" agent "`")) { print; exit } }' "$SNIPPET" 2>/dev/null || true)"
ROW_LEAD="[odoo-ai-agents] The brief for \`$AGENT_NAME\` also carries - row of \"Family deltas\" in $SNIPPET (Family | The caller also supplies):"
ROW_CTX=""
[[ -n "$ROW" ]] && ROW_CTX="$ROW_LEAD"$'\n'"$ROW"

# Under the harness cut, with room for the JSON framing: the section is cut at a line boundary.
MAX_SECTION=$((9000 - ${#LEAD} - ${#ROW_CTX}))
if (( ${#SECTION} > MAX_SECTION )); then
  SECTION="${SECTION:0:MAX_SECTION}"
  SECTION="${SECTION%$'\n'*}"
fi
SECTION_CTX="$LEAD"$'\n'"$SECTION"

# The launching agent's own transcript: the subagent's when this is a subagent, else the session's.
AGENT_ID="$(printf '%s' "$INPUT" | jq -r '.agent_id // .agentId // empty' 2>/dev/null || true)"
AGENT_TYPE="$(printf '%s' "$INPUT" | jq -r '.agent_type // .agentType // empty' 2>/dev/null || true)"
if [[ -n "$AGENT_ID" || -n "$AGENT_TYPE" ]]; then
  TRANSCRIPT="$(_lease_agent_transcript "$INPUT")"
else
  TRANSCRIPT="$(printf '%s' "$INPUT" | jq -r '.transcript_path // empty' 2>/dev/null || true)"
fi
[[ -n "$TRANSCRIPT" && -r "$TRANSCRIPT" ]] || _pass

# What the window does not hold yet; then what no concurrent sibling has claimed.
UNSEEN="$(_advice_unseen "$TRANSCRIPT" "$SECTION_CTX" "$ROW_CTX")"
[[ -n "$UNSEEN" ]] || _pass

MARKERS=""
SESSION_ID="$(printf '%s' "$INPUT" | jq -r '.session_id // empty' 2>/dev/null || true)"
if [[ "$SESSION_ID" =~ ^[A-Za-z0-9_-]+$ ]]; then
  STATE_ROOT="$( . "$PLUGIN_ROOT/scripts/lib/state_reclaim.sh" 2>/dev/null && odoo_ai_state_root 2>/dev/null )" || STATE_ROOT=""
  if [[ -n "$STATE_ROOT" ]]; then
    LAUNCHER="${AGENT_ID//[^A-Za-z0-9_-]/_}"
    MARKERS="$STATE_ROOT/advice/$SESSION_ID.${LAUNCHER:-main}.$(_advice_window_id "$TRANSCRIPT")"
    find "$STATE_ROOT/advice" -mindepth 1 -maxdepth 1 -type d -mtime +7 -exec rm -rf {} + 2>/dev/null || true
  fi
fi

CTX=""
while IFS= read -r i; do
  if [[ "$i" == 0 ]]; then
    piece="$SECTION_CTX"; name="section"
  else
    piece="$ROW_CTX"; name="row-${AGENT_NAME//[^A-Za-z0-9_-]/_}"
  fi
  if [[ -n "$MARKERS" ]] && ! _advice_claim "$MARKERS" "$name"; then
    continue
  fi
  CTX="${CTX:+$CTX$'\n'}$piece"
done <<<"$UNSEEN"
[[ -n "$CTX" ]] || _pass

jq -cn --arg ctx "$CTX" \
  '{hookSpecificOutput:{hookEventName:"PreToolUse", additionalContext:$ctx}}' 2>/dev/null || true
exit 0
