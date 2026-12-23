# Odoo version pivots - SSOT

Compact canonical table. Row format: **change** | **new API / mechanism** | **from vMIN** | **old: removed or alias**.
"alias" = old name still works but emits DeprecationWarning. "REMOVED vN" = raises AttributeError / ImportError / ValidationError at that version.

> For a symbol the index resolves, its own answer at the target series outranks this table; the
> table is the fallback for the symbols it does not resolve.

---

## Python ORM - ACL / access

| Change | New API | From | Old |
|---|---|---|---|
| Unified access check | `check_access(operation)` / `has_access(operation)` | v18 | `check_access_rights(operation)` + `check_access_rule(operation)` = alias (DeprecationWarning v18+) |
| Access rights and record rules | one model, `ir.access`: a row of `security/ir.access.csv` names a group, the `operation` letters and an optional `domain` (`access-groups-conventions.md` § Access rows and record rules) | v20 | `ir.model.access` and `ir.rule` **REMOVED v20**: their CSV and records no longer load, and a model without a row logs no warning; the target checkout's `upgrade_code` script converts them |
| Access as a domain term | `(field, 'access', operation)` on `id` or a many2one | v20 | -- |
| Custom access logic of a model | override `_access_domain` | v20 | overriding `_check_access` deprecated v20 |
| Record rules on new (onchange) records | call `records._origin.check_access(op)`; on new ids `check_access` / `has_access` check access rows only | v18-v19 (v20 checks the origin itself) | earlier series evaluate the rule on the new record |
| Filtered access | `_filtered_access(mode)` | v18 | `_filter_access_rules()` / `_filter_access_rules_python()` = alias |
| User group test - single xmlid | `user.has_group('mod.xmlid')` | v8 | -- (present since v8) |
| User group test - plural / env shorthand | `user.has_groups('a.x,b.y')` | v18 | `user_has_groups(xmlid)` **REMOVED v18** |

## Access groups

Which model a group hangs on, and how to declare it: `access-groups-conventions.md`.

| Change | New API | From | Old |
|---|---|---|---|
| Group placement | `res.groups.privilege_id` -> `res.groups.privilege` (which carries `category_id`) | v19 | `res.groups.category_id` **REMOVED v19** |
| Users of a group | `res.groups.user_ids` | v19 | `res.groups.users` **REMOVED v19** |
| Transitive implied groups | `res.groups.all_implied_ids` | v19 | `res.groups.trans_implied_ids` **REMOVED v19** |
| Group link of a user, view, menu or action | `group_ids` on `res.users`, `ir.ui.view`, `ir.ui.menu`, `ir.actions.act_window`, `ir.actions.server`, `ir.actions.report` | v19 | `groups_id` **REMOVED v19** |
| Category of independent rights | a `res.groups` with no `privilege_id` | v19 | `base.module_category_usability` **REMOVED v19** |

## Python ORM - model API

