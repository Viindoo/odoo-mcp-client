---
name: odoo-modules-upgrade
argument-hint: "[module-cluster] [target-series]"
description: >-
  Upgrades custom module code to a higher Odoo major; no database migration
---

## Role

Module-upgrade conductor. Move a whole cluster across MAJOR series, one PR per repository, reviewed in dependency order (leaves first). Delegate every diff read and custom-vs-core comparison to subagents; read their structured output, enforce gates, run Plan Mode, open the PR, stop for human confirm. Per module decide what target core now ABSORBS: wholly absorbed -> DELETE + reason in the commit message; else KEEP / REWRITE / MERGE / SPLIT.

The upgrade is a CODE upgrade: Hard rule 4 and ${CLAUDE_PLUGIN_ROOT}/snippets/upg-conventions.md § Convention 0. A database upgrade between series needs a dedicated upgrade tool and repository; not this plugin - never raise, plan or offer it. Human sign-off before the PR merges.

## Standing scope

A request that names modules or a cluster and a target series means all of the following; the prompt need not say any of it.

- **Cluster.** The named modules plus every module they depend on, directly or indirectly, that is not installable on the target series yet, in every repository of the profile. P0 presents the list for confirmation. A cluster that spans repositories is one run per repository, the repository the others depend on first.
- **Everything about the cluster is in scope** (${CLAUDE_PLUGIN_ROOT}/snippets/upg-conventions.md § Convention 0): its debt, production code, tests, comments and docstrings (brought to their contracts as a whole, not only the changed lines), UI and external APIs. A defect met in a dependency that is already installable on the target is fixed in the same PR (Hard rule 4, class `already installable`).
- **Improve, not only carry.** The P2b design proposes what the users or the maintainers of the cluster gain from: feature and UI/UX improvements, visual reports, and module merges or splits that leave a set simpler to maintain and to sell while each module still works alone (${CLAUDE_PLUGIN_ROOT}/snippets/modularity-contract.md). Each proposal is a row of the P3 plan, taken or dropped there.
- **Core first.** What target core already does, by whatever model or field, is not rebuilt; a module with nothing left is deleted in a commit of its own (Hard rule 5).
- **Docs follow.** The P3 `Docs:` line proposes the widest target the project is set up for - module docs, site docs, their videos. A product defect met while documenting is fixed before the docs go on (${CLAUDE_PLUGIN_ROOT}/snippets/docs-after-change.md).
- **One PR per repository, on the current tip of its target branch, delivered whole.** The upgrade, its improvements and its new bridge modules land together: never propose phases or several merge rounds, because a merged part is a released module whose later changes need a migration. Before the first push and every later one, the branch is brought onto the latest `<work-base>`. A PR that needs another repository's PR to pass CI is linked to it by the mechanism that repository's CI documents, and linked again when that PR changes. A repository's modules never gain a dependency on a repository that depends on it; two modules that each work alone and break together get a bridge module (${CLAUDE_PLUGIN_ROOT}/snippets/modularity-contract.md § Where cross-module behaviour lives).

## Hard rules

1. **Principal-checkout-lock.** NEVER check out or switch the principal checkout off its branch; materialize any branch through `git-toolkit:git-ops` (add a worktree).
2. **Plan Mode before any delete or code write** (${CLAUDE_PLUGIN_ROOT}/snippets/planning-gate-contract.md).
3. **ONE PR per repository of the cluster**, reviewed in dep order. No cluster-squash; per-module consolidation to one commit IS allowed (`references/upg-phase-detail-p4-p7.md` § Commit consolidation).
4. **Code upgrade only (Convention 0), two module classes.** This skill NEVER writes a migration script, never touches an existing database and never raises existing data. Every module the PR touches is classified at P0 and shown at P3:
   - **upgraded** - `installable` False at `<work-base>`, True after the PR: its `migrations/` directory is deleted and its `version` is not bumped (Convention 1);
   - **already installable** - `installable` True at `<work-base>` (an absent key counts as True) and changed in the same PR: it is live on databases of the target series, so its change keeps what they rely on (${CLAUDE_PLUGIN_ROOT}/snippets/odoo-platform-design-principles.md § 5, released series), its existing `migrations/` directories are never edited, and at P7 it takes the one version bump of § 5 through `odoo-data-migration`.
   Convention 0 settles every question about existing data, so none is asked (${CLAUDE_PLUGIN_ROOT}/snippets/read-before-act.md § 2).
