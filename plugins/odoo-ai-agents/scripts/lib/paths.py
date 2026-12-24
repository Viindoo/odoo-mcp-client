"""paths.py - Python parity resolver for Tier-2 project-scoped .odoo-ai/ state
(Problem 3 - namespaced ~/.odoo-ai/, two-axis root). Full policy:
snippets/state-root-resolution.md (SSOT for the classification tables and the
mandatory resolve-capture-substitute prose protocol).

Mirrors scripts/lib/resolve_project_dir.sh EXACTLY - shell/Python parity is a
stated INVARIANT (tested in tests/test_project_dir_resolution.py: both
resolvers must return the identical path for the same repo/worktree). Any
change to the algorithm here MUST be mirrored there, and vice versa.

Two axes under one machine-global root $ODOO_AI_HOME (default $HOME/.odoo-ai,
same convention as allocator.py's _home()):

    SHARE   - $ODOO_AI_HOME/projects/<repo-key>/
              <repo-key> = sha256(realpath(git rev-parse --git-common-dir))[:12]
              SAME for every linked worktree of one repo; DIFFERENT across
              separate repos.
    ISOLATE - $ODOO_AI_HOME/projects/<repo-key>/worktrees/<wt-key>/
              <wt-key> = sha256(realpath(git rev-parse --show-toplevel))[:12]
              DISTINCT per worktree (including the principal checkout).
              A worktree whose checkout lives at the WORKTREE path below keys
              on its <name> instead, so its state dir is the parent of its src.
    WORKTREE - $ODOO_AI_HOME/projects/<repo-key>/worktrees/<name>/src
              where an agent-created git worktree is checked out. <name> is
              caller-chosen (branch slug): [A-Za-z0-9][A-Za-z0-9._-]{0,79}.

Explicit overrides ($ODOO_AI_PROJECT_DIR for SHARE, $ODOO_AI_WORKTREE_DIR for
ISOLATE) are honored verbatim (still created, never re-hashed).

Non-git fallback (C-9): NEVER hash bare os.getcwd() (cwd-unstable). Walk UP
from the cwd to the nearest project marker and hash ITS realpath. Marker
kinds, STRICT priority (C-2): `.odoo-ai-root` has GLOBAL priority - the walk
scans the WHOLE chain up to the filesystem root for it first; only when no
sentinel exists ANYWHERE does it fall back to the NEAREST directory
containing `__manifest__.py` (v10.0+) or `__openerp__.py` (v8.0-v9.0). Real
Odoo addons layouts nest a module descriptor under every module dir, so
"nearest marker of either kind" would mis-root from inside a module - the
sentinel exists precisely to override that. Outside git there is no separate
"worktree" concept, so the ISOLATE key degrades to the SAME marker key as the
SHARE key. Raises ProjectDirError (never silently keys on cwd) when NEITHER
marker is found.

CLI:
    python paths.py share      # prints the absolute SHARE dir
    python paths.py isolate    # prints the absolute ISOLATE dir
    python paths.py root       # prints the state root ($ODOO_AI_HOME), never created
"""

from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys

__all__ = ["ProjectDirError", "share_dir", "isolate_dir", "state_root"]


class ProjectDirError(RuntimeError):
    """Raised when neither git nor a project marker can resolve a project root -
    the caller must set $ODOO_AI_PROJECT_DIR / $ODOO_AI_WORKTREE_DIR explicitly
    rather than fall back to an unstable cwd-based key."""


# --------------------------------------------------------------------------- #
# internal helpers
# --------------------------------------------------------------------------- #
def _home() -> str:
    """${ODOO_AI_HOME:-$HOME/.odoo-ai}, trailing slashes fully normalised -
    mirrors allocator.py's `_home()` (same fix, same reason) and the shell
    convergence point (resolve_project_dir.sh's `_project_dir_home`,
    resolve_instances.sh's `_odoo_ai_global_instances`/`_odoo_ai_runtime_dir`) -
    all four are a stated PARITY INVARIANT. A doubled/tripled trailing slash on
    $ODOO_AI_HOME denotes the SAME directory as a single one (POSIX:
    "/a/b//" == "/a/b/" == "/a/b"), so it is collapsed HERE, at the source,
    exactly like share_dir/isolate_dir's override normalisation above - a bare
    `os.environ.get(...) or ...` (the prior form) left multi-slash input
    untouched, and `os.path.join` does not re-collapse it on every subsequent
    join, so an un-normalised $ODOO_AI_HOME with >=2 trailing slashes produced
    a DIFFERENT projects/<repo-key> string than resolve_project_dir.sh's
    (partially-stripping) shell chain - measured, see
    tests/test_project_dir_resolution.py's `odoo_ai_home` trailing-slash cases.
    An all-slashes $ODOO_AI_HOME (e.g. "/", "///") falls back to "/"."""
    override = os.environ.get("ODOO_AI_HOME")
    if override:
        return override.rstrip("/") or "/"
    return os.path.join(os.path.expanduser("~"), ".odoo-ai")


