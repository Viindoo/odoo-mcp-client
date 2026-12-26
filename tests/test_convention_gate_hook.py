"""Behavioural guard for hooks/enforce-convention-gate.sh: an agent that writes Odoo source does not
report DONE while its change breaks a convention scripts/lib/convention_gate.py decides.

- The check sits where the report leaves: PreToolUse on SubagentHandback (the call delivers the
  report before SubagentStop), and SubagentStop for a report that travels as the final message.
- The verdict is the script's own, run again by the hook on the tree the report's result file names:
  a recorded PASS over a tree that breaks a rule does not pass.
- An agent is refused once per request of its launcher, and never on an uncertainty: a false refusal
  traps a finished report.

A test asserts the decision, the fixed mark, the files and rules named and the size, never the wording.

Run with: python3 -m pytest tests/test_convention_gate_hook.py -v
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from conftest import (block_feedback_record, brief_record, farm_path, handback_records,
                      real_python3, resume_record)
from test_enforce_teardown import _launched_teammate, _teammate_task

ROOT = Path(__file__).resolve().parent.parent
PLUGIN_ROOT = ROOT / "plugins" / "odoo-ai-agents"
HOOK = PLUGIN_ROOT / "hooks" / "enforce-convention-gate.sh"
HOOKS_JSON = PLUGIN_ROOT / "hooks" / "hooks.json"
GATE = PLUGIN_ROOT / "scripts" / "lib" / "convention_gate.py"
MARK = "[convention gate]"
AGENT_ID = "a0c0ffee0convention"
EVENTS = ("PreToolUse", "SubagentStop")
WRITERS = ("odoo-coder", "odoo-frontend-coder", "odoo-test-writer")

pytestmark = pytest.mark.skipif(
    shutil.which("jq") is None or shutil.which("bash") is None,
    reason="the hook needs jq + bash; absent here (the hook itself degrades to pass)",
)


# The world the hook looks at

def _git(repo, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                           "-c", "commit.gpgsign=false", *args],
                          cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture(scope="module")
def clean_repo(tmp_path_factory):
    """A repository of one clean commit, built once: (path, its HEAD). Each test copies it."""
    repo = tmp_path_factory.mktemp("clean") / "addons"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "loan.py").write_text("value = 1\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "--no-verify", "-m", "x")
    return repo, _git(repo, "rev-parse", "HEAD")


@pytest.fixture
def work(tmp_path, clean_repo):
    """A repository whose base commit is clean; `change(n)` leaves n lines that break a rule in it."""
    template, head = clean_repo

    class Work:
        repo = tmp_path / "addons"
        result = tmp_path / "isolate" / "convention-gate.json"

        def change(self, breaches):
            lines = ["value = 1"] + ["# ---- section %d" % n for n in range(breaches)]
            (self.repo / "loan.py").write_text("\n".join(lines) + "\n")

        def record(self, **changed):
            data = {"schema": "convention-gate/1", "worktree": str(self.repo), "base": self.base,
                    "diff": None, "verdict": "PASS", "block": [], "warn": [], **changed}
            self.result.parent.mkdir(exist_ok=True)
            self.result.write_text(json.dumps(data))
            return self.result

        def report(self, first="DONE"):
            return f"{first}\nWrote loan.py.\nconvention-gate: {self.result}\n"

    w = Work()
    shutil.copytree(template, w.repo)
    w.base = head
    w.record()
    return w


def _run(tmp_path, event, report, *, agent_type="odoo-ai-agents:odoo-coder", lines=(), env=None,
         transcript=True, **payload):
    """The payload the harness sends for `event`, over the agent's own transcript."""
    session = tmp_path / "sess.jsonl"
    session.write_text("")
    own = tmp_path / "sess" / "subagents" / f"agent-{AGENT_ID}.jsonl"
    own.parent.mkdir(parents=True, exist_ok=True)
    own.write_text("\n".join([brief_record(), *lines]) + "\n")
    if not transcript:
        own.unlink()
    data = {"session_id": "s", "transcript_path": str(session), "cwd": str(tmp_path),
            "hook_event_name": event, "agent_id": AGENT_ID}
    if agent_type is not None:
        data["agent_type"] = agent_type
    if event == "PreToolUse":
        data.update({"tool_name": "SubagentHandback", "tool_input": {"message": report},
                     "tool_use_id": "toolu_gate"})
    else:
        data.update({"stop_hook_active": False, "agent_transcript_path": str(own),
                     "last_assistant_message": report})
    data.update(payload)
    return _raw(tmp_path, json.dumps(data), env)


