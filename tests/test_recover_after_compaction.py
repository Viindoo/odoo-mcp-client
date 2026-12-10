"""Behaviour tests for the compaction pair: steer-compaction.sh (PreCompact) records what the
next window needs, recover-after-compaction.sh (SessionStart, source compact) emits the notice.

The notice is built from facts: the plugin instruction files the session's main agent Read and
the run it owns (with its autonomy). They come from the per-session state file, else from the
transcript, else the notice is its two fixed sentences alone. Both hooks exit 0 on any input and
speak only when they should.
"""
import json
import os
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "odoo-ai-agents"
HOOKS = PLUGIN / "hooks"
RECOVER = HOOKS / "recover-after-compaction.sh"
STEER = HOOKS / "steer-compaction.sh"
HOOKS_JSON = HOOKS / "hooks.json"
HARNESS_CUT = 10000

# The fixed sentences of the notice (the facts sit between them).
HEAD = ("[odoo-ai-agents] The context was compacted. Skills invoked before it are attached again after "
        "the summary; one cut short there is read in full from its path. Files read by path are not "
        "restored.")
TAIL = ("A lease, instance handle, worktree or open page the summary names is still held: release it "
        "through the owning skill when the run ends. A limit the human stated applies as the summary "
        "quotes it.")

needs_jq = pytest.mark.skipif(shutil.which("jq") is None, reason="the state and the notice facts need jq")


def _env(tmp_path, **extra):
    e = dict(os.environ)
    for var in ("ODOO_AI_HOME", "ODOO_AI_PROJECT_DIR", "ODOO_AI_WORKTREE_DIR"):
        e.pop(var, None)
    e.update({"HOME": str(tmp_path / "home"), "ODOO_AI_HOME": str(tmp_path / "state"),
              "CLAUDE_PLUGIN_ROOT": str(PLUGIN)})
    e.update(extra)
    return e


def _run(hook, stdin_text, env=None):
    return subprocess.run(["bash", str(hook)], input=stdin_text, capture_output=True, text=True,
                          timeout=30, env=env)


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _read_call(path, tid, error=False):
    """The main agent's Read of `path`, and its result (an error when `error`)."""
    call = {"type": "assistant", "timestamp": _now(), "message": {
        "role": "assistant", "content": [
            {"type": "tool_use", "id": tid, "name": "Read", "input": {"file_path": str(path)}}]}}
    result = {"type": "user", "timestamp": _now(), "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": tid, "content": "no such file" if error else "text",
         **({"is_error": True} if error else {})}]}}
    return [json.dumps(call), json.dumps(result)]


def _bash_call(command, tid, cwd=None, error=False):
    """The main agent's Bash call running `command` (from `cwd` when given), and its result."""
    call = {"type": "assistant", "timestamp": _now(), **({"cwd": str(cwd)} if cwd else {}),
            "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": tid, "name": "Bash", "input": {"command": command}}]}}
    result = {"type": "user", "timestamp": _now(), "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": tid, "content": "out",
         **({"is_error": True} if error else {})}]}}
    return [json.dumps(call), json.dumps(result)]


def _reads(*paths):
    out = []
    for i, p in enumerate(paths):
        out += _read_call(p, f"toolu_r{i}")
    return out


def _skill_call(name, tid):
    """A Skill invocation: the notice no longer names skills, so these only prove it stays out."""
    return json.dumps({"type": "assistant", "timestamp": _now(), "message": {
        "role": "assistant", "content": [
            {"type": "tool_use", "id": tid, "name": "Skill", "input": {"skill": name}}]}})


def _transcript(tmp_path, lines, name="t.jsonl"):
    p = tmp_path / name
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def _payload(source="compact", **extra):
    return json.dumps({"hook_event_name": "SessionStart", "source": source, **extra})


def _notice(proc):
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert len(lines) == 1
    out = json.loads(lines[0])["hookSpecificOutput"]
    assert out["hookEventName"] == "SessionStart"
    assert len(proc.stdout) < HARNESS_CUT
    return out["additionalContext"]


