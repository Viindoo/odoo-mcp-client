"""One rule for every write the plugin makes to a user's settings or configuration file.

The rule, as behaviour:
  - the write keeps one backup of the file as it was, named `<file>.bak.<ten digits>` (the shape
    the plugin's pruning recognises), also when several writes land in the same second;
  - the write is atomic: a write that cannot be published leaves the file as it was and no
    temporary file behind;
  - a symlinked file stays a symlink and its target receives the change;
  - writers that run at the same time do not lose each other's change: a writer waits for the
    lock another writer of the file holds.

Each writer below is a command a setup step or a hook runs against a file of the user's:
  skill-listing      scripts/lib/skill_listing.py set          (Claude settings file)
  toml-ensure-table  scripts/lib/config_merge.py               (a TOML configuration file)
  toml-append-array-item  scripts/lib/config_merge.py          (instances.toml, setup step 40)
  toml-upsert-instance-keys  scripts/lib/config_merge.py       (instances.toml, setup steps 40/45/46)
  instances-reset    scripts/setup-steps/47-instance-reset.sh  (instances.toml)

Every run uses a temporary directory; no real Claude file or state root is read or written.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "odoo-ai-agents"
LIB = PLUGIN / "scripts" / "lib"
STEP47 = PLUGIN / "scripts" / "setup-steps" / "47-instance-reset.sh"
sys.path.insert(0, str(LIB))
import config_merge  # noqa: E402

BACKUP_SHAPE = re.compile(r"\.bak\.[0-9]{10}$")
PINNED_SECOND = "1700000000"

requires_bash = pytest.mark.skipif(shutil.which("bash") is None, reason="bash not available")


class Writer:
    """One command that writes a user's file. `start` launches write number n (distinct
    content per n) against `path`; `seed` is the file's content before the first write."""

    def __init__(self, name, seed, command, stdin=None, changed=None, accumulates=True,
                 needs_bash=False):
        self.name = name
        self.seed = seed
        self._command = command
        self._stdin = stdin
        self._changed = changed
        self.accumulates = accumulates
        self.needs_bash = needs_bash

    def start(self, path, n, env):
        env = {**os.environ, **env, "HOME": str(path.parent)}
        env.pop("ODOO_AI_HOME", None)
        env["ODOO_AI_INSTANCES"] = str(path)
        stdin = self._stdin(n) if self._stdin else None
        proc = subprocess.Popen(self._command(path, n), stdin=subprocess.PIPE if stdin else
                                subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, env=env)
        if stdin:
            proc.stdin.write(stdin)
            proc.stdin.close()
            proc.stdin = None
        return proc

    def run(self, path, n=0, env=None):
        proc = self.start(path, n, env or {})
        out, err = proc.communicate(timeout=60)
        return subprocess.CompletedProcess(proc.args, proc.returncode, out, err)

    def changed(self, text, n):
        return self._changed(text, n)


def _fraction(n):
    return round(0.02 + 0.01 * n, 3)


_INSTANCE = '[[instance]]\nseries = "17.0"\nhttp_port = "8069"\n'
_RESET_SEED = (  # one instance whose addons_path exists (kept), one whose does not (dropped)
    "[[instance]]\nseries = \"17.0\"\naddons_path = [\"{live}\"]\n"
    "\n[[instance]]\nseries = \"16.0\"\naddons_path = [\"{dead}\"]\n")

WRITERS = [
    Writer("skill-listing", '{"model": "opus"}\n',
           lambda p, n: [sys.executable, str(LIB / "skill_listing.py"), "set", str(p),
                         str(_fraction(n))],
           changed=lambda t, n: json.loads(t).get("skillListingBudgetFraction") == _fraction(n),
           accumulates=False),
    Writer("toml-ensure-table", "# my catalog\n",
           lambda p, n: [sys.executable, str(LIB / "config_merge.py"), "toml-ensure-table",
                         str(p), f"[t{n}]"],
           stdin=lambda n: f'k = "v{n}"\n',
           changed=lambda t, n: f'[t{n}]\nk = "v{n}"\n' in t),
    Writer("toml-append-array-item", "# my catalog\n",
           lambda p, n: [sys.executable, str(LIB / "config_merge.py"), "toml-append-array-item",
                         str(p), "instance", "series", f"1{n}.0"],
           stdin=lambda n: f'series = "1{n}.0"\n',
           changed=lambda t, n: f'series = "1{n}.0"' in t),
    Writer("toml-upsert-instance-keys", _INSTANCE,
           lambda p, n: [sys.executable, str(LIB / "config_merge.py"), "toml-upsert-instance-keys",
                         str(p), "17.0", "", f"extra{n}=v{n}"],
           changed=lambda t, n: f'extra{n} = "v{n}"' in t),
    Writer("instances-reset", None,  # the seed needs directories: see _seed_of
           lambda p, n: ["bash", str(STEP47), "apply"],
           changed=lambda t, n: "16.0" not in t, accumulates=False, needs_bash=True),
]


