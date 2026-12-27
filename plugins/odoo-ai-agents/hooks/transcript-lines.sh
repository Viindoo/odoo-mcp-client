# transcript-lines.sh - SOURCED helper (not a hook): the ONE implementation of "the transcript lines
# that can hold a given kind of tool call and its result". A transcript grows to tens of MB; a hook
# that JSON-parses all of it to find a handful of calls outruns its timeout, and a gate the harness
# cancels decides nothing. final-report.sh and lease-correlation.sh read through it.
#
# _tool_call_lines <transcript> <key>...
#   Prints, in transcript order, every line that contains one of the fixed-string keys (a tool name,
#   a command fragment) plus every line that contains the tool_use id of a tool_use block found on
#   those lines - its tool_result, which need not repeat the key. A record can carry a tool call
#   whose name or input holds a key only if its raw line does, so a parser fed these lines sees
#   every such call and its result. Prints nothing when the transcript is unreadable or no key is
#   given.
#
# _lines_with [-i] <file> <key>...
#   Prints, in order, every line of <file> that contains one of the fixed-string keys (a key
#   argument may hold several, one per line; -i matches whatever the case). Returns 0 when a line
#   matched.
#
# _result_lines <file> <ids>
#   Prints, in order, every line that holds the result of one of the tool_use ids (one per line).
#
# _reverse_lines <file>
#   Prints every line of <file>, last to first, and stops reading when its reader closes the pipe -
#   the tail of a tens-of-MB transcript costs the tail, not the file. `tac` where the host has one
#   (stock macOS has none), else hooks/transcript_lines.py. Returns 1, printing nothing, on a host
#   with neither (_can_reverse is the test): the caller reads the file forwards.
#
# _tl_prepare <transcript> (--view <name> <mode> <arg>...)...
#   Answers several queries with one read of the transcript and keeps the answers until the hook
#   exits (a mode is one of hooks/transcript_lines.py). _tl_view <name> <transcript> then prints
#   one, or returns 1 when it was not prepared for that transcript and the caller has to read it. A
#   hook that asks more than one question of a transcript prepares them: each separate question
#   costs a process start and a whole read, both slow on some hosts.
#
# The file is read by python3 where there is one (hooks/transcript_lines.py): grep implementations
# differ by orders of magnitude on tens of MB. Without python3 the readers fall back to grep and
# jq, and _tl_prepare prepares nothing.

# shellcheck source=../scripts/lib/shared_python.sh
. "${BASH_SOURCE[0]%/*}/../scripts/lib/shared_python.sh" 2>/dev/null || true
_TL_PY="${BASH_SOURCE[0]%/*}/transcript_lines.py"
_TL_DIR=""
_TL_OF=""

_can_reverse() { _tl_python || command -v tac >/dev/null 2>&1; }

_reverse_lines() {
  [[ -n "${1:-}" && -r "$1" ]] || return 1
  if command -v tac >/dev/null 2>&1; then
    tac -- "$1" 2>/dev/null
  elif _tl_python; then
    python3 -S -E "$_TL_PY" reverse "$1" 2>/dev/null
  else
    return 1
  fi
}

_tl_python() { command -v python3 >/dev/null 2>&1 && [[ -r "$_TL_PY" ]]; }

_tl_prepare() {
  local transcript="$1" scratch dir lib="${_TL_PY%/*}/../scripts/lib/state_reclaim.sh"; shift
  [[ -z "$_TL_DIR" && -n "$transcript" && -r "$transcript" ]] && _tl_python || return 1
  # shellcheck source=/dev/null
  scratch="$(. "$lib" 2>/dev/null && odoo_ai_scratch_dir)" && [[ -n "$scratch" ]] || return 1
  dir="$(mktemp -d "$scratch/hook.XXXXXX" 2>/dev/null)" && [[ -d "$dir" ]] || return 1
  _TL_DIR="$dir"
  trap 'rm -rf -- "$_TL_DIR"' EXIT
  python3 -S -E "$_TL_PY" views "$_TL_DIR" "$transcript" "$@" 2>/dev/null || return 1
  _TL_OF="$transcript"
}

_tl_view() {
  [[ -n "$_TL_OF" && "$_TL_OF" == "$2" && -f "$_TL_DIR/$1" ]] || return 1
  cat -- "$_TL_DIR/$1"
}

_lines_with() {
  local nocase=()
  [[ "${1:-}" == "-i" ]] && { nocase=(-i); shift; }
  local file="${1:-}"; shift || true
  [[ -n "$file" && -r "$file" && $# -gt 0 ]] || return 1
  if _tl_python; then
    python3 -S -E "$_TL_PY" lines ${nocase[@]+"${nocase[@]}"} "$file" "$@" 2>/dev/null
    return $?
  fi
  local keys
  keys="$(printf '%s\n' "$@" | grep -v '^$')"
  grep ${nocase[@]+"${nocase[@]}"} -F -e "$keys" -- "$file" 2>/dev/null
}

_result_lines() {
  if _tl_python; then
    python3 -S -E "$_TL_PY" results "$1" "$2" 2>/dev/null
    return $?
  fi
  _lines_with "$1" "$2"
}

_tool_call_lines() {
  local transcript="$1"; shift
  [[ -n "$transcript" && -r "$transcript" && $# -gt 0 ]] || return 0
  if _tl_python; then
    python3 -S -E "$_TL_PY" calls "$transcript" "$@" 2>/dev/null || true
    return 0
  fi
  local keys ids
  keys="$(printf '%s\n' "$@")"
  ids=""
  if command -v jq >/dev/null 2>&1; then
    ids="$(_lines_with "$transcript" "$keys" | jq -Rr --arg keys "$keys" '
      ($keys | split("\n") | map(select(length > 0))) as $k
      | fromjson? // empty | objects
      | ((.message // .).content // []) | (if type == "array" then .[] else empty end)
      | select(type == "object" and .type == "tool_use" and ((.id // "") | tostring) != "")
      | tojson as $j | select(any($k[]; . as $x | $j | contains($x)))
      | .id | tostring' 2>/dev/null | sort -u)"
  fi
  _lines_with "$transcript" "$keys" "$ids" || true
}
