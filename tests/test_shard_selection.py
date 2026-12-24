"""`--shard=<i>/<n>` splits the suite by test FILE (tests/conftest.py).

Each test runs pytest in a subprocess over a few real test files (collect-only), so the rules are
checked on the real hook, not on a copy of it.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from conftest import shard_of

ROOT = Path(__file__).resolve().parent.parent
FILES = ["tests/test_serial_set.py", "tests/test_shard_selection.py", "tests/test_plugin_schema.py",
         "tests/test_skill_format.py", "tests/test_naming_consistency.py", "tests/test_pg_mode.py"]


def _collect(*extra):
    return subprocess.run(
        [sys.executable, "-m", "pytest", *FILES, "--collect-only", "-q", "-p", "no:cacheprovider", *extra],
        cwd=ROOT, capture_output=True, text=True, timeout=300,
    )


def _ids(result):
    return [line for line in result.stdout.splitlines() if line.startswith("tests/") and "::" in line]


def _files(ids):
    return {i.split("::")[0] for i in ids}


@pytest.fixture(scope="module")
def everything():
    ids = _ids(_collect())
    assert ids
    return ids


@pytest.mark.parametrize("count", [2, 3])
def test_every_test_belongs_to_exactly_one_shard_and_none_is_lost(everything, count):
    seen = []
    for index in range(1, count + 1):
        seen += _ids(_collect(f"--shard={index}/{count}"))
    assert sorted(seen) == sorted(everything)


def test_a_test_file_is_never_split_across_shards(everything):
    owners = {}
    for index in (1, 2, 3):
        for f in _files(_ids(_collect(f"--shard={index}/3"))):
            assert owners.setdefault(f, index) == index, f"{f} is in two shards"


def test_the_shard_of_a_file_depends_only_on_its_repository_relative_path():
    # A pure function of the path and n: equal inputs, equal shard, in range; no host state.
    for path in FILES:
        assert shard_of(path, 4) == shard_of(path, 4)
        assert 1 <= shard_of(path, 4) <= 4
    assert shard_of("tests/a.py", 1) == 1


def test_the_selection_by_the_hook_is_the_shard_of_the_path(everything):
    for index in (1, 2):
        got = _files(_ids(_collect(f"--shard={index}/2")))
        want = {f for f in _files(everything) if shard_of(f, 2) == index}
        assert got == want


@pytest.mark.parametrize("bad", ["0/2", "3/2", "1/0", "a/b", "1", "1/2/3", "-1/2", ""])
def test_an_invalid_shard_is_refused_not_run_as_everything(bad):
    result = _collect(f"--shard={bad}")
    assert result.returncode != 0
    assert not _ids(result)
    assert "--shard" in (result.stderr + result.stdout)


def test_no_shard_option_runs_every_file(everything):
    assert _files(everything) == set(FILES)


@pytest.mark.parametrize("count", [2, 3, 5])
def test_every_shard_of_n_receives_files_so_no_runner_idles(count):
    paths = [f"tests/test_file_{k}.py" for k in range(200)]
    assert {shard_of(p, count) for p in paths} == set(range(1, count + 1))


def _workflow(name):
    import yaml
    return yaml.safe_load((ROOT / ".github" / "workflows" / name).read_text())


@pytest.mark.parametrize("name", ["validate.yml", "pin-sha.yml"])
def test_every_job_of_the_workflow_has_a_time_limit(name):
    for job, spec in _workflow(name)["jobs"].items():
        assert isinstance(spec.get("timeout-minutes"), int), f"{name}: job {job} has no timeout-minutes"


def test_the_suite_runs_on_both_oses_as_a_serial_job_and_two_parallel_shards():
    jobs = _workflow("validate.yml")["jobs"]
    for name, prefix in (("tests-linux", "ubuntu"), ("tests-macos", "macos")):
        include = jobs[name]["strategy"]["matrix"]["include"]
        assert {(e["test_part"], e["test_shard"]) for e in include} == {
            ("serial", ""), ("parallel", "1/2"), ("parallel", "2/2")}
        assert len(include) == 3 and all(e["os"].startswith(prefix) for e in include)
        assert all(image.startswith(prefix) for e in include for image in e.get("runners", [e["os"]]))


def test_the_marketplace_pin_waits_for_a_successful_validate_run_of_a_master_push():
    spec = _workflow("pin-sha.yml")
    triggers = spec.get("on", spec.get(True))
    assert triggers["workflow_run"]["workflows"] == ["validate"] and "workflow_dispatch" in triggers
    assert "push" not in triggers and "pull_request" not in triggers
    condition = spec["jobs"]["pin-sha"]["if"]
    for part in ("conclusion == 'success'", "event == 'push'", "head_branch == 'master'"):
        assert part in condition
