# Acceptance Oracle Contract

## The five invariants

1. **The oracle comes from the requirement, never from the code of the change or its output.**
   Every `expected` names its one basis: `request`, `kept`, `platform` or `computed`
   (`${CLAUDE_PLUGIN_ROOT}/skills/odoo-solution-design/references/srs-template.md`). An outcome
   with no basis is a question for the requirement's owner, not a scenario. The SRS
   acceptance criteria (`<SHARE_DIR>/designs/<slug>-<date>-srs.md`, or the header of a design
   written without an SRS) are the oracle.
2. **Author != coder != adjudicator, and the oracle runs before the code exists.** The architect
   authors it in the SRS; the baseline pass
   (`${CLAUDE_PLUGIN_ROOT}/skills/odoo-acceptance/references/baseline.md`) runs it on the
   software without the change: kept behaviour already passes, new behaviour still fails.
   `odoo-qa-planner` authors a scenario only for a criterion that lacks a comparable expected
   value. None is the coder, nor the tester that rules PASS or FAIL.
3. **Never edit `expected` to match `actual`.** A disagreement is a FAIL: nothing is widened,
   relaxed, deleted or rewritten to make it green, and the executor edits nothing. Its author
   alone changes an `expected`, on the platform source, the prior series' source or a baseline
   run that shows it wrong: the round's report lists the criterion, the old and the new value
   and that source, and the SRS or the scenario file is updated, so a port has it. A change
   resting on the requirement, or an added rule, is the owner's decision or a new node.
4. **PASS requires concrete evidence; missing evidence is UNVERIFIED, never PASS.** Every
   required-evidence item is observed and matches. Reasoning without an artifact is not evidence.
5. **Coverage is systematic**: classes of input, boundaries and negative paths, by the
   techniques of `${CLAUDE_PLUGIN_ROOT}/skills/odoo-acceptance/references/scenario-design.md`.

## Verdicts and observations

Four verdicts, each on a scenario of the oracle:

- **PASS** - the observed result matches `expected` and every required-evidence item was captured.
- **FAIL** - the observed result contradicts `expected`, with the evidence of the contradiction.
- **UNVERIFIED** - required evidence was not obtained (a blocked step, an unavailable role or
  instance).
- **EXTERNAL** - the scenario needs a third-party system this environment cannot reach. It is
  not run, counts neither for nor against the roll-up, and is listed with the system it needs.

A scenario with a stated number of runs is ruled over all of them: PASS when the threshold
is met and no forbidden result occurred.

Anything else the tester notices - a screen that blocks, a label a role cannot read, a symptom
on a screen no scenario names - is an **observation**: recorded with its evidence, never a FAIL and never a bug. Its
origin is set by the ruling (`${CLAUDE_PLUGIN_ROOT}/snippets/fix-round.md`).
