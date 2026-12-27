#!/usr/bin/env bash
# poll_wait.sh - the pacing of a wait loop: short first pauses that double up to the loop's own
# interval, so a state that is ready early is seen early and a long wait polls no more often than
# that interval. SOURCED. bash 3.2; `sleep` takes a fraction on GNU and BSD.
#
#   poll_pause <cap_ms> [<left_ms>]
#       Sleep the next pause: at most <cap_ms> (the loop's interval) and at most <left_ms> (what
#       is left of its bound). State lives in the caller's `poll_ms` (the next pause) and
#       `poll_waited_ms` (the total slept): a loop declares both, `local`, as
#       `poll_ms="$POLL_FIRST_MS" poll_waited_ms=0`.

POLL_FIRST_MS=100

poll_pause() {
    local _pp_ms="${poll_ms:-$POLL_FIRST_MS}" _pp_s
    (( _pp_ms > $1 )) && _pp_ms="$1"
    if [[ -n "${2:-}" ]] && (( _pp_ms > $2 )); then _pp_ms="$2"; fi
    printf -v _pp_s '%d.%03d' "$(( _pp_ms / 1000 ))" "$(( _pp_ms % 1000 ))"
    sleep "$_pp_s"
    poll_waited_ms=$(( ${poll_waited_ms:-0} + _pp_ms ))
    poll_ms=$(( _pp_ms * 2 ))
}
