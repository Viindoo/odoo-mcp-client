# odoo-instance - inline mode

For a caller that `SKILL.md` lets run inline (its exceptions (a)-(d)): run the ops steps in your
own context, without launching `odoo-instance-ops`, under the same hard rules as the agent
(step 3 names them).

With an `INSTANCE_HANDLE` in the brief, run the steps as the HANDLE-CONSUMER branch below changes
them; with none, self-provision via the numbered steps as written.

**HANDLE-CONSUMER branch (an `INSTANCE_HANDLE` is in the brief).** Never provision a database (skip
step 1's acquire) and never release, park or adopt the handle's own lease; an `init` / `update` build or a serve (including `ensure-up`: `instance_serve` on the handle's `lease_token`, never by `series`) runs on the handle's token. For a test build: when no server listens on
the handle's port, run it on the handle's token; when one does, take one small lease of your own on
the handle's database - one port, creating and dropping nothing - and run every `op test` there with
`test_mode` `reuse` (`${CLAUDE_PLUGIN_ROOT}/snippets/instance-handle-contract.md`). Release what you
took before you return, on every exit
(`${CLAUDE_PLUGIN_ROOT}/snippets/resource-teardown-contract.md` T1), and report the forwarded handle
unchanged.

Every step runs through the odoo-local tools (`mcp__plugin_odoo-ai-agents_odoo-local__<tool>`).
If the odoo-local tools are unavailable, use the allocator CLI documented in ${CLAUDE_PLUGIN_ROOT}/docs/reference/INSTANCE-ALLOCATION-API.md.

Run these steps in order, honoring the SAME HARD RULES as the agent (`odoo-instance-ops`'s own
cross-referenced sections):

1. **Interpreter, then an isolated lease.** When `fresh_venv` is `true` or `catalog_read` shows no
   `python` on the series' row, build the venv first with `45-venv.sh create-venv` per
   `${CLAUDE_PLUGIN_ROOT}/snippets/venv-resolution.md` § If no suitable venv exists yet - the lease
   copies the catalog's interpreter at acquire time, so acquire only after it exits 0. Then
   `lease_acquire` (`series`, `profile` = `PROFILE` when a catalog row declares it (`dispatch-parameters.md` § Parameters, `PROFILE`), mode `ephemeral`, your `run_id`, `cwd` = the
   tree you build, `addons_path` from `references/worktree-addons-path.md` when you work in a worktree;
   `ports` 1 for a test build or a listening instance - a test build binds an HTTP port on every
   series - else 0). Never reuse the single declared db/port for a mutation. A refused acquire
   writes no lease: follow the error code's remedy, never retry blind. A result with
   `venv_missing: true` is a lease no build can use: release it, build the venv, acquire again.
2. **Pin series + flags** - `set_active_version`, then the agent's Steps A-B: a flag's spelling
   from `cli_help` or the lease's checkout, never from memory; the checkout decides what exists.
3. **Apply the HARD RULES** as the agent does - `languages`, the caller's `server_wide` (when it
   names one, on every build AND serve) and (never on a test build) `demo` passed as build arguments
   and every `job_wait` warning acted on (`odoo-instance-ops` § What you pass to a build), and lint-module install for a test-run build ONLY when
   `GATE_ROLE: pre-pr-lint-gate` (`${CLAUDE_PLUGIN_ROOT}/snippets/instance-ops-run-tests.md`, which also
   holds the verdict and counter rules of a test run). A HARD LEAF running here (self-provisioning, or `odoo-test-writer` running its break-check on
   a forwarded handle) uses `GATE_ROLE: node-verify` and never installs or tags any lint-class
   module. Resolve + PIN the profile before any probe; never probe
   profile-less.
4. **Run the operation** - `instance_build` (op `init` / `update` / `test`, `demo` on `init` only, `languages`,
   in `extra_args` only flags the checkout declares, never a port flag - the build binds the
   lease's own port; a test build carries the resolved `test_tags`), then `job_wait(job_id)` as the VERY NEXT call, re-called
   while `result` is `timeout`, every response carrying a tool call until the result is terminal;
   only `success` passes. Serve a listening instance with `instance_serve(lease_token)` (no `profile`)
   only after its build succeeded. Report the same run-tests scope figures (`TEST_TAGS_USED`,
   `MODULES_LOADED`, `TESTS_RUN` from the final `job_wait` summary).
5. **Clear the lease** when done, by ONE of the three exits - `lease_release`, `lease_park` when
   the database is still wanted, or forward the handle to a NAMED catcher in `next.inputs`
   (`INSTANCE_HANDLE`, naming the skill that needs the live state). A lease left on none of the
   three at your terminal status is a leak. Full rule:
   `${CLAUDE_PLUGIN_ROOT}/snippets/resource-teardown-contract.md` T0/T1/T4. Whichever exit you take,
   emit the `instance-ops` block the launched agent emits:

```instance-ops
op: create-instance | drop-instance | init-modules | update-modules | run-tests | ensure-up | status | load-language | park-instance | resume-instance
series: <X.Y>
db_name: <db_name>
http_port: <port or null>
gevent_port: <port or null>
db_port: <resolved port or empty>
run_id: <owning run id or empty>
modules_installed: [mod_a, mod_b]   # the modules this dispatch named
languages_loaded: [...]             # the next three: the instance_handle's fields, verbatim
demo: true | false | null
facts_source: database | leases
venv_python: <path>
addons_path: <comma-separated path>
log_path: <as the tool returned it>
server_pid: <process-group id, or null for a build that stops after init>
# run-tests only: each from the job's summary field of the same name in capitals, the first
# four from TEST_FAILED, TEST_ERROR, TEST_WARNING, TEST_SKIPPED; null when it arrived empty
failed: <n or null>
errors: <n or null>
warnings: <n or null>
skipped: <n or null>
js_runs: <n or null>
js_scope: <scoped|unscoped or null>
js_failed_reported: <n or null>      # never added to `failed`
js_failed_tests: <n or null>         # distinct failing test names
js_result: <passed|failed|absent>    # `absent` is not a pass
findings_path: <path or null>
test_tags_used: <tags or 'untagged'> # verbatim, never null
test_tags_source: <caller | derived | full>
lease_token: <token or null>
status: up | down | created | dropped | tests-passed | tests-passed-with-warnings | tests-inconclusive | tests-failed | ready-for-doc | error | parked
notes: <one line: any non-obvious decision or error; run-tests: the tags used and where they came from, modules loaded, tests run, any verdict decided by tests outside the module under verification>
```


**`MODE_HINT: path-incremental` (with `CONTEXT: doc`) - the ONE definition of this loop.** The
driving skill holds ONE lease across a sequential delta-install walk on ONE database and calls this
branch once per step, always INLINE. NEVER dispatch `odoo-instance-ops` for any step. The driving
skill decides which module is next, when to capture and when to end; each step below does exactly
one thing and returns the `instance-ops` block.

- **A. Provision once** (the dependency-graph leaf module). Steps 1-4 above: `lease_acquire`
  (mode `ephemeral`, ports 1), `instance_build` op `init` with the doc-context flags
  (`${CLAUDE_PLUGIN_ROOT}/snippets/instance-ops-operations.md` § Doc-context provision), `job_wait`, then `instance_serve(lease_token)`.
  Do NOT run step 5: hold the `lease_token` and return the block as the path's `INSTANCE_HANDLE`.
- **B. Init-delta.** `instance_build` op `init` for the next module on the HELD `lease_token`, with
  the SAME demo as step A, and with `skip_auto_install: true` AND the no-HTTP flag in `extra_args`
  on EVERY delta (the served process already holds the lease's port), then `job_wait`. Never
  acquire a second lease for the path.
- **C. Ensure-up.** `instance_serve(lease_token)` on the held token, when the driving skill asks.
- **D. Convergence-fill** (branching clusters only). ONE delta build installing exactly the
  still-missing modules the plan lists, same flags as B, then C.
- **E. Release.** `lease_release(lease_token, run_id)` at path completion only - never between
  steps. This is the path's step 5.

An independent branch is a separate path: its own A on a fresh lease, its own E.
