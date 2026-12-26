# odoo-instance - dispatch detail

The full wording of the dispatch steps `SKILL.md` § Dispatch summarises; `SKILL.md` names the section it needs.

### Active-wait on long builds (relay) and the deterministic completion signal

**Active-wait on long builds (relay).** `instance_build` returns a `job_id` at once; the executor's
VERY NEXT call MUST be `job_wait(job_id)`, called again with the same `job_id` for as long as its
`result` is `timeout`, and every response before a terminal `result` MUST carry a tool call - a
text-only "waiting for the build" reply that ends the turn is forbidden. `timeout` is the ONLY
result that means keep waiting; the executor compares the `progress` reading between waits and
reports `BLOCKED` with `log_path` preserved only once a whole window leaves a NON-EMPTY `progress`
unchanged. `success` is the only pass. `inconclusive` means the run FINISHED and refused to certify
a pass (its tag filter matched no test, or every matched test was skipped): never wait again on it
and never relay it as green - handle it as `tests-inconclusive`, surface `findings_path` and
`log_path`, and hold the caller back from merge or the next phase. `lost` is never a pass either.
For `run-tests` the verdict is the run's own `test_result`; `Modules loaded.` is only PROGRESS.
Full contract: `odoo-instance-ops` § Waiting on a build.

**Readiness/completion signal is DETERMINISTIC, never a log tail.** An install/update/test job is DONE
when `job_wait` returns a terminal `result` for it; a LISTENING instance is READY when
`instance_serve` returns its URL. Full contract: `odoo-instance-ops`'s own "Deterministic completion
contract" and `${CLAUDE_PLUGIN_ROOT}/docs/reference/INSTANCE-LIFECYCLE-BUILD-CONTRACT.md` item 14.

### Build facts the tools apply and the agent-side union

**Build facts the tools apply.** `instance_build` applies the series' server-wide modules, the
requested `languages` (always with `en_US`) and the series' demo flag itself. Pass `languages` as a
dispatch field, `demo` only for an `init` / `create` build, and never put those flags (or `--load`)
in extra flags. When the caller's task needs a server-wide set different from the catalog row's
(exclude the deployment's branding modules; include a new module that must load server-wide),
forward it as `SERVER_WIDE`; it reaches every build and serve of that database as `server_wide`.
Rules, including what to do with a `job_wait` warning that a module must be loaded server-wide:
`${CLAUDE_PLUGIN_ROOT}/snippets/odoo-build-facts.md` § Build facts the odoo-local tools apply.

**Agent-side union this skill does not compute itself.** This skill resolves `PROFILE` and threads it
into the brief (omitted when empty, never sent empty). The dispatched `odoo-instance-ops` agent PINS
that profile (`set_active_profile` + explicit `profile_name=` on every probe; an absent `PROFILE`
field triggers the agent's own vanilla-profile resolution) before one DATA-DRIVEN union (the framework-validation classes go into every tagged run; the lint classes only as below):
- **Lint modules for `run-tests` - GATED.** Only when this dispatch's `GATE_ROLE` is
  `pre-pr-lint-gate`: the agent resolves and probes the lint-class modules per
  `${CLAUDE_PLUGIN_ROOT}/snippets/lint-gate-modules.md` and unions every present one into BOTH the
  `-i`/`-u` install list and `--test-tags`. For `GATE_ROLE: node-verify` the agent does NOT probe,
  install, or tag any of them. A `run-tests`/test-enable dispatch reaching the agent with
  `GATE_ROLE` unresolved runs as `node-verify` with the assumption stated, unless it names a
  lint-class module (then `NEEDS_CONTEXT`). Full contract: `${CLAUDE_PLUGIN_ROOT}/snippets/instance-ops-run-tests.md` and
  `${CLAUDE_PLUGIN_ROOT}/docs/reference/ODOO-TESTING.md` "Install the lint modules (not just tag them)".
  A clean counter set on a `pre-pr-lint-gate` dispatch is NOT `tests-passed` until the lint
  coverage evidence clears too (`${CLAUDE_PLUGIN_ROOT}/snippets/lint-gate-modules.md` § Coverage
  evidence).

### Resolving modules and test_tags

A caller driving a plan node passes that node's `modules` list (authored by `odoo-planner` per
`${CLAUDE_PLUGIN_ROOT}/skills/_shared/regression-scope.md`) and the matching tags. For an AD-HOC run
- a human asking to test a change, a leaf confirming its own edit - resolve the same module set `M`
yourself before dispatching, in this order:

1. **Modules actually changed.** Map the working tree's changed files to their owning modules: the
   module is the nearest ancestor directory holding a module descriptor - glob for BOTH descriptor
   filenames, per the "Module manifest (descriptor) filename" row of
   `${CLAUDE_PLUGIN_ROOT}/snippets/odoo-era-boundaries.md`. Ask
   `git-toolkit:git-ops` for the paths of the files changed in the working tree (modified, added
   and untracked), as a list in the reply.
2. **In-repo blast radius.** Add the modules in THIS repo whose own suites exercise a model the
   change touched, keeping only owners that live in the repo under test. Coverage lookup, ceiling and
   the OSM-down degrade: `${CLAUDE_PLUGIN_ROOT}/skills/_shared/regression-scope.md` § Run-set.
3. **Both fields, from that one set.** Pass `MODULES: <M>` (dependency order) and `TEST_TAGS: /<m>`
   per module. Never pass modules and leave the tags blank.

When the request is explicitly a full sweep, or no code changed at all, pass `TEST_TAGS: full` and
say which exemption applies (`${CLAUDE_PLUGIN_ROOT}/snippets/test-scope-contract.md`).

### Relay the result

**Relay the result:** Relay the agent's `instance-ops` block verbatim to the caller.

This `instance-ops` block IS the canonical `INSTANCE_HANDLE` for the run: the orchestrator forwards
it (`db_name` / `http_port` / `db_port` / `addons_path` / `venv_python` / `lease_token` / `run_id`) as
an `INSTANCE_HANDLE:` field into every downstream code / test brief, and downstream agents consume
it instead of self-provisioning. Contract: `${CLAUDE_PLUGIN_ROOT}/snippets/instance-handle-contract.md`.

On the agent's Continuation `status: NEEDS_CONTEXT` (its `instance-ops` block reads `status: error`
on a refusal before launch), surface its `blocked_reason` and the refusal it quoted, then stop - do
not retry without the missing requirement.

**Scope transparency on every `run-tests` relay.** The run is BOUNDED to the declared scope
(`test_tags` you passed, else the agent derives `/<m>` per module in `modules`) and the result is
REPORTED with the scope it was decided on. Never drop a module in `modules` from the tags, and never
add a `skip_auto_install` the caller did not ask for. Relay verbatim in `notes` the agent's
tags-used + provenance and its scope figures (modules actually loaded, tests actually run), plus its
statement of any verdict decided by tests OUTSIDE the module under verification; never report an
out-of-scope `tests-failed` as this module's own regression. Rule:
`${CLAUDE_PLUGIN_ROOT}/snippets/test-scope-contract.md`; agent side:
`${CLAUDE_PLUGIN_ROOT}/snippets/instance-ops-run-tests.md`.
