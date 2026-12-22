---
name: odoo-gap-analysis
argument-hint: "[requirement list / RFP scope]"
description: >-
  Fits a requirement list to Odoo: standard/config/custom with effort tiers
---

## Role
Consultant / Project Manager

## Out of Scope

- Single feature availability check -> use `odoo-feature-check`
- Marketing highlights for version release -> use `odoo-feature-highlights`
- Source-level API diff between versions -> use `odoo-version-diff`
- A costed plan for the list (prices, phases, dependency order) -> use `odoo-brl`; effort tiers alone stay here

## MCP tools

<!-- BEGIN GENERATED TOOLS -->
- `check_module_exists` - Verify module availability, edition (CE/EE/Viindoo), and cross-version presence.
- `describe_module` - Module manifest + defined/extended model counts + view/JS inventory in one call.
- `find_examples` - Semantic code search returning real indexed code snippets from the Odoo codebase.
- `lookup_core_api` - Verify Odoo core API symbol signature, status (stable/deprecated/removed), and replacement.
- `model_inspect` ★ - Superset inspection of an ORM model: enumerate or fully describe fields, methods, views, extenders, or a summary in one call.
- `module_inspect` ★ - Module-level architecture overview: manifest summary, models defined/extended, views, OWL components, QWeb templates, JS patches, module dependency chain, or test class list in one call.
- `profile_inspect` - Profile-level introspection discriminator (ADR-0028): inspect a tenant profile's composition in one call.
- `set_active_profile` ☆ - Pin tenant profile for the session so subsequent calls scope to one customer profile.
- `set_active_version` ☆ - Pin a CONCRETE Odoo version (sentinels like 'auto' are rejected; the call doubles as a cheap reachability probe; 24h idle TTL).
- `suggest_pattern` - Find curated Odoo design patterns from the catalogue with gotchas and anti-patterns.
<!-- END GENERATED TOOLS -->

## Context

**Effort classification** (the locked `classification` axis - one of `standard | config | extension | custom`): the `odoo-gap-analyzer` agent's own Classification + effort tier table is the SSOT for the classification -> effort_tier mapping - not restated here.

`effort_tier` is the separate day axis: **S** <1d - **M** 1-3d - **L** 3-10d - **XL** >10d. `coverage` is `full | partial | none`. These four enums (`classification`, `effort_tier`, `coverage`, and `grounded`) are the locked keys of `gap-matrix.jsonl` (see § Output).


## Fan-out

This skill is an ORCHESTRATOR. It does NOT classify requirements inline - it dispatches the
`odoo-gap-analyzer` worker agent and synthesizes the workers' output from disk.

**Cluster by business function first.** Group the requirement list by the `business_function`
values of `${CLAUDE_PLUGIN_ROOT}/snippets/business-taxonomy.md`, then size the fan-out:
- **Small scope** (one function, or a short list) -> **ONE** `odoo-gap-analyzer` worker
  (the fast path - see § Instructions). It still writes the full artifact set.
- **Larger scope** -> **one worker per cluster**, dispatched in a **rolling concurrency window**
  (fill the budget, drain, dispatch the next) - the same pattern `odoo-deep-survey` uses.

**Concurrency budget:** follow **Mode B (model-weighted budget)** in
`${CLAUDE_PLUGIN_ROOT}/skills/_shared/concurrency-guard.md` - do not restate the weights or the
in-flight cap here. Beyond the budget, use the rolling window.

**Model and effort per cluster:** pass each worker's launch `model` and `effort` per
`${CLAUDE_PLUGIN_ROOT}/skills/_shared/concurrency-guard.md` § Model-tier selection, from that
cluster's business function; a worker that covers several takes the rows of the most demanding
one, a specialist function first.

**Synthesize from disk, do not re-classify.** A row your own check disproves goes back to its
worker with the evidence (resume it); the merged matrix never differs from the shards. After the
workers finish:
1. Read every worker's `clusters/<NN>-<area>/gap-matrix.jsonl` shard and concatenate the rows into
   the top-level `gap-matrix.jsonl` (one row per `req_id`, no duplicates).
