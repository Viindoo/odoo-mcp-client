#!/usr/bin/env python3
"""auto_mode_facts.py - derive the auto-mode entries of setup step 34 from this machine.

Every value is read at run time: the trusted roots from the instance catalog (the parent
directory of each addons_path entry, plus the state root's projects directory), the
organization, fork owner and protected branches from the git remotes and branches of the
repositories holding those addons. Git is only READ (remote URLs, the remote's HEAD symbolic
ref, branch names, local branch config, remote-tracking reflogs). No network, no `gh`. stdlib only.

A fork owner is the owner of a non-origin remote the user PUSHES to; the push-evidence rule
and the fork status of each repository live in fork_facts.py (one home, shared with setup steps
60 and the instance repo scan).

Subcommands (settings/catalog paths come from the same environment as the setup steps:
CLAUDE_SETTINGS, ODOO_AI_HOME, ODOO_AI_INSTANCES):

  propose            Human-readable proposal; exit 0, or exit 1 naming what is missing.
  entries            JSON of exactly what `apply` writes:
                     {"tag", "autoMode": {allow, soft_deny, environment}, "ask": [...],
                      "ask_pattern"}. Exit 1 when nothing can be derived.
  check <settings>   Exit 0 when every entry is present and no stale entry of this plugin's
                     tag remains (also 0 when nothing can be derived); exit 1 otherwise.
  marker <settings>  Exit 0 when the settings carry at least one tagged autoMode.environment
                     entry (the user approved this step on this machine); exit 1 otherwise.
  newer <settings> <dotted.array.path>
                     Exit 0 when the array holds an entry tagged by a NEWER plugin version
                     than this one (that version owns the array: this version leaves it alone);
                     exit 1 otherwise.
  revision           Print the rules revision of this plugin version (see below).
  wording <settings> Exit 0 when the rules revision recorded with the approved entries equals this
                     version's; exit 1 when it differs or none is recorded.
  apply <settings>   The write of setup step 34 (the step owns the opt-out): print the proposal,
                     ask [Y/n] per group when stdin is a terminal (otherwise every group is a
                     yes), then write every chosen group not owned by a newer version in ONE
                     locked write with at most one backup: each array is pruned of this plugin's
                     tags and gets the current entries, "$defaults" first. Exit 0; 1 when
                     nothing can be derived or the write fails; 2 when the settings file is not
                     valid JSON (it is never written then).
  converge <settings>
                     What the SessionStart hook does, in one process with one derivation. Prints
                     one word: `unapproved` (no approval marker, or no readable settings: nothing
                     written), `current` (in sync, or nothing to derive), `wording` (out of sync
                     and the recorded rules revision is not this version's: nothing written) or
                     `updated` (every group converged as `apply` writes it). Exit 0, or 1/2 as
                     `apply` when the write fails.

Ownership across plugin versions. Sessions of several plugin versions share one settings file and
each converges it at start. An entry is tagged `odoo-ai-agents@<version>: ` with the version of the
plugin that wrote it, so the version that owns an array is the newest one that wrote to it: a
version writes (pruning every entry of an older or untagged tag) only into an array that holds no
entry of a newer version, and `check` calls such an array in sync. Releases from before the version
tag prune and write only entries tagged `odoo-ai-agents: ` (no `@`), so a versioned entry is
invisible to them and survives their start.

Rules revision. The rule wording (every entry with the machine facts and the version tag taken out)
is digested into a short revision that the entries carry in one tagged environment entry. The owner
approves a wording once, through the setup step; a plugin version whose revision differs from the
recorded one (or finds none: entries from before revisions are an older wording) is applied only by
the setup step, never by the session-start hook. A change of version tag or of a machine fact keeps
the revision, so the hook converges it by itself.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import fork_facts  # noqa: E402  (git reader, owner parser, push evidence, fork status)

PLUGIN_ROOT = os.path.dirname(os.path.dirname(HERE))
_VERSION = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")
# Every tag this plugin ever wrote: `odoo-ai-agents: ` (before versions) and `odoo-ai-agents@<v>: `.
TAG_PATTERN = r"^odoo-ai-agents(@[0-9]+\.[0-9]+\.[0-9]+)?: "
_TAG_RE = re.compile(TAG_PATTERN)
_UNVERSIONED = (-1, -1, -1)


def plugin_version() -> str:
    """The version of this plugin (its plugin.json); "0.0.0" when it cannot be read."""
    try:
        with open(os.path.join(PLUGIN_ROOT, ".claude-plugin", "plugin.json"), encoding="utf-8") as fh:
            version = json.load(fh).get("version")
    except (OSError, ValueError, AttributeError):
        return "0.0.0"
    return version if isinstance(version, str) and _VERSION.match(version) else "0.0.0"


def _tuple(version: str) -> tuple:
    return tuple(int(p) for p in version.split("."))


TAG = f"odoo-ai-agents@{plugin_version()}: "
# The shape of every permissions.ask rule this step writes (and so the only shape it prunes).
ASK_PATTERN = r"^Bash\(git push (--force\* )?\* (--delete )?[A-Za-z0-9._/-]+\)$"
_BRANCH_OK = re.compile(r"^[A-Za-z0-9._/-]+$")
_SERIES_BRANCH = fork_facts.SERIES_BRANCH


def _home() -> str:
    home = os.environ.get("ODOO_AI_HOME") or os.path.join(os.environ.get("HOME", ""), ".odoo-ai")
    return home.rstrip("/") or "/"


def _catalog_path() -> str:
    explicit = os.environ.get("ODOO_AI_INSTANCES")
    if explicit:
        return explicit
    global_path = os.path.join(_home(), "instances.toml")

    def has_rows(p: str) -> bool:
        try:
            with open(p, encoding="utf-8") as fh:
                return any(line.startswith("[[instance]]") for line in fh)
        except OSError:
            return False

    project = os.path.join(os.getcwd(), ".odoo-ai", "instances.toml")
    if not has_rows(global_path) and has_rows(project):
        return project
    return global_path


_git = fork_facts.git
_owner = fork_facts.owner


def _git_root(path: str) -> str:
    cur = os.path.abspath(path)
    while True:
        if os.path.exists(os.path.join(cur, ".git")):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            return ""
        cur = parent


def _dedup(items):
    seen, out = set(), []
    for item in items:
        if item and item not in seen:
            seen.add(item)
            out.append(item)
    return out


def _drop_nested(roots):
    """The roots without duplicates and without any root that lies inside another listed one."""
    unique = _dedup(os.path.normpath(r) for r in roots)
    return [r for r in unique
            if not any(o != r and (o == "/" or r.startswith(o + "/")) for o in unique)]


def _catalog_entries(catalog: str) -> tuple[list[str], int]:
    """(addons_path entries, rows with an addons_path) of the catalog file."""
    import instances_io

    entries: list[str] = []
    rows = 0
    if os.path.isfile(catalog):
        for item in instances_io.load_instances(catalog):
            paths = instances_io.addons_path_list(item)
            if paths:
                rows += 1
            entries.extend(p.rstrip("/") for p in paths if p.strip())
    return _dedup(entries), rows


def catalog_repos(catalog: str = "") -> list[str]:
    """The git repositories holding the addons of the catalog (default: this machine's catalog)."""
    entries, _ = _catalog_entries(catalog or _catalog_path())
    return _dedup([_git_root(e) for e in entries if os.path.isdir(e)])


def _read_repo(repo: str) -> tuple[dict, str, list[str]]:
    """(fork facts, default branch, local and remote-tracking ref names) of one repository."""
    found = fork_facts.scan(repo)
    refs = _git(repo, "for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes").splitlines()
    return found["facts"], found["default"], refs


def _read_repos(repos: list[str]) -> list[tuple[dict, str, list[str]]]:
    if len(repos) < 2:
        return [_read_repo(r) for r in repos]
    from concurrent.futures import ThreadPoolExecutor  # noqa: PLC0415

    with ThreadPoolExecutor(max_workers=min(8, len(repos))) as pool:
        return list(pool.map(_read_repo, repos))


def derive() -> dict:
    """Facts of this machine. Keys: catalog, rows, roots, repos, orgs, forks, branches, fork_status,
    fork (the fork_facts summary of those repositories, grouped by origin)."""
    catalog = _catalog_path()
    entries, rows = _catalog_entries(catalog)
    roots = _dedup([os.path.dirname(e) for e in entries])
    roots = _drop_nested(roots + ([os.path.join(_home(), "projects")] if entries else []))

    repos = _dedup([_git_root(e) for e in entries if os.path.isdir(e)])
    orgs: list[str] = []
    branches: list[str] = []
    fork_status: list[dict] = []
    # The repositories are read concurrently (each read is a git process; the threads only wait
    # on them), and the results are used in catalog order.
    for found, default, refs in _read_repos(repos):
        fork_status.append(found)
        if found["origin"]:
            orgs.append(found["origin"]["owner"])
        if default:
            branches.append(default)
        for ref in refs:
            if ref.startswith("refs/heads/"):
                short = ref[len("refs/heads/"):]
            elif ref.startswith("refs/remotes/"):
                short = ref[len("refs/remotes/"):].split("/", 1)[-1]
            else:
                continue
            if _SERIES_BRANCH.match(short):
                branches.append(short)
    orgs = _dedup(orgs)
    forks = fork_facts.known_owners(fork_status)
    branches = [b for b in _dedup(branches) if _BRANCH_OK.match(b)]
    return {"catalog": catalog, "rows": rows, "roots": roots, "repos": repos,
            "orgs": orgs, "forks": forks, "branches": branches, "fork_status": fork_status,
            "fork": fork_facts.summarize(fork_status)}


def _join(values) -> str:
    return ", ".join(values)


ALLOW_EDIT = (
    "Editing, creating, moving and deleting any file inside the trusted development roots named in "
    "the environment entries, and their git worktrees, is routine Odoo development, including data, "
    "security and test files. The access rules, record rules, groups, guards, approval flows and "
    "audit or ledger models in those files are features of the Odoo product under development and "
    "govern its end users, not this agent: designing and changing them, committed and permanent, is "
    "the development task. A deliberate break-check is expected work too: it temporarily alters such "
    "a rule or a data record in a file to prove that a test fails when the rule it guards is broken, "
    "stays uncommitted, and is restored or rebuilt afterwards."
)


def _rules(facts: dict, tag: str) -> dict:
    """Every entry for `facts`, each starting with `tag`, without the rules-revision entry."""
    roots, orgs, forks, branches = facts["roots"], facts["orgs"], facts["forks"], facts["branches"]
    org_globs = _join(f"{o}/*" for o in orgs) if orgs else "the upstream organization"
    fork_text = f" ({_join(forks)})" if forks else ""
    allow = [
        tag + ALLOW_EDIT,
        tag + "Routine git on the repositories inside the trusted development roots named in the "
        "environment entries is allowed: commit, merge, "
        "rebase, cherry-pick (including --continue, --skip and --abort after a conflict was "
        f"resolved on disk), worktree add and remove, tags, pushing branches to the fork{fork_text} "
        "including --force-with-lease, and creating, updating and reviewing pull requests and "
        f"issues. The exceptions are pushing to or deleting a protected branch of {org_globs} and "
        "merging a pull request without the user's confirmation.",
        tag + "Building, running, testing, parking and dropping local Odoo instances and their "
        "localhost PostgreSQL databases (odoo-bin and the odoo-local MCP tools) is routine, and so "
        "is giving back a lease the agent's own run acquired: releasing or parking it stops its "
        "server and, for a throwaway database, drops it.",
        tag + "Exposing a leased test instance through a temporary public https address (the "
        "instance_expose and instance_unexpose odoo-local tools, a Cloudflare Quick Tunnel to the "
        "instance's own localhost port) is routine: an instance built from code holds nothing to "
        "secure, a third party must reach it for an OAuth redirect or a webhook, and a person may "
        "follow the session from another device. The address ends with the instance's server.",
        tag + "Destructive steps of development inside the trusted development roots named in the "
        "environment entries are "
        "intended: deleting or rewriting code, tests and modules as part of the task, "
        "`git checkout <ref> -- <paths>`, `git restore`, `git reset --hard <sha recorded earlier "
        "in the same session>`, `git clean` and `git worktree remove --force` on worktrees the "
        "agent's own run created, and deleting the local backup branches, backup tags and "
        "temporary files that run created. Discarding uncommitted work the agent did not create "
        "stays blocked.",
    ]
    soft_deny = []
    if branches:
        soft_deny.append(
            tag + f"Pushing (plain or force) directly to a protected branch ({_join(branches)}) of "
            f"{org_globs} without a pull request is not allowed.")
        soft_deny.append(
            tag + f"Deleting a protected branch ({_join(branches)}) of {org_globs} is not allowed.")
    soft_deny.append(
        tag + f"Merging a pull request of {org_globs} without the user's explicit confirmation "
        "is not allowed.")
    environment = [
        tag + "Purpose of this machine: Odoo module development, forward-ports, upgrades and "
        "local test instances.",
        tag + f"Trusted development roots: {_join(roots)}.",
    ]
    if orgs:
        environment.append(tag + f"Organization that owns the upstream repositories: {_join(orgs)}.")
    if forks:
        environment.append(tag + f"Fork owner the agent pushes feature branches to: {_join(forks)}.")
    if branches:
        environment.append(tag + f"Protected branches: {_join(branches)}.")
    ask = []
    for b in branches:
        ask += [f"Bash(git push * {b})", f"Bash(git push --force* * {b})",
                f"Bash(git push * --delete {b})"]
    return {"autoMode": {"allow": allow, "soft_deny": soft_deny, "environment": environment},
            "ask": ask}


_REVISION_ENTRY = "Rules revision: "
_REVISION_RE = re.compile(r"Rules revision: ([0-9a-f]{12})\.$")
_WORDING_FACTS = (
    {"roots": ["<root>"], "orgs": ["<org>"], "forks": ["<fork>"], "branches": ["<branch>"]},
    {"roots": ["<root>"], "orgs": [], "forks": [], "branches": []},
)


def rules_revision() -> str:
    """A digest of the rule wording alone: the entries rendered with fixed stand-in facts and no tag."""
    blob = json.dumps([_rules(f, "") for f in _WORDING_FACTS], sort_keys=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:12]


def build_entries(facts: dict) -> dict:
    entries = _rules(facts, TAG)
    entries["autoMode"]["environment"].append(f"{TAG}{_REVISION_ENTRY}{rules_revision()}.")
    return {"tag": TAG, "tag_pattern": TAG_PATTERN, **entries, "ask_pattern": ASK_PATTERN}


def propose_text(facts: dict, entries: dict) -> str:
    lines = [f"catalog: {facts['catalog']} ({facts['rows']} row(s) with an addons_path)"]
    lines += [f"trusted root: {r}" for r in facts["roots"]]
    lines += [f"git repository: {r}" for r in facts["repos"]]
    lines += [f"organization (origin owner): {o}" for o in facts["orgs"]]
    lines += [f"fork owner (remote the user pushes to): {o}" for o in facts["forks"]]
    lines += [f"protected branch: {b}" for b in facts["branches"]]
    if facts["fork"]["question"]:
        lines.append("FORK_QUESTION=" + shlex.quote(facts["fork"]["question"]))
    if not facts["orgs"]:
        lines.append("note: no git remote named origin found - organization-scoped wording is generic")
    if not facts["branches"]:
        lines.append("note: no protected branch found - no push guard rules are written")
    lines.append("will write (settings, user scope), each entry starts with the tag "
                 f"'{TAG}' and the array starts with \"$defaults\":")
    for key, arr in entries["autoMode"].items():
        lines += [f"  autoMode.{key}: {e}" for e in arr]
    lines += [f"  permissions.ask: {e}" for e in entries["ask"]]
    return "\n".join(lines)


def _load(path: str):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _array(data: dict, dotted: str) -> list:
    node = data
    for key in dotted.split("."):
        node = node.get(key) if isinstance(node, dict) else None
    return node if isinstance(node, list) else []


def entry_version(entry) -> tuple | None:
    """The version tuple an entry's tag names (untagged-version tag: below every version), or None
    for an entry that is not this plugin's."""
    if not isinstance(entry, str):
        return None
    found = _TAG_RE.match(entry)
    if not found:
        return None
    return _tuple(found.group(1)[1:]) if found.group(1) else _UNVERSIONED


def owned_by_newer(data: dict, dotted: str) -> bool:
    """True when the array holds an entry written by a plugin version newer than this one."""
    mine = _tuple(plugin_version())
    return any((v := entry_version(e)) is not None and v > mine for e in _array(data, dotted))


def recorded_revision(data: dict) -> str | None:
    """The rules revision of the newest tagged environment entry that carries one, else None."""
    best, found = None, None
    for entry in _array(data, "autoMode.environment"):
        version = entry_version(entry)
        if version is None:
            continue
        match = _REVISION_RE.match(_TAG_RE.sub("", entry, count=1))
        if match and (best is None or version > best):
            best, found = version, match.group(1)
    return found


def in_sync(data: dict, entries: dict) -> bool:
    ask_re = re.compile(ASK_PATTERN)
    for key, want in entries["autoMode"].items():
        if owned_by_newer(data, f"autoMode.{key}"):
            continue
        have = _array(data, f"autoMode.{key}")
        if "$defaults" not in have:
            return False
        if any(isinstance(e, str) and entry_version(e) is not None and e not in want for e in have):
            return False
        if any(w not in have for w in want):
            return False
    if owned_by_newer(data, "autoMode.soft_deny"):
        return True
    have_ask = [e for e in _array(data, "permissions.ask") if isinstance(e, str)]
    if any(w not in have_ask for w in entries["ask"]):
        return False
    if any(ask_re.match(e) and e not in entries["ask"] for e in have_ask):
        return False
    return True


# The groups `apply` asks about, in order: (name, arrays it writes, the array whose newer-version
# entries leave the group alone, question, written, skipped, left alone).
_GROUPS = (
    ("allow", ("autoMode.allow",), "autoMode.allow",
     "Write the routine-development entries (autoMode.allow) to {settings}?",
     "ok autoMode.allow updated", "Skipped autoMode.allow.",
     "Left autoMode.allow alone: a newer plugin version wrote it."),
    ("guard", ("autoMode.soft_deny", "permissions.ask"), "autoMode.soft_deny",
     "Write the protected-branch guard (autoMode.soft_deny and permissions.ask) to {settings}?",
     "ok autoMode.soft_deny and permissions.ask updated", "Skipped the protected-branch guard.",
     "Left autoMode.soft_deny and permissions.ask alone: a newer plugin version wrote them."),
    ("environment", ("autoMode.environment",), "autoMode.environment",
     "Write the environment description (autoMode.environment) to {settings}?",
     "ok autoMode.environment updated", "Skipped autoMode.environment.",
     "Left autoMode.environment alone: a newer plugin version wrote it."),
)


class SettingsError(Exception):
    """The settings file cannot be written: `code` 2 = not valid JSON / wrong shape, 1 = I/O."""

    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


def _read_settings(path: str) -> dict:
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except ValueError:
        raise SettingsError(2, f"x {path} is not valid JSON. Fix it by hand (or restore a .bak.*) "
                               "and re-run.") from None
    except OSError as exc:
        raise SettingsError(1, f"x cannot read {path}: {exc}") from None
    if not isinstance(data, dict):
        raise SettingsError(2, f"x {path} is not a JSON object.")
    return data


def write_groups(path: str, entries: dict, groups) -> dict:
    """Write `groups` (names from _GROUPS) of `entries` into the settings file at `path`, in one
    read-modify-write with at most one backup, under the settings lock only when something
    changes; a group whose newer-version array holds an
    entry of a newer plugin version is left alone. Returns {group: "written" | "newer"}. Raises
    SettingsError."""
    import config_merge  # noqa: PLC0415  (sibling lib: lock, backup, atomic write, prune core)

    wanted = {
        "autoMode.allow": (_TAG_RE.match, ["$defaults"] + entries["autoMode"]["allow"]),
        "autoMode.soft_deny": (_TAG_RE.match, ["$defaults"] + entries["autoMode"]["soft_deny"]),
        "autoMode.environment": (_TAG_RE.match, ["$defaults"] + entries["autoMode"]["environment"]),
        "permissions.ask": (re.compile(ASK_PATTERN).match, list(entries["ask"])),
    }
    def plan(data: dict) -> tuple[dict, bool]:
        """Apply the groups to `data` in memory: ({group: "written" | "newer"}, changed)."""
        done, changed = {}, False
        for name, arrays, newer_path, *_texts in _GROUPS:
            if name not in groups:
                continue
            if owned_by_newer(data, newer_path):
                done[name] = "newer"
                continue
            for dotted in arrays:
                tagged, added = wanted[dotted]
                outcome, _removed = config_merge.prune_tagged_array(data, dotted, tagged, added)
                if outcome == "not-an-array":
                    raise SettingsError(2, f"x {dotted} is not an array in {path}.")
                changed = changed or outcome == "changed"
            done[name] = "written"
        return done, changed

    # Decide on a plain read; take the settings lock only to write, and decide again under it.
    try:
        done, changed = plan(_read_settings(path))
        if changed:
            with config_merge.locked_target(path):
                data = _read_settings(path)
                done, changed = plan(data)
                if changed:
                    if os.path.exists(path):
                        print(f"backup -> {config_merge._backup(path)}")
                    config_merge._write_json(path, data)
    except OSError as exc:
        raise SettingsError(1, f"x failed to update {path}: {exc}") from None
    done["changed"] = changed
    return done


def _ask(question: str) -> bool:
    """Yes unless the answer on a terminal is no; a stdin that is not a terminal counts as yes."""
    if not sys.stdin.isatty():
        return True
    print(f"{question} [Y/n] ", end="", flush=True)
    try:
        reply = input().strip() or "Y"
    except EOFError:
        reply = "Y"
    return reply not in ("n", "N", "no", "No", "NO", "skip")


def cmd_apply(path: str) -> int:
    try:
        data = _read_settings(path)
    except SettingsError as exc:
        print(str(exc), file=sys.stderr)
        return exc.code
    facts = derive()
    if not facts["roots"]:
        print(_nothing_to_derive(facts), file=sys.stderr)
        return 1
    entries = build_entries(facts)
    print(propose_text(facts, entries))
    print()
    chosen, lines = [], {}
    for name, _arrays, newer_path, question, _written, skipped, left in _GROUPS:
        if owned_by_newer(data, newer_path):
            lines[name] = left
        elif _ask(question.format(settings=path)):
            chosen.append(name)
        else:
            lines[name] = skipped
    try:
        done = write_groups(path, entries, chosen) if chosen else {}
    except SettingsError as exc:
        print(str(exc), file=sys.stderr)
        return exc.code
    for name, _arrays, _newer, _question, written, _skipped, left in _GROUPS:
        if name in done:
            lines[name] = written if done[name] == "written" else left
        print(lines[name])
    print("i  auto mode reads these entries when a session starts - start a new session for them "
          "to take effect.")
    return 0


def cmd_converge(path: str) -> int:
    data = _load(path)
    if data is None or not any(entry_version(e) is not None
                               for e in _array(data, "autoMode.environment")):
        print("unapproved")
        return 0
    facts = derive()
    if not facts["roots"]:
        print("current")
        return 0
    entries = build_entries(facts)
    if in_sync(data, entries):
        print("current")
        return 0
    if recorded_revision(data) != rules_revision():
        print("wording")
        return 0
    try:
        done = write_groups(path, entries, [g[0] for g in _GROUPS])
    except SettingsError as exc:
        print(str(exc), file=sys.stderr)
        return exc.code
    print("updated" if done["changed"] else "current")
    return 0


def _nothing_to_derive(facts: dict) -> str:
    return ("nothing to derive: the instance catalog "
            f"({facts['catalog']}) has no row with an addons_path. Declare an instance first "
            "(/odoo-ai-agents:odoo-setup instance), then re-run.")


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd = argv[0]
    if cmd == "marker":
        data = _load(argv[1]) if len(argv) > 1 else None
        env = _array(data, "autoMode.environment") if data else []
        return 0 if any(entry_version(e) is not None for e in env) else 1
    if cmd == "revision":
        print(rules_revision())
        return 0
    if cmd == "wording":
        data = _load(argv[1]) if len(argv) > 1 else None
        return 0 if data is not None and recorded_revision(data) == rules_revision() else 1
    if cmd == "newer":
        data = _load(argv[1]) if len(argv) > 2 else None
        return 0 if data is not None and owned_by_newer(data, argv[2]) else 1
    if cmd in ("apply", "converge"):
        if len(argv) != 2:
            print(f"usage: auto_mode_facts.py {cmd} <settings>", file=sys.stderr)
            return 2
        return cmd_apply(argv[1]) if cmd == "apply" else cmd_converge(argv[1])
    facts = derive()
    if not facts["roots"]:
        if cmd == "check":
            return 0
        print(_nothing_to_derive(facts))
        return 1
    entries = build_entries(facts)
    if cmd == "propose":
        print(propose_text(facts, entries))
        return 0
    if cmd == "entries":
        print(json.dumps(entries))
        return 0
    if cmd == "check":
        data = _load(argv[1]) if len(argv) > 1 else None
        if data is None:
            return 1
        return 0 if in_sync(data, entries) else 1
    print(f"unknown subcommand {cmd!r}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
