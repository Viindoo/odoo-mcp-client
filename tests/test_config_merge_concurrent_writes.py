"""Concurrent writers must leave a Claude settings file valid and complete.

Several SessionStart hooks of odoo-ai-agents add permission rules to the same
settings file, and Claude Code runs them at the same time. On a host whose
settings file lacks those rules (every fresh cloud session) each hook writes.
The contract under test: whatever runs concurrently, the file stays valid JSON,
keeps the keys it already had, and ends up holding every rule each writer added.

The writers here are the ones those hooks use (config_merge.py json-ensure-allow),
on a throwaway settings file under tmp_path.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "odoo-ai-agents"
CONFIG_MERGE = PLUGIN / "scripts" / "lib" / "config_merge.py"

WRITERS = 24


def _seed(path):
    path.write_text(json.dumps({
        "attribution": {"commit": "", "pr": ""},
        "permissions": {"allow": ["Bash(git status:*)"], "deny": ["Read(./.env)"]},
    }, indent=2) + "\n", encoding="utf-8")


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_parallel_allow_rule_writers_keep_every_rule_and_valid_json(tmp_path):
    settings = tmp_path / "settings.json"
    _seed(settings)
    rules = [f"Bash(tool-{i}:*)" for i in range(WRITERS)]
    procs = [
        subprocess.Popen(
            [sys.executable, str(CONFIG_MERGE), "json-ensure-allow", str(settings), rule],
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
        )
        for rule in rules
    ]
    errors = [p.communicate(timeout=60)[1] for p in procs]
    codes = [p.returncode for p in procs]

    assert codes == [0] * WRITERS, errors
    data = _load(settings)
    allow = data["permissions"]["allow"]
    assert set(rules) <= set(allow), sorted(set(rules) - set(allow))
    assert "Bash(git status:*)" in allow
    assert data["permissions"]["deny"] == ["Read(./.env)"]
    assert data["attribution"] == {"commit": "", "pr": ""}



def test_parallel_pruning_and_adding_writers_lose_no_change(tmp_path):
    """The hooks also prune their own entries and move "$defaults" first in the same file, while
    other hooks add rules: no writer may undo another's change."""
    settings = tmp_path / "settings.json"
    count = WRITERS // 2
    for _ in range(5):
        _seed(settings)
        data = _load(settings)
        data["permissions"]["allow"] += [f"old-{i}: entry" for i in range(count)]
        data["autoMode"] = {"allow": ["mine", "$defaults"]}
        settings.write_text(json.dumps(data), encoding="utf-8")
        commands = [["json-ensure-first", str(settings), "autoMode.allow", "$defaults"]]
        for i in range(count):
            commands += [["json-ensure-allow", str(settings), f"Bash(tool-{i}:*)"],
                         ["json-prune-tagged", str(settings), "permissions.allow", f"old-{i}: "]]
        procs = [subprocess.Popen([sys.executable, str(CONFIG_MERGE), *c], stdout=subprocess.DEVNULL,
                                  stderr=subprocess.PIPE, text=True) for c in commands]
        errors = [p.communicate(timeout=60)[1] for p in procs]

        assert [p.returncode for p in procs] == [0] * len(commands), errors
        data = _load(settings)
        allow = data["permissions"]["allow"]
        assert sorted(allow) == sorted(["Bash(git status:*)"] + [f"Bash(tool-{i}:*)" for i in range(count)])
        assert data["autoMode"]["allow"] == ["$defaults", "mine"]
