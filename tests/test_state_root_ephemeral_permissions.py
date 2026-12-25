"""Behaviour tests: the SessionStart permission hook and throwaway state roots.

A session run with a throwaway ODOO_AI_HOME (a test or scratch run) used to append a
`Read(//<root>/**)` + `Edit(//<root>/projects/**)` pair to the user's settings file, for a
root that later vanished; the pairs piled up for good. The contract protected here:

  - an ephemeral root (under a system temp dir, or under the default root's scratch dir)
    is never granted rules;
  - the plugin's own earlier rule pairs for a root that is gone - or that lies under a
    system temp dir even while it exists - are removed, with a backup;
  - a user's own rules, the real default root's rules and the session's own (possibly
    not-yet-created) root are never removed;
  - ODOO_AI_NO_AUTO_PERMS=1 turns both the writing and the pruning off.

Every test drives the real hook against a throwaway HOME and settings file. The system temp
dirs are replaced through ODOO_AI_TEMP_DIRS (a test seam) so the outcome never depends on
where the runner's own temp directory happens to be.
"""
import json
import os
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "odoo-ai-agents"
HOOK = PLUGIN / "hooks" / "ensure-state-root-permissions.sh"
HELPER = PLUGIN / "scripts" / "lib" / "state_root_permissions.py"


def pair(root):
    """The two rules the plugin writes for a state root."""
    return [f"Read(/{root}/**)", f"Edit(/{root}/projects/**)"]


