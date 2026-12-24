#!/usr/bin/env python3
"""module_ledger.py - the module coordination ledger: the one tool that reads or writes it.

    module_ledger.py --root DIR claim     --run ID --worktree PATH MODULE [MODULE ...]
    module_ledger.py --root DIR state     --run ID --status STATUS MODULE [MODULE ...]
    module_ledger.py --root DIR heartbeat --run ID [MODULE ...]
    module_ledger.py --root DIR release   --run ID [MODULE ...]
    module_ledger.py --root DIR sweep
    module_ledger.py --root DIR list      [--run ID]

The ledger is a directory per module under DIR whose existence is the lock; the directory holds
`entry.json` {module, status, run_id, worktree, claimed_at, heartbeat_at}. That layout is what
older plugin versions claim by hand, so nothing here changes it.

claim      Sweeps first, then claims the modules in ascending name order with a bare mkdir. A module
           this run already holds counts as `mine` (its heartbeat is refreshed). A module another
           run holds is reported in `held` with that entry; the rest is still claimed.
state      Moves this run's own entries along claimed -> building -> done|failed (and claimed ->
           failed); setting the state an entry already has only refreshes its heartbeat.
heartbeat  Refreshes the heartbeat of the named entries, or of every entry of the run.
release    Removes the entries whose run_id is --run (the named ones, or all). Naming another run's
           id is the way out when that run died but its worktree was kept.
sweep      Removes the entries of the end-of-life rules: the recorded worktree no longer exists; done
           or failed for more than 30 days; no readable entry file and the directory untouched for
           more than an hour. A claim applies it first.
list       Every entry with `alive` (its worktree exists; for an entry still being written: the
           directory was touched within the hour) and `heartbeat_age_seconds`.

stdout is one JSON object. Exit 0: everything asked was done (claim: every module is the caller's);
1: refused or held by another run (the JSON names which and the holder); 2: usage error, or a root
outside the plugin state root (paths.state_root(), $ODOO_AI_HOME). Every mutation holds one lock
file (on DIR itself, so the tool keeps no file of its own: a ledger without entries holds no file), and every file is written whole under a temporary name, then renamed.
Stdlib only. Tests: tests/test_module_ledger.py.
"""
from __future__ import annotations

import argparse
import calendar
import fcntl
import json
import os
import re
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402
import state_sweep  # noqa: E402

ENTRY = "entry.json"
STATUSES = ("claimed", "building", "done", "failed")
TERMINAL = ("done", "failed")
TRANSITIONS = {"claimed": ("building", "failed"), "building": ("done", "failed")}
TERMINAL_MAX_AGE = 30 * 86400
UNREADABLE_MAX_AGE = 3600
INFLIGHT_WAIT = 2.0  # a hand claimer's mkdir and its entry write are two steps
MODULE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
REQUIRED_KEYS = ("run_id", "status", "worktree")


def now_text(now=None):
    return time.strftime(TIME_FORMAT, time.gmtime(time.time() if now is None else now))


def parse_time(text):
    try:
        return calendar.timegm(time.strptime(text, TIME_FORMAT))
    except (TypeError, ValueError):
        return None


def read_entry(module_dir):
    """The entry of a module directory, or None when its file is absent, partial or not an entry."""
    try:
        with open(os.path.join(module_dir, ENTRY), encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("status") not in STATUSES:
        return None
    if any(not isinstance(data.get(key), str) or not data[key] for key in REQUIRED_KEYS):
        return None
    return data


def write_entry(module_dir, data):
    """Write the entry whole under a temporary name, then rename it over the entry file."""
    final = os.path.join(module_dir, ENTRY)
    temporary = "%s.tmp-%d" % (final, os.getpid())
    with open(temporary, "w", encoding="utf-8") as handle:
        json.dump(data, handle, sort_keys=True)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, final)


def heartbeat_time(entry, module_dir):
    """The entry's last sign of life: its heartbeat, else its file time."""
    stamp = parse_time(entry.get("heartbeat_at"))
    if stamp is not None:
        return stamp
    try:
        return os.lstat(os.path.join(module_dir, ENTRY)).st_mtime
    except OSError:
        return 0.0


def is_alive(entry, module_dir, now):
    if entry is None:
        return now - state_sweep.newest_mtime(module_dir) < UNREADABLE_MAX_AGE
    return os.path.exists(entry["worktree"])


