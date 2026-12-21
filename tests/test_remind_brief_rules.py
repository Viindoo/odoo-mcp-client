"""`hooks/remind-brief-rules.sh` puts the brief rules in front of an agent that is about to launch
an agent of this plugin, once per context window.

Business rule: the rules for a delegation brief live in one file (snippets/dispatch-brief.md,
section "What a brief carries", and the row of the table "Family deltas" that names the launched
agent). A file read by path is gone after a compaction, so the hook says them at launch time - the
text is read from the file when the hook runs, the hook holds no copy - and says each once per
context window of the launching agent (the session transcript for the main agent, the subagent's
own transcript for a subagent), also when several launches of one turn run their hooks at the same
time. The hook is advisory: context only, no permission decision, silent on any uncertainty.

Each test drives the real script as the harness would: a PreToolUse payload on stdin, the launching
agent's transcript as a fixture file, the JSON on stdout inspected.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from conftest import farm_path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "odoo-ai-agents"
HOOKS = PLUGIN / "hooks"
HOOK = HOOKS / "remind-brief-rules.sh"
SNIPPET = PLUGIN / "snippets" / "dispatch-brief.md"
HOOKS_JSON = HOOKS / "hooks.json"
HEADING = "## What a brief carries"
HARNESS_CUT = 10000

pytestmark = pytest.mark.skipif(
    shutil.which("jq") is None or shutil.which("bash") is None,
    reason="the hook needs jq + bash; without them it degrades to a silent pass",
)


# --------------------------------------------------------------------------- fixtures

@pytest.fixture(autouse=True)
def _own_state_root(tmp_path, monkeypatch):
    """The hook keeps its once-per-window markers under the state root: keep them out of the real one."""
    monkeypatch.setenv("ODOO_AI_HOME", str(tmp_path / "state"))

def _dump(rec: dict) -> str:
    return json.dumps(rec, separators=(",", ":"), ensure_ascii=False)


def _user(text: str) -> str:
    return _dump({"type": "user", "message": {"role": "user", "content": text}})


def _context_attachment(text: str) -> str:
    """How the harness records a hook's additionalContext."""
    return _dump({"type": "attachment", "attachment": {
        "type": "hook_additional_context", "content": [text], "hookName": "PreToolUse",
        "hookEvent": "PreToolUse", "toolUseID": "x"}})


def _compact_boundary() -> str:
    return _dump({"type": "system", "subtype": "compact_boundary",
                  "content": "Conversation compacted", "level": "info"})


def _write(path: Path, lines: list[str]) -> Path:
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    return path


def _payload(transcript: Path | None, subagent_type="odoo-ai-agents:odoo-coder", tool="Agent", **extra) -> dict:
    tool_input = {"prompt": "OBJECTIVE: x"}
    if subagent_type is not None:
        tool_input["subagent_type"] = subagent_type
    payload = {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": tool_input,
               "cwd": str(ROOT), **extra}
    if transcript is not None:
        payload["transcript_path"] = str(transcript)
    return payload


def _run(payload, hook: Path = HOOK, env: dict | None = None) -> tuple[subprocess.CompletedProcess, dict | None]:
    stdin = payload if isinstance(payload, str) else json.dumps(payload)
    proc = subprocess.run(["bash", str(hook)], input=stdin, capture_output=True, text=True,
                          env=env or dict(os.environ), timeout=30)
    assert proc.returncode == 0, f"the hook must always exit 0: rc={proc.returncode} {proc.stderr}"
    out = None
    if proc.stdout.strip():
        out = json.loads(proc.stdout)
        hso = out["hookSpecificOutput"]
        assert hso["hookEventName"] == "PreToolUse"
        # Advisory only: no decision field at all ("defer" stops a -p / SDK run at the call).
        assert set(hso) == {"hookEventName", "additionalContext"}, hso
        assert "decision" not in out, out
        assert len(proc.stdout) < HARNESS_CUT
    return proc, out


def _ctx(payload, hook: Path = HOOK, env: dict | None = None) -> str:
    _, out = _run(payload, hook, env)
    return "" if out is None else out["hookSpecificOutput"]["additionalContext"]


def _section(text: str) -> str:
    """The section of a markdown text, read independently of the hook: its heading up to the next
    level-2 heading, trailing blank lines dropped."""
    lines = text.splitlines()
    start = lines.index(HEADING)
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return "\n".join(lines[start:end]).rstrip("\n")


