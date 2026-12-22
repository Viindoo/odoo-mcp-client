# odoo-bin resource limits

`instance_build`, `instance_serve` and `instance_i18n_export` apply this policy for you. A call
that may run away passes `memory_cap_mb` to lower its own cap; a build that needs more passes a
higher one. `extra_args` refuses `--limit-memory-hard`.

## One cap, one wait

Resolved only in `scripts/lib/resource_limits.sh`; never re-derive it.

- **The cap of one launch** (a build, a test run, an export, a served instance, a `capped`
  command): a quarter of the machine's memory, at least 8 GiB and never more than half.
  `ODOO_AI_LIMIT_MEMORY_HARD` (bytes; `""` or `0` = no cap) overrides it, `memory_cap_mb`
  outranks both for its one call. It stops one process that runs away; nothing else is killed.
- **The wait.** A build, test, export or server launch on a host short of free memory waits its
  turn, then starts: it is never refused or killed for it (`ODOO_AI_MEMORY_RESERVE`,
  `ODOO_AI_MEMORY_WAIT_MAX_S`). `job_wait` and `instance_serve` report `memory_waited_s`; a job
  with no progress while it waits is not hung.

## What caps a launch

Every `odoo-bin` the plugin starts goes through `scripts/lib/run_bounded.sh`, which applies the
cap in the strongest way the host offers:

- **A memory-capped scope of its own**, where a systemd user manager enforces one, outside the
  session's own unit, no swap. A tree that exceeds its cap is killed alone.
- **Otherwise an address-space limit** on the process (`ulimit -Sv`), per process and virtual.
  macOS does not enforce it: a launch there has no cap from the launcher.

A launched command is also what the kernel takes first, before the session, when the whole host
runs out. Odoo's own option carries the same value: see the next section. An export run applies
no limit of Odoo's own; only the launcher's acts.

## The v12.0 enforcement boundary

The option's spelling is the same on every series; what reads it differs:

- **v8-v11**: Odoo applies no memory cap on this path, so the launcher's cap is the only one.
- **v12 and later**: Odoo sets its own limit from `limit_memory_hard` and clamps the process down
  to it even under a higher shell limit, so the option must carry the resolved value.

Applying both, from the same value, is correct on every series.

## Uncapped

With the per-launch cap resolved to `0` or empty the launcher adds no limit and
`--limit-memory-hard=0` is still passed: Odoo skips its own limit for `0`. The wait still applies.

## A heavy command of your own

A command you start yourself that can grow without bound (a batch over many images, a
documentation build, a data crunch) runs under the same cap, without the wait:

```bash
bash ${CLAUDE_PLUGIN_ROOT}/scripts/lib/run_bounded.sh capped <command> [args...]
```

Never wrap a command in a scope by hand: the launcher also protects the arguments from being
rewritten on the way. A command killed for memory ends with status 137 (or, under the fallback,
with its own out-of-memory error): make the work smaller before running it again, never the same
command unchanged.

## Copy-safe inline form (for a command line a human will paste on another host)

A printed command that cannot use the plugin's scripts carries this line right before `odoo-bin`,
with `--limit-memory-hard=${ODOO_AI_LIMIT_MEMORY_HARD:-4294967296}` on the `odoo-bin` line:

```bash
[ -z "${ODOO_AI_LIMIT_MEMORY_HARD-4294967296}" ] || [ "${ODOO_AI_LIMIT_MEMORY_HARD-4294967296}" = "0" ] || ulimit -Sv "$(( ${ODOO_AI_LIMIT_MEMORY_HARD-4294967296} / 1024 ))" 2>/dev/null || true
```

Unset applies the default, `""` or `"0"` skips the limit, a positive value applies it. Do not
shorten it to a `:+` expansion: that form skips the default and runs `ulimit -Sv 0` on the `0`
escape value.

## Build path vs long-running listener

On a `--stop-after-init` build (init, update, test) only the memory hard cap can fire: the soft
memory limit and the real-time limit are evaluated in the serving loop a build never reaches, and
the CPU-time limit only in prefork workers. Do not pass those on a build. The generated
configuration of a served instance carries `limit_memory_hard`, `limit_memory_soft` and
`limit_time_real`, which all apply there; `limit_time_cpu` is added only together with prefork
workers.
