"""Behaviour tests for the compaction pair: steer-compaction.sh (PreCompact) records what the
next window needs, recover-after-compaction.sh (SessionStart, source compact) emits the notice.

The notice is built from facts: the subagent-launching plugin skills the session's main agent
invoked (read from the orchestration registry, never from a list in the hook) and the run it owns
(with its autonomy). They come from the per-session state file, else from the transcript, else the
notice is the one a session with no facts gets. The steering text is the `## Compact Instructions`
section of ODOO-AI-ETHOS.md, read when the hook runs. Both hooks exit 0 on any input and speak only when
they should.
"""
import json
import os
import re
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

# What the notice tells the agent. The hook exposes no code or field for an instruction, so each one
# is held by the words that carry it: those of every notice, those that come with named skills, and
# the one that comes with a named run.
EVERY_NOTICE = (
    "The context was compacted. Files read by path are not restored, and a skill invoked early may not "
    "be attached again.",
    "A lease, instance handle, worktree or open page the summary names is still held: release it "
    "through the owning skill when the run ends.",
    "A limit the human stated applies as the summary quotes it.",
)
WITH_SKILLS = (
    "Skills this session invoked, earliest first: ",
    "When the body of the one that runs your work is not in your context, invoke it again with the "
    "Skill tool before the next step",
    "then read the file of the phase you resume at",
)
WITH_RUN = "read the run file before the next step"

ETHOS = PLUGIN / "ODOO-AI-ETHOS.md"
REGISTRY = PLUGIN / "generator" / "skill_tool_deps.json"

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


def _reads(*paths):
    out = []
    for i, p in enumerate(paths):
        out += _read_call(p, f"toolu_r{i}")
    return out


def _skill_call(name, tid, error=False, sidechain=False):
    """The main agent's Skill invocation of `name`, and (as a second record) its result."""
    call = {"type": "assistant", "timestamp": _now(), **({"isSidechain": True} if sidechain else {}),
            "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": tid, "name": "Skill", "input": {"skill": name}}]}}
    result = {"type": "user", "timestamp": _now(), "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": tid, "content": "no such skill" if error else "ok",
         **({"is_error": True} if error else {})}]}}
    return [json.dumps(call), json.dumps(result)]


def _registry_split():
    """(skills that launch subagents, skills that do not), read from the orchestration registry."""
    orch = json.loads(REGISTRY.read_text(encoding="utf-8"))["orchestration"]
    names = {k: v for k, v in orch.items() if not k.startswith("_")}
    return ([k for k, v in names.items() if v.get("spawns")], [k for k, v in names.items() if not v.get("spawns")])


def _named_skills(ctx):
    """The plugin-qualified skill names the notice lists, in the order it lists them."""
    return re.findall(r"(?<![\w-])[a-z0-9_-]+:[a-z0-9_-]+", ctx)


def _word(item, text):
    """`item` stands in `text` as a token of its own."""
    return re.search(rf"(?<![\w-]){re.escape(item)}(?![\w-])", text) is not None


def _facts(ctx, bare):
    """What the notice adds to the one of a session with no facts, inserted inside it: that notice's
    opening stays first and its end stays last."""
    i = len(os.path.commonprefix([ctx, bare]))
    assert 0 < i < len(bare) and ctx.endswith(bare[i:]), ctx
    return ctx[i:len(ctx) - len(bare) + i]


def _assert_instructions(ctx, skills=False, run=False):
    """The notice carries the instructions of the facts it names, and those of no other fact."""
    for part in EVERY_NOTICE:
        assert part in ctx, (part, ctx)
    for part in WITH_SKILLS:
        assert (part in ctx) == skills, (part, ctx)
    assert (WITH_RUN in ctx) == run, (WITH_RUN, ctx)


def _assert_names_run(ctx, bare, run_file, approach, autonomy=None, run_id="r42", node="n2", skills=False):
    """The facts name the run, its file, node and approach, and its autonomy only when it states one,
    and the notice says to read the run file."""
    _assert_instructions(ctx, skills=skills, run=True)
    facts = _facts(ctx, bare)
    assert str(run_file) in facts, ctx
    rest = facts.replace(str(run_file), " ")
    for item in (run_id, node, approach):
        assert _word(item, rest), (item, ctx)
    if autonomy is None:
        assert "autonomy" not in rest, ctx
    else:
        assert _word(autonomy, rest), (autonomy, ctx)


