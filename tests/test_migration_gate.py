"""Behavioural guard for scripts/lib/migration_gate.py - the version and migration rule gate.

Each test builds a base and a head addons tree with tiny modules and runs the gate as a
process, asserting the decision it prints: the exit code, the KEY=VALUE facts, how many
FAIL_REASON / WARN lines there are, the module each one is about and the versions, folders and
files it names.

Run with: python3 -m pytest tests/test_migration_gate.py -v
"""
import ast
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
GATE = ROOT / "plugins" / "odoo-ai-agents" / "scripts" / "lib" / "migration_gate.py"
SERIES = "99.0"


def module(tree, name, version, files=None):
    d = tree / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "__manifest__.py").write_text("{'name': '%s', 'version': '%s'}\n" % (name, version))
    for rel, content in (files or {}).items():
        p = d / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)


def run(tmp_path, *extra):
    r = subprocess.run([sys.executable, str(GATE), "check", "--base", str(tmp_path / "base"),
                        "--head", str(tmp_path / "head"), "--series", SERIES, *extra],
                       capture_output=True, text=True)
    return r.returncode, r.stdout


def pair(tmp_path, base_version, head_version, head_files=None, base_files=None):
    module(tmp_path / "base", "m1", base_version, base_files)
    module(tmp_path / "head", "m1", head_version, head_files)


POST = {"migrations/99.0.1.0.4/post-migrate.py": "def migrate(cr, v):\n    pass\n"}
CODE = {"models.py": "x = 1\n"}


def lines_of(out, key):
    return [line[len(key) + 1:] for line in out.splitlines() if line.startswith(key + "=")]


def assert_passes(rc, out):
    assert rc == 0 and "MIGRATION_GATE=PASS" in out and not lines_of(out, "FAIL_REASON"), out


def assert_fails(rc, out, module_name, *named):
    """The gate fails on exactly one reason, about `module_name`, that names every item of `named`."""
    assert rc == 1 and "MIGRATION_GATE=FAIL" in out, out
    reasons = lines_of(out, "FAIL_REASON")
    assert len(reasons) == 1 and reasons[0].startswith(module_name + ": "), reasons
    for item in named:
        assert item in reasons[0], (item, reasons[0])


@pytest.mark.parametrize("base,head,files,folders", [
    ("1.0.3", "1.0.4", POST, "99.0.1.0.4"),
    ("0.3", "0.3.1", {"migrations/99.0.0.3.1/post-migrate.py": "x = 1\n"}, "99.0.0.3.1"),
    ("1.0.3", "1.0.4", CODE, "none"),
    ("1.2.3", "1.2.4", CODE, "none"),
    ("0.3", "0.3.1", CODE, "none"),
], ids=["three-part-with-migration", "two-part-with-migration", "three-part-no-migration",
        "three-part-patch-no-migration", "two-part-no-migration"])
def test_the_smallest_step_passes_with_or_without_a_migration_folder(tmp_path, base, head, files, folders):
    pair(tmp_path, base, head, files)
    rc, out = run(tmp_path)
    assert_passes(rc, out)
    assert "BUMP=smallest" in out and f"MIGRATION_DIRS_NEW={folders}" in out
    assert not lines_of(out, "WARN")


def test_a_changed_code_file_with_the_smallest_bump_and_no_folder_passes(tmp_path):
    module(tmp_path / "base", "m1", "1.0.3", {"models.py": "x = 1\n"})
    module(tmp_path / "head", "m1", "1.0.4", {"models.py": "x = 2\n"})
    rc, out = run(tmp_path)
    assert_passes(rc, out)
    assert not lines_of(out, "WARN")


@pytest.mark.parametrize("base,head,files,expected", [
    ("1.0.3", "1.0.5", {"migrations/99.0.1.0.5/post-migrate.py": "x = 1\n"}, "1.0.4"),
    ("0.3", "0.4", CODE, "0.3.1"),
    ("0.3", "0.3.0", CODE, "0.3.1"),
    ("0.3", "0.3.2", CODE, "0.3.1"),
    ("1.0.3", "1.0", CODE, "1.0.4"),
    ("0.3", "0.3.1.1", CODE, "0.3.1"),
], ids=["patch-plus-two", "two-part-minor", "two-part-to-dot-zero", "two-part-to-dot-two",
        "shorter", "two-longer"])
def test_any_step_but_the_smallest_fails_naming_the_expected_version(tmp_path, base, head, files, expected):
    pair(tmp_path, base, head, files)
    rc, out = run(tmp_path)
    step = f"{base} -> {head}"
    assert_fails(rc, out, "m1", step)
    assert expected in lines_of(out, "FAIL_REASON")[0].replace(step, ""), out
    assert "BUMP=other" in out


