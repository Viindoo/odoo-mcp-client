# Test-Behavior Contract (protect the business outcome, drive the real workflow)

Where a case falls outside these rules, keep their intent: the test fails when the business
rule breaks and keeps passing through every correct change.

## Existing tests first: reuse, merge, remove

Before writing, read the tests that already exercise the models the change touches (the index's
covering tests, the module's `tests/`). Per behavior: fully covered -> write nothing and name the
covering test; partly covered, or new on data a class already arranges -> a method in that class;
a new class only when none arranges what the test needs.

In the classes you read, a test that cannot fail for a rule of the module goes in the same
change: one with no assertion on what the module decides (`assertTrue(True)`), one that repeats
another's scenario (keep one), one that only freezes the present or asserts display text (below).
A test that guards a rule of its own stays, even when a new test reaches that rule on its way;
one you suspect but cannot show is reported, not removed. Name each test removed or merged with
its reason.

## What a test costs

- **Shared records are built once per class**, in the class-level setup the series gives
  (`skills/_shared/coding_guidelines/<version>/tests.md` § Python test classes). Each test runs in
  a savepoint that is rolled back, so tests change them freely. `setUp` holds only what no
  rollback restores: a patch, a mock. A class whose `setUp` creates records moves them to the
  class-level setup when you add to it.
- **Only the records the rule needs**: one where one proves it, several in one `create` call with
  a list, never in a loop.
- **Arrange without effects no test asserts**: start from the common test class of the module or
  its closure; core's base test class of the series shows the context that skips mail tracking.
- **The lightest class that reaches the rule**: a model test before `Form`, `Form` before a tour.

## Protect the outcome, never the implementation

Assert observable business results: the return value, the resulting state, the records produced,
the exception TYPE. Never assert the HOW - private calls, call counts, intermediate variables, SQL,
the ORM cache. Example: assert `order.state == 'sale'` after confirming, not that
`_compute_over_cap` was called once. A test never asserts what core guarantees (the ORM, access
rules, view rendering, cascades, widgets) or what a core flow or setting already delivers: it
pins what the module's own code decides - its guards, rules, computes and exits. Two sharp tests judge a suite before a rewrite: rename a private method, and
refactor with the same result; a test that goes red pins the how and is deleted, not repaired.
A legal value or rule (`odoo-platform-design-principles.md` § 6) is tested by changing its record
or setting and asserting that the result follows - raise the ceiling record, the computed
allowance follows - never by asserting the value it holds.

A test double sits below the layer that holds the defect, so the code under test still runs: a
double that wraps the defective code passes whatever the code does. A stand-in for an object many
layers probe (the HTTP request, the session) answers only what it was given - a bare class
holding those attributes and no other, a real mapping for the session - never a `Mock`, whose
truthy answer to every attribute steers production code into branches it never takes.

## Drive the real workflow

Reach a state through its real transition - `action_confirm()`, `action_post()`,
`button_validate()` - never by seeding the end `state` in `create()`. Run the action under test as
the real user with `with_user()`; `sudo()` is for arrange data only, because on the action under test
it silently passes a broken access rule. Example: BAD vs GOOD below.

A test user of a role holds the internal-user group plus the role's group: created with an
application group alone it is a share user, denied almost everything, so a denial test passes for
the wrong reason. Before a test expects a denial, name a real set of groups that reaches the
denied branch - a mandatory dependency may grant the same access to every group that can open the
model; when no real group is denied, build the denial with a record rule or by lowering the access
row inside the test, never with a weaker user who is stopped earlier by another check.

A test creates its users with the series' test-user helper (`new_test_user`, or
`mail_new_test_user` in a module that depends on `mail`), groups given by xml id, so the user
holds exactly the groups named; `res.users` is created directly only in a test of user creation
itself (the rights a new user gets, who may create one), with a comment naming that case.

A tour of a backend screen starts at the web client home of the series and reaches the screen
the way a user does - the app, the menu, the record - never through an action or record address;
a public or portal page keeps the address its visitor opens. A tour proves something only when
its file is declared in the module's test asset bundle and a test starts it.

A module that ships groups, access rows or record rules has ONE access test per relevant business
group - what the group may and may not do, record rules and multi-company included; extend the
existing one, never add a second.

## Test code is not product code

- **No translation call** (`_`, `_lt`, `env._`, `_t`) in a Python test, a JS test or a test
  tour: write the literal string. Kept: a test whose subject is the translation mechanism; a model a
  test module declares.
- **No `raise` in a Python test.** Fail with `self.fail` or an assertion, skip with
  `self.skipTest`, make a stand-in fail through the mock's `side_effect` (an exception or a list
  of answers), roll back on purpose by closing the savepoint with a rollback where the series
  has that call (without it, that `raise` is kept). Kept: a `side_effect` function that decides
  from its arguments whether to fail (it raises what the real thing raises, with a constant
  message); a skip in the class-level setup; a model a test module declares; a block the test
  enters to assert how the code under test handles the exception raised in it.
- **No cache reset.** A test never clears or invalidates a cache of the ORM, the environment or
  the registry, whatever the series names the call: a user cannot, and what the ORM wrote it
  reads back. Read the value directly after the code under test; the request helpers, `Form`
  and `assertRaises` of the series reset what a request would (the series' `odoo.tests`
  shows which). A right is checked by the access-check call, a search or `assertRaises`, never
  by an attribute another user already read; a value computed by a query is read once, after
  the change. Kept: after the test changed the database outside
  the ORM (its own SQL, a hook script, another cursor); a query-count measurement; a test whose
  subject is a cache. A value stale for any other reason is a product defect: report it.

