"""Behavioral tests for the SessionStart ETHOS @import self-inject hook.

`hooks/ensure-ethos-import.sh` idempotently manages a sentinel-bounded block
inside the user's CLAUDE.md containing a single absolute @import line to the
plugin's ODOO-AI-ETHOS.md. Contract under test (behavior, not implementation):

  - appends the BEGIN/END sentinel block with the correct @import line;
  - creates CLAUDE.md when the file is missing;
  - idempotent: a second run leaves the file byte-identical;
  - self-heals: a stale/old path inside the block is replaced with the current one;
  - self-heals: a lone BEGIN (no END) is sanitized to a single well-formed block;
  - self-heals: inverted sentinels (END before BEGIN) produce a single well-formed block;
  - honours the ODOO_AI_NO_ETHOS_IMPORT=1 opt-out (no write at all);
  - preserves all user content outside the block;
  - emits the bridge additionalContext only on the first add, not on subsequent runs;
  - degrades gracefully when jq is absent (block still written, bridge to stderr).

Uses temp-tree technique: each test that needs an active ODOO-AI-ETHOS.md copies
the hook into a temp plugin-root dir containing a dummy file, so tests are fully
independent of the other agent's file.

Drives a throwaway CLAUDE.md via CLAUDE_CONFIG_DIR so the real ~/.claude/CLAUDE.md
is never touched. Stdlib-only (needs bash, python3, coreutils, awk, grep).
"""
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from conftest import farm_path, write_stub

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "odoo-ai-agents"
HOOK = PLUGIN / "hooks" / "ensure-ethos-import.sh"

# Sentinel strings mirrored from the hook (fixed strings, not regex).
_BEGIN = "<!-- BEGIN odoo-ai-agents ETHOS import (managed by ensure-ethos-import.sh - do not edit inside) -->"
_END = "<!-- END odoo-ai-agents ETHOS import -->"


def _make_temp_plugin(tmp_path: Path, ethos_content: str = "# ETHOS dummy\nBoil the Ocean\n") -> Path:
    """Create a temporary plugin-root tree with a dummy ODOO-AI-ETHOS.md and the hook.

    Returns the path to the temp hook (ensure-ethos-import.sh inside the temp tree).
    """
    temp_plugin = tmp_path / "plugin_root"
    temp_plugin.mkdir(parents=True, exist_ok=True)
    (temp_plugin / "hooks").mkdir(exist_ok=True)
    # Place a dummy ODOO-AI-ETHOS.md at the plugin root.
    (temp_plugin / "ODOO-AI-ETHOS.md").write_text(ethos_content, encoding="utf-8")
    # Copy the real hook into the temp plugin's hooks dir so BASH_SOURCE resolves correctly.
    temp_hook = temp_plugin / "hooks" / "ensure-ethos-import.sh"
    shutil.copy2(str(HOOK), str(temp_hook))
    return temp_hook


def _run(hook: Path, cfg_dir: Path, env_extra: dict | None = None) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["CLAUDE_CONFIG_DIR"] = str(cfg_dir)
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        ["bash", str(hook)],
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=60,
    )


def _read_md(cfg_dir: Path) -> str:
    return (cfg_dir / "CLAUDE.md").read_text(encoding="utf-8")


def _lines(cfg_dir: Path) -> list[str]:
    return _read_md(cfg_dir).splitlines()


def _assert_exactly_one_block(text: str) -> None:
    """Assert exactly one well-formed BEGIN/import/END block is present."""
    assert text.count(_BEGIN) == 1, f"expected exactly 1 BEGIN, got {text.count(_BEGIN)}"
    assert text.count(_END) == 1, f"expected exactly 1 END, got {text.count(_END)}"
    lines = text.splitlines()
    begin_idx = next((i for i, l in enumerate(lines) if l == _BEGIN), None)
    end_idx = next((i for i, l in enumerate(lines) if l == _END), None)
    import_idx = next((i for i, l in enumerate(lines) if re.match(r"^@/.*/ODOO-AI-ETHOS\.md$", l)), None)
    assert begin_idx is not None, "BEGIN not found"
    assert end_idx is not None, "END not found"
    assert import_idx is not None, "import line not found"
    assert begin_idx < import_idx < end_idx, (
        f"block structure wrong: BEGIN={begin_idx} import={import_idx} END={end_idx}"
    )