def _hash12(s: str) -> str:
    """First 12 hex chars of sha256(<raw bytes of s>) - no trailing newline,
    matching the shell resolver's `printf '%s' "$input" | sha256sum`."""
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:12]


def _git(args: list, cwd: str | None = None) -> str | None:
    """Run `git <args>` from `cwd` (default: the process cwd). Returns stripped
    stdout, or None on ANY failure (missing git binary, not a repo, ...) -
    mirrors the shell resolver's `2>/dev/null || fallback` swallow."""
    try:
        proc = subprocess.run(
            ["git", *args], cwd=cwd, capture_output=True, text=True, check=False
        )
    except FileNotFoundError:
        return None
    if proc.returncode != 0:
        return None
    out = proc.stdout.strip()
    return out or None


def _marker_root(start_dir: str) -> str | None:
    """Walk UP from start_dir. `.odoo-ai-root` has GLOBAL priority over a
    module descriptor (C-2, mirrors resolve_project_dir.sh's
    `_project_dir_marker_root`): scans the WHOLE chain for a sentinel first
    (returning the moment one is found); only if NO sentinel exists anywhere
    does it fall back to the NEAREST `__manifest__.py` (v10.0+) or
    `__openerp__.py` (v8.0-v9.0) dir recorded along the way. Returns None if
    the walk reaches the filesystem root with NEITHER marker found anywhere."""
    d = os.path.realpath(start_dir)
    nearest_manifest: str | None = None
    while True:
        if os.path.isfile(os.path.join(d, ".odoo-ai-root")):
            return d
        if nearest_manifest is None and (
            os.path.isfile(os.path.join(d, "__manifest__.py"))
            or os.path.isfile(os.path.join(d, "__openerp__.py"))
        ):
            nearest_manifest = d
        parent = os.path.dirname(d)
        if parent == d:
            return nearest_manifest
        d = parent


def _nongit_key(cwd: str | None = None) -> str | None:
    marker = _marker_root(cwd or os.getcwd())
    if marker is None:
        return None
    return _hash12(marker)


def _repo_source(cwd: str | None = None) -> str | None:
    """The path the repo-key is derived from: the real path of git's common dir, else the
    non-git marker root. None when neither exists."""
    common = _git(["rev-parse", "--git-common-dir"], cwd=cwd)
    if common is None:
        return _marker_root(cwd or os.getcwd())
    # `--git-common-dir` is CWD-RELATIVE from a main-checkout root/subdir (".git",
    # "../.git") and only absolute from some worktree layouts - anchor a relative
    # result on `cwd` (the directory git actually ran in), never on this process's
    # own os.getcwd(), which can differ once a caller passes an explicit `cwd`.
    if not os.path.isabs(common):
        common = os.path.join(cwd or os.getcwd(), common)
    return os.path.realpath(common)


SOURCE_RECORD = ".source-path"


def _record_source(share: str, source: str) -> None:
    """Record in SHARE dir `share` the path its key came from (file `.source-path`: the path and
    a newline). Mirrors resolve_project_dir.sh `_project_dir_record_source`: written only when
    absent or different, via a temp file and an atomic rename, best effort."""
    target = os.path.join(share, SOURCE_RECORD)
    try:
        with open(target, encoding="utf-8") as fh:
            if fh.read().rstrip("\n") == source:
                return
    except OSError:
        pass
    tmp = None
    try:
        tmp = os.path.join(share, "%s.tmp.%d.%s" % (SOURCE_RECORD, os.getpid(), os.urandom(4).hex()))
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(source + "\n")
        os.replace(tmp, target)
    except OSError:
        if tmp:
            try:
                os.unlink(tmp)
            except OSError:
                pass


