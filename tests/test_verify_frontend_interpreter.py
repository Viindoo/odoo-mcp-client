"""Behavioural guard: `verify-frontend.sh` never reports a pass for a check that did not run, and
runs its reference checks with the interpreter of the series it checks.

Two situations used to read as a pass:

- a reference check (an XPath only lxml can evaluate) ran on an interpreter without lxml, was
  downgraded to a warning and the run ended PASS, while the series' own virtualenv - with every
  dependency - sat in the instance catalog;
- eslint skips a file under a dot-directory (a worktree under `.claude/` or `.upg-worktrees/`)
  with a warning and exit 0, so the JS tier passed having linted nothing.

The contract protected here, asserted on exit status and the per-tier ledger (never on the wording
of a message):

- 0 PASS / 1 FAIL / 2 CANNOT-VERIFY; a reference check that lacks its library is CANNOT-VERIFY and
  its ledger row says DID NOT RUN;
- the interpreter is, in order: `--python`, `VERIFY_FRONTEND_PYTHON`, the `python` of the catalog
  row of the resolved series, python3 - and the chosen one is the one that runs the checks;
- eslint lints files under a dot-directory, and a run in which it linted no file is CANNOT-VERIFY.

Interpreters and eslint are fakes on a temp path: a wrapper around the test's own Python (with or
without an importable lxml) that logs each call, and an executable that emulates eslint's ignore
rules and report format.

Run with: python3 -m pytest tests/test_verify_frontend_interpreter.py -v
"""
import os
import stat
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "odoo-ai-agents"
SCRIPT = PLUGIN / "scripts" / "verify-frontend.sh"

EXIT_PASS, EXIT_FAIL, EXIT_CANNOT_VERIFY = 0, 1, 2

# An extension whose XPath only lxml can evaluate (a parenthesised path) and which, once
# evaluated, lands between a t-if and its t-elif: a BLOCK when evaluated.
LXML_ONLY_XPATH = "(//div[@t-if])[1]"
# The same landing spot written in the form the stdlib engine can evaluate.
STDLIB_XPATH = "//div[@t-if]"

BASE_TEMPLATE = """\
<templates>
  <t t-name="web.Base">
    <div t-if="a">A</div>
    <div t-elif="b">B</div>
    <div t-else="">C</div>
  </t>
</templates>
"""

EXTENSION = """\
<templates>
  <t t-name="my_module.Ext" t-inherit="web.Base" t-inherit-mode="extension">
    <xpath expr="{expr}" position="after"><span>new</span></xpath>
  </t>
</templates>
"""


def _git(repo, *args):
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
        cwd=repo, check=True, capture_output=True,
    )


def _make_odoo_checkout(base: Path, name: str, major: int) -> Path:
    d = base / name
    (d / "odoo").mkdir(parents=True)
    (d / "odoo-bin").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    (d / "odoo-bin").chmod(0o755)
    (d / "odoo" / "release.py").write_text(
        "FINAL = 'final'\n"
        f"version_info = ({major}, 0, 0, FINAL, 0, '')\n",
        encoding="utf-8",
    )
    tooling = d / "addons" / "web" / "tooling"
    tooling.mkdir(parents=True)
    (tooling / "_eslintrc.json").write_text('{"parserOptions": {"ecmaVersion": 2022}}\n',
                                            encoding="utf-8")
    return d


def _make_repo(base: Path, series: str = "19.0") -> Path:
    """An addons repo on a series-named branch holding the base template and a module."""
    repo = base / "addons_repo"
    for rel, text in {
        "web/__manifest__.py": "{'name': 'web'}\n",
        "web/static/src/base.xml": BASE_TEMPLATE,
        "my_module/__manifest__.py": "{'name': 'm', 'depends': ['web']}\n",
        "my_module/static/src/widget.js": "/** @odoo-module **/\nexport const a = 1;\n",
    }.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")
    subprocess.run(["git", "init", "-q", "-b", series], cwd=repo, check=True)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "fixture")
    return repo


def _extension(repo: Path, expr: str) -> Path:
    path = repo / "my_module" / "static" / "src" / "ext.xml"
    path.write_text(EXTENSION.format(expr=expr), encoding="utf-8")
    return path


def _lxml_importable(python: str) -> bool:
    return subprocess.run([python, "-c", "import lxml"], capture_output=True).returncode == 0