class World:
    def __init__(self, base):
        self.home = base / "home"
        self.systemp = base / "systemp"  # stands in for the system temp dir
        self.settings = self.home / ".claude" / "settings.json"
        self.home.mkdir()
        self.systemp.mkdir()
        self.settings.parent.mkdir()
        self.seed([])

    def seed(self, allow):
        self.settings.write_text(json.dumps({"permissions": {"allow": allow}}), encoding="utf-8")

    def allow(self):
        data = json.loads(self.settings.read_text(encoding="utf-8"))
        return data["permissions"]["allow"]

    def run(self, odoo_ai_home=None, **env_extra):
        env = dict(os.environ)
        env.pop("CLAUDE_PLUGIN_ROOT", None)
        env.pop("ODOO_AI_HOME", None)
        env.pop("ODOO_AI_NO_AUTO_PERMS", None)
        env["HOME"] = str(self.home)
        env["CLAUDE_SETTINGS"] = str(self.settings)
        env["ODOO_AI_TEMP_DIRS"] = str(self.systemp)
        if odoo_ai_home is not None:
            env["ODOO_AI_HOME"] = str(odoo_ai_home)
        env.update(env_extra)
        r = subprocess.run(["bash", str(HOOK)], env=env, stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, r.stderr
        return r

    def lay_bash_rules(self):
        """One ephemeral session: lays the plugin's two Bash rules, no state-root rule."""
        self.run(self.systemp / "warm-up")
        assert state_rules(self.allow()) == []

    def backups(self):
        return list(self.settings.parent.glob("settings.json.bak.*"))


@pytest.fixture()
def world(tmp_path):
    return World(tmp_path)


def state_rules(allow):
    return [a for a in allow if a.startswith(("Read(//", "Edit(//"))]


# One machine, one settings file, a chain of sessions: each step's outcome is recorded and the
# tests below read it (the hook is a bash + python startup per call, so replaying the same
# machine state for every assertion would cost one launch per assertion).
@pytest.fixture(scope="module")
def sessions(tmp_path_factory):
    w = World(tmp_path_factory.mktemp("sessions"))
    real = w.home / ".odoo-ai"
    rec = SimpleNamespace(world=w, real=real)

    # Ephemeral roots: a throwaway root under a system temp dir, twice, then a scratch dir of
    # the default root. Nothing is granted and the second session has nothing to announce.
    w.run(w.systemp / "run1" / ".odoo-ai")
    rec.after_temp_run = state_rules(w.allow())
    rec.second_temp_run = w.run(w.systemp / "run2" / ".odoo-ai")
    w.run(w.home / ".odoo-ai" / "scratch" / "live-run")
    rec.after_scratch_run = state_rules(w.allow())

    # The real default root (ODOO_AI_HOME unset) over a settings file holding: the plugin's pair
    # for a root that is gone, its pair for a root under a system temp dir that still exists,
    # and user rules of look-alike shapes.
    gone = w.home / "old-state-root"  # never created
    leftover = w.systemp / "kept-on-disk"
    leftover.mkdir()
    lone = w.home / "vanished"
    rec.user_rules = [
        "Bash(git status)",
        f"Read(/{lone}/**)",  # no Edit(.../projects/**) beside it: not the plugin's pair
        f"Edit(/{lone}/notes/**)",  # a different shape
        f"Read(/{w.systemp}/user-data/**)",  # a user rule on a temp path
        f"Edit(/{w.systemp}/user-data/**)",
    ]
    rec.gone, rec.leftover = gone, leftover
    w.seed(pair(gone) + pair(leftover) + rec.user_rules)
    w.run()
    rec.after_default_run = w.allow()
    rec.backups_after_default_run = len(w.backups())

    # A session on a scratch dir of the real root, once the real root exists: its rules stay.
    real.mkdir()
    w.run(real / "scratch" / "live-run")
    rec.after_scratch_session = w.allow()

    # A run that only prunes (the real root exists, a second vanished pair is seeded) announces
    # nothing, and a further run changes nothing.
    w.seed(w.allow() + pair(w.home / "vanished-too"))
    rec.prune_run = w.run()
    rec.after_prune_run = w.allow()
    first = w.settings.read_text(encoding="utf-8")
    w.run()
    rec.second_prune_run_changed_nothing = w.settings.read_text(encoding="utf-8") == first
    return rec


def test_ephemeral_root_under_system_temp_gets_no_rules(sessions):
    assert sessions.after_temp_run == []
    assert sessions.second_temp_run.stdout == "", "an ephemeral root must not trigger the new-session notice"


def test_scratch_dir_of_default_root_gets_no_rules(sessions):
    assert sessions.after_scratch_run == []


def test_real_default_root_gets_its_rules(sessions):
    allow = sessions.after_default_run
    assert all(rule in allow for rule in pair(sessions.world.home / ".odoo-ai"))


def test_real_root_rules_survive_a_scratch_session(sessions):
    assert all(rule in sessions.after_scratch_session for rule in pair(sessions.real))


def test_vanished_plugin_rules_are_pruned(sessions):
    assert not any(str(sessions.gone) in a for a in sessions.after_default_run)
    assert sessions.backups_after_default_run, "pruning must back the settings file up first"


def test_existing_root_under_system_temp_is_pruned_too(sessions):
    assert not any(str(sessions.leftover) in a for a in sessions.after_default_run)


def test_user_written_rules_are_never_touched(sessions):
    assert all(rule in sessions.after_default_run for rule in sessions.user_rules)


def test_pruning_alone_is_silent_and_a_second_run_changes_nothing(sessions):
    r = sessions.prune_run
    assert r.stdout == "" and r.stderr == "", "a prune-only run has nothing to announce"
    assert not any("vanished-too" in a for a in sessions.after_prune_run)
    assert all(rule in sessions.after_prune_run for rule in pair(sessions.real))
    assert sessions.second_prune_run_changed_nothing


def test_session_root_that_does_not_exist_yet_is_not_pruned(world):
    fresh = world.home / "brand-new-state-root"  # real root, directory not created yet
    world.run(fresh)
    settled = world.settings.read_text(encoding="utf-8")
    backups = len(world.backups())
    again = world.run(fresh)
    assert state_rules(world.allow()) == pair(fresh)
    # No prune-then-re-add churn: the second session rewrites nothing and says nothing.
    assert world.settings.read_text(encoding="utf-8") == settled
    assert len(world.backups()) == backups and again.stdout == ""


_PLUGIN_NAME = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["name"]
GIVE_BACK = [f"mcp__plugin_{_PLUGIN_NAME}_odoo-local__lease_acquire",
             f"mcp__plugin_{_PLUGIN_NAME}_odoo-local__lease_release",
             f"mcp__plugin_{_PLUGIN_NAME}_odoo-local__lease_park",
             f"mcp__plugin_{_PLUGIN_NAME}_odoo-local__instance_build",
             f"mcp__plugin_{_PLUGIN_NAME}_odoo-media__speech_synthesize"]


def test_ephemeral_root_still_gets_the_local_tool_rules(world):
    """The local-server tool rules do not depend on the state root: an ephemeral root gets them (and
    still no Read/Edit rule), and they survive the pruning of a vanished root's pair."""
    world.seed(pair(world.home / "vanished"))
    world.run(world.systemp / "run" / ".odoo-ai")
    allow = world.allow()
    assert all(rule in allow for rule in GIVE_BACK)
    assert state_rules(allow) == []
    world.run(world.systemp / "run" / ".odoo-ai")
    assert all(rule in world.allow() for rule in GIVE_BACK), "a later prune must keep them"


def test_ephemeral_root_with_local_tool_rules_present_has_nothing_to_announce(world):
    world.run(world.systemp / "run1" / ".odoo-ai")
    again = world.run(world.systemp / "run2" / ".odoo-ai")
    assert again.stdout == ""


def test_opt_out_writes_no_local_tool_rule(world):
    world.run(world.systemp / "run" / ".odoo-ai", ODOO_AI_NO_AUTO_PERMS="1")
    assert not any(rule in world.allow() for rule in GIVE_BACK)


def test_opt_out_neither_writes_nor_prunes(world):
    stale = pair(world.home / "vanished")
    world.seed(stale)
    before = world.settings.read_text(encoding="utf-8")
    r = world.run(ODOO_AI_NO_AUTO_PERMS="1")
    assert world.settings.read_text(encoding="utf-8") == before
    assert r.stdout == "" and not world.backups()


@pytest.mark.parametrize("root", ["/tmp/odoo-ai-never-created", "/var/tmp/odoo-ai-never-created"])
def test_builtin_system_temp_dirs_are_ephemeral(root):
    env = {k: v for k, v in os.environ.items() if k != "ODOO_AI_TEMP_DIRS"}
    r = subprocess.run(["python3", str(HELPER), "ephemeral", root], env=env,
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0


def test_a_home_directory_root_is_not_ephemeral(tmp_path):
    env = dict(os.environ)
    env["ODOO_AI_TEMP_DIRS"] = str(tmp_path / "elsewhere")  # the runner's own tmp_path is not temp here
    env["HOME"] = str(tmp_path)
    r = subprocess.run(["python3", str(HELPER), "ephemeral", str(tmp_path / ".odoo-ai")],
                       env=env, capture_output=True, text=True, timeout=30)
    assert r.returncode == 1
