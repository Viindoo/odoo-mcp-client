# odoo-solution-design - the deliverables (reference)

What the architect hands back, so this skill can gate it.

- **SRS** (`<SHARE_DIR>/designs/<slug>-<date>-srs.md`): the WHAT, for the human approver and for
  every later step, in business terms only - its sections and its line against the design:
  `srs-template.md` beside this file. Written only when `SRS_REQUIRED: yes`; otherwise its
  content is the header of the design.
- **Baseline** (`<SHARE_DIR>/designs/<slug>-<date>-baseline.md`, by `odoo-qa-tester`): what the
  software without the change already delivers, per requirement and per criterion.
- **Recon** (`<SHARE_DIR>/recon/<slug>-<date>/recon.md`, by `odoo-impact-recon`): the dependency,
  dependent, sibling, existing-feature and existing-test facts, one row each with its source.
- **Design** (`<SHARE_DIR>/designs/<slug>-<date>.md`): the HOW. Light (one `## Work units` block) when
  the effort is Standard or Config and recon raised no flag; full (approach, data model,
  override strategy, module structure, sequencing, test outline, risks, grounding evidence)
  otherwise. Every unit carries `build_tier_hint`: the tier with the 5.1 checklist and the 5.2 answer, and the effort. The units are the design's proposal; the planner decides the nodes.

The architect's own body owns the templates and the grounding steps; this file only names what
crosses the gate.
