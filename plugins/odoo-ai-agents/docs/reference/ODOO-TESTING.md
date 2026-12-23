# Odoo Testing - how to test, per target version (method, not hardcoded facts)

> **A method reference, not a version fact-sheet.** Test flags, tag syntax and JS frameworks
> changed across Odoo versions. Treat the era boundaries below as *illustrative* and
> **confirm for the target version via OSM** before relying on them: `set_active_version`
> then `cli_help("server", "--test-tags", odoo_version='<version>')` (and friends). The running instance is the final
> arbiter - a test command that the version doesn't support will error.
>
> Consumed by: `odoo-qa-suite`, `odoo-deploy-checklist`, the plan's pre-PR lint gate
> (when running tests), the upgrade command chain.
>
> **Programmatic front door:** the `odoo-instance` skill and the `odoo-instance-ops` agent are the
> high-level interface for build/drop/init/update/test operations on a local instance. Persistent
> logs live under `${ODOO_AI_HOME:-$HOME/.odoo-ai}/logs/<db>-<UTC-ts>.log`.

## Core test invocation (verify flags via `cli_help` for the target)

```
[ -z "${ODOO_AI_LIMIT_MEMORY_HARD-4294967296}" ] || [ "${ODOO_AI_LIMIT_MEMORY_HARD-4294967296}" = "0" ] || ulimit -Sv "$(( ${ODOO_AI_LIMIT_MEMORY_HARD-4294967296} / 1024 ))" 2>/dev/null || true
odoo-bin -d <DB> -i <module> --test-enable --test-tags /<module> --stop-after-init --log-level=info \
  --limit-memory-hard=${ODOO_AI_LIMIT_MEMORY_HARD:-4294967296}
```

Memory-cap policy (default, override, uncap escape hatch): `${CLAUDE_PLUGIN_ROOT}/snippets/odoo-bin-resource-limits.md`.

**`--test-tags` is part of the invocation, not an optional extra.** `-i`/`-u` decides which modules
the registry BUILDS; `--test-tags` decides whose tests RUN. Odoo resolves the full dependency graph
plus `auto_install` fan-out, so `-i sale --test-enable` with no tags runs every installed module's
suite from `base` upward - a verdict about a tree nobody asked about, at many times the wall clock.
Both flags are derived from ONE module set (the change plus its in-repo blast radius):

```
-u sale,account --test-enable --test-tags /sale,/account --stop-after-init
```

The two-sided rule, the derivation default when a caller supplies no tags, the named cases where an
untagged run IS correct, and the scoping-vs-suppression test:
`${CLAUDE_PLUGIN_ROOT}/snippets/test-scope-contract.md`. How the module set itself is resolved:
`${CLAUDE_PLUGIN_ROOT}/skills/_shared/regression-scope.md`. This section owns the FLAG semantics
below; neither of those restates them.

**Fresh DB vs re-run - `-i` vs `-u`.** The example above is the **fresh-DB** case: `-i` installs
the not-yet-installed module and runs its tests in one pass. To RE-RUN the suite on a
DB where the module is **already installed**, use `-u <module> --test-enable` instead - it re-runs
them on every series, while `-i` on an already-installed module runs none of its tests on recent
series (`${CLAUDE_PLUGIN_ROOT}/snippets/odoo-build-facts.md` § Test run on an existing database). So: a fresh DB / not-yet-installed module uses
`-i ... --test-enable` (init + test in one pass); an already-installed DB uses
`-u ... --test-enable`. Confirm the exact flag semantics via `cli_help` for the target version. (This is the runner's `mode` = `fresh` vs `reuse`; see
`${CLAUDE_PLUGIN_ROOT}/snippets/test-execution-handoff.md`.)

