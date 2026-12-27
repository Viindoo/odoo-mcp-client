"""errors.py - the ONE error-code table of the odoo-local MCP server (code -> agent-facing remedy).

Every tool error the server returns carries {code, message, remedy, diagnostics}. `remedy` is looked
up HERE and nowhere else: a handler raises ToolError(code, message) and never writes its own remedy
text, so one code always tells the agent the same thing.

Three sources merge into the table (later wins):
  - the allocator's named-code table, imported lazily by `allocator_codes()` from
    scripts/lib/allocator.py when that module exposes one. It is looked up at first use, not at
    import time, so a missing or mid-edit allocator never stops the server from starting.
  - TOOL_REMEDIES below: the SAME allocator codes re-worded in TOOL vocabulary. The allocator's
    own remedies name its CLI flags (--addons-path-override, --force-forget, `list --tokens`),
    which an agent calling these tools cannot pass; the code and its meaning stay the
    allocator's, only the instruction is translated. A test keeps every key here a live
    allocator code, so a renamed code cannot leave a dead translation behind.
  - SERVER_CODES below: codes the server itself raises (argument validation, helper failures).

A TOOL_REMEDIES value is normally a plain string. A code whose allocator-side refusal SPLITS by
`fields.reason` (PORT_POOL_EXHAUSTED: holders present vs. the pool busy with no lease holding it -
allocator.py PORTS_BUSY_OUTSIDE_REGISTRY; ADDONS_PATH_OVERRIDE_INVALID: missing directories vs. the
core addons dropped - allocator.py CORE_ADDONS_MISSING) instead carries
`{"default": <str>, "reasons": {<reason>: <str>}}`; `remedy_for(code, diagnostics)` picks the
`reasons` entry when `diagnostics["fields"]["reason"]` names one, else `default`. This is still
ONE table per code - never a second reason-keyed table alongside it.

Syntax is deliberately kept to what very old Python 3 parses (no f-strings, no annotations): the
entry point imports this module in PYTHON_TOO_OLD degraded mode to report that code with its remedy.
"""

import os
import sys
import threading


def _plugin_root():
    """The plugin's install root (parent of `scripts`), computed from THIS file's location - never
    hardcoded - so a remedy that names a doc under it resolves from ANY install path (marketplace
    cache, --plugin-dir checkout, worktree): odoo_local/errors.py -> odoo_local -> mcp -> scripts ->
    plugin root. A relative doc path in a remedy string is meaningless to an agent whose cwd is a
    user project, not this plugin - every doc reference here MUST be this absolute path."""
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(os.path.dirname(os.path.dirname(here)))


