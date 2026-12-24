#!/usr/bin/env python3
"""ci_rerun_decision.py - should a finished CI run be started again?

    ci_rerun_decision.py < jobs.jsonl

Reads the jobs of one attempt of a workflow run, one JSON object per line (or one JSON array, or
the API's `{"jobs": [...]}` object), as the GitHub Actions jobs API returns them.

Exit 0 when every job that did not pass is a job no runner picked up - GitHub cancelled it before
it started, so it ran no step and says nothing about the change - and prints their names.
Exit 1 otherwise, with the reason: nothing to re-run, or a job that ran ended red.
Exit 2 on input it cannot read. Stdlib only.
"""
from __future__ import annotations

import json
import sys

PASSED = {"success", "skipped", "neutral"}


def never_started(job):
    """A job GitHub cancelled before any runner took it: no runner, no step."""
    return (job.get("conclusion") == "cancelled"
            and not job.get("runner_id")
            and not job.get("runner_name")
            and not job.get("steps"))


def decide(jobs):
    """(rerun, names): the jobs to start again, or the jobs that forbid it."""
    red = [job for job in jobs if job.get("conclusion") not in PASSED]
    ran = [job for job in red if not never_started(job)]
    if not red or ran:
        return False, [job.get("name", "?") for job in ran]
    return True, [job.get("name", "?") for job in red]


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


def main():
    try:
        jobs = read_jobs(sys.stdin.read())
    except (ValueError, KeyError, TypeError) as exc:
        print("ci_rerun_decision: cannot read the jobs: %s" % exc, file=sys.stderr)
        return 2
    rerun, names = decide(jobs)
    if rerun:
        print("re-run: no runner picked up " + ", ".join(names))
        return 0
    if names:
        print("leave: ran and ended red - " + ", ".join(names))
    else:
        print("leave: no job to re-run")
    return 1


if __name__ == "__main__":
    sys.exit(main())
