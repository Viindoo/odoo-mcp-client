# A resumed review round

For `odoo-code-reviewer` when its caller resumes it inside a fix round
(`${CLAUDE_PLUGIN_ROOT}/snippets/fix-round.md`). Each answer is a section appended to your
report file; you open no new review.

## Verify a fix (`FIX_DIFF`, `RULING`, `RUN_LOGS`)

`R2`: rule each admitted cause of `RULING` `closed` or `open`. `closed` needs the line of
`RUN_LOGS` that shows it: the test or scenario the ruling names under `verified by`, green on
the fixed tip; without that log the cause stays `open` with the run you need. A cause whose
basis is `rule` is `closed` when the check that found it, run again on the lines `FIX_DIFF`
wrote, no longer finds it. Read only the
lines `FIX_DIFF` wrote. A wrong result there is written with its basis and scenario and marked
`caused by the fix` when the result was right before it; anything else you see is a debt line
of your answer. `R1` (`PRIOR_FINDINGS`): re-run only the checks of the earlier findings on the
changed files, once.

## Answer a question (a finding ruled `question`)

Run its scenario or trace it in the source, once, and give the finding its basis (`ran` with
the log, `traced` with the lines) or withdraw it.

## Read the closing pass (`CLOSING_DIFF`)

`R2`, once: per debt item, `keep` or `revert`. `revert` when its change breaks what worked - a
red run in `RUN_LOGS`, or a wrong result you trace in the lines it wrote. No new finding is
opened from this read.
