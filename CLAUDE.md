# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

`odoo-mcp-client` is the **MIT-licensed client layer** for the Odoo Semantic MCP server
(`odoo-semantic.viindoo.com`, AGPL, separate repo). It is a **monorepo of three Claude Code
plugins** under `plugins/`:

- **`odoo-ai-agents`** - the workforce toolkit: skills + specialist agents + workflow commands,
  the SSOT generator, declarative workflows, hooks, setup steps, and IDE snippets. Declares
  `odoo-semantic-mcp` as a dependency.
- **`odoo-semantic-mcp`** - the thin MCP connection plugin: registers the `odoo-semantic` server
  and ships `/odoo-semantic-mcp:connect`.
- **`git-toolkit`** - a domain-agnostic, Apache-2.0 git + GitHub toolkit for AI agents: one
  front-door skill (`git-ops`) + 4 agents that run git/github work safely in a delegated context.
  Declares `github` as a dependency; not under the SSOT generator.

Most of the repo is a **routing + orchestration layer made of Markdown** (skills/agents/commands
are prose with YAML frontmatter), and all Odoo source knowledge lives on the OSM server. The
exception is a small **local runtime** that `odoo-ai-agents` ships and runs at user time: the
instance allocator (`plugins/odoo-ai-agents/scripts/lib/allocator.py` + siblings, which leases
databases/ports and anchors each lease to the owning session) and the `odoo-local` stdio MCP server
that wraps it (`scripts/mcp/odoo_local_server.py`). The Python under `generator/` and `tests/`
exists to *validate and generate* the Markdown, not to run at user time.

## Commands

`make` targets auto-bootstrap `.venv` (Python >= 3.12 required) on first use.

```bash
make setup              # create .venv + install requirements.txt (one-time)
make test               # full pytest suite (tests/): the tests in parallel (one worker per file; TEST_WORKERS=<n|auto>), then the timing-sensitive set alone
make validate           # claude plugin validate (if CLI present) + schema/format pytest + workflow + orchestration check, both STRICT/enforced
make gen                # regenerate SSOT-derived artifacts (see "SSOT generator" below)
make gen-check          # run gen, then fail if it produced any diff (CI idempotency gate)
make deps-check         # assert every skill->tool reference points at a live tool
make install-check      # install this checkout's plugins into a throwaway Claude Code configuration and require each to load (needs the `claude` CLI and network; CATALOG=<file> reads a catalog file, INSTALL_CHECK_SOURCE=published checks the marketplace)
make sync-budgets       # after trimming instruction files: lower the recorded size budgets to the real sizes (never raises one)
make workflows-check    # validate workflows/*.workflow.yaml against the schema (warn-first standalone; WORKFLOWS_STRICT=1 to enforce locally - `make validate` always runs it strict)
make orchestration-check # capability/contract lint (warn-first standalone; ORCH_STRICT=1 to enforce locally - `make validate` always runs it strict)
```

Run a single test (use the venv directly):

```bash
.venv/bin/python -m pytest tests/test_skill_format.py -q
.venv/bin/python -m pytest tests/test_naming_consistency.py::<test_name> -q
```

Load a plugin from this checkout without the marketplace:

```bash
claude --plugin-dir ./plugins/odoo-ai-agents      # skills + agents + commands + MCP
claude --plugin-dir ./plugins/odoo-semantic-mcp   # MCP connection + connect command
```

A test that asserts something finishes inside a time bound, or that drives a real browser, is
listed in `SERIAL_TESTS` in `tests/conftest.py` (one pattern per line): it is marked `serial` and
runs alone after the parallel pass. Distribution is by file, so a module-scoped fixture is built
once per file and a fixed port belongs to one file only. `requirements.txt` is read by `make setup`
and by CI only; nothing in it is installed on a plugin user's machine.