2. **Deduplicate by build signature** - requirements that resolve to the SAME module + pattern /
   override point / core API are ONE build. Count that build's `effort_tier` ONCE in the effort
   summary and total; tag the dependent rows `notes: "shares build with <req_id>"`. Every
   requirement still keeps its own row - dedup affects the effort roll-up, not the row count.
3. Assemble the aggregate outputs (`gap-report.md`, `gap-continuation-contract.json`).

**Cross-check at aggregation:** the merged row count MUST equal the number of requirements
dispatched, and `meta.total` MUST equal `standard + config + extension + custom`. If either
check fails, a shard is missing or malformed - re-dispatch that cluster before writing the report.

## Instructions

**Round 0 - resolve project facts + pin the OSM session.** Resolve series, profile, and module
scope per `${CLAUDE_PLUGIN_ROOT}/snippets/project-facts-resolution.md` - never hard-code a profile
name. The requirement list is already in context - do not ask for it. Call `set_active_version` once as the
reachability probe (concrete version only - `'auto'` is unsafe under fan-out, per the
concurrency-guard OSM session-pin race). Pick the slug (reuse any feature slug already in play);
the artifact dir is `<SHARE_DIR>/gap-analysis/<slug>-<date>/`.

**Resolve the run's SHARE dir ONCE here, and capture it (SSOT `${CLAUDE_PLUGIN_ROOT}/snippets/state-root-resolution.md` § The resolve-capture-substitute protocol).** THIS skill is the dispatcher for every worker below, so it resolves once and threads the captured literal through each brief - no leaf re-resolves from its own inherited cwd:
call `mcp__plugin_odoo-ai-agents_odoo-local__project_dir` with axis `share` and `cwd` = the project root (a question with no repository: same file § The tiers, the refusal rule).
Capture the returned absolute path as `SHARE_DIR` for the rest of this run and substitute that literal into every Read/Write/Edit below - never the `<SHARE_DIR>` placeholder, a `$VAR`, or a bare `.odoo-ai/` path. Pass it as an explicit `SHARE_DIR:` field into every dispatch brief.

**Cluster.** Partition the requirements by business function (§ Fan-out). Assign each
cluster a 2-digit `<NN>`; its function (the most demanding one of a worker that covers several)
is the `<area>` label.

**Dispatch.** Fill each worker's prompt from the caller-side skeleton in
`${CLAUDE_PLUGIN_ROOT}/snippets/dispatch-brief.md` § Universal skeleton (read it by path) plus the Survey/analyst family
delta; never inline that file verbatim into a hard-leaf brief. Launch one `odoo-gap-analyzer` worker per cluster (or one worker total on the fast
path) at the `model` and `effort` chosen for that cluster, honoring the Mode B budget with a
rolling window. Each worker brief carries the agent's own input keys:
1. `REQUIREMENTS` - this cluster's requirements (each `req_id` + text) - and `CLUSTER_LABEL`.
2. `ODOO_VERSION` and `PROFILE` - the concrete series and profile name Round 0 resolved.
3. `OUTPUT_DIR: <SHARE_DIR>/gap-analysis/<slug>-<date>/clusters/<NN>-<area>/` (a directory of its
   own per cluster, never a bare filename), and `USER LANGUAGE`.

The agent owns its method, its grounding ladder and its output schema: the brief restates none of
them, and the orchestrator runs none of those lookups itself.

**Synthesize + write artifacts.** Per § Fan-out: merge shards, dedup by build signature,
run the aggregation cross-check, then write the three artifacts in § Output. Finally print the
compact chat summary plus the artifact paths.

## Wording of a verdict

Each row carries the agent's `grounded` value. A `grounded: unknown` row is worded "to be
confirmed", never as a guessed verdict. An OSM hit proves the source defines the capability; never
phrase it as "verified available".

## Output - locked file-handoff contract

All outputs live in `<SHARE_DIR>/gap-analysis/<slug>-<date>/`. The skill writes state-root
artifacts (L0/L1, per `${CLAUDE_PLUGIN_ROOT}/snippets/continuation-contract.md` risk tiers) - it
writes the three artifacts below, then prints a compact summary plus these paths to chat. It never
enters Plan Mode.

