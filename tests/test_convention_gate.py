"""Behavioural guard for scripts/lib/convention_gate.py: the conventions of comments, docstrings and
tests a script can decide, checked on the lines a change adds.

- Every rule reports exactly the lines that break it: tests/fixtures/convention_gate/<rule>.txt holds,
  per rule, lines that must be reported and lines that look alike and must not be (the false-hit
  classes met when the rules were measured).
- Only the rules measured at 95% precision or more stop an agent (BLOCK); the others warn.
- What counts as added is the whole difference between the base commit and the working tree -
  committed, uncommitted and untracked - and never a line that was there before.
- A run that cannot judge exits 2 and never looks like a verdict.

A test asserts rule ids, files, lines, verdicts, exit codes and JSON fields, never a message's wording.

Run with: python3 -m pytest tests/test_convention_gate.py -v
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "plugins" / "odoo-ai-agents" / "scripts"
GATE = SCRIPTS / "lib" / "convention_gate.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "convention_gate"

BLOCK_RULES = {
    "sudo-reason", "provenance-ref", "banner-comment", "users-create", "translate-in-test",
    "test-raise-assertion", "test-standin-raise", "test-cache-reset",
}
WARN_RULES = {
    "history-phrase", "tour-address", "test-raises-regex", "commented-code",
    "commit-reason", "test-registered", "docstring-style", "unshippable-ref",
    "test-translated-compare", "tracker-id",
}
HIT = re.compile(r"^\[(BLOCK|WARN)\] (.+?):(\d+) ([a-z-]+): \S")


@pytest.fixture(autouse=True)
def _own_state_root(tmp_path_factory, monkeypatch):
    monkeypatch.setenv("ODOO_AI_HOME", str(tmp_path_factory.mktemp("state")))


# Helpers

def _gate(*args, script=GATE, cwd=None, env=None):
    return subprocess.run([sys.executable, str(script), *map(str, args)], capture_output=True,
                          text=True, encoding="utf-8", timeout=60, cwd=cwd,
                          env={**os.environ, **(env or {})})


def _hits(proc):
    """{(tier, file, line, rule)} of a run that reached a verdict."""
    assert proc.returncode in (0, 1), proc.stderr
    return {(m.group(1), m.group(2), int(m.group(3)), m.group(4))
            for m in map(HIT.match, proc.stdout.splitlines()) if m}


def _lines_of(proc, rule):
    return {(file, line) for _tier, file, line, found in _hits(proc) if found == rule}


def _result(proc):
    return next(line for line in proc.stdout.splitlines() if line.startswith("RESULT: "))


def _fixture(rule):
    """({path: lines}, {(path, line)} that must be reported, number of lines that must not be)."""
    files, expected, quiet, path = {}, set(), 0, None
    for raw in (FIXTURES / f"{rule}.txt").read_text(encoding="utf-8").splitlines():
        if raw.startswith("== "):
            path = raw[3:]
            files[path] = []
            continue
        files[path].append(raw[2:])
        if raw.startswith("! "):
            expected.add((path, len(files[path])))
        elif raw.strip():
            quiet += 1
    return files, expected, quiet


def _added(path, lines):
    """The diff of a new file."""
    return "\n".join([f"diff --git a/{path} b/{path}", "new file mode 100644", "--- /dev/null",
                      f"+++ b/{path}", f"@@ -0,0 +1,{len(lines)} @@", *("+" + line for line in lines)]) + "\n"


def _diff_file(tmp_path, files):
    out = tmp_path / "change.diff"
    out.write_text("".join(_added(path, lines) for path, lines in files.items()), encoding="utf-8")
    return out


def _write(root, path, text):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(textwrap.dedent(text).lstrip("\n"), encoding="utf-8")
    return target


def _git(repo, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                           "-c", "commit.gpgsign=false", *args],
                          cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


def _commit(repo):
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "--no-verify", "-m", "x")
    return _git(repo, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path):
    """A repository with one committed module whose own lines already break the rules."""
    root = tmp_path / "addons"
    root.mkdir()
    _git(root, "init", "-q")
    _write(root, "library_loan/__manifest__.py", "{'name': 'Loans'}\n")
    _write(root, "library_loan/tests/__init__.py", "from . import test_loan\n")
    _write(root, "library_loan/tests/test_loan.py", "VALUE = 1\n")
    _write(root, "library_loan/models/loan.py", """
        class Loan(models.Model):
            def _close(self):
                # ---- old banner
                self.sudo().close()
        """)
    _commit(root)
    return root


MODEL = "library_loan/models/loan.py"


# The rules

def test_every_rule_has_a_fixture():
    assert {path.stem for path in FIXTURES.glob("*.txt")} == BLOCK_RULES | WARN_RULES


@pytest.mark.parametrize("rule", sorted(BLOCK_RULES | WARN_RULES))
def test_a_rule_reports_exactly_the_lines_that_break_it(tmp_path, rule):
    files, expected, quiet = _fixture(rule)
    assert len(expected) >= 4 and quiet >= 4, "a rule is shown by at least four cases of each kind"
    proc = _gate("--diff", _diff_file(tmp_path, files))
    assert _lines_of(proc, rule) == expected
    assert {tier for tier, _f, _l, found in _hits(proc) if found == rule} == {
        "BLOCK" if rule in BLOCK_RULES else "WARN"}


def test_a_warning_never_changes_the_verdict(tmp_path):
    files, _expected, _quiet = _fixture("history-phrase")
    proc = _gate("--diff", _diff_file(tmp_path, files))
    assert _hits(proc) and proc.returncode == 0 and _result(proc) == "RESULT: PASS"


def test_the_result_line_counts_blocks_and_warnings(tmp_path):
    proc = _gate("--diff", _diff_file(tmp_path, {MODEL: [
        "# ---- fees", "# (ticket #48213)", "# the fee used to be daily"]}))
    assert proc.returncode == 1 and _result(proc) == "RESULT: BLOCK (2 block, 1 warn)"


def test_a_moved_test_file_must_be_imported_where_it_lands(tmp_path):
    moved = "".join(f"diff --git a/library_old/tests/{name} b/library_loan/tests/{name}\n"
                    "similarity index 100%\n"
                    f"rename from library_old/tests/{name}\nrename to library_loan/tests/{name}\n"
                    for name in ("test_moved.py", "helpers.py"))
    diff = tmp_path / "moved.diff"
    diff.write_text(_added("library_loan/tests/__init__.py", ["from . import helpers"]) + moved)
    assert _lines_of(_gate("--diff", diff), "test-registered") == {("library_loan/tests/test_moved.py", 1)}


# What a diff alone can and cannot decide

HUNK = """diff --git a/{path} b/{path}
--- a/{path}
+++ b/{path}
@@ -40,1 +40,2 @@
{first}
{second}
"""


def test_a_sudo_at_the_top_of_a_hunk_is_not_judged_without_the_lines_above_it(tmp_path):
    diff = tmp_path / "hunk.diff"
    diff.write_text(HUNK.format(path=MODEL, first="+        self.sudo().close()", second="         return True"))
    assert _gate("--diff", diff).returncode == 0
    diff.write_text(HUNK.format(path=MODEL, first="         total = 1", second="+        self.sudo().close()"))
    assert _lines_of(_gate("--diff", diff), "sudo-reason") == {(MODEL, 41)}


def test_a_stand_in_is_judged_only_when_its_whole_body_is_seen(tmp_path):
    """A function that ends below the hunk may do more than raise."""
    path = "library_loan/tests/test_loan.py"
    diff = tmp_path / "hunk.diff"
    head = f"--- a/{path}\n+++ b/{path}\n@@ -40,1 +40,%d @@\n         calls = []\n"
    body = "+        def refuse(records):\n+            raise UserError(BUSY)\n"
    diff.write_text(head % 3 + body)
    assert _lines_of(_gate("--diff", diff), "test-standin-raise") == set()
    diff.write_text((head % 4).replace("-40,1", "-40,2") + body + "         self.loan.close()\n")
    assert _lines_of(_gate("--diff", diff), "test-standin-raise") == {(path, 42)}


def test_a_moved_file_shows_only_its_edits(tmp_path):
    path = "library_loan/tests/test_loan.py"
    diff = tmp_path / "moved.diff"
    diff.write_text(f"diff --git a/library_old/tests/test_loan.py b/{path}\nsimilarity index 90%\n"
                    f"rename from library_old/tests/test_loan.py\nrename to {path}\n"
                    f"--- a/library_old/tests/test_loan.py\n+++ b/{path}\n@@ -40,1 +40,3 @@\n         calls = []\n"
                    "+        def refuse(records):\n+            raise UserError(BUSY)\n")
    assert _lines_of(_gate("--diff", diff), "test-standin-raise") == set()


def test_a_cache_reset_at_the_top_of_a_hunk_is_not_judged_without_the_lines_above_it(tmp_path):
    path = "library_loan/tests/test_loan.py"
    diff = tmp_path / "hunk.diff"
    diff.write_text(HUNK.format(path=path, first="+        self.env.invalidate_all()", second="         return True"))
    assert _lines_of(_gate("--diff", diff), "test-cache-reset") == set()
    diff.write_text(HUNK.format(path=path, first="         total = 1", second="+        self.env.invalidate_all()"))
    assert _lines_of(_gate("--diff", diff), "test-cache-reset") == {(path, 41)}


def test_the_worktree_supplies_the_comment_a_hunk_hides(tmp_path):
    source = "".join(f"value_{n} = {n}\n" for n in range(1, 39))
    diff = tmp_path / "hunk.diff"
    diff.write_text(HUNK.format(path=MODEL, first="+self.sudo().close()", second=" done = True"))
    for reason, expected in (("# the member cannot close it\n", set()), ("value_39 = 39\n", {(MODEL, 40)})):
        _write(tmp_path / "tree", MODEL, source + reason + "self.sudo().close()\ndone = True\n")
        assert _lines_of(_gate("--diff", diff, "--worktree", tmp_path / "tree"), "sudo-reason") == expected


def test_a_test_file_is_judged_registered_from_the_whole_tests_init(repo):
    """The tests/__init__.py of the tree decides, whether or not the change touches it."""
    _write(repo, "library_loan/tests/test_fee.py", "VALUE = 1\n")
    fee = {("library_loan/tests/test_fee.py", 1)}
    assert _lines_of(_gate("--worktree", repo), "test-registered") == fee
    _write(repo, "library_loan/tests/__init__.py", "from . import test_loan, test_fee\n")
    assert _lines_of(_gate("--worktree", repo), "test-registered") == set()
    (repo / "library_loan/tests/__init__.py").unlink()
    assert _lines_of(_gate("--worktree", repo), "test-registered") == fee


def test_a_test_file_outside_an_odoo_module_needs_no_import(repo):
    _write(repo, "tools/tests/__init__.py", "")
    _write(repo, "tools/tests/test_tool.py", "VALUE = 1\n")
    assert _lines_of(_gate("--worktree", repo), "test-registered") == set()


# The working tree against a base commit

def test_only_the_lines_the_change_adds_are_judged(repo):
    assert _hits(_gate("--worktree", repo)) == set(), "lines the base commit holds are not the change's"
    text = (repo / MODEL).read_text()
    (repo / MODEL).write_text(text + "        self.sudo().reopen()\n")
    assert _hits(_gate("--worktree", repo)) == {("BLOCK", MODEL, 5, "sudo-reason")}


def test_committed_uncommitted_and_untracked_changes_since_the_base_all_count(repo):
    base = _git(repo, "rev-parse", "HEAD")
    _write(repo, "library_loan/models/committed.py", "# ---- one\n")
    _commit(repo)
    _write(repo, "library_loan/models/staged.py", "# ---- two\n")
    _git(repo, "add", "library_loan/models/staged.py")
    (repo / MODEL).write_text("# ---- three\n" + (repo / MODEL).read_text())
    _write(repo, "library_loan/models/untracked.py", "# ---- four\n")
    _write(repo, "library_loan/models/nom é.py", "# ---- five\n")
    since_head = {"library_loan/models/staged.py", MODEL, "library_loan/models/untracked.py",
                  "library_loan/models/nom é.py"}

    def files(*args):
        return {file for file, _line in _lines_of(_gate("--worktree", repo, *args), "banner-comment")}

    assert files() == since_head
    assert files("--base", base) == since_head | {"library_loan/models/committed.py"}


def test_a_tracked_file_with_a_quoted_name_is_reported_under_its_real_name(repo):
    name = 'library_loan/models/a "b".py'
    _write(repo, name, "value = 1\n")
    _commit(repo)
    (repo / name).write_text("value = 1\n# ---- two\n")
    assert _lines_of(_gate("--worktree", repo), "banner-comment") == {(name, 2)}


def test_the_users_git_configuration_does_not_change_the_verdict(repo):
    for key, value in (("diff.noprefix", "true"), ("diff.external", "false"), ("color.ui", "always"),
                       ("diff.renames", "false")):
        _git(repo, "config", key, value)
    (repo / MODEL).write_text((repo / MODEL).read_text() + "# ---- end\n")
    assert _lines_of(_gate("--worktree", repo), "banner-comment") == {(MODEL, 5)}


def test_a_folder_named_like_a_diff_prefix_keeps_its_name(repo):
    """With `diff.noprefix` git prints `b/loan.py` for the file itself, not for a prefixed `loan.py`."""
    _git(repo, "config", "diff.noprefix", "true")
    _write(repo, "b/loan.py", "value = 1\n")
    _commit(repo)
    (repo / "b" / "loan.py").write_text("value = 1\n# ---- two\n")
    assert _lines_of(_gate("--worktree", repo), "banner-comment") == {("b/loan.py", 2)}


def test_ignored_binary_library_and_translation_files_are_not_read(repo):
    _write(repo, ".gitignore", "build/\n")
    for path in ("build/x.py", "library_loan/static/lib/x.js", "library_loan/i18n/x.py", "notes.md",
                 "library_loan/static/src/x.min.js"):
        _write(repo, path, "# ---- one\n// ---- one\n")
    (repo / "library_loan" / "blob.py").write_bytes(b"# ---- one\n\0\1\2\n")
    (repo / "library_loan" / "latin.py").write_bytes(b"# ---- caf\xe9\n")
    assert _lines_of(_gate("--worktree", repo), "banner-comment") == {("library_loan/latin.py", 1)}


TEST = "library_loan/tests/test_loan.py"


def test_a_file_renamed_with_or_without_git_keeps_its_old_lines(repo):
    """Agents run no git: a plain move leaves a deleted file beside an untracked one."""
    _write(repo, "library_loan/models/shelf.py", "".join(f"value_{n} = self.sudo().a\n" for n in range(30)))
    _commit(repo)
    for move in (lambda old, new: _git(repo, "mv", old, new), lambda old, new: (repo / old).rename(repo / new)):
        move("library_loan/models/shelf.py", "library_loan/models/rack.py")
        with open(repo / "library_loan/models/rack.py", "a") as fh:
            fh.write("value = self.sudo().b\n")
        assert _hits(_gate("--worktree", repo)) == {("BLOCK", "library_loan/models/rack.py", 31, "sudo-reason")}
        _git(repo, "reset", "-q", "--hard")
        _git(repo, "clean", "-fdq")


def test_an_untracked_file_unlike_the_deleted_one_is_wholly_added(repo):
    (repo / MODEL).unlink()
    _write(repo, "library_loan/models/fee.py", "# ---- fees\n" + "value = 1\n" * 20)
    before = _git(repo, "status", "--porcelain")
    assert _hits(_gate("--worktree", repo)) == {("BLOCK", "library_loan/models/fee.py", 1, "banner-comment")}
    assert _git(repo, "status", "--porcelain") == before, "the repository's own index is not written"


def test_the_scratch_copy_of_the_index_is_removed(repo):
    state = repo.parent / "state"
    (repo / MODEL).rename(repo / "library_loan/models/fee.py")
    assert _gate("--worktree", repo, env={"ODOO_AI_HOME": str(state)}).returncode == 0
    assert list((state / "scratch").iterdir()) == []


def test_a_run_ended_by_its_bound_leaves_no_scratch_copy(repo):
    state, stubs = repo.parent / "state", repo.parent / "stubs"
    stubs.mkdir()
    (stubs / "git").write_text('#!/bin/sh\ncase "$*" in *update-index*) kill -TERM $PPID; exec sleep 1;; esac\n'
                               f'exec {shutil.which("git")} "$@"\n')
    (stubs / "git").chmod(0o755)
    (repo / MODEL).rename(repo / "library_loan/models/fee.py")
    proc = _gate("--worktree", repo, env={"ODOO_AI_HOME": str(state),
                                          "PATH": f"{stubs}{os.pathsep}{os.environ['PATH']}"})
    assert proc.returncode == 2 and "RESULT:" not in proc.stdout
    assert list((state / "scratch").iterdir()) == []


def test_a_moved_tests_init_that_shows_only_its_edits_decides_nothing(tmp_path):
    init = "library_loan/tests/__init__.py"
    diff = tmp_path / "moved.diff"
    diff.write_text(f"diff --git a/library_old/tests/__init__.py b/{init}\nsimilarity index 90%\n"
                    f"rename from library_old/tests/__init__.py\nrename to {init}\n"
                    f"--- a/library_old/tests/__init__.py\n+++ b/{init}\n@@ -9,1 +9,2 @@\n"
                    " from . import test_a\n+from . import test_b\n" + _added("library_loan/tests/test_c.py", ["V = 1"]))
    assert _lines_of(_gate("--diff", diff), "test-registered") == set()


def test_the_repository_named_is_the_one_read_whatever_git_variables_are_set(repo):
    (repo / MODEL).write_text((repo / MODEL).read_text() + "# ---- end\n")
    other = repo.parent / "other"
    other.mkdir()
    _git(other, "init", "-q")
    proc = _gate("--worktree", repo, env={"GIT_DIR": str(other / ".git"), "GIT_WORK_TREE": str(other)})
    assert _hits(proc) == {("BLOCK", MODEL, 5, "banner-comment")}


def test_no_command_the_repository_configures_for_reading_a_diff_is_run(repo):
    """The hook runs the script outside the agent's permission checks."""
    marker = repo.parent / "ran"
    command = repo.parent / "command.sh"
    command.write_text(f"#!/bin/sh\ntouch '{marker}'\ncat \"$1\" 2>/dev/null\n")
    command.chmod(0o755)
    _write(repo, ".gitattributes", "*.py diff=probe\n")
    _git(repo, "config", "diff.probe.textconv", str(command))
    _git(repo, "config", "core.fsmonitor", str(command))
    (repo / MODEL).write_text((repo / MODEL).read_text() + "# ---- end\n")
    assert (MODEL, 5) in _lines_of(_gate("--worktree", repo), "banner-comment")
    assert not marker.exists()


