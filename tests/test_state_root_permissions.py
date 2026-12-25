"""Behavioral + contract tests for `scripts/setup-steps/32-permissions-state-root.sh`.

This is the L2 setup step that auto-allows the narrow set of Read/Edit
permission rules the planning pipeline (odoo-planner / intake
Phase P) needs to read and write under the machine-global state root
(`$ODOO_AI_HOME`) without a per-call approval prompt, and the routine tool rules
of the plugin's local servers.

Modeled on tests/test_ensure_browser_permissions.py. Contract under test (the
behavior/security contract, not the implementation):

  - `describe|check|apply` subcommand contract, idempotent;
  - writes ONLY `permissions.allow[]` - never `deny[]`/`ask[]`/`additionalDirectories`;
  - never writes an Odoo Semantic rule (that permission's owner is
    odoo-semantic-mcp's connect command, not this step);
  - writes no Bash rule for scripts/lib/resolve_project_dir.sh, for any plugin directory, and
    removes the ones that exist: this plugin's own directory and every MAJOR.MINOR.PATCH directory
    beside it, in the four shapes a plugin release writes (`share` or `isolate`, bare or with a
    trailing ` *`), whether or not the directory still exists - and nothing else;
  - refuses to write when the target settings file is not valid JSON (exit 2);
  - honours the `ODOO_AI_NO_AUTO_PERMS=1` opt-out (no write at all);
  - targets `${CLAUDE_SETTINGS}`, never `~/.claude.json`;
  - the write rules never cover `bin/`, `venvs/`, `node_tools/`, `setup-scripts/`,
    `runtime/`, or `instances.toml` under the state root - the hard safety
    boundary (a `sitecustomize.py` under `venvs/` or an edited
    `setup-scripts/*.sh` is deferred code execution, not scratch data).

Drives a throwaway settings.json via CLAUDE_SETTINGS and a throwaway state root
via ODOO_AI_HOME so neither the real `~/.claude/settings.json` nor
`~/.odoo-ai` is ever touched. Stdlib-only (needs bash + python3).
"""
import json
import os
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "odoo-ai-agents"
STEP = PLUGIN / "scripts" / "setup-steps" / "32-permissions-state-root.sh"

_PLUGIN_NAME = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["name"]
# The local-server tool rules: every tool the odoo-local and odoo-media servers register, but the four
# a human decides (lease_gc, youtube_upload, youtube_set_privacy, youtube_delete).
_PREFIX = f"mcp__plugin_{_PLUGIN_NAME}"
MUST_BE_ALLOWED = tuple(
    f"{_PREFIX}_odoo-local__{t}" for t in (
        "lease_acquire", "lease_release", "lease_park", "lease_adopt", "lease_list", "lease_find",
        "db_preflight", "catalog_locate", "series_detect", "project_dir", "instance_build", "instance_serve", "instance_status", "job_wait",
        "instance_expose", "instance_unexpose", "instance_i18n_export", "catalog_read", "repo_facts",
        "server_info")
) + tuple(
    f"{_PREFIX}_odoo-media__{t}" for t in (
        "media_info", "speech_synthesize", "speech_transcribe", "speech_voices", "speech_probe",
        "youtube_check", "youtube_describe", "youtube_captions", "youtube_status"))
HUMAN_DECIDED = (f"{_PREFIX}_odoo-local__lease_gc", f"{_PREFIX}_odoo-media__youtube_upload",
                 f"{_PREFIX}_odoo-media__youtube_set_privacy", f"{_PREFIX}_odoo-media__youtube_delete")
LOCAL_TOOL_RULES = MUST_BE_ALLOWED

EXCLUDED_SUBPATHS = ("bin/", "venvs/", "node_tools/", "setup-scripts/", "runtime/", "instances.toml")


def _run(subcmd, settings_path, odoo_ai_home, env_extra=None, stdin_devnull=True):
    env = dict(os.environ)
    # Deterministic regardless of the runner's own session: force the SCRIPT_DIR-based
    # plugin-root fallback (never inherit a caller's $CLAUDE_PLUGIN_ROOT into the test).
    env.pop("CLAUDE_PLUGIN_ROOT", None)
    env["CLAUDE_SETTINGS"] = str(settings_path)
    env["ODOO_AI_HOME"] = str(odoo_ai_home)
    # A throwaway HOME: anything the step wrote through ~ (e.g. ~/.claude.json) would land here.
    env["HOME"] = str(Path(odoo_ai_home).parent / "home")
    # The throwaway root lives under the runner's own temp dir, which the step treats as
    # ephemeral; name a different temp dir so these tests exercise a real (non-ephemeral) root.
    env["ODOO_AI_TEMP_DIRS"] = str(Path(odoo_ai_home).parent / "system-temp-elsewhere")
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        ["bash", str(STEP), subcmd],
        env=env,
        stdin=subprocess.DEVNULL if stdin_devnull else None,
        capture_output=True,
        text=True,
        timeout=60,
    )


