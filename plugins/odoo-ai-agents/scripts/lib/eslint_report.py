#!/usr/bin/env python3
"""eslint_report.py - read an eslint `--format json` report for verify-frontend.sh.

Stdlib only.

  problems <report.json>
      One line per problem of every linted file: `<path>:<line>:<col>  <severity>  <message>
      [<rule>]`, then one `ignored by eslint: <path>` line per file eslint skipped.
  counts <report.json>
      One line `LINTED=<n> IGNORED=<n> ERRORS=<n> WARNINGS=<n>`.

A file eslint skipped (a dot-directory in the path, `.eslintignore`) appears in the report as
one severity-1 message without a rule whose text starts with `File ignored`; it counts as
IGNORED, never as LINTED, and its warning is not a problem of the code. Exit 3 when the report
is missing or is not an eslint report.
"""
import json
import sys

SEVERITY = {1: "warning", 2: "error"}


def _is_ignored(result):
    msgs = result.get("messages") or []
    return (len(msgs) == 1 and msgs[0].get("ruleId") is None and msgs[0].get("severity") == 1
            and str(msgs[0].get("message", "")).startswith("File ignored"))


def _load(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, list) or not all(isinstance(r, dict) for r in data):
        raise ValueError("not an eslint report")
    return data


def problems(results):
    for res in results:
        if _is_ignored(res):
            continue
        for msg in res.get("messages") or []:
            sev = SEVERITY.get(msg.get("severity"), "problem")
            rule = msg.get("ruleId")
            print(f"{res.get('filePath', '?')}:{msg.get('line', 0)}:{msg.get('column', 0)}  "
                  f"{sev}  {msg.get('message', '')}{f'  [{rule}]' if rule else ''}")
    for res in results:
        if _is_ignored(res):
            print(f"ignored by eslint: {res.get('filePath', '?')}")


def counts(results):
    ignored = sum(1 for r in results if _is_ignored(r))
    errors = sum(int(r.get("errorCount", 0)) for r in results if not _is_ignored(r))
    warnings = sum(int(r.get("warningCount", 0)) for r in results if not _is_ignored(r))
    print(f"LINTED={len(results) - ignored} IGNORED={ignored} ERRORS={errors} WARNINGS={warnings}")


def main(argv):
    if len(argv) != 2 or argv[0] not in ("problems", "counts"):
        sys.stderr.write("Usage: eslint_report.py problems|counts <report.json>\n")
        return 2
    try:
        results = _load(argv[1])
    except (OSError, ValueError):
        return 3
    (problems if argv[0] == "problems" else counts)(results)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
