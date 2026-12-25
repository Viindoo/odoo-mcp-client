"""The install check (`scripts/install_check.py`) and the CI wiring around it.

Everything here runs without Claude Code: a stub executable stands in for it, and the decisions the
check makes (what the catalog around the checkout's plugins is, what counts as a pass, how the child
process is isolated, when the published pin is reached, what a pull request shows of the pin
decision) are tested as functions. Only a message's presence is relied on, never its wording.
"""
from __future__ import annotations

import copy
import http.server
import json
import os
import socket
import stat
import struct
import subprocess
import sys
import textwrap
import threading
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import ci_pin_preview as preview_mod  # noqa: E402
import install_check as ic  # noqa: E402
import marketplace_catalog as mc  # noqa: E402

PASS, FAILED, CANNOT_RUN, NOT_PUBLISHED = 0, 1, 2, 3
SHA = "a" * 40
OTHER_SHA = "b" * 40
OFFICIAL = "claude-plugins-official"


def _plugin(name, version="1.0.0", dependencies=None):
    return {"name": name, "version": version, "dir": name,
            "dependencies": [mc.parse_dependency(d) for d in dependencies or []]}


def _live(**extra):
    catalog = {
        "$schema": "https://example.invalid/marketplace.schema.json",
        "name": "market",
        "owner": {"name": "Owner"},
        "plugins": [
            {"name": "alpha", "source": {"source": "git-subdir", "url": "u", "path": "plugins/alpha", "sha": SHA}},
            {"name": "beta", "source": {"source": "git-subdir", "url": "u", "path": "plugins/beta", "sha": SHA}},
            {"name": "foreign", "source": {"source": "git-subdir", "url": "other", "path": "p", "sha": OTHER_SHA}},
        ],
    }
    catalog.update(extra)
    return catalog


def _entry(name, version="1.0.0", enabled=True, errors=None, marketplace="market"):
    entry = {"id": "%s@%s" % (name, marketplace), "version": version, "enabled": enabled, "scope": "user"}
    if errors is not None:
        entry["errors"] = errors
    return entry


# --- the plugins of a checkout and the catalog built around them ---------------------------------

def test_the_plugins_of_a_checkout_are_read_from_their_manifests(tmp_path):
    for name, manifest in {"alpha": {"name": "alpha", "version": "2.3.4", "dependencies": ["beta", f"gh@{OFFICIAL}"]},
                           "beta": {"name": "beta", "version": "0.1.0"}}.items():
        folder = tmp_path / "plugins" / name / ".claude-plugin"
        folder.mkdir(parents=True)
        (folder / "plugin.json").write_text(json.dumps(manifest))
    (tmp_path / "plugins" / "not-a-plugin").mkdir()
    found = {p["name"]: p for p in mc.checkout_plugins(tmp_path)}
    assert set(found) == {"alpha", "beta"}
    assert found["alpha"]["version"] == "2.3.4"
    assert found["alpha"]["dependencies"] == [("beta", None), ("gh", OFFICIAL)]
    assert found["beta"]["dependencies"] == []


@pytest.mark.parametrize("entry, parsed", [
    ("name", ("name", None)),
    ("name@market", ("name", "market")),
    ({"name": "name", "marketplace": "market", "version": "~1.0"}, ("name", "market")),
    ({"name": "name"}, ("name", None)),
])
def test_every_form_of_dependency_entry_names_its_plugin_and_marketplace(entry, parsed):
    assert mc.parse_dependency(entry) == parsed


def test_the_catalog_around_the_checkout_keeps_every_setting_of_the_live_one_and_only_the_checkouts_plugins():
    live = _live(allowCrossMarketplaceDependenciesOn=[OFFICIAL], someFutureSetting={"x": 1})
    built = mc.local_catalog(live, [_plugin("alpha"), _plugin("beta")])
    assert {k: v for k, v in built.items() if k != "plugins"} == {k: v for k, v in live.items() if k != "plugins"}
    assert built["plugins"] == [{"name": "alpha", "source": "./plugins/alpha"},
                                {"name": "beta", "source": "./plugins/beta"}]


def test_the_live_catalog_is_not_changed_by_building_the_local_one():
    live = _live()
    before = copy.deepcopy(live)
    mc.local_catalog(live, [_plugin("alpha")])
    assert live == before


def test_a_plugin_whose_directory_name_differs_from_its_name_is_sourced_from_its_directory():
    plugin = _plugin("alpha")
    plugin["dir"] = "alpha-dir"
    assert mc.local_catalog(_live(), [plugin])["plugins"][0]["source"] == "./plugins/alpha-dir"


# --- dependencies in another marketplace --------------------------------------------------------

def test_a_dependency_in_another_marketplace_the_catalog_does_not_allow_is_a_gap():
    plugins = [_plugin("alpha", dependencies=["beta", f"gh@{OFFICIAL}"])]
    assert mc.catalog_gaps(_live(), plugins) == [OFFICIAL]


def test_a_dependency_in_an_allowed_marketplace_or_in_the_own_one_is_no_gap():
    plugins = [_plugin("alpha", dependencies=["beta", "beta@market", f"gh@{OFFICIAL}"])]
    assert mc.catalog_gaps(_live(allowCrossMarketplaceDependenciesOn=[OFFICIAL]), plugins) == []