def _assert_open_round(ctx, n, ruling):
    """Right after the run, the notice says round `n` is open, names its ruling when it has one, and
    says to read the round contract and the ruling first."""
    assert f"{WITH_RUN}. Fix round {n} is open" in ctx, ctx
    assert f"read {PLUGIN}/snippets/fix-round.md and the ruling before its next step" in ctx, ctx
    assert (f"(ruling: {ruling})" in ctx) if ruling else ("ruling:" not in ctx), ctx


def _round_numbers(ctx, bare, run_file, ruling):
    """The standalone numbers left in the facts once the paths are taken out: the open round's."""
    rest = _facts(ctx, bare)
    for path in (str(run_file), str(PLUGIN), ruling):
        rest = rest.replace(path, " ") if path else rest
    return re.findall(r"\b\d+\b", rest)


def _ethos_section():
    """The body of the `## Compact Instructions` section, read independently of the hook."""
    lines = ETHOS.read_text(encoding="utf-8").splitlines()
    start = lines.index("## Compact Instructions") + 1
    end = next((i for i in range(start, len(lines)) if lines[i].startswith("## ") or lines[i].strip() == "---"),
               len(lines))
    return "\n".join(lines[start:end]).strip("\n")


def _plugin_root_with(tmp_path, ethos_text=None, registry=None):
    """A plugin root of our own (ethos text and registry as given) over this plugin's scripts."""
    root = tmp_path / "root"
    (root / "generator").mkdir(parents=True)
    (root / "scripts").symlink_to(PLUGIN / "scripts")
    if ethos_text is not None:
        (root / "ODOO-AI-ETHOS.md").write_text(ethos_text, encoding="utf-8")
    if registry is not None:
        (root / "generator" / "skill_tool_deps.json").write_text(json.dumps(registry), encoding="utf-8")
    return root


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
               autonomy=None, **extra):
    """A run record this session wrote last: a tool call naming it, stamped around the write."""
    isolate = tmp_path / "isolate"
    isolate.mkdir(exist_ok=True)
    rf = isolate / f"run-{run_id}.json"
    call = {"type": "assistant", "timestamp": _now(), "message": {"role": "assistant", "content": [
        {"type": "tool_use", "id": "toolu_w", "name": "Bash", "input": {"command": f"echo > {rf}"}}]}}
    rf.write_text(json.dumps({
        "run_id": run_id, "status": "NEEDS_NEXT", "cursor": cursor,
        **({"autonomy": autonomy} if autonomy is not None else {}),
        **extra,
        "nodes": [{"id": "n1", "approach": "odoo-coding", "approach_kind": "skill"},
                  {"id": cursor, "approach": approach, "approach_kind": kind}]}), encoding="utf-8")
    time.sleep(0.05)
    result = {"type": "user", "timestamp": _now(), "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": "toolu_w", "content": "ok"}]}}
    return rf, [json.dumps(call), json.dumps(result)]


@pytest.fixture(scope="module")
def bare(tmp_path_factory):
    """The notice of a session with no facts."""
    return _notice(_run(RECOVER, _payload(), _env(tmp_path_factory.mktemp("bare"))))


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

def test_a_session_with_no_facts_gets_a_notice_that_names_no_skill_and_no_run(bare):
    assert bare.startswith("[odoo-ai-agents] ")
    _assert_instructions(bare)
    assert _named_skills(bare) == [] and ".json" not in bare and "fix-round.md" not in bare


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
def test_the_notice_names_the_subagent_launching_skills_invoked_each_once_in_order_of_first_invocation(tmp_path, bare):
    spawners, _ = _registry_split()
    a, b, c = (f"odoo-ai-agents:{n}" for n in spawners[:3])
    t = _transcript(tmp_path, [x for i, n in enumerate([b, a, b, c, a]) for x in _skill_call(n, f"s{i}")])
    ctx = _notice(_run(RECOVER, _payload(session_id="s-sk", transcript_path=str(t)), _env(tmp_path)))
    assert _named_skills(ctx) == [b, a, c]
    _assert_instructions(ctx, skills=True)
    assert _named_skills(_facts(ctx, bare)) == [b, a, c], "the skills sit inside the notice every session gets"