CI runs the suite on Linux (`.github/workflows/validate.yml`) and on macOS
(`.github/workflows/tests-macos.yml`, Apple Silicon), each as three jobs (the serial pass, and the
parallel pass as two shards split by test file:
`make test-run TEST_PART=<serial|parallel> TEST_SHARD=<i>/<n>`) - concurrent on Linux, at most two
at a time on macOS, where the Apple Silicon browser-deps checks ride on the shard jobs. `validate`
also runs `check_deps.py`, the
gen-idempotency check, and the orchestration + workflow-schema lints (both STRICT/enforced) on
every PR. Match these locally with `make validate` before pushing. Every PR also installs the
plugins of its own commit in Claude Code and fails when one does not load
(`scripts/install_check.py`; the install settings are the live catalog's of `Viindoo/claude-plugins`,
never a copy kept here), and prints what the marketplace pin would decide for it. A CI script that
fetches from the network asks again through `try_again` of `scripts/marketplace_catalog.py` when
the failure can pass (a 5xx or 429 answer, no answer, a cut connection), and reports a refusal that
stands at once. A newer push to a pull request
cancels the run of the push before it; a job of either workflow that GitHub stopped is started
again by `.github/workflows/rerun-unassigned.yml` (the rule: `scripts/ci_rerun_decision.py`) - one
no hosted runner picked up four times at most, one stopped at its time limit once, on the run's
first attempt. A push to master whose `validate` run ends not green and is not started again ends
that workflow's run red, naming the commit that was not published.
A release waits for `validate` alone, and no job of `validate` asks for a macOS arm64 runner:
GitHub does not always provide one. A check that needs Apple Silicon goes in `tests-macos.yml`,
never in `validate`; a red `tests-macos` run holds no release, so read it before merging.
`pin-sha.yml` publishes a master commit to the marketplace only after its `validate` run ended
green, when plugin content changed since the commit pinned now, and never moves the pin backwards
(`scripts/ci_pin_decision.py`); it then installs the published plugins and fails, with the
notification, when one does not load.

## Architecture you must understand before editing

### SSOT generator - never hand-edit generated regions

`generator/server-surface.json` (+ `skill_tool_deps.json`, and the `.mcp.json` files) are the
**single source of truth** for the MCP tool surface. `generator/gen_surface.py` and
`gen_mcp_manifests.py` emit:

- the `## MCP tools` section of each `skills/*/SKILL.md`,
- the IDE snippets (`snippets/cursor-rules.md`, `openai-gpt-instructions.md`, `gemini-gem-instructions.md`),
- the Codex/Gemini MCP manifests, the orchestration map, and digest.

Generated content lives **between `<!-- BEGIN GENERATED TOOLS -->` / `<!-- END GENERATED TOOLS -->`
markers**. Editing inside the markers is wasted work - `make gen-check` (and CI) will revert it.
To change tool descriptions, edit the JSON SSOT and run `make gen`, then commit the regenerated
output. The generator is idempotent: a clean tree must produce zero diff.

### The `odoo-local` and `odoo-media` MCP servers (local runtime)

`plugins/odoo-ai-agents/.mcp.json` registers `odoo-local`, a stdio MCP server
(`scripts/mcp/odoo_local_server.py` + `scripts/mcp/odoo_local/`) exposing the lease, instance,
translation-export and catalog tools agents call as `mcp__plugin_odoo-ai-agents_odoo-local__<tool>`,
and `odoo-media` (`scripts/mcp/odoo_media_server.py` + `scripts/mcp/odoo_media/`, the same
protocol frame) exposing narration speech and YouTube publishing. `odoo-media` exists because its
tools need values the operator configured through the plugin's `userConfig` options (Claude Code's
masked dialog; `plugin.json` declares them, `.mcp.json` maps `${user_config.*}` into the server's
env): a value reaches a plugin MCP server's env and exec-form hooks only, never a script run through
Bash or a skill, and no tool result carries one (`tests/test_odoo_media_mcp.py`,
`docs/reference/MEDIA-SERVER-API.md`). Rules:

- **Claude Code only.** Its command resolves `${CLAUDE_PLUGIN_ROOT}`, so `gen_mcp_manifests.py`
  excludes it from the Codex/Gemini manifests; those runtimes use the allocator CLI.
- **stdlib only**, and the entry point stays parseable by old Python 3 (it reports
  `PYTHON_TOO_OLD` instead of failing to start).
- **Tool names, descriptions and schemas live in the server** (`tools_*.py` `registry.add(...)`) -
  they are the SSOT and are NOT generated from `generator/server-surface.json` (that file is the
  OSM surface only). The allocator owns every rule; the server only translates.