def end_of_life_reason(entry, module_dir, now):
    """Why the entry is to be removed, or None while it lives."""
    if entry is None:
        if now - state_sweep.newest_mtime(module_dir) > UNREADABLE_MAX_AGE:
            return "unreadable"
        return None
    if not os.path.exists(entry["worktree"]):
        return "worktree_gone"
    if entry["status"] in TERMINAL and now - heartbeat_time(entry, module_dir) > TERMINAL_MAX_AGE:
        return "terminal_expired"
    return None


def module_dirs(root):
    """(name, path) of every module directory, sorted; tombstones, links and files skipped."""
    if not os.path.isdir(root):
        return []
    found = []
    for name in sorted(os.listdir(root)):
        path = os.path.join(root, name)
        if name.startswith(".") or os.path.islink(path) or not os.path.isdir(path):
            continue
        found.append((name, path))
    return found


def remove_dir(root, name):
    """Take the directory out of sight with one rename, then delete it."""
    tomb = os.path.join(root, ".removing-%d-%s" % (os.getpid(), name))
    os.rename(os.path.join(root, name), tomb)
    shutil.rmtree(tomb, ignore_errors=True)


class Locked:
    """The ledger's mutation lock: an advisory flock on the ledger directory itself, so the tool
    keeps no file of its own and an emptied ledger holds nothing but directories. The directory may
    be removed while a caller waits (an idle empty one is swept at session end): the lock is held
    only once the descriptor still names the directory at the path, else it starts over."""

    def __init__(self, root):
        self.root = root

    def __enter__(self):
        while True:
            os.makedirs(self.root, exist_ok=True)
            try:
                fd = os.open(self.root, os.O_RDONLY)
            except FileNotFoundError:
                continue
            fcntl.flock(fd, fcntl.LOCK_EX)
            try:
                same = os.path.samestat(os.fstat(fd), os.stat(self.root))
            except FileNotFoundError:
                same = False
            if same:
                self.fd = fd
                return self
            os.close(fd)

    def __exit__(self, *exc):
        os.close(self.fd)
        return False


def sweep(root, now=None):
    """Remove the entries at end of life; [{module, reason}] sorted by module."""
    now = time.time() if now is None else now
    removed = []
    for name, path in module_dirs(root):
        reason = end_of_life_reason(read_entry(path), path, now)
        if reason:
            try:
                remove_dir(root, name)
            except OSError:
                continue
            removed.append({"module": name, "reason": reason})
    for leftover in sorted(os.listdir(root)) if os.path.isdir(root) else []:
        if leftover.startswith(".removing-"):
            shutil.rmtree(os.path.join(root, leftover), ignore_errors=True)
    return removed


def holder_view(entry, path, now):
    return {"entry": entry, "alive": is_alive(entry, path, now)}


def read_entry_waiting(path):
    """The entry of a directory a hand claimer may still be filling."""
    deadline = time.time() + INFLIGHT_WAIT
    while True:
        entry = read_entry(path)
        if entry is not None or time.time() >= deadline:
            return entry
        time.sleep(0.05)


def claim(root, run_id, worktree, modules):
    result = {"claimed": [], "mine": [], "held": [], "swept": []}
    with Locked(root):
        result["swept"] = sweep(root)
        for module in sorted(set(modules)):
            path = os.path.join(root, module)
            try:
                os.mkdir(path)  # bare: the existing directory is the answer
            except FileExistsError:
                entry = read_entry_waiting(path)
                if entry is not None and entry["run_id"] == run_id:
                    entry["heartbeat_at"] = now_text()
                    write_entry(path, entry)
                    result["mine"].append(module)
                else:
                    held = holder_view(entry, path, time.time())
                    held["module"] = module
                    result["held"].append(held)
                continue
            stamp = now_text()
            write_entry(path, {"module": module, "status": "claimed", "run_id": run_id,
                               "worktree": worktree, "claimed_at": stamp, "heartbeat_at": stamp})
            result["claimed"].append(module)
    result["ok"] = not result["held"]
    return result, 0 if result["ok"] else 1


def own_entries(root, run_id):
    return [name for name, path in module_dirs(root)
            if (read_entry(path) or {}).get("run_id") == run_id]


def refuse(module, root, run_id):
    """None when `module` is this run's; else the refusal naming what holds it."""
    path = os.path.join(root, module)
    if not os.path.isdir(path):
        return {"module": module, "error": "ABSENT", "holder": None}
    entry = read_entry(path)
    if entry is None:
        return {"module": module, "error": "UNREADABLE", "holder": None}
    if entry["run_id"] != run_id:
        return {"module": module, "error": "NOT_OWNER", "holder": entry["run_id"]}
    return None


