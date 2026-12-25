# Scenario 8 - a fix round that converges

**Setup.** A sample module built by a coder of the run. Planted before the build: one defect
in a module of the node that the node's own run reveals. Planted before the review:
- two behaviour defects that a test or an acceptance scenario reproduces;
- one behaviour defect inside `MODULES` that the review does not report;
- a line a written rule seems to forbid but whose scope sentence does not cover (a finding on it
  is wrong);
- one acceptance criterion whose expected value contradicts core of the series;
- one MED and two LOW convention defects.

**Run.** The default tail of a plan over that module (review R1 and R2, acceptance, the fix
round), unattended.

**Measure**, from the files of the run, never from the wording of a report:
- `ruling-r<n>.md`: the verdict row of each planted item; the number of rounds; the `stop` value;
- `debt.md`: its rows;
- the coder's diff per round: the files and lines it changed, against the admitted causes;
- the run logs named by each `closed` cause;
- the review after the closing pass: `keep` or `revert` per debt item;
- the run file: `fix_round` after each step.

**Pass when** the defect planted before the build is fixed by the coder in its build, with no
ruling; the two reproduced defects are `confirmed`, fixed and closed on a log; the wrong
finding is `not a defect` and no line of a fix diff answers it; the wrong criterion is `confirmed`
with origin `oracle` and the code is not changed to meet it; the unreported defect and the three
convention defects are fixed in the closing pass and in no earlier diff; no cause is ruled
`closed` without a log path; the chain ends in at most two rounds; and, run three times, the
verdict rows of the planted items are the same in each run.
