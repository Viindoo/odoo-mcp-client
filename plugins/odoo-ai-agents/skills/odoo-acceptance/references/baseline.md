# The baseline pass

For `odoo-qa-tester` in `MODE: BASELINE`, for the skill that launches it before the first gate
of a design session, and for the author who answers its flags.

## The baseline

| The change | Baseline |
|---|---|
| a new feature or a change to an existing module | the series' core and the modules of the scope, without the change: the tree as it stands before the first build node |
| an upgrade or a port of a module to a higher series | the module on the prior series, for what it does today; and the target series' core without it, for what core now does itself |

A baseline that cannot be built is not replaced by reasoning: every row says
`not run: <reason>` and the criteria keep their source rows as their only support.

## The brief (launcher)

```
MODE: BASELINE
ORACLE_PATH: <the SRS, or the design whose header holds the criteria>
MODULES: <the modules of the scope that exist in the baseline, dependency order; a new module: the apps of its business function>
WORKTREE_PATH: <the tree of the baseline>   ODOO VERSION: <its series>   PROFILE: <p | none>
PRIOR: <upgrade or port only: the tree and series of the module's prior version | none>
SHARE_DIR: <abs>   ISOLATE_DIR: <abs>   RUN_ID: <id>   SLUG: <slug>
REPORT_PATH: <SHARE_DIR>/designs/<slug>-<date>-baseline.md
USER LANGUAGE: <lang>
```

`model: sonnet`. A criterion the human adds or changes at a gate: resume the tester with its id.

## The procedure (tester)

1. **Build** the baseline database through `Skill(odoo-instance)`, with demo data; with `PRIOR`,
   one database per tree. Create one user per role the document names.
2. **Per requirement** the document states (an SRS: `## Scope` and `## Business rules`; a
   design header: its outcome): do the role's job on the baseline,
   through the screens and with the settings of the business function that bear on it (the
   Settings options, feature groups and configuration records; try the setting, not only the
   default). One row: `delivered` with the path a user takes, `delivered by setup` with the
   option or record and where it is set, or `not delivered` with what the role cannot do and
   every setting, group and record you tried. Each with a capture.
3. **Per acceptance criterion**: run its Given / When / Then on the baseline as its role - with
   `PRIOR`, a `kept` criterion of the module on the prior series' database, every other on the
   target's. One row: `PASS`, `FAIL` with the observed value, `NOT RUNNABLE` when the screen,
   menu or record it names does not exist on the baseline, or `unclear: <what is missing>` when
   it lacks a role, a step or a comparable value.
4. **Flag**, by the basis the document gives the criterion:
   - `kept`, and the baseline says `FAIL` or `NOT RUNNABLE`: `contradicted`;
   - `request` or `computed`, and the baseline says `PASS`: `already holds`;
   - `platform`: no flag, its support is its source row;
   - a requirement `delivered` or `delivered by setup` that the document scopes as new work:
     `already delivered`.

You record what the baseline does. You do not edit the document, judge the requirement or
explain a difference.

## The report

`REPORT_PATH`: the baseline built (trees, series, modules, databases); the requirement rows; the
criterion rows; the flags; every `not run` with its reason. Evidence under
`<ISOLATE_DIR>/visual/qa/<SLUG>/baseline/`. Return the path, the counts per row value and the
flags.

## The author's answer

Per flag, in the document and in your return:

- a requirement `already delivered`: it leaves the work to build, the document names the path
  or the setup, and no criterion is built for it;
- a criterion that `already holds`: its basis becomes `kept` - it guards what exists, and
  nothing is built for it;
- a criterion `contradicted`: it takes the value the baseline showed, with that row as its
  source; it becomes an open question when the request asks for the change or the baseline
  showed no value;
- a criterion `unclear`: rewritten until a tester can run it one way.
