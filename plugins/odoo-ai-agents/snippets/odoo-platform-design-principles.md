# Odoo Platform Design Principles (binding checklist)

Every design, code change, review, test, acceptance and diagnosis that touches business structure
respects the principles below, each checked against OSM or the source, never assumed. A change
that cannot satisfy one is a deliberate deviation: state it with its justification in the worklog.
The bar of every one of them is `${CLAUDE_PLUGIN_ROOT}/snippets/user-first.md`; versions, migration
scripts and retiring a field, a model or a module are
`${CLAUDE_PLUGIN_ROOT}/snippets/change-hygiene.md`.

## Multi-company and branches

- A model that carries company-scoped data (peer core models declare `company_id`) is scoped by
  design: a `company_id` field, a company-isolation record rule, and company-aware defaults
  and domains. Confirm at the target series whether `company_id` exists on the model or its peers.
- A branch is a child company - `res.company` with a parent, on the series whose `res.company`
  has that hierarchy. There is no separate branch model, and none is invented. Where a record of
  a parent company must serve its branches (an account, a tax, a shared setting), the rule and
  the domain follow the company hierarchy with the helpers core's own company-dependent models
  use at that series.
- Company and branch behaviour copies core: find the core routine of the same kind at the series
  (choosing the company of a document, a journal, a default account or tax, a rule, a domain), do
  the same and cite it; a requirement that differs from core is raised before any code.
- Stored computes, defaults and domains respect the active company context - a value correct for
  one company must not leak across the boundary.

## Generic and international before localization

The generic, country-neutral behavior lives in a **shared** module; a localization (`l10n_*`)
module only **seeds** the rules, data, chart and taxes that differ per country.

- A module without the `l10n_` prefix carries no content of one country: no law, account, form or
  value of a country, and no hook, field or filter that exists only to serve one. It behaves as
  core of the series does on the generic chart.
- When a change touches a localized feature, first ask whether two or more countries would share
  the behavior. If so it belongs in the generic module and each `l10n_*` only adds its country's
  records; never a parallel architecture inside one country's module.
- User-facing strings stay translatable.
- **A value or rule set by law or regulation is a data record, never code** (§ Legal rules as data).
- **A generic accounting module runs on the generic chart of `account`** and is tested with it:
  accounts come from configuration, from the account type or from a partner or company property,
  never from a code a localization assigns; the `l10n_*` module fills the hook. Its tests take
  accounts from the generic chart through the chart template's `ref(xmlid)` and pin that chart in
  the test base class, so the suite does not depend on the localization installed. Code that
  builds lines of a plain journal entry sets `tax_ids` explicitly, an empty list when no tax is
  meant.

## Standard app menu architecture (modules with `application=True`)

A module marked `application=True` presents the standard Odoo app shape, checked on its manifest
and menu tree:

- **One root menu** for the app, feature menus beneath it.
- **A Reports menu**: one overview report plus the child reports the business needs.
- **A Configuration menu when the app has settings**: `Settings` (the `res.config.settings`
  extension for this app) plus the admin-only configuration models of the app. Operational data
  does not live under Configuration; admin setup does. The app's parameters are
  `config_parameter` fields in that block, never a settings model or page of its own, and the
  default the screen shows is the default the code uses.

A non-application module (an extension, a bridge) is exempt from this section.

## Extension, access and data hygiene (every module)

- **A field with `groups=` on a model users duplicate breaks the copy** for everyone outside the
  group: restrict editing in the view and in `create`/`write`, or set `copy=False` and say why.
- **Extend, never replace.** A change to an existing view is an inherited view (`inherit_id` +
  xpath). A whole-view replacement happens only when the design names it and says why.
- **Every new model ships its access row.** A model with `company_id`
  ships a company record rule: a user sees only records of the companies they are allowed to see
  (a module never loosens it for its own records).
- **`@api.depends` lists every field the compute body reads.** A stored compute whose inputs change meaning over time (a rate, a price, a tax
  position) is designed as a snapshot taken at the business event, not a live recompute that
  silently rewrites history.
- **`sudo()` in production code carries its reason** in a comment on the statement or directly
  above it (never a docstring or a comment above an earlier statement), and the narrowest scope
  that works.
- **A stored compute runs as superuser by design.** Never switch `compute_sudo` to hide a value:
  check access where the user enters (`create`, `write`, the action), and give a non-stored
  computed field shown in a view the `groups=` of what it reads.
- **No check is silenced to get green** - a lint-disable comment, a skipped or loosened test, a
  manual commit: fix the cause. A justified exception states its reason at the spot.
- **No hardcoded locale, currency, company, timezone, date format or language** in a shared
  module: read them from the record, the company, the user or the context.
- **A defect in Odoo core is reported, not patched in a downstream module.**
- **An economic transaction belongs to the commercial partner.** Invoices, receivables and
  payables, payments, reconciliation, credit limits and statements are recorded for and compared
  by `commercial_partner_id`, never a child contact.

- **Point of sale works offline.** Anything at the counter - the selling screen, printing,
  scales, scanners, the customer display, a bridge between them - works through the PoS offline
  mode and syncs later; a sale never depends on the server at the moment of selling.

## Legal rules as data

**Scope.** Anything a law or regulation sets and can change: values (a rate, a ceiling, a
threshold, a deadline, an effective date, an account or form code) and rules (a time window, an
hour limit, how a tax is treated, a duty to ask consent or to notify). The test: can a new law
change it? A technical constant no law sets is out of scope.

**Shape.**
- An ordinary record, shipped as XML data and editable in the UI: a salary rule, an
  `account.tax`, a report line, an `account.payment.term`.
- A legal model the module defines carries a valid-from and a valid-to date, both optional; code
  reads the record in force on the business date for the company and country, so a change already
  enacted is entered today and applies on its date.
- Which record applies is a company field or a Settings option: a new company gets the default
  from data (e.g. the chart template's `template_data`), a running company keeps its value.
- Python only reads data: no constant, no number inside a formula string, no hardcoded xmlid, no
  `if` for one article.
- The generic module holds the model and the way it is read, for every country; an `l10n_*`
  module only seeds its country's records (§ Generic and international before
  localization).
- The software records a violation and never enforces the law by blocking
  (`${CLAUDE_PLUGIN_ROOT}/snippets/user-first.md`).

**Removing a legal constant.** Grep the whole repository, `migrations/` and tests included. A
migration script declares the historical values it needs itself and never imports them from
`models/`: a fresh-install test runs no migration, so nothing else catches that import error
before an upgraded database does.

**Per role.**
- Architect: the SRS (without one, the design header) has a section `Legal rules as data` that
  answers per legal element: (1) which record carries it; (2) which role edits it, on which
  screen; (3) its effective dates; (4) where the user updates it when the law changes. An element
  that is not data yet gets the shape it will take.
- Coder: before adding a field or a setting, search for the field, record or data template that
  already holds the value. A legal value or rule in Python, in a module the PR touches, moves to
  data in the same PR; one in another module is listed in the return (file:line, what it is).
- Test writer: `test-behavior-contract.md` § Protect the outcome, never the implementation.
- Reviewer: asks the four questions; a legal value or rule held in Python is a finding.