def _owned_run(tmp_path, run_id="r42", cursor="n2", approach="odoo-test-writing", kind="skill",
               autonomy=None):
    """A run record this session wrote last: a tool call naming it, stamped around the write."""
    isolate = tmp_path / "isolate"
    isolate.mkdir(exist_ok=True)
    rf = isolate / f"run-{run_id}.json"
    call = {"type": "assistant", "timestamp": _now(), "message": {"role": "assistant", "content": [
        {"type": "tool_use", "id": "toolu_w", "name": "Bash", "input": {"command": f"echo > {rf}"}}]}}
    rf.write_text(json.dumps({
        "run_id": run_id, "status": "NEEDS_NEXT", "cursor": cursor,
        **({"autonomy": autonomy} if autonomy is not None else {}),
        "nodes": [{"id": "n1", "approach": "odoo-coding", "approach_kind": "skill"},
                  {"id": cursor, "approach": approach, "approach_kind": kind}]}), encoding="utf-8")
    time.sleep(0.05)
    result = {"type": "user", "timestamp": _now(), "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": "toolu_w", "content": "ok"}]}}
    return rf, [json.dumps(call), json.dumps(result)]


# --------------------------------------------------------------------------- registration

def test_recovery_is_registered_for_the_compact_source_only_and_steering_for_pre_compact():
    hooks = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))["hooks"]
    start = hooks["SessionStart"]
    mine = [e for e in start if any("recover-after-compaction.sh" in h["command"] for h in e["hooks"])]
    assert len(mine) == 1 and mine[0].get("matcher") == "compact"
    assert [e for e in start if "matcher" in e] == mine
    pre = [h["command"] for e in hooks["PreCompact"] for h in e["hooks"]]
    assert len(pre) == 1 and "steer-compaction.sh" in pre[0]


# --------------------------------------------------------------------------- recovery notice

def test_a_session_with_no_facts_gets_the_two_fixed_sentences_alone(tmp_path):
    ctx = _notice(_run(RECOVER, _payload(), _env(tmp_path)))
    assert ctx == f"{HEAD} {TAIL}"


@pytest.mark.parametrize("source", ["startup", "resume", "clear", "fork"])
def test_other_session_sources_get_no_notice(source, tmp_path):
    r = _run(RECOVER, _payload(source), _env(tmp_path))
    assert r.returncode == 0 and r.stdout == ""


@pytest.mark.parametrize("stdin_text", ["", "{not json", "not json at all"])
def test_empty_or_malformed_input_never_blocks_the_session(stdin_text, tmp_path):
    for hook in (RECOVER, STEER):
        r = _run(hook, stdin_text, _env(tmp_path))
        assert r.returncode == 0
    assert _run(RECOVER, stdin_text, _env(tmp_path)).stdout == ""


@needs_jq
def test_the_notice_lists_the_plugin_files_the_main_agent_read_each_once_most_recent_last(tmp_path):
    a, b, c = (PLUGIN / "snippets" / "dispatch-brief.md", PLUGIN / "skills" / "odoo-coding" / "SKILL.md",
               PLUGIN / "docs" / "authoring-skills-and-agents.md")
    t = _transcript(tmp_path, _reads(a, b, c, a))
    ctx = _notice(_run(RECOVER, _payload(session_id="s-files", transcript_path=str(t)), _env(tmp_path)))
    assert ctx == (f"{HEAD} Plugin instruction files this session had read: {b}, {c}, {a}. "
                   f"Read one again before the next step it governs. {TAIL}")


@needs_jq
def test_the_notice_never_tells_the_agent_to_invoke_a_skill_again(tmp_path):
    t = _transcript(tmp_path, [_skill_call("odoo-ai-agents:odoo-coding", "a"),
                               _skill_call("git-toolkit:git-ops", "b")])
    ctx = _notice(_run(RECOVER, _payload(session_id="s-sk", transcript_path=str(t)), _env(tmp_path)))
    assert ctx == f"{HEAD} {TAIL}"
    assert "odoo-coding" not in ctx and "git-ops" not in ctx