_WORKTREE_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")


def _named_worktree_key(top: str, share: str | None) -> str | None:
    """`<name>` when `top` is `<share>/worktrees/<name>/src`, else None."""
    if not share:
        return None
    base = os.path.join(os.path.realpath(share), "worktrees")
    if os.path.basename(top) != "src":
        return None
    parent = os.path.dirname(top)
    if os.path.dirname(parent) != base:
        return None
    name = os.path.basename(parent)
    return name if _WORKTREE_NAME_RE.match(name) and ".." not in name else None


def _wt_key(cwd: str | None = None, share: str | None = None) -> str | None:
    top = _git(["rev-parse", "--show-toplevel"], cwd=cwd)
    if top is None:
        return _nongit_key(cwd)
    # --show-toplevel is documented-absolute, but anchor defensively for the
    # same reason as _repo_source above - keeps both helpers symmetric.
    if not os.path.isabs(top):
        top = os.path.join(cwd or os.getcwd(), top)
    top = os.path.realpath(top)
    named = _named_worktree_key(top, share)
    return named if named is not None else _hash12(top)


def _no_marker_message(var: str, root: str | None = None) -> str:
    """The refusal text. Names the directory the walk actually STARTED from -
    `root` when the caller passed one, else the cwd - so a caller resolving on
    behalf of another tree is told which tree had no marker."""
    start = root if root is not None else os.getcwd()
    return (
        "not inside a git repo and no project marker (__manifest__.py, "
        f"__openerp__.py, or .odoo-ai-root) found walking up from {start}. "
        f"Set ${var} to an explicit absolute path."
    )


# --------------------------------------------------------------------------- #
# public API
# --------------------------------------------------------------------------- #
def state_root() -> str:
    """The machine-global state root ($ODOO_AI_HOME, default ~/.odoo-ai), absolute and NOT
    created. The one resolver every caller that writes the root into a launch flag or a config
    file uses, so a shell-built path (Git Bash's /c/Users/...) never reaches a native reader."""
    return os.path.abspath(_home())


def share_dir(root: str | None = None, create: bool = True) -> str:
    """Return the absolute SHARE dir, creating it first. Honors an explicit
    $ODOO_AI_PROJECT_DIR override verbatim (still created, never re-hashed).

    `root` (optional): resolve as if the cwd were this directory. None = cwd,
    byte-identical to the pre-`root` behavior. Mirrors the shell's
    `resolve_project_dir.sh --root <abs-path> share`.

    `create=False` computes the same path without creating anything (a caller
    that only NAMES the directory, such as a hook's refusal message)."""
    override = os.environ.get("ODOO_AI_PROJECT_DIR")
    if override:
        # Strip ALL trailing "/" (a doubled/tripled trailing slash denotes the
        # SAME directory as a single one - POSIX: "/a/b//" == "/a/b/" ==
        # "/a/b" - so the state-dir key must canonicalize all of them
        # identically); an all-slashes input (e.g. "/", "///") falls back to
        # "/". PARITY INVARIANT: resolve_project_dir.sh's
        # `_project_dir_rstrip_slashes` + `[ -n ] || override="/"` mirrors this
        # exactly - `${var%/}` alone strips only ONE and would diverge here.
        d = override.rstrip("/") or "/"
        if create:
            os.makedirs(d, exist_ok=True)
        return d
    if root is not None and not os.path.isdir(root):
        raise ProjectDirError(f"resolve_project_dir: --root {root} is not a directory.")
    source = _repo_source(root)
    if source is None:
        raise ProjectDirError(_no_marker_message("ODOO_AI_PROJECT_DIR", root))
    d = os.path.join(_home(), "projects", _hash12(source))
    if create:
        os.makedirs(d, exist_ok=True)
        _record_source(d, source)
    return d


