# Design templates (light and full)

Header of both: `SRS: <path or none>`, `Recon: <path>`, `grounded: osm | hybrid | local-source`,
`Odoo version`, `Stack: backend | frontend | full-stack`, the Domain line. A change that touches a
screen adds `## Screens`, one block per screen as the mockup reference of
`odoo-frontend-design` sets it.

**Light** (one page): `## Work units` - one block per unit (modules that change together for
one reason; the planner, not you, turns units into nodes) with `modules`, `models` (each confirmed
by a source row), `fields` (name, type, relation target, required, compute `depends` and rule as
condition -> value), `overrides` (method, `super()` position, rule as condition -> outcome),
`views` (parent xml_id, xpath or anchor field), `security` (groups for ACL and record rules),
`demo` (the records that show the SRS situations; time-relative dates), `acceptance` (the ids of
the SRS criteria the unit satisfies), `build_tier_hint` - the tier with the six 5.1 items ticked and the
5.2 answer, and the effort with the row that holds
(`${CLAUDE_PLUGIN_ROOT}/skills/_shared/launch-tiers.md` § Model-tier selection, § Effort).

**Full**: the light `## Work units` block, then `## Approach` (axis chosen: `_inherit`, `_inherits`,
mixin or new model, with the reason that holds), `## Data model` (table: field, new or
existing with its source row, type, stored or computed, depends or related, index, required or
default), `## Override strategy` (model, method, `super()` position, chain length and source,
conflict risk), `## Module structure` (`depends`, data load order, security, company scoping,
new module or extension), `## Sequencing` (the dependency edges between units, each with
its reason: facts for the planner, never a node plan), `## Test outline` (per module: behaviour, base class and existing test helpers to reuse, workflow
path, existing cover, gap), `## Risks`
(performance, upgrade, multi-company; upstream and downstream ripple from recon),
`## Grounding evidence` (every source row the design used; the guideline files read). Master
mode appends `## 10. Cross-module contracts` per
`${CLAUDE_PLUGIN_ROOT}/snippets/master-child-design-contract.md`.

A design names no existing symbol without a source row, adds no model, stored field, helper,
route or screen without the row that shows what was searched for an existing one, and
contains no implementation code beyond a two-line signature sketch.

An upgrade design adds `## Source to target`, the guide every coder of the upgrade reads and the
one place that may hold a code sketch: per symbol or pattern the target core changed - what
changed (with its source row), what the code becomes, the target mechanism to adopt and why.
Business changes and optional refactors stay out.