# Codes the server raises itself. One imperative line each, written for the executing agent.
SERVER_CODES = {
    "INVALID_ARGUMENTS": "Correct the argument named in the message so it satisfies the tool's inputSchema, then call again. An extra_args flag the message says the lease's Odoo checkout does not declare is dropped (it is not an option of that series); a flag the tool controls is set through the tool's own argument the message names.",
    "PYTHON_TOO_OLD": "Run /odoo-ai-agents:odoo-setup, which prepares a Python for the plugin, and restart the session; until then use the Bash CLI fallback.",
    "INTERNAL": "Do not retry the same call; report the tool name, message and diagnostics to the user.",
    "TOOL_UNAVAILABLE": "Use the Bash CLI fallback in %s for this operation." % os.path.join(
        _plugin_root(), "docs", "reference", "INSTANCE-ALLOCATION-API.md"),
    "CATALOG_UNREADABLE": "Fix the TOML syntax or file permissions of the catalog named in the message, then call again.",
    "PATH_NOT_DIRECTORY": "Pass an absolute path to an existing directory.",
    "PROJECT_DIR_UNRESOLVED": "Pass a cwd inside a git repo or below an Odoo module or .odoo-ai-root marker, or - for work that has no repository - pass workspace (a name; diagnostics.workspaces lists the existing ones), or set ODOO_AI_PROJECT_DIR / ODOO_AI_WORKTREE_DIR.",
    "WORKSPACE_HAS_NO_WORKTREE": "A workspace has no git repository, so no worktree: call again with axis share or isolate, or drop workspace to check out a worktree of a repo.",
    "GIT_UNAVAILABLE": "git is not installed or not on the PATH of the odoo-local server: tell the user to install git (or fix PATH) and restart the session.",
    "GIT_FAILED": "Read stderr in diagnostics: git refused the read (for example an unsafe-ownership directory or a damaged repository). Tell the user what it says; ask git-toolkit:git-ops for the fact instead.",
    "SUBPROCESS_TIMEOUT": "The helper exceeded its time bound and was killed. A killed lease_release, lease_park or lease_gc is taken over by the next call on the same lease (its reclaiming marker names a dead pid), so retry that call once; after a timed-out lease_acquire call lease_list (scope mine) first and lease_release any lease your run holds but never received, then acquire again; for any other tool read diagnostics, then retry once or report to the user.",
    "SUBPROCESS_FAILED": "Read stderr in diagnostics, fix the cause it names, then call again.",
    "ALLOCATOR_OUTPUT_INVALID": "The allocator returned no JSON envelope; report diagnostics to the user and use the Bash CLI fallback.",
    "LEASE_NOT_SERVED": "Start the lease's server with instance_serve (lease_token), then call again.",
    "CLOUDFLARED_UNAVAILABLE": "Install cloudflared (https://github.com/cloudflare/cloudflared/releases) so it is on PATH, or let this machine reach github.com so the plugin can fetch it, then call again.",
    "TUNNEL_FAILED": "Read diagnostics.log_tail, wait a minute when it names a rate limit, then call again; report to the user if it fails twice.",
    "BASE_URL_NOT_SET": "Nothing is left running: read diagnostics.detail, make the lease's database reachable (instance_status), then call again.",
    "JOB_NOT_FOUND": "Pass a job_id that a job-starting tool returned on this machine; an unknown id has no record to read.",
    # odoo-media (scripts/mcp/odoo_media): the values come from the plugin's configured options
    "VALUE_NOT_CONFIGURED": "The plugin option named in diagnostics is not set in this session. Ask the operator to open /plugin, choose odoo-ai-agents, Configure, and fill in that option (the value never goes through the chat), then run /reload-plugins; call media_info to confirm it is set. If it was filled in and still shows false, the operator's subprocess environment scrub is stripping it: name it in the plugin options again with that setting off.",
    "SPEECH_NOT_CONFIGURED": "Run /odoo-ai-agents:odoo-setup voice to declare the speech endpoint, model and one voice per narration language; narration cannot run without it.",
    "SPEECH_FAILED": "Read the message (the endpoint's reply or unreachable). 429/503 were already retried: wait and call again one clip at a time; a 400 naming valid voice ids means the voice recorded for the language is wrong (odoo-setup voice); report anything else to the user.",
    "FFMPEG_MISSING": "ffmpeg is not on the PATH of this server: ask the user to install ffmpeg (the distro package, which also carries the drawtext filter) and restart the session; no clip can be normalised without it.",
    "YOUTUBE_NOT_CONFIGURED": "No valid youtube.toml: the video stays under the run directory and the user publishes it themselves; offer /odoo-ai-agents:odoo-setup youtube to declare a channel for next time.",
    "YOUTUBE_CHANNEL_UNKNOWN": "No channel is declared for this purpose: keep the video local, report its path and the declared purposes, and offer /odoo-ai-agents:odoo-setup youtube to add one. Never publish to another purpose's channel.",
    "YOUTUBE_FAILED": "Read the message: a 401/invalid_grant means the channel's consent must be redone by the operator (75-youtube.sh consent); a 403 quota or 429 means wait for the daily quota; anything else is reported to the user with the message. Do not retry an upload that returned a video id.",
    "LEASE_INCOMPLETE": "The lease row lacks the build fact named in the message. A shared lease records none (the declared render server owns them): build on an ephemeral or exclusive lease instead. Otherwise the lease was acquired before the catalog declared that fact: check catalog_read for the series/profile, run /odoo-ai-agents:odoo-setup if the fact is missing there, then lease_release this lease and lease_acquire a new one.",
    "VENV_MISSING": "The lease records no venv python because the catalog row for its series/profile declares none (the venv was never built or recorded): build and record it (/odoo-ai-agents:odoo-setup; step 45-venv.sh create-venv then record-env for that series and profile, see %s), then lease_release this lease and lease_acquire again - a lease keeps the python it was acquired with." % os.path.join(
        _plugin_root(), "snippets", "venv-resolution.md"),
    "PROFILE_MISMATCH": "Omit profile when you pass lease_token: the lease is served with the catalog profile it was acquired for. To serve another profile, lease_acquire a lease for that profile.",
    "LEASE_HAS_NO_PORT": "This lease reserved no HTTP port, and serving it or running its tests binds one: lease_release it (only if you own it; otherwise ask its owner for a lease with a port) and lease_acquire again with ports 1 (2 only for prefork), then repeat the instance_serve or instance_build call with the new token.",
    "BUILD_START_FAILED": "The build could not be started (see diagnostics); fix the cause named there and call instance_build again. Nothing is running.",
    "LEASE_NOT_ADOPTED": "This parked lease is anchored to another session. If it is YOUR run's lease (lease_find with state parked and your run_id returned its token), call lease_adopt with that token and your run_id, then call instance_serve again; if it is not your run's, leave it alone and lease_acquire your own.",
    "SERVE_FAILED": "Read diagnostics.stderr: the spin-up names the cause on its `x BLOCKED:` / `x PREFLIGHT FAILED:` line. Fix that cause and call instance_serve again; nothing it started is left running.",
    "SERVER_WIDE_CORE_UNKNOWN": "A complete server-wide set must be passed - the catalog declares server_wide_modules for this instance, or your call adjusts the set with server_wide - but the series' core --load default could not be read from its Odoo checkout, so the set cannot be stated (it replaces Odoo's default). Nothing was started. Do not pass --load yourself: ask the user to declare the instance's odoo_root via /odoo-ai-agents:odoo-setup (catalog_read shows the row), then lease_release this lease, lease_acquire a new one and call again.",
    "SERVER_WIDE_MODULE_NOT_FOUND": "A module in server_wide.include (diagnostics.modules) has no module directory where Odoo looks for addons for this lease (diagnostics.searched: its addons path, then the checkout's core addons). Nothing was started. Check the technical name (Odoo Semantic check_module_exists); if the module lives in a repo the lease does not carry, lease_acquire a lease whose addons_path holds it, then call again with that lease.",
    "SERVER_WIDE_NOT_APPLIED": "Your lease's server was already running, launched with another server-wide set (diagnostics.running), so this call's server_wide could not change it. lease_park this lease (it stops the server and keeps the database), then call instance_serve again with the same server_wide: the resumed server is launched with that set.",
    "DEV_SERVER_NOT_APPLIED": "Your lease's server was already running without developer features (or they could not be read), so this call's developer_server could not change it. lease_park this lease (it stops the server and keeps the database), then call instance_serve again with developer_server: the resumed server is launched with them.",
    "MEMORY_CAP_NOT_APPLIED": "Your lease's server was already running under another memory cap (diagnostics.running_mb; null = it could not be read), so this call's memory_cap_mb could not change it. lease_park this lease (it stops the server and keeps the database), then call instance_serve again with the same memory_cap_mb: the resumed server is launched under it.",
    "MEMORY_CAP_UNSUPPORTED": "A per-call memory cap was asked for an instance that runs in docker mode, where the compose file owns the server's limits. Nothing was started. Call instance_serve again without memory_cap_mb; to limit that server, set the limit in the compose file.",
    "DEV_SERVER_UNSUPPORTED": "A developer server was asked for, and the lease's Odoo checkout declares no --dev option in its tools/config.py (or the instance runs in docker mode, where the compose file owns the command line). Nothing was started. Call instance_serve again without developer_server: edit-and-reload is not available on this series, so restart the server (lease_park, then instance_serve) to pick up a code change.",
    "ODOO_SOURCE_FACT_UNKNOWN": "The build needs an option fact Odoo declares in its own checkout (odoo/tools/config.py; openerp/ on the oldest series) - the message names it - and the lease's checkout does not state it: its odoo_root is undeclared or points at no complete Odoo checkout, and no addons_path entry leads to one. Nothing was started. Do not pass the flag yourself in extra_args (an extra_args flag is checked against that checkout too): ask the user to declare the instance's odoo_root via /odoo-ai-agents:odoo-setup (catalog_read shows the row), then lease_release this lease, lease_acquire a new one and call again.",
    "I18N_EXPORT_NEEDS_DEMO": "An export must come from a database where every exported module was installed WITH its own demo data (the modules' demo records carry translatable terms too), and this one holds none - or not for the modules in diagnostics.modules_without_demo (read from the database; diagnostics.facts_source says so, or \"leases\" when it could not be read and no build recorded demo). Demo cannot be added to a database afterwards: lease_acquire a new lease, call instance_build op init demo on with languages = your target languages, job_wait it, then call instance_i18n_export on that lease.",
    "I18N_LANGUAGE_NOT_LOADED": "Every language you export (and en_US) must be loaded in this database - the message names the missing ones. Call instance_build op update on this lease with the same modules and languages including them, job_wait it until languages_loaded lists them, then call instance_i18n_export again; a language job_wait reports in languages_failed is not a code this Odoo knows.",
    "I18N_EXPORT_FOREIGN_MODULES": "This database holds installed modules that are not in an exported module's dependency closure and are not server-wide (diagnostics.foreign names them per exported module; the other modules of the same call count as foreign too), and Odoo writes the text of a module installed beside the exported one - a bridge's longer field help, the fields it adds to the module's models - into that module's catalog under its own ids. Nothing was started. Export one module per database: lease_acquire a new lease, call instance_build op init demo on with modules = that one module, languages = your target languages and skip_auto_install true, job_wait it, then call instance_i18n_export for that module alone on that lease; repeat per module.",
    "MODULE_SHADOWED": "The module named in the message exists in more than one directory of the lease's addons path (diagnostics.paths; Odoo's core addons count too). Odoo's export walks the source of every copy, so the catalog would carry the other copy's references and terms. Nothing was started. Tell the user which copies exist and ask which one is meant; the fix is a catalog addons_path that holds exactly one (/odoo-ai-agents:odoo-setup), then a new lease - never delete a copy yourself.",
    "DATABASE_BUSY": "Another job is still running on this database (diagnostics.job_id, with its op and lease): one build or export runs on a database at a time. Call job_wait with that job_id until its result is not timeout, then call this tool again - whether or not that job is yours; never release or park a lease you did not acquire to free the database.",
    "TEST_DB_HAS_DEMO": "On this series automation tests never run on a database that holds demo data, and this lease's database holds demo data (read from the database itself, or - when it cannot be read - recorded by a build on any lease of it, e.g. the one a forwarded INSTANCE_HANDLE came from; diagnostics.facts_source says which). Leave that database to its demo/acceptance use; for the tests lease_acquire a new ephemeral lease (ports 1) and call instance_build op test test_mode fresh on it - omit demo, a test build always runs with the series default (or first op init demo off, then op test test_mode reuse, again omitting demo).",
}

