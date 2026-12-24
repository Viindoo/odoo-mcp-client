"""`scripts/ci_pin_decision.py` publishes a green master commit only when it is ahead of the commit
the marketplace pins now and plugin content differs between the two."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "ci_pin_decision.py"
PIN, LEAVE, UNREADABLE = 0, 1, 2

PLUGIN_FILE = "plugins/git-toolkit/snippets/commit.md"
CI_FILE = ".github/workflows/validate.yml"


def _decide(*pages):
    text = "\n".join(json.dumps(p) for p in pages)
    return subprocess.run([sys.executable, str(SCRIPT)], input=text, capture_output=True, text=True)


def _cmp(status, *files):
    return {"status": status, "files": list(files)}


def test_a_commit_ahead_of_the_pin_with_plugin_content_changed_is_pinned():
    assert _decide(_cmp("ahead", CI_FILE, PLUGIN_FILE)).returncode == PIN


def test_plugin_content_changed_by_an_earlier_commit_of_the_push_counts_when_the_head_commit_changed_none():
    # The compare spans the whole range pinned...head: the plugin file is not in the head commit.
    assert _decide(_cmp("ahead", PLUGIN_FILE, CI_FILE, "CHANGELOG.md")).returncode == PIN


def test_each_of_the_three_plugin_directories_counts():
    for name in ("odoo-ai-agents", "odoo-semantic-mcp", "git-toolkit"):
        assert _decide(_cmp("ahead", f"plugins/{name}/x.md")).returncode == PIN


def test_a_commit_ahead_of_the_pin_with_no_plugin_content_changed_is_not_pinned():
    proc = _decide(_cmp("ahead", CI_FILE, "README.md", "plugins/other/x.md", "tests/test_x.py"))
    assert proc.returncode == LEAVE and "no plugin content" in proc.stdout


def test_the_commit_the_marketplace_already_pins_is_not_pinned_again():
    proc = _decide(_cmp("identical", PLUGIN_FILE))
    assert proc.returncode == LEAVE and "already pins" in proc.stdout


def test_a_commit_behind_the_pin_is_never_pinned_so_the_pin_does_not_move_backwards():
    proc = _decide(_cmp("behind", PLUGIN_FILE))
    assert proc.returncode == LEAVE and "backwards" in proc.stdout


def test_a_commit_that_does_not_descend_from_the_pin_is_not_pinned():
    assert _decide(_cmp("diverged", PLUGIN_FILE)).returncode == LEAVE


def test_files_listed_on_several_pages_are_all_read():
    assert _decide(_cmp("ahead", CI_FILE), {"status": "ahead", "files": [PLUGIN_FILE]}).returncode == PIN


def test_a_full_file_list_without_a_plugin_file_is_pinned_since_it_may_hide_one():
    assert _decide(_cmp("ahead", *[f"docs/{i}.md" for i in range(300)])).returncode == PIN


def test_an_unreadable_comparison_is_neither_pin_nor_leave():
    for text in ("", "not json", '{"files": []}'):
        proc = subprocess.run([sys.executable, str(SCRIPT)], input=text, capture_output=True, text=True)
        assert proc.returncode == UNREADABLE, text


def test_the_pin_workflow_asks_the_decision_script_before_it_changes_the_marketplace():
    text = (ROOT / ".github" / "workflows" / "pin-sha.yml").read_text()
    assert "scripts/ci_pin_decision.py" in text
    assert text.index("ci_pin_decision.py <") < text.index("Update marketplace.json")