@needs_jq
def test_a_skill_that_does_not_launch_subagents_or_is_not_the_plugins_or_failed_or_is_a_subagents_is_not_named(tmp_path):
    spawners, leaves = _registry_split()
    ok = f"odoo-ai-agents:{spawners[0]}"
    lines = [
        *_skill_call(f"odoo-ai-agents:{leaves[0]}", "leaf"),           # a skill that launches nothing
        *_skill_call("git-toolkit:git-ops", "git"),                    # not in the registry
        *_skill_call(f"other-plugin:{spawners[1]}", "other"),          # another plugin's skill
        *_skill_call(spawners[2], "bare"),                             # no plugin prefix
        *_skill_call(f"odoo-ai-agents:{spawners[3]}", "err", error=True),  # the invocation failed
        *_skill_call(f"odoo-ai-agents:{spawners[4]}", "side", sidechain=True),  # a subagent's own call
        *_skill_call(ok, "ok"),
        *_reads(PLUGIN / "snippets" / "dispatch-brief.md"),            # a file read is not a skill
    ]
    t = _transcript(tmp_path, lines)
    ctx = _notice(_run(RECOVER, _payload(session_id="s-nosk", transcript_path=str(t)), _env(tmp_path)))
    assert _named_skills(ctx) == [ok]
    assert not _word(spawners[2], ctx), "a name without the plugin prefix is not listed"
    assert "dispatch-brief" not in ctx


@needs_jq
def test_which_skills_launch_subagents_is_read_from_the_registry_not_kept_in_the_hook(tmp_path):
    _, leaves = _registry_split()
    skill = f"odoo-ai-agents:{leaves[0]}"
    t = _transcript(tmp_path, _skill_call(skill, "k"))
    payload = _payload(session_id="s-reg", transcript_path=str(t))
    assert _named_skills(_notice(_run(RECOVER, payload, _env(tmp_path)))) == []
    root = _plugin_root_with(tmp_path, registry={"orchestration": {leaves[0]: {"spawns": ["x"]}}})
    env = _env(tmp_path, CLAUDE_PLUGIN_ROOT=str(root), ODOO_AI_HOME=str(tmp_path / "state2"))
    assert _named_skills(_notice(_run(RECOVER, payload, env))) == [skill]


@needs_jq
@pytest.mark.parametrize("registry", [None, "{broken"])
def test_an_unreadable_registry_names_no_skill_and_the_notice_is_the_one_without_facts(tmp_path, bare, registry):
    spawners, _ = _registry_split()
    t = _transcript(tmp_path, _skill_call(f"odoo-ai-agents:{spawners[0]}", "k"))
    root = _plugin_root_with(tmp_path)
    if registry is not None:
        (root / "generator" / "skill_tool_deps.json").write_text(registry, encoding="utf-8")
    env = _env(tmp_path, CLAUDE_PLUGIN_ROOT=str(root))
    ctx = _notice(_run(RECOVER, _payload(session_id="s-noreg", transcript_path=str(t)), env))
    assert ctx == bare


@needs_jq
def test_many_skills_keep_the_earliest_and_the_most_recent_in_order_under_the_cut(tmp_path):
    spawners, _ = _registry_split()
    names = [f"odoo-ai-agents:{n}" for n in spawners[:12]]
    t = _transcript(tmp_path, [x for i, n in enumerate(names) for x in _skill_call(n, f"s{i}")])
    ctx = _notice(_run(RECOVER, _payload(session_id="s-many", transcript_path=str(t)), _env(tmp_path)))
    named = _named_skills(ctx)
    assert 3 <= len(named) < len(names)
    assert named[0] == names[0] and named[-1] == names[-1], "the first and the latest invocation both survive"
    assert named == [n for n in names if n in named], "order of first invocation is kept"


@needs_jq
def test_the_run_this_session_owns_is_named_with_its_node_approach_and_autonomy(tmp_path, bare):
    rf, run_lines = _owned_run(tmp_path, autonomy="unattended")
    t = _transcript(tmp_path, run_lines)
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(tmp_path / "isolate"))
    ctx = _notice(_run(RECOVER, _payload(session_id="s-run", transcript_path=str(t), cwd=str(tmp_path)), env))
    _assert_names_run(ctx, bare, rf, "odoo-test-writing", autonomy="unattended")
    assert _named_skills(ctx) == [] and "fix-round.md" not in ctx


@needs_jq
def test_a_run_file_without_autonomy_is_named_without_one(tmp_path, bare):
    rf, run_lines = _owned_run(tmp_path)
    t = _transcript(tmp_path, run_lines)
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(tmp_path / "isolate"))
    ctx = _notice(_run(RECOVER, _payload(session_id="s-noauto", transcript_path=str(t), cwd=str(tmp_path)), env))
    _assert_names_run(ctx, bare, rf, "odoo-test-writing")


