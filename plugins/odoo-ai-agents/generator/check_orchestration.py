"""
check_orchestration.py - lint the Declarative Capability & Contract Layer.

Validates that orchestration metadata (generator/skill_tool_deps.json -> "orchestration")
is complete and that skills thread the shared contracts they are required to. Every rule
reads a closed value (a registry field, a file's existence, a size, a regex over a closed
token set, or a diff); none judges the meaning of prose.

  1. Coverage        - every skills/<dir> has an orchestration entry, and vice versa; enum
                       validity of spawn_class / stack / output_mode / default_gate_tier /
                       handoff; the shared contract files the rules reference exist on disk
                       ([ref-target]); default_gate_tier equals its derivation ([gate-tier] -
                       an `instance_scope: ephemeral` skill leases and releases its own
                       database, so it is no human gate).
  2. OSM-first       - skills that spawn/fan-out workers writing Odoo (workflow-chaining,
                       odoo-brl) reference snippets/osm-first-contract.md.
  3. Design-sys      - skills with stack in {frontend, fullstack} reach
                       snippets/odoo-ui-contract.md (themselves or via an agent they launch).
  4. Instance        - skills with instance_touching=true reference cli_help / the lifecycle
                       docs (so they ground the CLI per target version instead of assuming).
  7. No hardcode / no leak - self-referential CSS custom properties, machine-specific
                       absolute paths, and hardcoded hex inside skill SCSS code fences.
  8. Agent role      - every agents/<name>.md has a `role` in the SSOT, and it is one of
                       VALID_AGENT_ROLE. What a role may do is enforced by the hooks.
 12. brief-fields    - WARN-ONLY, permanently: a dispatcher's brief fences carry every key the
                       dispatched agent's registry `brief.required` lists.
 13. card-budget     - a hot shared contract (cited by >= 3 skills/agents, or listed in
                       tests/fixtures/card_budget_grandfather.json) stays within its byte
                       budget, and every entry equals the real size (a trim lowers its entry);
                       growth is a deliberate budget bump in that file.
 14. ref-scope       - WARN-ONLY: a citation of a large file carries a section anchor.
 15. no-provenance   - agent-facing prose carries no plugin-self changelog or tracker
                       provenance (closed token list).
 16. instance-truth  - instance_touching is checked against what the skill body does.
 17. gen-prose       - hand-written prose does not restate what the generator renders.
 18. version-claim   - DIFF-SCOPED: a version value written into agent-facing prose by THIS
                       change (vs the merge base) is a finding unless it names the resolving
                       tool or points at the boundary SSOT; advisory when no merge base
                       resolves.
 20. definition-pointer - no runtime file points a reader at a SKILL.md or an agents/<name>.md
                       path: a skill is invoked and an agent is launched, neither is read.
 21. agent-body     - an agent body (after the frontmatter) stays within 200 lines and 12,000
                       bytes; a dimension over its limit is recorded in tests/fixtures/
                       agent_body_budget.json, and that figure only goes down.
 22. agent-effort   - an agent's frontmatter `effort`, when present, is one of low, medium, high,
                       xhigh; `max` and any unknown value are refused, an absent field is fine.
 23. skill-model    - a skills/*/SKILL.md frontmatter carries no `model:` key: a skill runs on
                       the caller's model, and the model of a delegated step is chosen at launch.

Run: python3 generator/check_orchestration.py [--strict]   (ORCH_STRICT=1 also enforces)
Sync: python3 generator/check_orchestration.py --sync-budgets   (make sync-budgets) lowers every
      recorded figure (card budgets, agent record) to the real size and never raises one.
"""

import json
import os
import re
import sys
from functools import lru_cache
from pathlib import Path

PLUGIN_ROOT = Path(__file__).parent.parent.resolve()
REPO_ROOT = PLUGIN_ROOT.parent.parent
DEPS_FILE = Path(__file__).parent / "skill_tool_deps.json"
SURFACE_FILE = Path(__file__).parent / "server-surface.json"
GEN_SURFACE_FILE = Path(__file__).parent / "gen_surface.py"
SKILLS_DIR = PLUGIN_ROOT / "skills"
AGENTS_DIR = PLUGIN_ROOT / "agents"
SNIPPETS_DIR = PLUGIN_ROOT / "snippets"
COMMANDS_DIR = PLUGIN_ROOT / "commands"
WORKFLOWS_DIR = PLUGIN_ROOT / "workflows"
DOCS_DIR = PLUGIN_ROOT / "docs"
SHARED_DIR = SKILLS_DIR / "_shared"

# --- The agent-facing corpus (what a content rule is allowed to see) --------------------------
#
# `skills/`, `agents/`, `snippets/`, `commands/`, and `workflows/` are agent-facing IN FULL: every
# file in them is prose (or declarative YAML) a running agent reads. `docs/` is MIXED - some of it
# is an authoring guide addressed to a HUMAN contributor, some of it is reference material that
# agent-facing prose sends an agent off to read mid-run. Rather than hardcode which is which, the
# in-scope docs set is DERIVED: a docs file is agent-facing exactly when the per-invocation corpus
# cites it (see `agent_facing_docs`).

# A `docs/<...>.md` citation. Requires a real relative path so a bare `setup.md` cannot collide.
DOC_CITE_RE = re.compile(r"\bdocs/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_.-]+)*\.md\b")

# Explicit carve-out: the authoring guide is addressed to a HUMAN authoring a skill/agent, not to an
# agent executing one, so it stays out of scope even if agent-facing prose starts citing it.
AGENT_FACING_DOCS_EXCLUDED = ("docs/authoring-skills-and-agents.md",)


def _doc_citing_files() -> list[Path]:
    """The PER-INVOCATION corpus whose citations define which docs/ files are agent-facing."""
    files = list(SKILLS_DIR.rglob("*.md")) if SKILLS_DIR.exists() else []
    if SNIPPETS_DIR.exists():
        files += list(SNIPPETS_DIR.rglob("*.md"))
    if AGENTS_DIR.exists():
        files += list(AGENTS_DIR.glob("*.md"))
    if COMMANDS_DIR.exists():
        files += list(COMMANDS_DIR.glob("*.md"))
    if WORKFLOWS_DIR.exists():
        files += list(WORKFLOWS_DIR.glob("*.md")) + list(WORKFLOWS_DIR.glob("*.yaml"))
    return files


def agent_facing_docs() -> list[Path]:
    """Every `docs/` file the per-invocation corpus actually points an agent at, on disk.

    Data-driven, never a hardcoded list: a new reference doc enters scope the moment a skill/agent/
    snippet/command/workflow cites it, and leaves scope when the last citation goes."""
    if not DOCS_DIR.is_dir():
        return []
    cited: set[str] = set()
    for f in _doc_citing_files():
        cited.update(m.group(0) for m in DOC_CITE_RE.finditer(f.read_text(encoding="utf-8")))
    cited -= set(AGENT_FACING_DOCS_EXCLUDED)
    return sorted(p for p in (PLUGIN_ROOT / rel for rel in cited) if p.is_file())


def agent_facing_files() -> list[Path]:
    """Every file a running agent may be handed - the scan corpus for the content rules."""
    files = list(SKILLS_DIR.rglob("*.md")) if SKILLS_DIR.exists() else []
    if SNIPPETS_DIR.exists():
        files += list(SNIPPETS_DIR.rglob("*.md"))
    if AGENTS_DIR.exists():
        files += list(AGENTS_DIR.glob("*.md"))
    if COMMANDS_DIR.exists():
        files += list(COMMANDS_DIR.glob("*.md"))
    if WORKFLOWS_DIR.exists():
        files += list(WORKFLOWS_DIR.glob("*.md")) + list(WORKFLOWS_DIR.glob("*.yaml"))
    files += agent_facing_docs()
    return sorted(set(files))


OSM_SNIPPET = "osm-first-contract"
DESIGN_DOC = "odoo-ui-contract"
DESIGN_DOC_PATH = "snippets/odoo-ui-contract.md"
# Skills whose deliverable is an image or a static page, never an Odoo screen.
UI_CONTRACT_EXEMPT = frozenset({"odoo-doc-illustration"})
INSTANCE_REFS = ("cli_help", "INSTANCE-LIFECYCLE", "ODOO-TESTING")

# Per-version coding-guidelines SSOT: a root index plus a self-contained directory per series.
# Engineering agents read these before writing (read-before-write); a missing index breaks the
# version-aware lookup, so verify the root + each version index exists on disk.
CODING_GUIDELINES_ROOT = "skills/_shared/coding_guidelines"
CODING_GUIDELINES_SERIES_DIR = re.compile(r"^\d{1,2}\.0$")


def coding_guidelines_series() -> list[str]:
    """Series directories under the guidelines root, named like a series (`19.0`)."""
    root = PLUGIN_ROOT / CODING_GUIDELINES_ROOT
    if not root.is_dir():
        return []
    return sorted((p.name for p in root.iterdir() if p.is_dir() and CODING_GUIDELINES_SERIES_DIR.match(p.name)),
                  key=lambda n: int(n.split(".")[0]))

# Skills that fan-out / spawn workers which may write Odoo code → must carry OSM-first.
OSM_REQUIRED = {"workflow-chaining", "odoo-brl"}

# Allowed enum values for the orchestration SSOT. A typo (e.g. "spawner_agent") must be a
# loud finding, not a silent drop from the generated digest - otherwise the planner is told
# a real spawner is safe to forbid (typo enum lets the planner be deceived into thinking
# the skill is a safe non-spawner).
VALID_SPAWN_CLASS = {"leaf", "orchestrator-nl", "spawner-agent"}
VALID_STACK = {"backend", "frontend", "fullstack", "none"}
# agents.<name>.role enum (V-01 SSOT - now populated for every agent; see the agent-role pass below).
VALID_AGENT_ROLE = {"leaf", "spawner", "node-owner"}
# output_mode records whether a skill persists a file; default_gate_tier drives the runner's gate
# policy. Both are SSOT here (replacing the hardcoded chat-only lists). output_mode is read
# per-skill from the SKILL.md Output field (a backend-stack skill can be read-only/chat-only,
# so it is NOT derived from stack). default_gate_tier IS derived once output_mode is known.
VALID_OUTPUT_MODE = {"chat-only", "writes-files"}
VALID_GATE_TIER = {"L0", "L1", "L2"}
# Context-Handoff Protocol (CHP) tier declared per skill. send-message = Tier-A (a launcher
# resumes a child it launched, by the id its own launch returned); fork = Tier-B
# (subagent_type=fork fan-out); fresh = Tier-C default (cold-spawn every turn - always correct
# baseline). Absence == fresh.
VALID_HANDOFF = {"send-message", "fork", "fresh"}


def _derive_gate_tier(spawn_class: str, instance_touching: bool, output_mode: str,
                      outward: bool = False) -> str:
    """Derive the registry default_gate_tier for a SKILL. L2 = irreversible/outward → ALWAYS
    human gate (the dial can never lower it). L1 = writes internal files. L0 = read-only/chat.

    This derives a SKILL's registry default only. The per-node human gates are the closed list
    in plan-mode-schema.md § Running the plan; they are not computed here. `outward` is checked
    first so an outward skill always derives L2."""
    if outward:
        return "L2"
    if instance_touching:
        return "L2"
    if output_mode == "writes-files":
        return "L1"
    return "L0"