# ---------------------------------------------------------------------------
# First run
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("seed", ["", None], ids=["empty-claude-md", "no-claude-md"])
def test_the_first_run_writes_one_block_that_imports_the_ethos_file_by_absolute_path(tmp_path, seed):
    hook = _make_temp_plugin(tmp_path)
    cfg = tmp_path / "cfg"
    cfg.mkdir()
    if seed is not None:
        (cfg / "CLAUDE.md").write_text(seed, encoding="utf-8")

    r = _run(hook, cfg)
    assert r.returncode == 0, f"hook must exit 0; stderr={r.stderr}"
    text = _read_md(cfg)
    _assert_exactly_one_block(text)
    assert text == _block(hook)


# ---------------------------------------------------------------------------
# Idempotency
# ---------------------------------------------------------------------------


def test_idempotent_second_run_leaves_file_unchanged(tmp_path):
    hook = _make_temp_plugin(tmp_path)
    cfg = tmp_path / "cfg"
    cfg.mkdir()

    _run(hook, cfg)
    first_content = _read_md(cfg)

    r2 = _run(hook, cfg)
    assert r2.returncode == 0, f"second run must exit 0; stderr={r2.stderr}"
    assert _read_md(cfg) == first_content, "second run mutated the file (not idempotent)"


# ---------------------------------------------------------------------------
# Self-heal: a stale or malformed block
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("seed,survivors", [
    (f"{_BEGIN}\n@/old/path/somewhere/ODOO-AI-ETHOS.md\n{_END}\n", []),
    (f"# My personal config\n{_BEGIN}\n# user wrote this thinking it was safe\n", ["# My personal config"]),
    (f"# Pre-existing user content\n{_END}\nsome content\n{_BEGIN}\n", ["# Pre-existing user content"]),
], ids=["stale-path", "begin-without-end", "end-before-begin"])
def test_a_stale_or_malformed_block_is_repaired_to_one_block_once(tmp_path, seed, survivors):
    hook = _make_temp_plugin(tmp_path)
    cfg = tmp_path / "cfg"
    cfg.mkdir()
    (cfg / "CLAUDE.md").write_text(seed, encoding="utf-8")

    r = _run(hook, cfg)
    assert r.returncode == 0, f"hook must exit 0; stderr={r.stderr}"
    text = _read_md(cfg)
    _assert_exactly_one_block(text)
    assert _block(hook) in text and "/old/path/" not in text
    for line in survivors:
        assert line in text, f"user content lost: {line}"
    assert r.stdout == "", f"a repair is not a first add, nothing is bridged: {r.stdout!r}"

    r2 = _run(hook, cfg)
    assert r2.returncode == 0
    assert _read_md(cfg) == text, "the run after the repair is not byte-identical"


# ---------------------------------------------------------------------------
# Opt-out (dedicated var ODOO_AI_NO_ETHOS_IMPORT)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("seed", [None, "# My personal config\n"], ids=["no-claude-md", "existing-claude-md"])
def test_the_opt_out_neither_creates_nor_changes_claude_md(tmp_path, seed):
    hook = _make_temp_plugin(tmp_path)
    cfg = tmp_path / "cfg"
    cfg.mkdir()
    md = cfg / "CLAUDE.md"
    if seed is not None:
        md.write_text(seed, encoding="utf-8")

    r = _run(hook, cfg, {"ODOO_AI_NO_ETHOS_IMPORT": "1"})
    assert r.returncode == 0, f"opt-out must exit 0; stderr={r.stderr}"
    assert (md.read_text(encoding="utf-8") if md.exists() else None) == seed


def test_old_auto_perms_var_does_not_suppress_ethos(tmp_path):
    """ODOO_AI_NO_AUTO_PERMS=1 does not suppress the ETHOS import.

    Opting out of browser permissions must not silently lose ETHOS loading.
    """
    hook = _make_temp_plugin(tmp_path)
    cfg = tmp_path / "cfg"
    cfg.mkdir()

    # ODOO_AI_NO_AUTO_PERMS=1 but no ODOO_AI_NO_ETHOS_IMPORT -> should still write block.
    r = _run(hook, cfg, {"ODOO_AI_NO_AUTO_PERMS": "1"})
    assert r.returncode == 0, f"hook must exit 0; stderr={r.stderr}"
    assert (cfg / "CLAUDE.md").exists(), "CLAUDE.md not created despite no ETHOS opt-out"
    assert _BEGIN in _read_md(cfg), "ETHOS block not written despite no ETHOS opt-out"