def _allow(settings_path):
    data = json.loads(Path(settings_path).read_text(encoding="utf-8"))
    return list((data.get("permissions") or {}).get("allow") or [])


@pytest.fixture()
def settings(tmp_path):
    p = tmp_path / "settings.json"
    p.write_text("{}", encoding="utf-8")
    return p


@pytest.fixture()
def odoo_ai_home(tmp_path):
    return tmp_path / ".odoo-ai"


def test_step_file_present_and_executable():
    assert STEP.is_file(), f"missing step script: {STEP}"
    assert os.access(STEP, os.X_OK), f"step script must be executable: {STEP}"


def test_describe_returns_nonempty_one_liner(settings, odoo_ai_home):
    r = _run("describe", settings, odoo_ai_home)
    assert r.returncode == 0, f"describe must exit 0; stderr={r.stderr}"
    assert r.stdout.strip(), "describe must print a non-empty description"
    assert "\n" not in r.stdout.strip(), "describe should be a single line"


_OSM_PLUGIN_RULE = "mcp__plugin_odoo-semantic-mcp_odoo-semantic"
_OSM_SHORT_RULE = "mcp__odoo-semantic"


def _is_osm_rule(a):
    return any(a == p or a.startswith(p + "__") for p in (_OSM_PLUGIN_RULE, _OSM_SHORT_RULE))


def _retired_rules(root):
    """The four Bash rules a plugin release writes for one plugin directory: `share` and `isolate`,
    each bare and with a trailing ` *`."""
    script = f"Bash(bash {root}/scripts/lib/resolve_project_dir.sh"
    return [f"{script} share)", f"{script} isolate)", f"{script} share *)", f"{script} isolate *)"]


def _install_script(root):
    """Make `root` a plugin directory that holds resolve_project_dir.sh."""
    script = Path(root) / "scripts" / "lib" / "resolve_project_dir.sh"
    script.parent.mkdir(parents=True, exist_ok=True)
    script.write_text("#!/usr/bin/env bash\n", encoding="utf-8")


def _file_rules(allow):
    return [a for a in allow if a.startswith("Write(") or a.startswith("Edit(")]


# ---------------------------------------------------------------------------
# One machine, one `check` before and one `apply` + `apply` + `check` after: the allow-list that
# a first apply leaves is read by every test below that inspects it.
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def before_apply(tmp_path_factory):
    base = tmp_path_factory.mktemp("before-apply")
    settings = base / "settings.json"
    settings.write_text("{}", encoding="utf-8")
    return SimpleNamespace(check=_run("check", settings, base / ".odoo-ai"))


@pytest.fixture(scope="module")
def applied(tmp_path_factory):
    base = tmp_path_factory.mktemp("applied")
    (base / "home").mkdir()
    settings = base / "settings.json"
    settings.write_text("{}", encoding="utf-8")
    decoy = base / "other-settings.json"  # a sibling the step was never pointed at
    decoy.write_text("{}", encoding="utf-8")
    home = base / ".odoo-ai"
    first = _run("apply", settings, home)
    allow_first = _allow(settings)
    return SimpleNamespace(
        base=base, settings=settings, decoy=decoy, home=home, first=first, allow=allow_first,
        data=json.loads(settings.read_text(encoding="utf-8")),
        check=_run("check", settings, home),
        second=_run("apply", settings, home), allow_second=_allow(settings),
    )


def test_check_fails_before_apply_and_points_at_the_odoo_semantic_owner(before_apply):
    r = before_apply.check
    assert r.returncode == 1, f"check must exit 1 before apply; stdout={r.stdout} stderr={r.stderr}"
    combined = r.stdout + r.stderr
    assert _OSM_PLUGIN_RULE in combined and "connect" in combined.lower(), (
        "check should report the plugin-form Odoo Semantic rule's absence and point at the connect "
        f"command that owns it; got: {combined!r}"
    )