# Lookback negation: a verb preceded by one of these within the window is a negated claim.
NEGATION_RE = re.compile(r"(\bnot\b|\bnever\b|\bcannot\b|n't\b|\bno longer\b)", re.I)

SELF_REF_RE = re.compile(r"--([a-z0-9-]+)\s*:\s*var\(\s*--\1\b", re.I)
MACHINE_PATH_RE = re.compile(r"/(?:home|Users)/([A-Za-z0-9._-]+)/")
# Usernames that are NOT a leak of this machine's real home: doc placeholders + standard
# system/CI accounts (e.g. GitHub Actions runs under /home/runner, containers under /root).
PLACEHOLDER_USERS = {
    "user", "username", "you", "youruser", "your-user", "me", "name", "odoo",
    "runner", "root", "shared", "dev", "developer", "ci", "ubuntu", "vagrant", "app",
}


def _machine_path_leak(text: str) -> bool:
    """True if text contains a real (non-placeholder) absolute home path - a machine leak."""
    return any(u.lower() not in PLACEHOLDER_USERS for u in MACHINE_PATH_RE.findall(text))
HEX_RE = re.compile(r"#[0-9a-fA-F]{6}\b")
FENCE_RE = re.compile(r"```(scss|css|sass|less)\b(.*?)```", re.S)


def load_orch():
    data = json.loads(DEPS_FILE.read_text(encoding="utf-8"))
    return {k: v for k, v in data.get("orchestration", {}).items() if not k.startswith("_")}


def load_agents():
    data = json.loads(DEPS_FILE.read_text(encoding="utf-8"))
    return dict(data.get("agents", {}))


def skill_body(name: str) -> str | None:
    p = SKILLS_DIR / name / "SKILL.md"
    return p.read_text(encoding="utf-8") if p.exists() else None


def _reaches_ui_contract(name: str, orch: dict, _seen: frozenset = frozenset()) -> bool:
    """True when the skill, an agent it launches or a skill its `spawns` names cites the UI contract."""
    if name in _seen:
        return False
    entry = orch.get(name) or {}
    if DESIGN_DOC in (skill_body(name) or ""):
        return True
    if any(DESIGN_DOC in (agent_body(a) or "") for a in (entry.get("spawns_agents") or [])):
        return True
    chained = {
        other for other in orch
        if other != name and any(
            re.search(rf"(?<![\w-]){re.escape(other)}(?![\w-])", text)
            for text in (entry.get("spawns") or [])
        )
    }
    return any(_reaches_ui_contract(other, orch, _seen | {name}) for other in chained)


def agent_body(name: str) -> str | None:
    p = AGENTS_DIR / f"{name}.md"
    return p.read_text(encoding="utf-8") if p.exists() else None


def check_agent_roles(findings: list[str]) -> None:
    """8. Agent-role SSOT lint - coverage and enum only.

    Every agents/<name>.md on disk must declare a `role` in skill_tool_deps.json
    "agents"."<name>"."role" (mirrors the skill-side coverage pass, rule 1), and the value must be
    one of VALID_AGENT_ROLE. What a role may do at runtime is enforced by the hooks
    (hooks/block-spawner-code-write.sh, hooks/remind-delegate.sh), never by reading prose here.
    """
    agents = load_agents()

    # (c) Coverage - disk -> SSOT. Every agent that exists on disk must have a `role` in the map.
    on_disk = sorted(p.stem for p in AGENTS_DIR.glob("*.md")) if AGENTS_DIR.exists() else []
    for name in on_disk:
        if agents.get(name, {}).get("role") is None:
            findings.append(
                f"[agent-role] agents/{name}.md exists on disk but has no `role` in "
                f"skill_tool_deps.json's `agents` map"
            )

    for name in sorted(agents):
        entry = agents[name]
        role = entry.get("role")
        if role is None:
            continue  # role-less on-disk agents are flagged by the coverage pass above
        if role not in VALID_AGENT_ROLE:
            findings.append(
                f"[agent-role] '{name}' has invalid role '{role}' (not in {sorted(VALID_AGENT_ROLE)})"
            )
            continue


# Fenced ``` code blocks - the literal dispatch-prompt template a skill hands its agent. Scoping
# the [brief-fields] key search to these (not the whole SKILL.md prose) matches what the rule is
# actually checking: does the skill's OWN dispatch template emit this key, not merely mention it
# somewhere in surrounding explanation.
FENCE_BLOCK_RE = re.compile(r"```.*?```", re.S)


def agent_spawn_edges() -> dict[str, list[str]]:
    """Declared agent->agent dispatch edges, from `agents.<name>.spawns_agents`.

    A node-owner agent that re-briefs leaves of its own is the DISPATCHER of those leaves' briefs;
    the skill above it never writes them. Without this axis the whole agent->agent tier is invisible
    to [brief-fields] - a required key travelling only that tier is checked by nothing at all."""
    return {
        name: list(entry["spawns_agents"])
        for name, entry in load_agents().items()
        if isinstance(entry, dict) and entry.get("spawns_agents")
    }


def _brief_required(agents: dict, agent_name: str) -> list[str]:
    return ((agents.get(agent_name) or {}).get("brief") or {}).get("required") or []


def _dispatch_fences(body: str | None) -> str:
    return "\n".join(m.group(0) for m in FENCE_BLOCK_RE.finditer(body or ""))


def check_brief_fields(warn_only_findings: list[str]) -> None:
    """12. [brief-fields] - WARN-ONLY, PERMANENTLY (see module docstring). For every dispatch edge,
    report any key in `agents.<agent>.brief.required` that never appears inside the DISPATCHER's own
    dispatch fences. Never gates --strict/ORCH_STRICT, no matter how many findings - this is a
    permanent diagnostic, not a migration-window rule (contrast rules 9-10).

    Two edge tiers, because a brief is written by whoever actually fills it:

      skill -> agent   `orchestration.<skill>.spawns_agents`, MINUS every agent that a node owner
                       in that same list dispatches. That field is a REACHABILITY set (it feeds the
                       generated ORCHESTRATION-MAP), so a leaf sitting under a node owner appears
                       there even though the skill never writes that leaf's brief. Charging the
                       skill for it produces a finding no edit to the skill can ever clear.
      agent -> agent   `agents.<dispatcher>.spawns_agents` - the tier where a node owner's own
                       leaf briefs live, checked against the node owner's body fences."""
    orch = load_orch()
    agents = load_agents()
    edges = agent_spawn_edges()

    for skill_name in sorted(orch):
        spawns_agents = (orch[skill_name] or {}).get("spawns_agents") or []
        if not spawns_agents:
            continue
        delegated = {leaf for a in spawns_agents for leaf in edges.get(a, ())}
        fences = _dispatch_fences(skill_body(skill_name))
        for agent_name in spawns_agents:
            if agent_name in delegated:
                continue  # a node owner in this same list writes that brief - checked below
            for key in _brief_required(agents, agent_name):
                if key not in fences:
                    warn_only_findings.append(
                        f"[brief-fields] '{skill_name}' dispatches '{agent_name}' but its "
                        f"dispatch fences never emit required key '{key}' "
                        f"(agents.{agent_name}.brief.required)"
                    )

    for dispatcher in sorted(edges):
        body = agent_body(dispatcher)
        if body is None:
            warn_only_findings.append(
                f"[brief-fields] '{dispatcher}' declares spawns_agents in the SSOT but "
                f"agents/{dispatcher}.md does not exist"
            )
            continue
        fences = _dispatch_fences(body)
        for agent_name in edges[dispatcher]:
            for key in _brief_required(agents, agent_name):
                if key not in fences:
                    warn_only_findings.append(
                        f"[brief-fields] agent '{dispatcher}' dispatches '{agent_name}' but its "
                        f"dispatch fences never emit required key '{key}' "
                        f"(agents.{agent_name}.brief.required)"
                    )


# --- [definition-pointer] (rule 20) ------------------------------------------------------------
#
# A runtime file may not send its reader to a SKILL.md or an agents/<name>.md.
#
# A skill is something you INVOKE. An agent is something you LAUNCH. Neither is something you READ.
# Telling a reader to open one of those files hands it the text without the act: it now holds
# instructions addressed to whoever actually runs them, and it still has not dispatched anything.
# The instruction it needed was one word - invoke, or launch.
#
# Pointing at instruction MATERIAL is the opposite case and stays correct: `snippets/`, `docs/` and
# a skill's own `references/` exist to be read, and a skill or agent that tells you to read one is
# making that content part of itself.
#
# Naming an agent or skill is always fine - `dispatch odoo-coder`, `invoke odoo-instance`. What this
# bans is the PATH to its definition file.

# The prefix is OPTIONAL on both halves. Writing `odoo-coder.md` or `odoo-intake/SKILL.md` without
# `agents/` or `skills/` is the same instruction as the full path, and an earlier revision of this
# rule matched only the full form - so three separate sweeps had to find the bare variants by
# reading, and one was reverted because a test pinned it. A guard narrower than the defect is how
# the defect comes back wearing different spelling.
#
# NOT matched, deliberately: a standalone `SKILL.md` inside a skill's own `references/` file. That
# names the parent the reader already holds (it got there by invoking that skill), so it is an
# internal cross-reference, not a pointer at someone else's definition.
@lru_cache(maxsize=1)
def _definition_file_re() -> re.Pattern[str]:
    agent_names = "|".join(re.escape(n) for n in sorted(load_agents()))
    return re.compile(
        r"(?:plugins/odoo-ai-agents/)?"
        r"(agents/[a-z0-9-]+\.md"
        rf"|(?<![-\w/])(?:{agent_names})\.md"
        r"|(?:skills/)?[a-z0-9-]+/SKILL\.md)"
    )


def _runtime_md_files() -> list[Path]:
    """Every .md a runtime actor reads while working. `docs/` is excluded: it is authoring and
    reference material for whoever EDITS this plugin, and may cite any file it needs."""
    out: list[Path] = []
    for base in (SKILLS_DIR, AGENTS_DIR, SNIPPETS_DIR):
        if base.exists():
            out += sorted(p for p in base.rglob("*.md") if p.is_file())
    return out


def check_definition_pointers(findings: list[str]) -> None:
    """20. [definition-pointer] - STRICT. No runtime file points at a SKILL.md or an
    agents/<name>.md: a skill is invoked and an agent is launched, neither is read."""
    for path in _runtime_md_files():
        rel = path.relative_to(PLUGIN_ROOT).as_posix()
        text = path.read_text(encoding="utf-8")
        for match in _definition_file_re().finditer(text):
            target = match.group(1)
            if rel.endswith(target):
                continue  # a file naming itself is not a pointer
            line = text[: match.start()].count("\n") + 1
            findings.append(
                f"[definition-pointer] {rel}:{line} points a runtime reader at '{target}'. "
                f"A skill is INVOKED and an agent is LAUNCHED - neither is READ, so opening that "
                f"file yields instructions meant for whoever runs them and dispatches nothing. Say "
                f"invoke/launch and name it, or state the fact the reader needs. Pointing at "
                f"instruction material (snippets/, docs/, a skill's own references/) stays fine"
            )


