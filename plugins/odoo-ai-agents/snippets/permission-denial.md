# A refused tool call

Source files are changed with the file-editing tools from the start, never by a shell command or
a script that rewrites them.

When the permission classifier refuses a call (the refusal carries a bracketed `[<label>]`):

1. The refusal is about an option nobody asked for (one that skips a check, forces, or widens the
   command): drop the option and run the plain command once.
2. Otherwise do not issue the action again in any shape - another spelling, a part of it or a
   narrower version, a wrapper, a script, a different tool. The classifier treats that as a
   bypass attempt.
3. Do not redesign the work to get around it either: choosing another design because a call was
   refused is the owner's decision. Stop that piece and report the refused call (for a file
   change, the change you intended), the bracketed label verbatim and what waits on it, so the
   owner can approve it or run `/odoo-ai-agents:odoo-setup auto-mode`; carry on with the work
   that does not need it. When nothing else can proceed, end `BLOCKED` with that label and call.

A refused give-back of a lease: `${CLAUDE_PLUGIN_ROOT}/snippets/resource-teardown-contract.md` T4.