def _family_rows(text: str) -> dict[str, str]:
    """The rows of the table "Family deltas", read independently of the hook: agent name -> row."""
    lines = text.splitlines()
    start = lines.index("## Family deltas")
    rows = {}
    for line in lines[start + 1:]:
        if line.startswith("## "):
            break
        if line.startswith("|") and not line.startswith("|---"):
            for agent in re.findall(r"`([a-z0-9-]+)`", line.split("|")[1]):
                rows[agent] = line
    return rows


def _plugin_copy(tmp_path: Path, snippet_text: str | None) -> Path:
    """A temp copy of the hook and its two helpers beside a snippet of our own text."""
    root = tmp_path / "plugin"
    (root / "hooks").mkdir(parents=True)
    (root / "snippets").mkdir()
    for name in ("remind-brief-rules.sh", "advice-once.sh", "lease-correlation.sh"):
        shutil.copy(HOOKS / name, root / "hooks" / name)
    if snippet_text is not None:
        (root / "snippets" / "dispatch-brief.md").write_text(snippet_text, encoding="utf-8")
    return root / "hooks" / "remind-brief-rules.sh"


# --------------------------------------------------------------------------- what is said

def test_a_plugin_agent_launch_gets_the_section_of_the_file_under_a_one_line_lead(tmp_path):
    t = _write(tmp_path / "t.jsonl", [_user("go")])
    ctx = _ctx(_payload(t))
    lead, _, rest = ctx.partition("\n")
    section = _section(SNIPPET.read_text(encoding="utf-8"))
    assert rest.startswith(section) and rest.startswith(HEADING + "\n")
    assert "What a brief carries" in lead
    assert str(SNIPPET) in lead, "the lead says where the rules come from"
    assert "\n" not in lead and "- " not in lead.replace(" - ", "")
    assert _family_rows(SNIPPET.read_text(encoding="utf-8"))["odoo-coder"] in rest[len(section):]


def test_the_context_is_the_text_of_the_file_at_hook_time_not_a_copy(tmp_path):
    hook = _plugin_copy(tmp_path, "\n".join([
        "# Dispatch brief", "", "intro text", "", HEADING, "", "1. **Only this rule.** Say the outcome.",
        "", "## Universal skeleton", "", "table that is not part of the section", ""]))
    t = _write(tmp_path / "t.jsonl", [_user("go")])
    ctx = _ctx(_payload(t), hook)
    assert ctx.endswith(f"\n{HEADING}\n\n1. **Only this rule.** Say the outcome.")
    assert "intro text" not in ctx and "Universal skeleton" not in ctx and "table that is not" not in ctx
    # An edit of the section is what the next launch carries.
    (hook.parent.parent / "snippets" / "dispatch-brief.md").write_text(
        f"{HEADING}\n\nA different rule.\n", encoding="utf-8")
    assert _ctx(_payload(t), hook).endswith(f"\n{HEADING}\n\nA different rule.")


def test_a_section_larger_than_the_harness_cut_is_trimmed_to_whole_lines_under_it(tmp_path):
    big = "\n".join(f"{i}. rule number {i} " + "x" * 80 for i in range(400))
    hook = _plugin_copy(tmp_path, f"{HEADING}\n\n{big}\n\n## Next\n")
    t = _write(tmp_path / "t.jsonl", [_user("go")])
    proc, out = _run(_payload(t), hook)
    ctx = out["hookSpecificOutput"]["additionalContext"]
    assert len(proc.stdout) < HARNESS_CUT and len(ctx) < 9500
    body = ctx.partition("\n")[2]
    assert body.startswith(HEADING + "\n\n0. rule number 0")
    rules = [line for line in body.splitlines() if line and line != HEADING]
    assert 50 < len(rules) < 400, "the section is cut, not dropped"
    assert all(line.endswith(" " + "x" * 80) for line in rules), "the cut is at a line boundary"


# --------------------------------------------------------------------------- once per window

def test_a_second_launch_in_the_same_context_window_adds_nothing(tmp_path):
    t = _write(tmp_path / "t.jsonl", [_user("go")])
    first = _ctx(_payload(t))
    assert first
    _write(t, [_user("go"), _context_attachment(first)])
    assert _ctx(_payload(t)) == ""


def test_a_launch_after_a_compaction_adds_the_rules_again(tmp_path):
    t = _write(tmp_path / "t.jsonl", [_user("go")])
    first = _ctx(_payload(t))
    _write(t, [_user("go"), _context_attachment(first), _compact_boundary(), _user("next")])
    assert _ctx(_payload(t)) == first


