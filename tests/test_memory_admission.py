"""A launch waits for free memory, and the cap one call asks for.

Many sessions build, test, export and serve at once. A launch on a host short of memory WAITS
(scripts/lib/memory_admission.py) and then starts: it is never refused and never killed, and past
its bound it starts anyway and says so. instance_build / instance_serve / instance_i18n_export also
take `memory_cap_mb`, the cap of that one call (the launcher side of it:
test_memory_capped_launch.py).

No real memory pressure and no real Odoo: "available memory" is a meminfo file the test writes
(the path resource_limits.sh already reads MemTotal from), and vm_stat a stub for the macOS shape.
"""
from __future__ import annotations

import json
import os
import select
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from odoo_local_mcp_harness import McpClient  # noqa: E402

import test_odoo_local_mcp_i18n_export as i18n_tests  # noqa: E402
from test_odoo_local_mcp_i18n_export import i18n  # noqa: E402,F401  (fixture)
from test_odoo_local_mcp_instance import (RUN, SERIES, _build, _err, _lease, _ok,  # noqa: E402
                                          _stub, _wait, client, world)  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent
WAITER = ROOT / "plugins" / "odoo-ai-agents" / "scripts" / "lib" / "memory_admission.py"
MIB = 1024 * 1024
GIB = 1024 * MIB
RESERVE = GIB            # what the tests below ask a launch to leave free
SHORT = 100 * MIB
PLENTY = 8 * GIB

posix_only = pytest.mark.skipif(os.name == "nt", reason="POSIX file locks and shell")


