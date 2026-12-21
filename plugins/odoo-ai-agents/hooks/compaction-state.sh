# compaction-state.sh - SOURCED helper (not a hook): what a compaction must hand over to the next
# context window, and where it is kept. steer-compaction.sh (PreCompact) writes it,
# recover-after-compaction.sh (SessionStart, source compact) reads it; both build it through the
# same function, so the file and the transcript fallback agree.
#
# THE STATE is one JSON object:
#   {"files": ["<path>", ...],                   plugin instruction files the main agent read
#    "run": null | {"id","path","cursor","approach","autonomy"}}   the run this session owns, if any
# files: plugin instruction files of this plugin or of git-toolkit that the session's main agent
# Read (tool Read) or printed through the Bash tool (its own transcript - a subagent's reads are in
# its own file), in snippets/, skills/, docs/, agents/, workflows/ or commands/, wherever that
# plugin's tree lives: the running root, another cached version (<marketplace>/<plugin>/<version>/),
# a source checkout or a linked worktree (plugins/<plugin>/). A call that returned an error is not
# a read. A Bash read is a command segment (split on ; & | and newlines) that runs cat, head, tail,
# nl, tac, less, more, bat, or sed -n without -i, and names the file as a plain word: a path made
# from a shell variable, a glob or a quoted space is left out, as is a redirect target; a relative
# path is resolved against the working directory of the record, following a `cd` earlier in the
# same command, and left out when it cannot be resolved. The same file read from two locations is
# one entry, at its latest read path. Each path once, most recent last, only the last _CS_MAX_FILES
# kept; a path longer than 300 characters or holding a comma or a control character is left out.
# The git-toolkit root of the running plugin is read off this plugin's own layout: the sibling
# directory of the source tree.
# The run is the one hooks/run-ownership.sh attributes to this session among the records in the
# project's state dir whose status is NEEDS_NEXT or RUNNING; when ownership cannot be told, no run
# is named (a wrong run is worse than none). run.autonomy is the run file's `autonomy` value, empty
# when it has none.
#
# THE FILE lives at <state root>/compaction/<session id>.json (state root: odoo_ai_state_root of
# scripts/lib/state_reclaim.sh). Writes are atomic (temp file + mv); files older than seven days
# are removed on each write. Everything here needs jq and fails soft: no jq, no state root or an
# unreadable transcript gives an empty result, never an error.

# shellcheck source=transcript-lines.sh
. "${BASH_SOURCE[0]%/*}/transcript-lines.sh" 2>/dev/null || true

_CS_HOOK_DIR="${BASH_SOURCE[0]%/*}"
_CS_MAX_FILES=20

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

