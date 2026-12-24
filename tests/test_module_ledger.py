"""`module_ledger.py` is the only thing that reads or writes the module coordination ledger: it
claims by directory, moves only a run's own entries, removes entries at end of life, never leaves a
half-written file for a reader and keeps the on-disk format older plugin versions claim by hand."""
import calendar
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "plugins" / "odoo-ai-agents" / "scripts" / "lib"
SCRIPT = LIB / "module_ledger.py"
HOUR = 3600
DAY = 24 * HOUR
FORMAT = "%Y-%m-%dT%H:%M:%SZ"
ENTRY_KEYS = {"module", "status", "run_id", "worktree", "claimed_at", "heartbeat_at"}


def _env(home):
    return dict(os.environ, ODOO_AI_HOME=str(home))


def _argv(root, *args):
    return [sys.executable, str(SCRIPT), "--root", str(root), *map(str, args)]


class Ledger:
    """One state root with a ledger inside, and the command line over it."""

    def __init__(self, tmp_path):
        self.home = tmp_path / "state"
        self.root = self.home / "coordination" / "modules"
        self.tmp = tmp_path

    def worktree(self, name):
        path = self.tmp / "worktrees" / name
        path.mkdir(parents=True, exist_ok=True)
        return path

    def run(self, *args):
        res = subprocess.run(_argv(self.root, *args), capture_output=True, text=True,
                             env=_env(self.home))
        return res.returncode, (json.loads(res.stdout) if res.stdout.strip() else None)

    def start(self, *args):
        return subprocess.Popen(_argv(self.root, *args), stdout=subprocess.PIPE, text=True,
                                env=_env(self.home))

    def claim(self, run_id, *modules, worktree=None):
        return self.run("claim", "--run", run_id, "--worktree", worktree or self.worktree(run_id),
                        *modules)

    def entry(self, module):
        return json.loads((self.root / module / "entry.json").read_text())

    def exists(self, module):
        return (self.root / module).exists()

    def write_entry(self, module, **fields):
        """A ledger entry written the way a session on an older plugin version writes it."""
        stamp = time.strftime(FORMAT, time.gmtime())
        data = {"module": module, "status": "claimed", "run_id": "old-run",
                "worktree": str(self.worktree("old-run")), "claimed_at": stamp,
                "heartbeat_at": stamp}
        data.update(fields)
        (self.root / module).mkdir(parents=True, exist_ok=True)
        (self.root / module / "entry.json").write_text(json.dumps(data) + "\n")

    def age_dir(self, module, seconds):
        t = time.time() - seconds
        for path in (self.root / module / "entry.json", self.root / module):
            if path.exists():
                os.utime(path, (t, t))


def _stamp(seconds_ago):
    return time.strftime(FORMAT, time.gmtime(time.time() - seconds_ago))


# ---- claim ---------------------------------------------------------------------------------------

def test_a_claim_writes_the_entry_format_the_contract_documents(tmp_path):
    led = Ledger(tmp_path)
    code, out = led.claim("run-a", "sale_x")
    assert code == 0 and out["ok"] is True and out["claimed"] == ["sale_x"]
    entry = led.entry("sale_x")
    assert set(entry) == ENTRY_KEYS
    assert entry["module"] == "sale_x" and entry["status"] == "claimed"
    assert entry["run_id"] == "run-a" and entry["worktree"] == str(led.worktree("run-a"))
    for key in ("claimed_at", "heartbeat_at"):
        assert time.strptime(entry[key], FORMAT)


def test_modules_are_claimed_in_ascending_name_order_whatever_the_order_given(tmp_path):
    led = Ledger(tmp_path)
    _, out = led.claim("run-a", "zeta", "alpha", "mid")
    assert out["claimed"] == ["alpha", "mid", "zeta"]


