# instance-ops run-tests

For whoever runs a test run - `odoo-instance-ops`, or a caller on the inline path of `odoo-instance` - and, for its lint rule, an init or update brief that carries `GATE_ROLE`.

Inputs: series, modules, `languages`, `server_wide`, test tags, `mode` (`fresh` | `reuse`), `log_mode` (`info` | `debug` | `sql`), an addons-path override.

**Lint modules join only the pre-PR gate.** `GATE_ROLE` decides, never the operation name:

- `pre-pr-lint-gate` - this dispatch is the plan's one lint-class gate: pin the profile, probe the modules of `${CLAUDE_PLUGIN_ROOT}/snippets/lint-gate-modules.md` and union every present one into both `modules` and `test_tags` (§ Lint gate: probe and union).
- `node-verify` - no lint module is probed, installed or tagged.
- absent - `node-verify`, said in `notes`, unless the modules or tags name a lint-class module: then `NEEDS_CONTEXT`.

**Scope.** The install set and the tag set are two sides of one module set (`${CLAUDE_PLUGIN_ROOT}/snippets/test-scope-contract.md`):

1. `TEST_TAGS` names tags: use them verbatim.
2. `TEST_TAGS: full`: run untagged, naming in `notes` the exemption of that contract.
3. Absent or empty: derive `/<m>` for every module in `modules` and say so. Never untagged.
4. Every tagged run also takes the framework classes of `${CLAUDE_PLUGIN_ROOT}/snippets/odoo-build-facts.md` § Framework-validation test classes whose trigger the install set meets, each confirmed in the build's own checkout; list them in `notes` as `widened:`.

Which modules belong in the set is the caller's decision (`${CLAUDE_PLUGIN_ROOT}/skills/_shared/regression-scope.md`): never widen `modules`, never narrow the tags below it, never pass `skip_auto_install` the caller did not ask for. A series with no tag filter runs full; report that exemption.

**Mode.** `reuse` when the target database already has the scope modules, `fresh` when this dispatch performs the first install on a new database (`${CLAUDE_PLUGIN_ROOT}/snippets/odoo-build-facts.md` § Test run on an existing database). A test build runs on a lease you acquire with ports 1: `fresh` -> `ephemeral`; `reuse` -> `exclusive` on the handle's `db_name` with `no_create` and the handle's `addons_path`. Build on your lease's token, never the handle's. Then `instance_build` op `test` and `job_wait` to a terminal `result`; capture `test_result` and every field of `summary`.

**Verdict.** `test_result` outranks every counter:

- `failed` -> `tests-failed`: blocking; the caller halts and routes `findings_path` and `log_path` to `odoo-debug`.
- `inconclusive` -> `tests-inconclusive`: a hold, never downgraded to a pass.
- `passed` with warnings -> `tests-passed-with-warnings`: warnings are findings to fix.
- `passed`, no warning -> `tests-passed`, unless under `pre-pr-lint-gate` the coverage of a unioned lint module falls short (`lint-gate-modules.md` § Coverage evidence): then `tests-inconclusive`.

An empty count is unmeasured: `null`, never `0`. Python and JS figures are reported side by side, never added. `notes` always gives the tags used and where they came from, modules loaded against modules named, tests run, and any verdict decided by a test outside the modules under verification - which never softens it. A red run, a JS suite or a first install: § Run-tests adjudication, § Run-tests counters.

Release the lease you acquired for the run (`reuse` drops nothing), unless the brief says `HAND_ON: yes` on a `fresh` run: then hand it over in the `instance-ops` block you return.

## Lint gate: probe and union

Only under `GATE_ROLE: pre-pr-lint-gate`. Resolve and pin the profile before any probe - never
call `check_module_exists` without a profile:

1. **Resolve.** The brief's `PROFILE`. Absent: the series' vanilla profile -
   `list_available_profiles()`, keep those reporting `<series>`,
   `profile_inspect(method='summary', name='<candidate>', odoo_version='<series>')` on each to
   find the one with an empty ancestor chain. Exactly one: pin it. Zero or several:
   `NEEDS_CONTEXT`, `blocked_reason: which profile to build against is unresolved for <series>`.
2. **Pin.** `set_active_profile(profile_name='<resolved profile>')` once, and pass
   `profile_name='<resolved profile>'` on every `check_module_exists` call.

Then resolve which modules the gate is made of and probe them as
`${CLAUDE_PLUGIN_ROOT}/snippets/lint-gate-modules.md` specifies (it owns the candidate set, the
scoping and server-wide companion rules, and the stale-index rule that makes a bare probe
insufficient). For every module it resolves as present:

1. Union it into the build's `modules` list.
2. Append its tag to `test_tags` (one `/<module>` per resolved module).
3. Pass its own scoping options, set to the PR's modules, as the build's `conf_options` - option
   names read from that module's source, never assumed. A module whose source names none runs
   unscoped: say so in `notes`.

The install set and the tag set derive from the same probe - never tag a module you did not
install. The lint modules widen both sides together and never license an untagged run
(`${CLAUDE_PLUGIN_ROOT}/snippets/test-scope-contract.md`; `--test-tags` selection:
`${CLAUDE_PLUGIN_ROOT}/docs/reference/ODOO-TESTING.md`).

## Run-tests adjudication

**"Fresh" is a claim until the log shows it.** A fresh install's base-load line carries seconds
and thousands of queries, its "Loading module" count equals the module count, and the
loaded-modules marker appears once per pid; a base load in zero queries is a reused database or a
second process. Before a build, no other process may be on that database; after a detached launch,
confirm one pid and never relaunch because the launcher looks idle. A red with many install-layer
errors at once is suspected as two processes on one database before it is debugged.

**Scope.** Read the scope from `findings_path`: a failing or erroring test whose module is not in
the build's `modules` is out of scope. Whenever one exists, `notes` states that the verdict was
decided partly (or, when no in-scope test failed, entirely) by tests outside the modules under
verification, naming those modules. The verdict never softens: an out-of-scope failure is still
`tests-failed` and blocking. The one exception is a lint-class finding about code outside the PR's
modules, decided by `${CLAUDE_PLUGIN_ROOT}/snippets/lint-gate-modules.md` § Scope the gate to the
PR's modules.

**Lint coverage** (`pre-pr-lint-gate` only, before any branch above counts as a pass):
`${CLAUDE_PLUGIN_ROOT}/snippets/lint-gate-modules.md` § Coverage evidence decides it; a shortfall
makes `status` `tests-inconclusive` whatever the counters say.

## Run-tests counters

JS suite classes to tag: `${CLAUDE_PLUGIN_ROOT}/skills/_shared/coding_guidelines/<version>/tests.md`
§ JavaScript unit tests. With `JS_SCOPE=unscoped`, `JS_FAILED_TESTS` is unavailable - say so.
`JS_RESULT` (`passed`, `failed`, `absent`) is always present: `absent` means the tags selected no
browser unit suite and is never a pass - no JS pass is inferred from a missing failure line. Tours
are Python tests, counted in `TESTS_RUN`, which is the database total Odoo prints, not the
per-module stats figure (that one also counts class setup and teardown). `TEST_WARNING` and
`TEST_SKIPPED` are always numeric.