def _raw(tmp_path, stdin, env=None):
    environ = {**os.environ, "CLAUDE_PLUGIN_ROOT": str(PLUGIN_ROOT), "HOME": str(tmp_path / "home"),
               "ODOO_AI_HOME": str(tmp_path / "home"), **(env or {})}
    proc = subprocess.run([shutil.which("bash"), str(HOOK)], input=stdin, capture_output=True,
                          text=True, timeout=60, env=environ)
    assert proc.returncode == 0, f"the hook always exits 0: {proc.stderr}"
    return proc.stdout.strip()


def _refusal(out, event):
    """The reason of a refusal in the shape `event` takes, led by the fixed mark."""
    data = json.loads(out)
    if event == "PreToolUse":
        assert set(data) == {"hookSpecificOutput"}
        data = data["hookSpecificOutput"]
        assert data["hookEventName"] == "PreToolUse" and data["permissionDecision"] == "deny"
        reason = data["permissionDecisionReason"]
    else:
        assert set(data) == {"decision", "reason"} and data["decision"] == "block"
        reason = data["reason"]
    assert reason.startswith(MARK)
    return reason


# Refuse and allow

@pytest.mark.parametrize("event", EVENTS)
@pytest.mark.parametrize("line", ["", "convention-gate: gate.json", "The convention-gate: /x was run."])
def test_a_done_report_that_names_no_check_is_refused_with_the_command(tmp_path, event, line):
    reason = _refusal(_run(tmp_path, event, f"DONE\nWrote loan.py.\n{line}"), event)
    assert str(GATE) in reason
    for option in ("--worktree", "--base", "--out", "WORKTREE_PATH", "ISOLATE_DIR"):
        assert option in reason


@pytest.mark.parametrize("agent", ["odoo-frontend-coder", "odoo-test-writer"])
def test_an_agent_that_shares_its_tree_is_told_to_check_its_own_files(tmp_path, agent):
    assert "--paths" in _refusal(_run(tmp_path, "PreToolUse", "DONE\n", agent_type=agent), "PreToolUse")


@pytest.mark.parametrize("event", EVENTS)
def test_a_change_that_breaks_a_rule_is_refused_whatever_the_recorded_verdict_says(tmp_path, work, event):
    work.change(2)
    reason = _refusal(_run(tmp_path, event, work.report()), event)
    assert "[BLOCK] loan.py:2 banner-comment" in reason and "[BLOCK] loan.py:3 banner-comment" in reason


@pytest.mark.parametrize("event", EVENTS)
def test_a_change_that_breaks_no_rule_passes_even_when_an_earlier_run_blocked(tmp_path, work, event):
    work.record(verdict="BLOCK")
    (work.repo / "loan.py").write_text("value = 1\n# the fee used to be daily\n")
    assert _run(tmp_path, event, work.report()) == ""


def test_a_committed_change_is_judged_from_the_recorded_base(tmp_path, work):
    work.change(1)
    _git(work.repo, "commit", "-qam", "x", "--no-verify")
    _refusal(_run(tmp_path, "PreToolUse", work.report()), "PreToolUse")


def test_a_result_reached_on_a_diff_is_judged_on_that_diff(tmp_path, work):
    diff = tmp_path / "change.diff"
    diff.write_text("--- /dev/null\n+++ b/loan.py\n@@ -0,0 +1,1 @@\n+# ---- section\n")
    work.record(worktree=None, base=None, diff=str(diff))
    assert "loan.py:1 banner-comment" in _refusal(_run(tmp_path, "PreToolUse", work.report()), "PreToolUse")
    diff.write_text("--- /dev/null\n+++ b/loan.py\n@@ -0,0 +1,1 @@\n+value = 1\n")
    assert _run(tmp_path, "PreToolUse", work.report()) == ""


def _prescribed_lines(agent):
    """The lines of the agent's body that tell it how to name the result, as it would write them."""
    body = (PLUGIN_ROOT / "agents" / f"{agent}.md").read_text(encoding="utf-8")
    section = body.split("\n## Return\n", 1)[1].split("\n## ", 1)[0]
    return [line for line in section.splitlines() if "convention-gate: <" in line]


