# Plan schema (writes-files Approach)

**Contents:** Block 1 - Node list - Block 2 - Dependency graph - Block 3 - Assignment - Default tail - Rejection flow

**SSOT owned by `odoo-planning`** (authored by its `odoo-planner` agent, or filled by the main
agent from the default tail for a one-node change).

Load this when the approved Approach has `output_mode = writes-files`. The plan has three blocks
and a run header; the main agent runs it by
`${CLAUDE_PLUGIN_ROOT}/skills/odoo-intake/references/plan-run.md`. `nodes` and `edges` are the ONLY
ordering statement a plan makes: no field, header, annotation or grouping construct batches nodes
together.

**Run header** (above Block 1): `odoo_version: <concrete series>`; optional
`osm_profile: <name|none>`, `grounded: osm | hybrid | local-source | ungrounded`. Resolve
`odoo_version` by the rungs of `${CLAUDE_PLUGIN_ROOT}/snippets/project-facts-resolution.md`,
never a silent default.

## Block 1 - Node list

The plan's unit is the **node**: one piece of work with one owner. A node is NOT a module; one
node MAY span several modules, and one module MAY be covered by several nodes when the changes
must land separately. Each node carries:

| Field | Value |
|---|---|
| `id` | short, stable, kebab-case, unique; named for the WORK, never for a module |
| `objective` | the BUSINESS result in one line: who is helped and which job gets done; never a technical end-state ("add field X" names HOW, which belongs to the design and the coder). A tail node states the outcome it protects |
| `modules` | technical names the node touches, in dependency order (`${CLAUDE_PLUGIN_ROOT}/skills/_shared/odoo-module-graph.md`); omitted for a node that touches no module. On an `odoo-instance` node this IS the suite scope |
| `approach`, `approach_kind` | the skill, agent or workflow; `skill | agent | workflow | inline | integrate` |
| `agent`, `mode` | the agent the node launches and its `MODE` (e.g. `odoo-code-reviewer` `R2`), when the node launches one directly |
| `model`, `effort` | the launch tier (`haiku`, `sonnet`, `opus`, `fable`) and effort (`low`, `medium`, `high`, `xhigh`) of an agent node: from `build_tier_hint` for a build node, else the default tail's tier and the effort row of `${CLAUDE_PLUGIN_ROOT}/skills/_shared/concurrency-guard.md` § Effort that fits the node's work. A skill node is invoked inline and carries none: it runs in the runner's context and model |
| `build_tier_hint` | a build node: the tier and effort the planner set from the design's hints for the units the node carries, with the six-item checklist (`${CLAUDE_PLUGIN_ROOT}/skills/_shared/concurrency-guard.md` § 5.1); the runner checks presence |
| `business_function`, `audience` | the unit's Domain line (`${CLAUDE_PLUGIN_ROOT}/snippets/business-taxonomy.md`); `audience: n/a` for a unit with no user-facing screen |
| `when` | a condition the runner evaluates with a tool before launching (§ Default tail); absent = always |
| `depends_on` | node ids; the only ordering statement |
| `files_in_scope` | file globs the node writes; two nodes that may run in parallel must have DISJOINT sets, else they are ordered by `depends_on` |
| `inputs` | `objective`, `acceptance` (verbatim, with their SRS or design pointer), `survey` (`none` when none), optional `recon_findings`, `needs_worktree`; a workflow node also carries `workflow_inputs` - every input of the YAML's `inputs:` block that changes the outcome, with the value decided and WHY (`video-produce`: `destination` from the odoo-media `youtube_check` of the purpose, `languages` = the union of the embed targets' languages, `targets`) - never left to the YAML's default silently |

**A node's module set is closed under "same landing moment":** two modules belong in ONE node
when no other node depends on one without the other, neither needs independent revert, and
neither needs deeper reasoning than the other. Any of the three fails -> two nodes ordered by
`depends_on`.

For a multi-repo delivery, one Repo Capability Card per repo (`repos[]` below).