def test_apply_then_check_succeeds(applied):
    assert applied.first.returncode == 0, f"apply must exit 0; stderr={applied.first.stderr}"
    assert applied.check.returncode == 0, f"check must exit 0 after apply; stderr={applied.check.stderr}"


def test_apply_is_idempotent(applied):
    assert applied.second.returncode == 0, f"second apply must exit 0; stderr={applied.second.stderr}"
    assert applied.allow_second == applied.allow, "second apply changed the allow-list (not idempotent)"


def test_exact_rules_written_to_the_file_named_by_claude_settings(applied):
    """Exactly the 2 state-root rules that cover a REAL write path plus the routine local-server
    tool rules, no more, no fewer - written to the path named by $CLAUDE_SETTINGS and nowhere else
    (not a sibling settings file, not ~/.claude.json)."""
    expected = {
        *LOCAL_TOOL_RULES,
        # `//<abs-path>` = one extra leading slash over the already-absolute $ODOO_AI_HOME, the
        # Claude Code path-permission marker for an ABSOLUTE (not project-relative) match.
        f"Read(/{applied.home}/**)",
        f"Edit(/{applied.home}/projects/**)",
    }
    assert set(applied.allow) == expected, f"expected exactly {expected}, got {applied.allow}"
    assert json.loads(applied.decoy.read_text(encoding="utf-8")) == {}, (
        "must not write to any settings file other than the one named by $CLAUDE_SETTINGS"
    )
    assert list((applied.base / "home").iterdir()) == [], (
        "the step wrote under HOME (e.g. ~/.claude.json, the MCP registry step 10 owns)"
    )


def test_writes_only_permissions_allow(applied):
    """The hard security contract: never permissions.deny[]/ask[], never additionalDirectories."""
    perms = applied.data.get("permissions") or {}
    assert "deny" not in perms, f"must never write permissions.deny[]; got {perms.get('deny')}"
    assert "ask" not in perms, f"must never write permissions.ask[]; got {perms.get('ask')}"
    assert "additionalDirectories" not in applied.data, (
        f"must never write additionalDirectories; got {applied.data.get('additionalDirectories')}"
    )
    assert "allow" in perms and perms["allow"], "must write permissions.allow[]"


def test_never_writes_an_odoo_semantic_rule(applied):
    assert not any(_is_osm_rule(a) for a in applied.allow), (
        f"must never write an Odoo Semantic rule (owned by odoo-semantic-mcp connect.md step 5); "
        f"allow={applied.allow}"
    )


def test_rules_exclude_dangerous_subpaths(applied):
    """Hard safety boundary: the file-editing path rules must never grant blanket access to
    bin/, venvs/, node_tools/, setup-scripts/, runtime/, or instances.toml under the state
    root - each is deferred-code-execution-adjacent, not scratch data.

    The filter stays deliberately wide (`Write(` OR `Edit(`) so this boundary still binds a
    stray `Write(<path>)` rule if one is ever re-added."""
    write_edit_rules = _file_rules(applied.allow)
    assert write_edit_rules, "apply must write at least one file-editing path rule"
    for rule in write_edit_rules:
        for excluded in EXCLUDED_SUBPATHS:
            assert excluded not in rule, (
                f"Write/Edit rule {rule!r} must not cover excluded subpath {excluded!r} - the "
                f"hard safety contract of step 32."
            )
    # And the whole allow-list, not just Write/Edit, must never wildcard the entire state root
    # (that would implicitly re-admit the excluded subpaths via a broader match).
    assert not any(a in (f"Write(/{applied.home}/**)", f"Edit(/{applied.home}/**)") for a in applied.allow), (
        "must never grant a blanket Write/Edit over the whole state root"
    )


def test_rules_scoped_to_projects_only(applied):
    """File-editing path rules cover ONLY `projects/**`: both the plan (SHARE) and the
    per-worktree worklog (ISOLATE) resolve NESTED under it, so a rule scoped anywhere else would
    never cover a real write path."""
    for rule in _file_rules(applied.allow):
        assert "/projects/**" in rule, (
            f"every file-editing path rule must scope to projects/** (the plan and worklog both "
            f"resolve nested under it); got {rule!r}"
        )


def test_no_bash_rule_is_written(applied):
    """The plugin grants no Bash rule: nothing an agent runs through the Bash tool needs one, and
    a rule nobody uses is clutter in the user's settings file."""
    offenders = [a for a in applied.allow if a.startswith("Bash(") or "resolve_project_dir" in a]
    assert not offenders, f"step 32 must never write a Bash rule; offenders: {offenders}"