def test_a_symbolic_link_is_not_followed(repo):
    outside = _write(repo.parent, "outside.py", "# ---- outside\n")
    (repo / "library_loan" / "link.py").symlink_to(outside)
    for args in ([], ["--whole", "library_loan"]):
        found = _lines_of(_gate("--worktree", repo, *args), "banner-comment")
        assert not {file for file, _line in found if file.endswith("link.py")}


def test_an_address_of_the_repositorys_own_tracker_is_provenance_and_an_upstream_one_is_not(repo):
    _write(repo, "library_loan/models/fee.py", """
        # https://github.com/library/addons/issues/77
        # https://github.com/library/enterprise/pull/8
        # the print tool drops a row: https://github.com/example/print/issues/77
        """)
    own = {("library_loan/models/fee.py", 1), ("library_loan/models/fee.py", 2)}
    assert _lines_of(_gate("--worktree", repo), "provenance-ref") == set()
    for url in ("git@github.com:Library/addons.git", "https://github.com/library/addons"):
        _git(repo, "config", "remote.origin.url", url)
        assert _lines_of(_gate("--worktree", repo), "provenance-ref") == own


def test_paths_limits_the_check_to_the_files_named(repo):
    for name in ("fee", "shelf"):
        _write(repo, f"library_loan/models/{name}.py", "# ---- one\n")
    _write(repo, "library_loan/static/src/loan.js", "// ---- one\n")
    out = repo.parent / "gate.json"

    def files(*args):
        found = {file for file, _line in _lines_of(_gate("--worktree", repo, "--out", out, *args), "banner-comment")}
        return found, json.loads(out.read_text())["paths"]

    fee = "library_loan/models/fee.py"
    assert files("--paths", fee) == ({fee}, [fee])
    assert files("--paths", repo / fee) == ({fee}, [fee])
    assert files("--paths", "library_loan/static/", fee) == (
        {fee, "library_loan/static/src/loan.js"}, [fee, "library_loan/static"])
    assert files("--paths", "library_loan/models/fe") == (set(), ["library_loan/models/fe"])
    assert len(files("--paths", ".")[0]) == 3
    _write(repo, "library_loan/tests/test_fee.py", "VALUE = 1\n")
    assert _lines_of(_gate("--worktree", repo, "--paths", fee), "test-registered") == set()
    diff = _diff_file(repo.parent, {fee: ["# ---- one"], MODEL: ["# ---- one"]})
    assert _lines_of(_gate("--diff", diff, "--paths", fee), "banner-comment") == {(fee, 1)}


