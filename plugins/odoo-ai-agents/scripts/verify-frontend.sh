#!/usr/bin/env bash
# verify-frontend.sh - OWL/JS/SCSS quality gate for Odoo frontend files.
#
# TIERS (each independently degrades; only BLOCK-tier failures cause non-zero exit):
#
#   Tier 1 - FORMAT/LINT (toolchain-dependent)
#     Python (.py):  run `ruff check <files>` if ruff is available.
#                    Line-length read from target repo's pyproject.toml / ruff.toml (never hardcoded).
#                    Never runs `ruff format` (version-sensitive, mutating).
#                    If ruff absent: soft-warn, continue.
#     JavaScript (.js): the JS oracle is REPO-PINNED eslint - the same gate Runbot runs:
#                    `eslint --no-eslintrc -c <web/tooling/_eslintrc.json> --resolve-plugins-relative-to <MAIN_ROOT>`
#                    with `--ignore-pattern '!.*'` so a file under a dot-directory (a worktree under
#                    `.claude/` or `.upg-worktrees/`) is linted, not skipped, and a JSON report that
#                    scripts/lib/eslint_report.py reads: a run in which eslint linted no file is
#                    CANNOT-VERIFY, never a pass.
#       Toolchain resolution (NEVER global `command -v` - that is the historical false-green bug):
#         (a) <current-worktree-top>/node_modules/.bin/<bin>
#         (b) <main-worktree-top>/node_modules/.bin/<bin>  (node_modules is not copied into linked worktrees)
#         (c) `npx --no-install <bin>`  (uses a reachable repo-pinned package; never downloads)
#         (d) none of the above resolvable -> CANNOT-VERIFY (exit 2), NEVER a pass.
#       The script must run from INSIDE the target addon/Odoo repo (CWD anchors `git rev-parse`),
#       with the changed JS files passed as args.
#       The config is SERIES-SPECIFIC (15.0 pins an es2019 parser, 17.0 a later one), so the
#       checkout it comes from is selected BY THE TARGET SERIES - resolved from the --series
#       argument, else ODOO_SERIES, else from scripts/lib/odoo_series.py, this repo's series-derivation SSOT, which resolves only
#       from evidence that IS the series (the core's own release.py, a series-named branch). An
#       addon's __manifest__.py `version` resolves NOTHING here: it is the ADDON's version, not
#       the core's, so "0.3.1" is not series "0.3" - the SSOT surfaces it as an UNCONFIRMED hint
#       and this gate quotes that hint in its CANNOT-VERIFY message instead of linting against
#       it. Each candidate checkout is identified by its OWN odoo/release.py, never by its
#       directory name. No checkout for that series -> CANNOT-VERIFY; borrowing another
#       series' config would lint the sources against an oracle Runbot never runs and report
#       failures that do not exist.
#       Before running, the resolved prettier version is compared against the repo pin
#       (web/tooling/_package.json or repo-root package.json); a mismatch -> CANNOT-VERIFY.
#       v14 (no web/tooling JS lint gate) -> CANNOT-VERIFY, never PASS.
#
#   Tier 2 - STATIC OWL/SCSS (grep/ERE, always runs, zero toolchain needed)
#     Applies ${CLAUDE_PLUGIN_ROOT}/scripts/rules/owl-pitfalls.txt over .js/.xml/.scss files.
#     BLOCK on classes 1/3/6.  WARN on 2/4/5.
#     Reference checks (scripts/lib/frontend_static_checks.py, needs python3, zero toolchain):
#       - a NEW `@<module>/<path>` JS import must resolve to <module>/static/src/<path>(.js)
#         in the changed repo, its sibling addons or the target series' Odoo checkout; a module
#         present with the file missing is a BLOCK, a module not found anywhere is only info.
#       - an `<xpath position="before|after">` of a template extension (t-inherit / inherit_id)
#         must not land inside a t-if/t-elif -> t-elif/t-else chain (BLOCK); an inherited
#         template or XPath that cannot be resolved is a WARN.
#       The helper runs with the interpreter of the series being checked (see "INTERPRETER"
#       below). A reference check that needs a library that interpreter lacks (an XPath only
#       lxml can evaluate) did NOT run: the gate is CANNOT-VERIFY, never a pass.
#       - scheme: the lines a change ADDS must not fix a colour scheme (snippets/odoo-ui-contract.md
#         § 2). WARN on a literal colour in a stylesheet, a `style` attribute or a JS string, and
#         on a class such as `bg-white` / `text-dark`; BLOCK when a `*.dark.scss` is not registered
#         in a `*_dark` bundle of its module manifest, or stays in a light bundle. On a series
#         whose `web` declares no dark bundle the registration part is skipped (info).
#
#   Tier 3 - RUNTIME SMOKE (only when a live Odoo instance is configured)
#     Skipped silently when not configured. Never blocks when absent.
#
# USAGE:
#   verify-frontend.sh [--series <X.Y>] [--python <path>] [file ...]
#   verify-frontend.sh             (defaults to the files changed against VERIFY_FRONTEND_BASE)
#   --series <X.Y> | --series=<X.Y>
#                         the target Odoo series, parsed before the file list. Outranks
#                         ODOO_SERIES and every derived answer; a value that is not
#                         <digits>.<digits> resolves nothing (CANNOT-VERIFY) and never falls
#                         through to another source.
#   --python <path> | --python=<path>
#                         the interpreter the Tier 2 reference checks run with. Outranks
#                         VERIFY_FRONTEND_PYTHON and the catalog.
#
# INTERPRETER (the Python that runs the reference checks over the series' code), first hit wins:
#   1. the --python argument
#   2. the VERIFY_FRONTEND_PYTHON environment variable
#   3. the `python` field of the instance catalog row of the resolved target series
#      (scripts/lib/instances_io.py python) - the venv the series' dependencies live in
#   4. python3 on PATH
# The run states which interpreter it used and where it came from. An explicit choice that
# cannot run is CANNOT-VERIFY; it never falls through to another interpreter.
#
# ENV OVERRIDES:
#   CLAUDE_PLUGIN_ROOT    plugin root (required for rules/ and fallback config)
#   ODOO_GIT_BASE         where Odoo core checkouts live (default: ~/git)
#   ODOO_SERIES           target Odoo series for the JS oracle (e.g. 17.0). Wins over every
#                         derived answer (but not the --series argument), and is a
#                         REMEDY the gate names whenever it reports the series as unresolved - which is the expected outcome for a repo
#                         that declares no series (a feature-branch name plus addon-versioned
#                         manifests declare none between them).
#   VERIFY_FRONTEND_PYTHON  interpreter for the reference checks (see INTERPRETER)
#   ODOO_AI_INSTANCES     instance catalog path override (default: the machine-global catalog)
#   ODOO_INSTANCE_URL     live instance base URL for Tier-3 smoke (e.g. http://localhost:8069)
#   VERIFY_FRONTEND_BASE  diff base ref (default: HEAD); the new-import check diffs against it
#
# EXIT CODE (tri-state - calling agents branch on these; the marker strings are byte-exact):
#   0  RESULT: PASS (clean) | PASS (with N warning(s)) - eslint ran on the repo-pinned
#      toolchain and found zero blocking issues
#   1  RESULT: FAIL (N blocking issue(s) - fix before proceeding) - the gate fired
#   2  RESULT: CANNOT-VERIFY (did NOT run: <gate list> - DO NOT treat as pass) - one or more
#      gates could NOT run (series unresolved / toolchain absent / version-mismatched / v14
#      no-gate / eslint linted no file / a reference check lacks its library). NEVER a pass, and the parenthetical NAMES the gates that did not run.
#   Precedence: BLOCK>0 -> FAIL(1); elif CANNOT-VERIFY>0 -> CANNOT-VERIFY(2); else PASS(0).
#
# EVERY run prints a per-tier ledger in the Summary, whatever the RESULT. A tier that did not
# run must be legible as such: the costly failure mode here is not a red gate, it is a gate
# that skips itself while a sibling tier prints a clean scan, so the run reads as "nothing to
# report" when the JS oracle never executed once.

