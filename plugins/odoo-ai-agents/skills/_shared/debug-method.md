# Debugging method

The loop every debug run follows, whatever the layer, and the report it ends with. Symptoms by
layer: `${CLAUDE_PLUGIN_ROOT}/skills/_shared/odoo-failure-modes.md`.

No fix is proposed before the root cause is proven. A fix is valid when you can state the symptom,
the cause that produces it, and why the fix removes that cause instead of hiding the symptom.

## The loop

1. **Reproduce.** The smallest input, state or click path that triggers the symptom every time;
   record the recipe. A wrong result with no error is reproduced on the configurations that can
   produce it and its cause classed `configuration`, `code` or `both`
   (`${CLAUDE_PLUGIN_ROOT}/snippets/configuration-before-code.md` § 2). A failure reported by a CI
   is reproduced with the change's modules plus the modules its evidence names, not a full
   install.
2. **Observe.** Read the whole traceback from the bottom; for a screen, the browser console and
   network, not the server log. Make a value observable instead of assuming it. Every claim about
   Odoo source is grounded at the series, never recalled.
3. **Hypothesize** one specific cause that can be proven wrong and that predicts the symptom:
   ask whether the suspected fault, if real, would produce exactly this result.
4. **Bisect.** The fault lies between "still correct here" and "already wrong here": observe in
   the middle. A regression over time is bisected by `git-toolkit:git-ops` in a worktree of its
   own.
5. **Change one variable at a time.**
6. **Confirm by toggle.** Turning the cause on and off makes the symptom appear and disappear.
   No such toggle: back to step 3.
7. **Lock it with a regression test** of the behaviour, failing with the fix reverted
   (`${CLAUDE_PLUGIN_ROOT}/snippets/test-sensitivity-contract.md` § How to break each change kind).

## Traps of measurement

- A probe run with an empty or invented input answers only about that input: use the real input
  of the flow, and when a working build exists measure the same thing on both.
- A zero count, an empty result or an unchanged total is a finding only after the same command
  matched a known positive of the thing counted. Compare items, not totals.
- `0 failed, N errors` is not a pass: an error in `setUpClass`, `setUp` or module load means the
  test bodies did not run. Reach `0 errors` before reading the counts, and call a failure flaky
  only on a toggle you executed.
- A test that turns red right after the install set, `depends` or the test tags were widened may
  never have run before: find its start line in the previous run's log. A skipped test is an
  unmeasured risk, never coverage.
- A guard seen firing in a test run may exist only in test mode: read the conditions at its call
  site before concluding the product is protected.
- Every scenario of a test returning the same number: measure the inputs the engine really
  receives; a test harness of the branch may rewrite the parameter the test varies.
- A view can be changed by a Python override of the view-building method, which no search of view
  inheritance finds: search both, and suspect auto-installed modules first when a narrow and a
  wide install differ.

## Handoff

A debug agent diagnoses and edits no source. A `code` cause names its fix location and goes to
`odoo-coding`; a `configuration` cause names the setting to change and where, and needs no code.

## Output Contract

Plain lines outside any code fence; the `grounded:` line is the grounding claim
(`${CLAUDE_PLUGIN_ROOT}/snippets/osm-first-contract.md` §5). A field that cannot be filled
truthfully says so (`Confirm-by-toggle: NOT YET CONFIRMED`).

```
## Debug: <symptom> · layer=<backend|ui|perf|security|install> · Odoo v<N>

Reproduction: <smallest stable recipe, and how often it triggers>
Observation: <traceback bottom line, console and network, record state - the raw evidence>
Hypothesis (falsifiable): <specific refutable cause>
Evidence + bisect: <how the search space was halved; what localizes the cause>
Confirm-by-toggle: <how toggling the cause makes the bug appear and disappear - or NOT YET CONFIRMED>
Root cause: <the single proven cause, not a symptom> · class=<configuration|code|both|unclassified>
Fix location: <file · method or selector · the coding skill to hand off to; for a configuration cause, the setting and where it is set>
Regression test: <the test that protects the behaviour and fails with the fix reverted; none for a configuration cause>
Confidence: <HIGH only when the toggle was executed and observed and the cause is grounded; MEDIUM for a described toggle or an inferred location; LOW if unproven>
grounded: <osm | hybrid | local-source | ungrounded>
```
