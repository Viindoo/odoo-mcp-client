# odoo-test-writing - Adapt Mode (Forward-Port Test Forwarding)

**Contents:** When adapt mode applies - Inputs - Step 1 - Classify each assertion - Step 1b - Fold into the tests the target already has - Step 2 - Strip capture-code - Step 3 - Translate API to target - Step 4 - Prove it after the code - What is BANNED in adapt mode - Linking back to fp-merge-absorption - Continuation Contract for adapt mode

Adapt mode translates existing test files from a source Odoo version to a target version
during forward-port or rebase. It forwards the INTENT of tests, not their text, and it runs
AFTER the adapt code exists.

## When adapt mode applies

Invoke adapt mode (not `change` mode) when:
- The input is an existing test file path or diff from a source version
- The brief carries `MODE: adapt` with `SOURCE TESTS` (a forward-port, rebase or series-upgrade node: its
  `odoo-coder` invokes this skill inline after the code is adapted)
- The user explicitly requests "translate tests from vX to vY" or "forward tests for this commit"

## Inputs

| Input | Required | Notes |
|---|---|---|
| Test file path or raw diff | Yes | Source test file to translate |
| `src_version` | Yes | the source series, concrete (`<major>.0`) |
| `tgt_version` | Yes | the target series, concrete (`<major>.0`) |
| Intent doc | Recommended | the commit's intent doc from the forward-port intent sweep; confirms what behavior the test was written to protect |
| `BROKEN TEST-SYMBOLS` | When the caller has them | source symbols the symbol-survival check found absent on target - each is CAPTURE-CODE or a step-3 mapping, never a reference left in the test |
| `BUCKET` | When the caller has it | the commit's forward-port bucket; (a) runs the absorption check in step 4 instead of a break |
| `TARGET TEST EXAMPLES` | When the caller has them | existing target-series tests to pattern the translation on |

Call `set_active_version('<tgt_version>')` at the start of adapt mode - the target version
drives all OSM grounding.

## Step 1 - Classify each assertion

Read the source test file end-to-end. For each assertion or setup block, classify it as
one of:

**INTENT (keep, translate)**
- Asserts an observable outcome: field value after action, state after transition, exception
  raised by an integrity guard, an audit flag set, records created as side effect
- Named after a business rule (`test_discount_above_20pct_sets_audit_flag`)
- Uses `action_confirm()` / `action_post()` / Form helper to drive the real workflow
- The business rule it guards exists in the target version (verify via OSM or intent doc)

**CAPTURE-CODE (strip)**
- Asserts a private method was called or how many times `write` ran
- Asserts an internal variable name or ORM-cache structure
- Asserts a field name or API that is version-specific and has no semantic equivalent
  on the target (verify via `api_version_diff` + `model_inspect`)
- Asserts call order of ORM hooks / compute order not mandated by the business contract
- Asserts the text of an error message word-for-word (acceptable to strip to
  `assertRaises(ValidationError)` without message check)
- Freezes the present (`${CLAUDE_PLUGIN_ROOT}/snippets/test-behavior-contract.md`): a count of files/records/fields/methods/views/menus that is not itself the business
  result, that a field / view / method / xml-id / menu EXISTS or what it is NAMED, an arch string,
  or `__manifest__.py` contents

When in doubt: ask "if the platform reimplemented this behavior correctly but used a
different internal mechanism, should this assertion still pass?" - YES = INTENT, NO = CAPTURE-CODE.

## Step 1b - Fold into the tests the target already has

Applies to a module that is installable on the target before the merge - its manifest there has
`installable` true or no `installable` key (`installable_false: no`,
`${CLAUDE_PLUGIN_ROOT}/snippets/fp-installable-false.md`). A module that is not installable there
keeps the forwarded tests as they are. In a series upgrade the module's own tests are the source
tests: each is compared the same way with the tests of the modules it depends on at the target,
then rewritten to its business rule or deleted
(`${CLAUDE_PLUGIN_ROOT}/snippets/upg-conventions.md` § Convention 0).

For each INTENT test, Python, JS or tour, look for tests the target held before the merge that
guard the same business rule: the module's own tests and the tests of the modules it depends on
that cover the same symbols. The index at `tgt_version` lists them (the module's test classes,
the tests covering a symbol); in the worktree they are the test files outside `SOURCE TESTS` and,
inside a merged file, the target's side. Read the bodies and compare what is asserted, not names
or text:

| The target already has | Do |
|---|---|
| the same rule, the same cases, the same expected results | drop the forwarded test; the target's test stays |
| the same rule, and the forwarded test adds cases or assertions | move only those into the target's test class or method; no second test of the rule |
| the same rule with a different expected result | not a duplicate: the behaviours disagree. Keep both out of the fold and report it - the adapt code or the commit's bucket is in question |
| nothing for the rule | keep the forwarded test and translate it |

A target test that now carries a forwarded intent is proven in step 4 like a forwarded test.

## Step 2 - Strip capture-code

Remove or rewrite assertions classified as CAPTURE-CODE. Do not replace them with weaker
assertions that still pass vacuously. If stripping an assertion leaves a test body with
nothing to assert, remove the entire `def test_*` method and note it in the Continuation
Contract as "dropped - capture-code only, no intent preserved".