@pytest.mark.parametrize("agent", WRITERS)
def test_the_line_each_agent_is_told_to_write_is_recognised(tmp_path, work, agent):
    lines = _prescribed_lines(agent)
    assert lines, "the agent's body says how to name the result"
    for line in lines:
        report = "DONE\n" + re.sub(r"convention-gate: <[^>]*>", f"convention-gate: {work.result}", line)
        work.change(1)
        assert "banner-comment" in _refusal(_run(tmp_path, "PreToolUse", report, agent_type=agent), "PreToolUse")
        work.change(0)
        assert _run(tmp_path, "PreToolUse", report, agent_type=agent) == ""


@pytest.mark.parametrize("form", [
    "**convention-gate:** {}  ", "convention-gate: {} (PASS, 0 block, 2 warn)", "Convention-gate: {}.",
    "convention-gate: {} - RESULT: PASS", 'convention-gate: "{}"', "convention-gate: {}, break record: /x",
    "convention-gate: <{}>; the rest",
])
def test_the_path_is_read_with_whatever_a_report_puts_around_it(tmp_path, work, form):
    report = "DONE\n" + form.format(work.result)
    work.change(1)
    assert "banner-comment" in _refusal(_run(tmp_path, "PreToolUse", report), "PreToolUse")
    work.change(0)
    assert _run(tmp_path, "PreToolUse", report) == ""


def test_a_path_with_spaces_is_read_whole(tmp_path, work):
    folder = tmp_path / "my state dir"
    folder.mkdir()
    moved = work.result.rename(folder / "gate.json")
    work.change(1)
    report = f"DONE\nconvention-gate: {moved} (BLOCK fixed)"
    assert "banner-comment" in _refusal(_run(tmp_path, "PreToolUse", report), "PreToolUse")


def test_a_path_that_is_no_file_names_no_check(tmp_path, work):
    work.result.unlink()
    reason = _refusal(_run(tmp_path, "PreToolUse", work.report()), "PreToolUse")
    assert "[BLOCK] loan.py" not in reason and str(GATE) in reason
    assert _run(tmp_path, "PreToolUse", work.report(), lines=_refused_hand_back(reason)) == ""


@pytest.mark.parametrize("paths, refused", [
    (["loan.py"], True), (["other.py"], False), (["other.py", "loan.py"], True), ([], True), (None, True),
])
def test_the_paths_a_result_was_limited_to_limit_the_check(tmp_path, work, paths, refused):
    work.change(1)
    work.record(paths=paths)
    assert bool(_run(tmp_path, "PreToolUse", work.report())) is refused


def test_a_worktree_recorded_beside_a_diff_supplies_the_whole_file(tmp_path, work):
    """The sudo() at the top of the hunk is judged only when the lines above it are seen."""
    (work.repo / "loan.py").write_text("value = 1\nself.sudo().close()\n")
    diff = tmp_path / "change.diff"
    diff.write_text("--- a/loan.py\n+++ b/loan.py\n@@ -2,0 +2,1 @@\n+self.sudo().close()\n")
    work.record(base=None, diff=str(diff))
    assert "loan.py:2 sudo-reason" in _refusal(_run(tmp_path, "PreToolUse", work.report()), "PreToolUse")
    work.record(base=None, diff=str(diff), worktree=None)
    assert _run(tmp_path, "PreToolUse", work.report()) == ""


def test_the_last_result_a_report_names_is_the_one_judged(tmp_path, work):
    work.change(1)
    earlier = tmp_path / "earlier.json"
    earlier.write_text("{}")
    report = f"DONE\nconvention-gate: {earlier}\nconvention-gate: {work.result}\n"
    _refusal(_run(tmp_path, "PreToolUse", report), "PreToolUse")


@pytest.mark.parametrize("event", EVENTS)
def test_the_refusal_stays_inside_what_the_harness_keeps(tmp_path, work, event):
    """The harness replaces a hook output over 10,000 characters by a preview of 2,000."""
    work.change(500)
    out = _run(tmp_path, event, work.report())
    reason = _refusal(out, event)
    listed = [line for line in reason.splitlines() if line.startswith("[BLOCK] ")]
    assert 0 < len(listed) <= 40 and sum(map(len, listed)) <= 6000 and len(out) < 8000
    assert f"+{500 - len(listed)} more" in reason, "what the bound drops is counted"