# Allocator codes re-worded for an agent that calls TOOLS, not the allocator CLI. Meaning and code
# stay the allocator's (scripts/lib/allocator.py ERROR_CODES); only the instruction changes.
TOOL_REMEDIES = {
    "USAGE": "Correct the argument named in the message, then call again.",
    "SERIES_REQUIRED": "Pass series (X.Y) explicitly; nothing is picked for you. catalog_read lists the declared series.",
    "ADDONS_PATH_OVERRIDE_INVALID": {
        "default": "Pass addons_path entries that are existing absolute directories.",
        # allocator.py CORE_ADDONS_MISSING: the entries exist, but none holds the Odoo checkout's
        # core addons the catalog row declares, so every module depending on one fails at load.
        "reasons": {
            "core-addons-missing": "Your addons_path drops the Odoo checkout's core addons (named in the message). Keep the catalog row's addons_path (catalog_read shows it) and replace only the entry that covers this repo with your worktree path, then call again (lease_acquire, or instance_serve).",
        },
    },
    "NO_INSTANCE_CATALOG": "No instance catalog (instances.toml) declares any instance: run /odoo-ai-agents:odoo-setup to declare the series' instance (catalog_read shows which catalog is read), then call again.",
    "NO_INSTANCE": "No catalog instance matches that series/profile: check with catalog_read, or declare one with /odoo-ai-agents:odoo-setup.",
    "EXCLUSIVE_CONFLICT": "That database is held exclusively by another lease: use mode ephemeral for an isolated database, or retry later. Never release a lease you did not acquire.",
    "PORT_POOL_EXHAUSTED": {
        "default": "Every pooled port is held (diagnostics.fields.holders names the holders): lease_release or lease_park a lease YOU acquired, then call lease_acquire again. A holder that is not yours keeps its ports until its own run releases it (a parked one: until its run adopts it or its park budget lapses): report the holders to the user, who alone can release another run's lease or give the pool more ports (port_pool_size on the instance's row of the catalog file catalog_read names). Never edit the catalog yourself.",
        # allocator.py PORTS_BUSY_OUTSIDE_REGISTRY: diagnostics.fields.holders is EMPTY - no lease
        # holds a port of this pool, yet none can be bound (TIME_WAIT, or a process the allocator
        # does not track). Releasing or parking a lease changes nothing here.
        "reasons": {
            "ports-busy-outside-registry": "No lease holds a port of this pool (diagnostics.fields.holders is empty), yet none can be bound: the ports are held outside the lease registry (TIME_WAIT, or a process the allocator does not track). Retry shortly; if it persists, report to the user.",
        },
    },
    "ADDONS_PATH_WORKTREE_MISMATCH": "Your cwd is a different worktree of a catalog addons repo: call lease_acquire again with addons_path = the catalog row's addons_path (catalog_read shows it) with the entry that covers this repo replaced by your worktree path.",
    "NO_CREATEDB": "The database role may not CREATE DATABASE: ask the user to grant CREATEDB, or pass no_create true if you create no database, or mode exclusive and say in your report that isolation is NOT provided.",
    "CREATEDB_UNDETERMINABLE": "CREATEDB could not be determined: run /odoo-ai-agents:odoo-setup for this series (declares python/odoo_root/db_run_mode) or start the cluster, then call again.",
    "DB_AUTH_DENIED": "Odoo cannot authenticate to Postgres: run /odoo-ai-agents:odoo-setup.",
    "DB_UNREACHABLE": "The Postgres cluster did not answer: start it (or ask the user to), then call again.",
    "RUN_ID_REQUIRED": "Pass run_id: the run id you were given (INSTANCE_HANDLE.run_id, or the run_id of your own earlier lease). Never invent one; if you were given none, report NEEDS_CONTEXT(RUN_ID).",
    "DB_NAME_REFUSED": {
        "default": "The db_name you chose for your throwaway database cannot be granted: pass another db_name, or omit it for a minted one.",
        # allocator.py NAME_REASON_*: ephemeral + db_name only; no lease was written in any case.
        "reasons": {
            "no-create": "no_create true creates no database, so there is no throwaway to name: omit db_name (or omit no_create).",
            "name-invalid": "That db_name is not an accepted database name: start with a letter or digit, use at least two characters, and only letters, digits, underscore, hyphen and dot; then call again.",
            "catalog-database": "That db_name is a database the instance catalog declares (catalog_read shows them), so it is never a throwaway: pass a different name, or use mode exclusive to work on the declared database.",
            "name-held": "Another lease already holds that db_name (diagnostics.fields.holders names it): pass a different name, or retry once that lease is released. Never release a lease you did not acquire.",
            "database-exists": "A database with that name already exists on the cluster, and a throwaway is never adopted: pass a name that does not exist yet, or use mode exclusive to hold the existing database.",
            "existence-undeterminable": "Whether that database exists could not be determined: run /odoo-ai-agents:odoo-setup for this series (declares python/odoo_root/db_run_mode) or start the cluster, then call again; or omit db_name for a minted name.",
        },
    },
    "RECLAIM_IN_PROGRESS": "The lease is being released or reclaimed right now by another call (lease_list shows state reclaiming): do not retry the mutation; call lease_list again in a minute - once the lease is gone it is done, and if it is still listed unchanged, report it to the user.",
    "LEASE_NOT_FOUND": "No lease has that token: call lease_list (scope mine) for the tokens this session holds.",
    "NOT_OWNER": "You did not acquire this lease (its run_id is another run's): leave it alone. Release, park or adopt only leases whose run_id is yours; a forwarded INSTANCE_HANDLE is consumed, never released.",
    "DROP_FAILED_KEPT": "The database could not be dropped, so the lease was KEPT: run /odoo-ai-agents:odoo-setup for this series (repairs the drop surface), then call lease_release again; if it still fails, report the diagnostics to the user.",
    "SHARED_NOT_PARKABLE": "A shared lease cannot be parked and needs no teardown: leave it for its readers (lease_gc reclaims it once its server is gone); lease_release it only when the user explicitly asks to stop that render server.",
    "NOT_RUNNING": "The lease is already parked (or its registry row is orphaned), so there is nothing left to park and parking again would only re-stamp its budget: to use it again call instance_serve on it (a parked lease resumes); when you are done with it, lease_release it.",
    "NOT_PARKED": "The lease is not parked: call instance_serve normally.",
    "RESUME_RACE": "Another caller already resumed this lease and its server is running: call instance_serve again with the same lease_token - it attaches to that server and returns its url. If it still refuses after that server has had time to start: lease_park the lease, then instance_serve it again.",
    "DB_GONE": "The parked lease's database no longer exists: lease_release it, then lease_acquire and instance_build a fresh instance.",
    "WRONG_HOST": "The lease was recorded on another host: operate on it from that host, or lease_acquire your own.",
    "PID_NOT_ALIVE": "The server pid is not alive here: call instance_serve again; report to the user if it keeps failing.",
    "OWNERSHIP_UNPROVEN": "The launched server could not be proven to belong to this lease: report diagnostics to the user; do not retry blindly.",
    "NOT_FOUND": "Nothing matches: lease_acquire your own lease.",
    "LEASE_ADDONS_MISMATCH": "That parked lease was built from another tree than yours (the message names both addons paths), so resuming it would serve other code. To resume it deliberately, call lease_find (state parked) with addons_path = that lease's addons_path, then lease_adopt with the same addons_path; otherwise lease_acquire your own lease for your tree.",
    "NO_ANCHOR": "This server has no session anchor (server_info anchor.exported is false): tell the user; leases still work but are protected only by their server pid.",
    "UNSPECIFIED": "Read diagnostics.stderr, fix the cause it names, then call again; report to the user if unclear.",
}

