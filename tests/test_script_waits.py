"""The waits of the scripts that run on a user's machine: the first pause is short, the pauses grow
up to the loop's interval and never past it, and the loop still gives up at its bound.

`sleep` is replaced by a recorder, so a wait of minutes runs at once and what is asserted is the
pauses the loop asked for.
"""
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from conftest import farm_path
from test_instance_ops_script import (
    _base_env, _make_fake_odoo_bin, _make_fake_python, _run, requires_bash,
)

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins" / "odoo-ai-agents" / "scripts"
STEP50 = SCRIPTS / "setup-steps" / "50-instance-spinup.sh"
POLL_LIB = SCRIPTS / "lib" / "poll_wait.sh"
PG_MODE = SCRIPTS / "lib" / "pg_mode.sh"


def _function(script: Path, name: str, indent: str = "") -> str:
    """The text of one shell function of `script`, so it runs with its callees replaced."""
    found = re.search(rf"^{indent}{name}\(\) \{{\n.*?^{indent}\}}\n",
                      script.read_text(encoding="utf-8"), re.M | re.S)
    assert found, f"{script.name} declares no {name}()"
    return found.group(0)


def _bash(body: str, **kwargs) -> subprocess.CompletedProcess:
    return subprocess.run(["bash", "-c", "set -euo pipefail\n" + body], capture_output=True,
                          text=True, timeout=30, **kwargs)


def _recording_sleep(tmp_path: Path, then: str = "exit 0"):
    """A PATH directory whose `sleep` records the pause it was asked for, then runs `then`."""
    stubs = tmp_path / "sleep-stub"
    stubs.mkdir()
    log = tmp_path / "pauses.log"
    stub = stubs / "sleep"
    stub.write_text(f'#!/bin/sh\necho "$1" >> "{log}"\n{then}\n', encoding="utf-8")
    stub.chmod(0o755)
    return stubs, log


def _pauses(log: Path) -> list:
    return [float(line) for line in log.read_text().split()] if log.exists() else []


def _assert_grows_to(pauses: list, interval: float) -> None:
    """A first pause well under the interval, then never shorter until the interval is reached,
    and never longer than it. The last pause may be cut short by the bound."""
    assert pauses[0] <= interval / 5, pauses
    assert max(pauses) == interval, pauses
    assert pauses[:-1] == sorted(pauses[:-1]), pauses


# --------------------------------------------------------------------------- #
# the readiness poll of step 50
# --------------------------------------------------------------------------- #
def _poll_until_up(tmp_path: Path, timeout_s: int, ready_from_probe: int):
    """Run the step's own `_poll_until_up` against a server ready from the given probe on."""
    log = tmp_path / "pauses.log"
    body = f"""
    . "{POLL_LIB}"
    SPINUP_TIMEOUT={timeout_s}; probes=0
    sleep() {{ echo "$1" >> "{log}"; }}
    _probe_ready() {{ probes=$((probes + 1)); _last_ready_path=/s; (( probes >= {ready_from_probe} )); }}
    _probe_ready_fallback() {{ echo FALLBACK; return 1; }}
    {_function(STEP50, "_poll_until_up")}
    rc=0; _poll_until_up 1 || rc=$?
    echo "rc=$rc probes=$probes"
    """
    res = _bash(body)
    assert res.returncode == 0, res.stderr
    return res.stdout, _pauses(log)


@requires_bash
@pytest.mark.parametrize("timeout_s", [120, 10])
def test_the_readiness_poll_gives_up_at_spinup_timeout_after_growing_pauses(tmp_path, timeout_s):
    out, pauses = _poll_until_up(tmp_path, timeout_s, ready_from_probe=10_000)
    assert "rc=1 " in out and "FALLBACK" in out, out
    assert round(sum(pauses), 3) == timeout_s, pauses
    _assert_grows_to(pauses, 3.0)


@requires_bash
def test_the_readiness_poll_sees_an_early_server_within_a_second(tmp_path):
    out, pauses = _poll_until_up(tmp_path, 120, ready_from_probe=2)
    assert "rc=0 probes=2" in out, out
    assert len(pauses) == 1 and pauses[0] < 1.0, pauses