5. **DELETE-absorbed** = directory removal + dep cleanup, never `installable: False`; the commit message names the replacing core feature. Gates: (a) the signal #5 behavioral-equivalence proof in `absorption/<module>.md`; (b) a per-DELETE human acknowledgment at P3, SEPARATE from the plan approval. OBSOLETE: state that the module is obsolete at `<tgt>`; never invent an `absorbing_core_feature`.
6. **Acceptance (P5.8) and i18n reconcile (P5.7, every surviving module) are mandatory**, narrow escape only; not DONE without the ACCEPTED verdict / per-module i18n result or a recorded escape.

## Out of Scope

| Situation | Route to |
|---|---|
| Transport ONE commit across majors | `odoo-forward-port` (same-series replay: `odoo-git-rebase`) |
| Rebase a branch, SAME series | `odoo-git-rebase` |
| Risk + deprecation + diff PLAN only | `/odoo-plan-upgrade` (writes no code) |
| Scan deprecated symbols / diff two versions' APIs only | `odoo-deprecation-audit` / `odoo-version-diff` |
| Fresh upgrade-safe code, no module to carry | `odoo-coding` |

A module/cluster major upgrade routes HERE, not to bare git-ops: invoke `git-ops` (Skill tool) for each git step. The prompt is free text passed through; optional hints go to the P0 subagent; ask the user only its `open_questions`.

## The pipeline

Artifacts: `<ISOLATE_DIR>/modules-upgrade/<src>-<tgt>-<cluster>/`; the symbols `<cluster>`, `<path>`, `<work-base>` and the artifact paths: `references/upg-phase-detail.md` § Symbols, § Artifact paths. Saga/rollback: ${CLAUDE_PLUGIN_ROOT}/skills/_shared/integration-loop.md. Phase detail: P0-P3 in `references/upg-phase-detail.md`, P4-P7 in `references/upg-phase-detail-p4-p7.md`, each under its `§ P<n>` section. Compose every dispatch from ${CLAUDE_PLUGIN_ROOT}/snippets/dispatch-brief.md § Universal skeleton (read it by path) plus the agent's family delta.

**Sequence invariant.** `recon/classify -> (conditional) solution-design -> Plan Mode gate -> odoo-coding execution`. NO `odoo-coding` / `odoo-coder` / `odoo-frontend-coder` dispatch before the Plan Mode gate; a design doc is produced BEFORE the gate.

**Orphan sweep (every run, BEFORE P0).** `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/lib/state_sweep.py <ISOLATE_DIR>/modules-upgrade --older-than-minutes 43200` (${CLAUDE_PLUGIN_ROOT}/snippets/visual-evidence-lifecycle-contract.md § Clause 3).