def test_one_line_is_bounded(tmp_path, work):
    deep = work.repo.joinpath(*["d" * 100] * 5)
    deep.mkdir(parents=True)
    (deep / "x.py").write_text("# ---- s\n" * 3)
    reason = _refusal(_run(tmp_path, "PreToolUse", work.report()), "PreToolUse")
    assert max(len(line) for line in reason.splitlines() if line.startswith("[BLOCK] ")) == 400


def test_long_paths_are_bounded_too(tmp_path, work):
    deep = work.repo / ("d" * 120) / ("e" * 120)
    deep.mkdir(parents=True)
    (deep / "x.py").write_text("# ---- s\n" * 100)
    out = _run(tmp_path, "PreToolUse", work.report())
    listed = [line for line in _refusal(out, "PreToolUse").splitlines() if line.startswith("[BLOCK] ")]
    assert 0 < len(listed) < 40 and sum(map(len, listed)) <= 6000 and len(out) < 8000


# When it acts

@pytest.mark.parametrize("event", EVENTS)
@pytest.mark.parametrize("prefix", ["", "odoo-ai-agents:"])
@pytest.mark.parametrize("agent", WRITERS)
def test_every_agent_that_writes_source_is_checked(tmp_path, event, prefix, agent):
    _refusal(_run(tmp_path, event, "DONE\n", agent_type=prefix + agent), event)


@pytest.mark.parametrize("event", EVENTS)
@pytest.mark.parametrize("agent", [None, "", "general-purpose", "odoo-ai-agents:odoo-code-reviewer",
                                   "other-plugin:odoo-coder", "odoo-coder-x"])
def test_the_main_conversation_and_every_other_agent_are_never_checked(tmp_path, event, agent):
    assert _run(tmp_path, event, "DONE\n", agent_type=agent) == ""


@pytest.mark.parametrize("event", EVENTS)
@pytest.mark.parametrize("report, refused", [
    ("**DONE** - all steps", True), ("\n\nDONE, after BLOCKED yesterday", True), ("## DONE\n", True),
    ("Steps 1-3 finished.\n```continuation\nstatus: DONE\n```\n", True),
    ("BLOCKED\n```continuation\nstatus: `done`\n```\n", True),
    ("DONE\n```continuation\nproduced: []\n```\n", True),
    ("DONE\n```continuation\nstatus: NEEDS_NEXT\n```\n", False),
    ("Nodes DONE: 2 of 5.\nBLOCKED: the instance does not start.", False),
    ("Not DONE - BLOCKED on the lease", False), ("BLOCKED: no database. Step 1 DONE", False),
    ("NEEDS_NEXT\nDONE so far", False), ("NEEDS_CONTEXT", False), ("DONE_WITH_CONCERNS", False),
    ("All steps are done.", False), ("", False),
])
def test_only_a_report_whose_status_is_done_is_checked(tmp_path, event, report, refused):
    out = _run(tmp_path, event, report)
    assert bool(out) is refused
    if refused:
        _refusal(out, event)


def test_another_tool_and_another_event_are_never_checked(tmp_path):
    assert _run(tmp_path, "PreToolUse", "DONE\n", tool_name="SendMessage") == ""
    assert _run(tmp_path, "PreToolUse", "DONE\n", hook_event_name="Stop") == ""


def test_a_stop_after_a_delivered_hand_back_is_not_checked_again(tmp_path):
    assert _run(tmp_path, "SubagentStop", "DONE\n", lines=handback_records("DONE\n")) == ""


ATTENDED = {"CLAUDE_CODE_SESSION_ATTENDED": "1"}


def _waiting(tmp_path, env, **task):
    lines = _launched_teammate()
    return _run(tmp_path, "SubagentStop", "DONE with the backend part; waiting for the frontend coder.",
                lines=lines, env=env, background_tasks=[{**_teammate_task(), **task}])


def test_a_stop_that_waits_for_an_agent_it_launched_is_no_report(tmp_path):
    assert _waiting(tmp_path, ATTENDED) == ""


def test_a_stop_nothing_wakes_or_with_no_running_agent_is_a_report(tmp_path):
    _refusal(_waiting(tmp_path, {"CLAUDE_CODE_SESSION_ATTENDED": "0"}), "SubagentStop")
    _refusal(_waiting(tmp_path, ATTENDED, status="completed"), "SubagentStop")
    _refusal(_waiting(tmp_path, ATTENDED, id="another-agents-child"), "SubagentStop")


