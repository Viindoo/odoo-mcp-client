"""Behavioral guard: the plugin's ADVISORY hooks cost context only when they say something new, and
its Stop hooks finish inside their declared timeout on a long session.

Business rules locked in here (each test fails for exactly one of them):

- An advisory a hook injects into the model's context (`additionalContext`, on UserPromptSubmit,
  PreToolUse, Stop and SubagentStop alike) is said ONCE per context window. The harness records
  every injected text in the session transcript; when the same text already sits there after the
  last compaction, repeating it adds tokens and nothing else. After a compaction it is said again
  once - compaction drops it from the context. A changed text (a run on another node, another page
  left open) is new and is said.
- A Stop advisory meant for the model rides `additionalContext`: a Stop `systemMessage` never
  reaches the model. The browser-teardown finding on the main session's Stop is meant for the user
  (the main session often keeps a page open for the user on purpose), so it stays a systemMessage
  and buys no extra turn; on SubagentStop it reaches the subagent that drove the pages. The
  harness grants one more turn to EVERY Stop that emits additionalContext, so the once-per-context
  rule is also what keeps a reminder from looping: the unfinished-run reminder is said once per
  run node - also inside a turn a hook already continued, so a run moves node after node - and
  never twice for the same node; with no transcript to dedupe against, a hook-continued stop gets
  no second reminder. A turn end that waits for something whose completion wakes the session - a
  dispatched agent, or a background shell on an attended surface - is not an abandoned run and
  gets no reminder; in an unattended (`claude -p` / SDK) session a background shell wakes nothing,
  so it does not mute it.
- detect-intent.sh classifies the USER's prompt only. A prompt the harness submits on its own - a
  background task's <task-notification>, another agent's peer message - is a subagent's report,
  not user intent, and gets no hint at all.
- The run-scoped advisories (the mid-run delegate nudge, the unfinished-run reminder) are about a
  run THIS session drives: one whose record this session wrote last (a tool call naming the record
  ran while it was written - intake creates it, the plan runner writes it, also when resuming it here).
  A NEEDS_NEXT record another session left behind, live or dead, an old record, or one this session
  only read, triggers nothing; a run another session took over is no longer this session's; of
  several runs this session drives, the reminder names the one it wrote last. When ownership cannot
  be told (no readable transcript) the advisories keep their rule from before ownership.
- The Stop hooks finish well inside the timeout hooks.json declares for them on a session with
  thousands of tool calls. A Stop hook that outruns it is cancelled by the harness: the turn end
  stalls for the whole timeout and the hook's own advisory never runs.

Transcript records are written the way the harness writes them (compact JSON, raw UTF-8, one
record per line) - the hooks read the raw lines.

Run with: python3 -m pytest tests/test_advisory_hooks_context_cost.py -v
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest

from conftest import farm_path, model_context

ROOT = Path(__file__).resolve().parent.parent
PLUGIN_ROOT = ROOT / "plugins" / "odoo-ai-agents"
HOOKS = PLUGIN_ROOT / "hooks"
INTENT_HOOK = HOOKS / "detect-intent.sh"
DELEGATE_HOOK = HOOKS / "remind-delegate.sh"
DRIVE_HOOK = HOOKS / "drive-continuation.sh"
TEARDOWN_HOOK = HOOKS / "enforce-teardown.sh"
HOOKS_JSON = HOOKS / "hooks.json"

pytestmark = pytest.mark.skipif(
    shutil.which("jq") is None or shutil.which("bash") is None,
    reason="the advisory hooks need jq + bash; without them they degrade to a silent pass",
)

# A prompt that, on its own, earns the OSM hints (engineering domain + an Odoo anchor) and the
# language reminder (not plain English). Odoo vocabulary + a non-English word.
ODOO_PROMPT = "thêm computed field vào odoo module sale"


# --------------------------------------------------------------------------- #
# Harness-shaped transcript records
# --------------------------------------------------------------------------- #
def _dump(rec: dict) -> str:
    return json.dumps(rec, separators=(",", ":"), ensure_ascii=False)


def _user(text: str) -> str:
    return _dump({"type": "user", "message": {"role": "user", "content": text}})


def _context_attachment(event: str, text: str) -> str:
    """How the harness records a hook's additionalContext."""
    return _dump({"type": "attachment", "attachment": {
        "type": "hook_additional_context", "content": [text], "hookName": event,
        "hookEvent": event, "toolUseID": "x"}})


def _system_message_attachment(event: str, text: str) -> str:
    """How the harness records a hook's systemMessage (shown to the user, read by no model)."""
    return _dump({"type": "attachment", "attachment": {
        "type": "hook_system_message", "content": text, "hookName": event, "hookEvent": event,
        "toolUseID": "x"}})


def _compact_boundary() -> str:
    return _dump({"type": "system", "subtype": "compact_boundary",
                  "content": "Conversation compacted", "level": "info"})


def _tool_use(tid: str, name: str, inp: dict) -> str:
    return _dump({"type": "assistant", "message": {"role": "assistant", "content": [
        {"type": "tool_use", "id": tid, "name": name, "input": inp}]}})


def _tool_result(tid: str, text: str) -> str:
    return _dump({"type": "user", "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": tid, "content": text}]}})


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


_ACT_SEQ = iter(range(1, 10**9))


def _acted_on(run_file: Path, name: str = "Bash") -> list[str]:
    """A tool call of this session naming the run record, and its result, stamped now. Right after
    the record is (re)written that is the call that wrote it (the plan runner writes from a script);
    on a record written long ago it is only a read."""
    tid = f"toolu_run_{next(_ACT_SEQ)}"
    inp = {"file_path": str(run_file)} if name == "Read" else {
        "command": f"python3 - <<'PY'\np='{run_file}'\nPY"}
    use = {"type": "assistant", "timestamp": _now(), "message": {"role": "assistant", "content": [
        {"type": "tool_use", "id": tid, "name": name, "input": inp}]}}
    res = {"type": "user", "timestamp": _now(), "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": tid, "content": "ok"}]}}
    return [_dump(use), _dump(res)]