def test_every_marketplace_the_dependencies_need_has_a_known_source_to_add_it_from():
    for plugin in mc.checkout_plugins(ROOT):
        assert ic.unknown_marketplaces(mc.dependency_marketplaces([plugin], "viindoo-plugins")) == []
    assert ic.unknown_marketplaces(["claude-plugins-official", "nowhere"]) == ["nowhere"]


# --- the published pin ---------------------------------------------------------------------------

def test_the_pin_is_reached_only_when_every_plugin_of_the_repository_is_pinned_to_the_commit():
    names = ["alpha", "beta"]
    assert mc.pin_reached(_live(), names, SHA)
    assert not mc.pin_reached(_live(), names, OTHER_SHA)
    stale = _live()
    stale["plugins"][1]["source"]["sha"] = OTHER_SHA
    assert not mc.pin_reached(stale, names, SHA)


def test_a_plugin_that_is_unpinned_or_missing_from_the_catalog_has_not_reached_the_pin():
    unpinned = _live()
    del unpinned["plugins"][0]["source"]["sha"]
    assert not mc.pin_reached(unpinned, ["alpha", "beta"], SHA)
    assert not mc.pin_reached(_live(), ["alpha", "gamma"], SHA)


def _stale():
    catalog = _live()
    for entry in catalog["plugins"]:
        entry["source"]["sha"] = OTHER_SHA
    return catalog


def test_waiting_for_the_pin_refreshes_the_marketplace_and_looks_again_until_the_catalog_shows_it():
    fresh = _live()
    reads, naps, refreshes = iter([_stale(), _stale(), fresh]), [], []
    got = ic.wait_for_pin(["alpha", "beta"], SHA, 100, read=lambda: next(reads), refresh=lambda: refreshes.append(1),
                          sleep=naps.append, clock=lambda: 0)
    assert got is fresh and len(naps) == 2 and len(refreshes) == 2


def test_waiting_for_the_pin_does_not_wait_or_refresh_when_it_is_already_there():
    naps, refreshes = [], []
    got = ic.wait_for_pin(["alpha"], SHA, 100, read=_live, refresh=lambda: refreshes.append(1), sleep=naps.append,
                          clock=lambda: 0)
    assert mc.pin_reached(got, ["alpha"], SHA) and naps == [] and refreshes == []


def test_waiting_for_the_pin_gives_up_at_the_deadline_with_the_catalog_it_last_read():
    stale = _stale()
    ticks = iter(range(0, 1000, 10))

    def nap(seconds):
        naps.append(seconds)
        assert len(naps) < 20, "still waiting long past the deadline"

    naps = []
    got = ic.wait_for_pin(["alpha"], SHA, 25, read=lambda: stale, refresh=lambda: None, sleep=nap,
                          clock=lambda: next(ticks))
    assert got is stale and len(naps) == 2


def test_the_marketplace_added_from_the_repository_is_found_by_its_source_not_by_its_name():
    listing = [{"name": "official", "repo": "anthropics/claude-plugins-official", "installLocation": "/a"},
               {"name": "whatever-it-is-called", "repo": mc.LIVE_REPOSITORY, "installLocation": "/b"}]
    assert ic.find_marketplace(listing, mc.LIVE_REPOSITORY) == ("whatever-it-is-called", "/b")
    assert ic.find_marketplace(listing[:1], mc.LIVE_REPOSITORY) is None
    assert ic.find_marketplace([{"name": "x", "repo": mc.LIVE_REPOSITORY}], mc.LIVE_REPOSITORY) is None


# --- what counts as a pass -----------------------------------------------------------------------

EXPECTED = {"alpha": "1.0.0", "beta": "2.0.0"}


def _kinds(listing):
    return sorted((kind, plugin_id) for kind, plugin_id, _ in ic.evaluate(listing, EXPECTED, "market"))


def test_plugins_installed_enabled_at_their_version_without_errors_pass():
    assert _kinds([_entry("alpha", errors=[]), _entry("beta", "2.0.0")]) == []


def test_a_plugin_missing_from_the_list_fails():
    assert _kinds([_entry("alpha")]) == [("not-installed", "beta@market")]


def test_a_plugin_that_is_listed_but_disabled_fails():
    assert _kinds([_entry("alpha", enabled=False), _entry("beta", "2.0.0")]) == [("disabled", "alpha@market")]


def test_a_plugin_at_another_version_than_its_manifest_states_fails():
    assert _kinds([_entry("alpha"), _entry("beta", "1.9.9")]) == [("version", "beta@market")]


def test_a_plugin_that_is_listed_with_load_errors_fails_once_per_error():
    listing = [_entry("alpha", errors=["dependency missing", "another"]), _entry("beta", "2.0.0")]
    assert _kinds(listing) == [("load-error", "alpha@market")] * 2


def test_the_same_plugin_name_from_another_marketplace_does_not_stand_in_for_it():
    assert _kinds([_entry("alpha", marketplace="elsewhere"), _entry("beta", "2.0.0")]) == [("not-installed", "alpha@market")]


def test_plugins_that_are_not_of_this_repository_do_not_decide_the_result():
    extra = [_entry("github", "9.9.9", errors=["broken"], marketplace=OFFICIAL), {"id": "x@builtin", "enabled": False}]
    assert _kinds([_entry("alpha"), _entry("beta", "2.0.0"), *extra]) == []


# --- isolation of the child process --------------------------------------------------------------

