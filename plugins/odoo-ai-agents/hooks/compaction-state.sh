# compaction-state.sh - SOURCED helper (not a hook): what a compaction must hand over to the next
# context window, and where it is kept. steer-compaction.sh (PreCompact) writes it,
# recover-after-compaction.sh (SessionStart, source compact) reads it; both build it through the
# same function, so the file and the transcript fallback agree.
#
# THE STATE is one JSON object:
#   {"skills": ["<plugin>:<skill>", ...],        subagent-launching plugin skills the session invoked
#    "run": null | {"id","path","cursor","approach","autonomy","round"}}   the run this session owns, if any
# skills: the plugin skills (odoo-ai-agents:* and git-toolkit:*) the session's main agent invoked
# through the Skill tool (its own transcript - a subagent's calls are in its own file) whose name is
# a skill that launches subagents in the orchestration registry (generator/skill_tool_deps.json,
# `orchestration`, a non-empty `spawns` - the registry the SessionStart digest lists). A call that
# returned an error is not an invocation. Each skill once, in order of first invocation; past
# _CS_MAX_SKILLS the earliest _CS_KEEP_FIRST_SKILLS and the most recent ones are kept. A registry
# that cannot be read names no skill.
# The run is the one hooks/run-ownership.sh attributes to this session among the records in the
# project's state dir whose status is NEEDS_NEXT or RUNNING; when ownership cannot be told, no run
# is named (a wrong run is worse than none). run.autonomy is the run file's `autonomy` value, empty
# when it has none. run.round is null, or {"n","ruling"} while a fix round is open: the run file's
# `fix_round` object when its `round` is a positive integer (`ruling` is empty when it names none).
#
# THE FILE lives at <state root>/compaction/<session id>.json (state root: odoo_ai_state_root of
# scripts/lib/state_reclaim.sh). Writes are atomic (temp file + mv); files older than seven days
# are removed on each write. Everything here needs jq and fails soft: no jq, no state root or an
# unreadable transcript gives an empty result, never an error.

# shellcheck source=transcript-lines.sh
. "${BASH_SOURCE[0]%/*}/transcript-lines.sh" 2>/dev/null || true

_CS_HOOK_DIR="${BASH_SOURCE[0]%/*}"
_CS_MAX_SKILLS=6
_CS_KEEP_FIRST_SKILLS=2

# The compaction state directory, or nothing when the state root cannot be resolved.
_cs_dir() {
  local lib="${CLAUDE_PLUGIN_ROOT:-${_CS_HOOK_DIR}/..}/scripts/lib/state_reclaim.sh" root
  [[ -r "$lib" ]] || return 0
  # shellcheck source=/dev/null
  . "$lib" 2>/dev/null || return 0
  command -v odoo_ai_state_root >/dev/null 2>&1 || return 0
  root="$(odoo_ai_state_root 2>/dev/null)" || return 0
  [[ -n "$root" ]] && printf '%s\n' "$root/compaction"
  return 0
}

# $1 = session id. Prints the state file path, or nothing for an unusable id or root.
_cs_file() {
  [[ "${1:-}" =~ ^[A-Za-z0-9_-]+$ ]] || return 0
  local dir
  dir="$(_cs_dir)"
  [[ -n "$dir" ]] && printf '%s/%s.json\n' "$dir" "$1"
  return 0
}