@needs_jq
def test_the_skills_are_named_before_the_run_inside_the_notice_every_session_gets(tmp_path, bare):
    rf, run_lines = _owned_run(tmp_path, cursor="n2", approach="odoo-code-reviewer", kind="agent",
                               autonomy="auto")
    spawners, _ = _registry_split()
    skill = f"odoo-ai-agents:{spawners[0]}"
    t = _transcript(tmp_path, [*_skill_call(skill, "a"), *run_lines])
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(tmp_path / "isolate"))
    ctx = _notice(_run(RECOVER, _payload(session_id="s-both", transcript_path=str(t), cwd=str(tmp_path)), env))
    assert _named_skills(ctx) == [skill]
    _assert_names_run(ctx, bare, rf, "odoo-code-reviewer", autonomy="auto", skills=True)
    assert skill in _facts(ctx, bare) and ctx.index(skill) < ctx.index(str(rf))


@needs_jq
def test_a_run_another_session_wrote_is_not_named(tmp_path):
    rf, _ = _owned_run(tmp_path, autonomy="unattended")
    t = _transcript(tmp_path, _skill_call("odoo-ai-agents:odoo-coding", "a"))
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(tmp_path / "isolate"))
    ctx = _notice(_run(RECOVER, _payload(session_id="s-other", transcript_path=str(t), cwd=str(tmp_path)), env))
    assert str(rf) not in ctx and "unattended" not in ctx
    _assert_instructions(ctx, skills=True)


# --------------------------------------------------------------------------- open fix round

def _notice_for_run(tmp_path, session, **run_extra):
    """(run file, notice) for a session that owns a run record carrying `run_extra`."""
    rf, run_lines = _owned_run(tmp_path, **run_extra)
    t = _transcript(tmp_path, run_lines)
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(tmp_path / "isolate"))
    return rf, _notice(_run(RECOVER, _payload(session_id=session, transcript_path=str(t), cwd=str(tmp_path)), env))


@needs_jq
@pytest.mark.parametrize("ruling", ["/x/ruling-r42.md", ""])
def test_an_open_fix_round_is_named_after_the_run_with_its_ruling_and_contract(tmp_path, bare, ruling):
    fix = {"round": 3, "open": ["c1"], "ruling": ruling, "debt": "/x/debt.md"}
    rf, ctx = _notice_for_run(tmp_path, "s-round", fix_round=fix)
    _assert_names_run(ctx, bare, rf, "odoo-test-writing")
    _assert_open_round(ctx, 3, ruling)
    assert ctx.index(str(rf)) < ctx.index(f"{PLUGIN}/snippets/fix-round.md")
    assert _round_numbers(ctx, bare, rf, ruling) == ["3"]
    assert (PLUGIN / "snippets" / "fix-round.md").is_file()


@needs_jq
@pytest.mark.parametrize("extra", [
    {}, {"fix_round": "round 2"}, {"fix_round": None}, {"fix_round": {"round": -1, "ruling": "/x/r.md"}},
    {"fix_round": {"round": 0}}, {"fix_round": {"round": 1.5}}, {"fix_round": {"round": "2"}},
    {"fix_round": {"ruling": "/x/r.md"}},
])
def test_a_run_without_a_well_formed_fix_round_is_named_without_a_round(tmp_path, bare, extra):
    rf, ctx = _notice_for_run(tmp_path, "s-noround", **extra)
    _assert_names_run(ctx, bare, rf, "odoo-test-writing")
    assert "Fix round" not in ctx and "fix-round.md" not in ctx and "/x/r.md" not in ctx
    assert _round_numbers(ctx, bare, rf, "") == []


@needs_jq
def test_a_long_or_spread_ruling_path_is_bounded_to_one_line(tmp_path):
    _, ctx = _notice_for_run(tmp_path, "s-long", fix_round={"round": 1, "ruling": "/x/a\n\t b" + "y" * 20000})
    named = re.search(r"/x/a by+", ctx)
    assert named and len(named.group()) <= 300
    assert "\n" not in ctx and "\t" not in ctx


