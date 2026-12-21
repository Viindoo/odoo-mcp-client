# The interpreter of a series (which `python` runs anything over a series' code)

Each Odoo series has its own virtualenv. Every Python run that concerns the code of a series uses
that series' interpreter: `odoo-bin`, a test, a migration script, a plugin check or linter run
over that series' modules, and any script you write to parse or inspect them. Resolve it per
step, from the series of the worktree or target the step acts on: one session can work on several
series, and no single `PATH` is right for all of them.

The system `python3` runs only work that belongs to no series (setup, state, lease bookkeeping,
the probe below). A step whose series interpreter cannot be resolved stops and names the series
that lacks one; it does not fall back to the system interpreter, and a check that ran without the
series interpreter is reported as not run, never as passed.

A brief that hands series work to another agent carries the series (and the profile when several
share it), so the receiver resolves the same interpreter.

## Resolution order

Stop at the first step that yields a usable interpreter. `instance_build` reads the interpreter
from the lease, so a build or a test through the odoo-local tools needs no resolution.

1. **The `venv_python` of the lease you hold or of the `INSTANCE_HANDLE` you were given.** It was
   verified when the lease was acquired.
2. **The `python` field of the catalog row** for the series and profile (`catalog_read`, per
   `${CLAUDE_PLUGIN_ROOT}/snippets/instance-resolution.md`).
3. **`$ODOO_PYTHON`.**
4. **None: build one (below) or ask once**, naming the series.

A candidate from step 2 or 3 is usable once `<candidate> <odoo-bin path> --version` exits 0 and
prints a version.

## If no suitable venv exists yet

```
<plugin>/scripts/setup-steps/45-venv.sh create-venv --series <X.Y> --profile <name> --tool uv|pip
```

`--profile` selects the row when several profiles share the series. The venv is created under
`$ODOO_AI_HOME/venvs/<series>-<profile>` and recorded as the row's `python`. The supported Python
range of a series is read from its Odoo checkout: `45-venv.sh suggest <series> [--profile <name>]`
prints it.

## Shared interpreters stay

Never remove, replace or upgrade in place an interpreter or toolchain the session did not install
itself (a managed Python, a Node version, a system package): the venvs of other series and other
sessions point at it. A step that needs a clean environment builds an isolated one.