# Used only for a code that is in neither table (a new allocator code this server predates).
FALLBACK_REMEDY = "Read message and diagnostics, fix the cause they name, then call again; report to the user if the cause is unclear."

_ALLOCATOR_TABLE_NAMES = ("ERROR_CODES", "ERROR_TABLE")
_lock = threading.Lock()
_allocator_cache = []  # [dict] once loaded; a list so the loader can fill it in place


def _lib_dir():
    return os.path.join(_plugin_root(), "scripts", "lib")


def _normalize_allocator_table(raw):
    """Accept {code: "remedy"} or {code: {"remedy": ..., ...}}; drop anything else."""
    out = {}
    if not isinstance(raw, dict):
        return out
    for code, val in raw.items():
        if not isinstance(code, str):
            continue
        if isinstance(val, str):
            out[code] = val
        elif isinstance(val, dict) and isinstance(val.get("remedy"), str):
            out[code] = val["remedy"]
    return out


def allocator_codes():
    """The allocator's named-code table as {code: remedy}; {} when allocator.py is absent, fails to
    import, or exposes no table. Loaded once, then cached."""
    with _lock:
        if _allocator_cache:
            return _allocator_cache[0]
        table = {}
        path = os.path.join(_lib_dir(), "allocator.py")
        if os.path.isfile(path):
            try:
                import importlib.util
                spec = importlib.util.spec_from_file_location("odoo_local_allocator_codes", path)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                for name in _ALLOCATOR_TABLE_NAMES:
                    if hasattr(mod, name):
                        table = _normalize_allocator_table(getattr(mod, name))
                        break
            except Exception as exc:  # a broken allocator must not take the server down
                sys.stderr.write("odoo-local: allocator error table unavailable: %s: %s\n" % (type(exc).__name__, exc))
                table = {}
        _allocator_cache.append(table)
        return table


