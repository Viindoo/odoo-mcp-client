> Source: official Odoo 16.0 coding guidelines - https://raw.githubusercontent.com/odoo/documentation/16.0/content/contributing/development/coding_guidelines.rst

# Odoo 16.0 Coding Guidelines - Index

These guidelines aim to improve the quality of Odoo Apps code. Proper code improves readability, eases maintenance, helps debugging, lowers complexity and promotes reliability. They should be applied to every new module and to all new development.

## How to use

1. These files cover Odoo **16.0**. Read the relevant file(s) BEFORE writing any code, XML, or SCSS.
2. When in doubt about a rule, the source RST is the canonical reference (URL above).

> Warning (stable version): When modifying existing files in **stable version** the original file style strictly supersedes any other style guidelines. In other words please never modify existing files in order to apply these guidelines. It avoids disrupting the revision history of code lines. Diff should be kept minimal. For more details, see the pull request guide at https://odoo.com/submit-pr.

> Warning (master/development version): When modifying existing files in **master (development) version** apply those guidelines to existing code only for modified code or if most of the file is under revision. In other words modify existing files structure only if it is going under major changes. In that case first do a **move** commit then apply the changes related to the feature.

---

## Files in this directory

| File | Covers |
|------|--------|
| `module-structure.md` | Directories, file naming conventions, the complete module tree, module naming prefix recommendation |
| `python.md` | Import order (including `Command`), PEP8 options, Python idioms, programming in Odoo (batch ORM methods, never commit the transaction, context propagation, `_()` translations) |
| `security.md` | Security pitfalls: secure-coding rules - sudo, SQL injection, XSS/t-raw, escaping, safe_eval |
| `naming.md` | Model name notation, Python class naming, variable naming, field suffix rules (`_id`/`_ids`), method prefix conventions |
| `model-ordering.md` | Required attribute order inside a Model class, with annotated example |
| `xml.md` | Record/field format rules, XML-ID naming patterns, view inheritance `.inherit.` suffix, `<data>`/`noupdate` usage |
| `javascript.md` | Static files organization, JS coding guidelines, pointer to the canonical local copy `../javascript-coding-guidelines.md` |
| `scss.md` | Full CSS/SCSS section: syntax and formatting, Stylelint settings, properties order, naming conventions, SCSS variables, scoped SCSS variables, mixins and functions, CSS variables (BEM), use of CSS variables, CSS vs SCSS variables, the `:root` pseudo-class |
| `tests.md` | Test classes, Form, HttpCase and tours, the JS test runner, and demo data in tests, for this series only |

---

## By file type

Before the first line of a file type, read every file its row names. The row is the gate: a
`VERSION RULES APPLIED` block cites the file and the section heading it took each rule from.
Snippet path prefix:
`${CLAUDE_PLUGIN_ROOT}/snippets/`.

| File you will write | Read first |
|---|---|
| `.py` model, field, ORM method, compute, constraint, wizard | python.md, naming.md, model-ordering.md; security.md when the code uses `sudo`, raw SQL or access checks; `${CLAUDE_PLUGIN_ROOT}/snippets/field-presence-resolution.md`, `${CLAUDE_PLUGIN_ROOT}/snippets/orm-performance.md`, `${CLAUDE_PLUGIN_ROOT}/snippets/stored-write-survival.md`, `${CLAUDE_PLUGIN_ROOT}/snippets/odoo-version-pivots.md § Python ORM - model API`, `${CLAUDE_PLUGIN_ROOT}/snippets/python-naming-conventions.md` |
| `.xml` view, inherited view, data, report, action, menu | xml.md, `${CLAUDE_PLUGIN_ROOT}/snippets/xml-view-conventions.md`, `${CLAUDE_PLUGIN_ROOT}/snippets/odoo-version-pivots.md § XML views`; `${CLAUDE_PLUGIN_ROOT}/snippets/odoo-ui-contract.md` for a view, a template or a report |
| `.xml` security record (`ir.rule`, groups) and `ir.model.access.csv` | security.md, xml.md, `${CLAUDE_PLUGIN_ROOT}/snippets/odoo-version-pivots.md § Python ORM - ACL`, `${CLAUDE_PLUGIN_ROOT}/snippets/access-groups-conventions.md` |
| `__manifest__.py`, a new module tree | module-structure.md, `${CLAUDE_PLUGIN_ROOT}/snippets/new-module-manifest.md` |
| A `_()` call or a `.po` entry | python.md (translation section), `${CLAUDE_PLUGIN_ROOT}/snippets/odoo-version-pivots.md § gettext placeholders` |
| `.js`, an OWL template, an asset bundle entry | javascript.md, module-structure.md, `../javascript-coding-guidelines.md`, `${CLAUDE_PLUGIN_ROOT}/snippets/odoo-ui-contract.md` |
| `.scss` | scss.md, `${CLAUDE_PLUGIN_ROOT}/snippets/odoo-ui-contract.md` |
| A test (`tests/*.py`, `static/tests/*`, a tour) | tests.md, `${CLAUDE_PLUGIN_ROOT}/snippets/test-expected-log-contract.md`, plus the row of the language the test is written in |
| Any comment or docstring, in every row above | `${CLAUDE_PLUGIN_ROOT}/snippets/code-comment-contract.md` (governs over the "document your code" line in python.md) |

A question these files do not answer: `../INDEX.md` § Where to look.
