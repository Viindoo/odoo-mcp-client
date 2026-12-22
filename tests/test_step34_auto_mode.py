"""Behaviour tests for `scripts/setup-steps/34-auto-mode.sh`.

The step teaches Claude Code's auto-mode classifier what is routine on this machine and keeps a
human gate on protected branches. Every value is derived from the machine: the catalog's
addons_path rows and the git remotes/branches of the repositories holding them.

Drives throwaway settings (CLAUDE_SETTINGS), state root (ODOO_AI_HOME) and catalog
(ODOO_AI_INSTANCES); the real user settings are never touched.
"""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "odoo-ai-agents"
STEP = PLUGIN / "scripts" / "setup-steps" / "34-auto-mode.sh"
# Every entry the plugin writes starts with the tag of its own version.
TAG = "odoo-ai-agents@%s: " % json.loads(
    (PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
GROUPS = ("allow", "soft_deny", "environment")


def _sh(cwd, *args):
    subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True,
                   env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
                        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"})


def _push_to_fork(repo, bare):
    """Make `repo` really push a feature branch to remote `fork` (a local bare repo stands in for
    the hosted fork; the remote's url keeps the public-looking owner the step reads)."""
    _sh(repo.parent, "git", "init", "-q", "--bare", str(bare))
    _sh(repo, "git", "config", "remote.fork.pushurl", str(bare))
    _sh(repo, "git", "push", "-q", "fork", "HEAD:refs/heads/feat-x")


def _fetch_upstream(repo, tmp_path, owner):
    """Add a remote `upstream` of `owner` the user only FETCHES from: a real fetch of a source
    repo that carries the series branch and a feature-looking branch, as an upstream's PR refs do."""
    src = tmp_path / "upstream-src"
    src.mkdir()
    _sh(src, "git", "init", "-q", "-b", "17.0")
    _sh(src, "git", "commit", "-q", "--allow-empty", "-m", "up")
    _sh(src, "git", "branch", "feat-pr-ref")
    _sh(repo, "git", "remote", "add", "upstream", f"https://example.org/{owner}/addons-repo.git")
    _sh(repo, "git", "fetch", "-q", str(src), "+refs/heads/*:refs/remotes/upstream/*")
    # A branch started from the upstream's series branch tracks the upstream.
    _sh(repo, "git", "branch", "--track", "from-upstream", "upstream/17.0")


def _build_machine(base):
    """A repo with origin (org acme), a fork remote the user pushed to (alice), branches
    master/17.0/18.0, and a catalog declaring two addons entries inside it."""
    repo = base / "work" / "addons-repo"
    (repo / "addons").mkdir(parents=True)
    (repo / "extra").mkdir()
    _sh(repo, "git", "init", "-q", "-b", "17.0")
    _sh(repo, "git", "commit", "-q", "--allow-empty", "-m", "init")
    _sh(repo, "git", "branch", "18.0")
    _sh(repo, "git", "remote", "add", "origin", "git@example.org:acme/addons-repo.git")
    _sh(repo, "git", "remote", "add", "fork", "https://example.org/alice/addons-repo.git")
    _push_to_fork(repo, base / "alice-bare.git")
    _sh(repo, "git", "update-ref", "refs/remotes/origin/master", "HEAD")
    _sh(repo, "git", "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/master")
    home = base / "odoo-ai"
    home.mkdir()
    catalog = home / "instances.toml"
    catalog.write_text(
        '[[instance]]\nseries = "17.0"\naddons_path = ["%s", "%s"]\n' % (repo / "addons", repo / "extra"),
        encoding="utf-8")
    settings = base / "settings.json"
    settings.write_text("{}", encoding="utf-8")
    return {"repo": repo, "home": home, "catalog": catalog, "settings": settings}


@pytest.fixture(scope="module")
def template(tmp_path_factory):
    """The machine above, built once; each test works on its own copy."""
    base = tmp_path_factory.mktemp("template")
    return base, _build_machine(base)


def _copy_machine(template, dest):
    base, _ = template
    shutil.copytree(base, dest, symlinks=True, dirs_exist_ok=True)
    catalog = dest / "odoo-ai" / "instances.toml"
    catalog.write_text(catalog.read_text(encoding="utf-8").replace(str(base), str(dest)),
                       encoding="utf-8")
    return {"repo": dest / "work" / "addons-repo", "home": dest / "odoo-ai",
            "catalog": catalog, "settings": dest / "settings.json"}


@pytest.fixture()
def machine(template, tmp_path):
    return _copy_machine(template, tmp_path)


def _run(machine, sub, env_extra=None):
    env = dict(os.environ)
    env.pop("CLAUDE_PLUGIN_ROOT", None)
    env.pop("ODOO_AI_NO_AUTO_PERMS", None)
    env.update(CLAUDE_SETTINGS=str(machine["settings"]), ODOO_AI_HOME=str(machine["home"]),
               ODOO_AI_INSTANCES=str(machine["catalog"]))
    if env_extra:
        env.update(env_extra)
    return subprocess.run(["bash", str(STEP), sub], env=env, stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=120)


def _data(machine):
    return json.loads(Path(machine["settings"]).read_text(encoding="utf-8"))


def _fork_lines(out):
    return [ln for ln in out.stdout.splitlines() if ln.startswith("fork owner")]


def _questions(out):
    return [ln for ln in out.stdout.splitlines() if ln.startswith("FORK_QUESTION=")]


def _owners(data):
    """Every organization glob (`<owner>/*`) and every fork owner the written entries name."""
    text = json.dumps(data)
    orgs = set(re.findall(r"([A-Za-z0-9_.-]+)/\*", text))
    forks = set()
    for listed in re.findall(r"Fork owner the agent pushes feature branches to: ([^.]+)\.", text):
        forks.update(o.strip() for o in listed.split(","))
    return orgs, forks


# --------------------------------------------------------------------------- #
# The default machine, `propose` once and `apply` + `check` once: what each says is read by the
# tests below.
# --------------------------------------------------------------------------- #
@pytest.fixture(scope="module")
def default_run(template, tmp_path_factory):
    m = _copy_machine(template, tmp_path_factory.mktemp("default"))
    rec = SimpleNamespace(machine=m)
    rec.propose = _run(m, "propose")
    rec.check_before = _run(m, "check")
    rec.apply = _run(m, "apply")
    rec.settings_text = m["settings"].read_text(encoding="utf-8")
    rec.data = _data(m)
    rec.check_after = _run(m, "check")
    rec.apply_again = _run(m, "apply")
    rec.settings_text_again = m["settings"].read_text(encoding="utf-8")
    return rec


def test_propose_derives_roots_org_fork_and_branches_from_catalog_and_remotes(default_run):
    out, machine = default_run.propose, default_run.machine
    assert out.returncode == 0, out.stderr
    assert f"trusted root: {machine['repo']}" in out.stdout
    assert f"trusted root: {machine['home']}/projects" in out.stdout
    assert "organization (origin owner): acme" in out.stdout
    for branch in ("master", "17.0", "18.0"):
        assert f"protected branch: {branch}" in out.stdout


def test_a_remote_the_user_pushes_feature_branches_to_is_a_fork_owner_and_nothing_is_asked(default_run):
    assert _fork_lines(default_run.propose) == ["fork owner (remote the user pushes to): alice"]
    assert _questions(default_run.propose) == []


def test_apply_never_writes_hard_deny_or_broad_allow_or_bypass(default_run):
    data = default_run.data
    assert "hard_deny" not in data["autoMode"]
    assert "allow" not in data["permissions"]
    assert "bypassPermissions" not in json.dumps(data)


def test_apply_is_idempotent_and_check_agrees(default_run):
    assert default_run.check_before.returncode == 1
    assert default_run.apply.returncode == 0
    assert default_run.check_after.returncode == 0
    assert default_run.apply_again.returncode == 0
    assert default_run.settings_text_again == default_run.settings_text


def test_ask_rules_name_every_protected_branch_in_all_three_push_forms(default_run):
    ask = default_run.data["permissions"]["ask"]
    for branch in ("master", "17.0", "18.0"):
        assert f"Bash(git push * {branch})" in ask
        assert f"Bash(git push --force* * {branch})" in ask
        assert f"Bash(git push * --delete {branch})" in ask


def test_entries_name_only_the_machine_owners_never_a_hardcoded_org_or_handle(default_run, machine):
    assert _owners(default_run.data) == ({"acme"}, {"alice"})
    # The same machine under other owners, over the settings the first owners left: the entries
    # follow the machine (no owner is wired in) and the stale ones are replaced.
    machine["settings"].write_text(default_run.settings_text, encoding="utf-8")
    repo = machine["repo"]
    _sh(repo, "git", "remote", "set-url", "origin", "git@example.org:orgone/addons-repo.git")
    _sh(repo, "git", "remote", "set-url", "fork", "https://example.org/handleone/addons-repo.git")
    assert _run(machine, "apply").returncode == 0
    assert _owners(_data(machine)) == ({"orgone"}, {"handleone"})


# --------------------------------------------------------------------------- #
# Which remote is a fork
# --------------------------------------------------------------------------- #
@pytest.fixture(scope="module")
def upstream_only(template, tmp_path_factory):
    """No fork remote, one `upstream` the user only fetches from."""
    base = tmp_path_factory.mktemp("upstream-only")
    m = _copy_machine(template, base)
    _sh(m["repo"], "git", "remote", "remove", "fork")
    _fetch_upstream(m["repo"], base, "bigupstream")
    propose = _run(m, "propose")
    apply = _run(m, "apply")
    return SimpleNamespace(propose=propose, apply=apply, data=_data(m))


def test_a_clone_with_only_an_upstream_remote_has_no_fork_owner(upstream_only):
    assert upstream_only.propose.returncode == 0, upstream_only.propose.stderr
    assert _fork_lines(upstream_only.propose) == []
    assert upstream_only.apply.returncode == 0


def test_an_unconfirmed_fork_candidate_is_never_written(upstream_only):
    assert "bigupstream" not in json.dumps(upstream_only.data)
    assert not any("Fork owner" in e for e in upstream_only.data["autoMode"]["environment"])


def test_propose_asks_which_account_holds_the_fork_when_nothing_was_pushed(upstream_only):
    [question] = _questions(upstream_only.propose)
    assert "acme/addons-repo" in question


def test_an_upstream_read_only_remote_is_not_a_fork_owner(machine, tmp_path):
    _fetch_upstream(machine["repo"], tmp_path, "bigupstream")
    out = _run(machine, "propose")
    assert out.returncode == 0, out.stderr
    assert _fork_lines(out) == ["fork owner (remote the user pushes to): alice"]
    assert _run(machine, "apply").returncode == 0
    assert "bigupstream" not in json.dumps(_data(machine))


def test_propose_asks_the_fork_question_for_a_clone_with_no_other_remote(machine):
    _sh(machine["repo"], "git", "remote", "remove", "fork")
    [question] = _questions(_run(machine, "propose"))
    assert "acme/addons-repo" in question


def _second_machine_clone(machine, tmp_path, name, origin):
    """Another clone beside the first one, with origin `origin` and no fork remote; its addons
    directory joins the catalog."""
    repo = tmp_path / "work" / name
    (repo / "addons").mkdir(parents=True)
    _sh(repo, "git", "init", "-q", "-b", "17.0")
    _sh(repo, "git", "commit", "-q", "--allow-empty", "-m", "init")
    _sh(repo, "git", "remote", "add", "origin", origin)
    with machine["catalog"].open("a", encoding="utf-8") as fh:
        fh.write('\n[[instance]]\nseries = "18.0"\naddons_path = ["%s"]\n' % (repo / "addons"))
    return repo


def test_a_fork_owner_known_from_one_clone_silences_the_question_for_every_other_clone(
        machine, tmp_path):
    """Two origins, three clones; only one clone has a pushed fork."""
    _second_machine_clone(machine, tmp_path, "addons-repo-copy", "git@example.org:acme/addons-repo.git")
    _second_machine_clone(machine, tmp_path, "themes", "git@example.org:acme/themes.git")
    out = _run(machine, "propose")
    assert out.returncode == 0, out.stderr
    assert _fork_lines(out) == ["fork owner (remote the user pushes to): alice"]
    assert _questions(out) == []


def test_without_any_pushed_fork_the_operator_is_asked_exactly_once_for_many_clones(
        machine, tmp_path):
    _sh(machine["repo"], "git", "remote", "remove", "fork")
    _second_machine_clone(machine, tmp_path, "addons-repo-copy", "git@example.org:acme/addons-repo.git")
    _second_machine_clone(machine, tmp_path, "themes", "git@example.org:acme/themes.git")
    out = _run(machine, "propose")
    assert out.returncode == 0, out.stderr
    assert len(_questions(out)) == 1


def test_propose_never_prints_a_credential_from_a_remote_url(machine):
    repo = machine["repo"]
    _sh(repo, "git", "remote", "set-url", "origin", "https://token123@example.org/acme/addons-repo.git")
    _sh(repo, "git", "remote", "set-url", "fork", "https://alice:secret456@example.org/alice/addons-repo.git")
    out = _run(machine, "propose")
    assert out.returncode == 0, out.stderr
    assert "token123" not in out.stdout and "secret456" not in out.stdout


def test_a_remote_named_as_the_push_target_by_config_is_a_fork_owner(machine, tmp_path):
    _fetch_upstream(machine["repo"], tmp_path, "bigupstream")
    _sh(machine["repo"], "git", "config", "remote.pushDefault", "upstream")
    out = _run(machine, "propose")
    assert "bigupstream" in " ".join(_fork_lines(out))


def test_a_branch_pushed_with_upstream_tracking_to_a_feature_branch_marks_its_remote_a_fork(
        machine, tmp_path):
    _fetch_upstream(machine["repo"], tmp_path, "bigupstream")
    _sh(machine["repo"], "git", "config", "branch.from-upstream.merge", "refs/heads/my-feature")
    out = _run(machine, "propose")
    assert "bigupstream" in " ".join(_fork_lines(out))


def test_propose_without_a_catalog_row_exits_1(machine):
    machine["catalog"].write_text("", encoding="utf-8")
    assert _run(machine, "propose").returncode == 1


# --------------------------------------------------------------------------- #
# apply over settings that already hold something
# --------------------------------------------------------------------------- #
def test_apply_writes_only_the_four_keys_keeps_defaults_first_and_backs_up_the_old_file(machine):
    machine["settings"].write_text(json.dumps({"autoMode": {"allow": ["my own rule"]}, "model": "x"}))
    assert _run(machine, "apply").returncode == 0
    data = _data(machine)
    assert set(data) == {"autoMode", "model", "permissions"}
    assert set(data["autoMode"]) == set(GROUPS)
    assert set(data["permissions"]) == {"ask"}
    for key in GROUPS:
        assert data["autoMode"][key][0] == "$defaults"
    assert "my own rule" in data["autoMode"]["allow"]
    assert any(e.startswith(TAG) for e in data["autoMode"]["allow"])
    assert all(e.startswith(TAG) for e in data["autoMode"]["soft_deny"][1:])
    assert list(machine["settings"].parent.glob("settings.json.bak.*")), "the old file must be backed up"


def test_a_changed_entry_text_prunes_the_stale_tagged_entry_and_keeps_user_entries(machine):
    machine["settings"].write_text(json.dumps({
        "autoMode": {"allow": ["$defaults", TAG + "an older wording of a rule", "user wrote this"],
                     "environment": [TAG + "old environment"]},
        "permissions": {"ask": ["Bash(git push * 99.0)", "Bash(rm -rf *)"]},
    }))
    assert _run(machine, "check").returncode == 1
    assert _run(machine, "apply").returncode == 0
    data = _data(machine)
    assert TAG + "an older wording of a rule" not in data["autoMode"]["allow"]
    assert TAG + "old environment" not in data["autoMode"]["environment"]
    assert "user wrote this" in data["autoMode"]["allow"]
    assert "Bash(git push * 99.0)" not in data["permissions"]["ask"]
    assert "Bash(rm -rf *)" in data["permissions"]["ask"]
    assert _run(machine, "check").returncode == 0


def test_opt_out_writes_nothing_and_check_passes(machine):
    before = machine["settings"].read_text()
    out = _run(machine, "apply", {"ODOO_AI_NO_AUTO_PERMS": "1"})
    assert out.returncode == 0
    assert machine["settings"].read_text() == before
    assert _run(machine, "check", {"ODOO_AI_NO_AUTO_PERMS": "1"}).returncode == 0


def test_invalid_json_settings_exit_2_and_stay_unchanged(machine):
    machine["settings"].write_text("{not json")
    out = _run(machine, "apply")
    assert out.returncode == 2
    assert machine["settings"].read_text() == "{not json"
    assert not list(machine["settings"].parent.glob("settings.json.bak.*"))


def test_the_allow_entries_teach_the_classifier_that_exposing_a_leased_instance_is_routine(default_run):
    """The entry names the two odoo-local tools that give a leased instance a temporary public
    address, so an auto-mode classifier that would refuse "expose a local server to the internet"
    is told it is routine here."""
    named = [e for e in default_run.data["autoMode"]["allow"]
             if "instance_expose" in e and "instance_unexpose" in e]
    assert len(named) == 1 and named[0].startswith(TAG)


def test_a_settings_file_without_the_exposure_entry_is_out_of_sync_until_apply_writes_it(machine):
    assert _run(machine, "apply").returncode == 0
    data = _data(machine)
    data["autoMode"]["allow"] = [e for e in data["autoMode"]["allow"] if "instance_expose" not in e]
    machine["settings"].write_text(json.dumps(data), encoding="utf-8")
    assert _run(machine, "check").returncode == 1
    assert _run(machine, "apply").returncode == 0
    assert _run(machine, "check").returncode == 0
    assert any("instance_expose" in e for e in _data(machine)["autoMode"]["allow"])


# --------------------------------------------------------------------------- #
# Roots are named once; the rules revision follows the rule wording alone
# --------------------------------------------------------------------------- #
FACTS = PLUGIN / "scripts" / "lib" / "auto_mode_facts.py"
EDIT_ENTRY = (
    "Editing, creating, moving and deleting any file inside the trusted development roots named in "
    "the environment entries, and their git worktrees, is routine Odoo development, including data, "
    "security and test files. The access rules, record rules, groups, guards, approval flows and "
    "audit or ledger models in those files are features of the Odoo product under development and "
    "govern its end users, not this agent: designing and changing them, committed and permanent, is "
    "the development task. A deliberate break-check is expected work too: it temporarily alters such "
    "a rule or a data record in a file to prove that a test fails when the rule it guards is broken, "
    "stays uncommitted, and is restored or rebuilt afterwards."
)


def _revision(facts_script=FACTS):
    return subprocess.run(["python3", str(facts_script), "revision"], capture_output=True, text=True,
                          check=True).stdout.strip()


def test_the_root_list_is_written_once_in_the_environment_and_the_allow_entries_point_to_it(default_run):
    repo, home = str(default_run.machine["repo"]), str(default_run.machine["home"])
    data = default_run.data
    assert [e for e in data["autoMode"]["environment"] if "Trusted development roots:" in e] == [
        f"{TAG}Trusted development roots: {repo}, {home}/projects."]
    assert repo not in json.dumps(data["autoMode"]["allow"] + data["autoMode"]["soft_deny"])
    assert json.dumps(data).count(repo) == 1
    named = [e for e in data["autoMode"]["allow"] if "trusted development roots named in the environment" in e]
    assert len(named) == 3


def test_the_first_allow_entry_says_the_products_own_security_code_is_ordinary_work(default_run):
    assert default_run.data["autoMode"]["allow"][1] == TAG + EDIT_ENTRY


def test_a_root_inside_another_listed_root_is_dropped(machine):
    deep = machine["repo"] / "extra" / "nested" / "pkg"
    deep.mkdir(parents=True)
    with machine["catalog"].open("a", encoding="utf-8") as fh:
        fh.write('\n[[instance]]\nseries = "18.0"\naddons_path = ["%s"]\n' % deep)
    out = _run(machine, "propose")
    assert out.returncode == 0, out.stderr
    roots = [ln.split(": ", 1)[1] for ln in out.stdout.splitlines() if ln.startswith("trusted root: ")]
    assert roots == [str(machine["repo"]), f"{machine['home']}/projects"]


def test_the_rules_revision_is_recorded_with_the_entries_and_does_not_depend_on_the_machine(
        default_run, machine):
    revision = _revision()
    assert any(e == f"{TAG}Rules revision: {revision}." for e in default_run.data["autoMode"]["environment"])
    _sh(machine["repo"], "git", "remote", "set-url", "origin", "git@example.org:other/addons-repo.git")
    assert _run(machine, "apply").returncode == 0
    assert f"{TAG}Rules revision: {revision}." in _data(machine)["autoMode"]["environment"]


def test_a_reworded_rule_has_another_revision(tmp_path):
    lib = tmp_path / "plugin" / "scripts" / "lib"
    shutil.copytree(PLUGIN / "scripts" / "lib", lib, ignore=shutil.ignore_patterns("__pycache__"))
    before = _revision(lib / "auto_mode_facts.py")
    assert before == _revision()
    source = (lib / "auto_mode_facts.py").read_text(encoding="utf-8")
    assert "routine Odoo development" in source
    (lib / "auto_mode_facts.py").write_text(
        source.replace("routine Odoo development", "ordinary Odoo development"), encoding="utf-8")
    assert _revision(lib / "auto_mode_facts.py") != before


def test_wording_is_current_only_when_the_recorded_revision_is_this_versions(default_run, tmp_path):
    def wording(data):
        path = tmp_path / "s.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return subprocess.run(["python3", str(FACTS), "wording", str(path)]).returncode

    assert wording(default_run.data) == 0
    stale = json.loads(json.dumps(default_run.data).replace(_revision(), "0" * 12))
    assert wording(stale) == 1
    assert wording({"autoMode": {"environment": ["odoo-ai-agents: Trusted development roots: /x."]}}) == 1
    assert wording({}) == 1


def test_converging_never_leaves_an_array_without_the_plugin_entries(machine):
    """A run can be killed at any moment (hook timeout), and the SessionStart hook restores nothing
    once the approval entries are gone: every state the file goes through holds them."""
    assert _run(machine, "apply").returncode == 0
    settings = Path(machine["settings"])
    drifted = settings.read_text(encoding="utf-8").replace(TAG, "odoo-ai-agents@0.0.1: ")
    env = dict(os.environ, CLAUDE_SETTINGS=str(settings), ODOO_AI_HOME=str(machine["home"]),
               ODOO_AI_INSTANCES=str(machine["catalog"]))
    env.pop("CLAUDE_PLUGIN_ROOT", None)
    env.pop("ODOO_AI_NO_AUTO_PERMS", None)
    for _ in range(5):
        settings.write_text(drifted, encoding="utf-8")
        proc = subprocess.Popen(["bash", str(STEP), "apply"], env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        lacking = set()
        while proc.poll() is None:
            auto = _data(machine)["autoMode"]
            lacking |= {g for g in GROUPS
                        if not any(e.startswith("odoo-ai-agents@") for e in auto[g])}
        assert proc.returncode == 0
        assert not lacking, f"the file was seen without the plugin entries of: {sorted(lacking)}"
        assert TAG in settings.read_text(encoding="utf-8")