@needs_jq
def test_only_plugin_instruction_files_that_were_read_successfully_are_listed(tmp_path):
    ok = PLUGIN / "agents" / "odoo-coder.md"
    gone = PLUGIN / "snippets" / "missing.md"
    lines = [
        *_read_call(ok, "t-ok"),
        *_read_call(gone, "t-gone", error=True),                      # the Read failed
        *_read_call(PLUGIN / "hooks" / "advice-once.sh", "t-hook"),    # not an instruction directory
        *_read_call(PLUGIN / "scripts" / "lib" / "allocator.py", "t-py"),
        *_read_call(PLUGIN / "snippets" / ".." / "hooks" / "x.md", "t-dots"),
        *_read_call(tmp_path / "notes" / "snippets" / "a.md", "t-elsewhere"),
        *_read_call(PLUGIN.parent / "git-toolkit" / "snippets" / "git-safety-contract.md", "t-git"),
        *_read_call(PLUGIN.parent / "other-plugin" / "snippets" / "x.md", "t-other"),
        json.dumps({"type": "assistant", "isSidechain": True, "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": "t-side", "name": "Read",
             "input": {"file_path": str(PLUGIN / "workflows" / "side.workflow.yaml")}}]}}),
    ]
    t = _transcript(tmp_path, lines)
    ctx = _notice(_run(RECOVER, _payload(session_id="s-filter", transcript_path=str(t)), _env(tmp_path)))
    git_file = PLUGIN.parent / "git-toolkit" / "snippets" / "git-safety-contract.md"
    assert f"had read: {ok}, {git_file}. " in ctx


@needs_jq
def test_a_plugin_cache_layout_lists_this_plugin_and_the_git_toolkit_of_any_version(tmp_path):
    cache = tmp_path / "cache" / "market"
    (cache / "odoo-ai-agents").mkdir(parents=True)
    root = cache / "odoo-ai-agents" / "9.9.9"
    root.symlink_to(PLUGIN)
    mine = root / "commands" / "odoo-run-brl.md"
    git = cache / "git-toolkit" / "0.4.2" / "skills" / "git-ops" / "SKILL.md"
    other = cache / "odoo-semantic-mcp" / "1.0.0" / "commands" / "connect.md"
    t = _transcript(tmp_path, _reads(mine, git, other))
    env = _env(tmp_path, CLAUDE_PLUGIN_ROOT=str(root))
    ctx = _notice(_run(RECOVER, _payload(session_id="s-cache", transcript_path=str(t)), env))
    assert f"had read: {mine}, {git}. " in ctx


@needs_jq
def test_a_plugin_file_is_listed_wherever_the_plugin_tree_lives(tmp_path):
    other_version = tmp_path / "cache" / "market" / "odoo-ai-agents" / "1.2.3" / "snippets" / "x.md"
    checkout = tmp_path / "elsewhere" / "src" / "plugins" / "odoo-ai-agents" / "skills" / "y" / "SKILL.md"
    git_checkout = tmp_path / "elsewhere" / "src" / "plugins" / "git-toolkit" / "snippets" / "z.md"
    git_cached = tmp_path / "cache" / "market" / "git-toolkit" / "abc1234" / "agents" / "a.md"
    not_ours = tmp_path / "elsewhere" / "src" / "plugins" / "odoo-semantic-mcp" / "commands" / "c.md"
    not_instruction = tmp_path / "elsewhere" / "src" / "plugins" / "odoo-ai-agents" / "hooks" / "h.sh"
    t = _transcript(tmp_path, _reads(other_version, checkout, git_checkout, git_cached, not_ours, not_instruction))
    ctx = _notice(_run(RECOVER, _payload(session_id="s-where", transcript_path=str(t)), _env(tmp_path)))
    assert f"had read: {other_version}, {checkout}, {git_checkout}, {git_cached}. " in ctx


@needs_jq
def test_the_same_instruction_file_read_from_two_locations_is_listed_once_at_its_latest_path(tmp_path):
    cached = tmp_path / "cache" / "market" / "odoo-ai-agents" / "1.0.0" / "snippets" / "x.md"
    checkout = tmp_path / "src" / "plugins" / "odoo-ai-agents" / "snippets" / "x.md"
    running = PLUGIN / "snippets" / "x.md"
    other = PLUGIN / "docs" / "d.md"
    t = _transcript(tmp_path, _reads(cached, other, checkout, running, cached))
    ctx = _notice(_run(RECOVER, _payload(session_id="s-dup", transcript_path=str(t)), _env(tmp_path)))
    assert f"had read: {other}, {cached}. " in ctx
    assert str(checkout) not in ctx and str(running) not in ctx