def _write(path: Path, lines: list[str]) -> Path:
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    return path


def _env(tmp_path: Path, **extra) -> dict:
    """Hermetic: throwaway HOME/state root, OSM declared wired (so the OSM hints can fire), no
    override variable leaking in from the invoking shell."""
    e = dict(os.environ)
    for var in ("ODOO_AI_HOME", "ODOO_AI_PROJECT_DIR", "ODOO_AI_WORKTREE_DIR", "ODOO_AI_INSTANCES"):
        e.pop(var, None)
    home = tmp_path / "home"
    home.mkdir(exist_ok=True)
    cfg = tmp_path / "claude.json"
    cfg.write_text(json.dumps({"mcpServers": {"odoo-semantic": {"url": "https://osm.example/mcp"}}}), encoding="utf-8")
    e.update({"HOME": str(home), "ODOO_AI_HOME": str(home / ".odoo-ai"),
              "CLAUDE_CONFIG": str(cfg), "CLAUDE_PLUGIN_ROOT": str(PLUGIN_ROOT)})
    e.update(extra)
    return e


def _run(hook: Path, payload: dict, env: dict, timeout: float = 60) -> tuple[dict | None, float]:
    t0 = time.monotonic()
    proc = subprocess.run(["bash", str(hook)], input=json.dumps(payload), capture_output=True,
                          text=True, env=env, timeout=timeout)
    elapsed = time.monotonic() - t0
    assert proc.returncode == 0, f"{hook.name} must always exit 0: rc={proc.returncode} {proc.stderr}"
    out = proc.stdout.strip()
    return (json.loads(out) if out else None), elapsed


def _ctx(out: dict | None) -> str:
    return "" if out is None else out.get("hookSpecificOutput", {}).get("additionalContext", "")


def _intent(prompt: str, transcript: Path, env: dict) -> str:
    out, _ = _run(INTENT_HOOK, {"hook_event_name": "UserPromptSubmit", "prompt": prompt,
                                "transcript_path": str(transcript)}, env)
    return _ctx(out)


# --------------------------------------------------------------------------- #
# detect-intent.sh (UserPromptSubmit)
# --------------------------------------------------------------------------- #
def test_a_user_prompt_still_gets_its_hints_in_a_fresh_context(tmp_path):
    """Guard for the two rules below: they must not silence a real first prompt."""
    env = _env(tmp_path)
    ctx = _intent(ODOO_PROMPT, _write(tmp_path / "t.jsonl", [_user(ODOO_PROMPT)]), env)
    assert "[OSM]" in ctx and "[Language]" in ctx, ctx


@pytest.mark.parametrize("prompt", [
    "migrate the odoo database to the next major",
    "upgrade the odoo database to the next major",
    "write a data migration script for odoo",
    "chuyển dữ liệu database odoo sang phiên bản mới",
], ids=["migrate-db", "upgrade-db", "migration-script", "vi-data-move"])
def test_a_database_migration_prompt_is_routed_out_of_the_plugin(tmp_path, prompt):
    """A database upgrade between series is never plugin work: the hint routes it out."""
    env = _env(tmp_path)
    ctx = _intent(prompt, _write(tmp_path / "t.jsonl", [_user(prompt)]), env)
    assert "[Database migration]" in ctx, ctx


@pytest.mark.parametrize("prompt", [
    "upgrade my odoo module to the next major",
    "migrate custom odoo module from one major to the next",
], ids=["upgrade-module", "migrate-module"])
def test_a_module_code_upgrade_prompt_gets_no_database_migration_hint(tmp_path, prompt):
    """A code upgrade (module source to a higher series) carries no database object, so it must
    not be told it is a database migration."""
    env = _env(tmp_path)
    ctx = _intent(prompt, _write(tmp_path / "t.jsonl", [_user(prompt)]), env)
    assert ctx and "[Database migration]" not in ctx, ctx


@pytest.mark.parametrize("prompt", [
    "<task-notification>\n<task-id>a1</task-id>\n<status>completed</status>\n<result>Đã sửa odoo "
    "module sale: thêm computed field, test xanh trên v17.</result>\n</task-notification>",
    'Another Claude session sent a message: <agent-message from="a2"> [Subagent report] '
    "odoo module sale migrated to version 18, tests green </agent-message>",
], ids=["task-notification", "peer-agent-message"])
def test_a_prompt_the_harness_submits_gets_no_hint(tmp_path, prompt):
    """A subagent's report delivered as a prompt is not the user asking for Odoo work, and its
    language is the subagent's, not the user's - no Odoo hint and no language reminder."""
    env = _env(tmp_path)
    ctx = _intent(prompt, _write(tmp_path / "t.jsonl", [_user(prompt)]), env)
    assert ctx == "", f"a harness-submitted prompt was classified as user intent: {ctx!r}"


def test_a_hint_already_in_the_context_is_not_repeated(tmp_path):
    """The second Odoo prompt of a session gets nothing the first one already put in context."""
    env = _env(tmp_path)
    t = _write(tmp_path / "t.jsonl", [_user(ODOO_PROMPT)])
    first = _intent(ODOO_PROMPT, t, env)
    assert first
    _write(t, [_user(ODOO_PROMPT), _context_attachment("UserPromptSubmit", first),
               _user(ODOO_PROMPT)])
    again = _intent(ODOO_PROMPT, t, env)
    assert again == "", f"the same hints were injected a second time: {again!r}"


