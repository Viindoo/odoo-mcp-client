#!/usr/bin/env bash
# 50-instance-spinup.sh - Start a declared Odoo instance and wait for HTTP 200.
#
# Reads an instance profile written by 40-instance-profile.sh from
# $ODOO_AI_HOME/instances.toml, generates a per-instance odoo.conf with the
# correct addons_path ordering under $ODOO_AI_HOME/conf/ (deterministic path,
# keyed <db_name>-<http-port> - see the conf block in cmd_apply for why it is
# NOT a temp file), launches Odoo (source via odoo-bin OR docker compose),
# then detects READY with a BOUNDED-timeout HTTP poll of /web/database/selector
# (fallback /web/login) - never a log-tail wait (docs/reference/
# INSTANCE-LIFECYCLE-BUILD-CONTRACT.md item 14). /web/database/selector needs no DB and no
# auth and is reliable across v8-v19 (v18+ moved the backend root /web -> /odoo,
# but this route and /web/login are unchanged); /web/login is kept as a
# fallback for a series/build where the selector route is unavailable. On
# timeout the poll BLOCKs with the last probe error - it never waits forever.
#
# Unlike the other steps this one is PARAMETERISED by version:
#   50-instance-spinup.sh apply --version 17.0
#   50-instance-spinup.sh check --version 17.0
# If --version is omitted, the highest valid X.Y [[instance]] in the file is used.
#
# Subcommands:
#   describe   One-line description.
#   check      Exit 0 if the instance's http_port already answers HTTP 200
#              (already running); exit 1 otherwise.
#   apply      Generate conf, spin up, poll until 200 (timeout ~120s), print URL.
#
#              By DEFAULT `apply` spins up (or attaches to) the SHARED declared
#              instance (persist: shared-running) and registers it as a `shared`
#              allocator lease via _register_shared - owner-stamped with
#              --run-id when the caller sets INST_RUN_ID (P5.5).
#
#              Pass --exclusive plus --db-name/--http-port (and, when the
#              series needs one, --gevent-port) to instead spin up the CALLER'S
#              OWN pre-leased instance (persist: exclusive-running - a unique db
#              + an allocator-issued pooled port the caller already acquired via
#              `allocator.py acquire --mode ephemeral --run-id <id>`, per
#              agents/odoo-instance-ops.md operation 1). This script INSTALLS
#              NOTHING - its launch line carries no -i/-u - so an isolated
#              listening instance is TWO LEGS: `55-instance-ops.sh init` builds
#              the database with its module set and exits, then THIS script
#              launches that SAME database listening. --db-name must therefore
#              name the database the build leg used; a --db-name that disagrees
#              with the --alloc-token lease's own db_name is REFUSED before
#              launch (see "ONE DATABASE, BOTH LEGS" in cmd_apply). It also
#              accepts NO --run-id on any path: ownership is recorded by
#              allocator.py acquire, and INST_RUN_ID is the env door the
#              shared/declared path uses. --exclusive SKIPS
#              _register_shared entirely (the lease already exists and is
#              already owned) and NEVER falls back to the declared/8069 port -
#              --db-name/--http-port are REQUIRED with --exclusive; omitting
#              either is a hard failure (BLOCKED), not a silent 8069 fallback
#              (P5.9). --port-key/--gevent-port-key are the agent-resolved
#              odoo.conf key names (e.g. `http_port`/`xmlrpc_port`,
#              `gevent_port`/`longpolling_port`) from OSM `cli_help` - they
#              override the local version-arithmetic fallback below, which
#              stays in place ONLY for the shared/declared path so existing
#              callers are unaffected (P5.6).
#
#              WHICH TREE gets served is resolved, never assumed - highest
#              precedence first: --addons-path <list> (the caller states the
#              tree), then the BOUND LEASE named by --alloc-token (its
#              `addons_path`, which is what an `allocator.py acquire
#              --addons-path-override` recorded), then the instances.toml
#              catalog row. The lease rung needs NO extra flag: a lease is
#              acquired against a worktree precisely so the launch serves that
#              worktree, and an override the caller has to remember to re-pass
#              is an override that gets forgotten. When --alloc-token names a
#              lease this run cannot read, or one whose addons_path names a real
#              tree that is not on this host, apply BLOCKS instead of falling
#              back to the catalog row - a loud refusal beats a silently wrong
#              tree, which is the one failure direction that still goes green.
#              (A lease row whose addons_path is not a directory list at all
#              states no tree, so the catalog row stands and the reported
#              SERVED_ADDONS_SOURCE says `catalog` - see _addons_path_verdict.)
#              SERVER-WIDE MODULES are resolved, never left to the caller:
#              Odoo's own core default, read from the instance's checkout
#              (instances_io.py server-wide -> odoo_source_facts), followed by
#              the DECLARED `server_wide_modules` - the --alloc-token lease's
#              copy when the lease records one (what its build leg loaded),
#              else the catalog row's. The set goes into the generated conf's
#              `server_wide_modules` key (Odoo's --load dest). Nothing declared
#              -> the key is not written and Odoo's own default applies.
#              Declared modules whose core default cannot be read -> BLOCKED
#              with SERVE_REFUSED=SERVER_WIDE_CORE_UNKNOWN on stdout (the key
#              REPLACES Odoo's default, so a set without the core would drop
#              it). --load <modules> states the COMPLETE set instead: a
#              human override, and what instance_serve passes when its caller
#              adjusts the set for one call (`server_wide`; the tool computes
#              core default + the adjusted declared set, core first).
#              On an ATTACH (the instance already answers), the running
#              server keeps the set it was launched with: apply then prints
#              RUNNING_SERVER_WIDE_MODULES=<the server_wide_modules of the
#              conf that launch wrote; empty = no key, Odoo's own default>,
#              printed only when that conf exists, so a caller can tell
#              whether the set it asked for is the one serving.
#              RUNNING_LIMIT_MEMORY_HARD=<bytes> says the same of the memory
#              cap. A cap asked for this call (ODOO_AI_CALL_MEMORY_HARD) is
#              refused for run_mode=docker (SERVE_REFUSED=MEMORY_CAP_UNSUPPORTED).
#              A launch first waits for free memory (lib/memory_admission.py),
#              printing MEMORY_WAITED_S and MEMORY_WAIT_BOUND_REACHED; a wait
#              cancelled by the caller launches nothing (SERVE_REFUSED=CANCELLED).
#              apply prints the resolution as machine-readable stdout facts -
#              SERVED_ADDONS_PATH / SERVED_ADDONS_SOURCE /
#              SERVED_SERVER_WIDE_MODULES - so a caller can verify the served
#              tree without parsing Odoo's own startup log.
#              DEVELOPER FEATURES are OFF unless asked for: a launch states no
#              --dev, so the server serves the views and assets installed in
#              its database and does not restart when a source file changes
#              (odoo_cli_facts.sh odoo_developer_flag says what the flag turns
#              on). --dev-server (only with --exclusive, source run mode) asks
#              for them: auto-restart on a saved source file, views and
#              templates read from the files. A checkout that declares no --dev
#              refuses (SERVE_REFUSED=DEV_SERVER_UNSUPPORTED). The generated
#              conf carries the marker comment `# developer_server = 1` of such
#              a launch; SERVE_DEVELOPER_SERVER=1|0 reports it from the conf,
#              for a launch and for an attach alike (absent when no conf is
#              found).
#              A successful apply ends with its RESULT as stdout facts too:
#              SERVE_STATE=attached|launched, SERVE_HTTP_PORT, SERVE_URL,
#              SERVER_PID (empty on attach / docker), SERVE_RESUMED=0|1 (1 when
#              a parked --alloc-token lease was resumed), and on the shared path
#              SHARED_LEASE_TOKEN (EMPTY + SHARED_LEASE_ERROR=<reason> + a stderr
#              warning when registration was refused - the server is up but
#              unleased).
#
# HARD RULES:
#   - Never writes a credential into the generated conf. A local developer cluster
#     is set up by /odoo-ai-agents:odoo-setup. No secret is written anywhere.
#   - Never launches until Odoo's OWN connection has been probed: `pg_isready`
#     answers whatever the credentials are, so only `odoo_db.py preflight` can
#     prove this launch will get past its first connection.
#   - The generated odoo.conf goes under the Tier-1 state root
#     ($ODOO_AI_HOME/conf/), never $ODOO_RC and never a project-committed or
#     default odoo.conf; no project files are mutated.
#   - No sudo. docker mode uses `docker compose` (must already be installed).
#
# CONFIG:
#   ODOO_AI_HOME       machine-global dir     ${ODOO_AI_HOME:-$HOME/.odoo-ai}
#   ODOO_AI_INSTANCES  full-path override for instances.toml
#   ODOO_BIN           path to odoo-bin (source mode). Auto-detected from
#                      the 'core' addons_path entry if unset.
#   SPINUP_TIMEOUT     poll timeout seconds (default 120).
#   SPINUP_STOP_GRACE  seconds to wait for a failed spin-up's process group to
#                      exit on SIGTERM before escalating to a group SIGKILL
#                      (default 10; mirrors allocator.py _stop_group's bound).
#   ODOO_AI_ALLOCATOR  path to allocator.py (default ../lib/allocator.py). Set it
#                      empty to skip shared-lease registration (plain spin-up).
#   INST_RUN_ID        the caller's session/run id (P5.5) - when set, threaded
#                      into _register_shared's `allocator.py acquire --mode
#                      shared` call as --run-id, so the shared lease is
#                      owner-stamped and can no longer be foreign-bare-dropped.
#                      Unset -> the shared lease stays unowned (back-compat).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# instances.toml is machine-global; resolve it (global-wins) via the shared helper.
# shellcheck source=../lib/resolve_instances.sh
source "$SCRIPT_DIR/../lib/resolve_instances.sh"
# Resource-limit SSOT (Problem 1 hardening) - resolves limit_memory_hard/soft +
# limit_time_real for the generated [options] conf block below (A2 - a
# long-running listener, unlike 55-instance-ops.sh's --stop-after-init build
# path). Policy: snippets/odoo-bin-resource-limits.md.
# shellcheck source=../lib/resource_limits.sh
source "$SCRIPT_DIR/../lib/resource_limits.sh"
# The memory-capped launcher: the server below runs in a scope of its own, so a memory kill takes
# the server down alone, never the session that started it.
_RUN_BOUNDED_SH="$SCRIPT_DIR/../lib/run_bounded.sh"
# Postgres client dispatch (pg_run_client) + db_run_mode vocabulary SSOT.
# shellcheck source=../lib/pg_mode.sh
source "$SCRIPT_DIR/../lib/pg_mode.sh"
# Tier-1 run-artifact reclamation SSOT - odoo_ai_state_root (the ONE spelling of
# the state root) plus the single lease-guarded sweeper
# (prune_stale_run_artifacts), shared with 55-instance-ops.sh. This script is one
# of the sweeper's TWO named callers: cmd_apply sweeps $ODOO_AI_HOME/conf/ on
# every spin-up, just before it writes this instance's conf.
# shellcheck source=../lib/state_reclaim.sh
source "$SCRIPT_DIR/../lib/state_reclaim.sh"
# The launcher's checkout facts (odoo_cli_facts: main-port conf key, --dev shape)
# - read from its config.py, the reader shared with 55-instance-ops.sh.
# shellcheck source=../lib/odoo_cli_facts.sh
source "$SCRIPT_DIR/../lib/odoo_cli_facts.sh"
INSTANCES_TOML="$(_resolve_instances)"
INSTANCES_IO="$SCRIPT_DIR/../lib/instances_io.py"
ODOO_DB_PY="$SCRIPT_DIR/../lib/odoo_db.py"
SPINUP_TIMEOUT="${SPINUP_TIMEOUT:-120}"
SPINUP_STOP_GRACE="${SPINUP_STOP_GRACE:-10}"
# SSOT for the "no declared http_port" fallback (P5.9 8069-fallback
# consolidation) - mirrors instances_io.DEFAULT_HTTP_PORT / allocator.py's
# DEFAULT_HTTP_PORT (bash cannot import the Python constant, so this is the
# bash-side twin of the same literal).
DEFAULT_HTTP_PORT=8069