- **`LOCAL_SERVERS` in `scripts/lib/plugin_mcp_servers.py` is the SSOT** for which bundled servers
  are local; the browser permission prefixes, the manifest generator and
  `hooks/auto-approve-local.sh` all read it. Add a local server there and in `.mcp.json` together.
- **Threading.** A tool registered `long_running=True` (it can block on a build, a probe, a server
  stop or a database drop) runs on a thread of its own, so it never queues behind another call;
  every other tool runs on a small bounded pool. Register any tool that can block as long-running,
  and make a tool that only waits poll `protocol.cancel_event()` so a cancelled call stops early.
- **Several plugin versions share one machine-global lease registry** (each session keeps the
  allocator it started with): rows must stay safe for older readers (`INSTANCE-ALLOCATION-RECLAIM.md`
  §7.4, `tests/test_allocator_cross_version.py`), and users restart sessions after updating.
- **Odoo facts come from the checkout, deployment facts from the catalog.** Every series-dependent
  fact (option spellings, the demo default, the core `--load` default, the supported Python range,
  the translation-export command line) is read from the Odoo checkout's source TEXT by
  `scripts/lib/odoo_source_facts.py` (never imported, never executed) - never keyed on a series
  number or kept in a hand-written table, so a new Odoo series needs no plugin edit. A fact the
  checkout does not state is refused (`ODOO_SOURCE_FACT_UNKNOWN`), never guessed. Which addons a
  site loads server-wide is a deployment fact: the catalog row's `server_wide_modules`, proposed and
  operator-confirmed by `/odoo-ai-agents:odoo-setup` (step `46-server-wide`, or `refresh`).
- **The tools apply the build facts; agents never compose them.** `instance_build`,
  `instance_serve` and `instance_i18n_export` pass `--load` (core default + the row's list; an agent
  adjusts it per call only through `server_wide` {exclude, include}, never through `extra_args`, and
  the lease and catalog stay unchanged); `instance_build` / `instance_serve` also pass
  `--load-language` (`en_US` + `languages`) and the series' demo flag (from `demo`, on `init` only);
  `instance_build` passes the skip-auto-install option where the checkout declares it
  (`skip_auto_install`, reported `applied` or `unavailable`). `extra_args` refuses those flags and
  any long flag the lease's checkout does not declare. `instance_i18n_export` runs Odoo's own exporter (`.pot`
  first, then one `.po` per language, from one database). One build or export runs on a database at a time (`DATABASE_BUSY`).