def test_exactly_one_of_many_parallel_claimers_of_a_module_wins(tmp_path):
    led = Ledger(tmp_path)
    runs = ["run-%d" % i for i in range(10)]
    for run_id in runs:
        led.worktree(run_id)
    procs = {run_id: led.start("claim", "--run", run_id, "--worktree", led.worktree(run_id),
                               "shared_mod") for run_id in runs}
    results = {run_id: (proc.wait(), json.loads(proc.stdout.read())) for run_id, proc in procs.items()}
    winners = [run_id for run_id, (code, _) in results.items() if code == 0]
    assert len(winners) == 1
    assert led.entry("shared_mod")["run_id"] == winners[0]
    for run_id, (code, out) in results.items():
        if run_id != winners[0]:
            assert code == 1 and out["held"][0]["entry"]["run_id"] == winners[0]


def test_parallel_claimers_with_opposite_lists_each_module_has_one_owner(tmp_path):
    led = Ledger(tmp_path)
    mods = ["m%d" % i for i in range(6)]
    procs = []
    for i in range(6):
        order = mods if i % 2 else list(reversed(mods))
        procs.append(led.start("claim", "--run", "r%d" % i, "--worktree", led.worktree("r%d" % i),
                               *order))
    claimed = []
    for proc in procs:
        proc.wait()
        claimed += json.loads(proc.stdout.read())["claimed"]
    assert sorted(claimed) == mods
    assert all(led.entry(m)["run_id"] for m in mods)


def test_a_module_the_same_run_already_holds_is_mine_not_lost_and_keeps_its_state(tmp_path):
    led = Ledger(tmp_path)
    led.claim("run-a", "sale_x")
    led.run("state", "--run", "run-a", "--status", "building", "sale_x")
    code, out = led.claim("run-a", "sale_x", "sale_y")
    assert code == 0 and out["ok"] is True
    assert out["mine"] == ["sale_x"] and out["claimed"] == ["sale_y"] and out["held"] == []
    assert led.entry("sale_x")["status"] == "building"


def test_a_module_another_run_holds_is_reported_with_its_entry_and_the_rest_is_kept(tmp_path):
    led = Ledger(tmp_path)
    led.claim("run-a", "mid")
    led.run("state", "--run", "run-a", "--status", "building", "mid")
    code, out = led.claim("run-b", "alpha", "mid", "zeta")
    assert code == 1 and out["ok"] is False
    assert out["claimed"] == ["alpha", "zeta"]
    (held,) = out["held"]
    assert held["module"] == "mid" and held["alive"] is True
    assert held["entry"]["run_id"] == "run-a" and held["entry"]["status"] == "building"
    assert led.entry("alpha")["run_id"] == "run-b" and led.entry("mid")["run_id"] == "run-a"


def test_a_claim_waits_for_the_entry_a_hand_claimer_is_still_writing(tmp_path):
    led = Ledger(tmp_path)
    (led.root / "late_mod").mkdir(parents=True)  # the bare mkdir of an older version, entry not yet written
    proc = led.start("claim", "--run", "run-b", "--worktree", led.worktree("run-b"), "late_mod")
    time.sleep(0.5)
    led.write_entry("late_mod", run_id="run-old")
    out = json.loads(proc.stdout.read())
    assert proc.wait() == 1
    assert out["held"][0]["entry"]["run_id"] == "run-old"


def test_an_entry_a_hand_claimer_has_not_written_yet_is_held_with_no_entry_and_never_swept(tmp_path):
    led = Ledger(tmp_path)
    (led.root / "late_mod").mkdir(parents=True)
    code, out = led.claim("run-b", "late_mod", "other")
    assert code == 1 and out["claimed"] == ["other"]
    assert out["held"][0]["module"] == "late_mod" and out["held"][0]["entry"] is None
    assert led.exists("late_mod")


def test_a_claim_refuses_a_worktree_that_does_not_exist_or_is_not_absolute(tmp_path):
    led = Ledger(tmp_path)
    assert led.run("claim", "--run", "a", "--worktree", tmp_path / "nope", "m")[0] == 2
    assert led.run("claim", "--run", "a", "--worktree", "relative/dir", "m")[0] == 2
    assert not led.exists("m")