> **Under concurrency, `<DB>` must be an ISOLATED database, never the shared declared one** - a
> parallel agent or another Claude Code session may be testing against it. Take a throwaway with
> `lease_acquire` (`series`, mode `ephemeral`, `ports: 1`, the run id you were given): it reserves a unique
> database name under that run's ownership, and the first `-i <module>` run performs Odoo
> create-on-init. The port is reserved because a `--test-enable` build binds one on every indexed
> series regardless of `--no-http` and `--stop-after-init`; `instance_build` binds that leased port
> itself (a port flag in `extra_args` is refused), so the run never collides on 8069. Run the suite with
> `instance_build` (op `test`) and poll `job_wait` until its result is not `timeout`, then
> `lease_release` (drops the database through Odoo). If the `odoo-local` tools are unavailable, use
> the allocator CLI documented in `${CLAUDE_PLUGIN_ROOT}/docs/reference/INSTANCE-ALLOCATION-API.md` § 6.

- `--test-enable` - enable running tests at `-i`/`-u`.
- `--stop-after-init` - exit after load+test (CI-friendly).
- `--test-tags` - **selection syntax (newer versions only - confirm availability):**
  `[-][tag][/module][:Class][.method]`. `-` excludes; an omitted tag in include-mode
  defaults to `standard`. Every test class is implicitly `standard` plus one install phase:
  `at_install` runs right after the module installs/updates, `post_install` after **all**
  modules load. Which phase is the default, and how a class asks for the other:
  `${CLAUDE_PLUGIN_ROOT}/snippets/odoo-version-pivots.md` § Python tests.
  Example: `--test-tags :TestClass.test_func,/my_module,external`.
- `--test-file` - run a specific test file (broadly available; confirm).

> Older versions may lack `--test-tags` entirely; there the run is necessarily full (`--test-enable`
> alone), which means the whole core dependency closure is tested and the run is slow. Say that
> plainly when reporting such a run - it is a limitation of the series, not a scoped run. **Always
> confirm with `cli_help` for the target version** rather than assuming the syntax exists.

> **`--test-tags` only FILTERS - it never ADDS framework tests.** Tagging `/<cluster>` SKIPS
> framework `post_install` validation classes (e.g. Odoo `base` view-arch tests, hr self-access
> tests) that are not tagged with your module - so a tag-restricted run can stay green while a
> framework check the change actually broke never runs. **The remedy is to NAME those classes in
> `--test-tags` beside the module tags** (`--test-tags '/<cluster>,/base:TestInvisibleField'`), not
> to drop the tag filter: an untagged run buys a handful of framework classes at the price of every
> installed module's suite, `base` upward. The class names here are illustrative - confirm via
> OSM / `cli_help`.

## Log verbosity modes (the runner's `log_mode` param)

The `odoo-instance` run-tests runner exposes a `log_mode` param that maps to Odoo log flags. Pick
the lowest verbosity that still surfaces the findings you need - higher levels flood the caller's
context.

| `log_mode` | Odoo flag(s) | Use when |
|---|---|---|
| (omitted) | `--log-level=info` | default - per-test progress plus the summary line that says a PASSING run actually ran |
| `warn` | (none) | REFUSED, exit 2 - a PASSING run emits NO summary on any series v8-v19, so every green run would parse as `TEST_RESULT=inconclusive` |
| `debug` | `--log-level=debug` | full framework debug trace |
| `sql` | `--log-handler=odoo.sql_db:DEBUG` | dump executed SQL (query-count / N+1 probing) |

When `log_mode` is omitted the runner keeps the build default (`--log-level=info`); pass a row
above only to override. `sql` raises only the SQL logger, not the whole framework. **Confirm the
exact log-level values and the sql-debug handler for the target version via `cli_help`** (`--log-level` / `--log-handler`) - the handler name above is illustrative. A run's WARNINGs are findings to fix (not noise) - the warnings-are-findings contract lives in `${CLAUDE_PLUGIN_ROOT}/snippets/test-execution-handoff.md`.

## Quality gate / lint tests - always include (the part that slips to CI)

A normal `--test-tags /<module>` run does **not** include lint tests - which is why lint failures
pass locally then fail CI. **Always append the lint module tag(s)** when running the suite.
Requires a running instance + DB.