def test_migration_without_bump_fails(tmp_path):
    pair(tmp_path, "1.0.3", "1.0.3", {"migrations/99.0.1.0.3/post-migrate.py": "x = 1\n"})
    rc, out = run(tmp_path)
    assert_fails(rc, out, "m1")
    assert "BUMP=none" in out and "MIGRATION_DIRS_NEW=99.0.1.0.3" in out


def test_two_new_migration_folders_fail(tmp_path):
    files = dict(POST)
    files["migrations/99.0.1.0.3/post-migrate.py"] = "x = 1\n"
    pair(tmp_path, "1.0.3", "1.0.4", files)
    rc, out = run(tmp_path)
    assert rc == 1 and "MIGRATION_DIRS_NEW=99.0.1.0.3,99.0.1.0.4" in out
    # One reason for the folder named after another version, one for there being two.
    reasons = lines_of(out, "FAIL_REASON")
    assert len(reasons) == 2 and all(r.startswith("m1: ") for r in reasons), reasons
    assert sum("99.0.1.0.3" in r and "99.0.1.0.4" in r and "2" in r.split() for r in reasons) == 1, reasons


def test_short_folder_name_fails_unless_allowed(tmp_path):
    pair(tmp_path, "1.0.3", "1.0.4", {"migrations/1.0.4/post-migrate.py": "x = 1\n"})
    rc, out = run(tmp_path)
    assert_fails(rc, out, "m1", "1.0.4", "99.0.1.0.4")
    assert_passes(*run(tmp_path, "--allow-short", "m1"))


def test_folder_for_another_version_fails(tmp_path):
    pair(tmp_path, "1.0.3", "1.0.4", {"migrations/99.0.1.0.9/post-migrate.py": "x = 1\n"})
    rc, out = run(tmp_path)
    assert_fails(rc, out, "m1", "99.0.1.0.9", "99.0.1.0.4")


@pytest.mark.parametrize("extra", ["migrate_partner_tags.py", "post-migrate-2.py"],
                         ids=["business-topic-file", "second-post-script"])
def test_a_folder_file_that_is_not_one_of_the_stage_scripts_fails(tmp_path, extra):
    files = dict(POST)
    files[f"migrations/99.0.1.0.4/{extra}"] = "x = 1\n"
    pair(tmp_path, "1.0.3", "1.0.4", files)
    rc, out = run(tmp_path)
    assert_fails(rc, out, "m1", extra)


def test_modified_existing_migration_folder_fails(tmp_path):
    old = {"migrations/99.0.1.0.3/post-migrate.py": "x = 1\n"}
    head = dict(POST)
    head["migrations/99.0.1.0.3/post-migrate.py"] = "x = 2\n"
    pair(tmp_path, "1.0.3", "1.0.4", head, base_files=old)
    rc, out = run(tmp_path)
    assert_fails(rc, out, "m1", "99.0.1.0.3/post-migrate.py")


def test_new_module_migrations_fail_and_plain_new_module_passes(tmp_path):
    (tmp_path / "base").mkdir()
    module(tmp_path / "head", "fresh", "1.0.0", {"models.py": "x = 1\n"})
    rc, out = run(tmp_path)
    assert_passes(rc, out)
    assert "BUMP=none" in out
    module(tmp_path / "head", "fresh", "1.0.0",
           {"migrations/99.0.1.0.0/post-migrate.py": "x = 1\n"})
    rc, out = run(tmp_path)
    assert_fails(rc, out, "fresh", "migrations/")


def test_series_prefixed_version_warns(tmp_path):
    pair(tmp_path, "99.0.1.0.3", "99.0.1.0.4", POST)
    rc, out = run(tmp_path)
    assert_passes(rc, out)
    assert "BUMP=smallest" in out
    warns = lines_of(out, "WARN")
    assert len(warns) == 1 and warns[0].startswith("m1: "), warns


def test_modules_option_restricts_scope(tmp_path):
    pair(tmp_path, "1.0.3", "1.0.5", {"migrations/99.0.1.0.5/post-migrate.py": "x = 1\n"})
    module(tmp_path / "base", "m2", "1.0.0")
    module(tmp_path / "head", "m2", "1.0.1", {"models.py": "x = 1\n"})
    rc, out = run(tmp_path, "--modules", "m2")
    assert rc == 0 and "MODULE=m2" in out and "MODULE=m1" not in out
    rc, out = run(tmp_path)
    assert rc == 1 and "MODULE=m1" in out


