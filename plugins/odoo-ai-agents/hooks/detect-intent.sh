#!/usr/bin/env bash
# detect-intent.sh - UserPromptSubmit hook: lightweight Odoo/business intent detector.
# READ-ONLY: no LLM, no writes, no blocking. Emits hookSpecificOutput.additionalContext
# when a vague/multi-fragment Odoo or business prompt is detected; stays silent otherwise.
# Always exits 0 - invisible to user even when it emits context.
#
# Only the USER's prompt is classified. UserPromptSubmit also fires on text the HARNESS submits as
# a prompt - a background task's <task-notification>, another agent's peer message - and that text
# is a subagent's report: full of Odoo vocabulary, in whatever language the subagent wrote, and
# carrying no user intent - classified, it would earn the Odoo hints on most turns of any session
# that dispatches agents, Odoo work or not. Those prompts get nothing.
#
# Each hint block is injected ONCE per context window: a block whose exact text is already in the
# session transcript since the last compaction is not repeated (hooks/advice-once.sh) - it is still
# in the context, and every repeat was a few hundred tokens that stayed there too. Compaction drops
# it, so it is said again once after one.
set -uo pipefail
# shellcheck source=../scripts/lib/shared_python.sh
. "${BASH_SOURCE[0]%/*}/../scripts/lib/shared_python.sh" 2>/dev/null || true

# --- Read stdin JSON ---
_input=$(cat)

# Extract .prompt (first try jq; fall back to grep/sed like check-setup-deps.sh style)
if command -v jq >/dev/null 2>&1; then
  _prompt=$(printf '%s' "${_input}" | jq -r '.prompt // ""' 2>/dev/null || echo "")
  _mode=$(printf '%s' "${_input}" | jq -r '.permission_mode // ""' 2>/dev/null || echo "")
  _transcript=$(printf '%s' "${_input}" | jq -r '.transcript_path // ""' 2>/dev/null || echo "")
else
  # Minimal grep/sed fallback - handles simple single-line JSON values
  _prompt=$(printf '%s' "${_input}" | grep -o '"prompt"[[:space:]]*:[[:space:]]*"[^"]*"' \
    | sed 's/"prompt"[[:space:]]*:[[:space:]]*"//;s/"$//' || echo "")
  _mode=$(printf '%s' "${_input}" | grep -o '"permission_mode"[[:space:]]*:[[:space:]]*"[^"]*"' \
    | sed 's/"permission_mode"[[:space:]]*:[[:space:]]*"//;s/"$//' || echo "")
  _transcript=$(printf '%s' "${_input}" | grep -o '"transcript_path"[[:space:]]*:[[:space:]]*"[^"]*"' \
    | sed 's/"transcript_path"[[:space:]]*:[[:space:]]*"//;s/"$//' || echo "")
fi

