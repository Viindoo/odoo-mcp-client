"""Setup steps 10 (Codex/Gemini) and 12 (Claude user scope) register each browser family with the
launch spec resolved on THIS machine (exact pin + state-root flags), report a registration that
differs as drift, and REPLACE it - never merge, because a merged args list keeps the stale flag
next to its replacement (Gemini's JSON merge used to union the args).

Everything runs against temp configs, a temp $ODOO_AI_HOME and a stub `claude` CLI.
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "odoo-ai-agents"
STEP10 = PLUGIN / "scripts" / "setup-steps" / "10-browser-mcp.sh"
STEP12 = PLUGIN / "scripts" / "setup-steps" / "12-browser-mcp-optin.sh"
SSOT_PY = PLUGIN / "scripts" / "lib" / "browser_mcp_servers.py"
CONFIG_MERGE = PLUGIN / "scripts" / "lib" / "config_merge.py"

ALL = ["chrome-devtools", "chrome-devtools-headed", "playwright", "playwright-headed",
       "pagecast", "pagecast-headed"]
OPTIN = ALL[1:]


def _make_world(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    cfg = tmp_path / "claude-config"
    cfg.mkdir()
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    log = tmp_path / "claude-calls.jsonl"
    stub = bin_dir / "claude"
    stub.write_text(f"#!{sys.executable}\nimport json, sys\n"
                    f"open({str(log)!r}, 'a').write(json.dumps(sys.argv[1:]) + '\\n')\n",
                    encoding="utf-8")
    stub.chmod(0o755)
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("BROWSER_MCP_") and k not in ("ODOO_AI_PROJECT_DIR",
                                                              "ODOO_AI_WORKTREE_DIR")}
    env.update(HOME=str(home), ODOO_AI_HOME=str(tmp_path / "state"),
               CLAUDE_CONFIG_DIR=str(cfg), CLAUDE_BIN=str(stub),
               CODEX_CONFIG=str(tmp_path / "codex" / "config.toml"),
               GEMINI_SETTINGS=str(tmp_path / "gemini" / "settings.json"))
    return {"tmp": tmp_path, "env": env, "cfg": cfg, "log": log,
            "codex": tmp_path / "codex" / "config.toml",
            "gemini": tmp_path / "gemini" / "settings.json"}


@pytest.fixture
def world(tmp_path):
    return _make_world(tmp_path)


_SSOT = None


def _ssot():
    global _SSOT
    if _SSOT is None:
        spec = importlib.util.spec_from_file_location("browser_mcp_servers_under_test", SSOT_PY)
        _SSOT = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_SSOT)
    return _SSOT


def _spec(world, server):
    """The launch spec resolved for this world's state root - in-process, the same function the
    `spec` command prints (that command is exercised once, in the state-root test below)."""
    state = str(world["tmp"] / "state")
    return json.loads(json.dumps(_ssot().desired_spec(server, state, world["env"])))


def _spec_from_cli(world, server):
    out = subprocess.run([sys.executable, str(SSOT_PY), "spec", server], env=world["env"],
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def _step(world, step, verb):
    return subprocess.run(["bash", str(step), verb], env=world["env"], capture_output=True,
                          text=True, timeout=120)


def _claude_calls(world):
    if not world["log"].exists():
        return []
    return [json.loads(line) for line in world["log"].read_text().splitlines()]


def _write_claude_config(world, servers):
    (world["cfg"] / ".claude.json").write_text(json.dumps({"mcpServers": servers}),
                                               encoding="utf-8")


# --------------------------------------------------------------------------- #
# step 12 - Claude user scope
# --------------------------------------------------------------------------- #
def test_the_resolved_spec_carries_the_state_root(world):
    state = str(world["tmp"] / "state")
    assert f"--workspace={state}/projects" in _spec_from_cli(world, "chrome-devtools-headed")["args"]
    assert f"--output-dir={state}/projects" in _spec_from_cli(world, "playwright")["args"]
    pagecast = _spec_from_cli(world, "pagecast")
    assert pagecast["env"] == {"RECORDING_OUTPUT_DIR": f"{state}/scratch/pagecast"}
    # The in-process resolution the other tests build their expectations from is the same one.
    assert _spec(world, "pagecast") == pagecast


def test_check_passes_when_every_family_is_registered_as_specified(world):
    _write_claude_config(world, {s: dict(_spec(world, s), type="stdio") for s in OPTIN})
    res = _step(world, STEP12, "check")
    assert res.returncode == 0, res.stdout + res.stderr


def _nothing_registered(world):
    pass


def _one_entry_from_before_the_state_root_flags(world):
    servers = {s: dict(_spec(world, s), type="stdio") for s in OPTIN}
    servers["playwright"] = {"type": "stdio", "command": "npx",
                             "args": ["-y", "@playwright/mcp@0", "--caps=devtools", "--headless",
                                      "--isolated"], "env": {}}
    _write_claude_config(world, servers)


def _state_root_moved_since_registration(world):
    _write_claude_config(world, {s: dict(_spec(world, s), type="stdio") for s in OPTIN})
    world["env"]["ODOO_AI_HOME"] = str(world["tmp"] / "moved")


@pytest.mark.parametrize("register", [
    _nothing_registered, _one_entry_from_before_the_state_root_flags, _state_root_moved_since_registration,
], ids=["nothing-registered", "an-entry-without-the-state-root-flags", "the-state-root-moved"])
def test_check_reports_a_registration_that_is_missing_or_not_this_machines_spec(world, register):
    register(world)
    assert _step(world, STEP12, "check").returncode == 1


def test_apply_re_adds_only_the_drifted_family_and_adds_the_missing_one(world):
    """A drifted entry is removed then re-added; a missing family is added with its env and without
    a remove; a family registered as specified is not touched."""
    servers = {s: dict(_spec(world, s), type="stdio") for s in OPTIN if s != "pagecast"}
    servers["chrome-devtools-headed"] = {"type": "stdio", "command": "npx",
                                         "args": ["-y", "chrome-devtools-mcp@1", "--isolated"]}
    _write_claude_config(world, servers)
    res = _step(world, STEP12, "apply")
    assert res.returncode == 0, res.stdout + res.stderr
    drifted, missing = _spec(world, "chrome-devtools-headed"), _spec(world, "pagecast")
    # The name precedes -e: --env takes several KEY=VALUE pairs and would swallow a later name.
    assert _claude_calls(world) == [
        ["mcp", "remove", "--scope", "user", "chrome-devtools-headed"],
        ["mcp", "add", "--scope", "user", "chrome-devtools-headed", "--", "npx", *drifted["args"]],
        ["mcp", "add", "--scope", "user", "pagecast",
         "-e", f"RECORDING_OUTPUT_DIR={missing['env']['RECORDING_OUTPUT_DIR']}",
         "--", "npx", *missing["args"]],
    ]


def _failing_add_stub(world, *, restore_fails=False):
    """A claude CLI whose `mcp add` fails (and, optionally, whose `mcp add-json` fails too)."""
    stub = world["tmp"] / "bin" / "claude"
    stub.write_text(
        f"#!{sys.executable}\nimport json, sys\n"
        f"open({str(world['log'])!r}, 'a').write(json.dumps(sys.argv[1:]) + '\\n')\n"
        f"verb = sys.argv[2] if len(sys.argv) > 2 else ''\n"
        f"sys.exit(1 if verb == 'add' or (verb == 'add-json' and {restore_fails!r}) else 0)\n",
        encoding="utf-8")
    stub.chmod(0o755)


def test_a_failed_re_add_restores_the_previous_registration_and_fails(world):
    """Claude cannot add a name that exists, so a drifted entry is removed first. If the add then
    fails, the family must not be left unregistered: the previous entry goes back and the step
    reports failure."""
    old = {"type": "stdio", "command": "npx", "args": ["-y", "chrome-devtools-mcp@1", "--isolated"],
           "env": {}}
    servers = {s: dict(_spec(world, s), type="stdio") for s in OPTIN}
    servers["chrome-devtools-headed"] = old
    _write_claude_config(world, servers)
    _failing_add_stub(world)
    res = _step(world, STEP12, "apply")
    assert res.returncode == 1, res.stdout + res.stderr
    calls = _claude_calls(world)
    assert calls[0] == ["mcp", "remove", "--scope", "user", "chrome-devtools-headed"]
    assert calls[1][:5] == ["mcp", "add", "--scope", "user", "chrome-devtools-headed"]
    assert calls[2][:5] == ["mcp", "add-json", "--scope", "user", "chrome-devtools-headed"]
    assert json.loads(calls[2][5]) == old
    assert len(calls) == 3


def test_a_failed_restore_prints_the_entry_to_put_back(world):
    old = {"command": "npx", "args": ["-y", "@playwright/mcp@0"]}
    servers = {s: dict(_spec(world, s), type="stdio") for s in OPTIN}
    servers["playwright"] = old
    _write_claude_config(world, servers)
    _failing_add_stub(world, restore_fails=True)
    res = _step(world, STEP12, "apply")
    assert res.returncode == 1
    assert json.dumps(old, separators=(",", ":")) in res.stderr, "the entry to put back must be printed"


def test_a_failed_add_of_a_missing_family_fails_without_a_restore(world):
    servers = {s: dict(_spec(world, s), type="stdio") for s in OPTIN if s != "pagecast"}
    _write_claude_config(world, servers)
    _failing_add_stub(world)
    res = _step(world, STEP12, "apply")
    assert res.returncode == 1
    assert [c[1] for c in _claude_calls(world)] == ["add"]


def test_no_claude_cli_means_nothing_to_do(world):
    world["env"]["CLAUDE_BIN"] = "claude-not-installed-here"
    assert _step(world, STEP12, "check").returncode == 0
    res = _step(world, STEP12, "apply")
    assert res.returncode == 0 and _claude_calls(world) == []


# --------------------------------------------------------------------------- #
# step 10 - Codex / Gemini
# --------------------------------------------------------------------------- #
def test_without_codex_or_gemini_there_is_nothing_to_do_and_nothing_is_created(world):
    assert _step(world, STEP10, "check").returncode == 0
    assert _step(world, STEP10, "apply").returncode == 0
    assert not world["codex"].exists() and not world["gemini"].exists()


def test_codex_drift_is_replaced_not_duplicated(world):
    world["codex"].parent.mkdir(parents=True)
    world["codex"].write_text(
        '[profile]\nmodel = "x"\n\n'
        '[mcp_servers.playwright]\ncommand = "npx"\nargs = ["-y", "@playwright/mcp@0"]\n\n'
        '[mcp_servers.playwright.env]\nOLD = "1"\n\n'
        '[tail]\nkeep = true\n', encoding="utf-8")
    assert _step(world, STEP10, "check").returncode == 1
    res = _step(world, STEP10, "apply")
    assert res.returncode == 0, res.stdout + res.stderr
    text = world["codex"].read_text(encoding="utf-8")
    assert text.count("[mcp_servers.playwright]") == 1
    assert "@playwright/mcp@0\"" not in text and "OLD" not in text
    assert '[profile]\nmodel = "x"' in text and "[tail]\nkeep = true" in text
    for s in ALL:
        assert text.count(f"[mcp_servers.{s}]") == 1, s
    assert _step(world, STEP10, "check").returncode == 0


def test_gemini_drift_replaces_the_args_instead_of_unioning_them(world):
    world["gemini"].parent.mkdir(parents=True)
    world["gemini"].write_text(json.dumps({"theme": "dark", "mcpServers": {"pagecast": {
        "command": "npx", "args": ["-y", "@mcpware/pagecast@0", "--headless"], "trust": True}}}),
        encoding="utf-8")
    assert _step(world, STEP10, "check").returncode == 1
    res = _step(world, STEP10, "apply")
    assert res.returncode == 0, res.stdout + res.stderr
    data = json.loads(world["gemini"].read_text(encoding="utf-8"))
    want = _spec(world, "pagecast")
    assert data["mcpServers"]["pagecast"] == dict(want, trust=True)
    assert data["theme"] == "dark"
    assert set(data["mcpServers"]) == set(ALL)
    assert _step(world, STEP10, "check").returncode == 0


# --------------------------------------------------------------------------- #
# the SessionStart hint
# --------------------------------------------------------------------------- #
def _session_start_probe(world):
    hook = PLUGIN / "hooks" / "check-setup-deps.sh"
    return subprocess.run(["bash", str(hook)], input="{}", env=world["env"], capture_output=True,
                          text=True, timeout=60)


def test_the_session_start_probe_lists_every_drifted_registration_runtime_qualified(world):
    _write_claude_config(world, {
        "playwright": {"command": "npx", "args": ["-y", "@playwright/mcp@0"]},
        "chrome-devtools-headed": {"command": "npx", "args": ["-y", "chrome-devtools-mcp@1"]}})
    world["gemini"].parent.mkdir(parents=True)
    world["gemini"].write_text(json.dumps({"mcpServers": {"pagecast": {
        "command": "npx", "args": ["-y", "@mcpware/pagecast@0"]}}}), encoding="utf-8")
    res = _session_start_probe(world)
    assert res.returncode == 0
    for name in ("claude:chrome-devtools-headed", "claude:playwright", "gemini:pagecast"):
        assert name in res.stderr, res.stderr
    assert "claude:pagecast" not in res.stderr and "codex:" not in res.stderr, res.stderr


def test_an_unreadable_config_is_reported_as_unchecked_never_as_no_drift(world):
    """Gemini's config does not parse while every Claude registration matches its spec: the
    probe says gemini was not checked, and nothing is reported as outdated."""
    _write_claude_config(world, {s: _spec(world, s) for s in OPTIN})
    world["gemini"].parent.mkdir(parents=True)
    world["gemini"].write_text("{ not json", encoding="utf-8")
    drift = subprocess.run([sys.executable, str(SSOT_PY), "drift"], env=world["env"],
                           capture_output=True, text=True, check=True)
    assert drift.stdout.splitlines() == ["gemini ?"]
    res = _session_start_probe(world)
    assert res.returncode == 0
    assert "gemini" in res.stderr, res.stderr
    # A drifted registration is listed as <runtime>:<server>; none may be.
    assert not re.search(r"\b(claude|codex|gemini):", res.stderr), res.stderr


def _drift_without_tomllib(world, codex):
    code = ("import runpy, sys; sys.modules['tomllib'] = None; "
            "sys.argv = [%r, 'drift']; runpy.run_path(%r, run_name='__main__')"
            % (str(SSOT_PY), str(SSOT_PY)))
    return subprocess.run([sys.executable, "-c", code], env=dict(world["env"], CODEX_CONFIG=str(codex)),
                          capture_output=True, text=True)


@pytest.fixture(scope="module")
def codex_applied(tmp_path_factory):
    """Step 10 applied once over an empty Codex config: every family registered as specified."""
    world = _make_world(tmp_path_factory.mktemp("codex-applied"))
    world["codex"].parent.mkdir(parents=True)
    world["codex"].write_text("", encoding="utf-8")
    res = _step(world, STEP10, "apply")
    assert res.returncode == 0, res.stdout + res.stderr
    return world


def test_codex_without_tomllib_the_steps_comparison_uses_the_table_text(codex_applied):
    """3.8-3.10 hosts have no tomllib: the comparison falls back to the rendered table text."""
    world = codex_applied
    spec = json.dumps(_spec(world, "pagecast"))
    code = ("import sys; sys.modules['tomllib'] = None; sys.argv = ['config_merge.py', "
            "'mcp-server-matches', 'toml', %r, 'pagecast']; "
            "exec(open(%r).read())" % (str(world["codex"]), str(CONFIG_MERGE)))
    ok = subprocess.run([sys.executable, "-c", code], input=spec, capture_output=True, text=True)
    assert ok.returncode == 0, ok.stdout + ok.stderr
    stale = json.dumps(dict(_spec(world, "pagecast"), args=["-y", "@mcpware/pagecast@0"]))
    bad = subprocess.run([sys.executable, "-c", code], input=stale, capture_output=True, text=True)
    assert bad.returncode == 1


def test_codex_drift_is_detected_without_tomllib(codex_applied, tmp_path):
    """Python 3.8-3.10 has no tomllib: Codex drift must still be found (by the same table-text
    comparison setup uses), not silently reported as none."""
    world = codex_applied
    clean = _drift_without_tomllib(world, world["codex"])
    assert clean.returncode == 0 and clean.stdout == "", clean.stdout + clean.stderr
    text = world["codex"].read_text(encoding="utf-8")
    want = _spec(world, "playwright")["args"][1]
    head = "[mcp_servers.playwright]\n"
    start = text.index(head)
    end = text.find("\n[", start + len(head))
    end = len(text) if end < 0 else end
    drifted_cfg = tmp_path / "drifted.toml"
    drifted_cfg.write_text(text[:start] + text[start:end].replace(want, "@playwright/mcp@0")
                           + text[end:], encoding="utf-8")
    drifted = _drift_without_tomllib(world, drifted_cfg)
    assert drifted.stdout.splitlines() == ["codex playwright"], drifted.stdout + drifted.stderr