# ---- older version next to the tool --------------------------------------------------------------

def test_an_entry_written_by_hand_by_an_older_version_is_read_moved_and_released(tmp_path):
    led = Ledger(tmp_path)
    old_wt = led.worktree("old-run")
    (led.root / "legacy").mkdir(parents=True)
    (led.root / "legacy" / "entry.json").write_text(
        '{"module":"legacy","status":"claimed","run_id":"old-run","worktree":"%s",'
        '"claimed_at":"2026-01-01T00:00:00Z","heartbeat_at":"2026-01-01T00:00:00Z"}\n' % old_wt)
    _, out = led.run("list")
    (row,) = out["entries"]
    assert row["module"] == "legacy" and row["run_id"] == "old-run" and row["alive"] is True
    code, out = led.claim("run-b", "legacy")
    assert code == 1 and out["held"][0]["entry"]["status"] == "claimed"
    assert led.run("state", "--run", "old-run", "--status", "building", "legacy")[0] == 0
    assert set(led.entry("legacy")) == ENTRY_KEYS
    assert led.run("release", "--run", "old-run")[1]["removed"] == ["legacy"]


def test_a_module_the_tool_claimed_blocks_the_bare_mkdir_of_an_older_version(tmp_path):
    led = Ledger(tmp_path)
    led.claim("run-a", "sale_x")
    res = subprocess.run(["mkdir", str(led.root / "sale_x")], capture_output=True)
    assert res.returncode != 0
    assert led.entry("sale_x")["run_id"] == "run-a"


# ---- state ---------------------------------------------------------------------------------------

def test_a_run_moves_its_entry_along_claimed_building_done(tmp_path):
    led = Ledger(tmp_path)
    led.claim("run-a", "m")
    for status in ("building", "done"):
        code, out = led.run("state", "--run", "run-a", "--status", status, "m")
        assert code == 0 and out["changed"] == ["m"] and led.entry("m")["status"] == status


def test_a_claimed_entry_may_fail_and_a_building_one_may_fail(tmp_path):
    led = Ledger(tmp_path)
    led.claim("run-a", "m1", "m2")
    led.run("state", "--run", "run-a", "--status", "building", "m2")
    assert led.run("state", "--run", "run-a", "--status", "failed", "m1", "m2")[0] == 0
    assert led.entry("m1")["status"] == led.entry("m2")["status"] == "failed"


def test_no_other_transition_is_allowed_and_the_entry_stays_as_it_was(tmp_path):
    led = Ledger(tmp_path)
    led.claim("run-a", "m")
    code, out = led.run("state", "--run", "run-a", "--status", "done", "m")  # claimed -> done
    assert code == 1 and out["refused"][0]["error"] == "BAD_TRANSITION"
    assert led.entry("m")["status"] == "claimed"
    led.run("state", "--run", "run-a", "--status", "building", "m")
    led.run("state", "--run", "run-a", "--status", "done", "m")
    for back in ("building", "claimed", "failed"):
        code, out = led.run("state", "--run", "run-a", "--status", back, "m")
        assert code == 1 and out["refused"][0]["error"] == "BAD_TRANSITION"
    assert led.entry("m")["status"] == "done"


def test_a_state_change_refreshes_the_heartbeat(tmp_path):
    led = Ledger(tmp_path)
    led.write_entry("m", heartbeat_at=_stamp(HOUR))
    led.run("state", "--run", "old-run", "--status", "building", "m")
    assert time.time() - calendar.timegm(time.strptime(led.entry("m")["heartbeat_at"], FORMAT)) < 120


def test_an_explicit_heartbeat_refreshes_only_the_named_or_all_own_entries(tmp_path):
    led = Ledger(tmp_path)
    old = _stamp(HOUR)
    led.write_entry("m1", heartbeat_at=old)
    led.write_entry("m2", heartbeat_at=old)
    led.write_entry("m3", heartbeat_at=old, run_id="other")
    assert led.run("heartbeat", "--run", "old-run", "m1")[0] == 0
    assert led.entry("m1")["heartbeat_at"] != old and led.entry("m2")["heartbeat_at"] == old
    assert led.run("heartbeat", "--run", "old-run")[0] == 0
    assert led.entry("m2")["heartbeat_at"] != old
    assert led.entry("m3")["heartbeat_at"] == old