def _param(writer):
    marks = [requires_bash] if writer.needs_bash else []
    return pytest.param(writer, id=writer.name, marks=marks)


ALL = [_param(w) for w in WRITERS]
ACCUMULATING = [_param(w) for w in WRITERS if w.accumulates]


def _seed_of(writer, directory):
    if writer.name == "instances-reset":
        live = directory / "live-addons"
        live.mkdir(exist_ok=True)
        return _RESET_SEED.format(live=live, dead=directory / "no-such-addons")
    return writer.seed


@pytest.fixture()
def home(tmp_path):
    directory = tmp_path / "home"
    directory.mkdir()
    return directory


def _copies(path):
    return sorted(path.parent.glob(path.name + ".bak.*"))


def _leftovers(directory):
    return sorted(p.name for p in directory.iterdir() if ".tmp" in p.name)


def _ok(proc):
    assert proc.returncode == 0, f"stdout={proc.stdout}\nstderr={proc.stderr}"


# ---------------------------------------------------------------------------
# One backup of the file as it was, in the shape the pruning recognises
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("writer", ALL)
def test_a_write_keeps_one_backup_of_the_file_as_it_was(writer, home):
    path = home / "settings"
    seed = _seed_of(writer, home)
    path.write_text(seed, encoding="utf-8")
    _ok(writer.run(path))
    copies = _copies(path)
    assert len(copies) == 1, [c.name for c in copies]
    assert BACKUP_SHAPE.search(copies[0].name), copies[0].name
    assert copies[0].read_text(encoding="utf-8") == seed
    assert path.read_text(encoding="utf-8") != seed


@pytest.mark.parametrize("writer", ALL)
def test_writes_in_one_second_each_keep_the_state_before_their_write(writer, home):
    path = home / "settings"
    path.write_text(_seed_of(writer, home), encoding="utf-8")
    before = []
    for n in range(3):
        before.append(path.read_text(encoding="utf-8"))
        _ok(writer.run(path, n, {"TEST_BACKUP_TS": PINNED_SECOND}))
    copies = _copies(path)
    assert sorted(c.read_text(encoding="utf-8") for c in copies) == sorted(before), \
        [c.name for c in copies]
    assert all(BACKUP_SHAPE.search(c.name) for c in copies)


# ---------------------------------------------------------------------------
# A write that cannot be published changes nothing
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("writer", ALL)
def test_a_write_that_cannot_be_published_leaves_the_file_as_it_was(writer, home, tmp_path):
    inject = tmp_path / "inject"
    inject.mkdir()
    (inject / "sitecustomize.py").write_text(
        "import os\n"
        "def _refuse(*args, **kwargs):\n"
        "    raise OSError('the rename is refused')\n"
        "os.replace = _refuse\n", encoding="utf-8")
    path = home / "settings"
    seed = _seed_of(writer, home)
    path.write_text(seed, encoding="utf-8")
    proc = writer.run(path, 0, {"PYTHONPATH": str(inject)})
    assert proc.returncode != 0, "the refused rename must be reported, not swallowed"
    assert path.read_text(encoding="utf-8") == seed
    assert _leftovers(home) == []


# ---------------------------------------------------------------------------
# A symlinked file stays a symlink and its target receives the change
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("writer", ALL)
def test_a_symlinked_file_stays_a_link_and_its_target_receives_the_change(writer, home):
    dotfiles = home / "dotfiles"
    dotfiles.mkdir()
    target = dotfiles / "real"
    link = home / "link"
    seed = _seed_of(writer, home)
    target.write_text(seed, encoding="utf-8")
    link.symlink_to(target)
    _ok(writer.run(link))
    assert link.is_symlink() and Path(os.readlink(link)) == target
    assert target.read_text(encoding="utf-8") != seed
    assert link.read_text(encoding="utf-8") == target.read_text(encoding="utf-8")
    assert _leftovers(dotfiles) == [] and _leftovers(home) == []


