"""An unattended session is stated at session start.

Business rule: when the harness says no human is present (hooks/teammate-wait.sh `_tw_unattended`:
CLAUDE_CODE_SESSION_ATTENDED=0, or that variable unset with CLAUDE_CODE_ENTRYPOINT=sdk-cli), the
SessionStart context of hooks/check-setup-deps.sh carries one sentence saying so and where the
gates are described, so an agent that would otherwise ask a question knows nobody can answer.
An attended session gets no such sentence. The tests run the real script with the signals as the
harness sets them and read the context it prints.
"""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parent.parent / "plugins" / "odoo-ai-agents"
HOOK = PLUGIN / "hooks" / "check-setup-deps.sh"
SENTENCE = ("This session runs unattended: no human can answer a question. "
            f"Gates follow {PLUGIN}/snippets/planning-gate-contract.md section Unattended runs.")

pytestmark = pytest.mark.skipif(shutil.which("jq") is None, reason="the context is emitted as JSON by jq")


def _context(tmp_path, source="startup", **signals):
    env = {k: v for k, v in os.environ.items()
           if k not in ("CLAUDE_CONFIG_DIR", "CLAUDE_PROJECT_DIR", "CLAUDE_CODE_SESSION_ATTENDED",
                        "CLAUDE_CODE_ENTRYPOINT")}
    env.update({"HOME": str(tmp_path / "home"), "CLAUDE_CONFIG_DIR": str(tmp_path / "cfg"),
                "CLAUDE_MANAGED_SETTINGS_DIR": str(tmp_path / "managed"),
                "CLAUDE_PROJECT_DIR": str(tmp_path)})
    env.update(signals)
    res = subprocess.run(["bash", str(HOOK)], input=json.dumps({"source": source}), env=env,
                         capture_output=True, text=True, timeout=60)
    assert res.returncode == 0, res.stderr
    out = res.stdout.strip()
    return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out else ""


@pytest.mark.parametrize("signals", [
    {"CLAUDE_CODE_SESSION_ATTENDED": "0"},
    {"CLAUDE_CODE_SESSION_ATTENDED": "0", "CLAUDE_CODE_ENTRYPOINT": "cli"},
    {"CLAUDE_CODE_ENTRYPOINT": "sdk-cli"},
], ids=["attended-0", "attended-0-interactive-entrypoint", "sdk-cli-without-the-variable"])
def test_an_unattended_session_is_told_so_in_one_sentence(tmp_path, signals):
    ctx = _context(tmp_path, **signals)
    assert ctx.count("This session runs unattended") == 1
    assert ctx.splitlines()[-1] == SENTENCE
    assert len(ctx) < 9000


@pytest.mark.parametrize("signals", [
    {},
    {"CLAUDE_CODE_SESSION_ATTENDED": "1"},
    {"CLAUDE_CODE_SESSION_ATTENDED": "1", "CLAUDE_CODE_ENTRYPOINT": "sdk-cli"},
    {"CLAUDE_CODE_ENTRYPOINT": "cli"},
], ids=["no-signal", "attended-1", "attended-1-over-sdk-cli", "interactive-entrypoint"])
def test_an_attended_session_gets_nothing_added(tmp_path, signals):
    ctx = _context(tmp_path, **signals)
    assert "unattended" not in ctx and "Unattended runs" not in ctx


@pytest.mark.parametrize("source", ["startup", "resume", "clear", "compact"])
def test_the_sentence_rides_every_session_start_source(tmp_path, source):
    assert _context(tmp_path, source, CLAUDE_CODE_SESSION_ATTENDED="0").splitlines()[-1] == SENTENCE


def test_the_unattended_sentence_is_the_only_difference_from_an_attended_session(tmp_path):
    attended = _context(tmp_path, CLAUDE_CODE_SESSION_ATTENDED="1")
    unattended = _context(tmp_path, CLAUDE_CODE_SESSION_ATTENDED="0")
    assert unattended.replace(SENTENCE, "").strip() == attended.strip()


def test_the_sentence_names_the_plugin_root_the_script_runs_from(tmp_path):
    copy = tmp_path / "copy"
    shutil.copytree(PLUGIN / "hooks", copy / "hooks")
    shutil.copytree(PLUGIN / "scripts", copy / "scripts")
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CODE_ENTRYPOINT",)}
    env.update({"HOME": str(tmp_path / "home"), "CLAUDE_CODE_SESSION_ATTENDED": "0",
                "CLAUDE_PROJECT_DIR": str(tmp_path)})
    res = subprocess.run(["bash", str(copy / "hooks" / "check-setup-deps.sh")], input="{}", env=env,
                         capture_output=True, text=True, timeout=60)
    ctx = json.loads(res.stdout)["hookSpecificOutput"]["additionalContext"]
    assert ctx.splitlines()[-1] == ("This session runs unattended: no human can answer a question. "
                                    f"Gates follow {copy}/snippets/planning-gate-contract.md section Unattended runs.")
