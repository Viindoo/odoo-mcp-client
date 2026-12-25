#!/usr/bin/env python3
"""install_check.py - do this repository's plugins install and load in Claude Code?

    install_check.py [--source checkout] [--catalog FILE]
    install_check.py --source published [--expect-pin SHA [--wait SECONDS]]

Both sources install every plugin of this repository into a Claude Code configuration directory of
its own and pass only when each one is installed, enabled, at the version its `plugin.json` states
in this checkout, and reports no load error.

  checkout   the plugins as they are in the working tree. They are copied under a marketplace root
             of a temporary directory whose catalog carries the settings of the live catalog of
             `Viindoo/claude-plugins` (read now, or taken from --catalog FILE) around the copied
             plugins; Claude Code's own `plugin validate` must also pass on each plugin directory.
  published  the marketplace as published: `Viindoo/claude-plugins` is added in the configuration
             directory and the plugins are installed from it. --expect-pin SHA first waits (up to
             --wait seconds) until the catalog Claude Code itself fetched into that directory pins
             every plugin of this repository to SHA, refreshing the marketplace with
             `claude plugin marketplace update` between looks; no cached copy of the catalog is read.

The configuration directory, HOME and every cache the child process writes live in a temporary
directory that is removed at the end; the person's own configuration is never read or changed.
A command that fetches (adding a marketplace, installing a plugin) and exits non-zero is run again a
bounded number of times before it counts.

Needs `claude` on PATH. Exit 0 pass, 1 the plugins do not install or load, 2 it could not run,
3 the pin never showed up in the published marketplace. Stdlib only.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import marketplace_catalog as mc  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
STEP_TIMEOUT = 600
PASS, FAILED, CANNOT_RUN, NOT_PUBLISHED = 0, 1, 2, 3
# Seconds between two looks at the published marketplace while waiting for a pin.
POLL_SECONDS = 10
COPY_IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".git", ".venv", "node_modules", ".pytest_cache")
# Environment variables that would steer the child Claude Code towards the caller's own session.
FOREIGN_PREFIXES = ("CLAUDE", "ANTHROPIC")


def isolated_env(base, work):
    """The child environment: the caller's, minus Claude Code's own variables, with every
    configuration, home and cache location inside `work`."""
    env = {k: v for k, v in base.items() if not k.startswith(FOREIGN_PREFIXES)}
    home = Path(work) / "home"
    env.update({
        "HOME": str(home),
        "CLAUDE_CONFIG_DIR": str(Path(work) / "config"),
        "XDG_CONFIG_HOME": str(home / ".config"),
        "XDG_CACHE_HOME": str(home / ".cache"),
        "XDG_DATA_HOME": str(home / ".local" / "share"),
    })
    return env


def evaluate(listing, expected, marketplace):
    """The problems of an installed set: [(kind, plugin id, detail)], empty when it passes.

    `listing` is `claude plugin list --json`; `expected` maps each plugin name of this repository to
    the version its plugin.json states."""
    problems = []
    for name, version in sorted(expected.items()):
        plugin_id = "%s@%s" % (name, marketplace)
        entries = [e for e in listing if e.get("id") == plugin_id]
        if not entries:
            problems.append(("not-installed", plugin_id, ""))
        for entry in entries:
            if not entry.get("enabled"):
                problems.append(("disabled", plugin_id, ""))
            if entry.get("version") != version:
                problems.append(("version", plugin_id, "listed %s, plugin.json states %s" % (entry.get("version"), version)))
            for error in entry.get("errors") or []:
                problems.append(("load-error", plugin_id, error))
    return problems


def unknown_marketplaces(names):
    return [n for n in names if n not in mc.KNOWN_MARKETPLACES]


class Runner:
    def __init__(self, claude, env, cwd):
        self.claude, self.env, self.cwd = claude, env, cwd

    def run(self, *args):
        """(exit code, output) of `claude <args>`; a call past its time limit is code 124."""
        print("$ claude %s" % " ".join(args), flush=True)
        try:
            done = subprocess.run([self.claude, *args], env=self.env, cwd=self.cwd, capture_output=True,
                                  text=True, timeout=STEP_TIMEOUT)
        except subprocess.TimeoutExpired:
            return 124, "no answer within %d s" % STEP_TIMEOUT
        return done.returncode, (done.stdout + done.stderr).strip()

    def fetch(self, *args):
        """run() for a command that fetches: one that exits non-zero is run again, as what it fetches
        from can refuse for a moment. One that gave no answer within its time limit is not."""
        def attempt():
            code, output = self.run(*args)
            if code in (0, 124):
                return (code, output), None
            return (code, output), "install_check: `claude %s` exited %d: %s" % (
                " ".join(args), code, " ".join(output.split())[-200:])

        return mc.try_again(attempt)


def wait_for_pin(names, sha, seconds, read, refresh, sleep=time.sleep, clock=time.monotonic):
    """The catalog `read()` returns once it pins every plugin of `names` to `sha`, else the last one
    read when `seconds` have passed; `refresh()` fetches the marketplace again between two looks."""
    deadline = clock() + seconds
    while True:
        catalog = read()
        if mc.pin_reached(catalog, names, sha) or clock() >= deadline:
            return catalog
        sleep(POLL_SECONDS)
        refresh()


def find_marketplace(listing, repository):
    """(name, install location) of the marketplace added from `repository` in `claude plugin
    marketplace list --json`, else None."""
    for entry in listing:
        if entry.get("repo") == repository and entry.get("name") and entry.get("installLocation"):
            return entry["name"], entry["installLocation"]
    return None


def read_fetched_catalog(location):
    return mc.read_catalog_file(Path(location) / ".claude-plugin" / "marketplace.json")


def check(args, claude):
    plugins = mc.checkout_plugins(ROOT)
    if not plugins:
        print("no plugin found under plugins/*/.claude-plugin/plugin.json", file=sys.stderr)
        return CANNOT_RUN
    live = None
    if args.source == "checkout":
        if args.catalog:
            live = mc.read_catalog_file(args.catalog)
            print("catalog settings: %s" % args.catalog)
        else:
            live = mc.read_live_catalog()
            print("catalog settings: live catalog of %s" % mc.LIVE_REPOSITORY)
        unknown = unknown_marketplaces(mc.dependency_marketplaces(plugins, live["name"]))
        if unknown:
            return cannot_add(unknown)
    work = tempfile.mkdtemp(prefix="install-check-")
    try:
        return run_in(work, args, claude, plugins, live)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def cannot_add(names):
    print("cannot add marketplace(s) %s: no source is known for them (KNOWN_MARKETPLACES in "
          "scripts/marketplace_catalog.py)" % ", ".join(names), file=sys.stderr)
    return CANNOT_RUN


def add_dependency_marketplaces(runner, names, problems):
    # A machine with no interactive session yet does not know the marketplaces the dependencies live in.
    for name in names:
        code, output = runner.fetch("plugin", "marketplace", "add", mc.KNOWN_MARKETPLACES[name])
        if code:
            print(output)
            problems.append(("marketplace-add-failed", name, ""))


def run_in(work, args, claude, plugins, live):
    work = Path(work)
    for sub in ("home", "config", "cwd"):
        (work / sub).mkdir()
    runner = Runner(claude, isolated_env(os.environ, work), work / "cwd")
    expected = {p["name"]: p["version"] for p in plugins}
    problems = []

    code, output = runner.run("--version")
    print(output)

    if args.source == "checkout":
        catalog = live
        add_dependency_marketplaces(runner, mc.dependency_marketplaces(plugins, catalog["name"]), problems)
        root = work / "marketplace"
        for plugin in plugins:
            shutil.copytree(ROOT / "plugins" / plugin["dir"], root / "plugins" / plugin["dir"],
                            symlinks=True, ignore=COPY_IGNORE)
        (root / ".claude-plugin").mkdir()
        (root / ".claude-plugin" / "marketplace.json").write_text(
            json.dumps(mc.local_catalog(catalog, plugins), indent=2) + "\n", encoding="utf-8")
        for plugin in plugins:
            code, output = runner.run("plugin", "validate", str(root / "plugins" / plugin["dir"]))
            if code:
                print(output)
                problems.append(("validate", plugin["name"], ""))
        code, output = runner.fetch("plugin", "marketplace", "add", str(root))
        if code:
            print(output)
            print("FAIL: marketplace add failed")
            return FAILED
    else:
        code, output = runner.fetch("plugin", "marketplace", "add", mc.LIVE_REPOSITORY)
        if code:
            print(output)
            print("FAIL: marketplace add failed")
            return FAILED
        code, output = runner.run("plugin", "marketplace", "list", "--json")
        found = find_marketplace(json.loads(output), mc.LIVE_REPOSITORY) if not code else None
        if not found:
            print(output)
            print("FAIL: the marketplace added from %s is not in `claude plugin marketplace list --json`" % mc.LIVE_REPOSITORY)
            return FAILED
        name, location = found
        read = lambda: read_fetched_catalog(location)
        catalog = read()
        if args.expect_pin:
            names = sorted(expected)
            catalog = wait_for_pin(names, args.expect_pin, args.wait, read,
                                   lambda: print(runner.run("plugin", "marketplace", "update", name)[1]))
            if not mc.pin_reached(catalog, names, args.expect_pin):
                print("FAIL [pin-not-published] after %d s the marketplace Claude Code fetched pins %s, not %s" % (
                    args.wait, json.dumps(mc.pinned_shas(catalog, names)), args.expect_pin))
                return NOT_PUBLISHED
            print("the marketplace Claude Code fetched pins %s" % args.expect_pin[:7])
        unknown = unknown_marketplaces(mc.dependency_marketplaces(plugins, catalog["name"]))
        if unknown:
            return cannot_add(unknown)
        add_dependency_marketplaces(runner, mc.dependency_marketplaces(plugins, catalog["name"]), problems)
    return install_and_judge(runner, plugins, expected, catalog, problems, args.source)


def install_and_judge(runner, plugins, expected, catalog, problems, source):
    marketplace = catalog["name"]
    for plugin in plugins:
        plugin_id = "%s@%s" % (plugin["name"], marketplace)
        code, output = runner.fetch("plugin", "install", plugin_id)
        print(output)
        if code:
            problems.append(("install-failed", plugin_id, ""))

    code, output = runner.run("plugin", "list", "--json")
    try:
        listing = json.loads(output)
    except ValueError:
        print(output)
        print("FAIL: `claude plugin list --json` printed no JSON")
        return FAILED
    problems += evaluate(listing, expected, marketplace)

    for plugin_id in sorted("%s@%s" % (n, marketplace) for n in expected):
        entry = next((e for e in listing if e.get("id") == plugin_id), {})
        print("%-40s version %-8s enabled %-5s errors %d" % (
            plugin_id, entry.get("version"), entry.get("enabled"), len(entry.get("errors") or [])))
    if not problems:
        print("PASS: every plugin of this repository is installed, enabled, at the version of its plugin.json, "
              "and loads without error (%s)" % source)
        return PASS
    for kind, plugin_id, detail in problems:
        print("FAIL [%s] %s %s" % (kind, plugin_id, detail))
    for gap in mc.catalog_gaps(catalog, plugins):
        print("FIX: the catalog of %s does not list %r in %s, so a plugin's dependency in that marketplace is "
              "not installed with it. Add it to the catalog's root in %s." % (
                  marketplace, gap, mc.ALLOW_KEY, mc.LIVE_REPOSITORY))
    return FAILED


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--source", choices=("checkout", "published"), default="checkout")
    parser.add_argument("--catalog", help="catalog file whose settings the checkout run uses instead of the live catalog")
    parser.add_argument("--expect-pin", metavar="SHA", help="published: wait until the live catalog pins this commit")
    parser.add_argument("--wait", type=int, default=300, metavar="SECONDS")
    parser.add_argument("--claude", default="claude", help="the Claude Code executable")
    args = parser.parse_args(argv)
    if args.source == "published" and args.catalog:
        parser.error("--catalog applies to --source checkout")
    if args.source == "checkout" and args.expect_pin:
        parser.error("--expect-pin applies to --source published")
    claude = shutil.which(args.claude)
    if not claude:
        print("`%s` is not on PATH: install Claude Code first (npm install -g @anthropic-ai/claude-code)" % args.claude,
              file=sys.stderr)
        return CANNOT_RUN
    try:
        return check(args, claude)
    except (OSError, ValueError, KeyError) as exc:
        print("install_check: cannot run: %s" % exc, file=sys.stderr)
        return CANNOT_RUN


if __name__ == "__main__":
    sys.exit(main())
