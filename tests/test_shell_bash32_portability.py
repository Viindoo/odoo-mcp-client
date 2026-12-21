"""Guard: the shell scripts the plugins ship run on bash 3.2, the system shell of macOS.

Every script under `plugins/` is invoked as `bash <script>` or through `#!/usr/bin/env bash`, so on
macOS it runs on bash 3.2.57 whatever Homebrew ships beside it. Three checks, from the one that needs
nothing to the one that needs the real shell:

  1. No script uses a construct bash 3.2 does not have (`mapfile`, associative arrays, case
     modification, namerefs, `|&`, ...). Plain text scan, runs everywhere.
  2. Every command substitution parses as a complete command where bash 3.2 ends it. Bash 3.2 finds the
     closing `)` of `$( ... )` by counting parentheses and quotes only: it does not know a `case` arm
     `pattern)`, a comment, or a here-document, so an arm without an opening parenthesis, or a quote
     left open in a comment or a here-document body, ends the substitution early and the script fails
     when that line RUNS (`bash -n` does not see it). The delimiting is modelled here and the bodies
     are parsed with whichever bash runs the test. Runs everywhere.
  3. `bash -n` on every script under a real bash 3.2, when `ODOO_AI_TEST_BASH32` names one. Skipped
     otherwise: Linux has no 3.2 to offer.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

PLUGINS_DIR = Path(__file__).resolve().parent.parent / "plugins"
_SKIP_DIR_PARTS = {"__pycache__", ".git", "node_modules", ".pytest_cache"}
BASH32_ENV = "ODOO_AI_TEST_BASH32"


def _shell_scripts():
    for path in sorted(PLUGINS_DIR.rglob("*.sh")):
        if path.is_file() and not any(part in _SKIP_DIR_PARTS for part in path.parts):
            yield path


SCRIPTS = list(_shell_scripts())
IDS = [str(p.relative_to(PLUGINS_DIR)) for p in SCRIPTS]


# --------------------------------------------------------------------------- #
# 1. constructs bash 3.2 lacks
# --------------------------------------------------------------------------- #

_VAR = r"[A-Za-z_][A-Za-z0-9_]*"
_BASH4_ONLY = {
    "mapfile/readarray": re.compile(rf"(?:^|[;&|(]\s*|\s)(?:mapfile|readarray)\s+(?:-|{_VAR})"),
    "associative array": re.compile(r"\b(?:declare|local|typeset)\s+-[A-Za-z]*A"),
    "nameref": re.compile(r"\b(?:declare|local|typeset)\s+-[A-Za-z]*n\b"),
    "case modification": re.compile(rf"\$\{{{_VAR}(?:,,|\^\^|,|\^)[^}}]*\}}"),
    "parameter transformation": re.compile(rf"\$\{{{_VAR}@[QEPAa]\}}"),
    "append both streams": re.compile(r"&>>"),
    "pipe both streams": re.compile(r"\s\|&(?:\s|$)"),
    "coproc": re.compile(r"(?:^|[;&|(]\s*)coproc\b"),
    "wait -n": re.compile(r"\bwait\s+-n\b"),
    "printf time format": re.compile(r"\bprintf\s[^|;&\n]*%\([^)]*\)T"),
    "case fall-through": re.compile(r";;&|(?<!;);&\s*$"),
    "negative subscript": re.compile(rf"\$\{{{_VAR}\[-[0-9]+\]\}}"),
    "globstar": re.compile(r"\bshopt\s+-s\s+(?:globstar|lastpipe|inherit_errexit)\b"),
}


def bash4_only_hits(text: str, relpath: str = "<text>") -> list[str]:
    """`file:line: <what>` for each line using a bash-4+ construct; comment lines are not code."""
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("#"):
            continue
        for what, rx in _BASH4_ONLY.items():
            if rx.search(line):
                hits.append(f"{relpath}:{n}: {what}: {line.strip()}")
    return hits


@pytest.mark.parametrize("script", SCRIPTS, ids=IDS)
def test_a_shell_script_uses_no_construct_bash_3_2_lacks(script):
    hits = bash4_only_hits(script.read_text(encoding="utf-8", errors="replace"), script.name)
    assert not hits, "\n".join(hits)


def test_shell_scripts_are_discovered():
    assert len(SCRIPTS) > 30, "the scan found no shell scripts: PLUGINS_DIR is wrong"


@pytest.mark.parametrize("line", [
    "mapfile -t rows < <(find . -type f)",
    "  readarray -t rows <<<\"$out\"",
    "declare -A seen",
    "local -A seen=()",
    "local -n ref=\"$1\"",
    "x=\"${name,,}\"",
    "x=\"${name^^}\"",
    "x=\"${name@Q}\"",
    "cmd |& tee log",
    "cmd &>> log",
    "wait -n",
    "printf '%(%s)T\\n' -1",
    "x=${arr[-1]}",
    "case $x in a) echo a ;;& b) echo b ;; esac",
    "case $x in a) echo a ;&",
])
def test_the_bash4_detector_catches_the_construct(line):
    assert bash4_only_hits(line)


@pytest.mark.parametrize("line", [
    "# mapfile -t rows < <(find . -type f)",
    "while IFS= read -r l; do rows+=(\"$l\"); done < <(find . -type f)",
    "echo \"mapfile is bash 4+\"",
    "x=\"${name:-fallback}\"",
    "x=\"${name#prefix}\"",
    "x=\"${name//a/b}\"",
    "cmd >log 2>&1",
    "cmd 2>&1 | tee log",
    "local -a rows=()",
    "x=${arr[0]}",
    "awk '/(^|[ \\t;&|(=])(bash|sh)([ \\t]|$)/ { print }'",
    "cmd1 ;& cmd2",
])
def test_the_bash4_detector_spares_portable_code(line):
    assert not bash4_only_hits(line)


# --------------------------------------------------------------------------- #
# 2. command substitutions as bash 3.2 delimits them
# --------------------------------------------------------------------------- #

_HEREDOC = re.compile(r"<<-?[ \t]*(?:'([^']+)'|\"([^\"]+)\"|\\?([A-Za-z_][A-Za-z0-9_]*))")


def _matched(s: str, i: int, close: str) -> int:
    """Index of the `close` that ends the construct opened just before s[i], as bash 3.2 reads it:
    it counts parentheses and skips quotes, backslash pairs, `$(...)`, `${...}` and backquotes. It
    knows nothing of comments, here-documents or `case` arms. -1 when the text ends first."""
    depth, n = 0, len(s)
    while i < n:
        c = s[i]
        if c == "\\":
            i += 2
            continue
        if c == close and depth == 0:
            return i
        if c == "'" and close not in ("'", '"'):
            j = s.find("'", i + 1)
            if j < 0:
                return -1
            i = j + 1
            continue
        if c in "\"`" and close != c:
            j = _matched(s, i + 1, c)
            if j < 0:
                return -1
            i = j + 1
            continue
        if c == "$" and s[i + 1:i + 2] in ("(", "{"):
            j = _matched(s, i + 2, ")" if s[i + 1] == "(" else "}")
            if j < 0:
                return -1
            i = j + 1
            continue
        if close == ")":
            depth += 1 if c == "(" else -1 if c == ")" else 0
        i += 1
    return -1


def command_substitution_bodies(text: str) -> list[tuple[int, str | None]]:
    """(line, body) for every `$(...)`, `<(...)` and `>(...)` in the script, the body being the
    text bash 3.2 hands to the parser; None when it never finds the closing parenthesis. The walk
    over the script itself reads it the way a current bash does: comments and here-document
    bodies are not code, and a quote opens only outside double quotes."""
    out: list[tuple[int, str | None]] = []
    i, n, dq = 0, len(text), False
    while i < n:
        c = text[i]
        if c == "\\":
            i += 2
            continue
        if c == '"':
            dq = not dq
            i += 1
            continue
        if not dq and c == "#" and (i == 0 or text[i - 1] in " \t\n;|&("):
            j = text.find("\n", i)
            i = n if j < 0 else j
            continue
        if not dq and c == "'":
            j = text.find("'", i + 1)
            if j < 0:
                break
            i = j + 1
            continue
        if not dq and text.startswith("<<<", i):
            i += 3
            continue
        m = _HEREDOC.match(text, i) if not dq and text.startswith("<<", i) else None
        if m:
            delim = m.group(1) or m.group(2) or m.group(3)
            eol = text.find("\n", m.end())
            eol = n if eol < 0 else eol
            for line, body in command_substitution_bodies(text[m.end():eol]):
                out.append((text.count("\n", 0, m.end()) + line, body))
            pos, end = eol + 1, n
            while pos < n:
                nl = text.find("\n", pos)
                nl = n if nl < 0 else nl
                if text[pos:nl].strip() == delim:
                    end = nl
                    break
                pos = nl + 1
            i = end
            continue
        if text[i + 1:i + 2] == "(" and c in "$<>" and not text.startswith("$((", i):
            j = _matched(text, i + 2, ")")
            line = text.count("\n", 0, i) + 1
            out.append((line, None if j < 0 else text[i + 2:j]))
            if j < 0:
                break
            # The body is a script of its own: its quotes do not pair with the ones around it.
            out.extend((line + at - 1, body) for at, body in command_substitution_bodies(text[i + 2:j]))
            i = j + 1
            continue
        i += 1
    return out


def _parses(bash: str, body: str) -> bool:
    return subprocess.run([bash, "-n"], input=body + "\n", capture_output=True, text=True).returncode == 0


def unparsable_substitutions(bash: str, text: str, relpath: str = "<text>") -> list[str]:
    bad = []
    for line, body in command_substitution_bodies(text):
        if body is None or not _parses(bash, body):
            bad.append(f"{relpath}:{line}: the command substitution is not a complete command where "
                       "bash 3.2 ends it")
    return bad


@pytest.fixture(scope="module")
def system_bash():
    bash = shutil.which("bash")
    if not bash:
        pytest.skip("no bash on PATH")
    return bash


@pytest.mark.parametrize("script", SCRIPTS, ids=IDS)
def test_every_command_substitution_ends_where_bash_3_2_ends_it(system_bash, script):
    bad = unparsable_substitutions(system_bash, script.read_text(encoding="utf-8", errors="replace"),
                                   script.name)
    assert not bad, "\n".join(bad)


@pytest.mark.parametrize("text", [
    # a case arm without an opening parenthesis ends the substitution at the arm's `)`
    'x="$(printf a | while read -r l; do case "$l" in a|b) echo y ;; esac; done)"\n',
    # an apostrophe in a comment of the substitution is read as an opening quote
    'x="$(cat file  # it\'s a comment\n)"\n',
    # a here-document body whose quotes do not pair
    "x=\"$(python3 - <<'PY'\nprint('\"%s\"' % v.replace('\"', '\\\\\"'))  # sh's\nPY\n)\"\n",
])
def test_the_substitution_check_catches_the_shape(system_bash, text):
    assert unparsable_substitutions(system_bash, text)


@pytest.mark.parametrize("text", [
    'x="$(printf a | while read -r l; do case "$l" in (a|b) echo y ;; esac; done)"\n',
    'x="$(cat file)"  # it\'s a comment outside the substitution\n',
    "x=\"$(python3 - <<'PY'\nprint(1)\nPY\n)\"\n",
    'x="$(( 1 << 2 ))"\n',
])
def test_the_substitution_check_spares_portable_code(system_bash, text):
    assert not unparsable_substitutions(system_bash, text)


# --------------------------------------------------------------------------- #
# 3. a real bash 3.2
# --------------------------------------------------------------------------- #

@pytest.fixture(scope="module")
def bash32():
    path = os.environ.get(BASH32_ENV, "")
    if not path:
        pytest.skip(f"{BASH32_ENV} does not name a bash 3.2 binary")
    out = subprocess.run([path, "-c", 'echo "${BASH_VERSINFO[0]}.${BASH_VERSINFO[1]}"'],
                         capture_output=True, text=True)
    assert out.stdout.strip() == "3.2", f"{BASH32_ENV}={path} is not a bash 3.2 (reports {out.stdout.strip()!r})"
    return path


@pytest.mark.parametrize("script", SCRIPTS, ids=IDS)
def test_a_shell_script_parses_on_bash_3_2(bash32, script):
    run = subprocess.run([bash32, "-n", str(script)], capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