def test_the_child_environment_keeps_every_configuration_and_cache_location_inside_the_work_directory(tmp_path):
    env = ic.isolated_env({"PATH": "/bin", "HOME": "/elsewhere", "CLAUDE_CONFIG_DIR": "/elsewhere/c",
                           "XDG_CONFIG_HOME": "/elsewhere/x"}, tmp_path)
    for key in ("HOME", "CLAUDE_CONFIG_DIR", "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME"):
        assert Path(env[key]).is_relative_to(tmp_path), key
    assert env["PATH"] == "/bin"


def test_the_child_environment_drops_the_variables_that_tie_it_to_the_callers_claude_session(tmp_path):
    env = ic.isolated_env({"PATH": "/bin", "CLAUDE_CODE_ENTRYPOINT": "cli", "CLAUDECODE": "1",
                           "ANTHROPIC_API_KEY": "k", "ANTHROPIC_BASE_URL": "u"}, tmp_path)
    assert not [k for k in env if k.startswith(("CLAUDE_CODE", "CLAUDECODE", "ANTHROPIC"))]


# --- the whole run, with a stub standing in for Claude Code --------------------------------------

STUB = textwrap.dedent('''\
    #!{python}
    import json, os, sys
    args = sys.argv[1:]
    config = os.environ["CLAUDE_CONFIG_DIR"]
    with open(os.environ["STUB_LOG"], "a") as log:
        log.write(json.dumps({{"args": args, "config": config, "home": os.environ["HOME"],
                              "cwd": os.getcwd(), "leaked": os.environ.get("CLAUDE_CODE_ENTRYPOINT")}}) + "\\n")
    mode = os.environ.get("STUB_MODE", "ok")

    # STUB_FLAKY names a command: the first STUB_FLAKY_TIMES runs of each command line containing it fail.
    line = " ".join(args)
    if os.environ.get("STUB_FLAKY", "\\0") in line:
        with open(os.path.join(config, "flaky"), "a+") as seen:
            seen.seek(0)
            before = seen.read().splitlines().count(line)
            seen.write(line + "\\n")
        if before < int(os.environ.get("STUB_FLAKY_TIMES", "1")):
            print("503 try again"); sys.exit(1)

    def put(source):
        target = os.path.join(config, "marketplace", ".claude-plugin")
        os.makedirs(target, exist_ok=True)
        with open(source) as f, open(os.path.join(target, "marketplace.json"), "w") as out:
            out.write(f.read())

    if args[:2] == ["plugin", "list"]:
        errors = ["Dependency x is not installed"] if mode == "load-error" else []
        print(json.dumps([{{"id": n + "@market", "version": v, "enabled": True, "errors": errors}}
                          for n, v in json.loads(os.environ["STUB_PLUGINS"]).items()]))
    elif args[:3] == ["plugin", "marketplace", "add"] and args[3] == "Viindoo/claude-plugins":
        put(os.environ["STUB_PUBLISHED"])
    elif args[:3] == ["plugin", "marketplace", "update"]:
        counter = os.path.join(config, "updates")
        n = int(open(counter).read()) + 1 if os.path.exists(counter) else 1
        open(counter, "w").write(str(n))
        if n >= int(os.environ.get("STUB_UPDATES_TO_PIN", "1")):
            put(os.environ["STUB_PUBLISHED_LATER"])
    elif args[:3] == ["plugin", "marketplace", "list"]:
        print(json.dumps([{{"name": "market", "source": "github", "repo": "Viindoo/claude-plugins",
                           "installLocation": os.path.join(config, "marketplace")}}]))
    elif args[:2] == ["plugin", "install"] and mode == "install-fails":
        print("refused"); sys.exit(1)
    elif args[:2] == ["plugin", "validate"] and mode == "invalid":
        print("invalid"); sys.exit(1)
    elif args[:3] == ["plugin", "marketplace", "add"] and mode == "no-marketplace":
        print("nope"); sys.exit(1)
''')


@pytest.fixture
def stub(tmp_path, monkeypatch, naps):
    path = tmp_path / "bin" / "claude-stub"
    path.parent.mkdir()
    path.write_text(STUB.format(python=sys.executable))
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    log = tmp_path / "log.jsonl"
    plugins = {p["name"]: p["version"] for p in mc.checkout_plugins(ROOT)}
    monkeypatch.setenv("STUB_LOG", str(log))
    monkeypatch.setenv("STUB_PLUGINS", json.dumps(plugins))
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "persons-own-config"))
    monkeypatch.setenv("CLAUDE_CODE_ENTRYPOINT", "cli")
    catalog = tmp_path / "catalog.json"
    catalog.write_text(json.dumps(_live(name="market", allowCrossMarketplaceDependenciesOn=[OFFICIAL])))
    names = list(plugins)
    for label, sha in (("published", OTHER_SHA), ("published_later", SHA)):
        published = _live(allowCrossMarketplaceDependenciesOn=[OFFICIAL])
        published["plugins"] = [{"name": n, "source": {"source": "git-subdir", "sha": sha}} for n in names]
        (tmp_path / (label + ".json")).write_text(json.dumps(published))
        monkeypatch.setenv("STUB_" + label.upper(), str(tmp_path / (label + ".json")))
    monkeypatch.setattr(ic, "POLL_SECONDS", 0.01)

    def calls():
        return [json.loads(line) for line in log.read_text().splitlines()]

    return {"path": str(path), "catalog": str(catalog), "calls": calls}


def _published(stub, *extra):
    return ic.main(["--claude", stub["path"], "--source", "published", *extra])


def _run(stub, *extra):
    return ic.main(["--claude", stub["path"], "--catalog", stub["catalog"], *extra])


