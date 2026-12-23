# New Module - `__manifest__.py` Authoring Guide

The manifest of a **new Odoo module**.

---

## 1. Scaffold first (mandatory)

Generate a new module's skeleton with:

```bash
odoo-bin scaffold <new_module_name> <addons-dir>
```

Hand-create files only when `odoo-bin` is genuinely unavailable (note it in the output
checklist). Extending an EXISTING module needs no scaffold.

---

## 2. Fill the scaffold, keep its placeholders

Fill or change only the keys the task needs (`name`, `summary`, `depends`, `data`) and `version`
(§ 3). A commented placeholder key the scaffold emits (`# 'demo': [],`) stays as generated until
the task needs it, and so does a skeleton file not needed yet. Two things are removed:

- A scaffolded file the target series does not load, with its commented manifest line: the access
  file, when `coding_guidelines/<series>/module-structure.md` § File naming names another one.
- A live key left at its default value: it fails the manifest lint of a series that has one, for
  every addon on the addons path. The keys held to this are the `verified_keys` of
  `odoo/addons/test_lint/tests/test_manifests.py` in the series' checkout, against
  `_DEFAULT_MANIFEST` of `odoo/modules/module.py` (an empty `data` list, `application: False`,
  `installable: True` where the list names it). A key every sibling module of the repository
  states at its default stays: the repository's own lint exempts it.

## 3. Version field - data-driven, short form

The `version` key in `__manifest__.py` uses the **short form** everywhere this snippet's scope
reaches. Choose by reading observable data - never infer from training memory.

### A new module

A new module's `version` is `0.1.0`: three numeric parts, no series prefix. `odoo-bin scaffold`
writes a two-part value; replace it with `0.1.0`.

A module that already has a two-part value keeps it until it needs a bump; the bump of
`${CLAUDE_PLUGIN_ROOT}/snippets/odoo-platform-design-principles.md` § 5 then gives it three
parts (`0.2` -> `0.2.1`). A change that needs no bump leaves the value as it is.

### Existing module across a new series (out of this file's scope)

Bumping an EXISTING module across a new Odoo series is handled by
`${CLAUDE_PLUGIN_ROOT}/skills/odoo-modules-upgrade/`, not this file. Its rule - CORE, applying to
every distribution: keep the short form unchanged; a value that currently carries the series
prefix (`<series>.x.y.z`, e.g. `17.0.1.0.0`) is CONVERTED to the short form, never bumped. Full
rule: `${CLAUDE_PLUGIN_ROOT}/snippets/upg-conventions.md` Convention 1.

---

## Decision table

| Situation | Form to use | Example |
|---|---|---|
| New module, scaffolded or hand-created | Three parts, no series prefix | `0.1.0` |
| Existing module - code upgrade to a new series | Short form - keep unchanged, or CONVERTED from long form | `0.1` (unchanged); `17.0.1.0.0` -> `1.0.0` (converted) - see `upg-conventions.md` Convention 1 |
| Existing module - patch/feature in same series | Keep the current value; the plan's `migration` node gives every module changed outside its tests its one bump per PR (`odoo-platform-design-principles.md` § 5) | unchanged, or the smallest step of § 5 (`1.0.3` -> `1.0.4`, `0.1` -> `0.1.1`) |
| Forward-port, source bumped an existing target module's `version` | C1: `max(M + 1, S)` when installable on both series; the source version when dormant at the target | see `[[fp-merge-absorption]]` (C1) |

---

## Anti-patterns (never do)

- Do NOT rewrite a new module's `0.1.0` to a series-prefixed form (e.g. `17.0.1.0.0`) - a code-level
  upgrade keeps the short form, or converts an existing long-form value to it; it never adds a
  series prefix (see `upg-conventions.md` Convention 1).
- Do NOT derive the version from the Odoo series.
- Do NOT delete the commented placeholder keys that `odoo-bin scaffold` emits (`# 'category':`,
  `# 'depends':`, `# 'data':`, `# 'demo':`, etc.) - keep them until explicitly needed.
- Do NOT uncomment + fill a placeholder key unless the task requires it.