def test_a_run_cannot_move_or_refresh_the_entry_of_another_run_and_the_holder_is_named(tmp_path):
    led = Ledger(tmp_path)
    led.claim("run-a", "m")
    before = led.entry("m")
    for args in (("state", "--run", "run-b", "--status", "building", "m"),
                 ("heartbeat", "--run", "run-b", "m")):
        code, out = led.run(*args)
        assert code == 1 and out["refused"] == [{"module": "m", "error": "NOT_OWNER",
                                                 "holder": "run-a"}]
    assert led.entry("m") == before


def test_a_module_that_is_not_in_the_ledger_is_refused_as_absent(tmp_path):
    led = Ledger(tmp_path)
    code, out = led.run("state", "--run", "run-a", "--status", "building", "ghost")
    assert code == 1 and out["refused"][0]["error"] == "ABSENT"
    assert not led.exists("ghost")


# ---- release -------------------------------------------------------------------------------------

def test_release_removes_all_own_entries_or_only_the_named_ones(tmp_path):
    led = Ledger(tmp_path)
    led.claim("run-a", "a1", "a2", "a3")
    led.claim("run-b", "b1")
    code, out = led.run("release", "--run", "run-a", "a2")
    assert code == 0 and out["removed"] == ["a2"] and not led.exists("a2")
    code, out = led.run("release", "--run", "run-a")
    assert code == 0 and out["removed"] == ["a1", "a3"]
    assert led.exists("b1") and not led.exists("a1")


def test_release_never_removes_the_entry_of_another_run_unless_that_run_is_named(tmp_path):
    led = Ledger(tmp_path)
    led.claim("run-a", "m")
    code, out = led.run("release", "--run", "run-b", "m")
    assert code == 1 and out["refused"][0]["holder"] == "run-a" and led.exists("m")
    assert led.run("release", "--run", "run-b")[1]["removed"] == []
    assert led.exists("m")
    code, out = led.run("release", "--run", "run-a", "m")  # the human names the holder's id
    assert code == 0 and not led.exists("m")


def test_a_released_module_can_be_claimed_again(tmp_path):
    led = Ledger(tmp_path)
    led.claim("run-a", "m")
    led.run("release", "--run", "run-a")
    assert led.claim("run-b", "m")[0] == 0 and led.entry("m")["run_id"] == "run-b"


# ---- end of life ---------------------------------------------------------------------------------

def test_an_entry_whose_worktree_is_gone_is_removed_by_sweep(tmp_path):
    led = Ledger(tmp_path)
    led.claim("run-a", "gone", "kept", worktree=led.worktree("keep"))
    led.write_entry("gone", worktree=str(tmp_path / "vanished"))
    code, out = led.run("sweep")
    assert code == 0 and out["removed"] == [{"module": "gone", "reason": "worktree_gone"}]
    assert not led.exists("gone") and led.exists("kept")


def test_a_claim_sweeps_first_so_a_dead_runs_module_can_be_claimed(tmp_path):
    led = Ledger(tmp_path)
    led.write_entry("m", status="building", worktree=str(tmp_path / "vanished"))
    code, out = led.claim("run-b", "m")
    assert code == 0 and out["claimed"] == ["m"]
    assert out["swept"] == [{"module": "m", "reason": "worktree_gone"}]
    assert led.entry("m")["run_id"] == "run-b"


