# Odoo i18n recipe - non-destructive .pot/.po

**Contents:** L1 - One build, every artifact exported from it - Keep Odoo's export format - Multi-language loop order - L2 - Diff-review reconcile - L3 - Hand-translate the residual - Validation before commit - Glossary and term choice

An existing translation is carried forward, not regenerated. A `.po` exported from a database
that has not loaded the existing translation comes out with empty `msgstr`s and a clean exit
code. The method: build a fresh instance that loads the existing `<lang>.po` (L1), export again
from it, review the diff of that export against the committed file and rule on every removed or
changed entry (L2), translate what is left (L3), validate (the gates). No PO library is used: the
diff comes from `git-toolkit:git-ops` and an agent rules on it.

It needs a running Odoo instance with the module installed; without one the run stops
(`docs/reference/INSTANCE-LIFECYCLE-BUILD-CONTRACT.md`). The export goes through
`instance_i18n_export` and the build through `instance_build`, on every series; no `odoo-bin`
export, import, language or demo option is composed by hand.

`<lang>` is a target language and `<lang>.po` the file exported for it; take every path from the
export's `exports` list. There is no default target language (`odoo-i18n` P0 resolves it or
stops).

## L1 - One build, every artifact exported from it

One build per module serves the whole run: the module installed with demo data (KT4), `en_US`
plus every target language active (KT1, KT3), and the `.pot` and every `<lang>.po` exported from
that one database (KT5). It is requested through the `odoo-instance` skill as one `instance_build`
op `init`: `modules` = the module, `demo` `on`, `languages` = every target language,
`skip_auto_install: true`. Before exporting, the `INSTANCE_HANDLE` of the build's final
`job_wait` lists `en_US` and every target language in `languages_loaded` (a code in
`languages_failed` is not loaded) and reads `demo: true`.

**One module per database.** Odoo exports a field's label and help as the last loaded module left
them, under the xmlid of the module that declares the field, so a sibling or bridge installed
beside the module leaks its text into this module's catalog. The database holds the module and
its dependency closure only, and only that module is exported from it; a dependency translated in
the same run gets a build of its own. `instance_i18n_export` refuses a database that holds more.

### Export order

One `instance_i18n_export` call on the handle's `lease_token`: `modules` = the module of that
build, `languages` = every target language (never `en_US`). The tool writes the `.pot` first,
then one `.po` per language, into the module's `i18n/` directory. `job_wait` until `result` is
not `timeout`; `exports` names every file written, and it alone says so: a log warning about a
language code beside a file listed there is not a failure. A refused call or a failed job is handled by
its remedy: a module without its demo data or a language not loaded means the build is wrong, so
replace the build and never export from another database. A module found in two addons
directories, or a language with two `.po` files, is reported for the operator to settle; no copy
or file is deleted.

The `.pot` is the term inventory, every `msgstr` empty; it reads the source language, so it is
the same file whichever languages are loaded, and it is exported once per module in every run,
never taken from disk or an earlier run and never committed over a `.po`. A `.po` is the existing
translation exported again, one per language.

**KT1 - a language is loaded by the build, selected by the export.** `instance_build`'s
`languages` loads a language into the database; `instance_i18n_export`'s `languages` only selects
which files to write and refuses a language no build of that database loaded. A language left out
of the build exports empty `msgstr`s.

**KT3 - `en_US` is active beside every target language.** The export baseline and the `-u`
reload resolve correctly only then. `instance_build` adds it to every build, so pass the target
codes only and load no language outside that build. `en_US` is never a deliverable: there is no
`en_US.po`.

**KT4 - the export build carries demo data.** Every record the module owns is exported - views,
actions, menus, groups, mail templates, selection and field labels - including the records its
`demo` files load, and Odoo's own committed `.pot` files carry those terms. A record's terms are
in the catalog only when the record is in the database, so a build without demo yields a
truncated catalog, and an export of a maintained `.po` from it drops the demo-owned entries the
committed file holds: they reach L2 as removed while their `msgid`s are still in the source. Demo
loads at install only, so such a build is replaced, not repaired
(`${CLAUDE_PLUGIN_ROOT}/snippets/odoo-build-facts.md` § Build facts the odoo-local tools apply).

**KT5 - one build behind the `.pot` and every `.po` of a run.** L2 compares two files that must
describe one term inventory. Builds that differ in demo, auto-install scope, addons path or code
state produce differences that belong to neither the code nor the translation. A build replaced
mid-run means every artifact is exported again from the replacement.

A port passes the source series' catalogs as `SOURCE CATALOGS`: they feed the translation memory
(`${CLAUDE_PLUGIN_ROOT}/snippets/translation-term-policy.md`, layer 0), never the `.po` the build loads, which is
the target's own.

### Isolate the term inventory

Terms of auto-installed siblings must not reach the catalog. Where the build's result says
`skip_auto_install: applied`, that is done. Where it says `unavailable`, isolate by database: one
build per module, in dependency order, each exported from a database that does not hold its
children.

## Keep Odoo's export format

After an export only the content of a `msgstr` changes:

- No line is rewrapped, no entry reordered, the header is not rewritten.
- No comment line (`#.`, `#:`, `#,`) is added, removed or edited.
- No `#. module:` comment and no whole entry is added by hand. Odoo writes that comment on every
  entry it exports, so an entry without one did not come from the export: fix the source so Odoo
  extracts the term, then export again.
- A `msgstr` written by hand takes the layout Odoo gave that entry's `msgid`: one line when it
  fits, else `msgstr ""` followed by one quoted segment per line, broken after each `\n` and
  wrapped at the width Odoo used for the `msgid`.

