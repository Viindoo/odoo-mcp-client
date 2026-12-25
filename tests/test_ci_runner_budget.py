"""The `validate` workflow asks GitHub for few macOS runners, and still verifies everything on macOS.

Hosted macOS runners are scarce: a job GitHub does not assign one to in time is cancelled and the
run ends red without having tested anything. These tests read `.github/workflows/validate.yml` (and
the composite action it uses) and pin what a run may ask for - on each attempt of the run - and what
it must still check. What a job asks for is resolved the way GitHub resolves it: the expressions of
`runs-on` and of the job `name` are evaluated for the entry and the attempt, never compared as text."""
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
BROWSER_DEPS_ACTION = ROOT / ".github" / "actions" / "browser-deps" / "action.yml"
RERUN_SCRIPT = ROOT / "scripts" / "ci_rerun_decision.py"
RERUN_WORKFLOW = ROOT / ".github" / "workflows" / "rerun-unassigned.yml"

MAX_MACOS_ARM64_RUNNERS = 2
MAX_MACOS_TEST_RUNNERS = 2
MAX_MACOS_INTEL_RUNNERS = 1
RUNNER_REPORT_STEP = "Runner image and CPU architecture"
TEST_PARTS = {("serial", ""), ("parallel", "1/2"), ("parallel", "2/2")}
BROWSER_DEPS_PLATFORMS = {"ubuntu-22.04", "ubuntu-24.04", "ubuntu-26.04",
                          "macos-15", "macos-26", "macos-15-intel"}
BROWSER_DEPS_USES = "./.github/actions/browser-deps"


def _jobs():
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]


def _entries(job):
    """Every matrix combination of a job (`include` entries and `os`-style lists), or [{}]."""
    matrix = (job.get("strategy") or {}).get("matrix") or {}
    entries = [dict(e) for e in matrix.get("include", [])]
    axes = {k: v for k, v in matrix.items() if k not in ("include", "exclude") and isinstance(v, list)}
    if axes:
        keys = list(axes)
        entries += [dict(zip(keys, combo)) for combo in itertools.product(*axes.values())]
    return entries or [{}]


def _number(value):
    """GitHub's conversion of a value to a number, for a comparison of two different types."""
    if value is None:
        return 0.0
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        return float(value)
    if value == "":
        return 0.0
    try:
        return float(json.loads(value))
    except (ValueError, TypeError):
        return float("nan")


def _loosely_equal(left, right):
    if type(left) is type(right):
        if isinstance(left, str):
            return left.lower() == right.lower()
        return left == right
    return _number(left) == _number(right)


def _truthy(value):
    return not (value is None or value is False or value == "" or (isinstance(value, (int, float)) and not value))


_TOKEN = re.compile(r"\s*(?:(==|!=|&&|\|\||[!.\[\](),])|'((?:[^']|'')*)'|(\d+(?:\.\d+)?)|([A-Za-z_][\w-]*))")


class _Expression:
    """The part of GitHub's expression language that `runs-on` and a job name use: contexts, `.`
    and `[]`, literals, `format()`, `!`, `==`, `!=`, `&&` and `||` (each returns an operand)."""

    def __init__(self, text, context):
        self.context, self.tokens, self.pos = context, [], 0
        text = text.strip()
        end = 0
        while end < len(text):
            match = _TOKEN.match(text, end)
            assert match and match.end() > end, f"cannot read the expression {text!r} at {end}"
            end = match.end()
            op, string, number, name = match.groups()
            if op:
                self.tokens.append(("op", op))
            elif string is not None:
                self.tokens.append(("val", string.replace("''", "'")))
            elif number:
                self.tokens.append(("val", float(number)))
            else:
                self.tokens.append(("name", name))

    def _peek(self, *ops):
        return self.pos < len(self.tokens) and self.tokens[self.pos][0] == "op" and self.tokens[self.pos][1] in ops

    def _take(self):
        self.pos += 1
        return self.tokens[self.pos - 1]

    def value(self):
        result = self._or()
        assert self.pos == len(self.tokens), "trailing tokens in the expression"
        return result

    def _or(self):
        result = self._and()
        while self._peek("||"):
            self._take()
            right = self._and()
            result = result if _truthy(result) else right
        return result

    def _and(self):
        result = self._equal()
        while self._peek("&&"):
            self._take()
            right = self._equal()
            result = right if _truthy(result) else result
        return result

    def _equal(self):
        result = self._unary()
        while self._peek("==", "!="):
            op = self._take()[1]
            same = _loosely_equal(result, self._unary())
            result = same if op == "==" else not same
        return result

    def _unary(self):
        if self._peek("!"):
            self._take()
            return not _truthy(self._unary())
        return self._postfix()

    def _postfix(self):
        kind, token = self._take()
        if kind == "val":
            result = token
        elif kind == "op" and token == "(":
            result = self._or()
            assert self._take() == ("op", ")")
        elif self._peek("("):
            assert token == "format", f"function {token} is not modelled"
            self._take()
            args = [self._or()]
            while self._peek(","):
                self._take()
                args.append(self._or())
            assert self._take() == ("op", ")")
            result = re.sub(r"\{(\d+)\}", lambda m: str(args[1 + int(m.group(1))]), args[0])
        else:
            result = self.context.get(token)
        while self._peek(".", "["):
            if self._take()[1] == ".":
                key = self._take()[1]
            else:
                key = self._or()
                assert self._take() == ("op", "]")
            if isinstance(result, list):
                index = int(key) if isinstance(key, (int, float)) or str(key).isdigit() else -1
                result = result[index] if 0 <= index < len(result) else None
            elif isinstance(result, dict):
                result = result.get(key)
            else:
                result = None
        return result