## Block 2 - Dependency graph

`nodes` + `edges` (`type`: `technical | business-logic | data-flow`, with a `reason`), a
`topological_order`, a `critical_path`, `cycles` (`[]` for a valid DAG). Edges you MUST emit: a
module-dependency edge whenever node Y touches a module that `depends` on a module node X touches
(auto-inferred per `odoo-module-graph.md`); a verification edge from every `odoo-instance` node to
each node it proves; the tail edges of § Default tail.

Render Block 2 as a fenced ```text ASCII graph (never mermaid; only `-`, `|`, `+`, `>`, `[`, `]`):
one box per node with `[repo: <repo>] [agent: <agent> <mode> @ <model>]` or `[skill: <skill>]`,
each module `(NEW)` or `(existing)` (evaluated once, the same tag everywhere), a `depends-on:` line
and a `when:` line, listed in topological order, then a flat edge list (`X --> Y` = Y depends on X).
Template:

````
## Block 2 - Dependency graph

```text
  [billing-core] [repo: fleet-addons] [agent: odoo-coder @ sonnet]
      modules: fleet_billing (NEW)
      depends-on: (none)

  [billing-accounting-bridge] [repo: fleet-addons] [agent: odoo-coder @ haiku]
      modules: fleet_billing_account (NEW), fleet_billing (NEW)
      depends-on: billing-core

  [verify] [repo: fleet-addons] [skill: odoo-instance]
      modules: fleet_billing, fleet_billing_account
      depends-on: billing-accounting-bridge

  [review-r2] [repo: fleet-addons] [agent: odoo-code-reviewer R2 @ sonnet]
      depends-on: verify
  [acceptance] [repo: fleet-addons] [agent: odoo-qa-tester A1A2 @ haiku]
      depends-on: verify
      when: the diff touches a screen, a menu, a controller, or a state change of a model with a workflow
  ... every other node of § Default tail, one box each in this form, down to
  [merge] [repo: fleet-addons] [skill: odoo-pr-monitoring]   human gate, always
      depends-on: monitor

  Edges:
    billing-core --> billing-accounting-bridge
    billing-accounting-bridge --> verify
    verify --> review-r2
    verify --> acceptance
    ... one line per `depends_on` entry
    monitor --> merge
```
````

A second repo adds a sibling tail in the same order, every node tagged `[repo: <repo-2>]`, and
its own `integrate`: N repos = N PRs.

A skill node that lands its own PR (`odoo-doc-site`) is the exception. Its repo is the docs repo,
tagged on the node, and only `monitor` and `merge` on that PR follow it: that repo has no
`integrate`, no `run-integration` branch and no verification node, and the cherry-pick of `plan-run.md` Loop step 4
does not apply to the node. The docs repo's `repos[]` entry: `id` = the site row's `key`, `base` =
the series branch; `odoo-doc-site` creates the worktree itself.

**Design is an INPUT to this plan, never a node of it.** No node's `approach` is
`odoo-solution-design` and none launches `odoo-solution-architect` except `fix-round` for its
ruling; the design is read by pointer and approved before the plan exists. A design is optional at every complexity level
(`${CLAUDE_PLUGIN_ROOT}/snippets/planning-gate-contract.md` § Mandatory-planning rule); its absence
is carried as `none`, never a node.

**Data source.** The node graph is the planner's: it keeps the dependency edges of the design's
`dag_layers` (`${CLAUDE_PLUGIN_ROOT}/snippets/master-child-design-contract.md`) and decides the
partition, the order and what runs in parallel;
`(NEW)` vs `(existing)` from `odoo-module-graph.md`. Every repo that has a coding node carries at least ONE
`odoo-instance` node on `integrate`'s path whose `modules` cover every module a coding node of that
repo names (never a PR on a red suite); its `modules` grow monotonically down the graph
(`${CLAUDE_PLUGIN_ROOT}/skills/_shared/regression-scope.md`). A cross-module acceptance criterion
is owned by the verification node whose `modules` cover every module it spans, named on that
node's Block 3 line.

## Block 3 - Assignment

One line per node: `node -> agent <mode> @ <model>/<effort> | skill | workflow (size S/M/L/XL)`, the
node's **acceptance criteria** (business-observable outcomes that make the `objective` true,
each with its SRS or design pointer - never "field X exists") and the repo's **verify command**.
For a criterion that spans several modules, name on the owning verification node which
assertions cross a module boundary. A workflow is ONE node (`files_in_scope` = its `output_dir/`);
its phases stay in the `.workflow.yaml`. The plan for a single-node change is the node plus the
default tail.

## Default tail

The planner copies this tail after the last verification node and adapts it with a reason
written in the plan (an SRS with a language criterion puts `i18n` before `acceptance`). A position the run does not have is skipped in
place; the rest keep their order.

```yaml
- id: review-r2
  approach: odoo-code-reviewer
  approach_kind: agent
  agent: odoo-code-reviewer
  mode: R2
  model: sonnet
  depends_on: [<last verify>]
  # R1_FINDINGS = the R1 report of every build node (plan-run.md, Loop step 4).
  # R3 (mode R3, model opus) is launched in the same message as R2 and R2 waits for its report
  # when the unit's business_function is on the specialist list of business-taxonomy.md or
  # recon.md meets the thresholds of concurrency-guard.md section 5.2