H2_RE = re.compile(r"^##\s+(.*)$", re.M)

# R0-branch attribution: any citation proving the instruction states WHICH branch it belongs to
# (move 1 no-capability / move 2 launch-tool parameter present / move 3 no parameter), or a pointer
# to the R0 SSOT itself. `run_in_background` alone is deliberately ABSENT from this alternation:
# `Bash` has an identically named flag, so the bare token proves nothing about an R0 branch.
R0_BRANCH_CITE_RE = re.compile(
    r"\bR0\b|move\s*[123]\b|NEEDS_NEXT|nesting cap|"
    r"spawner-completion-contract\.md",
    re.I,
)

# Reuses a lookback-negation convention
# above (module-level NEGATION_RE) so "do not poll" / "never sleep" are never flagged as if they
# were positive instructions to poll/sleep.


# --- [card-budget] (rule 13, M9) --------------------------------------------------------------

CARD_BUDGET_GRANDFATHER_FILE = REPO_ROOT / "tests" / "fixtures" / "card_budget_grandfather.json"
CARD_BUDGET_DEFAULT_CAP = 4096
CARD_BUDGET_MIN_CITERS = 3


def _card_budget_candidates() -> list[Path]:
    """Every `snippets/*.md` + `skills/_shared/*.md` file - the shared-contract corpus a hot cold
    context might load repeatedly - PLUS every path carrying an explicit budget entry in the
    grandfather file, wherever it lives.

    The >=3-citer count is a DISCOVERY heuristic for "this shared file is hot"; an explicit budget
    entry is a DECLARATION of the same fact, so it is an entry ticket in its own right. That second
    door is the only way in for a hot contract the heuristic structurally cannot see - notably a
    top-level `skills/<name>/SKILL.md` runtime contract, whose basename `SKILL.md` is shared by
    every skill and so makes any basename-keyed citer count meaningless."""
    files = list(SNIPPETS_DIR.glob("*.md"))
    if SHARED_DIR.exists():
        files += list(SHARED_DIR.glob("*.md"))
    files += [
        p for p in (PLUGIN_ROOT / rel for rel in _load_card_budget_grandfather()) if p.is_file()
    ]
    return sorted(set(files))


def _consumer_bodies() -> dict[Path, str]:
    """Every `skills/*/SKILL.md` + `agents/*.md` body, read once and reused for every candidate's
    citer count (avoids an O(candidates x consumers) re-read of the same ~130 files)."""
    files = list(SKILLS_DIR.rglob("SKILL.md"))
    if AGENTS_DIR.exists():
        files += list(AGENTS_DIR.glob("*.md"))
    return {f: f.read_text(encoding="utf-8") for f in files}


def _load_card_budget_grandfather() -> dict[str, int]:
    if not CARD_BUDGET_GRANDFATHER_FILE.is_file():
        return {}
    data = json.loads(CARD_BUDGET_GRANDFATHER_FILE.read_text(encoding="utf-8"))
    return dict(data.get("budgets", {}))


def check_card_budget(findings: list[str]) -> None:
    """13. [card-budget] - see module docstring. Data-driven, two ways a file qualifies:
    (a) it carries an explicit grandfather entry - the declaration IS the qualification, and its
    budget is that entry; or (b) >=3 distinct skills+agents cite its basename, and its budget is
    the default cap. Fires only on a size that exceeds that budget."""
    bodies = _consumer_bodies()
    grandfather = _load_card_budget_grandfather()
    for cand in sorted(_card_budget_candidates()):
        relpath = str(cand.relative_to(PLUGIN_ROOT))
        if relpath in grandfather:
            budget = grandfather[relpath]
            why = "declared hot contract - explicit budget entry"
        else:
            citers = sum(1 for text in bodies.values() if cand.name in text)
            if citers < CARD_BUDGET_MIN_CITERS:
                continue
            budget = CARD_BUDGET_DEFAULT_CAP
            why = (
                f"cited by {citers} skills/agents, >= the {CARD_BUDGET_MIN_CITERS}-citer threshold"
            )
        size = cand.stat().st_size
        if size > budget:
            findings.append(
                f"[card-budget] '{relpath}' is {size}B, over its budget of {budget}B "
                f"({why}) - grow it only with a deliberate grandfather-file bump, never silently"
            )
        elif relpath in grandfather and size < budget:
            findings.append(
                f"[card-budget] '{relpath}' is {size}B, under its recorded budget of {budget}B - "
                f"lower the entry to the real size (make sync-budgets)"
            )


# --- [agent-body] (rule 21) and the budget sync -------------------------------------------------

AGENT_BODY_RECORD_FILE = REPO_ROOT / "tests" / "fixtures" / "agent_body_budget.json"
AGENT_BODY_MAX_LINES = 200
# 200 lines at about 60 bytes a line. The bodies at or under 200 lines average near that; a body
# with far longer lines (one is about 100 lines and 15 KB) is over this ceiling at any line count.
AGENT_BODY_MAX_BYTES = 12_000


def agent_body_figures(agent_files: list[Path], base: Path) -> dict[str, tuple[int, int]]:
    """{path relative to `base`: (lines, bytes)} of each agent body - the text after the
    frontmatter fence."""
    figures: dict[str, tuple[int, int]] = {}
    for path in agent_files:
        text = path.read_text(encoding="utf-8")
        match = re.match(r"---\r?\n.*?\r?\n---[ \t]*\r?\n", text, re.S)
        body = text[match.end():] if match else text
        figures[path.relative_to(base).as_posix()] = (
            len(body.splitlines()), len(body.encode("utf-8")))
    return figures


_DIMENSIONS = (("lines", AGENT_BODY_MAX_LINES), ("bytes", AGENT_BODY_MAX_BYTES))


def _over_dimensions(figure: tuple[int, int]) -> dict[str, int]:
    """{dimension: figure} for each dimension of `figure` above its limit."""
    return {name: figure[k] for k, (name, limit) in enumerate(_DIMENSIONS) if figure[k] > limit}


def _agent_body_over(figure: tuple[int, int]) -> bool:
    return bool(_over_dimensions(figure))


def _load_agent_body_record(record_file: Path) -> dict[str, dict[str, int]]:
    """{agent path: {dimension: recorded figure}}; an entry holds only the dimensions that were
    above their limit when it was recorded."""
    if not record_file.is_file():
        return {}
    data = json.loads(record_file.read_text(encoding="utf-8"))
    return {k: {d: int(v[d]) for d in ("lines", "bytes") if d in v}
            for k, v in data.get("agents", {}).items()}


def agent_body_findings(
    figures: dict[str, tuple[int, int]], record: dict[str, dict[str, int]]
) -> list[str]:
    """An agent body stays within AGENT_BODY_MAX_LINES lines and AGENT_BODY_MAX_BYTES bytes. Only
    a dimension above its limit is recorded; its recorded figure equals the real figure and never
    rises. A dimension within its limit is free to move while it stays within it. An agent whose
    dimensions both fit has no record."""
    limits = f"{AGENT_BODY_MAX_LINES} lines / {AGENT_BODY_MAX_BYTES} bytes"
    found: list[str] = []
    for rel in sorted(set(figures) | set(record)):
        if rel not in figures:
            found.append(f"[agent-body] '{rel}' is recorded but is not an agent file - drop the entry")
            continue
        over = _over_dimensions(figures[rel])
        rec = record.get(rel, {})
        for name, size in over.items():
            if name not in rec:
                found.append(
                    f"[agent-body] '{rel}' body is {size} {name}, over the {limits} limit and not "
                    f"recorded for {name} - shrink it")
            elif size > rec[name]:
                found.append(
                    f"[agent-body] '{rel}' body is {size} {name}, above its recorded {rec[name]} - "
                    f"a recorded figure only goes down")
            elif size < rec[name]:
                found.append(
                    f"[agent-body] '{rel}' body is {size} {name}, below its recorded {rec[name]} - "
                    f"lower the record (make sync-budgets)")
        for name in rec:
            if name not in over:
                found.append(
                    f"[agent-body] '{rel}' body is within the {name} limit - drop its recorded "
                    f"{name} (make sync-budgets)")
    return found


def check_agent_body(findings: list[str]) -> None:
    """21. [agent-body] - see agent_body_findings."""
    figures = agent_body_figures(sorted(REPO_ROOT.glob("plugins/*/agents/*.md")), REPO_ROOT)
    findings.extend(agent_body_findings(figures, _load_agent_body_record(AGENT_BODY_RECORD_FILE)))


# --- [agent-effort] (rule 22) ---------------------------------------------------------------------

VALID_AGENT_EFFORT = ("low", "medium", "high", "xhigh")


def agent_effort_findings(agent_files: list[Path], base: Path) -> list[str]:
    """An agent definition may declare `effort:` in its frontmatter; the value is one of
    VALID_AGENT_EFFORT. `max` is never a definition's default, so it is refused with the rest."""
    found: list[str] = []
    for path in agent_files:
        text = path.read_text(encoding="utf-8")
        match = re.match(r"---\r?\n(.*?)\r?\n---[ \t]*\r?\n", text, re.S)
        if not match:
            continue
        for line in match.group(1).splitlines():
            m = re.match(r"effort:[ \t]*(.*?)[ \t]*$", line)
            if m:
                value = m.group(1).strip("'\"")
                if value not in VALID_AGENT_EFFORT:
                    rel = path.relative_to(base).as_posix()
                    found.append(
                        f"[agent-effort] '{rel}' declares effort '{value}' (not in "
                        f"{list(VALID_AGENT_EFFORT)}) - an agent never defaults to max")
    return found


def check_agent_effort(findings: list[str]) -> None:
    """22. [agent-effort] - see agent_effort_findings."""
    findings.extend(agent_effort_findings(
        sorted(REPO_ROOT.glob("plugins/*/agents/*.md")), REPO_ROOT))


# --- [skill-model] (rule 23) ----------------------------------------------------------------------


def skill_model_findings(skill_files: list[Path], base: Path) -> list[str]:
    """A skill's frontmatter never declares `model:`."""
    found: list[str] = []
    for path in skill_files:
        text = path.read_text(encoding="utf-8")
        match = re.match(r"---\r?\n(.*?)\r?\n---[ \t]*\r?\n", text, re.S)
        if not match:
            continue
        if any(re.match(r"model[ \t]*:", line) for line in match.group(1).splitlines()):
            rel = path.relative_to(base).as_posix()
            found.append(f"[skill-model] '{rel}' declares `model:` in its frontmatter - "
                         "a skill carries no model")
    return found


def check_skill_model(findings: list[str]) -> None:
    """23. [skill-model] - see skill_model_findings."""
    findings.extend(skill_model_findings(
        sorted(REPO_ROOT.glob("plugins/*/skills/*/SKILL.md")), REPO_ROOT))


