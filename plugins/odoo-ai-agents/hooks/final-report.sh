# final-report.sh - SOURCED helper (not a hook): the ONE implementation of "what did this agent
# REPORT to its caller, and what does that report's continuation fence say". Every hook that reads a
# subagent's terminal status or forwarded INSTANCE_HANDLE sources it - enforce-teardown.sh,
# report-terminal-status.sh, enforce-grounding.sh and block-handback-with-live-lease.sh - so they
# can never disagree about which text is the report.
#
# WHY IT EXISTS: a subagent's report can travel in a TOOL CALL, `SubagentHandback`
# ({"message": "<report>"}), instead of as its last assistant text. The report then lives in
# `tool_use.input.message`, not in any text block, and every hook that read "assistant text only"
# saw no status, no fence and no INSTANCE_HANDLE in a perfectly good report. Real transcripts also
# store each content block of one assistant turn as its OWN record (a thinking record, then a text
# record), so "the last assistant record" can be a thinking-only record with no text at all.
#
# Every function prints to stdout and prints nothing on any failure (no jq, unreadable file, parse
# error). Callers treat "nothing" as uncertainty, never as proof.

# A delivered report is found from the SubagentHandback calls and their results alone
# (hooks/transcript-lines.sh), never by parsing a whole transcript that can be tens of MB.
# shellcheck source=/dev/null
. "${BASH_SOURCE[0]%/*}/transcript-lines.sh" 2>/dev/null || true
declare -F _tool_call_lines >/dev/null 2>&1 || _tool_call_lines() { cat -- "$1" 2>/dev/null; }
declare -F _tl_view >/dev/null 2>&1 || _tl_view() { return 1; }
declare -F _can_reverse >/dev/null 2>&1 || _can_reverse() { return 1; }
declare -F _reverse_lines >/dev/null 2>&1 || _reverse_lines() { return 1; }

# The token the resumed-request gate (enforce-resumed-handback.sh) puts at the head of its block
# reason. The harness records a block reason in the agent's transcript, so the token is how the
# gate finds its own earlier block for a request (_resumed_without_report).
_RESUMED_GATE_MARK='[resumed-request gate]'

# The transcript a Stop / SubagentStop / PreToolUse payload is about. On SubagentStop that is
# `agent_transcript_path` - the subagent's OWN transcript; the payload's `transcript_path` is the
# WHOLE session's (parent plus every sibling), and reading it attributes other agents' calls and
# text to whichever subagent stopped. A SubagentStop without `agent_transcript_path` prints
# nothing: falling back onto the session transcript IS the defect. Any other event reads
# `transcript_path` (on Stop the session transcript IS the stopping agent's).
_hook_transcript() {
  local input="$1" event p
  command -v jq >/dev/null 2>&1 || return 0
  event="$(printf '%s' "$input" | jq -r '.hook_event_name // empty' 2>/dev/null || true)"
  if [[ "$event" == "SubagentStop" ]]; then
    p="$(printf '%s' "$input" | jq -r '.agent_transcript_path // empty' 2>/dev/null || true)"
  else
    p="$(printf '%s' "$input" | jq -r '.transcript_path // empty' 2>/dev/null || true)"
  fi
  [[ -n "$p" && -f "$p" ]] && printf '%s\n' "$p"
  return 0
}

# The payload's `last_assistant_message` (Stop / SubagentStop): the text of the agent's final
# message, as the harness hands it to the hook. It is the ONLY reliable copy of that text: observed
# live, the transcript file on disk does NOT yet hold the final assistant record when SubagentStop
# runs (the hook's snapshot ended at the preceding tool_result), so a hook that reads only the file
# never sees the report's own fence. Prints nothing when absent.
_hook_last_message() {
  command -v jq >/dev/null 2>&1 || return 0
  printf '%s' "$1" | jq -r '.last_assistant_message // empty | if type == "string" then . else empty end' 2>/dev/null || true
}