def _memory(path: Path, available: int, total: int = 32 * GIB, swap_free: int = 4 * GIB) -> None:
    """Write what the host says about its memory, atomically (a waiter may be reading)."""
    tmp = path.with_suffix(".tmp")
    tmp.write_text("MemTotal: %d kB\nMemAvailable: %d kB\nSwapFree: %d kB\n"
                   % (total // 1024, available // 1024, swap_free // 1024), encoding="utf-8")
    os.replace(tmp, path)


@pytest.fixture
def host(tmp_path):
    """A fake host: host.memory(available) says what is free; host.env(...) is a waiter's env."""
    meminfo = tmp_path / "meminfo"

    class Host:
        path = meminfo

        def memory(self, available, **kw):
            _memory(meminfo, available, **kw)

        def env(self, **extra):
            env = dict(os.environ, ODOO_AI_HOME=str(tmp_path / "home"),
                       _RESOURCE_LIMIT_MEMINFO_PATH=str(meminfo), _MEMORY_ADMISSION_POLL_S="0.05",
                       ODOO_AI_MEMORY_RESERVE=str(RESERVE))
            env.pop("ODOO_AI_MEMORY_WAIT_MAX_S", None)
            env.update(extra)
            return env

    h = Host()
    h.memory(PLENTY)
    return h


@pytest.fixture
def holders():
    """holders() -> a live process standing for one launch; all stopped afterwards."""
    procs = []

    def start():
        procs.append(subprocess.Popen(["sleep", "300"]))
        return procs[-1]

    yield start
    for proc in procs:
        proc.kill()
        proc.wait()


def _start(env, holder, kind="job"):
    return subprocess.Popen([sys.executable, str(WAITER), "wait", "--kind", kind, "--holder-pid",
                             str(holder.pid)], env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True)


def _finish(proc, timeout=30):
    """(exit status, {KEY: value}, stderr) of a waiter."""
    out, err = proc.communicate(timeout=timeout)
    return proc.returncode, dict(ln.split("=", 1) for ln in out.splitlines()), err


WINDOW_S = 0.3   # several polls of a waiter: long enough for a wrong admission to show


def _announced_wait(proc, timeout=30):
    """True once the waiter has looked, found memory short and said so (the one line it writes on
    stderr); False when it ended without saying anything, i.e. it was admitted at once."""
    ready, _, _ = select.select([proc.stderr], [], [], timeout)
    assert ready, "the waiter neither started its wait nor ended"
    return bool(proc.stderr.readline())


def _waiting(proc):
    """The waiter has refused at least one look and, several polls later, still runs."""
    if not _announced_wait(proc):
        return False
    time.sleep(WINDOW_S)
    return proc.poll() is None


def _wait_until(condition, what, timeout=30):
    deadline = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < deadline, what
        time.sleep(0.05)


def _admitted_at_once(env, holder):
    rc, facts, err = _finish(_start(env, holder))
    return (rc, facts.get("MEMORY_WAITED_S"), facts.get("MEMORY_WAIT_BOUND_REACHED"), err) == (0, "0", "0", "")


# --------------------------------------------------------------------------- #
# the wait
# --------------------------------------------------------------------------- #
@posix_only
def test_a_launch_short_of_memory_has_not_started_and_starts_once_memory_is_back(host, holders):
    host.memory(SHORT)
    proc = _start(host.env(), holders())
    try:
        assert _waiting(proc), "nothing may be admitted while memory is short"
        host.memory(PLENTY)
        rc, facts, err = _finish(proc)
    finally:
        proc.kill()
    assert rc == 0 and facts["MEMORY_WAIT_BOUND_REACHED"] == "0" and int(facts["MEMORY_WAITED_S"]) >= 1, (
        rc, facts, err)


@posix_only
def test_past_its_bound_the_launch_starts_anyway_and_says_so(host, holders):
    host.memory(SHORT)
    rc, facts, _err_out = _finish(_start(host.env(ODOO_AI_MEMORY_WAIT_MAX_S="1"), holders()))
    assert rc == 0 and facts["MEMORY_WAIT_BOUND_REACHED"] == "1" and int(facts["MEMORY_WAITED_S"]) >= 1, facts


@posix_only
@pytest.mark.parametrize("reserve", ["0", "", "off"])
def test_the_operator_switches_the_wait_off(host, holders, reserve):
    host.memory(SHORT)
    assert _admitted_at_once(host.env(ODOO_AI_MEMORY_RESERVE=reserve), holders())


@posix_only
def test_a_full_swap_is_not_a_reason_to_wait(host, holders):
    host.memory(PLENTY, swap_free=0)
    assert _admitted_at_once(host.env(), holders())


@posix_only
@pytest.mark.parametrize("total_gib,waits_below_mib", [(32, 2560), (8, 1024)])
def test_by_default_a_launch_leaves_2_5_gib_or_an_eighth_of_a_small_host_free(
        host, holders, total_gib, waits_below_mib):
    env = host.env()
    del env["ODOO_AI_MEMORY_RESERVE"]
    host.memory((waits_below_mib + 50) * MIB, total=total_gib * GIB)
    assert _admitted_at_once(env, holders())
    host.memory((waits_below_mib - 50) * MIB, total=total_gib * GIB)
    proc = _start(dict(env, ODOO_AI_HOME=env["ODOO_AI_HOME"] + "-2"), holders())
    try:
        assert _waiting(proc)
    finally:
        proc.kill()
        proc.wait()


@posix_only
def test_a_cancelled_wait_starts_nothing(host, holders, tmp_path):
    host.memory(SHORT)
    cancel = tmp_path / "cancelled"
    proc = _start(host.env(ODOO_AI_MEMORY_WAIT_CANCEL_FILE=str(cancel)), holders())
    try:
        assert _waiting(proc)
        cancel.write_text("")
        rc, facts, _e = _finish(proc, timeout=10)
    finally:
        proc.kill()
    assert rc == 3 and facts == {}, (rc, facts)


@posix_only
def test_launches_released_together_do_not_take_the_same_free_memory(host, holders):
    """Room for two of five: the claim of each admitted launch counts against the next look."""
    host.memory(RESERVE + GIB + 100 * MIB)
    env = host.env()
    procs = [_start(env, holders()) for _ in range(5)]
    try:
        waiting = [p for p in procs if _announced_wait(p)]
        admitted = [p for p in procs if p not in waiting]
        assert len(admitted) == 2, "%d launches took room that holds two" % len(admitted)
        assert all(p.wait(timeout=30) == 0 for p in admitted)
        time.sleep(WINDOW_S)
        assert all(p.poll() is None for p in waiting), "the three others still wait"
    finally:
        for p in procs:
            p.kill()
            p.wait()


@posix_only
def test_a_claim_ends_with_its_launch_or_once_its_memory_shows(host, holders):
    host.memory(RESERVE + 100 * MIB)          # room for one claim, not two
    env = host.env()
    first = holders()
    assert _admitted_at_once(env, first)
    second = _start(env, holders())
    try:
        assert _waiting(second), "the first launch's claim holds"
        first.kill()
        first.wait()
        assert _finish(second, timeout=10)[0] == 0, "a launch that ended claims nothing"
    finally:
        second.kill()
    settled = host.env(_MEMORY_ADMISSION_SETTLE_S="0.5")
    settled["ODOO_AI_HOME"] += "-settled"
    assert _admitted_at_once(settled, holders())
    third = _start(settled, holders())
    rc, facts, _e = _finish(third, timeout=10)
    assert rc == 0 and facts["MEMORY_WAIT_BOUND_REACHED"] == "0", "a settled claim no longer counts"


def _mac(host, tmp_path, free_pages):
    """A macOS shape: no meminfo, `vm_stat` and `sysctl` answer."""
    bindir = tmp_path / "mac-bin"
    bindir.mkdir(exist_ok=True)
    _stub(bindir / "vm_stat",
          'echo "Mach Virtual Memory Statistics: (page size of 16384 bytes)"\n'
          'echo "Pages free:                        %d."\n'
          'echo "Pages active:                      900000."\n'
          'echo "Pages inactive:                    10."\n'
          'echo "Pages speculative:                 5."\n' % free_pages)
    _stub(bindir / "sysctl", "echo %d\n" % (32 * GIB))
    env = host.env(PATH=os.pathsep.join([str(bindir), os.environ["PATH"]]),
                   _RESOURCE_LIMIT_MEMINFO_PATH=str(tmp_path / "no-meminfo"),
                   ODOO_AI_MEMORY_WAIT_MAX_S="1")
    return env


@posix_only
def test_where_there_is_no_meminfo_vm_stat_says_what_is_available(host, holders, tmp_path):
    assert _admitted_at_once(_mac(host, tmp_path, 4 * GIB // 16384), holders())
    short = _mac(host, tmp_path, SHORT // 16384)
    short["ODOO_AI_HOME"] += "-2"
    rc, facts, _e = _finish(_start(short, holders()))
    assert rc == 0 and facts["MEMORY_WAIT_BOUND_REACHED"] == "1", facts


@posix_only
def test_a_host_that_says_nothing_about_its_memory_starts_at_once(host, holders, tmp_path):
    bindir = tmp_path / "mute-bin"
    bindir.mkdir()
    _stub(bindir / "vm_stat", "exit 1\n")
    env = host.env(PATH=os.pathsep.join([str(bindir), os.environ["PATH"]]),
                   _RESOURCE_LIMIT_MEMINFO_PATH=str(tmp_path / "no-meminfo"))
    assert _admitted_at_once(env, holders())


@posix_only
def test_a_state_root_the_waiter_cannot_write_never_stops_a_launch(host, holders, tmp_path):
    (tmp_path / "not-a-directory").write_text("")
    host.memory(SHORT)
    rc, facts, _e = _finish(_start(host.env(ODOO_AI_HOME=str(tmp_path / "not-a-directory")), holders()))
    assert rc == 0 and facts["MEMORY_WAITED_S"] == "0", facts


# --------------------------------------------------------------------------- #
# the tools: the launch has not happened while they wait, and they report it
# --------------------------------------------------------------------------- #
def _waiting_env(world, host, **extra):
    env = world["env"](**dict({"_RESOURCE_LIMIT_MEMINFO_PATH": str(host.path),
                               "_MEMORY_ADMISSION_POLL_S": "0.05",
                               "ODOO_AI_MEMORY_RESERVE": str(RESERVE)}, **extra))
    for name in ("ODOO_AI_LIMIT_MEMORY_HARD", "ODOO_AI_LIMIT_MEMORY_SOFT"):
        if name not in extra:
            env.pop(name, None)
    return env


def _launches(world, needle):
    if not world["calls"].exists():
        return []
    return [ln for ln in world["calls"].read_text().splitlines() if needle in ln]


@posix_only
def test_a_build_short_of_memory_runs_once_memory_is_back_and_job_wait_says_how_long(world, host):
    host.memory(SHORT)
    with McpClient(_waiting_env(world, host), world["work"]) as c:
        c.initialize()
        lease = _lease(c, world)
        job = _ok(_build(c, world, lease["token"]))
        output = Path(job["output_path"])
        # the waiter's line, in the job's output, states the memory it found available
        _wait_until(lambda: output.is_file() and "%d MiB" % (SHORT // MIB) in output.read_text(),
                    "the job never began to wait for memory")
        waiting = _wait(c, job["job_id"], 1)
        assert waiting["result"] == "timeout" and waiting["memory_waited_s"] is None, waiting
        assert not _launches(world, "--stop-after-init"), "Odoo has not started"
        host.memory(PLENTY)
        done = _wait(c, job["job_id"])
    assert done["result"] == "success", done
    assert done["memory_waited_s"] >= 1 and done["memory_wait_bound_reached"] is False, done
    assert len(_launches(world, "--stop-after-init")) == 1


@posix_only
def test_a_build_past_its_bound_runs_and_job_wait_says_so(world, host):
    host.memory(SHORT)
    with McpClient(_waiting_env(world, host, ODOO_AI_MEMORY_WAIT_MAX_S="1"), world["work"]) as c:
        c.initialize()
        lease = _lease(c, world)
        for op in ("init", "update"):
            done = _wait(c, _ok(_build(c, world, lease["token"], op=op))["job_id"])
            assert done["result"] == "success", done
            assert done["memory_wait_bound_reached"] is True and done["memory_waited_s"] >= 1, done


@posix_only
def test_a_test_run_and_an_export_wait_too(i18n, host):
    host.memory(SHORT)
    with McpClient(_waiting_env(i18n, host, ODOO_AI_MEMORY_WAIT_MAX_S="1"), i18n["work"]) as c:
        c.initialize()
        tested = _lease(c, i18n, ports=1)
        done = _wait(c, _ok(_build(c, i18n, tested["token"], op="test"))["job_id"])
        assert done["memory_wait_bound_reached"] is True, done
        lease = i18n_tests._ready_lease(c, i18n)
        done = _wait(c, _ok(i18n_tests._export(c, i18n, lease["token"]))["job_id"])
    assert done["result"] == "success" and done["memory_wait_bound_reached"] is True, done


def _listening_curl(world):
    """curl answers 200 only once a listening server was launched (the shared stub answers any
    second probe, and a launch that waited probes again before it launches)."""
    _stub(world["work"] / "stub-bin" / "curl",
          'if grep -- " -c " "%s" 2>/dev/null | grep -qv -- "--stop-after-init"; then echo 200; '
          'else echo 000; fi\n' % world["calls"])


def _listeners(world):
    return [ln for ln in _launches(world, " -c ") if "--stop-after-init" not in ln]


def _serve(c, world, **args):
    args.setdefault("cwd", str(world["work"]))
    return c.call("instance_serve", args, timeout=120)


@posix_only
def test_a_server_waits_before_it_launches_and_attaching_never_waits(world, host):
    _listening_curl(world)
    host.memory(SHORT)
    with McpClient(_waiting_env(world, host, ODOO_AI_MEMORY_WAIT_MAX_S="1"), world["work"]) as c:
        c.initialize()
        lease = _lease(c, world, ports=1)
        out = _ok(_serve(c, world, lease_token=lease["token"]))
        assert out["state"] == "launched", out
        assert out["memory_wait_bound_reached"] is True and out["memory_waited_s"] >= 1, out
        again = _ok(_serve(c, world, lease_token=lease["token"]))
    assert again["state"] == "attached", again
    assert again["memory_waited_s"] == 0 and again["memory_wait_bound_reached"] is False, again


@posix_only
def test_a_cancelled_serve_stops_waiting_and_launches_nothing(world, host):
    _listening_curl(world)
    host.memory(SHORT)
    with McpClient(_waiting_env(world, host), world["work"]) as c:
        c.initialize()
        lease = _lease(c, world, ports=1)
        req = c.request_async("tools/call", {"name": "instance_serve", "arguments": {
            "lease_token": lease["token"], "cwd": str(world["work"])}})
        ledger_dir = world["home"] / "runtime"
        # the waiter creates the ledger lock at its first look: from here on the call is waiting
        _wait_until((ledger_dir / "memory-admissions.json.lock").exists, "the call never began to wait")
        time.sleep(WINDOW_S)
        assert not _listeners(world), "short of memory: nothing launched yet"
        c.notify("notifications/cancelled", {"requestId": req})
        _wait_until(lambda: not _waiters(str(host.path)), "the cancelled call's wait has ended", 15)
        host.memory(PLENTY)
        time.sleep(1)
        assert not _listeners(world), "memory is back and still nothing is launched"
        # The signal goes when the cancelled call has unwound, which a loaded host delays.
        _wait_until(lambda: not list(ledger_dir.glob("cancelled-*")), "the cancel signal is removed", 15)
        assert _ok(c.call("lease_list", {})), "the server answers after the cancel"


def _waiters(meminfo):
    """PIDs of the memory waiters running on the test's fake host (by their environment)."""
    found = []
    for proc in Path("/proc").glob("[0-9]*"):
        try:
            if b"memory_admission.py" not in (proc / "cmdline").read_bytes():
                continue
            if meminfo.encode() not in (proc / "environ").read_bytes():
                continue
        except OSError:
            continue
        found.append(int(proc.name))
    return found


# --------------------------------------------------------------------------- #
# the cap one call asks for
# --------------------------------------------------------------------------- #
OPERATOR = 256 * MIB     # ODOO_AI_LIMIT_MEMORY_HARD of the tests below
ASKED_MB = 320           # above the operator's value: a call's own cap wins in both directions


def _scope_holds_a_cap():
    if not shutil.which("systemd-run"):
        return False
    probe = ("import re; cg = re.search(r'^0::(.*)$', open('/proc/self/cgroup').read(), re.M).group(1);"
             " print(open('/sys/fs/cgroup' + cg + '/memory.max').read().strip())")
    try:
        done = subprocess.run(["systemd-run", "--user", "--scope", "--quiet", "-p", "MemoryMax=%d" % OPERATOR,
                               sys.executable, "-c", probe], capture_output=True, text=True, timeout=30,
                              stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return False
    return done.stdout.strip() == str(OPERATOR)


_SCOPE_OK = _scope_holds_a_cap()


def _record_caps(world, log):
    """Make every odoo-bin run state the cap of the cgroup it runs in ("-" where there is none)."""
    body = world["behavior"].read_text(encoding="utf-8")
    world["behavior"].write_text(
        'cg="$(sed -n "s/^0:://p" /proc/self/cgroup 2>/dev/null)"\n'
        '{ cat "/sys/fs/cgroup$cg/memory.max" 2>/dev/null || echo -; } >> "%s"\n' % log + body,
        encoding="utf-8")


@posix_only
def test_a_builds_own_cap_reaches_the_launcher_and_odoo(world, tmp_path):
    caps = tmp_path / "caps.log"
    _record_caps(world, caps)
    with McpClient(world["env"](ODOO_AI_LIMIT_MEMORY_HARD=str(OPERATOR)), world["work"]) as c:
        c.initialize()
        lease = _lease(c, world)
        for asked in (ASKED_MB, None):
            job = _ok(_build(c, world, lease["token"], **({"memory_cap_mb": asked} if asked else {})))
            assert job["memory_cap_mb"] == asked
            done = _wait(c, job["job_id"])
            assert done["result"] == "success" and done["memory_waited_s"] == 0, done
    own, default = [ln.split() for ln in _launches(world, "--stop-after-init")]
    assert "--limit-memory-hard=%d" % (ASKED_MB * MIB) in own
    assert "--limit-memory-hard=%d" % OPERATOR in default, "the next call is back on the default"
    if _SCOPE_OK:
        assert caps.read_text().split() == [str(ASKED_MB * MIB), str(OPERATOR)]


@posix_only
@pytest.mark.parametrize("flag", ["--limit-memory-hard=999", "--limit_memory_hard=999"])
def test_the_cap_is_never_set_through_extra_args(client, world, flag):
    """An odoo-bin flag would move Odoo's limit and leave the launcher's where it was."""
    lease = _lease(client, world)
    err = _err(_build(client, world, lease["token"], extra_args=[flag]))
    assert err["code"] == "INVALID_ARGUMENTS" and err["diagnostics"]["flag"] == "--limit-memory-hard", err


@posix_only
def test_a_cap_too_small_to_start_odoo_is_refused(client, world):
    lease = _lease(client, world)
    err = _err(_build(client, world, lease["token"], memory_cap_mb=16))
    assert err["code"] == "INVALID_ARGUMENTS", err
    assert not world["calls"].exists()


@posix_only
def test_an_exports_own_cap_reaches_the_launcher_and_the_config_odoo_reads(i18n, tmp_path):
    caps = tmp_path / "caps.log"
    _record_caps(i18n, caps)
    with McpClient(i18n["env"](ODOO_AI_LIMIT_MEMORY_HARD=str(OPERATOR)), i18n["work"]) as c:
        c.initialize()
        lease = i18n_tests._ready_lease(c, i18n)
        job = _ok(i18n_tests._export(c, i18n, lease["token"], memory_cap_mb=ASKED_MB))
        assert job["memory_cap_mb"] == ASKED_MB
        done = _wait(c, job["job_id"])
    assert done["result"] == "success", done
    assert "limit_memory_hard = %d" % (ASKED_MB * MIB) in i18n["confs"].read_text()
    if _SCOPE_OK:
        assert set(caps.read_text().split()) == {str(ASKED_MB * MIB)}


def _served_conf(world):
    (conf,) = (world["home"] / "conf").glob("*.conf")
    return dict(ln.split(" = ", 1) for ln in conf.read_text().splitlines() if " = " in ln)


def _server_cap(pid):
    cgroup = next(ln[3:] for ln in Path("/proc/%d/cgroup" % pid).read_text().splitlines()
                  if ln.startswith("0::"))
    return Path("/sys/fs/cgroup" + cgroup, "memory.max").read_text().strip()


@posix_only
def test_a_server_without_its_own_cap_runs_under_the_default(world, host):
    with McpClient(_waiting_env(world, host, ODOO_AI_MEMORY_RESERVE="0"), world["work"]) as c:
        c.initialize()
        lease = _lease(c, world, ports=1)
        out = _ok(_serve(c, world, lease_token=lease["token"]))
        assert out["state"] == "launched" and out["memory_cap_mb"] is None
        conf = _served_conf(world)
        assert int(conf["limit_memory_hard"]) == 8 * GIB, "a 32 GiB host"
        assert int(conf["limit_memory_soft"]) == 6 * GIB
        if _SCOPE_OK:
            assert _server_cap(out["server_pid"]) == str(8 * GIB)


@posix_only
def test_a_servers_own_cap_holds_until_it_is_relaunched(world):
    env = world["env"]()
    env.pop("ODOO_AI_LIMIT_MEMORY_SOFT", None)
    with McpClient(env, world["work"]) as c:
        c.initialize()
        lease = _lease(c, world, ports=1)
        out = _ok(_serve(c, world, lease_token=lease["token"], memory_cap_mb=ASKED_MB))
        assert out["state"] == "launched" and out["memory_cap_mb"] == ASKED_MB
        conf = _served_conf(world)
        assert int(conf["limit_memory_hard"]) == ASKED_MB * MIB
        assert int(conf["limit_memory_soft"]) == ASKED_MB * MIB * 3 // 4
        if _SCOPE_OK:
            assert _server_cap(out["server_pid"]) == str(ASKED_MB * MIB)

        same = _ok(_serve(c, world, lease_token=lease["token"], memory_cap_mb=ASKED_MB))
        assert same["state"] == "attached" and same["server_pid"] is not None
        err = _err(_serve(c, world, lease_token=lease["token"], memory_cap_mb=ASKED_MB * 2))
        assert err["code"] == "MEMORY_CAP_NOT_APPLIED", err
        assert (err["diagnostics"]["running_mb"], err["diagnostics"]["requested_mb"]) == (
            ASKED_MB, ASKED_MB * 2)


@posix_only
def test_the_shared_declared_instance_takes_no_cap_of_one_call(client, world):
    err = _err(_serve(client, world, series=SERIES, run_id=RUN, memory_cap_mb=ASKED_MB))
    assert err["code"] == "INVALID_ARGUMENTS" and "memory_cap_mb" in err["message"], err
    shared = _lease(client, world, mode="shared")
    err = _err(_serve(client, world, lease_token=shared["token"], memory_cap_mb=ASKED_MB))
    assert err["code"] == "INVALID_ARGUMENTS" and "memory_cap_mb" in err["message"], err
    assert not world["calls"].exists(), "nothing may be launched"


@posix_only
def test_a_docker_instance_refuses_a_cap_it_cannot_apply(world):
    catalog = world["home"] / "instances.toml"
    catalog.write_text(catalog.read_text(encoding="utf-8").replace(
        'run_mode = "source"', 'run_mode = "docker"\ncompose_file = "/nonexistent/compose.yml"'),
        encoding="utf-8")
    with McpClient(world["env"](), world["work"]) as c:
        c.initialize()
        lease = _lease(c, world, ports=1)
        err = _err(_serve(c, world, lease_token=lease["token"], memory_cap_mb=ASKED_MB))
    assert err["code"] == "MEMORY_CAP_UNSUPPORTED", err