# ---------------------------------------------------------------------------
# Writers that run at the same time lose no change
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("writer", ALL)
def test_a_write_waits_for_the_lock_another_writer_of_the_file_holds(writer, home):
    path = home / "settings"
    seed = _seed_of(writer, home)
    path.write_text(seed, encoding="utf-8")
    with config_merge.locked_target(str(path)):
        proc = writer.start(path, 0, {})
        time.sleep(1.5)
        assert proc.poll() is None, "the write went ahead while another writer held the lock"
        assert path.read_text(encoding="utf-8") == seed
    out, err = proc.communicate(timeout=60)
    assert proc.returncode == 0, err
    assert path.read_text(encoding="utf-8") != seed


@pytest.mark.parametrize("writer", ACCUMULATING)
def test_writers_started_together_all_keep_their_change(writer, home):
    path = home / "settings"
    path.write_text(_seed_of(writer, home), encoding="utf-8")
    procs = [writer.start(path, n, {}) for n in range(10)]
    outs = [p.communicate(timeout=120) for p in procs]
    assert [p.returncode for p in procs] == [0] * 10, outs
    text = path.read_text(encoding="utf-8")
    assert [n for n in range(10) if not writer.changed(text, n)] == [], text


def test_skill_listing_and_allow_rule_writers_started_together_lose_neither(home):
    path = home / "settings.json"
    path.write_text('{"permissions": {"allow": []}}\n', encoding="utf-8")
    skill = [sys.executable, str(LIB / "skill_listing.py"), "set", str(path)]
    merge = [sys.executable, str(LIB / "config_merge.py"), "json-ensure-allow", str(path)]
    commands = [skill + [str(_fraction(n))] for n in range(6)]
    commands += [merge + [f"Bash(tool-{n}:*)"] for n in range(6)]
    procs = [subprocess.Popen(c, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
             for c in commands]
    errors = [p.communicate(timeout=120)[1] for p in procs]
    assert [p.returncode for p in procs] == [0] * len(commands), errors
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["skillListingBudgetFraction"] in [_fraction(n) for n in range(6)]
    assert set(data["permissions"]["allow"]) == {f"Bash(tool-{n}:*)" for n in range(6)}


# ---------------------------------------------------------------------------
# What the writers do otherwise stays as it was
# ---------------------------------------------------------------------------
def test_skill_listing_write_to_a_missing_file_creates_it_without_a_backup(home):
    path = home / "new" / "settings.json"
    _ok(WRITERS[0].run(path, 1))
    assert json.loads(path.read_text(encoding="utf-8")) == {
        "skillListingBudgetFraction": _fraction(1)}
    assert _copies(path) == []


def test_skill_listing_write_keeps_every_other_key_and_the_file_mode(home):
    path = home / "settings.json"
    path.write_text(json.dumps({"model": "opus", "env": {"A": "1"}}), encoding="utf-8")
    path.chmod(0o640)
    _ok(WRITERS[0].run(path, 1))
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data == {"model": "opus", "env": {"A": "1"}, "skillListingBudgetFraction": _fraction(1)}
    assert path.stat().st_mode & 0o777 == 0o640


def test_an_instance_key_record_that_changes_nothing_touches_nothing(home):
    path = home / "instances.toml"
    path.write_text(_INSTANCE, encoding="utf-8")
    _ok(WRITERS[3].run(path, 0))
    stamp = path.stat().st_mtime_ns
    time.sleep(0.05)
    _ok(WRITERS[3].run(path, 0))
    assert path.stat().st_mtime_ns == stamp
    assert len(_copies(path)) == 1


def test_a_table_added_to_a_missing_file_creates_it_without_a_backup(home):
    path = home / "sub" / "catalog.toml"
    _ok(WRITERS[1].run(path, 0))
    assert path.read_text(encoding="utf-8") == '\n[t0]\nk = "v0"\n'
    assert _copies(path) == []