Before translating by hand, copy the exported file to the run's ISOLATE dir; gate 7 compares
against that copy.

## Multi-language loop order

- Once per module: the L1 build, with every target language in its one activation set.
- Once from that build: the L1 export, one call with every target language.
- Per language, then per module: build `glossary-tm-<lang>.json`, take the exported `<lang>.po`,
  run L2 and L3, then the gates, and write `translation-report-<lang>.json`. The `-u` reload
  reuses the lease of the L1 install (gate 3). Languages worked in parallel share that database:
  `${CLAUDE_PLUGIN_ROOT}/snippets/instance-handle-contract.md` § One build or export per database.

Every artifact is per language except the shared `<module>.pot`.

## L2 - Diff-review reconcile

1. The committed `<lang>.po` at git HEAD is the baseline; the L1 export wrote over the
   working-tree file. To start again from Odoo's export, call `instance_i18n_export` again on the
   same lease for that module and language.
2. The `odoo-i18n` skill obtains, through `git-toolkit:git-ops`, the changes of the exported file
   against its committed version and hands them to the leaf (`${CLAUDE_PLUGIN_ROOT}/snippets/git-delegation.md`). A
   leaf runs no git; without the diff it returns `NEEDS_CONTEXT(diff of <lang>.po)`.
3. Every removed or changed `msgstr` is ruled CORRECT, ARTEFACT or WRONG by
   `${CLAUDE_PLUGIN_ROOT}/snippets/po-entry-semantics.md` § Adjudicating a removed or changed entry, the ARTEFACT
   test applied before WRONG. An entry whose `msgid` changed and kept its `msgstr` must translate
   the new `msgid`. WRONG blocks: nothing is committed; the cause is fixed (a new build that loads
   the language, a new export) and the review runs again.
4. Once every such entry is CORRECT or ARTEFACT the exported file becomes the committed one,
   through `git-ops`, never by a leaf.

A `.po` exported from a database that did not load the translation is never written over a
committed one, and an export with an entry not ruled on is never committed.

A `_t()` msgid of a changed `static/src/**/*.js` file that is missing from the export is a lexing
loss, not a removed term: the JS extractor reads a regex literal written right after a keyword
(`return`, `typeof`, `case`, `throw`) as a division and drops every later term of the file.
Declare the regex as a constant and use it; reproduce with the series' own extractor on that file.

## L3 - Hand-translate the residual

Each entry left with an empty `msgstr` is handled by `po-entry-semantics.md` § An empty `msgstr`:
translated, or left empty when its correct translation equals the `msgid`; the `msgid` is never
written into a `msgstr`. Words follow the term policy, the layout follows § Keep Odoo's export
format, and the placeholders and the `fuzzy` flag are checked entry by entry as it is written
(§ Fuzzy and placeholders).

## Validation before commit

Each gate blocks on failure.

1. **Adjudication.** Every removed or changed `msgid` of the git-ops diff carries a ruling, none
   WRONG. ARTEFACT is neither a block nor residual: the entry keeps the empty `msgstr` Odoo
   exported.
2. **Placeholders.** Every entry translated in L3 satisfies `po-entry-semantics.md` § Fuzzy and
   placeholders; entries reproduced from the baseline need no new scan.
3. **Reload through Odoo, not `msgfmt`.** `languages_loaded` of the build's handle lists `en_US`
   and each `<lang>`; a missing one means a new build and every artifact exported again, never a
   language loaded separately - without it the reload passes while the translation stays
   inactive. Then `instance_build` (op `update`, the handle's `lease_token`, `modules`
   [`<module>`]) and `job_wait` until `result` is not `timeout`
   (`docs/reference/INSTANCE-LIFECYCLE.md` § `-i` vs `-u` semantics). It passes when the log has
   no translation error - an info line that a module has no translation for a language is not
   one: a catalog holding only code terms loads no record; `msgfmt` checks gettext syntax only, not Odoo's import. The reload runs
   on the lease of the L1 install: a new ephemeral lease names a database that does not exist.
4. **Exported from the adapted code.** In a forward-port or upgrade run the instance runs the
   worktree the adaptation wrote, not the source branch or the main checkout: `WORKTREE_PATH` is
   passed to `odoo-instance`, which leases the addons list re-rooted on it. Before the L1 export
   apply `${CLAUDE_PLUGIN_ROOT}/snippets/instance-handle-contract.md` § Addons coverage assertion; a miss blocks,
   because a `msgid` that exists only in the worktree would appear as neither removed nor changed.
5. **This run's `.pot`.** The `.pot` is the one this run exported from the installed code.
6. **Build shape (KT4, KT5).** The handle reads `demo: true`, and a module in scope whose manifest
   declares `demo` files has its demo records in the database (its `ir.model.data` rows for the
   records those files define); otherwise the catalog is truncated: new build. The `.pot` and
   every `.po` came from `instance_i18n_export` jobs on that one lease; otherwise export
   everything from one build and rule again. Check this before trusting the diff: a mass of
   removed entries whose `msgid`s are still in the source is the sign of a wrong build, not of
   translation to delete.
7. **Export format.** A plain file diff of each finished `.po` against the copy of Odoo's export
   differs only inside `msgstr`s; otherwise start again from Odoo's export and apply only the
   `msgstr` content.

## Glossary and term choice

`${CLAUDE_PLUGIN_ROOT}/snippets/translation-term-policy.md`: the glossary layers and their precedence, and the
independent-regime guard. Used when building the memory (P1) and when translating (L3).