def isolate_dir(root: str | None = None, create: bool = True) -> str:
    """Return the absolute ISOLATE dir, creating it first. Honors an explicit
    $ODOO_AI_WORKTREE_DIR override verbatim. When unset, resolves the SHARE dir
    first (so an $ODOO_AI_PROJECT_DIR override is respected for the SHARE half
    of the path too) and nests <SHARE>/worktrees/<wt-key>/ under it.

    `root` (optional): as in share_dir - forwarded to BOTH halves.
    `create` (optional): as in share_dir - forwarded to BOTH halves."""
    override = os.environ.get("ODOO_AI_WORKTREE_DIR")
    if override:
        # Same full-rstrip + all-slashes fallback as share_dir above (parity
        # invariant with resolve_project_dir.sh's `_project_dir_rstrip_slashes`).
        d = override.rstrip("/") or "/"
        if create:
            os.makedirs(d, exist_ok=True)
        return d
    share = share_dir(root, create)
    key = _wt_key(root, share)
    if key is None:
        raise ProjectDirError(_no_marker_message("ODOO_AI_WORKTREE_DIR", root))
    d = os.path.join(share, "worktrees", key)
    if create:
        os.makedirs(d, exist_ok=True)
    return d


def worktree_src_dir(root: str | None, name: str, create: bool = True) -> str:
    """Return the absolute path where a git worktree named `name` is checked
    out: <SHARE>/worktrees/<name>/src. Creates the parent (the worktree's own
    ISOLATE dir) when `create`; never creates `src` itself - `git worktree add`
    does, and refuses a non-empty target."""
    if not _WORKTREE_NAME_RE.match(name or "") or ".." in name:
        raise ProjectDirError(
            "worktree name must match [A-Za-z0-9][A-Za-z0-9._-]{0,79}: %r" % (name,))
    share = share_dir(root, create)
    parent = os.path.join(share, "worktrees", name)
    if create:
        os.makedirs(parent, exist_ok=True)
    return os.path.join(parent, "src")


WORKSPACES = "workspaces"


def workspace_root(name: str, create: bool = True) -> str:
    """Return <state root>/workspaces/<name>, the root of work that has no repository. It carries
    a `.odoo-ai-root` sentinel, so `share_dir(root)` / `isolate_dir(root)` (and the shell's
    `resolve_project_dir.sh --root <this dir> share|isolate`) resolve it like any marked project:
    the same name gives the same state dir from any cwd and in any later session, two names give
    two dirs. `create=False` only names it."""
    if not _WORKTREE_NAME_RE.match(name or "") or ".." in name:
        raise ProjectDirError(
            "workspace name must match [A-Za-z0-9][A-Za-z0-9._-]{0,79}: %r" % (name,))
    d = os.path.join(state_root(), WORKSPACES, name)
    if create:
        os.makedirs(d, exist_ok=True)
        sentinel = os.path.join(d, ".odoo-ai-root")
        if not os.path.isfile(sentinel):
            with open(sentinel, "a"):
                pass
    return d


def workspace_dir(name: str, axis: str, create: bool = True) -> str:
    """The SHARE or ISOLATE state dir of workspace `name` (axis "share" | "isolate")."""
    root = workspace_root(name, create)
    if axis == "share":
        return share_dir(root, create)
    if axis == "isolate":
        return isolate_dir(root, create)
    raise ProjectDirError("a workspace has the axes share and isolate, not %r" % (axis,))


def list_workspaces() -> list:
    """The names of the existing workspaces, sorted."""
    base = os.path.join(state_root(), WORKSPACES)
    try:
        return sorted(e.name for e in os.scandir(base) if e.is_dir(follow_symlinks=False))
    except OSError:
        return []


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def _main(argv: list) -> int:
    root = None
    if argv[:1] == ["--root"]:
        if len(argv) < 2 or not argv[1]:
            print("paths.py: --root needs an absolute path", file=sys.stderr)
            return 2
        root, argv = argv[1], argv[2:]
    if argv == ["root"] and root is None:
        print(state_root())
        return 0
    usage = ("Usage: paths.py [--root <abs-path>] share|isolate | "
             "paths.py [--root <abs-path>] worktree <name> | paths.py root")
    if argv[:1] == ["worktree"]:
        if len(argv) != 2:
            print(usage, file=sys.stderr)
            return 2
        try:
            print(worktree_src_dir(root, argv[1]))
        except ProjectDirError as exc:
            print(f"paths.py: {exc}", file=sys.stderr)
            return 1
        return 0
    if len(argv) != 1 or argv[0] not in ("share", "isolate"):
        print(usage, file=sys.stderr)
        return 2
    try:
        print(share_dir(root) if argv[0] == "share" else isolate_dir(root))
    except ProjectDirError as exc:
        print(f"paths.py: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))
