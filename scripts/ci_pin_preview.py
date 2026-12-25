#!/usr/bin/env python3
"""ci_pin_preview.py - once this pull request is merged, will the marketplace publish it?

    ci_pin_preview.py PR_NUMBER [--pinned SHA]

Answers for the pull request AS MERGED into its base: the commit GitHub makes by merging it (the
test merge of an open pull request, the merge commit of a merged one) is compared with the commit
the live marketplace pins now (scripts/marketplace_catalog.py; --pinned SHA names another pin, to
read what that pin would have decided), and scripts/ci_pin_decision.py decides for that range.
Everything the base gained since the pin counts, as it does when the pin is made.

Read-only through the GitHub API of `$GITHUB_REPOSITORY` (the `gh` CLI), a pull request from a fork
included; it needs no secret beyond the read access `gh` already has.

Prints `pin: ...` or `leave: ...`, or `unknown: ...` when GitHub has no merged commit to compare
(the pull request conflicts with its base, or GitHub has not computed the merge yet): that is an
answer, not a failure. Exit 0 for all three. Exit 2 when the pull request, the pinned commit or the
comparison cannot be read. Stdlib only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ci_pin_decision  # noqa: E402
import marketplace_catalog as mc  # noqa: E402

DEFAULT_REPOSITORY = "Viindoo/odoo-mcp-client"
# GitHub computes the merge of an open pull request when it is asked for it: `mergeable` is null until then.
MERGE_TRIES = 6
MERGE_PAUSE = 5
# Seconds one GitHub call may take.
GH_TIMEOUT = 60
# `gh api --include` puts the status line and the headers of each response before its body.
STATUS_LINE = re.compile(r"^HTTP/\S+ (\d{3})", re.MULTILINE)
RESPONSE_HEAD = re.compile(r"^HTTP/\S+ \d{3}.*?^\r?\n", re.MULTILINE | re.DOTALL)


def is_momentary(code, statuses):
    """True when a failed `gh api` call can succeed if asked again. `code` is its exit status and
    `statuses` the HTTP status of each response it printed: none, or a success it then failed to read
    or to follow, is no complete answer; 408, 429 and 5xx ask to try later; any other status is a
    refusal that stands, as is exit status 4 (gh has no credentials)."""
    if code == 4:
        return False
    if not statuses:
        return True
    last = statuses[-1]
    return 200 <= last < 300 or last in (408, 429) or last >= 500


def gh_api(path, *args, run=subprocess.run):
    """The body `gh api` prints for `path`, every page of it; a momentary failure is asked again."""
    def attempt():
        try:
            done = run(["gh", "api", path, "--include", *args], capture_output=True, text=True, timeout=GH_TIMEOUT)
        except subprocess.TimeoutExpired as exc:
            return exc, "ci_pin_preview: GitHub did not answer %s within %d s" % (path, GH_TIMEOUT)
        statuses = [int(s) for s in STATUS_LINE.findall(done.stdout)]
        if done.returncode and is_momentary(done.returncode, statuses):
            return done, "ci_pin_preview: the GitHub call %s failed: %r" % (path, done.stderr.strip())
        return done, None

    done = mc.try_again(attempt)
    if isinstance(done, subprocess.TimeoutExpired):
        raise done
    if done.returncode:
        raise ValueError("the GitHub call %s failed: %s" % (path, done.stderr.strip()))
    return RESPONSE_HEAD.sub("", done.stdout)


def merged_commit(pull):
    """(sha, reason): the commit that is the pull request merged into its base, else (None, why not).
    ValueError when `pull` is not a pull request."""
    if not isinstance(pull, dict) or "merged" not in pull or "mergeable" not in pull:
        raise ValueError("not a pull request")
    if pull["merged"]:
        if not pull.get("merge_commit_sha"):
            return None, "GitHub names no merge commit of this pull request"
        return pull["merge_commit_sha"], "the pull request is merged"
    if pull["mergeable"] is False:
        return None, "the pull request conflicts with its base, so there is no merged commit to compare"
    if pull["mergeable"] is None or not pull.get("merge_commit_sha"):
        return None, "GitHub has not computed the merge of this pull request yet"
    return pull["merge_commit_sha"], "the test merge of the pull request into its base"


def read_pull(number, fetch, sleep=time.sleep):
    """The pull request as JSON, asking again while GitHub is still computing its merge."""
    for attempt in range(MERGE_TRIES):
        pull = json.loads(fetch(number))
        if not isinstance(pull, dict) or pull.get("merged") or pull.get("mergeable") is not None:
            return pull
        if attempt + 1 < MERGE_TRIES:
            sleep(MERGE_PAUSE)
    return pull


def preview(pinned, pull, compare):
    """(pin, line): pin is True, False, or None when there is nothing to compare; ValueError when
    the pull request or the comparison cannot be read."""
    if not pinned:
        raise ValueError("the marketplace pins no commit of %s" % mc.PIN_PLUGIN)
    sha, why = merged_commit(pull)
    if not sha:
        return None, "unknown: %s" % why
    try:
        pin, reason = ci_pin_decision.decide(ci_pin_decision.read_pages(compare(pinned, sha)))
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError("unexpected comparison: %s" % exc)
    return pin, "%s: %s (pinned %s, pull request as merged %s)" % ("pin" if pin else "leave", reason, pinned[:7], sha[:7])


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("number", type=int, help="the pull request number")
    parser.add_argument("--pinned", metavar="SHA", help="compare with this commit instead of the live pin")
    args = parser.parse_args(argv[1:])
    repository = os.environ.get("GITHUB_REPOSITORY", DEFAULT_REPOSITORY)
    try:
        pinned = args.pinned or mc.pinned_shas(mc.read_live_catalog(), [mc.PIN_PLUGIN])[mc.PIN_PLUGIN]
        pull = read_pull(args.number, lambda n: gh_api("repos/%s/pulls/%d" % (repository, n)))
        compare = lambda p, h: gh_api("repos/%s/compare/%s...%s" % (repository, p, h), "--paginate",
                                      "--jq", "{status, files: [.files[].filename]}")
        print(preview(pinned, pull, compare)[1])
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print("ci_pin_preview: cannot read the comparison: %s" % exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
