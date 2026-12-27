# Symbol currency check

## Modules in the worktree set `W`

Every check in this file targets a CORE symbol - a module outside the worktree set `W`. A symbol
owned by a module in `W` (edited, new, renamed, or with a changed `depends`) is read from disk,
never from the index: `${CLAUDE_PLUGIN_ROOT}/snippets/osm-first-contract.md` § The tree under
edit, which also says which OSM tools still apply to the part of a chain that lies outside `W`.

## Cheap floor

**Mechanical, 1 call.** Any Python hunk you author or review that reuses a core idiom or
overrides a method: `lint_check(code=<python hunk>, odoo_version='<version>', language='python')`.
Trust `[pattern]` findings (deterministic - catches removed decorators like `@api.multi`); verify
`[fuzzy]` findings yourself. This is a pre-write hint, NOT the gate - the gate is `/test_lint`
(`osm-first-contract.md` §3).

## Per touched core symbol

For a decorator, mixin/ORM helper, base class, or core method you call DIRECTLY - never your own
custom field/model - call `lookup_core_api(name='<symbol>', odoo_version='<version>')`.
`stable` -> use it as-is; `deprecated`/`removed` -> use the returned `replacement`. For a plain
custom field/model add this is N=0 calls. A method you call or override that still exists with the
same name and parameters may still have changed: read its `def` line and body at the target series
for its return type (a string that became an SQL object) and for the meaning of what it returns,
its context keys and its selection values.

## Blind spots

**`lookup_core_api` blind spots - do NOT over-trust a miss.** It indexes PYTHON core symbols
only. It returns `not found` for a decorator-as-token (`api.multi`) and for JS/OWL (Hoot,
registries). A `not found` is NOT proof of currency - the core-symbol table is partial. Do NOT
hard-STOP on `not found`; cross-check instead:

- For a Python hunk: the `lint_check` floor above.
- For the known-rename family OSM cannot resolve: `${CLAUDE_PLUGIN_ROOT}/snippets/odoo-version-pivots.md`
  (its own OSM-caveat header lists the symbols it covers as fallback).
- Conclude `absent` only after a disk-fallback read also misses (per
  `${CLAUDE_PLUGIN_ROOT}/snippets/disk-fallback-protocol.md`).

**Base-class + JS-framework currency are NOT `lookup_core_api`'s job.** Test base-class
currency -> `test_base_classes(odoo_version='<version>')`; JS-framework currency ->
`js_test_inspect(module='<module>', odoo_version='<version>')`. Both are already wired in the
test/frontend paths - do not route base classes or JS frameworks through `lookup_core_api` (it
returns not-found for them).

## Tiering

**Tier-0 (ALWAYS).** Version-anchored (concrete `odoo_version` on every call, never `auto` on a
fresh pin) existence (`model_inspect`/`entity_lookup`) + the cheap floor above + per-touched-
core-symbol currency + ORM-path validation (`validate_domain`/`resolve_orm_chain`/
`validate_relation`). Cheap - mostly calls you already make.

**Tier-1 (heavy, ONLY on removal-risk).** Fires when the work is (a) a rename/removal of a
field/method/model, (b) cross-major (forward-port/upgrade, or a pattern remembered from an older
series), or (c) touches a widely-inherited core symbol (`find_override_point` chain >= 3, OR
`impact_analysis` shows wide downstream). Then add `impact_analysis` (blast radius),
`api_version_diff(symbol='<symbol>', from_version='<lo>', to_version='<hi>')`, and - for
existing ON-DISK code only, never a fresh in-session snippet -
`find_deprecated_usage(odoo_version='<version>')` or the 7-class sweep in
`${CLAUDE_PLUGIN_ROOT}/snippets/fp-symbol-survival-check.md` §2.5. Reuse the Round-2
bidirectional-impact result you already computed (`${CLAUDE_PLUGIN_ROOT}/snippets/bidirectional-impact.md`)
as the escalation signal - do NOT add a new probe.

## By kind of work

What each kind of work adds to Tier-0:

| Work | Checks |
|---|---|
| Backend Python, XML | after writing a compute, `validate_depends` on it (a method is indexed only once it exists). XML has no snippet validator - `lint_check` with `language='xml'` ignores its `code`: use `${CLAUDE_PLUGIN_ROOT}/snippets/odoo-version-pivots.md` § XML views, `entity_lookup` (`kind='view'`) for each referenced xml_id and `model_inspect` for the fields the view surfaces |
| Frontend JS, OWL, SCSS | `module_inspect` (`method` `owl`, `qweb` or `js`) for the existing component or patch chain; `api_version_diff` and `find_examples` for JS currency, with the pivots § JavaScript/OWL for the module header and the `patch()` arity; `resolve_stylesheet` and `find_style_override` for tokens (no invented `--bs-*`); after writing, `scripts/verify-frontend.sh` |
| Test | `test_base_classes` for the base class (its window, deprecation and removal at the queried version; `cr.commit()` forbidden); `js_test_inspect` for the JS framework; `lookup_core_api` only for the core ORM and action symbols the test calls; `model_inspect` and `resolve_orm_chain` for the field names and relational paths of `create()` and the assertions; adapt mode adds `api_version_diff` for the rename mapping |
| Review | per touched symbol: a symbol that does not exist is CRITICAL; a present but deprecated symbol or a removed decorator is HIGH. Tier-1 on a forward-port diff or a rename or removal in the diff. `find_deprecated_usage` only when the diff is already indexed; before that, `lint_check` |
