#!/usr/bin/env python3
"""fork_facts.py - where a clone's fork lives, from its own git records. READ-ONLY, no network.

One mechanism shared by setup step 34 (auto-mode), step 60 (docs-site) and the instance repo
scan. For a clone it reports the owner and name of `origin`, every other remote with its owner
and whether the user PUSHED to it, and one status:

  fork-remote-pushed     a non-origin remote the user pushed to (the fork)
  fork-remote-unpushed   non-origin remotes exist, none pushed (candidates only, never a fork)
  no-fork-remote         origin is the only remote

A remote that is only fetched from (the upstream a fork was made from) is read-only to the user and
is never a fork. Local evidence of a push to remote R, any one of: a remote-tracking reflog entry of
R written by a push ("update by push"); `remote.pushDefault` or `branch.<b>.pushRemote` naming R; a
local branch whose upstream is a non-protected branch of R (`branch.<b>.remote` = R and
`branch.<b>.merge` not a series or default branch, which is what `git push -u` writes). A bare
`branch.<b>.remote` = R or the presence of other branches on R proves nothing: a branch started
from `R/<series>` tracks R, and a fetch of an upstream also brings its feature and PR refs.

When the status is not `fork-remote-pushed`, `question` is a fact only the operator can answer
(which GitHub account holds their fork); nothing here guesses it. Remote URLs are never printed.

Across many clones the fork is a property of the ORIGIN (`owner/repo`), not of the clone: `summarize`
groups clones by origin, lists the fork owners found anywhere (`known_owners`) and the origins no
clone has a pushed fork for, and raises ONE question, only when no fork owner is known at all.

  fork_facts.py --repo PATH [--json]               one clone: KEY=VALUE lines or one JSON object
  fork_facts.py --repo PATH --repo PATH --summary  many clones: grouped by origin (also --json)
  --summary also counts the fork owners of the repositories of this machine's instance catalog
  (another one with --instances PATH) as known owners; they are neither grouped nor asked about.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys

PUSHED = "fork-remote-pushed"
UNPUSHED = "fork-remote-unpushed"
NONE = "no-fork-remote"

SERIES_BRANCH = re.compile(r"^[0-9]+\.0$")
_CONFIG_KEY = re.compile(r"^branch\.(.+)\.(remote|merge|pushremote)$")


def git(repo: str, *args: str) -> str:
    try:
        out = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return ""
    return out.stdout.strip() if out.returncode == 0 else ""


def _path(url: str) -> list[str]:
    url = url.strip()
    if not url:
        return []
    if "://" in url:
        rest = url.split("://", 1)[1]
        path = rest.split("/", 1)[1] if "/" in rest else ""
    else:
        scp = re.match(r"^[^/:]+:(.+)$", url)
        path = scp.group(1) if scp else ""
    return [p for p in path.split("/") if p]


def owner(url: str) -> str:
    """Owner segment of a remote URL (ssh scp-style, ssh:// or https://); '' when none."""
    parts = _path(url)
    return parts[-2] if len(parts) >= 2 else ""


def repo_name(url: str) -> str:
    """Repository segment of a remote URL, without a `.git` suffix; '' when none."""
    parts = _path(url)
    name = parts[-1] if parts else ""
    return name[:-4] if name.endswith(".git") else name


def _remote_urls(repo: str) -> dict[str, str]:
    """{name: fetch URL} of every remote, in git's order, from ONE `git remote -v` (the URL
    `git remote get-url <name>` prints; '' for a remote without one)."""
    urls: dict[str, str] = {}
    for line in git(repo, "remote", "-v").splitlines():
        name, _, rest = line.partition("\t")
        if not name:
            continue
        urls.setdefault(name, "")
        if rest.endswith(" (fetch)") and not urls[name]:
            urls[name] = rest[:-len(" (fetch)")]
    return urls


def _push_logged(repo: str, remotes: list[str]) -> set[str]:
    """Names among `remotes` with a remote-tracking reflog entry written by a push ("update by
    push"; a fetch logs "fetch"). The reflog files are read directly; a repository whose refs
    live in a reftable is asked through `git log -g`."""
    if not remotes:
        return set()
    common = git(repo, "rev-parse", "--git-common-dir")
    if not common:
        return set()
    common = os.path.join(repo, common)
    pushed: set[str] = set()
    if os.path.exists(os.path.join(common, "reftable")):
        log = git(repo, "log", "-g", "--glob=refs/remotes/*", "--format=%gD%x09%gs")
        for line in log.splitlines():
            ref, _, subject = line.partition("\t")
            if not subject.startswith("update by push"):
                continue
            for name in remotes:
                if ref.startswith(f"refs/remotes/{name}/"):
                    pushed.add(name)
        return pushed
    for name in remotes:
        base = os.path.join(common, "logs", "refs", "remotes", *name.split("/"))
        for dirpath, _dirs, files in os.walk(base):
            if name in pushed:
                break
            for fname in files:
                try:
                    with open(os.path.join(dirpath, fname), "rb") as fh:
                        if any(line.partition(b"\t")[2].startswith(b"update by push") for line in fh):
                            pushed.add(name)
                            break
                except OSError:
                    continue
    return pushed


def pushed_remotes(repo: str, remotes: list[str], protected: set[str]) -> set[str]:
    """Names among `remotes` the user pushes to, from this clone's own records (git READ only)."""
    # 1. A push rewrites the remote-tracking ref and logs "update by push"; a fetch logs "fetch".
    pushed = _push_logged(repo, remotes)
    # 2 and 3. Explicit push targets, and branches that `git push -u` bound to a feature branch.
    track: dict[str, dict[str, str]] = {}
    config = git(repo, "config", "--get-regexp",
                 r"^(remote\.pushdefault|branch\..*\.(remote|merge|pushremote))$")
    for line in config.splitlines():
        key, _, value = line.partition(" ")
        if key == "remote.pushdefault" and value in remotes:
            pushed.add(value)
            continue
        m = _CONFIG_KEY.match(key)
        if m:
            track.setdefault(m.group(1), {})[m.group(2)] = value.strip()
    for cfg in track.values():
        if cfg.get("pushremote") in remotes:
            pushed.add(cfg["pushremote"])
        merge = cfg.get("merge", "")
        short = merge[len("refs/heads/"):] if merge.startswith("refs/heads/") else ""
        if (cfg.get("remote") in remotes and short and short not in protected
                and not SERIES_BRANCH.match(short)):
            pushed.add(cfg["remote"])
    return pushed


def default_branch(repo: str) -> str:
    head = git(repo, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    return head[len("origin/"):] if head.startswith("origin/") else ""


def scan(repo: str) -> dict:
    """The fork facts of a clone (see `fork_facts`) plus its `default` branch, from a fixed,
    small number of git reads whatever the number of remotes."""
    urls = _remote_urls(repo)
    origin_url = urls.get("origin", "")
    origin = ({"owner": owner(origin_url), "repo": repo_name(origin_url)}
              if origin_url else None)
    names = [r for r in urls if r != "origin"]
    default = default_branch(repo)
    pushed = pushed_remotes(repo, names, {default} - {""})
    remotes = []
    for name in names:
        url = urls[name]
        remotes.append({"name": name, "owner": owner(url), "repo": repo_name(url),
                        "pushed": name in pushed})
    if any(r["pushed"] for r in remotes):
        status = PUSHED
    elif remotes:
        status = UNPUSHED
    else:
        status = NONE
    question = ""
    if status != PUSHED and origin and origin["owner"] and origin["repo"]:
        question = ("Which GitHub account holds your fork of %s/%s? Answer an account name, "
                    "or none when you use no GitHub fork workflow."
                    % (origin["owner"], origin["repo"]))
    return {"facts": {"repo": repo, "origin": origin, "remotes": remotes, "status": status,
                      "question": question},
            "default": default}


def fork_facts(repo: str) -> dict:
    """{repo, origin: {owner, repo} | None, remotes: [{name, owner, repo, pushed}], status, question}.

    `repo` is the root of a clone. `remotes` lists every remote except origin."""
    return scan(repo)["facts"]


def pairs(facts: dict) -> list[tuple[str, str]]:
    """The facts as (NAME, value) pairs, in print order. Empty facts are left out."""
    origin = facts["origin"]
    out = [("FORK_STATUS", facts["status"])]
    if origin and origin["owner"] and origin["repo"]:
        out.append(("FORK_ORIGIN", "%s/%s" % (origin["owner"], origin["repo"])))
    pushed = [r for r in facts["remotes"] if r["pushed"]]
    other = [r for r in facts["remotes"] if not r["pushed"]]
    if pushed:
        out.append(("FORK_PUSHED_REMOTES", ",".join("%s=%s" % (r["name"], r["owner"]) for r in pushed)))
    if other:
        out.append(("FORK_UNPUSHED_REMOTES", ",".join("%s=%s" % (r["name"], r["owner"]) for r in other)))
    if facts["question"]:
        out.append(("FORK_QUESTION", facts["question"]))
    return out


def origin_key(facts: dict) -> str:
    """`owner/repo` of a clone's origin; '' when it has none."""
    origin = facts["origin"]
    return "%s/%s" % (origin["owner"], origin["repo"]) if origin and origin["owner"] and origin["repo"] else ""


def known_owners(all_facts: list[dict]) -> list[str]:
    """Owners of the remotes the user pushed to in ANY of the clones, first seen first. An owner that
    is also the owner of some origin is the organization pushed to directly, not a fork."""
    orgs = {f["origin"]["owner"] for f in all_facts if f["origin"]}
    out: list[str] = []
    for found in all_facts:
        for r in found["remotes"]:
            if r["pushed"] and r["owner"] and r["owner"] not in orgs and r["owner"] not in out:
                out.append(r["owner"])
    return out


def summarize(all_facts: list[dict], owner_sources: list[dict] | None = None) -> dict:
    """The fork facts of many clones, grouped by origin.

    {known_owners, origins: [{origin, clones, fork_owners, candidate_owners}], without_fork, question}.
    `without_fork` lists the origins none of whose clones has a pushed fork remote. `question` is set
    only when `without_fork` is not empty AND no fork owner is known from any clone.
    `owner_sources` are further clones whose fork owners count as known: they are never grouped
    into `origins` or `without_fork`."""
    known = known_owners(all_facts + list(owner_sources or []))
    by_origin: dict[str, dict] = {}
    for found in all_facts:
        key = origin_key(found)
        if not key:
            continue
        row = by_origin.setdefault(key, {"origin": key, "clones": [], "fork_owners": [],
                                         "candidate_owners": []})
        row["clones"].append(found["repo"])
        for r in found["remotes"]:
            bucket = "fork_owners" if r["pushed"] else "candidate_owners"
            if r["owner"] and r["owner"] not in row[bucket]:
                row[bucket].append(r["owner"])
    origins = list(by_origin.values())
    without = [o["origin"] for o in origins if not o["fork_owners"]]
    question = ""
    if without and not known:
        target = (without[0] if len(without) == 1
                  else "%s and %d other repositories" % (without[0], len(without) - 1))
        question = ("Which GitHub account holds your fork of %s? Answer an account name, "
                    "or none when you use no GitHub fork workflow." % target)
    return {"known_owners": known, "origins": origins, "without_fork": without, "question": question}


def summary_pairs(summary: dict) -> list[tuple[str, str]]:
    """The summary as (NAME, value) pairs, one line per origin and never per clone."""
    out: list[tuple[str, str]] = []
    if summary["known_owners"]:
        out.append(("FORK_KNOWN_OWNERS", ",".join(summary["known_owners"])))
    for row in summary["origins"]:
        if row["fork_owners"]:
            out.append(("FORK_ORIGIN_WITH_FORK", "%s=%s" % (row["origin"], ",".join(row["fork_owners"]))))
        else:
            n = len(row["clones"])
            out.append(("FORK_ORIGIN_WITHOUT_FORK",
                        "%s (%d clone%s)" % (row["origin"], n, "" if n == 1 else "s")))
    if summary["question"]:
        candidates: list[str] = []
        for row in summary["origins"]:
            candidates += [c for c in row["candidate_owners"] if c not in candidates]
        if candidates:
            out.append(("FORK_CANDIDATE_OWNERS", ",".join(candidates)))
        out.append(("FORK_QUESTION", summary["question"]))
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="Report where a clone's fork lives (read-only).")
    ap.add_argument("--repo", required=True, action="append",
                    help="path inside a git clone (repeat with --summary)")
    ap.add_argument("--summary", action="store_true",
                    help="group the clones by origin: known fork owners, origins without a fork")
    ap.add_argument("--instances", metavar="INSTANCES_TOML",
                    help="with --summary: the instance catalog whose repositories also supply known "
                         "fork owners (default: this machine's catalog; never listed as origins)")
    ap.add_argument("--json", action="store_true", help="print one JSON object")
    args = ap.parse_args(argv)
    if args.instances and not args.summary:
        ap.error("--instances needs --summary")
    if len(args.repo) > 1 and not args.summary:
        ap.error("several --repo need --summary")
    roots: list[str] = []
    for path in args.repo:
        root = git(path, "rev-parse", "--show-toplevel")
        if not root:
            print("x %s is not inside a git clone" % path, file=sys.stderr)
            return 1
        if root not in roots:
            roots.append(root)
    if args.summary:
        import auto_mode_facts  # noqa: PLC0415 - it imports this module
        sources = [fork_facts(r) for r in auto_mode_facts.catalog_repos(args.instances or "")
                   if r not in roots]
        summary = summarize([fork_facts(r) for r in roots], sources)
        if args.json:
            print(json.dumps(summary))
        else:
            for name, value in summary_pairs(summary):
                print("%s=%s" % (name, shlex.quote(value)))
        return 0
    facts = fork_facts(roots[0])
    if args.json:
        print(json.dumps(facts))
    else:
        for name, value in pairs(facts):
            print("%s=%s" % (name, shlex.quote(value)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