# --------------------------------------------------------------------------- #
# stopping a failed spin-up
# --------------------------------------------------------------------------- #
@requires_bash
def test_the_stop_of_a_server_that_will_not_exit_escalates_at_the_grace(tmp_path):
    log = tmp_path / "pauses.log"
    res = _bash(f"""
    . "{POLL_LIB}"
    SPINUP_STOP_GRACE=10
    sleep() {{ echo "$1" >> "{log}"; }}
    ps() {{ echo 4242; }}
    kill() {{ [[ "$1" == "-0" ]] || echo "signal $1"; return 0; }}
    {_function(STEP50, "_stop_group_local", indent="    ")}
    _stop_group_local 4242
    """)
    assert res.returncode == 0, res.stderr
    assert res.stdout.split("\n")[:2] == ["signal -TERM", "signal -KILL"], res.stdout
    pauses = _pauses(log)
    assert round(sum(pauses), 3) == 10, pauses
    _assert_grows_to(pauses, 1.0)


# --------------------------------------------------------------------------- #
# step 55: wait-log, the test verb
# --------------------------------------------------------------------------- #
@requires_bash
@pytest.mark.parametrize("interval, longest", [((), 5.0), (("--interval", "2"), 2.0)],
                         ids=["default-interval", "given-interval"])
def test_wait_log_times_out_at_its_bound_after_growing_pauses(tmp_path, interval, longest):
    stubs, log = _recording_sleep(tmp_path)
    build_log = tmp_path / "build.log"
    build_log.write_text("2026-01-01 00:00:00,000 1 INFO db odoo: loading\n", encoding="utf-8")
    env = _base_env(tmp_path)
    env["PATH"] = f"{stubs}:{env['PATH']}"
    res = _run("wait-log", "--log", str(build_log), "--timeout", "20", *interval, env=env)
    assert res.returncode == 2, res.stdout + res.stderr
    assert "BUILD_RESULT=timeout" in res.stdout.splitlines()
    pauses = _pauses(log)
    assert round(sum(pauses), 3) == 20, pauses
    _assert_grows_to(pauses, longest)


def _test_verb(tmp_path: Path, odoo_body: str, stubs: Path, grace: str):
    fake_bin = _make_fake_odoo_bin(tmp_path, exit_code=0, extra_output=odoo_body)
    fake_py = _make_fake_python(tmp_path, odoo_bin_path=fake_bin)
    addons = tmp_path / "addons"
    addons.mkdir()
    env = _base_env(tmp_path)
    env["ODOO_BIN"] = str(fake_bin)
    env["ODOO_AI_TEST_SHUTDOWN_GRACE"] = grace
    env["PATH"] = f"{stubs}:{env['PATH']}"
    return _run("test", "--db", "testdb", "--python", str(fake_py), "--addons", str(addons),
                "--modules", "sale", env=env, timeout=25)


@requires_bash
def test_the_test_verb_notices_a_finished_run_in_under_a_second(tmp_path):
    stubs, log = _recording_sleep(tmp_path, then='exec /bin/sleep "$@"')
    res = _test_verb(tmp_path, "/bin/sleep 1.5\n", stubs, grace="30")
    assert "LOG_PATH=" in res.stdout, res.stdout + res.stderr
    pauses = _pauses(log)
    assert pauses and pauses[0] < 0.5 and max(pauses) <= 1.0, pauses


@requires_bash
def test_the_test_verb_kills_a_run_that_ignores_term_after_ten_seconds_of_pauses(tmp_path):
    stubs, log = _recording_sleep(tmp_path)
    body = (
        "trap '' TERM\n"
        'echo "2026-01-01 00:00:01,000 1 INFO testdb odoo.service.server: Initiating shutdown"\n'
        "while :; do /bin/sleep 0.05; done\n"
    )
    res = _test_verb(tmp_path, body, stubs, grace="0")
    assert "LOG_PATH=" in res.stdout, res.stdout + res.stderr
    pauses = _pauses(log)
    # The escalation restarts the pacing, so its pauses begin at the last first-pause.
    escalation = pauses[len(pauses) - 1 - pauses[::-1].index(pauses[0]):]
    assert round(sum(escalation), 3) == 10, escalation
    _assert_grows_to(escalation, 1.0)


# --------------------------------------------------------------------------- #
# the bounded runner on a host with no `timeout`
# --------------------------------------------------------------------------- #
@requires_bash
def test_the_bounded_runner_notices_a_quick_command_in_under_a_second(tmp_path, path_farm):
    stubs, log = _recording_sleep(tmp_path, then='exec /bin/sleep "$@"')
    path = farm_path(path_farm(drop=("timeout",)), stubs)
    res = subprocess.run(
        [shutil.which("bash"), "-c", f'. "{PG_MODE}"; pg_bounded_run 20 /bin/sleep 1.5'],
        capture_output=True, text=True, timeout=30, env={"PATH": path},
    )
    assert res.returncode == 0, res.stderr
    pauses = _pauses(log)
    assert pauses and pauses[0] < 0.5 and max(pauses) <= 1.0, pauses