def test_a_done_or_failed_entry_older_than_thirty_days_is_removed_a_younger_one_kept(tmp_path):
    led = Ledger(tmp_path)
    led.write_entry("done_old", status="done", heartbeat_at=_stamp(31 * DAY))
    led.write_entry("failed_old", status="failed", heartbeat_at=_stamp(31 * DAY))
    led.write_entry("done_new", status="done", heartbeat_at=_stamp(29 * DAY))
    led.write_entry("failed_new", status="failed", heartbeat_at=_stamp(DAY))
    code, out = led.run("sweep")
    assert [r["module"] for r in out["removed"]] == ["done_old", "failed_old"]
    assert {r["reason"] for r in out["removed"]} == {"terminal_expired"}
    assert led.exists("done_new") and led.exists("failed_new")


def test_an_old_claimed_or_building_entry_with_a_live_worktree_is_never_removed(tmp_path):
    led = Ledger(tmp_path)
    led.write_entry("slow_claimed", status="claimed", heartbeat_at=_stamp(90 * DAY))
    led.write_entry("slow_building", status="building", heartbeat_at=_stamp(90 * DAY))
    assert led.run("sweep")[1]["removed"] == []
    assert led.exists("slow_claimed") and led.exists("slow_building")


def test_a_directory_without_a_readable_entry_is_removed_after_an_hour_not_before(tmp_path):
    led = Ledger(tmp_path)
    (led.root / "empty_old").mkdir(parents=True)
    (led.root / "partial_old").mkdir()
    (led.root / "partial_old" / "entry.json").write_text('{"module": "par')
    (led.root / "empty_fresh").mkdir()
    (led.root / "partial_fresh").mkdir()
    (led.root / "partial_fresh" / "entry.json").write_text('{"module": "par')
    led.age_dir("empty_old", 2 * HOUR)
    led.age_dir("partial_old", 2 * HOUR)
    led.age_dir("empty_fresh", 30 * 60)
    code, out = led.run("sweep")
    assert [r["module"] for r in out["removed"]] == ["empty_old", "partial_old"]
    assert {r["reason"] for r in out["removed"]} == {"unreadable"}
    assert led.exists("empty_fresh") and led.exists("partial_fresh")


def test_a_fresh_file_inside_an_old_unreadable_directory_keeps_it(tmp_path):
    led = Ledger(tmp_path)
    (led.root / "busy").mkdir(parents=True)
    (led.root / "busy" / "entry.json.tmp-1").write_text("{")
    t = time.time() - 2 * HOUR
    os.utime(led.root / "busy", (t, t))
    assert led.run("sweep")[1]["removed"] == [] and led.exists("busy")


def test_sweep_never_removes_entries_being_claimed_in_parallel(tmp_path):
    led = Ledger(tmp_path)
    procs = []
    for i in range(6):
        procs.append(led.start("claim", "--run", "r%d" % i, "--worktree", led.worktree("r%d" % i),
                               "p%d_a" % i, "p%d_b" % i))
        procs.append(led.start("sweep"))
    for proc in procs:
        proc.wait()
    for i in range(6):
        assert led.entry("p%d_a" % i)["run_id"] == "r%d" % i
        assert led.entry("p%d_b" % i)["run_id"] == "r%d" % i


# ---- listing -------------------------------------------------------------------------------------

def test_list_tells_whether_each_entry_is_alive_and_can_filter_by_run(tmp_path):
    led = Ledger(tmp_path)
    led.claim("run-a", "live")
    led.write_entry("dead", worktree=str(tmp_path / "vanished"), run_id="run-z")
    (led.root / "unwritten").mkdir()
    code, out = led.run("list")
    rows = {row["module"]: row for row in out["entries"]}
    assert code == 0 and list(rows) == ["dead", "live", "unwritten"]
    assert rows["live"]["alive"] is True and rows["dead"]["alive"] is False
    assert rows["unwritten"]["readable"] is False and rows["unwritten"]["alive"] is True
    assert [r["module"] for r in led.run("list", "--run", "run-a")[1]["entries"]] == ["live"]
    assert led.exists("dead")  # listing removes nothing


def test_list_and_sweep_on_a_ledger_that_does_not_exist_are_empty(tmp_path):
    led = Ledger(tmp_path)
    assert led.run("list")[1]["entries"] == []
    assert led.run("sweep")[1]["removed"] == []
    assert not led.root.exists()


