"""`make validate` fails when `claude plugin validate` fails a plugin, and skips it only without the CLI.

Each test copies the real Makefile into a throwaway project under `tmp_path` and runs `make validate`
with a PATH of its own: the `claude` on it is a stub or is absent, and PYTHON is a stub that records
the test and lint steps it is asked to run.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PLUGINS = sorted(
    manifest.parent.parent.relative_to(ROOT).as_posix()
    for manifest in ROOT.glob("plugins/*/.claude-plugin/plugin.json")
)
# The pytest step, the workflow lint and the orchestration lint.
PYTHON_STEPS = 3


def _executable(path: Path, body: str) -> None:
    path.write_text("#!/bin/sh\n" + body, encoding="utf-8")
    path.chmod(0o755)


def _validate(tmp_path: Path, *, claude: bool, failing_plugin: str = "") -> tuple[int, int]:
    """Run `make validate`; return its exit code and how many test and lint steps ran."""
    make, bash = shutil.which("make"), shutil.which("bash")
    if make is None:
        pytest.skip("make is not installed")

    project = tmp_path / "project"
    bindir = tmp_path / "bin"
    (project / "scripts").mkdir(parents=True)
    bindir.mkdir()
    shutil.copy(ROOT / "Makefile", project / "Makefile")
    shutil.copy(ROOT / "requirements.txt", project / "requirements.txt")
    (project / "scripts" / "ensure-venv.sh").write_text("exit 0\n", encoding="utf-8")
    (bindir / "bash").symlink_to(bash)

    steps = tmp_path / "python-steps"
    _executable(tmp_path / "python", f'echo "$*" >> "{steps}"\n')
    if claude:
        _executable(bindir / "claude", f'[ "$3" != "{failing_plugin}" ]\n')

    env = {k: v for k, v in os.environ.items() if k not in ("MAKEFLAGS", "MFLAGS", "MAKELEVEL")}
    env["PATH"] = str(bindir)
    result = subprocess.run(
        [make, "validate", f"VENV={tmp_path / 'venv'}", f"PYTHON={tmp_path / 'python'}"],
        cwd=project, env=env, capture_output=True, text=True, timeout=120,
    )
    ran = len(steps.read_text(encoding="utf-8").splitlines()) if steps.exists() else 0
    return result.returncode, ran


@pytest.mark.parametrize("plugin", PLUGINS)
def test_a_plugin_that_fails_cli_validation_fails_make_validate(tmp_path, plugin):
    code, _ = _validate(tmp_path, claude=True, failing_plugin=plugin)
    assert code != 0


def test_plugins_that_pass_cli_validation_go_on_to_the_test_and_lint_steps(tmp_path):
    assert _validate(tmp_path, claude=True) == (0, PYTHON_STEPS)


def test_without_the_claude_cli_the_test_and_lint_steps_still_run(tmp_path):
    assert _validate(tmp_path, claude=False) == (0, PYTHON_STEPS)