def test_no_write_path_rule_is_ever_written(applied):
    """Claude Code matches PATH rules on `Edit(path)` only: a `Write(<path>)` rule matches nothing
    AND makes the CLI print a warning at every launch - and since the SessionStart hook re-applies
    this step whenever `check` fails, deleting it by hand would bring it back. Never write one."""
    offenders = [a for a in applied.allow if a.startswith("Write(")]
    assert not offenders, f"step 32 must never write a Write(<path>) rule; offenders: {offenders}"


@pytest.mark.parametrize("rule", [
    pytest.param(_OSM_PLUGIN_RULE, id="plugin-rule"),
    pytest.param(_OSM_PLUGIN_RULE + "__model_inspect", id="plugin-tool-entry"),
    pytest.param(_OSM_SHORT_RULE, id="hand-registered-rule"),
])
def test_check_is_silent_about_odoo_semantic_when_an_allow_entry_exists(applied, settings, rule):
    data = json.loads(applied.settings.read_text(encoding="utf-8"))
    data["permissions"]["allow"].append(rule)
    settings.write_text(json.dumps(data), encoding="utf-8")
    r = _run("check", settings, applied.home)
    combined = r.stdout + r.stderr
    assert "connect" not in combined.lower(), f"no absence message expected; got: {combined!r}"


def test_refuses_invalid_json(settings, odoo_ai_home):
    settings.write_text("not valid json", encoding="utf-8")
    r = _run("apply", settings, odoo_ai_home)
    assert r.returncode == 2, f"apply must exit 2 on invalid JSON; stdout={r.stdout} stderr={r.stderr}"
    assert settings.read_text(encoding="utf-8") == "not valid json", (
        "must refuse to overwrite a settings file that is not valid JSON"
    )


def test_every_routine_tool_of_both_local_servers_is_granted_and_the_human_decided_ones_are_not(applied):
    """Lease, instance, job, catalog, speech and read-only YouTube tools are granted as exact rules;
    lease_gc and the outward YouTube steps are not, and no blanket server rule is written."""
    mcp = [a for a in applied.allow if a.startswith("mcp__")]
    assert set(MUST_BE_ALLOWED) <= set(mcp), f"missing: {set(MUST_BE_ALLOWED) - set(mcp)}"
    assert not set(HUMAN_DECIDED) & set(mcp), f"human-decided tool granted: {mcp}"
    assert not any(a in (f"{_PREFIX}_odoo-local", f"{_PREFIX}_odoo-media") or a.endswith("__*") for a in mcp)
    assert len(mcp) == len(set(mcp)), "a rule was written twice"


LOCAL_SERVER_RULE = f"{_PREFIX}_odoo-local"
MEDIA_SERVER_RULE = f"{_PREFIX}_odoo-media"


def test_a_server_rule_covers_its_own_tools_only(settings, odoo_ai_home, plugin_root):
    """The odoo-local server rule grants every odoo-local tool, so none is written again; the
    odoo-media tools are not covered by it and are added. The media server rule behaves the same."""
    for server_rule, own, other in ((LOCAL_SERVER_RULE, "odoo-local__", "odoo-media__"),
                                    (MEDIA_SERVER_RULE, "odoo-media__", "odoo-local__")):
        settings.write_text(json.dumps({"permissions": {"allow": [server_rule]}}), encoding="utf-8")
        allow, r_check = _apply_and_check(settings, odoo_ai_home, plugin_root)
        assert not any(own in a for a in allow if a in LOCAL_TOOL_RULES), f"covered, yet written: {allow}"
        assert all(r in allow for r in LOCAL_TOOL_RULES if other in r), f"{other} tools must be added"
        assert server_rule in allow
        assert r_check.returncode == 0, f"check must agree; stderr={r_check.stderr}"


def test_another_plugins_rules_survive_apply(settings, odoo_ai_home, plugin_root):
    others = ["mcp__plugin_other_odoo-local__lease_release", "mcp__plugin_other_odoo-local"]
    settings.write_text(json.dumps({"permissions": {"allow": others}}), encoding="utf-8")

    allow, _ = _apply_and_check(settings, odoo_ai_home, plugin_root)
    assert all(o in allow for o in others), f"another plugin's rules must stay; got {allow}"
    assert all(g in allow for g in LOCAL_TOOL_RULES)


@pytest.mark.parametrize("missing", [r for r in LOCAL_TOOL_RULES if r.rsplit("__", 1)[1] in (
    "lease_acquire", "lease_park", "instance_expose", "job_wait", "speech_synthesize")])