- id: acceptance
  approach: odoo-qa-tester
  approach_kind: agent
  agent: odoo-qa-tester
  mode: A1A2
  model: haiku
  # model sonnet when a Given needs a fixture built (concurrency-guard.md, Model-tier selection)
  depends_on: [<last verify>]
  when: the diff touches a screen (odoo-ui-contract.md), a menu, a controller, or a state change of a model with a workflow
  # steps 2-3 of odoo-acceptance (scope, oracle readiness) run before this launch; A4 (mode A4,
  # model sonnet) follows by its step 5
- id: ui-review
  approach: odoo-ui-review   # invoked inline with SCREENS = the screens the diff touches, the design's MOCKUPS and SELF_PROVISION: worktree-addons
  approach_kind: skill
  depends_on: [<last verify>]
  when: the diff touches a screen (odoo-ui-contract.md)
- id: fix-round
  approach_kind: inline
  approach: the rounds of ${CLAUDE_PLUGIN_ROOT}/snippets/fix-round.md over the reports of review-r2, acceptance and ui-review
  depends_on: [review-r2, acceptance, ui-review]
- id: i18n
  approach: odoo-translator
  approach_kind: agent
  agent: odoo-translator   # one launch per language of the deployment catalog
  model: sonnet
  depends_on: [fix-round]
  when: instance_i18n_export on the stable tip yields a msgid the committed .pot lacks or changed
- id: video   # the narrated videos the plan's Video: line names, uploaded unlisted so their URLs exist before the docs that embed them
  approach: video-produce   # workflow_inputs: destination youtube:<purpose>, video_type (marketing for the store page, tutorial for the guide), languages = the union of the embedding surfaces' languages, targets = those surfaces
  approach_kind: workflow
  depends_on: [i18n]
  when: the plan's Video: line is not none
- id: docs-module
  approach: odoo-doc-illustration   # invoked inline with CHANGE = the change file and the watch URLs of produced.videos by purpose - VIDEO = marketing (the store page), GUIDE VIDEO = docs (the guide) - (plan-run.md, Loop step 3); never the bare odoo-doc-writer
  approach_kind: skill
  depends_on: [i18n, video]   # video only where the plan has it
  when: the change is user-visible and a changed module ships doc/ or static/description/, or the user asked for module docs
- id: docs-site   # tagged with the docs repo; lands its own PR; only monitor-site and merge-site follow it
  approach: odoo-doc-site   # invoked inline with FROM CHANGE = the change file; it builds its own capture instance (plan-run.md, Loop step 3)
  approach_kind: skill
  depends_on: [docs-module]
  when: a docs site is declared for the product and the change is user-visible, or the user asked for site docs