# ---------------------------------------------------------------------------
# Bridge: additionalContext only on first add
# ---------------------------------------------------------------------------


def test_bridge_emitted_only_on_first_add(tmp_path):
    hook = _make_temp_plugin(tmp_path, ethos_content="# ETHOS content\nBoil the Ocean\n")
    cfg = tmp_path / "cfg"
    cfg.mkdir()

    # First run: bridge should appear on stdout (jq path) OR stderr (fallback).
    r1 = _run(hook, cfg)
    assert r1.returncode == 0
    assert "Boil the Ocean" in r1.stdout + r1.stderr, "the ethos text is not bridged on the first add"

    # Second run: stdout must be empty (no re-bridge); "Boil the Ocean" not in stdout or stderr
    # (only the one-line status echo is on stderr, not the full ETHOS content).
    r2 = _run(hook, cfg)
    assert r2.returncode == 0
    assert r2.stdout == "", f"stdout not empty on second run (re-bridge?): {r2.stdout!r}"
    assert "Boil the Ocean" not in r2.stdout, "bridge content re-emitted on stdout on second run"
    assert "Boil the Ocean" not in r2.stderr, "bridge content re-emitted on stderr on second run"


# ---------------------------------------------------------------------------
# jq-absent fallback
# ---------------------------------------------------------------------------


def test_without_jq_the_block_is_written_and_the_ethos_text_goes_to_stderr(tmp_path, path_farm):
    hook = _make_temp_plugin(tmp_path)
    cfg = tmp_path / "cfg"
    cfg.mkdir()

    r = _run(hook, cfg, {"PATH": farm_path(path_farm(drop=("jq",)))})
    assert r.returncode == 0, f"hook must exit 0 without jq; stderr={r.stderr}"
    assert _read_md(cfg) == _block(hook)
    assert r.stdout == "" and "Boil the Ocean" in r.stderr


# ---------------------------------------------------------------------------
# Marketplace root vs dev root: a dev checkout must not hijack the global import
# ---------------------------------------------------------------------------


def _make_marketplace_plugin(cfg: Path) -> Path:
    """Plugin tree placed under <cfg>/plugins/, i.e. a marketplace-installed root."""
    root = cfg / "plugins" / "cache" / "mkt" / "odoo-ai-agents" / "1.0.0"
    (root / "hooks").mkdir(parents=True)
    (root / "ODOO-AI-ETHOS.md").write_text("# ETHOS market\n", encoding="utf-8")
    shutil.copy2(str(HOOK), str(root / "hooks" / "ensure-ethos-import.sh"))
    return root / "hooks" / "ensure-ethos-import.sh"


def _seed(cfg: Path, target: Path) -> str:
    seed = f"# mine\n\n{_BEGIN}\n@{target}\n{_END}\n"
    (cfg / "CLAUDE.md").write_text(seed, encoding="utf-8")
    return seed


def test_dev_root_keeps_existing_valid_marketplace_import(tmp_path):
    cfg = tmp_path / "cfg"
    cfg.mkdir()
    market_hook = _make_marketplace_plugin(cfg)
    market_ethos = market_hook.parent.parent / "ODOO-AI-ETHOS.md"
    seed = _seed(cfg, market_ethos)
    dev_hook = _make_temp_plugin(tmp_path)  # outside <cfg>/plugins -> dev checkout

    r = _run(dev_hook, cfg)
    assert r.returncode == 0, r.stderr
    assert _read_md(cfg) == seed, "dev checkout rewrote a valid existing import"
    assert r.stdout == ""


def test_dev_root_heals_block_whose_target_is_missing(tmp_path):
    cfg = tmp_path / "cfg"
    cfg.mkdir()
    _seed(cfg, tmp_path / "gone" / "ODOO-AI-ETHOS.md")
    dev_hook = _make_temp_plugin(tmp_path)

    r = _run(dev_hook, cfg)
    assert r.returncode == 0, r.stderr
    text = _read_md(cfg)
    _assert_exactly_one_block(text)
    assert f"@{dev_hook.parent.parent.resolve()}/ODOO-AI-ETHOS.md" in text
    assert "/gone/" not in text