def test_check_fails_while_a_local_tool_rule_is_missing(settings, odoo_ai_home, plugin_root, missing):
    """Everything but one local-server tool rule is present: check reports the step
    incomplete."""
    _apply_and_check(settings, odoo_ai_home, plugin_root)
    data = json.loads(settings.read_text(encoding="utf-8"))
    data["permissions"]["allow"].remove(missing)
    settings.write_text(json.dumps(data), encoding="utf-8")

    r = _run("check", settings, odoo_ai_home, env_extra={"CLAUDE_PLUGIN_ROOT": str(plugin_root)})
    assert r.returncode == 1, f"check must exit 1; stderr={r.stderr}"


def test_opt_out_writes_nothing(settings, odoo_ai_home):
    before = settings.read_text(encoding="utf-8")
    r = _run("apply", settings, odoo_ai_home, env_extra={"ODOO_AI_NO_AUTO_PERMS": "1"})
    assert r.returncode == 0, f"opt-out must still exit 0; stderr={r.stderr}"
    assert settings.read_text(encoding="utf-8") == before, "opt-out must not modify settings"


# ---------------------------------------------------------------------------
# No Bash rule for resolve_project_dir.sh: `apply` writes none, for any plugin directory, and
# removes every one this plugin wrote - for its own directory and for every MAJOR.MINOR.PATCH
# directory beside it, whether or not that directory still exists, in each of the four shapes -
# and nothing else.
# ---------------------------------------------------------------------------
def _versions(tmp_path, *names):
    """Version directories of one plugin (each holds the script), under a shared parent."""
    parent = tmp_path / "plugins" / "cache" / "viindoo-plugins" / "odoo-ai-agents"
    roots = []
    for name in names:
        _install_script(parent / name)
        roots.append(parent / name)
    return roots


def _apply_from(root, settings, odoo_ai_home):
    r = _run("apply", settings, odoo_ai_home, env_extra={"CLAUDE_PLUGIN_ROOT": str(root)})
    assert r.returncode == 0, f"apply for {root} must exit 0; stderr={r.stderr}"
    return r


def _check_from(root, settings, odoo_ai_home):
    return _run("check", settings, odoo_ai_home, env_extra={"CLAUDE_PLUGIN_ROOT": str(root)})


def _bash(settings):
    return [a for a in _allow(settings) if a.startswith("Bash(")]


def _backups(settings):
    return sorted(settings.parent.glob(f"{settings.name}.bak.*"))


def test_apply_writes_no_bash_rule_for_a_versioned_directory_its_siblings_or_a_dev_checkout(
        settings, odoo_ai_home, tmp_path):
    """Whatever the directory the session runs from - a version directory with installed siblings,
    or a --plugin-dir checkout without a version segment - no Bash rule is written, and `check`
    agrees the file is complete."""
    *_, new = _versions(tmp_path, "4.18.0", "4.18.1", "4.20.0")
    dev_checkout = tmp_path / "worktrees" / "some-feature-branch" / "plugins" / "odoo-ai-agents"
    _install_script(dev_checkout)
    for root in (new, dev_checkout):
        settings.write_text("{}", encoding="utf-8")
        _apply_from(root, settings, odoo_ai_home)
        assert _bash(settings) == [], f"from {root}: {_bash(settings)}"
        assert not any("resolve_project_dir" in a for a in _allow(settings))
        assert _check_from(root, settings, odoo_ai_home).returncode == 0


def test_apply_removes_every_shape_for_the_own_root_and_every_version_directory_beside_it(
        settings, odoo_ai_home, tmp_path):
    """The four shapes of the own directory, of a sibling that holds the script, of a sibling
    directory without the script and of a sibling that does not exist at all: `check` reports
    them, one `apply` removes all of them with one write and one backup holding the file as it was,
    and the user's own entries stay."""
    holds, own = _versions(tmp_path, "4.18.0", "4.20.0")
    empty = holds.parent / "4.18.1"
    empty.mkdir()  # the directory exists, the script does not
    absent = holds.parent / "4.17.0"  # no such directory
    retired = [r for root in (holds, own, empty, absent) for r in _retired_rules(root)]
    users = ["Bash(sudo *)", "mcp__other__tool"]
    settings.write_text(json.dumps({"permissions": {"allow": [*retired, *users]}}), encoding="utf-8")
    before = settings.read_bytes()
    assert _check_from(own, settings, odoo_ai_home).returncode == 1, "check must report the entries"

    _apply_from(own, settings, odoo_ai_home)

    allow = _allow(settings)
    assert not set(retired) & set(allow), f"left behind: {sorted(set(retired) & set(allow))}"
    assert all(u in allow for u in users)
    assert [b.read_bytes() for b in _backups(settings)] == [before], "one write, one backup of the original"
    assert _check_from(own, settings, odoo_ai_home).returncode == 0
    after = settings.read_bytes()
    _apply_from(own, settings, odoo_ai_home)
    assert settings.read_bytes() == after and len(_backups(settings)) == 1, "a second apply writes nothing"