def sync_budgets(
    card_file: Path, plugin_root: Path, record_file: Path, agent_files: list[Path], base: Path
) -> tuple[list[str], list[str]]:
    """Bring every recorded figure down to the real size; never raise one. Returns (changes,
    refusals). A card entry whose file grew, an agent over the limit that is not recorded or
    whose figure grew, and a path that no longer exists are refused and left as they are."""
    changes: list[str] = []
    refusals: list[str] = []

    if card_file.is_file():
        data = json.loads(card_file.read_text(encoding="utf-8"))
        budgets = data.get("budgets", {})
        for rel in list(budgets):
            path = plugin_root / rel
            if not path.is_file():
                refusals.append(f"{rel}: file is missing, entry kept")
                continue
            size = path.stat().st_size
            if size < budgets[rel]:
                changes.append(f"{rel}: {budgets[rel]} -> {size}")
                budgets[rel] = size
            elif size > budgets[rel]:
                refusals.append(f"{rel}: is {size}B, over its budget of {budgets[rel]}B, not raised")
        if changes:
            card_file.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    figures = agent_body_figures(agent_files, base)
    record = _load_agent_body_record(record_file)
    new_record: dict[str, dict[str, int]] = {}
    for rel, figure in sorted(figures.items()):
        over = _over_dimensions(figure)
        old = record.get(rel, {})
        kept: dict[str, int] = {}
        for name, size in over.items():
            if name not in old:
                refusals.append(f"{rel}: body is {size} {name}, over the limit and not recorded, "
                                f"not added")
            elif size > old[name]:
                refusals.append(f"{rel}: body is {size} {name}, above its record of {old[name]}, "
                                f"not raised")
                kept[name] = old[name]
            else:
                if size < old[name]:
                    changes.append(f"{rel}: {name} {old[name]} -> {size}")
                kept[name] = size
        for name in old:
            if name not in over:
                changes.append(f"{rel}: {name} left the agent record")
        if kept:
            new_record[rel] = kept
    for rel, old in record.items():
        if rel not in figures:
            refusals.append(f"{rel}: not an agent file, entry kept")
            new_record[rel] = old
    if new_record != record:
        out = {"agents": dict(sorted(new_record.items()))}
        record_file.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    return changes, refusals


# --- [ref-scope] (rule 14, M9) ----------------------------------------------------------------

# A real relative path (>=1 '/' before the final segment), optionally prefixed by the plugin-root
# token - deliberately excludes a bare `SKILL.md`/`file.md` mention, which would collide every
# skill's own same-named file with an unrelated oversize one.
LARGE_FILE_CITE_RE = re.compile(
    r"(?:\$\{CLAUDE_PLUGIN_ROOT\}/)?([A-Za-z0-9_-]+(?:/[A-Za-z0-9_.-]+)+\.md)"
)
LARGE_FILE_THRESHOLD = 20480
SECTION_ANCHOR_CHARS = "§"
REF_SCOPE_WINDOW = 150


def check_ref_scope_citation_anchor(warn_only_findings: list[str]) -> None:
    """14. [ref-scope] - WARN-ONLY FOR ONE RELEASE (see module docstring rationale below).
    A SKILL.md/agents/*.md body citing another real file over the size threshold should carry a
    '§ <anchor>' within REF_SCOPE_WINDOW chars of the citation - a whole-file citation for one
    clause is exactly the X-64 pattern this half exists to catch.

    Ships warn-first: the mechanism is new (this wave) and the measured real-tree backlog (81
    findings across ~20 files, dominated by two non-wave-7 files - odoo-frontend-fidelity.md and
    visual-evidence-lifecycle-contract.md, neither named by the design as requiring an immediate
    sweep) is large enough that a hasty blanket anchor-add risks placing a MEANINGLESS anchor
    (worse than none - it would look precise without being precise) at sites this wave did not
    have time to individually verify. The three sites the design explicitly named (X-64:
    agents/odoo-coder.md citing skills/odoo-instance/SKILL.md and skills/odoo-forward-port/SKILL.md;
    skills/odoo-coding/SKILL.md citing a snippet) are already anchored.
    Mirrors the exact precedent this file already sets for rules 9/10 (a new proximity-based rule
    with a real pre-existing backlog ships loud-but-inert, then flips to strict once the tree is
    swept clean)."""
    consumer_files = list(SKILLS_DIR.rglob("SKILL.md"))
    if AGENTS_DIR.exists():
        consumer_files += list(AGENTS_DIR.glob("*.md"))

    for f in consumer_files:
        text = f.read_text(encoding="utf-8")
        rel = f.relative_to(PLUGIN_ROOT)
        for m in LARGE_FILE_CITE_RE.finditer(text):
            cited_rel = m.group(1)
            candidate = PLUGIN_ROOT / cited_rel
            if not candidate.is_file():
                continue
            if candidate.resolve() == f.resolve():
                continue  # self-citation (a file's own header pointing at itself) is not a load
            size = candidate.stat().st_size
            if size <= LARGE_FILE_THRESHOLD:
                continue
            window = text[max(0, m.start() - REF_SCOPE_WINDOW): m.start() + REF_SCOPE_WINDOW]
            if SECTION_ANCHOR_CHARS not in window:
                line_no = text.count("\n", 0, m.start()) + 1
                warn_only_findings.append(
                    f"[ref-scope] {rel}:{line_no} cites '{cited_rel}' ({size}B, over the "
                    f"{LARGE_FILE_THRESHOLD}B threshold) with no '§ <anchor>' within "
                    f"{REF_SCOPE_WINDOW} chars"
                )


# --- [no-provenance] (rule 15, M10, X-50) -------------------------------------------------------

# PLUGIN-SELF provenance vocabulary. Three families, one union:
#   (a) the internal design tags - `(V-NN)` uses two-or-more digits so an Odoo version string
#       (e.g. "v8") can never collide, and `(Problem N)`;
#   (b) the changelog phrasing a rewrite leaves behind - `Replaces ` is deliberately CASE-SENSITIVE
#       (`(?-i:...)`) because the capitalized sentence-opener is the changelog shape, while a
#       lower-case mid-sentence "replaces" is ordinary prose ("v19 replaces the server flags");
#       `since 4.` / `new in 4.` require a following digit so they mean THIS plugin's 4.x line;
#   (c) issue/PR references - a bare `#\d+` is unusable (it collides with `ETHOS #10`, `Gate #1`,
#       a hex colour, a markdown anchor), so the reference must be QUALIFIED by issue/PR/ticket/
#       bug/GH vocabulary, plus the two bare provenance phrasings `see PR` / `tracked in`.
# `\bsee PR\b` needs its word boundary: without it, "See prose below" matches.
NO_PROVENANCE_RE = re.compile(
    r"\(V-\d{2,}[^)]*\)"
    r"|\(Problem \d+\)"
    r"|(?-i:\bReplaces\s)"
    r"|\bformerly\b"
    r"|\brenamed from\b"
    r"|\bwas previously\b"
    r"|\bas of version\b"
    r"|\bsince 4\.\d"
    r"|\bnew in 4\.\d"
    r"|\bdeprecated in fav(?:ou)?r of\b"
    r"|\blegacy\s"
    r"|\bno longer exists\b"
    r"|\bmoved here from\b"
    r"|\boriginally lived in\b"
    r"|\bconsolidated from\b"
    r"|\bsee PR\b"
    r"|\btracked in\b"
    r"|\b(?:issues?|PRs?|pull[- ]requests?|tickets?|bugs?|GH)\s*#\d+",
    re.I,
)

# THE DISCRIMINATOR every guard below approximates: RESIDUE narrates what THIS PLUGIN used to do
# (worthless to an executing agent, and free to delete - git already has it). OPERATIVE text tells
# the agent what to DO about something that still exists (a lease field the allocator still reads,
# a prospect's incumbent POS, an Odoo CSS era) -
# deleting that BREAKS a live consumer. Same vocabulary, opposite value; the guards split them.

# Guard 1 - ODOO DOMAIN version history is legitimate, load-bearing knowledge, never residue.
# An Odoo version anchor: a real Odoo major series (8..29 - a bare `v0.5` or `v3` is therefore NOT
# one), the series notation `17.0`, a `saas-` build, the explicit "Odoo version/series/era"
# phrasing the generated tool-surface blurb uses ("spanning every indexed Odoo version (legacy
# through latest)"), or a PARAMETERIZED series placeholder (`<src-series>`, "the target series") -
# a series named by ROLE instead of by number is still a series, and the forward-port /
# modules-upgrade corpus names them that way throughout.
ODOO_VERSION_ANCHOR_RE = re.compile(
    r"\bOdoo[\s-]*(?:[89]|1\d|2\d)\b"
    r"|\bOdoo[\s-]*(?:versions?|series|majors?|releases?|eras?)\b"
    r"|\bv(?:[89]|1\d|2\d)(?:\.\d)?\b"
    r"|\b(?:[89]|1\d|2\d)\.0\b"
    r"|\bsaas[-~]\d"
    r"|\b(?:src|tgt|source|target)[-\s]series\b",
    re.I,
)
# Guard 1b - Odoo FRAMEWORK-ERA idioms. "legacy `web.Widget`" / "legacy widgets" / "legacy AMD" /
# "legacy `oe_*` classes" name Odoo's own frontend eras; the adjective there is domain vocabulary,
# not self-history.
ODOO_ERA_IDIOM_RE = re.compile(
    r"\b(?:OWL|AMD|QWeb|QUnit|Hoot|SCSS|LESS|widgets?)\b|odoo\.define|web\.Widget|@api\."
    r"|\boe_[a-z*]",
    re.I,
)
# Guard 1c - INCUMBENT-SYSTEM vocabulary. In the sales/discovery corpus `legacy` names the
# PROSPECT's pre-Odoo system - their POS, their accounting package, the format their history has to
# be migrated out of. Recording that is the entire point of a discovery profile; it is the
# customer's history, never this plugin's.
INCUMBENT_SYSTEM_RE = re.compile(
    r"\bcurrent system\b"
    r"|\bdata migration\b"
    r"|\bincumbent\b"
    r"|\bspreadsheets?\b"
    r"|\bExcel\b"
    r"|\bPOS\b"
    r"|\bERP\b"
    r"|\baccounting (?:software|system|package|migration)\b",
    re.I,
)
# Guard 1d - CODE-UNDER-WORK evolution. `legacy` / `no longer exists` often describe the codebase
# the agent OPERATES ON, not this plugin: Odoo core absorbing a custom feature, or a rebase base
# whose design superseded the commit being replayed. Those are findings the agent MUST state.
# `core` is matched without a leading `\b` so `absorbing_core_feature` counts.
CODE_UNDER_WORK_RE = re.compile(
    r"\b(?:target|upstream|Odoo)[-\s]core\b"
    r"|(?<![A-Za-z0-9])core[ _-](?:features?|modules?|mechanisms?|APIs?|computes?|fields?|behaviou?rs?)\b"
    r"|\bcore absorbed\b"
    r"|\bbase (?:HEAD|branch|tip|design|idioms?)\b",
    re.I,
)
DOMAIN_ANCHOR_RES = (
    ODOO_VERSION_ANCHOR_RE,
    ODOO_ERA_IDIOM_RE,
    INCUMBENT_SYSTEM_RE,
    CODE_UNDER_WORK_RE,
)
# Guard 1e - DEFINED-TERM anaphora. A document that DEFINES a legacy ERA in a heading carrying an
# Odoo version anchor (`## Legacy v8-v14 workflow`) uses a later bare `legacy` as a back-reference
# to that defined term ("same as the legacy Round 5"), not as a claim about its own past. Only the
# bare `legacy` token is anaphoric this way - every other alternative still fires in such a file.
LEGACY_ERA_HEADING_RE = re.compile(r"^#{1,6} +.*\blegacy\b.*$", re.I | re.M)
# Guard 3 - OPERATIVE BACK-COMPAT. A back-compat instruction has a LIVE consumer (the allocator
# still reads `owner.session_id`), so it
# is a rule, not a memoir - deleting it breaks the reader. Detected by the handling vocabulary such
# an instruction cannot be phrased without: an explicit back-compat/fallback label, or a verb
# applied TO the old shape ("is still read", "treats ... as", "skips the stop", "maps to").
# `fallback` must head a noun phrase ("as a fallback", "its `session_id` fallback") so an unrelated
# "there is no hard fallback locale" cannot launder a finding.
OPERATIVE_BACKCOMPAT_RE = re.compile(
    r"\bback[- ]?compat"
    r"|\bbackwards?[- ]compatib"
    r"|\b(?:as an?|its|the)\s+(?:\S+\s+){0,3}fallback\b"
    r"|\bfalls? back\b"
    r"|\bread (?:only )?as\b"
    r"|\btreats?\b"
    r"|\btreated as\b"
    r"|\bskips?\b"
    r"|\bmaps? to\b"
    r"|\bstill (?:read|accepted|honou?red|supported|works?|valid|parsed|handled|fires|recogni\w+)\b",
    re.I,
)
# Which alternatives guard 3 may exempt: only vocabulary that CAN name a still-live old artifact.
# A pure provenance tag (`(V-34)`, `see PR #12`, `since 4.2`) can never BE an operative
# instruction, so nearby back-compat wording must never launder it.
BACKCOMPAT_ELIGIBLE_RE = re.compile(
    r"\blegacy\b"
    r"|\bno longer exists\b"
    r"|\bformerly\b"
    r"|\brenamed from\b"
    r"|\bwas previously\b"
    r"|\bdeprecated in fav",
    re.I,
)
# How far around a match to look for the domain signal. One sentence-ish on each side: wide enough
# that "renamed to `test_viin_pylint` at v17" is read as one statement, narrow enough that an
# unrelated version string three paragraphs away cannot launder a real finding.
PROVENANCE_DOMAIN_WINDOW = 160