A kept case carries a comment naming it, on the statement or on the comment lines directly
above it. The three bind the lines a change adds; a test an upgrade or a port carries keeps its
own until its code changes. In review each is MED.

## A module that only serves tests

It is named `test_<name>` with category `Hidden/Tests`, and exists only when the owner of the
behaviour cannot hold the test: a module of abstract models that needs a concrete one, or an
adjustment of another module's suite that would need a reference outside the owner's `depends`.
A scenario across two modules is tested in their bridge module, or in the owner with the input
seeded directly; a test that skips itself when a sibling module is missing is in the wrong module.

## Simulate the user with Form

When the rule is triggered by data a user enters in a form view (an integrity guard on save, an
onchange, a default, readonly/required, a policy flag), arrange AND act through `Form`:

1. Read the form view first (OSM `model_inspect` views, or the view XML in the worktree) for the
   fields the acting user can set.
2. Set only those fields, in the user's order, so onchanges fire as they would; pass `view=` when the
   behavior lives in a specific view. Never force a field the user cannot set.
3. A value that breaks data integrity (a duplicate, a broken reference, an impossible state):
   `save()` inside `assertRaises(<BusinessError>)`, then assert the stored values are unchanged. A
   value past a policy or legal limit: plain `save()`, then assert the audit flag is set and the
   action went through. Accepted value: plain `save()`, then assert the stored outcome.
4. A button = call that button's method on the saved record as the acting user.

ORM `create` / `write` is only for arrange data the user does not enter in that flow; setting a
user-entered field through the ORM bypasses the rule under test.

## Never freeze the present

A test must keep passing when someone ADDS a field, view, method, module or record. Never assert a
count of files / records / fields / views / menus (unless the count IS the business result), that
something EXISTS or what it is NAMED, an arch string, or `__manifest__.py` contents. Example: not
`assertIn('discount_over_cap', Model._fields)` - assert what the flag does. Nor a private method's name
or call count, an absolute line number, or the removal or retirement of a thing; a count of
repo-owned records is a floor with an emptiness guard, never an equality. A migration script is
proven by a real upgrade (seed data on the old code, update on the new, read the state back),
never by a test. A test of a scenario the product never produces for a real person is deleted;
deleted tests are not converted into new ones to fill a gap - the gap is reported.

Under the registry test mode an `HttpCase` enables, a cursor taken from the registry is a savepoint
of the test's own transaction: a test cannot tell a commit that escaped from one rolled back with
it. Do not write that assertion; prove the claim by listing every `cr.commit()` call in the source
and say in the report that it is proof by enumeration.

## Never assert TRANSLATED or DISPLAY text

Labels, `string=`, `help=`, `placeholder`, selection labels, exception message prose, menu /
action / report / group names, a rendered UI string and every `.po` `msgstr` are improved by
people who never see the test suite, so a test pinned to that wording (`str(e) == "..."`,
`assertRaisesRegex` over prose, a translation count or coverage) fails on an improvement. A test
asserts no word the product's author wrote. It may assert that a message contains a value the
test chose or read from a record or a fake: a name, a code, a number, a sentinel, a payload.

Assert the stable thing underneath:

| Instead of the text | Assert |
|---|---|
| the exception's wording | the exception TYPE and the record's values / state unchanged |
| a selection's label | its technical VALUE (`state == 'sale'`) |
| a field's `string` / `help` | the behavior the field drives - or nothing |
| a menu / action name | what triggering the action produces - or nothing |
| "the term is translated" | nothing - this is not a test |

The i18n MECHANISM stays assertable: a message wrapped in `_()`, a `msgstr` keeping its `msgid`'s
placeholders, a record resolving under a given `lang` context.

A tour may click an element by its visible label when no stable handle exists; prefer a
`data-*` or technical selector, and never make the locator the thing under test.

Deleting an existing assertion of this kind is cleanup, not loosening - say which one went and why.
RELAXING it to keep it green (widening a regex, a case-insensitive compare, a substring) stays
banned. A `.po` catalog is validated by
`${CLAUDE_PLUGIN_ROOT}/skills/odoo-i18n/references/i18n-recipe.md` § Validation, never by the suite.

## Keep the test simple

Arrange-Act-Assert, one business rule per test, readable top-down by a junior. Expected values are
literals from the business rule - never computed in the test, no loops or helpers that build
expectations, no re-implemented rule. Example: the GOOD tests below.

Sample sentences, record names and throwaway strings are English, the source language of Odoo
strings; another language appears only when language itself is under test.

## Odoo BAD vs GOOD (confirm workflow)

BAD - seeds the end state, so a broken `action_confirm` is never caught:

    order = self.env['sale.order'].create({'partner_id': self.partner.id, 'state': 'sale'})
    self.assertEqual(order.state, 'sale')  # tests the assignment, not the workflow

GOOD - the salesperson fills the form, then clicks the button; one rule per test (rules: a line
discount above 20% sets the audit flag and the order still confirms - a policy limit; a
customer reference already used by another order is refused - an integrity guard):

    def test_discount_above_cap_confirms_and_sets_audit_flag(self):
        f = Form(self.env['sale.order'].with_user(self.salesman))
        f.partner_id = self.partner
        with f.order_line.new() as line:
            line.product_id = self.product
            line.discount = 25
        order = f.save()
        order.action_confirm()
        self.assertEqual(order.state, 'sale')
        self.assertTrue(order.discount_over_cap)

    def test_duplicate_client_ref_is_refused_on_save(self):
        f = Form(self.draft_order.with_user(self.salesman))   # setUp: client_order_ref 'PO-1'
        f.client_order_ref = self.other_order.client_order_ref
        with self.assertRaises(ValidationError):
            f.save()
        self.assertEqual(self.draft_order.client_order_ref, 'PO-1')
