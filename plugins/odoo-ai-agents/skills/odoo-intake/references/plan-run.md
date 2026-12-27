# Running a plan (the main agent, inline)

**Contents:** Inputs, invariants, run start - Loop - `integrate` - Node brief - Run file (`<ISOLATE_DIR>/run-<id>.json`, `schema_version: run/2.0`)

The main agent runs an approved writes-files plan by this file. The plan's shape (node fields,
graph, default tail): `${CLAUDE_PLUGIN_ROOT}/skills/odoo-intake/references/plan-mode-schema.md`.

**Inputs.** The approved plan; `SHARE_DIR` and `ISOLATE_DIR` captured once; the run file
`<ISOLATE_DIR>/run-<id>.json` intake Phase P wrote; each repo's Capability Card.

**Invariants, checked before the first launch.** Two nodes with no path between them share no
module and no file glob; `depends_on` has no cycle; every node that can change code precedes
`integrate`; `migration` follows every coding, test, review, acceptance, i18n and docs node of
its repo and `integrate` follows `migration` - the planner never drops or moves it; `merge` follows `integrate` (`merge-site` follows `docs-site` and, where the plan has one, `merge`) and is a human gate; every repo that has a coding node has a verification node
on `integrate`'s path covering its coding nodes' modules (a docs repo and a docs-only plan have none). A failed invariant is a plan error:
return it to `odoo-planning` with the finding; never patch the plan yourself.

**Run start.** Fork ONE `run-integration` branch per repo that has an `integrate` node from its base through `git-ops`
(`${CLAUDE_PLUGIN_ROOT}/skills/_shared/integration-loop.md`), and before creating this run's own
`<ISOLATE_DIR>/integration/<slug>/`, reap abandoned ones - age alone never decides, the
correlating run's own top-level status must prove terminal
(`${CLAUDE_PLUGIN_ROOT}/snippets/visual-evidence-lifecycle-contract.md` § 3.6):

```bash
command -v jq >/dev/null 2>&1 && find <ISOLATE_DIR>/integration/ -mindepth 1 -maxdepth 1 -type d -mmin +1440 -print0 |
  while IFS= read -r -d '' d; do
    case "$(jq -r '.status // empty' "<ISOLATE_DIR>/run-$(basename "$d").json" 2>/dev/null)" in
      DONE|BLOCKED|NEEDS_CONTEXT) rm -rf "$d" ;;   # proven terminal
      *) : ;;                                       # absent, unreadable or NEEDS_NEXT: never delete
    esac
  done
```

**Loop.** A node is ready when every `depends_on` is `DONE` or `SKIPPED`.
1. Evaluate `when:` with a tool (a `git-ops` request for the diff, `instance_i18n_export`, the SRS
   file) and write the evidence to the worklog; false -> `SKIPPED`.