set -euo pipefail

# ---------------------------------------------------------------------------
# Resolve CLAUDE_PLUGIN_ROOT
# ---------------------------------------------------------------------------
if [[ -z "${CLAUDE_PLUGIN_ROOT:-}" ]]; then
    # Best-effort: derive from script location when env var is absent.
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    CLAUDE_PLUGIN_ROOT="$(dirname "$SCRIPT_DIR")"
fi
# shellcheck source=lib/shared_python.sh
. "$(dirname "${BASH_SOURCE[0]}")/lib/shared_python.sh"

RULES_FILE="${CLAUDE_PLUGIN_ROOT}/scripts/rules/owl-pitfalls.txt"
# NOTE: scripts/odoo-prettierrc.json is RETIRED as a PASS driver. The JS oracle is now
# repo-pinned eslint via the target repo's _eslintrc.json; a standalone prettier config
# can no longer reproduce the real gate, so it never yields a PASS (see Tier 1 T1-B).
ODOO_GIT_BASE="${ODOO_GIT_BASE:-$HOME/git}"
VERIFY_BASE="${VERIFY_FRONTEND_BASE:-HEAD}"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
_have() { command -v "$1" >/dev/null 2>&1; }

# Counters
BLOCK_COUNT=0
WARN_COUNT=0
CANNOT_VERIFY_COUNT=0

_block() { echo "  [BLOCK] $*"; BLOCK_COUNT=$((BLOCK_COUNT + 1)); }
_warn()  { echo "  [WARN ] $*"; WARN_COUNT=$((WARN_COUNT + 1)); }
_ok()    { echo "  [  ok ] $*"; }
_info()  { echo "  [info ] $*"; }
_skip()  { echo "  [skip ] $*"; }
# CANNOT-VERIFY is a distinct tier: the gate could not run. It MUST NOT roll into
# WARN_COUNT (a warning still permits a PASS); it forces exit 2 so an unrun gate can
# never read as green.
_cannot_verify() { echo "  [CANNOT-VERIFY] $*"; CANNOT_VERIFY_COUNT=$((CANNOT_VERIFY_COUNT + 1)); }

# ---------------------------------------------------------------------------
# Per-tier run ledger, printed in the Summary on EVERY run.
# A gate that skipped itself is the expensive failure here, not a gate that went
# red: an unrun tier prints nothing while its siblings print clean lines, and
# the run as a whole reads as "no issues" to anyone skimming it. So each tier
# starts as DID NOT RUN and is overwritten only where it actually executed - a
# reader never has to infer a tier's participation from the absence of output.
# Values starting with "DID NOT RUN" are the ones the RESULT line enumerates.
# ---------------------------------------------------------------------------
T1_PY_STATUS="DID NOT RUN (reason not recorded)"
T1_JS_STATUS="DID NOT RUN (reason not recorded)"
T2_STATUS="DID NOT RUN (reason not recorded)"
T2_REFS_STATUS="DID NOT RUN (reason not recorded)"
T3_STATUS="DID NOT RUN (reason not recorded)"

