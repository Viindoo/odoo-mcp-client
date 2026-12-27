# odoo-instance - parameter details

What `SKILL.md` § Dispatch leaves open for a parameter. A parameter with no row here is complete
in `SKILL.md`.

| Parameter | Detail |
|-----------|--------|
| `park_ttl_s` | how long the suspended database is kept before a gc may reclaim it. Omitted keeps the tool's default; state the default in the relay when the caller named none |
| `persist` | meanings, and the `exclusive-parked` state a suspended instance sits in: `${CLAUDE_PLUGIN_ROOT}/docs/reference/INSTANCE-ALLOCATION-MODES.md` § 5. An `exclusive-running` instance never converges on `8069` (its port comes from the allocator pool); a `shared-running` one is shared by every reader on that series |
| `db_name` | dropped at release like any `ephemeral` database |
| `PROFILE` | the exact name a profile listing returns. Rung 2 of `${CLAUDE_PLUGIN_ROOT}/snippets/project-facts-resolution.md` returns the declared `profile` of the `[[instance]]` covering this repo; a caller that passes one wins (`odoo-doc-site` does: the profile part of the site row's `instance` key). A profile reaches `lease_acquire` as its `profile` ONLY when `catalog_read` (that `series`, that profile) returns a row; the acquire refuses a name no row declares (`NO_INSTANCE`), and an omitted profile takes the series' first row. An empty `INST_PROFILE` from rung 2 means rung 2 did not answer this fact and never discards `INST_SERIES`. The lint gate requires a profile (`${CLAUDE_PLUGIN_ROOT}/snippets/instance-ops-run-tests.md`): omitted, the agent resolves the series' vanilla profile itself or BLOCKs rather than probe unprofiled |
| `modules` | a dependent or a sibling of the node's modules is added only in a second, explicitly requested build |
| `demo` | reaches `instance_build` as its `demo` argument. Omitted, the agent derives the value from the build's purpose and BLOCKs where the purpose does not resolve and the output depends on demo |
| `test_tags` | `modules` builds the registry, `test_tags` decides whose tests run. `full` is for a release sweep, CI or Runbot parity, or a smoke run with no code change |
| `GATE_ROLE` | decides whether the agent unions the lint-class modules into the install list and the test tags (`dispatch-detail.md` § Build facts the tools apply and the agent-side union). `pre-pr-lint-gate` is the plan's `integrate` node; a node verification run, a leaf's own break-check run and an ad-hoc "run the tests" request are `node-verify` |
| `mode` | `${CLAUDE_PLUGIN_ROOT}/snippets/odoo-build-facts.md` § Test run on an existing database |
| `hand_on` | `yes`: the caller owns the forwarded lease from then on; `no` releases it when the run ends |
| `log_mode` | `warn` is refused because it hides the pass summary. A `--log-level` in the brief's extra flags is placed after the default and wins |
| `fresh_venv` | `true` makes the executor rebuild the series' venv before it acquires a lease; a catalog row with no venv gets one built the same way without asking. A forwarded `INSTANCE_HANDLE` fixes the interpreter |
| `languages` | reaches `instance_build` as its `languages` argument; optional for `create` / `init` / `run-tests`; omit or pass `none` for `en_US` alone |
| `skip_auto_install` | the executor passes it on every build of the dispatch; the tool applies it where the series has the option and says so |
| `context` | `doc` fits a module's own documentation, which shows the module alone. A capture of the product as users run it (a documentation site) passes `skip_auto_install: false`, so every module Odoo auto-installs on top of the listed ones is there |

## Park, resume and drop

`resume` brings a parked instance back on its own coordinates and never rebuilds or installs
modules. A `drop` destroys the database of an `ephemeral` lease; the database of an `exclusive` or
`shared` lease stays. A database no lease of this run created - a declared one, one a human made,
one an earlier `exclusive` lease left behind - is the human's to remove: the guarded script route
is in `${CLAUDE_PLUGIN_ROOT}/docs/reference/INSTANCE-ALLOCATION-GUARDS.md` § 6.3.