def test_only_the_blocks_not_yet_in_the_context_are_injected(tmp_path):
    """Per block: an English Odoo prompt put the OSM hints in context; a later non-English prompt
    adds the language reminder alone."""
    env = _env(tmp_path)
    english = "add a computed field to the odoo sale module"
    t = _write(tmp_path / "t.jsonl", [_user(english)])
    first = _intent(english, t, env)
    assert "[OSM]" in first and "[Language]" not in first, first
    _write(t, [_user(english), _context_attachment("UserPromptSubmit", first),
               _user(ODOO_PROMPT)])
    second = _intent(ODOO_PROMPT, t, env)
    assert "[Language]" in second, f"the new block was dropped: {second!r}"
    assert "[OSM]" not in second, f"a block already in context was repeated: {second!r}"


def test_a_hint_said_before_a_compaction_is_said_again(tmp_path):
    """Compaction drops earlier injections from the context, so the hint returns once."""
    env = _env(tmp_path)
    t = _write(tmp_path / "t.jsonl", [_user(ODOO_PROMPT)])
    first = _intent(ODOO_PROMPT, t, env)
    _write(t, [_user(ODOO_PROMPT), _context_attachment("UserPromptSubmit", first),
               _compact_boundary(), _user(ODOO_PROMPT)])
    assert _intent(ODOO_PROMPT, t, env) == first


# --------------------------------------------------------------------------- #
# remind-delegate.sh (PreToolUse)
# --------------------------------------------------------------------------- #
def _run_record(isolate: Path, name: str = "run-r1.json", cursor: str = "n1", **fields) -> Path:
    isolate.mkdir(exist_ok=True)
    rf = isolate / name
    rf.write_text(json.dumps({"status": "NEEDS_NEXT", "cursor": cursor, **fields}),
                  encoding="utf-8")
    return rf


def _active_run_env(tmp_path: Path) -> dict:
    _run_record(tmp_path / "isolate", run_id="r1")
    return _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(tmp_path / "isolate"))


def _delegate(tool: str, transcript: Path, env: dict, **extra) -> str:
    payload = {"hook_event_name": "PreToolUse", "tool_name": tool, "cwd": str(ROOT),
               "tool_input": {"command": "ls"} if tool == "Bash" else {"file_path": "/x.py"},
               "transcript_path": str(transcript), **extra}
    out, _ = _run(DELEGATE_HOOK, payload, env)
    if out is not None:
        # Advisory only: no decision field at all ("defer" stops a -p / SDK run at the call).
        assert "permissionDecision" not in out["hookSpecificOutput"], out
        assert "decision" not in out, out
    return _ctx(out)


def test_the_mid_run_delegate_reminder_is_said_once_per_context(tmp_path):
    """The main agent's next Bash/Edit/Write calls of the same run add nothing once the reminder is
    in context - whichever heavy tool it is."""
    env = _active_run_env(tmp_path)
    drove = [_user("go")] + _acted_on(tmp_path / "isolate" / "run-r1.json", "Bash")
    t = _write(tmp_path / "t.jsonl", drove)
    first = _delegate("Bash", t, env)
    assert "mid-run" in first, "the reminder must still fire on the first heavy call of a run"
    _write(t, drove + [_context_attachment("PreToolUse", first)])
    for tool in ("Bash", "Edit", "Write"):
        assert _delegate(tool, t, env) == "", f"the reminder was repeated on {tool}"
    _write(t, drove + [_context_attachment("PreToolUse", first), _compact_boundary()])
    assert _delegate("Edit", t, env) == first, "after a compaction the reminder returns once"


def test_the_leaf_reminder_is_said_once_per_subagent_context(tmp_path):
    """A role=leaf subagent is reminded once in ITS OWN context, not on every git call."""
    env = _env(tmp_path)
    session = _write(tmp_path / "session.jsonl", [])
    own = _write(tmp_path / "agent.jsonl", [_user("brief")])
    leaf = {"agent_id": "a1", "agent_type": "odoo-frontend-coder",
            "agent_transcript_path": str(own),
            "tool_input": {"command": "git commit -am x"}}
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(ROOT),
               "transcript_path": str(session), **leaf}
    first = _ctx(_run(DELEGATE_HOOK, payload, env)[0])
    assert "role=leaf" in first
    _write(own, [_user("brief"), _context_attachment("PreToolUse", first)])
    again = _ctx(_run(DELEGATE_HOOK, payload, env)[0])
    assert again == "", f"the leaf reminder was repeated in the same context: {again!r}"


def _git_nudge(tmp_path: Path, agent_type: str, tool: str, tool_input: dict, **extra) -> str:
    """The advisory text a subagent gets for one tool call ("" = silent). Checks the contract the
    hook keeps whatever it says: advisory only, no decision field at all."""
    env = _env(tmp_path)
    own = _write(tmp_path / "agent.jsonl", [_user("brief")])
    payload = {"hook_event_name": "PreToolUse", "tool_name": tool, "cwd": str(ROOT),
               "transcript_path": str(_write(tmp_path / "session.jsonl", [])),
               "agent_id": "a1", "agent_type": agent_type, "agent_transcript_path": str(own),
               "tool_input": tool_input, **extra}
    out, _ = _run(DELEGATE_HOOK, payload, env)
    if out is not None:
        assert "permissionDecision" not in out["hookSpecificOutput"], out
        assert "decision" not in out, out
    return _ctx(out)