def _render(text, entry, attempt=1):
    """What GitHub makes of a field with `${{ }}` expressions, for a matrix entry on an attempt of
    the run. `github.run_attempt` is a string there, as GitHub's context gives it."""
    context = {"matrix": entry, "github": {"run_attempt": str(attempt)}}
    def shown(value):
        if value is None:
            return ""
        if isinstance(value, bool):
            return str(value).lower()
        return str(value)
    return re.sub(r"\$\{\{(.*?)\}\}", lambda m: shown(_Expression(m.group(1), context).value()), str(text))


def _label(job, entry, attempt=1):
    runs_on = job["runs-on"]
    if isinstance(runs_on, list):
        runs_on = " ".join(str(r) for r in runs_on)
    return _render(runs_on, entry, attempt)


def _is_macos_intel(label):
    return label.startswith("macos") and (label.endswith("-intel") or label.endswith("-large")
                                          or label == "macos-13")


def _is_macos_arm64(label):
    return label.startswith("macos") and not _is_macos_intel(label)


def _ancestors(jobs, name):
    seen, todo = set(), [name]
    while todo:
        needs = jobs[todo.pop()].get("needs") or []
        for need in [needs] if isinstance(needs, str) else needs:
            if need not in seen:
                seen.add(need)
                todo.append(need)
    return seen


def _most_runners_at_once(jobs, is_wanted, attempt=1):
    """The most runners of a kind the jobs can hold at the same moment: each job holds at most
    `max-parallel` of its matrix entries; jobs ordered by `needs` never hold runners together."""
    held = {}
    for name, job in jobs.items():
        count = sum(1 for e in _entries(job) if is_wanted(_label(job, e, attempt)))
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


def _attempts():
    """Every attempt worth resolving: the automatic ones and two a person can add by hand."""
    return range(1, _automatic_attempts() + 3)


def _tests_job(name):
    job = _jobs()[name]
    assert any("make test-run" in s.get("run", "") for s in job["steps"]), name
    return job


def _step_index(job, needle):
    for i, step in enumerate(job["steps"]):
        if needle in json.dumps(step):
            return i
    raise AssertionError(f"no step with {needle!r}")


# --- rule 1: how many macOS runners a run asks for ------------------------------------------------

@pytest.mark.parametrize("attempt", [1, 2, 3, 4, 5, 6, 7])
def test_a_run_asks_for_at_most_two_macos_arm64_runners_at_the_same_time_on_every_attempt(attempt):
    assert _most_runners_at_once(_jobs(), _is_macos_arm64, attempt) <= MAX_MACOS_ARM64_RUNNERS


@pytest.mark.parametrize("attempt", [1, 2, 3, 4, 5, 6, 7])
def test_a_run_asks_for_at_most_two_macos_test_runners_at_the_same_time_on_every_attempt(attempt):
    tests_only = {"tests-macos": _jobs()["tests-macos"]}
    assert _most_runners_at_once(tests_only, lambda label: label.startswith("macos"), attempt) <= MAX_MACOS_TEST_RUNNERS


@pytest.mark.parametrize("attempt", [1, 2, 3, 4, 5, 6, 7])
def test_a_run_asks_for_at_most_one_macos_intel_runner_on_every_attempt(attempt):
    assert _most_runners_at_once(_jobs(), _is_macos_intel, attempt) <= MAX_MACOS_INTEL_RUNNERS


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


