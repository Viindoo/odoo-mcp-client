---
name: odoo-i18n
argument-hint: "[module(s)] [target-lang e.g. vi_VN]"
description: >-
  Translates Odoo modules: updates .pot/.po, keeps existing translations
---

## Role

Conductor of a module-scale Odoo translation onto a target series: it owns the `.pot`/`.po`
lifecycle, the glossary and the phase tiers, and hands term translation to the `odoo-translator`
agent, which only this skill launches. A live instance comes from the `odoo-instance` skill, never
from the `odoo-instance-ops` agent directly.

An existing translation is memory to carry forward, not text to regenerate: build a fresh
instance, load the existing `.po` into it, export again, then reconcile through a git-ops diff
review that rules on every removed or changed entry before commit, into the three buckets of
`${CLAUDE_PLUGIN_ROOT}/snippets/po-entry-semantics.md` § Adjudicating a removed or changed entry. A `.po` is never
exported from a database that has not loaded the existing translation, and no PO library is used.
A clean export and a green install do not prove the translation survived; the adjudicated diff
review plus an Odoo `-u` reload do.

A translation equal to its source is stored as an empty `msgstr` and is done: it is not counted as
untranslated, not filled with its `msgid`, and "zero empty `msgstr`" is never a goal
(`${CLAUDE_PLUGIN_ROOT}/snippets/po-entry-semantics.md`). Term choice: `${CLAUDE_PLUGIN_ROOT}/snippets/translation-term-policy.md`.
Everything else - export order, export format, the validation gates, the loop order across
languages - is `references/i18n-recipe.md`, cited below by its rule ids.

**Worktree.** Every run has a `WORKTREE_PATH` (`${CLAUDE_PLUGIN_ROOT}/snippets/dispatch-brief.md` § Universal
skeleton field 5): the caller's, forwarded unchanged to every leaf and to `odoo-instance` so the
export reads that tree; with none, provision one through `git-toolkit:git-ops` before P2
(`${CLAUDE_PLUGIN_ROOT}/snippets/git-delegation.md`).

## Out of Scope

- A single label or `string=` added while writing code, and the production code whose strings are
  translated later -> `odoo-coding`
- Whether a rendered screen shows the right language at runtime -> `odoo-ui-review`
- Designing a model or feature -> `odoo-solution-design`
- Reviewing translation code or a `.po` diff -> `odoo-code-review`

## MCP tools

<!-- BEGIN GENERATED TOOLS -->
- `set_active_version` ☆ - Pin a CONCRETE Odoo version (sentinels like 'auto' are rejected; the call doubles as a cheap reachability probe; 24h idle TTL).
- `cli_help` - Look up odoo-bin subcommand flags, their status, and replacement for deprecated flags.
- `entity_lookup` ★ - Single-entity drill-down by kind discriminator: model, field, method, view, module, pattern, or report - with full inheritance chain and source module.
<!-- END GENERATED TOOLS -->

## Standalone-first fallback

Translation needs a running Odoo instance with the target module installed. With none, obtain one
through the `odoo-instance` skill (`docs/reference/INSTANCE-LIFECYCLE.md` § Decision tree) and
resume at P2; when that is impossible return `NEEDS_CONTEXT` with the instance requirement as
`blocked_reason` and export nothing.

## The 6-phase pipeline

Phases run in order, each at its tier; fan-out follows `${CLAUDE_PLUGIN_ROOT}/skills/_shared/concurrency-guard.md`
(Mode B). Artifacts land in `<ISOLATE_DIR>/i18n/<slug>-<date>/` (`<ISOLATE_DIR>` per
`${CLAUDE_PLUGIN_ROOT}/snippets/state-root-resolution.md`).

**Before P0, every run:** `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/lib/state_sweep.py <ISOLATE_DIR>/i18n --older-than-minutes 43200`
(`${CLAUDE_PLUGIN_ROOT}/snippets/visual-evidence-lifecycle-contract.md` Clause 3).

**P0 - Scope [haiku].** Resolve the target languages by the 4-tier precedence of
`references/i18n-phase-detail.md` § P0 language resolution. There is no fifth tier: `en_US` is
never a target or a stand-in. All tiers empty: standalone, return `NEEDS_CONTEXT`
(`target language`); mandated, record `i18n: not-applicable (no target language resolvable from
tiers 1-4)` (escape E3), return it verbatim and translate nothing. `activation_languages` is
`en_US` plus the targets (database activation only; no `en_US.po`). Confirm an instance is
available, resolve each module to its directory and dependency closure, and state the scope in one
line: modules x target languages x series, the dependency order, `activation_languages` and the
tier that gave the languages. It goes back to the caller with the final result.

A dispatch is mandated when it carries `WORKTREE_PATH` and either an `INSTANCE_HANDLE` or
`SELF_PROVISION: worktree-addons` (`i18n-mandate-contract.md` obligations 1-2). A mandated
dispatch missing one of them returns `status: BLOCKED` (`i18n: blocked (missing <field>)`, the
E5/E6 shape).

**P1 - Glossary [haiku; sonnet when the scope has domain or regulatory terms].** Build one
translation memory per language, never shared or merged across languages, covering all in-scope
modules, from: the module's `<lang>.po` of another series when the caller passes
`SOURCE CATALOGS`; the translated `<lang>.po` of core Odoo and of the dependency modules; the
project `<SHARE_DIR>/glossary.yml` (terms with their source citation); and, for a term mapped to a
field, the canonical label from OSM. Write `glossary-tm-<lang>.json`.