# Shared jq prelude: every record of the transcript, in order, as {i, role, meta, content, tur}.
# Both on-disk shapes are read: the harness's {"type", "message": {"role", "content"}} and the bare
# {"role", "content"}. `tur` is the record's toolUseResult (the structured tool result); `origin` is the
# record's origin object (who sent a message): a `user` record when the message reached an IDLE agent
# (it starts a turn), a `queued_command` attachment when it reached an agent still working (the
# turn goes on); `atype` is the type of an attachment record ("" on any other record); `fbtext` is
# the reason text a hook_blocking_error attachment carries ("" on any other record).
_FR_JQ_RECORDS='
  def blocktext: if type == "string" then .
                 elif type == "array" then (map(select(type == "object" and .type == "text") | (.text // "")) | join("\n"))
                 else "" end;
  [split("\n")[] | fromjson? | objects] as $L
  | [ $L | to_entries[] | .key as $i | .value as $r
      | (if ($r.message | type) == "object" then $r.message else $r end) as $m
      | {i: $i, role: ((($m.role // $r.type) // "") | tostring), meta: ($r.isMeta == true),
         content: ($m.content // []), tur: ($r.toolUseResult // null),
         origin: ($r.origin // ($r.attachment | objects | .origin) // null),
         atype: (($r.attachment | objects | .type) // ""),
         fbtext: (($r.attachment | objects | .blockingError | objects | .blockingError | strings) // "")} ] as $R
  # The FINAL TURN: every assistant record after the last non-meta user record (a tool_result
  # carrier or a real prompt). A meta record (a system reminder, hook feedback) does not end it.
  | ([ $R[] | select(.role == "user" and (.meta | not)) | .i ] | max // -1) as $last_user
  | [ $R[] | select(.role == "assistant" and .i > $last_user) ] as $tail
'

# Shared jq fragment (after $_FR_JQ_RECORDS): $sends = every SubagentHandback call with its
# message, $delivered_all = the SubagentHandback calls the harness DELIVERED - their
# tool_result is neither an error (a PreToolUse deny comes back as one) nor `success: false` (how a
# second handback is refused, since one report per dispatch is delivered) - and $delivered = those of
# the CURRENT DISPATCH.
#
# A DISPATCH is the work done for one request of the agent's launcher. The first starts at the
# agent's brief; a launcher that resumes the agent with a new request starts the next, and the
# harness delivers one report per dispatch. $disp is the record index of the latest LAUNCHER REQUEST
# (-1 = none: the first dispatch). A launcher request is a user (or queued-command) record whose
# `origin` says who sent it:
#   - kind `coordinator`: the main conversation resuming the agent;
#   - kind `peer` WITHOUT `handback`: another agent's message - a nested launcher's request - unless
#     the sender is an agent THIS agent launched ($kids: an `agentId` in an Agent call's result),
#     whose message is that child's answer, not a request.
# Not requests: a peer message with `handback` (a child's delivered report), a `task-notification`
# (the agent's own background task), a hook's feedback (a user string with no origin) and any
# tool_result.
_FR_JQ_DELIVERED='
  | [ $R[] | select(.role == "assistant") | .i as $i | .content
      | (if type == "array" then .[] else empty end)
      | select(type == "object" and .type == "tool_use"
               and (((.name // "") | tostring) == "SubagentHandback"))
      | {i: $i, id: (.id // ""), name: .name,
         msg: ((.input.message // "") | if type == "string" then . else tojson end)} ] as $sends
  | [ $R[] | .tur as $tur | .content | (if type == "array" then .[] else empty end)
      | select(type == "object" and .type == "tool_result")
      | ((.content | blocktext) + " " + ($tur | if type == "object" then tojson else "" end)) as $txt
      | {id: (.tool_use_id // ""),
         already: ($txt | test("already delivered")),
         bad: ((.is_error == true)
               or ((($tur | type) == "object") and ($tur.success == false))
               or ($txt | test("\"success\"[[:space:]]*:[[:space:]]*false")))} ] as $res
  | [ $sends[] | select(.name == "SubagentHandback") | . as $s
      | select(($res | map(select(.id == $s.id and $s.id != ""))) as $m
               | ($m | length) > 0 and ($m | map(.bad) | any | not)) ] as $delivered_all
  | [ $R[] | (.tur | objects | (.agentId? // empty) | strings),
      (.content | (if type == "array" then .[] else empty end)
       | select(type == "object" and .type == "tool_result")
       | (.content | blocktext) | (scan("agentId: ([A-Za-z0-9_-]+)") | .[0])) ] as $kids
  | ([ $R[] | select((.origin | type) == "object") | select(
         .origin.kind == "coordinator"
         or (.origin.kind == "peer" and (.origin.handback != true)
             and ((((.origin.from // "") | tostring) as $f | $kids | any(. == $f)) | not)))
       | .i ] | max // -1) as $disp
  | [ $delivered_all[] | select(.i > $disp) ] as $delivered
'

# The transcript lines the dispatch/delivery questions need, and nothing else: the SubagentHandback
# calls and their results, the SendMessage calls, the results that name an `agentId` (the agents this
# agent launched), the records that carry a message origin of any kind (a launcher request, a
# hand-back, a task notification, a human message; the key `"origin"` is one fixed string in the
# harness's compact JSON) and the records that carry the resumed-request gate's own block reason
# (_RESUMED_GATE_MARK: the "Stop hook feedback:" user record and the hook_blocking_error
# attachment a block leaves). A transcript with no coordinator or peer origin record has had no
# launcher request, so only the SubagentHandback lines are read: a long first dispatch (tens of
# MB) is scanned for one key.
_DISPATCH_QUERY=(--probe '"kind":"coordinator"' --probe '"kind": "coordinator"'
  --probe '"kind":"peer"' --probe '"kind": "peer"' --else SubagentHandback
  SubagentHandback SendMessage agentId '"origin"' "$_RESUMED_GATE_MARK")
_dispatch_lines() {
  local transcript="$1"
  _tl_view dispatch "$transcript" && return 0
  if _tl_python && [[ -n "$transcript" && -r "$transcript" ]]; then
    python3 -S -E "$_TL_PY" calls "$transcript" "${_DISPATCH_QUERY[@]}" 2>/dev/null || true
    return 0
  fi
  if _lines_with "$transcript" '"kind":"coordinator"' '"kind": "coordinator"' '"kind":"peer"' '"kind": "peer"' \
       >/dev/null; then
    _tool_call_lines "$transcript" SubagentHandback SendMessage agentId '"origin"' "$_RESUMED_GATE_MARK"
  else
    _tool_call_lines "$transcript" SubagentHandback
  fi
}

# The report this agent delivered to its caller, as one text:
#   - When a `SubagentHandback` call was DELIVERED in the CURRENT DISPATCH ($delivered above: after
#     the launcher's latest request), the first one's `input.message` - the one report the harness
#     hands over for that dispatch. A report delivered for an earlier request is not this one.
#   - Otherwise the agent's final message - what the caller receives when no handback was
#     delivered: $2 (the payload's last_assistant_message, _hook_last_message) when given, since
#     the file may not hold that record yet; else the text blocks of the FINAL TURN in the file
#     (see $tail above), read from the end of the file (_fr_final_turn_text).
_final_report_text() {
  local transcript="$1" last="${2:-}" delivered
  command -v jq >/dev/null 2>&1 || return 0
  [[ -n "$transcript" && -r "$transcript" ]] || { printf '%s' "$last"; return 0; }
  delivered="$(jq -rRs "$_FR_JQ_RECORDS$_FR_JQ_DELIVERED"'
    | if ($delivered | length) > 0 then "1" + $delivered[0].msg + "." else "" end
  ' < <(_dispatch_lines "$transcript") 2>/dev/null || true)"
  # "1" marks a delivered report (an empty message included); "." keeps its trailing newlines.
  if [[ -n "$delivered" ]]; then delivered="${delivered#1}"; printf '%s\n' "${delivered%.}"; return 0; fi
  if [[ -n "$last" ]]; then printf '%s\n' "$last"; return 0; fi
  _fr_final_turn_text "$transcript"
}

# The text blocks of the FINAL TURN ($tail above). The turn begins after the last non-meta user
# record, so the file is read backwards (_reverse_lines) only as far as that record; the window is
# used only when its first record really is a non-meta user record, else the whole file is parsed.
_fr_final_turn_text() {
  local transcript="$1" out=""
  if _can_reverse; then
    out="$(_reverse_lines "$transcript" | awk '
        { n++; rec[n] = $0 }
        /"(type|role)"[[:space:]]*:[[:space:]]*"user"/ && !/"isMeta"[[:space:]]*:[[:space:]]*true/ { exit }
        END { for (i = n; i >= 1; i--) print rec[i] }
      ' | jq -rRs "$_FR_JQ_RECORDS"'
      | if ($R | length) > 0 and $R[0].role == "user" and ($R[0].meta | not) then
          "1" + ([ $tail[] | .content | blocktext | select(length > 0) ] | join("\n")) + "."
        else "" end' 2>/dev/null || true)"
  fi
  if [[ -n "$out" ]]; then out="${out#1}"; printf '%s\n' "${out%.}"; return 0; fi
  jq -rRs "$_FR_JQ_RECORDS"'
  | [ $tail[] | .content | blocktext | select(length > 0) ] | join("\n")
  ' "$transcript" 2>/dev/null || true
}

# The number of tool_use blocks in the agent's FINAL TURN that no tool_result anywhere answers - a
# call the agent fired and then stopped without (the strand signature report-terminal-status.sh
# counts). Prints an integer; nothing when the transcript holds no assistant record at all (nothing
# to judge) or on failure.
_final_turn_unresolved_count() {
  local transcript="$1"
  command -v jq >/dev/null 2>&1 || return 0
  [[ -n "$transcript" && -r "$transcript" ]] || return 0
  jq -rRs "$_FR_JQ_RECORDS"'
  | if ([ $R[] | select(.role == "assistant") ] | length) == 0 then empty else
      ([ $R[] | .content | (if type == "array" then .[] else empty end)
         | select(type == "object" and .type == "tool_result") | (.tool_use_id // "")
         | select(length > 0) ]) as $resids
      | ([ $tail[] | .content | (if type == "array" then .[] else empty end)
           | select(type == "object" and .type == "tool_use") | (.id // "") | select(length > 0) ]
         - $resids) | length
    end
  ' "$transcript" 2>/dev/null || true
}

# The agent's own activity as one line per signal, ASSISTANT-authored only (a tool name or label
# quoted in a brief or a tool_result never counts):
#   CALL\t<tool name>\t<command | file_path | path | url>   one per tool_use (newlines squashed;
#                                                    url is what a browser navigation carries)
#   TEXT\t<line>                                     one per LINE of a text block, and of the
#                                                    `message` of a SubagentHandback call
# Every line of a text carries the TEXT prefix, so a `^TEXT\t...` pattern sees a label on any line,
# not only the first line of a block. $2 (optional, the payload's last_assistant_message) is added
# as TEXT lines too - the final message may not be in the file yet (see _hook_last_message).
_assistant_signals() {
  local transcript="$1" last="${2:-}"
  command -v jq >/dev/null 2>&1 || return 0
  [[ -n "$last" ]] && printf '%s\n' "$last" | awk '{ print "TEXT\t" $0 }'
  [[ -n "$transcript" && -r "$transcript" ]] || return 0
  jq -rRs "$_FR_JQ_RECORDS"'
  | def textlines: split("\n")[] | "TEXT\t" + .;
    $R[] | select(.role == "assistant") | .content
  | (if type == "array" then .[] else empty end) | select(type == "object")
  | if (.type == "tool_use") then
      ("CALL\t" + ((.name // "") | tostring) + "\t"
        + (((.input.command // .input.file_path // .input.path // .input.url // "") | tostring) | gsub("\n"; " "))),
      (if (((.name // "") | tostring) == "SubagentHandback") then
         ((.input.message // "") | if type == "string" then . else tojson end | textlines)
       else empty end)
    elif (.type == "text") then ((.text // "") | tostring | textlines)
    else empty end
  ' "$transcript" 2>/dev/null || true
}

# The agent's chrome-devtools page calls, ASSISTANT-authored only, in transcript order, one line
# each (any namespace - keyed on the tool-name suffix):
#   <op>\t<pageId>\t<url>   op = new_page | navigate_page | close_page; <pageId> is empty when the
#                           call carries none (new_page never does - the server assigns the id);
#                           <url> is empty for a navigation without one (back / forward / reload)
_chrome_page_calls() {
  local transcript="$1"
  command -v jq >/dev/null 2>&1 || return 0
  [[ -n "$transcript" && -r "$transcript" ]] || return 0
  jq -rRs "$_FR_JQ_RECORDS"'
  | $R[] | select(.role == "assistant") | .content
  | (if type == "array" then .[] else empty end) | select(type == "object" and .type == "tool_use")
  | (((.name // "") | tostring) | capture("__(?<op>new_page|navigate_page|close_page)$")) as $m
  | $m.op + "\t" + ((.input.pageId // "") | tostring | gsub("[\t\n]"; " "))
    + "\t" + ((.input.url // "") | tostring | gsub("[\t\n]"; " "))
  ' "$transcript" 2>/dev/null || true
}

# The body of the LAST CLOSED ```continuation fenced block in a report text ("" when none). Only a
# closed block counts: an INSTANCE_HANDLE promised in prose outside it, or in a block that never
# closed, forwards nothing a consumer can act on.
_continuation_block() {
  printf '%s\n' "$1" | awk '
    /```[ \t]*continuation/ { incont=1; buf=""; next }
    incont && /```/         { incont=0; last=buf; have=1; next }
    incont                  { buf=buf $0 "\n" }
    END { if (have) printf "%s", last }' 2>/dev/null || true
}

# The raw `status:` value of a continuation block body (the first word after the LAST `status:`).
_continuation_status() {
  printf '%s\n' "$1" | awk '
    /status:/ { line=$0; sub(/.*status:[ \t]*/,"",line); sub(/[ \t].*/,"",line); last=line }
    END { print last }' 2>/dev/null || true
}

# A raw status reduced to a comparable KEY: uppercase, then only the leading [A-Z_] token, so a
# cosmetic spelling (`BLOCKED` in backticks, lower case, a trailing comma) compares equal. Empty
# key = no machine-readable status.
_continuation_status_key() {
  printf '%s' "$1" | tr 'a-z' 'A-Z' | sed -E 's/^[^A-Z_]*//; s/[^A-Z_].*$//' 2>/dev/null || true
}

# The handoff is PER LEASE. $1 = a continuation block body, $2 = lease tokens (newline-separated).
# Prints each token of $2 that the block forwards (the named-catcher handoff, T4), one per line:
# a `next:` entry that carries INSTANCE_HANDLE AND, after that key, the token itself. `next:` is
# the top-level key the driver turns into the catcher's brief, so it runs from its own line to the
# next top-level key; each entry starts at a `- ` item at the indent of the first one (a flow-style
# `next: [...]` on one line is one entry). Forwarding ONE lease's handle clears that lease only,
# and a token quoted in `blocked_reason` forwards nothing.
_continuation_forwarded_tokens() {
  local block="$1" tokens="$2"
  [[ -n "$block" && -n "$tokens" ]] || return 0
  # Tokens travel into awk comma-joined: a newline inside a -v value is not portable awk.
  printf '%s\n' "$block" | awk -v toks="$(printf '%s\n' "$tokens" | paste -sd, -)" '
    BEGIN { nt = split(toks, T, ",") }
    function flush(   p, rest, i) {
      p = index(entry, "INSTANCE_HANDLE")
      if (p > 0) {
        rest = substr(entry, p)
        for (i = 1; i <= nt; i++) if (T[i] != "" && index(rest, T[i]) > 0) print T[i]
      }
      entry = ""
    }
    /^next:/ { innext = 1; ind = -1; entry = substr($0, 6); next }
    innext && /^[A-Za-z_][A-Za-z0-9_]*:/ { flush(); innext = 0; next }
    innext {
      if (match($0, /^[ \t]*-[ \t]/)) {
        if (ind < 0) ind = RLENGTH
        if (RLENGTH == ind) flush()
      }
      entry = entry "\n" $0
    }
    END { if (innext) flush() }' 2>/dev/null | sort -u || true
}

# The handoff written out as a handle in the report text, wherever it sits (the continuation fence,
# the report's prose, an unfenced `Continuation` section). $1 = the report text, $2 = lease tokens
# (newline-separated). Prints each token of $2 that one INSTANCE_HANDLE region of the text hands over,
# one per line. A region starts at a line that names INSTANCE_HANDLE and runs through the lines that
# follow it up to the first blank line, code-fence line or next INSTANCE_HANDLE line (a plain, yaml, json or
# text fence opened on the line right after the label is part of the region, blank lines inside it
# included; any other fence, an `instance-ops` block for one, ends it). A region
# hands over the lease whose token follows its FIRST `lease_token` (a `lease_token: <token>` key, or `lease_token <token>` in a sentence), and only when the
# region also carries a `run_id`: the pair the release and park calls take, so the caller
# receiving it can give the lease back. Naming INSTANCE_HANDLE or quoting a token in a sentence
# is not a handle (no `lease_token:` key, or no `run_id` beside it), a token quoted anywhere else
# in the report is not one either, and one region hands over one lease.
_handle_region_tokens() {
  local text="$1" tokens="$2"
  [[ -n "$text" && -n "$tokens" ]] || return 0
  printf '%s\n' "$text" | awk -v toks="$(printf '%s\n' "$tokens" | paste -sd, -)" '
    BEGIN { nt = split(toks, T, ","); inreg = 0 }
    function flush(   s, rest, i) {
      if (inreg && index(reg, "run_id") > 0) {
        s = reg
        while (match(s, /lease_token/)) {
          rest = substr(s, RSTART + RLENGTH)
          sub(/^["\047`*]*[ \t]*[:=]?[ \t]*["\047`*]*/, "", rest)
          if (rest ~ /^[0-9A-Za-z]+/ && match(rest, /^[0-9A-Za-z]+/) && RLENGTH >= 16) {
            for (i = 1; i <= nt; i++) if (T[i] != "" && index(rest, T[i]) == 1) print T[i]
            break
          }
          s = rest
        }
      }
      reg = ""; inreg = 0; fence = 0
    }
    {
      p = index($0, "INSTANCE_HANDLE")
      if (p > 0) { flush(); reg = substr($0, p); inreg = 1; nl = 1; fence = 0; next }
      if (!inreg) next
      if ($0 ~ /^[ \t]*(```|~~~)/) {
        if (!fence && nl == 1 && $0 ~ /^[ \t]*(```|~~~)[ \t]*(yaml|yml|json|text)?[ \t]*$/) { fence = 1; nl++; next }
        flush(); next
      }
      if ($0 ~ /^[ \t]*$/) { if (fence) { nl++; next } flush(); next }
      reg = reg "\n" $0; nl++
    }
    END { flush() }' 2>/dev/null | sort -u || true
}

# The report text with every closed `continuation` fence but the LAST removed: the last closed block
# is the report's final word (_continuation_block), so a handle an earlier block carried, in a text
# the agent then rewrote, is not handed over.
_drop_superseded_continuation() {
  printf '%s\n' "$1" | awk '
    { L[NR] = $0 }
    /```[ \t]*continuation/ { if (!inc) { inc = 1; st = NR } ; next }
    inc && /```/ { inc = 0; n++; S[n] = st; E[n] = NR }
    END {
      for (i = 1; i <= NR; i++) {
        drop = 0
        for (k = 1; k < n; k++) if (i >= S[k] && i <= E[k]) drop = 1
        if (!drop) print L[i]
      }
    }' 2>/dev/null || true
}

# The tokens of $2 (newline-separated) that the report $1 does NOT hand to a named catcher - the
# leases still waiting for an owner. A lease is handed over by an INSTANCE_HANDLE in the closed
# continuation block's `next:` (_continuation_forwarded_tokens) or by an INSTANCE_HANDLE region of
# the report text (_handle_region_tokens). Both gates (block-handback-with-live-lease.sh,
# enforce-teardown.sh) ask this one function. Prints nothing when every lease is handed over.
_report_unforwarded_tokens() {
  local report="$1" tokens="$2" fwd t
  fwd="$(_continuation_forwarded_tokens "$(_continuation_block "$report")" "$tokens")"$'\n'"$(_handle_region_tokens "$(_drop_superseded_continuation "$report")" "$tokens")"
  while IFS= read -r t; do
    [[ -n "$t" ]] || continue
    printf '%s\n' "$fwd" | grep -qxF -- "$t" 2>/dev/null || printf '%s\n' "$t"
  done <<< "$tokens"
}

# rc 0 when this agent's report was already DELIVERED through SubagentHandback for the CURRENT
# dispatch (the work since its launcher's latest request) - the harness then refuses a second
# handback. A report delivered for an earlier request does not count.
_handback_delivered() {
  local transcript="$1" n
  command -v jq >/dev/null 2>&1 || return 1
  [[ -n "$transcript" && -r "$transcript" ]] || return 1
  n="$(jq -rRs "$_FR_JQ_RECORDS$_FR_JQ_DELIVERED"' | $delivered | length' \
    < <(_dispatch_lines "$transcript") 2>/dev/null || true)"
  [[ "$n" =~ ^[0-9]+$ && "$n" -gt 0 ]]
}

# Prints who sent the request an agent is answering without a report, and nothing otherwise: the
# agent was RESUMED - its launcher sent a new request after a report it had delivered through
# SubagentHandback - and that request is still unanswered at the stop of the turn it started.
# Output is `coordinator` (the main conversation) or `peer <sender agent id>` (a nested launcher).
# Nothing is printed for:
#   - a first dispatch (no launcher request), or a request with no delivered report before it (the
#     agent is not known to report through SubagentHandback);
#   - a report delivered since the latest request, or a handback call with no result recorded yet;
#   - a handback refused as already delivered since the request AND a SendMessage after it (the
#     refusal says to send the answer with the messaging tool);
#   - a peer request followed by a successful SendMessage addressed to its sender (that message is
#     the answer; a message to anyone else is not);
#   - a stop that is not the end of the turn the request started. A message that reaches an agent
#     that had stopped (a task notification, a human message, a hand-back, a request) is recorded
#     as a `user` record with an origin, and starts a later turn; only the stop of the request's
#     own turn is judged. A message that reaches the agent while it still works is a
#     `queued_command` attachment: the turn goes on, so it excuses nothing. The record this
#     gate's own block leaves (a user record or a hook_blocking_error attachment carrying
#     _RESUMED_GATE_MARK) means the request was already blocked once, so a request is blocked at
#     most once; another gate's block record does not count.
_resumed_without_report() {
  local transcript="$1"
  command -v jq >/dev/null 2>&1 || return 0
  [[ -n "$transcript" && -r "$transcript" ]] || return 0
  jq -rRs --arg mark "$_RESUMED_GATE_MARK" "$_FR_JQ_RECORDS$_FR_JQ_DELIVERED"'
  | ([ $R[] | select(.role == "assistant") | .i as $i | .content
       | (if type == "array" then .[] else empty end)
       | select(type == "object" and .type == "tool_use" and (((.name // "") | tostring) == "SendMessage"))
       | {i: $i, id: (.id // ""), to: ((.input.to // "") | tostring)} ]) as $messaged
  | ([ $sends[] | select(.i > $disp) | . as $s
       | select($res | any(.id == $s.id and $s.id != "" and .bad and .already)) | .i ]) as $refused
  | def idlewake: .role == "user" and ((.origin | type) == "object");
    def ownblock: (.role == "user" and ((.content | blocktext) | contains($mark)))
                  or (.atype == "hook_blocking_error" and (.fbtext | contains($mark)));
    def iswake: idlewake or ownblock;
    ([ $R[] | select(.i == $disp) | .origin ] | first // {}) as $req
  | (if $req.kind == "peer"
     then [($req.from // ""), ($req.senderTaskId // "")] | map(tostring | select(length > 0))
     else [] end) as $senders
  | if $disp < 0 then empty
    elif ($delivered_all | any(.i < $disp) | not) then empty
    elif ($delivered | length) > 0 then empty
    elif ([ $sends[] | select(.i > $disp) | . as $s | select($res | any(.id == $s.id) | not) ] | length) > 0 then empty
    elif ($R | any(.i > $disp and iswake)) then empty
    elif ($messaged | any(.i > $disp and (.to as $t | $senders | any(. == $t))
                          and (. as $m | $res | any(.id == $m.id and .bad) | not))) then empty
    elif ($refused | any(. as $r | $messaged | any(.i > $r))) then empty
    else if $req.kind == "peer" then "peer " + (($req.from // "") | tostring) else "coordinator" end
    end
  ' < <(_dispatch_lines "$transcript") 2>/dev/null || true
}

# The sentence every SubagentStop text addressed to the subagent ends with - a note sent through
# additionalContext AND a decision:block reason alike. Both make the subagent run ONE more turn, and
# when its report travels as its final message (no SubagentHandback) the caller receives the
# message that turn ENDS on, not the report it stopped with - so a text that does not say so costs
# the caller the report. A report already delivered through SubagentHandback for the CURRENT
# dispatch (since the launcher's latest request) is final: nothing the extra turn writes reaches
# the caller. A spawner that stopped only to WAIT for a teammate it launched (any surface but the
# unattended one wakes it for that teammate - hooks/teammate-wait.sh) has not written its report yet, so it is told to keep waiting instead; that branch needs the
# caller to have sourced teammate-wait.sh and to pass the payload.
# $1 = the subagent's own transcript, $2 = the SubagentStop payload (optional).
_subagent_note_tail() {
  local transcript="$1" payload="${2:-}" agent=""
  if _handback_delivered "$transcript"; then
    printf '%s' "Your report was already delivered through SubagentHandback and is final: nothing you write now reaches your caller."
    return 0
  fi
  if [[ -n "$payload" ]] && declare -F _tw_own_live_teammates >/dev/null 2>&1 \
     && declare -F _tw_unattended >/dev/null 2>&1 && ! _tw_unattended; then
    agent="$(printf '%s' "$payload" | jq -r '.agent_id // .agentId // empty' 2>/dev/null || true)"
    if [[ -n "$(_tw_own_live_teammates "$payload" "$agent" "$transcript")" ]]; then
      printf '%s' "You stopped to wait for a teammate you launched, so your report is not written yet: act on this, then keep waiting, and include the outcome in the report you end your dispatch with."
      return 0
    fi
  fi
  printf '%s' "Your caller receives only the message you end this turn with - it replaces the report you just ended on - so finish by repeating your complete report, its continuation block included, updated with what you changed."
}
