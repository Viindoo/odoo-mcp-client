#!/usr/bin/env python3
"""ci_rerun_decision.py - should a finished CI run be started again?

    ci_rerun_decision.py --run-conclusion <conclusion> --attempt <n> [--annotations FILE] < jobs.jsonl

Reads the jobs of one attempt of a workflow run from stdin, one JSON object per line (or one JSON
array, or the API's `{"jobs": [...]}` object), as the GitHub Actions jobs API returns them, the
conclusion of the run itself and the number of the attempt. `--annotations` names a file with one
JSON object per line, `{"job_id": <id of a job>, "annotations": [<check-run annotation>, ...]}`, as
the check-run annotations API returns the annotations of each job that did not pass.

A job that did not pass is one GitHub stopped when it
  - never started: GitHub cancelled it before a runner took it (no runner, no step); or
  - timed out: it ran, and GitHub stopped it at its time limit - the job is cancelled and carries
    GitHub's own annotation about the maximum execution time.
Any other job that did not pass ran and ended red, or was cancelled by a person or a newer push.

Exit 0 (re-run) when the run ended `failure` or `cancelled` and every job that did not pass is a job
GitHub stopped:
  - a job no runner picked up is started again on every attempt (the workflow bounds the attempts);
  - a job that timed out is started again once, on the run's first attempt: on a later attempt it
    counts as a job that ran and ended red, so a job that hangs for a real reason costs one extra run;
  - in a run that ended `cancelled`, a never-started job counts only when GitHub's annotation says no
    runner took it (a queued job of a run somebody cancelled carries another), and one timed-out job
    is needed besides: without one, the run was cancelled from outside.
Exit 1 otherwise, with the reason and the jobs in the way. Exit 2 on input it cannot read.
Prints one line: `re-run: ...` or `leave: ...`. Stdlib only, no network.
"""
from __future__ import annotations

import argparse
import json
import re
import sys

PASSED = {"success", "skipped", "neutral"}
RERUNNABLE_RUNS = {"failure", "cancelled"}
# GitHub words the time-limit annotation two ways: "The job has exceeded ..." and
# "The job running on runner <name> has exceeded ...". Any other wording matches nothing.
TIME_LIMIT_MESSAGE = re.compile(r"^The job (?:running on runner .+? )?has exceeded the maximum execution time\b")
NO_RUNNER_MESSAGE = re.compile(r"^The job was not acquired by Runner\b")
FIRST_ATTEMPT = 1


def never_started(job):
    """A job GitHub cancelled before any runner took it: no runner, no step."""
    return (job.get("conclusion") == "cancelled"
            and not job.get("runner_id")
            and not job.get("runner_name")
            and not job.get("steps"))


def _has_note(job, annotations, pattern):
    return any(note.get("annotation_level") == "failure" and pattern.match(note.get("message") or "")
               for note in annotations.get(job.get("id"), []))


def timed_out(job, annotations):
    """A job GitHub stopped at its time limit: cancelled (or timed out) with GitHub's own
    annotation about the maximum execution time. A reworded annotation matches nothing."""
    return job.get("conclusion") in ("cancelled", "timed_out") and _has_note(job, annotations, TIME_LIMIT_MESSAGE)


def no_runner_took(job, annotations):
    """A never-started job that GitHub's own annotation says no runner took."""
    return never_started(job) and _has_note(job, annotations, NO_RUNNER_MESSAGE)


def _name(job):
    """A job name on one line, so a message that names it stays one line."""
    return re.sub(r"[\x00-\x1f\x7f]+", " ", str(job.get("name", "?")))


def decide(jobs, run_conclusion, attempt, annotations=None):
    """(rerun, reason, names): whether to start the run again, why, and the jobs the reason names -
    those to start again, or those in the way."""
    annotations = annotations or {}
    red = [job for job in jobs if job.get("conclusion") not in PASSED]
    if run_conclusion not in RERUNNABLE_RUNS:
        return False, "the run ended " + str(run_conclusion), [_name(j) for j in red]
    if not red:
        return False, "no job to re-run", []
    cancelled_run = run_conclusion == "cancelled"
    first = attempt == FIRST_ATTEMPT

    def stopped(job):
        queued = no_runner_took(job, annotations) if cancelled_run else never_started(job)
        return queued or (first and timed_out(job, annotations))

    in_the_way = [job for job in red if not stopped(job)]
    if in_the_way:
        return False, "not stopped by GitHub", [_name(j) for j in in_the_way]
    names = [_name(j) for j in red]
    if cancelled_run and not any(timed_out(j, annotations) for j in red):
        return False, "the run was cancelled and no job exceeded its time limit", names
    return True, "GitHub stopped it", names


def read_jobs(text):
    text = text.strip()
    if not text:
        return []
    try:
        data = json.loads(text)
    except ValueError:
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    if isinstance(data, dict):
        return data["jobs"] if "jobs" in data else [data]
    return data


def read_annotations(text):
    """{job id: [annotation, ...]} from one `{"job_id", "annotations"}` object per line."""
    found = {}
    for line in text.splitlines():
        if line.strip():
            record = json.loads(line)
            found.setdefault(record["job_id"], []).extend(record["annotations"])
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run-conclusion", required=True)
    parser.add_argument("--attempt", required=True, type=int)
    parser.add_argument("--annotations")
    args = parser.parse_args(argv)
    try:
        jobs = read_jobs(sys.stdin.read())
        annotations = {}
        if args.annotations:
            with open(args.annotations, encoding="utf-8") as handle:
                annotations = read_annotations(handle.read())
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print("ci_rerun_decision: cannot read the input: %s" % exc, file=sys.stderr)
        return 2
    rerun, reason, names = decide(jobs, args.run_conclusion, args.attempt, annotations)
    print("%s: %s%s" % ("re-run" if rerun else "leave", reason, " - " + ", ".join(names) if names else ""))
    return 0 if rerun else 1


if __name__ == "__main__":
    sys.exit(main())