def table():
    """The merged table {code: remedy}, where `remedy` is a plain string or a reason-split dict
    (see the module docstring and `remedy_for`): allocator remedies, overridden by their
    TOOL_REMEDIES translation, overridden by a server code (a server-code collision is logged, so
    the server's own contract for its codes can never be silently redefined)."""
    merged = dict(allocator_codes())
    merged.update(TOOL_REMEDIES)
    for code in merged:
        if code in SERVER_CODES and merged[code] != SERVER_CODES[code]:
            sys.stderr.write("odoo-local: error code %s defined by both server and allocator; server remedy kept\n" % code)
    merged.update(SERVER_CODES)
    return merged


def remedy_for(code, diagnostics=None):
    """The remedy string for `code`. When the table entry is a plain string, that string. When it
    is a `{"default": ..., "reasons": {...}}` split (see the module docstring), the `reasons` entry
    named by `diagnostics["fields"]["reason"]` when one matches, else `default` - so a caller that
    passes no diagnostics (or a reason the table does not split on) still gets a sane remedy."""
    entry = table().get(code, FALLBACK_REMEDY)
    if not isinstance(entry, dict):
        return entry
    reason = ((diagnostics or {}).get("fields") or {}).get("reason")
    reasons = entry.get("reasons") or {}
    if reason and reason in reasons:
        return reasons[reason]
    return entry.get("default", FALLBACK_REMEDY)


class ToolError(Exception):
    """Raised by a tool handler; the protocol layer turns it into an isError tool result."""

    def __init__(self, code, message, diagnostics=None):
        Exception.__init__(self, message)
        self.code = code
        self.message = message
        self.diagnostics = diagnostics if diagnostics is not None else {}

    def payload(self):
        return {
            "error": {
                "code": self.code,
                "message": self.message,
                "remedy": remedy_for(self.code, self.diagnostics),
                "diagnostics": self.diagnostics,
            }
        }


# JSON Schema of the error envelope; every tool's advertised outputSchema admits it (see protocol.py).
ERROR_ENVELOPE_SCHEMA = {
    "type": "object",
    "required": ["error"],
    "properties": {
        "error": {
            "type": "object",
            "required": ["code", "message", "remedy", "diagnostics"],
            "properties": {
                "code": {"type": "string"},
                "message": {"type": "string"},
                "remedy": {"type": "string"},
                "diagnostics": {"type": "object"},
            },
        }
    },
}
