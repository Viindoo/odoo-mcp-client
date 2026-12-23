# Odoo coding guidelines - where to look

One directory per Odoo series, named after the series, each complete for that series: the
official coding guidelines of its branch plus plugin rules, each marked
`> Plugin rule (not in the upstream text):`. `javascript-coding-guidelines.md` beside the
directories is shared by every series.

## Which directory

Resolve the target series first (`${CLAUDE_PLUGIN_ROOT}/snippets/project-facts-resolution.md`),
then open `<series>/INDEX.md` and follow its "By file type" table: it names what to read before
writing each kind of file.

A series with no directory uses the nearest directory below it, or the lowest directory when
none is below, and reads every difference from
`${CLAUDE_PLUGIN_ROOT}/snippets/odoo-version-pivots.md` and
`${CLAUDE_PLUGIN_ROOT}/snippets/odoo-era-boundaries.md`.

## Where to look

The guidelines hold conventions. For everything else, take the source that owns the answer;
memory of another series is not a source.

| Question | Source |
|---|---|
| Does a model, field, method, view or XML id exist at the series; its signature, its override chain, its status | the Odoo Semantic index (`${CLAUDE_PLUGIN_ROOT}/snippets/osm-first-contract.md`) |
| What a series changed in an API | `${CLAUDE_PLUGIN_ROOT}/snippets/odoo-version-pivots.md`, then the index |
| How a mechanism of the framework works | the developer reference of the series, below |
| How core writes the same thing | an example of the series from the index, never one of another series |

## Developer reference of the series

Odoo's own reference, one branch per series:
`https://raw.githubusercontent.com/odoo/documentation/<series>/content/developer/reference/<page>.rst`.
Fetch the one page the question needs and search it by heading. A page documents a class or a
method through a directive that names it (`autoclass`, `automethod`): its text is then the
docstring in the source, which the index returns.

| Topic | `<page>` |
|---|---|
| Access rights, record rules, groups, field access | `backend/security` |
| Fields, recordsets, environment, domains, SQL | `backend/orm` |
| What each release changed in the ORM | `backend/orm/changelog` |
| Test classes, tags, running tests | `backend/testing` |
| Data files: XML, CSV, `noupdate` | `backend/data` |
| Actions | `backend/actions` |
| Controllers and routes | `backend/http` |
| Mixins (mail, activities, website, rating) | `backend/mixins` |
| Manifest keys | `backend/module` |
| Performance: profiling, batching, indexes | `backend/performance` |
| Reports | `backend/reports` |
| Data population blueprints | `backend/populate` |
| Upgrade scripts | `upgrades/upgrade_scripts` |
| View architectures and their attributes | `user_interface/view_architectures` |
| OWL components, hooks, services, registries | `frontend/owl_components`, `frontend/hooks`, `frontend/services`, `frontend/registries` |
| Assets and bundles, JavaScript modules, patching | `frontend/assets`, `frontend/javascript_modules`, `frontend/patching_code` |
| QWeb | `frontend/qweb` |
| JavaScript unit tests | `frontend/unit_testing/hoot`, `frontend/unit_testing/mock_server`, `frontend/unit_testing/web_helpers` |
| Command line | `cli` |

A page that does not exist on the branch: list `content/developer/reference` of that branch -
older branches lay the same topics out under other directories, and a mechanism the series does
not have has no page.