Odoo ships its own lint test module that runs Odoo's custom AST checkers (`sql_injection`,
`gettext`, `unlink_override`) plus manifest, eslint, pofile, and `__init__` consistency checks.
This is **not** the third-party `pylint-odoo` package - it is Odoo's own module and is what Runbot
runs. (The `gettext` checker's actual rule - named placeholders required for multi-arg `_()`,
lint-enforced from v18 - is `${CLAUDE_PLUGIN_ROOT}/snippets/odoo-version-pivots.md §gettext
placeholders`; this section only catalogs the checker.)

**WHICH modules the gate is made of is not decided here.** The module set, the per-series name
resolution, and the stale-index rule that makes a bare probe insufficient all live in ONE place:
`${CLAUDE_PLUGIN_ROOT}/snippets/lint-gate-modules.md`. Resolve the set there first, then invoke it
with the command shape below. This file owns the INVOCATION; that snippet owns the MEMBERSHIP.

```bash
[ -z "${ODOO_AI_LIMIT_MEMORY_HARD-4294967296}" ] || [ "${ODOO_AI_LIMIT_MEMORY_HARD-4294967296}" = "0" ] || ulimit -Sv "$(( ${ODOO_AI_LIMIT_MEMORY_HARD-4294967296} / 1024 ))" 2>/dev/null || true

# One /<tag> per module the snippet above resolved as present, and every one of them
# also present in the -u/-i install list for this build.
odoo-bin -d <DB> -u <module> --test-enable \
  --test-tags '/<module>,/<lint module>[,/<lint module>...]' --stop-after-init --log-level=info \
  --limit-memory-hard=${ODOO_AI_LIMIT_MEMORY_HARD:-4294967296}
```

Memory-cap policy: `${CLAUDE_PLUGIN_ROOT}/snippets/odoo-bin-resource-limits.md`.

**Confirm the tag syntax for the target version via OSM before running:**
`set_active_version(<version>)` then `cli_help("server", "--test-tags", odoo_version='<version>')`.
The module NAMES are resolved by `${CLAUDE_PLUGIN_ROOT}/snippets/lint-gate-modules.md`, not guessed
here.

### Install the lint modules (not just tag them)

Appending a `/<lint module>` tag to `--test-tags` only SELECTS those tests IF the module is
already installed in the target DB - it does not install it. For a **test-run build** (any build
whose purpose is running `--test-enable`: `run-tests`, or a coder/reviewer inline lint-gate run),
each lint module must be INSTALLED, not merely tagged:

1. Resolve and probe the module set per `${CLAUDE_PLUGIN_ROOT}/snippets/lint-gate-modules.md`.
2. For every module it resolves as present, UNION it into the `-i`/`-u` INSTALL list for that build
   AND append its tag to `--test-tags`.
3. The install set and the tag set MUST come from the SAME probe. Never tag a module that was not
   also installed - its tests will not load, and the run will report a false-clean pass.

The operational HARD RULE unioning these into the install set lives in `agents/odoo-instance-ops.md`
"Lint modules - installed ONLY for the designated pre-PR lint gate (HARD RULE)" - this section is the test-invocation
method; that section is the build-time enforcement point.

> `test_lint` (Odoo CE) is distinct from the third-party `pylint-odoo` package
> (`pip install pylint-odoo` / `pylint --load-plugins=pylint_odoo`). They are separate tools with
> separate checker sets. The authoritative gate is Odoo's own module, not the third-party package.
>
> OSM's `lint_check` is a fast V0.5 hybrid matcher - useful for sql-injection hints as an early
> signal, but it is **not** a substitute for running the lint test module (it does not reproduce
> the full Odoo AST checker set). See `docs/reference/odoo-code-quality.md` for the JS lint gate.

## Test classes (Python)

- `TransactionCase` / `SingleTransactionCase` - ORM-level, rolled back per test/class.
- `Form` - simulates a UI form (onchange/defaults) at recordset level (newer versions).
- `HttpCase` - browser/controller tests, tours.
- `@tagged(...)` - set/clear tags (`at_install`, `post_install`, custom). Confirm the
  decorator + `Form` exist for the target version via OSM (`lookup_core_api` / `find_examples`).

