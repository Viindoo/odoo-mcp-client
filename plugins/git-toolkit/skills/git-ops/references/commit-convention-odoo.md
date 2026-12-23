# Commit Convention - ODOO standard

Loaded by `${CLAUDE_PLUGIN_ROOT}/snippets/commit-convention.md` when detection resolves to ODOO;
the rules of that snippet apply on top of this file. Source: the Odoo git guidelines
(`content/contributing/development/git_guidelines.rst` of `odoo/documentation`), which hold for
every Odoo series.

## Subject

```
[TAG] module: describe the change in a short sentence
```

- `[TAG]` comes from the tables below, with no space inside the brackets.
- `module` is the technical name (`sale`, `account`), never a functional label. Several modules
  are listed (`sale, account:`) or written `various:`. A change of no module (repository-wide)
  has none: `[TAG] description`.
- The description starts lowercase, completes "if applied, this commit will ..." and carries the
  reason of the change. A single word such as "bugfix" or "improvements" is not a subject.

## Tags

| Tag | Use for |
|---|---|
| `[FIX]` | a bug fix, in a stable branch or of a recent bug in the development branch |
| `[REF]` | a refactoring: a feature heavily rewritten |
| `[ADD]` | a new module |
| `[REM]` | removing resources: dead code, views, modules |
| `[REV]` | reverting a commit |
| `[MOV]` | moving files, or code from one file to another; the moved content is unchanged, so git keeps its history |
| `[REL]` | a release commit |
| `[IMP]` | an improvement: the incremental change no other tag fits |
| `[MERGE]` | a merge commit: a forward-port of fixes, or the main commit of a feature made of several commits |
| `[CLA]` | signing the contributor license agreement |
| `[I18N]` | translation files |
| `[PERF]` | a performance patch |
| `[CLN]` | code cleanup |
| `[LINT]` | a linting pass |

Two tags this toolkit adds to the guideline's list; where the repository's history tags these
changes differently, follow the history:

| Tag | Use for |
|---|---|
| `[UPG]` | upgrading a module's code to a higher Odoo series |
| `[MIG]` | database migration scripts (a `migrations/` folder), never a code upgrade |

A change that fits several tags takes the first of: `[REV]`, `[MOV]`, `[I18N]`, `[ADD]`, `[REM]`,
`[REL]`, `[MERGE]`, `[UPG]`, `[MIG]`, `[CLN]`, `[LINT]`, `[PERF]`, `[FIX]`, `[REF]`, `[IMP]`.

## One module per commit

A commit changes one module, so the history of a module reads alone and its change can be
reverted alone. A request whose paths span several modules becomes one commit per module, the
module the others depend on first, each with its own subject. It stays one commit, its modules
listed in the subject, only when the request says the parts work only together or a part alone
would leave the tree broken (a renamed symbol and its callers).

## Body

Explain why the change is made: its purpose, the problem it solves. Name the part of the code it
affects (module, library, transversal object). What changed is in the diff: describe it only
where a technical choice was made, after the why, with the reason for that choice. "It was
requested" is not a reason. A full paragraph is better than a terse line.

## References

The last lines of the body, after a blank line:

```
task-123      the task the change belongs to
opw-123       the support ticket
Fixes #123    closes that issue
Closes #123   closes that pull request
```

## Example

```
[FIX] website: remove unused alert div, fixes look of input-group-btn

Bootstrap's CSS depends on the input-group-btn element being the
first/last child of its parent. This was not the case because of the
invisible and useless alert.
```
