#!/usr/bin/env python3
"""project_state.py - list and remove the per-repository state directories under
`$ODOO_AI_HOME/projects/`.

    project_state.py list [--lines]
    project_state.py remove [--empty] [--gone] [--key KEY ...] [--dry-run] [--min-age-seconds N]

Each directory is named by a hash of the repository's path (paths.py); the resolver records that
path in `.source-path` inside it, so a directory can be traced back to its repository. A directory
made before the record existed has an unknown source until its repository is resolved again.

list     prints ONE JSON object: {"state_root", "projects": [...]}. Per project: `key`, `path`,
         `source` (the recorded path, or null), `source_status` (see below), `source_exists`
         (true / false / null when the source is unknown), `files` (files and symlinks under the
         directory, the record excluded), `bytes` (their total size), `newest_mtime` (epoch
         seconds of the newest entry, the record excluded; null when there is none), `empty` (no
         file other than the record), `symlink` (the entry is a symlink; never entered or counted).

         --lines prints one tab-separated row per project instead (key, source_status, files,
         bytes, newest_mtime or "-", source or "-"), for a shell caller.

source_status  present         the source directory exists.
               gone            the source does not exist and nothing suggests an unplugged volume.
               maybe-unmounted the source does not exist AND it lies under a mount point that is
                               listed in the fstab and not mounted now, or under a volume folder
                               (/Volumes/x, /mnt/x, /media/u/x, /run/media/u/x) that is missing or
                               empty. An unplugged disk looks exactly like this.
               unreachable     the source cannot be examined (permission, I/O error).
               unknown         no record.
               NOT detected: a volume mounted at a path no table lists (a manual mount, a network
               automount, a container bind), and a mount whose server does not answer (the stat
               can hang). Treat `gone` as "not found here now", never as proof.

remove   deletes project directories, only direct children of `<state root>/projects`, never
         following a symlink (a symlink child is unlinked, its target untouched):
           --empty   those with no file other than the record, and older than
                     --min-age-seconds (default 60, so a directory a session just resolved is left
                     alone); safe at any time.
           --gone    those whose recorded source_status is `gone` (never maybe-unmounted,
                     unreachable or unknown).
           --key K   the named directory, whatever it holds (repeatable); the only way to remove
                     one with an unknown source.
         --dry-run changes nothing. Prints ONE JSON object: {"dry_run", "actions": [{"key",
         "rule", "done"}], "skipped": [{"key", "reason"}]}; `done` is false in a dry run.

Exit 0; 1 when a removal failed; 2 on a usage error or a projects folder that leaves the state
root. Stdlib only. Tests: tests/test_project_state.py.
"""
from __future__ import annotations

import argparse
import errno
import json
import os
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402

RECORD = paths.SOURCE_RECORD
DEFAULT_MIN_AGE = 60
# (base, levels): the volume folder is `levels` path components below `base`.
_VOLUME_ROOTS = (("/Volumes", 1), ("/mnt", 1), ("/media", 2), ("/run/media", 2))


# --------------------------------------------------------------------------- #
# mounts
# --------------------------------------------------------------------------- #
def _unescape(field):
    out, i = [], 0
    while i < len(field):
        if field[i] == "\\" and field[i + 1:i + 4].isdigit():
            out.append(chr(int(field[i + 1:i + 4], 8)))
            i += 4
        else:
            out.append(field[i])
            i += 1
    return "".join(out)