def _fake_python(directory: Path, name: str, *, lxml: bool) -> tuple[Path, Path]:
    """A wrapper around a real interpreter that appends its own name to a log on every call.

    With `lxml=False` the import of lxml fails inside it; with `lxml=True` the wrapper sits on
    an interpreter that can import it. Returns (wrapper, log)."""
    directory.mkdir(parents=True, exist_ok=True)
    log = directory / f"{name}.log"
    real = sys.executable
    block = directory / f"{name}-block"
    if not lxml:
        (block / "lxml").mkdir(parents=True)
        (block / "lxml" / "__init__.py").write_text(
            "raise ImportError('lxml is not installed in this interpreter')\n", encoding="utf-8")
    wrapper = directory / name
    pythonpath = f'PYTHONPATH="{block}" ' if not lxml else ""
    wrapper.write_text(f'#!/bin/sh\necho "$0" >> "{log}"\n{pythonpath}exec "{real}" "$@"\n',
                       encoding="utf-8")
    wrapper.chmod(wrapper.stat().st_mode | stat.S_IXUSR)
    return wrapper, log


def _catalog(path: Path, series: str, python: str | Path | None) -> Path:
    row = f'[[instance]]\nseries = "{series}"\n'
    if python is not None:
        row += f'python = "{python}"\n'
    path.write_text(row, encoding="utf-8")
    return path


def _run(repo: Path, git_base: Path, catalog: Path, *args, **env_extra):
    env = dict(os.environ)
    env.update({
        "ODOO_GIT_BASE": str(git_base),
        "CLAUDE_PLUGIN_ROOT": str(PLUGIN),
        "ODOO_AI_INSTANCES": str(catalog),
        "ODOO_AI_HOME": str(catalog.parent / "ai-home"),
        "ODOO_INSTANCE_URL": "",
    })
    for var in ("ODOO_SERIES", "VERIFY_FRONTEND_PYTHON"):
        env.pop(var, None)
    env.update(env_extra)
    return subprocess.run(["bash", str(SCRIPT), *[str(a) for a in args]], cwd=repo, env=env,
                          capture_output=True, text=True, timeout=120)


def _out(res):
    return res.stdout + res.stderr


def _ledger_row(res, label):
    rows = [ln for ln in _out(res).splitlines() if ln.strip().startswith(label)]
    assert rows, f"no ledger row {label!r}. Output:\n{_out(res)}"
    return rows[0]


REFS_ROW = "Tier 2 refs/scheme checks"
JS_ROW = "Tier 1 JS (eslint oracle)"


@pytest.fixture
def world(tmp_path):
    git_base = tmp_path / "git"
    git_base.mkdir()
    _make_odoo_checkout(git_base, "odoo_19.0", 19)
    repo = _make_repo(tmp_path)
    return tmp_path, git_base, repo


# ---------------------------------------------------------------------------
# reference check that lacks its library
# ---------------------------------------------------------------------------
def test_an_xpath_needing_lxml_on_an_interpreter_without_it_is_cannot_verify(world):
    """Behaviour: the check that could not be evaluated is a gate that did NOT run - exit 2,
    its ledger row says so and the verdict names it.

    Fails if the run still ends PASS/FAIL on an XPath nobody evaluated.
    """
    tmp, git_base, repo = world
    nolxml, _ = _fake_python(tmp / "bin", "py-nolxml", lxml=False)
    ext = _extension(repo, LXML_ONLY_XPATH)

    res = _run(repo, git_base, _catalog(tmp / "c.toml", "19.0", None), "--python", nolxml, ext)

    assert res.returncode == EXIT_CANNOT_VERIFY, _out(res)
    assert _ledger_row(res, REFS_ROW).split(":", 1)[1].strip().startswith("DID NOT RUN")
    verdict = [ln for ln in _out(res).splitlines() if "RESULT:" in ln]
    assert verdict and "CANNOT-VERIFY" in verdict[0] and "xpath" in verdict[0], verdict
    unrun = [ln for ln in _out(res).splitlines() if "[CANNOT-VERIFY]" in ln]
    assert any("- XPATH_NEEDS_LIBRARY: " in ln for ln in unrun), _out(res)


def test_an_xpath_the_stdlib_can_evaluate_is_still_checked_without_lxml(world):
    """Behaviour: an interpreter without lxml is not refused wholesale - an XPath the stdlib
    engine evaluates is checked and its finding is reported (here a BLOCK -> exit 1).

    Fails if the lack of lxml turns every XPath into a not-run.
    """
    tmp, git_base, repo = world
    nolxml, _ = _fake_python(tmp / "bin", "py-nolxml", lxml=False)
    ext = _extension(repo, STDLIB_XPATH)

    res = _run(repo, git_base, _catalog(tmp / "c.toml", "19.0", None), "--python", nolxml, ext)

    assert res.returncode == EXIT_FAIL, _out(res)
    assert _ledger_row(res, REFS_ROW).split(":", 1)[1].strip().startswith("RAN")
    blocks = [ln for ln in _out(res).splitlines() if "[BLOCK]" in ln]
    assert any("- XPATH_BREAKS_CHAIN: " in ln for ln in blocks), _out(res)


