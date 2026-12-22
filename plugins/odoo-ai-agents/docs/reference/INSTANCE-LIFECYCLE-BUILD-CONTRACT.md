# Odoo instance lifecycle - build/update/test contract

Part of `docs/reference/INSTANCE-LIFECYCLE.md` (index: the change-classification decision tree,
`-i` vs `-u` semantics, and the traps). This file owns the numbered checklist every build, update
or test run must satisfy. Teardown is a separate half: `INSTANCE-LIFECYCLE-TEARDOWN.md`.

## Instance lifecycle contract (checklist for any build/update/test)

1. **Resolve the target version explicitly** - confirm it is indexed (`list_available_versions`)
   and pin it (`set_active_version`). When multiple profiles exist for the same series,
   also resolve the `profile` field from the matching `[[instance]]` in `instances.toml`
   (`catalog_read`, or `catalog_locate` for the instance covering a repository path).
2. **Query the CLI for that version - never assume.** `cli_help(command, flag, odoo_version='<version>')` for every
   non-trivial subcommand/flag (entry script, DB management, module management, port flags).
   Do not hardcode one version's CLI for another.
   **Venv probe gate:** verify the venv by RUNNING Odoo (`odoo-bin --version`), never by a bare
   `import odoo`. The probe shapes and the checkout layouts on which a bare import misreports a
   healthy venv are owned by `commands/references/odoo-setup/instance-cluster.md` § AI-4 - read them there, never restate
   them here. Step 45 records `python` on `[[instance]]` only after this gate passes, alongside
   `odoo_root` (the checkout root that makes `import odoo` resolve) and the Postgres client
   surface `db_run_mode` (+ `db_container` in docker mode).
3. **Classify the change** (decision tree above) → choose `-i` / `-u` / restart-only /
   drop+recreate, and state the classification before acting.
4. **Generalize the environment** - read addons-path, port, DB name, data dir from the
   project/config, not from any one machine's setup. Artifacts must be portable.
5. **noupdate / asset awareness** - if the change touches noupdate data or JS/CSS assets,
   flag that `-u` may not reload it and point at the era-correct asset location (verify).
6. **`store=True` recompute** - ensure recompute happened; verify the column.
7. **Tests** - see `ODOO-TESTING.md`; pick the test invocation supported by the target version.
   **A `--test-enable` build declares its scope on BOTH sides:** the `-i`/`-u` list builds the
   registry, and `--test-tags` (`/<m>` per module in that list) decides whose tests run. They are
   derived from ONE module set - the change plus its in-repo blast radius - and a build that names
   modules without tagging them runs the whole installed closure's suites, `base` upward. The
   derivation default, the cases where an untagged run IS correct, and the line between legitimate
   scoping and false-green suppression: `snippets/test-scope-contract.md` (module-set selection
   itself: `skills/_shared/regression-scope.md`).
8. **Version bump ≠ `-u`** - a manifest version bump runs nothing by itself; a module migration script runs when `-u` updates the module.
9. **Read-only verification** - confirm `-d` target and addons-path; never run Odoo just to
   "test a guess" - query OSM/source instead.
10. **Build facts are applied by the tools, never composed.** `instance_build` loads the series'
    server-wide modules (core default read from the lease's checkout + the catalog row's
    `server_wide_modules`), every requested language with `en_US` always added, and the series'
    demo flag from its `demo` argument; `instance_serve` applies the same server-wide set. A caller
    passes `languages`, passes `demo` on an `init` build only (a test build runs the series default),
    adjusts the server-wide set for one call with `server_wide` when the task needs a different one,
    asks for `skip_auto_install` as an argument, and never puts those flags in `extra_args`. The rules: SSOT
    `snippets/odoo-build-facts.md` § Build facts the odoo-local tools apply.
11. **A build's warnings are acted on before its instance is trusted.** `job_wait` reports problems
    a build logged without failing. A module Odoo says must be loaded server-wide means the set that
    build loaded lacks it: for the task, rebuild with `server_wide.include`; for every build, fix the
    catalog row (`/odoo-ai-agents:odoo-setup refresh`, or the operator adds the module), then release
    the lease and acquire a new one - the set is fixed at acquire. Owned by
    `odoo-instance-ops` (§ Demo, languages and server-wide modules (HARD RULE)).
12. **Lint modules installed, not just tagged, on any test-run build.** A `--test-enable` build must
    UNION the present lint module(s) into the `-i`/`-u` install list from the same probe that
    appends their tag to `--test-tags`, and must confirm from the log that each tagged module really
    installed and loaded its tests. WHICH modules, and the stale-index rule that makes a bare probe
    insufficient: `snippets/lint-gate-modules.md`. Owned by `odoo-instance-ops` (SSOT:
    `agents/odoo-instance-ops.md` § Lint modules - installed ONLY for the designated pre-PR lint
    gate (HARD RULE)); test-invocation detail in `ODOO-TESTING.md` § Install the lint modules (not
    just tag them).