# A command that runs git however it is spelled: a mutation or a read, with or without `-C <dir>`,
# inside a pipeline, `bash -c` or a substitution, behind an env prefix or an absolute path.
GIT_COMMANDS = [
    "git commit -am x", "git rm old.py", "git -C d add -A", "git -C d status", "git status --short",
    "git log -3", "git diff --stat", "git rev-parse HEAD", "git --no-pager log", "git -c k=v show x",
    "cd d && git stash", "ls | xargs git add", "bash -c 'git reset --hard'", "x=$(git rev-parse HEAD)",
    "GIT_DIR=. git diff", "/usr/bin/git worktree list", "git\tpush origin x",
    # the command word quoted, or the program built as an argv list / call inside an interpreter
    '"git" status', "'git' log -3", "python3 -c \"import subprocess; subprocess.run(['git','status'])\"",
    "python3 -c 'import subprocess; subprocess.check_output([\"git\", \"log\"])'",
    "python3 -c 'import os; os.system(\"git status\")'", "node -e \"require('child_process').execSync('git log')\"",
    # command positions inside a substitution, a subshell, a wrapper or a given command string
    "echo \"$(git status)\"", "echo `git status`", "(cd d && git status)", "env FOO=1 git status",
    "sudo git status", "timeout 5 git fetch", "time git log", "find . -exec git add {} \\;",
    "xargs -I{} sh -c 'git add {}'", "eval \"git status\"", "if git diff --quiet; then echo ok; fi",
    "git status # and a trailing comment", "echo hi\ngit status", "cd d &&\\\n  git status",
    "bash <<'EOF'\ngit status\nEOF",
]
# Commands that merely contain the letters.
NOT_GIT_COMMANDS = [
    "ls /home/me/git/repo", "cd ~/git && ls", "cat digit.txt", "echo gitignore", "python3 -m pytest -q",
    "grep -rn legit src", "git-ops-helper --help", "ls .git/", "mkdir git",
    # git named inside the quoted argument of another command, a comment or a path
    'echo "now git commit it"', 'grep -rn "git status" docs/', "rg 'git log' .",
    "make test # git hooks", "ls ~/git odoo_17.0", "man git", "which git", "command -v git",
    "echo $(date) git status", "echo '$(git status)'", "printf 'git add .\\n' > hook.sh",
    "cat <<'EOF' > notes.md\ngit status\nEOF", "ls | grep git", "cp x ~/git/y",
]


@pytest.mark.parametrize("agent", ["odoo-frontend-coder", "odoo-coder"], ids=["leaf", "node-owner"])
@pytest.mark.parametrize("command", GIT_COMMANDS)
def test_a_leaf_or_node_owner_running_any_git_is_reminded(tmp_path, agent, command):
    """Plugin prose forbids every git command (a mutation and a read alike), so the runtime nudge
    covers every spelling - `git rm`, `git -C <dir> add`, a read like `git -C <dir> status` - for the
    agents that are not git agents: hard leaves AND the node owner."""
    text = _git_nudge(tmp_path, agent, "Bash", {"command": command})
    assert text, (agent, command)


@pytest.mark.parametrize("command", NOT_GIT_COMMANDS)
def test_a_command_that_only_contains_the_letters_git_is_not_reminded(tmp_path, command):
    assert _git_nudge(tmp_path, "odoo-frontend-coder", "Bash", {"command": command}) == ""
    assert _git_nudge(tmp_path, "odoo-coder", "Bash", {"command": command}) == ""


def test_the_node_owner_reminder_names_its_own_role_and_the_door_it_has(tmp_path):
    """A node owner CAN invoke git-ops (a leaf cannot), so its reminder points there; and neither
    launching an agent nor invoking git-ops is nudged for it."""
    text = _git_nudge(tmp_path, "odoo-coder", "Bash", {"command": "git add x"})
    assert "role=node-owner" in text and "role=leaf" not in text
    assert _git_nudge(tmp_path, "odoo-coder", "Agent", {"subagent_type": "odoo-frontend-coder"}) == ""
    assert _git_nudge(tmp_path, "odoo-coder", "Skill", {"skill": "git-toolkit:git-ops"}) == ""


def test_a_hard_leaf_is_still_reminded_on_agent_launch_and_git_ops(tmp_path):
    for tool, tool_input in (("Agent", {"subagent_type": "Explore"}), ("Skill", {"skill": "git-toolkit:git-ops"})):
        text = _git_nudge(tmp_path, "odoo-frontend-coder", tool, tool_input)
        assert "role=leaf" in text, (tool, text)


def test_only_leaf_and_node_owner_agents_are_reminded_about_git(tmp_path):
    """A spawner (role=spawner) and an agent the registry does not know stay silent: the hook never
    guesses a role."""
    assert _git_nudge(tmp_path, "odoo-solution-architect", "Bash", {"command": "git status"}) == ""
    assert _git_nudge(tmp_path, "some-other-plugin:unlisted-agent", "Bash", {"command": "git status"}) == ""


def test_the_main_agent_running_git_is_not_nudged_by_the_git_advisory(tmp_path):
    out, _ = _run(DELEGATE_HOOK, {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(ROOT),
                                  "tool_input": {"command": "git status"}}, _env(tmp_path))
    assert _ctx(out) == ""


# --------------------------------------------------------------------------- #
# drive-continuation.sh (Stop)
# --------------------------------------------------------------------------- #
def _model_text(out: dict | None, event: str) -> str:
    return model_context(out, event)


def _user_text(out: dict | None) -> str:
    """The text of an advisory meant for the USER only: a systemMessage, asserting it is not also
    handed to the model (no additionalContext, which buys the model another turn) and never
    blocks."""
    assert out is not None, "expected an advisory"
    assert "hookSpecificOutput" not in out, f"a user-only advisory reached the model: {out!r}"
    assert "decision" not in out and out.get("continue") is not False, f"advisory blocked: {out!r}"
    return out.get("systemMessage", "")


def _drive(transcript: Path | None, env: dict, stop_hook_active: bool = False, **extra) -> str:
    payload = {"hook_event_name": "Stop", "cwd": str(ROOT), "stop_hook_active": stop_hook_active,
               **extra}
    if transcript is not None:
        payload["transcript_path"] = str(transcript)
    out, _ = _run(DRIVE_HOOK, payload, env)
    return _model_text(out, "Stop")


