"""`scripts/ci_rerun_decision.py` starts a CI run again only when every job that did not pass is
a job no runner picked up; a job that ran and failed, or that someone cancelled while it ran, is
never re-run on its own."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "ci_rerun_decision.py"
RERUN, LEAVE, UNREADABLE = 0, 1, 2

STEP = {"name": "Set up job", "status": "completed", "conclusion": "success", "number": 1}


def _job(name, conclusion, runner=True, steps=1):
    """A job as the Actions jobs API returns it; `runner=False` is one no runner ever took."""
    return {
        "name": name, "status": "completed", "conclusion": conclusion,
        "runner_id": 1000024928 if runner else 0,
        "runner_name": "GitHub Actions 1000024928" if runner else "",
        "runner_group_id": 0 if runner else 0,
        "steps": [dict(STEP, number=i + 1) for i in range(steps)],
    }


def _never_started(name):
    return _job(name, "cancelled", runner=False, steps=0)


def _decide(payload):
    text = payload if isinstance(payload, str) else "\n".join(json.dumps(job) for job in payload)
    return subprocess.run([sys.executable, str(SCRIPT)], input=text, capture_output=True, text=True)


def test_a_run_whose_only_red_jobs_never_got_a_runner_is_started_again():
    proc = _decide([_job("plugin schema + skill format", "success"),
                    _job("e2e install", "skipped", runner=False, steps=0),
                    _never_started("tests (macos, serial + install check)"),
                    _never_started("tests (macos, parallel 2/2 + browser deps)")])
    assert proc.returncode == RERUN, proc.stdout + proc.stderr
    assert "tests (macos, serial + install check)" in proc.stdout and "tests (macos, parallel 2/2 + browser deps)" in proc.stdout


def test_a_job_that_ran_and_failed_keeps_the_run_from_being_started_again():
    proc = _decide([_job("plugin schema + skill format", "failure"),
                    _never_started("tests (macos, parallel 2/2 + browser deps)")])
    assert proc.returncode == LEAVE, proc.stdout + proc.stderr
    assert "plugin schema + skill format" in proc.stdout


def test_a_job_cancelled_while_it_ran_is_not_one_no_runner_picked_up():
    proc = _decide([_job("tests (macos, serial + install check)", "cancelled", runner=True, steps=3)])
    assert proc.returncode == LEAVE, proc.stdout + proc.stderr


def test_a_job_that_timed_out_on_a_runner_is_not_started_again():
    proc = _decide([_job("tests (macos, serial + install check)", "timed_out"),
                    _never_started("browser deps install (macos-15-intel)")])
    assert proc.returncode == LEAVE, proc.stdout + proc.stderr


def test_a_run_with_no_red_job_is_left_alone():
    proc = _decide([_job("plugin schema + skill format", "success"),
                    _job("e2e install", "skipped", runner=False, steps=0)])
    assert proc.returncode == LEAVE, proc.stdout + proc.stderr


def test_the_jobs_are_read_in_every_shape_the_api_and_its_pager_give():
    jobs = [_job("plugin schema + skill format", "success"), _never_started("tests (macos, serial + install check)")]
    for payload in (json.dumps(jobs), json.dumps({"total_count": 2, "jobs": jobs}), jobs):
        assert _decide(payload).returncode == RERUN, payload


def test_unreadable_input_never_starts_a_run_again():
    proc = _decide("<html>502 Bad Gateway</html>")
    assert proc.returncode == UNREADABLE and proc.stderr.strip()