13. **`persist` + `run_id` on any build that must stay running.** A build that must remain a live,
    listening process (never `--stop-after-init`) declares a listening `persist:` value - an
    isolated, owner-stamped instance on an allocator-issued pooled port (never the declared/`8069`
    port), or the multi-reader shared render target, owner-stamped via `run_id` so a foreign run
    cannot release it - never a bare port/db reuse with no owner. The values themselves, and the
    parked state a suspended instance sits in, are spelled out in ONE place and are NOT restated
    here: `INSTANCE-ALLOCATION-MODES.md` §5 (+ `INSTANCE-ALLOCATION-GUARDS.md` §6.3 for the
    ownership guard). Owned by
    `skills/odoo-instance/SKILL.md` (the `persist:`/`run_id:` dispatch fields) and
    `snippets/instance-ops-operations.md` (operation 1, create-instance). Whichever value you declare here
    also decides who tears it down and when - see `INSTANCE-LIFECYCLE-TEARDOWN.md`, not a
    restatement of it.
    An ISOLATED listening instance is built in TWO LEGS, because no mechanism here installs modules
    AND leaves the server listening: the `--stop-after-init` install leg (item 14's install/update
    job) followed by the listening launch leg (item 14's listening instance). The commands and the
    three invariants that must hold across that handoff - which lease mode the acquire requests,
    that both legs name the SAME database, and that the lease survives between them - are owned by
    `snippets/instance-ops-operations.md` operation 1 and are NOT restated here. All three can fail while
    the port still answers HTTP 200, so the readiness poll in item 14 proves none of them.
14. **Readiness/completion detection is DETERMINISTIC - never a log tail.** Two DIFFERENT
    signals apply, one per job shape:
    - **Install/update job** (`-i`/`-u` with `--stop-after-init`, NO `--test-enable` - the
      throwaway build AND the build leg of an isolated listening instance): the job ALWAYS exits
      (that is what `--stop-after-init` is for), so completion is **PROCESS EXIT**, never a log
      read. The build
      additionally forces `--log-handler=<ns>.modules.loading:INFO` onto the invocation as a
      FLOOR, so the `"Modules loaded."` completion line survives ANY caller-supplied level - `<ns>`
      is the core package name for the target series, and the row that owns that flip is
      `${CLAUDE_PLUGIN_ROOT}/snippets/odoo-era-boundaries.md` § Core package directory; read it
      there rather than from a copy here. **Exit code 0
      alone is NOT proof of install** - three source-confirmed silent-skip paths stay exit 0: a
      misspelled/nonexistent module name (logged, ignored), an unresolved dependency, and a
      demo-data failure downgraded to a warning. SUCCESS therefore requires exit 0 AND the
      `"Modules loaded."` marker present AND none of these failure markers present: `CRITICAL`,
      `Traceback (most recent call last)`, `invalid module names, ignored`, `Some modules are not
      loaded`, `Unmet dependenc(y|ies)`, `cannot be installed`. Any of those -> FAILURE, reported
      with the log path preserved for diagnosis, never a hang. A traceback rules here because
      under `-i`/`-u` no test runs, so nothing but the build itself can raise.
    - **Test job** (`--test-enable`, also `--stop-after-init`): shares the install job's shape -
      the process exits, and that exit is completion - but NOT its verdict rules, and the two must
      never be merged. `"Modules loaded."` is only PROGRESS here: Odoo logs it BEFORE the
      post-install suite starts, so it can never certify a tested build. SUCCESS is the run's OWN
      `TEST_RESULT=` line, which the harness appends once odoo-bin exits. A lone `Traceback (most
      recent call last)` is NOT a failure marker here either: on a test run tracebacks come from
      logged exceptions the run recovers from, routing errors, and every HttpCase 500 a test
      asserts on, as well as from failing tests - so per-test `FAIL:`/`ERROR:` markers and the
      per-module aggregate are the failure evidence for the PYTHON suite, the Hoot/QUnit markers
      are it for the browser suite (a JS failure writes no Python traceback at all), and all of
      them are MID-RUN, never completion. The
      only markers terminal BEFORE the run publishes its own verdict are the hard aborts that
      prove odoo-bin died and never will: `CRITICAL`, `Failed to load registry`, `psycopg2.`,
      `ParseError`, plus the silent-skip markers above.
    - **Listening instance** (any listening `persist:` value - `INSTANCE-ALLOCATION-MODES.md` §5 - with
      no `--stop-after-init`, so the process serves after load instead of exiting): READY is a
      BOUNDED-timeout HTTP poll of the port - primary `GET /web/database/selector` (auth=none, no
      DB required, reliable on every indexed series), fallback `/web/login` for a series/build where the selector
      route is unavailable. On timeout -> BLOCKED with the last probe error; it never waits forever
      and never falls back to a log tail. A RESUMED instance takes this same path and nothing
      extra: the spin-up's launch line carries no `-i` and no `-u`, so re-launching against the
      database a park preserved re-installs nothing and READY means what it always meant.
    Owned by `scripts/setup-steps/55-instance-ops.sh` (install/update job) and
    `scripts/setup-steps/50-instance-spinup.sh` (listening readiness). An executing agent reaches
    them through `instance_build` (returns a `job_id` at once; call `job_wait` until its result is
    not `timeout`) and `instance_serve` (returns once the readiness poll answers or fails).
15. **Memory/time resource limits apply on every launch - a version-general cap, not a version-branch.**
    Every install/update/test build (`--stop-after-init`, driven by `55-instance-ops.sh`) wraps the
    odoo-bin invocation in a shell `ulimit -Sv` PLUS a `--limit-memory-hard` flag, both derived from
    ONE resolved value. Each mechanism is load-bearing on exactly the series range the other does
    not cover, and the enforcement boundary that decides which is which is spelled out in ONE place
    and NOT restated here: `${CLAUDE_PLUGIN_ROOT}/snippets/odoo-bin-resource-limits.md` § The v12.0
    enforcement boundary. Both fire unconditionally on every build - each is a no-op wherever the
    other already covers the range - so no prose version-branch is needed at this site. One launch is capped by
    default at a quarter of MemTotal, at least 8 GiB, never more than half of MemTotal, at least
    4 GiB (4 GiB where MemTotal cannot be read, as on macOS); `ODOO_AI_LIMIT_MEMORY_HARD` replaces
    it (`""`/`0` is the deliberate uncapped escape hatch), and `memory_cap_mb` of `instance_build` /
    `instance_serve` / `instance_i18n_export` sets one call's own cap over either. The cap is the
    backstop against one runaway process and bounds no total. Many launches at once are regulated by
    WAITING (`scripts/lib/memory_admission.py`): a build, test, export or server launch on a host
    short of memory waits until the available figure minus what just-admitted launches claim reaches
    `ODOO_AI_MEMORY_RESERVE` (default: 2.5 GiB, or an eighth of a smaller host; `0` = never wait),
    then starts - never refused, never killed, started anyway after
    `ODOO_AI_MEMORY_WAIT_MAX_S` (900 s; 240 s, at most 300, for a server). `job_wait` and
    `instance_serve` report `memory_waited_s` and `memory_wait_bound_reached`. A long-running listener (any listening `persist:` value -
    `INSTANCE-ALLOCATION-MODES.md` §5 - through the generated conf in `50-instance-spinup.sh`)
    additionally carries `limit_memory_soft` and `limit_time_real` conf keys - both are structurally
    unreachable on the `--stop-after-init` build path (they live in
    `ThreadedServer.process_limit()`, past the `if stop: return rc` short-circuit that
    `--stop-after-init` always takes), so the build path correctly omits them rather than passing a
    flag that looks like protection but is silently never evaluated. A PARKED lease is the third
    state and carries no resource limit at all: park stopped the owner's process group, so there is
    no listening process left for any cap to bind - parking a lease holds DISK (database, filestore,
    port reservation), never memory (`INSTANCE-ALLOCATION-MODES.md` §5). The caps re-arm the moment `resume`
    re-launches through that same generated conf from the same resolved value, so a resumed instance
    runs under the identical cap, never a weaker one. Full policy - the
    enforcement boundary, the exact resolution formula, the uncapped escape hatch, and the
    `RLIMIT_AS`-is-virtual-not-physical caveat - lives in ONE place, not restated here:
    `${CLAUDE_PLUGIN_ROOT}/snippets/odoo-bin-resource-limits.md` (SSOT). Owned by
    `scripts/setup-steps/55-instance-ops.sh` (build path) and `scripts/setup-steps/50-instance-spinup.sh`
    (listener conf); the resolution logic itself lives only in `scripts/lib/resource_limits.sh`.
16. **Demo data decided by the build's PURPOSE, not by habit.** The `DEMO:` field states what an
    `init` build NEEDS and reaches `instance_build` as `demo`; the tool spells the series' flag. An
    `update` or `test` build takes no `demo` (any value is refused): a test build runs the series
    default read from the checkout, and on a series whose default loads none it refuses a database
    that holds demo data (`TEST_DB_HAS_DEMO`). The purpose-to-demo
    mapping lives in `${CLAUDE_PLUGIN_ROOT}/snippets/odoo-build-facts.md` § Demo data by build PURPOSE.
    Owned by `odoo-instance-ops` (§ Demo, languages and server-wide modules (HARD RULE)); the
    `odoo-instance` skill threads `DEMO:` through its dispatch brief.