def _read_lines(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read().splitlines()
    except OSError:
        return []


def _mounted_points():
    lines = _read_lines(os.environ.get("ODOO_AI_MOUNTINFO", "/proc/self/mountinfo"))
    points = set()
    for line in lines:
        f = line.split()
        if len(f) > 4:
            points.add(_unescape(f[4]))
    return points


def _fstab_points():
    points = set()
    for line in _read_lines(os.environ.get("ODOO_AI_FSTAB", "/etc/fstab")):
        f = line.split()
        if len(f) > 1 and not f[0].startswith("#") and f[1].startswith("/") and f[1] != "/":
            points.add(_unescape(f[1]))
    return points


def _volume_roots():
    raw = os.environ.get("ODOO_AI_VOLUME_ROOTS")
    if raw is not None:
        return tuple((b, 1) for b in raw.split(os.pathsep) if b)
    return _VOLUME_ROOTS


def _under(path, base):
    return path == base or path.startswith(base.rstrip("/") + "/")


def _maybe_unmounted(source):
    """True when the missing `source` lies on a volume that may simply not be mounted now."""
    mounted = _mounted_points()
    for point in _fstab_points():
        if _under(source, point) and point not in mounted:
            return True
    for base, levels in _volume_roots():
        if not _under(source, base) or source == base:
            continue
        rest = [p for p in source[len(base.rstrip("/")):].split("/") if p]
        if len(rest) < levels:
            continue
        volume = os.path.join(base, *rest[:levels])
        if volume in mounted:
            continue
        try:
            if not os.listdir(volume):
                return True
        except FileNotFoundError:
            return True
        except OSError:
            continue
    return False


def source_status(source):
    if not source:
        return "unknown"
    try:
        os.stat(source)
        return "present" if os.path.isdir(source) else "gone"
    except FileNotFoundError:
        return "maybe-unmounted" if _maybe_unmounted(source) else "gone"
    except NotADirectoryError:
        return "gone"
    except OSError as exc:
        return "gone" if exc.errno == errno.ENOENT else "unreachable"


# --------------------------------------------------------------------------- #
# projects
# --------------------------------------------------------------------------- #
def _projects_dir():
    return os.path.join(paths.state_root(), "projects")


def _inside(path, root):
    path, root = os.path.realpath(path), os.path.realpath(root)
    return path != root and os.path.commonpath([path, root]) == root


def read_record(directory):
    """The recorded source path of project directory `directory`, or None."""
    record = os.path.join(directory, RECORD)
    try:
        if os.path.islink(record) or not os.path.isfile(record):
            return None
        with open(record, encoding="utf-8") as fh:
            line = fh.readline().rstrip("\n")
    except (OSError, UnicodeDecodeError):
        return None
    return line if os.path.isabs(line) else None


def _scan(directory):
    """(files, bytes, newest mtime or None) of everything under `directory`, record excluded,
    symlinks counted as files and never followed."""
    files = total = 0
    newest = None
    for base, dirs, names in os.walk(directory, followlinks=False):
        entries = [(d, True) for d in dirs] + [(n, False) for n in names]
        for name, is_dir in entries:
            full = os.path.join(base, name)
            if base == directory and name == RECORD:
                continue
            if base == directory and name.startswith(RECORD + ".tmp."):
                continue
            try:
                st = os.lstat(full)
            except OSError:
                continue
            newest = st.st_mtime if newest is None else max(newest, st.st_mtime)
            if not is_dir or os.path.islink(full):
                files += 1
                total += st.st_size
    try:
        top = os.lstat(directory).st_mtime
        newest = top if newest is None else max(newest, top)
    except OSError:
        pass
    return files, total, newest


def describe(key):
    path = os.path.join(_projects_dir(), key)
    if os.path.islink(path):
        return {"key": key, "path": path, "source": None, "source_status": "unknown",
                "source_exists": None, "files": 0, "bytes": 0, "newest_mtime": None,
                "empty": False, "symlink": True}
    source = read_record(path)
    status = source_status(source)
    files, size, newest = _scan(path)
    return {"key": key, "path": path, "source": source, "source_status": status,
            "source_exists": None if source is None else status == "present",
            "files": files, "bytes": size,
            "newest_mtime": None if newest is None else int(newest),
            "empty": files == 0, "symlink": False}


def list_projects():
    base = _projects_dir()
    try:
        names = sorted(e.name for e in os.scandir(base)
                       if e.is_dir(follow_symlinks=False) or e.is_symlink())
    except OSError:
        return []
    return [describe(n) for n in names]


# --------------------------------------------------------------------------- #
# removal
# --------------------------------------------------------------------------- #
def _remove_empty(path):
    """Remove a directory that holds no file: subdirectories first, the record, then itself.
    False (nothing more removed) when a file turns up meanwhile."""
    dirs = []
    for base, names, _files in os.walk(path, topdown=True, followlinks=False):
        dirs.extend(os.path.join(base, d) for d in names)
    for d in sorted(dirs, key=len, reverse=True):
        try:
            os.rmdir(d)
        except OSError:
            return False
    try:
        leftovers = [n for n in os.listdir(path) if n == RECORD or n.startswith(RECORD + ".tmp.")]
    except OSError:
        return False
    for name in leftovers:
        try:
            os.unlink(os.path.join(path, name))
        except FileNotFoundError:
            pass
        except OSError:
            return False
    try:
        os.rmdir(path)
    except OSError:
        return False
    return True


def _remove_any(path):
    if os.path.islink(path) or not os.path.isdir(path):
        os.unlink(path)
    else:
        shutil.rmtree(path)
    return True


def remove(empty=False, gone=False, keys=(), dry_run=False, min_age=DEFAULT_MIN_AGE, now=None):
    now = time.time() if now is None else now
    projects = {p["key"]: p for p in list_projects()}
    actions, skipped, failed = [], [], False
    planned = {}
    for key in sorted(projects):
        p = projects[key]
        if p["symlink"]:
            continue
        if empty and p["empty"]:
            if p["newest_mtime"] is not None and now - p["newest_mtime"] < min_age:
                skipped.append({"key": key, "reason": "too-young"})
            else:
                planned[key] = "empty"
        elif gone and p["source_status"] == "gone":
            planned[key] = "gone"
    for key in keys:
        if not key or key in (".", "..") or "/" in key or os.sep in key:
            skipped.append({"key": key, "reason": "invalid-key"})
        elif key not in projects:
            skipped.append({"key": key, "reason": "not-found"})
        else:
            planned[key] = "named"
    base = _projects_dir()
    for key in sorted(planned):
        rule, path = planned[key], os.path.join(base, key)
        done = False
        if not dry_run:
            try:
                if rule == "empty":
                    done = _remove_empty(path)
                    if not done:
                        skipped.append({"key": key, "reason": "not-empty"})
                        continue
                else:
                    if not os.path.islink(path) and not _inside(path, base):
                        skipped.append({"key": key, "reason": "outside-state-root"})
                        continue
                    done = _remove_any(path)
            except OSError:
                failed = True
                skipped.append({"key": key, "reason": "failed"})
                continue
        actions.append({"key": key, "rule": rule, "done": done})
    return {"dry_run": dry_run, "actions": actions, "skipped": skipped}, failed


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def _guard():
    """Exit 2 when the projects folder is a path that leaves the state root."""
    base = _projects_dir()
    if os.path.lexists(base) and not _inside(base, paths.state_root()):
        print("project_state: %s resolves outside the state root" % base, file=sys.stderr)
        sys.exit(2)


def main(argv):
    ap = argparse.ArgumentParser(prog="project_state.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    ls = sub.add_parser("list")
    ls.add_argument("--lines", action="store_true")
    rm = sub.add_parser("remove")
    rm.add_argument("--empty", action="store_true")
    rm.add_argument("--gone", action="store_true")
    rm.add_argument("--key", action="append", default=[])
    rm.add_argument("--dry-run", action="store_true")
    rm.add_argument("--min-age-seconds", type=int, default=DEFAULT_MIN_AGE)
    args = ap.parse_args(argv)
    _guard()
    if args.cmd == "list" and args.lines:
        for p in list_projects():
            print("\t".join([p["key"], p["source_status"], str(p["files"]), str(p["bytes"]),
                             "-" if p["newest_mtime"] is None else str(p["newest_mtime"]),
                             p["source"] or "-"]))
        return 0
    if args.cmd == "list":
        print(json.dumps({"state_root": paths.state_root(), "projects": list_projects()}))
        return 0
    if not (args.empty or args.gone or args.key):
        print("project_state: remove needs --empty, --gone or --key", file=sys.stderr)
        return 2
    result, failed = remove(args.empty, args.gone, args.key, args.dry_run, args.min_age_seconds)
    print(json.dumps(result))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