# $1 = transcript. Prints a JSON array of the subagent-launching plugin skills its main agent
# invoked (see THE STATE above); `[]` when none or when anything cannot be read. A fixed-string
# prefilter keeps jq off the lines that can hold neither a Skill call nor a tool error.
_cs_skills() {
  local transcript="${1:-}" registry spawners
  command -v jq >/dev/null 2>&1 || { echo '[]'; return 0; }
  [[ -n "$transcript" && -r "$transcript" ]] || { echo '[]'; return 0; }
  registry="${CLAUDE_PLUGIN_ROOT:-${_CS_HOOK_DIR}/..}/generator/skill_tool_deps.json"
  spawners="$(jq -c '[.orchestration | to_entries[] | select(.key | startswith("_") | not)
                      | select((.value.spawns // []) | length > 0) | .key]' "$registry" 2>/dev/null)" \
    || spawners=""
  [[ -n "$spawners" && "$spawners" != "[]" ]] || { echo '[]'; return 0; }
  { _lines_with "$transcript" '"Skill"' 'is_error' || true; } \
    | jq -nRc --argjson spawners "$spawners" --argjson cap "$_CS_MAX_SKILLS" --argjson first "$_CS_KEEP_FIRST_SKILLS" '
        def plugin_skill: strings | sub("^/"; "")
          | capture("^(?<p>odoo-ai-agents|git-toolkit):(?<n>[A-Za-z0-9_-]+)$")
          | select(.n as $n | $spawners | any(. == $n)) | "\(.p):\(.n)";
        reduce (inputs | fromjson? | objects | select(.isSidechain != true)) as $r ({calls: [], errors: {}};
          if $r.type == "assistant" then
            .calls += [ ($r.message.content // [])[]?
                        | select(type == "object" and .type == "tool_use" and .name == "Skill")
                        | {id: (.id // ""), name: (.input.skill? | plugin_skill?)}
                        | select(.name != null) ]
          elif $r.type == "user" then
            reduce (($r.message.content // [])[]?
                    | select(type == "object" and .type == "tool_result" and .is_error == true)
                    | (.tool_use_id // "")) as $e (.; .errors[$e] = true)
          else . end)
        | . as $s
        | [ .calls[] | select($s.errors[.id] | not) | .name ]
        | reduce .[] as $x ([]; if any(.[]; . == $x) then . else . + [$x] end)
        | if length > $cap then .[:$first] + .[-($cap - $first):] else . end' 2>/dev/null || echo '[]'
  return 0
}

# $1 = transcript, $2 = project cwd. Prints the run object this session owns, or `null`.
_cs_run() {
  local transcript="${1:-}" cwd="${2:-}" dir rf owned rc
  [[ -r "${_CS_HOOK_DIR}/run-ownership.sh" ]] || { echo null; return 0; }
  # shellcheck source=/dev/null
  . "${_CS_HOOK_DIR}/run-ownership.sh"
  dir="$(_run_state_dir "$cwd")"
  local -a live=()
  if [[ -d "$dir" ]]; then
    for rf in "$dir"/run-*.json; do
      [[ -f "$rf" ]] || continue
      case "$(jq -r '.status // empty' "$rf" 2>/dev/null || true)" in
        NEEDS_NEXT|RUNNING) live+=("$rf") ;;
      esac
    done
  fi
  [[ ${#live[@]} -gt 0 ]] || { echo null; return 0; }
  owned="$(_session_owned_runs "$transcript" "${live[@]}")"; rc=$?
  { (( rc == 0 )) && [[ -n "$owned" ]]; } || { echo null; return 0; }
  rf="${owned%%$'\n'*}"
  local id="${rf##*/run-}"; id="${id%.json}"
  jq -c --arg path "$rf" --arg fid "$id" '
    (.cursor // "") as $c
    | ([.nodes[]? | objects | select((.id // "") == $c)][0] // {}) as $n
    | ((.fix_round | objects
        | select(.round | type == "number" and . >= 1 and . == floor)
        | {n: (.round | floor),
           ruling: ((.ruling // "") | if type == "string" then gsub("\\s+"; " ") | .[0:300] else "" end)})
       // null) as $round
    | {id: (.run_id // $fid), path: $path, cursor: $c,
       approach: ($n.approach // "" | tostring | gsub("\\s+"; " ") | .[0:80]),
       autonomy: ((.autonomy // "") | if type == "string" then gsub("\\s+"; " ") | .[0:40] else "" end),
       round: $round}' "$rf" 2>/dev/null || echo null
  return 0
}

# $1 = transcript, $2 = project cwd. Prints the state object; `{"skills":[],"run":null}` when
# nothing can be read.
_cs_build_state() {
  command -v jq >/dev/null 2>&1 || { echo '{"skills":[],"run":null}'; return 0; }
  local skills run
  skills="$(_cs_skills "${1:-}")"
  run="$(_cs_run "${1:-}" "${2:-}")"
  jq -cn --argjson s "${skills:-[]}" --argjson r "${run:-null}" '{skills: $s, run: $r}' 2>/dev/null \
    || echo '{"skills":[],"run":null}'
  return 0
}

# $1 = state file, $2 = state object. Writes atomically; silent on any failure.
_cs_write() {
  local file="$1" state="$2" dir tmp
  dir="${file%/*}"
  mkdir -p "$dir" 2>/dev/null || return 0
  find "$dir" -maxdepth 1 -name '*.json' -mtime +7 -delete 2>/dev/null || true
  tmp="$(mktemp "$dir/.state.XXXXXX" 2>/dev/null)" || return 0
  if printf '%s\n' "$state" >"$tmp" 2>/dev/null && mv -f "$tmp" "$file" 2>/dev/null; then
    return 0
  fi
  rm -f "$tmp" 2>/dev/null
  return 0
}

# $1 = state file. Prints its object when it is a JSON object, else nothing.
_cs_read() {
  [[ -n "${1:-}" && -r "$1" ]] || return 0
  jq -ce 'select(type == "object")' "$1" 2>/dev/null || true
  return 0
}