# ---- files and location --------------------------------------------------------------------------

def test_a_reader_never_sees_a_half_written_entry_while_the_tool_rewrites_it(tmp_path):
    led = Ledger(tmp_path)
    led.claim("run-a", "m")
    code = ("import sys; sys.path.insert(0, %r); import module_ledger as L\n"
            "for _ in range(1500): L.beat(%r, 'run-a', ['m'])\n" % (str(LIB), str(led.root)))
    writer = subprocess.Popen([sys.executable, "-c", code], env=_env(led.home))
    path = led.root / "m" / "entry.json"
    reads = 0
    while writer.poll() is None:
        data = json.loads(path.read_text())  # a truncated file raises
        assert set(data) == ENTRY_KEYS
        reads += 1
    assert writer.wait() == 0 and reads > 0


def test_every_mutation_waits_for_the_ledger_lock_another_tool_process_holds(tmp_path):
    led = Ledger(tmp_path)
    led.claim("run-a", "m")
    holder_code = ("import fcntl, sys, time\n"
                   "import os; fd = os.open(sys.argv[1], os.O_RDONLY); fcntl.flock(fd, fcntl.LOCK_EX)\n"
                   "print('held', flush=True); time.sleep(float(sys.argv[2]))\n")
    verbs = (("sweep",), ("heartbeat", "--run", "run-a"), ("release", "--run", "run-a"),
             ("state", "--run", "run-a", "--status", "building", "m"),
             ("claim", "--run", "run-a", "--worktree", led.worktree("run-a"), "n"))
    for verb in verbs:
        holder = subprocess.Popen([sys.executable, "-c", holder_code, str(led.root), "1.5"],
                                  stdout=subprocess.PIPE, text=True)
        holder.stdout.readline()
        proc = led.start(*verb)
        time.sleep(0.5)
        waiting = proc.poll() is None
        holder.wait()
        proc.wait()
        assert waiting, verb[0]
        led.claim("run-a", "m")


def _files_under(path):
    return sorted(str(p) for p in Path(path).rglob("*") if not p.is_dir() or p.is_symlink())


def test_a_ledger_whose_last_entry_was_released_holds_no_file(tmp_path):
    led = Ledger(tmp_path)
    led.claim("run-a", "m1", "m2")
    led.run("state", "--run", "run-a", "--status", "building", "m1")
    led.run("heartbeat", "--run", "run-a")
    led.claim("run-b", "m1")  # a refused claim leaves nothing either
    assert _files_under(led.root)  # the entries are files
    led.run("release", "--run", "run-a")
    assert _files_under(led.root) == []
    assert list(led.root.iterdir()) == []


def test_a_ledger_whose_last_entry_was_swept_holds_no_file(tmp_path):
    led = Ledger(tmp_path)
    led.claim("run-a", "m1")
    led.write_entry("m1", worktree=str(tmp_path / "vanished"))
    led.run("sweep")
    assert _files_under(led.root) == []
    led.write_entry("m2", worktree=str(tmp_path / "vanished"))
    assert led.claim("run-b", "m3")[0] == 0  # the claim sweeps m2, then wins m3
    led.run("release", "--run", "run-b")
    assert _files_under(led.root) == []


def test_read_only_verbs_leave_no_file_in_a_ledger_without_entries(tmp_path):
    led = Ledger(tmp_path)
    led.root.mkdir(parents=True)
    led.run("list")
    led.run("sweep")
    led.run("release", "--run", "run-a")
    led.run("heartbeat", "--run", "run-a")
    assert _files_under(led.root) == []


