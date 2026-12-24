"""Project state directories record where they came from, and `project_state.py` lists and removes
them. Rules protected: every resolution route (shell share/isolate/worktree, Python
share/isolate/worktree, the project_dir tool) writes the SAME record without changing the key or
the path; the record survives concurrent resolution; the tool never removes what a person did not
ask for (a directory with files, an unknown source, a source that may be on an unplugged disk, a
symlink target) and never leaves the state root. Asserts exit status, JSON fields and the state on
disk, never message wording. Hermetic: throwaway $ODOO_AI_HOME and repositories under tmp_path."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path

import pytest

from odoo_local_mcp_harness import McpClient, hermetic_env, structured

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "odoo-ai-agents"
LIB = PLUGIN / "scripts" / "lib"
SH = LIB / "resolve_project_dir.sh"
PY = LIB / "paths.py"
TOOL = LIB / "project_state.py"
STEP = PLUGIN / "scripts" / "setup-steps" / "38-project-state.sh"
RECORD = ".source-path"

requires_bash = pytest.mark.skipif(shutil.which("bash") is None, reason="bash not available")
requires_git = pytest.mark.skipif(shutil.which("git") is None, reason="git not available")

_GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t.invalid",
            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t.invalid",
            "GIT_CONFIG_NOSYSTEM": "1"}


def _env(home, **extra):
    e = {k: v for k, v in os.environ.items()
         if not k.startswith("ODOO_AI_") and k not in ("ODOO_AI_HOME",)}
    e.update(_GIT_ENV, ODOO_AI_HOME=str(home), HOME=str(home))
    e.update({k: str(v) for k, v in extra.items()})
    return e


def _repo(path):
    path.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(path)], check=True, env={**os.environ, **_GIT_ENV})
    return path


def _sh(verb, cwd, env, *more):
    r = subprocess.run(["bash", str(SH), verb, *more], cwd=cwd, capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def _py(verb, cwd, env, *more):
    r = subprocess.run([sys.executable, str(PY), verb, *more], cwd=cwd, capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def _key(source):
    return hashlib.sha256(source.encode()).hexdigest()[:12]


def _record(share):
    return (Path(share) / RECORD).read_text()


@pytest.fixture
def home(tmp_path):
    h = tmp_path / "home"
    h.mkdir()
    return h


# --------------------------------------------------------------------------- #
# the record: every route, the same record, the same key
# --------------------------------------------------------------------------- #
def _routes(repo, home):
    """name -> callable returning the SHARE dir the route resolved."""
    env = _env(home)

    def mcp(axis):
        def call():
            c = McpClient(hermetic_env(home), repo)
            c.initialize()
            with c:
                out = structured(c.call("project_dir", {"cwd": str(repo), "axis": axis}))
            return out["path"] if axis == "share" else str(Path(out["path"]).parents[1])
        return call

    return {
        "sh-share": lambda: _sh("share", repo, env),
        "sh-isolate": lambda: str(Path(_sh("isolate", repo, env)).parents[1]),
        "sh-worktree": lambda: str(Path(_sh("worktree", repo, env, "wt1")).parents[2]),
        "py-share": lambda: _py("share", repo, env),
        "py-isolate": lambda: str(Path(_py("isolate", repo, env)).parents[1]),
        "py-worktree": lambda: str(Path(_py("worktree", repo, env, "wt1")).parents[2]),
        "tool-share": mcp("share"),
        "tool-isolate": mcp("isolate"),
    }


@requires_bash
@requires_git
@pytest.mark.parametrize("route", ["sh-share", "sh-isolate", "sh-worktree", "py-share",
                                   "py-isolate", "py-worktree", "tool-share", "tool-isolate"])
def test_every_resolution_route_records_the_source_under_the_unchanged_key(tmp_path, home, route):
    repo = _repo(tmp_path / "repo")
    source = os.path.realpath(repo / ".git")
    share = _routes(repo, home)[route]()
    assert Path(share).name == _key(source)
    assert Path(share).parent == home / "projects"
    assert _record(share) == source + "\n"


@requires_bash
@requires_git
def test_the_record_of_a_non_git_project_is_its_marker_root(tmp_path, home):
    proj = tmp_path / "proj"
    (proj / "mod").mkdir(parents=True)
    (proj / ".odoo-ai-root").write_text("")
    share_sh = _sh("share", proj / "mod", _env(home))
    share_py = _py("share", proj / "mod", _env(home))
    assert share_sh == share_py and Path(share_sh).name == _key(os.path.realpath(proj))
    assert _record(share_sh) == os.path.realpath(proj) + "\n"


@requires_bash
@requires_git
@pytest.mark.parametrize("who", ["sh", "py"])
def test_a_directory_made_before_the_record_existed_gets_it_on_the_next_resolution(tmp_path, home, who):
    repo = _repo(tmp_path / "repo")
    source = os.path.realpath(repo / ".git")
    old = home / "projects" / _key(source)
    old.mkdir(parents=True)
    (old / "keep.txt").write_text("x")
    got = (_sh if who == "sh" else _py)("share", repo, _env(home))
    assert got == str(old)
    assert _record(old) == source + "\n" and (old / "keep.txt").read_text() == "x"


@requires_bash
@requires_git
def test_a_wrong_record_is_replaced_and_an_explicit_override_is_not_recorded(tmp_path, home):
    repo = _repo(tmp_path / "repo")
    share = Path(_py("share", repo, _env(home)))
    (share / RECORD).write_text("/somewhere/else\n")
    _sh("share", repo, _env(home))
    assert _record(share) == os.path.realpath(repo / ".git") + "\n"
    forced = tmp_path / "forced"
    _py("share", repo, _env(home, ODOO_AI_PROJECT_DIR=forced))
    assert not (forced / RECORD).exists()


@requires_bash
@requires_git
def test_concurrent_resolutions_leave_one_complete_record_and_no_temp_file(tmp_path, home):
    repo = _repo(tmp_path / "repo")
    source = os.path.realpath(repo / ".git")
    env = _env(home)
    results = []

    def go(i):
        r = subprocess.run((["bash", str(SH), "share"] if i % 2 else [sys.executable, str(PY), "share"]),
                           cwd=repo, capture_output=True, text=True, env=env)
        results.append(r.returncode)

    threads = [threading.Thread(target=go, args=(i,)) for i in range(16)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    share = home / "projects" / _key(source)
    assert results == [0] * 16
    assert sorted(p.name for p in share.iterdir() if p.is_file()) == [RECORD]
    assert _record(share) == source + "\n"


# --------------------------------------------------------------------------- #
# the command line
# --------------------------------------------------------------------------- #
def _tool(home, *args, **env):
    r = subprocess.run([sys.executable, str(TOOL), *args], capture_output=True, text=True,
                       env=_env(home, **env), stdin=subprocess.DEVNULL)
    return r


def _json(r):
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _project(home, key, source=None, files=(), subdirs=()):
    d = home / "projects" / key
    d.mkdir(parents=True, exist_ok=True)
    if source is not None:
        (d / RECORD).write_text(str(source) + "\n")
    for name in files:
        (d / name).write_text("data")
    for sub in subdirs:
        (d / sub).mkdir(parents=True, exist_ok=True)
    for p in [*d.rglob("*"), d]:
        os.utime(p, (1_000_000, 1_000_000), follow_symlinks=False)
    return d


def _keys(home):
    base = home / "projects"
    return sorted(p.name for p in base.iterdir()) if base.exists() else []


def _by_key(home):
    return {p["key"]: p for p in _json(_tool(home, "list"))["projects"]}


def test_list_reports_the_key_source_existence_size_and_newest_time_of_each_directory(tmp_path, home):
    live = tmp_path / "live"
    live.mkdir()
    _project(home, "aaaaaaaaaaaa", live, files=("a.txt", "b.txt"))
    _project(home, "bbbbbbbbbbbb", tmp_path / "missing")
    _project(home, "cccccccccccc")
    got = _by_key(home)
    a = got["aaaaaaaaaaaa"]
    assert (a["source"], a["source_exists"], a["source_status"]) == (str(live), True, "present")
    assert (a["files"], a["bytes"], a["newest_mtime"], a["empty"]) == (2, 8, 1_000_000, False)
    b = got["bbbbbbbbbbbb"]
    assert (b["source_exists"], b["source_status"], b["files"], b["empty"]) == (False, "gone", 0, True)
    c = got["cccccccccccc"]
    assert (c["source"], c["source_exists"], c["source_status"]) == (None, None, "unknown")


def test_list_of_a_missing_projects_folder_is_an_empty_list(home):
    assert _json(_tool(home, "list"))["projects"] == []


def test_remove_empty_removes_only_directories_holding_no_file_other_than_the_record(tmp_path, home):
    _project(home, "aaaaaaaaaaaa", tmp_path / "x")
    d = _project(home, "bbbbbbbbbbbb", tmp_path / "x", files=("f.txt",))
    _project(home, "cccccccccccc", subdirs=("worktrees/w",))
    _project(home, "dddddddddddd")
    r = _json(_tool(home, "remove", "--empty"))
    assert sorted(a["key"] for a in r["actions"]) == ["aaaaaaaaaaaa", "cccccccccccc", "dddddddddddd"]
    assert all(a["done"] and a["rule"] == "empty" for a in r["actions"])
    assert _keys(home) == ["bbbbbbbbbbbb"] and (d / "f.txt").exists()


def test_remove_empty_leaves_a_directory_resolved_a_moment_ago(tmp_path, home):
    d = home / "projects" / "aaaaaaaaaaaa"
    d.mkdir(parents=True)
    (d / RECORD).write_text("/x\n")
    r = _json(_tool(home, "remove", "--empty"))
    assert r["actions"] == [] and r["skipped"] == [{"key": "aaaaaaaaaaaa", "reason": "too-young"}]
    assert _keys(home) == ["aaaaaaaaaaaa"]


def test_remove_gone_removes_only_directories_whose_recorded_source_is_not_found(tmp_path, home):
    live = tmp_path / "live"
    live.mkdir()
    _project(home, "aaaaaaaaaaaa", live, files=("f",))
    _project(home, "bbbbbbbbbbbb", tmp_path / "missing", files=("f",))
    _project(home, "cccccccccccc", files=("f",))
    r = _json(_tool(home, "remove", "--gone"))
    assert [(a["key"], a["rule"], a["done"]) for a in r["actions"]] == [("bbbbbbbbbbbb", "gone", True)]
    assert _keys(home) == ["aaaaaaaaaaaa", "cccccccccccc"]


def test_a_directory_with_an_unknown_source_is_removed_only_by_name(tmp_path, home):
    _project(home, "aaaaaaaaaaaa", files=("f",))
    _json(_tool(home, "remove", "--gone", "--empty"))
    assert _keys(home) == ["aaaaaaaaaaaa"]
    r = _json(_tool(home, "remove", "--key", "aaaaaaaaaaaa"))
    assert r["actions"] == [{"key": "aaaaaaaaaaaa", "rule": "named", "done": True}]
    assert _keys(home) == []


def test_a_named_key_that_is_not_a_project_directory_is_skipped_and_nothing_else_goes(tmp_path, home):
    _project(home, "aaaaaaaaaaaa", files=("f",))
    outside = tmp_path / "outside"
    outside.mkdir()
    for bad in ("..", ".", "../outside", "nope"):
        r = _json(_tool(home, "remove", "--key", bad))
        assert r["actions"] == [] and len(r["skipped"]) == 1
    assert _keys(home) == ["aaaaaaaaaaaa"] and outside.exists() and home.exists()


def test_dry_run_reports_what_would_go_and_changes_nothing(tmp_path, home):
    _project(home, "aaaaaaaaaaaa", tmp_path / "x")
    _project(home, "bbbbbbbbbbbb", tmp_path / "missing", files=("f",))
    r = _json(_tool(home, "remove", "--empty", "--gone", "--dry-run"))
    assert r["dry_run"] is True
    assert sorted((a["key"], a["done"]) for a in r["actions"]) == [("aaaaaaaaaaaa", False), ("bbbbbbbbbbbb", False)]
    assert _keys(home) == ["aaaaaaaaaaaa", "bbbbbbbbbbbb"]


def test_remove_without_a_selector_is_a_usage_error_and_removes_nothing(tmp_path, home):
    _project(home, "aaaaaaaaaaaa", tmp_path / "x")
    r = _tool(home, "remove")
    assert r.returncode == 2 and _keys(home) == ["aaaaaaaaaaaa"]


def test_a_symlink_child_is_never_followed_and_is_removed_by_name_without_touching_its_target(tmp_path, home):
    target = tmp_path / "target"
    target.mkdir()
    (target / "precious").write_text("keep")
    (home / "projects").mkdir(parents=True)
    (home / "projects" / "aaaaaaaaaaaa").symlink_to(target)
    got = _by_key(home)["aaaaaaaaaaaa"]
    assert got["symlink"] is True and got["files"] == 0
    _json(_tool(home, "remove", "--empty", "--gone"))
    assert _keys(home) == ["aaaaaaaaaaaa"] and (target / "precious").exists()
    _json(_tool(home, "remove", "--key", "aaaaaaaaaaaa"))
    assert _keys(home) == [] and (target / "precious").read_text() == "keep"


def test_a_projects_folder_that_leaves_the_state_root_is_refused(tmp_path, home):
    outside = tmp_path / "outside"
    (outside / "aaaaaaaaaaaa").mkdir(parents=True)
    (home / "projects").symlink_to(outside)
    for args in (("list",), ("remove", "--key", "aaaaaaaaaaaa")):
        assert _tool(home, *args).returncode == 2
    assert (outside / "aaaaaaaaaaaa").exists()


def test_a_source_that_may_be_on_an_unplugged_volume_is_not_gone_and_survives_the_gone_rule(tmp_path, home):
    mnt = tmp_path / "mnt"
    (mnt / "usbdisk").mkdir(parents=True)  # an empty mount point: the disk is not there
    fstab = tmp_path / "fstab"
    fstab.write_text(f"/dev/sdb1 {tmp_path}/fstab-disk ext4 defaults 0 0\n")
    mountinfo = tmp_path / "mountinfo"
    mountinfo.write_text("1 0 8:1 / / rw - ext4 /dev/sda1 rw\n")
    env = dict(ODOO_AI_VOLUME_ROOTS=mnt, ODOO_AI_FSTAB=fstab, ODOO_AI_MOUNTINFO=mountinfo)
    _project(home, "aaaaaaaaaaaa", mnt / "usbdisk" / "repo", files=("f",))
    _project(home, "bbbbbbbbbbbb", mnt / "gonedisk" / "repo", files=("f",))
    _project(home, "cccccccccccc", tmp_path / "fstab-disk" / "repo", files=("f",))
    _project(home, "dddddddddddd", tmp_path / "plain" / "repo", files=("f",))
    got = {p["key"]: p["source_status"] for p in _json(_tool(home, "list", **env))["projects"]}
    assert got == {"aaaaaaaaaaaa": "maybe-unmounted", "bbbbbbbbbbbb": "maybe-unmounted",
                   "cccccccccccc": "maybe-unmounted", "dddddddddddd": "gone"}
    _json(_tool(home, "remove", "--gone", **env))
    assert _keys(home) == ["aaaaaaaaaaaa", "bbbbbbbbbbbb", "cccccccccccc"]


def test_a_mounted_fstab_volume_whose_source_is_missing_is_gone(tmp_path, home):
    point = tmp_path / "disk"
    fstab = tmp_path / "fstab"
    fstab.write_text(f"/dev/sdb1 {point} ext4 defaults 0 0\n")
    mountinfo = tmp_path / "mountinfo"
    mountinfo.write_text(f"36 1 8:17 / {point} rw - ext4 /dev/sdb1 rw\n")
    point.mkdir()
    _project(home, "aaaaaaaaaaaa", point / "repo", files=("f",))
    env = dict(ODOO_AI_FSTAB=fstab, ODOO_AI_MOUNTINFO=mountinfo)
    assert _by_key_env(home, env)["aaaaaaaaaaaa"]["source_status"] == "gone"


def _by_key_env(home, env):
    return {p["key"]: p for p in _json(_tool(home, "list", **env))["projects"]}


def test_a_resolved_repository_that_is_deleted_shows_as_gone_and_is_removed_by_the_gone_rule(tmp_path, home):
    repo = _repo(tmp_path / "repo")
    share = Path(_py("share", repo, _env(home)))
    (share / "ledger.txt").write_text("state")
    assert _by_key(home)[share.name]["source_status"] == "present"
    shutil.rmtree(repo)
    assert _by_key(home)[share.name]["source_status"] == "gone"
    r = _json(_tool(home, "remove", "--gone"))
    assert [a["key"] for a in r["actions"]] == [share.name] and _keys(home) == []


# --------------------------------------------------------------------------- #
# the setup step
# --------------------------------------------------------------------------- #
def _step(home, *args, stdin=subprocess.DEVNULL):
    return subprocess.run(["bash", str(STEP), *args], capture_output=True, text=True,
                          env=_env(home), stdin=stdin)


def _kv(out, key):
    for line in out.splitlines():
        if line.startswith(key + "="):
            return line.split("=", 1)[1]


@requires_bash
def test_step_check_asks_only_when_a_directory_is_empty_or_its_repository_is_gone(tmp_path, home):
    live = tmp_path / "live"
    live.mkdir()
    _project(home, "aaaaaaaaaaaa", live, files=("f",))
    _project(home, "bbbbbbbbbbbb", files=("f",))
    assert _step(home, "check").returncode == 0
    _project(home, "cccccccccccc", tmp_path / "missing", files=("f",))
    assert _step(home, "check").returncode == 1


@requires_bash
def test_step_propose_lists_every_directory_and_removes_nothing(tmp_path, home):
    _project(home, "aaaaaaaaaaaa", tmp_path / "missing", files=("f",))
    _project(home, "bbbbbbbbbbbb")
    r = _step(home, "propose")
    assert (_kv(r.stdout, "COUNT"), _kv(r.stdout, "EMPTY"), _kv(r.stdout, "GONE")) == ("2", "1", "1")
    assert sum(1 for line in r.stdout.splitlines() if line.startswith("PROJECT=")) == 2
    assert _keys(home) == ["aaaaaaaaaaaa", "bbbbbbbbbbbb"]


@requires_bash
def test_step_apply_without_consent_removes_nothing(tmp_path, home):
    _project(home, "aaaaaaaaaaaa")
    r = _step(home, "apply", "--empty")
    assert _kv(r.stdout, "RESULT") == "declined" and _keys(home) == ["aaaaaaaaaaaa"]


@requires_bash
def test_step_apply_yes_without_selector_removes_only_the_empty_directories(tmp_path, home):
    _project(home, "aaaaaaaaaaaa")
    _project(home, "bbbbbbbbbbbb", tmp_path / "missing", files=("f",))
    r = _step(home, "apply", "--yes")
    assert (_kv(r.stdout, "RESULT"), _kv(r.stdout, "COUNT")) == ("removed", "1")
    assert _keys(home) == ["bbbbbbbbbbbb"]


@requires_bash
def test_step_apply_removes_what_the_operator_names_and_nothing_else(tmp_path, home):
    _project(home, "aaaaaaaaaaaa", files=("f",))
    _project(home, "bbbbbbbbbbbb", files=("f",))
    r = _step(home, "apply", "--yes", "--key", "aaaaaaaaaaaa")
    assert _kv(r.stdout, "COUNT") == "1" and _keys(home) == ["bbbbbbbbbbbb"]


@requires_bash
def test_step_apply_on_a_terminal_removes_only_the_directories_the_operator_answers_yes_to(tmp_path, home):
    pty = pytest.importorskip("pty")
    _project(home, "aaaaaaaaaaaa")
    _project(home, "bbbbbbbbbbbb")
    master, slave = pty.openpty()
    os.write(master, b"y\nn\n")
    r = subprocess.run(["bash", str(STEP), "apply"], capture_output=True, text=True,
                       env=_env(home), stdin=slave)
    os.close(master)
    os.close(slave)
    assert r.returncode == 0 and _keys(home) == ["bbbbbbbbbbbb"]


def test_dry_run_of_the_empty_rule_names_only_directories_holding_no_file(tmp_path, home):
    _project(home, "aaaaaaaaaaaa", tmp_path / "x")
    _project(home, "bbbbbbbbbbbb", tmp_path / "x", files=("f.txt",))
    r = _json(_tool(home, "remove", "--empty", "--dry-run"))
    assert [a["key"] for a in r["actions"]] == ["aaaaaaaaaaaa"]
