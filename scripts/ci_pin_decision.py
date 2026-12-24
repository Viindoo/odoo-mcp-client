#!/usr/bin/env python3
"""ci_pin_decision.py - should a green master commit be published to the marketplace?

    ci_pin_decision.py < compare.json

Reads what the GitHub compare API says about `<commit the marketplace pins now>...<this commit>`:
one or more JSON objects (one per page) with `status` (identical, ahead, behind, diverged) and
`files` (a list of paths, or of objects with a `filename`).

Exit 0 and print why when this commit is AHEAD of the pinned one and plugin content differs
between the two (everything the marketplace has not published yet, not the head commit alone).
Exit 1 and print why when there is nothing to pin: same commit, behind it (a pin never moves
backwards), not a descendant of it, or no plugin file differs.
Exit 2 on input it cannot read. Stdlib only.
"""
from __future__ import annotations

import json
import re
import sys

PLUGIN_PATH = re.compile(r"^plugins/(odoo-ai-agents|odoo-semantic-mcp|git-toolkit)/")
# The compare API lists at most this many files; a full list may hide a plugin file.
FILE_LIST_CAP = 300


def read_pages(text):
    pages, decoder, pos = [], json.JSONDecoder(), 0
    while True:
        while pos < len(text) and text[pos].isspace():
            pos += 1
        if pos >= len(text):
            break
        obj, pos = decoder.raw_decode(text, pos)
        pages.extend(obj if isinstance(obj, list) else [obj])
    if not pages:
        raise ValueError("empty input")
    return pages


def decide(pages):
    """(pin, reason)."""
    status = pages[0]["status"]
    paths = [f if isinstance(f, str) else f["filename"] for page in pages for f in page.get("files", [])]
    if status == "identical":
        return False, "the marketplace already pins this commit"
    if status == "behind":
        return False, "this commit is behind the pinned one: a pin never moves backwards"
    if status != "ahead":
        return False, "this commit is not a descendant of the pinned one (%s): a pin never moves backwards" % status
    if any(PLUGIN_PATH.match(p) for p in paths):
        return True, "ahead of the pinned commit, with plugin content changed since it"
    if len(paths) >= FILE_LIST_CAP:
        return True, "ahead of the pinned commit, with a file list too long to rule plugin content out"
    return False, "ahead of the pinned commit, but no plugin content changed since it"


def main():
    try:
        pages = read_pages(sys.stdin.read())
        pin, reason = decide(pages)
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        print("ci_pin_decision: cannot read the comparison: %s" % exc, file=sys.stderr)
        return 2
    print(("pin: " if pin else "leave: ") + reason)
    return 0 if pin else 1


if __name__ == "__main__":
    sys.exit(main())