def test_the_unfinished_run_reminder_is_said_once_per_run_state(tmp_path):
    """Every later turn end with the run on the same node repeats nothing; the run moving to
    another node is news and is said."""
    isolate = tmp_path / "isolate"
    run = _run_record(isolate, run_id="r1")
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(isolate))
    drove = [_user("go")] + _acted_on(run)
    t = _write(tmp_path / "t.jsonl", drove)
    first = _drive(t, env)
    assert "'r1'" in first and "n1" in first
    said = drove + [_context_attachment("Stop", first), _user("more")]
    _write(t, said)
    assert _drive(t, env) == "", "the same reminder was repeated at the next turn end"
    _run_record(isolate, run_id="r1", cursor="n2")     # this session's the plan runner advances it
    _write(t, said + _acted_on(run, "Bash"))
    moved = _drive(t, env)
    assert "n2" in moved, f"a run that moved on must be reminded again: {moved!r}"


def test_the_unfinished_run_reminder_reaches_the_model_and_names_the_record(tmp_path):
    """The reminder is for the model that drives the run: it rides Stop additionalContext (a Stop
    systemMessage never reaches the model, so the run never moved) and names the record to read."""
    isolate = tmp_path / "isolate"
    run = _run_record(isolate, run_id="r1")
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(isolate))
    msg = _drive(_write(tmp_path / "t.jsonl", [_user("go")] + _acted_on(run)), env)
    assert str(run) in msg, msg


def test_a_run_that_moves_on_inside_a_hook_continued_turn_is_reminded_again(tmp_path):
    """stop_hook_active is true on every stop of a turn the reminder already continued. The run
    moving to another node there is still news - the drive goes node after node, not one node per
    human prompt - while the same node is never reminded twice (no endless continuation)."""
    isolate = tmp_path / "isolate"
    run = _run_record(isolate, run_id="r1")
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(isolate))
    drove = [_user("go")] + _acted_on(run)
    t = _write(tmp_path / "t.jsonl", drove)
    first = _drive(t, env)
    assert "n1" in first
    said = drove + [_context_attachment("Stop", first)]
    _write(t, said)
    assert _drive(t, env, stop_hook_active=True) == "", "the same node was reminded twice"
    _run_record(isolate, run_id="r1", cursor="n2")
    _write(t, said + _acted_on(run))
    moved = _drive(t, env, stop_hook_active=True)
    assert "n2" in moved, f"a run that moved on inside a continued turn was not reminded: {moved!r}"


def test_without_a_transcript_a_continued_stop_gets_no_second_reminder(tmp_path):
    """No transcript means no record of what was already said. The reminder then falls back to
    stop_hook_active, so the turn it continued is not continued again, and again."""
    isolate = tmp_path / "isolate"
    _run_record(isolate, run_id="only")
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(isolate))
    assert "'only'" in _drive(None, env), "the first turn end must still be reminded"
    assert _drive(None, env, stop_hook_active=True) == "", "a continued stop was reminded again"


_ATTENDED = {"CLAUDE_CODE_ENTRYPOINT": "cli", "CLAUDE_CODE_SESSION_ATTENDED": "1"}
_HEADLESS = {"CLAUDE_CODE_ENTRYPOINT": "sdk-cli", "CLAUDE_CODE_SESSION_ATTENDED": "0"}


def _task(kind: str, status: str = "running") -> list[dict]:
    return [{"id": "t1", "type": kind, "status": status, "description": "node n1"}]


@pytest.mark.parametrize("surface", [_ATTENDED, _HEADLESS], ids=["attended", "headless"])
def test_a_turn_end_that_waits_for_a_dispatched_agent_gets_no_reminder(tmp_path, surface):
    """The main agent ends its turn to receive a dispatched agent's report: its completion wakes the
    session on every surface, so the run is not abandoned and the model must not be told to advance
    it while that node is still in flight. A finished task no longer mutes it."""
    isolate = tmp_path / "isolate"
    run = _run_record(isolate, run_id="r1")
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(isolate), **surface)
    t = _write(tmp_path / "t.jsonl", [_user("go")] + _acted_on(run))
    assert _drive(t, env, background_tasks=_task("subagent")) == "", "reminded mid-dispatch"
    assert "'r1'" in _drive(t, env, background_tasks=_task("subagent", "completed"))


def test_a_background_shell_mutes_the_reminder_only_where_it_wakes_the_session(tmp_path):
    """An attended session is woken when a background shell finishes, so ending a turn on one is a
    wait. A headless (`claude -p` / SDK) session is woken by nothing a shell does - and a shell that
    never ends (a dev server, a Monitor watch) would otherwise silence the reminder for the whole
    session, leaving the run NEEDS_NEXT."""
    isolate = tmp_path / "isolate"
    run = _run_record(isolate, run_id="r1")
    t = _write(tmp_path / "t.jsonl", [_user("go")] + _acted_on(run))
    attended = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(isolate), **_ATTENDED)
    assert _drive(t, attended, background_tasks=_task("shell")) == ""
    headless = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(isolate), **_HEADLESS)
    assert "'r1'" in _drive(t, headless, background_tasks=_task("shell")), (
        "a background shell muted the reminder in a session it can never wake"
    )


def test_a_run_record_without_run_id_is_named_by_its_file(tmp_path):
    """The reminder names WHICH run is unfinished; a record without run_id is named by its file
    (run-<id>.json), never as '?'."""
    isolate = tmp_path / "isolate"
    run = _run_record(isolate, "run-shopfloor-20260901-e822.json")
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(isolate))
    msg = _drive(_write(tmp_path / "t.jsonl", _acted_on(run)), env)
    assert "'shopfloor-20260901-e822'" in msg, msg