def test_a_run_that_checks_no_added_line_says_so(repo):
    """Forgetting --base after a commit reads as a clean change."""
    out = repo.parent / "gate.json"
    _write(repo, "library_loan/models/fee.py", "# the fee\n")
    checked = _gate("--worktree", repo, "--out", out)
    assert json.loads(out.read_text())["added_lines"] == 1
    _commit(repo)
    for args in ([], ["--base", "HEAD~1", "--paths", "library_fee"]):
        empty = _gate("--worktree", repo, "--out", out, *args)
        assert empty.returncode == 0 and json.loads(out.read_text())["added_lines"] == 0
        assert len(empty.stdout.splitlines()) == len(checked.stdout.splitlines()) + 1


def _merge_in_progress(repo, conflict=False):
    """A merge of a branch that adds lines of its own, stopped before its commit."""
    base = _git(repo, "rev-parse", "HEAD")
    _git(repo, "checkout", "-qb", "source")
    (repo / MODEL).write_text((repo / MODEL).read_text() + "        self.sudo().reopen()\n        # ---- source\n")
    _write(repo, "library_loan/models/fee.py", "# ---- source\nvalue = 1\n")
    _write(repo, TEST, "class TestLoan(TransactionCase):\n    def test_a(self):\n        self.env.invalidate_all()\n")
    _commit(repo)
    _git(repo, "checkout", "-q", "-B", "target", base)
    (repo / MODEL).write_text(("# the target\n" + (repo / MODEL).read_text()) if not conflict
                              else (repo / MODEL).read_text() + "        self.close_again()\n")
    _commit(repo)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "merge", "-q", "--no-commit",
                    "--no-ff", "source"], cwd=repo, capture_output=True)
    assert (repo / ".git" / "MERGE_HEAD").exists()


