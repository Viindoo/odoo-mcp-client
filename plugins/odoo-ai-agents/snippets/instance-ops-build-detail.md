# instance-ops build detail

Detail of the `odoo-instance-ops` agent's steps C and D and of its warning rule. Each section adds
to the agent section it names; the agent file binds first.

## Step C detail

Run `45-venv.sh create-venv` as `${CLAUDE_PLUGIN_ROOT}/snippets/venv-resolution.md` § If no
suitable venv exists yet gives it, with `--series` and, when the brief names one, `--profile`;
read the series' row with `catalog_read` (with `PROFILE` when the brief names one) before
acquiring. `CREATEDB_UNDETERMINABLE` from `lease_acquire` (a row with neither `python` nor
`db_run_mode`), a `lease_acquire` result with `venv_missing: true`, or `VENV_MISSING` from
`instance_build` / `instance_serve`: release any such lease, build the venv, acquire again.

## Step D detail

With a `WORKTREE_PATH` other than `none` (also the lease's `cwd`), compute the addons list per
`${CLAUDE_PLUGIN_ROOT}/skills/odoo-instance/references/worktree-addons-path.md` (its `BLOCKED` is
yours to return) and pass it as `addons_path`; `lease_acquire` refuses a worktree `cwd` without
one.

Ports: a plain install, update or language load that stops after init needs 0. A second port only
under prefork, never because a browser drives the instance
(`${CLAUDE_PLUGIN_ROOT}/snippets/instance-handle-contract.md` § Prefork (`--workers>0`) needs a
second port).

## Warning handling

A module Odoo says must be loaded server-wide means the catalog row (or the brief's `SERVER_WIDE`)
lacks it and the instance is not the deployment's. The `NEEDS_CONTEXT` `blocked_reason` carries
the warning's remedy, both routes: a rebuild with `server_wide.include` for this task, or the
catalog row fixed through `/odoo-ai-agents:odoo-setup refresh` or by the operator for every build
(only a lease acquired after that loads the module). A demo-data failure warning on a build that
asked for `demo` `on` means demo records are missing: `status: error`, never `created`.

Which languages the database has loaded is what the result's `languages_loaded` and
`languages_failed` say. A log line about a module's translations (Odoo logs that a module has no
translation for a language whenever its catalog holds only code terms) is neither a warning to act
on nor a concern to report.