- **A served instance is the installed build.** `instance_serve` passes no developer option and
  drops the environment's `ODOO_DEV`, so the server neither restarts on a saved file nor reads
  views from files; `developer_server: true` (the caller's own lease) asks for the developer
  option the checkout declares, and the result states `developer_server`. Evidence - a capture,
  an acceptance, a review, a recording - is never taken on a developer server.
- **Repo facts come from a tool, never from agent-run git.** `repo_facts` (script:
  `scripts/lib/repo_facts.py`, the one place that answers an agent's question about a repository;
  `frontend_static_checks.py` and `convention_gate.py` read a diff for their own check) returns the root, the main
  checkout behind a linked worktree, branch/ref, short HEAD SHA, origin URL (credentials removed),
  dirty paths and an in-progress merge/rebase. Plugin prose never spells a git command or flag - it
  calls this tool or asks `git-toolkit:git-ops` for a result.
- **Tool-launched Odoo never reads `~/.odoorc`.** Every `odoo-bin` the scripts launch reads a
  generated config file, named by `-c` and by `$ODOO_RC` (`scripts/lib/odoo_cli_facts.sh`
  `odoo_isolated_rc_env` - where Odoo loads its default rc file at import time, `-c` alone does not
  keep it out).
- **Hooks gate what a subagent does with a lease and with its report.** `hooks/hooks.json`
  registers exactly FIVE PreToolUse hard denies - spawner source writes, an unowned lease mutation, a
  `SubagentHandback` while a lease the subagent obtained is still live and not forwarded
  (`block-handback-with-live-lease.sh`: a handback delivers the report before SubagentStop, so the
  SubagentStop teardown gate alone came too late; both share `hooks/teardown-check.sh`), a
  browser capture whose destination is relative or outside the capture area - `<state root>/projects`
  plus the override dirs, never the rest of the state root (`block-capture-outside-state-root.sh`,
  decided by `scripts/lib/capture_paths.py`), and a `DONE` hand-back of a source-writing agent
  (`odoo-coder`, `odoo-frontend-coder`, `odoo-test-writer`) whose change breaks a blocking
  convention (`enforce-convention-gate.sh`, refused once per request, also on SubagentStop). A test
  pins the set of registered deny scripts - a new deny updates it. Every hook that reads
  a subagent's report reads it through `hooks/final-report.sh`: the `SubagentHandback` message
  delivered since the launcher's latest request, else the final message. A subagent resumed with a
  new request owes its answer - a new hand-back, or a message to the peer that asked;
  `enforce-resumed-handback.sh` (SubagentStop) stops, once per request, the turn that request
  started when it ends without one, and never a later wake. `enforce-job-wait.sh` (Stop and SubagentStop) stops, once,
  a turn that ends while a build or export job that agent started is still running: a finished
  job notifies no one.
- **Every `odoo-bin` the scripts launch is memory-capped.** `scripts/lib/run_bounded.sh`
  (`run_memory_capped`, `exec_memory_capped`, CLI `capped`) runs it in a transient systemd scope
  with a memory limit where a user manager enforces one, else under an address-space limit. 
  `scripts/lib/resource_limits.sh` resolves the cap of one launch and a call sets its own with
  `memory_cap_mb`. Nothing is killed to make room for parallel work: a build, test, export or
  server launch on a host short of memory waits its turn (`scripts/lib/memory_admission.py`). A new launch site uses that helper,
  never its own `ulimit` or `systemd-run` line (`snippets/odoo-bin-resource-limits.md`).
- **A run's built lease outlives its session.** When the owner of a lease is gone, gc parks the
  lease (database and ports kept, for its park budget) if it records a run id and a build, and
  reclaims it otherwise; the rule is `_outlives_its_owner` in `scripts/lib/allocator.py`
  (`docs/reference/INSTANCE-ALLOCATION-RECLAIM.md` §7.2).
- **A lease may carry a temporary public address.** `instance_expose` / `instance_unexpose`
  (`scripts/mcp/odoo_local/tools_expose.py`, `scripts/lib/tunnel.py`) open and close a Cloudflare
  Quick Tunnel to the lease's HTTP port and point the database's `web.base.url` at it. The record
  is a file of its own under the state root, never a field of the registry row. The address
  belongs to the lease, so it is the same across park, update and serve: a supervisor reads the
  registry (no lock, no write) and ends the tunnel once no row of that lease reserves the port it
  fronts, so a lease released or reclaimed by an older plugin version leaves nothing behind. Every server the spin-up launches runs with Odoo's database manager off (the
  option's spelling is read from the checkout). Nothing gates an exposure: an agent opens one
  when the human is remote or it is asked for (`snippets/public-address.md`).
- **Conventions a pattern can decide are checked by a script.** `scripts/lib/convention_gate.py`
  reads the lines a change adds and holds its rules in one table: a rule is `BLOCK` only when its
  hits on real changes were read and at least 95 in 100 of 20 or more were true, every other rule
  is `WARN`, and what no pattern decides is listed in `scripts/rules/convention-judgement.txt`,
  which the script prints on every run. A rule's wording lives in its contract
  (`snippets/code-comment-contract.md`, `snippets/test-behavior-contract.md`,
  `snippets/test-sensitivity-contract.md`); a new rule comes with its measurement in the commit
  message and its fixture under `tests/fixtures/convention_gate/`.
- **One image command.** `scripts/lib/image_sheet.py` builds a contact sheet and reads image
  sizes; agent prose points at it and no agent writes its own image script.
- **Model tier and effort are launch parameters.** `skills/_shared/concurrency-guard.md` holds the
  two tables; an agent may declare a default `effort:` in its frontmatter (lint `[agent-effort]`),
  and a brief template never carries either as a brief line.
- **The user's language.** `scripts/lib/response_language.py` reads the response language
  configured in Claude Code and `hooks/check-setup-deps.sh` states it in the session-start
  context; `snippets/language-mirroring.md` says what follows it.
- **Compaction.** The summarizer reads `ODOO-AI-ETHOS.md` § Compact Instructions (CLAUDE.md
  content reaches it); `hooks/steer-compaction.sh` (PreCompact) prints that same section and
  records, in a state file, the subagent-launching skills the main agent invoked and the run in
  progress with its autonomy. `hooks/recover-after-compaction.sh` (SessionStart, source `compact`)
  names them back, so the skill running the work is invoked again when the harness did not
  re-attach it (it re-attaches the most recent skills first). `hooks/remind-brief-rules.sh`
  (PreToolUse on `Agent`, advisory) adds `snippets/dispatch-brief.md` § What a brief carries and
  the Family deltas row of the agent being launched, each once per context window. A rule every
  step needs does not go in these hooks: it lives in `ODOO-AI-ETHOS.md`, which survives a
  compaction (`docs/authoring-skills-and-agents.md` § 2.5).
- Agent-facing prose names the tool and states the rule; it never restates a tool's schema, flags
  or error codes. Human reference (tool -> allocator verb index, CLI, error codes, liveness model):
  `plugins/odoo-ai-agents/docs/reference/INSTANCE-ALLOCATION-API.md` and
  `INSTANCE-ALLOCATION-RECLAIM.md`.

### Three layers, distinguished by name morphology

Names encode role so a router can tell the layers apart even when a name appears bare:

- **Skill** = capability noun (`-review`, `-analysis`, `-coding`, `-handling`). Front doors that
  fire on user intent (see the `description` frontmatter). Live in `skills/<name>/SKILL.md`.
- **Agent** = an actor noun, typically with an `-er/-or/-ist` suffix (or an actor noun without
  one, e.g. `odoo-instance-ops`, `odoo-solution-architect`). The executor a skill dispatches.
  Listed in `plugin.json` `agents`.
- **Command** = imperative verb-object (`odoo-run-brl`, `odoo-plan-upgrade`). Frontmatter `name`
  **must equal the filename**. Listed in `plugin.json` `commands`.

A skill and the agent it dispatches must have **different** names (capability vs actor). All
Odoo-specific names carry the `odoo-` prefix; `workflow-chaining` is the only
unprefixed (domain-agnostic) names. Enforced by `tests/test_naming_consistency.py`.

**Before creating or modifying any skill or agent, read `docs/authoring-skills-and-agents.md`** -
the in-repo authoring guide (frontmatter, required body sections, naming morphology, the generated
tools block, model-tier selection, and the pre-commit gates), grounded in Anthropic's official
docs and this repo's stricter, test-enforced conventions.

### Skill descriptions drive routing - and share one listing budget

A skill's or command's `description` frontmatter is what makes it trigger, and every
model-invocable one is shown to the model on every turn in ONE skill listing that Claude Code caps
at a share of the context window, shared with Claude Code's bundled skills, every other installed
plugin and the user's own skills. Over the cap the harness keeps the names but drops descriptions,
so the binding limit is the AGGREGATE, not any one entry. At the default budget on a 200k-token
window, Claude Code's bundled skills plus this repo's skill names already fill the listing, so most
plugin skills reach the model by name only; `/odoo-ai-agents:odoo-setup` (step
`35-skill-listing-budget`) measures the session and offers to raise `skillListingBudgetFraction`.
On large-context models the default budget holds everything.
Rules (full guidance: `docs/authoring-skills-and-agents.md`):

- **English only, ASCII.** No trigger lists in other languages; the model maps a user's language
  to an English description.
- **Meaning first, length follows.** State what the skill does, its core trigger intent, and a
  route-out only where a neighbour is genuinely confusable. No paraphrase lists, examples, process
  detail or marketing wording - those belong in the body.
- **Each plugin in this repo has a fixed share of the listing**, enforced by the test suite and
  sized for a raised budget with room left for the user's own skills. A new skill pays for itself
  by tightening others, never by raising a share. A command that is purely a user shortcut for a still-visible skill may set
  `disable-model-invocation: true` (it leaves the listing), unless an orchestrator skill or workflow
  names it.

Enforced by `test_skill_description_budget.py` (aggregate budget, English-only, the 1024-char field
maximum, hidden entries never routed to) and `test_skill_format.py`. Every skill/workflow the
`odoo-intake` router references must exist (`test_odoo_intake_quote_sync.py`).

### Workflows are declarative YAML

`workflows/*.workflow.yaml` are SSOT definitions executed at runtime by the `workflow-chaining`
skill (a runner, not codegen). Schema is in `workflows/_schema.md`; validate with
`make workflows-check`. They chain skills/agents into phases (Pipeline, Producer-Reviewer, etc.).

### OSM-first precedence (agent-facing prose contract)

Agent/skill prose must assert: **Odoo Semantic MCP is the PRIMARY source** for Odoo
source/structure (indexed, cross-version, inheritance-resolved, checkout-free); reading the Odoo
codebase with Read/Grep is the **FALLBACK**, only when OSM is incomplete or unavailable. Never
invert this. OSM is STATIC (no live records) - live-data requests need a separate live Odoo MCP.
Keep this in sync with the server's `INSTRUCTIONS` SSOT. Guard: `tests/test_disambiguation.py`.

### `odoo-semantic` naming policy

`odoo-semantic` appears in many forms with strict meanings - see the table in `CONTRIBUTING.md`
("Naming policy"). Briefly: `odoo-semantic-mcp` = the MCP plugin; `odoo-ai-agents` = the skills
plugin; `Odoo Semantic`/`OSM` = the brand; `` `odoo-semantic` `` in backticks = the runtime server
id (config only); `mcp__plugin_odoo-semantic-mcp_odoo-semantic__*` = the tool-call prefix Claude
Code gives the plugin's server (`mcp__odoo-semantic__*` only for a server registered by hand under
that id). A bare `odoo-semantic` token
outside those contexts is a bug.

