#!/usr/bin/env bash
# ensure-python.sh - SessionStart: give the plugin its own Python where that takes no time, else say
# once how to get it.
#
# With the shared environment in place (scripts/lib/shared_python.sh) this is one file test. Without
# it, setup-steps/02-python.sh builds it when `uv` and a new enough interpreter are already on the
# host - a fraction of a second, no download - bounded well inside the hook's time limit. Anything
# longer belongs to /odoo-ai-agents:odoo-setup: the user is told so once per machine (the marker
# <state root>/state/python-hint, which a successful build removes), and the plugin keeps running
# on the host's python3. An unattended session has nobody to tell, so it leaves the marker unset.
#
# Contract: never blocks the session, always exits 0.
set -uo pipefail

_hook_dir="${BASH_SOURCE[0]%/*}"
_step="${_hook_dir}/../scripts/setup-steps/02-python.sh"
# shellcheck source=../scripts/lib/shared_python.sh
. "${_hook_dir}/../scripts/lib/shared_python.sh" 2>/dev/null || exit 0
use_shared_python && exit 0
[ -f "${_step}" ] || exit 0

# shellcheck source=../scripts/lib/run_bounded.sh
. "${_hook_dir}/../scripts/lib/run_bounded.sh" 2>/dev/null || exit 0
run_bounded 8 bash "${_step}" apply --no-download </dev/null >/dev/null 2>&1 && exit 0

# shellcheck source=teammate-wait.sh
. "${_hook_dir}/teammate-wait.sh" 2>/dev/null || true
if declare -F _tw_unattended >/dev/null 2>&1 && _tw_unattended; then
  exit 0
fi
_marker="${SHARED_PYTHON_DIR%/python}/state/python-hint"
[ -e "${_marker}" ] && exit 0
{ mkdir -p "${_marker%/*}" && : >"${_marker}"; } 2>/dev/null || true
printf '%s\n' '{"systemMessage": "odoo-ai-agents is running on the python3 of this machine. Run /odoo-ai-agents:odoo-setup once to give the plugin a Python of its own, so that it works the same whatever this machine has installed."}'
exit 0