@needs_jq
def test_a_file_printed_through_a_bash_read_command_is_listed_like_a_read(tmp_path):
    names = ["cat", "head -n 20", "tail -5", "nl -ba", "sed -n 1,40p", "less"]
    files = [PLUGIN / "snippets" / f"b{i}.md" for i in range(len(names))]
    lines = []
    for i, (n, f) in enumerate(zip(names, files)):
        lines += _bash_call(f"{n} {f}", f"b{i}")
    lines += _bash_call(f"cat '{PLUGIN / 'docs' / 'quoted.md'}' | head -3", "bq")
    t = _transcript(tmp_path, lines)
    ctx = _notice(_run(RECOVER, _payload(session_id="s-bash", transcript_path=str(t)), _env(tmp_path)))
    for f in [*files, PLUGIN / "docs" / "quoted.md"]:
        assert str(f) in ctx


@needs_jq
def test_a_relative_path_in_a_bash_read_is_resolved_against_the_working_directory(tmp_path):
    work = tmp_path / "work"
    lines = [
        *_bash_call("cat plugins/odoo-ai-agents/snippets/rel.md", "r1", cwd=work),
        *_bash_call("cat plugins/odoo-ai-agents/snippets/nocwd.md", "r2"),
        *_bash_call(f"cd {work}/plugins/git-toolkit && head -5 skills/g/SKILL.md", "r3", cwd=tmp_path),
        *_bash_call("cd ../other && cat snippets/up.md", "r4"),
    ]
    t = _transcript(tmp_path, lines)
    ctx = _notice(_run(RECOVER, _payload(session_id="s-rel", transcript_path=str(t)), _env(tmp_path)))
    assert f"had read: {work}/plugins/odoo-ai-agents/snippets/rel.md, {work}/plugins/git-toolkit/skills/g/SKILL.md. " in ctx
    assert "nocwd.md" not in ctx and "up.md" not in ctx


@needs_jq
def test_a_bash_command_that_only_writes_lists_or_searches_a_file_does_not_list_it(tmp_path):
    d = PLUGIN / "snippets"
    lines = [
        *_bash_call(f"cat {d}/failed.md", "f1", error=True),
        *_bash_call(f"echo hi > {d}/w1.md", "w1"),
        *_bash_call(f"cat {d}/src.md > {d}/w2.md", "w2"),
        *_bash_call(f"cat <<EOF >> {d}/w3.md\ntext\nEOF", "w3"),
        *_bash_call(f"sed -n -i s/a/b/p {d}/e1.md", "e1"),
        *_bash_call(f"ls {d}/l1.md; wc -c {d}/l2.md; grep -l x {d}/l3.md; git add {d}/l4.md", "l1"),
        *_bash_call(f"cat $ROOT/plugins/odoo-ai-agents/snippets/v1.md {d}/g*.md \"{d}/sp ace.md\"", "v1",
                    cwd=tmp_path),
        *_bash_call(f"python3 -c 'open(\"{d}/py.md\")'", "py"),
    ]
    t = _transcript(tmp_path, lines)
    ctx = _notice(_run(RECOVER, _payload(session_id="s-nobash", transcript_path=str(t)), _env(tmp_path)))
    assert ctx == f"{HEAD} Plugin instruction files this session had read: {d}/src.md. Read one again before the next step it governs. {TAIL}"


@needs_jq
def test_the_file_list_is_capped_to_the_most_recent_and_the_notice_stays_under_the_cut(tmp_path):
    t = _transcript(tmp_path, _reads(*[PLUGIN / "snippets" / f"s{i}.md" for i in range(300)]))
    ctx = _notice(_run(RECOVER, _payload(session_id="s-big", transcript_path=str(t)), _env(tmp_path)))
    assert "s299.md" in ctx and "s279.md" not in ctx and "s280.md" in ctx
    assert ctx.count("snippets/s") == 20