def test_a_runs_on_expression_is_resolved_for_the_attempt_the_way_github_resolves_it():
    ladder = {"runs-on": "${{ github.run_attempt == 2 && matrix.runners[1] || github.run_attempt == 4 && matrix.runners[1] || matrix.runners[0] }}"}
    entry = {"runners": ["a", "b"]}
    assert [_label(ladder, entry, n) for n in (1, 2, 3, 4, 5, 9)] == ["a", "b", "a", "b", "a", "a"]
    keyed = {"runs-on": "${{ matrix.by[format('{0}', github.run_attempt)] || matrix.by['2'] }}"}
    assert [_label(keyed, {"by": {"1": "x", "2": "y"}}, n) for n in (1, 2, 3)] == ["x", "y", "y"]
    assert _label({"runs-on": "${{ matrix.os }}"}, {"os": "ubuntu-latest"}) == "ubuntu-latest"
    assert _label({"runs-on": "${{ matrix.missing }}x"}, {}) == "x"


def test_the_cap_on_macos_runners_leaves_linux_jobs_running_concurrently():
    jobs = _jobs()
    for name in ("tests-linux", "browser-deps"):
        assert "max-parallel" not in jobs[name].get("strategy", {}), name
        assert not any(_is_macos_arm64(_label(jobs[name], e)) for e in _entries(jobs[name])), name
    linux = _entries(jobs["tests-linux"])
    assert len(linux) == len(TEST_PARTS)
    assert all(_label(jobs["tests-linux"], e) == "ubuntu-latest" for e in linux)
    assert all("needs" not in jobs[n] for n in ("tests-linux", "tests-macos", "browser-deps"))


# --- rule 2: nothing verified is dropped -----------------------------------------------------------

@pytest.mark.parametrize("name", ["tests-linux", "tests-macos"])
def test_each_os_runs_the_serial_pass_and_every_parallel_shard(name):
    entries = _entries(_tests_job(name))
    assert {(e["test_part"], e["test_shard"]) for e in entries} == TEST_PARTS
    assert len(entries) == len(TEST_PARTS)


def test_every_macos_test_entry_asks_for_a_real_macos_arm64_image_on_every_attempt():
    job = _tests_job("tests-macos")
    for entry in _entries(job):
        for attempt in _attempts():
            assert re.fullmatch(r"macos-\d+", _label(job, entry, attempt)), (entry["part"], attempt)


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


def _browser_deps_platforms():
    found = set()
    for job in _jobs().values():
        for step in job.get("steps", []):
            if step.get("uses") != BROWSER_DEPS_USES:
                continue
            for entry in _entries(job):
                if "browser_deps" not in entry or entry["browser_deps"]:
                    found.add(_label(job, entry))
    return found


def test_the_browser_deps_check_covers_three_ubuntu_versions_two_macos_arm64_versions_and_macos_intel():
    assert _browser_deps_platforms() == BROWSER_DEPS_PLATFORMS


def test_the_linux_and_macos_test_jobs_run_the_same_steps_apart_from_the_browser_deps_check_and_the_runner_report():
    def steps(name):
        return [s for s in _tests_job(name)["steps"]
                if s.get("uses") != BROWSER_DEPS_USES and s.get("name") != RUNNER_REPORT_STEP]
    assert steps("tests-linux") == steps("tests-macos")


def test_every_job_running_the_suite_checks_out_the_full_history():
    for name in ("tests-linux", "tests-macos"):
        checkout = next(s for s in _tests_job(name)["steps"] if str(s.get("uses", "")).startswith("actions/checkout"))
        assert checkout["with"]["fetch-depth"] == 0


# --- rule 3: the macOS arm64 browser-deps checks ride on test jobs ------------------------------------

def test_macos_arm64_browser_deps_checks_have_no_runner_of_their_own():
    job = _jobs()["browser-deps"]
    labels = {_label(job, e) for e in _entries(job)}
    assert labels == {"ubuntu-22.04", "ubuntu-24.04", "ubuntu-26.04", "macos-15-intel"}


def test_each_macos_arm64_browser_deps_check_rides_on_a_test_job_of_that_version_after_its_tests():
    job = _tests_job("tests-macos")
    index = _step_index(job, BROWSER_DEPS_USES)
    step = job["steps"][index]
    assert index > _step_index(job, "make test-run")
    assert "!cancelled()" in step["if"] and "matrix.browser_deps" in step["if"]
    carriers = [_label(job, e, 1) for e in _entries(job) if e.get("browser_deps")]
    assert sorted(carriers) == ["macos-15", "macos-26"]


# --- rule 5: the check list names the OS and the part --------------------------------------------------

