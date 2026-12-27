"""Nothing in `requirements.txt` is installed on a user's machine, so what `odoo-ai-agents` ships
under `hooks/` and `scripts/` imports the standard library, and handles any other package being
absent.

A third-party import is handled when
- it stands in a `try` whose handler catches the failed import, or under `if find_spec("<pkg>")`; or
- it is made inside a function of a file that asks for that package: a `try` as above opening with
  its import, or `find_spec` / `require_module` naming it.
Python embedded in a shell file is held to the same rule line by line: an import is handled when the
program is nothing but that import (its exit status is the answer) or it opens a `try:` block.
"""
from __future__ import annotations

import ast
import re
import sys
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "odoo-ai-agents"
SHIPPED = sorted(path for part in ("hooks", "scripts") for path in (PLUGIN / part).rglob("*")
                 if path.suffix in (".py", ".sh"))
# The modules the shipped files are to each other.
LOCAL = {path.stem for path in SHIPPED if path.suffix == ".py"} | {
    path.parent.name for path in SHIPPED if path.name == "__init__.py"}

ABSENCE = {"ImportError", "ModuleNotFoundError", "Exception", "BaseException"}
PROBES = {"find_spec", "require_module"}


def _third_party(name: str) -> str | None:
    top = name.split(".")[0]
    return None if top in sys.stdlib_module_names or top in LOCAL else top


def _catches_absence(handler: ast.ExceptHandler) -> bool:
    if handler.type is None:
        return True
    types = handler.type.elts if isinstance(handler.type, ast.Tuple) else [handler.type]
    return any(isinstance(node, ast.Name) and node.id in ABSENCE for node in types)


def _probed_name(node: ast.AST) -> str | None:
    """The package a `find_spec("x")` / `require_module("x", ...)` call asks for."""
    if not (isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant)):
        return None
    called = getattr(node.func, "attr", getattr(node.func, "id", None))
    return node.args[0].value if called in PROBES else None


def _imported(node: ast.Import | ast.ImportFrom) -> list[str]:
    """The modules an import statement names; a relative import names the file's own package."""
    if isinstance(node, ast.ImportFrom):
        return [] if node.level else [node.module]
    return [alias.name for alias in node.names]


def unhandled_python_imports(source: str) -> list[tuple[int, str]]:
    """(line, package) of every third-party import that fails the run when the package is absent."""
    found: list[tuple[int, str, bool, bool]] = []  # line, package, guarded, inside a function
    tree = ast.parse(source)
    asked = set(filter(None, map(_probed_name, ast.walk(tree))))

    def walk(node, guarded: frozenset, everything: bool, inside: bool):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for package in filter(None, map(_third_party, _imported(node))):
                found.append((node.lineno, package, everything or package in guarded, inside))
        if isinstance(node, ast.Try) or type(node).__name__ == "TryStar":
            caught = any(_catches_absence(h) for h in node.handlers)
            # A `try` opening with an import is there to learn whether the package is present.
            if caught and isinstance(node.body[0], (ast.Import, ast.ImportFrom)):
                asked.update(package for package in map(_third_party, _imported(node.body[0])) if package)
            for child in node.body:
                walk(child, guarded, everything or caught, inside)
            for child in [*node.handlers, *node.orelse, *node.finalbody]:
                walk(child, guarded, everything, inside)
            return
        if isinstance(node, ast.If):
            found_here = frozenset(filter(None, map(_probed_name, ast.walk(node.test))))
            for child in node.body:
                walk(child, guarded | found_here, everything, inside)
            for child in node.orelse:
                walk(child, guarded, everything, inside)
            return
        inside = inside or isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda))
        for child in ast.iter_child_nodes(node):
            walk(child, guarded, everything, inside)

    walk(tree, frozenset(), False, False)
    return [(line, package) for line, package, guarded, inside in found
            if not guarded and not (inside and package in asked)]


