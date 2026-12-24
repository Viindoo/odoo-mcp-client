"""The lines of a transcript that can hold given tool calls - the reader behind transcript-lines.sh.

    transcript_lines.py lines [-i] FILE KEY...
        Every line of FILE that contains one of the fixed-string KEYs (-i: whatever the case).
    transcript_lines.py calls FILE [--probe P]... [--else ALT]... KEY...
        The lines `lines` prints, plus every line that holds the result of a tool_use block found
        on them whose JSON holds a KEY. With --probe, the KEYs apply only when a line of FILE
        contains a probe; otherwise the --else keys do.
    transcript_lines.py results FILE ID...
        Every line that holds the result of one of the tool_use IDs.
    transcript_lines.py reverse FILE
        Every line of FILE, last to first (what `tac` prints), read from the end in blocks: a reader
        that stops early (a closed pipe) has read only the tail it asked for.
    transcript_lines.py views DIR FILE (--view NAME MODE ARG...)...
        Several of the queries above answered by one read of FILE: what `MODE ARG...` prints is
        written to DIR/NAME.

A KEY or ID argument may hold several, one per line. Exit status: 0 when a line was printed (for
`views`: when the views were written), 1 otherwise.

FILE is read once, and the cost does not grow with the number of calls found: a transcript grows to
tens of MB and thousands of calls, and a hook that outruns its timeout is cancelled.
"""
import json
import os
import re
import sys

# How a line names the call whose result it holds: a tool_result block's `tool_use_id`, or the
# `<tool-use-id>` of a background task's notification.
_REF_MARKS = (b"tool_use_id", b"tool-use-id")
_REF = re.compile(rb'(?:tool_use_id\\*"\s*:\s*\\*"|tool-use-id>)([^"\\<]+)')


def _split(args):
    return [k.encode("utf-8", "surrogateescape") for a in args for k in a.split("\n") if k]


def _grouped(keys):
    """`keys` as (common prefix, keys) pairs: a line without the prefix is searched once for the
    whole group, and nearly every line of a transcript holds no key at all."""
    groups = {}
    for k in keys:
        groups.setdefault(k[:2], []).append(k)
    return [(os.path.commonprefix(g), g) for g in groups.values()]


def _found(line, groups):
    return {k for prefix, keys in groups if prefix in line for k in keys if k in line}


def _refs(line):
    found = []
    for mark in _REF_MARKS:
        at = line.find(mark)
        while at >= 0:
            m = _REF.match(line, at)
            if m:
                found.append(m.group(1))
            at = line.find(mark, at + len(mark))
    return found


def _calls_on(line):
    """(id, compact JSON) of every tool_use block on `line`."""
    try:
        rec = json.loads(line)
    except ValueError:
        return []
    if not isinstance(rec, dict):
        return []
    holder = rec.get("message") or rec
    content = holder.get("content") if isinstance(holder, dict) else None
    if not isinstance(content, list):
        return []
    calls = []
    for block in content:
        if isinstance(block, dict) and block.get("type") == "tool_use":
            ident = block.get("id")
            if isinstance(ident, str) and ident:
                dumped = json.dumps(block, separators=(",", ":"), ensure_ascii=False)
                calls.append((ident.encode("utf-8", "surrogateescape"),
                              dumped.encode("utf-8", "surrogateescape")))
    return calls


class _Query:
    def __init__(self, mode, args):
        if mode not in ("lines", "calls", "results"):
            raise ValueError(mode)
        self.mode, self.nocase = mode, False
        probes, alt = [], []
        if mode == "lines" and args[:1] == ["-i"]:
            self.nocase, args = True, args[1:]
        while mode == "calls" and len(args) >= 2 and args[0] in ("--probe", "--else"):
            (probes if args[0] == "--probe" else alt).append(args[1])
            args = args[2:]
        self.ids = set(_split(args)) if mode == "results" else set()
        self.keys = [] if mode == "results" else _split(args)
        if self.nocase:
            self.keys = [k.lower() for k in self.keys]
        self.probes, self.alt = _split(probes), _split(alt)
        self.probed, self.kept, self.alt_kept = False, [], []