| Change | New API | From | Old |
|---|---|---|---|
| Cycle check | `_has_cycle(field)` | v18 | `_check_recursion(field)` = alias |
| Model backed by a query | `_table_sql()` returning `SQL` | v20 | `_table_query` **REMOVED v20**: ignored, and `test_lint` fails it |
| Aggregation | `_read_group` in backend code, `formatted_read_group` for a formatted result | v19 | the dict-returning `read_group(domain, fields, groupby)` deprecated v19; **from v20 `read_group` is another method**, returning tuples |
| Binary field value | a `BinaryValue` (`odoo.tools.binary`) that carries its own `filename`; write a `BinaryValue` such as `BinaryBytes(data, filename=...)`, a base64 `str`, or a dict `{'filename', 'content'}` (`content` either of the two); plain `bytes` raises, except on `raw` | v20 | base64 `bytes` and a companion filename field; `ir.attachment.datas` **REMOVED v20**: `raw` takes a `BinaryValue` or `bytes` |
| System parameter | typed `get_str` / `get_int` / `get_float` / `get_bool` and `set_*` on `ir.config_parameter` | v20 | `get_param` / `set_param` **REMOVED v20** |
| Current website in model code | `self.env.website` (may be empty) | v20 | `request.website`, `website.get_current_website()` **REMOVED v20** |
| Domain building | `odoo.fields.Domain` | v19 | `odoo.osv.expression` deprecated v19, **REMOVED v20** |
| SQL constraint, index | `models.Constraint(...)` / `models.Index(...)` attribute | v19 | `_sql_constraints` ignored with a warning from v19 |
| Cursor, user, context of a record | `self.env.cr`, `self.env.uid`, `self.env.context` | v8 | `record._cr`, `_uid`, `_context` deprecated v19 |
| Joining recordsets | `Model.concat(iterable)` / `Model.union(iterable)` on an empty recordset | v20 | the varargs form warns from v20 |
| "(copy)" suffix on duplicate | default of a Char field named `name` (`copy=mark_as_copy(...)` for another field) | v20 | written by hand in `copy` / `copy_data`; from v20 `test_lint` fails a `copy_data` override that sets a translated field |
| Several languages in one write | a `{lang: value}` dict on a translated field, so `test_lint` fails a `write` override that reads a translated field from `vals` | v20 | `update_field_translations` (kept) |
| Controller route type | `type='jsonrpc'` | v19 | `type='json'` = alias (DeprecationWarning) |
| Data population | the `populate` addon: `populate.blueprint` records in the module's `populate/` directory | v20 | the core `populate` command of earlier series **REMOVED v20** |
| `translate=True` on a stored field | the column is `jsonb`: every raw SQL that reads it as text breaks, so grep core and the repository for its raw readers before making a core column translatable | v16 | a text column, translations in `ir.translation` |
| Default taxes on plain journal-entry lines | not applied unless the context carries `account_default_taxes` | v19 | v16-v18 apply the account's default taxes on create |
| Display name | `_compute_display_name` override | v12 | `name_get()` deprecated v17, **REMOVED v18** |
| Record-style API | `@api.model`, `@api.model_create_multi`, plain multi-record methods | v13 | `@api.one`, `@api.multi`, `_columns` dict, `fields.function`, `osv.osv` **REMOVED v13** |
| Progress and commit inside a scheduled job | `ir.cron._notify_progress(done=, remaining=)`; `ir.cron._commit_progress(...)` | v18; v19 | a hand-written `cr.commit()` in the job's loop |

## Python ORM - cache / flush / metadata

| Change | New API | From | Old |
|---|---|---|---|
| Targeted flush | `Model.flush_model()` / `records.flush_recordset()` | v16 | `self.flush()` **REMOVED v17** |
| Targeted invalidate | `Model.invalidate_model()` / `records.invalidate_recordset()` | v16 | `self.invalidate_cache()` **REMOVED v17** |
| External id lookup | `record.get_external_id()` | v16 | `record.get_xml_id()` **REMOVED v17** |
| View loading | `Model.get_views(...)` / `Model.get_view(...)` (on the model itself) | v16 | `fields_view_get()` deprecated v16, **REMOVED v17**; `fields_get_keys()` gone v17 |
| Registry cache clear | `registry.clear_cache()` | v17 | `registry.clear_caches()` = alias |
| Field to SQL | `_field_to_sql(alias, fname, query)` | v17 | `_inherits_join_calc(...)` = alias |
| Order to SQL | `_order_to_sql(order, query, alias, reverse)` | v17 | `_generate_order_by(...)` = alias |

## XML views

| Change | New | From | Old |
|---|---|---|---|
| Inline Python modifiers | `readonly="record.state == 'done'"` | v17 | `attrs=`/`states=` → `ValidationError` **from v17** (not just a warning) |
| List view arch tag | `<list>` | v18 | `<tree>` still accepted but `<list>` is canonical; `<tree>` was canonical up to v17 |
| Always-invisible field | XML comment stating why, right after the opening tag | v18 | Rule + enforcing test: `${CLAUDE_PLUGIN_ROOT}/skills/_shared/coding_guidelines/<series>/xml.md` § Always-invisible field carries a comment |
| Optional list column | `optional="hide"` / `optional="show"` on a list/tree `<field>` | v13 | Attribute not honoured before v13 - the column is always rendered |
| Chatter element | `<chatter/>` | v18 | `<div class="oe_chatter">` deprecated; `<chatter/>` preferred from v18 |

## Manifest

| Change | Detail | From | Notes |
|---|---|---|---|
| Asset bundles | `assets` key in manifest | v15 | Pre-v15: `qweb` key + bundle XML in views |
| Translation of manifest terms | the module's own `.pot` holds its name, summary and description | v20 | Pre-v20: `base.pot` |
| Version string | Strict `adapt_version` regex enforcement | v17 | Pre-v17: lenient; malformed version strings are rejected at install from v17 |
| Manifest version - code upgrade | Keep short form `x.y.z`; series-prefixed value CONVERTED, never bumped | CORE | `upg-conventions.md` Convention 1 |
| Forward-port version | C1: `max(M + 1, S)` when installable on both series; the source version when dormant at the target | CORE | `[[fp-merge-absorption]]` C1 |