# --------------------------------------------------------------------------- #
# Run-scoped advisories follow the run THIS session drives
# --------------------------------------------------------------------------- #
def test_a_run_another_session_left_does_not_make_this_session_mid_run(tmp_path):
    """A NEEDS_NEXT record in the state dir that this session never acted on - another session's,
    or an old one with no session identity at all - neither nudges this session's tool calls nor
    reminds it at turn end."""
    isolate = tmp_path / "isolate"
    _run_record(isolate, run_id="old")                 # an old record: no session field, nothing
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(isolate))
    t = _write(tmp_path / "t.jsonl", [_user("fix the README typo")])
    assert _delegate("Bash", t, env) == "", "another session's run made this one 'mid-run'"
    assert _drive(t, env) == "", "this session was reminded of a run it does not drive"


def _age(path: Path, seconds: int) -> Path:
    t = time.time() - seconds
    os.utime(path, (t, t))
    return path


def test_a_run_resumed_in_this_session_becomes_its_run(tmp_path):
    """A run paused yesterday: reading its record here (intake's active-run check, the plan runner
    re-entering) does not adopt it; the plan runner's first write here does."""
    isolate = tmp_path / "isolate"
    run = _age(_run_record(isolate, run_id="paused"), 86400)
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(isolate))
    read = [_user("resume the paused run")] + _acted_on(run, "Read")
    t = _write(tmp_path / "t.jsonl", read)
    assert _drive(t, env) == "", "reading another session's record made it this session's run"
    assert _delegate("Edit", t, env) == ""
    _run_record(isolate, run_id="paused", cursor="n2")  # the plan runner persists RUNNING here
    _write(t, read + _acted_on(run))
    assert "'paused'" in _drive(t, env), "a run resumed here was not treated as this session's"
    assert "mid-run" in _delegate("Edit", t, env)


def test_a_run_another_session_took_over_is_no_longer_this_sessions(tmp_path):
    """This session drove the run, then another session resumed it and wrote the record: the
    reminders follow the run to that session and stop here."""
    isolate = tmp_path / "isolate"
    run = _run_record(isolate, run_id="moved")
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(isolate))
    t = _write(tmp_path / "t.jsonl", [_user("go")] + _acted_on(run))
    assert "'moved'" in _drive(t, env)
    later = time.time() + 600                          # the other session's write, after ours
    os.utime(run, (later, later))
    assert _drive(t, env) == "", "a run another session took over still reminded this one"
    assert _delegate("Bash", t, env) == ""


def test_the_reminder_names_this_sessions_run_beside_a_stale_one(tmp_path):
    """One run driven here, one left NEEDS_NEXT by another session: the reminder names this
    session's run instead of going silent on two candidates."""
    isolate = tmp_path / "isolate"
    _age(_run_record(isolate, "run-stale.json", run_id="stale"), 86400)
    mine = _run_record(isolate, "run-mine.json", run_id="mine")
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(isolate))
    msg = _drive(_write(tmp_path / "t.jsonl", _acted_on(mine)), env)
    assert "'mine'" in msg and "'stale'" not in msg, msg


def test_a_stale_run_this_session_only_read_does_not_hide_the_one_it_drives(tmp_path):
    """odoo-intake's active-run check reads the stale record, the user starts a fresh run: the
    reminder names the fresh run - the read neither adopts the stale one nor makes it ambiguous."""
    isolate = tmp_path / "isolate"
    stale = _age(_run_record(isolate, "run-stale.json", run_id="stale"), 86400)
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(isolate))
    lines = [_user("plan the feature")] + _acted_on(stale, "Read")
    fresh = _run_record(isolate, "run-fresh.json", run_id="fresh")
    msg = _drive(_write(tmp_path / "t.jsonl", lines + _acted_on(fresh)), env)
    assert "'fresh'" in msg and "'stale'" not in msg, msg


def test_of_two_runs_this_session_drives_the_one_written_last_is_named(tmp_path):
    """Two runs driven here: the reminder names the one this session wrote last instead of going
    silent on two candidates."""
    isolate = tmp_path / "isolate"
    first = _run_record(isolate, "run-first.json", run_id="first")
    lines = _acted_on(first)
    _age(first, 120)
    lines = [_dump({**json.loads(l), "timestamp": datetime.fromtimestamp(
        os.stat(first).st_mtime, timezone.utc).isoformat().replace("+00:00", "Z")}) for l in lines]
    second = _run_record(isolate, "run-second.json", run_id="second")
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(isolate))
    msg = _drive(_write(tmp_path / "t.jsonl", lines + _acted_on(second)), env)
    assert "'second'" in msg and "'first'" not in msg, msg


def test_a_run_written_through_a_composed_path_is_adopted(tmp_path):
    """the plan runner often composes the record's path from the run id in a script
    (`p = f"{iso}/run-{rid}.json"`), so the call names the run id, never the file name. That write
    makes the run this session's all the same."""
    isolate = tmp_path / "isolate"
    run = _run_record(isolate, "run-indep-20260919-b7k2.json", run_id="indep-20260919-b7k2")
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(isolate))
    tid = "toolu_composed"
    cmd = (f"python3 - <<'PY'\nrid='indep-20260919-b7k2'\np=f'{isolate}/run-{{rid}}.json'\n"
           "PY")
    lines = [_dump({"type": "assistant", "timestamp": _now(), "message": {
                 "role": "assistant", "content": [{"type": "tool_use", "id": tid,
                                                   "name": "Bash", "input": {"command": cmd}}]}}),
             _dump({"type": "user", "timestamp": _now(), "message": {"role": "user", "content": [
                 {"type": "tool_result", "tool_use_id": tid, "content": "ok"}]}})]
    assert "run-indep-20260919-b7k2.json" not in cmd
    msg = _drive(_write(tmp_path / "t.jsonl", lines), env)
    assert "'indep-20260919-b7k2'" in msg, f"a write through a composed path was not adopted: {msg!r}"
    assert run.exists()