_NAMES = r"[A-Za-z_][\w.]*(?:\s+as\s+\w+)?"
_SHELL_IMPORT = re.compile(
    r"""(?:^\s*|;\s*|["']\s*)(?:from\s+([A-Za-z_][\w.]*)\s+import\b"""
    r"""|import\s+(%s(?:\s*,\s*%s)*)(?=\s*(?:;|["'#]|$)))""" % (_NAMES, _NAMES))
_BARE_PROBE = re.compile(r"""-c\s+(["'])\s*import\s+[\w.]+\s*\1""")


def unhandled_shell_imports(source: str) -> list[tuple[int, str]]:
    found, previous = [], ""
    for number, line in enumerate(source.splitlines(), 1):
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        if not (_BARE_PROBE.search(line) or previous == "try:"):
            for match in _SHELL_IMPORT.finditer(line):
                names = [match.group(1)] if match.group(1) else [
                    part.split()[0] for part in match.group(2).split(",")]
                found += [(number, package) for package in filter(None, map(_third_party, names))]
        previous = stripped or previous
    return found


def test_shipped_files_handle_every_third_party_package_being_absent():
    checks = {".py": unhandled_python_imports, ".sh": unhandled_shell_imports}
    scanned = {path.relative_to(PLUGIN).parts[0] + path.suffix for path in SHIPPED}
    assert {"hooks.sh", "hooks.py", "scripts.sh", "scripts.py"} <= scanned, scanned
    unhandled = [
        "%s:%d %s" % (path.relative_to(PLUGIN), line, package)
        for path in SHIPPED
        for line, package in checks[path.suffix](path.read_text(encoding="utf-8"))
    ]
    assert unhandled == []


@pytest.mark.parametrize("source, unhandled", [
    ("import yaml", ["yaml"]),
    ("from yaml import safe_load", ["yaml"]),
    ("import json, sys\nfrom pathlib import Path", []),
    ("def f():\n    import yaml", ["yaml"]),
    ("try:\n    import yaml\nexcept ImportError:\n    yaml = None", []),
    ("try:\n    import yaml\nexcept OSError:\n    pass", ["yaml"]),
    ("try:\n    pass\nexcept Exception:\n    import yaml", ["yaml"]),
    ("if find_spec('yaml') is not None:\n    import yaml", []),
    ("def f():\n    require_module('yaml', 'why')\ndef g():\n    import yaml", []),
    ("def f():\n    require_module('babel', 'why')\ndef g():\n    import yaml", ["yaml"]),
    # A `try` around other work that happens to import does not ask for the package.
    ("def f():\n    try:\n        run()\n        import yaml\n    except Exception:\n        pass\n"
     "def g():\n    import yaml", ["yaml"]),
    ("def has():\n    try:\n        import yaml\n    except Exception:\n        return False\n"
     "def g():\n    import yaml", []),
    # A package the file handles lazily still may not be imported as the file loads.
    ("try:\n    import yaml\nexcept ImportError:\n    pass\nimport yaml", ["yaml"]),
])
def test_the_python_rule(source, unhandled):
    assert [package for _line, package in unhandled_python_imports(source)] == unhandled


@pytest.mark.parametrize("source, unhandled", [
    ("python3 - <<'PY'\nimport json, yaml\nPY", ["yaml"]),
    ("""python3 -c 'import sys; import yaml'""", ["yaml"]),
    ("""python3 -c "from yaml import safe_load; print(1)" """, ["yaml"]),
    ("""has_yaml() { python3 -c "import yaml" 2>/dev/null; }""", []),
    (textwrap.dedent("""\
        python3 - <<'PY'
        try:
            import yaml
        except ImportError:
            yaml = None
        PY"""), []),
    ("# then `import yaml`\necho 'import the module first'", []),
])
def test_the_embedded_python_rule(source, unhandled):
    assert [package for _line, package in unhandled_shell_imports(source)] == unhandled