> `adapt_version` above is the install-gate version-string validation; the same function also series-prefixes the manifest for the migration runner (C2 in `[[fp-merge-absorption]]`).

## JavaScript / OWL / tests

| Change | New API | From | Old |
|---|---|---|---|
| OWL experimental | OWL 1.x alongside `web.Widget` | v14 | pre-v14: `web.Widget` only |
| OWL becomes primary for views | OWL 2.x - `Component`, `useState`, `useService`, `registry.category('fields')` | v16 | from v16 form/list/kanban/fields use `Component`; `AbstractField`/`web.field_registry` → `registry.category('fields')`; legacy `web.Widget` no longer used in core views (class lingers, declining v16→v18) |
| OWL 3 | props through `useProps`, `proxy`/`signal` state, component members through `this.` in templates, `t-call-slot`: `skills/_shared/odoo-frontend-fidelity.md` § Era 4 | v20 | the OWL 2 forms: `static props` throws, `useState` and `useRef` are not exported, a bare template name and `t-slot` resolve to nothing |
| JS module header | `/** @odoo-module **/` | v15 | Mandatory v15-v17; auto-detected (can omit) **from v18**; `/** @odoo-module ignore **/` to opt out |
| Legacy AMD define | `odoo.define(name, fn)` | v9 | Shim-only (compatibility layer) from v17; do NOT write new `odoo.define` code |
| Test framework | `@odoo/hoot` | v18 | QUnit → Hoot from v18 (Hoot primary; QUnit still present at v18 and v19, gone at v20; last 100%-QUnit is v17) |

> Detailed per-version JS/OWL authoring rules, pitfall catalogue, and per-version applicability: `skills/_shared/odoo-frontend-fidelity.md`.

## Python tests

| Change | New API | From | Old |
|---|---|---|---|
| Install phase of a test class | `post_install` by default; a class that must run right after its module installs takes `@tagged('at_install', '-post_install')` and a comment saying why | v20 | v12-v19: `at_install` by default, `@tagged('post_install', '-at_install')` to move a class |
| Test base classes | `odoo-era-boundaries.md` row 3 | -- | -- |

## Core test-enforced authoring rules

These are CORE Odoo rules enforced by a core test. Applies to ALL distributions.

### `hr.employee` field absent from `hr.employee.public` - requires `groups=` (v16+)

When adding a field to `hr.employee` that has NO counterpart on `hr.employee.public`, declare
`groups='hr.group_hr_user'` on the field definition:

```python
class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    sensitive_field = fields.Char(groups='hr.group_hr_user')
```

- Place `groups=` on the `hr.employee` override, NOT on a shared mixin - the mixin is used by
  both models and would wrongly gate the field on the public model too.
- ACL requirement from v16+. The core assertion is `test_employee_fields_groups`, in
  `hr.TestSelfAccessProfile` at v18 and in `hr.TestSelfAccessPreferences` from v19 (the class was
  renamed; the method keeps its name). v16 and v17 ship no core test for it, so the convention
  stands on its own there. The method is a bound inside the class, narrower than the CLASS bound
  in § Framework-validation test classes - that section says what to TAG; this line only says
  which assertion fires.

---

### Fields of the employee form's Payroll tab - manager groups (v19+)

From v19 the Payroll tab of the employee form is manager-only and a core test requires every field
placed in it to carry manager or payroll groups, while `groups=` on a field also blocks its ORM
reads for other users. Only real payroll fields go in that tab; an operational field an officer or
a compute reads goes in the Settings tab's application group and keeps its groups.

### Point-of-sale test cashier (v17+)

The PoS user group implies the internal-user group only from v20: on v17-v19 a cashier fixture
lists `base.group_user` and `point_of_sale.group_pos_user`.

## gettext placeholders

A `_()` / `_lt()` call that interpolates more than one variable uses named placeholders
`%(name)s` with keyword arguments; a single positional `%s` is fine.

```python
raise UserError(_("Answer to %(field)s is not valid, expected %(kind)s.", field=name, kind="int"))
```

- The call takes arguments from v14; on v12 and v13 they raise `TypeError`, so interpolate with
  `%` outside the call there.
- v14-v17: a call with several `%s` does not fail lint. v18+: `test_lint` fails it (pylint
  `gettext-placeholders`, E8505) - a build failure, fixed by naming the placeholders, never by
  suppressing the check.