def test_the_same_input_is_evaluated_on_an_interpreter_that_has_lxml(world):
    """Behaviour: with lxml the lxml-only XPath is evaluated, so its finding is reported (BLOCK
    -> exit 1) and the row says it ran.

    Skipped where the test's own interpreter cannot import lxml.
    """
    if not _lxml_importable(sys.executable):
        pytest.skip("no interpreter with lxml available to this test run")
    tmp, git_base, repo = world
    withlxml, _ = _fake_python(tmp / "bin", "py-lxml", lxml=True)
    ext = _extension(repo, LXML_ONLY_XPATH)

    res = _run(repo, git_base, _catalog(tmp / "c.toml", "19.0", None), "--python", withlxml, ext)

    assert res.returncode == EXIT_FAIL, _out(res)
    assert _ledger_row(res, REFS_ROW).split(":", 1)[1].strip().startswith("RAN")


def test_an_explicit_interpreter_that_cannot_run_is_cannot_verify(world):
    """Behaviour: an explicit interpreter that does not exist is not replaced by another one -
    the reference checks did not run, so the run is CANNOT-VERIFY.

    Fails if the run falls through to python3 and reports a result for the wrong environment.
    """
    tmp, git_base, repo = world
    ext = _extension(repo, STDLIB_XPATH)

    res = _run(repo, git_base, _catalog(tmp / "c.toml", "19.0", None),
               "--python", tmp / "no-such-python", ext)

    assert res.returncode == EXIT_CANNOT_VERIFY, _out(res)
    assert _ledger_row(res, REFS_ROW).split(":", 1)[1].strip().startswith("DID NOT RUN")


# ---------------------------------------------------------------------------
# which interpreter runs
# ---------------------------------------------------------------------------
def test_the_series_catalog_interpreter_runs_the_checks_when_none_is_given(world):
    """Behaviour: no argument and no variable - the interpreter recorded for the resolved
    series in the instance catalog runs the reference checks, and the run says so.

    Fails if the checks run with python3 and the catalog interpreter is never called.
    """
    tmp, git_base, repo = world
    nolxml, log = _fake_python(tmp / "bin", "py-catalog", lxml=False)
    ext = _extension(repo, LXML_ONLY_XPATH)

    res = _run(repo, git_base, _catalog(tmp / "c.toml", "19.0", nolxml), ext)

    assert log.exists() and log.read_text().strip(), f"catalog interpreter never ran.\n{_out(res)}"
    assert str(nolxml) in _out(res)
    assert res.returncode == EXIT_CANNOT_VERIFY, _out(res)


def test_the_default_interpreter_is_the_hosts_never_the_plugins_own(world):
    """Behaviour: with nothing recorded, the reference checks run on the host's python3, which can
    have lxml; the plugin's own Python (ai-home/python) holds the standard library only.

    Fails if the checks run on whatever `python3` the plugin's scripts themselves use.
    """
    tmp, git_base, repo = world
    host, host_log = _fake_python(tmp / "bin", "python3", lxml=False)
    _, shared_log = _fake_python(tmp / "ai-home" / "python" / "bin", "python3", lxml=False)
    (tmp / "ai-home" / "python" / "ready").touch()
    ext = _extension(repo, LXML_ONLY_XPATH)

    res = _run(repo, git_base, _catalog(tmp / "c.toml", "19.0", None), ext,
               PATH=f"{host.parent}{os.pathsep}{os.environ['PATH']}")

    assert res.returncode == EXIT_CANNOT_VERIFY, _out(res)
    assert shared_log.exists(), "premise: the script's own reads run on the plugin's Python"
    assert host_log.exists(), _out(res)


def test_only_the_row_of_the_resolved_series_supplies_the_interpreter(world):
    """Behaviour: a catalog row of another series is never used for this series' checks.

    Fails if the interpreter of a different series' row runs the checks.
    """
    tmp, git_base, repo = world
    other, log = _fake_python(tmp / "bin", "py-other-series", lxml=False)
    ext = _extension(repo, STDLIB_XPATH)

    _run(repo, git_base, _catalog(tmp / "c.toml", "17.0", other), ext)

    assert not log.exists()


