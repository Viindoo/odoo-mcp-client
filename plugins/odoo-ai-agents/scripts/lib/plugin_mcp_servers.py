#!/usr/bin/env python3
"""plugin_mcp_servers.py - SSOT for this plugin's LOCAL (non-browser) MCP servers.

The plugin's bundled `.mcp.json` ships two DIFFERENT kinds of stdio MCP server, and
they must never be treated alike:

  - BROWSER families (chrome-devtools/playwright/pagecast, headless+headed) - pure
    UI-automation surfaces, safe to blanket-auto-allow. Their SSOT is
    `browser_prefixes.py`.
  - LOCAL servers - talk to THIS MACHINE's own on-disk state (allocator leases,
    instance lifecycle, catalog reads: `odoo-local`) or carry the values the
    operator configured through the plugin's options (narration speech and
    YouTube publishing: `odoo-media`) via a `${CLAUDE_PLUGIN_ROOT}`-relative
    Python entry point. Some of their tools are destructive (a lease release or an
    applied gc can stop a process group and drop a database), so they are NOT a
    browser-style blanket-allow surface, and `${CLAUDE_PLUGIN_ROOT}` only resolves
    inside Claude Code - a local server can never be forwarded to a non-Claude
    runtime's MCP manifest.

This module is the single source of truth for the second set, `LOCAL_SERVERS`, and
is read by:
  - `browser_prefixes.py` - SUBTRACTS this set from its derived permission
    prefixes, so a local server is never seeded as a "browser" permission.
  - `generator/gen_mcp_manifests.py` - EXCLUDES this set from the Codex/Gemini
    manifests it derives from `.mcp.json` (those runtimes cannot resolve
    `${CLAUDE_PLUGIN_ROOT}`).
  - `hooks/auto-approve-local.sh` - the PermissionRequest hook that auto-allows
    a local server's tools (except an apply-mode `lease_gc`).

A local server is ALWAYS plugin-bundled (declared in this plugin's own
`.mcp.json`) - unlike the five opt-in browser families, it is never registered
stand-alone, so its tools carry ONLY the plugin-namespaced form
(`mcp__plugin_<plugin>_<server>__<tool>`), never a bare `mcp__<server>__<tool>`
form. Add a new local server here (and to `.mcp.json`) in lockstep - this is the
one place every consumer reads.

stdlib-only (no jq, no 3rd-party). Tiny CLI for shell hooks that cannot import
Python modules directly:

    python3 plugin_mcp_servers.py servers
        Print each local server name, one per line.

    python3 plugin_mcp_servers.py prefixes
        Print each local server's plugin-namespaced tool-call prefix
        (``mcp__plugin_<name>_<server>``), one per line.

    python3 plugin_mcp_servers.py match <tool_name>
        Exit 0 if <tool_name> is namespaced to one of these local servers, else
        exit 1.

    python3 plugin_mcp_servers.py routine
        Print the full tool-call name of every tool the local servers register except the
        human-decided ones (``lease_gc``, ``youtube_upload``, ``youtube_set_privacy``,
        ``youtube_delete``), one per line. Setup step 32 (state_root_permissions.py `apply`) writes
        each as an exact `permissions.allow` rule.

    python3 plugin_mcp_servers.py rule-covered <settings.json> <tool_name>
        Exit 0 if the settings file's `permissions.allow` already grants <tool_name>: the exact
        name, or the rule of its server (bare or with `__*`). Else exit 1.
"""
import ast
import json
import re
import sys
from pathlib import Path

# scripts/lib/plugin_mcp_servers.py -> plugin_root is two dirs up (lib -> scripts -> root).
PLUGIN_ROOT = Path(__file__).resolve().parent.parent.parent

FALLBACK_PLUGIN_NAME = "odoo-ai-agents"

# The plugin-bundled LOCAL stdio MCP servers. See module docstring for why these
# are kept separate from browser_prefixes.py's STATIC_SERVERS.
LOCAL_SERVERS = frozenset({"odoo-local", "odoo-media"})

_SAFE = re.compile(r"[^A-Za-z0-9_-]")


def _normalize(name: str) -> str:
    """Normalize any char outside [A-Za-z0-9_-] to '_' (mirrors Claude Code)."""
    return _SAFE.sub("_", name)


