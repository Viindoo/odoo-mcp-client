> Source: the `odoo.tests` package and the `web` test suite of the Odoo 20.0 source, and https://raw.githubusercontent.com/odoo/documentation/20.0/content/developer/reference/backend/testing.rst. What they do not state is written here as a lookup, never as a guess.

# Odoo 20.0 - Writing tests

Series-dependent facts only. What a test protects and how it proves it are in
`${CLAUDE_PLUGIN_ROOT}/snippets/test-behavior-contract.md` and
`${CLAUDE_PLUGIN_ROOT}/snippets/test-sensitivity-contract.md`; which records a test may touch is
in `${CLAUDE_PLUGIN_ROOT}/snippets/modularity-contract.md`.

## Python test classes (`odoo.tests`)

`TransactionCase` (one savepoint per test, rolled back; `setUpClass` calls `super()` first),
`HttpCase`, `Form` and `O2MForm`. `SingleTransactionCase`, `SavepointCase` and `HttpSavepointCase`
do not exist in this series: use `TransactionCase`, and `HttpCase` for the HTTP one. Confirm a
class before importing it: `test_base_classes(odoo_version='20.0')`.

Install phase: a test class is `post_install` by default and needs no install-phase tag. A class
runs in exactly one phase; one that must run right after its module installs is tagged
`@tagged('at_install', '-post_install')` with a comment above it saying why, because it keeps the
run from being parallelized. Selection on the command line: module tags `/<module>`.
`cr.commit()` and `cr.rollback()` never appear in a test.

## Form tests

`Form(record_or_model)` drives onchanges server-side the way the web client does, then `.save()`.
Use it to prove behaviour that lives in an onchange or in a form-only modifier; a `Form` save
persists fields the real client never sends, so a rule that must hold on the real client is
covered by a tour or an `HttpCase` as well.

## HTTP and tours

`HttpCase` starts a real server. A tour runs with `self.start_tour("/odoo", "<tour_name>", login="admin")`
from an `HttpCase`. The tour file lives under `static/tests/tours/`; copy the registration form of
one tour returned by `find_test_examples(query='tour', odoo_version='20.0')` from a module of this
series, never from another series.

## JavaScript unit tests

Hoot is the only runner. Test files live under `static/tests/` and end in `.test.js`. The
`[HOOT] Test suite succeeded` marker is a verdict for its own logger scope only; another scope of
the same log can still fail. Confirm the asset bundle name with
`find_test_examples(query='hoot unit test bundle', odoo_version='20.0')` before writing the
manifest entry. A QUnit test ported from an older series is rewritten as a Hoot test.

> Plugin rule (not in the upstream text):

- No per-module JS runner exists: a module's JS unit tests run inside `web`'s suite classes, which
  run the JS tests of every installed module; read the module's own failures from the log. When JS
  unit tests are in scope, tag both `/web:WebSuite.test_unit_desktop` and
  `/web:MobileWebSuite.test_unit_mobile`: green on one proves nothing about the other. The mobile
  suite runs at `375x667` with touch emulation.
- A test titled for a device condition establishes that condition itself (`mockTouch(true)` or
  `mockTouch(false)`).

## Demo data

Demo data does not load by default, and a test run stops after init: a test builds every record
it needs and never relies on demo data.

## Data rules

A test creates or reads records only from its module and that module's upstream closure, through
the same calls a user path makes (create, confirm, post, pay): no direct writes to state or
computed fields, no `raise` to simulate a failure. Full rule set: the two test contracts named
at the top of this file.