# ---------------------------------------------------------------------------
# MAIN_ROOT - the main worktree root (dirname of the common git dir).
# git rev-parse --git-common-dir resolves to the MAIN worktree's .git even from
# inside a linked worktree, so its dirname is the main worktree root. Computed once
# here and reused both for binary resolution and as --resolve-plugins-relative-to.
# Empty when CWD is not inside a git repo.
# ---------------------------------------------------------------------------
MAIN_ROOT=""
_git_common_dir="$(git rev-parse --git-common-dir 2>/dev/null || true)"
if [[ -n "$_git_common_dir" ]]; then
    # git may return a relative .git path - make it absolute.
    case "$_git_common_dir" in
        /*) ;;
        *) _git_common_dir="$(cd "$(dirname "$_git_common_dir")" 2>/dev/null && pwd)/$(basename "$_git_common_dir")" ;;
    esac
    MAIN_ROOT="$(dirname "$_git_common_dir")"
fi
WORKTREE_TOP="$(git rev-parse --show-toplevel 2>/dev/null || true)"

# ---------------------------------------------------------------------------
# _resolve_repo_bin <bin>
# Echoes a runnable invocation for a repo-pinned JS tool (eslint|prettier) on
# success, nothing on failure. Search order (NEVER global `command -v` - that is
# the historical false-green bug):
#   1. <current-worktree-top>/node_modules/.bin/<bin>
#   2. <main-worktree-top>/node_modules/.bin/<bin>  (node_modules is not copied into
#      linked worktrees, so a worktree run must fall back to the main checkout)
#   3. `npx --no-install <bin>`  (resolves a reachable repo-pinned package; never downloads)
# Returns non-zero when genuinely absent -> caller emits CANNOT-VERIFY.
# ---------------------------------------------------------------------------
_resolve_repo_bin() {
    local bin="$1"
    local root
    for root in "$WORKTREE_TOP" "$MAIN_ROOT"; do
        [[ -n "$root" ]] || continue
        if [[ -x "$root/node_modules/.bin/$bin" ]]; then
            printf '%s\n' "$root/node_modules/.bin/$bin"
            return 0
        fi
    done
    # Last resort: npx --no-install (uses a repo-pinned package reachable from CWD;
    # never downloads). Caller must still version-check.
    if command -v npx >/dev/null 2>&1 && npx --no-install "$bin" --version >/dev/null 2>&1; then
        printf 'npx --no-install %s\n' "$bin"
        return 0
    fi
    return 1
}

# ---------------------------------------------------------------------------
# _series_of_odoo_checkout <dir>
# Echoes the series a checkout DECLARES ABOUT ITSELF ("17.0"), nothing when <dir>
# is not an Odoo checkout. Reads odoo/release.py, never the directory name: on a
# real machine the same series appears as odoo_17.0, odoo-17, 17.0-wt and a bare
# `odoo`, and a name is not a declaration.
# ---------------------------------------------------------------------------
_series_of_odoo_checkout() {
    local rel="$1/odoo/release.py" line nums major minor
    [[ -f "$rel" ]] || return 1
    line="$(grep -m1 -E '^[[:space:]]*version_info[[:space:]]*=' "$rel" 2>/dev/null || true)"
    [[ -n "$line" ]] || return 1
    nums="${line#*(}"
    nums="${nums%%)*}"
    major="$(printf '%s' "$nums" | cut -d, -f1 | tr -d " '\"")"
    minor="$(printf '%s' "$nums" | cut -d, -f2 | tr -d " '\"")"
    [[ -n "$major" && -n "$minor" ]] || return 1
    printf '%s.%s\n' "$major" "$minor"
}

# ---------------------------------------------------------------------------
# _resolve_target_series
# Echoes the series the CHANGED SOURCES are written against, sets
# TARGET_SERIES_SRC to where that answer came from, and - when it resolves
# nothing - sets TARGET_SERIES_WEAK to the weak evidence that WAS found but was
# deliberately not promoted, so the CANNOT-VERIFY message can name a candidate
# and a remedy instead of only saying no.
#
# Exactly three things resolve a series here, in this order:
#   1. the --series argument - the caller's explicit declaration for this run. A value
#      that is not <digits>.<digits> resolves NOTHING and does not fall through to
#      the rungs below: a caller who typed a series meant that one.
#   2. ODOO_SERIES          - the caller's environment declaration.
#   3. scripts/lib/odoo_series.py `detect` reporting SERIES_STATUS=OK - this
#      repo's series-derivation SSOT. It resolves ONLY from evidence that IS the
#      series by definition (the core's own release.py; a series-named branch),
#      and documents at length why every weaker rung is a candidate, never a
#      result. Delegating here also means this gate cannot drift away from the
#      rule the rest of the plugin derives series with.
#
# An addon's manifest `version` resolves NOTHING, by design. It is the ADDON's
# own version, not the core's: most modules in this ecosystem declare a short
# form ("0.3.1") that names no series at all, and even a series-prefixed value
# survives a code-level upgrade unbumped, so it can name an EARLIER series than
# the checkout it sits in. Reading its first two components as a series is what
# turned the manifest version "0.3.1" into the series "0.3" - a series no
# checkout can ever declare, so no config resolved, the eslint oracle never ran
# once, and the run still printed a clean Tier-2 scan underneath it. The SSOT
# surfaces such a value as an UNCONFIRMED hint; this gate quotes the hint and
# never lints against it.
# ---------------------------------------------------------------------------
# Sets TARGET_SERIES / TARGET_SERIES_SRC / TARGET_SERIES_WEAK as GLOBALS and
# returns 0/1 - it does not print the series. A `$(...)` capture would run the
# whole function in a subshell, where every global it set dies unread: that is
# why the provenance and the weak-evidence note must travel as state, not as
# stdout, or the run reports its series "from " nowhere at all.
TARGET_SERIES=""
TARGET_SERIES_SRC=""
TARGET_SERIES_WEAK=""
_resolve_target_series() {
    local root ssot out
    TARGET_SERIES=""
    TARGET_SERIES_SRC=""
    TARGET_SERIES_WEAK=""
    if [[ "$SERIES_ARG_GIVEN" == "true" ]]; then
        local _series_re='^[0-9]+\.[0-9]+$'
        if [[ "$SERIES_ARG" =~ $_series_re ]]; then
            TARGET_SERIES="$SERIES_ARG"
            TARGET_SERIES_SRC="--series argument"
            return 0
        fi
        TARGET_SERIES_WEAK="the --series argument '$SERIES_ARG' is not a series (expected <major>.<minor>)"
        return 1
    fi
    if [[ -n "${ODOO_SERIES:-}" ]]; then
        TARGET_SERIES="$ODOO_SERIES"
        TARGET_SERIES_SRC="ODOO_SERIES override"
        return 0
    fi
    root="${WORKTREE_TOP:-$PWD}"
    ssot="${CLAUDE_PLUGIN_ROOT}/scripts/lib/odoo_series.py"
    [[ -d "$root" && -f "$ssot" ]] || return 1
    _have python3 || return 1
    # The SSOT prints shlex-quoted KEY=VALUE lines. Clear them first: a stale
    # value from an earlier call must never be read as this call's answer.
    SERIES_STATUS=""; SERIES=""; SERIES_STEP=""; SERIES_ERA=""; SERIES_EVIDENCE=""; SERIES_HINT=""
    out="$(python3 "$ssot" detect "$root" 2>/dev/null || true)"
    [[ -n "$out" ]] || return 1
    eval "$out"
    if [[ "${SERIES_STATUS:-}" == "OK" && -n "${SERIES:-}" ]]; then
        TARGET_SERIES="$SERIES"
        TARGET_SERIES_SRC="scripts/lib/odoo_series.py step ${SERIES_STEP:-?}${SERIES_EVIDENCE:+, evidence \"$SERIES_EVIDENCE\"}"
        return 0
    fi
    # NEEDS_CONTEXT. Carry whatever the SSOT saw so the refusal is actionable.
    TARGET_SERIES_WEAK="${SERIES_HINT:-}"
    [[ -n "$TARGET_SERIES_WEAK" ]] || TARGET_SERIES_WEAK="${SERIES_ERA:+era ${SERIES_ERA} only}"
    return 1
}

# ---------------------------------------------------------------------------
# _odoo_checkout_for_series <series>
# Finds the Odoo checkout under ODOO_GIT_BASE that DECLARES <series> in its own
# odoo/release.py (never by directory name). Sets, as globals:
#   ODOO_CHECKOUT      the matching checkout ("" when none); one that ships
#                      addons/web/tooling/_eslintrc.json is preferred
#   SERIES_SEEN        every series the scanned checkouts declare (space-separated)
#   TOOLING_DIR_SEEN   true when a matching checkout has addons/web/tooling
# Shared by Tier 1 (the eslint config) and Tier 2 (import resolution).
# ---------------------------------------------------------------------------
ODOO_CHECKOUT=""
SERIES_SEEN=""
TOOLING_DIR_SEEN=false
_odoo_checkout_for_series() {
    local want="$1" _odoo_dir _cand_series _tooling
    ODOO_CHECKOUT=""
    SERIES_SEEN=""
    TOOLING_DIR_SEEN=false
    [[ -n "$want" ]] || return 1
    while IFS= read -r _odoo_dir; do
        [[ -n "$_odoo_dir" ]] || continue
        _cand_series="$(_series_of_odoo_checkout "$_odoo_dir" || true)"
        [[ -n "$_cand_series" ]] || continue
        case " $SERIES_SEEN " in *" $_cand_series "*) ;; *) SERIES_SEEN="$SERIES_SEEN$_cand_series ";; esac
        [[ "$_cand_series" == "$want" ]] || continue
        _tooling="$_odoo_dir/addons/web/tooling"
        [[ -d "$_tooling" ]] && TOOLING_DIR_SEEN=true
        [[ -n "$ODOO_CHECKOUT" ]] || ODOO_CHECKOUT="$_odoo_dir"
        if [[ -f "$_tooling/_eslintrc.json" ]]; then
            ODOO_CHECKOUT="$_odoo_dir"
            break
        fi
    done < <(find "$ODOO_GIT_BASE" -maxdepth 2 -name "odoo-bin" 2>/dev/null \
             | xargs -I{} dirname {} 2>/dev/null | sort)
    [[ -n "$ODOO_CHECKOUT" ]]
}

# ---------------------------------------------------------------------------
# _resolve_series_python
# Picks the interpreter the reference checks run with and sets, as globals:
#   SERIES_PY      the interpreter ("python3" when nothing better is known)
#   SERIES_PY_SRC  where that choice came from
# Order: --python argument, VERIFY_FRONTEND_PYTHON, the `python` of the instance catalog row
# of the resolved target series, the host's python3 (which may have lxml; the plugin's own Python
# never has). An explicit choice is used as given. The catalog
# value is used only when it is executable; a recorded interpreter that is gone is named and
# skipped, because the catalog is a record, not a promise.
# ---------------------------------------------------------------------------
SERIES_PY="$(host_python3)"
SERIES_PY_SRC="default python3 on PATH"
_resolve_series_python() {
    local io resolver catalog row
    SERIES_PY="$(host_python3)"
    SERIES_PY_SRC="default python3 on PATH"
    if [[ -n "$PYTHON_ARG" ]]; then
        SERIES_PY="$PYTHON_ARG"; SERIES_PY_SRC="--python argument"; return 0
    fi
    if [[ -n "${VERIFY_FRONTEND_PYTHON:-}" ]]; then
        SERIES_PY="$VERIFY_FRONTEND_PYTHON"; SERIES_PY_SRC="VERIFY_FRONTEND_PYTHON"; return 0
    fi
    [[ -n "$TARGET_SERIES" ]] || return 0
    io="${CLAUDE_PLUGIN_ROOT}/scripts/lib/instances_io.py"
    resolver="${CLAUDE_PLUGIN_ROOT}/scripts/lib/resolve_instances.sh"
    [[ -f "$io" && -f "$resolver" ]] && _have python3 || return 0
    catalog="$(bash "$resolver" --path 2>/dev/null || true)"
    [[ -n "$catalog" ]] || return 0
    row="$(python3 "$io" python "$catalog" "$TARGET_SERIES" 2>/dev/null || true)"
    [[ -n "$row" ]] || return 0
    if [[ -x "$row" ]]; then
        SERIES_PY="$row"; SERIES_PY_SRC="instance catalog row of series $TARGET_SERIES"
    else
        _info "the instance catalog records python $row for series $TARGET_SERIES but it is not executable - using the default python3"
    fi
    return 0
}

# ---------------------------------------------------------------------------
# Collect file list
# ---------------------------------------------------------------------------
SERIES_ARG=""
SERIES_ARG_GIVEN=false
PYTHON_ARG=""
_FILE_ARGS=()
while [[ $# -gt 0 ]]; do
    case "$1" in
        --series)
            SERIES_ARG_GIVEN=true
            SERIES_ARG="${2:-}"
            if [[ $# -ge 2 ]]; then shift 2; else shift; fi
            ;;
        --series=*)
            SERIES_ARG_GIVEN=true
            SERIES_ARG="${1#--series=}"
            shift
            ;;
        --python)
            PYTHON_ARG="${2:-}"
            if [[ $# -ge 2 ]]; then shift 2; else shift; fi
            ;;
        --python=*)
            PYTHON_ARG="${1#--python=}"
            shift
            ;;
        --)
            shift
            while [[ $# -gt 0 ]]; do _FILE_ARGS+=("$1"); shift; done
            ;;
        *)
            _FILE_ARGS+=("$1")
            shift
            ;;
    esac
done

if [[ ${#_FILE_ARGS[@]} -gt 0 ]]; then
    FILES=("${_FILE_ARGS[@]}")
else
    # Default: files changed relative to base.
    # `mapfile` is bash 4+; read in a loop instead so this runs on macOS bash 3.2.
    FILES=()
    while IFS= read -r _line; do
        FILES+=("$_line")
    done < <(git diff --name-only "${VERIFY_BASE}" 2>/dev/null || true)
fi

# Filter to existing files only (ignore deletions)
EXISTING_FILES=()
for f in "${FILES[@]:-}"; do
    [[ -n "$f" && -f "$f" ]] && EXISTING_FILES+=("$f")
done

if [[ ${#EXISTING_FILES[@]} -eq 0 ]]; then
    echo "verify-frontend: no files to check."
    exit 0
fi

echo "============================================================"
echo " verify-frontend - ${#EXISTING_FILES[@]} file(s)"
echo "============================================================"

# ---------------------------------------------------------------------------
# Split by extension
# ---------------------------------------------------------------------------
PY_FILES=()
JS_FILES=()
SCSS_FILES=()
TEMPLATE_FILES=()   # .xml / .html (OWL templates)

for f in "${EXISTING_FILES[@]}"; do
    case "$f" in
        *.py)                PY_FILES+=("$f") ;;
        *.js)                JS_FILES+=("$f") ;;
        *.scss|*.css)        SCSS_FILES+=("$f") ;;
        *.xml|*.html)        TEMPLATE_FILES+=("$f") ;;
    esac
done

# ===========================================================================
# TIER 1 - FORMAT / LINT
# ===========================================================================
echo
echo "--- Tier 1: Format / Lint ---"

# Resolve the target series ONCE, here, when JS, XML or a stylesheet is in scope: Tier 1 picks
# its eslint config from the matching checkout and Tier 2 resolves imports and the dark bundle
# against it.
if [[ ${#JS_FILES[@]} -gt 0 || ${#TEMPLATE_FILES[@]} -gt 0 || ${#SCSS_FILES[@]} -gt 0 ]]; then
    _resolve_target_series || true
    if [[ -n "$TARGET_SERIES" ]]; then
        _info "target Odoo series: $TARGET_SERIES [source: $TARGET_SERIES_SRC]"
        _odoo_checkout_for_series "$TARGET_SERIES" || true
    fi
    _resolve_series_python
    _info "python for the reference checks: $SERIES_PY [source: $SERIES_PY_SRC]"
fi

# ---------------------------------------------------------------------------
# T1-A: Python - ruff check (never ruff format)
# ---------------------------------------------------------------------------
if [[ ${#PY_FILES[@]} -gt 0 ]]; then
    echo
    echo "  Python files (${#PY_FILES[@]}):"
    if _have ruff; then
        # Detect line-length from the nearest pyproject.toml or ruff.toml
        RUFF_EXTRA_ARGS=()
        _PYPROJECT=""
        # Walk up from the first Python file's location to find pyproject.toml
        _SEARCH_DIR="$(dirname "${PY_FILES[0]}")"
        while [[ "$_SEARCH_DIR" != "/" && "$_SEARCH_DIR" != "." ]]; do
            if [[ -f "$_SEARCH_DIR/pyproject.toml" ]]; then
                _PYPROJECT="$_SEARCH_DIR/pyproject.toml"
                break
            elif [[ -f "$_SEARCH_DIR/ruff.toml" ]]; then
                _PYPROJECT="$_SEARCH_DIR/ruff.toml"
                break
            fi
            _SEARCH_DIR="$(dirname "$_SEARCH_DIR")"
        done
        # Also check repo root (pwd) as fallback
        if [[ -z "$_PYPROJECT" ]]; then
            if [[ -f "pyproject.toml" ]]; then
                _PYPROJECT="pyproject.toml"
            elif [[ -f "ruff.toml" ]]; then
                _PYPROJECT="ruff.toml"
            fi
        fi

        if [[ -n "$_PYPROJECT" ]]; then
            _LINE_LEN="$(python3 - "$_PYPROJECT" <<'PY' 2>/dev/null || true
import sys
try:
    content = open(sys.argv[1]).read()
    # Try TOML parsing via stdlib (Python 3.11+) first, then regex fallback
    try:
        import tomllib
        with open(sys.argv[1], "rb") as fh:
            data = tomllib.load(fh)
        ll = (data.get("tool", {}).get("ruff", {}).get("line-length")
              or data.get("tool", {}).get("ruff", {}).get("format", {}).get("line-length")
              or data.get("line-length"))
        if ll:
            print(str(ll))
    except (ImportError, AttributeError):
        import re
        m = re.search(r'line-length\s*=\s*(\d+)', content)
        if m:
            print(m.group(1))
except Exception:
    pass
PY
)"
            if [[ -n "$_LINE_LEN" ]]; then
                _info "ruff: reading line-length=$_LINE_LEN from $_PYPROJECT"
                RUFF_EXTRA_ARGS=("--line-length" "$_LINE_LEN")
            else
                _info "ruff: no line-length in $_PYPROJECT - using ruff default"
            fi
        else
            _info "ruff: no pyproject.toml/ruff.toml found - using ruff default"
        fi

        # Run ruff check (read-only; never ruff format).
        # Guard the array expansion: an empty array under `set -u` aborts on bash 3.2.
        T1_PY_STATUS="RAN (ruff check, ${#PY_FILES[@]} file(s))"
        if ruff check ${RUFF_EXTRA_ARGS[@]+"${RUFF_EXTRA_ARGS[@]}"} "${PY_FILES[@]}" 2>&1; then
            _ok "ruff check passed"
        else
            _block "ruff check failed (see output above)"
        fi
    else
        _warn "ruff not found - skipping Python lint (install ruff to enable HARD check)"
        T1_PY_STATUS="DID NOT RUN (ruff not installed)"
    fi
else
    T1_PY_STATUS="n/a (no .py files in scope)"
fi

# ---------------------------------------------------------------------------
# T1-B: JavaScript - repo-pinned eslint oracle (the gate Runbot runs).
#   eslint --no-eslintrc -c <web/tooling/_eslintrc.json> \
#          --resolve-plugins-relative-to <MAIN_ROOT> <files>
# Absence / version-mismatch / v14-no-gate -> CANNOT-VERIFY (exit 2), never PASS.
# ---------------------------------------------------------------------------
if [[ ${#JS_FILES[@]} -eq 0 ]]; then
    T1_JS_STATUS="n/a (no .js files in scope)"
else
    echo
    echo "  JavaScript files (${#JS_FILES[@]}):"

    # --- Locate the eslint config (the -c argument) -------------------------
    # The real Runbot oracle is eslint driven by addons/web/tooling/_eslintrc.json.
    # Resolution order:
    #   (1) repo-committed root .eslintrc* (the target repo's own committed config)
    #   (2) <odoo_checkout>/addons/web/tooling/_eslintrc.json  (v17+: embedded prettier rule)
    #       or _prettierrc.json (v15-v16: eslint still run via _eslintrc.json when present)
    # No shipped-fallback path produces a PASS: without an _eslintrc.json the gate
    # cannot reproduce the real oracle, so it is CANNOT-VERIFY, not a soft pass.
    ESLINTRC=""
    ESLINTRC_SRC=""
    PKG_JSON=""          # for the prettier version pin

    # (1) Repo-committed root eslintrc.
    for _rc in .eslintrc.json .eslintrc.js .eslintrc.cjs .eslintrc.yaml .eslintrc.yml .eslintrc; do
        if [[ -f "$_rc" ]]; then
            ESLINTRC="$_rc"
            ESLINTRC_SRC="repo-committed root $_rc"
            [[ -f "package.json" ]] && PKG_JSON="package.json"
            break
        fi
    done

    # (2) Odoo checkout web/tooling/_eslintrc.json - FROM THE TARGET SERIES' CHECKOUT.
    # The config is series-specific, so "whichever checkout `find` returned first" is not a
    # resolution: on any machine holding several checkouts it lints e.g. 17.0 sources with
    # 15.0's es2019 oracle and reports failures the real gate never raises. Resolve the series
    # the sources are written against, then take the checkout that DECLARES that series.
    if [[ -z "$ESLINTRC" && -n "$ODOO_CHECKOUT" ]]; then
        _tooling="$ODOO_CHECKOUT/addons/web/tooling"
        if [[ -f "$_tooling/_eslintrc.json" ]]; then
            ESLINTRC="$_tooling/_eslintrc.json"
            ESLINTRC_SRC="odoo $TARGET_SERIES checkout tooling: $ESLINTRC"
            [[ -f "$_tooling/_package.json" ]] && PKG_JSON="$_tooling/_package.json"
        fi
    fi

    if [[ -z "$ESLINTRC" ]]; then
        # No usable eslintrc. Each branch names WHY, because the remedies differ: declare the
        # series, clone the matching checkout, or accept that this series ships no JS gate.
        if [[ -z "$TARGET_SERIES" ]]; then
            T1_JS_STATUS="DID NOT RUN (target Odoo series unresolved)"
            _cannot_verify "the target Odoo series is unresolved${TARGET_SERIES_WEAK:+ (weak evidence only, NOT used: $TARGET_SERIES_WEAK)}; the web/tooling eslint config is series-specific, so no checkout can be chosen and the eslint oracle did NOT run. Pin it and re-run with --series <X.Y> or ODOO_SERIES=<series> - DO NOT treat as pass"
        elif [[ "$TOOLING_DIR_SEEN" == "true" ]]; then
            T1_JS_STATUS="DID NOT RUN ($TARGET_SERIES ships no _eslintrc.json)"
            _cannot_verify "the $TARGET_SERIES checkout has addons/web/tooling but no _eslintrc.json (pre-v17 / v14 layout has no JS lint gate); the eslint oracle did NOT run - DO NOT treat as pass"
        elif [[ -n "$SERIES_SEEN" ]]; then
            T1_JS_STATUS="DID NOT RUN (no $TARGET_SERIES checkout under $ODOO_GIT_BASE)"
            _cannot_verify "no Odoo checkout for series $TARGET_SERIES under $ODOO_GIT_BASE (checkouts found: ${SERIES_SEEN% }); another series' _eslintrc.json would run an oracle Runbot never runs, so the eslint oracle did NOT run - DO NOT treat as pass"
        else
            T1_JS_STATUS="DID NOT RUN (no eslint config found)"
            _cannot_verify "no eslint config found (repo root .eslintrc* / Odoo addons/web/tooling/_eslintrc.json); the JS lint oracle did NOT run - DO NOT treat as pass"
        fi
    else
        _info "JS eslint config: $ESLINTRC_SRC"

        # --- Resolve eslint (repo-pinned; never global command -v) ----------
        ESLINT="$(_resolve_repo_bin eslint || true)"
        if [[ -z "$ESLINT" ]]; then
            T1_JS_STATUS="DID NOT RUN (eslint binary not resolvable)"
            _cannot_verify "eslint not resolvable from ${WORKTREE_TOP:-<cwd>}/node_modules/.bin or main worktree ${MAIN_ROOT:-<none>}/node_modules/.bin; npx --no-install unavailable - DO NOT treat as pass"
        else
            # --- Prettier version-pin pre-check -----------------------------
            # eslint-plugin-prettier delegates to prettier; a resolved prettier whose
            # major differs from the repo pin produces directionally opposite results.
            # On any detectable mismatch -> CANNOT-VERIFY (do not run a misleading gate).
            PRETTIER="$(_resolve_repo_bin prettier || true)"
            _PIN_MISMATCH=false
            if [[ -n "$PKG_JSON" && -f "$PKG_JSON" && -n "$PRETTIER" ]]; then
                _PINNED_PRETTIER="$(python3 - "$PKG_JSON" <<'PY' 2>/dev/null || true
import json, re, sys
try:
    with open(sys.argv[1]) as fh:
        data = json.load(fh)
    spec = ""
    for sect in ("devDependencies", "dependencies"):
        spec = (data.get(sect) or {}).get("prettier") or spec
    m = re.search(r'(\d+)', spec or "")
    if m:
        print(m.group(1))
except Exception:
    pass
PY
)"
                # shellcheck disable=SC2086
                _RESOLVED_PRETTIER="$($PRETTIER --version 2>/dev/null | grep -oE '[0-9]+' | head -1 || true)"
                if [[ -n "$_PINNED_PRETTIER" && -n "$_RESOLVED_PRETTIER" \
                      && "$_PINNED_PRETTIER" != "$_RESOLVED_PRETTIER" ]]; then
                    _PIN_MISMATCH=true
                    T1_JS_STATUS="DID NOT RUN (prettier version pin mismatch)"
                    _cannot_verify "prettier version mismatch: resolved major $_RESOLVED_PRETTIER vs repo pin $_PINNED_PRETTIER ($PKG_JSON); the eslint-plugin-prettier result would be unreliable - DO NOT treat as pass"
                fi
            fi

            if [[ "$_PIN_MISMATCH" != "true" ]]; then
                # --resolve-plugins-relative-to pins eslint-plugin-prettier + prettier to
                # the repo's node_modules. MAIN_ROOT is the resolved main-worktree root.
                _RESOLVE_ROOT="${MAIN_ROOT:-$WORKTREE_TOP}"
                _info "running: eslint --no-eslintrc -c $ESLINTRC --resolve-plugins-relative-to $_RESOLVE_ROOT"
                # `--ignore-pattern '!.*'` lifts eslint's default skip of dot-directories (a
                # worktree under `.claude/` or `.upg-worktrees/`); the repo's own .eslintignore
                # still applies. The report is JSON so the run can tell a linted file from a
                # skipped one - a skipped file passes silently in eslint's own exit code.
                _SCRATCH="$(source "${CLAUDE_PLUGIN_ROOT}/scripts/lib/state_reclaim.sh" 2>/dev/null && odoo_ai_scratch_dir 2>/dev/null || true)"
                _ESLINT_REPORT=""; _ESLINT_ERR=""
                [[ -z "$_SCRATCH" ]] || { _ESLINT_REPORT="$(mktemp -p "$_SCRATCH")"; _ESLINT_ERR="$(mktemp -p "$_SCRATCH")"; }
                _ESLINT_RC=0
                if [[ -n "$_ESLINT_REPORT" && -n "$_ESLINT_ERR" ]]; then
                    # shellcheck disable=SC2086
                    $ESLINT --no-eslintrc \
                            -c "$ESLINTRC" \
                            --resolve-plugins-relative-to "$_RESOLVE_ROOT" \
                            --ignore-pattern '!.*' \
                            --format json --output-file "$_ESLINT_REPORT" \
                            "${JS_FILES[@]}" 2>"$_ESLINT_ERR" || _ESLINT_RC=$?
                else
                    _ESLINT_RC=125
                fi
                _REPORT_TOOL="${CLAUDE_PLUGIN_ROOT}/scripts/lib/eslint_report.py"
                _ESLINT_COUNTS=""
                if _have python3 && [[ -f "$_REPORT_TOOL" && $_ESLINT_RC -le 1 ]]; then
                    _ESLINT_COUNTS="$(python3 "$_REPORT_TOOL" counts "$_ESLINT_REPORT" 2>/dev/null || true)"
                fi
                if [[ -z "$_ESLINT_COUNTS" ]]; then
                    T1_JS_STATUS="DID NOT RUN (eslint produced no readable report, exit $_ESLINT_RC)"
                    [[ -z "$_ESLINT_ERR" ]] || cat "$_ESLINT_ERR"
                    _cannot_verify "eslint exited $_ESLINT_RC without a readable report (config $ESLINTRC_SRC), so no file was verified as linted - DO NOT treat as pass"
                else
                    _LINTED=0; _IGNORED=0; _ERRORS=0; _WARNINGS=0
                    for _kv in $_ESLINT_COUNTS; do
                        case "$_kv" in
                            LINTED=*)   _LINTED="${_kv#LINTED=}" ;;
                            IGNORED=*)  _IGNORED="${_kv#IGNORED=}" ;;
                            ERRORS=*)   _ERRORS="${_kv#ERRORS=}" ;;
                            WARNINGS=*) _WARNINGS="${_kv#WARNINGS=}" ;;
                        esac
                    done
                    python3 "$_REPORT_TOOL" problems "$_ESLINT_REPORT" 2>/dev/null || true
                    if [[ "$_LINTED" -eq 0 ]]; then
                        T1_JS_STATUS="DID NOT RUN (eslint linted none of the ${#JS_FILES[@]} file(s): all ignored)"
                        _cannot_verify "eslint skipped every JS file in scope (see the 'ignored by eslint' lines above), so nothing was linted - DO NOT treat as pass"
                    else
                        T1_JS_STATUS="RAN (eslint, config from $ESLINTRC_SRC; $_LINTED of ${#JS_FILES[@]} file(s) linted)"
                        [[ "$_IGNORED" -eq 0 ]] || _info "eslint skipped $_IGNORED file(s) that the repo's own .eslintignore excludes"
                        if [[ "$_ERRORS" -eq 0 && $_ESLINT_RC -eq 0 ]]; then
                            _ok "eslint passed (repo-pinned oracle, config $ESLINTRC_SRC)"
                        else
                            _block "eslint reported issues (repo-pinned oracle, config $ESLINTRC_SRC) - fix the lint/prettier errors above"
                        fi
                    fi
                fi
                rm -f ${_ESLINT_REPORT:+"$_ESLINT_REPORT"} ${_ESLINT_ERR:+"$_ESLINT_ERR"}
            fi
        fi
    fi
fi

# ===========================================================================
# TIER 2 - STATIC OWL/SCSS (grep/ERE, always runs)
# ===========================================================================
echo
echo "--- Tier 2: Static OWL/SCSS (always runs) ---"

if [[ ! -f "$RULES_FILE" ]]; then
    T2_STATUS="DID NOT RUN (rules file not found: $RULES_FILE)"
    _warn "rules file not found: $RULES_FILE - skipping Tier 2"
else
    # Combine files by applicability
    OWL_FILES=("${JS_FILES[@]:-}" "${TEMPLATE_FILES[@]:-}")
    # .scss scanned for classes 4 and 5 only (filter in rule-apply loop below)

    _apply_rule_to_file() {
        local pattern="$1"
        local severity="$2"
        local message="$3"
        local file="$4"
        local scss_only="${5:-false}"

        # scss_only rules only apply to .scss/.css files
        if [[ "$scss_only" == "true" ]]; then
            case "$file" in *.scss|*.css) ;; *) return 0 ;; esac
        fi

        local matched_lines

        if [[ "$message" == "class-1:"* ]]; then
            # Class-1: two-stage check for bare arrow free-identifier.
            # Stage 1: match the arrow pattern.
            # Stage 2: exclude lines where this./props. immediately precedes the call
            #          (the grep -v filter keeps only truly bare-ident cases).
            # Also skip XML comment lines (<!-- ... -->).
            matched_lines=$(grep -nE "$pattern" "$file" 2>/dev/null \
                | grep -vE 't-on[-a-zA-Z.]*=["\'"'"'][(][^)]*[)] =>[[:space:]]*(this|props)\.' \
                | grep -vE '^[0-9]+:[[:space:]]*<!--' \
                || true)

        elif [[ "$message" == "class-2:"* ]]; then
            # Class-2: useService("ui") warn ONLY when NOT wrapped in useState() on same line.
            # If the line also contains useState(, it is the correct pattern - skip it.
            matched_lines=$(grep -nE "$pattern" "$file" 2>/dev/null \
                | grep -vE 'useState[(]' \
                | grep -vE '^[0-9]+:[[:space:]]*//' \
                || true)

        elif [[ "$message" == "class-3:"* ]]; then
            # Class-3: raw contenteditable in an OWL *template*.
            # Only applies to template files (.xml/.html) - a bare `contenteditable=`
            # in .js is almost always a CSS/attribute SELECTOR string
            # (e.g. querySelector("[contenteditable=true]")), which is legitimate and
            # must NOT block. Restricting to templates removes that false positive.
            case "$file" in
                *.xml|*.html) ;;
                *) return 0 ;;
            esac
            # Anchor on the template-attribute form: contenteditable= followed by a
            # quote (contenteditable="true" / ='true'), not an unquoted selector token.
            # Skip XML/HTML comment lines.
            matched_lines=$(grep -nE "$pattern" "$file" 2>/dev/null \
                | grep -vE '^[0-9]+:[[:space:]]*<!--' \
                || true)

        elif [[ "$message" == "class-6:"* ]]; then
            # Class-6: t-set-slot="body" - skip XML comment lines.
            matched_lines=$(grep -nE "$pattern" "$file" 2>/dev/null \
                | grep -vE '^[0-9]+:[[:space:]]*<!--' \
                || true)

        else
            matched_lines=$(grep -nE "$pattern" "$file" 2>/dev/null || true)
        fi

        [[ -z "$matched_lines" ]] && return 0

        while IFS= read -r line; do
            [[ -z "$line" ]] && continue
            local lineno="${line%%:*}"
            local content="${line#*:}"
            if [[ "$severity" == "BLOCK" ]]; then
                _block "$file:$lineno - $message"
                echo "         matched: $content"
            else
                _warn "$file:$lineno - $message"
                echo "         matched: $content"
            fi
        done <<< "$matched_lines"
    }

    # Parse rules file and apply each rule. Build the list by APPEND, never by
    # splicing `"${arr[@]:-}"`: that idiom contributes one EMPTY STRING per empty
    # source array, so the list was never length 0 and a Python-only change took
    # the scan branch, scanned nothing, and still printed a clean Tier-2 line.
    ALL_SCAN_FILES=()
    for _scan_candidate in "${OWL_FILES[@]:-}" "${SCSS_FILES[@]:-}"; do
        if [[ -n "$_scan_candidate" && -f "$_scan_candidate" ]]; then
            ALL_SCAN_FILES+=("$_scan_candidate")
        fi
    done
    if [[ ${#ALL_SCAN_FILES[@]} -eq 0 ]]; then
        T2_STATUS="n/a (no .js/.xml/.html/.scss files in scope)"
        _skip "no .js/.xml/.html/.scss files - Tier 2 skipped"
    else
        T2_STATUS="RAN (${#ALL_SCAN_FILES[@]} file(s) scanned)"
        # Snapshot the counters so the clean line below speaks for TIER 2 ONLY.
        # Reading the global counters made it a statement about the whole run: a
        # single ruff warning in Tier 1 silenced it, and - worse the other way -
        # its wording invited a reader to take it as the run's verdict while the
        # JS oracle above may never have run at all.
        _T2_BLOCK_BEFORE=$BLOCK_COUNT
        _T2_WARN_BEFORE=$WARN_COUNT
        while IFS='|' read -r pattern severity message || [[ -n "$pattern" ]]; do
            # Skip comments and blank lines
            [[ -z "${pattern// }" || "${pattern:0:1}" == "#" ]] && continue

            # Determine if this is a SCSS-only rule (classes 4 and 5)
            local_scss_only=false
            if [[ "$message" == "class-4:"* || "$message" == "class-5:"* ]]; then
                local_scss_only=true
            fi

            # Apply to each file
            for scan_file in "${ALL_SCAN_FILES[@]:-}"; do
                [[ -z "$scan_file" || ! -f "$scan_file" ]] && continue
                # SCSS-only rules: skip non-scss files
                if [[ "$local_scss_only" == "true" ]]; then
                    case "$scan_file" in *.scss|*.css) ;; *) continue ;; esac
                fi
                # Non-SCSS rules: skip scss files (Tier-2 classes 1/2/3/6 are JS/XML only)
                if [[ "$local_scss_only" == "false" ]]; then
                    case "$scan_file" in *.scss|*.css) continue ;; esac
                fi
                _apply_rule_to_file "$pattern" "$severity" "$message" "$scan_file" "$local_scss_only"
            done
        done < "$RULES_FILE"

        # Report clean if no issues from Tier 2 - scoped to Tier 2's own delta.
        if [[ $BLOCK_COUNT -eq $_T2_BLOCK_BEFORE && $WARN_COUNT -eq $_T2_WARN_BEFORE ]]; then
            _ok "Tier 2 static scan: no issues (this line covers Tier 2 only - see the Summary ledger for the other tiers)"
        fi
    fi
