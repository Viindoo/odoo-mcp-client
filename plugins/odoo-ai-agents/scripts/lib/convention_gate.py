#!/usr/bin/env python3
"""convention_gate.py - the conventions of comments, docstrings and tests a script can decide,
checked on the lines a change adds (stdlib only).

Input, one of:
  convention_gate.py --diff FILE [--worktree DIR]
      A unified diff. DIR, when given, supplies whole files: a file that matches the diff is read
      whole, so a comment above a hunk and the imports of tests/__init__.py are seen.
  convention_gate.py --worktree DIR [--base REV]
      Everything that differs between REV (default HEAD) and the working tree of DIR's repository,
      committed or not, plus every untracked file as added. An untracked file beside a deleted one
      with nearly the same content is a rename. While a merge is in progress, a hit on a line the
      merged-in commit already holds in the same file is left out and counted.
Options:
  --paths PATH ...      check these files and folders only
  --whole PATH ...      every line of the files under these paths counts as added (needs --worktree),
                        except for the rules on test code, which bind the lines the change adds
  --break-record FILE   check the break-check rows
                        `<test name> | <production file>:<line> | failed: <how> | restored`;
                        a file that does not exist holds no row
  --out FILE            write the verdict as JSON (schema convention-gate/1). `base` is the commit REV
                        named when the script ran, so a later run on the recorded values compares with
                        the same commit even when REV was a moving name such as HEAD; `paths` is the
                        --paths limit, or null; `added_lines` is the number of added lines checked.

Prints `[BLOCK|WARN] <file>:<line> <rule-id>: <message>` per hit, then `RESULT: PASS` or
`RESULT: BLOCK (<n> block, <m> warn)`, then what the reader still has to do: name the hits that stay,
and check the change against the items no script decides (rules/convention-judgement.txt).
Exit: 0 PASS (warnings included), 1 BLOCK, 2 cannot run (the reason on stderr).

A rule is BLOCK only when its measured precision is 95% or more; every other rule is WARN. Python,
JavaScript, XML and SCSS/CSS files are read; anything else, a third-party library directory, a
translation directory and a file with binary content are skipped. The lexers work line by line and
need no parsable file.

A case a test-code rule's contract keeps, and a kept res.users creation, carries a comment that names
it, on the statement or on the comment lines directly above it: such a line is no hit. Whether the
comment names a valid case is the reviewer's to judge.
"""
from __future__ import annotations

import argparse
import ast
import json
import keyword
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import warnings
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import config_merge  # noqa: E402  (atomic write)
import paths  # noqa: E402  (the state root, for a scratch copy of the index)
import repo_facts  # noqa: E402  (the repository-local git variables to drop)

SCHEMA = "convention-gate/1"
JUDGEMENT_FILE = os.path.join(os.path.dirname(HERE), "rules", "convention-judgement.txt")

# The one table of rules: id -> (tier, what to do).
RULES = {
    "sudo-reason": ("BLOCK", "Say why this sudo() is needed, in a comment on the statement or on the "
                             "lines directly above it."),
    "provenance-ref": ("BLOCK", "Remove the ticket, pull request or author reference; it belongs in "
                                "the commit message."),
    "banner-comment": ("BLOCK", "Remove the banner or separator comment."),
    "users-create": ("BLOCK", "Create the test user with new_test_user, not with create() on res.users."),
    "translate-in-test": ("BLOCK", "Write the literal string: a test never calls a translation function."),
    "test-raise-assertion": ("BLOCK", "Fail with self.fail or an assertion; give a call that must not happen "
                                      "a mock and assert it was not called."),
    "test-standin-raise": ("BLOCK", "Make the stand-in fail through the side_effect of a mock, not through a "
                                    "function that only raises."),
    "test-cache-reset": ("BLOCK", "Remove the cache reset: read the value directly after the code under test."),
    "history-phrase": ("WARN", "State what the code does; the before and after belong in the commit "
                               "message."),
    "tour-address": ("WARN", "Start the tour at the web client home, not at an action or record address."),
    "test-raises-regex": ("WARN", "Assert the exception type and the unchanged state, not the wording of "
                                  "the message."),
    "commented-code": ("WARN", "Delete the commented-out code."),
    "commit-reason": ("WARN", "Say why this cr.commit() is needed, in a comment on the line or directly "
                              "above it."),
    "test-registered": ("WARN", "Import this test file in tests/__init__.py, or it never runs."),
    "docstring-style": ("WARN", "Write this docstring section as rst fields (:param x:, :return:, "
                                ":raises X:)."),
    "unshippable-ref": ("WARN", "Remove the reference to a document or path the module does not ship."),
    "test-translated-compare": ("WARN", "Compare with a technical value, not with translated text."),
    "tracker-id": ("WARN", "Replace the requirement, plan or review id with the rule it stands for."),
    "break-record-target": ("WARN", "Break the production code the test guards, not a test file."),
    "break-record-failure": ("WARN", "State in the third field how the test failed: `failed: <how>`."),
    "break-record-missing": ("WARN", "Break the rule this test guards and add its row to the break record."),
}
# These bind the lines a change adds, whatever --whole says.
ADDED_LINES_ONLY = {"translate-in-test", "test-raise-assertion", "test-standin-raise", "test-cache-reset"}
HITS_THAT_STAY = ("A hit on a line your change did not write, or on a case the rule's contract keeps, is named in "
                  "the report with its reason.")
JUDGEMENT_HEADER = "Check the change against each of these items yourself; no script decides them:"
TESTS_IN_ROOT = "Remove the import of tests from the module's __init__.py."

SKIP_PATH = re.compile(r"(^|/)(static/lib|i18n|node_modules)/|\.min\.(js|css)$")
KINDS = {".py": "py", ".js": "js", ".xml": "xml", ".scss": "scss", ".css": "scss"}
# A prose rule reads this much of one line; the rest of a longer line is generated data.
MAX_PROSE = 2000
MAX_DIFF_BYTES = 64 * 1024 * 1024


class CannotRun(Exception):
    """The gate has no verdict; the message says why."""


# The change: files, hunks, whole files

def kind_of(path):
    return None if SKIP_PATH.search(path) else KINDS.get(os.path.splitext(path)[1])


_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "a": "\a", "b": "\b", "f": "\f", "v": "\v"}


def _unquote(path):
    """The path of a diff header, without the quoting git gives a name with special characters."""
    if not (len(path) > 1 and path[0] == path[-1] == '"'):
        return path
    raw = re.sub(rb"\\([0-7]{3}|.)", lambda m: bytes([int(m.group(1), 8) & 255])
                 if len(m.group(1)) == 3 else
                 _ESCAPES.get(m.group(1).decode("latin-1"), m.group(1).decode("latin-1")).encode("latin-1"),
                 path[1:-1].encode("utf-8", "surrogateescape"))
    return raw.decode("utf-8", "replace")