def test_a_changed_section_is_said_again_in_the_same_window(tmp_path):
    hook = _plugin_copy(tmp_path, f"{HEADING}\n\nold rule\n")
    t = _write(tmp_path / "t.jsonl", [_user("go")])
    old = _ctx(_payload(t), hook)
    _write(t, [_user("go"), _context_attachment(old)])
    assert _ctx(_payload(t), hook) == ""
    (hook.parent.parent / "snippets" / "dispatch-brief.md").write_text(f"{HEADING}\n\nnew rule\n", encoding="utf-8")
    assert _ctx(_payload(t), hook).endswith("new rule")


def test_a_subagent_is_told_by_its_own_transcript_not_by_the_session_one(tmp_path):
    session = _write(tmp_path / "session.jsonl", [_user("go")])
    own = _write(tmp_path / "agent.jsonl", [_user("brief")])
    sub = {"agent_id": "a1", "agent_type": "odoo-ai-agents:odoo-solution-architect",
           "agent_transcript_path": str(own)}
    first = _ctx(_payload(session, **sub))
    assert first, "a subagent that launches an agent of the plugin is told too"
    # Said to the main agent only: the subagent's own context still lacks it.
    _write(session, [_user("go"), _context_attachment(first)])
    assert _ctx(_payload(session, **sub)) == first
    # Said in the subagent's own context: not again there ...
    _write(own, [_user("brief"), _context_attachment(first)])
    assert _ctx(_payload(session, **sub)) == ""
    # ... and the main agent, whose context lacks it, still gets it.
    _write(session, [_user("go")])
    assert _ctx(_payload(session)) == first


def test_a_subagent_transcript_found_beside_the_session_one_is_read_too(tmp_path):
    session = _write(tmp_path / "abc.jsonl", [_user("go")])
    (tmp_path / "abc" / "subagents").mkdir(parents=True)
    own = _write(tmp_path / "abc" / "subagents" / "agent-a1.jsonl", [_user("brief")])
    sub = {"agent_id": "a1", "agent_type": "odoo-ai-agents:odoo-coder"}
    first = _ctx(_payload(session, **sub))
    assert first
    _write(own, [_user("brief"), _context_attachment(first)])
    assert _ctx(_payload(session, **sub)) == ""


# --------------------------------------------------------------------------- the family row

ROWS = _family_rows(SNIPPET.read_text(encoding="utf-8"))
# One agent per distinct row (an agent listed in a row shares it with its family).
ONE_PER_ROW = sorted({row: agent for agent, row in ROWS.items()}.values())


@pytest.mark.parametrize("agent", ONE_PER_ROW)
def test_the_launched_agent_gets_the_one_family_row_that_names_it_and_no_other(tmp_path, agent):
    t = _write(tmp_path / "t.jsonl", [_user("go")])
    ctx = _ctx(_payload(t, subagent_type=f"odoo-ai-agents:{agent}"))
    assert ROWS[agent] in ctx
    assert agent in ctx.splitlines()[-2], "a lead naming the agent sits right above its row"
    for other_row in set(ROWS.values()) - {ROWS[agent]}:
        assert other_row not in ctx


def test_an_agent_the_table_does_not_name_gets_the_section_and_no_row(tmp_path):
    t = _write(tmp_path / "t.jsonl", [_user("go")])
    ctx = _ctx(_payload(t, subagent_type="odoo-ai-agents:odoo-agent-the-table-does-not-name"))
    assert _section(SNIPPET.read_text(encoding="utf-8")) in ctx
    assert not any(row in ctx for row in ROWS.values()) and "Family deltas" not in ctx


def test_a_row_is_added_once_per_agent_type_while_the_section_is_already_in_the_window(tmp_path):
    t = _write(tmp_path / "t.jsonl", [_user("go")])
    coder = _ctx(_payload(t, subagent_type="odoo-ai-agents:odoo-coder"))
    section_part = coder[:coder.index("\n[odoo-ai-agents] The brief for")]
    _write(t, [_user("go"), _context_attachment(coder)])
    assert _ctx(_payload(t, subagent_type="odoo-ai-agents:odoo-coder")) == ""
    reviewer = _ctx(_payload(t, subagent_type="odoo-ai-agents:odoo-code-reviewer"))
    assert ROWS["odoo-code-reviewer"] in reviewer
    assert HEADING not in reviewer, "only the row: the section is already in the window"
    assert section_part not in reviewer and ROWS["odoo-coder"] not in reviewer


