# Module Coordination Ledger (cross-run / worktree)

One run cannot see whether a module it depends on is being built right now by another run or
worktree, was built elsewhere, or is absent. The ledger records that, and turns a coder's raw
`BLOCKED: manifest dependency <D> unresolved on addons-path` into a specific decision.
Inside one run every node's worktree forks from the `run-integration` branch and its coder
provisions on its own tree (`${CLAUDE_PLUGIN_ROOT}/snippets/instance-handle-contract.md`
§ Worktree-addons carve-out), so the ledger matters across runs only.

## The tool

`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/lib/module_ledger.py --root <SHARE_DIR>/coordination/modules <verb>`
is the only thing that reads or writes the ledger: never create, edit or remove an entry by hand.
Resolve `<SHARE_DIR>` once per run with `project_dir` (axis `share`, `cwd` = your worktree;
`${CLAUDE_PLUGIN_ROOT}/snippets/state-root-resolution.md`): it is the same for every linked
worktree of one repository and different for unrelated repositories. When `project_dir` returns
`PROJECT_DIR_UNRESOLVED`, run with no ledger and log that; never invent a location.

| Verb | Use |
|---|---|
| `claim --run <run id> --worktree <absolute worktree> <module>...` | take the modules; `held` lists the ones another run holds, each with that run's entry |
| `state --run <run id> --status building\|done\|failed <module>...` | move your own entries |
| `heartbeat --run <run id>` | say the run is still at work |
| `release --run <run id> [<module>...]` | remove entries of that run |
| `list` | every entry, with whether it is still alive |

`<run id>` is the worklog run-or-slug, reused - never a new id. Every call prints one JSON object;
exit 1 means a module is held by another run or was refused, and the object names the holder.

## Ownership

The ledger belongs to the LAUNCHER of the node's coder: the plan runner for a build node of a
plan, `odoo-coding` for a change with no plan. It alone calls the tool and drives the wait below.
`odoo-coder` never does: it runs its dependency pre-flight and returns the raw `BLOCKED`.

## Claim

The node claims; the key is the module's technical name. The launcher claims EVERY module of the
node's `modules` list in one `claim` call before dispatching the node's coder. Exactly one run
holds a module, and a module the run already holds stays its own. A module another run holds
keeps every module the call won and re-queues the whole node behind the wait of case 3.

## States

`claimed -> building -> done | failed`, and nothing else: `building` when the module's coder is
dispatched; `done` on the module's DONE (built, reviewed, committed); `failed` on a terminal
BLOCK. The launcher sends `heartbeat` on every dispatch-loop tick, and at run end leaves none of
its entries `claimed` or `building`: a module it claimed and did not build is released.

A coder dispatch that ends without a parseable Continuation Contract (a harness error, an empty
return, a status outside the four terminal values) moves its modules to `failed` at once, with no
staleness wait: the dispatch provably ended. On doubt whether a real report came back, `failed`;
a module whose coder did return a valid report is never failed on suspicion.

## End of an entry

An entry stays while it tells other runs something. The tool removes it at the next claim once
its worktree is gone, or 30 days after it became `done` or `failed`. An entry of ANOTHER
run is released only on the human's word, when that run is dead and its worktree was kept:
`release --run <that run's id> <module>`.

## Decision table - `BLOCKED: manifest dependency <D> unresolved`

The launcher evaluates in order; the first match wins:

1. `D` is on the effective addons path: a false alarm - re-run the pre-flight and proceed.
2. `D` is a module of THIS run still `claimed` or `building`: a dispatch-ordering error - re-queue
   the dependent after `D` is done.
3. Another `run_id` holds `D` `claimed` or `building` with a fresh heartbeat: wait and re-queue,
   bounded by the staleness count; then case 6.
4. `D` is `done` but not on this worktree's addons path: `BLOCKED: dependency <D> was built in
   run <X> - integrate/rebase it onto this worktree before continuing`.
5. `D` is `failed`, in this run or another: `BLOCKED: prerequisite module <D> failed in run <X>`.
6. `D` is absent from the ledger, or its heartbeat is stale: `BLOCKED: missing prerequisite
   module <D>`.

## Staleness

An entry is stale when its `heartbeat_at` has not advanced across 3 dispatch-loop ticks - ticks,
not wall-clock: a slow build advances its heartbeat every tick, a dead one never does. Absence is
the honest fallback: the ledger only upgrades case 6 to a more specific case when a fresh entry
proves it, and on any doubt the answer is case 6.