def test_a_line_an_open_merge_brings_in_is_not_the_changes(repo):
    """A forward-port keeps its merge open while the port is adapted."""
    _merge_in_progress(repo)
    clean = _gate("--worktree", repo)
    assert _hits(clean) == set() and _result(clean) == "RESULT: PASS"
    assert any(re.search(r"\b4\b", line) for line in clean.stdout.splitlines()), "the lines left out are counted"

    fee = repo / "library_loan/models/fee.py"
    fee.write_text("value = 1\n# ---- source\n# ---- adapted\n")
    _write(repo, "library_loan/models/new.py", "# ---- adapted\n")
    assert _hits(_gate("--worktree", repo)) == {
        ("BLOCK", "library_loan/models/fee.py", 3, "banner-comment"),
        ("BLOCK", "library_loan/models/new.py", 1, "banner-comment")}

    _commit(repo)
    committed = {file for file, _line in _lines_of(_gate("--worktree", repo, "--base", "HEAD~1"), "banner-comment")}
    assert MODEL in committed, "a merge that is committed is a change like any other"


def test_a_resolved_conflict_of_an_open_merge_is_judged_for_the_lines_it_adds(repo):
    _merge_in_progress(repo, conflict=True)
    source = _git(repo, "show", "source:" + MODEL) + "\n"
    (repo / MODEL).write_text(source + "        self.sudo().close_again()\n")
    assert _hits(_gate("--worktree", repo)) == {("BLOCK", MODEL, 7, "sudo-reason")}