### Versioning - VERSION is SSOT, kept in lockstep

`VERSION` is the single source of truth and must equal `plugins/odoo-ai-agents/.claude-plugin/plugin.json`
`version` (`test_version_consistency.py` fails CI otherwise). The `odoo-semantic-mcp` plugin versions
independently. Prefer `make bump` (auto-classifies patch/minor/major from commits since VERSION last
changed and cuts the CHANGELOG); `make bump-dry` previews. If a human names a specific
version/level, run `scripts/bump-version.sh <that>` instead. Level policy: fix/refactor/docs ->
**patch** (the default, do not skip); new feature/skill/agent/command or `feat:` -> **minor**;
breaking change -> **major**. Every plugin a PR changes gets exactly one bump, in the PR's last
(release) commit; a one-line change to `git-toolkit` or `odoo-semantic-mcp` bumps that plugin's own
`plugin.json` the same way. Gather the per-plugin diff before opening the PR and bump only the
plugins with changes.

## This repo is public - confidentiality

No environment-specific, machine-specific, or Viindoo-internal data in committed files: no vault
paths, personal emails, absolute `~/.` paths, instance hosts/dbs/keys. Install the pre-commit guard
once: `git config --local core.hooksPath .githooks/`. It scans staged blobs against generic
structural patterns plus untracked `.githooks/patterns.local`. A confidentiality-scan CI job also
runs.