def test_help_prints_the_full_docstring():
    r = subprocess.run([sys.executable, str(GATE), "--help"], capture_output=True, text=True)
    assert r.returncode == 0
    assert ast.get_docstring(ast.parse(GATE.read_text(encoding="utf-8"))) in r.stdout


def manifest(tree, name, text):
    (tree / name / "__manifest__.py").write_text(text)


def manifest_text(name, version, installable=None):
    extra = "" if installable is None else ", 'installable': %r" % installable
    return "{'name': '%s', 'version': '%s'%s}\n" % (name, version, extra)


@pytest.mark.parametrize("version,base_files,head_files,head_manifest,expected", [
    ("1.0.3", {"models.py": "x = 1\n"}, {"models.py": "x = 2\n"}, None, "1.0.4"),
    ("0.3", {"a.xml": "<a/>\n"}, {"a.xml": "<b/>\n"}, None, "0.3.1"),
    ("1.0.3", {"old.py": "x = 1\n"}, {}, None, "1.0.4"),
    ("1.0.3", {}, {}, manifest_text("renamed", "1.0.3"), "1.0.4"),
    ("1.0.3", {"static/src/tests/a.js": "1\n"}, {"static/src/tests/a.js": "2\n"}, None, "1.0.4"),
    ("1.0.3", {"models.py": "x = 1\n", "tests/t.py": "1\n"}, {"models.py": "x = 2\n", "tests/t.py": "2\n"},
     None, "1.0.4"),
], ids=["code-changed", "two-part-data-changed", "file-removed", "manifest-other-than-version",
        "tests-folder-outside-the-tests-paths", "tests-changed-beside-code"])
def test_a_change_outside_the_tests_with_an_unchanged_version_fails_naming_the_expected_one(
        tmp_path, version, base_files, head_files, head_manifest, expected):
    module(tmp_path / "base", "m1", version, base_files)
    module(tmp_path / "head", "m1", version, head_files)
    if head_manifest:
        manifest(tmp_path / "head", "m1", head_manifest)
    rc, out = run(tmp_path)
    assert_fails(rc, out, "m1", expected)
    assert "BUMP=none" in out


def test_tests_only_change_needs_no_bump(tmp_path):
    module(tmp_path / "base", "m1", "1.0.3", {"tests/test_a.py": "x = 1\n",
                                              "static/tests/a.js": "1\n"})
    module(tmp_path / "head", "m1", "1.0.3", {"tests/test_a.py": "x = 2\n",
                                              "tests/test_b.py": "y = 1\n",
                                              "static/tests/a.js": "2\n"})
    rc, out = run(tmp_path)
    assert_passes(rc, out)
    assert "BUMP=none" in out


def test_test_module_needs_no_bump(tmp_path):
    module(tmp_path / "base", "test_helper", "1.0.3", {"models.py": "x = 1\n"})
    module(tmp_path / "head", "test_helper", "1.0.3", {"models.py": "x = 2\n"})
    rc, out = run(tmp_path)
    assert_passes(rc, out)
    assert "MODULE=test_helper" in out


def test_module_not_installable_at_head_needs_no_bump(tmp_path):
    module(tmp_path / "base", "m1", "1.0.3", {"models.py": "x = 1\n"})
    module(tmp_path / "head", "m1", "1.0.3", {"models.py": "x = 2\n"})
    manifest(tmp_path / "head", "m1", "{'version': '1.0.3', 'installable': False}\n")
    assert_passes(*run(tmp_path))


def test_series_upgrade_of_a_module_needs_no_bump(tmp_path):
    module(tmp_path / "base", "m1", "1.0.3", {"models.py": "x = 1\n"})
    manifest(tmp_path / "base", "m1", "{'version': '1.0.3', 'installable': False}\n")
    module(tmp_path / "head", "m1", "99.0.1.0.3", {"models.py": "x = 2\n"})
    rc, out = run(tmp_path)
    assert_passes(rc, out)
    assert "BUMP=none" in out


def test_installable_at_both_ends_still_needs_a_bump(tmp_path):
    module(tmp_path / "base", "m1", "1.0.3", {"models.py": "x = 1\n"})
    module(tmp_path / "head", "m1", "1.0.3", {"models.py": "x = 2\n"})
    manifest(tmp_path / "base", "m1", manifest_text("m1", "1.0.3", installable=True))
    manifest(tmp_path / "head", "m1", manifest_text("m1", "1.0.3", installable=True))
    rc, out = run(tmp_path)
    assert_fails(rc, out, "m1", "1.0.4")