def test_a_stop_a_hook_already_continued_passes(tmp_path):
    assert _run(tmp_path, "SubagentStop", "DONE\n", stop_hook_active=True) == ""


# One refusal per request

def _refused_hand_back(reason):
    use, result = map(json.loads, handback_records("DONE\n", denied=True))
    result["message"]["content"][0]["content"] = "PreToolUse:SubagentHandback hook error: " + reason
    return [json.dumps(use), json.dumps(result)]


def _blocking_error_attachment(reason):
    return [json.dumps({"type": "attachment", "attachment": {
        "type": "hook_blocking_error", "hookEvent": "SubagentStop", "blockingError": {"blockingError": reason}}})]


@pytest.fixture(scope="module")
def first_refusal(tmp_path_factory):
    """`first_refusal(event)`: the reason the gate itself gives a report that names no check."""
    reasons = {}

    def get(event):
        if event not in reasons:
            reasons[event] = _refusal(_run(tmp_path_factory.mktemp("first"), event, "DONE\n"), event)
        return reasons[event]
    return get


REFUSED = {
    "a refused hand-back": _refused_hand_back,
    "the feedback of a blocked stop": lambda reason: [block_feedback_record(reason)],
    "the attachment of a blocked stop": _blocking_error_attachment,
}


@pytest.mark.parametrize("event", EVENTS)
@pytest.mark.parametrize("shape", sorted(REFUSED))
def test_a_report_after_one_refusal_passes_whatever_it_holds(tmp_path, work, first_refusal, event, shape):
    reason = first_refusal(event)
    work.change(3)
    for report in ("DONE\n", work.report()):
        assert _run(tmp_path, event, report, lines=REFUSED[shape](reason)) == ""


@pytest.mark.parametrize("event", EVENTS)
def test_a_new_request_of_the_launcher_is_checked_again(tmp_path, event):
    refused = _refused_hand_back(f"{MARK} x")
    lines = [*refused, *handback_records("DONE\n", tid="toolu_second"), resume_record()]
    _refusal(_run(tmp_path, event, "DONE\n", lines=lines), event)
    assert _run(tmp_path, event, "DONE\n", lines=[*lines, *refused]) == ""


@pytest.mark.parametrize("event", EVENTS)
def test_only_a_refusal_of_this_gate_to_this_agent_counts_as_one(tmp_path, event):
    """A message that quotes the mark (a child's report of its own refusal reaches the agent as a
    message with an origin), a tool result that shows it and another gate's refusal use up none."""
    message = {"type": "user", "isMeta": True, "origin": {"kind": "peer", "from": "child", "handback": True},
               "message": {"role": "user", "content": MARK + " refused my report once"}}
    use = {"type": "assistant", "message": {"role": "assistant", "content": [
        {"type": "tool_use", "id": "toolu_read", "name": "Bash", "input": {"command": "cat hook"}}]}}
    result = {"type": "user", "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": "toolu_read", "is_error": True, "content": MARK}]}}
    lines = [json.dumps(message), json.dumps(use), json.dumps(result),
             *_refused_hand_back("Resource-teardown gate: x")]
    _refusal(_run(tmp_path, event, "DONE\n", lines=lines), event)


@pytest.mark.parametrize("event", EVENTS)
@pytest.mark.parametrize("after_a_refusal", [True, False])
def test_a_transcript_reader_that_fails_passes(tmp_path, event, after_a_refusal):
    """It cannot tell whether the agent was refused before, and a refusal never repeats."""
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    (stubs / "python3").write_text('#!/bin/sh\ncase "$*" in *transcript_lines.py*) exit 1;; esac\n'
                                   f'exec {real_python3()} "$@"\n')
    (stubs / "python3").chmod(0o755)
    env = {"PATH": f"{stubs}{os.pathsep}{os.environ['PATH']}"}
    lines = _refused_hand_back(f"{MARK} x") if after_a_refusal else []
    assert _run(tmp_path, event, "DONE\n", lines=lines, env=env) == ""


# Fail open

@pytest.mark.parametrize("stdin", ["", "not json", "[]", "7"])
def test_an_unreadable_payload_passes(tmp_path, stdin):
    assert _raw(tmp_path, stdin) == ""