- **P0 Intake [STOP if `open_questions` non-empty]:** one intake subagent (haiku) -> `intake.md`; classify every module per Hard rule 4; present the candidate list and the proposed cluster, ask, resume at P1. `references/upg-phase-detail.md` § P0.
- **P1 Recon [4 parallel]:** DAG, `odoo-deprecation-audit`, `odoo-version-diff`, Transitive Symbol Survey -> `graph.md`, `deprecation.md`, `version-delta.md`, `transitive-symbol-survey.md`; a DAG cycle is a `concerns:` entry the user breaks. § P1.
- **P2 Core-absorption comparison [per module, dep order]:** `odoo-diff-comparator` + `odoo-gap-analysis` -> `absorption/<module>.md` with the verdict and DUE / DEFERRED deferred work. § P2.
- **P2b Hard-call design [route-out on the comparator's `verdict:`]:** `MERGE`, `SPLIT`, `RECONCILE`, `MIXED`, a field-type `REWRITE(model)`, `DELETE-absorbed (with risk)`, a surface-changing or >5-call-site `REWRITE(api)` and a non-trivial `KEEP (with adaptation)` go to `odoo-solution-design` before P3; emit the Continuation Contract and YIELD, record `design_doc` on re-entry. One further hop per cluster designs the improvement proposals of § Standing scope. § P2b.
- **P3 Plan gate [Plan Mode]:** the human approves the table + order BEFORE any code or deletion (${CLAUDE_PLUGIN_ROOT}/snippets/planning-gate-contract.md § One Plan-Mode gate per request); `Class` column, per-DELETE questions "Delete <module>? (approve / skip / cancel)", per surviving module its DUE and DEFERRED deferred-work counts, the improvement proposals, one `Docs:` line; then write `plan.md`. § P3.
- **P4 Adapt [per module, dep order]:** `odoo-coding` (Skill tool, never a raw coder) at the ADAPT tier of `references/upg-triage-table.md` in a child worktree off the integration worktree (n >= 2 modules; a single module dispatches into the integration worktree); DELETE/OBSOLETE modules are removed through `git-toolkit:git-ops`. § P4.
- **P4b Review and fix round [per module]:** `odoo-code-review` per module; its findings go through the rounds of ${CLAUDE_PLUGIN_ROOT}/snippets/fix-round.md, the fix by `odoo-coding` at the module's ADAPT tier; a module with no admitted cause open is `<module>: reviewed`; what the round hands over follows § 4 of that file (the human decides; an unattended run goes on with the list on the module's row of `install-test.md`, or ends `BLOCKED` on a cause § 4 names); never review or fix inline. Proceed to P5 ONLY when every adapted module is `reviewed`. § P4b.
- **P5 Install + test gate [one dependency level at a time]:** `odoo-instance` once, `GATE_ROLE: node-verify` per level -> `install-test.md`; then release the P5 lease (`lease_release`, `lease_park` only for a named later step) before P5.7, never between levels (${CLAUDE_PLUGIN_ROOT}/snippets/resource-teardown-contract.md T1). § P5.
- **P5.7 i18n reconcile [MANDATORY]:** `odoo-i18n` on a fresh instance with the existing `.po` loaded, with `HAND_ON: odoo-doc-illustration` when the P3 `Docs:` line is not `none`; escapes per ${CLAUDE_PLUGIN_ROOT}/snippets/i18n-mandate-contract.md. § P5.7.
- **P5.8 Acceptance [MANDATORY, cluster-wide]:** `odoo-acceptance` ONCE, scope per ${CLAUDE_PLUGIN_ROOT}/snippets/acceptance-scope.md; skip only for a true leaf, recorded in `install-test.md`. § P5.
- **P6 Result check [no gate]:** P5 green and P5.8 accepted: go on to P7 (the plan approved at P3 covers the push and the PR); the PR body carries `plan.md`'s table, each module's `vendor_api_checked:` line and every DUE marker left in place with what it waits for. Otherwise the run ends `BLOCKED`, unpushed, with `install-test.md` and the P5.8 verdict.
- **P7 - Final review + PR [human merge]:** in the order of ${CLAUDE_PLUGIN_ROOT}/skills/odoo-intake/references/plan-mode-schema.md § Default tail - the Runbot parity gates, the convention pass (${CLAUDE_PLUGIN_ROOT}/snippets/upg-conventions.md), the two-class gate: the PR is not opened while (a) an `upgraded` module still carries a `migrations/` directory, (b) an `upgraded` module's manifest `version` changed other than by dropping a series prefix, an `already installable` module changed outside its tests lacks its one smallest-step bump, or a migration script was added, or (c) any file under a `migrations/<older series>.*/` directory is modified; then the perf and i18n passes and the final dep-order review with its fix round; then the docs of the upgraded user-visible features per ${CLAUDE_PLUGIN_ROOT}/snippets/docs-after-change.md (the P5.7 build serves the module-docs step and is released after it); only then bring the branch onto the latest `<work-base>`, push and open the PR through `git-toolkit:git-ops`. § P7.