def change_state(root, run_id, status, modules):
    result = {"changed": [], "refused": []}
    with Locked(root):
        for module in sorted(set(modules)):
            refusal = refuse(module, root, run_id)
            path = os.path.join(root, module)
            if refusal is None:
                entry = read_entry(path)
                if status != entry["status"] and status not in TRANSITIONS.get(entry["status"], ()):
                    refusal = {"module": module, "error": "BAD_TRANSITION", "holder": run_id,
                               "status": entry["status"]}
            if refusal:
                result["refused"].append(refusal)
                continue
            entry["status"] = status
            entry["heartbeat_at"] = now_text()
            write_entry(path, entry)
            result["changed"].append(module)
    result["ok"] = not result["refused"]
    return result, 0 if result["ok"] else 1


def beat(root, run_id, modules):
    result = {"changed": [], "refused": []}
    with Locked(root):
        for module in sorted(set(modules)) if modules else own_entries(root, run_id):
            refusal = refuse(module, root, run_id)
            if refusal:
                result["refused"].append(refusal)
                continue
            path = os.path.join(root, module)
            entry = read_entry(path)
            entry["heartbeat_at"] = now_text()
            write_entry(path, entry)
            result["changed"].append(module)
    result["ok"] = not result["refused"]
    return result, 0 if result["ok"] else 1


def release(root, run_id, modules):
    result = {"removed": [], "refused": []}
    with Locked(root):
        for module in sorted(set(modules)) if modules else own_entries(root, run_id):
            refusal = refuse(module, root, run_id)
            if refusal:
                result["refused"].append(refusal)
                continue
            remove_dir(root, module)
            result["removed"].append(module)
    result["ok"] = not result["refused"]
    return result, 0 if result["ok"] else 1


def listing(root, run_id=None):
    now = time.time()
    entries = []
    for name, path in module_dirs(root):
        entry = read_entry(path)
        if run_id is not None and (entry is None or entry["run_id"] != run_id):
            continue
        row = dict(entry) if entry else {"module": name, "readable": False}
        row.setdefault("readable", True)
        row["alive"] = is_alive(entry, path, now)
        if entry:
            row["heartbeat_age_seconds"] = max(0, int(now - heartbeat_time(entry, path)))
        entries.append(row)
    return {"ok": True, "entries": entries}, 0


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", required=True, help="the ledger directory, inside the state root")
    verbs = parser.add_subparsers(dest="verb", required=True)
    for verb, run_required in (("claim", True), ("state", True), ("heartbeat", True),
                               ("release", True), ("list", False)):
        sub = verbs.add_parser(verb)
        sub.add_argument("--run", required=run_required, dest="run_id")
        if verb == "claim":
            sub.add_argument("--worktree", required=True)
        if verb == "state":
            sub.add_argument("--status", required=True, choices=STATUSES)
        if verb in ("claim", "state"):
            sub.add_argument("modules", nargs="+")
        elif verb in ("heartbeat", "release"):
            sub.add_argument("modules", nargs="*")
    verbs.add_parser("sweep")
    return parser


def usage_error(message):
    print("x %s" % message, file=sys.stderr)
    return 2


def main(argv=None):
    args = build_parser().parse_args(argv)
    root = os.path.abspath(os.path.expanduser(args.root))
    if not state_sweep._inside(root, paths.state_root()):
        return usage_error("%s is not inside the plugin state root" % root)
    modules = getattr(args, "modules", [])
    for module in modules:
        if not MODULE_RE.match(module):
            return usage_error("%r is not a module name" % module)
    if args.verb == "claim" and not os.path.isabs(args.worktree):
        return usage_error("--worktree must be an absolute path")
    if args.verb == "claim" and not os.path.isdir(args.worktree):
        return usage_error("--worktree %s does not exist" % args.worktree)
    if args.verb in ("sweep", "list") and not os.path.isdir(root):
        result, code = {"ok": True, "removed": [], "entries": []}, 0
    elif args.verb == "claim":
        result, code = claim(root, args.run_id, args.worktree, modules)
    elif args.verb == "state":
        result, code = change_state(root, args.run_id, args.status, modules)
    elif args.verb == "heartbeat":
        result, code = beat(root, args.run_id, modules)
    elif args.verb == "release":
        result, code = release(root, args.run_id, modules)
    elif args.verb == "sweep":
        with Locked(root):
            result, code = {"ok": True, "removed": sweep(root)}, 0
    else:
        result, code = listing(root, args.run_id)
    print(json.dumps(result, sort_keys=True))
    return code


if __name__ == "__main__":
    sys.exit(main())