- id: migration   # the ONLY node that edits a module version or writes a migration script; last before integrate
  approach: odoo-data-migration   # one smallest-step version bump per module changed outside its tests; a migrations/<series>.<version>/ folder only where existing data of the series must change
  approach_kind: skill
  depends_on: [i18n, docs-module]
  when: a module that was installable before this change has a change outside its tests, and a fresh install of it passed
- id: integrate
  approach: git-toolkit:git-ops   # migration_gate.py check, pre-PR lint over the aggregate diff, one commit per module in dependency order, push, ONE PR per repo; a demo video of the change rides as the PR attachment (video-destination.md)
  approach_kind: integrate
  depends_on: [migration]
- id: monitor   # OPTIONAL and OFF by default: polling costs tokens on every tick; on only when the user asked for the PR to be watched
  approach: odoo-pr-monitoring
  approach_kind: skill
  depends_on: [integrate]
  when: the user asked for the PR to be watched
- id: merge   # the human gate, always; without monitor it is ONE question ("merged on GitHub, or merge it now?") and one git-ops merge or READ
  approach: odoo-pr-monitoring   # with monitor; without it: inline, git-toolkit:git-ops
  approach_kind: skill
  depends_on: [monitor]   # [integrate] when monitor is skipped
- id: monitor-site   # tagged with the docs repo; watches the PR odoo-doc-site opened; same when: as monitor
  approach: odoo-pr-monitoring
  approach_kind: skill
  depends_on: [docs-site]
  when: the user asked for the PR to be watched
- id: merge-site   # the human gate, always; the docs PR never merges before the code it documents
  approach: odoo-pr-monitoring   # with monitor-site; without it: inline, git-toolkit:git-ops
  approach_kind: skill
  depends_on: [monitor-site, merge]   # merge only where the plan has a code repo's merge
- id: publish-videos   # every video a node of this plan uploaded unlisted goes public once the PR that embeds it is merged
  approach_kind: inline
  approach: >-
    when the run resumes after the owner merged (or merges here), ONE git-ops READ of each
    embedding PR's merged state; for every video of the run file's produced.videos whose
    embedded_in PRs are all merged, the odoo-media tool youtube_set_privacy (channel = its
    purpose, privacy public); no polling, no tick - the run is resumed by the owner's word
  depends_on: [merge, merge-site]   # whichever of the two the plan has
  when: a node of this plan published a video to a channel (produced.videos is not empty)
```

**The documentation target is decided once, from facts, by the Documentation routing rule of
`odoo-intake`** (module, site, both or none). The plan gate shows ONE line, `Docs: <module | site |
both | none> - <the facts that decided it>`, so the user can change it; `none` drops `docs-module`
and `docs-site` with the user's reason written in the plan. What the change file holds and which
modules it leaves out: `${CLAUDE_PLUGIN_ROOT}/snippets/docs-after-change.md`. Beside it the gate
shows `Video: <store | guide | both | none> - <the facts that decided it>`, decided by the same
rule; `none` drops the `video` node. A docs-only request (target `both`)
is a plan with the nodes `docs-module` then `docs-site`, the code repo's `integrate` and `merge`,
the docs repo's `merge-site`, `publish-videos` when a video was uploaded, and no build,
verification or monitor node: no coding node exists, so there is no module set for
`odoo-instance` to cover and nothing to poll - the merge gates are one question each.

## Rejection flow

A `refine` at the plan gate loops back to the plan, never to execution: Plan Mode is still open
after the rejected `ExitPlanMode`, so the gate owner adjusts the nodes (objective, acceptance,
scope, files, assignment, size) in the harness plan file itself and presents again; the planner
rewrites the state-root plan once, after `approve`, before Phase P. `cancel` stops. Never launch a
writes-files node, nor the planner, off a rejected plan while Plan Mode is open.
