#!/usr/bin/env python3
"""state_root_permissions.py - which state roots may hold permission rules (stdlib only).

The SessionStart permission step (setup-steps/32-permissions-state-root.sh) appends
`Read(//<root>/**)` and `Edit(//<root>/projects/**)` for the session's state root to
permissions.allow[] of the user's settings file. A session that runs with a throwaway
state root (a test or a scratch run) must not leave such rules behind. This helper owns
the two decisions the step delegates:

  ephemeral <root>
      Exit 0 when <root> is an ephemeral state root, 1 when it is not. Ephemeral means
      the root is, or lies under, one of:
        - a system temp directory (the built-in list below, or the directories named by
          ODOO_AI_TEMP_DIRS - an os.pathsep list that REPLACES the built-in list; a
          test seam, never needed in normal use);
        - the scratch directory of the default state root ($HOME/.odoo-ai/scratch).
      Symlinks are resolved on both sides before comparing.

  prune <settings.json> <current-root> [--check]
      Remove the plugin's OWN state-root rule pairs whose root is gone or ephemeral:
        Edit(//<root>/projects/**)   - the plugin's signature; a pair is recognised by it
        Read(//<root>/**)            - removed together with its Edit rule
      A root is pruned when its directory no longer exists, or when it is ephemeral
      (even if it still exists - the plugin never writes such rules). <current-root> (the
      session's own root, which may not exist yet on a first run) is never pruned as
      "vanished". A Read rule with no Edit rule beside it, and every other rule shape,
      is a user's rule and stays. With --check nothing is written: exit 0 when
      something would be pruned, 1 when not. Without it: backup, lock and atomic write
      exactly like config_merge.py; nothing to prune writes nothing; invalid JSON exits 2.

  check <settings.json> <plugin-root> <state-root>
  apply <settings.json> <plugin-root> <state-root>
      The whole of setup step 32 (32-permissions-state-root.sh owns the opt-out and the
      confirmation prompt), in one process with the settings file read once. The rules: the
      Read/Edit pair of <state-root> (withheld when it is ephemeral) and the routine tool rules
      of the plugin's local servers (plugin_mcp_servers.py `routine`). A rule an allow entry
      already grants is not added (config_merge.py json-rule-covered, and plugin_mcp_servers.py
      rule-covered for a local-server rule). Two kinds of entry are removed: stale state-root
      pairs (`prune` above) and the Bash rules for scripts/lib/resolve_project_dir.sh of this
      plugin (`retired_rules` below). No Bash rule is ever added.
      check: exit 0 when nothing would be added or removed, 1 otherwise; it also says on
      stderr when no Odoo Semantic allow rule is present (not this step's rule to write).
      apply: decides on a plain read and takes the settings lock only to write (deciding
      again under it), at most one write and one backup; exit 0, 1 on an I/O
      error, 2 when the settings file is not valid JSON. It prints what it removed, added and
      skipped, the allow-listed block and restart line when it added a rule, then verifies
      the result.
"""
from __future__ import annotations

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config_merge  # noqa: E402  (shared backup / lock / atomic write, coverage matcher)

# Directories the system uses for throwaway files. /var/folders is the per-user temp area
# on macOS; the real path of each entry is compared too, so a symlinked temp dir is covered.
_SYSTEM_TEMP_DIRS = ("/tmp", "/var/tmp", "/var/folders", "/private/var/folders")

_EDIT_PREFIX = "Edit(//"
_EDIT_SUFFIX = "/projects/**)"
_READ_PREFIX = "Read(//"
_READ_SUFFIX = "/**)"
_GLOB_CHARS = "*?[]{}"


def _temp_dirs() -> list[str]:
    raw = os.environ.get("ODOO_AI_TEMP_DIRS")
    if raw is not None:
        return [d for d in raw.split(os.pathsep) if d]
    return list(_SYSTEM_TEMP_DIRS)


def _forms(path: str) -> set[str]:
    return {os.path.normpath(path), os.path.realpath(path)}


def _is_under(path: str, base: str) -> bool:
    return path == base or path.startswith(base.rstrip(os.sep) + os.sep)


def is_ephemeral(root: str) -> bool:
    bases = set()
    for d in _temp_dirs():
        bases |= _forms(d)
    home = os.environ.get("HOME") or os.path.expanduser("~")
    bases |= _forms(os.path.join(home, ".odoo-ai", "scratch"))
    return any(_is_under(r, b) for r in _forms(root) for b in bases)


def _edit_root(entry) -> str | None:
    """The absolute root an `Edit(//<root>/projects/**)` rule names, else None."""
    if not (isinstance(entry, str) and entry.startswith(_EDIT_PREFIX) and entry.endswith(_EDIT_SUFFIX)):
        return None
    root = "/" + entry[len(_EDIT_PREFIX):-len(_EDIT_SUFFIX)]
    if root == "/" or any(c in root for c in _GLOB_CHARS):
        return None
    return root