@pytest.mark.parametrize("transcript", ["missing", "unreadable"])
def test_when_ownership_cannot_be_told_the_advisories_keep_their_older_rule(tmp_path, transcript):
    """No readable transcript means it cannot be told whose run a record is. The advisories then
    behave as before ownership existed - one NEEDS_NEXT record is the run - instead of going
    silent on a run the session may well be driving."""
    isolate = tmp_path / "isolate"
    _run_record(isolate, run_id="only")
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(isolate))
    t = tmp_path / "t.jsonl"
    if transcript == "unreadable":
        _write(t, [_user("go")])
        t.chmod(0)
        if os.access(t, os.R_OK):
            pytest.skip("running as a user that reads any file")
    assert "'only'" in _drive(t, env)
    assert "mid-run" in _delegate("Bash", t, env)


# --------------------------------------------------------------------------- #
# enforce-teardown.sh (Stop) - browser advisory and run time
# --------------------------------------------------------------------------- #
def _declared_timeout(event: str, script: str) -> float:
    hooks = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))["hooks"][event]
    for group in hooks:
        for h in group["hooks"]:
            if h["command"].endswith(f'/hooks/{script}"'):
                return float(h["timeout"])
    raise AssertionError(f"{script} is not registered under {event}")


def _teardown(event: str, transcript: Path, env: dict, timeout: float = 120):
    payload = {"hook_event_name": event, "stop_hook_active": False, "cwd": str(ROOT),
               "transcript_path": str(transcript), "last_assistant_message": "done"}
    if event == "SubagentStop":
        payload.update({"agent_transcript_path": str(transcript), "agent_id": "a1"})
    return _run(TEARDOWN_HOOK, payload, env, timeout=timeout)


def test_the_browser_advisory_is_said_once_per_finding(tmp_path):
    """A page the main agent keeps open across turns is reported once, not at every turn end; a
    new finding (another page opened) is said."""
    env = _env(tmp_path)
    page = _tool_use("t1", "mcp__chrome-devtools__new_page", {"url": "http://x/odoo"})
    t = _write(tmp_path / "t.jsonl", [_user("look"), page, _tool_result("t1", "ok")])
    out, _ = _teardown("Stop", t, env)
    first = _user_text(out)
    assert "new_page" in first
    base = [_user("look"), page, _tool_result("t1", "ok"),
            _system_message_attachment("Stop", first)]
    _write(t, base + [_user("next")])
    out, _ = _teardown("Stop", t, env)
    assert out is None, f"the same browser finding was repeated: {out!r}"
    page2 = _tool_use("t2", "mcp__chrome-devtools__new_page", {"url": "http://x/b"})
    _write(t, base + [page2, _tool_result("t2", "ok")])
    out, _ = _teardown("Stop", t, env)
    assert "2 new_page" in _user_text(out), out


def test_the_main_sessions_browser_advisory_is_for_the_user_only(tmp_path):
    """The main session often leaves a page open on purpose for the user: the finding is a line on
    the user's display (systemMessage), never handed to the model as a reason for another turn and
    never a block."""
    env = _env(tmp_path)
    page = _tool_use("t1", "mcp__chrome-devtools__new_page", {"url": "http://x/odoo"})
    t = _write(tmp_path / "t.jsonl", [_user("look"), page, _tool_result("t1", "ok")])
    assert "new_page" in _user_text(_teardown("Stop", t, env)[0])


def test_a_subagents_browser_advisory_reaches_it_with_what_its_caller_receives(tmp_path):
    """Only the subagent that drove a page can still close it before its dispatch ends, so the
    finding rides the channel it reads, and says that its caller receives the message its extra
    turn ends on, in place of the report it stopped with."""
    env = _env(tmp_path)
    page = _tool_use("t1", "mcp__chrome-devtools__new_page", {"url": "http://x/odoo"})
    t = _write(tmp_path / "t.jsonl", [_user("look"), page, _tool_result("t1", "ok")])
    msg = _model_text(_teardown("SubagentStop", t, env)[0], "SubagentStop")
    assert "new_page" in msg and "repeating your complete report" in msg, msg


def _long_session(path: Path, calls: int) -> Path:
    """A long main session: `calls` Bash calls with their results, then one chrome-devtools page
    left open (so the hook has an advisory to deliver)."""
    lines = [_user("start")]
    for i in range(calls):
        tid = f"toolu_{i:06d}"
        lines.append(_tool_use(tid, "Bash", {"command": f"echo step {i}"}))
        lines.append(_tool_result(tid, f"step {i} output " + "x" * 200))
    lines.append(_tool_use("toolu_page", "mcp__chrome-devtools__new_page", {"url": "http://x"}))
    lines.append(_tool_result("toolu_page", "ok"))
    return _write(path, lines)


@pytest.mark.parametrize("event", ["Stop", "SubagentStop"])
def test_teardown_finishes_well_inside_its_timeout_on_a_long_session(tmp_path, event):
    """With thousands of tool calls in the transcript, the teardown hook still delivers its
    advisory in a fraction of the timeout hooks.json gives it - a hook the harness cancels never
    delivers anything and stalls the turn end for the full timeout."""
    env = _env(tmp_path)
    t = _long_session(tmp_path / "t.jsonl", calls=6000)
    budget = _declared_timeout(event, "enforce-teardown.sh")
    out, elapsed = _teardown(event, t, env, timeout=budget * 10)
    text = _user_text(out) if event == "Stop" else _model_text(out, event)
    assert "new_page" in text, out
    assert elapsed < budget / 2, (
        f"enforce-teardown.sh took {elapsed:.1f}s on {event} with 6000 tool calls; hooks.json "
        f"gives it {budget:.0f}s, and it must finish well inside that")