def test_the_section_said_in_the_window_is_not_repeated_but_a_row_missing_from_it_is_added(tmp_path):
    unnamed = "odoo-ai-agents:odoo-agent-the-table-does-not-name"
    ctx = _ctx(_payload(_write(tmp_path / "a.jsonl", [_user("go")]), subagent_type=unnamed))
    t = _write(tmp_path / "t.jsonl", [_user("go"), _context_attachment(ctx)])
    out = _ctx(_payload(t, subagent_type="odoo-ai-agents:odoo-coder"))
    assert ROWS["odoo-coder"] in out and HEADING not in out


# --------------------------------------------------------------------------- concurrent launches

def _run_concurrently(payloads, hook: Path = HOOK, env: dict | None = None) -> list[str]:
    """Start one hook process per payload at the same moment; the additionalContext of each ('' = silent)."""
    procs = [subprocess.Popen(["bash", str(hook)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True, env=env or dict(os.environ))
             for _ in payloads]
    for proc, payload in zip(procs, payloads):
        proc.stdin.write(json.dumps(payload))
        proc.stdin.close()
    out = []
    for proc in procs:
        stdout = proc.stdout.read()
        assert proc.wait(timeout=60) == 0
        out.append(json.loads(stdout)["hookSpecificOutput"]["additionalContext"] if stdout.strip() else "")
    return out


def test_parallel_launches_of_one_turn_say_the_section_and_a_row_exactly_once_between_them(tmp_path):
    t = _write(tmp_path / "t.jsonl", [_user("go")])
    payload = _payload(t, session_id="s-par")
    said = _run_concurrently([payload] * 8)
    assert sum(HEADING in c for c in said) == 1
    assert sum(ROWS["odoo-coder"] in c for c in said) == 1


def test_parallel_launches_of_different_agents_get_the_section_once_and_each_its_own_row_once(tmp_path):
    t = _write(tmp_path / "t.jsonl", [_user("go")])
    agents = ["odoo-coder", "odoo-code-reviewer", "odoo-qa-tester", "odoo-coder", "odoo-code-reviewer"]
    said = _run_concurrently([_payload(t, subagent_type=f"odoo-ai-agents:{a}", session_id="s-par2") for a in agents])
    assert sum(HEADING in c for c in said) == 1
    for agent in ("odoo-coder", "odoo-code-reviewer", "odoo-qa-tester"):
        assert sum(ROWS[agent] in c for c in said) == 1, agent


def test_the_once_guarantee_covers_a_window_and_a_new_window_after_a_compaction_says_it_again(tmp_path):
    t = _write(tmp_path / "t.jsonl", [_user("go")])
    payload = _payload(t, session_id="s-win")
    first = _ctx(payload)
    assert first, "the transcript does not yet hold it (the harness records it later), the claim is what stops a repeat"
    assert _ctx(payload) == ""
    _write(t, [_user("go"), _context_attachment(first), _compact_boundary(), _user("next")])
    assert _ctx(payload) == first
    assert _ctx(payload) == ""


def test_the_main_agent_and_a_subagent_claim_separately_and_sessions_do_not_share_claims(tmp_path):
    session = _write(tmp_path / "session.jsonl", [_user("go")])
    own = _write(tmp_path / "agent.jsonl", [_user("brief")])
    sub = {"agent_id": "a1", "agent_type": "odoo-ai-agents:odoo-solution-architect",
           "agent_transcript_path": str(own)}
    assert _ctx(_payload(session, session_id="s-a")) != ""
    assert _ctx(_payload(session, session_id="s-a", **sub)) != "", "the subagent's own context lacks it"
    assert _ctx(_payload(session, session_id="s-a", **sub)) == ""
    assert _ctx(_payload(session, session_id="s-b")) != "", "another session claims on its own"


@pytest.mark.parametrize("session_id", [None, "../escape", ""])
def test_without_a_usable_session_id_only_the_transcript_decides(tmp_path, session_id):
    t = _write(tmp_path / "t.jsonl", [_user("go")])
    extra = {} if session_id is None else {"session_id": session_id}
    first = _ctx(_payload(t, **extra))
    assert first and _ctx(_payload(t, **extra)) == first
    assert not (tmp_path / "state").exists() and not (tmp_path / "escape").exists()


# --------------------------------------------------------------------------- who and what

@pytest.mark.parametrize("subagent_type", [
    "general-purpose", "Explore", "Plan", "fork", "git-toolkit:git-operator",
    "odoo-ai-agents-extra:odoo-coder", "other:odoo-ai-agents:odoo-coder", "odoo-coder", "", None,
], ids=lambda v: str(v))
def test_a_launch_of_an_agent_that_is_not_of_this_plugin_adds_nothing(tmp_path, subagent_type):
    t = _write(tmp_path / "t.jsonl", [_user("go")])
    assert _ctx(_payload(t, subagent_type=subagent_type)) == ""


@pytest.mark.parametrize("tool", ["Bash", "Read", "Write", "Skill", "Task", "SendMessage"])
def test_a_tool_that_is_not_the_agent_launch_adds_nothing(tmp_path, tool):
    t = _write(tmp_path / "t.jsonl", [_user("go")])
    assert _ctx(_payload(t, tool=tool)) == ""


@pytest.mark.parametrize("agent", ["odoo-coder", "odoo-code-reviewer", "odoo-instance-ops",
                                   "odoo-solution-architect", "odoo-qa-tester"])
def test_every_agent_type_of_the_plugin_gets_the_rules(tmp_path, agent):
    t = _write(tmp_path / "t.jsonl", [_user("go")])
    assert _section(SNIPPET.read_text(encoding="utf-8")) in _ctx(_payload(t, subagent_type=f"odoo-ai-agents:{agent}"))


# --------------------------------------------------------------------------- fail open and silent

@pytest.mark.parametrize("stdin_text", ["", "{not json", "not json at all", "{}", "[]", '"Agent"'])
def test_an_empty_or_malformed_payload_is_a_silent_pass(stdin_text):
    proc, out = _run(stdin_text)
    assert out is None and proc.stdout == ""


def test_no_readable_transcript_of_the_launching_agent_is_a_silent_pass(tmp_path):
    assert _ctx(_payload(None)) == ""
    assert _ctx(_payload(tmp_path / "missing.jsonl")) == ""
    session = _write(tmp_path / "session.jsonl", [_user("go")])
    assert _ctx(_payload(session, agent_id="a1", agent_type="odoo-ai-agents:odoo-coder")) == "", \
        "a subagent whose own transcript cannot be found says nothing, whatever the session holds"


def test_an_unreadable_snippet_or_one_without_the_section_is_a_silent_pass(tmp_path):
    t = _write(tmp_path / "t.jsonl", [_user("go")])
    assert _ctx(_payload(t), _plugin_copy(tmp_path / "none", None)) == ""
    assert _ctx(_payload(t), _plugin_copy(tmp_path / "other", "# Dispatch brief\n\n## Another heading\n\ntext\n")) == ""
    assert _ctx(_payload(t), _plugin_copy(tmp_path / "empty", f"{HEADING}\n")) != "", \
        "a heading alone is still the section"


def test_without_the_helpers_beside_it_the_hook_is_a_silent_pass(tmp_path):
    hook = _plugin_copy(tmp_path, f"{HEADING}\n\nrule\n")
    (hook.parent / "advice-once.sh").unlink()
    t = _write(tmp_path / "t.jsonl", [_user("go")])
    assert _ctx(_payload(t), hook) == ""


def test_without_jq_the_hook_is_a_silent_pass(tmp_path, path_farm):
    env = dict(os.environ, PATH=farm_path(path_farm(drop=("jq",))))
    t = _write(tmp_path / "t.jsonl", [_user("go")])
    proc, out = _run(_payload(t), env=env)
    assert out is None and proc.stdout == ""


# --------------------------------------------------------------------------- registration

def test_the_hook_is_registered_once_on_the_agent_launch_tool_and_is_not_a_deny():
    pre = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
    mine = [e for e in pre if any("remind-brief-rules.sh" in h["command"] for h in e["hooks"])]
    assert len(mine) == 1 and mine[0]["matcher"] == "Agent"
    assert [h["type"] for h in mine[0]["hooks"]] == ["command"]
    assert "block-" not in mine[0]["hooks"][0]["command"], "the registered hard denies are pinned by name"
    assert HOOK.exists() and os.access(HOOK, os.X_OK)


def test_the_header_states_the_advisory_contract():
    head = HOOK.read_text(encoding="utf-8").split("set -uo pipefail")[0]
    assert "NO permission decision" in head and "advice-once.sh" in head and "_lease_agent_transcript" in head
    assert "_advice_claim" in head, "the header states how concurrent launches are kept to one copy"