def stale_rules(allow: list, current_root: str) -> list[str]:
    """The allow[] entries to remove: both rules of every plugin-written root that is
    ephemeral, or gone from disk and not the session's own root."""
    current = _forms(current_root)
    stale_roots = set()
    for entry in allow:
        root = _edit_root(entry)
        if root is None:
            continue
        gone = not os.path.isdir(root) and not (_forms(root) & current)
        if gone or is_ephemeral(root):
            stale_roots.add(root)
    doomed = set()
    for root in stale_roots:
        doomed.add(f"{_EDIT_PREFIX}{root[1:]}{_EDIT_SUFFIX}")
        doomed.add(f"{_READ_PREFIX}{root[1:]}{_READ_SUFFIX}")
    return [e for e in allow if isinstance(e, str) and e in doomed]


def cmd_prune(args: list[str]) -> int:
    check_only = "--check" in args
    rest = [a for a in args if a != "--check"]
    if len(rest) != 2:
        print("Usage: state_root_permissions.py prune <settings.json> <current-root> [--check]",
              file=sys.stderr)
        return 1
    settings_path, current_root = rest
    with config_merge.locked_target(settings_path):
        data = config_merge._load_json_target(settings_path)
        allow = (data.get("permissions") or {}).get("allow") if isinstance(data, dict) else None
        if not isinstance(allow, list):
            return 1 if check_only else 0
        doomed = stale_rules(allow, current_root)
        if check_only:
            return 0 if doomed else 1
        if not doomed:
            print("ok no stale state-root rules - no change.")
            return 0
        print(f"backup -> {config_merge._backup(settings_path)}")
        data["permissions"]["allow"] = [e for e in allow if e not in doomed]
        config_merge._write_json(settings_path, data)
        print(f"ok removed stale state-root rules from {settings_path}: {doomed}.")
    return 0


_OSM_PREFIXES = ("mcp__plugin_odoo-semantic-mcp_odoo-semantic", "mcp__odoo-semantic")

_VERSION = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")
_RETIRED_HEAD = "Bash(bash "
# The command a retired Bash rule runs, in each shape a plugin release writes it: `share` or
# `isolate`, bare or followed by ` *`.
_RETIRED_TAILS = tuple(f"/scripts/lib/resolve_project_dir.sh {arg}{star})"
                       for arg in ("share", "isolate") for star in ("", " *"))


def retired_rules(allow: list, plugin_root: str) -> list[str]:
    """The allow[] entries that are Bash rules for scripts/lib/resolve_project_dir.sh of this
    plugin: those naming <plugin-root> itself and, when its last path segment is a
    MAJOR.MINOR.PATCH version, those naming any version directory beside it (whether or not
    that directory still exists). Another plugin's rule, a rule for another script and every
    other shape of rule for this script are the user's and stay."""
    own = plugin_root.rstrip("/")
    parent, name = os.path.split(own)
    versions_parent = parent if parent and _VERSION.match(name) else ""
    doomed = []
    for entry in allow:
        if not (isinstance(entry, str) and entry.startswith(_RETIRED_HEAD)):
            continue
        for tail in _RETIRED_TAILS:
            if entry.endswith(tail):
                root = entry[len(_RETIRED_HEAD):-len(tail)]
                if root == own or (versions_parent and os.path.dirname(root) == versions_parent
                                   and _VERSION.match(os.path.basename(root))):
                    doomed.append(entry)
                break
    return doomed


def step_rules(state_root: str) -> list[tuple[str, bool]]:
    """Every rule step 32 adds, in write order, each with whether it is a Read/Edit state-root
    rule (the only ones withheld for an ephemeral root): the Read/Edit pair, then the
    local-server tool rules."""
    import plugin_mcp_servers  # noqa: PLC0415  (sibling lib)

    rules = [(f"Read(/{state_root}/**)", True), (f"Edit(/{state_root}/projects/**)", True)]
    rules.extend((rule, False) for rule in plugin_mcp_servers.routine_tools())
    return rules


def _covered(allow: list, rule: str) -> bool:
    # Only string entries can grant a rule; any other entry is kept in the file but never judged.
    allow = [entry for entry in allow if isinstance(entry, str)]
    if rule.startswith("mcp__"):
        import plugin_mcp_servers  # noqa: PLC0415  (sibling lib)
        return plugin_mcp_servers.rule_covered(allow, rule)
    return config_merge._rule_is_covered(allow, rule)[0]


def converge(allow: list, plugin_root: str, state_root: str) -> dict:
    """What step 32 does to `allow`, in memory: {allow, stale, retired, added, log}, `log`
    naming each rule in write order with what was done with it ("withheld", "covered" or
    "added"). `allow` is not modified."""
    stale = stale_rules(allow, state_root)
    kept = [e for e in allow if e not in stale]
    retired = retired_rules(kept, plugin_root)
    kept = [e for e in kept if e not in retired]
    ephemeral = is_ephemeral(state_root)
    added, log = [], []
    for rule, is_state_rule in step_rules(state_root):
        if ephemeral and is_state_rule:
            log.append(("withheld", rule))
        elif _covered(kept, rule):
            log.append(("covered", rule))
        else:
            kept.append(rule)
            added.append(rule)
            log.append(("added", rule))
    return {"allow": kept, "stale": stale, "retired": retired, "added": added, "log": log}