def test_a_copy_of_a_merged_file_is_the_changes_own(repo):
    """`diff.renames = copies` would show the copy as unchanged."""
    _git(repo, "config", "diff.renames", "copies")
    _merge_in_progress(repo)
    fee = (repo / "library_loan/models/fee.py").read_text()
    _write(repo, "library_loan/models/fee.py", fee + "# ---- adapted\n")
    _write(repo, "library_loan/models/rack.py", fee)
    _git(repo, "add", "-N", "library_loan/models/rack.py")
    assert _hits(_gate("--worktree", repo)) == {
        ("BLOCK", "library_loan/models/fee.py", 3, "banner-comment"),
        ("BLOCK", "library_loan/models/rack.py", 1, "banner-comment")}


def test_a_file_with_a_name_git_reads_as_a_pattern_is_found_in_the_merge(repo):
    base = _git(repo, "rev-parse", "HEAD")
    _git(repo, "checkout", "-qb", "source")
    _write(repo, ":(x)[1].py", "# ---- source\n")
    _commit(repo)
    _git(repo, "checkout", "-q", "-B", "target", base)
    _git(repo, "merge", "-q", "--no-commit", "--no-ff", "source")
    assert _hits(_gate("--worktree", repo)) == set()


def test_the_rules_on_test_code_bind_added_lines_even_under_whole(repo):
    """An upgrade brings a whole module to the comment contract and keeps its tests' own calls."""
    old = ("class TestLoan(TransactionCase):\n    def test_a(self):\n        # ---- old\n"
           "        self.env.invalidate_all()\n        raise AssertionError(_('x'))\n"
           "\n    def test_b(self):\n        def refuse(x):\n            raise UserError(x)\n")
    _write(repo, TEST, old)
    _commit(repo)
    assert _hits(_gate("--worktree", repo, "--whole", TEST)) == {("BLOCK", TEST, 3, "banner-comment")}
    (repo / TEST).write_text(old + "\n    def test_c(self):\n        self.env.invalidate_all()\n")
    assert _hits(_gate("--worktree", repo, "--whole", TEST)) == {
        ("BLOCK", TEST, 3, "banner-comment"), ("BLOCK", TEST, 12, "test-cache-reset")}