def test_every_plugin_of_the_repository_installed_and_loading_passes(stub):
    assert _run(stub) == PASS
    installed = {c["args"][2].split("@")[0] for c in stub["calls"]() if c["args"][:2] == ["plugin", "install"]}
    assert installed == {p["name"] for p in mc.checkout_plugins(ROOT)}


def test_a_plugin_listed_with_a_load_error_fails_the_run_though_every_install_exited_zero(stub, monkeypatch):
    monkeypatch.setenv("STUB_MODE", "load-error")
    assert _run(stub) == FAILED


def test_a_plugin_directory_that_claude_code_does_not_validate_fails_the_run(stub, monkeypatch):
    monkeypatch.setenv("STUB_MODE", "invalid")
    assert _run(stub) == FAILED


def test_a_published_marketplace_whose_pin_shows_up_after_a_refresh_is_installed_and_judged(stub, monkeypatch):
    monkeypatch.setenv("STUB_UPDATES_TO_PIN", "3")
    assert _published(stub, "--expect-pin", SHA, "--wait", "30") == PASS
    calls = stub["calls"]()
    updates = [i for i, c in enumerate(calls) if c["args"][:3] == ["plugin", "marketplace", "update"]]
    installs = [i for i, c in enumerate(calls) if c["args"][:2] == ["plugin", "install"]]
    assert len(updates) == 3 and max(updates) < min(installs)


def test_a_pin_that_never_shows_up_in_the_marketplace_claude_code_fetched_is_its_own_result_and_installs_nothing(stub, monkeypatch):
    monkeypatch.setenv("STUB_UPDATES_TO_PIN", "100000")
    assert _published(stub, "--expect-pin", SHA, "--wait", "1") == NOT_PUBLISHED
    assert not [c for c in stub["calls"]() if c["args"][:2] == ["plugin", "install"]]
    assert NOT_PUBLISHED not in (PASS, FAILED, CANNOT_RUN)


def test_a_published_pin_that_shows_up_but_whose_plugins_do_not_load_is_a_failed_check_not_an_unpublished_pin(stub, monkeypatch):
    monkeypatch.setenv("STUB_MODE", "load-error")
    assert _published(stub, "--expect-pin", OTHER_SHA, "--wait", "1") == FAILED


def test_the_published_marketplace_is_judged_on_the_catalog_claude_code_fetched_never_on_a_downloaded_copy(stub, monkeypatch):
    def forbidden(*a, **k):
        raise AssertionError("the live catalog was read from the network")
    monkeypatch.setattr(mc, "read_live_catalog", forbidden)
    assert _published(stub, "--expect-pin", OTHER_SHA, "--wait", "1") == PASS


def test_an_install_that_exits_non_zero_fails_the_run_though_the_list_shows_every_plugin(stub, monkeypatch):
    monkeypatch.setenv("STUB_MODE", "install-fails")
    assert _run(stub) == FAILED


def test_a_marketplace_that_cannot_be_added_fails_the_run(stub, monkeypatch):
    monkeypatch.setenv("STUB_MODE", "no-marketplace")
    assert _run(stub) == FAILED


def test_the_run_never_hands_the_callers_configuration_to_claude_code_and_removes_its_own(stub, tmp_path):
    assert _run(stub) == PASS
    calls = stub["calls"]()
    own = {c["config"] for c in calls}
    assert len(own) == 1 and str(tmp_path / "persons-own-config") not in own
    config = Path(own.pop())
    assert config.parent.name.startswith("install-check-") and not config.parent.exists()
    assert all(c["leaked"] is None and Path(c["home"]).resolve().parent == config.resolve().parent
               and Path(c["cwd"]).resolve().parent == config.resolve().parent for c in calls)


def test_the_work_directory_is_removed_when_the_check_fails(stub, monkeypatch):
    monkeypatch.setenv("STUB_MODE", "load-error")
    assert _run(stub) == FAILED
    assert not Path(stub["calls"]()[0]["config"]).parent.exists()


def test_the_plugins_are_copied_from_the_working_tree_under_the_marketplace_the_catalog_names(stub):
    assert _run(stub) == PASS
    added = [c["args"][3] for c in stub["calls"]() if c["args"][:3] == ["plugin", "marketplace", "add"]]
    assert added[0] == mc.KNOWN_MARKETPLACES[OFFICIAL]
    assert Path(added[-1]).name == "marketplace"
    validated = [Path(c["args"][2]) for c in stub["calls"]() if c["args"][:2] == ["plugin", "validate"]]
    assert {p.name for p in validated} == {p["dir"] for p in mc.checkout_plugins(ROOT)}
    assert all(p.parent.name == "plugins" and p.parent.parent.name == "marketplace" for p in validated)


def test_a_missing_claude_code_or_an_unreadable_catalog_means_the_check_could_not_run(stub, tmp_path):
    assert ic.main(["--claude", str(tmp_path / "absent"), "--catalog", stub["catalog"]]) == CANNOT_RUN
    assert ic.main(["--claude", stub["path"], "--catalog", str(tmp_path / "absent.json")]) == CANNOT_RUN
    (tmp_path / "bad.json").write_text("{}")
    assert ic.main(["--claude", stub["path"], "--catalog", str(tmp_path / "bad.json")]) == CANNOT_RUN


def test_a_catalog_file_applies_only_to_the_checkout_and_a_pin_only_to_the_published_marketplace(stub):
    for args in (["--source", "published"], ["--source", "checkout", "--expect-pin", SHA]):
        with pytest.raises(SystemExit) as exc:
            ic.main(["--claude", stub["path"], "--catalog", stub["catalog"], *args])
        assert exc.value.code == 2


