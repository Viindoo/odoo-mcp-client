#!/usr/bin/env bash
# ensure-ethos-import.sh - SessionStart idempotent inject of a sentinel-bounded
# @import block for ODOO-AI-ETHOS.md into the user's ~/.claude/CLAUDE.md.
#
# WHY a hook (not just docs): CLAUDE.md is read at session start; the @import
# gives every main agent and custom sub-agent the plugin's curated principles
# file without manual copy-paste. First run appends the block AND bridges the
# content into the current session via additionalContext (because CLAUDE.md was
# already read before this hook ran). Subsequent runs are no-ops.
#
# Marketplace vs dev root: the managed import must point at the INSTALLED plugin
# (under ${CLAUDE_CONFIG_DIR:-$HOME/.claude}/plugins/), never at a throwaway dev
# checkout loaded with `claude --plugin-dir` - deleting that checkout would leave
# a dangling global import. So:
#   - running from a marketplace root: heal ANY differing path to the running root
#     (version upgrades, and a stray dev path is healed back);
#   - running from any other root (dev checkout): leave an existing block whose
#     import target file still EXISTS byte-identical; write/heal to the dev path
#     only when there is no block or the current target file is missing.
#
# Several plugin versions can run on one machine, each starting its own session, and all of them
# edit this one block. A newer version's import is never replaced by an older version's start:
#   - running from a marketplace root of version V: an existing import that names a sibling
#     version directory of the same plugin, newer than V and still holding its ETHOS file, is
#     kept (no flip-flop between two versions from this one on); an older or missing target is
#     healed to V.
#   - releases that already shipped heal ANY differing path to their own and cannot be changed;
#     such a session leaves its own path in the block until the next start of a newer version
#     puts the newer path back.
#
# Many sessions start at the same moment, and nothing serializes them (stock macOS has no flock).
# The file is therefore never written in place:
#   - a run reads it once into a snapshot and decides everything from that snapshot;
#   - it composes the whole new file beside the real target (symlinks followed) and publishes it
#     with one rename, so a reader sees a complete old file or a complete new one;
#   - if the file changed since the snapshot, the run starts over from the new content;
#   - only the managed block changes: every byte outside it stays as it is (a repair of a
#     malformed block also drops the stray marker and import lines and appends a fresh block);
#   - a run that fails leaves the file as it was; the work file of a killed run is removed by the
#     next one.
#
# Contract: idempotent, never blocks the session, always exits 0.
#   - Escape hatch: export ODOO_AI_NO_ETHOS_IMPORT=1 to disable (dedicated var;
#     separate from ODOO_AI_NO_AUTO_PERMS so opting out of browser permissions
#     does not silently suppress ETHOS loading).
#   - Honours CLAUDE_CONFIG_DIR for tests / non-default homes.
set -uo pipefail

# Dedicated opt-out var - separate from browser-permission opt-out.
if [ "${ODOO_AI_NO_ETHOS_IMPORT:-0}" = "1" ]; then
  exit 0
fi

_plugin_root="$(cd -P "$(dirname "${BASH_SOURCE[0]}")/.." 2>/dev/null && pwd -P)"
P="${_plugin_root}/ODOO-AI-ETHOS.md"

# Source file absent (other agent hasn't written it yet) -> stay silent, do nothing.
[ -f "${P}" ] || exit 0

# Target: honour CLAUDE_CONFIG_DIR env override (test seam).
_cfg_dir="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
_md="${_cfg_dir}/CLAUDE.md"
mkdir -p "${_cfg_dir}" || exit 0