def test_whole_makes_every_line_under_a_path_count(repo):
    _write(repo, "library_fee/models/fee.py", "# ---- fee\n")
    _commit(repo)
    assert _hits(_gate("--worktree", repo)) == set()
    old = {("BLOCK", MODEL, 3, "banner-comment"), ("BLOCK", MODEL, 4, "sudo-reason")}
    assert _hits(_gate("--worktree", repo, "--whole", "library_loan")) == old
    assert _hits(_gate("--worktree", repo, "--whole", repo / MODEL)) == old
    assert _hits(_gate("--worktree", repo, "--whole", MODEL, "library_fee")) == old | {
        ("BLOCK", "library_fee/models/fee.py", 1, "banner-comment")}
    empty = repo.parent / "empty.diff"
    empty.write_text("")
    assert _hits(_gate("--diff", empty, "--worktree", repo, "--whole", "library_loan")) == old


# Files that do not parse, and size

def test_a_file_that_does_not_parse_is_still_judged_line_by_line(tmp_path):
    proc = _gate("--diff", _diff_file(tmp_path, {
        MODEL: ["def broken(:", "    # ---- fees", "    self.sudo().close(", "'''never closed"],
        "library_loan/tests/test_x.py": ["with self.assertRaisesRegex(UserError, 'two words':", "((((", "# = ) x("],
        "library_loan/views/x.xml": ["<odoo><field", "<!-- ---- never closed"],
        "library_loan/static/src/x.js": ["/* ---- never closed", "`"],
    }))
    assert _lines_of(proc, "banner-comment") >= {(MODEL, 2), ("library_loan/views/x.xml", 2)}
    assert _lines_of(proc, "sudo-reason") == {(MODEL, 3)}
    assert "was not checked" not in proc.stderr


def test_a_diff_of_twenty_thousand_added_lines_finishes_in_seconds(tmp_path):
    """The hand-back hook runs the script inside its own time limit."""
    production = ["    # sudo: the member cannot read it", "    a = self.sudo().b", "    x = f('%s' % y)  # why"]
    tests = ["    with self.assertRaisesRegex(UserError, 'cannot be closed twice'):", "        loan.close()",
             "    self.assertEqual(loan.name, 'a name')"]
    started = time.monotonic()
    proc = _gate("--diff", _diff_file(tmp_path, {
        MODEL: production * 3000,
        "library_loan/tests/test_big.py": tests * 3000,
        "library_loan/static/src/data.js": ["const d = [" + "'a', " * 40000 + "];"] + ["// x"] * 2000,
        "library_loan/data.py": ["D = [" + "'a', " * 40000 + "]"],
        "library_loan/data/image.xml": ["<odoo>", '<field name="image">' + "iVBORw0KGgoAAAAN" * 8000, "</field></odoo>"],
        "library_loan/tests/test_table.py": ["CASES = ["] + ["    ('a', self.assertEqual(1, b)),"] * 5000 + ["]"],
        "library_loan/tests/test_doubles.py": [
            line for n in range(3000) for line in (f"def refuse_{n}(loan):", "    # offline", "    raise UserError('no')")],
    }))
    assert proc.returncode == 0, proc.stdout[:500]
    assert time.monotonic() - started < 15


