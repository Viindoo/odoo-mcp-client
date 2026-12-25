"""The SessionStart hooks that keep the user's Claude settings converged cost a fixed, small amount.

The harness cancels a SessionStart hook at its `hooks.json` timeout, silently, and the user waits
for these hooks at every session start. A hook whose cost grows with what the machine holds - the
plugin versions in the cache, the rules it manages, the remotes of a repository - is cancelled on
a machine that holds enough of them, and the settings it maintains then never converge. Measured
on a workstation with nine cached plugin versions: the state-root hook started one python per rule
(56 per check), each through a version-manager shim of about forty processes, and was cancelled at
its 8 s limit; the auto-mode hook started a python per entry field and eight git processes per
repository, and was cancelled at 12 s.

Rules under test (behaviour, not wording):
  - the interpreters a hook starts do not grow with the number of installed plugin versions, and
    a run that writes starts no more of them than a run that finds nothing to write;
  - the git processes the auto-mode hook starts per repository do not grow with its remotes;
  - one run writes the settings file once: its single backup holds the file as it was before;
  - only a backup of the exact shape this code writes is ever removed, and only when it is both
    made longer ago than the age limit and beyond the newest few; the backup just made, a
    backup name that already exists, another tool's backups and the user's own stay;
  - an allow entry that is not a string never stops the rules from being judged and written;
  - a start with nothing to write never waits for the settings lock;
  - every settings hook finishes well inside its limit with many cached versions, all of them
    started together as the harness starts them, whether it must write or has nothing to write
    (the one time-bound test here, listed in SERIAL_TESTS).

Every run uses throwaway settings, state root, catalog and Claude config (environment overrides);
the real files are never touched.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time

try:
    import fcntl
except ImportError:  # no flock on this platform
    fcntl = None
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "odoo-ai-agents"
HOOKS = PLUGIN / "hooks"
STEP34 = PLUGIN / "scripts" / "setup-steps" / "34-auto-mode.sh"
LIB = PLUGIN / "scripts" / "lib"
TAG = "odoo-ai-agents@%s: " % json.loads(
    (PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]

sys.path.insert(0, str(LIB))
import config_merge  # noqa: E402

SETTINGS_HOOKS = ("ensure-browser-permissions.sh", "ensure-state-root-permissions.sh",
                  "ensure-auto-mode.sh")
_GIT = shutil.which("git")
_GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}


def _timeouts() -> dict:
    """{hook script: timeout in seconds} of the SessionStart hooks, read from hooks.json."""
    data = json.loads((HOOKS / "hooks.json").read_text(encoding="utf-8"))
    out = {}
    for entry in data["hooks"]["SessionStart"]:
        for hook in entry["hooks"]:
            out[hook["command"].split("/hooks/")[1].rstrip('"')] = hook["timeout"]
    return out


def _sh(cwd, *args):
    subprocess.run(args, cwd=cwd, check=True, capture_output=True, env={**os.environ, **_GIT_ENV})


class Machine:
    """One throwaway machine: plugin version directories in a cache, a state root, a catalog of
    addon repositories, a Claude config directory and a settings file, plus counters of the
    python interpreters and git processes a hook starts."""

    def __init__(self, base: Path, versions: int = 2, repos: int = 1, remotes: int = 1):
        self.base = base
        cache = base / "cache" / "viindoo-plugins" / "odoo-ai-agents"
        names = [f"1.{i}.0" for i in range(versions)]
        for name in names:
            script = cache / name / "scripts" / "lib" / "resolve_project_dir.sh"
            script.parent.mkdir(parents=True)
            script.write_text("#!/usr/bin/env bash\n", encoding="utf-8")
        self.plugin_root = cache / names[-1]
        self.version_roots = [cache / n for n in names]
        self.home = base / "home"
        self.state = self.home / ".odoo-ai"
        self.state.mkdir(parents=True)
        self.config = base / "claude"
        self.config.mkdir()
        self.settings = self.config / "settings.json"
        self.settings.write_text("{}", encoding="utf-8")
        paths = []
        for r in range(repos):
            repo = base / "work" / f"addons-{r}"
            (repo / "addons").mkdir(parents=True)
            _sh(repo, "git", "init", "-q", "-b", "17.0")
            _sh(repo, "git", "commit", "-q", "--allow-empty", "-m", "init")
            _sh(repo, "git", "remote", "add", "origin", f"git@example.org:acme/addons-{r}.git")
            for k in range(remotes - 1):
                _sh(repo, "git", "remote", "add", f"peer{k}", f"git@example.org:peer{k}/addons-{r}.git")
            paths.append(str(repo / "addons"))
        self.catalog = self.state / "instances.toml"
        self.catalog.write_text("[[instance]]\nseries = \"17.0\"\naddons_path = %s\n" % json.dumps(paths),
                                encoding="utf-8")
        # Counters: a sitecustomize on PYTHONPATH logs every interpreter start, a `git` first on
        # PATH logs every git process.
        self.counters = base / "counters"
        self.counters.mkdir()
        (self.counters / "sitecustomize.py").write_text(
            "import os\n"
            "_log = os.environ.get('SESSION_COST_PY_LOG')\n"
            "if _log:\n"
            "    with open(_log, 'a') as _fh:\n"
            "        _fh.write('py\\n')\n", encoding="utf-8")
        stub = self.counters / "git"
        stub.write_text('#!/bin/sh\necho git >> "$SESSION_COST_GIT_LOG"\nexec %s "$@"\n' % _GIT,
                        encoding="utf-8")
        stub.chmod(0o755)
        self.py_log = self.counters / "py.log"
        self.git_log = self.counters / "git.log"

    def env(self) -> dict:
        env = dict(os.environ)
        for name in ("CLAUDE_PLUGIN_ROOT", "ODOO_AI_NO_AUTO_PERMS", "ODOO_AI_NO_ETHOS_IMPORT"):
            env.pop(name, None)
        env.update(
            HOME=str(self.home), CLAUDE_SETTINGS=str(self.settings), CLAUDE_CONFIG_DIR=str(self.config),
            CLAUDE_PLUGIN_ROOT=str(self.plugin_root), ODOO_AI_HOME=str(self.state),
            ODOO_AI_INSTANCES=str(self.catalog),
            ODOO_AI_TEMP_DIRS=str(self.base / "no-system-temp-here"),
            PATH=f"{self.counters}{os.pathsep}{env.get('PATH', '')}",
            PYTHONPATH=os.pathsep.join(p for p in (str(self.counters), env.get("PYTHONPATH", "")) if p),
            SESSION_COST_PY_LOG=str(self.py_log), SESSION_COST_GIT_LOG=str(self.git_log))
        return env

    def run(self, hook: str, extra: dict | None = None, timeout: float = 300
            ) -> tuple[subprocess.CompletedProcess, int, int]:
        """Run one hook; return it with the python interpreters and git processes it started."""
        for log in (self.py_log, self.git_log):
            log.write_text("", encoding="utf-8")
        res = subprocess.run(["bash", str(HOOKS / hook)], env={**self.env(), **(extra or {})},
                             stdin=subprocess.DEVNULL, capture_output=True, text=True,
                             timeout=timeout)
        assert res.returncode == 0, res.stderr
        return res, _lines(self.py_log), _lines(self.git_log)

    def approve_auto_mode(self):
        """What the owner's one-time approval of step 34 leaves, then a version-tag drift the hook
        converges by itself."""
        subprocess.run(["bash", str(STEP34), "apply"], env=self.env(), stdin=subprocess.DEVNULL,
                       check=True, capture_output=True, text=True, timeout=300)
        self.settings.write_text(self.settings.read_text(encoding="utf-8").replace(
            TAG, "odoo-ai-agents@0.0.1: "), encoding="utf-8")

    def allow(self) -> list:
        return json.loads(self.settings.read_text(encoding="utf-8"))["permissions"]["allow"]

    def backups(self) -> list:
        return sorted(self.settings.parent.glob(self.settings.name + ".bak.*"))


def _lines(path: Path) -> int:
    return len(path.read_text(encoding="utf-8").splitlines()) if path.exists() else 0


requires_git = pytest.mark.skipif(_GIT is None, reason="needs git")


# ---------------------------------------------------------------------------
# Interpreter and git process counts
# ---------------------------------------------------------------------------
def _state_root_costs(base: Path, versions: int) -> tuple[int, int, Machine]:
    m = Machine(base, versions=versions)
    must_write, py_write, _ = m.run("ensure-state-root-permissions.sh")
    assert must_write.stderr and m.allow(), "the first start writes and says so"
    quiet, py_quiet, _ = m.run("ensure-state-root-permissions.sh")
    assert quiet.stderr == "" and quiet.stdout == "", "a converged start is silent"
    return py_write, py_quiet, m


@requires_git
def test_the_state_root_hook_starts_as_many_interpreters_for_twelve_versions_as_for_two(tmp_path):
    few_write, few_quiet, _ = _state_root_costs(tmp_path / "few", 2)
    many_write, many_quiet, many = _state_root_costs(tmp_path / "many", 12)
    assert not [a for a in many.allow() if "resolve_project_dir" in a], "no Bash rule is written"
    assert (many_write, many_quiet) == (few_write, few_quiet), (
        f"interpreters started: {few_write}/{few_quiet} (write/no write) with 2 versions, "
        f"{many_write}/{many_quiet} with 12 - the cost of a session start must not grow with the "
        "plugin versions in the cache")
    assert many_write <= many_quiet, (
        f"a start that writes started {many_write} interpreters, one with nothing to write "
        f"{many_quiet}: writing must not repeat the work")


@requires_git
def test_the_auto_mode_hook_writes_at_the_cost_of_finding_nothing_to_write(tmp_path):
    m = Machine(tmp_path, repos=3)
    m.approve_auto_mode()
    drifted = m.settings.read_text(encoding="utf-8")
    updated, py_write, git_write = m.run("ensure-auto-mode.sh")
    assert updated.stderr and m.settings.read_text(encoding="utf-8") != drifted
    current, py_quiet, git_quiet = m.run("ensure-auto-mode.sh")
    assert current.stderr == ""
    assert py_write <= py_quiet and git_write <= git_quiet, (
        f"a converging start cost {py_write} interpreters and {git_write} git processes, a "
        f"current one {py_quiet} and {git_quiet}: the facts must be derived once")


@requires_git
def test_the_git_reads_of_the_auto_mode_hook_do_not_grow_with_the_remotes_of_a_repository(tmp_path):
    def cost(base, remotes):
        m = Machine(base, remotes=remotes)
        m.approve_auto_mode()
        m.run("ensure-auto-mode.sh")
        _res, _py, git = m.run("ensure-auto-mode.sh")
        return git

    two, seven = cost(tmp_path / "two", 2), cost(tmp_path / "seven", 7)
    assert seven == two, f"{two} git processes for a repository with two remotes, {seven} with seven"


# ---------------------------------------------------------------------------
# Backups
# ---------------------------------------------------------------------------
@requires_git
def test_a_state_root_start_that_removes_and_adds_backs_up_the_file_as_it_was_once(tmp_path):
    m = Machine(tmp_path, versions=6)
    gone = m.version_roots[0].parent / "0.9.0"
    gone.mkdir()  # a removed version: its directory holds no script
    m.settings.write_text(json.dumps({"permissions": {"allow": [
        *(f"Bash(bash {root}/scripts/lib/resolve_project_dir.sh {arg} *)"
          for root in (gone, *m.version_roots) for arg in ("share", "isolate")),
        "Bash(git status)"]}}), encoding="utf-8")
    before = m.settings.read_bytes()
    m.run("ensure-state-root-permissions.sh")
    assert not any("resolve_project_dir" in a for a in m.allow()), "every Bash rule for the script is removed"
    assert "Bash(git status)" in m.allow()
    assert f"Read(/{m.state}/**)" in m.allow(), "the rules to add are written in the same write"
    backups = m.backups()
    assert len(backups) == 1 and backups[0].read_bytes() == before, (
        "one start writes once, and its backup is the file as it was before the start")


@requires_git
def test_an_auto_mode_start_that_converges_backs_up_the_file_as_it_was_once(tmp_path):
    m = Machine(tmp_path)
    m.approve_auto_mode()
    for old in m.backups():
        old.unlink()
    before = m.settings.read_bytes()
    m.run("ensure-auto-mode.sh")
    backups = m.backups()
    assert len(backups) == 1 and backups[0].read_bytes() == before


def _ours(m: Machine) -> list:
    """Backups of the shape this code writes: `<settings>.bak.<ten digits>`."""
    return [p for p in m.backups() if len(p.name.rsplit(".", 1)[-1]) == 10
            and p.name.rsplit(".", 1)[-1].isdigit()]


def _aged(path: Path, days: float) -> Path:
    when = time.time() - days * 86400
    os.utime(path, (when, when))
    return path


@requires_git
def test_a_starts_backup_survives_beside_other_tools_backups_and_the_users_own(tmp_path):
    """Another tool names its backups `<file>.bak.<YYYYmmddHHMMSS>` and a user may keep
    `<file>.bak.20240101`: their larger numbers never push out the backup a start just made, and
    neither is ever removed, however old."""
    m = Machine(tmp_path)
    theirs = [m.config / f"settings.json.bak.2026010112000{i}" for i in range(6)]
    theirs.append(m.config / "settings.json.bak.20240101")
    for path in theirs:
        path.write_text("theirs", encoding="utf-8")
        _aged(path, 90)
    before = m.settings.read_bytes()
    m.run("ensure-browser-permissions.sh")
    assert m.settings.read_bytes() != before, "premise: the start wrote the settings"
    made = _ours(m)
    assert len(made) == 1 and made[0].read_bytes() == before, "the start's own backup is kept"
    assert all(p.read_text(encoding="utf-8") == "theirs" for p in theirs), (
        "a backup this code did not make is never removed")


@requires_git
def test_this_codes_backups_go_only_when_old_and_beyond_the_newest_few(tmp_path):
    """A copy's age is when it was made, the later of the time in its name and its file time:
    recent copies with small numbers stay even beyond the newest few, old copies with a name
    time in the future (no time it was made) go once beyond them, and old copies among the
    newest few stay."""
    kept = config_merge.BACKUPS_KEPT
    m = Machine(tmp_path)
    recent = [m.config / f"settings.json.bak.{1500000000 + i}" for i in range(kept + 2)]
    for hours, path in enumerate(recent, start=1):
        path.write_text("recent", encoding="utf-8")
        _aged(path, hours / 24)
    old = [m.config / f"settings.json.bak.{1900000000 + i}" for i in range(3)]
    for path in old:
        path.write_text("old", encoding="utf-8")
        _aged(path, config_merge.BACKUP_MAX_AGE_DAYS + 10)
    m.run("ensure-browser-permissions.sh")
    assert all(p.exists() for p in recent), "a backup younger than the age limit stays"
    assert not any(p.exists() for p in old), "an old backup beyond the newest few goes"

    few = Machine(tmp_path / "few")
    old_few = [few.config / f"settings.json.bak.{1600000000 + i}" for i in range(kept - 2)]
    for path in old_few:
        path.write_text("old", encoding="utf-8")
        _aged(path, config_merge.BACKUP_MAX_AGE_DAYS + 10)
    few.run("ensure-browser-permissions.sh")
    assert all(p.exists() for p in old_few), "an old backup among the newest few stays"


@requires_git
def test_a_backup_name_that_already_exists_is_never_overwritten(tmp_path):
    """Two writes in the same second share a backup name: the copy already there holds the
    older state and is kept."""
    m = Machine(tmp_path)
    taken = m.config / "settings.json.bak.1700000000"
    taken.write_text("the older state", encoding="utf-8")
    before = m.settings.read_bytes()
    m.run("ensure-state-root-permissions.sh", extra={"TEST_BACKUP_TS": "1700000000"})
    assert m.settings.read_bytes() != before, "premise: the start wrote the settings"
    assert taken.read_text(encoding="utf-8") == "the older state"


@requires_git
def test_an_allow_entry_that_is_not_a_string_never_stops_the_rules_from_being_written(tmp_path):
    m = Machine(tmp_path)
    m.settings.write_text(json.dumps({"permissions": {"allow": [42, {"tool": "x"}, "Bash(git status)"]}}),
                          encoding="utf-8")
    m.run("ensure-state-root-permissions.sh")
    allow = m.allow()
    assert 42 in allow and {"tool": "x"} in allow and "Bash(git status)" in allow
    assert f"Read(/{m.state}/**)" in allow, (
        "the plugin's rules are written beside an entry that is not a string")
    again, _py, _git = m.run("ensure-state-root-permissions.sh")
    assert again.stderr == "" and again.stdout == ""


@requires_git
@pytest.mark.skipif(fcntl is None, reason="needs flock")
def test_a_start_with_nothing_to_write_never_waits_for_the_settings_lock(tmp_path):
    """A writer holding the settings lock (another session start, a stuck process) must not cost
    a converged start its time limit: only a write takes the lock."""
    limits = _timeouts()
    m = Machine(tmp_path)
    m.approve_auto_mode()
    for hook in SETTINGS_HOOKS:
        m.run(hook)
    fd = os.open(str(m.config), os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        for hook in SETTINGS_HOOKS:
            try:
                res, _py, _git = m.run(hook, timeout=limits[hook])
            except subprocess.TimeoutExpired:
                pytest.fail(f"{hook} waited for the settings lock with nothing to write")
            assert res.stderr == "" and res.stdout == "", f"{hook}: {res.stderr}"
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


# ---------------------------------------------------------------------------
# Elapsed time (SERIAL_TESTS)
# ---------------------------------------------------------------------------
def _run_together(m: Machine) -> dict:
    """Start the settings hooks at once, as the harness does; {hook: seconds it took}."""
    started, procs = {}, {}
    for hook in SETTINGS_HOOKS:
        started[hook] = time.monotonic()
        procs[hook] = subprocess.Popen(["bash", str(HOOKS / hook)], env=m.env(),
                                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, text=True)
    took = {}
    for hook, proc in procs.items():
        proc.communicate(timeout=300)
        took[hook] = time.monotonic() - started[hook]
        assert proc.returncode == 0, hook
    return took


@requires_git
def test_every_settings_hook_finishes_well_inside_its_limit_with_many_cached_versions(tmp_path):
    """Twelve cached versions and four repositories, the three hooks started together: a start
    that must write everything and a start with nothing to write each take less than half of
    each hook's limit, and the second start finds everything converged."""
    limits = _timeouts()
    m = Machine(tmp_path, versions=12, repos=4, remotes=3)
    m.approve_auto_mode()
    must_write = _run_together(m)
    nothing = _run_together(m)
    for hook in SETTINGS_HOOKS:
        assert must_write[hook] < limits[hook] / 2, (
            f"{hook} took {must_write[hook]:.1f}s of its {limits[hook]}s limit when it had to write")
        assert nothing[hook] < limits[hook] / 2, (
            f"{hook} took {nothing[hook]:.1f}s of its {limits[hook]}s limit with nothing to write")
    for hook in SETTINGS_HOOKS:
        res, _py, _git = m.run(hook)
        assert res.stderr == "" and res.stdout == "", f"{hook} left something unconverged: {res.stderr}"
