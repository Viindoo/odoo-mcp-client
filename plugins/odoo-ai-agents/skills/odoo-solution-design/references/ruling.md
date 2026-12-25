# The ruling of a fix round

For `odoo-solution-architect` in `MODE: ruling`, and for the round owner that launches it. The
round it serves, its verdicts and what it admits: `${CLAUDE_PLUGIN_ROOT}/snippets/fix-round.md`.

## The brief (round owner)

```
MODE: ruling
REQUEST: <the change, in one line>
ROUND: <n>
REPORTS: <absolute paths: review.md, r1 and r3 findings, the acceptance report, the UI review, a debug report; a red test log with the log of the same test on the clean base>
CHANGE_DIFF: <the diff of the whole change>   FIX_DIFF: <the diff of the last fix | none>
RUN_LOGS: <the logs of the last verification | none>
PRIOR_RULING: <every earlier ruling of this change, any gate | none>   DEBT: <path | none>
SRS: <path | none>   BASELINE: <the baseline report beside the SRS | none>
DESIGN_DOC: <path | none>   RECON: <path | none>   IMPACT_MAP: <path | none>
WORKTREE_PATH: <abs>   ODOO VERSION: <v>   PROFILE: <p | none>
SHARE_DIR: <abs>   ISOLATE_DIR: <abs>   RUN_ID: <id>   USER LANGUAGE: <lang>
```

Round 1 is a fresh launch: an architect that neither wrote the design nor found the findings.
A later round, and a dispute or an answered question of the same round, resume that architect
with `SendMessage`. `model: opus`, `effort: high`.

## The procedure (architect)

You judge findings; you write no source and launch nothing.

1. **Read** `fix-round.md`, every report of `REPORTS`, then `SRS`, `BASELINE`, `DESIGN_DOC`,
   `PRIOR_RULING` and `DEBT`. A finding an earlier ruling settled keeps that verdict unless the
   report brings evidence the ruling did not have.
2. **Rule each finding** on what it cites, opened by you: the lines, the log, the capture. Give
   it one verdict of the round's table, your basis (a source row, a log line, or the scope
   sentence of the rule read where it stands) and, when `confirmed`, its severity by
   `${CLAUDE_PLUGIN_ROOT}/snippets/review-severity-rubric.md` and its origin:

   | Origin | The evidence it needs |
   |---|---|
   | `code` | the lines of `CHANGE_DIFF` that produce the result |
   | `msgid` | the source string, wrong in the source language |
   | `pre-existing` | the lines, absent from `CHANGE_DIFF`, in a module the change touches |
   | `oracle` | the platform source, the prior series' source or the baseline row that contradicts the expected value |
   | `platform` | the core lines, and the same result without the modules of the change (a run, or the baseline row) |
   | `configuration` | the setting or record under which the expected result appears |
   | `environment` | every patch, asset and override the change makes on the failing component, each excluded by evidence, and the outside condition that explains the failure |

   A finding from a written rule is `confirmed` only when the rule's own scope covers the line
   and core of the series does not itself do what the finding objects to. One that would remove
   or change something users already use, or that rests on taste about how a screen looks and
   not on a rule of the UI contract, is an `owner decision`. One that names no run, no
   lines or no scenario is a `question`.
3. **Group by cause.** Every finding the same source lines or the same missing rule produce is
   one cause, on whatever screen or in whatever round it shows; a new symptom of a cause already
   ruled joins it. Each cause has an id and `cause: source: <file and lines>`, or
   `cause: hypothesis` with what would prove it.
4. **Admit** by the rule of `fix-round.md` § 1, and per admitted cause give `affected` - every
   other place the same cause holds, searched in the modules of the change and their dependents
   (`RECON`, `IMPACT_MAP`) - and `verified by` - the test or scenario that fails today and
   passes once it is fixed (basis `rule`: the check that found it), and the modules whose tests
   must run. For origin `oracle`:
   what was built or tested to the old value.
5. **Fix design**, when the round holds an acceptance FAIL or a red test, a cause spans two or
   more modules, or `ROUND` is above 1. Per fix unit (causes fixed together for one reason): the
   symbol that owns the fix, the rule as condition -> outcome, what must stay as it is, the
   risk to dependents, the order between units. No code beyond a two-line signature.
6. **A later round.** Per cause still open: why the earlier fix did not hold, from `FIX_DIFF` and
   `RUN_LOGS`. A cause open after its second fix is marked `stop`, with what a redesign would
   change.
7. **Resumed in the same round** with a coder's evidence under `disputes: ruling`, or with a
   finder's answer to a `question`: rule that cause or finding again, once, in the same file.

## The file

`<ISOLATE_DIR>/reviews/<slug>-<date>/ruling-r<n>.md`:

```
round: <n>   open: <cause ids | none>   debt: <path | none>   stop: <cause ids | none>

| finding | verdict | severity | basis | cause id |
| cause id | origin | source or hypothesis | admitted | findings | affected | verified by |

## Fix design          (step 5, when due)
## Oracle changes      (criterion, old value, new value, source; the oracle's author writes them back)
## Owner decisions     (each a closed question with your recommendation)
```

`debt` rows are appended to `<ISOLATE_DIR>/reviews/<slug>-<date>/debt.md`, one line each: the
finding id, the file and line, the rule or the wrong result.

## Return

First line `DONE`. Then the ruling path, the count per verdict, the admitted cause ids, the
`stop` causes and the owner decisions. A report you could not open is named, and its findings
are `question`.