# The break record

def test_a_break_record_that_does_not_exist_holds_no_row(repo):
    _write(repo, TEST, "class TestLoan(TransactionCase):\n    def test_a(self):\n        pass\n")
    proc = _gate("--worktree", repo, "--break-record", repo.parent / "missing" / "record.txt")
    assert _hits(proc) == {("WARN", TEST, 2, "break-record-missing")}


RECORD = """\
| Test | Broken line | Result | Restored |
|---|---|---|---|
| `TestLoan.test_fee_is_rounded_once` | `library_loan/models/loan.py:12` | failed: 3.0 != 3.1 | restored |
library_loan/tests/test_loan.py::TestLoan::test_late | library_loan/tests/test_loan.py:9 | failed: no error | restored
- test_close | library_loan/models/loan.py:30-31 | it was red | restored
A sentence without a row.
test_open | library_loan/models/loan.py:4
"""
BREAK_RULES = {"break-record-target", "break-record-failure", "break-record-missing"}


def test_the_break_record_rows_are_checked_against_the_tests_the_change_adds(repo):
    _write(repo, "library_loan/tests/test_loan.py", """
        class TestLoan(TransactionCase):
            def test_fee_is_rounded_once(self):
                pass

            def test_late(self):
                pass

            def test_never_broken(self):
                pass

            def _test_helper(self):
                pass
        """)
    _write(repo, "library_loan/models/model.py", "def test_mode(self):\n    pass\n")
    record = repo.parent / "record.txt"
    record.write_text(RECORD)
    found = {hit for hit in _hits(_gate("--worktree", repo, "--break-record", record)) if hit[3] in BREAK_RULES}
    assert found == {
        ("WARN", str(record), 4, "break-record-target"),
        ("WARN", str(record), 5, "break-record-failure"),
        ("WARN", str(record), 7, "break-record-failure"),
        ("WARN", "library_loan/tests/test_loan.py", 8, "break-record-missing"),
    }
    without = _gate("--worktree", repo)
    assert not {hit for hit in _hits(without) if hit[3] in BREAK_RULES}


# The outputs

def test_the_json_holds_the_verdict_and_what_it_was_reached_on(repo):
    base = _git(repo, "rev-parse", "HEAD")
    _write(repo, "library_loan/models/fee.py", "# ---- fee\n# the fee used to be daily\n")
    out = repo.parent / "new" / "folder" / "gate.json"
    proc = _gate("--worktree", repo, "--out", out)
    data = json.loads(out.read_text(encoding="utf-8"))
    assert set(data) == {"schema", "worktree", "base", "diff", "paths", "added_lines", "verdict", "block", "warn"}
    assert data["paths"] is None and data["added_lines"] == 2
    assert data["schema"] == "convention-gate/1" and data["verdict"] == "BLOCK" and proc.returncode == 1
    assert Path(data["worktree"]).samefile(repo) and Path(data["worktree"]).is_absolute()
    assert data["base"] == base and data["diff"] is None
    for key, line, rule in (("block", 1, "banner-comment"), ("warn", 2, "history-phrase")):
        (hit,) = data[key]
        assert set(hit) == {"file", "line", "rule", "message"} and hit["message"]
        assert (hit["file"], hit["line"], hit["rule"]) == ("library_loan/models/fee.py", line, rule)
    assert [path.name for path in out.parent.iterdir()] == ["gate.json"], "no temporary file is left"

    _commit(repo)
    assert _gate("--worktree", repo, "--base", data["base"]).returncode == 1, (
        "the recorded base reaches the same verdict after the work is committed")


def test_the_json_of_a_diff_names_the_diff_and_no_base(tmp_path):
    diff = _diff_file(tmp_path, {MODEL: ["value = 1"]})
    out = tmp_path / "gate.json"
    assert _gate("--diff", diff.name, "--out", out, cwd=tmp_path).returncode == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["verdict"] == "PASS" and data["block"] == [] and data["warn"] == []
    assert Path(data["diff"]).is_absolute() and Path(data["diff"]).samefile(diff)
    assert data["worktree"] is None and data["base"] is None


