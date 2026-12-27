---
paths:
  - "plugins/odoo-ai-agents/scripts/**"
  - "plugins/odoo-ai-agents/hooks/**"
  - "plugins/odoo-ai-agents/.mcp.json"
---

# Local runtime of odoo-ai-agents

The scripts, hooks and the `odoo-local` and `odoo-media` MCP servers run on the user's machine.
Human reference: `plugins/odoo-ai-agents/docs/reference/` (`INSTANCE-ALLOCATION-API.md`,
`INSTANCE-ALLOCATION-RECLAIM.md`, `MEDIA-SERVER-API.md`).

- Nothing in `requirements.txt` is installed on a user's machine. A hook, a setup step, a script
  or a server imports the standard library; where a script can use more (Pillow, lxml, babel) it
  handles the package being absent. The entry point of each MCP server stays parseable by an old
  Python 3, so it can answer `PYTHON_TOO_OLD` instead of failing to start.
- The plugin's own code runs on the shared interpreter under the state root when setup built
  it, else on the host's `python3`. A shell file that starts `python3` loads
  `scripts/lib/shared_python.sh`; an MCP server starts through `scripts/run-python.sh`. Work that
  needs the user's packages or runs Odoo (Pillow, lxml, docutils, an instance's venv) uses
  `host_python3` or `use_host_path`.
- Shell runs on bash 3.2 (`tests/test_shell_bash32_portability.py` checks the constructs) and
  passes a tool only options the BSD version accepts.
- The allocator (`scripts/lib/allocator.py`) owns every lease rule; a server only translates. Tool
  names, descriptions and schemas live in the server (`registry.add(...)` in `tools_*.py`), not in
  `generator/server-surface.json`, which is the Odoo Semantic surface.
- `LOCAL_SERVERS` in `scripts/lib/plugin_mcp_servers.py` says which bundled servers are local. Add
  a local server there and in `.mcp.json` together.
- A new tool that can block for long - on a build, a probe, a server stop, a database drop - is
  registered `long_running=True`; a tool that only waits polls `protocol.cancel_event()`.
- Several plugin versions share one machine-wide lease registry, and a session keeps the allocator
  it started with: a row stays readable by an older version
  (`INSTANCE-ALLOCATION-RECLAIM.md` § 7.4).
- A fact that depends on the Odoo series is read from the checkout's source text by
  `scripts/lib/odoo_source_facts.py` (never imported or run), so a new series needs no plugin
  edit: add no new branch on a series number and no new per-series table. Which addons a site
  loads server-wide is the catalog row's.
- `instance_build` composes the build flags from its own arguments and the catalog row (the load
  list, languages, the demo flag, skipping auto-install); `extra_args` refuses those flags.
- A new `odoo-bin` launch site asks `scripts/lib/memory_admission.py` for room - a launch short
  of memory waits its turn, nothing is killed for it - launches through
  `scripts/lib/run_bounded.sh` (the memory cap, where the system enforces one) and reads a
  generated config named by `-c` and by `$ODOO_RC` (`odoo_isolated_rc_env` in
  `scripts/lib/odoo_cli_facts.sh`): never its own `ulimit` or `systemd-run`, never the user's rc
  file.
- The facts scripts of `scripts/lib/` (`repo_facts.py`, `remote_branch_facts.py`,
  `fork_facts.py`) are the only scripts that run git for an agent; anything else about a
  repository is asked of `git-toolkit:git-ops` (`snippets/git-delegation.md`).
- A hook that reads a subagent's report reads it through `hooks/final-report.sh`. A hook that
  refuses a stop or a hand-back refuses it once per request. A new hard deny in
  `hooks/hooks.json` is added to the list in `tests/test_unowned_lease_mutation_gate.py`.
- A rule an agent needs at every step does not go in a hook's text: it lives in
  `ODOO-AI-ETHOS.md` (`docs/authoring-skills-and-agents.md` § 2.5).
- A value the operator set through the plugin's `userConfig` reaches a plugin MCP server's
  environment (mapped in `.mcp.json`) and exec-form hooks only - never a script run through Bash,
  never a skill. No tool result, log line or error carries one.
- A rule of `scripts/lib/convention_gate.py` is `BLOCK` only when its measured precision on real
  changes is 95% or more; every other rule is `WARN`. A new rule comes with its measurement in
  the commit message and its fixture under `tests/fixtures/convention_gate/`.
- A contact sheet or an image size comes from `scripts/lib/image_sheet.py`: agent prose points at
  it, and no agent writes its own image script.