Never drop a test that has at least one INTENT assertion, even if much of its body was
CAPTURE-CODE.

## Step 3 - Translate API to target

OSM-ground every API reference for `tgt_version`:

- **Framework imports / base class:** call `test_base_classes(odoo_version='<tgt>', name='TransactionCase')`
  for the base-class menu, cursor contract and setUp behavior at the target version (do NOT use
  `lookup_core_api` for test base classes - it indexes core ORM/API symbols only and returns
  not-found). The standard import is `from odoo.tests import TransactionCase`; use
  `find_test_examples(query='TransactionCase setUp', odoo_version='<tgt>')` for a real setUp pattern.
- **Form helper:** its window and module path per series are `${CLAUDE_PLUGIN_ROOT}/snippets/odoo-era-boundaries.md` row 3 - confirm with `test_base_classes(odoo_version='<tgt>', name='Form')` and import from the path the target ships.
- **Test phase decorator:** `@tagged` or the phase decorators, per
  `${CLAUDE_PLUGIN_ROOT}/snippets/odoo-era-boundaries.md` row 8 - confirm with
  `find_test_examples(query='@tagged post_install at_install', odoo_version='<tgt>')`.
- **Field names that changed:** call `api_version_diff(symbol='<model>.<field>', from_version='<src>',
  to_version='<tgt>')` to surface renames. Map each renamed field. A field absent in `tgt`
  and with no rename entry is a CAPTURE-CODE candidate unless the intent doc confirms the
  feature still exists under a different model or field.
- **Method signatures:** call `model_inspect(model='<model>', method='summary', odoo_version='<tgt>')` to get
  current method signatures and field types. A method renamed or removed -> verify intent
  doc; if behavior is still expected, find the replacement via `find_override_point` or
  `find_examples`; if not expected, drop the test.
- **JS tests:** read the target module's framework mix with
  `js_test_inspect(module='<module>', odoo_version='<tgt>')` (QUnit and Hoot both ship on some
  series - `${CLAUDE_PLUGIN_ROOT}/snippets/odoo-era-boundaries.md` row 2) and translate to the
  framework that module uses on target, patterned on
  `find_test_examples(query='<framework> describe test expect', kind='js', odoo_version='<tgt>')`.

## Step 4 - Prove it after the code

Prove the forwarded test like any behavior test, AFTER the adapt code exists
(`${CLAUDE_PLUGIN_ROOT}/snippets/test-sensitivity-contract.md`): break the BUSINESS RULE it guards
on target, watch it fail, restore exactly - never "disable the adapt code", which an idiom or API
adapt cannot survive without a broken measurement.

- A `KeyError` / `AttributeError` / `Invalid field` on the target means YOUR TRANSLATION missed a
  renamed symbol in step 3 - a broken measurement, not a missing behavior. Fix it and re-run; it
  never classifies the commit.
- `BUCKET` (a) - already absorbed by target core - has no ported code to break. Run its forwarded
  test against the target with that commit's own code taken out of play (keep a copy, neutralise
  its hunks, run, restore): green = absorbed by core, keep the test and say so; red on the
  assertion = report the commit for re-bucketing to (b)/(c).

## What is BANNED in adapt mode

The bans from `${CLAUDE_PLUGIN_ROOT}/snippets/test-behavior-contract.md` apply without
exception in adapt mode. Additionally:

- **NEVER widen or relax an assertion to make the test pass** on the target. If the
  assertion was `assertEqual(val, 42)` on source and the target returns `43`, the test is
  FAILING FOR A REASON - root-cause whether the platform changed the behavior or whether
  the adapt code is wrong; do not change `42` to `43` to silence it.
- **Change `expected` ONLY when the target platform legitimately redefines the behavior**
  AND you can cite the reason: an OSM `api_version_diff` entry, a platform changelog
  entry, or an explicit note in the intent doc. Quote the source.
- **Do not drop a test because translating it is difficult.** Difficulty = the test was
  protecting something real. Escalate as BLOCKED with the specific obstacle.
- Do not add `@skip`, `pass`, or empty assertion bodies to silence a failing test.

## Linking back to fp-merge-absorption

Adapt mode runs inside the window
`${CLAUDE_PLUGIN_ROOT}/snippets/fp-merge-absorption.md` § Absorption window (inside the ONE no-commit merge) describes:

- Symbol-survival check runs BEFORE adapt mode. A field or method in the source test that it
  flagged as absent on target (`BROKEN TEST-SYMBOLS`) is CAPTURE-CODE for that symbol or a step-3
  mapping - never leave a reference to a removed symbol.
- The adapt code is written first; the forwarded tests and their breaks follow it in the same node
  (step 4).

## Continuation Contract for adapt mode

End with a block per `${CLAUDE_PLUGIN_ROOT}/snippets/continuation-contract.md`; `produced` lists
the translated test files. Besides the brief per-test report, state:

```
Re-bucket: <bucket (a) commits whose test went red on the assertion, or "none">
Dropped (capture-code): <test_* methods dropped and why, or "none">
Folded (target already tests it): <forwarded test -> target test it was dropped for or merged into, or "none">
Disagreeing: <forwarded test vs target test, the two expected results, or "none">
Expected changed: <changed expected values with cited reason, or "none">
```
