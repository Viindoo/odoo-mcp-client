"""Behavioral tests for the SessionStart state-root-permission self-apply hook.

`hooks/ensure-state-root-permissions.sh` is a thin SessionStart wrapper around
`scripts/setup-steps/32-permissions-state-root.sh` - the ONE machine-level bit that
cannot ship in the repo: it idempotently self-applies the narrow state-root
Read/Edit permission rules to the user's settings.json so the planning
pipeline (odoo-planner / intake Phase P) runs without a per-call
approval prompt. Modeled on tests/test_ensure_browser_permissions.py (its sibling hook
for the browser-MCP permission surface) and reuses tests/test_state_root_permissions.py's
throwaway-settings/throwaway-state-root fixture pattern for the step script it delegates to.

Contract under test (the hook WRAPPER's own behavior - test_state_root_permissions.py
already covers step 32's internal rule set; this file does not re-test that):

  - the hook file exists and is executable;
  - honours the ODOO_AI_NO_AUTO_PERMS=1 opt-out at the HOOK layer (no write at all, and no
    output) - belt-and-braces alongside the step script's own independent opt-out check;
  - when the step script is absent (partial/degraded install), the hook stays silent
    (exit 0, no output, no write) rather than erroring - a SessionStart hook must never
    block a session;
  - on a fresh settings file, the hook actually delegates to step 32's `apply` end-to-end
    (not mocked) and the rules land in permissions.allow[], with a structured SessionStart
    `additionalContext` JSON on stdout plus a console nudge on stderr;
  - idempotent: once `check` already passes, a second run is a silent no-op (no re-apply,
    no output) - only the FIRST apply is newsworthy;
  - a start that only removes Bash rules for resolve_project_dir.sh says nothing and writes once
    with one backup; a start with nothing to change writes nothing, makes no backup, says nothing
    and never waits for the settings lock;
  - runs non-interactively (stdin closed) and always exits 0 (never blocks the session).

Drives a throwaway settings.json (CLAUDE_SETTINGS) and a throwaway state root
(ODOO_AI_HOME) so neither the real ~/.claude/settings.json nor ~/.odoo-ai is ever touched.
Stdlib-only (needs bash + python3, which the delegated step script also needs).
"""
import json
import os
import subprocess
from pathlib import Path

try:
    import fcntl
except ImportError:  # no flock on this platform
    fcntl = None

import pytest

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "odoo-ai-agents"
HOOK = PLUGIN / "hooks" / "ensure-state-root-permissions.sh"


def _run(settings_path, odoo_ai_home, env_extra=None):
    env = dict(os.environ)
    # Deterministic regardless of the runner's own session: the hook resolves its own
    # plugin root relative to its own file location, never via $CLAUDE_PLUGIN_ROOT - but
    # strip it anyway so a stray inherited value can never leak in and mask a bug.
    env.pop("CLAUDE_PLUGIN_ROOT", None)
    env["CLAUDE_SETTINGS"] = str(settings_path)
    env["ODOO_AI_HOME"] = str(odoo_ai_home)
    # The throwaway root lives under the runner's own temp dir, which the step treats as
    # ephemeral; name a different temp dir so these tests exercise a real (non-ephemeral) root.
    env["ODOO_AI_TEMP_DIRS"] = str(Path(odoo_ai_home).parent / "system-temp-elsewhere")
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        ["bash", str(HOOK)],
        env=env,
        stdin=subprocess.DEVNULL,  # non-interactive: no TTY, matches a real SessionStart
        capture_output=True,
        text=True,
        timeout=60,
    )


def _allow(settings_path):
    data = json.loads(Path(settings_path).read_text(encoding="utf-8"))
    return set((data.get("permissions") or {}).get("allow") or [])


@pytest.fixture()
def settings(tmp_path):
    p = tmp_path / "settings.json"
    p.write_text("{}", encoding="utf-8")
    return p


@pytest.fixture()
def odoo_ai_home(tmp_path):
    return tmp_path / ".odoo-ai"