def test_marketplace_root_replaces_dev_path(tmp_path):
    cfg = tmp_path / "cfg"
    cfg.mkdir()
    dev_hook = _make_temp_plugin(tmp_path)
    _seed(cfg, dev_hook.parent.parent / "ODOO-AI-ETHOS.md")  # dev target exists
    market_hook = _make_marketplace_plugin(cfg)

    r = _run(market_hook, cfg)
    assert r.returncode == 0, r.stderr
    text = _read_md(cfg)
    _assert_exactly_one_block(text)
    assert f"@{market_hook.parent.parent.resolve()}/ODOO-AI-ETHOS.md" in text
    assert "plugin_root" not in text


def test_dev_root_malformed_block_keeps_valid_existing_target(tmp_path):
    cfg = tmp_path / "cfg"
    cfg.mkdir()
    market_ethos = _make_marketplace_plugin(cfg).parent.parent / "ODOO-AI-ETHOS.md"
    (cfg / "CLAUDE.md").write_text(f"{_BEGIN}\n@{market_ethos}\n", encoding="utf-8")  # lone BEGIN
    dev_hook = _make_temp_plugin(tmp_path)

    r = _run(dev_hook, cfg)
    assert r.returncode == 0, r.stderr
    text = _read_md(cfg)
    _assert_exactly_one_block(text)
    assert f"@{market_ethos}" in text and "plugin_root" not in text


# ---------------------------------------------------------------------------
# Many sessions starting at the same moment
# ---------------------------------------------------------------------------

_SESSIONS = 8
_TRIALS = 30

# Two user lines around which a session start must not move, drop or add a byte.
_ABOVE = "# my own note\n@/home/me/vault/SHARED.md\n\n"
_BELOW = "\n## Rules of mine\nkeep this line\n"


def _plugin_version(cfg: Path, version: str) -> Path:
    """An installed (marketplace) copy of the plugin at `version`; returns its hook."""
    root = cfg / "plugins" / "cache" / "m" / "odoo-ai-agents" / version
    (root / "hooks").mkdir(parents=True)
    (root / "ODOO-AI-ETHOS.md").write_text(f"# ETHOS {version}\n", encoding="utf-8")
    shutil.copy2(str(HOOK), str(root / "hooks" / HOOK.name))
    return root / "hooks" / HOOK.name


def _block(hook: Path) -> str:
    return f"{_BEGIN}\n@{hook.parent.parent.resolve()}/ODOO-AI-ETHOS.md\n{_END}\n"


# `cp` is how a run reads CLAUDE.md into its snapshot. This stand-in does the real copy, then holds
# each run at its first read until every run has read, so all of them hold the same old content
# before any of them publishes: they overlap on every machine, however the scheduler starts them.
_CP_RENDEZVOUS = """
"$REAL_CP" "$@" || exit 1
[ -e "$MEET/$PPID" ] && exit 0
: > "$MEET/$PPID"
polls=0
while [ "$(ls "$MEET" | wc -l)" -lt "$SESSIONS" ] && [ ! -e "$MEET.alone" ]; do
  polls=$((polls + 1))
  if [ "$polls" -gt 400 ]; then : > "$MEET.alone"; fi
  sleep 0.05
done
exit 0
"""