# The file to replace: CLAUDE.md, or what its symlink chain ends at (no `readlink -f` on older
# macOS). A rename onto the link itself would turn it into a regular file.
_target="${_md}"
_hops=0
while [ -L "${_target}" ]; do
  _hops=$((_hops + 1))
  [ "${_hops}" -le 16 ] || exit 0
  _link="$(readlink "${_target}")" || exit 0
  case "${_link}" in
    /*) _target="${_link}" ;;
    *) _target="$(dirname "${_target}")/${_link}" ;;
  esac
done
# Anything but a regular file (a directory, a device) is left alone.
[ ! -e "${_target}" ] || [ -f "${_target}" ] || exit 0

# Marketplace root = the running plugin root lives under <config dir>/plugins/
# (both sides symlink-resolved). Anything else is a dev checkout.
_cfg_real="$(cd -P "${_cfg_dir}" 2>/dev/null && pwd -P)"
_is_marketplace=0
case "${_plugin_root}/" in
  "${_cfg_real}/plugins/"*) _is_marketplace=1 ;;
esac

# _ver_gt A B: exit 0 when MAJOR.MINOR.PATCH version A is newer than B (both numeric).
_ver_gt() {
  local IFS=. _a _b _i
  read -r -a _a <<< "$1"
  read -r -a _b <<< "$2"
  for _i in 0 1 2; do
    if [ "${_a[$_i]:-0}" -gt "${_b[$_i]:-0}" ]; then return 0; fi
    if [ "${_a[$_i]:-0}" -lt "${_b[$_i]:-0}" ]; then return 1; fi
  done
  return 1
}

_my_ver="$(basename "${_plugin_root}")"
_my_parent="$(dirname "${_plugin_root}")"
_semver_re='^[0-9]+\.[0-9]+\.[0-9]+$'

# Sentinel marker strings (fixed; matched as whole lines, trailing blanks and CR aside).
_BEGIN='<!-- BEGIN odoo-ai-agents ETHOS import (managed by ensure-ethos-import.sh - do not edit inside) -->'
_END='<!-- END odoo-ai-agents ETHOS import -->'
_import_line="@${P}"

# ---------------------------------------------------------------------------
# Work files: beside the target, so the publishing rename stays on one filesystem. The name carries
# the owner's process id: a file whose owner is gone is the leftover of a killed run.
# ---------------------------------------------------------------------------
_work_prefix="${_target}.ethos-new."
_snap=""
_new=""
_cleanup() {
  [ -z "${_snap}" ] || rm -f "${_snap}"
  [ -z "${_new}" ] || rm -f "${_new}"
  _snap=""
  _new=""
}
trap _cleanup EXIT
trap 'exit 0' HUP INT TERM

for _left in "${_work_prefix}"*; do
  [ -f "${_left}" ] || continue
  _owner="${_left#"${_work_prefix}"}"
  _owner="${_owner%%.*}"
  case "${_owner}" in
    ''|*[!0-9]*) continue ;;
  esac
  kill -0 "${_owner}" 2>/dev/null || rm -f "${_left}"
done

# ---------------------------------------------------------------------------
# _find_keep_import: set _keep_import to the path of an ETHOS import in the snapshot that this run
# must not replace (first match). Empty = nothing to preserve.
#   - Marketplace root: an import of a NEWER sibling version of this plugin whose file still exists.
#   - Dev root: an import whose target file still exists, whatever its version.
# ---------------------------------------------------------------------------
_find_keep_import() {
  local _cand _cand_dir _cand_ver
  _keep_import=""
  while IFS= read -r _cand; do
    [ -f "${_cand#@}" ] || continue
    if [ "${_is_marketplace}" -eq 0 ]; then
      _keep_import="${_cand}"; break
    fi
    _cand_dir="$(dirname "${_cand#@}")"
    _cand_ver="$(basename "${_cand_dir}")"
    if [[ "${_my_ver}" =~ ${_semver_re} && "${_cand_ver}" =~ ${_semver_re} ]] \
       && [ "$(dirname "${_cand_dir}")" = "${_my_parent}" ] && _ver_gt "${_cand_ver}" "${_my_ver}"; then
      _keep_import="${_cand}"; break
    fi
  done < <(LC_ALL=C awk '{ sub(/[ \t\r]+$/, "") } /^@\/.*\/ODOO-AI-ETHOS\.md$/' "${_snap}" 2>/dev/null)
}

# ---------------------------------------------------------------------------
# _compose: classify the snapshot and write the wanted file into _new.
# Returns 0 when _new holds a rewrite, 1 when the file is already right, 2 on failure.
# Sets _added=1 only for a first install (no marker anywhere), which gates the bridge.
# ---------------------------------------------------------------------------
_compose() {
  local _marks _begin_count=0 _end_count=0 _begin_line=0 _end_line=0
  local _current="" _import="${_import_line}"
  _added=0
  _marks="$(LC_ALL=C awk -v b="${_BEGIN}" -v e="${_END}" '
    { l = $0; sub(/[ \t\r]+$/, "", l) }
    l == b { bc++; if (!bl) bl = NR }
    l == e { ec++; if (!el) el = NR }
    END { print bc + 0, ec + 0, bl + 0, el + 0 }' "${_snap}")" || return 2
  read -r _begin_count _end_count _begin_line _end_line <<< "${_marks}"
  _find_keep_import

  if [ "${_begin_count}" -eq 0 ] && [ "${_end_count}" -eq 0 ]; then
    # ABSENT: append a fresh block, after a blank line when the file is not empty.
    {
      cat "${_snap}" || return 2
      if [ -s "${_snap}" ]; then
        if [ "$(tail -c 1 "${_snap}" | od -An -tx1 | tr -d ' \n')" != "0a" ]; then
          printf '\n'
        fi
        printf '\n'
      fi
      printf '%s\n' "${_BEGIN}" "${_import}" "${_END}"
    } > "${_new}" || return 2
    _added=1

  elif [ "${_begin_count}" -eq 1 ] && [ "${_end_count}" -eq 1 ] \
       && [ "${_begin_line}" -lt "${_end_line}" ]; then
    # WELL-FORMED: replace the block where it stands, when its import has to change.
    if [ $((_begin_line + 1)) -lt "${_end_line}" ]; then
      _current="$(LC_ALL=C awk -v n=$((_begin_line + 1)) \
        'NR == n { sub(/[ \t\r]+$/, ""); print; exit }' "${_snap}")" || return 2
    fi
    [ "${_current}" != "${_import}" ] || return 1
    # Dev root: the existing import target is still on disk. Marketplace root: the import names a
    # newer version of this plugin. Either way, do not take it over.
    if [ -n "${_keep_import}" ] && [ "${_current}" = "${_keep_import}" ]; then
      return 1
    fi
    {
      { [ "${_begin_line}" -le 1 ] || head -n $((_begin_line - 1)) "${_snap}"; } \
        && printf '%s\n' "${_BEGIN}" "${_import}" "${_END}" \
        && tail -n +$((_end_line + 1)) "${_snap}"
    } > "${_new}" || return 2

  else
    # MALFORMED (a lone, duplicated or inverted marker): drop every line that is our BEGIN or END
    # marker or our import pattern, then append one fresh block. Never touches other lines.
    [ -z "${_keep_import}" ] || _import="${_keep_import}"
    ETHOS_IMPORT="${_import}" LC_ALL=C awk -v b="${_BEGIN}" -v e="${_END}" '
      { l = $0; sub(/[ \t\r]+$/, "", l) }
      l == b || l == e || l ~ /^@.*\/ODOO-AI-ETHOS\.md$/ { next }
      { print; kept++ }
      END { if (kept) print ""; print b; print ENVIRON["ETHOS_IMPORT"]; print e }' \
      "${_snap}" > "${_new}" || return 2
  fi
  return 0
}

# ---------------------------------------------------------------------------
# _update_once: one snapshot -> compose -> publish round.
# Returns 0 when the file is right (written or already so), 1 when it could not be written this
# round.
# ---------------------------------------------------------------------------
_update_once() {
  local _rc=0
  _snap="$(mktemp "${_work_prefix}$$.XXXXXX")" || return 1
  _new="$(mktemp "${_work_prefix}$$.XXXXXX")" || return 1
  if [ -e "${_target}" ]; then
    cp "${_target}" "${_snap}" || return 1
    # Gives the new file the mode of the one it replaces; its content is overwritten below.
    cp -p "${_target}" "${_new}" || return 1
  else
    chmod "$(printf '%o' $((0666 & ~0$(umask))))" "${_new}" || return 1
  fi

  _compose || _rc=$?
  [ "${_rc}" -ne 1 ] || return 0
  [ "${_rc}" -eq 0 ] || return 1

  # Publish only over the content this round read; a read-only file stays as it is.
  if [ -e "${_target}" ]; then
    [ -w "${_target}" ] || return 1
    cmp -s "${_snap}" "${_target}" || return 1
  else
    [ ! -s "${_snap}" ] || return 1
  fi
  mv -f "${_new}" "${_target}" || return 1
  _published=1
}

_added=0
_published=0
_ok=0
for _attempt in 1 2 3 4 5; do
  if _update_once; then
    _ok=1
  fi
  _cleanup
  [ "${_ok}" -eq 0 ] || break
done

if [ "${_ok}" -eq 0 ]; then
  echo "i  odoo-ai-agents: could not update the ETHOS @import in ${_md}; the file is left as it was." >&2
  exit 0
fi

# ---------------------------------------------------------------------------
# Install-session bridge: ONLY on first add, emit ETHOS content as additionalContext
# so the current session gets coverage (CLAUDE.md was already parsed before this hook).
# ---------------------------------------------------------------------------
if [ "${_added}" -eq 1 ] && [ "${_published}" -eq 1 ]; then
  _ctx="$(cat "${P}")"
  # Output bound: the harness replaces a hook output over 10,000 characters by a file path and a
  # 2,000-character preview. A longer file is bridged as its title, its principle headings, its
  # closing summary and the path to read in full; the @import loads the whole file from the next
  # session on.
  if [ "${#_ctx}" -gt 8000 ]; then
    _ctx="$(
      sed -n '1p' "${P}"
      printf '\n'
      grep -E '^## ' "${P}"
      printf '\n'
      grep -E '^> ' "${P}"
      printf '\nThis is the outline of the principles, which bind every non-trivial task of this session. Read the full text now: %s\n' "${P}"
    )"
  fi
  if command -v jq >/dev/null 2>&1; then
    jq -cn --arg ctx "${_ctx}" \
      '{hookSpecificOutput: {hookEventName: "SessionStart", additionalContext: $ctx}}'
  else
    # Fallback when jq is unavailable: emit as a plain console hint (no structured inject).
    printf '%s\n' "${_ctx}" >&2
  fi
  # Loud first-add notice so the user knows what changed and how to opt out.
  echo "i  odoo-ai-agents: added an @import of ODOO-AI-ETHOS.md to ${_md}. These principles now load in ALL your Claude Code projects. Opt out: set ODOO_AI_NO_ETHOS_IMPORT=1. Undo: delete the marked block in ${_md}." >&2
fi

echo "i  odoo-ai-agents: ensured ETHOS @import in ${_md}" >&2

exit 0