def test_entries_an_earlier_release_writes_again_are_removed_again_in_one_write(
        settings, odoo_ai_home, tmp_path):
    """A session of an earlier release writes these entries at its own start, for every version
    directory including this one's. The next start of this version removes them again, once
    each time: one write, one backup holding the file as that release left it."""
    *others, own = _versions(tmp_path, "4.18.0", "4.18.1", "4.20.0")
    _apply_from(own, settings, odoo_ai_home)
    made = len(_backups(settings))
    for rounds in (1, 2):
        data = json.loads(settings.read_text(encoding="utf-8"))
        data["permissions"]["allow"] += [r for root in (*others, own) for r in _retired_rules(root)]
        settings.write_text(json.dumps(data), encoding="utf-8")
        left_by_the_release = settings.read_bytes()
        _apply_from(own, settings, odoo_ai_home)
        assert _bash(settings) == []
        newest = _backups(settings)[-1]
        assert len(_backups(settings)) == made + rounds and newest.read_bytes() == left_by_the_release


def test_apply_keeps_every_entry_that_is_not_this_plugins_rule_for_this_script(
        settings, odoo_ai_home, tmp_path):
    """Anchoring guard. Only this plugin's rules for this script, in the four shapes, go:

      1. another plugin's rule for an identically named script    -> stays
      2. this plugin's rule for another script                    -> stays
      3. a user's rule for this script of another shape (a prefix wildcard, another argument,
         another subcommand, a wildcard or a non-version name in the version position, a
         version-like name that is not MAJOR.MINOR.PATCH, a deeper or another parent directory)
         -> stays
      4. the user's hand-written rules                            -> stays
    """
    cache_root = tmp_path / "plugins" / "cache" / "viindoo-plugins"
    (own,) = _versions(tmp_path, "4.20.2")
    parent = own.parent
    script = "scripts/lib/resolve_project_dir.sh"
    keep = [
        *_retired_rules(cache_root / "other-plugin" / "1.0.0"),
        *_retired_rules(cache_root / "other-plugin" / "4.18.0"),
        f"Bash(bash {parent / '4.18.0'}/scripts/lib/some_other_script.sh share *)",
        f"Bash(bash {own}/{script} *)",
        f"Bash(bash {own}/{script} share extra)",
        f"Bash(bash {own}/{script} worktree *)",
        f"Bash(bash {own}/{script})",
        f"Bash(bash {parent}/*/{script} share *)",
        f"Bash(bash {parent}/latest/{script} share *)",
        f"Bash(bash {parent}/4.18/{script} share *)",
        f"Bash(bash {parent}/4.18.0-rc1/{script} isolate)",
        f"Bash(bash {parent}/4.18.0/nested/{script} share *)",
        f"Bash(bash {tmp_path}/elsewhere/4.18.0/{script} share *)",
        f"Bash(bash /usr/bin/true {own}/{script} share)",
        "Bash(sudo *)", "Read(**)", "Bash(git commit:*)", "mcp__some-other-server__tool",
    ]
    retired = _retired_rules(parent / "4.18.0")
    settings.write_text(json.dumps({"permissions": {"allow": [*retired, *keep]}}), encoding="utf-8")

    _apply_from(own, settings, odoo_ai_home)

    allow = _allow(settings)
    assert not set(retired) & set(allow)
    missing = [k for k in keep if k not in allow]
    assert not missing, f"entries that are not this plugin's rule were removed: {missing}"
    assert not [a for a in allow if a not in keep and not a.startswith(("Read(//", "Edit(//", "mcp__"))]


