# Configuration before code

Most of what an Odoo database does is decided by its configuration: Settings options, feature
groups, the configuration records of the business function (journals, taxes, fiscal positions,
accounts, routes, rules, structures, sequences, pricelists), system parameters, company fields
and data records. The same code gives different results under different configuration, and many
requirements are met by setting something up.

## 1. A requirement

Before a field, a model or an override is designed or written, list the configuration of the
target series that bears on the requirement and say whether a setup meets it, wholly or in part.
The answer names the option or record type and where a user sets it. Code is designed only for
what no setup delivers, and extends the configurable mechanism core already has for that purpose
before adding a parallel one.

## 2. A wrong result

A wrong amount, entry, report, state or screen is reproduced before it is ruled on, on the
configurations that can produce it. Its cause is then one of:

| Cause | Evidence | Goes to |
|---|---|---|
| `configuration` | the result follows the setup; another setup gives the expected result | the summary, with the setting to change; no code |
| `code` | the result is wrong on a setup that should give the expected one | the fix |
| `both` | the setup is wrong and the code mishandles it (no message, a silent wrong value) | the setting to the summary, the handling to the fix |

A result not reproduced is `unclassified`, never a defect. A diagnosis made without an instance
names the settings to compare and stays unproven.

## 3. Acceptance

Where configuration branches the behaviour under test (a costing method, a rounding mode, a tax
included in the price, a multi-step route, several companies), the scenarios cover each branch
the change touches, each on a database set up that way; a single default setup proves one branch.
