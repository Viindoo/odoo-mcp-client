# Authoring skills and agents in this repo

How to author or modify skills and agents in `odoo-mcp-client` the right way - grounded
in Anthropic's official docs AND this repo's own (stricter, test-enforced) conventions.
Where the two disagree, **the repo rule wins**; the generic guidance is noted as background.

This repo is **public** and almost entirely Markdown (skills/agents/commands are prose with
YAML frontmatter; the Python under `generator/` and `tests/` only validates and generates that
Markdown). Treat every file you touch as shipped product copy: ASCII hyphens only, no
machine/instance/internal data.

---

## 1. Use the official tooling first

Before hand-writing a skill or agent, reach for the maintained authoring tools - they encode
the latest Anthropic structure for you:

- **Skills** - the `plugin-dev` plugin's **`skill-development`** skill (structure, progressive
  disclosure, description-writing) and the **`skill-creator`** plugin (scaffold, iterate,
  optimise a description for triggering). Review a finished skill with the `skill-reviewer` agent.
- **Agents** - the `plugin-dev` plugin's **`agent-development`** skill and the **`agent-creator`**
  agent (scaffold frontmatter + system prompt + triggering examples). Validate with the
  `plugin-validator` agent.

These produce a generic, Anthropic-shaped artifact. You then conform it to the repo rules in
sections 3-7 below and run the gates in section 8. The tooling does not know this repo's stricter
caps (the aggregate skill-listing budget, English-only descriptions, required body sections, naming
morphology, the generated tools block),
so the gates are non-optional.

## 2. Official Anthropic references

- Skills: https://code.claude.com/docs/en/skills
- Skills best practices: https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices
- Subagents (Claude Code): https://code.claude.com/docs/en/sub-agents
- Subagents (Agent SDK): https://docs.claude.com/en/api/agent-sdk/subagents
- Plugins: https://code.claude.com/docs/en/plugins

## 2.5. What goes into a runtime file, and where a rule lives

Every skill, agent and shared contract is loaded into a model's context while it works, so each
line is a recurring cost and competes with the rules beside it for attention.

**A runtime file holds only what its reader can act on:** a decidable rule, a threshold, an output
schema, a hard boundary, and at most one clause of the reason that still holds. It does not hold:

- a restatement of a contract the reader also loads (cite the contract, once, where it is needed);
- routing text ("when to use") in a body - it belongs in the `description`;
- text for maintainers: HTML comments, "edit here only", the name of the test that guards a rule,
  copy-this-variant templates, measurements;
- how a rule came to be: an incident, a previous wording, a review round, a date;
- a tool's schema, flags or error codes, and step-by-step lookup recipes naming index tools - say
  the question to answer and let the reader pick the tool from its own description;
- emphasis by capitals or repeated "MUST / NEVER": state the rule in a normal sentence with its
  scope.

**Put a rule where it survives.** Measured on real sessions, a rule in always-injected text is
still followed after a context compaction; a rule that lives only in a skill body that was evicted,
or in a file read by path, is not.