# --------------------------------------------------------------------------- #
# advice-once.sh on a host without tac (stock macOS) or without jq
# --------------------------------------------------------------------------- #
ADVICE_LIB = HOOKS / "advice-once.sh"


def _lib(call: str, *args: str, path: str | None = None) -> str:
    env = dict(os.environ)
    if path:
        env["PATH"] = path
    proc = subprocess.run(["bash", "-c", f'. "$0"; {call}', str(ADVICE_LIB), *args],
                          capture_output=True, text=True, env=env, timeout=30)
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


@pytest.mark.parametrize("tac", ["with-tac", "without-tac"])
def test_the_context_window_starts_at_the_last_compaction_with_or_without_tac(tmp_path, tac,
                                                                              path_farm):
    """Advice said before the last compaction is out of the context; advice said after it is in -
    on a host with tac (read backwards) and on one without it (read forwards)."""
    if tac == "with-tac" and shutil.which("tac") is None:
        pytest.skip("no tac on this host")
    path = farm_path(path_farm(drop=("tac",))) if tac == "without-tac" else None
    t = _write(tmp_path / "t.jsonl", [
        _context_attachment("UserPromptSubmit", "[A] said before the first compaction"),
        _compact_boundary(),
        _context_attachment("UserPromptSubmit", "[B] said between the compactions"),
        _compact_boundary(),
        _context_attachment("UserPromptSubmit", "[C] said after the last compaction"),
    ])
    out = _lib('_advice_unseen "$1" "$2" "$3" "$4"', str(t), "[A] said before the first compaction",
               "[B] said between the compactions", "[C] said after the last compaction", path=path)
    assert out.split() == ["0", "1"], f"only [C] is in the current context window: {out!r}"


def test_the_context_window_is_read_from_the_end_of_a_long_transcript_without_tac(tmp_path, path_farm):
    """On a host without tac (stock macOS) the window after the last compaction still costs the
    window, not the transcript: grep is never handed the whole file, and the answer is the same.
    grep is wrapped to count the files it is given, so the rule holds on a fast host too."""
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    scanned = tmp_path / "grep-bytes"
    scanned.write_text("", encoding="utf-8")
    (stubs / "grep").write_text(
        '#!/bin/sh\nfor a; do [ -f "$a" ] && wc -c <"$a" >>"' + str(scanned) + '"; done\n'
        f'exec {shutil.which("grep")} "$@"\n', encoding="utf-8")
    (stubs / "grep").chmod(0o755)
    filler = [_context_attachment("UserPromptSubmit", f"filler {i} " + "x" * 6000) for i in range(12000)]
    t = _write(tmp_path / "t.jsonl", [
        _context_attachment("UserPromptSubmit", "[A] said before the compaction"), *filler,
        _compact_boundary(),
        _context_attachment("UserPromptSubmit", "[C] said after the compaction"),
    ])
    path = farm_path(path_farm(drop=("tac",)), stubs)
    out = _lib('_advice_unseen "$1" "$2" "$3"', str(t), "[A] said before the compaction",
               "[C] said after the compaction", path=path)
    assert out.split() == ["0"], f"only [C] is in the current context window: {out!r}"
    whole = max([int(n) for n in scanned.read_text(encoding="utf-8").split()] or [0])
    assert whole < 1_000_000, f"grep was handed a {whole} byte transcript from its start"


def test_a_claim_is_won_by_exactly_one_of_many_concurrent_callers_and_the_window_id_counts_compactions(tmp_path):
    """`_advice_claim` is the one atomic step that keeps an advisory to one copy when the hooks of
    one turn run at the same time; the marker directory is keyed by the compaction count."""
    marks = tmp_path / "marks"
    script = f'. "{ADVICE_LIB}"; _advice_claim "{marks}" same && echo won'
    procs = [subprocess.Popen(["bash", "-c", script], stdout=subprocess.PIPE, text=True) for _ in range(12)]
    outs = [p.communicate(timeout=30)[0] for p in procs]
    assert sum(o.strip() == "won" for o in outs) == 1
    assert _lib('_advice_claim "$1" other && echo won', str(marks)).strip() == "won", "another name is its own claim"
    # A directory that cannot be made is not a lost claim: the caller falls back to the transcript.
    blocker = tmp_path / "file"
    blocker.write_text("x", encoding="utf-8")
    assert _lib('_advice_claim "$1" n && echo won', str(blocker / "sub")).strip() == "won"

    t = _write(tmp_path / "t.jsonl", [_context_attachment("PreToolUse", "a")])
    assert _lib('_advice_window_id "$1"', str(t)).strip() == "0"
    _write(t, [_context_attachment("PreToolUse", "a"), _compact_boundary(), _compact_boundary()])
    assert _lib('_advice_window_id "$1"', str(t)).strip() == "2"
    assert _lib('_advice_window_id "$1"', str(tmp_path / "missing")).strip() == "0"


@pytest.mark.parametrize("jq", ["with-jq", "without-jq"])
def test_advice_text_is_matched_as_the_harness_stores_it_with_or_without_jq(tmp_path, jq,
                                                                             path_farm):
    """An advisory with quotes, a backslash, a line break and non-ASCII text is found in the
    transcript exactly as the harness stores it (JSON-escaped once, raw UTF-8) - jq or not."""
    path = farm_path(path_farm(drop=("jq",))) if jq == "without-jq" else None
    text = 'You are "leaf" - a\\b path\nsecond line: tiếng Việt'
    t = _write(tmp_path / "t.jsonl", [_context_attachment("PreToolUse", text)])
    assert _lib('_advice_json_escape "$1"', text, path=path).rstrip("\n") == json.dumps(
        text, ensure_ascii=False)[1:-1]
    assert _lib('_advice_unseen "$1" "$2"', str(t), text, path=path) == "", (
        "advice already in the transcript was reported unseen")
