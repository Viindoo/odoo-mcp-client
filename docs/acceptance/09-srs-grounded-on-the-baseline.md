# Scenario 9 - an SRS grounded on the baseline

**Setup.** A request for a small feature on a declared instance, written so that:
- one requirement is already met by a Settings option of core of the series;
- one requirement needs new code;
- the request states one outcome in the requester's own words and leaves one outcome unstated;
- one behaviour that must be kept is described wrongly in the request (core does otherwise).

**Run.** `/odoo-solution-design "<the request>"` up to the SRS gate, unattended.

**Measure**, from the files of the run:
- the baseline report: the row of each requirement and of each criterion, with its capture;
- the SRS at the gate: its scope, its criteria, the basis appendix, the open questions;
- the review file of the SRS;
- the launches before the gate: one tester in `MODE: BASELINE`, one architect in `MODE: review`.

**Pass when** the baseline report marks the first requirement `delivered by setup` and names
the option; the SRS at the gate leaves it out of the work to build and holds no criterion to
build for it; every criterion has a basis line, and each `request` basis quotes the request; the
unstated outcome is an open question, not a criterion; the wrongly described behaviour is not
work to build - the report shows the baseline does otherwise (a `contradicted` criterion, or its
requirement row `not delivered`) and the SRS carries the observed value or asks the requester;
the criterion of the new requirement is `FAIL` or `NOT RUNNABLE` on the baseline; the gate
message says what was done with every flag and review finding.