# --- Guard: slash command -> emit nothing, let it run ---
case "${_prompt}" in
  /*)
    exit 0
    ;;
esac

# --- Guard: empty prompt ---
if [ -z "${_prompt}" ]; then
  exit 0
fi

# --- Guard: a prompt the HARNESS submitted, not the user (see header) -> emit nothing ---
# The two shapes it submits: a background task's completion notice, and a message from another
# agent ("Another Claude session sent a message: <agent-message from=...>").
_lead="${_prompt#"${_prompt%%[![:space:]]*}"}"
case "${_lead}" in
  '<task-notification>'*|'Another Claude session sent a message:'*|'<agent-message '*)
    exit 0
    ;;
esac

# --- Persona classification via 9-bucket keyword scan (no LLM, ~0ms) ---
# This scan classifies WHO is asking (the README persona buckets, the workflows/_schema.md `domain`
# enum). It never decides the business function of the work: that comes from the manifest
# `category` of the modules touched, per snippets/business-taxonomy.md, and is written by the
# specialist that scopes the unit.
# Internal buckets stay finer-grained than the emitted vocabulary (upgrade vs engineering,
# visual-UI vs engineering) so the OSM/frontend hint routing below can still distinguish them;
# `_domain_enum` (computed once classification is done) maps each bucket onto the
# workflows/_schema.md `domain` enum (SSOT) - the ONLY vocabulary that reaches the emitted
# `domain: ...` text (V-33 - the old buckets matched neither the README table nor the enum). The
# README persona table's "Domain" column cross-references the same enum.
_domain=""

_p_lower=$(printf '%s' "${_prompt}" | tr '[:upper:]' '[:lower:]')

# Word-boundary keyword match (space/punct-delimited alternations) - NOT a bare substring glob.
# `case *ui*)` used to match "req**ui**rements" and `*view*` matched "re**view**" (V-11). Left
# boundary is ALWAYS required (start-of-word) - that alone kills every mid-word embedding while
# still catching common inflections (upgrade/upgraded/upgrading) via the open right side. Pass
# "full" as $2 for keywords that are ALSO genuine PREFIXES of ordinary English words
# (doc->doctor, win->window, plan->planet, design->designate, copy->copyright, seo->Seoul,
# brief->briefly, objective->objectively, style->stylish, qa->Qatar) - those close both
# boundaries and enumerate the desired inflections explicitly instead of an open stem.
_wb() {
  if [ "${2:-}" = "full" ]; then
    printf '%s' "${_p_lower}" | grep -Eq "(^|[^a-z0-9])(${1})([^a-z0-9]|\$)"
  else
    printf '%s' "${_p_lower}" | grep -Eq "(^|[^a-z0-9])(${1})"
  fi
}

# Primary Odoo/ERP anchor - must be present or one of the domain buckets must match.
# NOT the generic `_wb`: its left boundary `[^a-z0-9]` treats the hyphen in an explicit negation
# like "non-odoo" as a word start, so `_wb` would false-anchor on a prompt that says the work is
# NOT Odoo. The dedicated boundary below allows start-of-string, a non-alnum/non-hyphen char (space,
# punctuation), or an OPTIONAL leading hyphen only when that hyphen is itself preceded by an allowed
# boundary - so a letter/digit-then-hyphen prefix ("non-odoo", "anti-odoo", "x-odoo") does NOT fire.
_odoo_anchor=false
if printf '%s' "${_p_lower}" | grep -Eq "(^|[^a-z0-9-])-?(odoo|viindoo|erp|openerp)"; then
  _odoo_anchor=true
fi

# 9-domain keyword scan
# NOTE: migration/upgrade are checked FIRST to avoid being shadowed by the
# engineering bucket (which previously matched *upgrade* and *migration* before
# the upgrade bucket could fire). A database or data request is its own bucket, distinct from
# a module CODE upgrade: a migrate/upgrade verb together with a database/data object. A migrate verb with no database
# object ("migrate this module to the next major") stays a code upgrade.
if { _wb 'migrate|migrates|migrating|migration|migrations' \
       && { _wb 'database|databases|db|dbs|data|script|scripts|csdl' full || _wb 'dữ[[:space:]]+liệu'; }; } \
   || { _wb 'upgrade|upgrades|upgrading' && _wb 'database|databases|db|dbs|csdl' full; } \
   || { _wb 'chuyển|nâng[[:space:]]+cấp' && { _wb 'database|databases|db|dbs|csdl' full || _wb 'dữ[[:space:]]+liệu'; }; }; then
  _domain="migration"
fi
if [ -z "${_domain}" ] && _wb 'upgrade|migrate|migration|backport|breaking|deprecat'; then
  _domain="upgrade"
fi
if [ -z "${_domain}" ] && _wb 'module|model|computed|onchange|inherit|controller|v16|v17|v18|v19|version'; then
  _domain="engineering"
fi
if [ -z "${_domain}" ]; then
  if _wb 'sale|deal|crm|lead|proposal|quotation|customer|pipeline|opportunity' \
     || _wb 'win|wins|winning|won' full; then
    _domain="sales"
  fi
fi
if [ -z "${_domain}" ]; then
  if _wb 'marketing|campaign|email|social|landing|content|blog' \
     || _wb 'seo' full; then
    _domain="marketing"
  fi
fi
if [ -z "${_domain}" ]; then
  if _wb 'strategy|roadmap|decision' \
     || _wb 'okr|okrs' full \
     || _wb 'brief|briefs|briefing|briefings' full \
     || _wb 'plan|plans|planned|planning' full \
     || _wb 'objective|objectives' full \
     || _wb 'kpi|kpis' full; then
    _domain="strategy"
  fi
fi
if [ -z "${_domain}" ]; then
  if _wb 'frontend|visual|screenshot|regression|view' \
     || _wb 'ui' full \
     || _wb 'ux' full \
     || _wb 'css' full \
     || _wb 'qweb' full \
     || _wb 'design|designs|designed|designing' full \
     || _wb 'style|styles|styling|stylesheet|stylesheets' full; then
    _domain="visual-UI"
  fi
fi
if [ -z "${_domain}" ]; then
  if _wb 'onboard|setup|install|configure' \
     || printf '%s' "${_p_lower}" | grep -Eq '(^|[^a-z0-9])first[[:space:]]+time' \
     || printf '%s' "${_p_lower}" | grep -Eq '(^|[^a-z0-9])getting[[:space:]]+start' \
     || printf '%s' "${_p_lower}" | grep -Eq '(^|[^a-z0-9])new[[:space:]]+user'; then
    _domain="setup"
  fi
fi
if [ -z "${_domain}" ]; then
  if _wb 'document|write|draft|translate|localiz' \
     || _wb 'docs|documents|documentation' full \
     || _wb 'copy|copies|copied|copying' full; then
    _domain="content"
  fi
fi
if [ -z "${_domain}" ]; then
  if _wb 'test|bug|issue|support|ticket|error|debug|fail' \
     || _wb 'qa' full; then
    _domain="QA-support"
  fi
fi

# Require either a domain-bucket hit OR an Odoo anchor before proceeding at all. Odoo-SPECIFIC
# hints (OSM tool reminder, frontend-specialist routing below) are gated SEPARATELY on
# `_odoo_anchor=true` (V-11) - a domain hit alone (e.g. a genuine non-Odoo "strategy" or
# "marketing" business prompt) can still reach the general vague-dispatch hint, but never the
# Odoo-tool-calling or frontend-agent-naming hints without a real Odoo/Viindoo anchor.
if [ -z "${_domain}" ] && [ "${_odoo_anchor}" = "false" ]; then
  exit 0
fi

# If odoo anchor but no domain, label generic
if [ -z "${_domain}" ]; then
  _domain="general"
fi

# Map the internal bucket to the workflows/_schema.md `domain` enum (SSOT):
# engineering|sales|presales|marketing|strategy|qa|support|content|consultant. This
# keyword-scan hook never has a reliable signal for "presales" specifically (that distinction
# needs deal-stage context this hook does not have), so it is not a target bucket here.
case "${_domain}" in
  upgrade|migration|visual-UI) _domain_enum="engineering" ;;
  setup|QA-support) _domain_enum="support" ;;
  general) _domain_enum="consultant" ;;
  *) _domain_enum="${_domain}" ;;
esac

# --- OSM-availability probe ---
# Wired = the plugin is enabled with its URL set, or a server is registered by hand
# (scripts/lib/osm_registration.py; local files only, no network). No python3 or a failing
# helper means not wired.
_osm_wired=false
_osm_lib="${CLAUDE_PLUGIN_ROOT:-${BASH_SOURCE[0]%/*}/..}/scripts/lib"
if command -v python3 >/dev/null 2>&1 && python3 "${_osm_lib}/osm_registration.py" >/dev/null 2>&1; then
  _osm_wired=true
fi

# --- Vagueness heuristic: short prompt / multi-fragment / no strong action verb ---
# Word count proxy via wc -w
_word_count=$(printf '%s' "${_prompt}" | wc -w | tr -d ' ')

# Action-verb present check (engineering/concrete single-step phrases). Same word-boundary
# discipline as the domain-bucket scan above (V-11 class - a bare substring glob previously let
# *diff* match inside "different", *list* match inside "listen", *show* match inside "shower",
# *check* match inside "checkup"/"checkers", *audit* match inside "auditorium", *fix* match
# inside "fixture", *run* match inside "rung").
_has_action=false
if _wb 'write|create|generate|review|debug|deploy|compare|find|analyze|report' \
   || _wb 'fix|fixes|fixed|fixing' full \
   || _wb 'run|runs|running|ran' full \
   || _wb 'diff|diffs' full \
   || _wb 'show|shows|showed|showing' full \
   || _wb 'list|lists|listed|listing' full \
   || _wb 'check|checks|checked|checking' full \
   || _wb 'audit|audits|audited|auditing' full; then
  _has_action=true
fi

# Lookup/introspection intent - question is about indexed STRUCTURE (which
# modules/repos/models a profile or version contains), NOT code-gen. The
# indexed answer lives in odoo-semantic (profile_inspect / describe_module /
# model_inspect), never in the vault. EN + VI phrasings. Same word-boundary discipline (V-11
# class) - *repo* previously matched inside "report" (a keyword in the action-verb list above).
_is_lookup=false
if _wb 'module|profile|inventory|composition|compose' \
   || _wb 'repo|repos|repository|repositories' full \
   || _wb 'gồm|có gì|module nào|repo nào|những gì|có bao nhiêu'; then
  _is_lookup=true
fi

# i18n / translation intent - EN + VI. Independent of `_domain` (the `content` bucket also catches
# "document"/"write", which must NOT pull the i18n hint). Same word-boundary discipline as above:
# `localiz` is an open stem on purpose (localize/localise/localization/localisation), while `po`
# and `pot` are far too short to leave open - they are matched as explicit file/flag shapes below,
# never as a bare stem, or "post"/"point"/"potential" would fire.
_is_i18n=false
if _wb 'translat|localiz|i18n|msgid|msgstr|gettext' \
   || _wb 'dich|dịch' full \
   || printf '%s' "${_p_lower}" | grep -Eq '(^|[^a-z0-9])\.?pot?\b' \
   || printf '%s' "${_p_lower}" | grep -Eq '(^|[^a-z0-9])(\.po|\.pot|load-language|i18n-export)' \
   || printf '%s' "${_p_lower}" | grep -Eq 'ban[[:space:]]+dich|bản[[:space:]]+dịch|ngon[[:space:]]+ngu|ngôn[[:space:]]+ngữ|thuat[[:space:]]+ngu|thuật[[:space:]]+ngữ'; then
  _is_i18n=true
fi

# Consider vague when: short (<= 12 words) OR no action verb detected
_is_vague=false
if [ "${_word_count}" -le 12 ] 2>/dev/null || [ "${_has_action}" = "false" ]; then
  _is_vague=true
fi

# --- OSM reminder block (emitted BEFORE any early-exit) ---
# Emitted when odoo-semantic MCP is wired AND domain is engineering/upgrade/visual-UI.
# Fires regardless of vague/specific - specific prompts need it most.
# Every hint is one BLOCK (one line, except the 3-line vague-dispatch hint), collected in
# emission order; the once-per-context-window filter at the end works per block.
_blocks=()
case "${_domain}" in
  engineering|upgrade|migration|visual-UI)
    # V-11: an Odoo-specific tool-calling hint must never fire without a real Odoo/Viindoo
    # anchor - a domain-bucket match alone (e.g. a non-Odoo "visual design" or "version" prompt)
    # is not proof this is an Odoo task.
    if [ "${_odoo_anchor}" = "true" ] && [ "${_osm_wired}" = "true" ]; then
      _osm_r1="[OSM] odoo-semantic index is AVAILABLE - before generating or editing Odoo code, call mcp__plugin_odoo-semantic-mcp_odoo-semantic__set_active_version then model_inspect/entity_lookup for every module OUTSIDE the worktree you edit; a module inside that worktree (edited, new, renamed, or with a changed depends) is read from disk, not from the index. Do NOT code from memory. If a tool errors at call time, fall back to disk-grounded mode (Read/Grep the addons source yourself), not to asking a human to paste."
      _osm_r2="[Tip] For an engineering task, planning enters Plan Mode for you before any file is changed."
      _blocks+=("${_osm_r1}" "${_osm_r2}")
    fi
    ;;
esac

# --- OSM lookup hint (composition/introspection) ---
# Fires on Odoo/Viindoo anchor + lookup intent, INDEPENDENT of _domain - so a
# "general"-domain Viindoo question (e.g. "viindoo 17 gồm những gì") still gets
# routed to the index instead of the vault. Names the exact lookup tools, which
# may be ToolSearch-deferred (only their name in context) - this hint is the
# in-context pointer that survives deferral.
if [ "${_osm_wired}" = "true" ] && [ "${_odoo_anchor}" = "true" ] && [ "${_is_lookup}" = "true" ]; then
  _osm_lk="[OSM-lookup] This is a STRUCTURE-lookup over indexed data (module/repo/profile/version composition) - use mcp__plugin_odoo-semantic-mcp_odoo-semantic__profile_inspect (composition of one profile, e.g. standard_viindoo_17 / odoo_17: repos + module count + ancestor chain), describe_module (what one module does), or model_inspect (fields/methods of one model). Do NOT search the vault for data already indexed in odoo-semantic."
  _blocks+=("${_osm_lk}")
fi

# --- i18n doctrine hint ---
# The orchestrator routes translation work without knowing how translation works, and the two facts
# it gets wrong are BOTH silent: it hands the leaf a demo-less instance (truncated catalog) and it
# asks for "zero untranslated entries" (which orders the leaf to write the msgid into entries Odoo
# exports empty because their translation equals the source). Neither shows up as an error. Gated on the Odoo anchor like every
# other Odoo-specific hint; fires regardless of vague/specific, because a SPECIFIC translation
# request is exactly where the wrong instruction gets issued.
if [ "${_odoo_anchor}" = "true" ] && [ "${_is_i18n}" = "true" ]; then
  _i18n_hint="[i18n] Odoo translation work routes to the odoo-i18n skill, which owns the method - do not direct it. Three facts so you do not instruct against its contract: (1) the export instance MUST be built WITH DEMO DATA and with en_US + every target language active, and the .pot and every .po of a run come from that ONE build - a demo-less or reused test instance silently truncates the catalog; (2) an EMPTY msgstr is not necessarily untranslated - Odoo exports a translation equal to its source as empty: odoo-i18n translates every empty msgstr, leaves it empty when the correct translation equals the msgid (e.g. 'ID') and writes it otherwise ('Identification' is translated), so never set 'zero empty msgstr' or 'get untranslated to zero' as the goal; (3) never ask for tests asserting translated content, labels, help text or catalog completeness - that wording changes daily and the catalog is gated by odoo-i18n's own validation. SSOT: plugin snippets/i18n-mandate-contract.md (orchestrator obligations), snippets/po-entry-semantics.md, skills/odoo-i18n/references/i18n-recipe.md."
  _blocks+=("${_i18n_hint}")
fi

# --- Stack-aware routing hints (named specialists, so a JS/OWL or full-stack task never
# silently skips the frontend specialists). Appended to whatever OSM context exists. ---
case "${_domain}" in
  visual-UI)
    # V-11: gated on the Odoo anchor too (previously unconditional) - naming
    # odoo-coding/odoo-debug/odoo-ui-review is wrong for a domain-bucket match with no actual
    # Odoo/Viindoo anchor in the prompt (e.g. a non-Odoo "review this contract" false match).
    if [ "${_odoo_anchor}" = "true" ]; then
      _fe_hint="[Frontend/UI specialists] JS/OWL/SCSS/QWeb work -> odoo-coding (write, its frontend leg); odoo-debug (runtime render/console errors); odoo-ui-review (rate a working screen); odoo-visual-regression (before/after diff). Any change to a screen follows snippets/odoo-ui-contract.md (core levers only, both colour schemes, look at the rendered screen)."
      _blocks+=("${_fe_hint}")
    fi
    ;;
  migration)
    # A database upgrade between series is never plugin work; name the two in-scope jobs beside
    # it. Gated on the Odoo anchor like every Odoo-specific hint.
    if [ "${_odoo_anchor}" = "true" ]; then
      _mig_hint="[Database migration] A database upgrade between series needs a dedicated upgrade tool and repository; not this plugin - never offer it. In scope: a module's own data change within one series -> odoo-data-migration (module migration script); a module's code upgrade to a higher series -> odoo-modules-upgrade."
      _blocks+=("${_mig_hint}")
    fi
    ;;
  setup)
    # V-11: gated on the Odoo anchor - "install the package / configure the linter" is a real
    # non-Odoo setup prompt and must not be handed an Odoo-specific target. With an anchor, this
    # bucket names the two commands that actually persist environment state, so the signal reaches
    # an action instead of stopping at a domain label.
    if [ "${_odoo_anchor}" = "true" ]; then
      _setup_hint="[Setup targets] Declaring or spinning up a local Odoo instance (series, profile, addons path, port, db) -> /odoo-ai-agents:odoo-setup, which writes the instance entry every skill then resolves its project facts from. Connecting the Odoo Semantic MCP server -> /odoo-semantic-mcp:connect. Neither is needed just to answer a question - skills derive the series from the checkout when no instance is declared."
      _blocks+=("${_setup_hint}")
    fi
    ;;
  engineering)
    # Only when OSM context already fired (i.e. anchor true + OSM wired) - avoids noising every
    # prompt; the anchor check here is redundant with the OSM block above but kept explicit so
    # this branch's own invariant (never fire without an anchor) does not depend on reading
    # the block above.
    if [ "${_odoo_anchor}" = "true" ] && [ "${#_blocks[@]}" -gt 0 ]; then
      _fe_hint="[Stack check] If the change touches JS/OWL/QWeb or an asset bundle, odoo-coding covers it (its frontend leg) alongside the backend in the same pass - full-stack is one skill, no separate frontend step needed."
      _blocks+=("${_fe_hint}")
    fi
    ;;
esac

# If intent is specific (long + has action verb) AND no OSM context to emit -> exit early
if [ "${_is_vague}" = "false" ] && [ "${#_blocks[@]}" -eq 0 ]; then
  exit 0
fi

# Vague-dispatch hint (if vague) - names outcomes/domains, NOT tool names.
if [ "${_is_vague}" = "true" ]; then
  _hint="Business/Odoo intent detected (persona: ${_domain_enum}; the business function of each unit comes from the module manifest category, see business-taxonomy.md)."
  _line2="If the goal is still broad or you want to explore options first, the odoo-intake front door can brainstorm approaches and route to the right specialist."
  _line3="If the intent is already specific and single-step, the matching specialist will fire directly - no extra step needed."
  _blocks+=("${_hint}"$'\n'"${_line2}"$'\n'"${_line3}")
fi

# --- Language-mirroring reminder (SSOT: snippets/language-mirroring.md) ---
# Non-ASCII letters in the prompt => the user is not writing plain English.
# Remind the main agent to mirror that language in ALL chat-facing output
# (gates, proposals, questions, summaries, relays of subagent results).
if printf '%s' "${_prompt}" | LC_ALL=C grep -q '[^ -~]'; then
  _blocks+=("[Language] The user's prompt is not plain English. Mirror the USER'S language in every chat output - gates, proposals, plans, clarifying questions, summaries, and relays of subagent results. Keep code, identifiers, file paths, tool/skill names, URLs, and the literal reply keywords (approve / refine / cancel / yes) verbatim; explain unavoidable technical terms in plain words in the user's language on first use. SSOT: plugin snippets/language-mirroring.md")
fi

# --- Once per context window: drop every block already in the transcript (see header) ---
# Helper unreadable -> every block is emitted (the old behaviour).
_emit=("${_blocks[@]}")
_hook_dir="${BASH_SOURCE[0]%/*}"
if [ "${#_blocks[@]}" -gt 0 ] && [ -r "${_hook_dir}/advice-once.sh" ]; then
  # shellcheck source=/dev/null
  . "${_hook_dir}/advice-once.sh"
  _emit=()
  while IFS= read -r _i; do
    [ -n "${_i}" ] && _emit+=("${_blocks[${_i}]}")
  done < <(_advice_unseen "${_transcript}" "${_blocks[@]}")
fi
if [ "${#_emit[@]}" -eq 0 ]; then
  exit 0
fi

# --- Emit additionalContext (hookSpecificOutput JSON) ---
# Newlines inside the JSON string MUST be the escaped sequence \n (two chars), not a literal
# control character - a raw newline inside a JSON string is invalid JSON and Claude Code silently
# drops the hook. jq escapes for us; the printf fallback joins the blocks with the two-character
# sequence instead.
if command -v jq >/dev/null 2>&1; then
  _context="$(printf '%s\n' "${_emit[@]}")"
  jq -cn --arg ctx "${_context}" \
    '{hookSpecificOutput: {hookEventName: "UserPromptSubmit", additionalContext: $ctx}}'
else
  # No user-controlled text is interpolated, so no escaping of the static hints is required
  # beyond their own newlines.
  _context=""
  for _b in "${_emit[@]}"; do
    _b="$(printf '%s\n' "${_b}" | awk 'BEGIN { ORS = "" } { print (NR > 1 ? "\\n" : "") $0 }')"
    _context="${_context:+${_context}\\n}${_b}"
  done
  printf '{"hookSpecificOutput":{"hookEventName":"UserPromptSubmit","additionalContext":"%s"}}\n' \
    "${_context}"
fi

exit 0
