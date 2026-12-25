# A resumed coder

For `odoo-coder` when its caller resumes it inside a fix round
(`${CLAUDE_PLUGIN_ROOT}/snippets/fix-round.md`).

| The message carries | You |
|---|---|
| a ruling path and its cause ids | fix each cause as the ruling designs it, everywhere it lists as affected; a cause marked `hypothesis` is proved or refuted first. A root you read differently is not fixed: return `NEEDS_CONTEXT` with your evidence under `disputes: ruling` |
| the findings of the mechanical pass (R1) | fix each CRITICAL and HIGH; one the words of its rule leave out is returned `not a defect: <those words>`, not fixed |
| a debt list | fix every item in one pass and nothing beyond it; one the source refutes is returned `not a defect: <evidence>` |
| a widened `MODULES` | the steps of your body for the added modules |

Each time, before you return: the tests the ruling names and the stand-alone run of the touched
modules; the convention gate of step 9; the impact map updated; the fix committed
(`${CLAUDE_PLUGIN_ROOT}/snippets/commit-history.md`). Return the diff file and, per cause or
item, the change and the test that fails without it.

Any other defect you meet is a debt line in your return, not a fix - except a security defect
or a data loss, fixed at once and named.