| Carrier | Reaches | After a compaction |
|---|---|---|
| `ODOO-AI-ETHOS.md` (imported by the user's CLAUDE.md) | the main agent and every subagent | kept |
| `ODOO-AI-ETHOS.md` § Compact Instructions | the summarizer of every compaction (`hooks/steer-compaction.sh` prints the same section) | read again each time |
| An agent body (its system prompt) | that agent | kept |
| An invoked skill body | the invoking context | re-attached most recent first, up to a per-skill and a total cap: the skill invoked earliest, usually the one orchestrating the work, is the first dropped. The compaction notice names the session's subagent-launching skills so that one is invoked again |
| `snippets/dispatch-brief.md` § What a brief carries, and the Family deltas row of the agent being launched | an agent launching an `odoo-ai-agents` agent (added by `hooks/remind-brief-rules.sh`, once per context window) | added again at the next launch |
| A contract read by path | whoever read it | gone, and not read again on a reminder: a skill names a phase's file as the first step of that phase, so a resumed phase reads it |

A behaviour every actor must keep (how to brief, how to report upward, reuse before building,
current-state writing) is one sentence in the ethos file, paid for by trimming another. A rule of
one agent's trade lives in that agent's body. A contract holds what several actors need in detail
at one step of their work. A rule that binds whoever writes one kind of file (a view, a
stylesheet, a migration) is reached through the "By file type" table of
`skills/_shared/coding_guidelines/<series>/INDEX.md`, never through one agent's body: the agent
that ends up writing the file is not always the specialist.

**Changing a rule means changing its sentence.** To stop an instruction that is already shipped,
remove or rewrite the sentence that states it; never add a later sentence that overrides it - the
model follows the specific sentence over the abstract override, and the text ends up with two
voices. After a change, measure the behaviour again: when two rewordings change nothing, the cause
is the mechanism (what is loaded, when), not the wording.

## 3. Skill authoring

A skill is one directory `plugins/odoo-ai-agents/skills/<name>/SKILL.md` = YAML frontmatter +
Markdown body. Generic Anthropic guidance: keep `SKILL.md` concise (suggested < 500 lines) and
push detail into supporting files (`references/`, `scripts/`) that load on demand (progressive
disclosure).

**Frontmatter (repo-enforced):**

- `name` is **required here** (generic docs make it optional/defaulted) and **must equal the
  directory name** - `tests/test_skill_format.py`.
- `description` is required and is what drives auto-triggering. Every model-invocable skill's and
  command's description is shown to the model on EVERY turn, in one skill listing that all installed
  plugins and the user's own skills share - so write it for that listing:
  - **English only, ASCII.** Users write in many languages; the model maps their request onto an
    English description, so per-language trigger lists add cost without adding routing.
  - **Meaning first, length follows.** Say what the skill does and its core trigger intent, best
    use case first. Add a route-out (`Not X -> other-skill`) only where a neighbour is genuinely
    confusable (e.g. a static test plan vs runnable tests vs a live acceptance run). Paraphrase
    lists, examples, process steps, agent names and marketing wording belong in the body, which
    loads only when the skill runs.
  - No uniform character target: a front door that must be told apart from three neighbours needs
    more words than a single-purpose skill whose name already says what it does.
- **Aggregate listing budget** (`tests/test_skill_description_budget.py`). Claude Code caps the
  listing at `skillListingBudgetFraction` of the context window; that cap is shared with Claude
  Code's bundled skills, every installed plugin and the user's own skills. Over the cap, Claude
  Code keeps every name but drops the descriptions of the least-used entries, so routing degrades
  for everything installed. At the default budget on a 200k-token window the bundled skills plus
  this repo's skill names already fill the listing, so most plugin skills show by name only until
  the user raises the budget - `/odoo-ai-agents:odoo-setup` step `35-skill-listing-budget`
  measures the session and offers that; on large-context models everything fits. Each plugin in
  this repo has a fixed share of the listing, enforced by the test suite and sized for a raised
  budget with room for the user's own skills. Agents are not in this listing. A new skill pays for itself by tightening other descriptions,
  never by raising a share. A command that is purely a user shortcut for a
  skill that stays visible may set `disable-model-invocation: true`, which takes it out of the
  listing - but then the model cannot invoke it, so the test refuses it for anything `odoo-intake`,
  `workflow-chaining` or a workflow YAML routes to.
- **Field maximum = 1024 chars** for a skill `description` (Anthropic's documented maximum, enforced
  at skill upload, not by the CLI), also asserted by the test. The aggregate budget is far tighter in
  practice.
- The description must **not end in `.`, `!`, or `?`** (`tests/test_skill_format.py`,
  marketplace style).
- **Third person, key use case first** (Anthropic best practice: the description is injected into
  the system prompt, so a first-person or imperative voice can hurt discovery; the listing truncates
  long text, so the main use leads).
- `argument-hint` is **required here** (repo convention, `tests/test_skill_format.py`) - a short,
  **double-quoted** string shown in `/skill-name` autocomplete to advertise the arguments a user
  passes, e.g. `argument-hint: "[PR#|local|worktree:<path>]"`. Derive it from the skill's real
  input contract (read the `description` triggers and any `$ARGUMENTS` use in the body); use the
  `[token]` form, a single space between multiple args, `|` for alternatives, ASCII only. **Always
  double-quote the value** - an unquoted `argument-hint: [foo]` parses as a YAML *list* at runtime,
  not a string. The same field applies to commands (`plugins/*/commands/*.md`).

**Required body sections** (`tests/test_skill_format.py` asserts all three exist):

- `## Role`
- `## Out of Scope`
- `## Standalone-first fallback` (or `## Standalone fallback`)

**`## Role` vs persona - identity lives in the agent, not the skill.** A skill's `## Role`
states the executor's **operating role, target audience, and scope** (what this capability does
and for whom) - e.g. "Module-upgrade conductor: delegate every diff read, decide dep-order, gate
on human" or "Developer / Tech Lead". It must **not** declare an identity, voice, or character:
no `You are a ...`, no first-person persona, no tone/personality adjectives. That is a deliberate
layering choice grounded in Anthropic, OpenAI, and Google guidance, which all place
persona/identity/voice in the **agent's system prompt** (a subagent body / SDK `systemPrompt` /
ADK `instruction` / a Gem) and keep skills/tools as portable, composable, identity-free
capabilities. Baking a persona into a skill breaks that portability and duplicates the identity a
dispatched agent already carries (`agents/*.md` open with `You are a senior Odoo ...`) - an SSOT
violation. Put the *identity* in the agent; put the *role/audience* (and any output tone as a
requirement of the **artifact**, e.g. "the pricing doc reads for a CFO first") in the skill.
Enforced by `test_skill_format.py::test_skill_role_declares_no_identity`.