### `gap-matrix.jsonl` (machine SSOT - one JSON object per requirement)

Keys EXACTLY: `{"req_id","requirement","coverage","classification","effort_tier","module","grounded","notes"}`
- `coverage` is one of `full | partial | none`
- `classification` is one of `standard | config | extension | custom`
- `effort_tier` is one of `S | M | L | XL`
- `grounded` is one of `osm | hybrid | local-source | unknown`
- `module` - the OSM-confirmed technical module, or `null` when unknown.
- `notes` - EE-license flag, dedup pointer (`shares build with <req_id>`), or the
  `BLOCKED - needs OSM index or checkout` marker.

Built by concatenating the worker shards (`clusters/<NN>-<area>/gap-matrix.jsonl`), deduped per
§ Fan-out.

### `gap-report.md` (human deliverable)

Headers, section names and prose are in the user's language; the matrix keys stay as they are.

The markdown table (existing columns, each mapping 1:1 to a `gap-matrix.jsonl` key):

| # | Requirement | Standard coverage | Module | Effort type | Effort | Source | Notes |
|---|-------------|-------------------|--------|-------------|--------|--------|-------|

(`Standard coverage` = `coverage`, `Effort type` = `classification`, `Effort` = `effort_tier`,
`Source` = `grounded`.) Below the table:
- **Effort summary by category** - counts of standard / config / extension / custom + the `req_id`s.
- **Total** - deduped `effort_days` min-max from the band table (S 0-1 - M 1-3 - L 3-10 -
  XL 10-20, summed over DISTINCT builds), plus a one-line rationale; a minimum of 0 is written
  `up to <max> days`.
- **Risk flags** - scope-creep / hidden-complexity items, and every `grounded: unknown` row.
- **Recommended phasing** - Phase 1 (must-have) / Phase 2 (nice-to-have).

Wording of `unknown` rows and OSM hits: § Wording of a verdict.

### `gap-continuation-contract.json` (locked machine handoff)

```json
{
  "status": "DONE | NEEDS_NEXT | BLOCKED",
  "produced": ["<paths written>"],
  "meta": {
    "total": 0, "standard": 0, "config": 0, "extension": 0, "custom": 0,
    "has_nontrivial": false,
    "plan_only": false,
    "effort_days": {"min": 0, "max": 0}
  },
  "next": []
}
```
- `has_nontrivial` is `true` iff any `custom` row is present, OR any `extension` row has
  `effort_tier` in `{L, XL}`. An `extension` row with `effort_tier: M` does NOT trigger design on
  its own.
- `plan_only` is `true` iff `has_nontrivial` is false and an `extension` row is present: code to
  write, none of it needing a design.
- `next` is a JSON **array** mirroring the chat continuation block's `next[]` (empty `[]`, or one
  entry `[{"skill": "..."}]`) - never a bare string/null; the branches are those of § Continuation
  Contract.
- `effort_days` is the deduped min/max from the band table above.

## Continuation Contract

Emit the chat continuation block per `${CLAUDE_PLUGIN_ROOT}/snippets/continuation-contract.md`
(status / produced / next); it MUST mirror `gap-continuation-contract.json`. `produced` lists the
three artifact paths. Three branches, evaluated in order:
1. `meta.has_nontrivial` true -> `status: NEEDS_NEXT`, `next: [{skill: odoo-solution-design, reason: "non-trivial item(s) need a design before code", inputs: {gap_report: <path>, gap_matrix: <path>, items: [<req_id of the custom rows and the extension rows with effort_tier L/XL that made has_nontrivial true>]}}]`.
2. `meta.plan_only` true -> `status: NEEDS_NEXT`,
   `next: [{skill: odoo-planning, reason: "extension work needs the minimal plan before coding", inputs: {gap_report: <path>, gap_matrix: <path>, items: [<req_id of the extension rows>]}}]`.
3. Only `standard` and `config` rows -> `status: DONE`, `next: []`: nothing is coded, and the
   report's notes say what each `config` row needs set up and where.

A `next` entry's `inputs` also carry `odoo_version` and, when the run used one, `workspace`.

Surface every `grounded: unknown` row in the risk flags so the human can supply an OSM index or
checkout before design proceeds.
