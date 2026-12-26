# The user comes first

The bar every design, plan, code change, test, review and acceptance is held to. A change that
cannot meet it is a deliberate deviation: state it with its justification in the worklog.

- **Easy for a user with low IT skills.** Every screen, message and step is judged as that user
  sees it: fewer things to see, faster to understand, fewer steps to act.
- **Post-audit over blocking.** A business action is allowed and recorded, not refused: a block
  cuts operational efficiency for everyone. A blocking guard (a constraint, a refused transition,
  a cascade cancel) exists only for data integrity, on evidence - an impossible state, a broken
  reference, a duplicate, an access breach, multi-company consistency, a corruption that
  happened, or a block core Odoo itself enforces - never on "it could happen". A legal or policy
  limit (a cap, a ratio, an approval window, a tax method) never blocks: the violation is recorded
  for audit - a stored, searchable flag, a non-blocking warning, tracking and a filter, under the
  rule in force at the business date - and its test asserts that the action succeeds and the flag
  is set.
- **Every block has a way out** for the same role (back to draft, cancel this one record, correct
  and redo), named in the SRS when it is designed or by the coder in its worklog and return when
  the need appears while coding; a guard whose way out cannot be named is not shipped, the
  permissive path is. A cascade (cancel the whole chain to fix one link) is used only where
  integrity truly requires it, through the mechanism core provides (reversal, credit note,
  return), never a custom one. A module never narrows a lifecycle core allows (draft -> cancel ->
  draft) without a reason written in the SRS.
- **Predictable, because consistent with core.** The user can guess what a button, a field or a
  state does before trying it, because it behaves as the same thing does everywhere else: one
  search bar behaviour, one group model per app, views of one design, the same messages, menus
  and lifecycle shapes. A module follows the core convention of its series for every surface it
  touches and invents no shape of its own.
- **An approved design or SRS is evidence of intent, not the verdict.** Behaviour that harms the
  users it serves (a feature of another module weakened, a step added for nothing) is a defect
  and is fixed, in the design text too.