def parse_diff(text):
    """[{'path', 'new', 'hunks': [[(line number, text, added), ...]], 'removed': [text, ...]}] of a
    unified diff."""
    files, cur, hunk = [], None, None
    old_left = new_left = lineno = 0
    created = False
    for raw in text.split("\n"):
        if hunk is not None and (old_left > 0 or new_left > 0):
            tag, body = raw[:1], raw[1:].rstrip("\r")
            if tag == "+":
                hunk.append((lineno, body, True))
                lineno += 1
                new_left -= 1
                continue
            if tag == "-":
                if cur is not None:
                    cur["removed"].append(body)
                old_left -= 1
                continue
            if tag == " " or raw in ("", "\r"):
                hunk.append((lineno, body, False))
                lineno += 1
                old_left -= 1
                new_left -= 1
                continue
            if tag == "\\":
                continue
            hunk = None
        if raw.startswith("diff --git "):
            cur, hunk, created = None, None, False
        elif raw.startswith("rename to "):
            # A moved file is new at its path; its entry is reused when the move also edits it.
            cur = {"path": _unquote(raw[10:].strip()), "new": True, "moved": True, "hunks": [], "removed": []}
            files.append(cur)
        elif raw.startswith("--- "):
            created = raw[4:].startswith("/dev/null")
        elif raw.startswith("+++ "):
            path = raw[4:].split("\t")[0].strip()
            if path == "/dev/null":
                cur = None
                continue
            path = re.sub(r"^[bw]/", "", _unquote(path))
            if cur is None or cur["path"] != path:
                cur = {"path": path, "new": created, "hunks": [], "removed": []}
                files.append(cur)
        elif raw.startswith("@@") and cur is not None:
            m = re.match(r"@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", raw)
            if not m:
                continue
            old_left = int(m.group(1)) if m.group(1) is not None else 1
            lineno = int(m.group(2))
            new_left = int(m.group(3)) if m.group(3) is not None else 1
            hunk = []
            cur["hunks"].append(hunk)
    return files


def read_lines(path):
    """The lines of a text file, or None when it is missing, not a regular file, or binary."""
    if os.path.islink(path) or not os.path.isfile(path):
        return None
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except OSError:
        return None
    if b"\0" in raw:
        return None
    lines = [line.rstrip("\r") for line in raw.decode("utf-8", "replace").split("\n")]
    if lines and not lines[-1]:
        lines.pop()
    return lines


def wholly_added(worktree, path):
    """The entry of a file every line of which counts as added, or None when it holds no text."""
    lines = read_lines(os.path.join(worktree, path))
    if lines is None:
        return None
    return {"path": path, "new": True, "hunks": [[(n, body, True) for n, body in enumerate(lines, 1)]],
            "removed": []}


def segments(change, worktree):
    """(the new side of a file, whether it is the whole file): the worktree file when it matches the
    diff, else the hunks."""
    hunks = [hunk for hunk in change["hunks"] if hunk]
    if worktree and hunks:
        lines = read_lines(os.path.join(worktree, change["path"]))
        if lines is not None:
            added, matches = set(), True
            for hunk in hunks:
                for number, body, is_added in hunk:
                    if not 1 <= number <= len(lines) or lines[number - 1] != body:
                        matches = False
                    if is_added:
                        added.add(number)
            if matches:
                return [[(n, body, n in added) for n, body in enumerate(lines, 1)]], True
    return hunks, change["new"] and not change.get("moved")