2. A node that writes source gets a worktree from `git-toolkit:git-ops` under `worktree_root`
   (`project_dir` axis `worktree`, `name` = the node id) starting at the repo's `run-integration`
   branch; `inputs.worktree_path` records it. Before a build node that creates a NEW module is
   launched, claim the module, and classify a coder's `BLOCKED: manifest dependency <dep>
   unresolved`, as the launcher of
   `${CLAUDE_PLUGIN_ROOT}/snippets/module-coordination-ledger.md`.
3. Launch the node's agent at its `model` with the brief of § Node brief (every launch in one
   message when several nodes are ready and their file sets are disjoint; the in-flight weight
   stays inside `concurrency-guard.md` Mode B; the reason letter of launch economics goes to the
   worklog). A skill node is invoked inline; a workflow node through `workflow-chaining`.
   Before a docs node, compose the change's feature list from the SRS acceptance criteria and the
   node objectives - one line per added, changed or removed user-visible feature, with its UI
   label - write it to `<ISOLATE_DIR>/docs/change-<slug>.md` and pass that path as `CHANGE`
   (`docs-module`) or `FROM CHANGE` (`docs-site`). The two docs nodes capture on different builds
   (`${CLAUDE_PLUGIN_ROOT}/snippets/docs-after-change.md` § One capture instance per build shape):
   `docs-module` takes the `odoo-i18n` export instance when one was handed on, `docs-site` builds
   its own. A product defect a docs or `video` node reports is a finding of the change's fix
   round (`${CLAUDE_PLUGIN_ROOT}/snippets/fix-round.md`, the count continues) before
   `integrate`; then only the shots and scenes that show what the fix changed are taken again.
4. On return, record `status`, `produced`, the commit range and the evidence paths in the run
   file. A build node's return that lacks a line of the coder's § Return goes back to that coder
   once (`SendMessage`) for the missing step. Its range then gets its mechanical review before
   it is integrated: launch
   `odoo-code-reviewer` `MODE: R1` (`model: haiku`; brief:
   `${CLAUDE_PLUGIN_ROOT}/skills/odoo-code-review/references/agent-prompts.md`, `DIFF_PATH` =
   the diff file the coder returned, `RUN_MODULES` = the modules earlier nodes changed), send
   its CRITICAL and HIGH findings to that node's coder with `SendMessage` once, and resume the
   same reviewer once with the diff file of the fix; a finding the coder returns as
   `not a defect` or that is still open joins the ruling of `fix-round`, its MED and LOW the
   debt list. Its report path joins the run's `R1_FINDINGS`. Then
   cherry-pick a source node's range onto `run-integration` through `git-ops`
   (`${CLAUDE_PLUGIN_ROOT}/skills/_shared/integration-loop.md`; a node that lands its own PR is
   exempt); a continuation `next[]` entry
   with confidence >= 0.5 becomes a dynamic node, below 0.5 a suggestion in the summary.
5. A coder's `NEEDS_CONTEXT` under `disputes: ruling` or `disputes: design` carries evidence
   against the ruling or the design: resume that document's author with it once, then the coder
   with the answer (`odoo-coding` step 6); never a relaunch. Any other worker that
   returns `BLOCKED` or `NEEDS_CONTEXT` is launched once more one
   tier higher with its own artifacts as `PRIOR_FINDINGS`; after a second failure the node is set
   aside with its evidence, the nodes that do not depend on it run on, and the run's final report
   presents it for a decision. A resumed round (a fix, a verification of a fix) goes to the SAME
   agent with `SendMessage`, never to a new launch.
6. **Verdict currency.** Before `integrate`, compare the `run-integration` tip the last green
   verification recorded with the live tip (a `git-ops` request for it); they differ -> re-run that
   verification node on the new tip. A `.po`, `.pot` or `migration` change alone does not change behaviour and
   does not trigger it.
7. **Human gates** under the approved plan are exactly `merge` and any other outward or
   irreversible operation (`${CLAUDE_PLUGIN_ROOT}/snippets/planning-gate-contract.md` rule 4), each a text question. At a gate: write
   the state to the run file, ask (`approve / skip / cancel`), end the turn; on the reply read the
   run file and continue. Nothing under the plan enters Plan Mode, and a node's skill presents no
   plan of its own (it writes its plan into its report). A finished node is never a reason to stop.
   An unattended run asks nothing (same file, § Unattended runs).
8. The run file is the truth for resuming after a broken session: a node left `RUNNING` is
   reconciled against the worktree and the worklog before any re-launch. Workers write detail to
   `ISOLATE_DIR` and return a short report (status, paths, numbers).
9. When the session runs at an expensive tier, the whole loop may be handed to one
   general-purpose `sonnet` agent with the plan and this section; it reports back at each gate
   (launch economics reason e).

**`integrate`.** When every non-tail node of the repo is `DONE` or `SKIPPED` and the verdict is
current: run `${CLAUDE_PLUGIN_ROOT}/scripts/lib/migration_gate.py check` (base tree = the branch
base, head = `run-integration`; a `FAIL` goes back to the `migration` node), then the pre-PR
lint-class gate over the aggregate diff (the module set of
`${CLAUDE_PLUGIN_ROOT}/snippets/lint-gate-modules.md`, through `odoo-instance`), then invoke
`git-toolkit:git-ops` to rewrite the history of `run-integration` above its base as one commit
per module, base modules first and dependents after (the tree unchanged by the rewrite; a
module the run adds or removes carries in its commit the changes this forces in other modules),
push it and open ONE PR against the principal branch (update it when a resumed run finds one
open); its body carries what the fix round handed over: the open causes, the expected values
that changed, the debt left. A fix made once the PR is open is folded into the commit it corrects
(`${CLAUDE_PLUGIN_ROOT}/snippets/commit-history.md`). A
commit in the middle of the series may not pass the tests of a module that depends on a later
one; the CI verdict is taken at the branch tip. `monitor` and `merge` are plan nodes, never
materialized twice.

## Node brief

A build node gets the fields of
`odoo-coder` § You receive, filled from the plan: `NODE`, `REQUEST` (= `inputs.objective`, then
"Done when:" and `inputs.acceptance` verbatim), `MODULES` (`name @ path`, dependency order),
`WORKTREE_PATH`, `ODOO VERSION`, `PROFILE`, `SHARE_DIR`, `ISOLATE_DIR`, `RUN_ID`, `WORKLOG`,
`DESIGN_DOC`, `MASTER_DESIGN_DOC`, `SRS`, `RECON`, `DOMAIN`, `SELF_PROVISION: worktree-addons` or
an `INSTANCE_HANDLE` with `ADDONS_PATH`, `SURVEY` (`none` when none), `CONSTRAINTS` (the cross-module
assertions of the plan's Block 3, and that every commit of the node, a fix included, is requested plainly:
`integrate` shapes the history, and a fix folded into a commit already on `run-integration`
cannot be picked onto it). A build node edits a module's `version` or `migrations/` only when its
brief asks for it; what existing data of the same series needs goes in its worklog for the
`migration` node (a node of a series upgrade or a forward-port writes no such note). Return: the
commit range `<base>..<head>` on the node's branch and its diff file. A tail
node gets the brief of its skill's `references/` file (`odoo-code-review`, `odoo-acceptance`,
`odoo-i18n`, `odoo-doc-illustration`; `odoo-ui-review` takes the inputs its body lists) with `WORKTREE_PATH: <repo>/run-integration` and
`SELF_PROVISION: worktree-addons` where the agent builds its own instance (i18n always: an export
build needs demo data and the target languages, which a test lease cannot provide). `migration`
(`odoo-data-migration`, which launches `odoo-coder` in `MODE: migration` and an R1 review) gets `WORKTREE_PATH: <repo>/run-integration`, `ODOO VERSION`, `DESIGN_DOC`, `WORKLOG` and the changed
modules that satisfy its `when:`. `odoo-doc-site`
gets `CODE_WORKTREE: <code repo>/run-integration`, `RUN_ID` and `FROM CHANGE` instead of
`WORKTREE_PATH`: the docs repo has no run-integration tree. A verification
node: `OPERATION: run-tests`, `SERIES`, `MODULES` (= `node.modules`), `MODE: fresh`,
`PERSIST: ephemeral`, `SELF_PROVISION: worktree-addons`, `WORKTREE_PATH`, `SHARE_DIR`,
`ISOLATE_DIR`, `WORKLOG`, `GATE_ROLE: node-verify`, `TEST_TAGS` per
`${CLAUDE_PLUGIN_ROOT}/snippets/test-scope-contract.md`.

## Run file (`<ISOLATE_DIR>/run-<id>.json`, `schema_version: run/2.0`)

Written once by intake Phase P, then only by the runner. `run_id`, `intent`, `autonomy`
(`auto | step | plan | unattended`), `decisions[]` (each choice the run took without asking: what,
the evidence, what changing it takes), `status`, `cursor`, `budget`, `repos[]` (one Capability Card per repo:
`id` origin-derived, `base`, `verify`, `commit`, `confidential`, `worktree_root` from
`project_dir` axis `worktree`; the docs repo's entry has no `worktree_root`), `nodes[]` (the fields of `plan-mode-schema.md` § Block 1 plus `status`
`PENDING|READY|RUNNING|DONE|FAILED|SKIPPED|BLOCKED|NEEDS_CONTEXT`, `produced`, `contract` = the last
continuation block), `fix_round` (`{round, open, ruling, debt}` while a round of `fix-round.md` is
open, else absent), `dynamic_nodes[]`, `gate_log[]`, `completion`. A node that uploaded a video
records it in its `produced.videos[]`: `{video_id, lang, purpose, watch_url, embed_url,
embedded_in: [<repo id>#<PR number>, ...]}` - what `publish-videos` reads to know which video
belongs to which PR; the runner fills `embedded_in` when `integrate` returns the PR. `repo: null` only for a node
that writes into no repository and gates no delivery; every source-writing, verification,
`integrate` and tail node names a declared `repos[].id`. Resume: skip `DONE` nodes, continue at
the first ready node in topological order.
