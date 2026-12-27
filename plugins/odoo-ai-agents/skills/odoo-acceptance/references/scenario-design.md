# Scenario design (the oracle's author applies all that fit)

Given / When / Then with ONE observable `Then`, equivalence classes, boundary values and a
decision table where conditions combine, plus what Odoo adds:

- **Negative path.** Input that breaks data integrity (an impossible state, a broken reference,
  a duplicate, an access breach, a company mismatch) is refused the right way: correct error, no
  crash, no data leak. A policy or legal violation is NOT refused: the action succeeds and the
  audit flag or warning appears. Every rule gets a positive AND a negative scenario
  (`${CLAUDE_PLUGIN_ROOT}/snippets/user-first.md`).
- **Role / permission matrix.** Each role x each action the change guards: the permitted role
  succeeds, the unpermitted role is blocked with the correct error. Access the change does not
  guard is the platform's (invariant 1 of
  `${CLAUDE_PLUGIN_ROOT}/snippets/acceptance-oracle-contract.md`), not a row of the matrix.
- **CRUD matrix.** Per entity Create / Read / Update / Delete, Duplicate and Archive, and each
  operation's constraints (required, unique, ondelete, cascade).
- **State-transition.** Every legal transition passes; the transitions core forbids or integrity
  requires are blocked, each with its way out (back to draft, cancel this record); a transition
  core allows is never narrowed; buttons appear only in the correct state.

A database is never empty (demo data, earlier scenarios): an `expected` list or
count is stated over the records the scenario's fixture creates, plus the property every other
listed record must have.

Each scenario must be capable of FAILING for the right reason, and one that fails because the
screen or record it names does not exist never ran at all
(`${CLAUDE_PLUGIN_ROOT}/snippets/test-sensitivity-contract.md` § Broken measurement is not a red).
Drive the real workflow when realizing a scenario as an executable test:
`${CLAUDE_PLUGIN_ROOT}/snippets/test-behavior-contract.md`.

**An expected result is never a piece of DISPLAY TEXT** - the wording of a label, button, help
sentence, error message or translated term - nor a transient internal row (a record the flow
creates and then removes, a queue entry, a log line). It is the state, the record produced, the
exception TYPE or the permission refused that the scenario's role observes. Naming a label to
say WHERE to click is addressing and stays fine
(`${CLAUDE_PLUGIN_ROOT}/snippets/test-behavior-contract.md` § Never assert TRANSLATED or DISPLAY
text).