def test_a_dev_checkout_removes_only_the_entries_naming_its_own_directory(settings, odoo_ai_home, tmp_path):
    """A --plugin-dir dev checkout has no version segment in its path, so there is no way to tell
    which directories are versions of the same plugin: it removes the entries naming its own
    directory and none of the version directories beside it, existing or not."""
    (marketplace_version,) = _versions(tmp_path, "4.18.0")
    dev_checkout = marketplace_version.parent / "dev-checkout"  # beside the version directories
    _install_script(dev_checkout)
    gone = marketplace_version.parent / "4.17.0"
    marketplace = [*_retired_rules(marketplace_version), *_retired_rules(gone)]
    own = _retired_rules(dev_checkout)
    settings.write_text(json.dumps({"permissions": {"allow": [*marketplace, *own]}}), encoding="utf-8")

    _apply_from(dev_checkout, settings, odoo_ai_home)

    allow = _allow(settings)
    assert set(marketplace) <= set(allow), f"a dev checkout must never remove a marketplace entry; got {allow}"
    assert not set(own) & set(allow), "the dev checkout's own entries must go"


def test_an_older_versions_start_changes_nothing_a_newer_version_wrote(settings, odoo_ai_home, tmp_path):
    """No flip-flop between two versions: after the newer version converged the file, the older
    version's start finds nothing to add or remove, so it writes nothing and makes no backup."""
    old, _, new = _versions(tmp_path, "4.18.0", "4.18.1", "4.20.0")
    _apply_from(new, settings, odoo_ai_home)
    settled = settings.read_bytes()
    stamp = settings.stat().st_mtime_ns
    backups = _backups(settings)
    for root in (old, new):
        assert _check_from(root, settings, odoo_ai_home).returncode == 0
        _apply_from(root, settings, odoo_ai_home)
    assert settings.read_bytes() == settled and settings.stat().st_mtime_ns == stamp
    assert _backups(settings) == backups, "a start with nothing to change must not write"


def test_opt_out_removes_nothing(settings, odoo_ai_home, tmp_path):
    (own,) = _versions(tmp_path, "4.20.0")
    settings.write_text(json.dumps({"permissions": {"allow": _retired_rules(own)}}), encoding="utf-8")
    before = settings.read_bytes()
    r = _run("apply", settings, odoo_ai_home,
             env_extra={"CLAUDE_PLUGIN_ROOT": str(own), "ODOO_AI_NO_AUTO_PERMS": "1"})
    assert r.returncode == 0 and settings.read_bytes() == before and _backups(settings) == []


# ---------------------------------------------------------------------------
# Subsumption - do not add a rule the user already has
# ---------------------------------------------------------------------------
#
# On a machine whose permissions.allow[] already holds a blanket like Read/Edit, the
# step's rules are redundant the moment they are written. `apply` checks every rule against
# config_merge.py json-rule-covered before writing it, and `check` must agree with whatever
# `apply` decided (a rule apply skips as covered must not make check report incompleteness, or
# the SessionStart hook loops).
#
# The bias is deliberately asymmetric: wrongly concluding "covered" silently withholds a needed
# permission; wrongly concluding "not covered" only writes one harmless redundant rule. So only a
# small enumerated set of forms counts as coverage. A parenthesized `Read(**)` / `Edit(**)` is NOT
# one of them: it is anchored to the SESSION's working directory at match time, so it cannot be
# proven to contain an absolute target like $ODOO_AI_HOME. Each case below seeds rules that touch
# DIFFERENT step rules, so one apply decides them all independently.
def _apply_and_check(settings, odoo_ai_home, plugin_root):
    env = {"CLAUDE_PLUGIN_ROOT": str(plugin_root)}
    r = _run("apply", settings, odoo_ai_home, env_extra=env)
    assert r.returncode == 0, f"apply must exit 0; stderr={r.stderr}"
    allow = _allow(settings)
    r_check = _run("check", settings, odoo_ai_home, env_extra=env)
    return allow, r_check


@pytest.fixture()
def plugin_root(tmp_path):
    root = tmp_path / "plugins" / "4.20.2"
    root.mkdir(parents=True)
    return root


def test_apply_skips_what_an_exact_duplicate_or_a_blanket_already_covers_and_writes_nothing(
        settings, odoo_ai_home, plugin_root):
    """A bare Read covers the Read rule, the Edit rule is an exact duplicate and the local-server
    tool rules are exact duplicates: all covered, so apply performs zero writes - no backup at all."""
    edit_rule = f"Edit(/{odoo_ai_home}/projects/**)"
    seed = ["Read", edit_rule, *LOCAL_TOOL_RULES]
    settings.write_text(json.dumps({"permissions": {"allow": seed}}), encoding="utf-8")

    allow, r_check = _apply_and_check(settings, odoo_ai_home, plugin_root)
    assert allow == seed, f"every rule is covered, nothing may be added; got {allow}"
    assert not list(settings.parent.glob(f"{settings.name}.bak.*")), (
        "with every rule already covered, apply must perform zero writes and thus create no backup"
    )
    assert r_check.returncode == 0, f"check must agree everything is satisfied; stderr={r_check.stderr}"