**The generated `## MCP tools` block - never hand-edit.** The block is the skill's own tool list and
nothing else (the MCP server's instructions already tell the model what the index is for); it
lives between `<!-- BEGIN GENERATED TOOLS -->` and `<!-- END GENERATED TOOLS -->` markers and is
emitted by the SSOT generator. Edits inside the markers are reverted by `make gen-check` and CI. To change a
skill's tool surface, edit `generator/skill_tool_deps.json` (and `server-surface.json` for tool
descriptions), then `make gen` and commit the regenerated output. See section 6.

The list holds the tools the skill's own context calls. A skill that launches an agent for the
work (`spawn_class: spawner-agent`) declares only the tools a `.md` file of its own directory
names or its `mcp_tool_callers` assigns - the agent has the full surface and needs no list - and a skill left with none carries no
`## MCP tools` heading. `make deps-check` enforces it.

**OSM-first prose contract.** Any tool-routing prose must assert that **Odoo Semantic MCP (OSM)
is the PRIMARY** source for Odoo source/structure (indexed, cross-version, inheritance-resolved,
checkout-free) and that reading the codebase with Read/Grep is the **FALLBACK**, only when OSM is
incomplete or unreachable. Never invert this. OSM is STATIC (no live records). Keep prose
**version-agnostic** (no hardcoded version range/count) and **capability-described** (refer to a
"live Odoo MCP exposing `read_record`/`search_records`" by capability, not a product name). Guard:
`tests/test_disambiguation.py`. Full rules: CONTRIBUTING.md "Agent-facing prose".

**Fan-out, model tier and effort.** If a skill dispatches subagents, it must reference
`skills/_shared/concurrency-guard.md` for the fan-out caps (Mode A / Mode B) and
`skills/_shared/launch-tiers.md` for the "Model-tier selection" SSOT (the kind of reasoning picks
the tier) and its "Effort" table (the blast radius
picks the effort: recon flags, the number of modules and business functions, a specialist
domain) rather than restating them. Tier and effort are launch parameters: a brief template never
carries them as a line of the brief. A skill that resumes an agent it launched earlier (a fix
round, a second review) names the agent and sends it the delta with `SendMessage`; it never
launches a fresh agent for continuation work (launch economics, the same SSOT).

