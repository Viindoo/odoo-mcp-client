.PHONY: validate test test-run install-check gen gen-check deps-check workflows-check orchestration-check sync-budgets help setup bump bump-dry bump-patch bump-minor bump-major FORCE

VENV ?= .venv
PYTHON ?= $(VENV)/bin/python
VENV_STAMP := $(VENV)/.stamp
# Parallel workers for the first test pass: a number, or `auto` (one per CPU). Fewer is safer on a busy machine.
TEST_WORKERS ?= auto
PYTEST ?= $(PYTHON) -m pytest

help:
	@echo "make validate        - validate plugin.json + skill frontmatter + workflows (claude plugin validate + pytest); ENFORCES workflows-check + orchestration-check in strict mode"
	@echo "make test            - run the plugin test suite: the tests in parallel (TEST_WORKERS=<n|auto>), then the timing-sensitive set (SERIAL_TESTS in tests/conftest.py) alone"
	@echo "make install-check    - install this repository's plugins in Claude Code (a configuration directory of its own) and require each to load: the checkout by default, INSTALL_CHECK_SOURCE=published for the published marketplace, CATALOG=<file> for another catalog"
	@echo "make gen             - regenerate skill ## MCP tools sections + IDE snippets + orchestration map"
	@echo "make gen-check       - run gen then assert git diff is empty (CI idempotency check)"
	@echo "make deps-check      - check skill ↔ tool dependencies (no broken/removed tool refs)"
	@echo "make workflows-check - validate all workflows/*.workflow.yaml against the schema (hard rules always fatal; warn-first by default here - set WORKFLOWS_STRICT=1 to also enforce the content rules locally; 'make validate' always runs this strict)"
	@echo "make orchestration-check - lint the capability/contract layer (warn-first by default here - set ORCH_STRICT=1 to enforce locally; 'make validate' always runs this strict)"
	@echo "make sync-budgets - lower every recorded size figure (card budgets, agent body record) to the real size after a trim; never raises one"
	@echo "make setup           - create .venv (Python >= 3.12) and install requirements.txt"
	@echo "make bump            - auto-classify the level from commits since last VERSION bump, then bump"
	@echo "make bump-dry        - preview the auto-classified level + resulting version (writes nothing)"
	@echo "make bump-patch      - bump VERSION + plugin.json + cut CHANGELOG (x.y.Z -> x.y.Z+1)"
	@echo "make bump-minor      - bump minor (x.Y.z -> x.Y+1.0) for backward-compatible features"
	@echo "make bump-major      - bump major (X.y.z -> X+1.0.0) for breaking changes"

# Venv stamp: scripts/ensure-venv.sh decides by content and never removes a working venv (rules in its header).
$(VENV_STAMP): requirements.txt FORCE
	@bash scripts/ensure-venv.sh "$(VENV)" requirements.txt

FORCE:

setup: $(VENV_STAMP)
	@echo "venv ready: $(PYTHON)"

# Structural validation: official CLI check (if available) + our schema/format tests.
# ENFORCING (CI-gating): both content lints below are invoked with --strict, so a genuine
# rule-11/12 (workflows) or rule-5/8 (orchestration) finding fails `make validate` outright.
# For warn-only local iteration while migrating new content, run the standalone
# `make workflows-check` / `make orchestration-check` targets instead (those stay warn-first
# by default; opt into their own strict mode with WORKFLOWS_STRICT=1 / ORCH_STRICT=1).
validate: $(VENV_STAMP)
	@if command -v claude >/dev/null 2>&1; then \
		claude plugin validate plugins/odoo-ai-agents && \
		claude plugin validate plugins/odoo-semantic-mcp && \
		claude plugin validate plugins/git-toolkit; \
	else \
		echo "(claude CLI not found - skipping 'claude plugin validate'; running pytest checks)"; \
	fi
	$(PYTHON) -m pytest tests/test_plugin_schema.py tests/test_skill_format.py tests/test_skill_description_budget.py -q
	$(PYTHON) plugins/odoo-ai-agents/generator/check_workflows.py --strict
	$(PYTHON) plugins/odoo-ai-agents/generator/check_orchestration.py --strict

# Workflow schema validator: assert all *.workflow.yaml files conform to the contract. Hard
# rules (1-10) are always fatal; the WARN-FIRST content rules (11-12) print but exit 0 by
# default - set WORKFLOWS_STRICT=1 to promote them to fatal too (same pattern as
# orchestration-check's ORCH_STRICT). `make validate` always runs this checker strict
# regardless of this env var - use this target directly for warn-only local iteration.
workflows-check: $(VENV_STAMP)
	$(PYTHON) plugins/odoo-ai-agents/generator/check_workflows.py $(if $(WORKFLOWS_STRICT),--strict,)

