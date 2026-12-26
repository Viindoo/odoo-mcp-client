"""Behavioural guard: a gate that did NOT run must be legible as such.

`verify-frontend.sh` runs several independent tiers. The expensive failure mode here is not a
tier going red - that is loud, and someone acts on it. It is a tier that skips ITSELF while its
siblings print their clean lines, so the run as a whole reads as "nothing to report".

Every line of such a run can be true and the run still read as clean: the JS eslint oracle never
executes (no checkout declares the series) while Tier 2 prints its clean line directly underneath.

So the observable contract these tests protect:

- every run prints a per-tier ledger, and a tier that did not run says so in it;
- the CANNOT-VERIFY verdict NAMES the gates that did not run, rather than asserting one generic
  cause that may not be the real one;
- a tier's own clean line never phrases itself as the run's verdict;
- a tier claims a scan only when it actually scanned something.

Tests read the decisions the run prints - the exit code, each ledger row's state, the verdict token,
the severity and location of a finding - never its sentences, and never which internal branch ran.

Run with: python3 -m pytest tests/test_verify_frontend_gate_ledger.py -v
"""
import os
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "odoo-ai-agents"
SCRIPT = PLUGIN / "scripts" / "verify-frontend.sh"

EXIT_PASS = 0
EXIT_FAIL = 1
EXIT_CANNOT_VERIFY = 2

PYTHON_TIER = "Tier 1 Python (ruff)"
JS_TIER = "Tier 1 JS (eslint oracle)"
STATIC_TIER = "Tier 2 static OWL/SCSS"
REFS_TIER = "Tier 2 refs/scheme checks"


def _make_repo(base: Path, branch: str = "18.0") -> Path:
    """An addon repo on a series-named branch, committed so `git rev-parse HEAD` resolves."""
    repo = base / "addons_repo"
    mod = repo / "my_module"
    (mod / "static" / "src").mkdir(parents=True)
    (mod / "__manifest__.py").write_text(
        "{'name': 'My Module', 'version': '1.0', 'depends': ['web']}\n", encoding="utf-8"
    )
    (mod / "__init__.py").write_text("", encoding="utf-8")
    (mod / "static" / "src" / "widget.js").write_text(
        "/** @odoo-module **/\nexport const answer = 42;\n", encoding="utf-8"
    )
    (mod / "models.py").write_text("ANSWER = 42\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q", "-b", branch], cwd=repo, check=True)
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
         "commit", "-q", "-m", "fixture"],
        cwd=repo, check=True,
    )
    return repo


def _run(repo: Path, git_base: Path, *targets: Path):
    env = dict(os.environ)
    env.update({
        "ODOO_GIT_BASE": str(git_base),
        "CLAUDE_PLUGIN_ROOT": str(PLUGIN),
        "ODOO_INSTANCE_URL": "",
    })
    env.pop("ODOO_SERIES", None)
    return subprocess.run(
        ["bash", str(SCRIPT), *[str(t) for t in targets]],
        cwd=repo, env=env, capture_output=True, text=True, timeout=120,
    )


def _out(res):
    return res.stdout + res.stderr


def _ledger(out):
    """The per-tier ledger as {tier: state}, the state reduced to DID NOT RUN, RAN or n/a."""
    rows = re.findall(r"^ +(Tier [^:]+?) *: (DID NOT RUN|RAN\b|n/a)", out, re.M)
    return dict(rows)


def _findings(out, severity):
    return [ln for ln in out.splitlines() if ln.strip().startswith("[%s]" % severity)]


@pytest.fixture
def tree(tmp_path):
    git_base = tmp_path / "git"
    git_base.mkdir()          # deliberately holds NO checkout for the target series
    repo = _make_repo(tmp_path)
    return git_base, repo


def test_an_unrun_js_gate_is_named_in_the_ledger(tree):
    """Behaviour: when the eslint oracle does not execute, the summary says so in the tier it
    belongs to.

    Fails if the ledger is missing or reports the JS gate as anything other than not-run - which
    is the state in which a reader would have to infer non-participation from silence.
    """
    git_base, repo = tree
    res = _run(repo, git_base, repo / "my_module" / "static" / "src" / "widget.js")
    out = _out(res)

    assert res.returncode == EXIT_CANNOT_VERIFY, f"expected CANNOT-VERIFY. Output:\n{out}"
    assert _ledger(out).get(JS_TIER) == "DID NOT RUN", (
        f"the unrun JS oracle must be reported as DID NOT RUN. Output:\n{out}"
    )


def test_the_verdict_names_which_gate_did_not_run(tree):
    """Behaviour: the CANNOT-VERIFY line names the gate that did not run.

    Here the toolchain is irrelevant - no checkout declares the series - so a verdict that asserts
    one fixed cause sends the reader to fix something that is not broken.

    Fails if the verdict cannot say which gate is missing.
    """
    git_base, repo = tree
    res = _run(repo, git_base, repo / "my_module" / "static" / "src" / "widget.js")
    out = _out(res)

    verdict = [ln for ln in out.splitlines() if "RESULT: CANNOT-VERIFY" in ln]
    assert res.returncode == EXIT_CANNOT_VERIFY and len(verdict) == 1, (
        f"expected one CANNOT-VERIFY verdict. Output:\n{out}")
    assert "Tier 1 JS" in verdict[0], (
        f"the verdict must name the gate that did not run. Verdict: {verdict[0]!r}"
    )


