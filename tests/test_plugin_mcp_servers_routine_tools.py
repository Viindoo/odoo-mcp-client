"""Behaviour tests: the routine tool set of scripts/lib/plugin_mcp_servers.py.

The set is every tool the `odoo-local` and `odoo-media` servers register, read from their source,
less the four a human decides. `rule-covered` says whether a settings file's allow list already
grants one of them.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "odoo-ai-agents"
LIB = PLUGIN / "scripts" / "lib" / "plugin_mcp_servers.py"
NAME = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["name"]
LOCAL = f"mcp__plugin_{NAME}_odoo-local"
MEDIA = f"mcp__plugin_{NAME}_odoo-media"


def _cli(*args, lib=LIB):
    return subprocess.run([sys.executable, str(lib), *args], capture_output=True, text=True, timeout=30)


def _settings(tmp_path, allow):
    p = tmp_path / "settings.json"
    p.write_text(json.dumps({"permissions": {"allow": allow}}), encoding="utf-8")
    return p


def test_the_routine_set_has_every_lease_instance_and_media_tool_but_the_human_decided_ones():
    r = _cli("routine")
    assert r.returncode == 0
    got = r.stdout.split()
    for tool in ("lease_acquire", "lease_release", "lease_park", "lease_adopt", "lease_list", "lease_find",
                 "db_preflight", "instance_build", "job_wait", "instance_serve", "instance_status",
                 "instance_expose", "instance_unexpose", "instance_i18n_export", "catalog_read"):
        assert f"{LOCAL}__{tool}" in got, tool
    for tool in ("speech_synthesize", "speech_transcribe", "youtube_check", "youtube_status", "media_info"):
        assert f"{MEDIA}__{tool}" in got, tool
    for tool in (f"{LOCAL}__lease_gc", f"{MEDIA}__youtube_upload", f"{MEDIA}__youtube_set_privacy",
                 f"{MEDIA}__youtube_delete"):
        assert tool not in got, tool
    assert len(got) == len(set(got))


def _load():
    import importlib.util
    spec = importlib.util.spec_from_file_location("plugin_mcp_servers_under_test", LIB)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _copy_plugin(tmp_path):
    plugin = tmp_path / "plugin"
    shutil.copytree(PLUGIN / "scripts" / "lib", plugin / "scripts" / "lib")
    shutil.copytree(PLUGIN / "scripts" / "mcp", plugin / "scripts" / "mcp",
                    ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(PLUGIN / ".claude-plugin", plugin / ".claude-plugin")
    return plugin


def test_a_tool_registered_later_is_in_the_set_with_no_edit_to_the_library(tmp_path):
    plugin = _copy_plugin(tmp_path)
    (plugin / "scripts" / "mcp" / "odoo_local" / "tools_extra.py").write_text(
        'def register(registry, ctx):\n    registry.add(\n        "lease_brand_new", "d", {}, {}, None)\n',
        encoding="utf-8")
    got = _cli("routine", lib=plugin / "scripts" / "lib" / "plugin_mcp_servers.py").stdout.split()
    assert f"{LOCAL}__lease_brand_new" in got


def test_every_human_decided_name_is_still_registered_by_its_server():
    mod = _load()
    for server, names in mod.HUMAN_DECIDED_TOOLS.items():
        assert names <= set(mod.registered_tools(server)), f"{server}: renamed or removed: {names}"


def test_the_human_decided_names_are_the_ones_auto_approve_local_leaves_to_a_human_prompt():
    mod = _load()
    hook = (PLUGIN / "hooks" / "auto-approve-local.sh").read_text(encoding="utf-8")
    listed = {t for names in mod.HUMAN_DECIDED_TOOLS.values() for t in names}
    named_in_hook = {t for t in ("lease_gc", "youtube_upload", "youtube_set_privacy", "youtube_delete")
                     if f'short == "{t}"' in hook}
    assert named_in_hook == listed


def test_every_routine_tool_is_a_local_tool():
    for tool in _cli("routine").stdout.split():
        assert _cli("match", tool).returncode == 0


def test_covered_by_the_exact_name_or_the_rule_of_its_own_server(tmp_path):
    for server, tool in ((LOCAL, "lease_acquire"), (MEDIA, "speech_probe")):
        name = f"{server}__{tool}"
        for allow in ([name], [server], [server + "__*"]):
            assert _cli("rule-covered", str(_settings(tmp_path, allow)), name).returncode == 0, allow


def test_not_covered_by_another_tool_server_or_plugin(tmp_path):
    name = f"{LOCAL}__lease_acquire"
    for allow in ([], [f"{LOCAL}__lease_park"], [MEDIA], [f"{MEDIA}__*"], ["mcp__plugin_other_odoo-local"],
                  ["mcp__plugin_other_odoo-local__lease_acquire"]):
        assert _cli("rule-covered", str(_settings(tmp_path, allow)), name).returncode == 1, allow
    assert _cli("rule-covered", str(_settings(tmp_path, [LOCAL])), f"{MEDIA}__speech_probe").returncode == 1