## JS / OWL tests (framework depends on era - verify)

- Older era ships **QUnit** (`web/static/lib/qunit`), run via `HttpCase` tour or the in-browser
  test runner. A module's JS unit tests run inside `web`'s desktop and mobile suite classes; the
  tag of each per series (`/web:<Class>.<method>`):
  `${CLAUDE_PLUGIN_ROOT}/skills/_shared/coding_guidelines/<version>/tests.md` § JavaScript unit tests.
- Newer era introduces **Hoot** (`web/static/lib/hoot`); QUnit may still ship during the
  transition. **Detect which framework a given version/module uses** (check the module's JS
  test assets / `module_inspect`), do not assume.
- **Reading a JS suite's RESULT is a separate problem from choosing its framework.** The two
  frameworks publish different markers and count different units (QUnit reports failed
  assertions, Hoot reports failed tests), and one build drives several browser suites, each
  under its own logger scope. The counting mechanism is implemented once, in the `_JS_*` marker
  SSOT and `_js_fail_counts` of `${CLAUDE_PLUGIN_ROOT}/scripts/setup-steps/55-instance-ops.sh`,
  and surfaced as the `JS_RESULT`/`JS_RUNS`/`JS_SCOPE`/`JS_FAILED_REPORTED`/`JS_FAILED_TESTS` fields the
  `run-tests` operation emits. Read those fields; do not hand-roll a grep over a run log.

## Expected-log handling per layer (deny-path / guard tests)

Tests that exercise a deny-path, guard, or constraint that legitimately emits WARNING/ERROR must capture or silence that log - an unwrapped test leaks expected noise into CI output and misses asserting the guard fired. The rule applies across all three layers (Python server log, SQL constraint, and JS-OWL with the era-correct idiom). Full rule per layer: `${CLAUDE_PLUGIN_ROOT}/snippets/test-expected-log-contract.md`.

## Writing tests

How tests are written and proven is owned by two plugin contracts; this document covers only how
to run them.

- `${CLAUDE_PLUGIN_ROOT}/snippets/test-behavior-contract.md` - how a single test is written: assert
  the business outcome rather than the implementation, drive the real workflow, simulate the user
  with `Form`, never freeze the present, keep the test simple.
- `${CLAUDE_PLUGIN_ROOT}/snippets/test-sensitivity-contract.md` - code first, then tests, each proven
  by an executed break-check (break the business rule, the test must fail on its assertion, restore
  the code exactly and confirm it). Stated as principles and judgment, not a script.

A break-check runs only the affected tests, at method granularity
(`--test-tags /<module>:<Class>.<method>`, the selection syntax above), and reads its verdict from a
database that reflects the restored code: `-u` on the same database normally, a fresh database when
the break touched a data file (XML/CSV) or the schema, since records and columns outlive a file
restore. A failure that never reached the rule (a missing field or external id, an import error, a
test file absent from `tests/__init__.py`, 0 tests selected) is a broken measurement, not a proof.

To ground a test in the target series, use the OSM test tools: `test_base_classes` (which base
classes and helpers exist), `test_class_inspect` (a test class's shape), `tests_covering` (which
tests already cover a symbol), `find_test_examples` (existing tests to model on),
`test_coverage_audit` (what a module leaves unprotected) and `js_test_inspect` (JS test suites).

## Verify-via-OSM checklist before writing a test command

1. `set_active_version(<target>)`.
2. `cli_help("server", "--test-tags", odoo_version='<version>')` and `cli_help("server", "--test-enable", odoo_version='<version>')` - confirm the
   flags exist and their exact semantics for this version.
3. `find_examples(query="<feature> test", odoo_version='<version>')` - reuse the real test pattern from the indexed code.
4. Pick the JS test framework by inspecting the version's web assets, not from memory.
5. State the chosen invocation + why before running.