def test_a_linux_test_job_is_named_by_its_os_and_the_part_it_runs():
    job = _tests_job("tests-linux")
    assert "matrix.os" in job["name"] and "matrix.part" in job["name"]
    for entry in _entries(job):
        assert entry["part"].startswith(entry["test_part"])
        assert entry["test_shard"] in entry["part"]


def test_a_macos_test_job_is_named_by_the_part_it_runs_and_names_no_image_so_it_is_the_same_on_every_attempt():
    job = _tests_job("tests-macos")
    for entry in _entries(job):
        assert entry["part"].startswith(entry["test_part"]) and entry["test_shard"] in entry["part"]
        names = {_render(job["name"], entry, attempt) for attempt in _attempts()}
        assert len(names) == 1, names
        (name,) = names
        assert entry["part"] in name and "macos" in name
        assert not any(image in name for image in entry["runners"])
        assert not re.search(r"\d", name.replace(entry["part"], "")), "a macOS job named by an OS version"


def test_a_macos_test_job_says_in_its_log_which_image_and_cpu_it_ran_on_before_it_does_anything_else():
    job = _tests_job("tests-macos")
    first = job["steps"][0]
    assert first["name"] == RUNNER_REPORT_STEP
    assert "uname -m" in first["run"] and "sw_vers" in first["run"] and "ImageOS" in first["run"]
    assert "\n" not in first["run"].strip()


def test_a_browser_deps_job_is_named_by_its_os_version():
    job = _jobs()["browser-deps"]
    assert "matrix.os" in job["name"]
    assert all(re.search(r"\d", e["os"]) for e in _entries(job))


# --- rule 6: a job no runner picked up is started again, in the layout of today ---------------------

def _job_names():
    names = []
    for name in ("tests-linux", "tests-macos", "browser-deps"):
        job = _jobs()[name]
        for entry in _entries(job):
            names.append(_render(job["name"], entry))
    return names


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


def test_each_job_of_the_workflow_that_no_runner_picked_up_is_started_again_alone():
    names = _job_names()
    assert len(set(names)) == len(names)
    for name in names:
        proc = _decide([_job(n, "success", True) for n in names if n != name] + [_job(name, "cancelled", False)])
        assert proc.returncode == 0 and name in proc.stdout, name


def test_each_job_of_the_workflow_that_exceeded_its_time_limit_is_started_again_alone(tmp_path):
    names = _job_names()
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
    names = _job_names()
    carrier = next(n for n in names if n.startswith("tests (macos") and "parallel 2/2" in n)
    proc = _decide([_job(carrier, "failure", True)] + [_job(n, "cancelled", False) for n in names if n != carrier])
    assert proc.returncode == 1


# --- rule 7: a job no runner picked up asks the other arm64 image on its next attempt ------------------

def test_every_macos_test_entry_names_two_different_macos_arm64_images():
    job = _tests_job("tests-macos")
    for entry in _entries(job):
        assert len(entry["runners"]) == 2 and len(set(entry["runners"])) == 2, entry["part"]
        assert all(_is_macos_arm64(image) for image in entry["runners"]), entry["part"]


def test_no_macos_test_entry_asks_for_an_intel_image_on_any_attempt():
    job = _tests_job("tests-macos")
    for entry in _entries(job):
        assert not any(_is_macos_intel(_label(job, entry, attempt)) for attempt in _attempts()), entry["part"]


def test_a_run_is_started_again_automatically_four_times_so_it_has_five_attempts_in_all():
    assert _automatic_attempts() == 5


def test_every_attempt_a_re_run_can_reach_asks_one_of_the_two_images_of_the_entry_and_not_the_one_before():
    job = _tests_job("tests-macos")
    for entry in _entries(job):
        asked = [_label(job, entry, attempt) for attempt in range(1, _automatic_attempts() + 1)]
        assert all(image in entry["runners"] for image in asked), entry["part"]
        assert all(before != after for before, after in zip(asked, asked[1:])), (entry["part"], asked)


def test_an_attempt_a_person_adds_by_hand_asks_one_of_the_two_images_of_the_entry():
    job = _tests_job("tests-macos")
    for entry in _entries(job):
        for attempt in range(_automatic_attempts() + 1, _automatic_attempts() + 6):
            assert _label(job, entry, attempt) in entry["runners"], (entry["part"], attempt)


def test_the_first_attempt_asks_the_first_image_of_each_entry_and_covers_both_macos_arm64_versions():
    job = _tests_job("tests-macos")
    assert all(_label(job, e, 1) == e["runners"][0] for e in _entries(job))
    assert {_label(job, e, 1) for e in _entries(job)} == {"macos-15", "macos-26"}
