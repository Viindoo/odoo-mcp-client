# Fix round

How the findings of review, acceptance, UI review and red tests become one fix by the coder that
built the node, and when fixing stops. It binds the round's owner: the plan runner at its
`fix-round` node, a skill that resumes its coder, the main agent after a review. A round is one
fix by the coder and its verification. Rounds are counted per change, over every review and gate
of it: a later gate receives the earlier rulings and continues their number.

## 1. Collect, then rule

No fix starts while a gate of the change still runs. The mechanical pass of a node (R1 after its
build) needs no ruling: the coder fixes its CRITICAL and HIGH once, or returns one with the words
of the rule that leave the line out; R1 re-checks once. What is returned or still open joins the
ruling, its MED and LOW the debt list.

When the gates have returned with a CRITICAL, a HIGH, a FAIL or a red test, launch
`odoo-solution-architect` in `MODE: ruling`
(`${CLAUDE_PLUGIN_ROOT}/skills/odoo-solution-design/references/ruling.md`); it writes
`ruling-r<n>.md` beside the review. A proven debug diagnosis is its own ruling. With none of
those there is no ruling: the MED and LOW are the debt list (§ 4).

The ruling gives each finding one verdict, each `confirmed` one its severity and origin, and
marks what the round admits:

| Verdict | It goes |
|---|---|
| `confirmed`, admitted, origin `code`, `msgid`, or `pre-existing` in a module the change touches | to the coder (§ 2) |
| `confirmed`, origin `oracle` | to the oracle's author, who corrects the value (`${CLAUDE_PLUGIN_ROOT}/snippets/acceptance-oracle-contract.md` invariant 3); what was built or tested to the old value is a cause for the coder, and the scenario runs again in § 3 |
| `confirmed`, origin `platform` or `configuration` | to the summary, with the evidence or the setting |
| `confirmed`, origin `environment` | to its gate for one re-run |
| `not a defect` | to the summary; a CRITICAL or HIGH its finder still holds is settled by running its scenario |
| `question` | to its finder to run or trace, then ruled |
| `owner decision` | to the requirement's owner; work it adds is a new node |
| `debt` | to the debt list (§ 4) |

A re-run, a question and a dispute each happen once per finding; the second time it is an open
cause.

**Admitted**, in any round: a CRITICAL or HIGH a run reproduces (an oracle FAIL and a red test
count as HIGH); a CRITICAL or HIGH with the basis `rule`; a security defect, a loss or silent
corruption of data, or an outside effect that cannot be taken back, with a concrete path. From
a gate's first report on the change: a CRITICAL or HIGH traced in the source. In a later round:
a cause still open after its fix, and a result right before the fix and wrong after it.
Everything else real is `debt`.

## 2. One resume of the coder

Open the evidence of each admitted cause yourself; one whose evidence does not show it goes
back to the architect as a question. Send the coder the ruling path and the cause ids, nothing
of your own. A cause marked `hypothesis` on an acceptance FAIL goes to `odoo-debug` first with
the tester's steps; its report replaces the cause. The coder fixes by the ruling or by a proven
diagnosis; a root it reads differently comes back as evidence under `disputes: ruling` and goes
to the architect, never to a relaunch. Append to `debt.md` every debt line a coder or a reviewer
returns.

## 3. Closed by a run

Run the checks the ruling names on the integrated tip: the tests of the touched modules and of
their dependents, the failed scenarios and those whose expected value changed by the tester, the
touched screens by the UI reviewer. Then resume R2 with the fix diff and the log paths (a round
without an R2: read the logs yourself); a cause is `closed` only on a log that shows it. A FAIL
that does not reproduce goes to `odoo-debug` or stays open.

## 4. Stop, then close the debt once

A cause whose second fix is verified still open is not patched again; a fix in the mechanical
pass counts. When the third round is verified, nothing more is patched. Hand the human the
chain, the open causes, the expected values that changed, the debt list and your recommendation:
deliver with them, or redesign through `odoo-solution-design`. An unattended run delivers with
that list in the PR body and finishes the rest of the plan; with an open cause of security, data
loss or an effect that cannot be taken back it ends `BLOCKED`.

With no cause open, the node's coder fixes the debt list in one pass, with every `[BLOCK]` of
`${CLAUDE_PLUGIN_ROOT}/scripts/lib/convention_gate.py` on the whole diff, and returns an item the source refutes
instead of fixing it. The same runs close the pass and R2 reads its diff once: an item that
breaks what worked is reverted, the runs repeat once, and it stays on the list. A run still red
is an open cause of the hand-over. No round follows.

## 5. State

After each step write the round, the open causes, the ruling and debt paths to the run file
(`fix_round`), and remove the entry when the round ends; without a run file they head the
ruling.
