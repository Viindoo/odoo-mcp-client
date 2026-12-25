# odoo-test-writing - Output Format

After writing or adjusting tests, write the break record to `<ISOLATE_DIR>/break-record-<slug>.txt`,
one row per behavior test in the shape of
`${CLAUDE_PLUGIN_ROOT}/snippets/test-sensitivity-contract.md` § Break-check record, and report
briefly as plain lines outside any code fence (its `grounded:` line is your grounding claim,
`${CLAUDE_PLUGIN_ROOT}/snippets/osm-first-contract.md` §5):

```
Written: <addon>/tests/test_<feature>.py (<N> test methods), registered in tests/__init__.py
grounded: osm | hybrid | local-source | ungrounded
Framework: <Python base class> | <the JS mix js_test_inspect reports for this module - never a series-only guess>
Baseline: <the targeted tests, all passing on the unbroken code>
Break record: <the file path>
Already covered: <existing tests you proved by a break, or none>
Adjusted: <test - why the REQUEST changed that behavior, or none>
Removed or merged: <test - why it guarded nothing or which test now holds its rule, or none>
No new test: <behavior - one-line reason, or none>
Pending (no instance): <method-level test ids, or none>
```