### Writing the brief a skill hands an agent it dispatches

Runtime rule, stated in `ODOO-AI-ETHOS.md` #4 and detailed in `snippets/dispatch-brief.md`: **a
brief carries scope, intent, goal and key results, never the method**, and evidence travels as
evidence - the caller's own conclusion or fix direction stays out or is labelled a hypothesis. The
caller owns outcome, scope, resolved inputs and boundaries; the agent owns its method. A brief
template in a skill therefore has no slot for a diagnosis or a fix direction.
Same layering as `## Role` vs persona above - identity lives in the agent, not the skill - one axis
over: expertise lives in the agent too.

Re-teaching an agent its trade does not reinforce a rule. It gives the agent a second, lossier copy
and a runtime decision about which governs, and the copies then drift: measured here, a skill's
one-line summary routinely outran the hedge its own cited SSOT carried.

**Also do not replace the removed text with a pointer at the agent file.** A skill is something you
INVOKE; an agent is something you LAUNCH. Neither is something you READ. `read agents/<name>.md` or
`see skills/<x>/SKILL.md` hands the reader text addressed to whoever actually runs it, and still
dispatches nothing - the instruction it needed was one word. Write `invoke <skill>` or
`launch <agent>` and stop there. (Provenance belongs in your commit message and in this guide, not
in the runtime file.)

Pointing at instruction MATERIAL is the opposite and stays correct: `snippets/`, `docs/` and a
skill's own `references/` exist to be read, and a skill or agent that tells you to read one is
making that content part of itself. Rule 20 `[definition-pointer]` enforces exactly this line.

**Give every block in a skill's brief-composing sections exactly one disposition:**

