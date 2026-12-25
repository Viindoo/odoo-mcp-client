"""The runners the CI workflows ask GitHub for, and what they still verify.

GitHub does not always give a macOS arm64 job a runner: it cancels the job and the run ends red
without having tested anything. A red `validate` run publishes nothing, so `validate` asks for no
such runner, and the suite on macOS is a workflow of its own that holds no release. These tests read
the workflow files (and the composite action they use). A job's image and name are resolved from its
matrix entry alone: a field that depends on anything else of a run (its event, its attempt) does not
resolve, so what holds for the entries holds on every event and every attempt."""
import itertools
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "validate.yml"
MACOS_WORKFLOW = ROOT / ".github" / "workflows" / "tests-macos.yml"
BROWSER_DEPS_ACTION = ROOT / ".github" / "actions" / "browser-deps" / "action.yml"
RERUN_SCRIPT = ROOT / "scripts" / "ci_rerun_decision.py"
RERUN_WORKFLOW = ROOT / ".github" / "workflows" / "rerun-unassigned.yml"
PIN_WORKFLOW = ROOT / ".github" / "workflows" / "pin-sha.yml"

MAX_MACOS_TEST_RUNNERS = 2
MAX_VALIDATE_MACOS_RUNNERS = 1
TEST_PARTS = {("serial", ""), ("parallel", "1/2"), ("parallel", "2/2")}
# Each OS's suite: the workflow that holds it and the job.
SUITES = [(WORKFLOW, "tests-linux"), (MACOS_WORKFLOW, "tests-macos")]
MACOS_TEST_IMAGES = {"macos-15", "macos-26"}
VALIDATE_BROWSER_DEPS_PLATFORMS = {"ubuntu-22.04", "ubuntu-24.04", "ubuntu-26.04", "macos-15-intel"}
BROWSER_DEPS_USES = "./.github/actions/browser-deps"