test: $(VENV_STAMP)
	@$(MAKE) --no-print-directory test-run

# The two passes, with no venv step (CI calls this one: `make test-run PYTEST="python -m pytest"`). Both always run, so
# one failure never hides the other; the exit status is the first failing pass. `--dist loadfile` hands a
# whole file to one worker, so a module-scoped fixture is built once per file.
# Parts, for CI: TEST_PART=serial runs the serial pass alone, TEST_PART=parallel the parallel pass alone (default: both);
# TEST_SHARD=<i>/<n> (1 <= i <= n) runs only the test files of shard i of n in the parallel pass (default: every file).
# A file belongs to one shard by its repository-relative path (tests/conftest.py, `--shard`); an invalid value is refused.
TEST_PART ?= all
TEST_SHARD ?=
test-run:
	@case "$(TEST_PART)" in all|parallel|serial) ;; *) echo "TEST_PART must be all, parallel or serial, got '$(TEST_PART)'" >&2; exit 2;; esac; \
	if [ -n "$(TEST_SHARD)" ] && [ "$(TEST_PART)" = serial ]; then echo "TEST_SHARD applies to the parallel pass, not TEST_PART=serial" >&2; exit 2; fi; \
	rc=0; \
	if [ "$(TEST_PART)" != serial ]; then \
	$(PYTEST) tests/ -q -n $(TEST_WORKERS) --dist loadfile -m "not serial" $(if $(TEST_SHARD),--shard=$(TEST_SHARD),) || rc=$$?; \
	fi; \
	if [ "$(TEST_PART)" != parallel ]; then \
	$(PYTEST) tests/ -q -m serial || { [ $$rc -ne 0 ] || rc=$$?; }; \
	fi; \
	exit $$rc

# Install check: needs `claude` on PATH, stdlib python only, and the network. It runs in a temporary
# configuration directory and never reads or changes the one of the person running it.
#   make install-check                                  the plugins of this checkout, catalog settings from the live catalog
#   make install-check CATALOG=<file>                   the same with the settings of a catalog file
#   make install-check INSTALL_CHECK_SOURCE=published   the published marketplace
INSTALL_CHECK_SOURCE ?= checkout
CATALOG ?=
install-check:
	python3 scripts/install_check.py --source $(INSTALL_CHECK_SOURCE) $(if $(CATALOG),--catalog $(CATALOG),)

# SSOT generator: read generator/server-surface.json → emit skill sections + snippets + orchestration map.
# Also regenerates Codex CLI + Gemini CLI MCP manifests from .mcp.json SSOT.
gen: $(VENV_STAMP)
	$(PYTHON) plugins/odoo-ai-agents/generator/gen_surface.py
	$(PYTHON) plugins/odoo-ai-agents/generator/gen_mcp_manifests.py

# CI idempotency check: gen must produce zero diff on a clean tree.
gen-check: gen
	@dirty="$$(git status --porcelain)"; \
	if [ -n "$$dirty" ]; then \
		echo "ERROR: make gen produced uncommitted changes (incl. new untracked artifacts) - commit the generated output."; \
		echo "$$dirty"; \
		exit 1; \
	fi

# Dependency check: assert all skill ↔ tool refs are valid (live, not removed).
deps-check: $(VENV_STAMP)
	$(PYTHON) plugins/odoo-ai-agents/generator/check_deps.py

# Orchestration/contract lint: spawn-class coverage, OSM-first + design-system + instance
# references, spawn-truth, no-hardcode/no-leak. WARN-FIRST by default here (exits 0); set
# ORCH_STRICT=1 to enforce (exits 1 on any finding) for local iteration. `make validate`
# always runs this checker strict regardless of this env var.
orchestration-check: $(VENV_STAMP)
	$(PYTHON) plugins/odoo-ai-agents/generator/check_orchestration.py $(if $(ORCH_STRICT),--strict,)

sync-budgets: $(VENV_STAMP)
	$(PYTHON) plugins/odoo-ai-agents/generator/check_orchestration.py --sync-budgets

# Version bump + release cut. Keeps VERSION and the odoo-ai-agents
# plugin.json in lockstep (enforced by tests/test_version_consistency.py) and
# stamps the CHANGELOG. Pick the level by impact: patch = fix/refactor/docs,
# minor = backward-compatible feature (incl. a new command/skill/agent),
# major = breaking change. `bump` applies this policy automatically; `bump-dry`
# previews it without writing. In an AI session, if a human names a specific
# version/level in natural language, run `scripts/bump-version.sh <that>` instead.
bump:
	./scripts/bump-version.sh auto
bump-dry:
	./scripts/bump-version.sh auto --dry-run
bump-patch:
	./scripts/bump-version.sh patch
bump-minor:
	./scripts/bump-version.sh minor
bump-major:
	./scripts/bump-version.sh major
