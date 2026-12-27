"""One operation of a setup step starts the Python interpreter as few times as its logic needs.

Every start is counted by a `sitecustomize` module on PYTHONPATH, which each interpreter imports
however it was launched.
"""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from conftest import run_and_reap
from test_setup_browser_drift import OPTIN, STEP12, _make_world, _spec, _write_claude_config
from test_step45_50_harden import (
    ALLOC, STEP50, _make_step50_spinup_env, _stop_servers, requires_bash,
)

LIB = STEP12.parent.parent / "lib" / "browser-mcp-servers.sh"


def _counted(tmp_path: Path, env: dict):
    """`env` plus the counter, and a reader of the command lines the interpreters were given."""
    site = tmp_path / "site"
    site.mkdir(exist_ok=True)
    log = tmp_path / "starts.log"
    (site / "sitecustomize.py").write_text(
        "import os, sys\n"
        "with open(os.environ['STARTS_LOG'], 'a') as fh:\n"
        "    fh.write(' '.join(sys.orig_argv[1:]).replace('\\n', ' ') + '\\n')\n",
        encoding="utf-8")

    def starts() -> list:
        return log.read_text(encoding="utf-8").splitlines() if log.exists() else []

    return dict(env, PYTHONPATH=str(site), STARTS_LOG=str(log)), starts


@requires_bash
def test_sourcing_the_browser_lib_starts_the_interpreter_once(tmp_path):
    env, starts = _counted(tmp_path, _make_world(tmp_path)["env"])
    res = subprocess.run(
        ["bash", "-c", f'. "{LIB}"; echo "${{#BROWSER_MCP_ALL_SERVERS[@]}} $BROWSER_MCP_CHROME_PIN"'],
        env=env, capture_output=True, text=True, timeout=60)
    assert res.returncode == 0 and res.stdout.startswith("6 chrome-devtools-mcp@"), res.stdout
    assert len(starts()) == 1, starts()


@requires_bash
@pytest.mark.parametrize("verb, registered", [("check", True), ("apply", False)])
def test_step_12_needs_three_starts_whatever_the_number_of_families(tmp_path, verb, registered):
    """The preflight, the lib's values, and one read of every family's registration."""
    world = _make_world(tmp_path)
    world["env"]["CLAUDE_BIN"] = shutil.which("true")
    if registered:
        _write_claude_config(world, {s: _spec(world, s) for s in OPTIN})
    env, starts = _counted(tmp_path, world["env"])
    res = subprocess.run(["bash", str(STEP12), verb], env=env, capture_output=True, text=True,
                         timeout=60)
    assert res.returncode == 0, res.stdout + res.stderr
    assert len(starts()) == 3, starts()


@requires_bash
def test_an_exclusive_spinup_reads_the_lease_registry_once_before_the_launch_and_once_after(tmp_path):
    """One read gives every fact the lease states; the second asks, after the launch, whether the
    lease is still an unserved reservation."""
    env, home, _launch_log = _make_step50_spinup_env(tmp_path, curl_mode="up_after_launch")
    acquired = subprocess.run(
        [os.sys.executable, str(ALLOC), "acquire", "--series", "17.0", "--mode", "exclusive",
         "--db-name", "odoo_17_0_t_counted", "--run-id", "run-counted", "--no-create"],
        capture_output=True, text=True, env=env, timeout=60)
    assert acquired.returncode == 0, acquired.stderr
    token = next(line.split("=", 1)[1].strip("'") for line in acquired.stdout.splitlines()
                 if line.startswith("ALLOC_TOKEN="))
    env, starts = _counted(tmp_path, env)
    try:
        res = run_and_reap(
            ["bash", str(STEP50), "apply", "--version", "17.0", "--exclusive",
             "--db-name", "odoo_17_0_t_counted", "--http-port", "18271", "--port-key", "http_port",
             "--alloc-token", token], env=env, timeout=30)
    finally:
        _stop_servers(home)
    assert res.returncode == 0, res.stdout + res.stderr
    reads = [line for line in starts() if "allocator.py list " in line]
    assert len(reads) == 2, starts()