def _spec(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _jobs(path=WORKFLOW):
    return _spec(path)["jobs"]


def _triggers(path):
    spec = _spec(path)
    return spec.get("on", spec.get(True))


def _entries(job):
    """Every matrix combination of a job (`include` entries and `os`-style lists), or [{}]."""
    matrix = (job.get("strategy") or {}).get("matrix") or {}
    entries = [dict(e) for e in matrix.get("include", [])]
    axes = {k: v for k, v in matrix.items() if k not in ("include", "exclude") and isinstance(v, list)}
    if axes:
        keys = list(axes)
        entries += [dict(zip(keys, combo)) for combo in itertools.product(*axes.values())]
    return entries or [{}]


_MATRIX_REFERENCE = re.compile(r"\$\{\{\s*matrix\.([\w-]+)\s*\}\}")


def _render(text, entry):
    """A job field for one matrix entry. Only `${{ matrix.<key> }}` is read: any other expression
    fails, since the field could then differ between events or attempts of a run."""
    rendered = _MATRIX_REFERENCE.sub(lambda m: str(entry[m.group(1)]), str(text))
    assert "${{" not in rendered, f"{text!r} depends on more than the matrix entry"
    return rendered


def _label(job, entry):
    runs_on = job["runs-on"]
    assert isinstance(runs_on, str), f"one image label per job, not {runs_on!r}"
    return _render(runs_on, entry)


def _is_macos(label):
    return label.startswith("macos")


def _is_macos_intel(label):
    return _is_macos(label) and label.endswith(("-intel", "-large"))


def _is_macos_arm64(label):
    return _is_macos(label) and not _is_macos_intel(label)


def _ancestors(jobs, name):
    seen, todo = set(), [name]
    while todo:
        needs = jobs[todo.pop()].get("needs") or []
        for need in [needs] if isinstance(needs, str) else needs:
            if need not in seen:
                seen.add(need)
                todo.append(need)
    return seen


def _most_runners_at_once(jobs, is_wanted):
    """The most runners of a kind the jobs can hold at the same moment: each job holds at most
    `max-parallel` of its matrix entries; jobs ordered by `needs` never hold runners together."""
    held = {}
    for name, job in jobs.items():
        count = sum(1 for e in _entries(job) if is_wanted(_label(job, e)))
        cap = (job.get("strategy") or {}).get("max-parallel")
        held[name] = min(count, cap) if cap else count
    names = [n for n, h in held.items() if h]
    best = 0
    for size in range(len(names) + 1):
        for group in itertools.combinations(names, size):
            if all(a not in _ancestors(jobs, b) and b not in _ancestors(jobs, a)
                   for a, b in itertools.combinations(group, 2)):
                best = max(best, sum(held[n] for n in group))
    return best


def _automatic_attempts():
    """The last attempt of a run that the automatic re-run produces: it starts the run again while
    `run_attempt` is below this number."""
    steps = yaml.safe_load(RERUN_WORKFLOW.read_text(encoding="utf-8"))["jobs"]["rerun"]["steps"]
    limits = {int(m.group(1)) for step in steps for m in [re.search(r"run_attempt\s*<\s*(\d+)", str(step.get("if", "")))] if m}
    assert len(limits) == 1, "the attempt limit is stated once, in the step that starts the jobs again"
    return limits.pop()


def _tests_job(name):
    job = _jobs(next(path for path, suite in SUITES if suite == name))[name]
    assert any("make test-run" in s.get("run", "") for s in job["steps"]), name
    return job


def _step_index(job, needle):
    for i, step in enumerate(job["steps"]):
        if needle in json.dumps(step):
            return i
    raise AssertionError(f"no step with {needle!r}")


# --- rule 1: which runners a run asks for ----------------------------------------------------------

def test_validate_asks_for_no_macos_arm64_runner_on_any_event_or_attempt():
    for name, job in _jobs().items():
        for entry in _entries(job):
            assert not _is_macos_arm64(_label(job, entry)), (name, entry)


@pytest.mark.parametrize("field", [
    "${{ github.run_attempt == 2 && matrix.other || matrix.os }}",
    "${{ github.event_name == 'push' && 'macos-15' || matrix.os }}",
    "tests ${{ github.run_attempt }}",
])
def test_an_image_or_a_name_that_depends_on_the_run_is_not_read_as_fixed(field):
    with pytest.raises(AssertionError):
        _render(field, {"os": "macos-15-intel", "other": "macos-15"})


def test_validate_runs_no_test_suite_on_macos():
    for name, job in _jobs().items():
        if any(re.search(r"\bmake test|\bpytest\b", step.get("run", "")) for step in job["steps"]):
            assert not any(_is_macos(_label(job, entry)) for entry in _entries(job)), name


def test_a_validate_run_asks_for_at_most_one_macos_runner():
    assert _most_runners_at_once(_jobs(), _is_macos) <= MAX_VALIDATE_MACOS_RUNNERS


def test_a_macos_suite_run_holds_at_most_two_runners_at_the_same_time():
    assert _most_runners_at_once(_jobs(MACOS_WORKFLOW), _is_macos) <= MAX_MACOS_TEST_RUNNERS


def test_the_measure_counts_a_matrix_the_cap_does_not_hold_back_and_jobs_not_ordered_by_needs():
    def job(os_list, **extra):
        return {"runs-on": "${{ matrix.os }}", "strategy": {"matrix": {"os": os_list}, **extra.get("strategy", {})},
                **{k: v for k, v in extra.items() if k != "strategy"}}
    three = ["macos-15", "macos-26", "macos-latest"]
    assert _most_runners_at_once({"a": job(three)}, _is_macos_arm64) == 3
    assert _most_runners_at_once({"a": job(three, strategy={"max-parallel": 2})}, _is_macos_arm64) == 2
    assert _most_runners_at_once({"a": job(["macos-15"]), "b": job(["macos-26"])}, _is_macos_arm64) == 2
    assert _most_runners_at_once({"a": job(["macos-15"]), "b": job(["macos-26"], needs=["a"])}, _is_macos_arm64) == 1
    assert _most_runners_at_once({"a": job(["macos-15-intel", "macos-15-large"])}, _is_macos_intel) == 2
    assert _most_runners_at_once({"a": job(["macos-15-intel"])}, _is_macos_arm64) == 0


def test_the_cap_on_macos_runners_leaves_linux_jobs_running_concurrently():
    jobs = _jobs()
    for name in ("tests-linux", "browser-deps"):
        assert "max-parallel" not in jobs[name].get("strategy", {}), name
    linux = _entries(jobs["tests-linux"])
    assert len(linux) == len(TEST_PARTS)
    assert all(_label(jobs["tests-linux"], e) == "ubuntu-latest" for e in linux)
    assert all("needs" not in jobs[n] for n in ("tests-linux", "browser-deps"))
    assert "needs" not in _tests_job("tests-macos")


# --- rule 2: what each OS verifies ------------------------------------------------------------------

@pytest.mark.parametrize("name", ["tests-linux", "tests-macos"])
def test_each_os_runs_the_serial_pass_and_every_parallel_shard(name):
    entries = _entries(_tests_job(name))
    assert {(e["test_part"], e["test_shard"]) for e in entries} == TEST_PARTS
    assert len(entries) == len(TEST_PARTS)


def test_the_macos_test_entries_run_on_arm64_images_covering_both_macos_versions():
    job = _tests_job("tests-macos")
    labels = [_label(job, entry) for entry in _entries(job)]
    assert all(re.fullmatch(r"macos-\d+", label) for label in labels), labels
    assert set(labels) == MACOS_TEST_IMAGES


def test_the_install_check_runs_after_the_tests_of_the_serial_job_of_each_os_even_when_a_test_failed():
    for name in ("tests-linux", "tests-macos"):
        job = _tests_job(name)
        index = _step_index(job, "make install-check")
        step = job["steps"][index]
        assert index > _step_index(job, "make test-run")
        assert "!cancelled()" in step["if"] and "matrix.test_part == 'serial'" in step["if"]
        assert any(e["test_part"] == "serial" for e in _entries(job))
        assert _step_index(job, "claude-code") < index


def _runs(path):
    return "\n".join(s.get("run", "") for s in yaml.safe_load(path.read_text(encoding="utf-8"))["runs"]["steps"])


def test_the_browser_deps_check_installs_checks_readiness_launches_and_provides_ffmpeg_on_each_platform():
    runs = _runs(BROWSER_DEPS_ACTION)
    assert "20-browser-deps.sh apply" in runs and "20-browser-deps.sh check" in runs
    assert "chrome-headless-shell" in runs and "--version" in runs
    steps = yaml.safe_load(BROWSER_DEPS_ACTION.read_text(encoding="utf-8"))["runs"]["steps"]
    ffmpeg = {s["if"]: s["run"] for s in steps if "ffmpeg" in s.get("run", "")}
    assert len(ffmpeg) == 3
    assert any("Linux" in cond and "apt-get install" in run for cond, run in ffmpeg.items())
    assert any("X64'" in cond and "!=" not in cond and "ffmpeg-static" in run for cond, run in ffmpeg.items())
    assert any("!= 'X64'" in cond and "brew" in run for cond, run in ffmpeg.items())


def _browser_deps_platforms(path):
    """The images the browser-deps check runs on: a matrix entry that switches it off carries none."""
    return {_label(job, entry)
            for job in _jobs(path).values()
            if any(step.get("uses") == BROWSER_DEPS_USES for step in job.get("steps", []))
            for entry in _entries(job)
            if entry.get("browser_deps", True)}


def test_validate_checks_browser_deps_on_three_ubuntu_versions_and_macos_intel_in_a_job_of_their_own():
    users = [name for name, job in _jobs().items()
             if any(step.get("uses") == BROWSER_DEPS_USES for step in job.get("steps", []))]
    assert users == ["browser-deps"]
    assert _browser_deps_platforms(WORKFLOW) == VALIDATE_BROWSER_DEPS_PLATFORMS


def test_the_apple_silicon_browser_deps_check_rides_on_the_shard_jobs_after_their_tests():
    job = _tests_job("tests-macos")
    index = _step_index(job, BROWSER_DEPS_USES)
    step = job["steps"][index]
    assert step["uses"] == BROWSER_DEPS_USES
    assert index > _step_index(job, "make test-run")
    assert "!cancelled()" in step["if"] and "matrix.browser_deps" in step["if"]
    for entry in _entries(job):
        assert bool(entry["browser_deps"]) == (entry["test_part"] == "parallel"), entry["part"]
    assert _browser_deps_platforms(MACOS_WORKFLOW) == MACOS_TEST_IMAGES


def test_the_linux_and_macos_test_jobs_run_the_same_steps_apart_from_the_browser_deps_check():
    macos = [step for step in _tests_job("tests-macos")["steps"] if step.get("uses") != BROWSER_DEPS_USES]
    assert _tests_job("tests-linux")["steps"] == macos


def test_every_job_running_the_suite_checks_out_the_full_history():
    for name in ("tests-linux", "tests-macos"):
        checkout = next(s for s in _tests_job(name)["steps"] if str(s.get("uses", "")).startswith("actions/checkout"))
        assert checkout["with"]["fetch-depth"] == 0


# --- rule 3: the macOS suite runs like `validate` and holds no release -------------------------------

def test_the_macos_suite_runs_on_the_same_events_as_validate():
    assert _triggers(MACOS_WORKFLOW) == _triggers(WORKFLOW)
    assert _spec(MACOS_WORKFLOW)["permissions"] == _spec(WORKFLOW)["permissions"]


def test_a_newer_push_to_a_pull_request_cancels_the_macos_run_before_it_as_in_validate():
    macos, validate = _spec(MACOS_WORKFLOW)["concurrency"], _spec(WORKFLOW)["concurrency"]
    assert macos["cancel-in-progress"] == validate["cancel-in-progress"]
    prefix = "validate-"
    assert validate["group"].startswith(prefix)
    # The same key per pull request or commit, under a prefix of its own: the two never cancel each other.
    assert macos["group"] == "tests-macos-" + validate["group"][len(prefix):]


def test_the_marketplace_pin_waits_for_validate_alone():
    assert _spec(MACOS_WORKFLOW)["name"] != _spec(WORKFLOW)["name"]
    assert _triggers(PIN_WORKFLOW)["workflow_run"]["workflows"] == [_spec(WORKFLOW)["name"]] == ["validate"]
    assert not any(MACOS_WORKFLOW.name in str(job.get("uses", "")) for job in _jobs().values())


# --- rule 4: the check list names the OS and the part --------------------------------------------------

@pytest.mark.parametrize("name", ["tests-linux", "tests-macos"])
def test_a_test_job_is_named_by_its_image_and_the_part_it_runs_the_same_on_every_attempt(name):
    job = _tests_job(name)
    names = []
    for entry in _entries(job):
        assert entry["part"].startswith(entry["test_part"]) and entry["test_shard"] in entry["part"]
        names.append(_render(job["name"], entry))
        assert _label(job, entry) in names[-1] and entry["part"] in names[-1]
    assert len(set(names)) == len(names)


def test_a_browser_deps_job_is_named_by_its_os_version():
    job = _jobs()["browser-deps"]
    for entry in _entries(job):
        assert re.search(r"\d", entry["os"]) and entry["os"] in _render(job["name"], entry)


# --- rule 5: a job GitHub stopped is started again, in either workflow -------------------------------

def _job_names():
    """The job names of one run, for each workflow the re-run watches."""
    runs = []
    for path, names in ((WORKFLOW, ("tests-linux", "browser-deps")), (MACOS_WORKFLOW, ("tests-macos",))):
        runs.append([_render(_jobs(path)[name]["name"], entry)
                     for name in names for entry in _entries(_jobs(path)[name])])
    return runs


def _decide(jobs, annotations_file=None):
    text = "\n".join(json.dumps(j) for j in jobs)
    args = [sys.executable, str(RERUN_SCRIPT), "--run-conclusion", "failure", "--attempt", "1"]
    if annotations_file:
        args += ["--annotations", str(annotations_file)]
    return subprocess.run(args, input=text, capture_output=True, text=True)


def _job(name, conclusion, started):
    return {"name": name, "conclusion": conclusion,
            "runner_id": 7 if started else 0, "runner_name": "GitHub Actions 7" if started else "",
            "steps": [{"name": "Set up job"}] if started else []}


def test_each_job_of_a_workflow_that_no_runner_picked_up_is_started_again_alone():
    for names in _job_names():
        assert len(set(names)) == len(names)
        for name in names:
            proc = _decide([_job(n, "success", True) for n in names if n != name] + [_job(name, "cancelled", False)])
            assert proc.returncode == 0 and name in proc.stdout, name


def test_each_job_of_a_workflow_that_exceeded_its_time_limit_is_started_again_alone(tmp_path):
    for names in _job_names():
        for name in names:
            slow = _job(name, "cancelled", True)
            note = {"job_id": 77, "annotations": [{"annotation_level": "failure",
                                                   "message": "The job has exceeded the maximum execution time of 15m0s"}]}
            slow["id"] = 77
            notes = tmp_path / "annotations.jsonl"
            notes.write_text(json.dumps(note) + "\n", encoding="utf-8")
            proc = _decide([_job(n, "success", True) for n in names if n != name] + [slow], notes)
            assert proc.returncode == 0 and name in proc.stdout, name


def test_a_macos_job_that_ran_and_failed_keeps_the_run_from_being_started_again():
    names = _job_names()[1]
    failed = next(n for n in names if "parallel 2/2" in n)
    proc = _decide([_job(failed, "failure", True)] + [_job(n, "cancelled", False) for n in names if n != failed])
    assert proc.returncode == 1


def test_a_run_is_started_again_automatically_four_times_so_it_has_five_attempts_in_all():
    assert _automatic_attempts() == 5