def test_a_clean_tier_line_does_not_speak_for_the_whole_run(tree):
    """Behaviour: a tier's clean line is scoped to that tier.

    A bare `no issues` sitting under a gate that never ran reads as a clean run. The line carries
    its own scope so it cannot be quoted as the verdict.

    Fails if a clean line does not say which tier it covers.
    """
    git_base, repo = tree
    res = _run(repo, git_base, repo / "my_module" / "static" / "src" / "widget.js")
    out = _out(res)

    clean = [ln for ln in out.splitlines() if "no issues" in ln]
    # The static scan's own clean line says it covers its tier alone; no field carries that.
    scan = [ln for ln in clean if "Tier 2 static scan" in ln]
    assert scan and "Tier 2 only" in scan[0], f"Tier 2's clean line must scope itself. Output:\n{out}"
    assert all("Tier 2" in ln for ln in clean), (
        f"a clean line must name the tier it speaks for. Lines: {clean!r}"
    )


def test_a_python_only_change_never_claims_a_static_scan(tree):
    """Behaviour: with no .js/.xml/.scss file in scope, Tier 2 reports not-applicable - it does
    not claim to have scanned.

    Two empty source arrays spliced with a `:-` default yield two empty strings, a file list that
    is never empty: a Python-only change then takes the scan branch and reports itself clean.

    Fails if Tier 2 claims a run over an empty file set.
    """
    git_base, repo = tree
    res = _run(repo, git_base, repo / "my_module" / "models.py")
    out = _out(res)

    assert _ledger(out).get(STATIC_TIER) == "n/a", (
        f"Tier 2 must not claim a scan with no scannable file in scope. Output:\n{out}"
    )
    assert "Tier 2 static scan" not in out, (
        f"an empty scan must not be reported as a clean scan. Output:\n{out}"
    )


def test_the_ledger_is_printed_even_when_the_run_passes(tree):
    """Behaviour: the ledger is unconditional, not a failure-only diagnostic.

    A PASS whose ledger is hidden is the same false-green in a quieter costume: `ruff` absent is
    a WARN by contract, so a run can exit 0 with a gate that never executed.

    Fails if the ledger only appears on non-zero exits.
    """
    git_base, repo = tree
    # No JS/SCSS in scope and no eslint needed -> the run passes, with ruff or without it.
    res = _run(repo, git_base, repo / "my_module" / "models.py")
    out = _out(res)

    assert res.returncode == EXIT_PASS, out
    ledger = _ledger(out)
    assert set(ledger) >= {PYTHON_TIER, JS_TIER, STATIC_TIER, REFS_TIER}, (
        f"the ledger must print on every run. Output:\n{out}")
    assert ledger[JS_TIER] == "n/a", (
        f"a tier with nothing in scope must say so rather than stay silent. Output:\n{out}"
    )


def test_the_ledger_names_the_import_and_xpath_checks(tree):
    """Behaviour: the reference checks have their own ledger row, so a run that never executed
    them cannot be mistaken for one that found nothing.

    Fails if the row is missing, or claims a run when only a Python file was in scope.
    """
    git_base, repo = tree
    out = _out(_run(repo, git_base, repo / "my_module" / "static" / "src" / "widget.js"))
    assert _ledger(out).get(REFS_TIER) == "RAN", f"JS in scope must run the reference checks. Output:\n{out}"

    out = _out(_run(repo, git_base, repo / "my_module" / "models.py"))
    assert _ledger(out).get(REFS_TIER) == "n/a", f"no JS/XML in scope must read n/a, not RAN. Output:\n{out}"


def test_a_new_import_that_does_not_resolve_fails_the_whole_run(tree):
    """Behaviour: a new `@module/path` import whose file is missing is a BLOCK, so the run
    exits FAIL (1) - outranking the CANNOT-VERIFY the unresolved series would give alone.

    Fails if a dangling import only produces a note.
    """
    git_base, repo = tree
    bad = repo / "my_module" / "static" / "src" / "broken.js"
    bad.write_text(
        '/** @odoo-module **/\nimport { x } from "@my_module/not_there";\n', encoding="utf-8"
    )
    res = _run(repo, git_base, bad)
    out = _out(res)

    assert res.returncode == EXIT_FAIL, f"a dangling import must FAIL the run. Output:\n{out}"
    assert any("broken.js:2" in ln and "@my_module/not_there" in ln for ln in _findings(out, "BLOCK")), (
        f"the finding must name the file, line and import. Output:\n{out}")


def test_a_stylesheet_only_change_runs_the_colour_scheme_check_in_the_same_ledger_row(tree):
    """Behaviour: a change that touches only a stylesheet is inside the reference row - a
    literal colour it adds is counted as a WARN and the row says it ran.

    Fails if a stylesheet-only change leaves the row n/a, or its findings are not counted.
    """
    git_base, repo = tree
    sheet = repo / "my_module" / "static" / "src" / "panel.scss"
    sheet.write_text(".o_panel {\n    background-color: #ffffff;\n}\n", encoding="utf-8")
    out = _out(_run(repo, git_base, sheet))

    assert _ledger(out).get(REFS_TIER) == "RAN", f"a stylesheet in scope must run the row. Output:\n{out}"
    assert any("panel.scss:2" in ln for ln in _findings(out, "WARN ")), f"Output:\n{out}"
    counted = re.search(r"^ *WARN +issues *: (\d+)$", out, re.M)
    assert counted and int(counted.group(1)) > 0, f"the finding must be counted. Output:\n{out}"