**P2 - Build and export [haiku].** One build per module serves the whole run: the `.pot` and
every `.po` are exported from it (recipe L1, KT5), with no second instance for the `.pot` or per
language. A build holds that module and its dependency closure only - never two sibling modules,
never a module with its bridges; several modules are one build each. Ask `odoo-instance` for:

| Field | Value |
|---|---|
| `demo` | `on` (recipe KT4) |
| `languages` | the `activation_languages` of P0 (recipe KT1, KT3) |
| `skip_auto_install` | `true` where the series has it |
| `WORKTREE_PATH` | the run's worktree |

Export from that database with `mcp__plugin_odoo-ai-agents_odoo-local__instance_i18n_export` on
the build's `lease_token`, one call for every target language, then `job_wait` until its `result`
is not `timeout`; its `exports` list is the run's artifact paths. No `odoo-bin` export is composed
by hand. A refused call or failed job is handled by its remedy: a demo or language refusal means
the build is wrong, so fix the build. The `.pot` is exported in this run from the installed code,
once per module, never taken from disk or an earlier run (recipe gate 5). The committed `.po` stays
the baseline of the P3 diff review. Record the `INSTANCE_HANDLE` and pass the same one to every P3
leaf. Language loading, auto-install scope and database isolation: recipe KT1 and § Isolate the
term inventory.

**P3 - Translate [`odoo-translator`].** One leaf per (module cluster x language), one language
per leaf. The leaf rules on the L2 diff and hand-translates the L3 residual. A leaf runs no git:
before each launch obtain, through `git-toolkit:git-ops`, the changes of the exported `<lang>.po`
against its committed version and put them (or the path of the file holding them) in the brief;
after a leaf exports again, obtain the diff again and resume the leaf with it. The leaves and your
P4 reloads share one database (`${CLAUDE_PLUGIN_ROOT}/snippets/instance-handle-contract.md` § One build or export
per database). Loop order: recipe § Multi-language loop order.

**P4 - Validate [haiku].** After the last leaf, run the recipe's validation gates for each
language, as a second pass over the leaf's own check: the diff-review adjudication of `<lang>.po`
(an entry not ruled on, or ruled WRONG, blocks); placeholder integrity per entry; gate 6 (build
shape; on a mismatch export and adjudicate again); gate 7 (only `msgstr` content differs); gate 5;
and an Odoo `-u <module>` reload on the same lease as the P2 install, never a new lease and never
`msgfmt`. It passes when the reload log has no translation error, with `en_US` and each `<lang>`
in the build's `languages_loaded` (`docs/reference/INSTANCE-LIFECYCLE.md` § `-i` vs `-u`
semantics). After the last reload release or park the lease you provisioned, unless it is handed
on or was forwarded to you (`references/i18n-phase-detail.md` § Release the export instance).

**P5 - Consistency audit [sonnet].** Advisory: per language, report terminology inconsistencies
across the translated modules to `consistency-audit-<lang>.md`; it never blocks and edits nothing.
Legally independent regimes are not merged even when their `msgid`s match
(`${CLAUDE_PLUGIN_ROOT}/snippets/translation-term-policy.md` § Independent-regime guard), and an empty `msgstr`
whose translation equals its source is not a finding.

## Dispatch contract -> odoo-translator

The brief follows `${CLAUDE_PLUGIN_ROOT}/snippets/dispatch-brief.md` § Universal skeleton plus the agent's family
delta, and the worker brief `${CLAUDE_PLUGIN_ROOT}/snippets/worker-brief.md`; that file is never pasted into the
brief. It carries: `WORKTREE_PATH`, `SHARE_DIR` and `ISOLATE_DIR` as the absolute values captured
at P0; the module(s), the one language and the series; that language's `glossary-tm-<lang>.json`;
the `<lang>.po` and `<module>.pot` paths from the P2 `exports`; the diff of P3; the validation
gates the leaf checks itself; and the extras of `references/i18n-phase-detail.md` § Dispatch brief
extras (`INSTANCE_HANDLE`, `BUILD_SHAPE`, the launch `model` and `effort`, any specialist
`business_function`). The leaf appends its decisions to the worklog
(`${CLAUDE_PLUGIN_ROOT}/snippets/worklog-contract.md`).

## Artifacts

Under `<ISOLATE_DIR>/i18n/<slug>-<date>/`:

- `glossary-tm-<lang>.json` - translation memory per language (P1)
- `<module>.pot` - the exported template, shared by all languages (P2)
- `translation-report-<lang>.json` - per module, the removed, changed and added `msgid`s with
  their CORRECT / ARTEFACT / WRONG ruling. An entry not ruled on or ruled WRONG blocks; ARTEFACT
  records an identity entry that keeps the empty `msgstr` Odoo exported
- `consistency-audit-<lang>.md` - the P5 findings

## Continuation Contract

End with the block of `${CLAUDE_PLUGIN_ROOT}/snippets/continuation-contract.md`; `produced` lists the artifacts
above. A missing instance or an unresolved target language (standalone) is
`status: NEEDS_CONTEXT` with that requirement as `blocked_reason`.