# $1 = transcript. Prints a JSON array of the plugin instruction files its main agent read (see THE
# STATE above); `[]` when none or when anything cannot be read. A fixed-string prefilter keeps jq off
# the lines that can hold neither a Read or Bash call nor a tool error.
_cs_files() {
  local transcript="${1:-}" root dir parent base
  local -a plain=()
  command -v jq >/dev/null 2>&1 || { echo '[]'; return 0; }
  [[ -n "$transcript" && -r "$transcript" ]] || { echo '[]'; return 0; }
  root="${CLAUDE_PLUGIN_ROOT:-${_CS_HOOK_DIR}/..}"
  for dir in "$(cd "$root" 2>/dev/null && pwd)" "$(cd -P "$root" 2>/dev/null && pwd -P)"; do
    [[ -n "$dir" ]] || continue
    plain+=("odoo-ai-agents|$dir/")
    parent="${dir%/*}"; base="${dir##*/}"
    [[ "$base" == "odoo-ai-agents" ]] && plain+=("git-toolkit|$parent/git-toolkit/")
  done
  { _lines_with "$transcript" '"Read"' '"Bash"' 'is_error' || true; } \
    | jq -nRc --argjson plain "$(printf '%s\n' "${plain[@]:-}" | jq -Rsc 'split("\n") | map(select(length > 0) | split("|") | {n: .[0], p: .[1]}) | unique')" \
              --argjson cap "${_CS_MAX_FILES:-20}" '
        def norm: split("/") | reduce .[] as $s ([];
          if $s == "" or $s == "." then . elif $s == ".." then .[:-1] else . + [$s] end) | "/" + join("/");
        def absol($cwd): if startswith("/") then norm elif $cwd != "" then ($cwd + "/" + .) | norm else empty end;
        # {key, path} of an instruction file of either plugin, whichever tree it lives in; else empty.
        def instruction_file:
          strings
          | select(length <= 300 and startswith("/") and (contains("/../") | not) and (test("[\u0001-\u001f,]") | not))
          | . as $p
          | first(
              ($plain[] | . as $r | select($p | startswith($r.p)) | {n: $r.n, rel: $p[($r.p | length):]}),
              ($p | capture("(?:^|/)(?:plugins/(?<a>odoo-ai-agents|git-toolkit)|(?<b>odoo-ai-agents|git-toolkit)/[^/]+)/(?<rel>(?:snippets|skills|docs|agents|workflows|commands)/.+)$")
                  | {n: (.a // .b), rel})
            ) // empty
          | select(.rel | test("^(snippets|skills|docs|agents|workflows|commands)/."))
          | {key: (.n + "/" + .rel), path: $p};
        def words: [splits("\\s+") | select(length > 0)];
        def no_env: if length > 0 and (.[0] | test("^[A-Za-z_][A-Za-z0-9_]*=")) then .[1:] | no_env else . end;
        def unquote: sub("^[\"\u0027]"; "") | sub("[\"\u0027]$"; "");
        # The files a Bash command prints: its read segments, with `cd` followed.
        def bash_reads($cwd):
          reduce ([splits("[|;&\\n]")] | .[] | words | no_env) as $w ({cwd: $cwd, out: []};
            if ($w | length) == 0 then .
            elif ($w[0] | sub(".*/"; "")) == "cd" then
              .cwd as $cur
              | .cwd = (if ($w | length) == 2 and ($w[1] | test("[$`*?~]") | not) then ($w[1] | unquote | absol($cur)) // "" else "" end)
            elif ($w[0] | sub(".*/"; "")) as $c
                 | ([$c] | inside(["cat", "head", "tail", "nl", "tac", "less", "more", "bat"]))
                   or ($c == "sed" and ($w | any(. == "-n")) and ($w | any(test("^(-i|--in-place)")) | not)) then
              . as $st
              | .out += [ range(1; $w | length) as $i
                          | $w[$i] | select(test("^[0-9&]?>") | not)
                          | select(($w[$i - 1] | test("^[0-9&]?>>?$")) | not)
                          | select(test("^[\"\u0027][^\"\u0027]*$|^[^\"\u0027]*[\"\u0027]$") | not)
                          | unquote | select(test("[$`*?\\[{()<>~]") | not)
                          | absol($st.cwd // "") ]
            else . end)
          | .out[];
        reduce (inputs | fromjson? | objects | select(.isSidechain != true)) as $r ({reads: [], errors: {}};
          if $r.type == "assistant" then
            .reads += [ ($r.message.content // [])[]?
                        | select(type == "object" and .type == "tool_use")
                        | (.id // "") as $id
                        | (if .name == "Read" then [.input.file_path // empty]
                           elif .name == "Bash" then [(.input.command // "" | strings | bash_reads($r.cwd // ""))]
                           else [] end)[]
                        | instruction_file | {id: $id} + . ]
          elif $r.type == "user" then
            reduce (($r.message.content // [])[]?
                    | select(type == "object" and .type == "tool_result" and .is_error == true)
                    | (.tool_use_id // "")) as $e (.; .errors[$e] = true)
          else . end)
        | . as $s
        | [ .reads[] | select($s.errors[.id] | not) ] as $l
        | [ range(0; $l | length) as $i | $l[$i] as $x | select(($l[$i + 1:] | any(.key == $x.key)) | not) | $x.path ]
        | .[-$cap:]' 2>/dev/null || echo '[]'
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
    | {id: (.run_id // $fid), path: $path, cursor: $c,
       approach: ($n.approach // "" | tostring | gsub("\\s+"; " ") | .[0:80]),
       autonomy: ((.autonomy // "") | if type == "string" then gsub("\\s+"; " ") | .[0:40] else "" end)}' "$rf" 2>/dev/null || echo null
  return 0
}

# $1 = transcript, $2 = project cwd. Prints the state object; `{"files":[],"run":null}` when
# nothing can be read.
_cs_build_state() {
  command -v jq >/dev/null 2>&1 || { echo '{"files":[],"run":null}'; return 0; }
  local files run
  files="$(_cs_files "${1:-}")"
  run="$(_cs_run "${1:-}" "${2:-}")"
  jq -cn --argjson f "${files:-[]}" --argjson r "${run:-null}" '{files: $f, run: $r}' 2>/dev/null \
    || echo '{"files":[],"run":null}'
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