| | When | Do |
|---|---|---|
| **KEEP** | Caller-side: a resolved value, scope in/out, business intent, `ACCEPTANCE` by pointer, deliverable + return shape, a hard boundary, a gate, a model tier, or a routing fact the caller needs to sequence its own phases | Leave it in the skill |
| **MOVE** | Worker method, and the skill holds the ONLY copy | Relocate into the agent body (or a snippet that agent reads). Deleting would lose a real rule. Re-ground any Odoo fact via OSM as you move it - do not carry a claim across on faith (ODOO-AI-ETHOS #12) |
| **DELETE** | The agent, or a snippet it reads, already owns it | Cut it, and cut it clean - no replacement pointer |

Verify a DELETE by opening the agent and finding the owning line; do not assume a well-built agent
must already know. Verify the other direction too: wherever a skill says the agent owns `<X>`,
confirm `<X>` is in that agent's body. An invented downstream owner leaves the rule enforced by
nobody, which reads exactly like a rule that is covered.

**Two exemptions, both load-bearing - check for them before cutting anything.**

1. *Anonymous workers.* A skill dispatching an UNNAMED leaf (an anonymous fork/spawn worker with no
   agent of its own) must paste the procedure into the brief - that worker arrives holding nothing
   and cannot resolve `${CLAUDE_PLUGIN_ROOT}` to read it. `orchestration.<skill>.spawns_agents` in
   `generator/skill_tool_deps.json` says which case a skill is in: empty means every worker on that
   edge is anonymous.
2. *Skills that also run INLINE.* The boundary is per-PATH, not per-skill. Several skills dispatch
   an agent on one path and do the same work themselves on another (`odoo-instance` runs inline
   leaf-mode for a hard-leaf caller, which cannot spawn). On the inline path there is no agent to
   defer to, so the skill legitimately holds the method and the duplication is deliberate. A test
   usually pins BOTH statements and cross-checks them - look for one before calling a restatement
   drift.

Guard: `check_orchestration.py` rule 12 `[brief-fields]` (warn-only) - a dispatch fence must carry every key the agent's registry `brief.required` lists.

## 4. Agent authoring

An agent is one file `plugins/*/agents/<name>.md` = YAML frontmatter + Markdown body, and the two
halves have **different readers** - keep their content separate (this mirrors Anthropic's subagent
contract):

- **Frontmatter `description` = routing metadata.** Read by the orchestrator at routing time to
  decide *whether to delegate*, and shown in every session's agent listing: say what the agent does
  and when to use it, name the neighbour it is confused with, and stop. No `<example>` blocks. Required fields: `name`, `description`, `model` (all three enforced by
  `tests/test_skill_format.py`). Description must not end in `.`/`!`/`?`.
- **Body = the agent's system prompt.** Read by the running agent at startup; write it in the
  **second person** ("You are ..."). It contains only what the agent needs to *do the work* -
  role, operating procedure, runtime constraints, output contract.

**`color`** (optional) takes only the documented values `red`, `blue`, `green`, `yellow`,
`purple`, `orange`, `pink`, `cyan`; any other word is ignored by the harness.

**Body template.** Every agent body has five parts, in this order, within 200 lines and 12,000
bytes (lint `[agent-body]`; an agent over a limit is recorded in
`tests/fixtures/agent_body_budget.json` and its recorded figure only goes down): who you are (one paragraph), `## You receive` (a table of brief fields - the
registry `agents.<name>.brief` lists the same keys), the steps (each with its input, its action,
its evidence and its stop condition; a step a haiku reader could take two ways is rewritten), a
`## Never` list, and the report (the status word first - `DONE`, `NEEDS_NEXT`, `BLOCKED` or
`NEEDS_CONTEXT` - then the artifact paths, then the Continuation Contract). An agent that works in
several modes takes `MODE` as its first brief field and keeps one section per mode. No vague
quantities ("large", "enough", "complex", "when needed") without a closed criterion, and no
narration of what the file used to say. Routing belongs in `description`, never in a body
heading; genuine runtime constraints (read-only, never launches an agent) belong in the role intro
or the `## Never` list.

**No `tools:` allowlist (scoped to `plugins/odoo-ai-agents/agents/`).** Repo convention there:
agents omit the frontmatter `tools:` key so they inherit the full (drift-proof) tool surface; the
harness depth cap is the only nesting net. Enforced by `tests/test_skill_format.py`
(`test_agent_frontmatter`, scoped to that plugin). This is intentionally stricter than the generic
Anthropic option to allowlist tools. (Generic background: Anthropic lets you omit `Agent` from
`tools`/`disallowedTools` to stop an agent spawning subagents; here you state that as a body
constraint instead.) `git-toolkit`'s three execution agents - `git-operator`, `git-surveyor`,
`github-operator` - are DELIBERATE exceptions: each declares an explicit `tools:` array
(least-privilege over git/GitHub operations) and sits outside the odoo-ai-agents-scoped
convention above.

**Platform fact - `permissionMode`/`hooks`/`mcpServers` are ignored for plugin agents.** A plugin
agent's frontmatter `permissionMode`, `hooks`, and `mcpServers` keys are read by the build ONLY to
emit a warning ("Plugin agent file `<path>` sets `<key>`, which is ignored for plugin agents. Use
`.claude/agents/` for this level of control.") and are then discarded - they never reach the
running agent. These fields take effect only for agents under user/project `.claude/agents/`, not
under any plugin's `agents/` directory. Do not add `permissionMode` to an agent under
`plugins/*/agents/` expecting it to change enforcement - it is a dead field there; the only
platform lever for this level of control is `.claude/agents/`, outside any plugin. Enforced by
`tests/test_plugin_agent_ignored_fields.py`.

**Role is SSOT'd.** Every agent's `role` (`leaf` | `spawner` | `node-owner`) is declared in
`generator/skill_tool_deps.json` `agents.<name>.role` and lint-checked for presence and enum
(`check_orchestration.py` rule 8). The hooks enforce what a role may do at runtime: a `spawner`
never writes production source (`hooks/block-spawner-code-write.sh`); a `leaf` or `node-owner` that runs ANY git
command is reminded that it runs no git - a repo fact comes from the odoo-local `repo_facts` tool,
everything else is a request to `git-toolkit:git-ops` (`hooks/remind-delegate.sh`, advisory); a `node-owner`
(`odoo-coder`) writes the source of its own node and may launch at most the sibling agents its
body names. This does NOT change the `tools:`-free convention above - still no allowlist.

**No git in prose.** Skill, agent, command, snippet and workflow text states a git need as a
request plus its expected result for `git-toolkit:git-ops`, or reads a repo fact (root, branch, short
SHA, origin URL, dirty paths, merge or rebase in progress) with the odoo-local `repo_facts` tool; it
never spells a git subcommand or flag, a read included. The one exception is a command line `/odoo-ai-agents:odoo-setup` prints for the
human to run.

**Where a model choice lives (placement rule).** An agent reads its own body only AFTER it was
launched with a model, so an agent body never instructs which model IT runs at (no "model
floor", no own-tier self-check). The choice belongs in the agent's frontmatter `model:` (the
default), in `skills/_shared/launch-tiers.md` "Model-tier selection" (the capability map), or
in the skill/agent that CALLS the agent. A launch resolves its tier from the launch `model`
parameter, else the agent's frontmatter `model:`, else `CLAUDE_CODE_SUBAGENT_MODEL`, else the
caller's own model; effort from the launch `effort` parameter, else the frontmatter `effort:`, else
the default of the model the agent runs on. A spawner agent picks the model
of the children it launches, by pointer to that SSOT - never a copied table. Do not hardcode a
tier rationale in prose; reference the SSOT.

**A body that can run at haiku.** Each step has a true-or-false condition; a missing fact is
`UNKNOWN`, never guessed; every claim carries its evidence (an OSM result or `file:line`); a step
that needs judgement writes `NEEDS_JUDGEMENT` and stops; full output goes to a file and the report
returns the path plus a short summary.

**Effort follows the same placement.** An agent whose work always needs thorough checking (a
reviewer, a debugger, the design session) or is always mechanical (instance operations) declares
`effort:` in its frontmatter as the default; a launcher overrides it per launch from the "Effort"
table. Allowed values are `low`, `medium`, `high`, `xhigh`; `max` is never a default (lint
`[agent-effort]`).

**A step leaves a line in the return.** An agent does what looks proportionate to the job, so a
step nothing asks evidence for is the first one dropped on a small job. Every step of a procedure
that a later gate relies on has a line in the agent's `## Return` (or in its report) holding what
only that step produces: a file it wrote, a record, a verdict with its counts. The body says
once that a line the agent cannot fill is a step it did not do - it does the step, or writes
`not done: <reason>` on that line - and the launcher sends a return that lacks a line back once
for it. A step that may be skipped states when, in the step itself. `odoo-coder` § Return and the
per-check lines of `odoo-code-reviewer` `MODE: R1` are the reference shapes.

**Dispatch-brief snippet - the caller-side counterpart to the worker brief.**
`snippets/dispatch-brief.md` says what a launcher (the main agent, a dispatching skill, a node
owner) puts in the prompt of an agent it launches: the rules of a brief, the universal skeleton
and one line per agent family. `worker-brief.md` is the other direction: the rails of a leaf. An
agent body names the brief fields it requires in its `## You receive` table (the registry
`agents.<name>.brief` lists the same keys) and returns `NEEDS_CONTEXT(<field>)` when one is
missing; it carries no copy of the caller-side schema and no self-check boilerplate; `git-toolkit` agents carry the equivalent contract
via that plugin's own
`git-nesting-protocol.md` (a cross-plugin boundary - `git-toolkit` cannot depend on
`odoo-ai-agents`, so its git-specific delta lives there, not in `dispatch-brief.md`).

CONTRIBUTING.md "Agent format" is the prose SSOT for this section.

## 5. Naming morphology (skill vs agent vs command)

Names encode role so a router can tell the layers apart even when a name appears bare
(`tests/test_naming_consistency.py`; CONTRIBUTING.md "Naming convention"):

- **Skill = capability noun** - a noun phrase (`-review`, `-analysis`, `-audit`, `-diff`,
  `-overview`) or gerund (`-coding`, `-handling`). Never an actor suffix; never a bare imperative.
- **Agent = actor noun** - typically with an `-er` / `-or` / `-ist` suffix (`odoo-coder`,
  `odoo-code-reviewer`), or an actor noun without one (e.g. `odoo-instance-ops`,
  `odoo-solution-architect`).
- **Command = imperative verb-object** (`odoo-run-brl`, `odoo-plan-upgrade`); frontmatter `name`
  **must equal the filename**.
- **Prefix `odoo-`** on every Odoo-specific skill/agent/command. The only unprefixed
  (domain-agnostic) name is `workflow-chaining`.
- A skill and the agent it dispatches **must have different names** (capability vs actor) - e.g.
  skill `odoo-code-review` dispatches agent `odoo-code-reviewer`.

## 6. Registration and regeneration

- **Register the file.** Add a new agent to the plugin's `.claude-plugin/plugin.json` `agents`
  array and a new command to `commands`. Skills are discovered by directory, but the
  `odoo-intake` router and workflows must be able to reach them.
- **Declare the tool surface.** A skill's MCP tools come from
  `generator/skill_tool_deps.json` (with descriptions in `generator/server-surface.json`); bumping
  a tool's `min_server_version` lives here too.
- **Regenerate.** Run `make gen` after any SSOT change. It rewrites the `## MCP tools` blocks, the
  IDE snippets, the Codex/Gemini MCP manifests, the digest, and the **ORCHESTRATION-MAP** (the map
  is 100% generated - never hand-edit it). `make gen` must be idempotent: a clean tree produces
  zero diff (`make gen-check` enforces this in CI).

## 6.4. Reference files: one level deep, a contents line past 100 lines

A `references/` file is reached in one hop from its `SKILL.md`; a reference that cites another
reference is read only through the section it names. A reference longer than 100 lines opens with
a `**Contents:**` line listing its `##` headings (Anthropic: a table of contents at the top), so a
reader can jump to the section a skill cites instead of reading the file.

## 6.5. Shared contracts: rules only, and a size budget

Every `snippets/*.md` (and `skills/_shared/*.md`) file cited by 3+ distinct skills+agents is a
HOT file, loaded into many cold agent contexts per run - its byte size is a per-invocation cost.
Keep it to rules a reader can act on: thresholds, exceptions, schemas, procedures. Rationale beyond
one clause, worked examples and the story of how a rule came to be do not go into the repository
at all: the reason for a change is the commit message.

A procedure only one mode of an agent needs lives in that skill's `references/` and the agent
reads it by path for that mode (for example an agent with a `copy` and a `landing` mode names one
file per mode), so a run loads the mode it runs and nothing else.

A contract that receives a new rule is trimmed elsewhere first. When the rule is new behaviour and
the file is already tight, raise its entry in the budget file by hand to the new size, in the same
commit, and say why in the commit message.

`[card-budget]` (`check_orchestration.py`) holds every hot file to its budget, and every declared budget equals
the file's real size: after a trim, `make sync-budgets` lowers the entries (it never raises one);
a file that must grow is trimmed elsewhere first. A file becomes subject to it two ways:

- **Declared** - it has an entry in `tests/fixtures/card_budget_grandfather.json`. The entry is
  both the qualification and the budget, and the file is measured wherever it lives. This is the
  only door for a hot contract that is not a shared snippet - notably a top-level
  `skills/<name>/SKILL.md` runtime contract such as `odoo-intake`, whose basename is shared by
  every skill and so is invisible to the citer heuristic below.
- **Discovered** - it is a `snippets/*.md` or `skills/_shared/*.md` file cited by >=3 distinct
  skills+agents, and its budget is the default 4,096 B cap.


## 7. Confidentiality and style (public repo)

- ASCII hyphen `-` (U+002D) only - no en/em/figure dashes (enforced tree-wide by
  `tests/test_ethos_content.py`).
- No vault paths, personal emails, absolute `~/.` paths, instance hosts/dbs/keys, or hardcoded
  Odoo version ranges/counts in agent-facing prose. Install the guard once:
  `git config --local core.hooksPath .githooks/`.

## 8. Gates before commit

Run the full local gate (same as CI) before pushing:

```bash
make validate          # plugin schema + skill frontmatter + skill-listing budget + workflow + orchestration check, both STRICT/enforced
make test              # full pytest suite: a parallel pass, then the timing-sensitive tests alone
make gen-check         # regenerate SSOT artifacts, fail on any diff (idempotency)
make deps-check        # every skill->tool reference points at a live tool
make workflows-check   # workflows/*.workflow.yaml vs schema (warn-first standalone; WORKFLOWS_STRICT=1 to enforce locally - `make validate` always runs it strict)
make orchestration-check  # capability/contract lint (warn-first standalone; ORCH_STRICT=1 to enforce locally - `make validate` always runs it strict)
```

Then commit via the `git-toolkit:git-ops` skill (it detects the convention and applies the DCO
sign-off - never hand-run git; the developer-session allowance for bounded reads is in `CLAUDE.md`
§ Git, and the plugin prose rule - no git command at all - in
`plugins/odoo-ai-agents/snippets/git-delegation.md`) and keep the PR to one logical change. Bump policy (CONTRIBUTING.md "Versioning"): a new
skill/agent/command is a **minor**;
docs/fix/refactor is a **patch**. Prefer `make bump` (auto-classifies); never hand-edit version
fields.

## 9. Checklist: adding a new agent

1. Scaffold with the `agent-creator` agent / `agent-development` skill.
2. Frontmatter: `name`, `description` (routing metadata - what it does and when to use it, no trailing
   `.`/`!`/`?`), `model` (default tier), `effort` only for an agent that is always thorough or
   always mechanical. Omit `tools:`.
3. Body: second-person system prompt - role, procedure, runtime constraints, output contract.
   **No `## When to invoke`** and no routing section.
4. Name it as an actor noun (`-er`/`-or`/`-ist`, `odoo-` prefix), different from the dispatching
   skill.
5. Register it in the plugin's `plugin.json` `agents` array and in `generator/skill_tool_deps.json`
   (`agents.<name>` with `role`, `brief` and `notes`); name its `MODE` values in the caller's
   `references/` brief file.
6. `make gen` (if you touched any SSOT) then run the section-8 gates.
7. Commit the CHANGELOG `[Unreleased]` entry + your changes via `git-toolkit:git-ops` (DCO sign-off
   applied for you).

## 10. Checklist: adding or editing a skill

1. Scaffold/iterate with the `skill-creator` plugin / `skill-development` skill.
2. `name` = directory name; `description` English-only, written by meaning (what + core trigger +
   a route-out only for a confusable neighbour) and inside the aggregate listing budget, no trailing
   `.`/`!`/`?`; `argument-hint` = a double-quoted
   `[token]` hint of the args (e.g. `"[module] [target-series]"`).
3. Body has `## Role` (operating role/audience/scope, **no** identity/persona - see above),
   `## Out of Scope`, and `## Standalone-first fallback`. Keep `SKILL.md`
   concise; push detail to `references/`.
4. Tool surface: edit `generator/skill_tool_deps.json` (+ `server-surface.json`), then `make gen`.
   **Never hand-edit between the GENERATED TOOLS markers.**
5. OSM-first, version-agnostic, capability-described prose. Fan-out references
   `skills/_shared/concurrency-guard.md`; `fork`/`send-message` handoff references
   `snippets/context-handoff-protocol.md`.
6. Capability-noun name (`odoo-` prefix), different from any agent it dispatches.
7. Run the section-8 gates; commit the CHANGELOG `[Unreleased]` entry + your changes via
   `git-toolkit:git-ops` (DCO sign-off applied for you).
