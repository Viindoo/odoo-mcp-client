# Where a captured artifact goes

Every capture (screenshot, DOM or heap snapshot, trace, Lighthouse report, video, GIF) names an
absolute path under the `<ISOLATE_DIR>` or `<SHARE_DIR>` your brief gives or you resolved
(`${CLAUDE_PLUGIN_ROOT}/snippets/state-root-resolution.md`) - never a relative path, a path inside
a repo, or no destination.

1. **Reusable across runs** (visual-regression baselines, the doc-illustration cache):
   `<SHARE_DIR>/visual/...`.
2. **Run-scoped** (everything else, and the default): the `<ISOLATE_DIR>` subpath your own steps
   name (the ISOLATE list of that file holds every one); a
   capture no skill owns goes to `<ISOLATE_DIR>/visual/adhoc/<slug>/`.
3. **A committed module deliverable** (`<module>/static/description/...`, `<module>/doc/...`) is
   never a capture destination: the image is moved from ISOLATE to where the target document
   resolves it (`${CLAUDE_PLUGIN_ROOT}/skills/_shared/doc-capture-mechanics.md` § Place finals
   where the target doc resolves them), then committed through `git-toolkit:git-ops`.

**Per browser family.** The destination is the path parameter of the capture tool. A playwright
trace (`browser_stop_tracing`) and a pagecast `.webm` (`stop_recording`) have none: move the path
they return into `<ISOLATE_DIR>` at once. Console and network listings come back inline: write
what you keep under `<ISOLATE_DIR>` so the report cites a path.

**A refused path** is never retried with a relative one.
- A hook deny: re-issue the call once with an absolute path under the directory it names (or as
  it says); denied again, stop `BLOCKED` quoting the deny.
- A server refusal ("Access denied", "outside allowed roots") of an absolute path under your
  resolved dirs: stop `BLOCKED(browser MCP flags outdated)` with the remedy "run
  /odoo-ai-agents:odoo-setup browser, then restart the session".

**The state root cannot be resolved:** chrome-devtools captures without `filePath` (the image
attaches to the response) and the report's evidence field says `inline (state root unresolvable)`;
playwright and pagecast, which always write a file, do not capture and return
`BLOCKED(state root unresolvable - cannot place evidence)`. An observation that was made is not
downgraded to UNVERIFIED for this reason alone.
