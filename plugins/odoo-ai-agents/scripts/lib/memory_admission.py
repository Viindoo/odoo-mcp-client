#!/usr/bin/env python3
"""memory_admission.py - a launch waits for free memory before it starts Odoo.

Many sessions build, test, export and serve at once. Their total is regulated by waiting, never by
killing: a launch that finds the host short of memory WAITS and starts when memory is back. It never
refuses and never kills; past its bound it starts anyway and says so. What one runaway process may
take is the launcher's per-launch cap (resource_limits.sh), not this module's business.

Admission: available - claimed >= reserve. "available" is MemAvailable (/proc/meminfo) on Linux and
the free + inactive + speculative pages (vm_stat) on macOS, read at each look; swap is not read.
Where neither can be read the launch starts at once.

No two launches take the same free memory: the look and the record of an admission happen under one
file lock, and every admitted launch counts as CLAIM_BYTES already taken until it has had SETTLE_S
to show up in the figure, or its holder process has ended. A launch that does not come through here
(another program, an older plugin version) is only seen once it holds the memory.

CLI, used by 55-instance-ops.sh and 50-instance-spinup.sh:
    memory_admission.py wait --kind job|serve --holder-pid <pid>
  stdout: MEMORY_WAITED_S=<whole seconds, 0 = no wait>
          MEMORY_WAIT_BOUND_REACHED=0|1
  exit 0 = start the launch; 3 = the wait was cancelled, start nothing.

CONFIG env (all optional):
  ODOO_AI_MEMORY_RESERVE           bytes of available memory a launch leaves free. Default: the
                                   smaller of 2.5 GiB and an eighth of MemTotal. "0", "" or a
                                   non-number = never wait.
  ODOO_AI_MEMORY_WAIT_MAX_S        longest wait, in seconds. Default: 900 for a build, test or
                                   export, 240 for a server; a server never waits more than 300.
  ODOO_AI_MEMORY_WAIT_CANCEL_FILE  set by instance_serve: the wait ends when this file appears.
  TEST-ONLY: _RESOURCE_LIMIT_MEMINFO_PATH (the meminfo file resource_limits.sh also reads),
  _MEMORY_ADMISSION_POLL_S, _MEMORY_ADMISSION_SETTLE_S.

stdlib only; POSIX (fcntl).
"""

import argparse
import fcntl
import json
import math
import os
import re
import subprocess
import sys
import time

RESERVE_CEILING_BYTES = 2684354560   # 2.5 GiB
CLAIM_BYTES = 1024 ** 3              # what a launch just admitted is taken to be about to use
SETTLE_S = 60.0                      # after which its use shows in the available figure
POLL_S = 2.0
KIND_JOB = "job"
KIND_SERVE = "serve"
WAIT_MAX_S = {KIND_JOB: 900, KIND_SERVE: 240}
SERVE_WAIT_CEILING_S = 300           # instance_serve answers within one tool call

CANCEL_ENV = "ODOO_AI_MEMORY_WAIT_CANCEL_FILE"
EXIT_CANCELLED = 3
LEDGER_NAME = "memory-admissions.json"

_MIB = 1024 * 1024


def _number(name, default):
    try:
        return float(os.environ[name])
    except (KeyError, ValueError):
        return default


def _meminfo():
    """{field: bytes} of the meminfo file; {} where there is none."""
    path = os.environ.get("_RESOURCE_LIMIT_MEMINFO_PATH") or "/proc/meminfo"
    values = {}
    try:
        with open(path) as fh:
            for line in fh:
                field, _sep, rest = line.partition(":")
                words = rest.split()
                if words and words[0].isdigit():
                    values[field] = int(words[0]) * 1024
    except (IOError, OSError):
        return {}
    return values


def _output(argv):
    try:
        return subprocess.check_output(argv, stderr=subprocess.DEVNULL, universal_newlines=True,
                                       timeout=5)
    except (OSError, subprocess.SubprocessError):
        return ""


def available_bytes():
    """Memory a new process could take now, or None when this host does not say."""
    values = _meminfo()
    if "MemAvailable" in values:
        return values["MemAvailable"]
    report = _output(["vm_stat"])
    page = re.search(r"page size of (\d+) bytes", report)
    pages = dict(re.findall(r"^Pages (free|inactive|speculative):\s+(\d+)\.", report, re.M))
    if not page or "free" not in pages:
        return None
    return int(page.group(1)) * sum(int(count) for count in pages.values())


def total_bytes():
    values = _meminfo()
    if "MemTotal" in values:
        return values["MemTotal"]
    size = _output(["sysctl", "-n", "hw.memsize"]).strip()
    return int(size) if size.isdigit() else None