def _match_window(text: str, start: int, end: int) -> str:
    return text[max(0, start - PROVENANCE_DOMAIN_WINDOW): end + PROVENANCE_DOMAIN_WINDOW]


def _is_domain_context(text: str, start: int, end: int) -> bool:
    """True if the match is talking about a domain OUTSIDE this plugin - Odoo's own version/era
    history, the prospect's incumbent system, or the codebase under work - not this plugin's past."""
    window = _match_window(text, start, end)
    return any(rx.search(window) for rx in DOMAIN_ANCHOR_RES)


def _is_operative_backcompat(text: str, start: int, end: int) -> bool:
    """True if the window reads as a LIVE handling instruction for an old-but-still-extant shape
    (guard 3) rather than a narration of what this plugin used to do."""
    return bool(OPERATIVE_BACKCOMPAT_RE.search(_match_window(text, start, end)))


def _defines_legacy_era(text: str) -> bool:
    """True if the file itself defines `legacy` as an Odoo ERA in a heading (guard 1e)."""
    return any(ODOO_VERSION_ANCHOR_RE.search(h) for h in LEGACY_ERA_HEADING_RE.findall(text))


def _inside_quoted_example(text: str, pos: int) -> bool:
    """True if `pos` sits inside a double-quoted span - a QUOTED EXAMPLE (a user utterance in a
    routing trigger list, a literal string), which is never the file asserting its own history.
    Parity is counted from the start of the enclosing blank-line-delimited block so a wrapped YAML
    `description:` or a multi-row trigger table is measured as one unit."""
    block_start = text.rfind("\n\n", 0, pos) + 2
    return text.count('"', block_start, pos) % 2 == 1


def check_no_provenance(findings: list[str]) -> None:
    """15. [no-provenance] - see module docstring. Agent-facing prose carries no PLUGIN-SELF
    changelog / issue-tracking provenance (`(V-34)`, `Replaces X`, `legacy <old name of ours>`,
    `see PR #12`, ...) - that history belongs in git, not in the per-invocation path. What passes:
    DOMAIN history (guards 1/1b/1c/1d), a legacy era the document itself defines (1e), a quoted
    example (2), and an OPERATIVE back-compat instruction about a shape that still exists (3)."""
    for f in agent_facing_files():
        text = f.read_text(encoding="utf-8")
        rel = f.relative_to(PLUGIN_ROOT)
        legacy_era_file = _defines_legacy_era(text)
        for m in NO_PROVENANCE_RE.finditer(text):
            token = m.group()
            if _is_domain_context(text, m.start(), m.end()):
                continue
            if _inside_quoted_example(text, m.start()):
                continue
            if BACKCOMPAT_ELIGIBLE_RE.search(token) and _is_operative_backcompat(text, m.start(), m.end()):
                continue
            if legacy_era_file and token.strip().lower() == "legacy":
                continue
            line_no = text.count("\n", 0, m.start()) + 1
            findings.append(f"[no-provenance] {rel}:{line_no}: {token!r}")


# --- [instance-truth] (rule 16) ---------------------------------------------------------------
#
# `instance_touching` is the one registry field the lint used to validate ONLY against its own
# derivation: `_derive_gate_tier` reads it, and rule 1d then asserts the stored tier equals what
# that derivation produced. A wrong input therefore produced a self-consistent wrong output and a
# green suite - a chat-only skill could declare `true`, derive `L2`, and stop every automatic run
# to authorize an irreversible act it never performs. This rule reads the SKILL.md body instead,
# so the registry can be CONTRADICTED.
#
# The generated `## MCP tools` region is cut out first. It is emitted from the tool surface, and
# its `cli_help` blurb names `odoo-bin` for skills that never touch an instance - a naive scan
# would read that as corroboration of exactly the false declarations this rule exists to catch.

GENERATED_TOOLS_RE = re.compile(
    r"<!-- BEGIN GENERATED TOOLS -->.*?<!-- END GENERATED TOOLS -->", re.S
)
# STRONG evidence: an ACT, not a mention. Either a lease/instance-driving call - an odoo-local tool
# (bare or with its `mcp__plugin_odoo-ai-agents_odoo-local__` prefix) or its allocator CLI fallback
# verb; you cannot acquire, release, park or adopt a lease you do not drive - or an active dispatch
# of the instance front door. Read-only tools (lease_list, instance_status, job_wait, ...) are not
# evidence: they observe an instance someone else may be driving.
INSTANCE_LEASE_CALL_RE = re.compile(
    r"allocator\.py\s+`?(?:acquire|release|park|adopt)\b"
    r"|(?<![\w-])(?:mcp__plugin_odoo-ai-agents_odoo-local__)?"
    r"(?:lease_(?:acquire|release|park|adopt)|instance_(?:build|serve))\b",
    re.I,
)
INSTANCE_FRONT_DOOR_RE = re.compile(r"`?odoo-instance(?:-ops)?`?", re.I)
# A dispatch verb (or the Skill-tool phrasing) near the front door. `Skill(` catches the
# `Skill(odoo-instance)` call form the coding corpus uses.
INSTANCE_DISPATCH_VERB_RE = re.compile(
    r"\b(dispatch(?:es|ing)?|invok(?:e|es|ing)|launch(?:es|ing)?|tell|re-invoke)\b"
    r"|Skill\(|via the Skill tool",
    re.I,
)
# Hand-off vocabulary. A line that ROUTES the instance need elsewhere is the opposite of driving
# one - it is the shape `odoo-qa-suite` uses (`NEEDS_NEXT -> odoo-instance`) and the shape every
# Out-of-Scope row uses, so a front-door mention on such a line is never evidence.
INSTANCE_ROUTE_AWAY_RE = re.compile(
    r"NEEDS_NEXT|routes? to|route to|Route instead|install first via|delegated via", re.I
)
INSTANCE_DISPATCH_WINDOW = 90
# WEAK evidence: corroboration only. Enough to CLEAR a `true` declaration (half a), never enough
# to CONTRADICT a `false` one (half b) - these tokens appear in briefs the skill forwards and in
# grounding prose, so they say a live instance is somewhere in the picture, not that this skill
# drives it.
INSTANCE_WEAK_TOKENS = (
    "INSTANCE_HANDLE",
    "instance-handle-contract.md",
    "odoo-bin",
    "--test-enable",
)


def _instance_evidence(body: str) -> tuple[list[str], list[str]]:
    """(strong, weak) instance evidence in a SKILL.md body, generated region already removed."""
    strong: list[str] = []
    for m in INSTANCE_LEASE_CALL_RE.finditer(body):
        if NEGATION_RE.search(body[max(0, m.start() - 60):m.start()]):
            continue
        strong.append(f"lease/instance call {m.group(0).strip()!r}")
    for m in INSTANCE_FRONT_DOOR_RE.finditer(body):
        lo = max(0, m.start() - INSTANCE_DISPATCH_WINDOW)
        if not INSTANCE_DISPATCH_VERB_RE.search(body[lo: m.end() + INSTANCE_DISPATCH_WINDOW]):
            continue
        if NEGATION_RE.search(body[lo:m.start()]):
            continue
        line_start = body.rfind("\n", 0, m.start()) + 1
        line_end = body.find("\n", m.end())
        line = body[line_start: line_end if line_end > 0 else len(body)]
        if INSTANCE_ROUTE_AWAY_RE.search(line):
            continue  # hands the instance need to someone else - not a drive
        strong.append(f"dispatches the instance front door: {' '.join(line.split())[:80]!r}")
    weak = [tok for tok in INSTANCE_WEAK_TOKENS if tok in body]
    return strong, weak


def check_instance_truth(findings: list[str], warn_only_findings: list[str]) -> None:
    """16. [instance-truth] - see the module docstring. Half (a) gates --strict; half (b) never
    does, for the reason printed with it."""
    orch = load_orch()
    for name in sorted(orch):
        body = skill_body(name)
        if body is None:
            continue  # coverage gap already reported by rule 1
        body = GENERATED_TOOLS_RE.sub("", body)
        strong, weak = _instance_evidence(body)
        declared = bool(orch[name].get("instance_touching"))

        if declared and not strong and not weak:
            findings.append(
                f"[instance-truth] '{name}' declares instance_touching=true but its SKILL.md shows "
                f"NO instance evidence outside the generated tools block - no lease/instance call, "
                f"no dispatch of odoo-instance/odoo-instance-ops, no odoo-bin, no INSTANCE_HANDLE. "
                f"That declaration derives default_gate_tier=L2, an ALWAYS-human gate no autonomy "
                f"dial can lower, for work the skill never performs. Set it to false (and re-derive "
                f"the tier) or make the skill's instance step explicit in its body."
            )
        if not declared and strong:
            warn_only_findings.append(
                f"[instance-truth] '{name}' declares instance_touching=false but its SKILL.md "
                f"shows it driving one: {'; '.join(strong[:3])}. The field is a FACT, not a tier "
                f"lever - but flipping it today would derive L2 and ADD a human gate the runtime "
                f"sheets deliberately hold at L1 (ephemeral, self-released instances), so this "
                f"half reports and never gates."
            )