def test_the_argument_outranks_the_environment_and_the_catalog(world):
    """Behaviour: --python beats VERIFY_FRONTEND_PYTHON, which beats the catalog row; only the
    winner runs.

    Fails if a lower source runs, or runs as well.
    """
    tmp, git_base, repo = world
    arg, arg_log = _fake_python(tmp / "bin", "py-arg", lxml=False)
    env, env_log = _fake_python(tmp / "bin", "py-env", lxml=False)
    cat, cat_log = _fake_python(tmp / "bin", "py-cat", lxml=False)
    ext = _extension(repo, STDLIB_XPATH)
    catalog = _catalog(tmp / "c.toml", "19.0", cat)

    _run(repo, git_base, catalog, "--python", arg, ext, VERIFY_FRONTEND_PYTHON=str(env))
    assert arg_log.exists() and not env_log.exists() and not cat_log.exists()

    arg_log.unlink()
    _run(repo, git_base, catalog, ext, VERIFY_FRONTEND_PYTHON=str(env))
    assert env_log.exists() and not arg_log.exists() and not cat_log.exists()


def test_a_catalog_interpreter_that_is_gone_is_skipped_not_fatal(world):
    """Behaviour: a recorded interpreter that no longer exists is not run and does not stop
    the run - the default interpreter checks the XPath it can evaluate.

    Fails if the missing path is executed, or the checks do not run at all.
    """
    tmp, git_base, repo = world
    ext = _extension(repo, STDLIB_XPATH)

    res = _run(repo, git_base, _catalog(tmp / "c.toml", "19.0", tmp / "gone" / "python"), ext)

    assert res.returncode == EXIT_FAIL, _out(res)
    assert _ledger_row(res, REFS_ROW).split(":", 1)[1].strip().startswith("RAN")


# ---------------------------------------------------------------------------
# eslint
# ---------------------------------------------------------------------------
FAKE_ESLINT = textwrap.dedent('''\
    #!/usr/bin/env python3
    """Emulates the parts of eslint 8 the gate depends on: the default skip of files under a
    dot-directory (lifted by a `!.*` ignore pattern), `.eslintignore`, the JSON report and the
    exit status (0 clean, 1 lint errors, 2 crash)."""
    import json, os, sys

    args = sys.argv[1:]
    if args == ["--version"]:
        print("v8.57.1")
        sys.exit(0)
    takes_value = {"-c", "--resolve-plugins-relative-to", "--ignore-pattern", "--format",
                   "--output-file"}
    opts, files, i = {}, [], 0
    while i < len(args):
        if args[i] in takes_value:
            opts.setdefault(args[i], []).append(args[i + 1])
            i += 2
        elif args[i].startswith("-"):
            opts.setdefault(args[i], []).append(True)
            i += 1
        else:
            files.append(args[i])
            i += 1
    if os.environ.get("FAKE_ESLINT_CRASH"):
        sys.stderr.write("Oops! Something went wrong!\\n")
        sys.exit(2)
    unignore_dot = "!.*" in opts.get("--ignore-pattern", [])
    ignored_names = []
    if os.path.exists(".eslintignore"):
        ignored_names = [ln.strip() for ln in open(".eslintignore") if ln.strip()]
    results, errors = [], 0
    for f in files:
        rel = os.path.relpath(os.path.abspath(f))
        parts = rel.split(os.sep)
        dotted = any(p.startswith(".") and p not in (".", "..") for p in parts)
        if (dotted and not unignore_dot) or rel in ignored_names:
            hint = "File ignored by default." if dotted and not unignore_dot else \\
                "File ignored because of a matching ignore pattern."
            results.append({"filePath": os.path.abspath(f), "errorCount": 0, "warningCount": 1,
                            "fatalErrorCount": 0,
                            "messages": [{"ruleId": None, "severity": 1, "message": hint}]})
            continue
        bad = "var " in open(f).read()
        errors += bad
        results.append({"filePath": os.path.abspath(f), "errorCount": int(bad),
                        "warningCount": 0, "fatalErrorCount": 0,
                        "messages": ([{"ruleId": "no-var", "severity": 2, "line": 1,
                                       "column": 1, "message": "Unexpected var"}] if bad else [])})
    out = opts.get("--output-file")
    if out and opts.get("--format") == ["json"]:
        json.dump(results, open(out[0], "w"))
    else:
        for r in results:
            for m in r["messages"]:
                print("%s: %s" % (r["filePath"], m["message"]))
    sys.exit(1 if errors else 0)
''')