def reserve_bytes():
    """The available memory a launch leaves free; 0 = the wait is switched off."""
    raw = os.environ.get("ODOO_AI_MEMORY_RESERVE")
    if raw is not None:
        return int(raw) if raw.isdigit() else 0
    total = total_bytes()
    return RESERVE_CEILING_BYTES if total is None else min(RESERVE_CEILING_BYTES, total // 8)


def bound_s(kind):
    """The longest a launch of `kind` waits, in seconds."""
    raw = os.environ.get("ODOO_AI_MEMORY_WAIT_MAX_S", "")
    value = int(raw) if raw.isdigit() else WAIT_MAX_S[kind]
    return min(value, SERVE_WAIT_CEILING_S) if kind == KIND_SERVE else value


def _alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True
    return True


def _read_claims(path):
    try:
        with open(path) as fh:
            rows = json.load(fh)
        return [row for row in rows
                if isinstance(row.get("pid"), int) and isinstance(row.get("until"), (int, float))]
    except (IOError, OSError, ValueError, TypeError, AttributeError):
        return []


def _state_root():
    """The plugin's state root (paths._home). Imported on use: the odoo-local server loads this
    module for its constants and must not have its sys.path changed by that."""
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    import paths
    return paths._home()


def _try_admit(reserve, holder_pid, late):
    """One look, under the ledger lock: (admitted, available, claimed by others). `late` admits
    whatever the figures say. An admission is recorded before the lock is released."""
    directory = os.path.join(_state_root(), "runtime")
    os.makedirs(directory, exist_ok=True)
    ledger = os.path.join(directory, LEDGER_NAME)
    with open(ledger + ".lock", "a") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        try:
            now = time.time()
            claims = [row for row in _read_claims(ledger)
                      if row["until"] > now and row["pid"] != holder_pid and _alive(row["pid"])]
            claimed = CLAIM_BYTES * len(claims)
            available = available_bytes()
            admitted = late or available is None or available - claimed >= reserve
            if admitted:
                claims.append({"pid": holder_pid,
                               "until": now + _number("_MEMORY_ADMISSION_SETTLE_S", SETTLE_S)})
                with open(ledger + ".tmp", "w") as fh:
                    json.dump(claims, fh)
                os.replace(ledger + ".tmp", ledger)
            return admitted, available, claimed
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


def wait(kind, holder_pid, cancelled=lambda: False, say=lambda message: None):
    """Return once the launch of `holder_pid` may start: (waited whole seconds, bound reached,
    cancelled)."""
    reserve = reserve_bytes()
    if not reserve:
        return 0, False, False
    started = time.monotonic()
    bound = bound_s(kind)
    waited = False
    while True:
        elapsed = int(math.ceil(time.monotonic() - started)) if waited else 0
        if cancelled():
            return elapsed, False, True
        late = time.monotonic() - started >= bound
        admitted, available, claimed = _try_admit(reserve, holder_pid, late)
        if admitted:
            short = available is not None and available - claimed < reserve
            return elapsed, late and short, False
        if not waited:
            say("odoo-ai: waiting for memory: %d MiB available, %d MiB claimed by launches just "
                "started, keeping %d MiB free (at most %d s)" % (
                    available // _MIB, claimed // _MIB, reserve // _MIB, bound))
            waited = True
        time.sleep(max(0.0, min(_number("_MEMORY_ADMISSION_POLL_S", POLL_S),
                                bound - (time.monotonic() - started))))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="memory_admission.py")
    parser.add_argument("verb", choices=["wait"])
    parser.add_argument("--kind", choices=sorted(WAIT_MAX_S), required=True)
    parser.add_argument("--holder-pid", type=int, required=True)
    args = parser.parse_args(argv)
    cancel_file = os.environ.get(CANCEL_ENV)

    def say(message):
        sys.stderr.write(message + "\n")
        sys.stderr.flush()

    try:
        waited, bound_reached, cancelled = wait(
            args.kind, args.holder_pid,
            cancelled=lambda: bool(cancel_file) and os.path.exists(cancel_file), say=say)
    except Exception as exc:  # a broken ledger or state root never stops a launch
        say("odoo-ai: the memory wait failed (%s: %s); starting without it" % (type(exc).__name__, exc))
        waited, bound_reached, cancelled = 0, False, False
    if cancelled:
        return EXIT_CANCELLED
    print("MEMORY_WAITED_S=%d" % waited)
    print("MEMORY_WAIT_BOUND_REACHED=%d" % bound_reached)
    return 0


if __name__ == "__main__":
    sys.exit(main())