fi

# ---------------------------------------------------------------------------
# T2-REFS: new JS imports resolve, xpath insertions keep t-if/t-else chains whole, and the
# added lines fix no colour scheme (dark sheets registered, no literal colour).
# scripts/lib/frontend_static_checks.py prints BLOCK|WARN|INFO|UNRUN|<file>:<line>|<code>|<message>.
# Addons dirs searched: the worktree top, the parent of every changed file's module, and the
# resolved Odoo checkout's addons dirs (when the series resolved to one).
# ---------------------------------------------------------------------------
STATIC_CHECKS="${CLAUDE_PLUGIN_ROOT}/scripts/lib/frontend_static_checks.py"
XML_FILES=()
for _f in "${TEMPLATE_FILES[@]:-}"; do
    case "$_f" in *.xml) XML_FILES+=("$_f") ;; esac
done
if [[ ${#JS_FILES[@]} -eq 0 && ${#XML_FILES[@]} -eq 0 && ${#SCSS_FILES[@]} -eq 0 ]]; then
    T2_REFS_STATUS="n/a (no .js/.xml/.scss files in scope)"
elif [[ ! -f "$STATIC_CHECKS" ]] || ! command -v "$SERIES_PY" >/dev/null 2>&1; then
    T2_REFS_STATUS="DID NOT RUN (interpreter $SERIES_PY not runnable)"
    _cannot_verify "the interpreter $SERIES_PY [source: $SERIES_PY_SRC] is not runnable, so the import, xpath and colour scheme checks did NOT run - DO NOT treat as pass"
else
    ADDONS_DIR_ARGS=()
    _ADDONS_SEEN=""
    _add_addons_dir() {
        [[ -n "$1" && -d "$1" ]] || return 0
        case "|$_ADDONS_SEEN|" in *"|$1|"*) return 0 ;; esac
        _ADDONS_SEEN="$_ADDONS_SEEN|$1"
        ADDONS_DIR_ARGS+=(--addons-dir "$1")
    }
    _add_addons_dir "$WORKTREE_TOP"
    for _f in "${JS_FILES[@]:-}" "${XML_FILES[@]:-}"; do
        [[ -n "$_f" ]] || continue
        _d="$(cd "$(dirname "$_f")" 2>/dev/null && pwd || true)"
        while [[ -n "$_d" && "$_d" != "/" ]]; do
            if [[ -f "$_d/__manifest__.py" || -f "$_d/__openerp__.py" ]]; then
                _add_addons_dir "$(dirname "$_d")"
                break
            fi
            _d="$(dirname "$_d")"
        done
    done
    if [[ -n "$ODOO_CHECKOUT" ]]; then
        _add_addons_dir "$ODOO_CHECKOUT/addons"
        _add_addons_dir "$ODOO_CHECKOUT/odoo/addons"
    fi
    T2_REFS_STATUS="RAN (${#JS_FILES[@]} js import file(s), ${#XML_FILES[@]} xml xpath file(s), $(( ${#JS_FILES[@]} + ${#XML_FILES[@]} + ${#SCSS_FILES[@]} )) scheme file(s))"
    _REFS_OUT=""
    _run_static_check() {
        local out
        if ! out="$("$SERIES_PY" "$STATIC_CHECKS" "$@" 2>&1)"; then
            T2_REFS_STATUS="DID NOT RUN (frontend_static_checks.py failed under $SERIES_PY: ${out##*$'\n'})"
            _cannot_verify "a reference check failed under $SERIES_PY [source: $SERIES_PY_SRC] and did NOT run - DO NOT treat as pass"
            return 0
        fi
        _REFS_OUT="${_REFS_OUT}${out}"$'\n'
    }
    if [[ ${#JS_FILES[@]} -gt 0 ]]; then
        _run_static_check imports ${ADDONS_DIR_ARGS[@]+"${ADDONS_DIR_ARGS[@]}"} --base "$VERIFY_BASE" "${JS_FILES[@]}"
    fi
    if [[ ${#XML_FILES[@]} -gt 0 ]]; then
        _run_static_check xpath-branch ${ADDONS_DIR_ARGS[@]+"${ADDONS_DIR_ARGS[@]}"} "${XML_FILES[@]}"
    fi
    _SCHEME_ROOT_ARGS=()
    [[ -z "$ODOO_CHECKOUT" ]] || _SCHEME_ROOT_ARGS=(--odoo-root "$ODOO_CHECKOUT")
    _run_static_check scheme ${_SCHEME_ROOT_ARGS[@]+"${_SCHEME_ROOT_ARGS[@]}"} --base "$VERIFY_BASE" \
        ${SCSS_FILES[@]+"${SCSS_FILES[@]}"} ${XML_FILES[@]+"${XML_FILES[@]}"} ${JS_FILES[@]+"${JS_FILES[@]}"}
    _REFS_BLOCK_BEFORE=$BLOCK_COUNT
    _REFS_WARN_BEFORE=$WARN_COUNT
    while IFS='|' read -r _sev _loc _code _msg; do
        case "$_sev" in
            BLOCK) _block "$_loc - $_code: $_msg" ;;
            WARN)  _warn  "$_loc - $_code: $_msg" ;;
            INFO)  _info  "$_loc - $_code: $_msg" ;;
            UNRUN)
                _cannot_verify "$_loc - $_code: $_msg [interpreter source: $SERIES_PY_SRC] - DO NOT treat as pass"
                [[ "$T2_REFS_STATUS" == RAN* ]] \
                    && T2_REFS_STATUS="DID NOT RUN (a reference check needs a library $SERIES_PY lacks)"
                ;;
        esac
    done <<< "$_REFS_OUT"
    if [[ $BLOCK_COUNT -eq $_REFS_BLOCK_BEFORE && $WARN_COUNT -eq $_REFS_WARN_BEFORE \
          && "$T2_REFS_STATUS" == RAN* ]]; then
        _ok "Tier 2 reference checks (new imports, xpath branches, colour scheme): no issues"
    fi
fi

# ===========================================================================
# TIER 3 - RUNTIME SMOKE (optional)
# ===========================================================================
echo
echo "--- Tier 3: Runtime Smoke ---"
if [[ -z "${ODOO_INSTANCE_URL:-}" ]]; then
    T3_STATUS="not configured (optional - ODOO_INSTANCE_URL unset)"
    _skip "ODOO_INSTANCE_URL not set - runtime smoke skipped (not a blocking condition)"
else
    _info "ODOO_INSTANCE_URL=$ODOO_INSTANCE_URL - checking /web/login reachability"
    if _have curl; then
        T3_STATUS="RAN (smoke against $ODOO_INSTANCE_URL)"
        if curl -sf -o /dev/null --max-time 10 "${ODOO_INSTANCE_URL}/web/login" 2>/dev/null; then
            _ok "Instance reachable at ${ODOO_INSTANCE_URL}/web/login"
        else
            _warn "Instance not responding at ${ODOO_INSTANCE_URL}/web/login (non-blocking)"
        fi
    else
        T3_STATUS="DID NOT RUN (curl not available)"
        _skip "curl not available - skipping runtime smoke"
    fi
fi

# ===========================================================================
# Summary
# ===========================================================================
echo
echo "============================================================"
echo " Summary"
echo "============================================================"
echo "  BLOCK issues        : $BLOCK_COUNT"
echo "  WARN  issues        : $WARN_COUNT"
echo "  CANNOT-VERIFY items : $CANNOT_VERIFY_COUNT"
echo

# ---------------------------------------------------------------------------
# Gate ledger - printed on EVERY run, PASS included.
# "Nothing was reported" and "the gate ran and found nothing" are different
# claims, and only this table tells them apart. Without it a run where the JS
# oracle never executed looks identical to a clean one, because the tiers that
# DID run still print their clean lines underneath the silence.
# ---------------------------------------------------------------------------
echo "  Gate ledger (a gate that did NOT run can never be a pass):"
echo "    Tier 1 Python (ruff)      : $T1_PY_STATUS"
echo "    Tier 1 JS (eslint oracle) : $T1_JS_STATUS"
echo "    Tier 2 static OWL/SCSS    : $T2_STATUS"
echo "    Tier 2 refs/scheme checks : $T2_REFS_STATUS"
echo "    Tier 3 runtime smoke      : $T3_STATUS"

# Name the gates that did not run, so the RESULT line carries WHICH one is
# missing rather than a single generic cause that is often the wrong one.
UNRUN_LIST=""
_note_unrun() {
    [[ "$1" == "DID NOT RUN"* ]] || return 0
    UNRUN_LIST="${UNRUN_LIST:+$UNRUN_LIST, }$2"
    return 0
}
_note_unrun "$T1_PY_STATUS" "Tier 1 Python ruff"
_note_unrun "$T1_JS_STATUS" "Tier 1 JS eslint oracle"
_note_unrun "$T2_STATUS"    "Tier 2 static scan"
_note_unrun "$T2_REFS_STATUS" "Tier 2 import/xpath/scheme checks"
_note_unrun "$T3_STATUS"    "Tier 3 runtime smoke"

# Tri-state precedence:
#   BLOCK>0          -> FAIL          (exit 1)  the gate ran and found real errors
#   CANNOT_VERIFY>0  -> CANNOT-VERIFY (exit 2)  the gate could not run - NEVER a pass
#   else             -> PASS          (exit 0)
# FAIL outranks CANNOT-VERIFY: a gate that ran and found errors is reported as FAIL.
if [[ $BLOCK_COUNT -gt 0 ]]; then
    echo
    echo "  RESULT: FAIL ($BLOCK_COUNT blocking issue(s) - fix before proceeding)"
    exit 1
elif [[ $CANNOT_VERIFY_COUNT -gt 0 ]]; then
    echo
    echo "  RESULT: CANNOT-VERIFY (did NOT run: ${UNRUN_LIST:-see the [CANNOT-VERIFY] lines above} - DO NOT treat as pass)"
    exit 2
else
    # A gate can fail to run without raising CANNOT-VERIFY (ruff absent is a
    # WARN by contract). That must still be stated on a PASS - a PASS whose
    # ledger hides an unrun gate is the same false-green in a quieter costume.
    if [[ -n "$UNRUN_LIST" ]]; then
        echo
        echo "  NOTE: gate(s) that did NOT run: $UNRUN_LIST"
        echo "        (no CANNOT-VERIFY was raised for these, so they do not change the exit code)"
    fi
    if [[ $WARN_COUNT -gt 0 ]]; then
        echo
        echo "  RESULT: PASS (with $WARN_COUNT warning(s))"
    else
        echo
        echo "  RESULT: PASS (clean)"
    fi
    exit 0
fi