@needs_jq
def test_the_run_this_session_owns_is_named_with_its_node_approach_and_autonomy(tmp_path):
    rf, run_lines = _owned_run(tmp_path, autonomy="unattended")
    t = _transcript(tmp_path, run_lines)
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(tmp_path / "isolate"))
    ctx = _notice(_run(RECOVER, _payload(session_id="s-run", transcript_path=str(t), cwd=str(tmp_path)), env))
    assert ctx == (f"{HEAD} Run in progress: r42 at {rf}, node n2 (odoo-test-writing), autonomy unattended - "
                   f"read the run file before the next step. {TAIL}")


@needs_jq
def test_a_run_file_without_autonomy_leaves_that_part_of_the_sentence_out(tmp_path):
    rf, run_lines = _owned_run(tmp_path)
    t = _transcript(tmp_path, run_lines)
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(tmp_path / "isolate"))
    ctx = _notice(_run(RECOVER, _payload(session_id="s-noauto", transcript_path=str(t), cwd=str(tmp_path)), env))
    assert f"Run in progress: r42 at {rf}, node n2 (odoo-test-writing) - read the run file" in ctx
    assert "autonomy" not in ctx


@needs_jq
def test_files_and_run_are_both_named_and_the_skill_of_the_node_is_not_asked_for_again(tmp_path):
    rf, run_lines = _owned_run(tmp_path, cursor="n2", approach="odoo-code-reviewer", kind="agent",
                               autonomy="auto")
    f = PLUGIN / "snippets" / "planning-gate-contract.md"
    t = _transcript(tmp_path, [_skill_call("odoo-ai-agents:odoo-coding", "a"), *_reads(f), *run_lines])
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(tmp_path / "isolate"))
    ctx = _notice(_run(RECOVER, _payload(session_id="s-both", transcript_path=str(t), cwd=str(tmp_path)), env))
    assert ctx == (f"{HEAD} Plugin instruction files this session had read: {f}. Read one again before the "
                   f"next step it governs. Run in progress: r42 at {rf}, node n2 (odoo-code-reviewer), "
                   f"autonomy auto - read the run file before the next step. {TAIL}")


@needs_jq
def test_a_run_another_session_wrote_is_not_named(tmp_path):
    _, _ = _owned_run(tmp_path, autonomy="unattended")
    t = _transcript(tmp_path, [_skill_call("odoo-ai-agents:odoo-coding", "a")])
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(tmp_path / "isolate"))
    ctx = _notice(_run(RECOVER, _payload(session_id="s-other", transcript_path=str(t), cwd=str(tmp_path)), env))
    assert "Run in progress" not in ctx and "autonomy" not in ctx


# --------------------------------------------------------------------------- steering + state file

@needs_jq
def test_steering_prints_the_instruction_and_records_what_recovery_reads(tmp_path):
    rf, run_lines = _owned_run(tmp_path, autonomy="unattended")
    f = PLUGIN / "snippets" / "dispatch-brief.md"
    t = _transcript(tmp_path, [*_reads(f), *run_lines])
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(tmp_path / "isolate"))
    pre = json.dumps({"hook_event_name": "PreCompact", "trigger": "auto", "custom_instructions": "",
                      "session_id": "s-steer", "transcript_path": str(t), "cwd": str(tmp_path)})
    r = _run(STEER, pre, env)
    assert r.returncode == 0
    assert r.stdout.startswith("[odoo-ai-agents] Keep in the summary:")
    assert len(r.stdout) < HARNESS_CUT
    state = json.loads((tmp_path / "state" / "compaction" / "s-steer.json").read_text(encoding="utf-8"))
    assert state["files"] == [str(f)]
    assert state["run"] == {"id": "r42", "path": str(rf), "cursor": "n2",
                            "approach": "odoo-test-writing", "autonomy": "unattended"}
    assert "skills" not in state

    # The transcript is gone by the time recovery runs: the state file alone carries the facts.
    t.unlink()
    ctx = _notice(_run(RECOVER, _payload(session_id="s-steer", transcript_path=str(t), cwd=str(tmp_path)), env))
    assert f"had read: {f}. " in ctx
    assert f"Run in progress: r42 at {rf}, node n2 (odoo-test-writing), autonomy unattended" in ctx


