"""
config_merge.py - Safe, idempotent config merge utility (stdlib only, no pip).

Subcommands:
  json-merge <target.json>
      Read a JSON fragment from stdin and deep-merge it into target.
      Dict keys are merged recursively. Lists are unioned (no duplicates).
      Creates target if it does not exist.
      Refuses to overwrite a target that is not valid JSON (exit 2).
      Creates a timestamped backup before any write.
      Idempotent: if merged result equals current content, prints "unchanged"
      and does NOT create a backup.

  toml-ensure-table <target.toml> <table_header>
      Read key=value lines from stdin. Ensure the named TOML table exists.
      If the table is already present, print "exists" and exit 0.
      Otherwise APPEND the header + body to the end of the file (preserving
      comments and formatting) and create a backup first.
      Requires py3.11+ for tomllib; falls back to text scan on older Python.

  toml-upsert-instance-keys <instances.toml> <series> <profile> PAIR...
      Insert-or-replace keys on the ONE [[instance]] block matching
      (series, profile). PAIR is KEY=VALUE (a TOML string) or KEY[]=A,B (a TOML
      array of strings; KEY[]= is the empty array). Unknown keys, comments and
      other blocks are kept byte for byte; atomic write. See its docstring.

  json-ensure-allow <settings.json> <prefix> [<prefix> ...]
      Idempotently append permission prefixes into permissions.allow[], in ONE
      write. Mirrors the exact logic from odoo-semantic-mcp/commands/connect.md
      step 5: setdefault, backup, refuse invalid JSON (exit 2), idempotent.

  json-has-allow <settings.json> <rule> [<rule> ...]
      Read-only. Exit 0 when every <rule> is exactly in permissions.allow[];
      exit 1 when one is missing or the file is missing or unreadable.

  json-prune-tagged <settings.json> <dotted.array.path> <prefix> [--regex] [--add]
      Remove every STRING entry of the array at <dotted.array.path> (for example
      autoMode.allow or permissions.ask) that starts with <prefix> (with --regex:
      that matches the regular expression <prefix> from its start). Never removes
      the literal "$defaults" and never a non-string entry. Prune-only: adds
      nothing without --add; a missing path or an array with nothing to prune is a
      no-op (exit 0, no backup). Backup before write, refuse invalid JSON (exit 2).
      With --add, a JSON array on stdin is added in the SAME write: its entries the
      pruned array does not hold are appended, and "$defaults" among them goes
      first. The file never holds the pruned array without them.

  json-ensure-first <settings.json> <dotted.array.path> <value>
      Make <value> the FIRST element of the array at <dotted.array.path>,
      creating the path when absent and moving an existing occurrence to the
      front. Same safety contract (backup, exit 2 on invalid JSON, idempotent).

  json-rule-covered <settings.json> <rule>
      Read-only (never writes, never backs up). Exit 0 if <rule> is ALREADY
      GRANTED by an existing permissions.allow[] entry - an exact duplicate,
      or a small, explicitly enumerated set of provably-broader forms (see
      below); exit 1 otherwise. Used before writing a permission rule so a
      setup step adds NOTHING when the permission is already covered.
      DELIBERATELY CONSERVATIVE: coverage is recognized ONLY for forms whose
      semantics are unambiguous per Claude Code's own documentation
      (https://code.claude.com/docs/en/permissions). Anything not on this
      list - including a same-tool relative glob like "Read(**)", whose
      anchor is the SESSION's actual working directory and therefore cannot
      be proven to contain an absolute target path ahead of time - is NOT
      treated as coverage, so the caller still adds the rule. This bias is
      intentional: concluding "covered" when it is not means the permission
      is silently never granted (breaks function, a missed prompt with no
      error); concluding "not covered" when it actually is means one harmless
      redundant rule gets written (visible, self-correcting clutter). The
      two errors are NOT symmetric - do not "improve" this matcher to guess
      at forms outside the enumerated set. Recognized forms:
        1. Exact string duplicate of <rule>.
        2. A bare tool-name rule (e.g. "Bash", "Read", "Edit" with no
           parentheses) for the SAME tool - documented to match every use of
           that tool unconditionally.
        3. "<Tool>(*)" for the SAME tool - documented equivalent to the bare
           tool-name form (established explicitly for Bash in the docs;
           applied here to any tool since the underlying glob semantics -
           "*" matches any sequence of characters - are tool-agnostic for a
           lone, unanchored "*" specifier).
        4. An existing "<Tool>(//<ancestor>/**)" entry (filesystem-root
           anchored, via the "//" prefix) whose <ancestor> is <rule>'s own
           anchor path or a strict parent directory of it, when <rule> is
           itself of the SAME "<Tool>(//<path>/**)" shape. Both sides share
           the unambiguous filesystem-root anchor, so containment is a plain
           string-prefix check, independent of any session's working
           directory.
        5. For Bash rules only: an existing "Bash(<P> *)" or "Bash(<P>:*)"
           entry (a literal, wildcard-free <P> followed by the documented
           trailing-wildcard form) where <rule>'s own command text starts
           with "<P> " (P then a literal space) - the documented prefix-match
           semantics for Bash rules.

  mcp-server-matches <json|toml> <target> <name>
      Read-only. Read the DESIRED server spec ({"command", "args", "env"}) as JSON
      on stdin; exit 0 when <target> registers server <name> with exactly that
      command, args and env, 1 when it is missing or differs (drift), 2 when the
      target cannot be parsed. json: <target>.mcpServers.<name> (Gemini settings,
      Claude's ~/.claude.json user scope). toml: [mcp_servers.<name>] (Codex).

  mcp-server-set <json|toml> <target> <name>
      REPLACE server <name> with the spec on stdin (extra keys such as "trust"
      are written too). Never merges: a merged args list would keep a stale
      flag next to its replacement. Backup before write, refuse invalid JSON
      (exit 2), "unchanged" (no write, no backup) when already identical.

Backups: every write keeps a copy of the file as it was, `<target>.bak.<ten-digit unix time>`.
Writes in the same second each keep a copy: a name that exists is never overwritten, the next
free second is used. A copy this code made is removed only when it was made more than
BACKUP_MAX_AGE_DAYS ago and is not among the BACKUPS_KEPT newest, its age read from the time in
its name (see _backup_made_at); a file of any other name is never touched.

Exit codes:
  0  success / no change needed
  1  general error (I/O, parse failure for input, etc.)
  2  target file exists but is not valid JSON/TOML (refuse to overwrite)

Usage examples:
  # Merge a fragment into a JSON settings file
  echo '{"mcpServers": {"my-server": {"url": "http://localhost:8000"}}}' \\
    | python3 config_merge.py json-merge ~/.claude/settings.json

  # Ensure a TOML table exists in pyproject.toml
  echo 'url = "http://localhost:8000"' \\
    | python3 config_merge.py toml-ensure-table pyproject.toml '[tool.my-server]'

  # Idempotently add a permission prefix
  python3 config_merge.py json-ensure-allow ~/.claude/settings.json mcp__plugin_odoo-semantic-mcp_odoo-semantic
"""