@needs_jq
def test_steering_records_the_open_fix_round_and_recovery_reads_it_from_the_state_file(tmp_path, bare):
    fix = {"round": 2, "open": ["c1"], "ruling": "/x/ruling.md", "debt": "/x/debt.md"}
    rf, run_lines = _owned_run(tmp_path, fix_round=fix)
    t = _transcript(tmp_path, run_lines)
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(tmp_path / "isolate"))
    assert _run(STEER, _steer_payload("s-sr", t, tmp_path), env).returncode == 0
    state = json.loads((tmp_path / "state" / "compaction" / "s-sr.json").read_text(encoding="utf-8"))
    assert state["run"]["round"] == {"n": 2, "ruling": "/x/ruling.md"}
    rf.unlink()  # only the state file can name the round now
    ctx = _notice(_run(RECOVER, _payload(session_id="s-sr"), env))
    _assert_open_round(ctx, 2, "/x/ruling.md")
    assert _round_numbers(ctx, bare, rf, "/x/ruling.md") == ["2"]


# --------------------------------------------------------------------------- steering + state file

def _steer_payload(session, t, cwd):
    return json.dumps({"hook_event_name": "PreCompact", "trigger": "auto", "custom_instructions": "",
                       "session_id": session, "transcript_path": str(t), "cwd": str(cwd)})


@needs_jq
def test_steering_prints_the_ethos_section_and_records_what_recovery_reads(tmp_path, bare):
    rf, run_lines = _owned_run(tmp_path, autonomy="unattended")
    spawners, _ = _registry_split()
    skill = f"odoo-ai-agents:{spawners[0]}"
    t = _transcript(tmp_path, [*_skill_call(skill, "a"), *run_lines])
    env = _env(tmp_path, ODOO_AI_WORKTREE_DIR=str(tmp_path / "isolate"))
    r = _run(STEER, _steer_payload("s-steer", t, tmp_path), env)
    assert r.returncode == 0
    assert r.stdout.rstrip("\n") == _ethos_section() and len(r.stdout) < HARNESS_CUT
    state = json.loads((tmp_path / "state" / "compaction" / "s-steer.json").read_text(encoding="utf-8"))
    assert state["skills"] == [skill]
    assert state["run"] == {"id": "r42", "path": str(rf), "cursor": "n2",
                            "approach": "odoo-test-writing", "autonomy": "unattended", "round": None}
    assert "files" not in state

    # The transcript is gone by the time recovery runs: the state file alone carries the facts.
    t.unlink()
    ctx = _notice(_run(RECOVER, _payload(session_id="s-steer", transcript_path=str(t), cwd=str(tmp_path)), env))
    assert _named_skills(ctx) == [skill]
    _assert_names_run(ctx, bare, rf, "odoo-test-writing", autonomy="unattended", skills=True)


def test_the_steering_text_is_read_from_the_ethos_file_when_the_hook_runs(tmp_path):
    body = "Keep the quoted limits.\nDrop the rest."
    root = _plugin_root_with(tmp_path, ethos_text=(
        "# Ethos\n\n## 1. Earlier section\n\ntext\n\n## Compact Instructions\n\n" + body + "\n"))
    r = _run(STEER, json.dumps({"session_id": "s-ethos"}), _env(tmp_path, CLAUDE_PLUGIN_ROOT=str(root)))
    assert r.returncode == 0 and r.stdout == body + "\n"
    # A section followed by another heading or a rule ends there.
    root2 = _plugin_root_with(tmp_path / "two", ethos_text=(
        "## Compact Instructions\n\nonly this\n\n---\n\nnot this\n"))
    r = _run(STEER, json.dumps({}), _env(tmp_path, CLAUDE_PLUGIN_ROOT=str(root2)))
    assert r.stdout == "only this\n"


@pytest.mark.parametrize("ethos_text", [None, "# Ethos\n\n## Another section\n\ntext\n"])
def test_steering_without_a_section_prints_nothing_and_never_fails(tmp_path, ethos_text):
    root = _plugin_root_with(tmp_path, ethos_text=ethos_text)
    r = _run(STEER, json.dumps({"session_id": "s-none"}), _env(tmp_path, CLAUDE_PLUGIN_ROOT=str(root)))
    assert r.returncode == 0 and r.stdout == ""


@needs_jq
def test_the_recorded_skill_list_is_capped_keeping_the_earliest_and_the_most_recent(tmp_path):
    spawners, _ = _registry_split()
    names = [f"odoo-ai-agents:{n}" for n in spawners[:12]]
    t = _transcript(tmp_path, [x for i, n in enumerate(names) for x in _skill_call(n, f"s{i}")])
    assert _run(STEER, _steer_payload("s-cap", t, tmp_path), _env(tmp_path)).returncode == 0
    state = json.loads((tmp_path / "state" / "compaction" / "s-cap.json").read_text(encoding="utf-8"))
    kept = state["skills"]
    assert 3 <= len(kept) < len(names) and kept[0] == names[0] and kept[-1] == names[-1]
    assert kept == [n for n in names if n in kept]


