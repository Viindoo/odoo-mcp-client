# CLAUDE.md

`odoo-mcp-client` is the MIT-licensed client layer of the Odoo Semantic MCP server
(`odoo-semantic.viindoo.com`, AGPL, a separate repository): three Claude Code plugins under
`plugins/`.

- `odoo-ai-agents` - skills, agents, commands and workflows (Markdown a model runs on), plus what
  runs on the user's machine: hooks, setup steps, scripts - the instance allocator among them -
  and the `odoo-local` and `odoo-media` MCP servers.
- `odoo-semantic-mcp` - the connection to the Odoo Semantic server.
- `git-toolkit` - a git and GitHub toolkit for any domain (Apache-2.0), outside the generator.

`plugins/odoo-ai-agents/generator/` generates and checks the Markdown; hooks also read its
`skill_tool_deps.json` at run time. `tests/` and the root `scripts/` (developer, release and CI
tooling) never reach a user's machine.

## Supported systems

The plugins are used worldwide on Linux and macOS, in many versions of each. Windows is not
supported. Whatever runs on a user's machine - a hook, a setup step, a script, a local server -
runs on both. Stock macOS has bash 3.2 and the BSD tools, and has no `/proc` and no systemd: write
for that. A facility only one system has is used behind a check, with a stated outcome on the other.

## Commands

```bash
make setup         # once: .venv (Python >= 3.12) and requirements.txt
make validate      # plugin validation, format tests, workflow and orchestration lints
make test          # the whole suite: a parallel pass, then the serial set alone
make gen           # regenerate what the generator owns
make gen-check     # gen, then fail when the tree is dirty: run it on a committed tree
make deps-check    # every skill -> tool reference names a live tool
make sync-budgets  # after trimming instruction files: lower the recorded size budgets
make install-check # install this checkout's plugins in a throwaway Claude Code setup (CLI, network)
make bump-dry      # preview the version bump; make bump applies it and cuts the changelog
.venv/bin/python -m pytest tests/test_skill_format.py -q   # one file
claude --plugin-dir ./plugins/odoo-ai-agents               # load a plugin from this checkout
```

Before a push: `make validate && make test && make gen-check && make deps-check`.

The `validate` workflow runs the suite on Linux and alone gates a release; `tests-macos` is the
only run of the suite on macOS, and a job that needs an arm64 macOS runner goes there. A pull
request is reported ready once the `validate` and `tests-macos` runs of its head commit have been
read. A macOS job that ended cancelled with no step run, and that nobody cancelled, got no runner
from GitHub: the `rerun-unassigned.yml` workflow starts it again a bounded number of times, and
it says nothing about the change.

## Instruction files

Before creating or changing a skill, an agent, a command or a shared contract, read
`docs/authoring-skills-and-agents.md`. Rules a first read of the files does not show:

- Generated text is never edited by hand: what stands between the `BEGIN GENERATED TOOLS` and
  `END GENERATED TOOLS` markers of a skill or an IDE snippet, the orchestration map, the Codex and
  Gemini manifests. Edit the source - `server-surface.json` or `skill_tool_deps.json` under
  `plugins/odoo-ai-agents/generator/` for the tool surface, `.mcp.json` for the manifests - run
  `make gen` and commit the output.
- Agent-facing prose says Odoo Semantic MCP is the primary source for Odoo source and structure and
  reading the checkout is the fallback. The index is static: live records need a live Odoo MCP.
- A line added to agent-facing prose carries no Odoo version range or count: it names the tool
  that resolves the value, or points at one of the files `BOUNDARY_SSOT_FILES` names in
  `plugins/odoo-ai-agents/generator/check_orchestration.py`.
- `odoo-ai-agents` prose spells no git command - it asks `git-toolkit:git-ops` - and names a tool
  without restating its schema or flags.
- A name states its layer: a skill is a capability noun, an agent an actor noun, a command a verb
  phrase equal to its filename; an Odoo-specific name of `odoo-ai-agents` starts with `odoo-`.
  The forms of `odoo-semantic` and what each means: `CONTRIBUTING.md` § Naming policy.
- A `description` is English and ASCII. Each plugin has a fixed share of the skill listing: a new
  skill pays for itself by tightening others.

## Rules that load with the files they govern

- `.claude/rules/local-runtime.md` - the scripts, hooks and local MCP servers of `odoo-ai-agents`.
- `.claude/rules/tests.md` - the test suite.

Claude Code loads each when a matching file is read or edited with its file tools; open it yourself
when you change those files through the shell.

## Versions

`VERSION` equals the `version` of `plugins/odoo-ai-agents/.claude-plugin/plugin.json`;
`odoo-semantic-mcp` and `git-toolkit` each carry their own in their `plugin.json`. Every plugin a
pull request changes gets one bump, in the last commit of the pull request. The level: a fix, a
refactor, documentation or tests is a patch; a new skill, agent, command or feature is a minor; a
breaking change is a major. `make bump` reads the level from the commits and counts any file added
under `skills/`, `agents/` or `commands/` as a new one - when that file is not, name the level
(`scripts/bump-version.sh patch`). Changelog entries go under `## [Unreleased]`.

## Public repository

No committed file, issue or pull request carries anything of one machine, one environment or
Viindoo's internals: no vault path, personal email, absolute home path, instance host, database or
key. Install the guard once: `git config --local core.hooksPath .githooks/`.

## Git

Never hand-run git here. Every mutation and every unbounded read - staging, commit, push, branch,
merge, a full diff, a range - goes through the `git-toolkit:git-ops` skill, which finds the commit
convention and signs off. These bounded reads may run inline: `git status`, `git rev-parse`,
`git branch --show-current`, `git remote get-url`, `git merge-base`, `git worktree list`,
`git diff --stat` (or `--name-only`, `--shortstat`, `--quiet`, `--check`), `git log --oneline` (or
`-n<N>`), `git show --stat`.

A pull request is one logical change branched from `master`. Each of its commits is a complete
change: a correction of a commit of the same branch is folded into that commit. Contributor,
release and marketplace details: `CONTRIBUTING.md`.
