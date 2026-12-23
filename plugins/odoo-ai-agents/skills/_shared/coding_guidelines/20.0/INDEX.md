> Source: official Odoo 20.0 coding guidelines - https://raw.githubusercontent.com/odoo/documentation/20.0/content/contributing/development/coding_guidelines.rst

# Odoo 20.0 Coding Guidelines

The guidelines apply to every new module and to all new development. For existing files:

- **Stable version.** The original style of the file supersedes these guidelines: never modify an
  existing file to apply them, and keep the diff minimal.
- **Master (development) version.** Apply them to existing code only where it is modified, or
  when most of the file is under revision; then make a **move** commit first and the feature
  change after it.

## By file type

Before the first line of a file type, read what its row names: a file named without `§` is read
whole, a file named with `§` only in the sections named (a long file opens with a Contents line).
A `VERSION RULES APPLIED` block cites the file and the section each rule came from. Paths without
a directory are in this directory; snippet paths are under `${CLAUDE_PLUGIN_ROOT}/snippets/`.

This series differs from earlier ones where memory is most often wrong - access rights and record
rules are one model, a test class runs after all modules are installed unless it says otherwise,
a binary field returns an object, a component is written for OWL 3. The rows name where each is
stated.

| File you will write | Read first |
|---|---|
| `.py` model, field, ORM method, compute, constraint, wizard | python.md § Imports, § Model name attributes are literals, § Programming in Odoo; naming.md; model-ordering.md; security.md (the section of each pitfall the code touches: its Contents line lists them); `field-presence-resolution.md` (before a `hasattr`, a `getattr` or an `AttributeError` guard on a record); `odoo-version-pivots.md` § Python ORM - model API, § Python ORM - cache; `python-naming-conventions.md`; `orm-performance.md` (a stored compute that aggregates a relation); `stored-write-survival.md` (a write to a stored or computed core field) |
| `__init__.py`, `tests/__init__.py` | python.md § `__init__.py` import order |
| `.xml` view, inherited view, data, report, action, menu | xml.md § Format, § XML IDs and naming, § Always-invisible field carries a comment; `xml-view-conventions.md` (an inherited view); `odoo-version-pivots.md` § XML views; `odoo-ui-contract.md` (a view, a template or a report) |
| An inherited QWeb template | xml.md § Inheriting QWeb templates |
| `ir.access.csv`, an `ir.access` record, a group | module-structure.md § File naming; xml.md § XML IDs and naming; `access-groups-conventions.md`; `odoo-version-pivots.md` § Python ORM - ACL, § Access groups |
| `__manifest__.py`, a new module tree | module-structure.md; `new-module-manifest.md`; `odoo-version-pivots.md` § Manifest |
| A `populate/` blueprint or generator | module-structure.md § File naming; the populate page of the developer reference (`../INDEX.md` § Developer reference of the series) |
| A `_()` call or a `.po` entry | python.md § Use translation method correctly, § Terminology consistency; `odoo-version-pivots.md` § gettext placeholders |
| `.js`, an OWL template, an asset bundle entry | javascript.md; `../javascript-coding-guidelines.md`; `../../odoo-frontend-fidelity.md` § Era 4; `odoo-version-pivots.md` § JavaScript; `odoo-ui-contract.md` |
| `.scss` | scss.md; `odoo-ui-contract.md` |
| A test (`tests/*.py`, `static/tests/*`, a tour) | tests.md; `test-expected-log-contract.md`; the row of the language the test is written in |
| Any comment or docstring, in every row above | `code-comment-contract.md` (it governs over the "document your code" line of python.md) |
| A review finding on a general Python idiom | python.md § Idiomatics of Programming |

A question these files do not answer: `../INDEX.md` § Where to look.
