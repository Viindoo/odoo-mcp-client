"""The plugin's own Python: one environment under the state root that every hook, setup step,
script and MCP server runs on, and the host's python3 wherever that environment is not usable.

An interpreter here is a wrapper that writes its name to a log and execs the session's Python, so
a test reads WHICH interpreter ran. `uv` is a stub that builds from the session's Python: nothing
is downloaded.

Run: python -m pytest tests/test_shared_python.py -v
"""
from __future__ import annotations

import fcntl
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from conftest import farm_path
from odoo_local_mcp_harness import McpClient, structured

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "odoo-ai-agents"
RUN_PYTHON = PLUGIN / "scripts" / "run-python.sh"
LIB = PLUGIN / "scripts" / "lib" / "shared_python.sh"
STEP = PLUGIN / "scripts" / "setup-steps" / "02-python.sh"
HOOK = PLUGIN / "hooks" / "ensure-python.sh"
MCP_JSON = json.loads((PLUGIN / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]

PYTHON_NAMES = tuple(["python", "python3"] + ["python3.%d" % m for m in range(6, 30)])
# A Python that says it is 3.7: `-c`/`-I` probes and scripts alike see that version.
_AS_3_7 = '''\
import runpy, sys
sys.version_info = (3, 7, 9, "final", 0)
args = [a for a in sys.argv[1:] if a not in ("-I", "-E")]
if args[0] == "-c":
    sys.argv = args[:1] + args[2:]
    exec(args[1], {"__name__": "__main__"})
elif args[0] == "-":
    sys.argv = args
    exec(sys.stdin.read(), {"__name__": "__main__"})
else:
    sys.argv = args
    runpy.run_path(args[0], run_name="__main__")
'''


def _executable(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    path.chmod(0o755)
    return path


class Host:
    """A machine: a PATH with no Python and no uv but the stubs a test puts in `bin`, a state root,
    and a log of the interpreters that ran."""

    def __init__(self, tmp_path: Path, farm: Path):
        self.tmp = tmp_path
        self.bin = tmp_path / "bin"
        self.bin.mkdir()
        self.root = tmp_path / "state root"          # a path with a space is an ordinary path
        self.shared = self.root / "python"
        self.log = tmp_path / "ran.log"
        self.uv_log = tmp_path / "uv.log"
        self.marker = self.root / "state" / "python-hint"
        home = tmp_path / "home"
        home.mkdir()
        keep = {k: v for k, v in os.environ.items()
                if not k.startswith(("ODOO_AI_", "CLAUDE", "UV_", "PYTHON", "VIRTUAL_ENV"))}
        self.env = dict(keep, PATH=farm_path(farm, self.bin), HOME=str(home), ODOO_AI_HOME=str(self.root),
                        ODOO_AI_SESSION_ANCHOR="none")

    def interpreter(self, path: Path, name: str, code: "str | None" = None) -> Path:
        run = "exec %s" % shlex.quote(sys.executable)
        if code is not None:
            run += " -c %s" % shlex.quote(code)
        return _executable(path, '#!/bin/sh\necho %s >> %s\n%s "$@"\n' % (name, shlex.quote(str(self.log)), run))

    def with_host_python(self, code=None):
        self.interpreter(self.bin / "python3", "host", code)
        return self

    def with_shared(self):
        self.interpreter(self.shared / "bin" / "python3", "shared")
        (self.shared / "ready").touch()
        return self

    def with_uv(self, body: "str | None" = None):
        """`uv venv ... <dir>`: builds <dir> from the session's Python; logs its download setting."""
        body = body or 'exec %s -m venv --without-pip "$dir"' % shlex.quote(sys.executable)
        _executable(self.bin / "uv", '#!/bin/sh\necho "$UV_PYTHON_DOWNLOADS|$*" >> %s\nfor dir; do :; done\n%s\n'
                    % (shlex.quote(str(self.uv_log)), body))
        return self

    def run(self, *cmd, **kwargs):
        env = dict(self.env, **kwargs.pop("env", {}))
        return subprocess.run([str(c) for c in cmd], env=env, capture_output=True, text=True, timeout=60,
                              cwd=str(self.tmp), **kwargs)

    def ran(self) -> list:
        """The interpreters started since the last call, in order, repeats folded."""
        names = self.log.read_text().split() if self.log.exists() else []
        self.log.write_text("")
        return [n for i, n in enumerate(names) if i == 0 or names[i - 1] != n]

    def usable(self) -> bool:
        return self.run("sh", "-c", '. "$1"; use_shared_python', "sh", LIB).returncode == 0

    def left_behind(self) -> list:
        return sorted(p.name for p in self.root.glob(".python-build.*"))


@pytest.fixture()
def host(tmp_path, path_farm):
    return Host(tmp_path, path_farm(drop=PYTHON_NAMES + ("uv", "uvx")))


def _no_environment(host):
    pass


def _half_built(host):
    host.with_shared()
    (host.shared / "ready").unlink()


def _base_interpreter_removed(host):
    host.with_shared()
    python3 = host.shared / "bin" / "python3"
    python3.rename(host.tmp / "uninstalled")
    python3.symlink_to(host.tmp / "gone" / "python3.12")


def _no_longer_starts(host):
    host.with_shared()
    _executable(host.shared / "bin" / "python3", "#!/bin/sh\nexit 1\n")


UNUSABLE_AT_REST = [_no_environment, _half_built, _base_interpreter_removed]
UNUSABLE = UNUSABLE_AT_REST + [_no_longer_starts]


# --------------------------------------------------------------------------- #
# which interpreter runs
# --------------------------------------------------------------------------- #
PROBE = '''\
import json, os, sys
json.dump({"argv": sys.argv[1:], "env": dict(os.environ), "stdin": sys.stdin.read(), "pid": os.getpid()}, sys.stdout)
'''


@pytest.fixture()
def probe(host):
    path = host.tmp / "a program.py"
    path.write_text(PROBE, encoding="utf-8")
    return path


def test_a_program_runs_on_the_shared_environment_when_it_is_there(host, probe):
    host.with_host_python().with_shared()
    assert host.run("sh", RUN_PYTHON, probe).returncode == 0
    assert host.ran() == ["shared"]


@pytest.mark.parametrize("break_it", UNUSABLE)
def test_a_program_runs_on_the_host_python_when_the_environment_is_not_usable(host, probe, break_it):
    host.with_host_python()
    break_it(host)
    done = host.run("sh", RUN_PYTHON, probe)
    assert done.returncode == 0, done.stderr
    assert host.ran() == ["host"]


def test_a_program_on_a_host_with_no_python_at_all_ends_127_with_nothing_on_stdout(host, probe):
    done = host.run("sh", RUN_PYTHON, probe)
    assert (done.returncode, done.stdout) == (127, "")


@pytest.mark.parametrize("shared", [True, False])
def test_the_program_gets_the_arguments_environment_path_stdin_and_process_of_its_caller(host, probe, shared):
    host.with_host_python()
    if shared:
        host.with_shared()
    args = ["chrome-devtools", "two words", "", "$HOME", "*", "-x"]
    values = {name: "v@lue $%s 'q' \"d\"" % name for name in MCP_JSON["odoo-media"]["env"]}
    with subprocess.Popen(["sh", str(RUN_PYTHON), str(probe), *args], env=dict(host.env, **values), cwd=str(host.tmp),
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as proc:
        out, _ = proc.communicate("a request", timeout=60)
    got = json.loads(out)
    assert got["argv"] == args and got["stdin"] == "a request"
    assert {k: got["env"].get(k) for k in values} == values
    assert got["env"]["PATH"] == host.env["PATH"]
    assert got["pid"] == proc.pid, "the launcher must be replaced by the program, not wait for it"


@pytest.mark.parametrize("shell", ["sh", "bash"])
def test_sourcing_the_lib_puts_the_environment_first_on_path_once(host, shell):
    host.with_shared()
    done = host.run(shell, "-euc", '. "$1"; . "$1"; printf %s "$PATH"', shell, LIB)
    assert done.stdout == "%s/bin:%s" % (host.shared, host.env["PATH"])


@pytest.mark.parametrize("break_it", UNUSABLE_AT_REST)
def test_sourcing_the_lib_leaves_the_path_of_the_host_when_the_environment_is_not_usable(host, break_it):
    break_it(host)
    inherited = "%s/bin:%s" % (host.shared, host.env["PATH"])  # from a parent that ran while it was usable
    for path in (host.env["PATH"], inherited):
        done = host.run("sh", "-euc", '. "$1"; printf %s "$PATH"', "sh", LIB, env={"PATH": path})
        assert (done.returncode, done.stdout) == (0, host.env["PATH"])


def test_the_host_python_stays_reachable_beside_the_environment(host):
    host.with_host_python().with_shared()
    done = host.run("sh", "-euc", '. "$1"; host_python3; command -v python3; (use_host_path; command -v python3)',
                    "sh", LIB)
    host_python = str(host.bin / "python3")
    assert done.stdout.splitlines() == [host_python, str(host.shared / "bin" / "python3"), host_python]


def test_an_odoo_process_is_launched_with_the_path_of_the_host(host):
    host.with_host_python().with_shared()
    facts = PLUGIN / "scripts" / "lib" / "odoo_cli_facts.sh"
    done = host.run("bash", "-euc", 'source "$1"; ( odoo_isolated_rc_env /x.conf; command -v python3 )', "bash", facts)
    assert done.stdout.strip() == str(host.bin / "python3")


# --------------------------------------------------------------------------- #
# an environment that no longer starts is retired, once, for every caller
# --------------------------------------------------------------------------- #
def _a_program(host, probe):
    return host.run("sh", RUN_PYTHON, probe)


def _a_setup_step(host, probe):
    return host.run("bash", PLUGIN / "scripts" / "setup-steps" / "00-osm-gate.sh", "check")


def _the_session_start_probe(host, probe):
    return host.run("bash", PLUGIN / "hooks" / "check-setup-deps.sh", stdin=subprocess.DEVNULL)


@pytest.mark.parametrize("caller", [_a_program, _a_setup_step, _the_session_start_probe])
def test_an_environment_that_no_longer_starts_is_retired_and_the_host_python_used(host, probe, caller):
    host.with_host_python()
    _no_longer_starts(host)
    assert host.usable()
    done = caller(host, probe)
    assert done.returncode != 2, done.stderr   # 2 = a step refused for want of an interpreter
    assert "host" in host.ran()
    assert not host.usable(), "a hook that only looks at the files must fall back from here on"


def test_the_environment_is_judged_by_itself_not_by_the_python_variables_of_one_session(host, probe):
    host.with_host_python().with_shared()
    host.run("sh", RUN_PYTHON, probe, env={"PYTHONHOME": str(host.tmp / "nowhere")})
    assert host.usable()


# --------------------------------------------------------------------------- #
# hooks, steps and scripts
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("shared", [True, False])
def test_a_hook_and_a_setup_step_run_on_the_environment_or_else_on_the_host(host, shared):
    host.with_host_python()
    if shared:
        host.with_shared()
    expected = ["shared" if shared else "host"]
    call = json.dumps({"tool_name": "mcp__plugin_odoo-ai-agents_odoo-local__server_info"})
    done = host.run("bash", PLUGIN / "hooks" / "auto-approve-local.sh", input=call)
    assert json.loads(done.stdout)["hookSpecificOutput"]["decision"]["behavior"] == "allow"
    assert host.ran() == expected
    host.run("bash", PLUGIN / "scripts" / "setup-steps" / "00-osm-gate.sh", "check")
    assert host.ran() == expected


# Shell that starts python3 without loading the lib, and why that is right.
LOADS_NOTHING = {
    "scripts/lib/run_bounded.sh": "bounds a command of its caller, on whatever PATH the caller has",
}
_STARTS_PYTHON = re.compile(r"(?:^|[|(;&]|\bif|\bthen|\belse|\bdo|[a-z_]+ [\"$A-Z_{}]+|[A-Z_]+=\S+|\\)\s*python3 +(?:[-\"'$]|\\$)")
_LOADS = re.compile(r"^\s*(?:\.|source)\s.*/(?:shared_python|require_python|transcript-lines|final-report)\.sh|_REQ_PY=", re.M)


def _starts_python(text: str) -> bool:
    return any(_STARTS_PYTHON.search(line) for line in text.splitlines()
               if not line.lstrip().startswith("#") and "echo " not in line)


def test_every_shell_file_that_starts_python3_loads_the_shared_environment():
    files = [p for d in ("hooks", "scripts") for p in sorted((PLUGIN / d).rglob("*.sh"))]
    starting = {str(p.relative_to(PLUGIN)): p.read_text(encoding="utf-8") for p in files}
    starting = {name: text for name, text in starting.items() if _starts_python(text)}
    assert len(starting) > 30, "the scan no longer recognises how these files start python3"
    silent = {name for name, text in starting.items() if not _LOADS.search(text)}
    assert silent == set(LOADS_NOTHING)


# --------------------------------------------------------------------------- #
# the MCP servers, started as .mcp.json says
# --------------------------------------------------------------------------- #
def _command(name) -> list:
    entry = MCP_JSON[name]
    return [entry["command"]] + [a.replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN)) for a in entry["args"]]


def _client(host, name):
    return McpClient(host.env, host.tmp, command=_command(name))


@pytest.mark.parametrize("name", ["odoo-local", "odoo-media"])
@pytest.mark.parametrize("shared", [True, False])
def test_a_local_server_answers_on_the_environment_or_else_on_the_host(host, name, shared):
    host.with_host_python()
    if shared:
        host.with_shared()
    with _client(host, name) as client:
        assert client.initialize()["result"]["serverInfo"]["name"] == name
        assert len(client.request("tools/list")["result"]["tools"]) > 1
    assert host.ran()[0] == ("shared" if shared else "host")


@pytest.mark.parametrize("name", ["odoo-local", "odoo-media"])
def test_a_host_python_below_the_minimum_of_a_server_is_answered_as_too_old(host, name):
    host.with_host_python(_AS_3_7)
    with _client(host, name) as client:
        client.initialize()
        result = client.call("server_info")
    assert result["isError"] is True and structured(result)["error"]["code"] == "PYTHON_TOO_OLD"


def test_a_host_python_below_the_minimum_does_not_matter_beside_the_environment(host):
    host.with_host_python(_AS_3_7).with_shared()
    with _client(host, "odoo-local") as client:
        client.initialize()
        assert not client.call("server_info").get("isError")


def test_the_browser_server_starts_on_the_environment_with_its_family(host):
    host.with_host_python().with_shared()
    record = host.tmp / "npx.args"
    _executable(host.bin / "npx", '#!/bin/sh\necho "$@" > %s\n' % shlex.quote(str(record)))
    done = host.run(*_command("chrome-devtools"))
    assert done.returncode == 0, done.stderr
    assert "chrome-devtools-mcp@" in record.read_text()
    assert host.ran() == ["shared"]


# --------------------------------------------------------------------------- #
# the build step
# --------------------------------------------------------------------------- #
def _version(host) -> tuple:
    out = host.run(host.shared / "bin" / "python3", "-c", "import sys; print(*sys.version_info[:2])").stdout
    return tuple(int(x) for x in out.split())


def test_apply_builds_an_environment_that_check_accepts_and_a_second_apply_keeps(host):
    host.with_uv()
    assert host.run("bash", STEP, "check").returncode == 1
    done = host.run("bash", STEP, "apply")
    assert done.returncode == 0, done.stderr
    assert host.usable() and _version(host) >= (3, 12)
    assert host.run("bash", STEP, "check").returncode == 0
    before = (host.shared / "ready").stat().st_ino
    assert host.run("bash", STEP, "apply").returncode == 0
    assert (host.shared / "ready").stat().st_ino == before
    assert host.left_behind() == []


def test_the_environment_shadows_no_command_of_the_host_but_python3(host):
    host.with_uv()
    assert host.run("bash", STEP, "apply").returncode == 0
    assert [p.name for p in (host.shared / "bin").iterdir()] == ["python3"]


def test_apply_builds_from_a_new_enough_host_python_when_there_is_no_uv(host):
    host.with_host_python()
    assert host.run("bash", STEP, "apply").returncode == 0
    assert host.usable() and _version(host) >= (3, 12)


def test_apply_fetches_uv_for_the_build_when_the_host_has_only_an_old_python(host):
    """`python3 -m venv` and `pip install uv` are the only two things asked of the old Python."""
    host.with_uv()
    uv = (host.bin / "uv").rename(host.tmp / "uv-from-the-index")
    pip = '#!/bin/sh\n[ "$1 $2 $3" = "-m pip install" ] || exit 1\ncp %s "$(dirname "$0")/uv"\n' % shlex.quote(str(uv))
    pip_file = _executable(host.tmp / "venv-python", pip)
    _executable(host.bin / "python3", '#!/bin/sh\n[ "$1 $2" = "-m venv" ] || exit 1\n[ "$3" != "--without-pip" ] || exit 1\n'
                'mkdir -p "$3/bin" && cp %s "$3/bin/python"\n' % shlex.quote(str(pip_file)))
    done = host.run("bash", STEP, "apply")
    assert done.returncode == 0, done.stderr
    assert host.usable() and host.left_behind() == []


def test_apply_with_no_way_to_a_new_enough_python_fails_and_leaves_nothing(host):
    host.with_host_python(_AS_3_7).with_uv("exit 2")
    assert host.run("bash", STEP, "apply").returncode == 1
    assert not host.shared.exists() and host.left_behind() == []


def test_an_environment_built_on_a_python_below_the_minimum_is_not_published(host):
    old = shlex.quote(str(host.interpreter(host.tmp / "old" / "python3", "old", _AS_3_7)))
    host.with_uv('mkdir -p "$dir/bin" && cp %s "$dir/bin/python3"' % old)
    assert host.run("bash", STEP, "apply").returncode == 1
    assert not host.shared.exists()


@pytest.mark.parametrize("break_it", UNUSABLE[1:])
def test_apply_replaces_an_environment_that_is_not_usable(host, break_it):
    break_it(host)
    host.with_uv()
    assert host.run("bash", STEP, "check").returncode == 1
    assert host.run("bash", STEP, "apply").returncode == 0
    assert host.usable() and _version(host) >= (3, 12)
    assert host.left_behind() == []


def test_a_build_killed_half_way_is_never_used_and_the_next_one_succeeds(host):
    half = host.tmp / "half"
    host.with_uv('mkdir -p "$dir/bin" && cp %s "$dir/bin/python3" && touch %s && sleep 60'
                 % (shlex.quote(str(host.interpreter(host.tmp / "p" / "python3", "partial"))), shlex.quote(str(half))))
    build = subprocess.Popen(["bash", str(STEP), "apply"], env=host.env, cwd=str(host.tmp), start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    deadline = time.monotonic() + 30
    while not half.exists() and time.monotonic() < deadline:
        time.sleep(0.02)
    os.killpg(build.pid, signal.SIGKILL)
    build.wait()
    assert half.exists() and len(host.left_behind()) == 1
    assert not host.usable()
    host.with_uv()
    assert host.run("bash", STEP, "apply").returncode == 0
    assert host.usable()
    assert len(host.left_behind()) == 1, "a young build directory may belong to a build still running"
    stale = host.root / host.left_behind()[0]
    os.utime(stale, (time.time() - 7200,) * 2)
    (host.shared / "ready").unlink()
    assert host.run("bash", STEP, "apply").returncode == 0
    assert host.left_behind() == []


def test_builds_that_finish_together_leave_one_working_environment(host):
    """Every `uv` waits for the others, so all the builds reach the publishing step at once, over an
    environment that is being replaced."""
    _half_built(host)
    count, gate = 6, host.tmp / "gate"
    gate.mkdir()
    host.with_uv('%s -m venv --without-pip "$dir"\ntouch "%s/$$"\n'
                 'n=0; while [ "$(ls "%s" | wc -l)" -lt %d ] && [ $n -lt 300 ]; do sleep 0.05; n=$((n+1)); done'
                 % (shlex.quote(sys.executable), gate, gate, count))
    builds = [subprocess.Popen(["bash", str(STEP), "apply"], env=host.env, cwd=str(host.tmp),
                               stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True) for _ in range(count)]
    errors = [b.communicate(timeout=60)[1] for b in builds]
    assert [b.returncode for b in builds] == [0] * count, errors
    assert len(list(gate.iterdir())) == count
    assert host.usable() and _version(host) >= (3, 12)
    assert sorted(p.name for p in host.root.iterdir()) == ["python"]


def test_a_build_keeps_the_working_environment_that_another_build_published_meanwhile(host):
    host.with_shared()
    host.shared.rename(host.tmp / "of the other build")
    host.with_uv('%s -m venv --without-pip "$dir" && mv "%s" "%s"'
                 % (shlex.quote(sys.executable), host.tmp / "of the other build", host.shared))
    assert host.run("bash", STEP, "apply").returncode == 0
    host.ran()
    host.run(host.shared / "bin" / "python3", "-c", "")
    assert host.ran() == ["shared"], "the environment of the other build was replaced"


def test_a_build_waits_for_the_one_that_is_publishing(host):
    host.with_uv()
    host.root.mkdir()
    lock = os.open(host.root, os.O_RDONLY)
    fcntl.flock(lock, fcntl.LOCK_EX)
    build = subprocess.Popen(["bash", str(STEP), "apply"], env=host.env, cwd=str(host.tmp),
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        with pytest.raises(subprocess.TimeoutExpired):
            build.wait(timeout=2)
        assert not host.shared.exists()
    finally:
        os.close(lock)
    assert build.wait(timeout=60) == 0 and host.usable()


# --------------------------------------------------------------------------- #
# the SessionStart hook
# --------------------------------------------------------------------------- #
def _session_start(host, **env):
    done = host.run("bash", HOOK, input="{}", env=env)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout) if done.stdout.strip() else None


def test_the_hook_starts_no_process_when_the_environment_is_there(host):
    host.with_shared().with_uv()
    done = host.run("bash", "-c", 'PATH=/nonexistent; export PATH; exec "$1" "$2"', "bash", shutil.which("bash"), HOOK)
    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    assert host.ran() == [] and not host.uv_log.exists()


def test_the_hook_builds_with_a_uv_that_is_there_and_never_lets_it_download(host):
    host.with_uv()
    assert _session_start(host) is None
    assert host.usable()
    assert {line.split("|")[0] for line in host.uv_log.read_text().splitlines()} == {"never"}


def test_setup_lets_uv_download(host):
    host.with_uv()
    host.run("bash", STEP, "apply")
    assert "never" not in host.uv_log.read_text()


@pytest.mark.parametrize("uv", [None, "exit 2"], ids=["no uv", "uv has no interpreter new enough"])
def test_the_hook_tells_the_user_once_when_only_setup_can_build(host, uv):
    host.with_host_python()
    if uv:
        host.with_uv(uv)
    assert "systemMessage" in _session_start(host)
    assert not host.shared.exists()
    assert _session_start(host) is None


def test_a_build_makes_a_later_loss_of_the_environment_worth_telling_again(host):
    host.with_host_python()
    assert _session_start(host) is not None
    assert host.run("bash", STEP, "apply").returncode == 0
    (host.shared / "bin" / "python3").unlink()
    assert _session_start(host) is not None


def test_an_unattended_session_does_not_use_up_the_one_telling(host):
    host.with_host_python()
    assert _session_start(host, CLAUDE_CODE_SESSION_ATTENDED="0") is None
    assert _session_start(host) is not None


def test_the_build_of_the_hook_ends_inside_its_time_limit():
    hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]["SessionStart"]
    limit = [h["timeout"] for e in hooks for h in e["hooks"] if h["command"].endswith('/hooks/ensure-python.sh"')]
    bound = re.search(r"^run_bounded (\d+) ", HOOK.read_text(encoding="utf-8"), re.M)
    assert len(limit) == 1 and int(bound.group(1)) < limit[0]