# Annotations stay strings: the builtin-generic / `X | None` forms below would
# otherwise be EVALUATED at import and crash every subcommand on Python < 3.10
# (3.8/3.9 hosts run the JSON-only setup steps through this file too).
from __future__ import annotations

import contextlib
import json
import os
import re
import shutil
import sys
import time

try:
    import fcntl
except ImportError:  # no flock on this platform
    fcntl = None


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _backup_ts() -> int:
    """Return a unix timestamp for backup suffixes.
    Honours TEST_BACKUP_TS env var so tests can pin a deterministic value."""
    raw = os.environ.get("TEST_BACKUP_TS")
    if raw:
        try:
            return int(raw)
        except ValueError:
            pass
    return int(time.time())


# Backups of one target this code made are removed only when they were BOTH made more than
# BACKUP_MAX_AGE_DAYS ago AND are not among the BACKUPS_KEPT newest of them, so a file written at
# every session start keeps its copies bounded without losing, within a month, the copy from
# before the plugin first touched it. Only names of the exact shape _backup writes,
# `<target>.bak.<ten-digit unix time>`, are ever considered; any other file is never touched.
BACKUPS_KEPT = 5
BACKUP_MAX_AGE_DAYS = 30
_BACKUP_NAME_DIGITS = 10


def _backup(path: str) -> str:
    """Copy path to a backup that is new, and return its path. The name is
    `<path>.bak.<ten-digit unix time>`: the current second, or the next second whose name is
    free, so several writes in one second - from one process or from several - each keep their
    own copy and no existing copy is overwritten. The name is claimed with an exclusive create,
    so two processes never take the same one. Then the backups of path this code made that are
    both old and beyond the newest few are removed (see BACKUPS_KEPT)."""
    ts = _backup_ts()
    while True:
        dst = f"{path}.bak.{ts:0{_BACKUP_NAME_DIGITS}d}"
        try:
            out = os.open(dst, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            ts += 1
            continue
        break
    try:
        with os.fdopen(out, "wb") as target, open(path, "rb") as source:
            shutil.copyfileobj(source, target)
        shutil.copymode(path, dst)
    except BaseException:
        try:
            os.unlink(dst)
        except OSError:
            pass
        raise
    _drop_old_backups(path, keep=dst)
    return dst


def _backup_made_at(name_time: int, file_time: float, now: float) -> float:
    """When a backup was made. Every plugin version names its copy by the second it made it, so
    that time is the one to trust; the file time of a copy made by an earlier version is the
    file time of the settings file at that moment, which can be far older. A name time later
    than now is no time a copy was made at, so then the file time stands. A copy whose file time
    is later than its name (touched since) counts from the later time: it is kept, never
    removed early."""
    return max(name_time if name_time <= now else 0, file_time)


def _drop_old_backups(path: str, keep: str = "") -> None:
    """Remove the backups of path this code made (`<path>.bak.<ten digits>`) that were made
    more than BACKUP_MAX_AGE_DAYS ago and are not among the BACKUPS_KEPT newest of them, the
    age of each read by _backup_made_at; `keep` is never removed."""
    directory = os.path.dirname(os.path.abspath(path))
    pattern = re.compile(re.escape(os.path.basename(path))
                         + r"\.bak\.([0-9]{%d})$" % _BACKUP_NAME_DIGITS)
    try:
        names = os.listdir(directory)
    except OSError:
        return
    now = time.time()
    found = []
    for name in names:
        match = pattern.match(name)
        if not match:
            continue
        full = os.path.join(directory, name)
        try:
            file_time = os.lstat(full).st_mtime
        except OSError:
            continue
        name_time = int(match.group(1))
        found.append((_backup_made_at(name_time, file_time, now), name_time, full))
    found.sort(reverse=True)
    cutoff = now - BACKUP_MAX_AGE_DAYS * 86400
    keep_real = os.path.abspath(keep) if keep else ""
    for made, _name_time, full in found[BACKUPS_KEPT:]:
        if made < cutoff and os.path.abspath(full) != keep_real:
            try:
                os.unlink(full)
            except OSError:
                pass


def _deep_merge(base: dict, fragment: dict) -> dict:
    """Recursively merge fragment into base.
    - dict values are merged recursively.
    - list values are unioned (preserving order, no duplicates by value).
    - scalar values from fragment overwrite base.
    Returns a NEW dict (base is not mutated).
    """
    result = dict(base)
    for key, fval in fragment.items():
        bval = result.get(key)
        if isinstance(bval, dict) and isinstance(fval, dict):
            result[key] = _deep_merge(bval, fval)
        elif isinstance(bval, list) and isinstance(fval, list):
            # Union: keep existing order, append new items only
            seen = set()
            merged = []
            for item in bval:
                # Use json-serialised form as a hashable key
                k = json.dumps(item, sort_keys=True)
                if k not in seen:
                    seen.add(k)
                    merged.append(item)
            for item in fval:
                k = json.dumps(item, sort_keys=True)
                if k not in seen:
                    seen.add(k)
                    merged.append(item)
            result[key] = merged
        else:
            result[key] = fval
    return result


def _load_json_target(path: str) -> dict:
    """Load JSON from path; return {} if file does not exist.
    Exits with code 2 if the file exists but is not valid JSON.
    """
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except json.JSONDecodeError as exc:
        print(
            f"x {path} is not valid JSON ({exc}). Refusing to overwrite.",
            file=sys.stderr,
        )
        sys.exit(2)


def _write_json(path: str, data: dict) -> None:
    """Publish data as indented JSON with a trailing newline, atomically: a reader
    never sees a half-written file."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    _atomic_replace(path, json.dumps(data, indent=2) + "\n")


@contextlib.contextmanager
def locked_target(path: str):
    """Hold an exclusive lock for one read-modify-write of `path`.

    Several hooks edit the same Claude settings file at the same time; without
    a lock two of them read the same content and the later write drops the
    other's change. The lock is taken on the directory holding the real file,
    because each write replaces the file itself and a lock on the old file would
    no longer guard the new one. Where flock is unavailable this is a no-op."""
    if fcntl is None:
        yield
        return
    directory = os.path.dirname(os.path.realpath(path))
    os.makedirs(directory, exist_ok=True)
    fd = os.open(directory, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


# ---------------------------------------------------------------------------
# Subcommand: json-merge
# ---------------------------------------------------------------------------

def cmd_json_merge(args: list[str]) -> int:
    """json-merge <target.json>

    Read a JSON fragment from stdin and deep-merge it into target.json.
    Creates the file if it does not exist. Idempotent.
    """
    if not args or args[0] in ("-h", "--help"):
        print(cmd_json_merge.__doc__)
        return 0
    if len(args) != 1:
        print("Usage: config_merge.py json-merge <target.json>", file=sys.stderr)
        return 1

    target_path = args[0]

    # Read fragment from stdin
    try:
        fragment_raw = sys.stdin.read()
        fragment = json.loads(fragment_raw)
    except json.JSONDecodeError as exc:
        print(f"x stdin is not valid JSON: {exc}", file=sys.stderr)
        return 1

    if not isinstance(fragment, dict):
        print("x Fragment must be a JSON object (dict), not a list or scalar.", file=sys.stderr)
        return 1

    # Load existing target (exits 2 on invalid JSON)
    existing = _load_json_target(target_path)
    merged = _deep_merge(existing, fragment)

    # Idempotency check: compare serialized forms
    existing_serial = json.dumps(existing, sort_keys=True)
    merged_serial = json.dumps(merged, sort_keys=True)
    if existing_serial == merged_serial:
        print("unchanged")
        return 0

    # Backup existing file before write
    if os.path.exists(target_path):
        bak = _backup(target_path)
        print(f"backup -> {bak}")

    _write_json(target_path, merged)
    print(f"ok -> {target_path}")
    return 0


# ---------------------------------------------------------------------------
# Subcommand: toml-ensure-table
# ---------------------------------------------------------------------------

def _split_toml_key(key_str: str) -> list[str]:
    """Split a dotted TOML key path on '.' that lies OUTSIDE quotes, stripping
    the surrounding quotes from each segment.

    Plain ``str.split(".")`` is wrong for quoted keys: a header like
    ``instance."17.0"`` must split to ``['instance', '17.0']``, not
    ``['instance', '"17', '0"']``.
    """
    parts: list[str] = []
    buf: list[str] = []
    in_quote = False
    quote_char = ""
    for ch in key_str:
        if in_quote:
            if ch == quote_char:
                in_quote = False
            else:
                buf.append(ch)
        elif ch in ('"', "'"):
            in_quote = True
            quote_char = ch
        elif ch == ".":
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    parts.append("".join(buf))
    return [p.strip() for p in parts]


def _toml_table_exists_tomllib(path: str, header: str) -> bool:
    """Use tomllib to detect if a TOML table header is already present.
    header is the raw bracket form, e.g. '[tool.my-server]' or
    '[mcp_servers.playwright]'.
    """
    try:
        import tomllib  # py3.11+
    except ImportError:
        return _toml_table_exists_text(path, header)

    # Normalise header to dot-path key sequence
    # Strip leading/trailing brackets and whitespace
    raw = header.strip()
    if raw.startswith("[["):
        # Array-of-tables: strip [[ ]]
        key_str = raw[2:-2].strip() if raw.endswith("]]") else raw[2:].strip("]").strip()
    elif raw.startswith("["):
        key_str = raw[1:-1].strip() if raw.endswith("]") else raw[1:].strip("]").strip()
    else:
        key_str = raw

    try:
        with open(path, "rb") as fh:
            data = tomllib.load(fh)
    except Exception:
        # Cannot parse; fall back to text scan
        return _toml_table_exists_text(path, header)

    # Walk the parsed tree along the key path (quote-aware split)
    parts = _split_toml_key(key_str)
    node = data
    for part in parts:
        if not isinstance(node, dict) or part not in node:
            return False
        node = node[part]
    return True


def _toml_array_has_item(path: str, array_name: str, field: str, value: str) -> bool:
    """True if the array-of-tables ``[[array_name]]`` already contains an item
    whose ``field`` equals ``value``. Uses tomllib (py3.11+) when available,
    else a minimal text scan over ``[[array_name]]`` blocks.
    """
    if not os.path.exists(path):
        return False
    try:
        import tomllib  # py3.11+
    except ImportError:
        return _toml_array_has_item_text(path, array_name, field, value)
    try:
        with open(path, "rb") as fh:
            data = tomllib.load(fh)
    except Exception:
        return _toml_array_has_item_text(path, array_name, field, value)
    items = data.get(array_name)
    if not isinstance(items, list):
        return False
    return any(
        isinstance(it, dict) and str(it.get(field)) == str(value) for it in items
    )


def _toml_array_has_item_text(path: str, array_name: str, field: str, value: str) -> bool:
    """Fallback for Python < 3.11: scan ``[[array_name]]`` blocks for a line
    ``field = "value"`` (string/bare scalar)."""
    if not os.path.exists(path):
        return False
    header = f"[[{array_name}]]"
    in_block = False
    pat = re.compile(
        r"^\s*" + re.escape(field) + r'\s*=\s*["\']?' + re.escape(str(value)) + r'["\']?\s*(#.*)?$'
    )
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                stripped = line.strip()
                if stripped == header:
                    in_block = True
                    continue
                if stripped.startswith("["):  # any other table/array ends the block
                    in_block = False
                    continue
                if in_block and pat.match(stripped):
                    return True
    except OSError:
        pass
    return False


def _toml_table_exists_text(path: str, header: str) -> bool:
    """Fallback: scan file text for the exact header line (stripped)."""
    if not os.path.exists(path):
        return False
    normalised = header.strip()
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if line.strip() == normalised:
                    return True
    except OSError:
        pass
    return False


def cmd_toml_ensure_table(args: list[str]) -> int:
    """toml-ensure-table <target.toml> <table_header>

    Read key=value body lines from stdin.
    Ensure [table_header] exists in target.toml.
    If already present: print "exists" and exit 0 (no change).
    If absent: append header + body to the end of the file, backup first.
    Creates file if it does not exist.
    """
    if not args or args[0] in ("-h", "--help"):
        print(cmd_toml_ensure_table.__doc__)
        return 0
    if len(args) != 2:
        print(
            "Usage: config_merge.py toml-ensure-table <target.toml> <table_header>",
            file=sys.stderr,
        )
        return 1

    target_path = args[0]
    header = args[1]

    # Normalise header: ensure it's wrapped in [ ]
    header_stripped = header.strip()
    if not (header_stripped.startswith("[") and header_stripped.endswith("]")):
        header_stripped = f"[{header_stripped}]"

    body_raw = sys.stdin.read()

    # Check existence
    if os.path.exists(target_path):
        if _toml_table_exists_tomllib(target_path, header_stripped):
            print("exists")
            return 0
        # Backup before modifying
        bak = _backup(target_path)
        print(f"backup -> {bak}")

    # Append block to file (preserves all existing content + comments)
    os.makedirs(os.path.dirname(os.path.abspath(target_path)), exist_ok=True)
    with open(target_path, "a", encoding="utf-8") as fh:
        fh.write("\n")
        fh.write(header_stripped + "\n")
        if body_raw.strip():
            # Ensure body ends with a newline
            fh.write(body_raw.rstrip("\n") + "\n")

    print(f"appended -> {target_path}")
    return 0


# ---------------------------------------------------------------------------
# Subcommand: toml-append-array-item
# ---------------------------------------------------------------------------

def cmd_toml_append_array_item(args: list[str]) -> int:
    """toml-append-array-item <target.toml> <array_name> <match_field> <match_value>

    Read key=value body lines from stdin. Ensure the array-of-tables
    [[array_name]] contains an item whose <match_field> == <match_value>.
    If such an item already exists: print "exists" and exit 0 (no change).
    Otherwise append a new [[array_name]] block with the body, backing up first.
    Creates the file if it does not exist. Idempotent.

    Unlike toml-ensure-table this keys uniqueness off a FIELD value rather than
    the table header, so it is safe for repeated [[array_name]] items.
    """
    if not args or args[0] in ("-h", "--help"):
        print(cmd_toml_append_array_item.__doc__)
        return 0
    if len(args) != 4:
        print(
            "Usage: config_merge.py toml-append-array-item "
            "<target.toml> <array_name> <match_field> <match_value>",
            file=sys.stderr,
        )
        return 1

    target_path, array_name, field, value = args
    body_raw = sys.stdin.read()

    existing = ""
    if os.path.exists(target_path):
        if _toml_array_has_item(target_path, array_name, field, value):
            print("exists")
            return 0
        bak = _backup(target_path)
        print(f"backup -> {bak}")
        with open(target_path, encoding="utf-8") as fh:
            existing = fh.read()

    addition = "\n" + f"[[{array_name}]]\n"
    if body_raw.strip():
        addition += body_raw.rstrip("\n") + "\n"

    # ATOMIC publish: write a sibling temp file, then os.replace it over the
    # target - same discipline as 45-venv.sh's _upsert_instance_keys. An
    # in-place append (the prior "a" mode) leaves a window in which the
    # host's only instance catalog is truncated/partial if the process is
    # killed mid-write.
    os.makedirs(os.path.dirname(os.path.abspath(target_path)), exist_ok=True)
    tmp = "%s.tmp.%d" % (target_path, os.getpid())
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(existing + addition)
        os.replace(tmp, target_path)
    except OSError as exc:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        print(f"x cannot write {target_path}: {exc}. Nothing was recorded.", file=sys.stderr)
        return 1

    print(f"appended -> {target_path}")
    return 0


# ---------------------------------------------------------------------------
# Subcommand: toml-upsert-instance-keys
# ---------------------------------------------------------------------------

def _toml_basic_string(value: str) -> str:
    """`value` as a TOML BASIC string literal.

    Unescaped, a single `"` closes the string early and the whole catalog stops
    parsing - not one field: every instances_io.load_instances consumer (the
    allocator, every setup step, the teardown hook) then fails until a human
    repairs the file by hand. A backslash is the quieter variant: `\\t` decodes to
    a TAB, so the recorded value is silently WRONG instead of loudly broken.
    Backslash FIRST, or the escapes introduced for `"` get escaped again.
    """
    return '"%s"' % value.replace("\\", "\\\\").replace('"', '\\"')


def _toml_value_span(src_lines: list, idx: int) -> int:
    """Index of the LAST line of the assignment starting at `idx`: the same line,
    unless its value opens an array that closes on a later line."""
    depth = 0
    quote = None
    j = idx
    text = src_lines[idx].split("=", 1)[1]
    while True:
        k = 0
        while k < len(text):
            ch = text[k]
            if quote:
                if ch == "\\" and quote == '"':
                    k += 2
                    continue
                if ch == quote:
                    quote = None
            elif ch in "\"'":
                quote = ch
            elif ch == "#":
                break
            elif ch == "[":
                depth += 1
            elif ch == "]":
                depth -= 1
            k += 1
        if depth <= 0 or j + 1 >= len(src_lines):
            return j
        j += 1
        text = src_lines[j]


def _inline_comment(text: str) -> str:
    """The trailing `# ...` comment of one TOML line (with the whitespace before
    it and without the newline), or "" - a `#` inside a quoted string is not one."""
    quote = None
    k = 0
    while k < len(text):
        ch = text[k]
        if quote:
            if ch == "\\" and quote == '"':
                k += 2
                continue
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == "#":
            start = k
            while start > 0 and text[start - 1] in " \t":
                start -= 1
            return text[start:].rstrip("\r\n")
        k += 1
    return ""


def _kept_comment(src_lines: list, first: int, last: int) -> str:
    """The inline comment a replaced assignment keeps: the one after its value
    (on its last line), else the one on its first line. Comments on the inner
    lines of a multi-line array annotate items that the new value replaces."""
    tail = _inline_comment(src_lines[last] if last != first
                           else src_lines[first].split("=", 1)[1])
    if tail or last == first:
        return tail
    return _inline_comment(src_lines[first].split("=", 1)[1])


def _atomic_replace(path: str, text: str) -> None:
    """Publish `text` as the new content of `path` atomically, KEEPING what the
    file already is: a symlink stays a symlink (its TARGET is replaced, in the
    target's directory), and the target's permission bits carry over (a 0600
    catalog must not come back world-readable). Raises OSError; the temp file is
    removed on failure."""
    real = os.path.realpath(path)
    try:
        mode = os.stat(real).st_mode & 0o7777
    except FileNotFoundError:
        mode = None
    tmp = "%s.tmp.%d" % (real, os.getpid())
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
            if mode is not None and hasattr(os, "fchmod"):
                os.fchmod(fh.fileno(), mode)
        os.replace(tmp, real)
    except OSError:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _scan_instance_blocks(src_lines: list) -> list:
    """[{series, profile, last_kv, keys: {key: (first, last)}}] per [[instance]]
    block. A multi-line array value is ONE assignment spanning several lines, so
    a continuation line is never mistaken for a key or a table header."""
    blocks, cur = [], None
    idx = 0
    while idx < len(src_lines):
        s = src_lines[idx].strip()
        if s == "[[instance]]":
            if cur:
                blocks.append(cur)
            cur = {"series": "", "profile": "", "last_kv": idx, "keys": {}}
            idx += 1
            continue
        if s.startswith("["):
            if cur:
                blocks.append(cur)
                cur = None
            idx += 1
            continue
        if cur is not None and "=" in s and not s.startswith("#"):
            key = s.split("=", 1)[0].strip()
            last = _toml_value_span(src_lines, idx)
            val = s.split("=", 1)[1].split("#", 1)[0].strip().strip('"').strip("'")
            cur["keys"].setdefault(key, (idx, last))
            cur["last_kv"] = last
            if key == "series":
                cur["series"] = val
            elif key == "profile":
                cur["profile"] = val
            idx = last + 1
            continue
        idx += 1
    if cur:
        blocks.append(cur)
    return blocks


_TOML_BARE_KEY = re.compile(r"^[A-Za-z0-9_-]+$")


def cmd_toml_upsert_instance_keys(args: list[str]) -> int:
    """toml-upsert-instance-keys <instances.toml> <series> <profile> PAIR [PAIR ...]

    INSERT-OR-REPLACE every key on the ONE [[instance]] block matching
    (series, profile), in place. A PAIR is either
      KEY=VALUE     -> KEY = "VALUE"              (a TOML string)
      KEY[]=A,B,C   -> KEY = ["A", "B", "C"]      (a TOML array of strings;
                       `KEY[]=` records the EMPTY array - a declared "none")
      KEY[]+=item   -> the same array built one item per argument, so an item
                       may hold a comma (`werkzeug>=2.0,<2.1`); `KEY[]+=` alone
                       records the empty array
    An existing assignment of KEY is replaced whole, a multi-line array
    included; when KEY is ABSENT it is inserted after the block's last
    assignment, so a catalog written before a key existed GAINS it. Every other
    line - unknown keys, comments, other blocks - is kept byte for byte.
    An empty <profile> selects the unprofiled block. Refuses (exit 1, file
    untouched) when the series has only profiled blocks and no profile was
    given, and when no block matches. A replaced assignment keeps its own
    indentation and its inline comment. The new catalog is published atomically
    (sibling temp file + os.replace), never truncated in place: a crash in an
    in-place write loses every declared instance on the host. The file keeps
    its permission bits, and a symlinked catalog stays a symlink (its target is
    what is replaced) - see _atomic_replace.
    """
    if not args or args[0] in ("-h", "--help"):
        print(cmd_toml_upsert_instance_keys.__doc__)
        return 0
    if len(args) < 3:
        print("Usage: config_merge.py toml-upsert-instance-keys "
              "<instances.toml> <series> <profile> KEY=VALUE|KEY[]=A,B ...", file=sys.stderr)
        return 1
    path, series, profile = args[0], args[1], args[2]

    pairs = []
    appended = {}   # KEY[]+=item: one array built from repeated items (an item may hold commas)
    order = []
    for raw in args[3:]:
        if "=" not in raw:
            print("x internal: expected KEY=VALUE, KEY[]=A,B or KEY[]+=item, got %r" % raw, file=sys.stderr)
            return 2
        key, _, value = raw.partition("=")
        if key.endswith("[]+"):
            key = key[:-3]
            if not _TOML_BARE_KEY.match(key):
                print("x internal: %r is not a bare TOML key" % key, file=sys.stderr)
                return 2
            if key not in appended:
                appended[key] = []
                order.append(key)
            if value.strip():
                appended[key].append(value.strip())
            continue
        if key.endswith("[]"):
            key = key[:-2]
            items = [v.strip() for v in value.split(",") if v.strip()]
            rendered = "[%s]" % ", ".join(_toml_basic_string(v) for v in items)
            shown = "[%s]" % ",".join(items)
        else:
            rendered = _toml_basic_string(value)
            shown = value
        if not _TOML_BARE_KEY.match(key):
            print("x internal: %r is not a bare TOML key" % key, file=sys.stderr)
            return 2
        pairs.append((key, rendered, shown))
    for key in order:
        items = appended[key]
        pairs.append((key, "[%s]" % ", ".join(_toml_basic_string(v) for v in items), "[%s]" % ", ".join(items)))
    if not pairs:
        return 0

    try:
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().splitlines(keepends=True)
    except OSError as exc:
        print("x cannot read %s: %s" % (path, exc), file=sys.stderr)
        return 1
    if lines and not lines[-1].endswith("\n"):
        lines[-1] += "\n"

    blocks = _scan_instance_blocks(lines)
    same_series = [b for b in blocks if b["series"] == series]
    if profile == "":
        matches = [b for b in same_series if not b["profile"]]
        if same_series and not matches:
            print(
                "x series %r has only profile-specific [[instance]] blocks but no --profile "
                "was given. Pass --profile <name> to select the correct block. Nothing was "
                "recorded." % series,
                file=sys.stderr,
            )
            return 1
    else:
        matches = [b for b in same_series if b["profile"] == profile]
    label = "%s:%s" % (series, profile) if profile else series
    if not matches:
        print(
            "x no [[instance]] block matches %s in %s - declare it first (step 40). "
            "Nothing was recorded." % (label, path),
            file=sys.stderr,
        )
        return 1

    block = matches[0]
    probe = lines[block["last_kv"]] if block["keys"] else ""
    indent = probe[: len(probe) - len(probe.lstrip())]

    out = list(lines)
    replacements, inserted = [], []
    for key, rendered, _shown in pairs:
        line = "%s%s = %s\n" % (indent, key, rendered)
        if key in block["keys"]:
            first, last = block["keys"][key]
            own = lines[first]
            own_indent = own[: len(own) - len(own.lstrip())]
            line = "%s%s = %s%s\n" % (own_indent, key, rendered,
                                     _kept_comment(lines, first, last))
            replacements.append((first, last, line))
        else:
            inserted.append(line)
    # Insert after the block's last assignment FIRST: every replaced span lies at
    # or before that line, so the insertion shifts none of them.
    at = block["last_kv"] + 1
    out[at:at] = inserted
    for first, last, line in sorted(replacements, reverse=True):
        out[first:last + 1] = [line]

    try:
        _atomic_replace(path, "".join(out))
    except OSError as exc:
        print("x cannot write %s: %s. Nothing was recorded." % (path, exc), file=sys.stderr)
        return 1
    print("  recorded %s for %s" % (", ".join("%s=%s" % (k, s) for k, _r, s in pairs), label))
    return 0


# ---------------------------------------------------------------------------
# Subcommand: json-ensure-allow
# ---------------------------------------------------------------------------

def cmd_json_ensure_allow(args: list[str]) -> int:
    """json-ensure-allow <settings.json> <prefix> [<prefix> ...]

    Idempotently append every <prefix> into permissions.allow[] in settings.json,
    in one write.
    Mirrors the logic from odoo-semantic-mcp/commands/connect.md step 5:
      - setdefault permissions / allow
      - backup before any write
      - refuse to overwrite invalid JSON (exit 2)
      - idempotent: a prefix already present is reported and left; nothing
        missing means no write and no backup
    """
    if not args or args[0] in ("-h", "--help"):
        print(cmd_json_ensure_allow.__doc__)
        return 0
    if len(args) < 2:
        print(
            "Usage: config_merge.py json-ensure-allow <settings.json> <prefix> [<prefix> ...]",
            file=sys.stderr,
        )
        return 1

    settings_path = args[0]
    prefixes = args[1:]

    # Load existing settings (exits 2 on invalid JSON)
    data = _load_json_target(settings_path)
    if not isinstance(data, dict):
        print(f"x {settings_path} is not a JSON object.", file=sys.stderr)
        return 2

    perms = data.setdefault("permissions", {})
    allow = perms.setdefault("allow", []) if isinstance(perms, dict) else None
    if not isinstance(allow, list):
        print(f"x permissions.allow is not an array in {settings_path}.", file=sys.stderr)
        return 2

    added = []
    for prefix in prefixes:
        if prefix in allow:
            print(f"ok {prefix} already in allow-list - no change.")
        else:
            allow.append(prefix)
            added.append(prefix)
    if not added:
        return 0

    # Backup before modifying
    if os.path.exists(settings_path):
        bak = _backup(settings_path)
        print(f"backup -> {bak}")

    _write_json(settings_path, data)
    for prefix in added:
        print(f"ok Added {prefix} to permissions.allow in {settings_path}.")
    return 0


def cmd_json_has_allow(args: list[str]) -> int:
    """json-has-allow <settings.json> <rule> [<rule> ...]

    Read-only (never writes). Exit 0 when every <rule> is exactly in permissions.allow[];
    exit 1 when one is missing, or the file is missing or unreadable."""
    if not args or args[0] in ("-h", "--help"):
        print(cmd_json_has_allow.__doc__)
        return 0
    if len(args) < 2:
        print("Usage: config_merge.py json-has-allow <settings.json> <rule> [<rule> ...]",
              file=sys.stderr)
        return 1
    try:
        with open(args[0], encoding="utf-8") as fh:
            data = json.load(fh)
        allow = (data.get("permissions") or {}).get("allow") or []
    except Exception:
        return 1
    return 0 if all(rule in allow for rule in args[1:]) else 1


# ---------------------------------------------------------------------------
# Subcommands: json-prune-tagged / json-ensure-first (dotted array paths)
# ---------------------------------------------------------------------------

def _array_parent(data: dict, dotted: str, create: bool):
    """Return (container_dict, last_key) for a dotted path, or (None, None) when the path
    is absent and create is False. Exits 2-style by returning (None, None) on a type clash."""
    keys = [k for k in dotted.split(".") if k]
    if not keys:
        return None, None
    node = data
    for key in keys[:-1]:
        nxt = node.get(key)
        if nxt is None and create:
            nxt = node[key] = {}
        if not isinstance(nxt, dict):
            return None, None
        node = nxt
    return node, keys[-1]


def prune_tagged_array(data: dict, dotted: str, tagged, added: list) -> tuple[str, int]:
    """Prune and add in memory, the core of json-prune-tagged.

    Remove from the array at `dotted` every entry `tagged(entry)` is true for (never the literal
    "$defaults" and never a non-string entry), then append each entry of `added` the array does not
    hold, "$defaults" among them first (the path is created when `added` is not empty). Returns
    (outcome, removed): outcome "changed", "unchanged", or "not-an-array" (the path holds something
    else and `added` is not empty)."""
    parent, key = _array_parent(data, dotted, create=bool(added))
    arr = parent.get(key) if parent is not None else None
    if added and arr is None and parent is not None:
        arr = []
    if not isinstance(arr, list):
        return ("not-an-array", 0) if added else ("unchanged", 0)

    def _doomed(entry) -> bool:
        return isinstance(entry, str) and entry != "$defaults" and bool(tagged(entry))

    kept = [e for e in arr if not _doomed(e)]
    removed = len(arr) - len(kept)
    for entry in added:
        if entry not in kept:
            kept.append(entry)
    if "$defaults" in added:
        kept = ["$defaults"] + [e for e in kept if e != "$defaults"]
    if kept == parent.get(key):
        return "unchanged", 0
    parent[key] = kept
    return "changed", removed


def cmd_json_prune_tagged(args: list[str]) -> int:
    """json-prune-tagged <settings.json> <dotted.array.path> <prefix> [--regex] [--add]

    Remove every string entry of the array that starts with <prefix> (or matches it as a
    regular expression from the start of the entry with --regex). The literal "$defaults"
    and non-string entries are never removed. With --add, the entries of the JSON array on
    stdin are added in the same write ("$defaults" among them goes first; the path is
    created). No-op (no backup) when the array would not change; refuses invalid JSON
    (exit 2)."""
    if not args or args[0] in ("-h", "--help"):
        print(cmd_json_prune_tagged.__doc__)
        return 0
    use_regex = "--regex" in args
    use_add = "--add" in args
    rest = [a for a in args if a not in ("--regex", "--add")]
    if len(rest) != 3 or not rest[2]:
        print("Usage: config_merge.py json-prune-tagged <settings.json> <dotted.array.path> <prefix> "
              "[--regex] [--add]", file=sys.stderr)
        return 1
    settings_path, dotted, prefix = rest
    if use_regex:
        try:
            tagged = re.compile(prefix).match
        except re.error as exc:
            print(f"x invalid regex: {exc}", file=sys.stderr)
            return 1
    else:
        def tagged(entry):
            return entry.startswith(prefix)

    added = []
    if use_add:
        try:
            added = json.loads(sys.stdin.read())
        except json.JSONDecodeError as exc:
            print(f"x stdin is not valid JSON: {exc}", file=sys.stderr)
            return 1
        if not isinstance(added, list):
            print("x --add expects a JSON array on stdin.", file=sys.stderr)
            return 1

    data = _load_json_target(settings_path)
    if not isinstance(data, dict):
        print(f"x {settings_path} is not a JSON object.", file=sys.stderr)
        return 2
    outcome, removed = prune_tagged_array(data, dotted, tagged, added)
    if outcome == "not-an-array":
        print(f"x {dotted} is not an array in {settings_path}.", file=sys.stderr)
        return 2
    if outcome == "unchanged":
        print("ok nothing to prune or add - no change.")
        return 0
    if os.path.exists(settings_path):
        print(f"backup -> {_backup(settings_path)}")
    _write_json(settings_path, data)
    print(f"ok pruned {removed} entr{'y' if removed == 1 else 'ies'} from {dotted} in {settings_path}.")
    return 0


def cmd_json_ensure_first(args: list[str]) -> int:
    """json-ensure-first <settings.json> <dotted.array.path> <value>

    Make <value> the first element of the array at the dotted path (created when absent;
    an existing occurrence moves to the front). Backup before write; exit 2 on invalid JSON;
    idempotent."""
    if not args or args[0] in ("-h", "--help"):
        print(cmd_json_ensure_first.__doc__)
        return 0
    if len(args) != 3:
        print("Usage: config_merge.py json-ensure-first <settings.json> <dotted.array.path> <value>",
              file=sys.stderr)
        return 1
    settings_path, dotted, value = args
    data = _load_json_target(settings_path)
    if not isinstance(data, dict):
        print(f"x {settings_path} is not a JSON object.", file=sys.stderr)
        return 2
    parent, key = _array_parent(data, dotted, create=True)
    if parent is None:
        print(f"x {dotted} collides with a non-object value in {settings_path}.", file=sys.stderr)
        return 2
    arr = parent.get(key)
    if arr is None:
        arr = []
    if not isinstance(arr, list):
        print(f"x {dotted} is not an array in {settings_path}.", file=sys.stderr)
        return 2
    new = [value] + [e for e in arr if e != value]
    if new == parent.get(key):
        print(f"ok {value} already first in {dotted} - no change.")
        return 0
    if os.path.exists(settings_path):
        print(f"backup -> {_backup(settings_path)}")
    parent[key] = new
    _write_json(settings_path, data)
    print(f"ok {value} is first in {dotted} in {settings_path}.")
    return 0


# ---------------------------------------------------------------------------
# Subcommand: json-rule-covered
# ---------------------------------------------------------------------------

def _parse_rule(rule: str) -> tuple[str, str | None]:
    """Split "Tool(specifier)" into ("Tool", "specifier"), or a bare "Tool"
    rule into ("Tool", None)."""
    if "(" in rule and rule.endswith(")"):
        idx = rule.index("(")
        return rule[:idx], rule[idx + 1 : -1]
    return rule, None


def _rule_is_covered(allow: list[str], rule: str) -> tuple[bool, str]:
    """Core matcher for json-rule-covered. Returns (covered, reason). See the
    module docstring's json-rule-covered entry for the exact enumerated forms
    and the conservative bias driving this function: when in doubt, False."""
    allow = [entry for entry in allow if isinstance(entry, str)]
    if rule in allow:
        return True, "exact duplicate already in allow[]"

    tool, spec = _parse_rule(rule)

    # Form 2: a bare tool-name rule for the SAME tool matches every use of it.
    if tool in allow:
        return True, f"bare {tool!r} rule matches every use of this tool"

    # Form 3: "<Tool>(*)" - documented equivalent of the bare tool-name form
    # (explicitly stated for Bash; the underlying glob semantics of a lone,
    # unanchored "*" specifier are tool-agnostic).
    blanket = f"{tool}(*)"
    if blanket in allow:
        return True, f"{blanket!r} is equivalent to a bare {tool!r} rule"

    if spec is not None:
        # Form 4: filesystem-root-anchored ("//...") directory glob whose
        # anchor is an existing rule's anchor or a descendant of it. Only
        # meaningful when OUR OWN rule is also of this exact shape (our 4
        # rules' Read/Edit entries are; the Bash entries are not, so this
        # never fires for them).
        if spec.startswith("//") and spec.endswith("/**"):
            target_anchor = spec[2:-3]
            existing_prefix = f"{tool}(//"
            for entry in allow:
                if not (entry.startswith(existing_prefix) and entry.endswith("/**)")):
                    continue
                existing_spec = entry[len(tool) + 1 : -1]
                existing_anchor = existing_spec[2:-3]
                if target_anchor == existing_anchor or target_anchor.startswith(existing_anchor + "/"):
                    return True, f"{entry!r} already covers this path (ancestor directory)"

        # Form 5: Bash literal-prefix wildcard ("<P> *" / "<P>:*"), P
        # wildcard-free, where our command text starts with "<P> ".
        if tool == "Bash":
            for entry in allow:
                if not entry.startswith("Bash("):
                    continue
                inner = entry[len("Bash(") : -1]
                if inner.endswith(" *"):
                    p = inner[:-2]
                elif inner.endswith(":*"):
                    p = inner[:-2]
                else:
                    continue
                if "*" not in p and spec.startswith(p + " "):
                    return True, f"{entry!r} already covers this command (prefix wildcard)"

    return False, "not covered by any recognized form - adding"


def cmd_json_rule_covered(args: list[str]) -> int:
    """json-rule-covered <settings.json> <rule>

    Read-only (never writes). Exit 0 and print the reason if <rule> is
    already GRANTED by an existing permissions.allow[] entry (see the module
    docstring for the exact, deliberately small enumerated set of recognized
    forms); exit 1 otherwise. A missing or unreadable settings file, or any
    form not in the enumerated set, is treated as NOT covered (the caller
    should add the rule) - this function never widens the enumerated set to
    "look more broadly"; see the module docstring for why that asymmetry is
    intentional.
    """
    if not args or args[0] in ("-h", "--help"):
        print(cmd_json_rule_covered.__doc__)
        return 0
    if len(args) != 2:
        print(
            "Usage: config_merge.py json-rule-covered <settings.json> <rule>",
            file=sys.stderr,
        )
        return 1

    settings_path, rule = args

    try:
        with open(settings_path, encoding="utf-8") as fh:
            data = json.load(fh)
    except Exception:
        print("not covered - settings file missing or unreadable")
        return 1

    allow = (data.get("permissions") or {}).get("allow") or []
    covered, reason = _rule_is_covered(allow, rule)
    print(reason)
    return 0 if covered else 1



# ---------------------------------------------------------------------------
# Subcommands: mcp-server-matches / mcp-server-set
# ---------------------------------------------------------------------------

def _read_spec_stdin() -> dict | None:
    try:
        spec = json.loads(sys.stdin.read())
    except json.JSONDecodeError as exc:
        print(f"x stdin is not valid JSON: {exc}", file=sys.stderr)
        return None
    if not isinstance(spec, dict) or not isinstance(spec.get("command"), str) \
            or not isinstance(spec.get("args"), list):
        print('x the spec must be an object with "command" (string) and "args" (list)',
              file=sys.stderr)
        return None
    return spec


def _launch_equal(entry, spec: dict) -> bool:
    """Same command, same args (order included) and same env; a missing env equals {}."""
    if not isinstance(entry, dict):
        return False
    return (entry.get("command") == spec["command"]
            and list(entry.get("args") or []) == list(spec["args"])
            and dict(entry.get("env") or {}) == dict(spec.get("env") or {}))


def _toml_server_header(name: str) -> str:
    return f"[mcp_servers.{name}]"


def _toml_render_server(name: str, spec: dict) -> str:
    lines = [_toml_server_header(name),
             f"command = {_toml_basic_string(spec['command'])}",
             "args = [" + ", ".join(_toml_basic_string(str(a)) for a in spec["args"]) + "]"]
    env = spec.get("env") or {}
    if env:
        pairs = ", ".join(f"{_toml_basic_string(k)} = {_toml_basic_string(str(v))}"
                          for k, v in sorted(env.items()))
        lines.append("env = { " + pairs + " }")
    return "\n".join(lines) + "\n"


def _toml_server_spans(src_lines: list, name: str) -> list:
    """(start, end) line spans of [mcp_servers.<name>] and its sub-tables."""
    own = _toml_server_header(name)[:-1]  # "[mcp_servers.<name>"
    spans, start = [], None
    for i, line in enumerate(src_lines):
        head = line.strip()
        if head.startswith("["):
            if start is not None:
                spans.append((start, i))
                start = None
            compact = head.replace(" ", "")
            if compact == own + "]" or compact.startswith(own + "."):
                start = i
    if start is not None:
        spans.append((start, len(src_lines)))
    return spans


def _toml_server_entry(path: str, name: str):
    """The registered [mcp_servers.<name>] entry as a dict, or None (needs tomllib, 3.11+).
    Without tomllib, cmd_mcp_server_matches compares the table's text against what
    _toml_render_server writes instead."""
    import tomllib  # py3.11+
    with open(path, "rb") as fh:
        data = tomllib.load(fh)
    return (data.get("mcp_servers") or {}).get(name)


def cmd_mcp_server_matches(args: list[str]) -> int:
    """mcp-server-matches <json|toml> <target> <name>  (desired spec JSON on stdin)"""
    if len(args) != 3 or args[0] not in ("json", "toml"):
        print("Usage: config_merge.py mcp-server-matches <json|toml> <target> <name>",
              file=sys.stderr)
        return 2
    fmt, target, name = args
    spec = _read_spec_stdin()
    if spec is None:
        return 2
    if not os.path.isfile(target):
        return 1
    if fmt == "json":
        try:
            with open(target, encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, json.JSONDecodeError):
            return 2
        entry = ((data.get("mcpServers") or {}) if isinstance(data, dict) else {}).get(name)
        return 0 if _launch_equal(entry, spec) else 1
    try:
        import tomllib  # noqa: F401  py3.11+
        have_tomllib = True
    except ImportError:
        have_tomllib = False
    if have_tomllib:
        try:
            entry = _toml_server_entry(target, name)
        except Exception:
            return 2
        return 0 if _launch_equal(entry, spec) else 1
    with open(target, encoding="utf-8") as fh:
        src_lines = fh.read().splitlines()
    spans = _toml_server_spans(src_lines, name)
    if len(spans) != 1:
        return 1
    start, end = spans[0]
    have = [ln.strip() for ln in src_lines[start:end]
            if ln.strip() and not ln.strip().startswith("#")]
    want = [ln.strip() for ln in _toml_render_server(name, spec).splitlines()]
    return 0 if have == want else 1


def cmd_mcp_server_set(args: list[str]) -> int:
    """mcp-server-set <json|toml> <target> <name>  (spec JSON on stdin)"""
    if len(args) != 3 or args[0] not in ("json", "toml"):
        print("Usage: config_merge.py mcp-server-set <json|toml> <target> <name>",
              file=sys.stderr)
        return 1
    fmt, target, name = args
    spec = _read_spec_stdin()
    if spec is None:
        return 1
    if fmt == "json":
        existing = _load_json_target(target)  # exits 2 on invalid JSON
        if not isinstance(existing, dict):
            print(f"x {target} is not a JSON object. Refusing to overwrite.", file=sys.stderr)
            return 2
        servers = existing.get("mcpServers")
        if servers is not None and not isinstance(servers, dict):
            print(f"x {target}: mcpServers is not an object. Refusing to overwrite.",
                  file=sys.stderr)
            return 2
        if (servers or {}).get(name) == spec:
            print("unchanged")
            return 0
        updated = dict(existing)
        updated["mcpServers"] = dict(servers or {})
        updated["mcpServers"][name] = spec
        if os.path.exists(target):
            print(f"backup -> {_backup(target)}")
        _write_json(target, updated)
        print(f"ok -> {target}")
        return 0
    text = ""
    if os.path.exists(target):
        with open(target, encoding="utf-8") as fh:
            text = fh.read()
    src_lines = text.splitlines()
    rendered = _toml_render_server(name, spec)
    keep = list(src_lines)
    for start, end in reversed(_toml_server_spans(src_lines, name)):
        del keep[start:end]
    while keep and not keep[-1].strip():
        keep.pop()
    new_text = ("\n".join(keep) + "\n\n" if keep else "") + rendered
    if new_text == text:
        print("unchanged")
        return 0
    if os.path.exists(target):
        print(f"backup -> {_backup(target)}")
    else:
        os.makedirs(os.path.dirname(os.path.abspath(target)), exist_ok=True)
    _atomic_replace(target, new_text)
    print(f"ok -> {target}")
    return 0


# ---------------------------------------------------------------------------
# Entry point / dispatch
# ---------------------------------------------------------------------------

# Subcommands that read, modify and write back a target file, with the position
# of that target in their arguments: each one runs under locked_target().
LOCKED_TARGET_ARG = {
    "json-merge": 0,
    "json-ensure-allow": 0,
    "json-prune-tagged": 0,
    "json-ensure-first": 0,
    "mcp-server-set": 1,
    "toml-upsert-instance-keys": 0,
}

SUBCOMMANDS = {
    "json-merge": cmd_json_merge,
    "toml-ensure-table": cmd_toml_ensure_table,
    "toml-append-array-item": cmd_toml_append_array_item,
    "toml-upsert-instance-keys": cmd_toml_upsert_instance_keys,
    "json-ensure-allow": cmd_json_ensure_allow,
    "json-has-allow": cmd_json_has_allow,
    "json-prune-tagged": cmd_json_prune_tagged,
    "json-ensure-first": cmd_json_ensure_first,
    "json-rule-covered": cmd_json_rule_covered,
    "mcp-server-matches": cmd_mcp_server_matches,
    "mcp-server-set": cmd_mcp_server_set,
}


def main() -> int:
    argv = sys.argv[1:]
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        print("Subcommands:", ", ".join(SUBCOMMANDS))
        return 0

    sub = argv[0]
    if sub not in SUBCOMMANDS:
        print(f"Unknown subcommand: {sub!r}. Choose from: {', '.join(SUBCOMMANDS)}", file=sys.stderr)
        return 1

    args = argv[1:]
    pos = LOCKED_TARGET_ARG.get(sub)
    if pos is not None and len(args) > pos and not args[pos].startswith("-"):
        with locked_target(args[pos]):
            return SUBCOMMANDS[sub](args)
    return SUBCOMMANDS[sub](args)


if __name__ == "__main__":
    sys.exit(main())