@needs_jq
def test_the_recorded_file_list_is_capped_to_the_most_recent(tmp_path):
    t = _transcript(tmp_path, _reads(*[PLUGIN / "snippets" / f"s{i}.md" for i in range(300)]))
    pre = json.dumps({"session_id": "s-cap", "transcript_path": str(t), "cwd": str(tmp_path)})
    assert _run(STEER, pre, _env(tmp_path)).returncode == 0
    state = json.loads((tmp_path / "state" / "compaction" / "s-cap.json").read_text(encoding="utf-8"))
    assert state["files"] == [str(PLUGIN / "snippets" / f"s{i}.md") for i in range(280, 300)]


@needs_jq
def test_a_corrupt_state_file_falls_back_to_the_transcript(tmp_path):
    d = tmp_path / "state" / "compaction"
    d.mkdir(parents=True)
    (d / "s-bad.json").write_text("{broken", encoding="utf-8")
    f = PLUGIN / "docs" / "authoring-skills-and-agents.md"
    t = _transcript(tmp_path, _reads(f))
    ctx = _notice(_run(RECOVER, _payload(session_id="s-bad", transcript_path=str(t)), _env(tmp_path)))
    assert f"had read: {f}. " in ctx


@needs_jq
def test_a_state_file_from_an_older_plugin_version_still_reads(tmp_path):
    d = tmp_path / "state" / "compaction"
    d.mkdir(parents=True)
    (d / "s-old.json").write_text(json.dumps({"skills": ["odoo-ai-agents:odoo-coding"], "run": {
        "id": "r1", "path": "/x/run-r1.json", "cursor": "n1", "approach": "a", "skill": "odoo-ai-agents:a"}}),
        encoding="utf-8")
    ctx = _notice(_run(RECOVER, _payload(session_id="s-old"), _env(tmp_path)))
    assert ctx == f"{HEAD} Run in progress: r1 at /x/run-r1.json, node n1 (a) - read the run file before the next step. {TAIL}"


@pytest.mark.parametrize("pre", [
    json.dumps({"hook_event_name": "PreCompact", "trigger": "manual"}),
    json.dumps({"session_id": "../escape", "transcript_path": "/nonexistent", "cwd": "/nonexistent"}),
    json.dumps({"session_id": "s-nt", "transcript_path": "/nonexistent"}),
])
def test_steering_never_fails_and_always_prints_the_instruction(pre, tmp_path):
    r = _run(STEER, pre, _env(tmp_path))
    assert r.returncode == 0
    assert r.stdout.startswith("[odoo-ai-agents] Keep in the summary:")
    assert not (tmp_path / "escape.json").exists()


def test_steering_survives_an_unwritable_state_root(tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("x", encoding="utf-8")
    env = _env(tmp_path, ODOO_AI_HOME=str(blocker / "sub"))
    r = _run(STEER, json.dumps({"session_id": "s-ro"}), env)
    assert r.returncode == 0 and r.stdout.startswith("[odoo-ai-agents] Keep in the summary:")


# --------------------------------------------------------------------------- without jq

def _path_without_jq(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for tool in ("bash", "cat", "dirname", "grep", "awk", "mktemp", "mv", "rm", "mkdir", "find", "stat"):
        src = shutil.which(tool)
        if src:
            (bin_dir / tool).symlink_to(src)
    return str(bin_dir)


def test_without_jq_the_notice_is_the_static_text_and_steering_still_prints(tmp_path):
    env = _env(tmp_path, PATH=_path_without_jq(tmp_path))
    r = _run(RECOVER, _payload(session_id="s1"), env)
    assert r.returncode == 0
    assert r.stdout.strip() == f"{HEAD} {TAIL}" and not r.stdout.lstrip().startswith("{")
    assert _run(RECOVER, _payload("startup"), env).stdout == ""
    s = _run(STEER, json.dumps({"session_id": "s1"}), env)
    assert s.returncode == 0 and s.stdout.startswith("[odoo-ai-agents] Keep in the summary:")
    assert not (tmp_path / "state").exists()
