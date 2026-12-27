"""check_deps.py invariant 5: a `spawn_class: spawner-agent` skill declares only tools that its
own files name or that its `mcp_tool_callers` assigns. A tool only its agent calls would cost
context in the generated `## MCP tools` block on every invocation of the skill.

Runs the real check_deps.py over the fixture tree of the invariant-4 tests.
"""
import json
from pathlib import Path

import pytest

from test_check_deps_invariant4_default import _build_fixture_tree, _run

TOOL = "model_inspect"


def _check(
    tmp_path: Path,
    *,
    spawn_class: str = "spawner-agent",
    body: str = "# fake-skill\n\nLaunch the agent.\n",
    references: dict | None = None,
    callers: dict | None = None,
):
    script = _build_fixture_tree(tmp_path, skill_md_prose=body, declared_mcp_tools=[TOOL])
    deps_file = script.parent / "skill_tool_deps.json"
    deps = json.loads(deps_file.read_text(encoding="utf-8"))
    deps["orchestration"] = {"fake-skill": {"spawn_class": spawn_class}}
    if callers:
        deps["skills"]["fake-skill"]["mcp_tool_callers"] = callers
    deps_file.write_text(json.dumps(deps), encoding="utf-8")
    for relative, text in (references or {}).items():
        path = tmp_path / "skills" / "fake-skill" / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return _run(script)


def _assert_rejected(result):
    assert result.returncode == 1, f"stdout={result.stdout!r} stderr={result.stderr!r}"
    errors = [line for line in result.stderr.splitlines() if line.startswith("ERROR:")]
    assert len(errors) == 1, result.stderr
    assert "fake-skill" in errors[0]
    assert TOOL in errors[0]


@pytest.mark.parametrize(
    "where",
    ["body", "references"],
)
def test_spawner_tool_named_only_in_a_generated_block_is_rejected(tmp_path, where):
    block = (
        "<!-- BEGIN GENERATED TOOLS -->\n"
        f"- `{TOOL}`\n"
        "<!-- END GENERATED TOOLS -->\n"
    )
    kwargs = {"body": block} if where == "body" else {"references": {"references/a.md": block}}
    _assert_rejected(_check(tmp_path, **kwargs))


def test_spawner_tool_named_nowhere_is_rejected(tmp_path):
    _assert_rejected(_check(tmp_path))


def test_spawner_tool_named_in_a_reference_file_is_accepted(tmp_path):
    result = _check(tmp_path, references={"references/deep/phase.md": f"Call `{TOOL}`.\n"})
    assert result.returncode == 0, result.stderr


def test_spawner_tool_with_a_caller_entry_is_accepted(tmp_path):
    result = _check(tmp_path, callers={TOOL: "delegate only"})
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("spawn_class", ["leaf", "orchestrator-nl"])
def test_non_spawner_skill_may_declare_a_tool_it_never_names(tmp_path, spawn_class):
    result = _check(tmp_path, spawn_class=spawn_class)
    assert result.returncode == 0, result.stderr