@needs_jq
def test_a_corrupt_state_file_falls_back_to_the_transcript(tmp_path):
    d = tmp_path / "state" / "compaction"
    d.mkdir(parents=True)
    (d / "s-bad.json").write_text("{broken", encoding="utf-8")
    spawners, _ = _registry_split()
    skill = f"odoo-ai-agents:{spawners[0]}"
    t = _transcript(tmp_path, _skill_call(skill, "a"))
    ctx = _notice(_run(RECOVER, _payload(session_id="s-bad", transcript_path=str(t)), _env(tmp_path)))
    assert _named_skills(ctx) == [skill]


@needs_jq
def test_a_state_file_from_an_older_plugin_version_still_reads(tmp_path, bare):
    d = tmp_path / "state" / "compaction"
    d.mkdir(parents=True)
    (d / "s-old.json").write_text(json.dumps({"files": ["/x/snippets/a.md", "/x/docs/b.md"], "run": {
        "id": "r1", "path": "/x/run-r1.json", "cursor": "n1", "approach": "old-approach", "skill": "odoo-ai-agents:a"}}),
        encoding="utf-8")
    ctx = _notice(_run(RECOVER, _payload(session_id="s-old"), _env(tmp_path)))
    _assert_names_run(ctx, bare, "/x/run-r1.json", "old-approach", run_id="r1", node="n1")
    assert _named_skills(ctx) == [] and "a.md" not in ctx and "b.md" not in ctx


@needs_jq
def test_a_state_file_with_odd_skill_entries_names_only_well_formed_names(tmp_path):
    d = tmp_path / "state" / "compaction"
    d.mkdir(parents=True)
    (d / "s-odd.json").write_text(json.dumps({"skills": [
        "odoo-ai-agents:odoo-coding", 7, None, "has space", "x" * 300, "git-toolkit:git-ops"], "run": None}),
        encoding="utf-8")
    ctx = _notice(_run(RECOVER, _payload(session_id="s-odd"), _env(tmp_path)))
    assert _named_skills(ctx) == ["odoo-ai-agents:odoo-coding", "git-toolkit:git-ops"]
    assert "has space" not in ctx and "x" * 101 not in ctx


@pytest.mark.parametrize("pre", [
    json.dumps({"hook_event_name": "PreCompact", "trigger": "manual"}),
    json.dumps({"session_id": "../escape", "transcript_path": "/nonexistent", "cwd": "/nonexistent"}),
    json.dumps({"session_id": "s-nt", "transcript_path": "/nonexistent"}),
])
def test_steering_never_fails_and_always_prints_the_instruction(pre, tmp_path):
    r = _run(STEER, pre, _env(tmp_path))
    assert r.returncode == 0
    assert r.stdout.rstrip("\n") == _ethos_section()
    assert not (tmp_path / "escape.json").exists()


def test_steering_survives_an_unwritable_state_root(tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("x", encoding="utf-8")
    env = _env(tmp_path, ODOO_AI_HOME=str(blocker / "sub"))
    r = _run(STEER, json.dumps({"session_id": "s-ro"}), env)
    assert r.returncode == 0 and r.stdout.rstrip("\n") == _ethos_section()


# --------------------------------------------------------------------------- without jq

def _path_without_jq(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for tool in ("bash", "cat", "dirname", "grep", "awk", "mktemp", "mv", "rm", "mkdir", "find", "stat"):
        src = shutil.which(tool)
        if src:
            (bin_dir / tool).symlink_to(src)
    return str(bin_dir)


def test_without_jq_the_notice_is_plain_text_without_facts_and_steering_still_prints(tmp_path, bare):
    env = _env(tmp_path, PATH=_path_without_jq(tmp_path))
    r = _run(RECOVER, _payload(session_id="s1"), env)
    assert r.returncode == 0
    assert r.stdout.strip() == bare and not r.stdout.lstrip().startswith("{")
    assert _run(RECOVER, _payload("startup"), env).stdout == ""
    s = _run(STEER, json.dumps({"session_id": "s1"}), env)
    assert s.returncode == 0 and s.stdout.rstrip("\n") == _ethos_section()
    assert not (tmp_path / "state").exists()