def test_hook_file_present_and_executable():
    assert HOOK.is_file(), f"missing hook: {HOOK}"
    assert os.access(HOOK, os.X_OK), f"hook must be executable: {HOOK}"


def test_opt_out_writes_nothing(settings, odoo_ai_home):
    before = settings.read_text(encoding="utf-8")
    r = _run(settings, odoo_ai_home, env_extra={"ODOO_AI_NO_AUTO_PERMS": "1"})
    assert r.returncode == 0, f"opt-out must still exit 0; stderr={r.stderr}"
    assert settings.read_text(encoding="utf-8") == before, "opt-out must not modify settings"
    assert r.stdout == "", f"opt-out must produce no SessionStart output; got {r.stdout!r}"


def test_first_apply_wires_step_32_rules_into_settings(settings, odoo_ai_home):
    """End-to-end wiring, not a mock: invoking the hook against a fresh settings file must
    actually delegate to step 32's `apply` and land its Edit(...) rule in
    permissions.allow[], plus emit the documented SessionStart context + console nudge.

    Asserting on `Edit(` specifically is load-bearing: Claude Code's path-permission layer
    matches `Edit(path)` only, so a `Write(<path>)` rule would be inert AND would make the
    CLI warn at every launch - and because THIS hook re-applies on every SessionStart, such
    a rule reinstates itself after any manual deletion."""
    r = _run(settings, odoo_ai_home)
    assert r.returncode == 0, f"hook must exit 0 even on first apply; stderr={r.stderr}"

    allow = _allow(settings)
    assert any(a.startswith("Edit(") and "/projects/**" in a for a in allow), (
        f"hook must have delegated to step 32's apply and landed its projects/** Edit rule; "
        f"allow={allow}"
    )
    assert not any(a.startswith("Write(") for a in allow), (
        f"hook must never land a Write(<path>) rule - it matches nothing and the CLI warns "
        f"about it at every launch; allow={allow}"
    )

    assert r.stdout.strip(), "first apply must emit a SessionStart additionalContext JSON"
    payload = json.loads(r.stdout)
    hook_output = payload["hookSpecificOutput"]
    assert hook_output["hookEventName"] == "SessionStart"
    assert "new session" in hook_output["additionalContext"].lower(), (
        "first-apply context must say the rules take effect in a new session"
    )

    assert r.stderr.strip(), "first apply must also emit a visible console nudge on stderr"


def test_first_apply_lands_the_routine_local_tool_rules_and_not_the_human_decided_ones(settings, odoo_ai_home):
    """The hook's apply grants lease, instance and media tools as exact allow rules; lease_gc and
    the outward YouTube steps stay a human decision."""
    name = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["name"]
    r = _run(settings, odoo_ai_home)
    assert r.returncode == 0, f"stderr={r.stderr}"
    allow = _allow(settings)
    assert {f"mcp__plugin_{name}_odoo-local__lease_acquire",
            f"mcp__plugin_{name}_odoo-local__lease_release",
            f"mcp__plugin_{name}_odoo-local__instance_build",
            f"mcp__plugin_{name}_odoo-local__job_wait",
            f"mcp__plugin_{name}_odoo-local__instance_serve",
            f"mcp__plugin_{name}_odoo-local__instance_expose",
            f"mcp__plugin_{name}_odoo-media__speech_synthesize"} <= allow
    assert not allow & {f"mcp__plugin_{name}_odoo-local__lease_gc",
                        f"mcp__plugin_{name}_odoo-media__youtube_upload",
                        f"mcp__plugin_{name}_odoo-media__youtube_set_privacy",
                        f"mcp__plugin_{name}_odoo-media__youtube_delete"}