@pytest.mark.parametrize("event", EVENTS)
def test_an_unreadable_transcript_passes(tmp_path, event):
    assert _run(tmp_path, event, "DONE\n", transcript=False) == ""


@pytest.mark.parametrize("missing", ["jq", "python3"])
def test_a_host_without_a_tool_the_hook_needs_passes(tmp_path, path_farm, missing):
    env = {"PATH": farm_path(path_farm(drop=(missing,)))}
    assert _run(tmp_path, "PreToolUse", "DONE\n", env=env) == ""


@pytest.mark.parametrize("content", ["", "not json", "[]", "{}", '{"schema": "other/1"}'])
def test_a_result_file_that_is_not_the_scripts_passes(tmp_path, work, content):
    work.change(1)
    work.result.write_text(content)
    assert _run(tmp_path, "PreToolUse", work.report()) == ""


@pytest.mark.parametrize("changed", [
    {"worktree": None}, {"base": None}, {"base": "no-such-rev"}, {"worktree": "/nonexistent/tree"},
    {"diff": "/nonexistent/x.diff"}, {"worktree": 7}, {"base": ["x"]}, {"paths": "loan.py"},
    {"paths": [7]}, {"paths": ["loan.py\nx"]}, {"paths": ["../loan.py"]},
])
def test_a_result_the_script_cannot_run_on_passes(tmp_path, work, changed):
    work.change(1)
    work.record(**changed)
    assert _run(tmp_path, "PreToolUse", work.report()) == ""


def test_a_value_of_two_lines_is_no_value(tmp_path, work):
    """Read line by line, a line break in one value would supply the next one."""
    work.change(1)
    work.record(worktree=f"{work.repo}\n{work.base}", base=None)
    assert _run(tmp_path, "PreToolUse", work.report()) == ""


def test_the_script_is_bounded_inside_the_time_the_hook_has(tmp_path, work):
    """A hook the harness cancels decides nothing."""
    stubs, seen = tmp_path / "stubs", tmp_path / "seen"
    stubs.mkdir()
    (stubs / "timeout").write_text(f'#!/bin/sh\necho "$*" >>"{seen}"\nshift\nexec "$@"\n')
    (stubs / "timeout").chmod(0o755)
    work.change(1)
    env = {"PATH": f"{stubs}{os.pathsep}{os.environ['PATH']}"}
    _refusal(_run(tmp_path, "PreToolUse", work.report(), env=env), "PreToolUse")
    bounds = [float(line.split()[0]) for line in seen.read_text().splitlines() if "convention_gate.py" in line]
    limits = [hook["timeout"] for groups in json.loads(HOOKS_JSON.read_text())["hooks"].values()
              for group in groups for hook in group["hooks"] if HOOK.name in hook["command"]]
    assert bounds and limits and max(bounds) <= 0.75 * min(limits)


def test_a_script_that_runs_out_of_time_passes(tmp_path, work):
    work.change(1)
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    (stubs / "timeout").write_text("#!/bin/sh\nexit 124\n")
    (stubs / "timeout").chmod(0o755)
    env = {"PATH": f"{stubs}{os.pathsep}{os.environ['PATH']}"}
    assert _run(tmp_path, "PreToolUse", work.report(), env=env) == ""


@pytest.mark.parametrize("script", [None, "raise SystemExit(1)\n", "raise RuntimeError('x')\n",
                                    "print('[BLOCK] a.py:1 x: y')\nraise SystemExit(2)\n"])
def test_a_script_that_is_missing_or_gives_no_verdict_passes(tmp_path, work, script):
    work.change(1)
    lib = tmp_path / "plugin" / "scripts" / "lib"
    lib.mkdir(parents=True)
    if script is not None:
        (lib / "convention_gate.py").write_text(script)
    env = {"CLAUDE_PLUGIN_ROOT": str(tmp_path / "plugin")}
    assert _run(tmp_path, "PreToolUse", work.report(), env=env) == ""


# Registration

def test_the_hook_is_registered_on_the_hand_back_and_on_subagent_stop():
    hooks = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))["hooks"]
    found = [(event, group.get("matcher")) for event, groups in hooks.items() for group in groups
             for hook in group["hooks"] if HOOK.name in hook["command"]]
    assert sorted(found, key=str) == [("PreToolUse", "SubagentHandback"), ("SubagentStop", None)]
