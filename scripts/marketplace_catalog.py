#!/usr/bin/env python3
"""marketplace_catalog.py - what this repository's plugins and the live marketplace catalog say.

A library for scripts/install_check.py and scripts/ci_pin_preview.py (stdlib only). It reads:

- the plugins of a checkout (`plugins/<name>/.claude-plugin/plugin.json`: name, version,
  dependencies);
- the catalog of the published marketplace repository (`Viindoo/claude-plugins`), from the network
  or from a file;

and answers the questions the checks ask of the two: which sha the catalog pins, which catalog
settings an install resolves by, which marketplaces the plugins' dependencies live in and whether
the catalog allows them, and what a catalog for a local copy of the checkout looks like.
"""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

LIVE_REPOSITORY = "Viindoo/claude-plugins"
LIVE_CATALOG_URL = "https://raw.githubusercontent.com/%s/HEAD/.claude-plugin/marketplace.json" % LIVE_REPOSITORY
# The plugin whose pin stands for the whole repository: every plugin of it is pinned to one sha.
PIN_PLUGIN = "odoo-ai-agents"
# Marketplaces a machine with no interactive session yet does not know, with the source that adds them.
KNOWN_MARKETPLACES = {"claude-plugins-official": "anthropics/claude-plugins-official"}
ALLOW_KEY = "allowCrossMarketplaceDependenciesOn"


def read_catalog_text(text):
    catalog = json.loads(text)
    if not isinstance(catalog, dict) or not isinstance(catalog.get("plugins"), list) or not catalog.get("name"):
        raise ValueError("not a marketplace catalog (needs a name and a plugins list)")
    return catalog


def read_catalog_file(path):
    return read_catalog_text(Path(path).read_text(encoding="utf-8"))


def read_live_catalog(url=LIVE_CATALOG_URL, timeout=30):
    request = urllib.request.Request(url, headers={"User-Agent": "odoo-mcp-client-ci"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return read_catalog_text(response.read().decode("utf-8"))


def checkout_plugins(root):
    """The plugins of a checkout: [{name, version, dependencies: [(name, marketplace or None)]}], by name."""
    found = []
    for manifest in sorted(Path(root).glob("plugins/*/.claude-plugin/plugin.json")):
        data = json.loads(manifest.read_text(encoding="utf-8"))
        found.append({
            "name": data["name"],
            "version": data["version"],
            "dir": manifest.parent.parent.name,
            "dependencies": [parse_dependency(d) for d in data.get("dependencies") or []],
        })
    return found


def parse_dependency(entry):
    """`name`, `name@marketplace` or `{name, marketplace}` -> (name, marketplace or None)."""
    if isinstance(entry, dict):
        return entry["name"], entry.get("marketplace")
    name, _, marketplace = entry.partition("@")
    return name, marketplace or None


def dependency_marketplaces(plugins, own):
    """Marketplaces other than `own` that the plugins' dependencies resolve in."""
    return sorted({m for p in plugins for _, m in p["dependencies"] if m and m != own})


def allowed_marketplaces(catalog):
    return set(catalog.get(ALLOW_KEY) or [])


def catalog_gaps(catalog, plugins):
    """Marketplaces the plugins depend on that the catalog does not allow: an install of the plugins
    from this catalog leaves those dependencies uninstalled."""
    return [m for m in dependency_marketplaces(plugins, catalog["name"]) if m not in allowed_marketplaces(catalog)]


def local_catalog(live, plugins):
    """The settings of `live` (everything except its plugin list) around the checkout's plugins, each
    resolved from its own directory under the catalog's root."""
    catalog = {k: v for k, v in live.items() if k != "plugins"}
    catalog["plugins"] = [{"name": p["name"], "source": "./plugins/%s" % p["dir"]} for p in plugins]
    return catalog


def pinned_shas(catalog, names):
    """{plugin name: sha or None} for each of `names` in the catalog (None: not listed or not pinned)."""
    found = {}
    for entry in catalog["plugins"]:
        source = entry.get("source")
        found[entry.get("name")] = source.get("sha") if isinstance(source, dict) else None
    return {name: found.get(name) for name in names}


def pin_reached(catalog, names, sha):
    """True when every plugin of `names` is pinned to `sha`."""
    return all(pinned == sha for pinned in pinned_shas(catalog, names).values())