def _start_together(hook: Path, cfg: Path, env_extra: dict | None = None) -> None:
    env = dict(os.environ, CLAUDE_CONFIG_DIR=str(cfg), **(env_extra or {}))
    env.pop("ODOO_AI_NO_ETHOS_IMPORT", None)
    procs = [
        subprocess.Popen(["bash", str(hook)], env=env, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(_SESSIONS)
    ]
    assert [p.wait(timeout=60) for p in procs] == [0] * _SESSIONS


def _start_overlapping(hook: Path, cfg: Path) -> None:
    """Start the runs so that all of them have read CLAUDE.md before any of them replaces it."""
    stubs = cfg.parent / "rendezvous-bin"
    write_stub(stubs / "cp", _CP_RENDEZVOUS)
    meet = cfg.parent / "rendezvous"
    meet.mkdir()
    _start_together(hook, cfg, {"PATH": farm_path(os.environ["PATH"], stubs), "MEET": str(meet),
                                "REAL_CP": shutil.which("cp"), "SESSIONS": str(_SESSIONS)})
    met = len(list(meet.iterdir()))
    assert met == _SESSIONS and not Path(str(meet) + ".alone").exists(), (
        f"{met} of {_SESSIONS} runs read CLAUDE.md, and they did not all hold it at once, so they "
        "were not run against each other")


def _bad_trials(hook: Path, md: Path, cfg: Path, seed: str, expected: str) -> list[str]:
    """Run the concurrent start from `seed`, first with the overlap forced, then `_TRIALS` times
    free-running (a read that lands inside another run's write); return the differing outcomes."""
    bad = []
    for start in [_start_overlapping] + [_start_together] * _TRIALS:
        md.write_text(seed, encoding="utf-8")
        start(hook, cfg)
        got = md.read_text(encoding="utf-8")
        if got != expected:
            bad.append(got)
    return bad


def _assert_no_leftovers(directory: Path) -> None:
    assert sorted(p.name for p in directory.iterdir() if p.name.startswith("CLAUDE.md")) == ["CLAUDE.md"]


def test_concurrent_starts_on_a_stale_import_keep_every_user_line(tmp_path):
    cfg = tmp_path / "cfg"
    old = _plugin_version(cfg, "8.19.1")
    new = _plugin_version(cfg, "8.20.1")
    md = cfg / "CLAUDE.md"

    bad = _bad_trials(new, md, cfg, _ABOVE + _block(old) + _BELOW, _ABOVE + _block(new) + _BELOW)

    assert not bad, f"{len(bad)} trials damaged CLAUDE.md, first:\n{bad[0]!r}"
    _assert_no_leftovers(cfg)


def test_concurrent_first_installs_add_one_block(tmp_path):
    cfg = tmp_path / "cfg"
    new = _plugin_version(cfg, "8.20.1")
    md = cfg / "CLAUDE.md"

    bad = _bad_trials(new, md, cfg, _ABOVE, _ABOVE + "\n" + _block(new))

    assert not bad, f"{len(bad)} trials damaged CLAUDE.md, first:\n{bad[0]!r}"
    _assert_no_leftovers(cfg)


def test_concurrent_starts_repair_a_malformed_block_once(tmp_path):
    cfg = tmp_path / "cfg"
    new = _plugin_version(cfg, "8.20.1")
    md = cfg / "CLAUDE.md"

    bad = _bad_trials(new, md, cfg, f"{_ABOVE}{_BEGIN}\nmine too\n", f"{_ABOVE}mine too\n\n{_block(new)}")

    assert not bad, f"{len(bad)} trials damaged CLAUDE.md, first:\n{bad[0]!r}"
    _assert_no_leftovers(cfg)


def test_concurrent_starts_write_through_a_symlinked_claude_md(tmp_path):
    cfg = tmp_path / "cfg"
    old = _plugin_version(cfg, "8.19.1")
    new = _plugin_version(cfg, "8.20.1")
    real_dir = tmp_path / "dotfiles"
    real_dir.mkdir()
    real = real_dir / "CLAUDE.md"
    real.write_text("", encoding="utf-8")
    real.chmod(0o640)
    md = cfg / "CLAUDE.md"
    (cfg / "link").symlink_to(os.path.join("..", "dotfiles", "CLAUDE.md"))  # relative hop
    md.symlink_to("link")

    bad = _bad_trials(new, md, cfg, _ABOVE + _block(old), _ABOVE + _block(new))

    assert not bad, f"{len(bad)} trials damaged CLAUDE.md, first:\n{bad[0]!r}"
    assert md.is_symlink() and (cfg / "link").is_symlink(), "the symlink chain was replaced"
    assert real.stat().st_mode & 0o777 == 0o640, "the file mode changed"
    _assert_no_leftovers(real_dir)


# ---------------------------------------------------------------------------
# A rewrite keeps the file byte for byte, and survives failure and interruption
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("seed_below", ["\nlast line without newline", "\ncaf\udce9 latin-1\r\n"])
def test_update_changes_only_the_managed_block(tmp_path, seed_below):
    cfg = tmp_path / "cfg"
    old = _plugin_version(cfg, "8.19.1")
    new = _plugin_version(cfg, "8.20.1")
    md = cfg / "CLAUDE.md"
    encode = lambda text: text.encode("utf-8", "surrogateescape")  # noqa: E731
    md.write_bytes(encode(_ABOVE + _block(old) + seed_below))

    assert _run(new, cfg).returncode == 0
    assert md.read_bytes() == encode(_ABOVE + _block(new) + seed_below)


@pytest.mark.parametrize("seed", [
    "caf\udce9 latin-1\n" + _BEGIN + "\nkept\n",
    "I quote `" + _END + "` in a note\n",
])
def test_repair_and_quoted_markers_keep_user_bytes(tmp_path, seed):
    cfg = tmp_path / "cfg"
    new = _plugin_version(cfg, "8.20.1")
    md = cfg / "CLAUDE.md"
    md.write_bytes(seed.encode("utf-8", "surrogateescape"))

    assert _run(new, cfg, {"LC_ALL": "C.UTF-8"}).returncode == 0
    once = md.read_bytes()
    assert _run(new, cfg, {"LC_ALL": "C.UTF-8"}).returncode == 0

    user = [ln for ln in seed.encode("utf-8", "surrogateescape").split(b"\n") if ln != _BEGIN.encode()]
    assert once.split(b"\n")[:len(user) - 1] == user[:-1]
    assert once.count(f"\n{_block(new)}".encode()) == 1
    assert md.read_bytes() == once, "a second start rewrote the file"


def _stub(directory: Path, name: str, body: str) -> str:
    """Shadow the command `name` for the hook; returns the PATH value to run it with."""
    directory.mkdir(exist_ok=True)
    stub = directory / name
    stub.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
    stub.chmod(0o755)
    return f"{directory}{os.pathsep}{os.environ['PATH']}"


@pytest.mark.parametrize("command", ["mv", "head", "cp"])
def test_a_failing_step_leaves_the_file_untouched(tmp_path, command):
    cfg = tmp_path / "cfg"
    old = _plugin_version(cfg, "8.19.1")
    new = _plugin_version(cfg, "8.20.1")
    md = cfg / "CLAUDE.md"
    seed = _ABOVE + _block(old) + _BELOW
    md.write_text(seed, encoding="utf-8")

    r = _run(new, cfg, {"PATH": _stub(tmp_path / "bin", command, "exit 1")})

    assert r.returncode == 0, r.stderr
    assert md.read_text(encoding="utf-8") == seed
    _assert_no_leftovers(cfg)


def test_a_killed_run_is_cleaned_up_by_the_next_one(tmp_path):
    cfg = tmp_path / "cfg"
    old = _plugin_version(cfg, "8.19.1")
    new = _plugin_version(cfg, "8.20.1")
    md = cfg / "CLAUDE.md"
    seed = _ABOVE + _block(old) + _BELOW
    md.write_text(seed, encoding="utf-8")

    # SIGKILL the hook at the moment it publishes: no trap can run.
    killed = _run(new, cfg, {"PATH": _stub(tmp_path / "bin", "mv", "kill -9 $PPID")})
    assert killed.returncode == -9, killed.stderr
    assert md.read_text(encoding="utf-8") == seed

    assert _run(new, cfg).returncode == 0
    assert md.read_text(encoding="utf-8") == _ABOVE + _block(new) + _BELOW
    _assert_no_leftovers(cfg)


def test_an_edit_made_while_the_hook_works_is_kept(tmp_path):
    cfg = tmp_path / "cfg"
    old = _plugin_version(cfg, "8.19.1")
    new = _plugin_version(cfg, "8.20.1")
    md = cfg / "CLAUDE.md"
    md.write_text(_ABOVE + _block(old), encoding="utf-8")
    flag = tmp_path / "edited"
    # The hook compares the file with what it read just before publishing: edit it there, once.
    path = _stub(tmp_path / "bin", "cmp",
                 f'[ -e "{flag}" ] || {{ : > "{flag}"; echo "added meanwhile" >> "{md}"; }}\n'
                 f'exec {shutil.which("cmp")} "$@"')

    assert _run(new, cfg, {"PATH": path}).returncode == 0
    assert flag.exists(), "the simulated edit never happened"
    assert md.read_text(encoding="utf-8") == _ABOVE + _block(new) + "added meanwhile\n"