Separately - a DIFFERENT guard, often confused with the one above: **no hardcoded Odoo version
ranges/counts in agent-facing prose.** The pre-commit hook does NOT check this; it is enforced by
`generator/check_orchestration.py` rules 17 (`[gen-prose]`) and 18 (`[version-claim]`), which gate
`make validate` and CI. Only the boundary-SSOT files listed in that script may spell a version;
everywhere else points at them.

## Contributions

Branch from `master`, keep PRs to one logical change, run `make validate && make test && make
gen-check`. **Never hand-run git in this repo**: route EVERY git operation - staging, commit, push,
branch, merge - including your own one-line edits and repo self-maintenance, through the
`git-toolkit:git-ops` skill, which detects the commit convention and applies the required DCO
sign-off for you. This paragraph governs YOUR developer session in this repo, where bounded reads
MAY run inline: `git status`, `git rev-parse`, `git branch --show-current`, `git remote get-url`,
`git merge-base`, `git worktree list`, `git diff --stat` (or `--name-only`, `--shortstat`, `--quiet`,
`--check`), `git log --oneline` (or `-n<N>`) and `git show --stat`. Every git
MUTATION and every unbounded read - staging, commit, push, branch, merge, full diffs, ranges, and
everything else in this paragraph - routes through `git-toolkit:git-ops`. The plugin's own skills
and agents are stricter: they run no git at all, not even a read (`plugins/odoo-ai-agents/snippets/git-delegation.md`).
Human contributor / release / marketplace-pinning details: `CONTRIBUTING.md`.