# ---------------------------------------------------------------------------
# arg parse: subcommand first, then optional --version X.Y [exclusive-running
# overrides]
# ---------------------------------------------------------------------------
SUBCMD="${1:-}"
shift || true
VERSION=""
PROFILE=""
# persist: exclusive-running overrides (P5.6) - all empty/0 by default, which
# keeps every existing (persist: shared-running) caller byte-for-byte unchanged.
ARG_EXCLUSIVE=0
ARG_DB_NAME=""
ARG_HTTP_PORT=""
ARG_PORT_KEY=""
ARG_GEVENT_PORT=""
ARG_GEVENT_PORT_KEY=""
# The allocator lease token for an --exclusive spin-up. The caller
# (odoo-instance-ops) acquires the lease, then forwards its token here so this
# script can bind the launched server pid onto that lease (see _bind_exclusive)
# AND so this script can read WHICH TREE that lease reserved (see
# _lease_addons_path / the served-tree resolution in cmd_apply).
ARG_ALLOC_TOKEN=""
# Explicit served-tree override: the addons_path this launch must serve, when
# the caller states it rather than leaving it to the lease/catalog. Highest
# precedence of the three rungs.
ARG_ADDONS_PATH=""
# Server-wide module set (Odoo's --load / `server_wide_modules`). Empty ->
# the conf key is not written and Odoo's own per-series default applies.
ARG_LOAD=""
# 1 = launch with Odoo's developer features (--dev-server). Default 0: no --dev.
ARG_DEV_SERVER=0
while [[ $# -gt 0 ]]; do
    case "$1" in
        --version)
            # Guard: a bare trailing `--version` leaves only 1 arg, so `shift 2`
            # would return 1 and (under set -e) abort the script silently.
            if [[ $# -lt 2 ]]; then
                echo "$(basename "$0") --version requires a value (e.g. --version 17.0)" >&2
                exit 2
            fi
            VERSION="$2"; shift 2 ;;
        --profile)
            if [[ $# -lt 2 ]]; then
                echo "$(basename "$0") --profile requires a value (e.g. --profile minimal)" >&2
                exit 2
            fi
            PROFILE="$2"; shift 2 ;;
        --exclusive)
            ARG_EXCLUSIVE=1; shift ;;
        --db-name)
            [[ $# -ge 2 ]] || { echo "$(basename "$0") --db-name requires a value" >&2; exit 2; }
            ARG_DB_NAME="$2"; shift 2 ;;
        --http-port)
            [[ $# -ge 2 ]] || { echo "$(basename "$0") --http-port requires a value" >&2; exit 2; }
            ARG_HTTP_PORT="$2"; shift 2 ;;
        --port-key)
            [[ $# -ge 2 ]] || { echo "$(basename "$0") --port-key requires a value" >&2; exit 2; }
            ARG_PORT_KEY="$2"; shift 2 ;;
        --gevent-port)
            [[ $# -ge 2 ]] || { echo "$(basename "$0") --gevent-port requires a value" >&2; exit 2; }
            ARG_GEVENT_PORT="$2"; shift 2 ;;
        --gevent-port-key)
            [[ $# -ge 2 ]] || { echo "$(basename "$0") --gevent-port-key requires a value" >&2; exit 2; }
            ARG_GEVENT_PORT_KEY="$2"; shift 2 ;;
        --alloc-token)
            [[ $# -ge 2 ]] || { echo "$(basename "$0") --alloc-token requires a value" >&2; exit 2; }
            ARG_ALLOC_TOKEN="$2"; shift 2 ;;
        --addons-path)
            [[ $# -ge 2 ]] || { echo "$(basename "$0") --addons-path requires a value" >&2; exit 2; }
            ARG_ADDONS_PATH="$2"; shift 2 ;;
        --load)
            [[ $# -ge 2 ]] || { echo "$(basename "$0") --load requires a value" >&2; exit 2; }
            ARG_LOAD="$2"; shift 2 ;;
        --dev-server)
            ARG_DEV_SERVER=1; shift ;;
        --run-id)
            # REFUSED, never accepted-and-ignored. This script records ownership
            # on NO path: the --exclusive path's lease was already owner-stamped
            # by the caller's acquire, and the shared/declared path reads
            # INST_RUN_ID from the environment (see the INST_RUN_ID row in this
            # script's header). Swallowing the flag would let a caller believe it
            # set ownership when it set nothing - the silent no-op class this
            # script exists to refuse. Named explicitly so the refusal teaches
            # the right call instead of the generic "Unknown arg".
            echo "$(basename "$0") --run-id is not used with --exclusive; ownership is recorded by allocator.py acquire --run-id" >&2
            echo "  On the shared/declared path, export INST_RUN_ID instead. This script accepts --run-id on no path." >&2
            exit 2 ;;
        *) echo "Unknown arg: $1" >&2; exit 2 ;;
    esac
done

if [[ "$ARG_DEV_SERVER" == "1" && "$ARG_EXCLUSIVE" != "1" ]]; then
    echo "$(basename "$0") --dev-server needs --exclusive: the shared declared instance serves every reader and never runs with developer features" >&2
    exit 2
fi

# ---------------------------------------------------------------------------
# describe
# ---------------------------------------------------------------------------
cmd_describe() {
    echo "Spin up a declared Odoo instance (source or docker) and wait for a bounded HTTP-200 poll of /web/database/selector (fallback /web/login)"
}

# ---------------------------------------------------------------------------
# TOML reader - emit shell-eval-able KEY=VALUE lines for one instance.
# Delegates to lib/instances_io.py (tomllib on py3.11+, text-scan fallback on
# older Python). Selects by --version, else the highest valid X.Y series.
# ---------------------------------------------------------------------------
_read_instance() {
    # $1 = series (may be empty -> highest valid series).
    # $2 = profile (optional; empty -> match any profile / no-profile items).
    # Prints shell-safe KEY=VALUE lines (values shlex.quote'd) so the caller can
    # `eval` them even when a path contains spaces or shell metacharacters.
    [[ -f "$INSTANCES_TOML" ]] || return 1
    python3 "$INSTANCES_IO" read "$INSTANCES_TOML" "${1:-}" "${2:-}"
}

# ---------------------------------------------------------------------------
# _addons_csv - canonicalize an addons_path string onto the SSOT separator:
#   split with the SSOT splitter (_addons_path_to_array, resolve_instances.sh -
#   tolerates a stray legacy colon) and rejoin on $ADDONS_PATH_SEP. This is the
#   ONLY place THIS file joins an addons path; every consumer here calls it (the
#   identity token, the lease-vs-catalog comparison, the value written into the
#   generated conf), so the separator is never spelled twice inside one script.
#   (55-instance-ops.sh has its own twin, _addons_csv_from - the two scripts do
#   not source each other; the shared SSOT they both call is the splitter.)
# ---------------------------------------------------------------------------
_addons_csv() {
    local -a _ac_arr=()
    _addons_path_to_array _ac_arr "${1:-}"
    (IFS="$ADDONS_PATH_SEP"; echo "${_ac_arr[*]:-}")
}

# Odoo's `--load` flag and its `server_wide_modules` conf key take a COMMA-
# separated MODULE list on every indexed series (verified via OSM cli_help:
# `--load`, "Comma-separated list of server-wide modules", stable 8.0-19.0).
# Same delimiter CHARACTER as addons_path but a DIFFERENT fact - module names,
# not directories - so it carries its own name instead of borrowing
# $ADDONS_PATH_SEP from resolve_instances.sh.
SERVER_WIDE_MODULES_SEP=','

# ---------------------------------------------------------------------------
# _module_list_csv - normalize a caller-supplied server-wide module list: trim
#   each entry, drop empties, rejoin on $SERVER_WIDE_MODULES_SEP. So
#   `--load "mod_a, mod_b,"` reaches the conf as `mod_a,mod_b` instead of asking
#   Odoo to import a module named " mod_b". Prints the EMPTY string when the
#   argument names no module at all - cmd_apply BLOCKs on that rather than
#   writing a key that says nothing.
# ---------------------------------------------------------------------------
_module_list_csv() {
    local -a _mlc_in=() _mlc_out=()
    IFS="$SERVER_WIDE_MODULES_SEP" read -ra _mlc_in <<<"${1:-}"
    local m
    for m in "${_mlc_in[@]:-}"; do
        # Trim leading/trailing whitespace (bash-only, no external tool).
        m="${m#"${m%%[![:space:]]*}"}"
        m="${m%"${m##*[![:space:]]}"}"
        [[ -n "$m" ]] && _mlc_out+=("$m")
    done
    (IFS="$SERVER_WIDE_MODULES_SEP"; echo "${_mlc_out[*]:-}")
}

# ---------------------------------------------------------------------------
# _addons_path_verdict - is this addons_path SERVABLE? Prints one line:
#     ok                       every entry is an existing directory.
#     missing <entries...>      every entry that is absent is an ABSOLUTE path,
#                               so the value states a real tree that is not on
#                               this host (a deleted/moved worktree).
#     malformed <entries...>    at least one absent entry is not even an
#                               absolute path, so the value is not a path list
#                               at all - the signature of a producer that
#                               joined a STRING character-by-character rather
#                               than joining a list of directories.
#   The two failure verdicts are deliberately DISTINCT because they deserve
#   opposite treatment: a real-but-absent tree cannot be substituted (refuse),
#   while a value that is not a path list makes no claim about any tree at all
#   (fall back, loudly). Absoluteness is the discriminator because every
#   addons_path this toolkit produces is absolute (40-instance-profile.sh
#   records absolute checkout paths; allocator.py refuses an override entry
#   that is not an existing directory).
# ---------------------------------------------------------------------------
_addons_path_verdict() {
    local -a _apv=()
    _addons_path_to_array _apv "${1:-}"
    local p missing="" relative=0
    for p in "${_apv[@]:-}"; do
        [[ -n "$p" ]] || continue
        [[ -d "$p" ]] && continue
        missing+="${missing:+ }$p"
        [[ "$p" == /* ]] || relative=1
    done
    if [[ -z "$missing" ]]; then
        echo "ok"
        return 0
    fi
    if (( relative )); then
        echo "malformed $missing"
    else
        echo "missing $missing"
    fi
}

# ---------------------------------------------------------------------------
# _lease_addons_path - the addons_path RESERVED by an allocator lease.
#   $1 = allocator.py path, $2 = lease token. Prints that lease row's
#   `addons_path` (the allocator writes it comma-joined) and returns 0 when the
#   token names a row in the registry; prints nothing and returns NON-ZERO when
#   the registry cannot be read or holds no such token - which cmd_apply treats
#   as "the tree to serve is unresolved" and BLOCKS on, never as "use the
#   catalog row".
#
#   Read-only, and through the allocator's OWN command surface (`list
#   --show-tokens`) rather than by reaching into leases.json: the registry path
#   and schema stay the allocator's business, exactly as _register_shared /
#   _bind_exclusive already do for the write side.
# ---------------------------------------------------------------------------
_lease_field() {
    # $1 = allocator path, $2 = token, $3 = lease field name. Prints the field's
    # value (empty when the row records none); non-zero when the registry cannot
    # be read or carries no such token, which callers must treat as UNRESOLVED
    # and never as "the field is empty".
    local alloc="${1:-}" token="${2:-}" field="${3:-}" registry=""
    [[ -n "$alloc" && -f "$alloc" && -n "$token" && -n "$field" ]] || return 1
    registry="$(python3 "$alloc" list --show-tokens 2>/dev/null)" || return 1
    [[ -n "$registry" ]] || return 1
    printf '%s' "$registry" | python3 -c '
import json, sys
try:
    registry = json.load(sys.stdin)
except Exception:
    sys.exit(1)
for lease in registry.get("leases") or []:
    if lease.get("token") == sys.argv[1]:
        print(lease.get(sys.argv[2]) or "")
        sys.exit(0)
sys.exit(1)
' "$token" "$field"
}

_lease_addons_path() {
    _lease_field "${1:-}" "${2:-}" addons_path
}

_lease_is_unserved_reservation() {
    # $1 = allocator path, $2 = token. Exit 0 when the lease row is readable, NOT parked and
    # records NO server pid - the ordinary first launch, where `resume` can only refuse (exit 3,
    # "not parked") and `bind` is the answer. Non-zero otherwise, INCLUDING an unreadable row:
    # a parked row needs `resume`, and a row that records a pid needs resume's race arbitration
    # (exit 6 when another live server already holds it) - so only a POSITIVE read skips it.
    local alloc="${1:-}" token="${2:-}" registry=""
    [[ -n "$alloc" && -f "$alloc" && -n "$token" ]] || return 1
    registry="$(python3 "$alloc" list --show-tokens --tokens "$token" 2>/dev/null)" || return 1
    [[ -n "$registry" ]] || return 1
    printf '%s' "$registry" | python3 -c '
import json, sys
try:
    registry = json.load(sys.stdin)
except Exception:
    sys.exit(1)
for lease in registry.get("leases") or []:
    if lease.get("token") == sys.argv[1]:
        owner = lease.get("owner") or {}
        sys.exit(0 if lease.get("parked_at") is None and owner.get("pid") is None else 1)
sys.exit(1)
' "$token"
}

_lease_launch_facts() {
    # $1 = allocator path, $2 = token. Prints `<field>=<value>` for each LAUNCH fact the lease row
    # records non-empty - python, odoo_root, db_host, db_user, db_port: the facts the build leg
    # (55-instance-ops.sh) was handed from the same row - and `server_wide_modules=<a,b>` whenever
    # the row carries that key, even empty (an empty list is the lease's real value; a row an older
    # allocator wrote has no key, and the catalog row's value stands). One registry read for all of
    # them. Non-zero when the registry cannot be read or carries no such token.
    local alloc="${1:-}" token="${2:-}" registry=""
    [[ -n "$alloc" && -f "$alloc" && -n "$token" ]] || return 1
    registry="$(python3 "$alloc" list --show-tokens 2>/dev/null)" || return 1
    [[ -n "$registry" ]] || return 1
    printf '%s' "$registry" | python3 -c '
import json, sys
try:
    registry = json.load(sys.stdin)
except Exception:
    sys.exit(1)
for lease in registry.get("leases") or []:
    if lease.get("token") == sys.argv[1]:
        for field in ("python", "odoo_root", "db_host", "db_user", "db_port"):
            value = str(lease.get(field) or "")
            if value and "\n" not in value:
                print("%s=%s" % (field, value))
        if isinstance(lease.get("server_wide_modules"), list):
            mods = [str(m).strip() for m in lease["server_wide_modules"] if str(m).strip()]
            if all("\n" not in m and "," not in m for m in mods):
                print("server_wide_modules=%s" % ",".join(mods))
        sys.exit(0)
sys.exit(1)
' "$token"
}

# ---------------------------------------------------------------------------
# HTTP probe - returns the status code on the given path (000 on connection
# fail). $2 defaults to /web/login for back-compat; callers that care about
# readiness use _probe_ready below instead of calling this directly.
# ---------------------------------------------------------------------------
_http_status() {
    # $1 = port, $2 = path (default /web/login)
    local port="$1" path="${2:-/web/login}"
    curl -s -o /dev/null -w "%{http_code}" "http://localhost:$port$path" 2>/dev/null || echo "000"
}

# ---------------------------------------------------------------------------
# _probe_ready - the deterministic READY signal (docs/reference/
#   INSTANCE-LIFECYCLE-BUILD-CONTRACT.md item 14): the PRIMARY endpoint is
#   /web/database/selector (auth=none, no DB required, reliable v8-v19). ONE
#   curl call per invocation - the bounded retry loop (_poll_until_up) is what
#   provides repeated attempts, so this function never blocks past a single
#   curl connect. Sets _last_ready_status/_last_ready_path in the CALLER's
#   scope (bash dynamic scoping, same pattern as _open_log/_build_db_conn_args
#   elsewhere in this toolkit) so a timeout caller can report the last error.
# ---------------------------------------------------------------------------
_probe_ready() {
    local port="$1"
    _last_ready_path="/web/database/selector"
    _last_ready_status="$(_http_status "$port" "$_last_ready_path")"
    [[ "$_last_ready_status" == "200" ]]
}

# ---------------------------------------------------------------------------
# _probe_ready_fallback - the FALLBACK endpoint /web/login. ONE curl call.
#   Used only as a last resort - see _poll_until_up - for a series/build where
#   /web/database/selector is unavailable; never tried on every iteration
#   (that would double the probe cost of every poll for no benefit, since the
#   primary is reliable v8-v19 - docs/reference/INSTANCE-LIFECYCLE-BUILD-CONTRACT.md item 14).
# ---------------------------------------------------------------------------
_probe_ready_fallback() {
    local port="$1"
    _last_ready_path="/web/login"
    _last_ready_status="$(_http_status "$port" "$_last_ready_path")"
    [[ "$_last_ready_status" == "200" ]]
}

# ---------------------------------------------------------------------------
# Instance-identity attach guard (P2 bootstrap-race BACKSTOP -
#   49-solution-final.md §2.4.2): "the port answers 200" alone is NOT proof
#   that the server behind it is THIS instance - two same-series projects can
#   (in the narrow race window the eager migration in 40-instance-profile.sh
#   shrinks but does not eliminate) end up sharing a declared port before the
#   catalog converges. The launcher records an identity token (a hash of
#   addons_path - unique per project checkout, unlike db_name/series alone)
#   in a small marker file keyed by port under the machine-global runtime dir
#   at the moment it confirms ITS OWN server is up; a later "already up" check
#   compares the port's recorded token against what THIS invocation expects.
#
#   MINIMAL/backstop scope (documented residual, not a registry-schema
#   change): a port with NO recorded marker yet (nothing has ever spun up
#   through this guard, e.g. a pre-existing server, or the very first launch)
#   is treated as a pass-through - it cannot be disproven, so it is allowed,
#   same as before this guard existed. Markers are never actively cleaned up
#   on release/gc/teardown, so a port legitimately repurposed later keeps its
#   old token until the NEXT successful spin-up through this script rewrites
#   it; the failure mode this produces is "an old marker blocks a legitimate
#   reattach until a fresh spin-up rewrites it" - i.e. it fails CLOSED
#   (refuses to treat a mismatched live server as attachable), which is the
#   safe direction for a collision-detection backstop.
#
#   Separator-independence: the token is a hash of a CANONICALIZED addons_path
#   (see _identity_token), so the same real path list always hashes the same
#   regardless of which separator character produced the string - a future
#   wire-format change cannot recur this bug. A marker written before this fix
#   (when this function hashed the raw string with no canonicalization) is
#   still recognised via _identity_token_legacy, a one-time backward-compat
#   bridge _identity_ok checks after the canonical token - see both functions.
# ---------------------------------------------------------------------------
# _served_conf_path <db_name> <port> - the ONE spelling of the generated conf a
#   launch writes (keyed by the instance's db_name + http port, see the conf
#   block in cmd_apply), so the attach path reads the very file the running
#   server was launched with.
_served_conf_path() {
    printf '%s/conf/%s-%s.conf\n' "$(odoo_ai_state_root)" "$1" "$2"
}

_identity_marker_path() {
    # $1 = port. Lives under the SAME machine-global runtime root the
    # allocator/resolver use (_odoo_ai_runtime_dir, sourced from
    # resolve_instances.sh above) - not a new root, not the leases.json schema.
    local dir
    dir="$(_odoo_ai_runtime_dir)/identity" || return 1
    mkdir -p "$dir" 2>/dev/null || true
    printf '%s/%s.token\n' "$dir" "$1"
}

_identity_token() {
    # $1 = addons_path (any separator format). CANONICALIZED before hashing via
    # _addons_csv (this file's one join site - folds a stray legacy colon to the
    # SSOT comma and rejoins on $ADDONS_PATH_SEP): the SAME
    # real path list always hashes to the SAME token no matter which separator
    # character produced the string. This is what makes identity
    # separator-INDEPENDENT for good - a future producer flipping the wire
    # format again (comma<->colon) cannot change any instance's recorded
    # identity, because both forms canonicalize to one string before the hash
    # ever sees it. (A prior version of this function hashed $1 raw, with no
    # canonicalization, which is exactly how instances_io.py's _emit switching
    # from colon- to comma-joining silently changed every recorded token - see
    # _identity_token_legacy below for the one-time bridge that covers markers
    # already written under that raw-hash behavior.)
    local canon
    canon="$(_addons_csv "$1")"
    python3 -c '
import hashlib, sys
print(hashlib.sha256(sys.argv[1].encode()).hexdigest()[:16])
' "$canon"
}

_identity_token_legacy() {
    # $1 = addons_path (any separator format). Reproduces the PRE-FIX token: a
    # raw colon-joined string hashed WITHOUT canonicalization - exactly what
    # this script computed before instances_io.py's _emit silently switched
    # from colon- to comma-joining the value it writes as INST_ADDONS_PATH.
    # Used ONLY by _identity_ok, as a one-time backward-compat bridge so a
    # marker file written by an older checkout of this script is still
    # recognised as the SAME instance instead of a false COLLISION. Every
    # marker _write_identity_marker writes from now on carries the canonical
    # token above, so this legacy path fades out on its own as instances get
    # re-spun-up (same self-healing shape as the rest of this guard).
    local _idtok_paths legacy
    _addons_path_to_array _idtok_paths "$1"
    legacy="$(IFS=':'; echo "${_idtok_paths[*]:-}")"
    python3 -c '
import hashlib, sys
print(hashlib.sha256(sys.argv[1].encode()).hexdigest()[:16])
' "$legacy"
}

_write_identity_marker() {
    # $1 = port, $2 = expected (canonical) token, $3 = db_name (debug context only).
    local path
    path="$(_identity_marker_path "$1")" || return 0
    { printf '%s\n%s\n' "$2" "$3" >"$path"; } 2>/dev/null || true
}

_identity_ok() {
    # $1 = port, $2 = this invocation's expected (canonical) token, $3 = the
    # addons_path this invocation resolved (used ONLY to recompute the LEGACY
    # token below - see _identity_token_legacy). Returns 0 (pass) when no
    # marker is recorded yet (cannot disprove - see the docstring above), the
    # recorded token matches the canonical expected token, OR it matches the
    # legacy (pre-separator-fix) token for the SAME addons_path - a marker
    # written before this fix must not read as a false COLLISION for an
    # unchanged real instance. Returns 1 only on a CONFIRMED mismatch (a live
    # server on this port was launched by this guard for a DIFFERENT project).
    local port="$1" expected="$2" addons_path="$3" path have
    path="$(_identity_marker_path "$port")" || return 0
    [[ -f "$path" ]] || return 0
    have="$(head -n1 "$path" 2>/dev/null || true)"
    [[ -z "$have" || "$have" == "$expected" ]] && return 0
    [[ "$have" == "$(_identity_token_legacy "$addons_path")" ]]
}

# ---------------------------------------------------------------------------
# check
# ---------------------------------------------------------------------------
cmd_check() {
    # Non-zero exit OR empty output from the loader = no instance to check.
    local kv port rc=0
    local _last_ready_status="" _last_ready_path=""
    kv="$(_read_instance "$VERSION" "$PROFILE")" || rc=$?
    [[ "$rc" -eq 0 && -n "$kv" ]] || return 1
    eval "$kv"
    port="${INST_HTTP_PORT:-$DEFAULT_HTTP_PORT}"
    _probe_ready "$port" || return 1
    _identity_ok "$port" "$(_identity_token "${INST_ADDONS_PATH:-}")" "${INST_ADDONS_PATH:-}"
}

# ---------------------------------------------------------------------------
# apply
# ---------------------------------------------------------------------------
_find_odoo_bin() {
    # The shared locator (resolve_instances.sh): $ODOO_BIN, else odoo-bin - or
    # openerp-server on the oldest series - at the addons_path / odoo_root.
    # The addons_path being served decides; the declared odoo_root only fills in.
    _odoo_find_launcher "${INST_ADDONS_PATH:-}" \
        || { [[ -n "${INST_ODOO_ROOT:-}" ]] && _odoo_find_launcher "" "${INST_ODOO_ROOT}"; }
}

_poll_until_up() {
    # $1 = port. BOUNDED-timeout READY poll (docs/reference/
    # INSTANCE-LIFECYCLE-BUILD-CONTRACT.md item 14): repeatedly probe the PRIMARY
    # /web/database/selector endpoint (one curl call per iteration) until it
    # answers 200 or the bound is reached. Only once the primary has exhausted
    # its whole timeout budget without ever answering 200 does this make ONE
    # additional attempt against the FALLBACK /web/login - covering a
    # series/build where the selector route is unavailable, without doubling
    # the probe cost of every iteration for the (reliable v8-v19) common case.
    # Returns 0 on success. On timeout, BLOCKs (returns 1) with the last
    # probe's endpoint + status - it NEVER waits forever and NEVER falls back
    # to tailing a log.
    local port="$1" elapsed=0
    local _last_ready_status="" _last_ready_path=""
    echo "  Polling http://localhost:$port/web/database/selector (fallback /web/login; timeout ${SPINUP_TIMEOUT}s)..."
    while (( elapsed < SPINUP_TIMEOUT )); do
        if _probe_ready "$port"; then
            echo "  ok ready at $_last_ready_path after ${elapsed}s"
            return 0
        fi
        sleep 3
        elapsed=$((elapsed + 3))
    done
    if _probe_ready_fallback "$port"; then
        echo "  ok ready at $_last_ready_path after ${elapsed}s (fallback)"
        return 0
    fi
    echo "  x timed out after ${SPINUP_TIMEOUT}s (last: $_last_ready_path -> ${_last_ready_status:-000})" >&2
    return 1
}

cmd_apply() {
    # The loader (lib/instances_io.py read) prints guidance to STDERR and exits
    # non-zero with EMPTY stdout when no valid instance exists. Capture the exit
    # status separately (`|| rc=$?` keeps `set -e` from aborting here) and treat
    # BOTH a non-zero exit AND empty output as "nothing to spin up" so we never
    # proceed with empty INST_* vars.
    local kv rc=0
    kv="$(_read_instance "$VERSION" "$PROFILE")" || rc=$?
    if [[ "$rc" -ne 0 || -z "$kv" ]]; then
        echo "x No usable Odoo instance found in $INSTANCES_TOML." >&2
        echo "  Declare one first: run the instance-profile step" >&2
        echo "  (40-instance-profile.sh apply) or edit instances.toml by hand." >&2
        return 1
    fi
    eval "$kv"
    # Effective db_name/port: the agent's exclusive-running overrides win when
    # given (P5.6); otherwise this is the declared/shared instance, unchanged.
    local port="${ARG_HTTP_PORT:-${INST_HTTP_PORT:-$DEFAULT_HTTP_PORT}}"
    local db_name="${ARG_DB_NAME:-${INST_DB_NAME:-odoo}}"
    # Gate db_name BEFORE anything else touches it (no file written, no lease
    # acquired, no database created past this point): it keys all THREE
    # artifact-filename families this script and state_reclaim.sh's sweep
    # share (the generated conf below, plus the log/.findings.md pair further
    # down), and nothing downstream validates it. validate_db_name is the ONE
    # gate (lib/state_reclaim.sh) - it prints its own "x BLOCKED: ..." refusal
    # to stderr, so this just propagates the failure.
    validate_db_name "$db_name" || return 1

    # persist: exclusive-running (--exclusive) NEVER falls back to the
    # declared/DEFAULT_HTTP_PORT port - the caller MUST have already acquired
    # its own unique db + pooled port via allocator.py and pass both explicitly.
    # Gate the six-8069-fallbacks class of bug at its source (P5.9): BLOCK
    # loudly here instead of silently converging on the shared port/db.
    if [[ "$ARG_EXCLUSIVE" == "1" ]]; then
        if [[ -z "$ARG_DB_NAME" || -z "$ARG_HTTP_PORT" ]]; then
            echo "" >&2
            echo "x BLOCKED: --exclusive requires --db-name AND --http-port (both allocator-issued)." >&2
            echo "  Refusing to fall back to the declared/\$DEFAULT_HTTP_PORT port for an" >&2
            echo "  exclusive-running spin-up - that would collide with the shared render target." >&2
            echo "  Acquire a pooled port first: allocator.py acquire --mode ephemeral --ports 1" >&2
            echo "  (--ports 2 only under prefork) --run-id <run_id> (see agents/odoo-instance-ops.md operation 1," >&2
            echo "  persist: exclusive-running)." >&2
            return 1
        fi
    fi

    # --gevent-port and --gevent-port-key are a PAIR (P5.6): a series that needs a
    # second listening port (gevent/longpolling) requires BOTH the port AND its
    # resolved conf key to emit that conf line. Half-specifying either one used to
    # degrade silently to "no second listening port" with no error - BLOCK loudly
    # instead, mirroring the --exclusive-without-overrides gate above, so a caller
    # bug is caught here rather than shipping a single-port conf on a series that
    # needs two.
    if [[ ( -n "${ARG_GEVENT_PORT:-}" && -z "${ARG_GEVENT_PORT_KEY:-}" ) || \
          ( -z "${ARG_GEVENT_PORT:-}" && -n "${ARG_GEVENT_PORT_KEY:-}" ) ]]; then
        echo "" >&2
        echo "x BLOCKED: --gevent-port and --gevent-port-key must be given TOGETHER." >&2
        echo "  Got --gevent-port='${ARG_GEVENT_PORT:-}' --gevent-port-key='${ARG_GEVENT_PORT_KEY:-}'." >&2
        echo "  Refusing to silently omit the second listening port - a series that" >&2
        echo "  needs one would otherwise start with no error and no gevent/longpolling" >&2
        echo "  port bound. Pass BOTH (resolve the key via OSM cli_help; see" >&2
        echo "  agents/odoo-instance-ops.md operation 1, persist: exclusive-running)." >&2
        return 1
    fi

    # Register this spin-up as the SHARED, NON-exclusive render target so other
    # sessions discover it (allocator.py query) and gc reclaims it when it dies.
    # Best-effort only: an absent allocator/python degrades to plain spin-up,
    # exactly as before. We register AFTER the server answers (never before), so
    # a failed start leaves NO stale lease and we never need a teardown release.
    # SKIPPED entirely for --exclusive (persist: exclusive-running): that DB is
    # the caller's OWN pre-leased instance, already owned - registering it as a
    # second, SHARED lease would be both redundant and wrong (shared leases are
    # never exclusive-DB, but this DB genuinely is).
    local alloc_py="${ODOO_AI_ALLOCATOR-$SCRIPT_DIR/../lib/allocator.py}"
    # 1 once _bind_exclusive has RESUMED a parked lease (reported as
    # SERVE_RESUMED by _emit_serve_facts); 0 for a first launch or an attach.
    local _serve_resumed=0

    # ---- ONE DATABASE, BOTH LEGS -----------------------------------------
    # An isolated listening instance is built in two legs: `55-instance-ops.sh
    # init` installs the module set into a database and exits, then THIS script
    # launches that SAME database listening. Launching a DIFFERENT name is the
    # false-green shape of that handoff: this script carries no -i/-u, Odoo
    # creates the missing database empty on the spot, the port answers HTTP 200,
    # and every later test/QA/visual pass reports green against code nobody
    # installed. The lease named by --alloc-token records which database was
    # reserved and built, so a disagreement is decidable here - refuse before
    # anything is launched or written. Only a POSITIVE read acts: an unreadable
    # lease is already the served-tree resolution's refusal below (one cause,
    # one message), and a row recording no db_name makes no claim to check.
    if [[ -n "${ARG_ALLOC_TOKEN:-}" && -n "${ARG_DB_NAME:-}" ]]; then
        local _lease_db=""
        if _lease_db="$(_lease_field "$alloc_py" "$ARG_ALLOC_TOKEN" db_name)" \
           && [[ -n "$_lease_db" && "$_lease_db" != "$ARG_DB_NAME" ]]; then
            echo "" >&2
            echo "x BLOCKED: --db-name does not match the database this lease reserved." >&2
            echo "  --db-name:        ${ARG_DB_NAME}" >&2
            echo "  lease db_name:    ${_lease_db}" >&2
            echo "  Token:            ${ARG_ALLOC_TOKEN}" >&2
            echo "  NOTHING was launched. This script installs no modules, so launching the" >&2
            echo "  other name would serve a database Odoo creates EMPTY on the spot while the" >&2
            echo "  port still answers HTTP 200 - green against code nobody installed. Pass the" >&2
            echo "  db name the build leg used (the acquire's \$ALLOC_DB_NAME), or the token of" >&2
            echo "  the lease that actually holds this database." >&2
            return 1
        fi
    fi
    # ---- THE LEASE'S OWN INTERPRETER AND CLUSTER --------------------------
    # The catalog row read above is chosen by series (+ --profile when given);
    # on a series declaring several profiles, a caller that omits --profile gets
    # the FIRST row - another venv than the one the build leg used. The lease
    # named by --alloc-token recorded the python / odoo_root / Postgres
    # coordinates it was acquired with, and 55-instance-ops.sh built from
    # exactly those, so they outrank the catalog row here: the listening leg
    # runs the same interpreter against the same cluster as the build leg. A
    # field the row does not record leaves the catalog value in place; an
    # unreadable lease is the served-tree resolution's refusal below.
    if [[ -n "${ARG_ALLOC_TOKEN:-}" ]]; then
        local _lf_line _lf_key _lf_val
        while IFS= read -r _lf_line; do
            _lf_key="${_lf_line%%=*}"; _lf_val="${_lf_line#*=}"
            case "$_lf_key" in
                python) INST_PYTHON="$_lf_val" ;;
                odoo_root) INST_ODOO_ROOT="$_lf_val" ;;
                server_wide_modules) INST_SERVER_WIDE_MODULES="$_lf_val" ;;
                db_host) INST_DB_HOST="$_lf_val" ;;
                db_user) INST_DB_USER="$_lf_val" ;;
                db_port) INST_DB_PORT="$_lf_val" ;;
            esac
        done < <(_lease_launch_facts "$alloc_py" "$ARG_ALLOC_TOKEN" 2>/dev/null || true)
    fi

    _alloc_diag_target() {
        # The ONE place this script resolves where an allocator call's STDERR is
        # kept - the Tier-1 log the SessionEnd hook appends to too
        # (hooks/session-end-gc.sh ALLOC_DIAG_BASENAME carries the full rationale,
        # incl. why `allocator-reclaimed.jsonl` does not already cover it and why
        # this stream must NOT be passed through to this script's own stderr: a
        # best-effort warning printed one line before `ok Odoo ... is up` reads as
        # a spin-up failure to the agent parsing this output).
        # /dev/null is the fallback on every failure rung, and the writability
        # probe is load-bearing: `mkdir -p` succeeds on an existing-but-unwritable
        # dir, and a redirect bash cannot open makes it skip the command outright -
        # which would trade a lost log line for a lost lease operation.
        local _diag_log
        _diag_log="$(odoo_ai_state_root)/logs/allocator-stderr.log"
        if mkdir -p "${_diag_log%/*}" 2>/dev/null && ( : >>"$_diag_log" ) 2>/dev/null; then
            printf '%s\n' "$_diag_log"
        else
            printf '%s\n' /dev/null
        fi
    }
    _register_shared() {
        # $1 = optional live server pid. The pid is recorded only when it is
        # still alive, so a concurrent loser (whose odoo-bin lost the port bind
        # and exited) cannot overwrite the live winner's pid. drop_on_release is
        # always False on a shared lease, so gc never drops the declared DB.
        #
        # OUTCOME IS REPORTED, never swallowed: on success SHARED_LEASE_TOKEN=
        # <token> is printed on stdout; on any refusal SHARED_LEASE_TOKEN= is
        # printed EMPTY, SHARED_LEASE_ERROR=<reason> names why, and a loud
        # `x WARNING` line goes to stderr. The spin-up itself still succeeds -
        # the server IS up - but a caller can no longer mistake an unregistered
        # render server (invisible to `query`, to gc and to the teardown gate)
        # for a registered one.
        [[ -n "$alloc_py" && -f "$alloc_py" ]] || return 0
        # The series is REQUIRED by acquire (exit 2 SERIES_REQUIRED - nothing is
        # picked for it). INST_SERIES is the catalog row's own series; the
        # --version this run was asked for is the fallback for a row that
        # declares none. Neither -> refuse loudly instead of calling acquire.
        local _series="${INST_SERIES:-$VERSION}"
        if [[ -z "$_series" ]]; then
            echo "SHARED_LEASE_TOKEN="
            echo "SHARED_LEASE_ERROR=series-unresolved"
            echo "x WARNING: the shared lease was NOT registered - the catalog row declares no series and no --version was given, so acquire cannot name one. The server is up but unleased: other sessions cannot discover it and nothing will reclaim it. Pass --version X.Y." >&2
            return 0
        fi
        local args=(acquire --series "$_series" --mode shared
                    --port "$port" --db-name "$db_name")
        [[ -n "${INST_PROFILE:-}" ]] && args+=(--profile "${INST_PROFILE}")
        # P5.5: owner-stamp the shared lease with the caller's run id (sourced
        # from INST_RUN_ID, the same INST_* convention every other field here
        # follows) so a foreign session can no longer bare-drop it. Unset ->
        # the lease stays unowned, exactly as before (back-compat) - but that is
        # now STATED rather than implied: `acquire` refuses an ownerless lease
        # unless the caller says it means one, because an unowned lease is
        # invisible to any run's audit and only a human can reap it. A shared
        # lease is the one shape that legitimately outlives its acquirer (many
        # readers across sessions; `drop_on_release` is false), so declaring it
        # here is correct - it is not a workaround for a missing id.
        if [[ -n "${INST_RUN_ID:-}" ]]; then
            args+=(--run-id "${INST_RUN_ID}")
        else
            args+=(--allow-unowned)
        fi
        if [[ -n "${1:-}" ]] && kill -0 "$1" 2>/dev/null; then
            args+=(--pid "$1")
        fi
        # acquire reclaims nothing implicitly any more, but it CAN take capacity
        # from provably-dead leases (allocator.py "RECLAMATION"), and every
        # reclamation is reported on its STDERR - so that stream is APPENDED to
        # the Tier-1 log the SessionEnd hook writes too (see _alloc_diag_target
        # for where it goes and why it must not reach this script's own stderr).
        # STDOUT is the shell KEY=VALUE protocol: captured, and only the token is
        # relayed, as SHARED_LEASE_TOKEN.
        local _diag _out="" _rc=0 _token=""
        _diag="$(_alloc_diag_target)"
        _out="$(python3 "$alloc_py" "${args[@]}" 2>>"$_diag")" || _rc=$?
        _token="$(printf '%s\n' "$_out" | sed -n 's/^ALLOC_TOKEN=//p' | head -n 1)"
        _token="${_token//\'/}"
        if [[ "$_rc" -ne 0 || -z "$_token" ]]; then
            echo "SHARED_LEASE_TOKEN="
            echo "SHARED_LEASE_ERROR=acquire-exit-${_rc}"
            echo "x WARNING: the shared lease was NOT registered - allocator.py acquire --mode shared exited ${_rc} (series ${_series}). The server is up but unleased. The allocator's reason is in ${_diag}." >&2
            return 0
        fi
        echo "SHARED_LEASE_TOKEN=${_token}"
    }

    _bind_exclusive() {
        # $1 = the live server pid. For an --exclusive spin-up the lease was
        # already acquired by the caller (odoo-instance-ops) and its token
        # forwarded via --alloc-token; bind the just-launched server pid onto THAT
        # lease so `allocator.py release`/`gc` can stop the whole process group
        # (master + workers + gevent/longpolling + the reload watcher of a developer server) BEFORE dropping
        # the DB, instead of leaking a listening server against a dropped DB.
        # Same liveness guard as _register_shared: only record a pid that kill -0
        # confirms alive, so a fast-failing server never binds a dead pid.
        # A PARKED lease takes `resume`, not `bind`: resume is the ATOMIC
        # compare-and-set that also DELETES the park budget, so the revived
        # instance is judged by the owner-pid arms again instead of staying
        # governed by park_ttl_s (a live server whose only governor is a park
        # budget gets its database dropped under it when that budget lapses).
        # `resume` exits 3 - and ONLY 3 - for "not parked, and no live server
        # holds this lease either", which is the ordinary first spin-up, so that
        # one code is the branch back to `bind`.
        #
        # THE INVARIANT THIS FUNCTION OWNS: no path may end with a LIVE server
        # the teardown gate cannot see. Every other non-zero resume code is a
        # real refusal (the database was dropped while parked, the pid is not
        # corroborated as this lease's server, another caller won the resume
        # race) and leaves the lease carrying `parked_at` - which
        # hooks/enforce-teardown.sh skips as "already parked, leaks no RAM". A
        # server left running behind that row is therefore invisible to the ONE
        # gate that blocks RAM leaks. So this function STOPS THE PROCESS GROUP IT
        # WAS JUST HANDED and FAILS the spin-up: the lease stays exactly as it
        # was (parked, holding its database, filestore and ports), nothing was
        # consumed, and the caller gets a refusal instead of a false success.
        # Never downgrade this to a warning that falls through.
        [[ -n "$alloc_py" && -f "$alloc_py" ]] || return 0
        [[ -n "${ARG_ALLOC_TOKEN:-}" ]] || return 0
        # `resume`'s STDERR is KEPT, not discarded: its refusals are the only
        # account of WHY a resume was refused, and the exit code alone does not
        # name the database or the winning pid. Same target as _register_shared's.
        if [[ -n "${1:-}" ]] && kill -0 "$1" 2>/dev/null; then
            local _resume_rc=0 _diag
            _diag="$(_alloc_diag_target)"
            # A first launch on a fresh reservation skips `resume`: it could only answer exit 3
            # ("not parked") and log a REFUSING line into the allocator stderr log on every
            # ordinary serve - noise that buries the refusals that matter. Exit 3 is exactly the
            # branch to `bind`, so the outcome is unchanged (_lease_is_unserved_reservation).
            if _lease_is_unserved_reservation "$alloc_py" "${ARG_ALLOC_TOKEN}"; then
                _resume_rc=3
            else
                python3 "$alloc_py" resume "${ARG_ALLOC_TOKEN}" --pid "$1" >/dev/null 2>>"$_diag" \
                    || _resume_rc=$?
            fi
            if [[ "$_resume_rc" -eq 0 ]]; then
                _serve_resumed=1
            elif [[ "$_resume_rc" -eq 3 ]]; then
                python3 "$alloc_py" bind "${ARG_ALLOC_TOKEN}" --pid "$1" >/dev/null 2>>"$_diag" || true
            elif [[ "$_resume_rc" -ne 0 ]]; then
                echo "" >&2
                echo "x BLOCKED: the allocator REFUSED to resume this parked lease (resume exit $_resume_rc)." >&2
                echo "  The server this run just launched has been STOPPED (whole process group) and" >&2
                echo "  NOTHING is left running: a live server behind a lease still marked \`parked_at\`" >&2
                echo "  is invisible to the SubagentStop teardown gate, which skips parked rows." >&2
                echo "  The lease is UNCHANGED - still parked, still holding its database, filestore" >&2
                echo "  and ports. Read the allocator's refusal (stderr log named by" >&2
                echo "  snippets/state-root-resolution.md), then act on the exit code:" >&2
                echo "    5 - the database was dropped while the lease was parked: \`allocator.py" >&2
                echo "        release <token>\` cleans the lease up, then build a fresh instance." >&2
                echo "    6 - another caller already resumed this lease and its server is running:" >&2
                echo "        serve this lease again (instance_serve with the same lease_token, or" >&2
                echo "        this apply with the same arguments): it attaches to that server. If it" >&2
                echo "        keeps refusing, park the lease (lease_park) and serve it again." >&2
                echo "    4 - ownership of the launched pid could not be corroborated, or the lease" >&2
                echo "        was parked on another host: report it, do not retry blindly." >&2
                echo "    1 - --alloc-token names no lease: re-read the token from the acquire." >&2
                _stop_group_local "$1"
                return 1
            fi
        fi
    }

    _emit_serve_facts() {
        # $1 = attached|launched, $2 = the launched server pid (empty when this
        # run attached to a server it did not start, or launched via docker).
        # The machine-readable result of a successful apply - one KEY=value per
        # line on stdout, the same channel as LOG_PATH / SERVED_ADDONS_PATH - so
        # a caller reads the outcome instead of parsing the `ok ...` prose.
        echo "SERVE_STATE=$1"
        echo "SERVE_HTTP_PORT=$port"
        echo "SERVE_URL=http://localhost:$port"
        echo "SERVER_PID=${2:-}"
        echo "SERVE_RESUMED=${_serve_resumed}"
        # Whether the server runs with developer features, from the conf its
        # launch wrote (the marker is the ONE record; absent conf = unknown).
        local _sf_conf
        _sf_conf="$(_served_conf_path "$db_name" "$port")"
        if [[ -f "$_sf_conf" ]]; then
            if grep -q '^# developer_server = 1$' "$_sf_conf" 2>/dev/null; then
                echo "SERVE_DEVELOPER_SERVER=1"
            else
                echo "SERVE_DEVELOPER_SERVER=0"
            fi
        fi
    }

    _stop_group_local() {
        # $1 = the group-leader pid (pgid == pid). Tear down the WHOLE
        # process group of a FAILED spin-up - master + HTTP workers + cron +
        # gevent/longpolling + any --dev watchdog - not just the leader. Mirrors
        # allocator.py _stop_group's pattern: SIGTERM the group, wait a bounded
        # grace, then escalate to a group SIGKILL; fall back to a single-pid
        # signal when the group id cannot be resolved (getpgid-equivalent fails).
        # Replaces the old bare `kill <pid>` (SIGTERM-only, leader-only), which
        # left forked children running against a DB the caller may then drop.
        local pid="${1:-}"
        [[ -n "$pid" ]] || return 0
        local pgid
        pgid="$(ps -o pgid= -p "$pid" 2>/dev/null | tr -d ' ')"
        # Graceful SIGTERM: prefer the group (negative pgid), fall back to the pid.
        if [[ -n "$pgid" ]]; then
            kill -TERM "-${pgid}" 2>/dev/null || kill -TERM "$pid" 2>/dev/null || true
        else
            kill -TERM "$pid" 2>/dev/null || true
        fi
        # Bounded wait for the leader to exit (poll the leader pid, like _stop_group).
        local waited=0
        while (( waited < SPINUP_STOP_GRACE )); do
            kill -0 "$pid" 2>/dev/null || return 0
            sleep 1
            waited=$((waited + 1))
        done
        # Escalate: SIGKILL the group (fall back to the single pid).
        if [[ -n "$pgid" ]]; then
            kill -KILL "-${pgid}" 2>/dev/null || kill -KILL "$pid" 2>/dev/null || true
        else
            kill -KILL "$pid" 2>/dev/null || true
        fi
    }

    # ---- WHICH TREE does this launch serve? ------------------------------
    # The catalog row is a STATIC declaration of the PRINCIPAL checkout. A
    # caller that acquired its lease with `allocator.py acquire
    # --addons-path-override <worktree list>` is serving a DIFFERENT tree, and
    # the LEASE is where that decision is recorded - so the lease outranks the
    # catalog here. Getting it wrong is silent in the one direction that
    # destroys the result: the server comes up, the port answers 200, and every
    # test run, QA acceptance pass and visual check goes GREEN against code
    # that is not the code under verification.
    #
    # Precedence, highest first:
    #   1. --addons-path <list>  - the caller states the tree explicitly.
    #   2. the BOUND LEASE named by --alloc-token (its `addons_path`). No extra
    #      flag: a lease acquired against a worktree exists precisely so the
    #      launch serves that worktree, and an override the caller must
    #      remember to re-pass is an override that gets forgotten.
    #   3. the catalog row (INST_ADDONS_PATH) - the declared/shared default;
    #      with no lease and no argument this is byte-for-byte the old behavior.
    # The resolved value REPLACES INST_ADDONS_PATH, so every downstream
    # consumer - the instance-identity token, _find_odoo_bin, the generated
    # conf - reads ONE resolved value and there is no second spelling to drift.
    local _catalog_addons _served_addons _served_from="catalog"
    _catalog_addons="$(_addons_csv "${INST_ADDONS_PATH:-}")"
    _served_addons="$_catalog_addons"
    if [[ -n "${ARG_ADDONS_PATH:-}" ]]; then
        # An explicitly stated tree is checked before anything is launched: a
        # mistyped path would otherwise start a server that finds no module
        # there and reports the resulting emptiness as a code problem. Same rule
        # allocator.py applies to --addons-path-override, applied at the other
        # end of the same handoff.
        local _arg_verdict
        _arg_verdict="$(_addons_path_verdict "$ARG_ADDONS_PATH")"
        if [[ "$_arg_verdict" != "ok" ]]; then
            echo "" >&2
            echo "x BLOCKED: --addons-path names entries that are not existing directories." >&2
            echo "  Not found: ${_arg_verdict#* }" >&2
            echo "  Given: ${ARG_ADDONS_PATH}" >&2
            echo "  NOTHING was launched. Serving a tree that is not there produces a server" >&2
            echo "  with no modules under it, which reads as broken code rather than as a" >&2
            echo "  mistyped path." >&2
            return 1
        fi
        _served_addons="$ARG_ADDONS_PATH"
        _served_from="argument"
    elif [[ -n "${ARG_ALLOC_TOKEN:-}" ]]; then
        local _lease_addons="" _lease_rc=0
        _lease_addons="$(_lease_addons_path "$alloc_py" "$ARG_ALLOC_TOKEN")" || _lease_rc=$?
        if (( _lease_rc != 0 )); then
            # The caller HOLDS a lease but this run cannot read which tree it
            # reserved, so the two candidate trees cannot be told apart. A loud
            # refusal is strictly better than a quiet wrong tree: nothing is
            # launched, no conf is written, and the caller learns immediately.
            echo "" >&2
            echo "x BLOCKED: --alloc-token names a lease this run cannot read, so WHICH TREE" >&2
            echo "  to serve is unresolved. NOTHING was launched." >&2
            echo "  Token: ${ARG_ALLOC_TOKEN}" >&2
            echo "  Probed with: python3 '${alloc_py}' list --show-tokens" >&2
            echo "  A lease acquired with --addons-path-override reserves a DIFFERENT tree" >&2
            echo "  than the instances.toml catalog row ('${_catalog_addons}'). Serving the" >&2
            echo "  catalog row here would launch the WRONG checkout while every test, QA" >&2
            echo "  pass and visual check still reported green - so this refuses instead of" >&2
            echo "  guessing. Fix: re-acquire the lease and pass the token it printed, keep" >&2
            echo "  \$ODOO_AI_HOME pointing at the state root that acquire used, or state the" >&2
            echo "  tree explicitly with --addons-path <list>." >&2
            return 1
        fi
        # A lease row that records NO addons_path (a pre-override or hand-written
        # row) makes no statement about the tree - the catalog row stands, and
        # SERVED_ADDONS_SOURCE below says so out loud.
        if [[ -n "$_lease_addons" ]]; then
            _lease_addons="$(_addons_csv "$_lease_addons")"
            local _lease_verdict="ok"
            # A lease that AGREES with the catalog row needs no check: the two
            # rungs name the same tree, so honouring the lease cannot change
            # what is served, and a check here would newly refuse catalogs that
            # have always been allowed to name a not-yet-created directory.
            if [[ "$_lease_addons" != "$_catalog_addons" ]]; then
                _lease_verdict="$(_addons_path_verdict "$_lease_addons")"
            fi
            case "$_lease_verdict" in
                ok)
                    _served_addons="$_lease_addons"
                    _served_from="lease"
                    ;;
                missing*)
                    # The lease names a REAL tree that is not on this host. The
                    # catalog row is NOT a substitute for it - that substitution
                    # is exactly the wrong-tree green this resolution exists to
                    # end - so refuse before launching anything.
                    echo "" >&2
                    echo "x BLOCKED: the lease reserves an addons_path that is not on this host, so" >&2
                    echo "  WHICH TREE to serve is unresolved. NOTHING was launched." >&2
                    echo "  Lease addons_path:   ${_lease_addons}" >&2
                    echo "  Not found:           ${_lease_verdict#* }" >&2
                    echo "  Catalog addons_path: ${_catalog_addons}" >&2
                    echo "  The catalog row is NOT a substitute: serving it would launch a" >&2
                    echo "  DIFFERENT checkout than the one this lease was acquired for, and every" >&2
                    echo "  test, QA pass and visual check would still report green. Restore the" >&2
                    echo "  tree the lease names, re-acquire the lease against a tree that exists," >&2
                    echo "  or state the tree explicitly with --addons-path <list>." >&2
                    return 1
                    ;;
                *)
                    # malformed: the row is not a path list at all, so it makes
                    # no claim about any tree and cannot be served. The catalog
                    # row stands - and SERVED_ADDONS_SOURCE below reports
                    # `catalog`, so no caller is told it got the lease's tree.
                    echo "" >&2
                    echo "  Warning: the lease's recorded addons_path is not a directory list, so it" >&2
                    echo "  states no tree to serve; SERVING THE CATALOG ROW instead." >&2
                    echo "  Lease addons_path:   ${_lease_addons}" >&2
                    echo "  Not even paths:      ${_lease_verdict#* }" >&2
                    echo "  Catalog addons_path: ${_catalog_addons}" >&2
                    echo "  Verify the served tree from SERVED_ADDONS_PATH/SERVED_ADDONS_SOURCE" >&2
                    echo "  below before trusting this instance, and pass --addons-path <list> to" >&2
                    echo "  state the tree explicitly." >&2
                    ;;
            esac
        fi
    fi
    INST_ADDONS_PATH="$(_addons_csv "$_served_addons")"

    # Server-wide modules (Odoo's --load / `server_wide_modules`). Resolved
    # once here (header: SERVER-WIDE MODULES); the conf line below is the only
    # writer.
    local _served_load=""
    if [[ -z "${ARG_LOAD:-}" && "${INST_RUN_MODE:-source}" == "docker" ]]; then
        # A compose-launched server reads no conf this script writes (see the
        # docker refusal below), so a declared set cannot be applied here.
        if [[ -n "${INST_SERVER_WIDE_MODULES:-}" ]]; then
            echo "  Warning: run_mode=docker - the declared server_wide_modules" >&2
            echo "  (${INST_SERVER_WIDE_MODULES}) are NOT applied by this step; declare them" >&2
            echo "  in the compose file's Odoo command (--load)." >&2
        fi
    elif [[ -z "${ARG_LOAD:-}" ]]; then
        local _sw_out="" _sw_rc=0
        _sw_out="$(python3 "$INSTANCES_IO" server-wide \
            --declared "${INST_SERVER_WIDE_MODULES:-}" \
            --odoo-root "${INST_ODOO_ROOT:-}" \
            --addons-path "${INST_ADDONS_PATH:-}")" || _sw_rc=$?
        if [[ "$_sw_rc" -ne 0 ]]; then
            echo "SERVE_REFUSED=SERVER_WIDE_CORE_UNKNOWN"
            echo "" >&2
            echo "x BLOCKED: server_wide_modules (${INST_SERVER_WIDE_MODULES:-}) are declared, but" >&2
            echo "  Odoo's core --load default could not be read from the checkout" >&2
            echo "  (odoo_root '${INST_ODOO_ROOT:-}', addons_path '${INST_ADDONS_PATH:-}')." >&2
            echo "  The set REPLACES Odoo's default, so it is never guessed. Declare the" >&2
            echo "  instance's odoo_root (/odoo-ai-agents:odoo-setup), then retry." >&2
            return 1
        fi
        _served_load="$(printf '%s\n' "$_sw_out" | sed -n 's/^SERVER_WIDE_MODULES=//p' | tr -d "'")"
    elif [[ -n "${ARG_LOAD:-}" ]]; then
        _served_load="$(_module_list_csv "$ARG_LOAD")"
        if [[ -z "$_served_load" ]]; then
            echo "" >&2
            echo "x BLOCKED: --load names no module ('${ARG_LOAD}')." >&2
            echo "  Refusing to launch with an EMPTY server-wide module set: a caller that" >&2
            echo "  resolved a server-wide module and then silently got Odoo's default is" >&2
            echo "  exactly the drop this passthrough exists to prevent. Pass a" >&2
            echo "  comma-separated module list, or omit --load to accept Odoo's default." >&2
            return 1
        fi
    fi

    if [[ "$ARG_DEV_SERVER" == "1" && "${INST_RUN_MODE:-source}" == "docker" ]]; then
        echo "SERVE_REFUSED=DEV_SERVER_UNSUPPORTED"
        echo "" >&2
        echo "x BLOCKED: --dev-server cannot be honoured with run_mode=docker: a compose-launched" >&2
        echo "  server runs the command line of its compose file. Nothing was launched." >&2
        return 1
    fi

    # run_mode=docker cannot honour EITHER of the two facts above: the conf this
    # script generates is only handed to odoo-bin on the source path, so a
    # compose-launched server serves whatever its own compose file mounts and
    # loads. Claiming a served tree it does not serve would re-create the same
    # silent wrong-tree green, so refuse before `docker compose up` (an explicit
    # --load only; the resolved set is never computed for docker, see above).
    if [[ "${INST_RUN_MODE:-source}" == "docker" ]] \
            && { [[ "$INST_ADDONS_PATH" != "$_catalog_addons" ]] || [[ -n "$_served_load" ]]; }; then
        echo "" >&2
        echo "x BLOCKED: run_mode=docker cannot honour a served-tree override." >&2
        echo "  Resolved addons_path ($_served_from): ${INST_ADDONS_PATH}" >&2
        echo "  Catalog addons_path:                  ${_catalog_addons}" >&2
        echo "  server_wide_modules requested:        ${_served_load:-<none>}" >&2
        echo "  This step only generates an odoo.conf for the SOURCE run mode; a" >&2
        echo "  compose-launched server serves whatever its compose file mounts, so" >&2
        echo "  honouring the override here is impossible and reporting it would be a" >&2
        echo "  lie. Declare the tree in the compose file, or run this instance in" >&2
        echo "  run_mode=source." >&2
        return 1
    fi

    # A call's own memory cap reaches only a server this script launches itself: compose owns the
    # command line and the limits of a docker one.
    if [[ "${INST_RUN_MODE:-source}" == "docker" && -n "${ODOO_AI_CALL_MEMORY_HARD:-}" ]]; then
        echo "SERVE_REFUSED=MEMORY_CAP_UNSUPPORTED"
        echo "x BLOCKED: run_mode=docker cannot apply a per-call memory cap; set the limit in the compose file." >&2
        return 1
    fi

    # Make the served tree OBSERVABLE. Same stdout KEY=value channel this
    # command already uses for LOG_PATH, so a caller verifies what was served
    # without parsing Odoo's own `addons paths: [...]` startup log line.
    # Emitted BEFORE the "already up" pre-check below, so it is present on every
    # successful path - attach as well as fresh launch. An EMPTY
    # SERVED_SERVER_WIDE_MODULES means no key is written and Odoo's own
    # per-series default applies (nothing is fabricated here).
    echo "SERVED_ADDONS_PATH=${INST_ADDONS_PATH}"
    echo "SERVED_ADDONS_SOURCE=${_served_from}"
    echo "SERVED_SERVER_WIDE_MODULES=${_served_load}"

    local _last_ready_status="" _last_ready_path=""
    # Instance-identity token this invocation EXPECTS to see recorded on
    # $port (see the guard block above _probe_ready_fallback). Computed once
    # here and reused both by the "already up" pre-check below and by the
    # marker write after a fresh launch succeeds.
    local _id_expected
    _id_expected="$(_identity_token "${INST_ADDONS_PATH:-}")"
    local _up=""
    _probe_ready "$port" && _up=1
    if [[ -z "$_up" ]]; then
        # About to launch: wait until the host has memory for one more server
        # (lib/memory_admission.py). A host that cannot run the waiter launches at once.
        local _wait_out="" _wait_rc=0
        _wait_out="$(python3 "$SCRIPT_DIR/../lib/memory_admission.py" wait --kind serve --holder-pid "$$")" \
            || _wait_rc=$?
        if [[ "$_wait_rc" -eq 3 ]]; then
            echo "SERVE_REFUSED=CANCELLED"
            echo "x cancelled while waiting for memory; nothing was launched." >&2
            return 1
        fi
        if [[ -n "$_wait_out" ]]; then
            printf '%s\n' "$_wait_out"
            # Another caller may have started this very instance while this one waited.
            if [[ "$_wait_out" != *"MEMORY_WAITED_S=0"* ]] && _probe_ready "$port"; then
                _up=1
            fi
        fi
    fi
    if [[ -n "$_up" ]]; then
        if _identity_ok "$port" "$_id_expected" "${INST_ADDONS_PATH:-}"; then
            [[ "$ARG_EXCLUSIVE" != "1" ]] && _register_shared
            local _running_conf
            _running_conf="$(_served_conf_path "$db_name" "$port")"
            if [[ -f "$_running_conf" ]]; then
                echo "RUNNING_SERVER_WIDE_MODULES=$(sed -n 's/^server_wide_modules = //p' "$_running_conf" | tail -n 1)"
                echo "RUNNING_LIMIT_MEMORY_HARD=$(sed -n 's/^limit_memory_hard = //p' "$_running_conf" | tail -n 1)"
            fi
            _emit_serve_facts attached ""
            echo "ok Instance ${INST_SERIES} already up at http://localhost:$port$_last_ready_path"
            return 0
        fi
        echo "" >&2
        echo "x COLLISION: port $port answers HTTP 200, but its recorded instance-identity" >&2
        echo "  does NOT match this project's addons_path. A DIFFERENT Odoo server (most" >&2
        echo "  likely another project/session caught in the P2 bootstrap-race window - see" >&2
        echo "  snippets/instance-handle-contract.md) is bound to this port. Refusing to" >&2
        echo "  treat it as this instance being up - investigate before retrying, or" >&2
        echo "  declare a distinct http_port for this project." >&2
        return 1
    fi

    # Tracked so a poll timeout can kill the orphaned process instead of leaking
    # a port-holding Odoo. The conf itself needs no teardown: it lives at a
    # deterministic path under the Tier-1 state root ($ODOO_AI_HOME/conf/), keyed
    # by this instance's db_name + http port, so the next attempt overwrites it
    # rather than adding to a pile.
    local run_mode="${INST_RUN_MODE:-source}"
    local odoo_pid="" conf=""

    case "$run_mode" in
        docker)
            if ! command -v docker >/dev/null 2>&1; then
                echo "x run_mode=docker but 'docker' not found in PATH." >&2
                return 1
            fi
            echo "  Starting via 'docker compose up -d' in $PWD..."
            docker compose up -d
            ;;
        source)
            local bin
            bin="$(_find_odoo_bin)" || {
                echo "x Could not locate the Odoo server launcher (odoo-bin, or openerp-server on the oldest series). Set ODOO_BIN=/path/to/it and retry." >&2
                return 1
            }
            # Resolve the Python interpreter: the instance's own `python` field
            # (a venv with Odoo deps) wins, then $ODOO_PYTHON, else the host's python3.
            local py
            py="${INST_PYTHON:-}"
            [[ -z "$py" ]] && py="${ODOO_PYTHON:-}"
            [[ -z "$py" ]] && py="$(host_python3)"
            if ! command -v "$py" >/dev/null 2>&1 && [[ ! -x "$py" ]]; then
                echo "x Python interpreter '$py' not found. Set 'python' in" \
                     "instances.toml (a venv with Odoo deps) or ODOO_PYTHON, or" \
                     "install python3." >&2
                return 1
            fi

            # ---- PREFLIGHT: verify python can run Odoo BEFORE launching ----
            # Use `<py> <odoo-bin> --version` instead of `<py> -c "import odoo"`:
            #   - odoo-bin inserts the repo root into sys.path[0] at startup, so
            #     this works with source-only checkouts (no pip install -e needed).
            #   - Catches missing deps (lxml, psycopg2, ...) that bare import hides.
            #   - Compatible with Odoo v19 namespace packages (no odoo/__init__.py).
            #   - Uses the venv's own python, so python2 venvs (v8-v10) work too.
            # Catching this here produces a clear actionable error instead of
            # launch-then-poll-timeout which wastes 120s and hides the real cause.
            if ! "$py" "$bin" --version >/dev/null 2>&1; then
                echo "" >&2
                echo "x PREFLIGHT FAILED: '$py $bin --version' failed - Odoo will not start." >&2
                echo "  Fix this BEFORE retrying:" >&2
                echo "    - Confirm the 'python' field in instances.toml points to a venv" >&2
                echo "      that has Odoo's deps installed (run step 45 create-venv first)." >&2
                echo "    - Or set ODOO_PYTHON=/path/to/venv/bin/python." >&2
                echo "    - Or install Odoo deps in the active Python environment." >&2
                return 1
            fi

            local _ver_major
            _ver_major="${INST_SERIES%%.*}"
            # The launcher's checkout states its own option facts (config.py):
            # read them, never derive them from the series number. A checkout
            # that states none cannot be launched with a correct conf - refuse.
            if ! odoo_cli_facts "$(dirname "$bin")" || [[ -z "$ODOO_CLI_HTTP_PORT_KEY" ]]; then
                echo "x ODOO_SOURCE_FACT_UNKNOWN: the Odoo checkout at '$(dirname "$bin")' (the launcher's" \
                     "directory) declares no readable main port option in its tools/config.py, so" \
                     "the conf cannot be written. Nothing was launched. Point ODOO_BIN / the" \
                     "addons_path at a complete Odoo checkout." >&2
                return 1
            fi
            # Developer features: stated only when asked for, and only in the
            # spelling the checkout's own --dev option takes.
            local _dev_flag=""
            if [[ "$ARG_DEV_SERVER" == "1" ]]; then
                if ! _dev_flag="$(odoo_developer_flag)"; then
                    echo "SERVE_REFUSED=DEV_SERVER_UNSUPPORTED"
                    echo "x BLOCKED: the Odoo checkout at '$(dirname "$bin")' declares no --dev option" \
                         "in its tools/config.py, so a developer server cannot be started. Nothing" \
                         "was launched." >&2
                    return 1
                fi
            fi
            local _port_key
            if [[ -n "$ARG_PORT_KEY" ]]; then
                # Caller-resolved conf key (--port-key) wins when given.
                _port_key="$ARG_PORT_KEY"
            else
                # The dest of the checkout's main port option (odoo_cli_facts).
                _port_key="$ODOO_CLI_HTTP_PORT_KEY"
            fi

            # ---- PREFLIGHT: PostgreSQL, per declared surface -----------------
            # TWO rungs with DIFFERENT authority, and the difference is the whole
            # point. pg_isready reports a cluster as accepting connections whatever
            # the credentials are, so it can prove UNREACHABLE and can never prove
            # that this launch will work. The connection Odoo itself opens is the
            # only rung that answers the question the launch depends on, so it runs
            # ALWAYS when a python is declared - never as an `elif` shadowed by a
            # cheaper rung that cannot see the failure.
            local db_host="${INST_DB_HOST:-localhost}"
            local db_user="${INST_DB_USER:-odoo}"
            # db_name is already computed above (effective: ARG_DB_NAME override
            # or the declared INST_DB_NAME) - do NOT re-declare `local db_name`
            # here, that would reset the exclusive-running override back to the
            # declared name.
            local db_port="${INST_DB_PORT:-}"
            # -p only when a non-default port is declared (empty-omit): let libpq /
            # PGPORT resolve it otherwise, matching the drop/create surface.
            local _pgr_port_args=()
            [[ -n "$db_port" ]] && _pgr_port_args=(-p "$db_port")
            local _pg_probe="" _pg_rc=0
            # Rung 1, cheap and BOUNDED (a preflight must never outlive the launch
            # it gates). Dispatched on the DECLARED db_run_mode (lib/pg_mode.sh):
            # `native` or an UNDECLARED surface (nothing recorded yet, so a locally
            # installed client is exactly the pre-declaration behavior), else the
            # declared container. NOT for `tcp-only`: that declaration states this
            # cluster has no client surface, and a client that answers for a
            # DIFFERENT cluster is the wrong-cluster hazard.
            # pg_isready is not one of pg_mode.sh's PG_MODE_NATIVE_BINS, so a
            # native host may still lack it; skipping is then mandatory, because a
            # missing binary must NEVER be reported as a down cluster.
            if [[ "${INST_DB_RUN_MODE:-}" == "native" || -z "${INST_DB_RUN_MODE:-}" ]] \
                    && command -v pg_isready >/dev/null 2>&1; then
                _pg_probe="pg_isready -h $db_host -U $db_user -d $db_name"
                pg_bounded_run "$PG_MODE_PROBE_TIMEOUT" \
                    pg_isready -h "$db_host" ${_pgr_port_args[@]+"${_pgr_port_args[@]}"} -U "$db_user" \
                    -d "$db_name" -q 2>/dev/null || _pg_rc=$?
            elif [[ "${INST_DB_RUN_MODE:-}" == "docker" && -n "${INST_DB_CONTAINER:-}" ]] \
                    && command -v docker >/dev/null 2>&1; then
                _pg_probe="pg_isready in container ${INST_DB_CONTAINER}"
                pg_bounded_run "$PG_MODE_PROBE_TIMEOUT" \
                    pg_run_client docker "${INST_DB_CONTAINER}" "$db_host" "$db_user" \
                    "$db_port" pg_isready -d "$db_name" -q >/dev/null 2>&1 || _pg_rc=$?
            fi
            # 124 = the bound elapsed, 125 = the bound itself could not be applied
            # (pg_mode.sh's contract). Neither says anything about the cluster, so
            # neither may become a verdict - the same rule 05-prereq-check.sh's
            # `_pg_probe_declared` applies on all of its rungs.
            if [[ "$_pg_rc" -eq 124 || "$_pg_rc" -eq 125 ]]; then
                echo "  Warning: PostgreSQL was NOT probed - the probe ($_pg_probe) did" >&2
                echo "  not answer (exit $_pg_rc). This is NOT evidence that the cluster is" >&2
                echo "  down." >&2
                _pg_probe=""
                _pg_rc=0
            fi
            if [[ -n "$_pg_probe" && "$_pg_rc" -ne 0 ]]; then
                echo "" >&2
                echo "x PREFLIGHT FAILED: PostgreSQL is not reachable." >&2
                echo "  $_pg_probe reported failure (exit $_pg_rc)." >&2
                echo "  Odoo will not start until the database is reachable. Fix:" >&2
                echo "    - Start / check your PostgreSQL service." >&2
                echo "    - Verify db_host/db_user/db_name/db_port in instances.toml." >&2
                echo "    - If Postgres runs in a container, start it and re-run" >&2
                echo "      '45-venv.sh record-env --series ${INST_SERIES}' to re-derive db_container." >&2
                return 1
            fi
            [[ -z "$_pg_probe" ]] || \
                echo "  ok PostgreSQL is accepting connections ($_pg_probe)"

            # Rung 2, ALWAYS RUN when a python is declared: the connection Odoo
            # itself opens, through Odoo's own resolution. This is the route the
            # launch takes, so it is the only rung whose green means anything - and
            # the only one that can see an authentication refusal at all. It needs
            # no client binary and no privilege. odoo_db.py OWNS the verdict text;
            # its stderr is forwarded verbatim rather than re-worded here.
            if [[ -n "${INST_PYTHON:-}" && -f "$ODOO_DB_PY" ]]; then
                local -a _pf=("$ODOO_DB_PY" preflight
                    --db-host "$db_host" --db-user "$db_user")
                [[ -n "${INST_ODOO_ROOT:-}" ]] && _pf+=(--odoo-root "${INST_ODOO_ROOT}")
                [[ -n "$db_port" ]] && _pf+=(--db-port "$db_port")
                local _pf_rc=0
                pg_bounded_run "$PG_MODE_PROBE_TIMEOUT" \
                    "${INST_PYTHON}" "${_pf[@]}" >/dev/null || _pf_rc=$?
                case "$_pf_rc" in
                    0) echo "  ok Odoo can authenticate to PostgreSQL" ;;
                    8|9)
                        echo "" >&2
                        echo "x PREFLIGHT FAILED: see the refusal above. NOTHING was launched." >&2
                        return 1 ;;
                    10)
                        # This interpreter cannot drive Odoo. odoo_db.py printed WHY
                        # just above (package not importable, a module or dependency
                        # that failed, or an unrecognised database API); repeating a
                        # canned remedy here would name a cause it did not observe.
                        echo "  Warning: odoo_db.py preflight was NOT probed (exit 10) -" >&2
                        echo "  the reason is printed above. That is not a cluster fact," >&2
                        echo "  so it does not block the launch." >&2 ;;
                    *)
                        # 124/125 = no answer; 1 =
                        # undeterminable. None is a cluster fact, so none blocks the
                        # launch - and none is reported as a green verdict either.
                        # The RUNG is named, so a cut-off probe is distinguishable
                        # from a ladder that never reached one (the branch below).
                        echo "  Warning: odoo_db.py preflight was NOT probed (exit $_pf_rc)." >&2
                        echo "  Run '45-venv.sh record-env --series ${INST_SERIES}' to declare" >&2
                        echo "  odoo_root and db_run_mode, then retry." >&2 ;;
                esac
            else
                echo "  Warning: Odoo's own connection was NOT probed - this instance" >&2
                echo "  declares no python. Run '45-venv.sh record-env --series" >&2
                echo "  ${INST_SERIES}' to declare it." >&2
            fi

            # The conf is DETERMINISTIC, keyed by the instance identity the
            # allocator already guarantees is exclusive: db_name + http port
            # (both resolved from the lease above). `-c "$conf"` keeps this file
            # open for the server's whole lifetime, so it can never be deleted
            # after launch - which is why a per-invocation mktemp name had no
            # owner on the success path and accumulated one file per spin-up
            # forever. Keying the file by the RESOURCE rather than by the
            # INVOCATION makes every re-spin of the same instance overwrite in
            # place, so the set of conf files is bounded by the set of declared
            # instances.
            local _conf_dir
            _conf_dir="$(odoo_ai_state_root)/conf"
            mkdir -p "$_conf_dir"
            prune_stale_run_artifacts "$_conf_dir" '*.conf'
            conf="$(_served_conf_path "$db_name" "$port")"
            {
                echo "[options]"
                # The record of a developer-server launch (read back by
                # _emit_serve_facts for an attach); Odoo ignores a comment.
                if [[ -n "$_dev_flag" ]]; then
                    echo "# developer_server = 1"
                fi
                # The tree this launch SERVES: resolved once above (argument >
                # bound lease > catalog row) and already canonicalized onto the
                # SSOT separator by _addons_csv - no conversion here, and no
                # second re-derivation from the catalog that could disagree with
                # the SERVED_ADDONS_PATH fact printed above.
                echo "addons_path = ${INST_ADDONS_PATH:-}"
                # server_wide_modules is Odoo's --load dest (comma-separated on
                # every indexed series). Written ONLY when a set was resolved
                # (core default + declared, or an explicit --load); omitted
                # otherwise so Odoo's own per-series default applies rather
                # than a default invented here.
                if [[ -n "$_served_load" ]]; then
                    echo "server_wide_modules = $_served_load"
                fi
                echo "$_port_key = $port"
                # Listen address: a series whose default is the wildcard and
                # that warns about it is told the loopback address
                # (odoo_cli_facts ODOO_CLI_HTTP_INTERFACE_PIN); every other
                # series keeps its own default.
                if [[ -n "${ODOO_CLI_HTTP_INTERFACE_PIN:-}" && -n "${ODOO_CLI_HTTP_INTERFACE_KEY:-}" ]]; then
                    echo "$ODOO_CLI_HTTP_INTERFACE_KEY = $ODOO_CLI_HTTP_INTERFACE_PIN"
                fi
                # The database manager is off for every server this script launches: an
                # address that reaches the server (a tunnel, a LAN) must never let a caller
                # who knows Odoo's default master password drop or dump the databases of
                # the whole PostgreSQL cluster. The option's spelling is the checkout's own;
                # a checkout that declares none gets no line (never a guess). The plugin
                # creates and drops databases through Odoo's Python API (odoo_db.py) and
                # `odoo-bin`, never through this HTTP surface.
                if [[ -n "${ODOO_CLI_NO_DATABASE_LIST_KEY:-}" ]]; then
                    echo "$ODOO_CLI_NO_DATABASE_LIST_KEY = False"
                fi
                # Second listening port (gevent/longpolling) - emitted when the
                # agent passed both the port AND its resolved conf key (P5.6).
                # A half-specified pair is BLOCKED earlier (see the
                # --gevent-port/--gevent-port-key pairing gate above) - by this
                # point both are set or both are empty, never one without the
                # other.
                if [[ -n "${ARG_GEVENT_PORT:-}" && -n "${ARG_GEVENT_PORT_KEY:-}" ]]; then
                    echo "$ARG_GEVENT_PORT_KEY = $ARG_GEVENT_PORT"
                fi
                # Resource limits (Problem 1 hardening - snippets/odoo-bin-
                # resource-limits.md): this is a REAL long-running listener
                # (unlike 55-instance-ops.sh's --stop-after-init build path),
                # so limit_memory_hard/soft AND limit_time_real all actually
                # fire here (ThreadedServer.process_limit()). Do NOT add
                # limit_time_cpu - it is a DEAD key while workers=0 (this
                # script never passes --workers).
                echo "limit_memory_hard = $(resource_limit_hard_bytes)"
                echo "limit_memory_soft = $(resource_limit_soft_bytes)"
                echo "limit_time_real = $(resource_limit_time_real)"
                echo "db_name = $db_name"
                echo "db_host = ${INST_DB_HOST:-localhost}"
                echo "db_user = ${INST_DB_USER:-odoo}"
                # db_port ONLY when a non-default port is declared (empty-omit) so
                # libpq/PGPORT resolves it otherwise - never fabricate 5432.
                if [[ -n "${INST_DB_PORT:-}" ]]; then
                    echo "db_port = ${INST_DB_PORT}"
                fi
                # unaccent is a database-CREATION option, not a runtime one:
                # cli/server.py runs Odoo's _create_empty_database for every
                # launch naming a -d database that does not exist yet, so this
                # listener is the creator whenever it is the first thing to
                # touch a declared-but-not-yet-built DB. Written here so that
                # path yields the SAME database as 55-instance-ops.sh's build
                # path - a DB created without unaccent can never be repaired by
                # a later launch, because nothing re-runs the creation path.
                # No runtime effect by design: from v8 to v19 Odoo decides
                # whether to USE unaccent by probing the database
                # (modules/db.py has_unaccent), never by reading this key.
                echo "unaccent = True"
                # NO db_password line, deliberately: `-c "$conf"` keeps this file
                # alive for the server's whole lifetime, so a credential written
                # here outlives every successful spin-up with no owner and no
                # cleanup. Odoo omits the password from its connection entirely
                # when db_password is unset, which is exactly what lets libpq
                # resolve PGPASSWORD from the launch environment instead (exported
                # immediately before the launch below). Nothing is written, so there is
                # nothing to clean up.
            } >"$conf"
            echo "  Generated conf: $conf"
            echo "  Launching: $py '$bin' -c '$conf' -d '$db_name' ${_dev_flag}"
            # Run in background so we can poll. Logs to the named path below.
            # Capture the PID directly (no subshell `( )`, which would hide it)
            # so a poll timeout can terminate the orphaned process.
            local logf _logs_dir _db_slug _ts
            # Write log to a stable, named path so a calling agent can capture it
            # across invocations.
            # Dir: <Tier-1 state root>/logs/ - resolved by odoo_ai_state_root
            #   (scripts/lib/state_reclaim.sh), the ONE place that expression is
            #   spelled. It used to be re-derived here AND twice in
            #   55-instance-ops.sh; both now call the resolver so the three can
            #   never drift.
            # File: <db>-<UTC-timestamp>.log (e.g. odoo_test-20260620T153012Z.log)
            _logs_dir="$(odoo_ai_state_root)/logs"
            mkdir -p "$_logs_dir"
            _db_slug="$db_name"
            _ts="$(date -u +%Y%m%dT%H%M%SZ 2>/dev/null || date -u +%Y%m%d%H%M%S)"
            logf="$_logs_dir/${_db_slug}-${_ts}.log"
            echo "LOG_PATH=$logf"
            # Memory cap (Problem 1 hardening - snippets/odoo-bin-resource-
            # limits.md): the server runs in a memory-capped systemd scope of its
            # own (lib/run_bounded.sh `capped`), so exceeding the cap kills it
            # alone. Where no scope is usable, a v8-v11 listener falls back to
            # `ulimit -Sv` (Odoo applies NO memory cap of its own pre-v12 on ANY
            # run mode - the generated limit_memory_hard/soft conf keys above are
            # inert there too); v12+ already gets the conf-key enforcement, so
            # there the fallback is skipped (--scope-only).
            local _cap_flag=""
            if ! [[ "$_ver_major" =~ ^[0-9]+$ ]] || (( _ver_major >= 12 )); then
                _cap_flag="--scope-only"
            fi
            # start_group_leader (pg_mode.sh): the server becomes the leader of its
            # OWN process group (pgid == its own pid), so allocator.py can later
            # stop the whole group (master + HTTP workers + cron + gevent/longpolling
            # + any --dev=reload watchdog) in one os.killpg before dropping the DB.
            # A bare `&` would leave the server in the launching shell's group,
            # which has no clean target to kill. `$!` is the leader's pid. Its
            # stdin is /dev/null: a background group that read the terminal would
            # be stopped by SIGTTIN.
            # A credential in the launch environment is handed to libpq under its OWN
            # variable, for this launch only: Odoo passes no password to psycopg2
            # when db_password is unset, so libpq resolves it itself.
            [[ -n "${ODOO_PG_PASSWORD:-}" ]] && export PGPASSWORD="$ODOO_PG_PASSWORD"
            # "$conf" is the ONLY config file the server reads: before 19.0 Odoo
            # loads its default rc file (~/.odoorc) at import time and `-c` only
            # overrides the keys "$conf" states, so the operator's data_dir /
            # without_demo / db_* would otherwise leak into the served instance
            # (odoo_cli_facts.sh odoo_isolated_rc_env; the same isolation the
            # builds of 55-instance-ops.sh run under, so both use one filestore).
            odoo_isolated_rc_env "$conf"
            # shellcheck disable=SC2086
            # The redirections are made by the leader itself (a log that cannot be opened ends
            # the leader alone, never this script), then `exec` hands the pid on to `capped`,
            # which execs again: the pid below is the server's own and still its group's leader.
            start_group_leader bash -c 'exec </dev/null >"$1" 2>&1 || exit 1; shift; exec "$@"' bash "$logf" \
                bash "$_RUN_BOUNDED_SH" capped ${_cap_flag:+"$_cap_flag"} "$py" "$bin" -c "$conf" -d "$db_name" ${_dev_flag}
            odoo_pid=$!
            echo "  Odoo starting (pid: $odoo_pid, log: $logf)"
            # Bind the pid onto the caller's exclusive lease IMMEDIATELY - BEFORE
            # the readiness poll - so allocator.py release/gc can stop this
            # server's whole process group even if the poll below TIMES OUT (a
            # slow/failed start still forks workers that would otherwise leak).
            # No-op for shared leases (their lease is registered only on success);
            # the kill -0 liveness guard lives inside _bind_exclusive.
            # A REFUSED resume returns non-zero here, having already stopped the
            # process group it was handed. Failing the whole apply is the point:
            # continuing to the readiness poll would print `ok Odoo ... is up`
            # for a server that no longer exists, and the caller would record a
            # handle to nothing.
            if [[ "$ARG_EXCLUSIVE" == "1" ]] && ! _bind_exclusive "$odoo_pid"; then
                return 1
            fi
            ;;
        *)
            echo "x Unknown run_mode: ${INST_RUN_MODE}. Use 'source' or 'docker'." >&2
            return 1
            ;;
    esac

    if _poll_until_up "$port"; then
        # Record THIS launch's instance-identity token on the port BEFORE
        # anything else touches it, so the next "already up" check (this
        # session or a foreign one) can tell a genuine re-attach from a
        # collision (see the guard block above _probe_ready_fallback).
        _write_identity_marker "$port" "$_id_expected" "$db_name"
        # The exclusive lease was already bound immediately after launch above;
        # the shared render target registers its lease only after readiness.
        [[ "$ARG_EXCLUSIVE" != "1" ]] && _register_shared "$odoo_pid"
        _emit_serve_facts launched "$odoo_pid"
        echo "ok Odoo ${INST_SERIES} is up: http://localhost:$port/web/login"
        return 0
    fi

    # Poll timed out - tear down what we started so we leave no orphan. The
    # server ran as the leader of its own process group, so stop the WHOLE group
    # (master + workers + gevent/cron + --dev watchdog) with SIGTERM -> bounded
    # wait -> group SIGKILL - not the old bare `kill <pid>` that left children
    # running. For an exclusive lease the pid is already bound (above), so even
    # if this local stop is interrupted, allocator.py release/gc can still reap.
    #
    # The conf is deliberately NOT removed here. The leak this branch used to
    # half-cover was caused by branch-asymmetric ownership - a per-invocation
    # name that only this exit path ever deleted - and the fix removes that whole
    # class by keying the file on the resource instead. The file now sitting at
    # $ODOO_AI_HOME/conf/<db>-<port>.conf is byte-identical to what the next
    # attempt writes, so deleting it buys no space and destroys the failed
    # launch's exact config as evidence. prune_stale_run_artifacts reclaims it
    # once the lease is gone.
    echo "x Odoo did not become ready. Check the launch log above." >&2
    if [[ "$run_mode" == "source" ]]; then
        if [[ -n "$odoo_pid" ]]; then
            echo "  Stopping background Odoo process group (leader pid $odoo_pid)" >&2
            _stop_group_local "$odoo_pid"
        fi
    elif [[ "$run_mode" == "docker" ]]; then
        echo "  Tip: run 'docker compose down' to stop the containers started above." >&2
    fi
    return 1
}

# ---------------------------------------------------------------------------
# dispatch
# ---------------------------------------------------------------------------
# --- interpreter preflight ------------------------------------------------------------------
# This step reads the instance catalog (tomllib) and hashes registry state through python, with
# stderr suppressed in places - a broken interpreter reads as an empty registry rather than as a
# missing interpreter. SSOT: scripts/lib/require_python.sh. `describe` and the usage arm are pure
# text and stay runnable on a host with no python at all.
_REQ_PY="$SCRIPT_DIR/../lib/require_python.sh"
if [[ -r "$_REQ_PY" ]]; then
    # shellcheck source=/dev/null
    . "$_REQ_PY"
    case "$SUBCMD" in
        describe|-h|--help|"") ;;
        *) require_python3 "$(basename "$0") $SUBCMD" json tomllib || exit 2 ;;
    esac
fi

case "$SUBCMD" in
    describe) cmd_describe ;;
    check)    cmd_check ;;
    apply)    cmd_apply ;;
    *) echo "Usage: $(basename "$0") {describe|check|apply} [--version X.Y]" >&2; exit 2 ;;
esac
