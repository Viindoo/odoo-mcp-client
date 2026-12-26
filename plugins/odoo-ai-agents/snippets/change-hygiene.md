# Change hygiene: versions, migrations, retirement

Applies within one series; a cross-series code upgrade follows
`${CLAUDE_PLUGIN_ROOT}/snippets/upg-conventions.md` § Convention 0. A deviation goes in the worklog with
its reason.

- **Migrations are decided last.** Within one PR, the plan's `migration` node is the ONLY
  step that edits a module's `version` or creates a `migrations/` folder; its `odoo-coder`
  (`MODE: migration`) writes them, after every code, test, review, acceptance, debug, i18n and
  docs node and immediately before `integrate`. Several nodes touching one module never bump it
  separately - they record what existing data needs in the worklog for that node.
- **One version bump per changed module.** Every module with a change outside its tests
  (`tests/`, `static/tests/`) gets ONE bump of its short `version` per PR, by the smallest step -
  `x.y.z` -> `x.y.(z+1)`, a two-component `x.y` -> `x.y.1`, never `x.(y+1)`; versions compare
  numerically, a missing component read as 0 (`0.3` < `0.3.1` < `0.4`). The version is what tells
  an existing database, and the platform hosting it, that the module must be reloaded. Not
  bumped: a module new in the PR, a `test_*` module, a module not installable after the PR, and a
  module the PR upgrades to this series (`installable` False before, True after). After a rebase
  onto a base that moved, the bump is taken again from the new base.
- **A migration script only when existing data must change.** A change that makes data the
  databases of this series already hold wrong adds ONE folder
  `migrations/<series>.<new short version>/` holding at most one file per stage
  (`pre-migrate.py`, `post-migrate.py`, `end-migrate.py`), never a file named after a business
  topic and never an edit to a folder that already exists. A folder named in the short form runs
  on every series the module ships on, and is written only when the SRS asks for that.
  `${CLAUDE_PLUGIN_ROOT}/scripts/lib/migration_gate.py check` proves the version and the folder
  (`--help` states every rule).
- **A released series keeps what its databases rely on.** No field, model or XML ID that holds
  data is removed or renamed (retire it, below). A renamed method keeps its old name as a wrapper
  that logs a deprecation warning, calls the new one and carries a TODO, and every caller moves to
  the new name; code retired with no replacement is deleted outright. Views and layouts may
  change. This binds a module that is already installable on the series whenever a PR changes it,
  a PR that upgrades other modules to the series included.
- **A database upgrade between series is never module work**: it takes a dedicated upgrade tool
  and repository, never this plugin. A module migration script only moves the data of the
  module's own change within one series.
- **Retire, do not delete.** A module, model or field that customer databases hold data in stays
  in place with a TODO naming the next major that removes it - in `__manifest__.py` right under
  the `name` key for a module, a short comment on the definition for a model or field, naming what replaces it; nothing reads,
  writes or shows a retired item, and a `test_*` module is exempt. Only a
  pre-migration script removes data that carries an XML ID; no remaining module uses anything of
  a retired one.
- **Data files declare only part of a module's XML IDs.** Odoo mints more for `_inherits`
  records and for the records a cron or a user creates; a migration never lists XML IDs from the
  data files - it reads them from the database.
- **Removing a `noupdate` data file deletes its records** at `_process_end` and cascades into
  customer records through `ondelete='cascade'`. A record customers reference is pinned by
  dropping its XML ID, never by removing the file.

**A module merge is semantic.** Code merged from another module reads as if written once in the
target: one class per model, no same-module `super()` chain where one method does, view
extensions folded into the base view, and every shell or "module not installed" fallback deleted.