@pytest.fixture
def js_world(world):
    """The addons repo with a fake repo-pinned eslint (and prettier) in its node_modules."""
    tmp, git_base, repo = world
    bin_dir = repo / "node_modules" / ".bin"
    bin_dir.mkdir(parents=True)
    (bin_dir / "eslint").write_text(FAKE_ESLINT, encoding="utf-8")
    (bin_dir / "prettier").write_text("#!/bin/sh\necho 3.0.0\n", encoding="utf-8")
    for tool in ("eslint", "prettier"):
        (bin_dir / tool).chmod(0o755)
    return tmp, git_base, repo


def _js(repo: Path, rel: str, text: str) -> Path:
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _lint(js_world, *files, **env):
    tmp, git_base, repo = js_world
    return _run(repo, git_base, _catalog(tmp / "c.toml", "19.0", None), *files, **env)


def test_a_lint_error_in_a_file_under_a_dot_directory_fails_the_run(js_world):
    """Behaviour: eslint's default skip of dot-directories is lifted, so a file in a worktree
    under `.claude/` or `.upg-worktrees/` is linted and its error fails the run (exit 1).

    Fails if the file is skipped and the run passes.
    """
    _, _, repo = js_world
    bad = _js(repo, ".upg-worktrees/m/static/src/a.js", "var a = 1;\n")

    res = _lint(js_world, bad)

    assert res.returncode == EXIT_FAIL, _out(res)
    assert _ledger_row(res, JS_ROW).split(":", 1)[1].strip().startswith("RAN")


def test_a_clean_file_under_a_dot_directory_is_linted_and_passes(js_world):
    """Behaviour: a clean file under a dot-directory counts as linted - the JS row says RAN
    and the run is a PASS, not a not-run.

    Fails if the lifted skip makes clean dot-directory files read as not linted.
    """
    _, _, repo = js_world
    good = _js(repo, ".claude/worktrees/w/m/static/src/a.js", "export const a = 1;\n")

    res = _lint(js_world, good)

    assert res.returncode == EXIT_PASS, _out(res)
    assert _ledger_row(res, JS_ROW).split(":", 1)[1].strip().startswith("RAN")


def test_a_run_in_which_eslint_linted_nothing_is_cannot_verify(js_world):
    """Behaviour: when every JS file in scope is skipped (here by the repo's .eslintignore)
    nothing was verified - exit 2, the JS row says DID NOT RUN.

    Fails if a run that linted zero files is a pass.
    """
    _, _, repo = js_world
    _js(repo, ".eslintignore", "my_module/static/src/vendored.js\n")
    vendored = _js(repo, "my_module/static/src/vendored.js", "var v = 1;\n")

    res = _lint(js_world, vendored)

    assert res.returncode == EXIT_CANNOT_VERIFY, _out(res)
    assert _ledger_row(res, JS_ROW).split(":", 1)[1].strip().startswith("DID NOT RUN")


def test_a_skipped_file_beside_a_linted_one_does_not_hide_the_linted_result(js_world):
    """Behaviour: files skipped by the repo's own ignore list do not make the run not-run while
    other files were linted - the linted file's error still fails the run.

    Fails if one skipped file turns the whole JS tier into a not-run, or masks the error.
    """
    _, _, repo = js_world
    _js(repo, ".eslintignore", "my_module/static/src/vendored.js\n")
    vendored = _js(repo, "my_module/static/src/vendored.js", "var v = 1;\n")
    bad = _js(repo, "my_module/static/src/real.js", "var r = 1;\n")

    res = _lint(js_world, vendored, bad)

    assert res.returncode == EXIT_FAIL, _out(res)
    assert _ledger_row(res, JS_ROW).split(":", 1)[1].strip().startswith("RAN")


def test_an_eslint_crash_without_a_report_is_cannot_verify(js_world):
    """Behaviour: eslint exiting with a crash and no report verified nothing - exit 2, JS row
    DID NOT RUN - rather than a lint failure of the code.

    Fails if a crash is read as a verdict on the code.
    """
    _, _, repo = js_world
    good = _js(repo, "my_module/static/src/a.js", "export const a = 1;\n")

    res = _lint(js_world, good, FAKE_ESLINT_CRASH="1")

    assert res.returncode == EXIT_CANNOT_VERIFY, _out(res)
    assert _ledger_row(res, JS_ROW).split(":", 1)[1].strip().startswith("DID NOT RUN")