# --- what a pull request shows of the pin decision ------------------------------------------------

def _compare(status, *files):
    return lambda pinned, head: json.dumps({"status": status, "files": list(files)})


MERGED_AS = "c" * 40


def _pull(**fields):
    pull = {"merged": False, "mergeable": True, "merge_commit_sha": MERGED_AS}
    pull.update(fields)
    return pull


def test_the_preview_says_pin_when_the_pull_request_as_merged_is_ahead_of_the_pin_with_plugin_content_changed():
    pin, line = preview_mod.preview(SHA, _pull(), _compare("ahead", "plugins/git-toolkit/x.md"))
    assert pin is True and line


def test_the_preview_says_leave_when_the_decision_script_does():
    for status, files in (("ahead", ["README.md"]), ("identical", []), ("behind", ["plugins/git-toolkit/x.md"]),
                          ("diverged", ["plugins/git-toolkit/x.md"])):
        pin, line = preview_mod.preview(SHA, _pull(), _compare(status, *files))
        assert pin is False and line, status


def test_the_preview_compares_the_pinned_commit_with_the_pull_request_as_merged_not_with_its_branch_head():
    seen = []
    pull = _pull(head={"sha": "d" * 40})
    preview_mod.preview(SHA, pull, lambda p, h: seen.append((p, h)) or json.dumps({"status": "identical", "files": []}))
    assert seen == [(SHA, MERGED_AS)]


def test_a_merged_pull_request_is_compared_through_its_merge_commit():
    assert preview_mod.merged_commit(_pull(merged=True, mergeable=None))[0] == MERGED_AS


def test_a_pull_request_that_conflicts_with_its_base_has_nothing_to_compare_and_is_no_failure():
    seen = []
    pin, line = preview_mod.preview(SHA, _pull(mergeable=False), lambda p, h: seen.append(1))
    assert pin is None and line and seen == []


def test_a_pull_request_whose_merge_github_has_not_computed_has_nothing_to_compare_and_is_no_failure():
    for pull in (_pull(mergeable=None), _pull(merge_commit_sha=None)):
        assert preview_mod.preview(SHA, pull, _compare("ahead", "plugins/git-toolkit/x.md"))[0] is None


def test_the_pull_request_is_asked_again_while_github_computes_its_merge_and_not_after_it_has():
    answers = iter([_pull(mergeable=None), _pull(mergeable=None), _pull()])
    naps = []
    got = preview_mod.read_pull(7, lambda n: json.dumps(next(answers)), sleep=naps.append)
    assert got["mergeable"] is True and len(naps) == 2
    naps.clear()
    preview_mod.read_pull(7, lambda n: json.dumps(_pull(mergeable=False)), sleep=naps.append)
    preview_mod.read_pull(7, lambda n: json.dumps(_pull(merged=True, mergeable=None)), sleep=naps.append)
    assert naps == []


def test_a_pull_request_that_github_never_settles_is_asked_a_bounded_number_of_times():
    asked = []
    got = preview_mod.read_pull(7, lambda n: asked.append(n) or json.dumps(_pull(mergeable=None)), sleep=lambda s: None)
    assert got["mergeable"] is None and len(asked) == preview_mod.MERGE_TRIES


@pytest.mark.parametrize("text", ["", "not json", "{}", '{"status": "ahead", "files": 3}'])
def test_a_comparison_that_cannot_be_read_is_an_error_not_a_decision(text):
    with pytest.raises(ValueError):
        preview_mod.preview(SHA, _pull(), lambda p, h: text)


def test_something_that_is_not_a_pull_request_is_an_error_not_a_decision():
    for pull in ({}, [], {"merged": False}):
        with pytest.raises(ValueError):
            preview_mod.preview(SHA, pull, _compare("ahead", "plugins/git-toolkit/x.md"))


def test_a_comparison_that_cannot_be_fetched_is_an_error():
    def fail(pinned, head):
        raise ValueError("the compare call failed")
    with pytest.raises(ValueError):
        preview_mod.preview(SHA, _pull(), fail)


def test_a_marketplace_that_pins_nothing_is_an_error_not_a_decision():
    with pytest.raises(ValueError):
        preview_mod.preview(None, _pull(), _compare("ahead", "plugins/git-toolkit/x.md"))


def test_the_preview_is_a_command_that_exits_2_when_it_is_given_no_pull_request():
    assert subprocess.run([sys.executable, str(SCRIPTS / "ci_pin_preview.py")], capture_output=True).returncode == 2


# --- a catalog host that does not answer at once -----------------------------------------------------

CATALOG = _live(allowCrossMarketplaceDependenciesOn=[OFFICIAL])
MOMENTARY = [408, 429, 500, 502, 503, 504, "drop", "reset", "cut-short", "cut-short-chunked"]


class _Host(http.server.ThreadingHTTPServer):
    """A catalog host on a port of its own. It gives the next of `answers` to each request, and the
    last one to every request after that; `seen` counts the requests."""

    def __init__(self, answers, listening=True):
        super().__init__(("127.0.0.1", 0), _Answer, bind_and_activate=False)
        self.answers, self.seen, self.hang_up = list(answers), 0, threading.Event()
        self.server_bind()
        self.url = "http://127.0.0.1:%d/marketplace.json" % self.server_port
        self.thread = None
        if listening:
            self.listen()

    def listen(self):
        if not self.thread:
            self.server_activate()
            self.thread = threading.Thread(target=self.serve_forever, args=(0.01,), daemon=True)
            self.thread.start()

    def stop(self):
        self.hang_up.set()
        if self.thread:
            self.shutdown()
        self.server_close()


