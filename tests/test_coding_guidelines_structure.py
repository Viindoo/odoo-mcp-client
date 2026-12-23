"""Structure of the per-series coding guidelines and of the indexes that point into them.

An agent reads `<series>/INDEX.md` § By file type before it writes a file, then opens exactly the
file and the section a row names. The rows are only worth following while they resolve, so this
test holds the structure: which files exist, which headings a `§` pointer names, which long files
carry a Contents line. It never reads the wording of prose.

Data-driven: the series are the directories present under `skills/_shared/coding_guidelines/`
(a directory named like a series), so a new series needs no edit here.

Run: python -m pytest tests/test_coding_guidelines_structure.py -v
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
PLUGIN = REPO_ROOT / "plugins" / "odoo-ai-agents"
GUIDELINES = PLUGIN / "skills" / "_shared" / "coding_guidelines"
ROOT_INDEX = GUIDELINES / "INDEX.md"

LONG_FILE_LINES = 100
CONTENTS_WINDOW = 15  # the Contents line sits shortly after the `# title`
PLUGIN_ROOT_PREFIX = "${CLAUDE_PLUGIN_ROOT}/"

SERIES = sorted(
    (p for p in GUIDELINES.iterdir() if p.is_dir() and re.fullmatch(r"\d+\.\d+", p.name)),
    key=lambda p: tuple(int(x) for x in p.name.split(".")),
)

# A `.md` path as written in a cell: optional `${CLAUDE_PLUGIN_ROOT}/` or `../` lead, no `<` slot.
PATH_RE = re.compile(r"(?<![\w/>.\-])((?:\$\{CLAUDE_PLUGIN_ROOT\}/|(?:\.\./)+)?[A-Za-z0-9_\-]+(?:/[A-Za-z0-9_.\-]+)*\.md)")
POINTER_RE = re.compile(r"§\s*([^,;|()]+)")
FENCE_RE = re.compile(r"^\s*(```|~~~)")


# --- parsing helpers ------------------------------------------------------------------------------

def _lines_outside_fences(text: str) -> list[str]:
    out, fenced = [], False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            fenced = not fenced
            continue
        if not fenced:
            out.append(line)
    return out


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("`", "")).strip()


def headings(path: Path, levels: str = "#{1,6}") -> list[str]:
    """Headings of a Markdown file, backticks removed; headings inside code fences are not headings."""
    found = []
    for line in _lines_outside_fences(path.read_text(encoding="utf-8")):
        m = re.match(rf"^({levels})\s+(.+?)\s*#*\s*$", line)
        if m:
            found.append(_clean(m.group(2)))
    return found


def table_cells(lines: list[str], section: str | None) -> list[str]:
    """Cells of every table row (separator and header rows included - they name no path).

    `section` limits the scan to the body of the heading containing that text; None scans the file."""
    cells, in_section = [], section is None
    for line in lines:
        if re.match(r"^#{1,6}\s", line):
            in_section = section is None or section.lower() in line.lower()
            continue
        if in_section and line.lstrip().startswith("|"):
            cells.extend(c.strip() for c in line.strip().strip("|").split("|"))
    return cells


def by_file_type_cells(index: Path) -> list[str]:
    return table_cells(_lines_outside_fences(index.read_text(encoding="utf-8")), "By file type")


def references(cell: str) -> list[tuple[str, list[str]]]:
    """[(path as written, [pointer, ...])] for every `.md` path in one cell.

    Backticks are removed first. The pointers of a path are the `§ name` items between it and the
    next path; a pointer ends at `,` `;` `|` `(` `)` or the end of the cell."""
    text = cell.replace("`", "")
    matches = list(PATH_RE.finditer(text))
    out = []
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        tail = text[m.end():end]
        pointers = []
        if tail.lstrip().startswith("§"):
            pointers = [_clean(p) for p in POINTER_RE.findall(tail)]
        out.append((m.group(1), pointers))
    return out


def resolve(path: str, base: Path) -> Path:
    """Where a path written in a cell points.

    `${CLAUDE_PLUGIN_ROOT}/x` is under the plugin root; `../x` and `a/b` are relative to `base`;
    a bare name is a file of `base`, else a snippet (an index may name a snippet by its bare name)."""
    if path.startswith(PLUGIN_ROOT_PREFIX):
        return PLUGIN / path[len(PLUGIN_ROOT_PREFIX):]
    if "/" in path:
        return (base / path).resolve()
    local = base / path
    return local if local.exists() else PLUGIN / "snippets" / path


def pointer_matches(pointer: str, heads: list[str]) -> bool:
    return any(h.startswith(pointer) for h in heads)


def resolve_findings(index: Path, base: Path, cells: list[str]) -> tuple[list[str], list[str]]:
    """(missing-file findings, missing-heading findings) for the cells of one index."""
    missing_files, missing_heads = [], []
    for cell in cells:
        for path, pointers in references(cell):
            target = resolve(path, base)
            if not target.is_file():
                missing_files.append(f"{index.relative_to(PLUGIN)}: '{path}' does not exist")
                continue
            heads = headings(target)
            for pointer in pointers:
                if not pointer_matches(pointer, heads):
                    missing_heads.append(
                        f"{index.relative_to(PLUGIN)}: '{path}' has no heading starting '{pointer}'")
    return missing_files, missing_heads


def cited_with_section(series_dir: Path) -> set[Path]:
    """Files of the series directory that a cell of its INDEX cites with a `§` pointer."""
    cited = set()
    for cell in by_file_type_cells(series_dir / "INDEX.md"):
        for path, pointers in references(cell):
            target = resolve(path, series_dir)
            if pointers and target.is_file() and target.parent == series_dir.resolve():
                cited.add(target)
    return cited


# --- the tests ------------------------------------------------------------------------------------

def test_series_directories_are_discovered():
    assert SERIES, f"no series directory under {GUIDELINES}"


@pytest.mark.parametrize("series", SERIES, ids=lambda p: p.name)
def test_every_series_index_has_a_by_file_type_table(series):
    index = series / "INDEX.md"
    assert index.is_file(), f"{index.relative_to(PLUGIN)} is missing"
    assert any(references(c) for c in by_file_type_cells(index)), (
        f"{index.relative_to(PLUGIN)} has no 'By file type' table naming a file")


def test_every_series_directory_holds_the_same_file_names():
    sets = {p.name: {f.name for f in p.iterdir() if f.is_file()} for p in SERIES}
    union = set().union(*sets.values())
    diffs = [f"{name}: lacks {sorted(union - names)}" for name, names in sets.items() if names != union]
    assert not diffs, "series directories differ in their file names: " + "; ".join(diffs)


@pytest.mark.parametrize("series", SERIES, ids=lambda p: p.name)
def test_every_md_path_in_a_by_file_type_cell_resolves_to_a_file(series):
    missing, _ = resolve_findings(series / "INDEX.md", series, by_file_type_cells(series / "INDEX.md"))
    assert not missing, "\n".join(missing)


def test_every_md_path_in_the_root_index_tables_resolves_to_a_file():
    cells = table_cells(_lines_outside_fences(ROOT_INDEX.read_text(encoding="utf-8")), None)
    missing, _ = resolve_findings(ROOT_INDEX, GUIDELINES, cells)
    assert not missing, "\n".join(missing)


@pytest.mark.parametrize("series", SERIES, ids=lambda p: p.name)
def test_every_section_pointer_in_a_by_file_type_cell_names_a_heading_of_its_file(series):
    _, missing = resolve_findings(series / "INDEX.md", series, by_file_type_cells(series / "INDEX.md"))
    assert not missing, "\n".join(missing)


def test_every_section_pointer_in_the_root_index_tables_names_a_heading_of_its_file():
    cells = table_cells(_lines_outside_fences(ROOT_INDEX.read_text(encoding="utf-8")), None)
    _, missing = resolve_findings(ROOT_INDEX, GUIDELINES, cells)
    assert not missing, "\n".join(missing)


@pytest.mark.parametrize("series", SERIES, ids=lambda p: p.name)
def test_a_long_file_cited_by_section_opens_with_a_contents_line_of_its_headings(series):
    problems = []
    for target in sorted(cited_with_section(series)):
        lines = target.read_text(encoding="utf-8").splitlines()
        if len(lines) <= LONG_FILE_LINES:
            continue
        rel = target.relative_to(PLUGIN)
        contents = next((_clean(line) for line in lines[:CONTENTS_WINDOW] if line.startswith("**Contents:**")), None)
        if contents is None:
            problems.append(f"{rel}: no '**Contents:**' line in its first {CONTENTS_WINDOW} lines")
            continue
        problems += [f"{rel}: the Contents line omits the heading '{h}'"
                     for h in headings(target, "##") if h not in contents]
    assert not problems, "\n".join(problems)