def test_the_session_end_sweep_clears_the_project_folder_of_a_ledger_without_entries(tmp_path):
    state = tmp_path / "state"
    project = state / "projects" / "key"
    led = Ledger(tmp_path)
    led.root = project / "coordination" / "modules"
    led.claim("run-a", "m1", "m2")
    led.run("release", "--run", "run-a", "m1")
    led.run("state", "--run", "run-a", "--status", "failed", "m2")
    led.run("release", "--run", "run-a")
    old = time.time() - 3 * DAY
    for base, _dirs, _files in os.walk(state / "projects", topdown=False):
        os.utime(base, (old, old))
    subprocess.run([sys.executable, str(LIB / "empty_state_dirs.py"), "sweep"],
                   env=_env(state), capture_output=True, text=True, check=True)
    assert not project.exists() and (state / "projects").is_dir()


def test_the_session_end_sweep_keeps_the_project_folder_while_an_entry_remains(tmp_path):
    state = tmp_path / "state"
    project = state / "projects" / "key"
    led = Ledger(tmp_path)
    led.root = project / "coordination" / "modules"
    led.claim("run-a", "m1")
    old = time.time() - 3 * DAY
    for base, _dirs, _files in os.walk(state / "projects", topdown=False):
        os.utime(base, (old, old))
    subprocess.run([sys.executable, str(LIB / "empty_state_dirs.py"), "sweep"],
                   env=_env(state), capture_output=True, text=True, check=True)
    assert (led.root / "m1" / "entry.json").is_file()


def test_a_ledger_directory_removed_while_unused_is_recreated_by_the_next_claim(tmp_path):
    led = Ledger(tmp_path)
    led.claim("run-a", "m")
    led.run("release", "--run", "run-a")
    led.root.rmdir()
    assert led.claim("run-b", "m")[0] == 0 and led.entry("m")["run_id"] == "run-b"


def test_a_claim_waiting_on_a_ledger_directory_that_is_removed_meanwhile_still_wins(tmp_path):
    led = Ledger(tmp_path)
    led.claim("run-a", "m")
    led.run("release", "--run", "run-a")
    holder = subprocess.Popen(
        [sys.executable, "-c", "import fcntl, os, sys, time\n"
         "fd = os.open(sys.argv[1], os.O_RDONLY); fcntl.flock(fd, fcntl.LOCK_EX)\n"
         "print('held', flush=True); time.sleep(1.0)\n", str(led.root)],
        stdout=subprocess.PIPE, text=True)
    holder.stdout.readline()
    waiter = led.start("claim", "--run", "run-b", "--worktree", led.worktree("run-b"), "m")
    time.sleep(0.3)
    led.root.rmdir()  # what the session-end sweep does to an idle empty ledger
    holder.wait()
    assert waiter.wait() == 0 and led.entry("m")["run_id"] == "run-b"


def test_no_temporary_file_is_left_beside_an_entry(tmp_path):
    led = Ledger(tmp_path)
    led.claim("run-a", "m")
    led.run("state", "--run", "run-a", "--status", "building", "m")
    led.run("heartbeat", "--run", "run-a")
    assert sorted(p.name for p in (led.root / "m").iterdir()) == ["entry.json"]


def test_a_root_outside_the_state_root_is_a_usage_error_and_nothing_is_written(tmp_path):
    led = Ledger(tmp_path)
    other = tmp_path / "elsewhere"
    res = subprocess.run(_argv(other, "claim", "--run", "a", "--worktree", led.worktree("a"), "m"),
                         capture_output=True, text=True, env=_env(led.home))
    assert res.returncode == 2 and not other.exists()


def test_the_state_root_itself_is_refused_as_a_ledger_root(tmp_path):
    led = Ledger(tmp_path)
    led.home.mkdir()
    res = subprocess.run(_argv(led.home, "list"), capture_output=True, text=True, env=_env(led.home))
    assert res.returncode == 2


def test_a_module_name_that_could_leave_the_ledger_is_a_usage_error(tmp_path):
    led = Ledger(tmp_path)
    for name in ("../x", "a/b", ".hidden", ""):
        assert led.claim("run-a", name)[0] == 2
        assert led.run("release", "--run", "run-a", name)[0] == 2
    assert not led.root.exists() or not any(led.root.iterdir())