class _Answer(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        host = self.server
        answer = host.answers[min(host.seen, len(host.answers) - 1)]
        host.seen += 1
        body = json.dumps(CATALOG).encode()
        if isinstance(answer, int):
            self.send_error(answer)
        elif answer == "drop":
            self.close_connection = True
        elif answer == "reset":
            self.connection.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
            self.rfile.close()
            self.connection.close()
        elif answer == "silent":
            host.hang_up.wait(30)
        elif answer == "cut-short":
            self._send(body[:20], {"Content-Length": str(len(body))})
        elif answer == "cut-short-chunked":
            self.protocol_version = "HTTP/1.1"
            self._send(b"100\r\n" + body[:20], {"Transfer-Encoding": "chunked", "Connection": "close"})
        elif answer == "not-a-catalog":
            self._send(b"<html>sign in</html>", {})
        else:
            self._send(body, {"Content-Length": str(len(body))})

    def _send(self, body, headers):
        self.send_response(200)
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@pytest.fixture
def naps(monkeypatch):
    """The pauses taken between two tries of the live catalog, none of them really waited."""
    taken = []
    monkeypatch.setattr(mc, "sleep", taken.append)
    return taken


@pytest.fixture
def host(monkeypatch):
    """`host(*answers)` starts a catalog host and makes it the live catalog."""
    started = []

    def start(*answers, **options):
        started.append(_Host(answers, **options))
        monkeypatch.setattr(mc, "LIVE_CATALOG_URL", started[-1].url)
        return started[-1]

    yield start
    for server in started:
        server.stop()


@pytest.mark.parametrize("answer", MOMENTARY)
def test_a_catalog_host_that_fails_a_request_for_a_moment_is_asked_again(host, naps, capsys, answer):
    server = host(answer, answer, "ok")
    assert mc.read_live_catalog() == CATALOG
    assert server.seen == 3 and len(naps) == 2
    assert len(capsys.readouterr().err.strip().splitlines()) == 2


def test_a_catalog_host_that_does_not_answer_in_time_is_asked_again(host, naps):
    server = host("silent", "ok")
    assert mc.read_live_catalog(timeout=1) == CATALOG
    assert server.seen == 2


def test_a_catalog_host_that_refuses_the_connection_is_asked_again(host, monkeypatch):
    server = host("ok", listening=False)
    monkeypatch.setattr(mc, "sleep", lambda seconds: server.listen())
    assert mc.read_live_catalog() == CATALOG
    assert server.seen == 1


@pytest.mark.parametrize("answer", MOMENTARY)
def test_a_catalog_host_that_keeps_failing_is_asked_a_bounded_number_of_times(host, naps, answer):
    server = host(answer)
    with pytest.raises(OSError):
        mc.read_live_catalog()
    assert server.seen == len(naps) + 1 and 1 < server.seen <= 5
    assert sum(naps) <= 30


@pytest.mark.parametrize("answer, error", [(401, OSError), (403, OSError), (404, OSError), ("not-a-catalog", ValueError)])
def test_an_answer_that_asking_again_cannot_change_is_asked_for_once(host, naps, answer, error):
    server = host(answer, "ok")
    with pytest.raises(error):
        mc.read_live_catalog()
    assert server.seen == 1 and naps == []


def test_the_check_passes_when_the_catalog_host_refuses_first_and_then_answers(stub, host, naps):
    server = host(503, "ok")
    assert ic.main(["--claude", stub["path"]]) == PASS
    assert server.seen == 2


@pytest.mark.parametrize("answer", [503, "drop", "cut-short", 404, "not-a-catalog"])
def test_the_check_could_not_run_when_the_catalog_host_never_gives_the_catalog(stub, host, naps, capsys, answer):
    host(answer)
    assert ic.main(["--claude", stub["path"]]) == CANNOT_RUN
    assert capsys.readouterr().err.strip()


def test_the_pin_preview_compares_when_the_catalog_host_refuses_first_and_then_answers(host, naps, monkeypatch):
    server = host(503, "ok")
    monkeypatch.setattr(mc, "PIN_PLUGIN", "alpha")
    answers = {True: json.dumps(_pull()), False: json.dumps({"status": "identical", "files": []})}
    monkeypatch.setattr(preview_mod, "gh_api", lambda path, *args: answers["/pulls/" in path])
    assert preview_mod.main(["ci_pin_preview", "7"]) == 0
    assert server.seen == 2


@pytest.mark.parametrize("answer", [503, "cut-short"])
def test_the_pin_preview_cannot_compare_when_the_catalog_host_keeps_failing(host, naps, capsys, answer):
    host(answer)
    assert preview_mod.main(["ci_pin_preview", "7"]) == 2
    assert capsys.readouterr().err.strip()


def test_a_name_that_cannot_be_resolved_for_a_moment_is_looked_up_again(host, naps, monkeypatch):
    server = host("ok")
    resolve, lookups = socket.getaddrinfo, []

    def once_unavailable(*args, **kwargs):
        lookups.append(args)
        if len(lookups) == 1:
            raise socket.gaierror(socket.EAI_AGAIN, "try again")
        return resolve(*args, **kwargs)

    monkeypatch.setattr(socket, "getaddrinfo", once_unavailable)
    assert mc.read_live_catalog() == CATALOG
    assert len(lookups) == 2 and server.seen == 1


def test_a_name_that_does_not_exist_is_looked_up_once(host, naps, monkeypatch):
    host("ok")
    lookups = []

    def unknown(*args, **kwargs):
        lookups.append(args)
        raise socket.gaierror(socket.EAI_NONAME, "no such name")

    monkeypatch.setattr(socket, "getaddrinfo", unknown)
    with pytest.raises(OSError):
        mc.read_live_catalog()
    assert len(lookups) == 1 and naps == []


def test_a_catalog_whose_plugin_list_holds_something_that_is_not_an_entry_means_neither_caller_can_run(
        stub, tmp_path, monkeypatch, capsys):
    catalog = tmp_path / "entries.json"
    catalog.write_text(json.dumps({"name": "market", "plugins": ["oops"]}))
    monkeypatch.setattr(mc, "LIVE_CATALOG_URL", catalog.as_uri())
    assert ic.main(["--claude", stub["path"], "--catalog", str(catalog)]) == CANNOT_RUN
    assert preview_mod.main(["ci_pin_preview", "7"]) == CANNOT_RUN
    assert capsys.readouterr().err.strip()


# --- a command of Claude Code that fetches and fails for a moment --------------------------------

def _runs_of(stub, part):
    """How often each command line containing `part` was run."""
    lines = [" ".join(c["args"]) for c in stub["calls"]()]
    return {line: lines.count(line) for line in lines if part in line}


@pytest.mark.parametrize("command", ["plugin marketplace add", "plugin install"])
@pytest.mark.parametrize("run", [_run, lambda stub: _published(stub)], ids=["checkout", "published"])
def test_a_fetch_that_fails_once_is_run_again_and_does_not_decide_the_check(
        stub, naps, monkeypatch, capsys, run, command):
    monkeypatch.setenv("STUB_FLAKY", command)
    assert run(stub) == PASS
    runs = _runs_of(stub, command)
    assert runs and set(runs.values()) == {2}
    assert len(naps) == len(runs) == len(capsys.readouterr().err.strip().splitlines())


@pytest.mark.parametrize("command", ["plugin marketplace add anthropics", "plugin install"])
def test_a_fetch_that_keeps_failing_fails_the_check_after_a_bounded_number_of_runs(stub, naps, monkeypatch, command):
    monkeypatch.setenv("STUB_FLAKY", command)
    monkeypatch.setenv("STUB_FLAKY_TIMES", "100")
    assert _run(stub) == FAILED
    runs = _runs_of(stub, command)
    assert runs and set(runs.values()) == {len(mc.RETRY_PAUSES) + 1}
    assert len(mc.RETRY_PAUSES) <= 4 and sum(naps) <= 30 * len(runs)


def test_a_fetch_that_hangs_until_its_time_limit_is_not_run_again(naps, monkeypatch):
    runs = []

    def hang(command, **options):
        runs.append(command)
        raise subprocess.TimeoutExpired(command, options["timeout"])

    monkeypatch.setattr(ic.subprocess, "run", hang)
    assert ic.Runner("claude", {}, ".").fetch("plugin", "install", "x@y")[0] != 0
    assert len(runs) == 1 and naps == []


@pytest.mark.parametrize("command, run", [
    ("--version", _run),
    ("plugin validate", _run),
    ("plugin list", _run),
    ("plugin marketplace list", _published),
])
def test_a_command_that_only_reads_local_state_is_run_once(stub, naps, monkeypatch, command, run):
    monkeypatch.setenv("STUB_FLAKY", command)
    monkeypatch.setenv("STUB_FLAKY_TIMES", "100")
    run(stub)
    runs = _runs_of(stub, command)
    assert runs and set(runs.values()) == {1} and naps == []


# --- a GitHub call of the pin preview that fails for a moment -------------------------------------

def _gh(*answers):
    """A stand-in for `gh`: each call takes the next answer, the last one from then on. An answer is
    (exit code, HTTP status or None when nothing answered, body) or "silent"."""
    calls = []

    def run(command, **options):
        answer = answers[min(len(calls), len(answers) - 1)]
        calls.append(command)
        if answer == "silent":
            raise subprocess.TimeoutExpired(command, options["timeout"])
        code, status, body = answer
        out = "" if status is None else "HTTP/2.0 %d X\nContent-Type: application/json\n\n%s" % (status, body)
        return subprocess.CompletedProcess(command, code, out, "gh: refused")

    run.calls = calls
    return run


OK = (0, 200, '{"status": "identical", "files": []}\n')


@pytest.mark.parametrize("answer", [(1, 408, "{}"), (1, 429, "{}"), (1, 500, "{}"), (1, 502, "{}"), (1, 503, "{}"),
                                    (1, 504, "{}"), (1, None, ""), (1, 200, '{"stat'), "silent"])
def test_a_github_call_that_fails_for_a_moment_is_asked_again(naps, capsys, answer):
    run = _gh(answer, OK)
    assert json.loads(preview_mod.gh_api("repos/o/r/pulls/7", run=run)) == json.loads(OK[2])
    assert len(run.calls) == 2 and len(naps) == 1
    assert len(capsys.readouterr().err.strip().splitlines()) == 1


@pytest.mark.parametrize("answer", [(1, 401, "{}"), (1, 403, "{}"), (1, 404, "{}"), (1, 422, "{}"), (4, None, "")])
def test_a_github_call_that_is_refused_for_good_is_asked_once(naps, answer):
    run = _gh(answer, OK)
    with pytest.raises(ValueError):
        preview_mod.gh_api("repos/o/r/pulls/7", run=run)
    assert len(run.calls) == 1 and naps == []


@pytest.mark.parametrize("answer", [(1, 503, "{}"), "silent"])
def test_a_github_call_that_keeps_failing_is_asked_a_bounded_number_of_times(naps, answer):
    run = _gh(answer)
    with pytest.raises((ValueError, subprocess.SubprocessError)):
        preview_mod.gh_api("repos/o/r/pulls/7", run=run)
    assert 1 < len(run.calls) == len(mc.RETRY_PAUSES) + 1 <= 5


def test_every_page_of_a_github_answer_is_read_without_its_response_headers(naps):
    pages = '{"status": "ahead", "files": ["a"]}\nHTTP/2.0 200 X\nLink: l\n\n{"status": "ahead", "files": ["b"]}\n'
    got = preview_mod.gh_api("repos/o/r/compare/a...b", "--paginate", run=_gh((0, 200, pages)))
    assert preview_mod.ci_pin_decision.read_pages(got) == preview_mod.ci_pin_decision.read_pages(
        '{"status": "ahead", "files": ["a"]}{"status": "ahead", "files": ["b"]}')


# --- the workflow files --------------------------------------------------------------------------

def _workflow(name):
    return yaml.safe_load((ROOT / ".github" / "workflows" / name).read_text())


def _runs(spec):
    return [s.get("run", "") for s in spec["steps"]]


def _triggers(spec):
    return spec.get("on", spec.get(True))


# The suite of each OS: the workflow that holds it, its job and the prefix of its runner images.
SUITES = [("validate.yml", "tests-linux", "ubuntu"), ("tests-macos.yml", "tests-macos", "macos")]


def test_the_check_runs_on_every_pull_request_and_every_push_to_master():
    for workflow, job, _ in SUITES:
        spec = _workflow(workflow)
        assert _triggers(spec)["pull_request"]["branches"] == ["master"]
        assert _triggers(spec)["push"]["branches"] == ["master"]
        assert "if" not in spec["jobs"][job]


def test_the_install_check_is_a_step_of_the_serial_test_job_of_both_oses_and_runs_after_a_test_failure():
    for workflow, name, prefix in SUITES:
        spec = _workflow(workflow)["jobs"][name]
        steps = [s for s in spec["steps"] if "install-check" in s.get("run", "")]
        assert len(steps) == 1
        assert "matrix.test_part == 'serial'" in steps[0]["if"] and "!cancelled()" in steps[0]["if"]
        serial = {e["os"] for e in spec["strategy"]["matrix"]["include"] if e["test_part"] == "serial"}
        assert serial and all(os_.startswith(prefix) for os_ in serial)
        assert any("claude-code" in r for r in _runs(spec))


def test_the_install_check_asks_for_no_runner_of_its_own_so_no_macos_runner_is_added():
    on_macos, installing = set(), set()
    for workflow, _, _ in SUITES:
        jobs = _workflow(workflow)["jobs"]
        assert "e2e-install" not in jobs
        for name, spec in jobs.items():
            runners = [e["os"] for e in spec.get("strategy", {}).get("matrix", {}).get("include", [])] + \
                      spec.get("strategy", {}).get("matrix", {}).get("os", []) + [spec["runs-on"]]
            if any("macos" in str(r) for r in runners):
                on_macos.add((workflow, name))
            if any("install-check" in r or "install_check" in r for r in _runs(spec)):
                installing.add((workflow, name))
    assert on_macos == {("validate.yml", "browser-deps"), ("tests-macos.yml", "tests-macos")}
    assert installing == {(workflow, job) for workflow, job, _ in SUITES}
    assert not (ROOT / "tests" / "test_install_e2e.sh").exists()


def test_a_pull_request_shows_the_pin_decision_without_a_secret_and_publishes_nothing():
    spec = _workflow("validate.yml")["jobs"]["pin-preview"]
    assert spec["if"] == "github.event_name == 'pull_request'"
    runs = [r for r in _runs(spec) if "ci_pin_preview.py" in r]
    assert runs and "pull_request.number" in json.dumps(spec) and "head.sha" not in json.dumps(spec)
    assert "secrets." not in json.dumps(spec)
    assert "contents" not in (spec.get("permissions") or {}) or spec["permissions"]["contents"] == "read"
    assert _workflow("validate.yml")["permissions"] == {"contents": "read"}


def test_the_pin_workflow_checks_the_published_plugins_after_it_publishes_and_only_then():
    spec = _workflow("pin-sha.yml")["jobs"]["pin-sha"]
    names = [s.get("name", "") for s in spec["steps"]]
    published = next(i for i, s in enumerate(spec["steps"]) if "install_check.py --source published" in s.get("run", ""))
    assert names.index("Create PR and auto-merge (retry on transient 5xx)") < published < names.index("Notify on failure")
    step = spec["steps"][published]
    assert "steps.check.outputs.skip == 'false'" in step["if"] and "blocked == 'false'" in step["if"]
    assert "--expect-pin" in step["run"] and "claude-code" in step["run"]
    assert spec["steps"][-1]["if"] == "failure()"
    wait = int(step["run"].split("--wait")[1].split()[0])
    assert spec["timeout-minutes"] * 60 > wait + 600