def test_second_run_is_silent_idempotent_noop(settings, odoo_ai_home):
    """Steady state: once `check` already passes, the hook must not re-apply or print
    anything at all - only the FIRST apply is newsworthy."""
    _run(settings, odoo_ai_home)
    first_allow = _allow(settings)

    r2 = _run(settings, odoo_ai_home)
    assert r2.returncode == 0, f"second run must exit 0; stderr={r2.stderr}"
    assert _allow(settings) == first_allow, "second run must not change the allow-list"
    assert r2.stdout == "", f"already-satisfied run must print no SessionStart JSON; got {r2.stdout!r}"
    assert r2.stderr == "", f"already-satisfied run must print no console nudge; got {r2.stderr!r}"


def test_silent_when_step_script_absent(settings, odoo_ai_home, tmp_path):
    """A partial/degraded install (step 32 missing) must never block the session - the hook
    stays silent (exit 0, no output, no write) rather than erroring."""
    fake_plugin = tmp_path / "fake-plugin"
    (fake_plugin / "hooks").mkdir(parents=True)
    hook_copy = fake_plugin / "hooks" / "ensure-state-root-permissions.sh"
    hook_copy.write_text(HOOK.read_text(encoding="utf-8"), encoding="utf-8")
    hook_copy.chmod(0o755)
    # Deliberately no scripts/setup-steps/32-permissions-state-root.sh sibling.

    env = dict(os.environ)
    env.pop("CLAUDE_PLUGIN_ROOT", None)
    env["CLAUDE_SETTINGS"] = str(settings)
    env["ODOO_AI_HOME"] = str(odoo_ai_home)
    r = subprocess.run(
        ["bash", str(hook_copy)],
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert r.returncode == 0, f"must exit 0 even when step 32 is absent; stderr={r.stderr}"
    assert r.stdout == "" and r.stderr == "", (
        f"must stay silent when step 32 is absent; stdout={r.stdout!r} stderr={r.stderr!r}"
    )
    assert _allow(settings) == set(), "must write nothing when step 32 is absent"


def _retired_rules(root):
    script = f"Bash(bash {root}/scripts/lib/resolve_project_dir.sh"
    return [f"{script} share)", f"{script} isolate)", f"{script} share *)", f"{script} isolate *)"]


def _backups(settings):
    return sorted(settings.parent.glob(f"{settings.name}.bak.*"))


def test_a_start_that_only_removes_the_bash_rules_is_silent_and_writes_once(settings, odoo_ai_home):
    """Everything else is converged and only the Bash rules for resolve_project_dir.sh are left
    (this plugin's own directory): the start removes them in one
    write with one backup of the file as it was, and tells the user nothing - the notice is for
    rules that were added."""
    assert _run(settings, odoo_ai_home).returncode == 0
    data = json.loads(settings.read_text(encoding="utf-8"))
    data["permissions"]["allow"] += _retired_rules(PLUGIN)
    settings.write_text(json.dumps(data), encoding="utf-8")
    before, backups = settings.read_bytes(), _backups(settings)

    r = _run(settings, odoo_ai_home)

    assert r.returncode == 0 and r.stdout == "" and r.stderr == "", (r.stdout, r.stderr)
    assert not [a for a in _allow(settings) if "resolve_project_dir" in a]
    made = [b for b in _backups(settings) if b not in backups]
    assert len(made) == 1 and made[0].read_bytes() == before, "one write, one backup of the original"


@pytest.mark.skipif(fcntl is None, reason="needs flock")
def test_a_start_with_nothing_to_change_writes_nothing_and_never_takes_the_settings_lock(
        settings, odoo_ai_home):
    _run(settings, odoo_ai_home)
    settled, stamp, backups = settings.read_bytes(), settings.stat().st_mtime_ns, _backups(settings)
    fd = os.open(str(settings.parent), os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)  # a writer holds the lock: only a write would wait for it
        r = _run(settings, odoo_ai_home)
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)
    assert r.returncode == 0 and r.stdout == "" and r.stderr == "", (r.stdout, r.stderr)
    assert settings.read_bytes() == settled and settings.stat().st_mtime_ns == stamp
    assert _backups(settings) == backups
