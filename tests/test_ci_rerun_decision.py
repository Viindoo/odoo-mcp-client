"""CI starts a `validate` or `tests-macos` run again when it is red only because GitHub stopped its
jobs - no runner picked them up, or they exceeded their time limit - and makes an unpublished master
commit visible.

`scripts/ci_rerun_decision.py` decides from the jobs and annotations it is given; a job that ran and
failed, or that someone cancelled while it ran, is never started again, and neither is a run a
person or a newer push cancelled. A job no runner picked up is started again on every attempt the
workflow allows; a job stopped at its time limit only once, on the first attempt.
`.github/workflows/rerun-unassigned.yml` fetches that data, starts the jobs again within the
attempt limit, and ends red for a master push that stays unpublished, which only a `validate` run
decides.

The three cases under `tests/fixtures/ci_runs/` are GitHub API objects of real runs, trimmed to the
fields the rule reads: `timeout` (a master push run, one job stopped at its time limit),
`unassigned` (a pull request run, two jobs no runner picked up) and `cancelled` (a pull request run
a person cancelled while four jobs were queued)."""
import json
import os
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "ci_rerun_decision.py"
WORKFLOW = ROOT / ".github" / "workflows" / "rerun-unassigned.yml"
# The workflows whose stopped jobs are started again: the release gate, and the suite on macOS.
GATE, MACOS = (yaml.safe_load((ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8"))["name"]
               for name in ("validate.yml", "tests-macos.yml"))
FIXTURES = ROOT / "tests" / "fixtures" / "ci_runs"
RERUN, LEAVE, UNREADABLE = 0, 1, 2

STEP = {"name": "Set up job", "status": "completed", "conclusion": "success", "number": 1}
TIME_LIMIT = "The job has exceeded the maximum execution time of 15m0s"
TIME_LIMIT_ON_RUNNER = "The job running on runner GitHub Actions 7 has exceeded the maximum execution time of 30 minutes."
NO_RUNNER = "The job was not acquired by Runner of type hosted even after multiple attempts"


# --- the data ----------------------------------------------------------------------------------------

def _lines(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _case(name):
    """(run facts, jobs, annotation records) of one real run."""
    run = json.loads((FIXTURES / "runs.json").read_text(encoding="utf-8"))[name]
    return run, _lines(FIXTURES / f"{name}-jobs.jsonl"), _lines(FIXTURES / f"{name}-annotations.jsonl")


_next_id = iter(range(9000, 10 ** 6))


def _job(name, conclusion, runner=True, steps=1):
    """A job as the Actions jobs API returns it; `runner=False` is one no runner ever took."""
    return {
        "id": next(_next_id), "name": name, "status": "completed", "conclusion": conclusion,
        "runner_id": 1000024928 if runner else 0,
        "runner_name": "GitHub Actions 1000024928" if runner else "",
        "steps": [dict(STEP, number=i + 1) for i in range(steps)],
    }


def _never_started(name):
    return _job(name, "cancelled", runner=False, steps=0)


def _stopped_at_the_limit(name):
    """A job that ran, was cancelled by GitHub at its time limit, and the annotation that says so."""
    job = _job(name, "cancelled", steps=3)
    return job, _note(job, TIME_LIMIT)


def _note(job, message, level="failure"):
    return {"job_id": job["id"], "annotations": [{"annotation_level": level, "message": message}]}


def _never_started_note(job):
    """The annotation GitHub puts on a job no runner picked up."""
    return _note(job, NO_RUNNER)


def _decide(jobs, run="failure", notes=None, tmp_path=None, attempt=1):
    """Runs the script on jobs and annotation records the way the workflow runs it."""
    args = [sys.executable, str(SCRIPT), "--run-conclusion", run, "--attempt", str(attempt)]
    if notes is not None:
        path = tmp_path / "annotations.jsonl"
        path.write_text("".join(json.dumps(n) + "\n" for n in notes), encoding="utf-8")
        args += ["--annotations", str(path)]
    text = jobs if isinstance(jobs, str) else "\n".join(json.dumps(job) for job in jobs)
    return subprocess.run(args, input=text, capture_output=True, text=True)


def _decide_case(name, tmp_path):
    run, jobs, notes = _case(name)
    return _decide(jobs, run["conclusion"], notes, tmp_path, run["run_attempt"])


# --- the three real runs -------------------------------------------------------------------------------

def test_a_master_push_run_with_one_job_stopped_at_its_time_limit_is_started_again(tmp_path):
    proc = _decide_case("timeout", tmp_path)
    assert proc.returncode == RERUN, proc.stdout + proc.stderr
    assert "browser deps install (ubuntu-22.04)" in proc.stdout


def test_a_run_whose_only_red_jobs_no_runner_picked_up_is_started_again(tmp_path):
    proc = _decide_case("unassigned", tmp_path)
    assert proc.returncode == RERUN, proc.stdout + proc.stderr
    assert "tests (macos, serial + install check)" in proc.stdout
    assert "tests (macos, parallel 2/2 + browser deps)" in proc.stdout


def test_a_run_a_person_cancelled_while_jobs_were_queued_is_left_alone_though_the_jobs_look_unassigned(tmp_path):
    run, jobs, notes = _case("cancelled")
    assert run["conclusion"] == "cancelled"
    red = [j for j in jobs if j["conclusion"] == "cancelled"]
    assert red and not any(j["runner_id"] or j["steps"] for j in red), "the shape of a job no runner picked up"
    proc = _decide(jobs, run["conclusion"], notes, tmp_path)
    assert proc.returncode == LEAVE, proc.stdout + proc.stderr


# --- the rules, one at a time ------------------------------------------------------------------------

def test_a_run_whose_only_red_jobs_never_got_a_runner_is_started_again_with_no_annotation_at_all():
    proc = _decide([_job("plugin schema + skill format", "success"),
                    _job("e2e install", "skipped", runner=False, steps=0),
                    _never_started("tests (macos, serial + install check)"),
                    _never_started("tests (macos, parallel 2/2 + browser deps)")])
    assert proc.returncode == RERUN, proc.stdout + proc.stderr


def test_a_job_that_ran_and_failed_keeps_the_run_from_being_started_again():
    proc = _decide([_job("plugin schema + skill format", "failure"),
                    _never_started("tests (macos, parallel 2/2 + browser deps)")])
    assert proc.returncode == LEAVE, proc.stdout + proc.stderr
    assert "plugin schema + skill format" in proc.stdout


def test_a_job_that_ran_and_failed_keeps_a_run_with_a_timed_out_job_from_being_started_again(tmp_path):
    slow, note = _stopped_at_the_limit("browser deps install (ubuntu-22.04)")
    for run in ("failure", "cancelled"):
        proc = _decide([slow, _job("plugin schema + skill format", "failure")], run, [note], tmp_path)
        assert proc.returncode == LEAVE, (run, proc.stdout + proc.stderr)
        assert "plugin schema + skill format" in proc.stdout and "browser deps install" not in proc.stdout


def test_a_job_cancelled_while_it_ran_without_the_time_limit_annotation_is_not_started_again(tmp_path):
    job = _job("tests (macos, serial + install check)", "cancelled", steps=3)
    for notes in (None, [], [_note(job, "The operation was canceled.")], [_note(job, "The run was canceled by @someone.")]):
        proc = _decide([job], "failure", notes, tmp_path)
        assert proc.returncode == LEAVE, (notes, proc.stdout + proc.stderr)


def test_the_time_limit_annotation_of_one_job_does_not_excuse_another_job_cancelled_while_it_ran(tmp_path):
    slow, note = _stopped_at_the_limit("browser deps install (ubuntu-22.04)")
    other = _job("tests (macos, serial + install check)", "cancelled", steps=3)
    proc = _decide([slow, other], "failure", [note], tmp_path)
    assert proc.returncode == LEAVE, proc.stdout + proc.stderr
    assert "tests (macos, serial + install check)" in proc.stdout


def test_a_job_that_timed_out_without_the_annotation_is_not_started_again():
    proc = _decide([_job("tests (macos, serial + install check)", "timed_out"),
                    _never_started("browser deps install (macos-15-intel)")])
    assert proc.returncode == LEAVE, proc.stdout + proc.stderr


def test_a_reworded_time_limit_annotation_leaves_the_run_alone_instead_of_starting_it_again(tmp_path):
    for message in ("The job exceeded its allowed run time of 15m0s", "", "Timed out",
                    "Note: The job has exceeded the maximum execution time of 15m0s"):
        job = _job("browser deps install (ubuntu-22.04)", "cancelled", steps=3)
        for run in ("failure", "cancelled"):
            proc = _decide([job], run, [_note(job, message)], tmp_path)
            assert proc.returncode == LEAVE, (message, run, proc.stdout + proc.stderr)


def test_a_time_limit_message_that_is_only_a_notice_is_not_a_job_stopped_at_its_limit(tmp_path):
    job = _job("browser deps install (ubuntu-22.04)", "cancelled", steps=3)
    assert _decide([job], "failure", [_note(job, TIME_LIMIT, level="notice")], tmp_path).returncode == LEAVE


def test_a_job_stopped_at_its_limit_and_a_job_no_runner_picked_up_are_started_again_together(tmp_path):
    slow, note = _stopped_at_the_limit("browser deps install (ubuntu-22.04)")
    queued = _never_started("tests (macos, serial + install check)")
    jobs = [_job("plugin schema + skill format", "success"), slow, queued]
    for run in ("failure", "cancelled"):
        proc = _decide(jobs, run, [note, _never_started_note(queued)], tmp_path)
        assert proc.returncode == RERUN, (run, proc.stdout + proc.stderr)
        assert "browser deps install (ubuntu-22.04)" in proc.stdout and "tests (macos, serial + install check)" in proc.stdout


def test_a_cancelled_run_with_only_jobs_no_runner_picked_up_is_left_alone_with_or_without_annotations(tmp_path):
    jobs = [_job("plugin schema + skill format", "success"), _never_started("tests (macos, serial + install check)")]
    assert _decide(jobs, "cancelled").returncode == LEAVE
    assert _decide(jobs, "cancelled", [], tmp_path).returncode == LEAVE
    note = _note(jobs[1], "The run was canceled by @someone.")
    assert _decide(jobs, "cancelled", [note], tmp_path).returncode == LEAVE
    assert _decide(jobs, "cancelled", [_never_started_note(jobs[1])], tmp_path).returncode == LEAVE, \
        "GitHub's own word that no runner took the job is not enough without a job that timed out"
    assert _decide(jobs, "failure").returncode == RERUN, "the same jobs in a run that ended red"


def test_a_job_cancelled_while_it_ran_is_not_one_no_runner_picked_up():
    proc = _decide([_job("tests (macos, serial + install check)", "cancelled", runner=True, steps=3)])
    assert proc.returncode == LEAVE, proc.stdout + proc.stderr


def test_a_run_with_no_red_job_is_left_alone():
    proc = _decide([_job("plugin schema + skill format", "success"),
                    _job("e2e install", "skipped", runner=False, steps=0)])
    assert proc.returncode == LEAVE, proc.stdout + proc.stderr


@pytest.mark.parametrize("run", ["success", "skipped", "timed_out", "action_required", "startup_failure", "stale", ""])
def test_only_a_run_that_ended_failure_or_cancelled_is_started_again(run):
    proc = _decide([_never_started("tests (macos, serial + install check)")], run)
    assert proc.returncode == LEAVE, proc.stdout + proc.stderr


def test_the_jobs_are_read_in_every_shape_the_api_and_its_pager_give():
    jobs = [_job("plugin schema + skill format", "success"), _never_started("tests (macos, serial + install check)")]
    for payload in (json.dumps(jobs), json.dumps({"total_count": 2, "jobs": jobs}), jobs):
        assert _decide(payload).returncode == RERUN, payload


def test_the_annotations_of_a_job_the_pager_split_over_several_lines_are_read_together(tmp_path):
    job = _job("browser deps install (ubuntu-22.04)", "cancelled", steps=3)
    notes = [_note(job, "The operation was canceled."), _note(job, TIME_LIMIT)]
    assert _decide([job], "failure", notes, tmp_path).returncode == RERUN
    assert _decide([job], "failure", notes[::-1], tmp_path).returncode == RERUN


def test_unreadable_input_never_starts_a_run_again(tmp_path):
    proc = _decide("<html>502 Bad Gateway</html>")
    assert proc.returncode == UNREADABLE and proc.stderr.strip()
    job = _never_started("tests (macos, serial + install check)")
    garbled = subprocess.run([sys.executable, str(SCRIPT), "--run-conclusion", "failure", "--attempt", "1",
                              "--annotations", str(tmp_path / "missing.jsonl")],
                             input=json.dumps(job), capture_output=True, text=True)
    assert garbled.returncode == UNREADABLE and garbled.stderr.strip()
    (tmp_path / "bad.jsonl").write_text("not json\n", encoding="utf-8")
    bad = subprocess.run([sys.executable, str(SCRIPT), "--run-conclusion", "failure", "--attempt", "1",
                          "--annotations", str(tmp_path / "bad.jsonl")],
                         input=json.dumps(job), capture_output=True, text=True)
    assert bad.returncode == UNREADABLE


def test_a_call_that_does_not_say_how_the_run_ended_or_which_attempt_it_was_never_starts_a_run_again():
    job = _never_started("tests (macos, serial + install check)")
    for args in ([], ["--run-conclusion", "failure"], ["--attempt", "1"], ["--run-conclusion", "failure", "--attempt", "first"]):
        proc = subprocess.run([sys.executable, str(SCRIPT), *args], input=json.dumps(job), capture_output=True, text=True)
        assert proc.returncode == UNREADABLE, args


def test_a_job_name_with_a_line_break_cannot_split_the_one_line_message():
    proc = _decide([_job("tests\n::error::injected", "failure")])
    assert proc.returncode == LEAVE
    assert len(proc.stdout.strip().splitlines()) == 1


# --- a job stopped at its time limit is started again once --------------------------------------------

def test_the_real_run_with_a_job_stopped_at_its_time_limit_is_left_alone_when_it_is_a_later_attempt(tmp_path):
    run, jobs, notes = _case("timeout")
    assert _decide(jobs, run["conclusion"], notes, tmp_path, attempt=1).returncode == RERUN
    for attempt in (2, 3, 5):
        proc = _decide(jobs, run["conclusion"], notes, tmp_path, attempt=attempt)
        assert proc.returncode == LEAVE, (attempt, proc.stdout)
        assert "browser deps install (ubuntu-22.04)" in proc.stdout


def test_a_job_cancelled_while_a_step_ran_at_its_time_limit_is_started_again_once_and_not_after(tmp_path):
    job = _job("tests (ubuntu-latest, serial)", "cancelled", steps=6)
    note = _note(job, "The job has exceeded the maximum execution time of 30m0s")
    for run in ("failure", "cancelled"):
        assert _decide([job], run, [note], tmp_path, attempt=1).returncode == RERUN, run
        for attempt in (2, 3, 4, 5):
            assert _decide([job], run, [note], tmp_path, attempt=attempt).returncode == LEAVE, (run, attempt)


def test_a_job_no_runner_picked_up_is_started_again_on_every_attempt_the_workflow_allows(tmp_path):
    run, jobs, notes = _case("unassigned")
    for attempt in (1, 2, 3, 4):
        assert _decide(jobs, run["conclusion"], notes, tmp_path, attempt).returncode == RERUN, attempt
    queued = _never_started("tests (macos, serial + install check)")
    assert _decide([queued], "failure", None, tmp_path, attempt=4).returncode == RERUN


def test_a_job_that_timed_out_on_an_earlier_attempt_is_a_job_that_ran_and_ended_red_next_to_one_no_runner_picked_up(tmp_path):
    slow, note = _stopped_at_the_limit("browser deps install (ubuntu-22.04)")
    queued = _never_started("tests (macos, serial + install check)")
    proc = _decide([slow, queued], "failure", [note], tmp_path, attempt=2)
    assert proc.returncode == LEAVE and "browser deps install (ubuntu-22.04)" in proc.stdout
    assert "tests (macos, serial + install check)" not in proc.stdout


# --- a run somebody cancelled: a queued job counts only when GitHub says no runner took it --------------

def test_a_queued_job_of_a_run_somebody_cancelled_keeps_the_run_from_being_started_again_even_after_a_timeout(tmp_path):
    run, jobs, notes = _case("cancelled")
    slow, note = _stopped_at_the_limit("browser deps install (ubuntu-22.04)")
    proc = _decide(jobs + [slow], "cancelled", notes + [note], tmp_path)
    assert proc.returncode == LEAVE, proc.stdout
    assert "browser deps install (macos-15)" in proc.stdout and "browser deps install (ubuntu-22.04)" not in proc.stdout


def test_a_cancelled_run_with_a_timed_out_job_and_jobs_github_says_no_runner_took_is_started_again(tmp_path):
    _, jobs, notes = _case("unassigned")
    slow, note = _stopped_at_the_limit("browser deps install (ubuntu-22.04)")
    proc = _decide(jobs + [slow], "cancelled", notes + [note], tmp_path)
    assert proc.returncode == RERUN, proc.stdout
    assert "tests (macos, serial + install check)" in proc.stdout and "browser deps install (ubuntu-22.04)" in proc.stdout


def test_one_queued_job_without_githubs_word_that_no_runner_took_it_keeps_a_cancelled_run_from_being_started_again(tmp_path):
    slow, note = _stopped_at_the_limit("browser deps install (ubuntu-22.04)")
    taken, other = _never_started("tests (macos, serial + install check)"), _never_started("tests (macos, parallel 2/2)")
    notes = [note, _never_started_note(taken), _note(other, "The run was canceled by @someone.")]
    proc = _decide([slow, taken, other], "cancelled", notes, tmp_path)
    assert proc.returncode == LEAVE and "tests (macos, parallel 2/2)" in proc.stdout
    for message in ("The job was canceled.", "The job was not acquired by an agent.", "The run was canceled by @someone."):
        notes = [note, _never_started_note(taken), _note(other, message)]
        assert _decide([slow, taken, other], "cancelled", notes, tmp_path).returncode == LEAVE, message


def test_in_a_run_that_ended_red_the_shape_of_a_job_no_runner_picked_up_is_enough_as_before(tmp_path):
    _, jobs, _ = _case("unassigned")
    assert _decide(jobs, "failure", None, tmp_path).returncode == RERUN
    assert _decide(jobs, "failure", [], tmp_path).returncode == RERUN


# --- the two wordings of the time-limit annotation -----------------------------------------------------

@pytest.mark.parametrize("message", [TIME_LIMIT, TIME_LIMIT_ON_RUNNER])
def test_both_wordings_of_the_time_limit_annotation_are_a_job_stopped_at_its_limit(tmp_path, message):
    job = _job("tests (ubuntu-latest, serial)", "cancelled", steps=6)
    assert _decide([job], "cancelled", [_note(job, message)], tmp_path).returncode == RERUN


# --- the workflow: which condition starts the jobs again, which ends the run red ------------------------

def _workflow():
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def _steps():
    return {step.get("id") or step.get("name"): step for step in _workflow()["jobs"]["rerun"]["steps"]}


def _when(condition, run=None, steps=None, cancelled=False, workflow=GATE):
    """A step or job `if` evaluated for a finished run of `workflow`: the contexts it reads, the
    functions `cancelled()` and `!`, `&&`, `||`, `==`, `!=`, `<`."""
    run = dict({"conclusion": "failure", "event": "push", "head_branch": "master", "run_attempt": 1}, **(run or {}))
    contexts = {"github": SimpleNamespace(event=SimpleNamespace(workflow=SimpleNamespace(name=workflow),
                                                                workflow_run=SimpleNamespace(**run))),
                "steps": SimpleNamespace(**{k: SimpleNamespace(outcome=v.get("outcome"), outputs=SimpleNamespace(**v.get("outputs", {})))
                                            for k, v in (steps or {}).items()})}
    text = re.sub(r"\s+", " ", str(condition).replace("${{", "").replace("}}", "")).strip()
    text = text.replace("cancelled()", "job_cancelled").replace("&&", " and ").replace("||", " or ")
    text = re.sub(r"!(?!=)", " not ", text)
    return bool(eval(text, {"__builtins__": {}}, dict(contexts, job_cancelled=cancelled)))


def test_the_workflow_looks_at_every_watched_run_that_did_not_succeed_and_nothing_else():
    job = _workflow()["jobs"]["rerun"]
    for conclusion in ("failure", "cancelled", "timed_out", "startup_failure"):
        assert _when(job["if"], {"conclusion": conclusion}), conclusion
    assert not _when(job["if"], {"conclusion": "success"})


def test_the_workflow_runs_after_validate_and_the_macos_suite_and_never_checks_out_the_run_it_looks_at():
    workflow = _workflow()
    triggers = workflow.get("on") or workflow[True]
    assert list(triggers) == ["workflow_run"]
    assert sorted(triggers["workflow_run"]["workflows"]) == sorted([GATE, MACOS])
    assert triggers["workflow_run"]["types"] == ["completed"]
    for step in workflow["jobs"]["rerun"]["steps"]:
        if str(step.get("uses", "")).startswith("actions/checkout"):
            assert not step.get("with"), "a checkout of another ref than the default branch"


def test_the_workflow_asks_for_the_least_permission_that_lets_it_read_annotations_and_start_jobs_again():
    workflow = _workflow()
    assert workflow["permissions"] == {"actions": "write", "checks": "read", "contents": "read"}
    assert "permissions" not in workflow["jobs"]["rerun"]


@pytest.mark.parametrize("attempt,started", [(1, True), (2, True), (3, True), (4, True), (5, False), (6, False), (9, False)])
def test_the_jobs_are_started_again_four_times_and_never_after_the_fifth_attempt(attempt, started):
    again = _steps()["again"]
    decided = {"decide": {"outputs": {"rerun": "true"}}}
    assert _when(again["if"], {"run_attempt": attempt}, decided) is started


@pytest.mark.parametrize("attempt,started", [(1, True), (4, True), (5, False)])
def test_a_macos_suite_run_is_started_again_within_the_same_limit_as_validate(attempt, started):
    decided = {"decide": {"outputs": {"rerun": "true"}}}
    for conclusion in ("failure", "cancelled"):
        assert _when(_workflow()["jobs"]["rerun"]["if"], {"conclusion": conclusion}, workflow=MACOS)
    assert _when(_steps()["again"]["if"], {"run_attempt": attempt}, decided, workflow=MACOS) is started


def test_the_jobs_are_not_started_again_when_the_rule_says_no():
    again = _steps()["again"]
    for output in ("false", ""):
        assert not _when(again["if"], {"run_attempt": 1}, {"decide": {"outputs": {"rerun": output}}})


def _ends_red(event, branch, again_outcome, conclusion="failure", cancelled=False, workflow=GATE):
    step = _steps()["Fail, naming the master commit that is not published"]
    return _when(step["if"], {"event": event, "head_branch": branch, "conclusion": conclusion},
                 {"again": {"outcome": again_outcome}}, cancelled, workflow)


@pytest.mark.parametrize("conclusion", ["failure", "cancelled", "timed_out"])
@pytest.mark.parametrize("again_outcome", ["skipped", "failure"])
def test_a_master_push_run_that_is_not_started_again_ends_the_workflow_red(conclusion, again_outcome):
    assert _ends_red("push", "master", again_outcome, conclusion)


def test_a_master_push_run_that_was_started_again_does_not_end_the_workflow_red():
    assert not _ends_red("push", "master", "success")


@pytest.mark.parametrize("event,branch", [("pull_request", "some-branch"), ("pull_request", "master"),
                                          ("push", "some-branch"), ("workflow_dispatch", "master")])
def test_a_run_that_is_not_a_push_to_master_never_ends_the_workflow_red(event, branch):
    for again_outcome in ("skipped", "failure", "success"):
        assert not _ends_red(event, branch, again_outcome)


@pytest.mark.parametrize("conclusion", ["failure", "cancelled", "timed_out"])
@pytest.mark.parametrize("again_outcome", ["skipped", "failure"])
def test_a_macos_suite_run_of_master_never_reports_an_unpublished_commit(conclusion, again_outcome):
    assert not _ends_red("push", "master", again_outcome, conclusion, workflow=MACOS)


def test_a_workflow_cancelled_from_outside_does_not_report_an_unpublished_commit():
    assert not _ends_red("push", "master", "skipped", cancelled=True)


def test_the_decide_step_tells_the_rule_the_attempt_and_how_the_run_ended():
    run = _steps()["decide"]["run"]
    assert '--run-conclusion "$CONCLUSION"' in run and '--attempt "$ATTEMPT"' in run
    assert "--annotations annotations.jsonl" in run


def test_the_message_of_the_red_run_names_the_commit_says_it_is_not_published_and_gives_the_reason():
    step = _steps()["Fail, naming the master commit that is not published"]
    assert step["env"]["SHA"] == "${{ github.event.workflow_run.head_sha }}"
    assert step["env"]["RERUN"] == "${{ steps.decide.outputs.rerun }}"
    for needle in ("$SHA", "NOT published", "$reason", "$CONCLUSION", "$ATTEMPT", "exit 1"):
        assert needle in step["run"], needle


# --- the workflow's own shell, run against the real runs -------------------------------------------------

STUB_GH = """#!{python}
import json, os, subprocess, sys
args = sys.argv[1:]
fixtures, case, log = os.environ["FIXTURES"], os.environ["CASE"], os.environ["GH_LOG"]
path = next(a for a in args[1:] if not a.startswith("-") and "/" in a)
jq = args[args.index("--jq") + 1] if "--jq" in args else None
with open(log, "a") as handle:
    handle.write(" ".join(args) + "\\n")
if "--method" in args:
    sys.exit(0)
if "/jobs?" in path:
    sys.stdout.write(open(f"{{fixtures}}/{{case}}-jobs.jsonl").read())
elif "/check-runs/" in path and "/annotations" in path:
    job_id = int(path.split("/check-runs/")[1].split("/")[0])
    records = [json.loads(l) for l in open(f"{{fixtures}}/{{case}}-annotations.jsonl") if l.strip()]
    found = [r["annotations"] for r in records if r["job_id"] == job_id] or [[]]
    sys.stdout.write(subprocess.run(["jq", "-c", jq], input=json.dumps(found[0]), capture_output=True, text=True, check=True).stdout)
else:
    sys.exit("unexpected call: " + " ".join(args))
"""

needs_shell_tools = pytest.mark.skipif(not (shutil.which("jq") and shutil.which("bash") and shutil.which("python3")),
                                       reason="the workflow's shell needs bash, jq and python3")


def _run_step(step, workdir, case, run, extra_env=None):
    """The `run:` of a workflow step, in bash as the runner starts it, with a stand-in `gh` that
    serves the stored API objects of one real run and records every call."""
    bin_dir = workdir / "bin"
    bin_dir.mkdir(exist_ok=True)
    gh = bin_dir / "gh"
    gh.write_text(STUB_GH.format(python=sys.executable), encoding="utf-8")
    gh.chmod(gh.stat().st_mode | stat.S_IXUSR)
    (workdir / "scripts").mkdir(exist_ok=True)
    shutil.copy(SCRIPT, workdir / "scripts" / SCRIPT.name)
    output = workdir / "github_output"
    output.touch()
    env = dict(os.environ, PATH=f"{bin_dir}:{os.environ['PATH']}", FIXTURES=str(FIXTURES), CASE=case,
               GH_LOG=str(workdir / "gh.log"), GITHUB_REPOSITORY="owner/repo", GITHUB_OUTPUT=str(output),
               RUN_ID="1", ATTEMPT=str(run["run_attempt"]), CONCLUSION=run["conclusion"], **(extra_env or {}))
    proc = subprocess.run(["bash", "-e", "-c", step["run"]], cwd=workdir, env=env, capture_output=True, text=True)
    return proc, output.read_text(encoding="utf-8")


@needs_shell_tools
@pytest.mark.parametrize("case,rerun", [("timeout", "true"), ("unassigned", "true"), ("cancelled", "false")])
def test_the_workflow_step_that_decides_reaches_the_verdict_of_each_real_run(tmp_path, case, rerun):
    run = _case(case)[0]
    proc, output = _run_step(_steps()["decide"], tmp_path, case, run)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert f"rerun={rerun}" in output.splitlines()
    assert (tmp_path / "decision.txt").read_text(encoding="utf-8").startswith("re-run" if rerun == "true" else "leave")


@needs_shell_tools
def test_the_workflow_step_that_decides_leaves_the_real_timed_out_run_alone_on_its_second_attempt(tmp_path):
    run = dict(_case("timeout")[0], run_attempt=2)
    proc, output = _run_step(_steps()["decide"], tmp_path, "timeout", run)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "rerun=false" in output.splitlines()


@needs_shell_tools
def test_the_workflow_step_that_decides_reads_the_annotations_only_of_the_jobs_that_were_cancelled(tmp_path):
    run, jobs, _ = _case("timeout")
    _run_step(_steps()["decide"], tmp_path, "timeout", run)
    asked = [line for line in (tmp_path / "gh.log").read_text(encoding="utf-8").splitlines() if "/annotations" in line]
    cancelled = [j["id"] for j in jobs if j["conclusion"] == "cancelled"]
    assert len(asked) == len(cancelled) == 1 and f"/check-runs/{cancelled[0]}/annotations" in asked[0]


@needs_shell_tools
def test_the_workflow_step_that_fails_names_the_commit_and_the_jobs_in_the_way_of_a_master_push_run(tmp_path):
    run = _case("timeout")[0]
    # the same run, with the time-limit annotation reworded so that the rule says no
    jobs = _lines(FIXTURES / "timeout-jobs.jsonl")
    slow = next(j for j in jobs if j["conclusion"] == "cancelled")
    (tmp_path / "decision.txt").write_text(
        "leave: ran and ended red - %s\n" % slow["name"], encoding="utf-8")
    proc, _ = _run_step(_steps()["Fail, naming the master commit that is not published"], tmp_path, "timeout", run,
                        {"SHA": "a0d2c98b0a0f611b4f8637d73bd5a59fd0404804"})
    assert proc.returncode == 1
    message = proc.stdout.strip()
    assert message.startswith("::error ") and len(message.splitlines()) == 1
    assert "a0d2c98b0a0f611b4f8637d73bd5a59fd0404804" in message and "NOT published" in message
    assert slow["name"] in message and "attempt 1" in message and "cancelled" in message


@needs_shell_tools
def test_at_the_limit_of_re_runs_the_red_run_says_the_limit_is_reached_and_names_the_jobs_github_stopped(tmp_path):
    run = dict(_case("unassigned")[0], run_attempt=5)
    (tmp_path / "decision.txt").write_text(
        "re-run: GitHub stopped it - tests (macos, serial + install check), tests (macos, parallel 2/2 + browser deps)\n",
        encoding="utf-8")
    proc, _ = _run_step(_steps()["Fail, naming the master commit that is not published"], tmp_path, "unassigned", run,
                        {"SHA": "894809b", "RERUN": "true"})
    message = proc.stdout
    assert proc.returncode == 1 and "894809b" in message and "NOT published" in message and "attempt 5" in message
    assert "limit of re-runs is reached" in message
    assert "tests (macos, serial + install check), tests (macos, parallel 2/2 + browser deps)" in message
    assert "not started again" not in message and "re-run:" not in message and "GitHub stopped it -" not in message


@needs_shell_tools
def test_the_workflow_step_that_fails_still_says_so_when_no_decision_was_written(tmp_path):
    run = _case("timeout")[0]
    proc, _ = _run_step(_steps()["Fail, naming the master commit that is not published"], tmp_path, "timeout", run,
                        {"SHA": "a0d2c98"})
    assert proc.returncode == 1 and "a0d2c98" in proc.stdout and "NOT published" in proc.stdout
    assert "no decision could be made" in proc.stdout