def test_apply_skips_the_edit_rule_covered_by_a_bare_edit_blanket(settings, odoo_ai_home, plugin_root):
    """A bare "Edit" (no parentheses) matches all file edits: the Edit rule is skipped, the Read
    rule beside it (covered by nothing here) is added, and check agrees."""
    settings.write_text(json.dumps({"permissions": {"allow": ["Edit"]}}), encoding="utf-8")

    allow, r_check = _apply_and_check(settings, odoo_ai_home, plugin_root)
    assert not any(a.startswith("Edit(") for a in allow), f"Edit rule must be skipped; got {allow}"
    assert f"Read(/{odoo_ai_home}/**)" in allow, f"the uncovered Read rule must be added; got {allow}"
    assert r_check.returncode == 0, f"check must agree bare Edit covers the Edit rule; stderr={r_check.stderr}"


def test_apply_skips_what_an_ancestor_glob_covers_and_adds_the_rest(
        settings, odoo_ai_home, plugin_root):
    """An absolute Read(//<ancestor>/**) covers the Read rule (plain string containment, no
    dependency on a session's working directory); the Edit rule, covered by nothing, is still added.
    A user's prefix wildcard for the resolve script is the user's: it stays."""
    ancestor_rule = f"Read(/{odoo_ai_home.parent}/**)"
    prefix_rule = f"Bash(bash {plugin_root}/scripts/lib/resolve_project_dir.sh *)"
    settings.write_text(json.dumps({"permissions": {"allow": [ancestor_rule, prefix_rule]}}),
                        encoding="utf-8")

    allow, r_check = _apply_and_check(settings, odoo_ai_home, plugin_root)
    assert f"Read(/{odoo_ai_home}/**)" not in allow, (
        f"the specific Read rule must be skipped - an ancestor directory rule covers it; got {allow}"
    )
    assert ancestor_rule in allow and prefix_rule in allow
    assert f"Edit(/{odoo_ai_home}/projects/**)" in allow, "the uncovered Edit rule must be added"
    assert r_check.returncode == 0, f"check must agree the existing rules cover theirs; stderr={r_check.stderr}"


def test_a_relative_double_star_is_not_coverage_so_the_rules_are_added(
        settings, odoo_ai_home, plugin_root):
    """Read(**) / Edit(**) (no `//` or `~/` anchor) are outside the enumerated set of coverage
    forms: the conservative direction is to still add the rule rather than guess."""
    settings.write_text(json.dumps({"permissions": {"allow": ["Read(**)", "Edit(**)"]}}), encoding="utf-8")

    allow, _ = _apply_and_check(settings, odoo_ai_home, plugin_root)
    assert f"Read(/{odoo_ai_home}/**)" in allow, f"bare relative Read(**) is not coverage; got {allow}"
    assert f"Edit(/{odoo_ai_home}/projects/**)" in allow, f"bare relative Edit(**) is not coverage; got {allow}"


def test_the_bash_rules_are_removed_even_when_a_blanket_makes_every_other_rule_covered(
        settings, odoo_ai_home, tmp_path):
    """Removal and subsumption are independent: with every rule covered by a blanket (and nothing
    to add), the entries for the resolve script still go, and the user's blanket stays."""
    version_a = tmp_path / "plugins" / "4.18.0"
    version_b = tmp_path / "plugins" / "4.20.2"
    version_a.mkdir(parents=True)
    version_b.mkdir(parents=True)
    retired = [*_retired_rules(version_a), *_retired_rules(version_b)]
    seed = [*retired, "Read", "Edit", *LOCAL_TOOL_RULES, "Bash(*)"]
    settings.write_text(json.dumps({"permissions": {"allow": seed}}), encoding="utf-8")

    allow, r_check = _apply_and_check(settings, odoo_ai_home, version_b)
    assert allow == seed[len(retired):], f"only the entries for the resolve script go; got {allow}"
    assert r_check.returncode == 0, f"check must agree the state is fully converged; stderr={r_check.stderr}"