def _run(path, queries):
    """The lines each query selects, in file order."""
    exact = _grouped({k for q in queries if not q.nocase for k in q.keys + q.probes + q.alt})
    folded = _grouped({k for q in queries if q.nocase for k in q.keys})
    # A prefix without letters needs no lower-casing to be ruled out.
    caseless = folded and all(p.lower() == p.upper() for p, _ in folded)
    want_refs = any(q.mode != "lines" for q in queries)
    lines, offsets, by_ref = {}, {}, {}
    offset = 0
    with open(path, "rb") as f:
        for n, line in enumerate(f):
            hits = _found(line, exact)
            low_hits = ()
            if folded and (not caseless or any(p in line for p, _ in folded)):
                low_hits = _found(line.lower(), folded)
            if hits or low_hits:
                for q in queries:
                    on = low_hits if q.nocase else hits
                    if any(k in on for k in q.keys):
                        q.kept.append(n)
                        lines[n] = line
                    if q.probes:
                        q.probed = q.probed or any(k in on for k in q.probes)
                        if any(k in on for k in q.alt):
                            q.alt_kept.append(n)
                            lines[n] = line
            if want_refs:
                for ref in _refs(line):
                    by_ref.setdefault(ref, []).append(n)
                    offsets[n] = offset
            offset += len(line)
        calls = {}
        answers = []
        for q in queries:
            keys, kept = q.keys, q.kept
            if q.probes and not q.probed:
                keys, kept = q.alt, q.alt_kept
            ids = q.ids
            if q.mode == "calls":
                ids = set()
                for n in kept:
                    if n not in calls:
                        calls[n] = _calls_on(lines[n])
                    ids.update(i for i, dumped in calls[n] if any(k in dumped for k in keys))
            chosen = set(kept)
            for ident in ids:
                chosen.update(by_ref.get(ident, ()))
            answer = []
            for n in sorted(chosen):
                if n not in lines:
                    f.seek(offsets[n])
                    lines[n] = f.readline()
                answer.append(lines[n])
            answers.append(answer)
    return answers


def _write(out, lines):
    for line in lines:
        out.write(line if line.endswith(b"\n") else line + b"\n")


def _views(args):
    if len(args) < 2:
        return 2
    folder, path, args = args[0], args[1], args[2:]
    specs = []
    for a in args:
        if a == "--view":
            specs.append([])
        elif specs:
            specs[-1].append(a)
    if not specs or any(len(s) < 3 for s in specs):
        return 2
    answers = _run(path, [_Query(s[1], s[2:]) for s in specs])
    for spec, answer in zip(specs, answers):
        with open(os.path.join(folder, spec[0]), "wb") as out:
            _write(out, answer)
    return 0


def _reverse(path, out, block=1 << 20):
    """Write the lines of `path` to `out`, last to first, each ended by a newline."""
    with open(path, "rb") as f:
        at = f.seek(0, os.SEEK_END)
        carry, first = b"", True
        while at > 0:
            step = min(block, at)
            at -= step
            f.seek(at)
            parts = (f.read(step) + carry).split(b"\n")
            if first and parts[-1] == b"":
                parts.pop()
            first = False
            carry = parts[0]
            for line in reversed(parts[1:]):
                out.write(line + b"\n")
        if not first:
            out.write(carry + b"\n")


def main(argv):
    if argv[:1] == ["views"]:
        return _views(argv[1:])
    if argv[:1] == ["reverse"] and len(argv) == 2:
        try:
            _reverse(argv[1], sys.stdout.buffer)
            sys.stdout.buffer.flush()
        except BrokenPipeError:
            sys.stderr.close()
        return 0
    if len(argv) < 2:
        return 2
    mode, args = argv[0], argv[1:]
    flags = ["-i"] if mode == "lines" and args[0] == "-i" else []
    args = args[len(flags):]
    if not args:
        return 2
    answer = _run(args[0], [_Query(mode, flags + args[1:])])[0]
    try:
        _write(sys.stdout.buffer, answer)
        sys.stdout.buffer.flush()
    except BrokenPipeError:
        sys.stderr.close()
    return 0 if answer else 1


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (OSError, ValueError):
        sys.exit(1)
