#!/usr/bin/env bash
# require_python.sh - SSOT preflight: prove this host has a python3 the setup steps can
# actually USE, and say so plainly when it does not.
#
# THE DEFECT THIS EXISTS FOR. Every setup step that needs to read the instance catalog shells
# out to `python3` and suppresses its stderr, e.g.
#
#     python3 - "$toml" "$LIB_DIR" <<'PY' 2>/dev/null || true
#
# The suppression is correct for its own purpose - an absent optional fact must not spam the
# console - but it makes a BROKEN interpreter indistinguishable from AN EMPTY RESULT. Measured
# consequence: on a host where `python3` did not resolve, `48-db-local-auth.sh apply` enumerated
# zero instances from a catalog that declared one, skipped every pass in silence, and reported
#
#     x nothing was proven: no declared instance reached the reconnect check.
#
# which blames the catalog and names nothing the operator can act on. The interpreter was never
# mentioned. That shape is not specific to one step: `2>/dev/null || true` appears 42 times
# across `scripts/setup-steps/`, and before this file NOTHING anywhere checked that `python3`
# exists (`grep -rn 'command -v python3' scripts/setup-steps/` returned nothing).
#
# HOSTS THIS ACTUALLY HAPPENS ON - none of them exotic:
#   - a version manager (pyenv, asdf, mise, rbenv) whose `python3` is a SHIM that resolves to
#     nothing under the PATH the step runs with;
#   - a container-only or minimal host that ships no system python at all;
#   - a host whose python3 predates `tomllib` (3.11), so `instances_io` imports and then fails.
# The plugin supports hosts with and without Docker, and with and without a system python; a
# preflight is how "without" becomes a diagnosable answer instead of a silent no-op.
#
# WHICH INTERPRETER. Sourcing this file loads shared_python.sh: `python3` is the plugin's shared
# environment when it is usable, else the host's. An environment that no longer starts is retired
# and the host's python3 is tried in its place.
#
# CONTRACT
#   require_python3 [label] [module ...]
#                           - 0 when the `python3` on PATH - the interpreter every step and
#                             hook actually runs - starts AND can import every named module;
#                             otherwise
#                             prints a precise, actionable refusal on stderr and returns 1.
#                             Modules default to `tomllib` (3.11+), which is what reading
#                             instances.toml needs. A caller that only parses JSON should say
#                             so (`require_python3 "<label>" json`) rather than inherit a
#                             stricter floor than its own work requires - refusing a host the
#                             step would have served is the same defect in the other direction.
#
# It is a PREFLIGHT, not a wrapper: it runs once per invocation and leaves the existing
# `2>/dev/null` call sites alone, because once the interpreter is known good their silence
# means what it was always meant to mean - no data, rather than no interpreter.
#
# PROVEN_PYTHON3. On success the preflight sets PROVEN_PYTHON3 to the interpreter it proved
# (`sys.executable` of the `python3` on PATH); before that, and when python reports none, it is
# `python3`. A step that runs python several times calls "$PROVEN_PYTHON3": the same
# interpreter, started without the version-manager shim in front of it. A pyenv shim starts
# about forty processes before python itself, which makes each call roughly ten times slower,
# and the SessionStart hooks that run these steps have a few seconds in all.
PROVEN_PYTHON3=python3

# shellcheck source=shared_python.sh
. "$(dirname "${BASH_SOURCE[0]}")/shared_python.sh"

require_python3() {
    local label="${1:-this step}"; shift || true
    local out rc=0 resolved="" mods="" m
    for m in "${@:-tomllib}"; do mods="${mods:+$mods, }$m"; done
    out="$(python3 -c "import sys, $mods; sys.stdout.write(sys.executable)" 2>&1)" || rc=$?
    if [[ "$rc" -ne 0 ]] && use_shared_python && ! prove_shared_python; then
        rc=0
        out="$(python3 -c "import sys, $mods; sys.stdout.write(sys.executable)" 2>&1)" || rc=$?
    fi
    if [[ "$rc" -eq 0 && -n "$out" ]]; then
        if [[ -x "$out" ]]; then
            PROVEN_PYTHON3="$out"
        fi
        return 0
    fi

    resolved="$(command -v python3 2>/dev/null || true)"
    echo "x $label needs a working python3 and this host does not provide one." >&2
    if [[ -z "$resolved" ]]; then
        echo "  'python3' is not on PATH at all." >&2
    else
        echo "  'python3' resolves to $resolved but running it failed (exit $rc):" >&2
        printf '    %s\n' "${out:-<no output>}" >&2
    fi
    echo "  This is reported HERE, at the interpreter, because every step downstream reads the" >&2
    echo "  instance catalog through python and would otherwise report an empty catalog instead" >&2
    echo "  of a missing interpreter." >&2
    echo "  Choose ONE:" >&2
    echo "    - run /odoo-ai-agents:odoo-setup: it prepares a Python for the plugin; or" >&2
    echo "    - install a python3 providing: $mods" >&2
    echo "      (tomllib means 3.11 or newer - it is how instances.toml is read); or" >&2
    echo "    - if one IS installed, put it first on PATH and re-run this step: deactivate an" >&2
    echo "      activated Odoo venv (its python3 shadows the system one), or fix the" >&2
    echo "      pyenv/asdf/mise shim that resolves to nothing here." >&2
    return 1
}