def _copied_gate(tmp_path, judgement):
    """The script in a plugin folder of its own, with this judgement file (None = no file)."""
    lib = tmp_path / "plugin" / "scripts" / "lib"
    lib.mkdir(parents=True)
    for name in ("convention_gate.py", "config_merge.py", "repo_facts.py", "paths.py"):
        shutil.copy(SCRIPTS / "lib" / name, lib / name)
    if judgement is not None:
        (lib.parent / "rules").mkdir()
        (lib.parent / "rules" / "convention-judgement.txt").write_text(judgement, encoding="utf-8")
    return lib / "convention_gate.py"


def test_the_items_left_to_judgement_follow_the_result_on_every_verdict(tmp_path):
    """A BLOCK adds one line of its own: what to do with a hit that stays."""
    script = _copied_gate(tmp_path, "- first item\n- second item\n")
    after = {}
    for verdict, line in (("PASS", "value = 1"), ("BLOCK", "# ---- fees")):
        out = _gate("--diff", _diff_file(tmp_path, {MODEL: [line]}), script=script).stdout.splitlines()
        after[verdict] = out[next(n for n, text in enumerate(out) if text.startswith("RESULT: " + verdict)) + 1:]
    assert after["PASS"][1:] == ["- first item", "- second item"]
    assert len(after["BLOCK"]) == len(after["PASS"]) + 1 and after["BLOCK"][1:] == after["PASS"]


def test_a_missing_judgement_file_prints_nothing_after_the_result(tmp_path):
    out = _gate("--diff", _diff_file(tmp_path, {MODEL: ["value = 1"]}), script=_copied_gate(tmp_path, None))
    assert out.returncode == 0 and out.stdout.splitlines() == ["RESULT: PASS"]


# Exit 2: no verdict

def _cannot_run(proc):
    assert proc.returncode == 2 and proc.stderr.strip()
    assert "RESULT:" not in proc.stdout


@pytest.mark.parametrize("args", [
    [], ["--diff", "missing.diff"], ["--diff", "prose.txt"], ["--diff", "empty.diff", "--base", "HEAD"],
    ["--diff", "empty.diff", "--whole", "x"], ["--diff", "empty.diff", "--break-record", "."],
    ["--diff", "empty.diff", "--worktree", "missing"], ["--diff", "empty.diff", "--out", "prose.txt/x.json"],
    ["--worktree", "missing"], ["--unknown"],
])
def test_bad_arguments_and_unreadable_input_are_no_verdict(tmp_path, args):
    (tmp_path / "empty.diff").write_text("")
    (tmp_path / "prose.txt").write_text("This is not a diff.\n")
    _cannot_run(_gate(*args, cwd=tmp_path))


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="the host has no named pipes")
def test_a_diff_that_is_no_regular_file_is_no_verdict(tmp_path):
    """A named pipe would hold the hand-back hook until its bound."""
    os.mkfifo(tmp_path / "pipe")
    _cannot_run(_gate("--diff", tmp_path / "pipe"))
    if Path("/dev/zero").exists():
        _cannot_run(_gate("--diff", "/dev/zero"))


def test_a_diff_over_the_size_bound_is_no_verdict(tmp_path):
    with open(tmp_path / "huge.diff", "wb") as fh:
        fh.write(_added(MODEL, ["value = 1"]).encode())
        fh.truncate(65 * 1024 * 1024)
    _cannot_run(_gate("--diff", tmp_path / "huge.diff"))


def _with_a_broken_part(tmp_path, statement, *args):
    """A run of the script with one of its functions replaced."""
    code = (f"import sys; sys.path.insert(0, {str(GATE.parent)!r}); import convention_gate as gate\n"
            f"def broken(*a, **k): raise RuntimeError('broken')\n{statement}\nsys.exit(gate.main(sys.argv[1:]))")
    return subprocess.run([sys.executable, "-c", code, *map(str, args)], capture_output=True, text=True, timeout=60)


def test_an_unexpected_error_is_no_verdict(tmp_path):
    """An uncaught error would exit 1, which means BLOCK."""
    diff = _diff_file(tmp_path, {MODEL: ["value = 1"]})
    _cannot_run(_with_a_broken_part(tmp_path, "gate.check = broken", "--diff", diff))


def test_a_file_whose_check_fails_is_named_and_the_others_are_judged(tmp_path):
    diff = _diff_file(tmp_path, {"library_loan/views/x.xml": ["<odoo/>"], MODEL: ["# ---- fees"]})
    proc = _with_a_broken_part(tmp_path, "gate.xml_units = broken", "--diff", diff)
    assert _lines_of(proc, "banner-comment") == {(MODEL, 1)}
    assert "library_loan/views/x.xml" in proc.stderr


def test_a_folder_outside_any_repository_is_no_verdict(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    (tmp_path / "plain").mkdir()
    _cannot_run(_gate("--worktree", tmp_path / "plain"))


@pytest.mark.parametrize("extra", [["--base", "no-such-rev"], ["--base=--output=x"],
                                   ["--whole", "missing"], ["--whole", ".."]])
def test_a_revision_or_path_the_repository_does_not_hold_is_no_verdict(repo, extra):
    _cannot_run(_gate("--worktree", repo, *extra))
