"""The backups `config_merge` keeps of a settings file: one copy per write, removed by age made.

Rules under test (behaviour, not wording):
  - every write that changes the file leaves its own copy of the state before that write, also
    when several writes land in the same second, from one process or from several at once; a
    copy that exists is never overwritten or lost;
  - a copy's name stays `<target>.bak.<ten digits>`, the shape every plugin version prunes;
  - a copy is removed only when it was MADE more than the age limit ago and is beyond the newest
    few; its age is the time in its name, not its file time (a copy of an earlier version carries
    the file time of the settings file at the moment it was copied); "newest" and "older than"
    read the same age;
  - a file of any other name is never touched.

Every run uses a temporary directory; no real Claude file is read or written.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "plugins" / "odoo-ai-agents" / "scripts" / "lib"
sys.path.insert(0, str(LIB))
import config_merge  # noqa: E402

DAY = 86400
KEPT = config_merge.BACKUPS_KEPT
LIMIT = config_merge.BACKUP_MAX_AGE_DAYS
OURS = re.compile(r"\.bak\.[0-9]{10}$")


@pytest.fixture()
def settings(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text("state 0", encoding="utf-8")
    return path


def _copies(settings: Path) -> list:
    return sorted(settings.parent.glob(settings.name + ".bak.*"))


def _contents(settings: Path) -> list:
    return sorted(p.read_text(encoding="utf-8") for p in _copies(settings))


def _copy_made(settings: Path, days_ago: float, file_days_ago: float | None = None,
               text: str = "copy") -> Path:
    """A copy named for the second it was made `days_ago` ago, whose file time is
    `file_days_ago` ago (an earlier version copies the file time of the settings file)."""
    now = time.time()
    path = settings.parent / f"{settings.name}.bak.{int(now - days_ago * DAY):010d}"
    path.write_text(text, encoding="utf-8")
    when = now - (days_ago if file_days_ago is None else file_days_ago) * DAY
    os.utime(path, (when, when))
    return path


# ---------------------------------------------------------------------------
# Writes in the same second
# ---------------------------------------------------------------------------
def test_writes_in_the_same_second_each_keep_the_state_before_their_write(settings, monkeypatch):
    monkeypatch.setenv("TEST_BACKUP_TS", "1700000000")
    for n in range(3):
        settings.write_text(f"state {n}", encoding="utf-8")
        config_merge._backup(str(settings))
    assert _contents(settings) == ["state 0", "state 1", "state 2"]


def test_a_copy_that_exists_is_never_overwritten_by_a_later_write(settings, monkeypatch):
    monkeypatch.setenv("TEST_BACKUP_TS", "1700000000")
    taken = settings.parent / "settings.json.bak.1700000000"
    taken.write_text("the older state", encoding="utf-8")
    made = config_merge._backup(str(settings))
    assert taken.read_text(encoding="utf-8") == "the older state"
    assert Path(made) != taken and Path(made).read_text(encoding="utf-8") == "state 0"


def test_a_copy_name_keeps_the_shape_every_plugin_version_prunes(settings, monkeypatch):
    monkeypatch.setenv("TEST_BACKUP_TS", "1700000000")
    names = [Path(config_merge._backup(str(settings))).name for _ in range(4)]
    assert len(set(names)) == 4
    assert all(OURS.search(n) for n in names), names


def test_a_copy_keeps_the_permissions_of_the_file(settings, monkeypatch):
    settings.chmod(0o640)
    made = Path(config_merge._backup(str(settings)))
    assert made.stat().st_mode & 0o777 == 0o640


_WRITER = (
    "import os, sys, time\n"
    "sys.path.insert(0, sys.argv[1])\n"
    "import config_merge\n"
    "time.sleep(max(0.0, float(sys.argv[3]) - time.time()))\n"
    "config_merge._backup(sys.argv[2])\n"
)


def test_writes_from_separate_processes_started_together_each_keep_a_copy(settings):
    """The session-start hooks run as separate processes at the same moment."""
    writers = 6
    for round_no in range(3):
        for old in _copies(settings):
            old.unlink()
        start = time.time() + 1.0
        env = {**os.environ, "TEST_BACKUP_TS": str(1700000000 + round_no * 100)}
        procs = [subprocess.Popen([sys.executable, "-c", _WRITER, str(LIB), str(settings),
                                   repr(start)], env=env) for _ in range(writers)]
        assert [p.wait(timeout=60) for p in procs] == [0] * writers
        assert len(_copies(settings)) == writers, (
            f"round {round_no}: {len(_copies(settings))} copies for {writers} writes")
        assert all(p.read_text(encoding="utf-8") == "state 0" for p in _copies(settings))


# ---------------------------------------------------------------------------
# Removal by the age a copy was made
# ---------------------------------------------------------------------------
def test_a_copy_made_recently_stays_although_its_file_time_is_old(settings):
    """An earlier version copies the file time of the settings file: made 2 days ago of a file
    unchanged for 45 days, the copy is 2 days old, not 45."""
    young = _copy_made(settings, days_ago=2, file_days_ago=45)
    newer = [_copy_made(settings, days_ago=1 + i / 24, file_days_ago=1 + i / 24)
             for i in range(KEPT)]
    config_merge._backup(str(settings))
    assert young.exists() and all(p.exists() for p in newer)


def test_a_copy_made_long_ago_goes_once_beyond_the_newest_few(settings):
    old = [_copy_made(settings, days_ago=LIMIT + 5 + i, file_days_ago=LIMIT + 50 + i)
           for i in range(3)]
    config_merge._backup(str(settings))
    for _ in range(KEPT):  # the five newest are the copies made now
        config_merge._backup(str(settings))
    assert not any(p.exists() for p in old)


def test_a_copy_made_long_ago_stays_while_among_the_newest_few(settings):
    old = [_copy_made(settings, days_ago=LIMIT + 5 + i) for i in range(KEPT - 1)]
    config_merge._backup(str(settings))
    assert all(p.exists() for p in old)


def test_newest_and_older_than_read_the_same_age(settings):
    """Copies of an earlier version carry old file times. The copy made first has the youngest
    file time of them: ordered by file time it would count among the newest few and an
    other, later copy would go. Ordered by the age they were made, the copy made first goes."""
    later = [_copy_made(settings, days_ago=LIMIT + 5 + i, file_days_ago=100 + i)
             for i in range(KEPT - 1)]
    first = _copy_made(settings, days_ago=LIMIT + 10, file_days_ago=LIMIT + 11)
    config_merge._backup(str(settings))  # the newest of the KEPT newest
    assert not first.exists(), "the copy made first, beyond the newest few, goes"
    assert all(p.exists() for p in later), "a copy made later stays, whatever its file time"


def test_a_name_time_in_the_future_is_no_time_a_copy_was_made_so_the_file_time_decides(settings):
    now = int(time.time())
    future = [settings.parent / f"settings.json.bak.{now + 400 * DAY + i:010d}" for i in range(3)]
    for path in future:
        path.write_text("odd", encoding="utf-8")
        when = time.time() - (LIMIT + 10) * DAY
        os.utime(path, (when, when))
    for _ in range(KEPT):
        config_merge._backup(str(settings))
    assert not any(p.exists() for p in future)


def test_a_file_of_any_other_name_is_never_touched(settings):
    others = [settings.parent / n for n in (
        "settings.json.bak.20240101", "settings.json.bak.20260101120000",
        "settings.json.bak.1700000000x", "settings.json.bak.", "settings.json.bak",
        "other.json.bak.1500000000", "settings.json.bak.170000000")]
    for path in others:
        path.write_text("theirs", encoding="utf-8")
        os.utime(path, (1.0e9, 1.0e9))
    for _ in range(KEPT + 2):
        config_merge._backup(str(settings))
    assert all(p.read_text(encoding="utf-8") == "theirs" for p in others)