class Repository:
    """The working tree the gate reads through git. Nothing in the repository is written."""

    def __init__(self, directory):
        self.env = dict(os.environ)
        for name in repo_facts._local_env_vars():
            self.env.pop(name, None)
        self.env.update({"GIT_OPTIONAL_LOCKS": "0", "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C"})
        self.scratch = None
        self.unlisted = set()  # the untracked files, which no `git diff` against a commit shows
        self.top = directory
        self.top = os.fsdecode(self.git("rev-parse", "--show-toplevel")).rstrip("\n")

    def close(self):
        if self.scratch:
            shutil.rmtree(self.scratch, ignore_errors=True)

    def git(self, *args, stdin=b"", answers=(0,)):
        command = ["git", "-c", "core.fsmonitor=false", "-c", "core.quotepath=off"]
        try:
            proc = subprocess.run(command + list(args), cwd=self.top, env=self.env, input=stdin,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        except OSError as exc:
            raise CannotRun("git cannot run in %s: %s" % (self.top, exc)) from None
        if proc.returncode not in answers:
            detail = proc.stderr.decode("utf-8", "replace").strip().split("\n")[0]
            raise CannotRun("git %s failed in %s: %s" % (args[0], self.top, detail or "no detail given"))
        return proc.stdout

    def commit(self, rev):
        if rev.startswith("-"):
            raise CannotRun("--base %s is not a revision" % rev)
        return self.git("rev-parse", "--verify", rev + "^{commit}").decode("ascii", "replace").strip()

    def tracker(self):
        """`owner/` of the repository's own GitHub address, or None."""
        url = self.git("config", "--get", "remote.origin.url", answers=(0, 1)).decode("utf-8", "replace")
        found = re.search(r"github\.com[:/]+([\w.-]+/)", url)
        return found.group(1).lower() if found else None

    def diff(self, commit, *options):
        """The changes between a commit and the working tree."""
        text = self.git("diff", "--no-color", "--no-ext-diff", "--no-textconv", "--submodule=short",
                        "--src-prefix=a/", "--dst-prefix=b/", "--unified=3", *options)
        return text.decode("utf-8", "replace")

    def changes(self, commit):
        text = self.diff(commit, "-M", commit, "--")
        untracked = [os.fsdecode(raw) for raw in
                     self.git("ls-files", "--others", "--exclude-standard", "-z").split(b"\0")]
        untracked = [path for path in untracked if path and kind_of(path)
                     and read_lines(os.path.join(self.top, path)) is not None]
        if untracked and re.search(r"^\+\+\+ /dev/null$", text, re.M):
            # Git pairs a deleted file with a renamed one only when it knows both.
            self._list_in_a_scratch_index(untracked)
            return parse_diff(self.diff(commit, "-M", commit, "--"))
        self.unlisted = set(untracked)
        return parse_diff(text) + [wholly_added(self.top, path) for path in untracked]

    def _list_in_a_scratch_index(self, untracked):
        """Work from a copy of the index that also lists the untracked files; the repository's own index
        and object store stay as they are."""
        index = os.path.join(self.top, os.fsdecode(self.git("rev-parse", "--git-path", "index")).rstrip("\n"))
        folder = os.path.join(paths.state_root(), "scratch", "convention-gate.%d" % os.getpid())
        try:
            os.makedirs(folder, exist_ok=True)
            self.scratch = folder
            copy = os.path.join(folder, "index")
            if os.path.isfile(index):
                shutil.copyfile(index, copy)
        except OSError as exc:
            raise CannotRun("no scratch copy of the index can be made: %s" % exc) from None
        self.env["GIT_INDEX_FILE"] = copy
        empty = self.git("hash-object", "--stdin")
        entry = b"100644 " + empty.strip() + b"\t"
        self.git("update-index", "-z", "--index-info",
                 stdin=b"".join(entry + os.fsencode(path) + b"\0" for path in untracked))

    def merged_commits(self):
        """The commits a merge in progress brings in; none when no merge is in progress."""
        head = os.path.join(self.top, os.fsdecode(self.git("rev-parse", "--git-path", "MERGE_HEAD")).rstrip("\n"))
        try:
            with open(head, encoding="ascii") as fh:
                return fh.read().split()
        except (OSError, UnicodeDecodeError):
            return []

    def lines_not_in(self, commit, files):
        """{file: the line numbers of the working tree that the commit does not hold in that file}. A line
        the change only moved inside the file is one the commit holds."""
        written = {}
        for start in range(0, len(files), 200):
            limit = [":(literal)" + path for path in files[start:start + 200]]
            for change in parse_diff(self.diff(commit, "--no-renames", commit, "--", *limit)):
                moved = Counter(text.strip() for text in change["removed"])
                numbers = written.setdefault(change["path"], set())
                for number, body, added in (line for hunk in change["hunks"] for line in hunk):
                    if added and moved[body.strip()] > 0:
                        moved[body.strip()] -= 1
                    elif added:
                        numbers.add(number)
        return written


def inside(worktree, given, option):
    """A path of the command line, absolute or relative to the worktree, as the path from its top."""
    if worktree:
        root = os.path.realpath(worktree)
        full = os.path.normpath(os.path.join(root, given))
        full = os.path.join(os.path.realpath(os.path.dirname(full)), os.path.basename(full))
        path = os.path.relpath(full, root).replace(os.sep, "/")
    elif os.path.isabs(given):
        raise CannotRun("%s %s needs --worktree: the diff names relative paths" % (option, given))
    else:
        path = os.path.normpath(given).replace(os.sep, "/")
    if path == ".." or path.startswith("../"):
        raise CannotRun("%s %s is outside the worktree" % (option, given))
    return path


def under(path, limits):
    return limits is None or any(limit == "." or path == limit or path.startswith(limit + "/") for limit in limits)


def whole_changes(worktree, given_paths):
    """The files under `given_paths` as wholly added."""
    root = os.path.realpath(worktree)
    found = {}
    for given in given_paths:
        start = os.path.join(root, inside(worktree, given, "--whole"))
        if os.path.isfile(start):
            names = [start]
        elif os.path.isdir(start):
            names = []
            for folder, subdirs, files in os.walk(start):
                subdirs[:] = sorted(d for d in subdirs if d not in (".git", "node_modules", "__pycache__"))
                names += [os.path.join(folder, name) for name in sorted(files)]
        else:
            raise CannotRun("--whole %s does not exist" % given)
        for name in names:
            path = os.path.relpath(name, root).replace(os.sep, "/")
            change = wholly_added(root, path) if kind_of(path) else None
            if change:
                found[path] = change
    return found


# Lexers: comments, docstrings, user-visible strings

class Unit:
    """One line of prose: a comment, a docstring line or a user-visible string."""

    __slots__ = ("line", "kind", "text", "added")

    def __init__(self, line, kind, text, added):
        self.line, self.kind, self.text, self.added = line, kind, text[:MAX_PROSE], added


def _starts_inside_docstring(segment):
    """Whether a hunk that starts below line 1 begins inside a triple-quoted string."""
    for index, (_n, body, _a) in enumerate(segment):
        if '"""' not in body:
            continue
        stripped = body.strip()
        if stripped == '"""':
            following = next((b.strip() for _m, b, _c in segment[index + 1:] if b.strip()), "")
            return bool(re.match(r"(def |class |@|return\b|self[.\[]|if |for |with |try:|raise "
                                 r"|\w+(\.\w+)* = |\w+(\.\w+)*\()", following))
        return (stripped.endswith('"""') and stripped.count('"""') == 1
                and not re.search(r'[=(\[{,:+%]\s*[rbuf]*"""', stripped)
                and not re.match(r'[rbuf]*"""', stripped))
    return False


class PyLine:
    __slots__ = ("number", "text", "added", "code", "comment", "starts", "stmt", "strings")

    def __init__(self, number, text, added):
        self.number, self.text, self.added = number, text, added
        self.code, self.comment, self.starts, self.stmt = "", None, False, 0
        self.strings = []

    @property
    def source(self):
        """The line without its comment."""
        return self.text if self.comment is None else self.text[:len(self.text) - len(self.comment) - 1]


def lex_python(segment):
    """The lines of a fragment split into code, comment and strings, and grouped into logical
    statements. A string literal is a pair of double quotes in `code`."""
    lines = [PyLine(*item) for item in segment]
    inside = bool(segment) and segment[0][0] > 1 and _starts_inside_docstring(segment)
    quote = '"""' if inside else None
    docstring = inside
    depth, stmt, continued = 0, 0, False
    for line in lines:
        text, i, code = line.text, 0, []
        if quote is None and depth == 0 and not continued:
            stmt += 1
            line.starts = True
        line.stmt = stmt
        buf = []
        before = ""
        while i < len(text):
            if quote:
                if text[i] == "\\":
                    buf.append(text[i:i + 2])
                    i += 2
                    continue
                if text.startswith(quote, i):
                    line.strings.append(("".join(buf), docstring, before))
                    buf = []
                    i += len(quote)
                    quote = None
                    code.append('"')
                    continue
                buf.append(text[i])
                i += 1
                continue
            char = text[i]
            if char == "#":
                line.comment = text[i + 1:]
                break
            if char in "\"'":
                quote = char * 3 if text.startswith(char * 3, i) else char
                before = "".join(code[-40:])
                docstring = (len(quote) == 3 and depth == 0 and line.starts
                             and re.fullmatch(r"\s*[rbuRBU]*", "".join(code)) is not None)
                code.append('"')
                i += len(quote)
                continue
            if char in "([{":
                depth += 1
            elif char in ")]}":
                depth = max(0, depth - 1)
            code.append(char)
            i += 1
        if quote:
            line.strings.append(("".join(buf), docstring, before))
            if len(quote) == 1 and not text.endswith("\\"):
                quote = None
        line.code = "".join(code)
        continued = line.code.rstrip().endswith("\\")
    return lines


USER_STRING_PY = re.compile(
    r"(\b(string|help|placeholder|confirm|group_expand_label)\s*=\s*[(]*$)|"
    r"((\b_|\b_lt|env\._|\b(UserError|ValidationError|AccessError|RedirectWarning))\s*\(\s*$)")


def python_units(lines):
    units, opener = [], ""
    for line in lines:
        if line.comment is not None:
            units.append(Unit(line.number, "comment", line.comment, line.added))
        for content, is_doc, before in line.strings:
            if is_doc:
                units.append(Unit(line.number, "docstring", content, line.added))
            elif USER_STRING_PY.search((before if before.strip() else opener).rstrip()):
                units.append(Unit(line.number, "string", content, line.added))
        if line.code.strip():
            opener = line.code[-40:] if line.code.rstrip().endswith(("(", "=")) else ""
    return units


class CLine:
    __slots__ = ("number", "text", "added", "code", "comment", "terms")

    def __init__(self, number, text, added):
        self.number, self.text, self.added = number, text, added
        self.code, self.comment, self.terms = "", None, []


_REGEX_BEFORE = re.compile(r"(^|[(,=:\[!&|?{};+\-*%~^<>]|\b(return|typeof|case|in|of|delete|void|throw|new|else|do))\s*$")
_REGEX = re.compile(r"/(?:[^/\\\[]|\\.|\[(?:[^\]\\]|\\.)*\])+/")
_TERM_CALL = re.compile(r"\b_l?t\(\s*$")


def lex_c_like(segment, script):
    """The lines of JavaScript (`script`) or SCSS split into code, comment and translated terms. A string,
    a template literal and a regular expression are empty in `code`; a `${...}` is code."""
    lines = [CLine(*item) for item in segment]
    block = bool(segment) and segment[0][0] > 1 and re.match(r"\s*\*(\s|/|$)", segment[0][1]) is not None
    # One entry per open template literal: None inside its text, else the open braces of its `${...}`.
    templates = []
    for line in lines:
        text, i, code, comments = line.text, 0, [], []
        while i < len(text):
            if block:
                end = text.find("*/", i)
                comments.append(text[i:len(text) if end < 0 else end].lstrip(" *"))
                if end < 0:
                    break
                block, i = False, end + 2
                continue
            if templates and templates[-1] is None:
                if text[i] == "\\":
                    i += 2
                elif text[i] == "`":
                    templates.pop()
                    code.append('"')
                    i += 1
                elif text.startswith("${", i):
                    templates[-1] = 0
                    code.append(" ")
                    i += 2
                else:
                    i += 1
                continue
            char = text[i]
            if char in "\"'" or (char == "`" and script):
                end = i + 1
                while end < len(text) and text[end] != char:
                    end += 2 if text[end] == "\\" else 1
                if _TERM_CALL.search("".join(code[-40:])):
                    line.terms.append(text[i + 1:end])
                code.append('"')
                if char == "`":
                    templates.append(None)
                    i += 1
                else:
                    code.append('"')
                    i = end + 1
                continue
            if text.startswith("//", i) and (i == 0 or text[i - 1] != ":"):
                comments.append(text[i + 2:])
                break
            if text.startswith("/*", i):
                block, i = True, i + 2
                continue
            if char == "/" and script and _REGEX_BEFORE.search("".join(code[-20:])):
                found = _REGEX.match(text, i)
                if found:
                    code.append("0")
                    i = found.end()
                    continue
            if templates and char in "{}":
                if char == "}" and templates[-1] == 0:
                    templates[-1] = None
                    code.append(" ")
                    i += 1
                    continue
                templates[-1] += 1 if char == "{" else -1
            code.append(char)
            i += 1
        line.code = "".join(code)
        line.comment = " ".join(comments) if comments else None
    return lines


def c_like_units(lines):
    units = []
    for line in lines:
        units += [Unit(line.number, "string", term, line.added) for term in line.terms]
        if line.comment is not None:
            units.append(Unit(line.number, "comment", line.comment, line.added))
    return units


XML_ATTR = re.compile(r'\b(string|help|placeholder|title|confirm|sum|alt|aria-label|data-tooltip)\s*=\s*"([^"]*)"')
XML_TEXT = re.compile(r">([^<>]+)<")


def xml_units(segment):
    units, comment = [], False
    if segment and segment[0][0] > 1:
        for _n, text, _a in segment:
            if "-->" in text and "<!--" not in text.split("-->")[0]:
                comment = True
                break
            if "<!--" in text:
                break
    for number, text, added in segment:
        rest = text
        while rest:
            if comment:
                end = rest.find("-->")
                units.append(Unit(number, "comment", rest if end < 0 else rest[:end], added))
                if end < 0:
                    break
                comment, rest = False, rest[end + 3:]
                continue
            start = rest.find("<!--")
            markup = rest if start < 0 else rest[:start]
            for match in XML_ATTR.finditer(markup):
                units.append(Unit(number, "string", match.group(2), added))
            for match in XML_TEXT.finditer(markup):
                if re.search(r"[A-Za-z]", match.group(1)):
                    units.append(Unit(number, "string", match.group(1), added))
            if start < 0:
                break
            comment, rest = True, rest[start + 4:]
    return units


# Rules: each yields (line number, rule id)

# Folders of a module that hold product code, however a file in them is named.
PRODUCT_FOLDER = re.compile(r"(^|/)(models|controllers|wizards?|reports?|populate)/")


def is_test(path):
    if re.search(r"(^|/)tests?/|\.test\.js$", path):
        return True
    return re.search(r"(^|/)test_[^/]*\.py$", path) is not None and not PRODUCT_FOLDER.search(path)


def in_test_module(path):
    """Whether the file belongs to a module that only serves tests."""
    return re.search(r"(^|/)test_\w+/", path) is not None


def is_test_or_tour(path):
    return is_test(path) or re.search(r"(^|/)tours?/|_tour\.js$", path) is not None


# A lint or typing directive, with the codes it names. What follows it may still be a reason.
DIRECTIVE = re.compile(
    r"^\s*!?\s*(noqa(\s*:\s*[A-Z]+\d+(\s*,\s*[A-Z]+\d+)*)?|pylint\s*:\s*[\w-]+(\s*=\s*[\w-]+(\s*,\s*[\w-]+)*)?"
    r"|type\s*:\s*[\w.]+(\[[^\]]*\])?|nosec(\s+B\d+)*|flake8\s*:\s*\w+|pragma\s*:?\s*no\s+\w+|(en)?coding\s*[:=]\s*[\w-]+)",
    re.I)


def is_reason(comment):
    """Whether a comment says something: a directive alone, or a section title, does not."""
    return (comment is not None and not SECTION_TITLE.search(comment)
            and re.search(r"[^\W\d_]{3}", DIRECTIVE.sub("", comment)) is not None)


def reason_above(lines, index, first_line_seen):
    """Whether the comment-only lines ending just above `lines[index]` give a reason. None when the
    fragment starts below line 1 and no line above it is known: nothing can be decided."""
    while index > 0:
        index -= 1
        above = lines[index]
        if above.code.strip() or above.comment is None or getattr(above, "strings", None):
            return False
        if is_reason(above.comment):
            return True
    return False if first_line_seen else None


class Reasons:
    """Which statements of a Python fragment carry a reason comment."""

    def __init__(self, lines, first_line_seen):
        self.lines, self.first_line_seen = lines, first_line_seen
        self.first, self.inline = {}, set()
        for index, line in enumerate(lines):
            self.first.setdefault(line.stmt, index)
            if is_reason(line.comment):
                self.inline.add(line.stmt)

    def of(self, stmt):
        """True or False; None when the lines above the statement are out of sight."""
        return stmt in self.inline or reason_above(self.lines, self.first[stmt], self.first_line_seen)

    def missing(self, pattern):
        """The added lines whose code matches `pattern` in a statement without a reason."""
        for line in self.lines:
            if line.added and pattern.search(line.code) and self.of(line.stmt) is False:
                yield line


# sudo() raises rights; sudo(<user>) acts as that user and sudo(<flag>) keeps what the flag says.
SUDO = re.compile(r"\.sudo\(\s*((flag\s*=\s*)?True|SUPERUSER_ID)?\s*\)")


def rule_sudo(path, reasons):
    if not is_test_or_tour(path) and not in_test_module(path):
        for line in reasons.missing(SUDO):
            yield line.number, "sudo-reason"


def rule_commit(lines, first_line_seen):
    for index, line in enumerate(lines):
        if (line.added and re.search(r"\bcr\.commit\(\)", line.code) and not is_reason(line.comment)
                and reason_above(lines, index, first_line_seen) is False):
            yield line.number, "commit-reason"


_PREFIXES = r"(?:AC|BR|FR|NFR|UC|US|NJ|WU|FX|FU|BUG|OQ|DEC|REQ|SC|TC|AT|BT|GAP|RK|TR|WI|SG|PS|DEF|CR|NB)"
TRACKER = re.compile(
    r"(?<![\w./-])(?:%s-\d+[a-z]?|R\d{1,2}-\d{1,3}|NJ-[A-Z]|[A-Z]-\d{1,3}[a-z]?"
    r"|%s-[A-Z]{1,2}\d{1,2}-\d+|[RU]\d{1,2}-\d{1,3}|(?:AC|BR|WU)\d{1,2}[a-z]?|S\d+\.\d+)(?![\w-])"
    r"|(?i:\bdecision \d+|\blead decision\b|\boracle [a-z0-9]+(?:-[a-z0-9]+){2,})" % (_PREFIXES, _PREFIXES))
ACCOUNTING_PERIOD = re.compile(r"^N-\d$")
XML_ID = re.compile(r"""\bid\s*=\s*["']([\w.-]+)["']""")


def _is_code_name(label, xml_ids):
    """Whether an xml id of the file carries the label: its letters, then its number."""
    parts = re.match(r"^([A-Za-z]+)-?0*(\d+)$", label)
    if not parts:
        return False
    carried = re.compile(r"(?<![a-z])%s[_.-]?0*%s(?!\d)" % (parts.group(1).lower(), parts.group(2)))
    return any(carried.search(xml_id) for xml_id in xml_ids)


def rule_tracker(units, xml_ids):
    for unit in units:
        if not unit.added:
            continue
        labels = (m.group(0) for m in TRACKER.finditer(unit.text))
        if any(not ACCOUNTING_PERIOD.match(label) and not _is_code_name(label, xml_ids) for label in labels):
            yield unit.line, "tracker-id"


HISTORY_PHRASE = re.compile(
    r"\b(used to be|before the fix|after the fix|the old code|refactored from|introduced by this (change|commit|fix)|"
    r"as (requested|asked) (in|by) (the )?review|pre-?existing (bug|gap|issue|typo|behaviou?r))\b", re.I)
DOC_SECTION = re.compile(r"^\s*(Args|Arguments|Returns|Raises|Yields|Parameters)\s*:\s*$")
UNSHIPPABLE = re.compile(
    r"\.odoo-ai\b"
    r"|(?<![\w}])/(home|Users)/[\w.-]+"
    r"|\bworktrees?/"
    r"|\b(worklog|run-notes|plan|review|r[123]-findings|scenarios|recon|impact-map|break-record)[\w-]*\.md\b"
    r"|[\w.-]+-(srs|design)\.md\b|\b_master[\w-]*\.md\b"
    r"|\b[0-9a-f]{12}\b(?=[/ ])|\brun id\b|\bRUN_ID\b"
    r"|§\s*\d|\bSRS\b|\b(design|TDD) (doc\b|§)|\b(see|per) (the )?(design|spec|SRS|README)\b|\bworklog\b"
    r"|\bREADME\b|\bdoc/[\w./-]+\.rst\b")
# The number of a ticket or pull request, said to be one. A bare `#1234` is as often a document number
# or a colour, and an address on GitHub is the change's own only in the repository's own organization.
PROVENANCE = re.compile(
    r"\b(?i:ticket|issue|task|bug|helpdesk|opw|pull request|PR)\s*(?i:no\.?\s*|number\s*)?#\d{2,}\b"
    r"|\b(?:PR|pull request) \d{2,}\b(?!\.\d)")
GITHUB_REF = re.compile(r"github\.com/([\w.-]+/)[^ )/]+/(?:pull|issues)/\d+", re.I)
SECTION_TITLE = re.compile(r"^[\s#/*]*(?:([-=#~])\1{3,}|\*{4,}(?![\w*]))")
_TRAILING_RUN = re.compile(r"(?:([-=~#])\1{5,}|(?<![^\s])\*{6,})\s*$")


def is_banner(comment):
    """Whether a comment is a separator or a section title. A table rule, a drawing and a masked value
    carry information."""
    if re.search(r"[|<>+]", comment) or re.match(r"^\s*[-=~]{2,}(\s+[-=~]{2,})+\s*$", comment):
        return False
    return SECTION_TITLE.search(comment) is not None or _TRAILING_RUN.search(comment) is not None


def rule_prose(units, tracker):
    for unit in units:
        if not unit.added:
            continue
        if UNSHIPPABLE.search(unit.text):
            yield unit.line, "unshippable-ref"
        if unit.kind == "string":
            continue
        if HISTORY_PHRASE.search(unit.text):
            yield unit.line, "history-phrase"
        if PROVENANCE.search(unit.text) or any(
                match.group(1).lower() == tracker for match in GITHUB_REF.finditer(unit.text)):
            yield unit.line, "provenance-ref"
        if unit.kind == "comment" and is_banner(unit.text):
            yield unit.line, "banner-comment"
        if unit.kind == "docstring" and DOC_SECTION.match(unit.text):
            yield unit.line, "docstring-style"


def _parse(source):
    """The syntax tree of a fragment, or None when it is not Python."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return ast.parse(source)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None


_CODE_NODES = (ast.Assign, ast.AugAssign, ast.Import, ast.ImportFrom, ast.Return, ast.Raise, ast.Assert,
               ast.Delete, ast.FunctionDef, ast.ClassDef, ast.If, ast.For)


def rule_commented_code(units):
    for unit in units:
        text = unit.text.strip()
        if (not unit.added or unit.kind != "comment"
                or not re.search(r"[=(\[]|^(import|from|return|raise|def|class) ", text)):
            continue
        tree = _parse(text[:-1] + ":\n pass" if text.endswith(":") else text)
        node = tree.body[0] if tree is not None and tree.body else None
        # `codes (main, origin)` is a caption: a call has no space before its parenthesis.
        is_call = (isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
                   and not re.match(r"[\w.]+\s+\(", text))
        if isinstance(node, _CODE_NODES) or is_call:
            yield unit.line, "commented-code"


# `_(` or `_lt(` by its name, `env._(` on any receiver, with a literal (or a line break) as its argument.
PY_TRANSLATION = re.compile(r'(?:(?<![\w.])(?:_|_lt)|(?<!\w)env\._)\(\s*("|$)')
JS_TRANSLATION = re.compile(r"(?<![\w.$])_l?t\(\s*['\"`]")


def rule_translate_py(reasons, product_code):
    for line in reasons.missing(PY_TRANSLATION):
        if line.stmt not in product_code:
            yield line.number, "translate-in-test"


_GOES_ON = re.compile(r"([(\[,=+?:.]|&&|\|\||=>)\s*$")


def rule_translate_js(lines, first_line_seen):
    for index, line in enumerate(lines):
        if not line.added or not JS_TRANSLATION.search(line.code):
            continue
        # A comment on any line of the statement up to the call counts, as in Python.
        start, reasoned = index, is_reason(line.comment)
        while start > 0 and _GOES_ON.search(lines[start - 1].code):
            start -= 1
            reasoned = reasoned or is_reason(lines[start].comment)
        if not reasoned and reason_above(lines, start, first_line_seen) is False:
            yield line.number, "translate-in-test"


# The structure of a test file, read from indentation so that a hunk and an unfinished file have one.
class Statement:
    """A logical statement, with the headers (class, def, if, with, ...) it sits under."""

    __slots__ = ("stmt", "line", "indent", "code", "parents", "decorated")

    def __init__(self, stmt, first, code, parents, decorated):
        self.stmt, self.line, self.code, self.parents, self.decorated = stmt, first, code, parents, decorated
        self.indent = len(first.text.expandtabs()) - len(first.text.expandtabs().lstrip())


_HEADER = re.compile(r"(async |def |class |if |elif |else\b|for |while |with |try\b|except\b|finally\b|match |case )")
_DEF = re.compile(r"(?:async )?def (\w+)\s*\(")
_CLASS = re.compile(r"class (\w+)\s*(?:\((.*)\))?\s*:")


def statements_of(lines):
    grouped = {}
    for line in lines:
        if line.code.strip() or line.stmt in grouped:
            grouped.setdefault(line.stmt, []).append(line)
    found, stack, decorated = [], [], False
    for stmt, group in grouped.items():
        code = " ".join(line.code.strip() for line in group).strip()
        item = Statement(stmt, group[0], code, (), decorated)
        while stack and stack[-1].indent >= item.indent:
            stack.pop()
        item.parents = tuple(stack)
        found.append(item)
        if _HEADER.match(code):
            stack.append(item)
        decorated = (code.startswith("@")
                     and (decorated or not re.match(r"@(classmethod|staticmethod|property|api\.\w+(\(.*\))?)$", code)))
    return found


def _declares_model(header):
    match = _CLASS.match(header.code)
    return bool(match) and any(re.search(r"(^|\.)(Model|TransientModel|AbstractModel|osv|osv_memory)$", base.strip())
                               for base in (match.group(2) or "").split(","))


def _is_test_class(header):
    match = _CLASS.match(header.code)
    return bool(match) and (match.group(1).startswith("Test") or any(
        re.search(r"Case$|Common|Test|Tour", base.strip()) for base in (match.group(2) or "").split(",")))


def product_statements(path, statements):
    """The statements of a test file that are product code: the models a test module declares."""
    everything = PRODUCT_FOLDER.search(path) is not None and not re.search(r"(^|/)tests?/", path)
    return {item.stmt for item in statements
            if everything or any(_declares_model(header) for header in item.parents + (item,))}


RAISE = re.compile(r"raise\s+([\w.]+)")


def rule_raise_assertion(statements, product_code, reasons):
    for item in statements:
        found = RAISE.search(item.code) if re.match(r"raise\b|.*:\s*raise\b", item.code) else None
        if (found and found.group(1) == "AssertionError" and item.line.added and item.stmt not in product_code
                and not (_in_a_block(item) and reasons.of(item.stmt) is not False)):
            yield item.line.number, "test-raise-assertion"


def _in_a_block(item):
    """Whether the statement sits in a `with` or `try` block of its own function."""
    for header in reversed(item.parents):
        if re.match(r"(async )?with |try\b", header.code):
            return True
        if _DEF.match(header.code):
            return False
    return False


def _is_stand_in(item):
    """Whether a def takes the place of product code: a function inside a function, a function of the
    module, a method of a class that is no test class. A helper of a test class is not one."""
    owners = [header for header in item.parents if _CLASS.match(header.code) or _DEF.match(header.code)]
    if not owners:
        # At the depth of a method the owner is out of sight; deeper than that it is a function or a class
        # inside a function.
        return (item.indent == 0 and not _DEF.match(item.code).group(1).startswith("test")) or item.indent >= 8
    if any(_DEF.match(header.code) for header in owners):
        return True
    return not _is_test_class(owners[-1])


_ASSIGNS = re.compile(r"([\w.\[\]\"]+)\s*[-+|]?=(?!=)(.*)$")
_COLLECTS = re.compile(r"([\w.\[\]\"]+)\.(?:append|add)\(")


def _only_records(code, parameters):
    """Whether a statement of a stand-in only notes the call. One that changes or uses what it was given
    does work the test may need: a side_effect exception would lose it."""
    if re.match(r"(nonlocal|global) |[\"\s]+$", code):
        return True
    collects = _COLLECTS.match(code)
    if collects:
        return re.match(r"\w+", collects.group(1)).group(0) not in parameters
    assigns = _ASSIGNS.match(code)
    if not assigns or re.match(r"\w*", assigns.group(1)).group(0) in parameters:
        return False
    return not ("(" in assigns.group(2) and parameters & set(re.findall(r"(?<![\w.])\w+", assigns.group(2))))


def rule_stand_in_raise(statements, product_code, reasons, whole):
    handed_over = None
    for index, item in enumerate(statements):
        header = _DEF.match(item.code)
        if (not header or header.group(1) in ("__getattr__", "__getattribute__") or item.stmt in product_code
                or item.decorated or not _is_stand_in(item)):
            continue
        end = index + 1
        while end < len(statements) and statements[end].indent > item.indent:
            end += 1
        one_line = re.search(r"\).*:\s*(raise\b.*)$", item.code)
        if one_line:
            codes, last = [one_line.group(1)], item
        elif end > index + 1 and (whole or end < len(statements)):
            codes, last = [entry.code for entry in statements[index + 1:end]], statements[end - 1]
        else:
            continue
        found = RAISE.match(codes[-1])
        if not found or not last.line.added or found.group(1).split(".")[-1] in (
                "AssertionError", "SkipTest", "NotImplementedError"):
            continue
        parameters = set(re.findall(r"(?<![\w.=])\w+", item.code[header.end():item.code.rfind(")")]))
        if item.parents and _CLASS.match(item.parents[-1].code):
            parameters -= {"self", "cls"}  # the double itself
        if not all(_only_records(code, parameters) for code in codes[:-1]):
            continue
        if handed_over is None:
            handed_over = functions_handed_over(statements)
        scope = item.parents[-1].stmt if item.parents else None
        if (scope, header.group(1)) not in handed_over and not any(
                reasons.of(stmt) is not False for stmt in (last.stmt, item.stmt)):
            yield last.line.number, "test-standin-raise"


# A call that puts a function in the place of product code, or only carries it. Every other call that is
# given a function exercises it: a decorator, a context manager or a runner whose error handling is tested.
_INSTALLS = re.compile(
    r"(patch|mock|stub|fake|double|replace|setattr|side_effect)"
    r"|(^|\.)(type|dict|list|iter|partial|partialmethod|classmethod|staticmethod|property|MethodType|"
    r"SimpleNamespace|append|add|update|setdefault|insert|extend)$"
    r"|^(self|cls)\.(?!assert|add\w*Cleanup$)\w+$", re.I)


def functions_handed_over(statements):
    """{(statement of the enclosing header, name)} of the functions the test itself calls, or that a call
    exercises as a positional argument."""
    defined = {_DEF.match(item.code).group(1) for item in statements if _DEF.match(item.code)}
    handed = set()

    def note(item, name):
        handed.update((header.stmt, name) for header in item.parents)
        handed.add((None, name))

    for item in statements:
        if _DEF.match(item.code) or not defined.intersection(re.findall(r"\w+", item.code)):
            continue
        # The callee of every open bracket: "" for a grouping, a list or a dictionary.
        callees, chain, previous = [], "", ""
        for token in re.findall(r"\w+|\s+|.", item.code):
            if token.isspace():
                continue
            if token in "([{":
                if token == "(" and chain in defined:
                    note(item, chain)
                callees.append(chain if token == "(" else "")
                chain = ""
            elif token in ")]}":
                callee = callees.pop() if callees else ""
                chain = callee + "()" if token == ")" else callee + "[]"
            elif token == "." or re.match(r"\w", token):
                if token in defined and previous not in (".", "=") and callees:
                    callee = next((name for name in reversed(callees) if name), "")
                    if callee and not _INSTALLS.search(callee):
                        note(item, token)
                chain = (chain + token if token == "." or previous == "."
                         else "" if keyword.iskeyword(token) else token)
            else:
                chain = ""
            previous = token
    return handed


# The names that reset a cache of the ORM, the environment or the registry, one per spelling a series
# uses. Extend this list when a series adds one; clear(), reset() and invalidate() name too many other
# things to count on any receiver but the environment, the cursor and their transaction or cache.
CACHE_RESETS = (
    "invalidate_cache", "_invalidate_cache", "invalidate_all", "invalidate_model", "invalidate_recordset",
    "invalidate_field_data", "invalidate_ormcache", "invalidate_access_cache", "clear_access_cache",
    "clear_cache", "clear_caches", "clear_all_caches", "clear_upon_failure",
)
CACHE_RESET = re.compile(
    r"\.(?:%s)\(|\blazy_property\.reset_all\("
    r"|\b_?(?:env|cr)\.(?:(?:cr|cache|transaction)\.)*(?:clear|reset|invalidate)\(" % "|".join(CACHE_RESETS))


def rule_cache_reset(reasons, product_code):
    for line in reasons.missing(CACHE_RESET):
        if line.stmt not in product_code:
            yield line.number, "test-cache-reset"


def _is_prose(literal):
    return len(re.findall(r"[^\W\d_]{2,}", literal)) >= 2 and " " in literal.replace("\\s", " ").replace(".*", " ")


def _raises_patterns(statement):
    """The prose patterns an assertRaisesRegex statement expects."""
    source = "\n".join(item.text for item in statement).strip()
    tree = _parse(source + " pass" if source.startswith(("with ", "async with ")) and source.endswith(":") else source)
    for node in ast.walk(tree) if tree is not None else ():
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr.startswith("assertRaisesReg")):
            for arg in node.args[1:2]:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str) and _is_prose(arg.value):
                    yield arg.value


def rule_test_statements(lines):
    statements, spans, texts, length = {}, {}, [], 0
    for line in lines:
        statements.setdefault(line.stmt, []).append(line)
        for content, is_doc, _before in line.strings:
            if not is_doc:
                texts.append(content)
                spans[line.stmt] = (spans.get(line.stmt, (length,))[0], length + len(content))
                length += len(content) + 1
    everything = " ".join(texts)
    for stmt, statement in statements.items():
        added = next((item.number for item in statement if item.added), None)
        if added is None:
            continue
        # An assertion is short; a longer statement is a table of data.
        code = " ".join(item.code.strip() for item in statement[:100])[:MAX_PROSE]
        if re.search(r"\bassertRaisesRegexp?\(", code):
            # A text the test file itself raises or seeds elsewhere is data, not product wording.
            start, end = spans.get(stmt, (0, 0))
            if any(everything.find(text, 0, start) < 0 and everything.find(text, end) < 0
                   for text in _raises_patterns(statement)):
                yield added, "test-raises-regex"
        elif re.search(r'\bassert(Equal|In|NotIn|NotEqual)\([^#]*(?<![\w])(self\.env\._|env\._|_)\(\s*"', code):
            yield added, "test-translated-compare"


# create() called on res.users itself, through any chain of environment changes.
USERS_CREATE = re.compile(
    r"\[['\"]res\.users['\"]\](?:\.(?:sudo|with_\w+)\((?:[^()]|\([^()]*\))*\))*\.create\(")


def rule_users_create(lines, product_code, reasons):
    for line in lines:
        if (line.added and ".create(" in line.code and line.stmt not in product_code
                and USERS_CREATE.search(line.source) and reasons.of(line.stmt) is False):
            yield line.number, "users-create"


TOUR_ADDRESS = re.compile(
    r"(start_tour\(\s*(f?[\"'])|\burl\s*:\s*[\"'])/(web#[^\"']*\b(action|id|model)=|odoo/(action-|\w[\w.-]*/\d))")


def rule_tour_address(segment):
    for number, text, added in segment:
        if added and TOUR_ADDRESS.search(text):
            yield number, "tour-address"


def _tests_folder_owner(path):
    parts = path.split("/")
    return "/".join(parts[:-2]) if len(parts) >= 2 and parts[-2] == "tests" else None


def _tests_init(root, worktree, in_diff):
    """The text of a module's tests/__init__.py, or None when nothing can be decided."""
    init = (root + "/" if root else "") + "tests/__init__.py"
    if not worktree:
        return in_diff.get(init)
    folder = os.path.join(worktree, root)
    if not any(os.path.isfile(os.path.join(folder, name)) for name in ("__manifest__.py", "__openerp__.py")):
        return None
    return "\n".join(read_lines(os.path.join(worktree, init)) or [])


def rule_registered(changes, worktree):
    """(path, line, rule, message) of the test files that never run and of tests imported in production."""
    in_diff = {}
    for change in changes:
        # A moved __init__ shows only its edits, so its imports are unknown without the tree.
        if change["path"].endswith("tests/__init__.py") and not change.get("moved"):
            # A diff made of several commits names a file once per commit.
            in_diff[change["path"]] = in_diff.get(change["path"], "") + "\n" + "\n".join(
                body for hunk in change["hunks"] for _n, body, _a in hunk)
    for change in changes:
        path = change["path"]
        name = os.path.basename(path)
        root = _tests_folder_owner(path)
        if root is not None and change["new"] and re.match(r"test_\w+\.py$", name):
            init = _tests_init(root, worktree, in_diff)
            if init is not None:
                imports = "\n".join(row.split("#")[0] for row in init.split("\n"))
                if not re.search(r"\b%s\b" % re.escape(name[:-3]), imports):
                    yield path, 1, "test-registered", None
        if name == "__init__.py" and "/tests/" not in "/" + path:
            for hunk in change["hunks"]:
                for number, body, added in hunk:
                    if added and re.match(r"\s*(from \. import (\w+, )*tests\b|import tests\b|from \.tests\b)", body):
                        yield path, number, "test-registered", TESTS_IN_ROOT


# The break record

def break_record(path):
    """(rows as (line number, fields), test names) of a break record file."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except FileNotFoundError:
        return [], set()
    except OSError as exc:
        raise CannotRun("the break record cannot be read: %s" % exc) from None
    rows, names = [], set()
    for number, raw in enumerate(text.split("\n"), 1):
        line = re.sub(r"^[-*]\s+", "", raw.strip())
        if "|" not in line:
            continue
        fields = [field.strip().strip("`").strip() for field in line.strip("|").split("|")]
        if all(re.match(r"^:?-+:?$", field) for field in fields):
            rows = rows[:-1]  # a table's separator: the row above it is the header
            continue
        rows.append((number, fields))
    for _number, fields in rows:
        names.update(re.findall(r"\btest_\w+", fields[0]))
    return rows, names


def rule_break_rows(rows):
    for number, fields in rows:
        broken = re.sub(r":\d+(-\d+)?$", "", fields[1]) if len(fields) > 1 else ""
        if is_test_or_tour(broken):
            yield number, "break-record-target"
        if len(fields) < 3 or not fields[2].startswith("failed:"):
            yield number, "break-record-failure"


def rule_break_missing(path, lines, names):
    for line in lines:
        found = re.match(r"\s*(?:async\s+)?def (test_\w+)\s*\(", line.code)
        if line.added and found and found.group(1) not in names:
            yield line.number, "break-record-missing"


# The run

def check_file(change, worktree=None, recorded=None, tracker=None):
    """[(line number, rule)] of one file. `recorded` = the tests the break record names, or None."""
    path, kind = change["path"], kind_of(change["path"])
    fragments, whole = segments(change, worktree)
    if not kind or any("\0" in body for fragment in fragments for _n, body, _a in fragment):
        return []
    test, found = is_test(path), []
    # A test that seeds its own terms tests the translation mechanism itself.
    seeds_terms = any("patchTranslations" in body for fragment in fragments for _n, body, _a in fragment)
    xml_ids = [m.group(1).lower() for fragment in fragments if kind == "xml"
               for _n, body, _a in fragment for m in XML_ID.finditer(body)]
    for fragment in fragments:
        first_line_seen = fragment[0][0] <= 1
        if kind == "py":
            lines = lex_python(fragment)
            units = python_units(lines)
            reasons = Reasons(lines, first_line_seen)
            found += rule_sudo(path, reasons)
            found += rule_commit(lines, first_line_seen)
            found += rule_commented_code(units)
            if test:
                statements = statements_of(lines)
                product_code = product_statements(path, statements)
                found += rule_translate_py(reasons, product_code)
                found += rule_raise_assertion(statements, product_code, reasons)
                found += rule_stand_in_raise(statements, product_code, reasons, whole)
                found += rule_cache_reset(reasons, product_code)
                found += rule_users_create(lines, product_code, reasons)
                found += rule_test_statements(lines)
                if recorded is not None:
                    found += rule_break_missing(path, lines, recorded)
        elif kind == "xml":
            units = xml_units(fragment)
        else:
            lines = lex_c_like(fragment, kind == "js")
            units = c_like_units(lines)
            if kind == "js" and test and not seeds_terms:
                found += rule_translate_js(lines, first_line_seen)
        if is_test_or_tour(path):
            found += rule_tour_address(fragment)
        found += rule_tracker(units, xml_ids)
        found += rule_prose(units, tracker)
    written = change.get("written")
    return [(line, rule) for line, rule in found
            if written is None or rule not in ADDED_LINES_ONLY or line in written]


def check(changes, worktree=None, record=None, limits=None, tracker=None):
    """The hits of a change, sorted: [{'file', 'line', 'rule', 'message'}]."""
    hits = {(path, line, rule): message for path, line, rule, message in rule_registered(changes, worktree)
            if under(path, limits)}
    recorded = None
    if record:
        rows, recorded = break_record(record)
        hits.update({(record, line, rule): None for line, rule in rule_break_rows(rows)})
    for change in changes:
        if not under(change["path"], limits):
            continue
        try:
            found = check_file(change, worktree, recorded, tracker)
        except Exception as exc:  # noqa: BLE001 - one odd file never costs the verdict on the others
            print("convention_gate: %s was not checked: %r" % (change["path"], exc), file=sys.stderr)
            continue
        for line, rule in found:
            hits.setdefault((change["path"], line, rule), None)
    return [{"file": path, "line": line, "rule": rule, "message": message or RULES[rule][1]}
            for (path, line, rule), message in sorted(hits.items(), key=lambda item: item[0])]


def without_merged_lines(hits, changes, repository):
    """(the hits left, how many were left out): a hit on a line every merged-in commit's file already
    holds is not the change's. An import missing from tests/__init__.py is no line of the file."""
    known = {change["path"] for change in changes}
    files = sorted({hit["file"] for hit in hits if hit["file"] in known})
    written = [repository.lines_not_in(commit, files) for commit in repository.merged_commits()]
    if not written:
        return hits, 0
    kept = [hit for hit in hits if hit["file"] not in known or hit["file"] in repository.unlisted
            or hit["rule"] == "test-registered" and hit["message"] == RULES["test-registered"][1]
            or all(hit["line"] in lines.get(hit["file"], ()) for lines in written)]
    return kept, len(hits) - len(kept)


def _judgement_items():
    try:
        with open(JUDGEMENT_FILE, encoding="utf-8") as fh:
            return fh.read().strip("\n")
    except (OSError, UnicodeDecodeError):
        return ""


def _read_diff(path):
    try:
        facts = os.stat(path)
        if not stat.S_ISREG(facts.st_mode):
            raise CannotRun("the diff %s is not a regular file" % path)
        if facts.st_size > MAX_DIFF_BYTES:
            raise CannotRun("the diff %s is over %d bytes" % (path, MAX_DIFF_BYTES))
        with open(path, "rb") as fh:
            text = fh.read(MAX_DIFF_BYTES).decode("utf-8", "replace")
    except OSError as exc:
        raise CannotRun("the diff cannot be read: %s" % exc) from None
    if text.strip() and not re.search(r"^(diff --git |\+\+\+ )", text, re.M):
        raise CannotRun("%s is not a unified diff" % path)
    return parse_diff(text)


def run(args):
    worktree = os.path.abspath(args.worktree) if args.worktree else None
    if worktree and not os.path.isdir(worktree):
        raise CannotRun("the worktree %s is not a directory" % worktree)
    if args.diff:
        return report(args, worktree, None, _read_diff(args.diff), None)
    repository = Repository(worktree)
    try:
        base = repository.commit(args.base or "HEAD")
        return report(args, repository.top, base, repository.changes(base), repository)
    finally:
        repository.close()


def report(args, worktree, base, changes, repository):
    """Check the changes, write the result and print it; the exit code of the verdict."""
    limits = None
    if args.paths:
        limits = sorted({inside(worktree, path, "--paths") for group in args.paths for path in group})
    if args.whole:
        whole = whole_changes(worktree, [path for group in args.whole for path in group])
        for path, change in whole.items():
            change["written"] = set()
        for change in changes:
            if change["path"] in whole:
                whole[change["path"]]["written"].update(
                    number for hunk in change["hunks"] for number, _body, added in hunk if added)
        changes = [change for change in changes if change["path"] not in whole] + list(whole.values())
    hits = check(changes, worktree, args.break_record, limits, repository.tracker() if repository else None)
    merged = 0
    if repository:
        hits, merged = without_merged_lines(hits, changes, repository)
    added_lines = sum(1 for change in changes if kind_of(change["path"]) and under(change["path"], limits)
                      for hunk in change["hunks"] for _n, _body, added in hunk if added)
    block = [hit for hit in hits if RULES[hit["rule"]][0] == "BLOCK"]
    warn = [hit for hit in hits if RULES[hit["rule"]][0] == "WARN"]
    if args.out:
        result = {"schema": SCHEMA, "worktree": worktree, "base": base,
                  "diff": os.path.abspath(args.diff) if args.diff else None, "paths": limits,
                  "added_lines": added_lines, "verdict": "BLOCK" if block else "PASS",
                  "block": block, "warn": warn}
        try:
            config_merge._write_json(args.out, result)
        except OSError as exc:
            raise CannotRun("the result cannot be written: %s" % exc) from None
    for tier, tier_hits in (("BLOCK", block), ("WARN", warn)):
        for hit in tier_hits:
            print("[%s] %s:%d %s: %s" % (tier, hit["file"], hit["line"], hit["rule"], hit["message"]))
    if merged:
        print("Left out: %d hit(s) on lines the merge in progress brings in." % merged)
    if not added_lines:
        print("Checked no added line: is --base the commit the work started from, and does --paths name its "
              "files?")
    print("RESULT: PASS" if not block else "RESULT: BLOCK (%d block, %d warn)" % (len(block), len(warn)))
    if block:
        print(HITS_THAT_STAY)
    items = _judgement_items()
    if items:
        print(JUDGEMENT_HEADER + "\n" + items)
    return 1 if block else 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="convention_gate.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--diff", metavar="FILE")
    parser.add_argument("--worktree", metavar="DIR")
    parser.add_argument("--base", metavar="REV")
    parser.add_argument("--paths", metavar="PATH", nargs="+", action="append")
    parser.add_argument("--whole", metavar="PATH", nargs="+", action="append")
    parser.add_argument("--break-record", metavar="FILE")
    parser.add_argument("--out", metavar="FILE")
    args = parser.parse_args(argv)
    if not args.diff and not args.worktree:
        parser.error("give --diff FILE or --worktree DIR")
    if args.diff and args.base:
        parser.error("--base goes with --worktree alone: a --diff already names its two sides")
    if args.whole and not args.worktree:
        parser.error("--whole needs --worktree DIR")
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")
    # A run the hook's bound ends still removes its scratch copy of the index.
    signal.signal(signal.SIGTERM, lambda *_args: sys.exit(2))
    try:
        return run(args)
    except CannotRun as exc:
        print("convention_gate: cannot run: %s" % exc, file=sys.stderr)
    except Exception as exc:  # noqa: BLE001 - an uncaught error would exit 1, which means BLOCK
        print("convention_gate: cannot run: unexpected %r" % exc, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