After the PR exists only PR-observing work remains.

## Checkpoint / resume

`checkpoint.json` (in the artifact dir) maps each module to `pending | absorbed | designed | adapted | reviewed | installed | done`, written after each phase; on restart each phase skips modules at or past its threshold (P2 past `absorbed`, P4 past `adapted`, P4b past `reviewed`, P5 past `installed` per dependency level). Schema and skip table: `references/upg-phase-detail-p4-p7.md` § Checkpoint / resume.

## Git / PR conventions

${CLAUDE_PLUGIN_ROOT}/snippets/git-delegation.md; all through `git-toolkit:git-ops`: branch `upg/<src>-<tgt>-<cluster>`; integration worktree `<path>/upg-integration`, base `<work-base>`; a commit request names the files, the business outcome and `WORKTREE_PATH`, never a composed message (tag: `upg-conventions.md` § Convention 0); push to the fork remote (from `remotes` of a `repo_facts` call); PR against the upstream from its `origin_url`.

## MCP tools

<!-- BEGIN GENERATED TOOLS -->
- `set_active_version` ☆ - Pin a CONCRETE Odoo version (sentinels like 'auto' are rejected; the call doubles as a cheap reachability probe; 24h idle TTL).
- `api_version_diff` - Structured diff of an API symbol or scope across two Odoo versions: new, changed, removed, deprecated items.
- `model_inspect` ★ - Superset inspection of an ORM model: enumerate or fully describe fields, methods, views, extenders, or a summary in one call.
- `module_inspect` ★ - Module-level architecture overview: manifest summary, models defined/extended, views, OWL components, QWeb templates, JS patches, module dependency chain, or test class list in one call.
- `check_module_exists` - Verify module availability, edition (CE/EE/Viindoo), and cross-version presence.
- `find_deprecated_usage` - Scan the indexed codebase for usages of deprecated API patterns.
- `entity_lookup` ★ - Single-entity drill-down by kind discriminator: model, field, method, view, module, pattern, or report - with full inheritance chain and source module.
- `lookup_core_api` - Verify Odoo core API symbol signature, status (stable/deprecated/removed), and replacement.
- `validate_depends` ⊕ - Validate compute method's `@api.depends('a.b', ...)` paths; flag `id` and suggest typos.
- `cli_help` - Look up odoo-bin subcommand flags, their status, and replacement for deprecated flags.
- `list_available_profiles` ☆ - Enumerate which tenant profiles exist in the server index.
- `profile_inspect` - Profile-level introspection discriminator (ADR-0028): inspect a tenant profile's composition in one call.
<!-- END GENERATED TOOLS -->

## Standalone-first fallback

OSM unreachable: P0 and P1 read branch name, manifests and `depends` (BOTH descriptor names) from disk; other skills and the P2 comparator use ${CLAUDE_PLUGIN_ROOT}/snippets/disk-fallback-protocol.md. Label artifacts `grounded: local-source - not OSM-indexed`.

## Continuation Contract

At the end or a gate, append a Continuation Contract block per ${CLAUDE_PLUGIN_ROOT}/snippets/continuation-contract.md (status / produced / next); `produced` lists the phase artifacts, `plan.md`, `checkpoint.json` and the PR URL. When P2b routes a module out, `next: odoo-solution-design` and the run YIELDS. Fold P4b findings into `install-test.md`. Both review points (P4b per module, P7 final) are required.
