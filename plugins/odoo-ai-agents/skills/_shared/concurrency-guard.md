# Concurrency guard - fan-out caps, shared session, instance and browser (SSOT)

## Fan-out caps

- **Mode A** (the default): at most 3 subagents, fork workers or parallel MCP legs at once; more
  work goes in batches of 3.
- **Mode B**, for a skill that names it: at most 8 weight units in flight - haiku 1, sonnet 2,
  opus 4, fable 8 (always alone). Workers that write to a shared module or worktree each own a
  disjoint file set recorded in the coordination ledger
  (`${CLAUDE_PLUGIN_ROOT}/snippets/module-coordination-ledger.md`).

Model and effort of a launch: `${CLAUDE_PLUGIN_ROOT}/skills/_shared/launch-tiers.md`.

## OSM session-pin race (`set_active_version` and `set_active_profile`)

Both pins are server-side state of one MCP session that a parent and its subagents share, last
write wins. So every call passes a CONCRETE `odoo_version` and `profile_name`: never `'auto'`,
never an omission, in multi-version and multi-profile flows too. `set_active_version` (and
`set_active_profile` for a tenant profile) is called once at bootstrap as the reachability probe
and never relied on afterwards. An unknown version is a `NEEDS_CONTEXT`.

## Odoo instance allocation (DB / port)

A mutation (tests, `init`, `update`, a throwaway server) never reuses the declared database or
port: another agent or session may hold it. `lease_acquire` mode `ephemeral` gives a database and
ports of your own; `exclusive` gives up isolation (say so in your report); a read-only attach
needs no lease. A refused acquire is not a degrade: follow the remedy of its error code. Protocol:
`${CLAUDE_PLUGIN_ROOT}/snippets/instance-resolution.md` § Allocate; release or park before your
terminal status: `${CLAUDE_PLUGIN_ROOT}/snippets/resource-teardown-contract.md` T1/T3.

## Browser exclusivity

One driver per browser MCP family at a time (chrome-devtools, playwright, pagecast; headed and
headless count as separate families). Distinct families may run in parallel, RAM permitting, with
at most 2 state-mutating drives at once. Close-before-done:
`${CLAUDE_PLUGIN_ROOT}/snippets/resource-teardown-contract.md` T2.