# --- Fact tiering: the shared Odoo-version trigger (rules 17-18) --------------------------------
#
# ONE trigger, two deployments. It fires on a written-down Odoo version VALUE, which is the shape
# that drifts: the value ages out of true silently while the sentence around it still reads fine.
# Four alternatives, each requiring a MANDATORY prefix so a bare integer can never match:
#   `v17` / `v17.0`      - the prefixed literal
#   `Odoo 14` / `Odoo v14`
#   `version 12`
#   `standard_viindoo_17` / `odoo_8` - the series-SUFFIXED identifier form
#
# Both rules scan WHITESPACE-NORMALIZED prose units (see `_prose_units`), never raw lines: the
# defect this catches most often is a claim wrapped across two lines by a formatter, which every
# line-scoped scan in this repo has historically missed.
# `(?!0)` on every numeric alternative: Odoo has no major 0, so a `v0.7` token is a SERVER/tool
# version, not an Odoo one - measured as the only false-positive family this trigger produced on
# the corpus it was built against. The trailing `(?!\.?\d)(?!\w)` rejects a CONTINUING number
# (`v1.2.3` is a semver, not a series) while still matching a token that ends a sentence - an
# earlier `(?![\d.\w])` form silently missed every claim written as "... into v19."
VERSION_CLAIM_RE = re.compile(
    r"(?<![A-Za-z0-9_])[vV](?!0)\d{1,2}(?:\.\d{1,2})?(?!\.?\d)(?!\w)"
    r"|(?<![A-Za-z0-9_])Odoo\s+v?(?!0)\d{1,2}(?:\.\d{1,2})?(?!\.?\d)(?!\w)"
    r"|(?<![A-Za-z0-9_])version\s+(?!0)\d{1,2}(?:\.\d{1,2})?(?!\.?\d)(?!\w)"
    r"|(?<![A-Za-z0-9])[a-z][a-z0-9]*(?:_[a-z0-9]+)*_(?:[89]|[1-9][0-9])(?![\d\w])"
    # A BARE series - `18.0` with no `v`, no `Odoo `, no `version ` in front. This is how an
    # author writes it by hand ("in versions prior to 18.0"), and the plural `versions` breaks
    # the `version\s+\d` alternative above, so the most natural spelling was the one the rule
    # could not read. Two shapes are deliberately NOT claims and the lookarounds exclude both:
    # a path segment (`coding_guidelines/17.0/naming.md` - reporting it would force an author to
    # rename a real file to satisfy a lint) and a manifest `version` value (`17.0.1.0.0`).
    r"|(?<![A-Za-z0-9_./])(?:[89]|[1-9][0-9])\.0(?!\.\d)(?![\d/])"
)

# The files that ARE allowed to spell a boundary out - the SSOT rows every other file must point
# at instead of restating. Naming one of them inside the unit is exemption 2; BEING one is
# exemption 4.
BOUNDARY_SSOT_FILES = (
    "odoo-era-boundaries.md",
    "odoo-version-pivots.md",
    "odoo-build-facts.md",
    "odoo-frontend-fidelity.md",
    "odoo-ui-knowledge.md",
    # The odoo-bin memory/time resource-limit boundary (v8-v11 no in-Odoo cap vs v12+ setrlimit
    # clamp) is OWNED here - `snippets/odoo-bin-resource-limits.md` § The v12.0 enforcement
    # boundary is its only home, and `scripts/lib/resource_limits.sh` holds the numbers. It was
    # missing from this tuple, so a correct edit that pointed at its real owner still tripped the
    # rule and had nowhere legal to point: the row existed but no citer could reach it.
    "odoo-bin-resource-limits.md",
)

# NO range exemption. A version RANGE is a claim like any single value, however many majors it
# spans: a written support envelope ("every series v8-v19") freezes its floor and ceiling, and goes
# silently false the day another series is indexed. Say "every indexed series", or resolve the
# envelope at runtime (`list_available_versions`).

# A prose unit starts here: a markdown bullet, an ordered-list item, a heading, a table row, or a
# fence. Everything else is a continuation of the unit above it, which is what rejoins a wrapped
# claim before the trigger ever sees it.
_UNIT_START_RE = re.compile(r"^\s*(?:[-*+]\s|\d+[.)]\s|#{1,6}\s|\||```|<!--)")
_UNIT_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\s*\|\s*|\s*(?:\u2192|->)\s*")


def _prose_units(text: str) -> list[tuple[str, set[int]]]:
    """Whitespace-normalized prose units paired with the 1-based source lines each came from.

    A unit is a sentence, a table cell, a bullet, or a heading - NEVER a raw line. Wrapped lines
    are rejoined first, so a claim split across two lines is scanned as one string. The line set
    is what lets a diff-scoped caller ask "did this change touch this unit" without ever falling
    back to line adjacency."""
    chunks: list[tuple[list[str], set[int]]] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            chunks.append(([], set()))          # blank line ends the current unit
            continue
        if not chunks or _UNIT_START_RE.match(line) or not chunks[-1][0]:
            chunks.append(([line], {lineno}))
        else:
            chunks[-1][0].append(line)
            chunks[-1][1].add(lineno)
    units: list[tuple[str, set[int]]] = []
    for lines, linenos in chunks:
        if not lines:
            continue
        flat = re.sub(r"\s+", " ", " ".join(lines)).strip()
        for part in _UNIT_SPLIT_RE.split(flat):
            part = part.strip()
            if part:
                units.append((part, linenos))
    return units


def _file_units(path: Path) -> list[tuple[str, set[int]]]:
    """Prose units for a file, choosing the split by FORMAT rather than assuming prose.

    A `.json` SSOT is record-structured: one line is one record, so a per-line unit keeps line
    attribution exact and stops one record's tool-call shape from exempting a neighbour's frozen
    claim (measured: it did, and it cost two of the seven known defects).
    False negative: a JSON string value pretty-printed across several lines is split at the wrap."""
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".json":
        return [
            (re.sub(r"\s+", " ", line).strip(), {n})
            for n, line in enumerate(text.splitlines(), start=1)
            if line.strip()
        ]
    return _prose_units(text)


def _osm_tool_names() -> tuple[str, ...]:
    """The live MCP tool names, read from the surface SSOT - never a hardcoded list, so a tool
    added to the server becomes an exempting call shape with no edit here."""
    if not SURFACE_FILE.is_file():
        return ()
    data = json.loads(SURFACE_FILE.read_text(encoding="utf-8"))
    return tuple(t["name"] for t in data.get("tools", []) if t.get("name"))


def _names_a_resolution_call(unit: str, tool_names: tuple[str, ...]) -> bool:
    """Exemption 1: the unit carries an OSM tool CALL SHAPE (`cli_help(`), i.e. it hands the
    reader the resolution instead of the frozen answer. A bare tool mention does not count."""
    return any(re.search(rf"\b{re.escape(n)}\s*\(", unit) for n in tool_names)


# The citation SPAN of a boundary-SSOT pointer: its path, its filename, and a trailing `§ anchor`
# naming the row. The anchor may legitimately carry a version (`§ check_access from v18`) - that
# value IS the pointer, not a restatement - so exemption 2 must read the unit with this span
# removed rather than silencing the unit whole. The anchor run stops at a hyphen on purpose: in
# "`odoo-version-pivots.md` § XML views - also known as tree in Odoo 17" the clause AFTER the dash
# is prose, and swallowing it would re-hide the copy this was written to expose.
_SSOT_CITATION_RE = re.compile(
    r"[^\s`]*(?:" + "|".join(re.escape(n) for n in BOUNDARY_SSOT_FILES) + r")`?"
    r"(?:\s*(?:\u00a7|#)\s*(?:[\w.'\"]+\s+){0,7}[\w.'\"]+)?"
)


def _points_at_boundary_ssot(unit: str) -> bool:
    """Exemption 2: the unit routes the reader to the row that owns the boundary."""
    return any(name in unit for name in BOUNDARY_SSOT_FILES)


def _strip_ssot_citations(unit: str) -> str:
    """`unit` with every boundary-SSOT citation span removed, leaving only its own prose."""
    return _SSOT_CITATION_RE.sub(" ", unit)


# A brief-template SLOT the CALLER fills at dispatch time (`ODOO_VERSION: <e.g. 17.0>`). The value
# inside is an illustration of the shape, never a boundary this file asserts, and the templates
# carry these by the dozen - reporting them would make every future template edit noisy.
_PLACEHOLDER_RE = re.compile(r"<[^<>\n]{0,80}>")
# `_prose_units` splits on sentence boundaries and the `.` in `<e.g. 17.0>` IS one, so a slot can
# reach the trigger with its opening bracket left behind in the previous unit. Text that closes a
# bracket it never opened was inside one.
_ORPHAN_SLOT_RE = re.compile(r"\A[^<>\n]{0,80}>")
# A keyword-argument LITERAL (`odoo_version='17.0'`) illustrates the shape of a call, the same way
# a slot does. It needs its own span because rule 17 scans generated prose with the resolution-call
# exemption deliberately OFF: all 38 generated `## MCP tools` blocks carry this line verbatim from
# the JSON SSOT, so without this the rule would gate CI on a sentence no skill author can edit.
_CALL_ARG_LITERAL_RE = re.compile(r"(?<![\w])[a-z_][a-z0-9_]*\s*=\s*(['\"])[^'\"\n]{0,40}\1")


def _placeholder_spans(text: str) -> list[tuple[int, int]]:
    """Character spans of `text` that illustrate a shape rather than assert a boundary."""
    spans = [m.span() for m in _PLACEHOLDER_RE.finditer(text)]
    spans += [m.span() for m in _ORPHAN_SLOT_RE.finditer(text)]
    spans += [m.span() for m in _CALL_ARG_LITERAL_RE.finditer(text)]
    return spans


def _claim_matches(text: str) -> list[str]:
    """Version tokens in `text`, minus any sitting inside a caller-filled template slot."""
    slots = _placeholder_spans(text)
    return [
        m.group(0)
        for m in VERSION_CLAIM_RE.finditer(text)
        if not any(start <= m.start() and m.end() <= end for start, end in slots)
    ]


def _version_claim_hits(
    unit: str,
    tool_names: tuple[str, ...],
    *,
    allow_call_exemption: bool = True,
) -> list[str]:
    """The matched version tokens in `unit`, or [] when any exemption applies."""
    hits = _claim_matches(unit)
    if not hits:
        return []
    if allow_call_exemption and _names_a_resolution_call(unit, tool_names):
        return []
    if _points_at_boundary_ssot(unit):
        # Exemption 2 covers the POINTER, never a restatement standing beside it. A unit that
        # does BOTH - spells the value AND cites its owner - was the shape the blanket form
        # blessed, and it is the worst one to miss: the closer prose gets to correct SSOT
        # discipline, the more invisible its drift becomes. Re-scan with the citation removed.
        hits = _claim_matches(_strip_ssot_citations(unit))
    return hits