def _converged(outcome: dict) -> bool:
    return not (outcome["stale"] or outcome["retired"] or outcome["added"])


def _allow_of(data):
    """permissions.allow of a settings object ([] when absent), or None when it cannot hold one."""
    if not isinstance(data, dict):
        return None
    perms = data.get("permissions")
    if perms is None:
        return []
    if not isinstance(perms, dict):
        return None
    allow = perms.get("allow")
    if allow is None:
        return []
    return allow if isinstance(allow, list) else None


def cmd_check(settings_path: str, plugin_root: str, state_root: str) -> int:
    try:
        with open(settings_path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        data = None
    allow = _allow_of(data)
    if not any(isinstance(a, str) and (a == p or a.startswith(p + "__"))
               for a in (allow or []) for p in _OSM_PREFIXES):
        print("i  mcp__plugin_odoo-semantic-mcp_odoo-semantic is not in permissions.allow[] - that is "
              "NOT this step's job; run /odoo-semantic-mcp:connect (step 5) to add it.", file=sys.stderr)
    if allow is None:
        return 1
    return 0 if _converged(converge(allow, plugin_root, state_root)) else 1


class _Unusable(Exception):
    """The settings file cannot be used: `code` 2 = not valid JSON, 1 = no usable allow array."""

    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


def _read_for_apply(settings_path: str):
    """(settings object, its permissions.allow) to converge; {} and [] for a missing file."""
    if not os.path.exists(settings_path):
        return {}, []
    try:
        with open(settings_path, encoding="utf-8") as fh:
            data = json.load(fh)
    except ValueError:
        raise _Unusable(2, f"x {settings_path} is not valid JSON. Fix it by hand (or restore a "
                           ".bak.*) and re-run.") from None
    allow = _allow_of(data)
    if allow is None:
        raise _Unusable(1, f"x {settings_path} holds no usable permissions.allow array - fix it "
                           "by hand and re-run.")
    return data, allow


def cmd_apply(settings_path: str, plugin_root: str, state_root: str) -> int:
    # Decide on a plain read; take the settings lock only to write, and decide again under it.
    try:
        data, allow = _read_for_apply(settings_path)
        outcome = converge(allow, plugin_root, state_root)
        if not _converged(outcome):
            with config_merge.locked_target(settings_path):
                data, allow = _read_for_apply(settings_path)
                outcome = converge(allow, plugin_root, state_root)
                if not _converged(outcome):
                    if os.path.exists(settings_path):
                        print(f"backup -> {config_merge._backup(settings_path)}")
                    data.setdefault("permissions", {})["allow"] = outcome["allow"]
                    config_merge._write_json(settings_path, data)
    except _Unusable as exc:
        print(str(exc), file=sys.stderr)
        return exc.code
    except OSError as exc:
        print(f"x failed to write {settings_path}: {exc}", file=sys.stderr)
        print("! some state-root permission rules could not be written - re-run after fixing the "
              "cause.", file=sys.stderr)
        return 1

    if outcome["stale"]:
        print(f"ok removed stale state-root rules from {settings_path}: {outcome['stale']}.")
    if outcome["retired"]:
        print(f"ok removed the Bash rules for resolve_project_dir.sh from {settings_path}: "
              f"{outcome['retired']}.")
    for done, rule in outcome["log"]:
        if done == "withheld":
            print(f"i  {state_root} is an ephemeral state root - not adding {rule}.")
        elif done == "covered":
            print(f"i  {rule} already covered by an existing permission - not adding.")
        else:
            print(f"ok Added {rule} to permissions.allow in {settings_path}.")
    if outcome["added"]:
        print(f"ok state-root planning permissions allow-listed in {settings_path}:")
        for rule, _is_state_rule in step_rules(state_root):
            print(f"   {rule}")
        print("i  start a new session for them to take effect.")

    # Self-verify against what is on disk now.
    if cmd_check_quiet(settings_path, plugin_root, state_root):
        print("ok self-verify: all state-root permission rules confirmed present.")
        return 0
    print("x self-verify failed - re-run '32-permissions-state-root.sh check' to see what is still "
          "missing.", file=sys.stderr)
    return 1


def cmd_check_quiet(settings_path: str, plugin_root: str, state_root: str) -> bool:
    try:
        with open(settings_path, encoding="utf-8") as fh:
            allow = _allow_of(json.load(fh))
    except (OSError, ValueError):
        return False
    return allow is not None and _converged(converge(allow, plugin_root, state_root))


def main() -> int:
    argv = sys.argv[1:]
    if len(argv) == 2 and argv[0] == "ephemeral":
        return 0 if is_ephemeral(argv[1]) else 1
    if argv and argv[0] == "prune":
        return cmd_prune(argv[1:])
    if len(argv) == 4 and argv[0] in ("check", "apply"):
        settings_path, plugin_root, state_root = argv[1], argv[2].rstrip("/") or "/", argv[3]
        return (cmd_check if argv[0] == "check" else cmd_apply)(settings_path, plugin_root, state_root)
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