def _read_plugin_name(plugin_root: Path) -> str:
    try:
        data = json.loads((plugin_root / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        name = data.get("name")
        if isinstance(name, str) and name.strip():
            return name
    except Exception:
        pass
    return FALLBACK_PLUGIN_NAME


def is_local_server(name: str) -> bool:
    """True if `name` is one of this plugin's local (Claude-only) MCP servers."""
    return name in LOCAL_SERVERS


def local_tool_prefix(server: str, plugin_root: Path = PLUGIN_ROOT) -> str:
    """Return the plugin-namespaced tool-call prefix for a local server, e.g.
    'mcp__plugin_odoo-ai-agents_odoo-local'. A local server is always
    plugin-bundled, so - unlike a browser family - it has no bare stand-alone
    form; callers must not also probe a bare `mcp__<server>` prefix for it.
    """
    name = _normalize(_read_plugin_name(plugin_root))
    return f"mcp__plugin_{name}_{_normalize(server)}"


# The routine tools: every tool a local server registers except the few that stay a human
# decision. They are written as exact `permissions.allow` rules (an allow rule is evaluated before
# the auto-mode permission classifier, which may refuse a routine lease, build, serve, park,
# release or public-address call), so a run on its own leased instance is never refused; a tool
# registered later is covered with no edit here. Lease ownership stays enforced by
# hooks/block-unowned-lease-mutation.sh and by the allocator.
# HUMAN_DECIDED_TOOLS mirrors hooks/auto-approve-local.sh: an apply-mode gc, and the outward or
# irreversible YouTube steps.
HUMAN_DECIDED_TOOLS = {
    "odoo-local": frozenset({"lease_gc"}),
    "odoo-media": frozenset({"youtube_upload", "youtube_set_privacy", "youtube_delete"}),
}


def registered_tools(server: str, plugin_root: Path = PLUGIN_ROOT):
    """Names the `server` registers, read from the `registry.add("<name>", ...)` calls in the
    server's package under scripts/mcp/ (source text parsed, never imported), in file then source
    order. A tool added to the package is therefore seen with no edit here."""
    package = plugin_root / "scripts" / "mcp" / server.replace("-", "_")
    names = []
    for path in sorted(package.glob("*.py")):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (OSError, SyntaxError, ValueError):
            continue
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Attribute) and n.func.attr == "add"
                 and isinstance(n.func.value, ast.Name) and n.func.value.id == "registry"
                 and n.args and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str)]
        for call in sorted(calls, key=lambda n: (n.lineno, n.col_offset)):
            if call.args[0].value not in names:
                names.append(call.args[0].value)
    return names


def routine_tools(plugin_root: Path = PLUGIN_ROOT):
    """Full tool-call names of every registered tool of every local server that is not human-decided."""
    out = []
    for server in sorted(LOCAL_SERVERS):
        prefix = local_tool_prefix(server, plugin_root)
        out.extend(f"{prefix}__{t}" for t in registered_tools(server, plugin_root)
                   if t not in HUMAN_DECIDED_TOOLS.get(server, ()))
    return out


def rule_covered(allow, tool_name: str, plugin_root: Path = PLUGIN_ROOT) -> bool:
    """True if an `allow` list already grants `tool_name` (a tool of a local server): the exact
    name, or the rule of its server (bare or with `__*`) that covers every tool of it."""
    server, _short = split_local_tool(tool_name, plugin_root)
    covering = {tool_name}
    if server is not None:
        server_rule = local_tool_prefix(server, plugin_root)
        covering |= {server_rule, server_rule + "__*"}
    return any(a in covering for a in allow)


def split_local_tool(tool_name: str, plugin_root: Path = PLUGIN_ROOT):
    """If `tool_name` is namespaced to one of this plugin's local servers, return
    `(server, short_tool_name)`; otherwise return `(None, None)`.

    e.g. split_local_tool("mcp__plugin_odoo-ai-agents_odoo-local__lease_gc")
         -> ("odoo-local", "lease_gc")
    """
    for server in LOCAL_SERVERS:
        prefix = local_tool_prefix(server, plugin_root) + "__"
        if tool_name.startswith(prefix):
            return server, tool_name[len(prefix):]
    return None, None


def is_local_tool(tool_name: str, plugin_root: Path = PLUGIN_ROOT) -> bool:
    """True if tool_name belongs to one of this plugin's local MCP servers."""
    server, _short = split_local_tool(tool_name, plugin_root)
    return server is not None


def main(argv) -> int:
    if len(argv) >= 2 and argv[1] == "servers":
        for s in sorted(LOCAL_SERVERS):
            print(s)
        return 0
    if len(argv) >= 2 and argv[1] == "prefixes":
        for s in sorted(LOCAL_SERVERS):
            print(local_tool_prefix(s))
        return 0
    if len(argv) >= 3 and argv[1] == "match":
        return 0 if is_local_tool(argv[2]) else 1
    if len(argv) >= 2 and argv[1] == "routine":
        for t in routine_tools():
            print(t)
        return 0
    if len(argv) >= 4 and argv[1] == "rule-covered":
        try:
            data = json.loads(Path(argv[2]).read_text(encoding="utf-8"))
            allow = (data.get("permissions") or {}).get("allow") or []
        except Exception:
            allow = []
        return 0 if rule_covered(allow, argv[3]) else 1
    print("Usage: plugin_mcp_servers.py {servers|prefixes|match <tool_name>|routine|"
          "rule-covered <settings.json> <tool_name>}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