# --- 17. [gen-prose] ---------------------------------------------------------------------------

def _load_gen_surface():
    """Import the generator module by path so this lint reads the SAME code `make gen` runs."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("gen_surface_for_gen_prose", GEN_SURFACE_FILE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _rendered_generator_outputs(module) -> dict[str, str]:
    """Every `gen_*` entry point's RETURNED text, keyed by a caller label.

    Data-driven: the argument for each parameter is resolved BY PARAMETER NAME, so a future
    `gen_*` function is scanned automatically instead of needing a line here."""
    import inspect

    module._load_skill_tool_deps()
    surface = module.load_surface()
    rendered: dict[str, str] = {}
    for name, fn in sorted(vars(module).items()):
        if not name.startswith("gen_") or not callable(fn):
            continue
        params = inspect.signature(fn).parameters
        required = [
            p.name for p in params.values()
            if p.default is inspect.Parameter.empty
            and p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)
        ]
        if required == ["surface"]:
            rendered[f"{name}()"] = fn(surface)
        elif required == ["orch"]:
            rendered[f"{name}()"] = fn(module.ORCHESTRATION)
        elif required == ["skill_name", "surface"]:
            for skill in sorted(module.SKILL_TO_TOOLS):
                rendered[f"{name}({skill})"] = fn(skill, surface)
        else:
            rendered[f"{name}:UNRENDERED"] = ""
    return rendered


def check_gen_prose(findings: list[str]) -> None:
    """17. [gen-prose] - LIVE and enforcing. Runs the version trigger over the generator's
    RENDERED OUTPUT, not over its Python source.

    Why the rendered output: the version facts a generator emits reach an agent through
    `docs/reference/ORCHESTRATION-MAP.md` and the IDE snippets, and no content rule in this file
    globs `.py`. Scanning the source instead would need a `.py` prose parser and a new allowlist;
    scanning the output catches the same literal, catches it wherever a future helper moves it,
    and needs no per-function registration.

    Exemptions 2 and 4 only. Exemption 1 (an OSM call shape in the same unit) is deliberately
    NOT granted here: a generated map is not a place to resolve a version at runtime, so a call
    shape beside a version literal there is still a frozen claim.

    False negative it still misses: a version fact spelled with no numeral at all ("the release
    before OWL became the default path"), and any generator text not returned by a `gen_*` entry
    point (a value written straight to disk by `main()` would not be seen)."""
    try:
        module = _load_gen_surface()
        rendered = _rendered_generator_outputs(module)
    except Exception as exc:  # a lint that cannot run must never report green
        findings.append(
            f"[gen-prose] could not render the generator output to scan it ({exc!r}) - the rule "
            f"is inert until this is fixed"
        )
        return
    tool_names = _osm_tool_names()
    for label, text in sorted(rendered.items()):
        if label.endswith(":UNRENDERED"):
            findings.append(
                f"[gen-prose] '{label.split(':')[0]}' has an argument shape this rule cannot "
                f"supply, so its output is NOT scanned - teach _rendered_generator_outputs() its "
                f"parameter names rather than leaving it unscanned"
            )
            continue
        for unit, _lines in _prose_units(text):
            hits = _version_claim_hits(unit, tool_names, allow_call_exemption=False)
            if hits:
                findings.append(
                    f"[gen-prose] {label} emits a hardcoded Odoo version claim {sorted(set(hits))}"
                    f": {unit[:160]!r} - delete it and point at the boundary row that owns it"
                )


# --- 18. [version-claim] -----------------------------------------------------------------------

VERSION_CLAIM_DIFF_BASE_ENV = "VERSION_CLAIM_BASE"
VERSION_CLAIM_BASE_CANDIDATES = ("origin/master", "master", "origin/main", "main")


def _git(*args: str) -> str | None:
    import subprocess

    try:
        out = subprocess.run(
            ["git", "-C", str(REPO_ROOT), *args],
            capture_output=True, text=True, timeout=60, check=False,
        )
    except (OSError, ValueError):
        return None
    return out.stdout if out.returncode == 0 else None


def _merge_base() -> str | None:
    """The commit this change branched from, or None when it cannot be resolved.

    None is the ADVISORY trigger, never a pass and never a failure: a shallow checkout
    (`fetch-depth: 1`), a fork with no upstream ref, or a detached local tree all land here, and
    a lint that hard-failed on them would be unrunnable exactly where it is most needed. CI must
    check out with `fetch-depth: 0` for this to resolve - see .github/workflows/validate.yml."""
    for base in (os.environ.get(VERSION_CLAIM_DIFF_BASE_ENV), *VERSION_CLAIM_BASE_CANDIDATES):
        if not base:
            continue
        if _git("rev-parse", "--verify", "--quiet", f"{base}^{{commit}}") is None:
            continue
        out = _git("merge-base", base, "HEAD")
        if out and out.strip():
            return out.strip()
    return None


_HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


def _added_lines_since(base: str) -> dict[str, set[int]]:
    """{repo-relative path: set of line numbers this change ADDED}, from a zero-context diff.

    ONE COORDINATE SYSTEM, and it is the WORKING TREE - because the working-tree file is what
    every caller reads back when it maps a line number to the prose at that line. `git diff
    <base>` (base -> working tree) already spans BOTH the committed branch work and the
    uncommitted edits, so nothing needs unioning.

    Unioning `base...HEAD` (HEAD-relative numbers) with `HEAD` (working-tree numbers) is how an
    uncommitted edit that SHIFTS a file makes a diff-scoped rule report prose the change never
    touched: the HEAD-relative numbers keep pointing at their old positions, which now hold
    whatever content moved down into them. Measured: two false [version-claim] STRICT findings
    against untouched, boundary-pointing prose, on a branch whose only pending edits were
    elsewhere in the same file."""
    diff = _git("diff", "--unified=0", "--no-color", base)
    if diff is None:
        # `base` is unreachable (shallow clone, missing ref): fall back to the committed range,
        # whose numbers are HEAD-relative. Accepting that skew is strictly better than reporting
        # nothing, and it is the same tree the caller reads whenever the work is committed.
        diff = _git("diff", "--unified=0", "--no-color", f"{base}...HEAD") or ""
    added: dict[str, set[int]] = {}
    current: str | None = None
    for line in diff.splitlines():
        if line.startswith("+++ "):
            path = line[4:].strip()
            current = None if path == "/dev/null" else path[2:] if path.startswith("b/") else path
        elif line.startswith("@@") and current:
            m = _HUNK_RE.match(line)
            if m:
                start, count = int(m.group(1)), int(m.group(2) or 1)
                added.setdefault(current, set()).update(range(start, start + count))
    return added


def check_version_claim(findings: list[str], advisory_findings: list[str]) -> None:
    """18. [version-claim] - DIFF-SCOPED, and advisory-only when the merge base is unresolvable.

    Fires on a version VALUE written into agent-facing prose by THIS change. Tier R (resolve it at
    runtime with the named tool) and Tier B (one boundary row owns it) are the two legitimate
    homes for such a value; a third copy in a skill/agent/snippet is the drift this repo has
    already shipped seven times.

    DIFF-SCOPED IS NOT A CONVENIENCE - it is the measured deployment. Run tree-wide over the
    agent-facing corpus the same trigger leaves 871 residual hits across 159 files (re-measured
    2026-09-18 with the bare-series alternative live and the exemptions of that date applied) against ~11
    real defects; a rule at that signal-to-noise trains an author to ignore it. Scoped to the
    lines a change ADDS it is roughly one hit per commit. The tree-wide residual is a BASELINE,
    not a backlog: nothing ratchets it, the diff gate only stops it growing, and no exemption was
    added to make that number look better.

    Five exemptions, each scoped to the unit (never to the file):
      1. the unit carries an OSM tool CALL SHAPE - the value travels with its resolution;
      2. the unit POINTS at a boundary SSOT and the value sits inside that citation span - a
         `§ anchor` may name its row by version. A value standing OUTSIDE the citation is a
         restatement and still fires, even though the pointer is right there beside it;
      3. the file lives under `workflows/` - those version tokens are ROUTING trigger phrases;
      4. the file IS a boundary SSOT - it is the one place a value belongs;
      5. the value illustrates a SHAPE rather than asserting a boundary - a caller-filled slot
         (`<e.g. 17.0>`) or a keyword-argument literal (`odoo_version='17.0'`).

    False negative it still misses: a version-dependent claim carrying NO version token at all -
    "the legacy widget path is the right one for that series" - which no syntactic trigger can
    see. That class is the majority, and it is the attribution/authority guards' job, not this
    one's; this rule is a narrow, high-recall net over the sub-class that IS spellable."""
    base = _merge_base()
    sink = findings if base else advisory_findings
    if base is None:
        advisory_findings.append(
            "[version-claim] no merge base could be resolved (shallow checkout or no upstream "
            "ref) - the rule ran ADVISORY over uncommitted changes only and gated nothing; give "
            "CI `fetch-depth: 0` to make it enforcing"
        )
        added = _added_lines_since("HEAD")
    else:
        added = _added_lines_since(base)
    if not added:
        return
    tool_names = _osm_tool_names()
    in_scope = {str(p.relative_to(REPO_ROOT)): p for p in agent_facing_files()}
    for rel, linenos in sorted(added.items()):
        path = in_scope.get(rel)
        if path is None or not path.is_file():
            continue
        if path.name in BOUNDARY_SSOT_FILES:            # exemption 4
            continue
        try:
            rel_to_plugin = path.relative_to(PLUGIN_ROOT)
        except ValueError:
            rel_to_plugin = None
        # exemption 5: the per-series coding guidelines ARE the boundary SSOT for every
        # series-dependent rule, so a version value inside them is a definition, not a claim.
        if rel_to_plugin is not None and str(rel_to_plugin).startswith(CODING_GUIDELINES_ROOT + "/"):
            continue
        if rel_to_plugin is not None and rel_to_plugin.parts[0] == "workflows":   # exemption 3
            continue
        for unit, unit_lines in _file_units(path):
            if not (unit_lines & linenos):
                continue
            hits = _version_claim_hits(unit, tool_names)
            if hits:
                sink.append(
                    f"[version-claim] {rel} adds an Odoo version value {sorted(set(hits))} in "
                    f"prose: {unit[:160]!r} - resolve it at runtime (name the tool AND the "
                    f"argument), or point at the boundary row that owns it"
                )


def main(argv: list[str]) -> int:
    if "--sync-budgets" in argv:
        changes, refusals = sync_budgets(
            CARD_BUDGET_GRANDFATHER_FILE, PLUGIN_ROOT, AGENT_BODY_RECORD_FILE,
            sorted(REPO_ROOT.glob("plugins/*/agents/*.md")), REPO_ROOT)
        for line in changes:
            print(f"lowered: {line}")
        for line in refusals:
            print(f"REFUSED: {line}")
        print(f"{len(changes)} figure(s) lowered, {len(refusals)} refused")
        return 1 if refusals else 0
    strict = "--strict" in argv or os.environ.get("ORCH_STRICT") == "1"
    findings: list[str] = []

    orch = load_orch()
    # A skill dir is one that actually ships a SKILL.md; shared-doc dirs (e.g. _shared/) are not skills.
    dirs = {p.name for p in SKILLS_DIR.iterdir() if p.is_dir() and (p / "SKILL.md").exists()} if SKILLS_DIR.exists() else set()

    # 1. Coverage
    for missing in sorted(dirs - set(orch)):
        findings.append(f"[coverage] skill dir '{missing}' has no orchestration entry")
    for extra in sorted(set(orch) - dirs):
        findings.append(f"[coverage] orchestration entry '{extra}' has no skills/ dir")

    # 1c. The shared contract files the per-skill checks reference by substring must actually
    #     exist - otherwise a rename leaves every skill "passing" (stale substring) with a dead
    #     link. Verify the SSOT targets on disk once.
    coding_guidelines_refs = [f"{CODING_GUIDELINES_ROOT}/INDEX.md"]
    series_dirs = coding_guidelines_series()
    if not series_dirs:
        findings.append(f"[ref-target] '{CODING_GUIDELINES_ROOT}' holds no series directory")
    coding_guidelines_refs += [f"{CODING_GUIDELINES_ROOT}/{v}/INDEX.md" for v in series_dirs]
    for rel in (f"snippets/{OSM_SNIPPET}.md", f"snippets/worker-brief.md",
                DESIGN_DOC_PATH, "docs/reference/INSTANCE-LIFECYCLE.md",
                "docs/reference/INSTANCE-LIFECYCLE-BUILD-CONTRACT.md",
                "docs/reference/INSTANCE-LIFECYCLE-TEARDOWN.md",
                "docs/reference/INSTANCE-ALLOCATION.md",
                "docs/reference/INSTANCE-ALLOCATION-REGISTRY.md",
                "docs/reference/INSTANCE-ALLOCATION-MODES.md",
                "docs/reference/INSTANCE-ALLOCATION-API.md",
                "docs/reference/INSTANCE-ALLOCATION-GUARDS.md",
                "docs/reference/INSTANCE-ALLOCATION-RECLAIM.md",
                "docs/reference/ODOO-TESTING.md",
                "snippets/context-handoff-protocol.md",
                *coding_guidelines_refs):
        if not (PLUGIN_ROOT / rel).is_file():
            findings.append(f"[ref-target] shared contract file '{rel}' is referenced but missing on disk")

    for name in sorted(set(orch) & dirs):
        e = orch[name]
        body = skill_body(name) or ""
        spawn_class = e.get("spawn_class", "")
        stack = e.get("stack", "none")

        # 1b. Enum validity - a typo'd value silently drops the skill from the generated
        #     spawner digest (the planner is then misled), so treat it as a finding.
        if spawn_class not in VALID_SPAWN_CLASS:
            findings.append(f"[enum] '{name}' has invalid spawn_class '{spawn_class}' (not in {sorted(VALID_SPAWN_CLASS)})")
        if stack not in VALID_STACK:
            findings.append(f"[enum] '{name}' has invalid stack '{stack}' (not in {sorted(VALID_STACK)})")

        # 1d. output_mode + default_gate_tier - presence, enum, and gate-tier consistency.
        #     output_mode is authoritative per-skill (read from the Output field); gate_tier
        #     must equal the derivation so the SSOT cannot drift silently.
        output_mode = e.get("output_mode")
        gate_tier = e.get("default_gate_tier")
        if output_mode not in VALID_OUTPUT_MODE:
            findings.append(f"[enum] '{name}' has missing/invalid output_mode '{output_mode}' (not in {sorted(VALID_OUTPUT_MODE)})")
        if gate_tier not in VALID_GATE_TIER:
            findings.append(f"[enum] '{name}' has missing/invalid default_gate_tier '{gate_tier}' (not in {sorted(VALID_GATE_TIER)})")
        if output_mode in VALID_OUTPUT_MODE:
            # an ephemeral, self-released instance (instance_scope: ephemeral) is no human gate
            touches_shared = bool(e.get("instance_touching")) and e.get("instance_scope") != "ephemeral"
            expected_tier = _derive_gate_tier(spawn_class, touches_shared, output_mode, bool(e.get("outward")))
            if gate_tier != expected_tier:
                findings.append(
                    f"[gate-tier] '{name}' default_gate_tier={gate_tier} but derivation says {expected_tier} "
                    f"(spawn_class={spawn_class}, instance_touching={bool(e.get('instance_touching'))}, output_mode={output_mode})"
                )

        # 2. OSM-first contract
        if name in OSM_REQUIRED and OSM_SNIPPET not in body:
            findings.append(f"[osm-first] '{name}' must reference snippets/{OSM_SNIPPET}.md")

        # 3. UI contract - REACHABILITY on the path, not restatement by the
        #    skill. What must hold is that whoever actually renders or styles something is
        #    wired to the contract. For a skill that only DISPATCHES, that actor is the
        #    agent, so an agent-side reference satisfies this rule and the skill needs none.
        #    Demanding the citation from the caller too is what produced a second copy of the
        #    contract's content in the caller - the exact duplication
        #    `snippets/dispatch-brief.md` § "A brief carries WHAT and WHY, never HOW" bans.
        #    A leaf/orchestrator-nl skill has no agent to carry it, so it still must cite.
        if (stack in ("frontend", "fullstack") and name not in UI_CONTRACT_EXEMPT
                and not _reaches_ui_contract(name, orch)):
            findings.append(
                f"[design-system] '{name}' (stack={stack}) must reference {DESIGN_DOC}.md - "
                f"or, if it only dispatches, an agent in its spawns_agents or a skill its "
                f"spawns names must reference it"
            )

        # 4. Instance-touching → CLI grounding
        if e.get("instance_touching") and not any(r in body for r in INSTANCE_REFS):
            findings.append(
                f"[instance] '{name}' is instance_touching but references none of "
                f"{', '.join(INSTANCE_REFS)}"
            )

        # 6. handoff enum validity (the handoff mode is read by the runner from the registry).
        handoff = e.get("handoff", "fresh")
        if handoff not in VALID_HANDOFF:
            findings.append(
                f"[enum] '{name}' has invalid handoff '{handoff}' (not in {sorted(VALID_HANDOFF)})"
            )

    # 7. No-hardcode / no-leak across skills + snippets (reference docs exempt: they teach by example)
    scan_files = list(SKILLS_DIR.rglob("SKILL.md")) + list((PLUGIN_ROOT / "snippets").glob("*.md"))
    for f in scan_files:
        text = f.read_text(encoding="utf-8")
        rel = f.relative_to(PLUGIN_ROOT)
        if SELF_REF_RE.search(text):
            findings.append(f"[no-hardcode] self-referential CSS custom property in {rel}")
        if _machine_path_leak(text):
            findings.append(f"[no-leak] machine-specific absolute path in {rel}")
        for _lang, block in FENCE_RE.findall(text):
            if HEX_RE.search(block):
                findings.append(f"[no-hardcode] hardcoded hex color in a style code fence in {rel}")
                break

    # 8. Agent role (see check_agent_roles docstring - LIVE: roles are populated for every agent)
    check_agent_roles(findings)


    # 13, 15. [card-budget] / [no-provenance] (M9/M10,
    # 12-design-final.md) - LIVE and enforcing, part of `findings` like rules 1-8 and 11.
    check_card_budget(findings)
    check_agent_body(findings)
    check_agent_effort(findings)
    check_skill_model(findings)
    check_no_provenance(findings)


    # 16. [instance-truth] - half (a) joins `findings` (gates --strict); half (b) is collected into
    # its OWN list below so its print message can state why it cannot gate yet.
    instance_truth_warn_only_findings: list[str] = []
    check_instance_truth(findings, instance_truth_warn_only_findings)

    # 17. [gen-prose] - LIVE and enforcing. Proven RED on the real defect before the delete that
    # clears it landed, so this rule has been observed failing, not merely declared.
    check_gen_prose(findings)

    # 18. [version-claim] - diff-scoped. It gates --strict when a merge base resolves; when it
    # cannot resolve one (shallow checkout, no upstream ref) it degrades to its OWN advisory list
    # rather than passing silently or failing a tree it cannot see the diff of.
    version_claim_advisory_findings: list[str] = []
    check_version_claim(findings, version_claim_advisory_findings)

    # 14. [ref-scope] (M9) - WARN-FIRST for one release, SEPARATE list from 9/10 so the
    # print label stays accurate (see check_ref_scope_citation_anchor's own docstring).
    ref_scope_warn_only_findings: list[str] = []
    check_ref_scope_citation_anchor(ref_scope_warn_only_findings)

    # 12. [brief-fields] - WARN-ONLY, PERMANENTLY (never scheduled to flip to strict - contrast
    # rules 9-10 above). Collected into its OWN list so the print message does not claim a
    # migration window that does not apply to it.
    permanent_warn_only_findings: list[str] = []
    check_brief_fields(permanent_warn_only_findings)

    # 20. [definition-pointer] - LIVE. Ships with the sweep that clears it, same as rule 19.
    check_definition_pointers(findings)

    if findings:
        print(f"check_orchestration: {len(findings)} finding(s)"
              f" ({'STRICT' if strict else 'warn-only'}):")
        for fnd in findings:
            print(f"  - {fnd}")
        if not strict:
            print("  (warn-only mode - exit 0; pass --strict to enforce)")

    if ref_scope_warn_only_findings:
        print(f"check_orchestration: {len(ref_scope_warn_only_findings)} warn-only finding(s) "
              f"([ref-scope], citation-anchor, ships warn-first for one release - "
              f"NEVER gates --strict):")
        for fnd in ref_scope_warn_only_findings:
            print(f"  - {fnd}")

    if permanent_warn_only_findings:
        print(f"check_orchestration: {len(permanent_warn_only_findings)} warn-only finding(s) "
              f"([brief-fields], warn-only PERMANENTLY by design - NEVER gates --strict, no "
              f"migration window):")
        for fnd in permanent_warn_only_findings:
            print(f"  - {fnd}")

    if version_claim_advisory_findings:
        print(f"check_orchestration: {len(version_claim_advisory_findings)} advisory finding(s) "
              f"([version-claim], no merge base resolvable - the diff-scoped rule could not "
              f"compute its input, so it gated NOTHING; give the checkout `fetch-depth: 0`):")
        for fnd in version_claim_advisory_findings:
            print(f"  - {fnd}")

    if instance_truth_warn_only_findings:
        print(f"check_orchestration: {len(instance_truth_warn_only_findings)} warn-only finding(s) "
              f"([instance-truth] half (b), under-declaration - NEVER gates --strict while "
              f"_derive_gate_tier still maps any instance_touching=true to L2; correcting these "
              f"rows today would ADD human gates the runtime sheets hold at L1):")
        for fnd in instance_truth_warn_only_findings:
            print(f"  - {fnd}")

    if findings and strict:
        return 1

    if (not findings and not ref_scope_warn_only_findings
            and not permanent_warn_only_findings
            and not instance_truth_warn_only_findings
            and not version_claim_advisory_findings):
        print("check_orchestration: OK - all orchestration contracts satisfied.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
