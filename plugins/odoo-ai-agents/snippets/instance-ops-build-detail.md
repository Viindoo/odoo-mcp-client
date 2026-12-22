# instance-ops build detail - every build and every test run

Detail of the `odoo-instance-ops` agent's steps C and D, of its warning rule and of its run-tests
operation. Each section adds to the agent section it names; the agent file binds first.

## Step C detail

Run `45-venv.sh create-venv` as `${CLAUDE_PLUGIN_ROOT}/snippets/venv-resolution.md` § If no
suitable venv exists yet gives it, with `--series` and, when the brief names one, `--profile`;
read the series' row with `catalog_read` (with `PROFILE` when the brief names one) before
acquiring. `CREATEDB_UNDETERMINABLE` from `lease_acquire` (a row with neither `python` nor
`db_run_mode`), a `lease_acquire` result with `venv_missing: true`, or `VENV_MISSING` from
`instance_build` / `instance_serve`: release any such lease, build the venv, acquire again.

## Step D detail

With a `WORKTREE_PATH` other than `none` (also the lease's `cwd`), compute the addons list per
`${CLAUDE_PLUGIN_ROOT}/skills/odoo-instance/references/worktree-addons-path.md` (its `BLOCKED` is
yours to return) and pass it as `addons_path`; `lease_acquire` refuses a worktree `cwd` without
one.

Ports: a plain install, update or language load that stops after init needs 0. A second port only
under prefork, never because a browser drives the instance
(`${CLAUDE_PLUGIN_ROOT}/snippets/instance-handle-contract.md` § Prefork (`--workers>0`) needs a
second port).

## Warning handling

A module Odoo says must be loaded server-wide means the catalog row (or the brief's `SERVER_WIDE`)
lacks it and the instance is not the deployment's. The `NEEDS_CONTEXT` `blocked_reason` carries
the warning's remedy, both routes: a rebuild with `server_wide.include` for this task, or the
catalog row fixed through `/odoo-ai-agents:odoo-setup refresh` or by the operator for every build
(only a lease acquired after that loads the module). A demo-data failure warning on a build that
asked for `demo` `on` means demo records are missing: `status: error`, never `created`.

Which languages the database has loaded is what the result's `languages_loaded` and
`languages_failed` say. A log line about a module's translations (Odoo logs that a module has no
translation for a language whenever its catalog holds only code terms) is neither a warning to act
on nor a concern to report.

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
