# Changelog

All notable changes to the Odoo MCP Client are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [8.25.1] - 2026-12-27

### Changed

- Instruction files: an agent loads less for the same rules. The plan reference of `odoo-intake`
  is two files by reader - `plan-mode-schema.md` for the planner, `plan-run.md` for the main agent
  that runs the plan. The tables that pick the model and effort of an agent launch are
  `skills/_shared/launch-tiers.md`; `concurrency-guard.md` keeps what a running worker needs. The
  design templates left the body of `odoo-solution-architect` for a reference it reads when it
  writes a design. The parameter reference of `odoo-instance` holds only what the skill body
  leaves open, the scenario-design techniques are a reference of `odoo-acceptance`, and the symbol
  currency check and the era boundaries no longer restate tool signatures or how a tool works.
- A skill that only launches an agent lists no tool that only the agent calls: 93 declared tools
  left 16 skills, and `make deps-check` fails when one comes back.
- Scripts report each decision as a value beside the sentence a person reads - the Python the venv
  step suggests, the verdict of each rung of the local database auth step, the way out of a
  refused capture destination, a code per finding of the frontend static checks, an error code
  and step number from the video recorder, the owning argument of a refused build flag - and the
  tests assert that value.
- Setup and instance scripts wait less and start Python fewer times: a wait begins with a short
  pause that doubles up to its previous interval, the browser-family check starts the interpreter
  3 times where it started it 23, and an exclusive instance spin-up reads the lease registry once.

### Fixed

- `make validate` fails when `claude plugin validate` rejects a plugin; it printed the "CLI not
  found" notice and passed.
- Instruction sentences that disagreed now say one thing: when code review accepts a
  `cr.commit()`, what the frontend coder does with a lint that failed or did not run, who writes
  the tests of a forward-port node, and several citations that named a section that does not
  exist. A data-holding field, model or XML ID removed or renamed on a released series is a
  review finding.
- The remedy of a lost resume race names the action that works: serve the lease again.
- Tests: the suite fails when the Python floor of an MCP server or of the developer venv script
  is removed, when a shipped script imports a package outside the standard library without
  handling its absence, and when the concurrent runs of the ETHOS hook do not overlap; four tests
  that passed without checking their rule now check it.

## [8.25.0] - 2026-12-27

### Added

- The `odoo-ai-agents` plugin runs on a Python of its own: one interpreter, Python 3.12 or newer,
  under `<state root>/python/`, shared by every installed version of the plugin. The new setup
  step `02-python` builds it with `uv` (which downloads a Python when the machine has none new
  enough) or from a host Python that new; a SessionStart hook builds it when that needs no
  download and otherwise says once to run the setup. Hooks and scripts put it first on `PATH`
  (`scripts/lib/shared_python.sh`), and the three bundled MCP servers start through
  `scripts/run-python.sh`. Until it exists, or when it stops working, everything runs on the
  host's `python3` as before. Odoo and the instance virtual environments keep their own
  interpreter. A machine with no network needs `uv` or Python 3.12 or newer installed for the
  build.

## [8.24.1] - 2026-12-26

### Changed

- CI: the macOS run of the test suite is a workflow of its own, `tests-macos`, and `validate`
  asks GitHub for no macOS arm64 runner. A commit is published once `validate` is green, so a job
  GitHub gives no arm64 runner can no longer hold a release back. `tests-macos` runs on the same
  events as `validate` and its jobs are started again by the same rule when GitHub stops them; a
  red `tests-macos` run is read on the pull request, before the merge. The two-image alternation
  between attempts is removed: GitHub left the same share of jobs without a runner on each image.
- Instruction files: an agent loads less on each run. The code reviewer reads the coding
  guidelines in its mechanical pass only. The design principles are three files by reader:
  `user-first.md` (the bar every actor applies), `change-hygiene.md` (versions, migration scripts,
  retirement) and the design principles proper, so an agent or skill that needs the first no longer
  loads the rest. Where a screenshot or a recording goes is `capture-destination.md`, out of the
  state-root contract. `odoo-instance` keeps its inline path in a reference of its own and reads
  the full parameter table only for a parameter its own list leaves open; the run-tests procedure
  of `odoo-instance-ops` is a file read for that operation. `odoo-instance-ops` and `odoo-planner`
  are inside the size limit of an agent body, and the planner no longer reads other agents' files.
- Tests: the suite guards the same rules with fewer tests (7,457 -> 7,394 collected) and asserts
  what the code decides - an exit code, an error code, a field, a path - where it asserted how a
  message was worded. During a test session `python3` is the interpreter that runs pytest, so the
  scripts and hooks under test run on the venv's Python on a developer machine as on CI.

### Fixed

- CI: the install check and the pin preview ask again, a bounded number of times, when a host
  fails a request for a moment - the read of the live marketplace catalog, Claude Code's own
  fetches (adding a marketplace, installing a plugin) and the GitHub API calls of the preview. One
  `503` from the catalog host ended the install check as "cannot run" and left a master commit
  unpublished until the job was re-run by hand. A refusal that stands (`404`, access denied, a body
  that is not a catalog) is still reported after one request, and a catalog with an entry that is
  not an object is reported as unreadable instead of as plugins that do not load.
- Instruction files: `odoo-acceptance` no longer points at a file that does not define
  `BROWSER_MODE`; `odoo-impact-recon` names where its two thresholds are, reads the source when the
  index is unreachable and returns its grounding line; the inline path of `odoo-instance` holds the
  one copy of the `instance-ops` block the skill needs, equal to the agent's.

## [8.24.0] - 2026-12-25

### Changed

- The review-fix loop is one bounded round, stated once in `snippets/fix-round.md` and used by
  every flow that fixes findings (the plan tail, module upgrade, rebase, data migration, PR
  monitoring). A fresh architect rules each finding against the source before anything is fixed
  (`MODE: ruling`): confirmed with its cause and origin, not a defect, a question for its finder,
  a decision for the requirement's owner, or debt. A round admits what a run reproduces, what a
  written rule decides, security and data-loss defects, and, from a gate's first report, what is
  traced in the source; everything else real is fixed once in a closing pass that the reviewer
  reads once and may only keep or revert. A cause is closed on the log of a run, never on a
  reading of the diff. A cause is not patched a third time and no fourth round runs: the open
  causes and the debt list go to the human with a recommendation, or, unattended, the run delivers
  with the list in the PR body (it ends blocked on an open security or data-loss cause). The
  count covers every review and gate of one change. Every finding names its basis (`ran`, `traced`, `rule`); one without a basis is
  a question, never a severity. The open round is written to the run file and named again after
  a context compaction.
- A requirement is checked by a run before a human approves it. Before the SRS gate a tester
  runs every requirement and every acceptance criterion on the software without the change
  (`MODE: BASELINE`: the series' core and the neighbouring modules for a new feature; the prior
  series and the target core for an upgrade), and a second architect reviews the SRS; the design
  is reviewed the same way before its gate. What core or a setting already delivers is not built
  and gets no test. Each acceptance criterion names its basis - the requester's words, the
  platform source, a hand computation, or kept behaviour with its source or baseline run; an
  outcome without a basis is an open question. Recon searches core for each thing the change
  expects to add, by purpose, and records what it searched. An expected value is changed only by
  its author, on a platform source, the prior series' source or a baseline run; the change is
  listed and written back to the SRS. Oracle readiness leaves a file.
- Written conventions are checked by a script at the hand-back, not left to memory.
  `scripts/lib/convention_gate.py` reads the lines a change adds and blocks on the rules whose
  hits on real changes were measured true at least 95 times in 100 (a `sudo()` in production
  code without its reason, a ticket number in a comment, a banner or separator comment, a test
  user created without the test-user helper) and warns on the exact shapes measured on too few
  cases (history wording from a closed list, commented-out code, an unregistered test file, a
  translation call in a test, a break record that breaks a test file or shows no failure, and
  others). `odoo-coder`, `odoo-frontend-coder` and `odoo-test-writer` run it before they return,
  and a hook runs it again on their hand-back: a `DONE` report whose work still has a blocking
  hit is refused once with the lines to fix. The mechanical review pass and the closing pass of
  a fix round run the same script; what a pattern cannot decide is listed by the script for the
  reader. The rules that reviewers and orchestrators read two ways are rewritten where they
  live: where the reason of a `sudo()` or a `cr.commit()` may stand, what a test may assert
  about a message, which "before" wording is history and which is a record's state, and what
  counts as a requirement label. The break record of a test has one fixed row shape, in a file.
- Three rules for test code, stated in `snippets/test-behavior-contract.md` § Test code is not
  product code and checked by the same script: a Python test contains no `raise` (it fails by an
  assertion, skips by the framework's skip, and makes a stand-in fail through the mock's own
  mechanism), test code calls no translation function, and a test never clears or invalidates a
  cache - a user cannot, and the framework's request helpers, `Form` and `assertRaises` already
  reset what a request would. Each rule names the cases the measurement showed it must keep
  (a stand-in that decides by its arguments, a class-level skip, a test's own SQL, a query-count
  measurement, a cache as the subject); a kept case carries a comment naming it, and the rules
  bind the lines a change adds.

## [8.23.4] - 2026-12-25

### Fixed

- Setup: every write to a user's configuration file follows one rule - one backup of the file as
  it was (in the shape the 30-day pruning removes), an atomic write under the file's lock, and a
  symlinked file stays a link whose target receives the change. The skill-listing budget step
  replaced a symlinked settings file with a regular file and kept backups nothing ever removed;
  the `instances.toml` writers of the setup steps (new row, key update, reset) kept no backup,
  overwrote the backup of the same second, or wrote without the lock.
- CI: a `validate` job GitHub stopped at its time limit is started again once, on the run's first
  attempt (a job no runner picked up keeps its four re-runs). The run that published 8.23.3 ended
  cancelled because one job spent its 15 minutes on a slow package mirror, and the commit stayed
  unpublished until that job was re-run by hand. A run a person or a newer push cancelled is left
  alone.
- CI: a push to master whose run ends not green and is not started again ends the after-validate
  workflow run red, naming the commit that was not published and the jobs in the way.
- git-toolkit 0.11.13 -> 0.11.14: the files of a large-change run live in a run directory outside
  the repository (the recipe kept them inside it behind an ignore rule, against the rule that an
  agent leaves no working file there), and the `git-surveyor` result block carries the whole
  list when no findings file is named.

## [8.23.3] - 2026-12-25

### Fixed

- Claude settings: the plugin no longer writes a Bash permission rule for
  `scripts/lib/resolve_project_dir.sh`, and a session start removes the ones its releases wrote -
  two for each cached plugin version, twenty on a machine with ten versions cached. Agents
  resolve the project directory through the `project_dir` tool, so no agent ran the command
  those rules allowed. A session still running an earlier release writes them again at its own
  start; the next start of this version removes them.
- Settings backups: every write keeps its own copy of the file as it was, also when several
  session-start hooks write in the same second (they shared one copy, and the states in between
  were lost). A backup is aged from when it was made: a copy an earlier release made of a
  long-unchanged file was removed before its 30 days.
- After a settings update the session-start hooks say one thing - start a new session - where
  two of them said to restart Claude Code.
- Forward-port: the two passages that ask git-ops for a file list say that the request names the
  file the list is written to.
- CI: a job no hosted runner picked up is started again four times at most, five attempts in
  all, where it was twice, and the macOS test jobs alternate between their two arm64 images on
  each of them. The run that published 8.23.2 went green on its last attempt.
- git-toolkit 0.11.12 -> 0.11.13: the result block of `git-operator` allows `findings_file: n/a`,
  as the blocks of the other two agents do.

## [8.23.2] - 2026-12-24

### Fixed

- Session start: the hooks that keep the Claude settings in step with the plugin (state-root
  permissions, browser permissions, auto-mode entries) finish in about a second. Each
  started one process per rule, entry or repository, so its cost grew with the cached plugin
  versions and the catalog: with several versions cached the state-root hook ran 26 s against
  its 8 s limit, was cancelled at every session start, and the permission rules and auto-mode
  labels of a new plugin version were never written. Each hook now does its job in one process
  and writes the settings file at most once; a start with nothing to write takes no lock.
- Settings backups no longer pile up: one write makes one backup, and a backup the plugin made
  is removed once it is older than 30 days and beyond the five newest. A backup made by another
  tool or by the user is never touched, and an existing backup is never overwritten.
- A session opened outside a project, or in a home directory that is itself a repository, gets
  no error line from the state migration hook, and the state root is never migrated into itself
  as if it were a project's old state folder.
- CI: a pull request ended red whenever GitHub assigned no hosted macOS runner to one of its jobs
  in time. A run asks for at most two macOS arm64 runners at a time, and a macOS test job no
  runner picked up is started again on the other arm64 macOS image, not on the one that had no
  machine. The browser-deps verification for macOS 15 and macOS 26 on arm64 rides on the macOS
  test jobs, each on the image its job runs on.
- git-toolkit 0.11.11 -> 0.11.12: one rule for the findings file (an agent writes one only at a
  path the brief names; otherwise its result block carries the result) where the instruction
  files contradicted each other; a launcher is told that a child's result arrives as a notice,
  between its tool calls or on a wake; a CI job log is read per job through the API.

## [8.23.1] - 2026-12-24

### Fixed

- CI: every pull request installs the plugins of its own commit in Claude Code and fails when one
  does not load (`make install-check`, `scripts/install_check.py`), on Linux and on macOS. The
  job it replaces ran only after a merge, installed the commit the marketplace already pinned
  and passed when a plugin was listed, also one that failed to load. The install settings are
  read from the live catalog of the marketplace, so a dependency on a plugin of another
  marketplace that the catalog does not allow fails the check and names the missing entry.
- CI: after `pin-sha.yml` publishes a commit, it waits until Claude Code's own copy of the
  catalog shows the pin, installs the published plugins and fails, with the notification, when
  one does not load.
- CI: a pull request shows what the marketplace pin would decide for it once merged
  (`scripts/ci_pin_preview.py`, read-only).
- git-toolkit 0.11.10 -> 0.11.11, and the install instructions: the `github` plugin that
  `git-toolkit` depends on is installed with it only on a machine that knows the
  `claude-plugins-official` marketplace; the README says how to add it where it is missing.

## [8.23.0] - 2026-12-24

### Added

- `/odoo-ai-agents:odoo-setup state` (step `38-project-state`): lists the per-repository state
  folders under the state root with the repository each was made for and whether it still exists,
  and removes the ones the operator chooses. Every folder now records that path
  (`.source-path`); a folder whose repository may sit on an unplugged disk, or that predates the
  record, goes only when named. `scripts/lib/project_state.py` is the command behind it.
- `scripts/lib/module_ledger.py`: the module coordination ledger is read and written by this
  command alone (claim, state, heartbeat, release, list), where the launching agent used to
  compose shell lines.

### Fixed

- Module coordination ledger: an entry ends. It is removed at the next claim once its worktree no
  longer exists, or 30 days after it became `done` or `failed`; a run releases what it claimed
  and did not build, and the human can release the entry of a dead run. Before, nothing removed
  an entry, and a `claimed` entry of a dead run kept every later run from claiming that module.
- Hooks on a Mac: a hook that needs only the end of a transcript reads it from the end on a host
  without `tac` too (stock macOS has none). There it parsed the whole file, so on a long dispatch
  the gate that blocks a subagent ending with a live lease spent a third of its timeout on reading.
- CI: the test suite runs as three concurrent jobs per OS (the serial pass and two shards of the
  parallel pass), so a build is no longer as long as both passes on macOS one after the other;
  every job has a time limit; each test job prints its 25 slowest tests.
- CI: `pin-sha.yml` publishes a master commit to the marketplace only after its `validate` run
  ended green, when plugin content changed since the commit pinned now, and never moves the pin
  backwards. Before, it pinned on push, before the build of that commit had run.
- git-toolkit 0.11.9 -> 0.11.10: each git agent's own file says where its working files go and
  that they are removed before the report - a message file or a download was left in the
  caller's directories; a commit message file is a working file, not a file beside a findings
  file that often does not exist; the findings file is written when the brief names its path;
  `git-ops` tells the caller that the primary checkout is never the place of a commit.

### Fixed

- git-toolkit 0.11.8 -> 0.11.9: a commit is created by a sonnet `git-operator` - the tier table
  names the op, which it left to the cheapest tier before, and that tier kept a supplied subject
  as a list of nouns cut to the length limit. A supplied subject is checked against the whole
  subject rule (business outcome, imperative sentence, length), not its tag alone, and one that
  fails is written again, never cut to fit; a message states only what the request or the diff
  says.
- CI: a newer push to a pull request cancels the `validate` run of the push before it, and a
  job GitHub cancelled because no hosted runner picked it up is started again, twice at most,
  when no job of the run failed on a runner. Since the test suite also runs on macOS, about one
  macOS job in five ended that way and left the run red.

## [8.22.1] - 2026-12-23

### Fixed

- `odoo-local`: a catalog row that declares no `port_pool_size` gets a pool of 100 ports (it
  was 10), so several sessions working in parallel on one machine no longer run out. When leases
  of other runs hold the whole pool, the `PORT_POOL_EXHAUSTED` remedy tells the agent to report
  the holders to the user and names `port_pool_size` (#377).
- Hooks: a transcript record whose structured tool result is not an object (an `Agent` call the
  harness cancelled, for one) no longer hides a lease a child agent handed up. Before, the
  release of that lease was denied, and the teardown and hand-back gates let an agent finish
  with the lease still live.
- Odoo 20 guidance, corrected against the 20.0 source after an acceptance run on a real
  instance:
  - `skills/_shared/odoo-frontend-fidelity.md` has the OWL 3 era of series 20 (props through
    `useProps`, `proxy` and `signal` state, component members through `this.` in templates,
    `t-call-slot`, and what the OWL 2 forms do there); the `.js` row of every series index
    points at the era of its series.
  - `coding_guidelines/20.0/tests.md`: a module's own test tag runs both JS unit suites of
    `web` on that module's tests; tagging the suites under `web` ran the tests of `web`.
    `snippets/odoo-build-facts.md`: a re-run on an existing database runs no JS unit suite.
  - `snippets/access-groups-conventions.md`: a privilege points at the top-level category.
  - `snippets/new-module-manifest.md`: the keys the manifest lint checks are read from the
    lint's own list in the checkout, a key every sibling module states stays, and a scaffolded
    file the series does not load is deleted.
  - `snippets/odoo-version-pivots.md`: a Binary field also takes a `{'filename', 'content'}`
    dict.
- `odoo-coder` asks for its node's commit and leaves the number of commits to the repository's
  convention; it asked for exactly one, against the Odoo convention of one module per commit.
- `odoo-instance-ops` runs a request that follows its report as a new dispatch; it answered
  that its run had ended.

## [8.22.0] - 2026-12-23

### Added

- Odoo 20 coding guidelines (`skills/_shared/coding_guidelines/20.0/`), from Odoo's 20.0
  guidelines: access rights and record rules as rows of `ir.access.csv`, the `populate/`
  directory, and the series' test rules (a test class runs after all modules are installed unless
  it says otherwise; Hoot is the only JavaScript runner).
- `snippets/odoo-version-pivots.md` records what series 20 changed, each row checked against the
  20.0 source: the single access model `ir.access`, `_table_sql`, `BinaryValue`, typed
  system-parameter getters, `env.website`, the install phase of a test class, and what it removed
  (`ir.model.access`, `ir.rule`, `odoo.osv`, `ir.attachment.datas`, `get_param`,
  `SingleTransactionCase`, QUnit). `snippets/access-groups-conventions.md` covers the single
  access model.
- `skills/_shared/coding_guidelines/INDEX.md` § Where to look: which source answers which
  question, and Odoo's developer reference by topic on the branch of the series. A series with no
  guideline directory uses the nearest one below it.
- `snippets/upg-conventions.md`: a series upgrade runs the target checkout's `upgrade_code`
  scripts before the first hand edit.

### Changed

- Every series index (`coding_guidelines/<series>/INDEX.md`) names the sections to read for a
  file type (`python.md § Imports, § Programming in Odoo`) where it named whole files, and a
  guideline file over 100 lines opens with a Contents line. Writing a model now reads about
  23 kB of guidance where it read about 62 kB.
- Agents, skills and snippets that named `ir.model.access`, `ir.rule` or an at-install test
  default state the rule in a form that holds on every series (`odoo-coder`,
  `odoo-code-reviewer`, `odoo-backend-debugger`, `odoo-doc-writer`, `odoo-impact-recon`,
  `odoo-security-audit`, `odoo-platform-design-principles.md`, `ODOO-TESTING.md`,
  `odoo-era-boundaries.md`).
- `snippets/xml-view-conventions.md` holds only its own rule, what an inherited view anchors on,
  and every series index names it.
- The orchestration lint reads the guideline series from the directories, so a new series needs
  no code change, and its version-claim rule covers series past 19.
- `NOTICE` credits the Odoo documentation the coding guidelines reproduce (CC BY-SA 4.0).
- git-toolkit 0.11.7 -> 0.11.8: commits in an Odoo repository follow Odoo's git guidelines - one
  module per commit unless the parts work only together, a lowercase subject sentence that
  carries the reason, a body that names the affected part and explains why, the guideline's four
  reference forms, and each tag with the guideline's meaning. The shared convention no longer
  asks to capitalize a subject.

### Fixed

- Series indexes pointed at sections of `odoo-version-pivots.md` under names no heading has; a
  test now fails an index that names a missing file or section.
- `odoo-forward-port` (`references/fp-phase-p9-p12.md`) named the wrong snippet for the rule on
  a test run on an existing database.

## [8.21.0] - 2026-12-22

### Added

- `memory_cap_mb` on `instance_build`, `instance_serve` and `instance_i18n_export`: the memory cap
  of that one call, applied to the launcher's limit and to Odoo's own option. `extra_args` refuses
  `--limit-memory-hard`.

### Changed

- One launched Odoo process is capped at a quarter of the machine's memory, at least 8 GiB and
  never more than half (formerly half), and is what the kernel takes first when the host runs
  out. A build, test, export or server launch on a machine short of memory waits for room
  (`ODOO_AI_MEMORY_RESERVE`, `ODOO_AI_MEMORY_WAIT_MAX_S`) and reports how long; nothing is killed
  to make room.

### Fixed

- `/odoo-ai-agents:odoo-setup listing` (step `35-skill-listing-budget`) measures every manifest
  form a plugin may use: `skills` as a path or an array, added to the default `skills/` scan,
  `commands` as a path, an array or a map, and a `SKILL.md` at the plugin root; an entry reached
  twice counts once, and a plugin whose manifest cannot be read is skipped and named
  (`SKIPPED_PLUGINS`) while the others are measured. It crashed on an array and undercounted a
  custom path (#376).
- `hooks/ensure-ethos-import.sh` no longer loses or duplicates content of the user's `CLAUDE.md`
  when several sessions start at once after a plugin update: each run composes the whole file
  beside the target and publishes it in one rename, only when the target is unchanged, and the
  managed block is replaced where it stands. The settings writers of step `34-auto-mode` replace
  each array in one locked write, and the state migration no longer removes another run's staging
  copy.
- `ODOO-AI-ETHOS.md`: a question, an objection or a discussion goes to whoever gave the work - the
  human, the launching agent or the session that sent it - never past them to someone else.
- `odoo-instance` (`references/worktree-addons-path.md`): a worktree of a repository the catalog
  row does not list is built with its module directory prepended to the row's addons path; the
  build is refused only when a module of the build is not found there.
- git-toolkit 0.11.6 -> 0.11.7: each agent declares a default `effort`, so a launch that passes
  only `model` no longer inherits the caller's.

## [8.20.1] - 2026-12-22

### Changed

- Writing tests (`snippets/test-behavior-contract.md`, `odoo-test-writing`): before a test is
  written the classes that cover the touched models are read, a new test joins the class that
  already arranges its data, and a test there that cannot fail for a rule of the module (no
  assertion on what the module decides, a repeated scenario, a frozen snapshot) is removed or
  merged in the same change and named in the report; a test that guards a rule of its own stays.
  A new section, What a test costs: shared records are built once per class, `setUp` holds only
  what a rollback does not restore, only the records the rule needs, the lightest test class.
- `odoo-instance-ops` no longer owes a worklog entry (its decisions are the `notes` line of its
  block) and the dispatch brief drops the `WORKLOG` field.
- git-toolkit 0.11.5 -> 0.11.6: `git-operator` states its launch rule, the worktree lock and the
  positional self-check once each.

### Fixed

- `odoo-gap-analysis`: a row the orchestrator's check disproves goes back to its worker; a worker
  that covers several functions is labelled by the most demanding; the report is written in the
  user's language; a total whose minimum is 0 reads `up to <max> days`; the next step carries
  `odoo_version` and the workspace name.
- `project_dir`: the refusal's message names the `workspace` route, not only its remedy.
- `ODOO-AI-ETHOS.md` no longer announces a range of principle numbers it does not hold.

## [8.20.0] - 2026-12-22

### Added

- `project_dir` takes a `workspace` name for work with no repository (a consultant's question, a
  bid): its artifacts get a durable state directory that a later session reaches by the same name.
  A refusal lists the existing names.

### Fixed

- `odoo-gap-analysis` proposes `odoo-planning` only when there is code to write (`meta.plan_only`:
  an `extension` row and nothing that needs a design); a list of `standard` and `config` rows ends
  `DONE`, and the `odoo-implement-feature` workflow ends there too. It groups requirements by the
  `business_function` values of the taxonomy, and one worker that covers several takes the tier of
  the most demanding.
- `snippets/state-root-resolution.md` no longer sends the artifacts of work with no repository to
  the session scratchpad, which the same file reserves for throwaway output.
- `snippets/project-facts-resolution.md` says how a profile is named when no instance is declared.
- `skills/_shared/concurrency-guard.md`: Mode B is the weighted budget for any skill that names
  it; the file-set rule applies to the workers that write to a shared module.

## [8.19.1] - 2026-12-22

### Changed

- An `odoo-instance-ops` launch loads less text: the agent body drops the operations table that
  restated the per-operation file, and the detail every build and test run needs is a file of its
  own (`snippets/instance-ops-build-detail.md`), so a test run no longer reads the procedures of
  the other operations.

### Fixed

- `odoo-gap-analysis` and `odoo-gap-analyzer` agree: the worker writes its matrix only (a report
  file only when the brief names `REPORT_PATH`), returns `next: []`, and owns the grounding ladder
  the skill used to restate with a different fallback. The skill passes `model` and `effort`. A
  one-field extension with no logic is tier `S`; `standard` and `config` say which needs a setup.
- `snippets/dispatch-brief.md` asks for `effort` beside `model` on every launch.
- `snippets/state-root-resolution.md` says where the artifacts of work with no repository go (a
  consultant's question): the session's working directory becomes the project.
- `snippets/permission-denial.md`: a part or a narrower version of a refused call is the same
  call.
- `snippets/instance-ops-operations.md` pointed at agent sections that do not exist.

## [8.19.0] - 2026-12-21

### Added

- `snippets/configuration-before-code.md`: design lists the configuration that meets a
  requirement before code is designed; a wrong result is reproduced and classed `configuration`,
  `code` or `both`; acceptance covers each configuration branch a change touches. The architect,
  the gap analyzer, the coder, the reviewer, the QA planner, both debuggers and the fix round
  (new `configuration` origin) apply it.
- Rules added to the existing contracts: platform design principles (an approved design is
  evidence, company behaviour copies core, the app settings shape, stored computes and access,
  no silenced check), tests (a backend tour goes through the menus and needs its bundle), the
  forward-port merge, module migration scripts, the instance handle, documentation after a
  change, demo data layering, the language of text for humans, and the translator.

### Changed

- A module upgrade reviews the comments, docstrings and tests of the whole module (reviewer field
  `WHOLE_MODULE`); its convention reads intent first, then reuses, then writes, and changes
  behaviour only on a proven defect.
- `skills/_shared/debug-method.md` is shorter and lists the traps of measurement.
- A finding about how a screen looks is shown for approval when a human follows the run, and
  fixed directly in an unattended one.
- git-toolkit 0.11.4 -> 0.11.5: a working branch that fell behind its base is rebased onto it,
  never merged with it; a fallback for a pull request edit that fails.

### Fixed

- The auto-mode entries name the trusted roots once and say that the access rules, record rules,
  groups, guards and audit models in the product's code are the product's own; the session-start
  hook updates them by itself only for a new plugin version or changed machine facts, and a
  changed rule wording waits for `/odoo-ai-agents:odoo-setup auto-mode`.
- A call the permission classifier refuses is neither reshaped nor designed around; only an
  option nobody asked for is dropped.
- On macOS, stopping an instance waits until the server's process group is gone; a permission
  error for a group whose ended processes are not reaped yet is not taken as its end.

## [8.18.3] - 2026-12-21

### Fixed

- The frontend gate (`verify-frontend.sh`) runs its Python checks with the interpreter of the
  series it checks: `--python` or `VERIFY_FRONTEND_PYTHON`, else the `python` of that series' row
  in the instance catalog. A reference check the interpreter cannot run for want of a library, and
  an eslint run that linted no file, end `CANNOT-VERIFY`, never `PASS`; files under a
  dot-directory are linted.
- `snippets/venv-resolution.md` states one rule for every Python run over a series' code, plugin
  checks and agent-written scripts included, and forbids removing a shared interpreter.
- The docs-site build (`build_compare.py`) bounds its Sphinx workers by the memory available (at
  most 4, never below 1) whatever the documentation Makefile defaults to; `--workers` or `WORKERS`
  passes an explicit value through, and the result states the count used.
- The hooks and setup steps run on the macOS system shell (bash 3.2): the two source-write and
  lease gates and the delegation reminder no longer fail to parse there, the instance profile,
  spin-up, prerequisite, permission and operation steps no longer stop on an empty list, and a
  build's lint scope is computed there as on Linux.
- `build_compare.py stop` recognises a stopped docs server on a host with no `/proc` (macOS).
- A served instance starts on a host with no `setsid` program (macOS): the spin-up itself makes
  the server the leader of its own process group.
- The `test` operation finds Odoo's shutdown line where `wc` pads its count with blanks (macOS),
  so a server that lingers after its tests is ended there as on Linux.
- The hooks that read a transcript filter its lines in Python, and the teardown and hand-back gates
  ask all their questions in one read, so they stay inside their timeout on a long session with many
  tool calls, on a slow host and whatever `grep` it ships.
- Stopping an instance waits for every process of the server's group, and kills the ones that do not
  answer: a worker that outlived the main process could still hold the database when it was dropped.
- `snippets/odoo-bin-resource-limits.md` states that macOS does not enforce the address-space
  limit, so a launch there runs with no cap.
- After a context compaction the notice names the subagent-launching skills the session invoked,
  earliest first, so the skill running the work is invoked again when Claude Code did not
  re-attach it; it no longer lists instruction files to read again.
- The summarizer's instructions are the section "Compact Instructions" of `ODOO-AI-ETHOS.md`,
  which Claude Code reads from CLAUDE.md content at every compaction; the PreCompact hook prints
  the same section.
- The brief reminder adds the "Family deltas" row of the agent being launched, and each text is
  said once per context window when several agents are launched in one turn.

## [8.18.2] - 2026-12-10

### Fixed

- A build or an export is judged by its result, not by a log line that reads like a failure: the
  languages a database has loaded are `languages_loaded` / `languages_failed`, the files an export
  wrote are its `exports`, and Odoo's info line that a module has no translation for a language
  (a catalog of code terms only) is not a translation error.

## [8.18.1] - 2026-12-10

### Fixed

- The notice after a context compaction names the plugin instruction files the session printed
  through a shell read command or read from another installed version, a source checkout or a
  worktree of the plugins, not only those opened with the Read tool under the running plugin.

### Changed

- The `odoo-i18n` skill, its recipe and the `odoo-translator`, `odoo-gap-analyzer` and
  `odoo-installable-prober` agent bodies hold the same rules in about half the text.

## [8.18.0] - 2026-12-10

### Added

- Unattended runs, with nothing to switch on: when Claude Code runs the session with no human
  present, or the request says to decide without asking, every approval gate takes its recommended
  option and records the decision, outward or irreversible actions (a merge, a protected branch, a public
  publication, deleting what the run did not create) are set aside, and the run ends with the list
  of what waits for a human.
- The rules for writing a brief are added to an agent's context at its first launch of a plugin
  agent in each context window (`hooks/remind-brief-rules.sh`).
- `speech_transcribe` takes `save_words` and leaves the word timings beside the narration clip;
  captions are timed from that file.
- `/odoo-produce-video` can be invoked by the model.

### Changed

- A choice an agent can rank and reverse is taken and reported instead of asked; a finding inside
  the goal is fixed and reported, one outside it is reported with a recommendation.
- The rebase and module-upgrade skills no longer stop for approval before the push and the pull
  request: the approved plan covers them. A plan node that fails twice is set aside and the nodes
  that do not depend on it run on.
- After a compaction the notice lists the plugin instruction files the session had read and the
  run in progress; it no longer asks to invoke skills again, which Claude Code re-attaches itself.
- `/odoo-ai-agents:odoo-setup` and the session-start keeper write an allow rule for every tool of
  the `odoo-local` and `odoo-media` servers except `lease_gc`, `youtube_upload`,
  `youtube_set_privacy` and `youtube_delete`, so auto mode never refuses a lease, a build, a serve
  or a give-back.
- `odoo-modules-upgrade` carries a standing scope, so a request only names the modules and the
  target series: the cluster is the named modules plus their dependencies not yet installable on
  the target, in every repository; the design proposes improvements and module merges or splits
  as rows of the plan; the plan proposes the widest documentation target the project is set up
  for; there is one PR per repository, brought onto the latest target branch before every push;
  a defect met in an already-installable dependency is fixed in the same PR.
- An upgraded module's comments, docstrings and existing tests are brought to their contracts as
  a whole, not only the lines the upgrade adds. The test contract gains three rules: test users
  come from the series' test-user helper, test code never calls a translation function, and a
  module that only serves tests is named `test_<name>` and exists only when the owner of the
  behaviour cannot hold the test. A comment about something the code no longer has is removed
  with it.
- `odoo-forward-port`: a forwarded test whose intent a test of the target already guards is
  merged into that test or dropped, for a module that is installable on the target; a forwarded
  test that expects a different result than the target's test is reported, not merged.
- Agent descriptions and `ODOO-AI-ETHOS.md` are shorter.

### Fixed

- git-toolkit 0.11.3 -> 0.11.4: an agent no longer adds an option that skips the repository's hooks
  on its own; a failing hook is fixed within the brief's scope or returned with its output.
- Captions no longer fall back to an even split when the narration pauses at commas.
- The recorder submits the login form itself when the page holds another form, and skips the
  language switch when the user already lands in the scene's language.
- `video_publish.py speedup` shortens an end hold logged past the end of the clip.
- `narration_check.py --map` and `pronunciation.py selfcheck` read the storyboard map merged with
  the machine registry.
- A report of `odoo-instance-ops` that hands its lease to the caller is delivered on the first
  hand-back.

## [8.17.0] - 2026-12-03

### Added

- The README and the YouTube setup state that the tool uses YouTube API Services with the operator's
  own OAuth client and where the data goes, link the YouTube Terms of Service and the Google Privacy
  Policy, and say how to disconnect a channel.
- `youtube_check` and the upload dry run return `upload_notice`, the certification YouTube's API
  Terms require where an upload is confirmed; the one question of the `video-produce` publish gate
  shows it. The upload takes `made_for_kids` (no by default, never asked) and the command-line
  upload `--made-for-kids`.

### Fixed

- A title over 100 characters or a description over 5000 is refused before anything is sent; it was
  cut silently. So is a text with `<` or `>`, which YouTube rejects.
  `video-produce` checks every language before the gate.
- A privacy change keeps the video's other status fields (made for kids, embeddable, license); it
  reset them. It ends a scheduled publication.

## [8.16.3] - 2026-11-23

### Fixed

- `odoo-coder` returns one line per step of its procedure, each holding what only that step
  produces (the guideline sections applied, the recon file, a break record per behaviour test,
  the verdicts of its runs, the impact map, the commit range and diff file); a line it cannot
  fill is a step it does now or marks `not done: <reason>`. Its launcher sends a return that
  lacks a line back once. The impact recon is due only when the node changes an existing symbol.
- The mechanical review writes one line per check, with its findings, `clean: <evidence>` or
  `not done: <reason>`, and one line per guideline file; the behaviour review repeats only a
  check marked `not done`. A question the checkout answers is no longer passed on as
  `NEEDS_JUDGEMENT`. The effort table names the mechanical review: `medium`.
- Rule 3 of the business taxonomy looks past glue and base modules: `productivity` and
  `platform` answer only when no level of the dependencies gives another function.
- git-toolkit 0.11.2 -> 0.11.3: deleting a local branch whose commits another branch or a remote
  holds, or that were merged as equivalent patches, takes no backup; neither does an op that
  only adds commits.

## [8.16.2] - 2026-11-23

### Fixed

- A reviewer runs no git, yet a resumed round handed it a commit range to read a fix from. The
  coder's commit request now writes the diff of its range to a file and the coder returns it; the
  mechanical review of a build node and every resumed round receive that file.
- The mechanical review of a build node rules a behaviour test that sets a user-entered field
  through `create` or `write` instead of the form, so the node's coder corrects it before the
  range is integrated; the behaviour review no longer raises it at the tail of the run.
- The business function of a module whose category names none is read from the modules it
  depends on, one level at a time, not from the nearest module flagged as an application:
  `productivity` and `platform` answer only when a level gives nothing else, and two functions
  at one level are settled by the module's name and summary or left `UNKNOWN`.
- An acceptance oracle states an expected list or count over the records its fixture creates, so
  demo data and the records of earlier scenarios do not change a verdict. A tester runs an
  observation again on a database without the module only when the triage asks for it, and the
  triage opens the source line that shows who owns a behaviour itself.
- A document written for a human keeps every diacritic and the script of its language.
- The plan schema's contents line lists each section once, and the plan's `A4` comment points at
  the step of `odoo-acceptance` that decides it.
- git-toolkit 0.11.1 -> 0.11.2: a file a brief asks for is written at the exact path it names, and a tree is
  never made to look clean by changing the repository's ignore rules, hooks or configuration.

## [8.16.1] - 2026-11-23

### Fixed

- A review of a change that has no coder (a pull request, a pasted diff) no longer reports a
  missing break record: the mechanical pass asks for the record only where the change comes
  with a coder's impact map. The fix list takes its `origin` from the closed set, a test of the
  change being `code`; `NEEDS_JUDGEMENT` is an open question for the next pass, never a
  severity; and the review of a pull request diffs against the merge base of its head and its
  base branch, so a merged pull request still shows its change.
- `odoo-forward-port` P0: the source and the target are the remote-tracking refs the one git-ops
  request brings up to date, and `range.md` carries each module's commits, so the module map
  survives a resumed run. The recon findings hold one line per tier, and a lint-only module
  records `lint-only` as its tier and resolves a merge conflict to the source side.
- The coordination ledger of new modules belongs to whoever launches the node's coder - the plan
  runner for a build node of a plan, `odoo-coding` otherwise - so a plan run claims its new
  modules and classifies an unresolved manifest dependency.
- `odoo-acceptance` builds the verify scope before it checks the oracle, so the planner receives
  the scope manifest its brief requires; the planner reads access rules the index does not hold
  from the checkout of core.
- The business function of a module is derived by rule, not from a table of category strings:
  its name, then its manifest category read by meaning from the last segment back, then the
  application it extends - so a category that a new series or a vendor regroups needs no new
  row. The
  first writer of a run's worklog has the sweep command in the worklog contract, and the
  architect's write boundary names its worklog entry. A path written `<slug>-<date>` is defined:
  the intent slug alone, then the date as `YYYY-MM-DD`.
- git-toolkit 0.11.0 -> 0.11.1: removing a worktree takes a backup only when its HEAD holds
  commits that no local branch and no remote holds.

## [8.16.0] - 2026-11-23

### Changed

- Review findings are fixed once, by cause, after one triage. The plan runner launches the
  mechanical pass (R1) on each build node's range when the node returns and resumes that node's
  coder before the range is integrated, so a test-hygiene finding no longer costs a fix round at
  the tail; the default tail starts at R2. R2 writes a fix list in its report - one item per
  cause with its origin (`code`, `pre-existing`, `platform`, `oracle`, `msgid`, `environment`),
  the evidence of the cause or the word `hypothesis`, and what "fixed" looks like. One contract,
  `snippets/fix-round.md`, replaces four descriptions of the round: wait for every gate, triage
  once by resuming R2 with the acceptance and UI reports, check the evidence of each item bound
  for the coder, resume the coder once, verify only what the fix touched, and after a fix that
  does not hold bring a proven diagnosis instead of another patch. A CRITICAL or HIGH finding on
  behaviour states its scenario; R1 asks for the break record of each behaviour test and no
  longer rates the coder's citation block.
- Acceptance rules a verdict only on a scenario of the oracle. An expected value about behaviour
  that exists without the change - who may open a screen, what a core control does, which
  transitions core allows - is the platform's, read from the index or the source; an oracle that
  merely assumed otherwise is corrected before the run. What a tester notices outside the oracle
  is an observation, listed apart from the bugs with whether it reproduces without the change,
  and its origin is decided at the triage.
- The SRS states the problem only. Its template lives in
  `skills/odoo-solution-design/references/srs-template.md` with the line between the SRS and the
  design: roles, business rules, observable outcomes and acceptance criteria per role or flow in
  the SRS; models, fields, methods, files, overrides, migration scripts and delivery steps in the
  design. The SRS review mode reports design content as a finding, and the design skill sends
  such an SRS back before the human sees it.
- `instance_build` takes `skip_auto_install`: the tool passes the option where the lease's Odoo
  checkout declares it and reports `applied`, or `unavailable` on a series that declares none.
  `--skip-auto-install` inside `extra_args` is refused like the other build facts.

### Fixed

- `odoo-instance-ops` no longer drops a requested flag because the index does not list it: only
  the lease's checkout says whether a series has a flag, and `instance_build` refuses an
  `extra_args` flag the checkout does not declare before anything starts. The option reader also
  reads options declared through a wrapper call.
- `enforce-resumed-handback` blocks only the turn an unanswered request started, once per
  request. A message to the peer that asked counts as the answer, and a wake that reaches an
  agent that had already stopped is never blocked for an older request, so two subagents can no
  longer keep resuming each other.
- `odoo-forward-port`: a module that is not installable at the target has one written path
  through every phase (`snippets/fp-installable-false.md` § Lint-only lane), and a batch with no
  installable module verifies through the lint gate and has its own acceptance escape. The
  conductor runs no git at P0: one git-ops request writes the range, each module's descriptor
  flags at both refs and a conflict forecast to `range.md`.
- A guide video is never embedded on a module's App Store page or in its manifest video link:
  those take the marketing video of the page's language, and the `docs` channel description no
  longer names the App Store.
- git-toolkit 0.10.2 -> 0.11.0: a merge forecast and the content of a file at a ref are reads the
  read-only surveyor serves.

## [8.15.1] - 2026-11-20

### Fixed

- A group's xml id has one form in every instruction file: `group_<mod>_<name>`, the form core
  Odoo's own groups take. The per-series guideline carried the upstream text's
  `<module_name>_group_<group_name>` while the access-groups snippet used the core form, so coders
  wrote either and the reviewer reported the disagreement as a finding. An existing group keeps
  its id.
- Empty state folders no longer pile up under `<state root>/projects`: at session end a
  per-worktree folder, then a project folder, that holds nothing but empty folders and that
  nothing touched for a day is removed. A folder with any file or link is never touched, and
  resolving a removed folder creates it again.

## [8.15.0] - 2026-11-19

### Added

- A throwaway database can carry a name of the caller's own: `lease_acquire` in mode `ephemeral`
  honours `db_name` when the name is valid, exists nowhere on the cluster, is declared by no
  catalog row and is held by no lease (`DB_NAME_REFUSED` with its reason otherwise). The lease is
  an ordinary ephemeral one: a release drops the database, a park keeps it. An `exclusive`
  acquire that names a database which does not exist yet is granted with a
  `database_will_be_created` warning, because no tool drops the database it creates.

### Changed

- The manifest `images` list of a module opens with the designed store cover and goes on with
  captures of the module's main screens, for the stores that show the whole list as a gallery;
  a store that shows one image shows the cover. The captures are the English ones already under
  `static/description/assets/`, written by the store-page work; a module with no screen keeps the
  cover alone. The reference gate no longer flags a list with more than one entry, and flags an
  entry after the first that is not a file of `assets/` (#345).
- The store cover is rendered at 1280x640 and the cover gate refuses one wider than 1280 px: a
  store shows a cover about 630 px wide, and more pixels only weigh on the page.
- The reference gate flags a store page that embeds the cover (`PAGE_EMBEDS_COVER`): a store
  shows the cover above the page, so the page showed it twice. A page a run writes never embeds
  it; on a page that embedded it before the run, the docs work proposes the capture to put in
  its place and makes the edit only when the human approves.
- The public address of `instance_expose` belongs to the lease, not to its server: it stays the
  same through `lease_park`, an update build and the next `instance_serve`, so an OAuth redirect
  or a webhook is registered at the third party once. `lease_release`, `instance_unexpose` or a
  reclaim of the lease closes it; `lease_park` no longer does. While the server is down the
  address answers with an error.
- Module docs and the videos they embed are produced before the change's push in an upgrade and
  a forward-port too, as in a planned change: one push carries code, docs and video links. A
  product defect seen on a screen while documenting or recording is reported as a finding and
  goes through the fix loop before the push.
- The pre-PR lint gate also installs and tags every `test_` module the catalog row loads
  server-wide, so a deployment's own CI validations run before the push.
- The system prompts of `odoo-coder` and `odoo-code-reviewer` fit the agent body limit; the
  reviewer reads its resumed-round procedure from a reference file.

### Fixed

- `odoo-coder` writes, and `odoo-code-reviewer` checks, a group record rule whose `perm_*` flags
  stay within the access rights of the rule's own group: an omitted flag is set, and the rules
  of a user's groups are OR-ed, so a rule on a read-only group that keeps `perm_write` widens
  what a user who also holds a writing group may write (#340).
- The `odoo-instance` skill no longer promises to drop a database the run did not create: a
  `drop` is the release of the run's own lease, and any other database is the human's to remove
  (#341).
- An unlisted or private upload to a configured channel, the push of the run's own branch and
  its pull request are covered by the approved plan and wait for no confirmation; the planning
  gate contract names the actions that do (#343).
- A database name with a letter outside ASCII is refused at spin-up on every host. Under most
  UTF-8 locales the shell read the accepted ranges through the locale and let an accented or a
  full-width letter through, while the same name was refused under the C locale.
- A tutorial video reaches the module guide: `odoo-doc-illustration` takes `GUIDE VIDEO` beside
  `VIDEO`, and `odoo-doc-writer` links the video of a guide's language at the end of its
  overview.
- A selector wait in a recorded scene ends at the moment the page itself saw the element show.
  The recorder used to stamp it when its own process heard of it, later than the frame by more
  than one frame on a busy machine.

## [8.14.0] - 2026-11-17

### Added

- Docs site: the screens of a language show the business its readers run - their country's
  companies, addresses and currency, with foreign partners and currencies where the subject
  itself crosses a border (`skills/odoo-doc-site/references/demo-data.md`). A `seed` row of
  `odoo-doc-site-writer` prepares the capture database once and records what it prepared; every
  writer and every later run follows that record, and browser acceptance judges the images
  against the same principle.
- A leased instance can get a temporary public HTTPS address: `instance_expose` /
  `instance_unexpose` (odoo-local) open and close a Cloudflare Quick Tunnel to the lease's port
  - no account, no domain, no Docker; `cloudflared` is taken from PATH or fetched on first use -
  record it on the lease as `public_url` and point the database's `web.base.url` at it. A
  release, a park or the server stopping for any reason closes it. Agents open one when the
  human follows the session from elsewhere and has to look at the instance, or when it is asked
  for (`snippets/public-address.md`); the two tools are allow-listed by the setup step that
  writes the plugin's permission rules.

### Changed

- Every server the spin-up launches runs with Odoo's database manager off (the option is read
  from the checkout; a checkout that does not state it is served as before).
- Sessions that run different versions of the plugin no longer undo each other's entries in the
  user's configuration. The Bash permission rules are written per installed version directory;
  the auto-mode entries carry the version that wrote them and the newest one owns its array; an
  ETHOS import that names a newer installed version is kept. Releases that already shipped
  leave the rules and the auto-mode entries of this version alone; they still rewrite the ETHOS
  import while one of their sessions starts, and the next start of this version restores it.
- `lease_find` (state parked) returns `skipped_leases`: each parked lease it passed over with the
  reason as data (`database-gone`, `other-tree`, `condemned`, `reclaim-in-progress`,
  `other-host`), whether or not another lease is then found. `lease_park` returns
  `database_exists`, so a caller knows when the lease it parked has no database to resume into.

## [8.13.0] - 2026-11-17

### Added

- App Store page: a FEATURES section (the catalog as a list to scan, grouped by area of work, with
  a closing group for what the module guarantees beyond functions), EXTENSIONS as a section of its
  own, and a TECH section shown only when the module needs something Odoo itself does not install
  (`scripts/lib/module_requirements.py`, which compares the manifest's `external_dependencies` with
  the checkout's own requirements). The page names no Odoo or product version: the stores show it.
- Store cover: `odoo-icon-design` designs it (`odoo-icon-designer`, `MODE: cover`) as one product
  cover at 2:1 that reads at the size of a store card: the product name as the largest element
  and one flat illustration from the module's icon, in the vendor's palette and in the family of
  the vendor's other covers, never a screenshot; the only entry of the manifest `images` list.
  `icon_gate.py render --size WxH` renders it and `icon_gate.py cover --svg` gates it (the name's
  size, no large raster image, a preview at card width).
- App Store page: an INSIGHTS section after WHAT-CHANGES shows the module's reports and
  dashboards to the owner and the managers - one capture per report, titled with the management
  question it answers, as a carousel of two to five slides that never starts by itself, with an
  index that lists every report. The reference gate knows the carousel (`CAROUSEL_*` findings;
  slides do not count in the page's image budget), and the feature catalog marks a report
  (`type: report`, `answers`).
- `snippets/management-insight.md`: a design proposes, per management role, the reports and
  dashboards the change's data should feed - an existing one adjusted or extended before a new
  one - as an SRS section the human settles at the SRS gate; a coder makes the data its node adds
  reachable in the existing reports and lists what it added.
- `snippets/vendor-facts.md`: the vendor's brand palette, logo and store pages are resolved from
  the brief, the project and author-profile records, the runtime's persistent memory, then one
  question whose answer is saved to that memory. The palette is read by role (`primary`,
  `secondary`, the state colours, text and surfaces): the primary carries the largest field, the
  secondary is an accent, a state colour is never decoration.
- Plans carry a `Video:` line beside `Docs:` and a `video` node in the default tail: a video is
  produced and uploaded unlisted before the docs that embed it, and `publish-videos` makes it
  public once the pull request merged. The watch URL also goes into the manifest key the vendor's
  modules use for a video link, and a video's description ends with the module's store links.
- odoo-media: `youtube_captions` attaches caption files to an existing video; `speech.toml` records
  a voice per video type and locale (`[tts.type_voices.<type>]`), picked by `speech_synthesize`
  through `video_type`.
- `video_publish.py`: `map-times` (times of one language's take mapped onto another's by event
  boundaries), `tempo` (a narration's speed changed after synthesis), `speedup --trim-head` and
  `--narration` (the blank head cut, holds shortened to the narration), `sidecar --link`.
- `scripts/lib/state_sweep.py`: the one sweep of run-scoped state directories; it judges an entry
  by its newest file and prints what it removed.
- Acceptance: an `EXTERNAL` verdict for a scenario that needs a third-party system the environment
  cannot reach; it is listed for the human and stays outside the ACCEPTED rule.
- `check_orchestration.py` rule `[skill-model]`: a skill's frontmatter carries no `model:`.

### Changed

- The node partition is the planner's alone: a design describes work units with their dependency
  edges and tier hints (`## Work units`), as a proposal. `odoo-planner` sizes a node to what its
  owner delivers whole (it reads the definition of every agent a build node launches, so work a
  coder splits by itself is not split in the plan) and cuts the graph for parallel runs: edges
  only for real dependencies, the critical path and the nodes that run together stated in its
  return.
- Planning and image design run at opus (`odoo-planner`, `odoo-icon-designer`, the tier table).
  No skill sets a `model:` any more, so a conductor skill runs on the model of the session that
  invoked it.
- Giving a lease back no longer depends on the auto-mode classifier: the setup step
  `32-permissions-state-root` allow-lists the two odoo-local tools `lease_release` and
  `lease_park`; ownership stays enforced by the lease hook and the allocator. The teardown contract
  names the main agent as the last catcher of a handed-up lease, which it releases without asking,
  and `permission-denial.md` no longer tells an agent to restate and retry a refused call.
- The reference gate: a store page may hold 900 words; the manifest `images` list holds exactly one
  entry (`MANIFEST_IMAGES_COUNT`), a cover at 2:1 (`MANIFEST_COVER_RATIO`); a page that names the
  series is a finding (`PAGE_NAMES_SERIES`); a page no longer has to embed the cover.
- Forward-port: the run resolves the checkout the target series builds from and creates its
  integration worktree there; intent extraction launches `odoo-intent-extractor` at the triaged
  model (a fork always runs on its launcher's model, so the fork routes of forward-port,
  gap-analysis, deep-survey and BRL are fresh launches); the pre-adapt gate runs no test framework;
  the i18n reconcile reuses the source series' translations as translation memory; a port review
  receives the diff against the source series; defects the source series carries are listed at the
  final gate.
- A coder returns a `BLOCKED` of the instance route instead of leasing on its own; a proposed
  `Docs:` target states the reference gate's finding count; the `odoo-instance-ops` brief names
  the worklog.
- git-toolkit 0.10.1 -> 0.10.2: a backup is deleted once its rewrite is verified and the branch is
  pushed, merged into another local branch or its worktree removed; the principal branch of a
  clean primary checkout may be fast-forwarded to its upstream; the local copy of a remote branch
  tracks it under the same name; working files stay in the findings directory or a temporary one
  and are removed before the report; a listing a caller asks for is command output.

### Fixed

- Narrated videos: `fit` and `concat` produce an audio track with a continuous packet timeline,
  and `verify` fails a deliverable that has holes in it (`AUDIO_PACKETS`, `AUDIO_SAMPLES`); a take
  of any frame size is fitted to the publish profile.
- `sidecar`: caption cues follow the narration clip's own sentence starts; chapters start at
  0:00, last at least 10 seconds and come in threes or not at all; the description file holds
  only what the video's description shows.
- YouTube: captions are retried while the new video is not visible yet, and the result reports
  them per language.

## [8.12.2] - 2026-11-12

### Fixed

- A test run that passes with a WARNING in its log is not done. A CI that grades a build by its
  log reports such a build as passed with warnings, and test authors left expected logs
  unwrapped: the rule sat in one bullet of `odoo-test-writing` that only said when not to wrap,
  no reviewer read it, and no step treated a warning counted in a green run as unfinished work.
  `test-expected-log-contract.md` now states the obligation (capture with `assertLogs` when the
  log is the behaviour under test, mute with `mute_logger` when it is a side effect, never mute
  a log the test did not mean to cause) and its proof (the run counts no warning; every WARNING
  or ERROR line of the findings file is wrapped or fixed at its cause). The test row of every
  series' "By file type" table names the contract, so the coder and the reviewer read it;
  `odoo-test-writing` reads it before writing and its baseline run counts no warning;
  `odoo-coder` treats a warning counted in a run like a red run; `odoo-code-reviewer` R1 raises
  an unwrapped expected log as HIGH; `odoo-backend-debugger` reads a WARNING or ERROR line of a
  test run as a finding.

## [8.12.1] - 2026-11-12

### Fixed

- A mockup binds what the module decides, and the frame is illustration. A second real run showed
  the plugin itself stating how core lays out a phone screen ("header buttons fold into a menu")
  in the UI contract, the mockup reference, the mockup kit and the UI reviewer; on the series of
  that run core does not, so the design promised a layout no coder could build and the review
  raised it. The UI contract's § 5 now names what a mockup binds (view type, fields and actions,
  order, grouping, the module's wording, states, the phone's first screenful) and what is core's
  or the theme's rendering (navbar, control panel, search, header and statusbar layout, the frame
  of an empty state, colours, fonts, sizes). A difference no line of the module governs is noted
  against the design, never raised against the module or sent to its coder: `odoo-ui-reviewer`
  names what governs each difference and the plan's fix round keeps such a note out of the
  coder's findings. The mockup kit no longer folds header buttons at the phone width, and a
  design states nothing about the frame; with an instance of the series already at hand, a
  capture of a core screen of the same view type goes into the mockup sheets.
- The coder captures every state the mockup shows (empty, a new record, after the main action)
  at both widths, and the dark scheme at both widths; that run's coder captured the filled state
  only and the dark scheme at the desktop width only.

## [8.12.0] - 2026-11-12

### Changed

- `odoo-modules-upgrade`: a series upgrade settles the module's debt. A module cannot be installed
  on the target series before its upgrade lands, so no database of that series depends on how it
  behaves today. Every `TODO`, `FIXME`, `XXX` and `HACK` marker is settled in the upgrade whether
  or not it names a series (only one naming a later series waits; the "no series: ask the human"
  class is gone), code slower, more complex or more duplicated than the target series needs is
  rewritten, and "it was already there" is never a reason to leave a defect of an upgraded
  module or to call it out of scope.

### Fixed

- Findings of a real run of the screen discipline on a throwaway module. The UI contract's
  "look at what you changed" is a closed list: every changed screen at the desktop and the phone
  width, the dark scheme tried through the theme's own appearance switch before the cookie, one
  contact sheet per width (a desktop capture was unreadable beside a tall phone one), and a
  return that lists the captures per screen; the coder had built no sheet, skipped the desktop
  form and tried the cookie only. A build node that touches a screen runs at `sonnet` at least:
  the six-item haiku checklist says nothing about judging what a screen shows.
  `odoo-ui-reviewer` writes its whole report to a file (default `<ISOLATE_DIR>/reviews/<SLUG>.md`)
  instead of returning the only copy, opens every mockup capture, phone and dark included, and
  takes `ROLE_LOGIN` - a login of the role, or `create` on a database built for the review -
  which `odoo-ui-review` now passes. A design gate names the two mockup sheets.
- `odoo-i18n` exports one module per database (issue #315). With a sibling or a bridge installed
  beside a module, Odoo wrote the other module's field help, and the fields it adds to the
  module's models, into that module's catalog under its own ids. `instance_i18n_export` now
  refuses, before any job starts, a database holding an installed module outside an exported
  module's dependency closure and the server-wide set (`I18N_EXPORT_FOREIGN_MODULES`, naming the
  modules; the other modules of the same call count too). The skill and its recipe say one build
  per module, never siblings in one build, and the reconcile checks that a `msgstr` kept under a
  changed `msgid` translates the new source: Odoo applies a record's translation by xmlid
  without comparing the source text.

## [8.11.0] - 2026-11-12

### Added

- `/odoo-ai-agents:odoo-setup tmp` (step `36-claude-tmpdir`) offers to keep Claude Code's own
  temporary files - session scratchpads, background task output, pasted images, edit diffs -
  under the plugin's state root instead of the system temporary directory, which is
  memory-backed on many machines and is never cleaned by Claude Code. With the user's consent it
  creates the directory for the user alone and writes one `env` entry (`CLAUDE_CODE_TMPDIR`) in
  the USER settings file; a value the user already set, in the environment or in settings, is
  never changed, and the change applies to sessions started afterwards. The session-start check
  mentions the step once when the temporary directory is memory-backed and nothing is set. Each
  session end then removes, in that directory only, what a session left once nothing in it
  changed for 30 days. `ODOO_AI_NO_CLAUDE_TMP=1` opts out.
- `snippets/odoo-ui-contract.md`, the one set of rules for any change to a screen: paint with
  core levers only so a theme can restyle the module, keep both colour schemes working (core's
  dark bundle and its `*.dark.scss` pattern), lay out for the person entering data and for a
  phone first, look at the rendered screen before reporting, and how a mockup binds. It is
  reached through the "By file type" rows of the coding guidelines of every series, so whichever
  agent writes a view, a template, a stylesheet or a component reads it - the node's own coder
  included, which writes most of them.

- Whoever changes a screen looks at it. `odoo-coder` runs the static frontend gate and, after its
  whole-node run, opens each changed screen at the desktop and the phone width (and in the dark
  scheme when the instance has a theme that renders it), keeps the captures and a contact sheet
  with the node's files, and fixes what it sees before it reports. A plan's default tail has a
  `ui-review` node (`odoo-ui-review`, which builds its own demo instance) whenever the diff
  touches a screen; its findings join the fix round. `odoo-ui-reviewer` takes `SCREENS`, `ROLE`
  and `MOCKUPS`, captures both schemes where it can, and compares a screen with its mockup by
  structure and with core by classes and computed values.

- `verify-frontend.sh` checks the lines a change adds for values that fix a colour scheme: a
  literal colour in a stylesheet, a `style` attribute or JavaScript, and a class that keeps one
  scheme whatever the theme (WARN); and a `*.dark.scss` that its module's manifest leaves in a
  light bundle or registers in no dark bundle (BLOCK). Whether the series has a dark bundle is
  read from the `web` manifest of the checkout. A stylesheet-only change now runs the reference
  checks too.

- A design that touches a screen shows the screen. `odoo-solution-architect` adds `## Screens` to
  the design and, through `odoo-frontend-design`, makes a mockup for a new or rearranged screen
  (a self-contained HTML page built from the new mockup kit, with desktop, phone and dark
  captures and a contact sheet the design gate names) or a placement note for elements added to
  an existing screen. The mockup binds layout, order, wording and behaviour; the coder builds to
  it and the UI review compares the rendered screen with it.

### Changed

- `skills/_shared/odoo-frontend-fidelity.md` keeps the frontend eras, the OWL pitfalls and how to
  read a token's real value; its styling rules moved to the UI contract. A module may scope a
  custom property to its component with a core variable as fallback, and ship a `*.dark.scss`
  that overrides it, as core does.
- `odoo-frontend-design` is a short decision procedure for a screen (job, view type, rank, phone,
  core first) with two references instead of four.
- `odoo-coder` and `odoo-frontend-coder` read a file type's guideline row again when their
  context opens with a summary: a compaction keeps the agent's own instructions and drops every
  file it read by path.
- `ODOO-AI-ETHOS.md` #4: a brief does not override a written rule. An agent asked for something
  a contract, a guideline or an approved design forbids works to the rule and opens its report
  with the conflict and the file and section that rule it; the sender reads that section, then
  corrects the brief or names the human decision that allows the exception. A launcher that
  lost its conventions in a compaction is corrected by the agent that still holds them.
- The plan's `acceptance` node also runs for a diff that only changes a stylesheet or a
  template. Outside a plan, `odoo-code-review` still launches the UI reviewer when an instance
  exists; its brief now carries the `SLUG` the reviewer requires, and R2 merges its findings.
- A new module's manifest `version` is `0.1.0`, three parts (`snippets/new-module-manifest.md`,
  `odoo-coder`): the two-part value `odoo-bin scaffold` writes is replaced. An existing module
  with a two-part version keeps it until it needs a bump, which then gives it three parts
  (`0.2` -> `0.2.1`); a change that needs no bump leaves it alone.
- `odoo-forward-port` C2: the module migration scripts a range brings are decided per module,
  not per directory. The steps the target series needs, from every source version bump of the
  range, are rewritten into ONE `<target-series>.<version>` directory for the target's data model
  and architecture; every directory named for the source series is deleted, whether its steps
  were retargeted or not needed, because it can never run on a database of the target series. A
  module that is not installable at the target keeps its directories unchanged, as before.
- `check_orchestration.py` rule `[design-system]` checks that a frontend or full-stack skill
  reaches the UI contract, also through a skill it chains.

### Removed

- The brand-token colour comparison: `scripts/lib/color_delta.py`, the brand tier of
  `verify-frontend.sh` and the reviewer's comparison of rendered colours with
  `<SHARE_DIR>/brand-tokens.json`. A brand is carried by a theme module that overrides core
  variables; a business module is checked for following the theme, never for matching a colour
  value. `brand-tokens.json` stays an input of the icon and App Store page palettes.

### Fixed

- Always-invisible view fields carry a comment, in every view type and every series (issue #316).
  A `<field>` whose `invisible` or `column_invisible` is the constant `"1"` or `"True"` has an XML
  comment on the line right after its tag saying why it must stay in the view. The guideline
  section of `xml.md` covers every view type and now exists for every series with guidelines
  (core's `base` test still enforces the list and form subset where it ships), and the reviewer's
  mechanical pass (R1) flags a field that misses the comment.
- Agents call tools the session has. Over 30 days of local sessions, 1,084 tool calls failed on
  the tool's name: a tool listed by name only called before it was loaded (625), `bash` for `Bash`
  (226), an index tool called under the `odoo-local` server prefix (123), `Grep` or `Glob`, which
  current Claude Code no longer offers by default (75). `ODOO-AI-ETHOS.md` #2 now says: use the
  exact name the session lists, load a tool listed by name only with `ToolSearch` before its
  first call, and search and list files through `Bash`. `odoo-instance-ops` says its two index
  tools are Odoo Semantic tools, not odoo-local ones. Tool grants that named `Grep` or `Glob`
  (`odoo-gap-analyzer`, `odoo-translator`, the worker briefs of `odoo-brl`, `odoo-gap-analysis`
  and `workflow-chaining`) name `Read`, `Write`, `Edit` and `Bash`. `git-toolkit`'s three
  execution agents no longer list `Grep` and `Glob` in `tools:`, where a list that holds `Bash`
  never received them. (`git-toolkit` 0.10.0 -> 0.10.1.)
- The test suite's result no longer depends on which variables a developer's shell exports. The
  variables the plugin reads by name - the configured values (`SPEECH_API_KEY`, `YOUTUBE_CLIENT_ID`,
  `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN` and `YOUTUBE_REFRESH_TOKEN_<SLOT>`), the database
  password (`ODOO_PG_PASSWORD`) and the project and worktree overrides - are removed from the
  suite's environment at start-up (`tests/conftest.py`; the names come from the odoo-media entry of
  `.mcp.json`, from `upgrade_values.py` and from the harness), so a test about a value that is not
  set no longer fails on a machine that exports one. `tests/test_environment_isolation.py` pins
  that the list covers every configured-value name the production code reads and that the removal
  is in effect.
- A full test run no longer raises "Application Stopped" desktop notifications. The five tests that
  kill a child past its memory cap on purpose start the capped scope through a `systemd-run`
  wrapper that adds `OOMPolicy=continue`: the kernel still kills the child (status 137), but the
  scope does not end with the result `oom-kill`, the only result GNOME's settings daemon notifies
  for. `run_bounded.sh` is unchanged.

## [8.10.0] - 2026-11-12

### Added

- The history a pull request shows holds complete changes only, never a commit that merely
  corrects another commit of the same branch. `git-toolkit` states the rule (commit convention
  C7) and applies it: a commit request that says what it corrects (`corrects:`) is folded into
  that commit, the branch is pushed again and the result names it in `folded_into:`; a change
  that adds or removes a component is one commit with the edits it forces elsewhere. The
  `git-ops` skill tells every caller this at the moment it asks for a commit. `odoo-ai-agents`
  adds `snippets/commit-history.md` for what an Odoo run needs - a module added or removed with
  its knock-on changes in other modules is one commit; a plan run's node commits are working
  history that `integrate` rewrites; a launcher never asks for a separate fix commit - read from
  the coder's fix round, the plan's `integrate` step, the CI fix of `odoo-pr-monitoring` and the
  review rubric. (`git-toolkit` 0.9.5 -> 0.10.0.)

### Fixed

- `odoo-forward-port`: the origin of a defect decides which commit carries its fix
  (`fp-merge-absorption.md` § C3). A defect that exists only with the forwarded code in the tree
  is fixed inside the merge commit, also after the merge is concluded and on the open PR; a defect
  that pre-dates the port gets a commit of its own after the merge commit, one per defect, and is
  no longer fixed inside the open merge; a defect a fix introduced is folded into that fix's
  commit. A file the conclude step missed is added to the merge commit. `odoo-pr-monitoring`
  places a CI fix on a forward-port PR by the same rule.

## [8.9.0] - 2026-11-11

### Added

- Reasoning effort per launch: `concurrency-guard.md` § Effort picks `low`, `medium`, `high` or
  `xhigh` from the blast radius (recon flags, the number of modules and business functions, a
  specialist domain) while the model tier keeps following the kind of reasoning. The architect
  writes the effort beside the tier in `build_tier_hint`, the plan node carries `effort`, every
  launcher passes it, and the session-start digest states the rule for built-in agents too. Six
  agents declare a default in their frontmatter; lint `[agent-effort]` refuses `max` and unknown
  values in a definition.
- Documents a human reads or approves (SRS, design, plan, acceptance oracle, review and acceptance
  reports) are written in the user's language: the one they write in, else the response language
  configured in Claude Code (`scripts/lib/response_language.py`, stated in the session-start
  context), else English. Code, tests, comments, docstrings and agent working files stay English.
- `scripts/lib/image_sheet.py`: one command to review many screenshots (`sheet`, named flags,
  scales down only, refuses an oversized canvas) and to read an image's pixel size (`size`, no
  Pillow needed for PNG, GIF and JPEG). Capture agents write no image script of their own (#313).
- The design session computes the scope itself and chooses how to ground it: a direct read, one
  recon, or `odoo-deep-survey`, which `odoo-intake` runs on the user's ask and the architect now
  runs on its own judgement.

### Changed

- Before a question, every asker - the main agent to a human, a subagent to its caller - studies
  the business flow and the technical structure the question turns on, applies a rule that already
  settles it, and says what it studied.
- Work that comes back wider or narrower than its brief is judged against the goal: it is kept
  when it is sound and adds no complexity for the end user, and rejected only for a defect or a
  risk the launcher names. An agent that goes beyond or stops short of its brief says so.
- A session that ends or is killed no longer drops the databases of a run that can resume: a lease
  that belongs to a run and records a build is parked (server stopped, database and ports kept)
  for its park budget, found again with `lease_find` by run id, adopted and served; a lease with
  no run or no build is reclaimed as before (#313).
- Every `odoo-bin` the tools launch (build, test, serve, translation export) runs under a memory
  cap of its own: in a transient systemd scope where a user manager enforces one, so a process
  that exceeds the cap is killed alone and the session and its other processes keep running, else
  under an address-space limit. `run_bounded.sh capped <command>` gives an agent the same cap for
  a heavy command of its own (#313).
- A command that exits 137 was killed for memory: an agent shrinks the work and never re-runs it
  unchanged (#313).
- The model of a launch is a launch parameter everywhere: the `DISPATCH MODEL` line is gone from
  every brief template.
- Instruction text is smaller again: `git-safety-contract.md`, `git-nesting-protocol.md`,
  `module-coordination-ledger.md` and `instance-handle-contract.md` are rewritten as rules;
  `odoo-marketer`, `odoo-doc-writer` and `odoo-diff-comparator` read the procedure of their mode
  from a reference file, so no agent body exceeds 200 lines; the build facts per series move from
  `odoo-version-pivots.md` to `odoo-build-facts.md`; the human-only `snippets/references/` copies
  are removed.
- A database a browser has driven carries no test verdict: a suite or a break-check that decides
  one runs on an `ephemeral` lease of its own.
- Forty-five rules are added where the plugin owns the topic, the Odoo facts among them checked
  against the Odoo source on the series each names: failure modes (a no-op
  write after raw SQL, class-wide transaction time, a `groups=` field breaking copy), hot-path
  query costs, the SQL-injection check, manifest lint, access checks on new records, translated
  columns, frontend bundle scope, test fixtures and doubles, bridge modules, pull-request hygiene.

- The test suite runs in parallel (`pytest-xdist`, one worker per test file) and then runs the
  timing-sensitive tests alone (`SERIAL_TESTS` in `tests/conftest.py`); CI runs the same two
  passes. On an eight-core machine the suite takes 12 to 15 minutes where the serial run took 31
  to 41.

### Fixed

- `monitor-site` is off unless the user asked for the pull request to be watched, like `monitor`.
- A subagent resumed with a new request after its report was delivered answers with a new
  hand-back: the report rules say so, the gates read the report of the current dispatch instead
  of the first one ever delivered, and a resumed turn that ends without a hand-back is stopped
  once. Before, such an answer reached nobody and the launcher waited for it.
- A turn that ends while a build or translation-export job the same agent started is still
  running is stopped once and told to collect it with `job_wait`: a finished job notifies no one,
  so a session that stopped there stayed idle until a human asked.
- A server the tools launch serves the installed build: it gets no developer option, so it no
  longer restarts when a file is saved and no longer reads views from the files of the worktree
  while agents capture, accept, review or record on it. `instance_serve` takes
  `developer_server: true` for hand development on the caller's own lease and states in its
  result which kind of server answered.
- The test summary states `JS_RESULT` (`passed`, `failed`, `absent`) on every run, so a run whose
  tags selected no browser unit suite is no longer read as a JS pass; `TESTS_RUN` is documented
  as the database total Odoo prints.
- `odoo-i18n`: the skill obtains the diff of a re-exported catalog and the translator adjudicates
  it (the translator runs no git); two shapes the export build produces by itself are ruled the
  same way every time - an entry of a record a module outside the dependency closure supplies,
  and a changed translation on a record a dependency owns.
- `odoo-doc-illustration`: the plan states the layers and the scope per module and leaves
  sections, emphasis and screens to the writer and the marketer; the App Store page sells and
  never reads like the user guide; a published image never shows the instance's local address.
- `git-toolkit`: a commit of the paths a brief names proceeds on a tree with other changes; a
  backup branch exists only for a destructive operation and is deleted by the dispatch that
  pushes the rewritten branch. (`git-toolkit` 0.9.4 -> 0.9.5.)

### Removed

- Tests that asserted the wording of instruction files or of text an agent writes.

## [8.8.0] - 2026-11-11

### Added

- The state of a run survives a context compaction: a `PreCompact` hook
  (`hooks/steer-compaction.sh`) tells the summary what to keep (each contract read with the rule
  it set, the skill and phase in progress, the leases, worktrees and open pages held, the limits
  the human stated) and records the plugin skills the session invoked and its unfinished run;
  after the compaction the session is told which skill to invoke again and which run and node to
  resume.
- Size limits on runtime instruction files: every entry of the card budget equals the size of its
  file, an agent body is limited to 200 lines and 12,000 bytes (an agent over a limit is recorded
  and may only shrink), and `make sync-budgets` lowers the recorded figures after a file shrinks.
  `docs/authoring-skills-and-agents.md` § 2.5 states what belongs in a runtime file and which
  carrier a rule lives in (the always-loaded ethos, an agent body, a contract read by path).

### Changed

- The instruction text a run loads is about 40% smaller (measured over the fifty skill journeys;
  `odoo-coding` 45%, `odoo-code-review` 54%, `odoo-forward-port` 61%). The hot contracts are
  rewritten as rules without incident history, restated tool schemas or lookup recipes; eight
  agents follow the five-part body template; the `## MCP tools` block of a skill lists its tools
  only, the orientation text staying in the server's own instructions and in the IDE snippets.
- Four behaviour rules sit in the always-loaded ethos, where a subagent and a compacted session
  still see them: a brief hands over scope, intent, goal and key results, with evidence as
  evidence and a diagnosis labelled as a hypothesis; a problem is checked against the source and
  decided by its owner before it is passed up, and what goes up carries the business context, the
  modules, the technical facts, the options and a recommendation; code and tests reuse what the
  module, its dependency closure and core already provide; artifacts and the codebase state the
  current state, and history goes to the commit message.
- Reuse is checked: the coder searches the module, its `depends` closure and core before adding a
  helper, mixin, field, component, test base class or fixture, and reports what it reused; the
  reviewer lists every new building block in the mechanical pass and judges each against an
  existing equivalent in the behaviour pass. A dependency is never added to reach a helper.
- One version bump per changed module per PR: every module changed outside `tests/` and
  `static/tests/` takes the smallest version step, with or without a migration script, and
  `migration_gate.py` fails a PR that lacks it. A migration script is written only when existing
  data of the series must change. Not bumped: a new module, a `test_*` module, a module that is
  not installable after the PR and a module upgraded to the series. An already-installable module
  touched by an upgrade PR takes the bump and keeps what the databases of a released series rely
  on (fields, models and XML ids that hold data are retired, never removed or renamed).
- A PR lands as one commit per module, base modules first; the CI verdict is taken at the branch
  tip. A forward-port keeps its single merge commit.
- A design states each decision with its reason in place and carries no list of alternatives, no
  addendum and no gate log; an upgrade design has one "source to target" section and no hand-off
  to a database migration. A screen finding is assessed and fixed by the agents, and the
  before/after screenshots are reported without waiting for approval. An independent review of
  the SRS is an optional step of `odoo-solution-design`.
- A defect that predates a forward-port and reds a gate of the modules it touches is fixed in the
  port's PR; a behaviour change needs the settled principle, the verified current behaviour and
  the known business impact; a recon is reused only at the same head commit; a mockup binds
  layout and behaviour, never colours or sizes; `.po` conflicts in a rebase are resolved by a
  three-way merge; `cr.commit()` is valid in a scheduled job through the progress API of the
  series, and elsewhere only to stay consistent with an external system after an irreversible
  effect, with the reason in a comment and never under a test.
- `git-toolkit` - the model of a launch travels in the launch's `model` parameter only (the
  `DISPATCH MODEL` first line of a brief is removed), and a commit message or PR body states the
  net change against the base. (`git-toolkit` 0.9.3 -> 0.9.4.)

### Fixed

- A docs-site capture instance installs auto-install modules: `context: doc` no longer forces
  `skip_auto_install`, `odoo-doc-site` asks for the product shape, module documentation keeps
  skipping them, and the docs tail builds one capture instance per build shape instead of sharing
  the translation database (#312). A module that auto-installs for a country is listed in the
  site row's `extra_modules`.
- Branches are child companies: the design principles and the IDE snippets describe company-bound
  data over the company tree (`parent_of`, `root_id`) instead of a `res.branch` model.
- `odoo-perf-audit` no longer reports `compute_sudo=True` on a stored computed field, the core
  default; the version pivots state where `-u` applies, `get_views` as a method of every model,
  and the scheduled-job progress API per series; the regression scope adds the JavaScript suite
  of the core app that owns a shared web-client surface a node extends without a condition.

### Removed

- The incident history in the `description` of `hooks/hooks.json` (two sentences remain; the set
  of registered deny scripts is pinned by a structural test) and `COMPRESSION-REPORT.md`.

## [8.7.0] - 2026-11-08

### Added

- Documentation screenshots weigh less on the web with no loss of quality: a screenshot is
  captured as PNG; module-doc and App Store images are re-encoded losslessly after placement by
  `scripts/lib/image_optimize.py` (Pillow, decoded pixels unchanged, 10-16% smaller on real
  screenshots; animated PNGs, PNGs with gamma or sRGB chunks, JPEG and GIF stay as they are); a
  docs-site install encodes each PNG once to a progressive JPEG at quality 85 and refuses a
  staged JPEG. The prerequisite check lists Pillow with its package command for macOS (Homebrew),
  Debian/Ubuntu and Fedora.

### Fixed

- Odoo Semantic is detected where the `odoo-semantic-mcp` plugin sets it up: `00-osm-gate.sh check`
  reported "not connected" on a working plugin install because it read only a server registered by
  hand in `~/.claude.json`, and the prompt hook offered the Odoo Semantic hints whenever the text
  `odoo-semantic` appeared anywhere in that file (a project path, a skill-usage entry) and never on
  a fresh plugin install. Both now read one helper, `scripts/lib/osm_registration.py`: a server
  registered by hand first, else the enabled plugin with its server URL set.

## [8.6.0] - 2026-11-07

### Changed

- A two-component module version `x.y` is bumped to `x.y.1`, never `x.(y+1)`;
  `migration_gate.py` accepts that step and names the expected version when a bump is not the
  smallest, and the forward-port version rule (C1) uses the same step and compares versions
  numerically with a missing component read as 0 (#309).
- "Legal rules as data" is one section of the platform design principles: every value and every
  rule a law can change (rates, ceilings, deadlines, time windows, rest days, tax treatment,
  accounts, consent duties) is an editable record with effective dates, never Python; the SRS
  answers four questions per legal element, the reviewer asks them, and a test changes the
  record and asserts that the result follows (#301).

### Fixed

- `odoo-doc-site` sizes each screenshot for the place its image sits in: the check shot records
  the width an image renders at in the article body, a list item, a nested list item, an
  admonition and a table cell, a shot's viewport is at most 1.25 times its place's width, and
  the acceptance placement item compares an image with its own place, so screenshots inside
  numbered steps pass the legibility item (#303).
- Access groups install on the series that hangs a group on a privilege: the access-groups
  snippet resolves the group model of the target series and describes the privilege model
  (`res.groups.privilege` through `privilege_id`, a group without one as an "Extra Rights"
  checkbox in developer mode, `user_ids`, `all_implied_ids`), the version pivots record those
  renames and `group_ids` on users, views, menus and the three action models, and the code
  reviewer, the security audit and the forward-port view check no longer assume `category_id` or
  `groups_id`. The business taxonomy maps the warehouse and inventory manifest categories to
  `inventory` instead of `UNKNOWN`.
- `po_sync.py generate` and `fill` change only the entries whose text changed: an unchanged
  entry keeps its committed lines, comments and flags, a new or changed one follows the layout
  of the catalog it lands in, `:0` locations and committed obsolete `#~` entries are kept, so a
  one-word page edit gives a few-line `.po` diff instead of a rewritten file (#304).
- `build_compare.py` judges a page's per-language images by content: Sphinx renames a second
  image of the same name (`x.vi1.png`), which no longer fails a correct build, and a page that
  shows another page's same-named image now fails (#305).
- An `instance_build` test run no longer stays busy for an hour after its tests end: a browser
  websocket accepted while Odoo shuts down holds the process open, so a run still alive 60 s
  after Odoo's shutdown line is stopped and judged from its log; a failed test stays failed
  (#307).
- The pre-PR lint gate gives the same verdict for the same evidence: a lint module's tests are
  proven to have run by the runner's start line with no skip (the checkers log no count), only
  an explicit shortfall holds the gate, and Odoo's "unknown option" warning for a scoping key
  the gate passed itself is no longer counted as a warning (#306).
- `/odoo-ai-agents:odoo-setup` across several series: a new instance's venv goes to the
  host-global `$ODOO_AI_HOME/venvs/<series>-<profile>` from any directory (it failed outside a
  git repository and landed in the current repository's project dir inside one); `--rebuild`
  prints the packages the old venv had that the new one dropped or changed; `.gitignore` is
  written only at the top of a git work tree; the stale-comment check no longer flags
  `debian/control`, port lists or the plugin's own comments; the fork owner is also read from
  the clones of the machine's catalog before it is asked; the prerequisite check honours
  `--version` / `--profile`; clone guidance follows the machine's directory naming (#308).
- Odoo Semantic tools go by the name Claude Code gives the `odoo-semantic-mcp` plugin's server,
  `mcp__plugin_odoo-semantic-mcp_odoo-semantic__<tool>`: agent instructions call them by it, the
  grounding hook counts those calls (an honest `grounded: osm` report was blocked), the
  permission check accepts that rule, and `check_deps.py` checks prefixed names in skill prose;
  `module_inspect` calls use methods the tool has (`summary`; `resolve_stylesheet` for SCSS
  imports) and the developer guide lists the real parameters without the removed tools.
- `odoo-semantic-mcp` 1.1.1 -> 1.1.2 - `/odoo-semantic-mcp:connect` allows
  `mcp__plugin_odoo-semantic-mcp_odoo-semantic`: the `mcp__odoo-semantic` rule it wrote does not
  cover the plugin's tools, so every call still asked for permission.

## [8.5.0] - 2026-11-02

### Added

- `scripts/lib/migration_gate.py check` proves a PR's module versions and migration scripts: one
  bump per module by the smallest step, one `migrations/<series>.<version>/` folder named after it,
  one file per stage, no script without a bump, no edit to an existing folder; run by the
  `migration` node, by the reviewer and before the pre-PR lint gate (#299).
- Tests that keep every skill and command body within what survives a context compaction,
  every reference within one read, every agent body within its working size, and every hook
  message within what reaches the model whole.

### Changed

- The plan's `migration` node is the only step that bumps a module version or writes a migration
  script, and it runs last, after docs and right before `integrate`; coders, the frontend coder
  and the test writer never touch `version` or `migrations/`; `odoo-data-migration` computes the
  smallest bump, extends an existing folder instead of adding one, and runs only as that node
  under a plan (#299).
- Migration scripts are code: `odoo-data-migration` launches one `odoo-coder` with
  `MODE: migration` to write and prove them (the gate plus a real upgrade within the series), then
  an `odoo-code-reviewer` R1 pass; the coder, the frontend coder and the test writer touch a
  `version` or `migrations/` only when their brief asks for it.
- Long instruction files are split so the part an agent needs survives a context compaction and
  every reference reads in one go: the setup command, the forward-port, upgrade, rebase, intake,
  instance, translation, test-writing, visual-regression and planning skills, and the instance and
  frontend agents. Each rule now lives in one place; duplicate copies were removed.
- Hook messages listing leases, open pages, background shells or teammates are capped, and a long
  ethos file is bridged as an outline with its path, so no hook message is replaced by a preview.
- A database upgrade between series is never module or plugin work: every passage that offered,
  planned, checklisted or routed one now says in one sentence that it needs a dedicated upgrade
  tool and repository. The module code upgrade writes no migration script and bumps no version;
  the deploy checklist has seven domains; module migration scripts use core only (#299).

## [8.4.0] - 2026-11-02

### Added

- `icon_gate.py facts` measures the target series' own core app icons (size, mode, tile or flat
  style, transparent corners, family statistics) and `check --facts` gates a new icon against
  that family (consistency and contrast warnings, a contact sheet); `icon_gate.py observe`
  views the icon among the installed apps of a live instance (drawn size, theme tile, override).
  The icon designer measures, traces the series' icon mechanism by concept (OSM first, the
  checkout second) and redraws an icon that stands out from the family; no series number decides
  anything (#297).

### Changed

- `odoo-platform-design-principles.md` § 0 states the user-first rules every design, code,
  review, test and acceptance pass reads: easy for a low-IT user, post-audit over blocking, a way
  out for every block, predictable and core-consistent behaviour; the test and acceptance
  contracts model policy limits as audit flags and reserve refusals for data integrity (#297).
- The plugin prose carries the operator's working rules that lived only in session memory
  (#297): a completion is not proof of work and a missing handback is resumed, never relaunched;
  a fork is not the coordinator; measurements are tree-local claims; a gate presents evidence,
  consequences per role and a recommendation; tests never pin core behaviour, private methods or
  impossible scenarios, and a break-check or a long gate never runs on a tree another agent is
  editing; comments carry no volatile numbers and documents no line numbers; buyer-facing text
  sells nothing; a legal or policy limit traces for audit instead of blocking; a proven
  pre-existing defect is fixed in the PR that found it, forward-port included; the migration
  folder carries the full series version; PR monitoring is off unless asked; verification runs on
  a fresh database; a parked instance is resumed by token; "fresh" and "waiting on a build" are
  proven by the log and the process list; UI code paints only with core levers and mobile
  measurements run headless. `git-toolkit` 0.9.2 -> 0.9.3: the GitHub operator reads back every
  outward write, the surveyor hands over plain, numstat-reconciled patches.

## [8.3.1] - 2026-11-01

### Fixed

- `odoo-local` and `odoo-media` remember the directory they were started in and run from the
  state root: a start directory that disappears (a worktree removed mid-session) no longer
  crashes `catalog_read`, `lease_find` or `instance_build`, and the project catalog of the start
  directory is still found while it exists (#295).
- `video_publish.py sidecar` writes one caption cue per narration line, timed by line length,
  instead of one cue per scene (#295).
- Every video script's `--help` prints its whole header docstring; the producer prose names the
  ledger flag, the optional key variable, the thumbnail second and the per-language record names
  (#295).
- The storyboard declares `wait_squeeze_s` so its owner can keep more waiting time when the
  narration outruns the footage; `speed` is one rate, `voice` one id per locale; a scene that
  computes a figure reads it back with `expect_text` (#295).

## [8.3.0] - 2026-11-01

### Added

- `odoo-ai-agents` - **narrated, multi-language, publish-ready demo videos, the rest of the method**
  (#279). A recorder the plugin ships (`scripts/recorder/record.mjs` behind
  `scripts/lib/video_record.py`, the pinned Playwright library installed under the state root by
  `odoo-setup browser`): one Chromium drives and records a scene from a structured scene script
  at 1920x1080, draws the cursor and the click ripple, reaches the instance as the handle's `ui_user` and
  switches the UI language before the first frame, feeds a voice input through the fake
  microphone, saves the page's own spoken answer,
  and writes the events sidecar itself (load, typing, travel, wait, hold, voice in and out) - a
  key field on screen refuses the take. The storyboard has a schema and a validator
  (`storyboard_check.py`: check, render for the gate, scene scripts, prompt write-back, demo-data
  script) with structured actions, `voice_input`, `prompts` and `prompt_chosen`, `demo_data`,
  `wait_selectors`, `must_see`, `focus` and an `ai` block. The AI spend is estimated from the
  storyboard, logged per trial and take and capped at a margin (`video_budget.py`); a shared or
  unset key is refused by name only. Every kept file is scanned for key shapes and the key's own
  value (`video_keyscan.py`). The assembler honours `must_see`, squeezes the rest of a wait instead
  of cutting it, keeps voice spans and mixes the page's voice tracks into the narration
  (`video_publish.py speedup --must-see --wait-squeeze`, `fit --voice`). A new leaf agent,
  `odoo-video-producer`, runs record, narrate and assemble out of the caller's context; the
  `video-produce` workflow launches it per phase and resumes it, shows the storyboard rendering
  and the cost estimate at the gate, and scans for key shapes before any upload. Preflight:
  `odoo-setup browser` installs the recorder library and runs its self-test; the prerequisite
  checklist reports the recorder.

### Changed

- `odoo-ai-agents` - `odoo-demo-recording` records single clips and before/after evidence through
  the browser MCP families and hands narrated multi-scene videos to `odoo-produce-video`; its
  storyboard schema lives in `references/storyboard.md`.

### Fixed

- `odoo-ai-agents` - the produce-video command and the workflow name one output layout,
  `<ISOLATE_DIR>/video/<label>/deliverables/<lang>/`.

## [8.2.3] - 2026-10-31

### Added

- `odoo-ai-agents` - **eight modular-architecture rules the contracts did not state.** Behaviour
  that needs two modules lives in a bridge module that depends on both and is proven by the
  bridge's tests or at acceptance; the stand-alone install set is read from the build log, never
  inferred (`auto_install` reads backward); a test never depends on the absence of a module
  outside its closure (grep the repositories for overrides of the core action it drives);
  `auto_install` fires on install only, `-u` never pulls a bridge in; a value set by law or
  regulation is a data record, never a constant or a number in a formula (R1 greps for it); a
  generic accounting module runs and is tested on the generic chart of `account`; a business
  module paints only with core levers (no module-owned custom property, no theme-fixed Bootstrap
  class; the UI reviewer flags both); a module's reverse closure moves, retires and re-tests
  with it, and a retired module keeps its TODO under the manifest `name` key.

### Changed

- `odoo-ai-agents` - **the modular-architecture and forward-port contracts carry instructions
  only.** `modularity-contract.md`, `odoo-platform-design-principles.md`, `odoo-module-graph.md`,
  `test-sensitivity-contract.md`, `test-scope-contract.md`, `odoo-frontend-fidelity.md`,
  `odoo-failure-modes.md`, `INSTANCE-LIFECYCLE.md`, `fp-merge-absorption.md` and
  `fp-installable-false.md` lose their rationale, history and restatements of other files; every
  rule, path, condition, severity, citation and section heading stays, and each file's byte budget
  is recorded at its new size.

### Fixed

- `odoo-ai-agents` - **the forward-port manifest version follows the code a module carries.** C1
  applies `max(M + 1, S)` only to a module installable on both series; a module `installable:
  False` at the target takes the source version when the range changed it (a dormant copy of the
  source code), and a range that does not change the version leaves the target alone in both
  cases. Every restatement of C1 (the installable-false lane, the version pivots, the manifest
  reference, the forward-port orchestration entry) says the same.

## [8.2.2] - 2026-10-31

### Added

- `odoo-ai-agents` - **the rules survive a context compaction.** The ETHOS says what the compaction
  summary records (the contract and guideline files read with the rule each set, the run in
  progress, the leases held, the human's stated limits), and a SessionStart hook on the `compact`
  source (`recover-after-compaction.sh`) tells the agent once per compaction to re-read the
  reading map of `read-before-act.md` for the class of work in progress before its next write;
  `read-before-act.md` states the observable condition for a re-read instead of "after a
  compaction" the agent could not see.
- `odoo-ai-agents` - **the App Store page is a buyer's decision path, not a condensed manual.**
  `app-store-template.md` is one column of eight sections in the order a developer, an owner or a
  consultant decides (hero with the compatibility line, three "what changes for your team" blocks
  each tied to one verified feature and one proof shot, the video, ready on day one, what is
  included and the vendor's extensions, five FAQ, try-and-support, technical requirements) with
  no tab block; the reference gate measures the targets (`PAGE_TOO_LONG` over 700 words,
  `PAGE_TOO_MANY_IMAGES` over 8 images); `odoo-marketer` runs at opus for a landing page and
  landing-page copy, writes no price figure and no heading that pushes, and reads editions,
  series, license and languages from the manifest.
- `odoo-ai-agents` - **Python docstrings follow one contract**: WHAT not HOW, in reStructuredText
  field syntax on every series (`code-comment-contract.md` § 5); the R1 review pass flags a
  Google- or NumPy-style docstring, the coder checks its own before running.

### Fixed

- `odoo-ai-agents` - **`speech_voices` answers on a gateway that publishes no voice listing**:
  `voices` is `null` and the model ids still come back; a 401, a TLS error or a dead host still
  fails loudly. The voice step of `odoo-setup` takes the voice ids from the endpoint's
  documentation in that case and confirms them with `speech_probe`.
- `odoo-ai-agents` - **a YouTube video shows on the Odoo Apps Store**: the page uses the Odoo
  website video container (`media_iframe_video` with `data-oe-expression`), which the store's
  frontend rebuilds after stripping a bare `<iframe>`; a YouTube anchor with no visible text
  passes the reference gate.
- `odoo-ai-agents` - **`odoo-version-pivots.md` names the right `hr` test per series**: the
  `groups=` assertion `test_employee_fields_groups` lives in `TestSelfAccessProfile` at v18 and
  `TestSelfAccessPreferences` from v19; v16 and v17 ship no core test for it.
- `tests` - **the suite runs on macOS**: an unstattable PATH entry is skipped when the PATH farm is
  built, and the session-end process sweep returns when `/proc` does not exist.

## [8.2.1] - 2026-10-24

### Fixed

- `odoo-ai-agents` - **the voice step is a conversation, not a form.** `odoo-setup voice` asks
  one closed question (where the narration voice comes from, with what the machine found as the
  first choices), takes a URL at most, and derives the rest from the endpoint: a new
  `70-speech.sh probe-endpoint` says whether it is open or expects a value and lists its models
  and voices; a gated endpoint is recorded first (`record --endpoint-only`) and the odoo-media
  `speech_voices` tool then lists its models and voices - the configured value only ever travels
  to the recorded endpoint, never to a URL a caller names. The command's rules now ban a fill-in
  template in the chat.
- `odoo-ai-agents` - **`odoo-setup youtube` no longer asks for a playlist id or a default
  language**: one question (which channels), a label per channel; privacy is a stated decision;
  the two optional keys are added later with the same command.
- `odoo-ai-agents` - **a venv build falls back to pip by itself** when a package's own build
  script calls pip inside uv's isolated build (fasttext does): the venv uv created is kept, pip is
  added to it and installs the requirements, the row records `build_tool = uv+pip` so the next
  rebuild does the same without the detour, and the failure message names the real error line
  and the log instead of "check system build deps".
- `odoo-ai-agents` - **the setup command reviews the whole registry before it plans.** A new
  `registry_review.py review` names every anomaly of `instances.toml` with its fix - two rows
  sharing one venv, a duplicate row, an addons path that is gone, a dead or missing Python, a
  stale comment - and the plan shows each one in the operator's words; `registry_review.py
  dedupe` drops a later duplicate row (the first is the one every writer already selects), with
  a backup. `45-venv.sh check` prints the same findings.
- `odoo-ai-agents` - **one venv per profile.** A rebuild of a row whose venv another row also
  uses no longer stops at "pass --force": the row gets its own venv at the per-profile path
  (`SPLIT_FROM=`), the shared venv stays for the other rows until each is rebuilt too, and is
  removed when no row references it and nothing runs on it (`REMOVED_SHARED_VENV=`). The
  server another session runs on the shared venv is never touched.
- `odoo-ai-agents` / `odoo-semantic-mcp` - **reload wording matches what Claude Code does**:
  `/reload-plugins` restarts the plugin's servers with their configured values (verified live);
  only the browser families registered in the user configuration and the permission rules need a
  new session. The consent and migration commands may be typed in the chat with a leading `!`.
- `odoo-semantic-mcp` 1.1.0 -> 1.1.1 - `/odoo-semantic-mcp:connect` says the plugin's server reloads
  with `/reload-plugins` (verified live), offers the migration command for typing in the chat with a
  leading `!`, and the README's reload note replaces the old "restart Claude Code" one.
- `odoo-ai-agents` - the six plugin options say "leave empty when Claude Code asks at install"
  and which command fills them, so the install dialog no longer looks like a form to complete.

## [8.2.0] - 2026-10-24

### Fixed

- `odoo-ai-agents` - **re-declaring an instance updates it.** `odoo-setup instance` on a
  series and profile already in `instances.toml` used to skip the row silently, so a repository
  added to the profile never reached the addons path and the only way out was `--reset`. Step
  40 now updates the declared row in place (addons path from the confirmed plan; port, database
  and Python kept) and reports `updated` or `unchanged`.
- `odoo-ai-agents` - **`--reset` does what the menu says.** The filter and the menu promised
  "back up, then clear" while the step's default mode only dropped rows whose addons paths were
  gone; `--reset` now runs the step's `--hard` mode, and the prune mode stays a hand-run
  command of the script.
- `README` - states that `odoo-ai-agents` needs both `odoo-semantic-mcp` and `git-toolkit`
  enabled: with either disabled, Claude Code loads none of the plugin and the session shows no
  `odoo-*` command at all.

### Added

- `odoo-ai-agents` - **an upgrade pass that runs itself.** Claude Code runs no plugin code when a
  plugin is installed, updated or reloaded (verified against the 2.1.x binary and the docs); the one
  thing that starts again at `/reload-plugins` is the plugin's stdio MCP server. The `odoo-media`
  server therefore runs a one-time pass per plugin version (stamp `<state root>/state/upgrade.json`):
  the values an earlier `speech.toml` / `youtube.toml` read from environment variables move into the
  plugin's configured options through `claude plugin configure --values-stdin` and the files are
  rewritten (backups kept); a stand-alone `odoo-semantic` registration left by an earlier
  `/odoo-semantic-mcp:connect` moves into `odoo-semantic-mcp`'s options and is removed (that plugin's
  new `scripts/migrate_connection.py`; a machine that updates this plugin first keeps that half
  pending and finishes it when `odoo-semantic-mcp` is updated); the moved values already work in the same session; the next
  session start prints the result once. Both halves are also commands the operator can run
  (`scripts/lib/upgrade_values.py apply`, `migrate_connection.py apply`), and `connect` plus the
  `voice` / `youtube` setup steps hand them over when they find an earlier form.
- `odoo-ai-agents` - **the App Store page upsells the vendor's extensions.** A last, full-width
  EXTENSIONS section (app-store-template § 2 row 13) lists the vendor's own modules that depend on
  the documented one, each a card with the display name linked root-relative
  (`/apps/modules/<series>/<module>`, valid on the vendor's marketplace and the Odoo Apps Store) and
  the outcome of adding it; the list comes from the manifests on disk (`module_dependents.py`), never
  from memory, and "Required modules" links the vendor's own dependencies the same way. The
  reference gate gains `--addons-path` and `LINK_MODULE_UNKNOWN` for a store link to a module that
  is not there.
- `odoo-ai-agents` - **a second local MCP server, `odoo-media`, carries every value the operator
  configures through the plugin's own dialog.** The narration speech endpoint's value and the
  YouTube OAuth client and refresh tokens are `userConfig` options of `plugin.json` (Claude Code's
  masked dialog, stored by Claude Code; `/plugin` > odoo-ai-agents > Configure, or
  `claude plugin configure ... --values-stdin`); `.mcp.json` maps them into the server's
  environment and nothing else ever sees them - not a script an agent runs, not a skill, not a
  tool result. Tools: `media_info` (which options are set, true/false), `speech_synthesize`,
  `speech_transcribe`, `speech_voices`, `speech_probe` (a per-language round trip that catches a
  voice/language mismatch before a recording run), `youtube_check` (with a live token test),
  `youtube_upload`, `youtube_describe`, `youtube_set_privacy`, `youtube_delete` (title-matched,
  always the human prompt), `youtube_status`. The permission hook auto-allows every odoo-media
  tool except a public upload, a switch to public and a delete. Reference:
  `docs/reference/MEDIA-SERVER-API.md`.
- `odoo-ai-agents` - **YouTube channels by purpose** (`youtube.toml` `[channels.<purpose>]`,
  `docs` required when YouTube is used, `marketing` and a third optional, one refresh-token slot
  each; a channel's default privacy is never public). `75-youtube.sh consent --channel <purpose>
  --client-json <file>` is the operator's own terminal command: the loopback OAuth flow with PKCE
  that stores the client values and the channel's refresh token in the plugin configuration
  itself. A purpose without a channel keeps the video local for the owner to publish.
- `odoo-ai-agents` - **`/odoo-ai-agents:odoo-setup venv`** and `45-venv.sh create-venv --rebuild`:
  rebuild the venv a declared row already uses (never a new location), refused while a lease or
  a process uses it or when two rows share it (unless `--force`), the old venv kept aside until
  the new one runs the Odoo launcher and restored on failure; `--extra SPEC` and `--override FILE`
  (copied next to the venv) recorded on the row and re-applied by later rebuilds (`--no-recorded`,
  `--no-override` drop them; a recorded hash shows when an overridden upstream pin moved);
  `check` flags a dead python, a missing override file and a stale comment; lint packages an
  addon's tests import are suggested as `--extra`. New catalog keys `extra_requirements`,
  `uv_override`, `uv_override_basis`; the catalog writer takes its lock itself and keeps a comma
  inside an array item; `instances_io read-row --json`.
- `odoo-ai-agents` - **pronunciation registry** (`pronunciation.py registry`,
  `<state root>/pronunciation.json`): the vendor brand, the AI vendors and models the products
  show and common acronyms, pronounced the English way per narration language, confirmed by ear
  once; every narration applies it, a storyboard may only add terms; two mapped terms that touch
  get a pause. `video_publish.py verify-tools` (ffmpeg filters, title-card renderer, font and its
  Vietnamese coverage) runs before any recording; the title card falls back to libass where
  `drawtext` is missing; every narration clip is brought to one loudness before the mix.
- `odoo-ai-agents` - `scripts/lib/doc_coverage_check.py` (a full guide accounts for every catalog
  row), `scripts/lib/remote_branch_facts.py` (a series branch confirmed on the remote before a
  clone is proposed), `scripts/lib/venv_holders.py` and `venv_facts.py` (the rebuild's guard and
  safe moves), `snippets/video-destination.md` (where a video goes).

### Changed

- `odoo-ai-agents` - **`/odoo-ai-agents:odoo-setup` talks to a person who wants an outcome.** The
  menu asks what the machine should be able to do, in plain words that say what each choice
  writes; every fact the machine can state (the Odoo versions from the checkouts, the matching
  profile, the addons path order, whether a venv is reused or built, the server-wide modules) is a
  decision shown with its source; everything becomes one plan confirmed once, and under it only a
  change to PostgreSQL authentication or to the user's permission and auto-mode settings asks a
  one-line consent; no step number, file or tool name appears in a question; a missing
  prerequisite stops with its fix; the summary leads with what works now.
- `odoo-ai-agents` - **narrated videos, per language and published where they belong.** Each
  narration language is its own recording with the UI in that language; `languages` is the union
  of the embed targets' languages; a video is embedded only on a page in its own language (one
  per site language; the English one or none on the App Store page; new docs-site acceptance
  item); `odoo-intake` and `odoo-planner` read a workflow's declared inputs, so a video's
  destination, languages and targets are asked or derived from checked facts, never left to a
  default; the lines a transcript cannot judge (brands, URLs) are a human gate before any upload.
- `odoo-ai-agents` - **documentation agents**: a full guide covers every catalog capability or
  excludes it with a reason (coverage stamps + gate); a screenshot hides only a value that must
  not be published; menu visibility comes from the menu group chain, checked live per role; UI
  labels read exactly from the screen; the marketer recaptures on this build and writes no item
  counts; an empty screen is seeded through the UI, never the ORM; a demo build's handle names
  the account captures act as (`ui_user`); the no-git rule up front in every docs agent; the
  writer brief says where guide images live.
- `odoo-ai-agents` - **docs-site tooling**: the image gate reads `data-src` (lazy themes); the
  language-switch item is `UNVERIFIED` on a local build; the check shot measures a page of the
  same kind as the planned pages; the writer copies the sibling's page metadata and checks the
  rendered column width on its first page; `author-profile.toml` keeps the organization site
  (`website`) apart from the module-page pattern (`module_page_url`, `{series}` + `{module}`).
- `odoo-ai-agents` - the speech configuration's `auth` mode (`bearer` | `none`) replaces the
  variable-name keys; a file written with them is read as `auth`; `70-speech.sh propose` lists a
  gateway the operator exported and every local container that answers the OpenAI audio shape,
  with a remedy per missing ffmpeg filter; `speech_client.py probe` writes under the state root.
- `odoo-ai-agents` - **narration with energy, by video type.** The storyboard writes SPOKEN
  text (8-15 words per sentence, a hook in the first 5 s, second person, benefit before feature,
  result first for marketing; `narration_check.py` refuses a longer sentence); the voice is
  picked once per project from the engine's style tags or an audition of the configured
  candidates (`speech.toml` `[tts.candidates]`, `speech_synthesize` with `voice`,
  `video_publish.py audition` dry and with the music bed, one question to the owner); the
  speaking rate per video type (`[tts.rate]`, the OpenAI `speed`) is verified by `speech_probe`
  (`speed_honoured`), never assumed; a royalty-free music bed from the author profile
  (`music_file` + `music_license`) is ducked under the narration (`concat --music`, marketing on
  by default); pacing: the recorder logs typing, waits, travel and loads (`<clip>.events.json`)
  and `video_publish.py speedup` compresses them, `zoom` punches in on the storyboard's focus box
  with eased keyframes at output resolution, `fit --max-hold` refuses a frame frozen longer than
  the cap, shots cut at the click and open on the result.
- `odoo-ai-agents` - **a video goes public when its PR merges, without polling.** The default
  tail gains `publish-videos` (after `merge` / `merge-site`): when the owner resumes the run after
  merging, one read of each embedding PR's state, then `youtube_set_privacy` public for the videos
  the run file recorded (`produced.videos` with their `embedded_in` PRs). `monitor` and
  `monitor-site` are optional - off for a plan with no coding node, whose merge gate is one
  question and one git-ops call.
- `odoo-ai-agents` - `odoo-planning`: a `refine` at the plan gate folds the feedback into the
  harness plan file (a rejected `ExitPlanMode` leaves Plan Mode open) and the planner rewrites the
  state-root plan once after approval; `lease_list` entries carry `started_at` and `age_s`.
- `odoo-semantic-mcp` 1.0.2 -> 1.1.0 - `/odoo-semantic-mcp:connect` guides the operator to the
  plugin's own configuration dialog for the server URL and key (nothing passes through the chat or
  a command line), detects and offers to remove an older stand-alone registration that shadows the
  plugin's server, verifies the connection through the server's tools after `/reload-plugins`;
  the server gets a 90 s per-call timeout.

## [8.1.0] - 2026-10-23

### Changed

- `odoo-ai-agents` - **one capture instance per documentation tail.** The closing docs of a
  forward-port, an upgrade or a plan no longer build a fresh instance per step: `odoo-i18n` keeps
  its demo export build when the caller names the next consumer (`HAND_ON`), `odoo-doc-illustration`
  and `odoo-doc-site` consume a forwarded `INSTANCE_HANDLE` that covers them and provision nothing,
  the plan's `docs-site` node reuses `docs-module`'s instance, and the run-level owner releases the
  handle after the last step (`snippets/docs-after-change.md`, `instance-handle-contract.md`
  § Hand-on between consumers).
- `odoo-ai-agents` - **no email address on a published page** (#280). The App Store template's
  contact cards link the vendor's pre-sales and support WEB PAGES, written so the visible text is
  the URL (the store renders every external anchor as plain text; only YouTube and Teams links
  survive); `mailto:` and plain or obfuscated addresses are findings of the reference gate
  (`LINK_MAILTO`, `EMAIL_ADDRESS`), as is a store-page link whose text hides its URL
  (`LINK_TEXT_HIDES_URL`). The values come from a new author profile recorded once by
  `/odoo-ai-agents:odoo-setup author` (step `65-author-profile`, `author-profile.toml`); a missing
  page drops its card and is reported, never invented. An address a vendor insists on ships only
  as an image (`scripts/lib/email_image.py`).

### Added

- `odoo-ai-agents` - **narrated, multi-language, publish-ready demo videos, vendor-neutral**
  (#279, first part). `/odoo-ai-agents:odoo-setup voice` (step `70-speech`) records any endpoint
  that speaks the OpenAI audio API - hosted (OpenAI, Azure OpenAI, Groq, ...) or self-hosted
  (LocalAI, Kokoro-FastAPI, Speaches, openedai-speech) - with the NAME of its key variable, a voice
  per narration language (one voice, one language) and the speech-to-text check. New tools:
  `speech_client.py` (tts / stt / voices / probe, clips normalised to 48 kHz WAV),
  `pronunciation.py` (whole-token, case-sensitive, Unicode-aware respelling for the engine only,
  with a self-check), `narration_check.py` (word error rate with tones kept, brand and acronym
  slots, a `listen` verdict when speech-to-text cannot tell two readings apart) and
  `video_publish.py` (fit each scene to its narration, two-pass loudness, the `youtube-1080p`
  profile verified by ffprobe, captions, chapters, thumbnail, preview). The `video-produce`
  workflow gains a `languages` input, a storyboard with narration per scene and language, a
  `narrate` phase, a verifying `assemble` phase and a final `publish` phase. The narration talks
  the viewer through every scene: `video_publish.py fit` measures the stretch where the screen
  moves and nobody speaks and refuses a scene over the storyboard's `max_silence_s`;
  `narration_check.py` refuses a script in which a sentence runs on to the next line (a speech
  engine pauses at every line break as at a full stop). Still open from #279: the Playwright
  recorder with wait sidecars, fake-microphone voice input and wait trimming, prompt trials and
  the AI cost budget.
- `odoo-ai-agents` - **where a demo video goes** (#279). A video of a code change rides on its
  pull request as an attachment (`gh --attach`, under the repository plan's size cap, alone in
  its paragraph), placed through `git-toolkit:git-ops`; a video of documentation is published to
  the channel of `youtube.toml` (`/odoo-ai-agents:odoo-setup youtube`, step `75-youtube`,
  `scripts/lib/youtube_upload.py`: resumable upload, captions per language, thumbnail, playlist,
  `unlisted` by default) as the LAST step after acceptance and the i18n reconcile, and only its
  URL is embedded (App Store DEMO tab, docs-site page, module guide link). Videos live under the
  run directory and are deleted when the run ends; none is committed into a repository
  (`snippets/docs-after-change.md` § Where a video goes). `git-toolkit`'s `github-operator`
  knows the attachment rule (`git-toolkit` 0.9.1 -> 0.9.2).
- `odoo-ai-agents` - **documentation states the present, never its own history.** A guide, a
  store page or a docs-site page rewritten after a change describes how the software works now;
  wording such as "previously", "now", "after the fix" or "this version adds" is a finding of the
  public-docs contract and of each docs agent's own text gate (`snippets/public-docs-contract.md`,
  `odoo-doc-writer`, `odoo-doc-site-writer`, `odoo-marketer`).


## [8.0.4] - 2026-10-23

### Changed

- `odoo-ai-agents` - **one owner for every forward-port** (#276). `odoo-forward-port` forwards code,
  the docs a module ships and the pages of a docs-site repository with its one git shape: a
  SHA-preserving merge of the range tip closed by one merge commit, never a cherry-pick or a squash.
  A docs-site repository runs the new docs-site lane (`references/fp-docs-site-lane.md`): pages are
  classified per module installable at the target (`port`: re-verified and recaptured; `skip`:
  forwarded as they are), `odoo-doc-site` works in the integration worktree under `WORKTREE` +
  `LAND: caller`, and the PR is landed with a merge commit. `odoo-doc-site` loses its PORT mode;
  `odoo-intake` dispatches every port and every module upgrade directly to `odoo-forward-port` /
  `odoo-modules-upgrade` (no recon, no approach question), asking only when the intent is unclear.
  The documentation that closes a change is one snippet, `snippets/docs-after-change.md`, shared by
  the forward-port, the upgrade and the plan tail; a module `installable: False` at the target keeps
  the docs the change carried.
- `odoo-ai-agents` - **two documentation agents.** `odoo-doc-writer` documents a module for the
  people who use it (user guide, catalog); the new `odoo-marketer` writes the App Store page
  (`MODE: landing`, launched by `odoo-doc-illustration`) and every marketing piece (`MODE: copy`,
  launched by `odoo-content-draft`, now a launcher), verifying every claim before it is written and
  searching existing pages and drafts first. Both may split a large workload to child workers on
  disjoint files; every launcher reads the model-tier map by path and passes the cheapest tier that
  keeps the quality.
- `odoo-ai-agents` - **read before acting, read before asking** (#277, #278). `ODOO-AI-ETHOS.md`
  is rewritten shorter, with principle 2 now "Read Before Acting, Read Before Asking": the rules of
  the task's class are read just in time and once, a question to a human is searched first and
  carries the context, the roles, the modules and scope, the rule read and closed options, and an
  answer never widens past the question asked. The plugin's reading map is
  `snippets/read-before-act.md`, cited by `odoo-intake`, `odoo-coding`, the forward-port, the
  upgrade, the coder, the reviewer and the doc agents. `odoo-modules-upgrade` classifies every module
  as `upgraded` or `already-installable` (bump and migration policy per class, a P7 gate for both
  and for edited older migration scripts). `odoo-instance-ops` unions the framework validation
  classes into every tagged test run whose install set triggers them, the reviewer's R1 checks every
  section of the guideline files, and Convention 3 of `upg-conventions.md` says so.
- `odoo-ai-agents` - **public docs, fresh base, listing budget, authoring standards.**
  `snippets/public-docs-contract.md` names what a module guide, an App Store page, a docs-site page
  or a marketing piece may never contain (local paths, instance hosts and ports, credentials, real
  customers and prices, tracker references, internal names, non-demo screenshots); the three writing
  agents grep their files against it. `git-delegation.md` § Fresh base first: every repository is
  fetched and fast-forwarded through git-ops before a branch, range, review or port starts on it.
  Every skill and command description is rewritten in third person, key use case first, within the
  official listing rules; three pure user shortcuts leave the listing (`disable-model-invocation`), and
  the plugin's listing share drops from 6,100 to 5,510 chars. `odoo-forward-port/SKILL.md` is under
  500 lines again and the six other oversized skills (`odoo-intake`, `odoo-modules-upgrade`,
  `odoo-instance`, `odoo-git-rebase`, `odoo-brl`, `odoo-deep-survey`) keep their rules and summaries
  in `SKILL.md` with the step detail moved verbatim to a reference (`references/routing-table.md`,
  `phase-0.md`, `dispatch-detail.md`, `procedure.md`, `phases.md` and the existing phase-detail
  files), so the first 5,000 tokens re-attached after a compaction hold the rules; every reference
  file over 100 lines opens with a contents line, and agent colours use the documented set.
- `odoo-ai-agents` - **simple at the user, reversible by default.** ETHOS principle 1 is now
  "Boil the Ocean - and KEEP EVERYTHING SIMPLE": complete is not more, simplicity is measured at
  the people the result is for, and every state a user can reach has a simple way back.
  `odoo-platform-design-principles.md` gains "Reversibility over blocking" (a guard needs evidence
  and a way out for the same role; cascades only through core mechanisms; no narrowing of a
  lifecycle core allows); the architect writes the way out into the SRS, a coder that meets the need
  while coding decides it itself and records evidence and way out in its return, the reviewer's R2
  rates a guard without either HIGH, and the QA planner adds a slip-and-recover scenario per
  guarded action.
- `odoo-ai-agents` - the orphaned `snippets/read-before-write-contract.md` (cited by nothing; its
  rules live in the coder, the reviewer and `read-before-act.md`) is removed.


## [8.0.3] - 2026-10-21

### Fixed

- `odoo-ai-agents` - **databases on Odoo 20.0, real error causes** (#272). `odoo_db.py` picks the
  database API the imported checkout defines (`modules/db.py` or `service/db.py`) from its source
  text, so the read-only commands work on 20.0 and dropping an absent database stays idempotent.
  Errors name the real cause and the allocator forwards it. `odoo_db.py exists` no longer reads an
  unreachable cluster, a refused login or a database that refuses connections as absent: a `false`
  from Odoo is confirmed in the cluster catalog, a failed connection exits 8 / 9 / 1 with no answer,
  and release and resume never remove a filestore or free a lease on it.
- `odoo-ai-agents` - **no credential prose.** Database-password advice is removed from refusals,
  remedies and docs, and agent-facing prose in all three plugins no longer mentions keys, passwords,
  logins or tokens (the `LOGIN` step and `instance_login` are gone). `tests/test_no_credential_prose.py`
  keeps it out.
- `odoo-ai-agents` - **migrations are decided last** (#268). Migrations and version bumps are decided
  only after the dev loops, once a fresh install works, and only for modules installable before the
  change. The plan tail gains a conditional `migration` node, forward-port decides the migration dir
  at P9.6 after P9 is green, and the manifest version follows the C1 gate alone.
- `odoo-ai-agents` - **auto-mode and coder boundaries.** The auto-mode allowance covers a restored
  break-check edit of a data, security or test file, and the coder writes only inside its worktree.
  `docs/reference/odoo-code-quality.md`, which the coder and the reviewer use, gains the
  boolean-wrapping rule, and the upgrade skill's `upg-phase-detail.md` no longer prescribes a DCO
  sign-off: `git-ops` decides it, only where the repo requires it.
- `odoo-ai-agents` - **docs site.** The UI-term gate (gate 5) is removed, the demo company name is
  applied per language, and no second approval gate follows the approved page plan
  (`content-width.json` replaces `approval.json`). The docs venv uses the Python the docs repo states,
  is built beside the old one and swapped in only once it installs the requirements (a failed rebuild
  keeps the working venv), and a `--venv` path that is not a virtualenv is refused, never cleared.
- `odoo-ai-agents` - **live-run findings.** The lint gate verdict covers the PR's modules, and an
  unscoped core lint failing only on repo debt is informational when a scoped lint passed. A series
  whose HTTP listen default is the wildcard gets the loopback address, read from the checkout.
  `instance_status` reports a lease's served state from its `lease_token`. The scouting registry
  anchors are fixed and guarded, and the reviewer names the consumer of each finding.

### Changed

- `odoo-ai-agents` - **agents run no git** (#268). Skills, agents and commands never run a git
  command. Repo facts come from the new `odoo-local` `repo_facts` tool; every other git need is a
  `git-ops` request that states the outcome. The advisory delegate reminder hook covers every git
  command and reaches the node owner, and the boundary test fails on any git command, git-only flag
  or inline-read permission in agent prose.
- `odoo-ai-agents` - **Odoo Semantic tool surface synced to the server.** The surface SSOT follows
  the server source (still 31 tools and 9 resources): `test_class_inspect` pages the subclass list,
  `model_inspect` takes `name_filter`, dependency and impact answers describe auto-installed modules,
  module lifecycle answers describe renames and merges, `profile_name` resolves the accessible
  ancestor profile chain, and the pattern resource takes a `pattern_id`. IDE snippets regenerated.
- `git-toolkit` - **`git-ops` takes the request and the result, never commands.** Every op, a
  one-line read included, goes to a git agent: the INLINE mode and its allowlist are removed, and a
  context that cannot launch agents returns `NEEDS_CONTEXT`. A brief never carries git or gh
  commands or flags, and recipes are cited only by the agents that run them. New safety rule S13: a
  new branch is created without an upstream, and every push names its remote and branch.
  (`git-toolkit` 0.9.0 -> 0.9.1.)

Closes #268 and #272.

## [8.0.2] - 2026-10-21

### Fixed

- repo - the repo's venv setup (`make setup` and every target that needs the venv) no longer deletes
  a working venv when a rebuild fails, and rebuilds only when the content of `requirements.txt`
  changes. The new venv is built beside the old one and swapped in only after it works, a Python
  without `ensurepip` falls back to `uv`, and a fresh worktree sharing a venv through `VENV=...` no
  longer triggers a rebuild because its `requirements.txt` is newer. An older venv with an empty
  stamp is rebuilt once.

## [8.0.1] - 2026-10-21

### Fixed

- `odoo-ai-agents` - setup asks for the fork once per origin, and not at all for auto mode when the
  fork owner is already known on the machine.

## [8.0.0] - 2026-10-20

### Added

- `odoo-ai-agents` - **product docs site.** New skill `odoo-doc-site` and agent
  `odoo-doc-site-writer` write, update and port pages of a Sphinx docs-site repository (one branch
  per series) from code: they search existing pages and open pull requests before writing, capture
  branded screenshots in every site language on an instance built for the run, keep gettext catalogs
  safe (never the repo's catalog-rewriting translate target), build every language against the base
  branch, run content gates (banned terms, version prose, presentation through theme classes only,
  links, captured-text check of every screenshot) and accept the pages in a real browser before the
  pull request. Site policy lives on the machine in `docs-sites.toml`, set up by
  `/odoo-ai-agents:odoo-setup docs-site`.
- `odoo-ai-agents` - **one fork answer for every setup step.** Auto-mode, docs-site and instance
  setup read the user's fork from the push history of each clone and, when none is found, ask which
  account holds it, add the remote or create the fork only on an explicit yes.
- `git-toolkit` - **`[UPG]` and `[MIG]` tags in the Odoo commit convention.** `[UPG]` marks the
  upgrade of a module's code to a higher series (port and modernisation); `[MIG]` marks a commit
  adding database migration scripts for a database migration project, never a code upgrade. A repo
  whose history tags module ports differently keeps its own tag. (`git-toolkit` 0.8.0 -> 0.9.0.)
- `odoo-ai-agents` - **literal model names.** The coding guidelines require `_name`, `_inherit` and
  `_inherits` to be string literals; the reviewer's mechanical pass reports a non-literal value.

### Changed

- `odoo-ai-agents` - **one documentation route.** `odoo-intake` decides the documentation target
  (module docs, docs site, both, none) from recon facts and asks only on a miss; a single target
  runs its doc skill directly, a code change carries `docs-module` and `docs-site` tail nodes, and
  forward-port and module upgrade document after their own pull request.
- `odoo-ai-agents` - **instances are provisioned at haiku.** `odoo-instance` launches
  `odoo-instance-ops` for every build, test run, serve and export whenever the caller can launch;
  inline only for leaves, path-incremental loops, read-only checks and the caller's own lease
  teardown. A lease handed back up by that agent is held to the same teardown gates as one the
  caller took.
- `odoo-ai-agents` - documentation writers may launch the built-in `Explore` agent at haiku to trace
  code; a skill's frontmatter `model:` is recognised as applying for the rest of the turn.
- `odoo-ai-agents` - **a code upgrade is defined apart from a database migration.** A module code
  upgrade (UPG) produces source that installs on a fresh database of the target series, keeps its
  behaviour and is modernised as if newly developed there: it contains no migration script, touches
  no database and never asks how existing data will be migrated. A database migration (MIG) is a
  separate project the plugin never executes; `odoo-data-migration` writes its custom-module
  scripts only when asked. The upgrade no longer stops on a data-at-risk verdict: it writes
  `migration-notes.md` (renamed or removed models, fields, xmlids and selection values, changed
  field types, modules deleted as absorbed, changed `noupdate` data) without asking and points the
  pull request body at it. `odoo-intake` routes "migrate or upgrade the database" requests to a
  statement that the plugin does not run them and an offer to write the scripts, the prompt hook
  tells database migration apart from module upgrade, `/odoo-plan-upgrade` plans the code upgrade
  only, and the diff comparator no longer returns `data_at_risk`.
- `odoo-ai-agents` - **one approval per request.** Exactly one Plan-Mode approval, where the
  concrete execution plan exists (`odoo-planning`, a self-planning skill, `workflow-chaining`, or a
  doc skill that owns the request); `odoo-intake` settles intent, scope and approach with text
  questions and never enters Plan Mode; nothing under an approved plan stops again; SRS and design
  reviews and confirmations before outward or irreversible actions are text questions; work that
  turns out to need a plan invokes `odoo-planning`, and work outside the approved scope re-plans.
  `odoo-i18n`, `odoo-brl` and `odoo-qa-suite` no longer stop for approval, and workflow phases no
  longer stop.
- `odoo-ai-agents` - inside an approved scope the agent picks the model tier itself; only the
  `fable` tier asks. `odoo-instance` asks only before dropping a database the run did not create.
- `odoo-ai-agents` - **forward-port versions.** A forwarded module whose version the source bumped
  gets `max(target + 1, source)` on the target; a forwarded migration script is retargeted only when
  the target has the problem it solves.

### Removed

- `odoo-ai-agents` - **`odoo-doc-walkthrough`** (merged into `odoo-doc-feature-map`), the REDOC and
  TONE inputs of module docs (replaced by `CHANGE`), skill eval files, and tests that pinned prose
  wording or graded model output.

### Fixed

- `odoo-ai-agents` - the session-start permission hook no longer adds rules for throwaway state
  roots and prunes its own rules that point at a temp directory or a root that no longer exists.
- `odoo-ai-agents` - the version-history references no longer claim the legacy widget was removed or
  OWL became primary in the wrong series; the facts are verified against each series' source.

## [7.8.1] - 2026-10-20

### Fixed

- `odoo-ai-agents` - **auto mode no longer names a read-only upstream as a fork.** The auto-mode
  step counted the owner of every remote other than `origin` as a fork the agent pushes to, so
  an upstream a fork was made from (fetched only) was written into the `autoMode` allow and
  environment text as a push target, and the SessionStart hook kept re-applying it. A remote now
  counts as a fork only with local evidence of a push: a push entry in its remote-tracking
  reflog, `remote.pushDefault` / `branch.<b>.pushRemote` naming it, or a branch `git push -u`
  bound to one of its non-protected branches. Re-run `/odoo-ai-agents:odoo-setup auto-mode` to
  replace entries written by an earlier version.
- `odoo-ai-agents` - **`/odoo-ai-agents:odoo-setup --reset` runs again.** The reset step shipped
  without its executable bit and setup runs each step directly, so it failed with "Permission
  denied"; a test now requires every setup step to be executable.

## [7.8.0] - 2026-10-19

### Added

- `odoo-ai-agents` - **the venv carries the test imports the checkout names.** Odoo's test
  framework imports some packages only when present (`websocket-client` among them) and skips
  every browser, tour and Hoot test without them; several series never declare them in
  `requirements.txt`. The venv step reads those optional imports from the checkout's
  `tests/common.py` text, installs them with the tool that built the venv and verifies each
  import; a test run names a missing package before it starts and in its summary, findings and
  `job_wait` warning, with the remedy.
- `odoo-ai-agents` - **auto mode kept current with one human gate.** `/odoo-ai-agents:odoo-setup
  auto-mode` derives the trusted roots, organization, fork owner and protected branches from the
  catalog and the git remotes and, on one approval, writes tagged `autoMode` allow, soft-deny and
  environment entries plus `permissions.ask` rules into the user's settings, so routine
  development (edits, deletes, break-checks, local instances, git on feature branches) is never
  classified as destructive and the one action a human confirms is a push to a protected branch
  or a pull-request merge. A SessionStart hook re-applies the plugin's own entries after an update
  and never touches entries the user wrote. `snippets/permission-denial.md` tells an agent how to
  handle a refused call.
- `odoo-ai-agents` - **the frontend gate takes its series and checks references.**
  `verify-frontend.sh --series <X.Y>` replaces the environment-variable-only resolution; its static
  tier refuses a new JS import that does not resolve in the series tree and an xpath that inserts
  between a `t-if` and its `t-else`. The reviewer, the frontend coder and the coder cite it with
  the series, and a coder boots the web client of a node that touches `static/src`.
- `odoo-ai-agents` - **an icon is measured before it is done.** `scripts/lib/icon_gate.py` renders
  through the first rasterizer available (headless Chrome included), proves the PNG kept its
  colour and plate, writes the 32 px preview and its zoom, and samples a sibling icon's plate and
  corner radius; the icon designer inherits a module family's palette, draws its own geometry
  instead of looking up glyph paths it has no source for, can build the long-shadow style, and
  returns only after the gate passes and two written reads of the preview.
- `odoo-ai-agents` - **per-series coding guidelines carry the rules agents asked for**, marked as
  plugin rules beside the upstream text: the order of imports in a module's `__init__.py` files,
  the XML comment an always-invisible field carries and the core test that enforces it from the
  series that ships it, the desktop and mobile JS suite classes to tag together and how touch is
  established under each runner, and the rule that an inherited QWeb template never inserts
  between a `t-if` and its `t-else`.
- `odoo-ai-agents` - `instance_build` accepts `conf_options`, extra `[options]` keys for the
  generated config file (a lint module's own scoping options, for one); keys the tool owns are
  refused by name. The server-wide step also proposes modules whose manifest text asks to be
  loaded server-wide.

### Changed

- `odoo-ai-agents` - **a parked lease is identified by its addons path too.** `lease_find` compares
  the caller's resolved tree with the parked row's, names every mismatch with both paths and the
  way to resume that lease on purpose, and `lease_adopt` refuses a parked lease of another tree.
- `odoo-ai-agents` - **`job_wait` reads languages from the database** once the job finished and
  falls back to the log only for requested languages, treats both of Odoo's completion lines as a
  finished registry load, measures a Hoot or QUnit run from any test file, and documents that the
  summary's `STATUS` is the script's exit status, not the test verdict.
- `odoo-ai-agents` - **the lint gate is scoped to the change's own tree**: the lint toolchain
  exports the shortest path suffix unique on the run's addons path instead of a basename every
  worktree shares, and the lint-gate snippet names only core `test_lint` plus whatever lint-class
  modules the addons path ships, scoped through their own options and read as inconclusive when a
  companion is not loaded server-wide.
- `odoo-ai-agents` - **distribution-specific conventions are gone**: vendor-gated naming rules,
  the vendor manifest key for a module rename, vendor lint module names and vendor example names
  are deleted from every agent-facing text; the contract key `viindoo_profile` is `osm_profile`.
- `odoo-ai-agents` - the forward-port local merge concludes itself (the human gates are the plan
  and the pull-request merge) and a forwarded migration dir is retargeted only when every module
  its script acts on is installable at the target tip; an instance is restarted on its own lease
  (park, then serve) and a manifest change is an update build; a test dispatch without
  `GATE_ROLE` runs as node-verify unless it installs a lint-class module; a caller that launches
  the test writer provides its instance and commits its files; a data rule is broken only by
  editing the file; the acceptance tester reads records as the role that owns them, A/B-tests a
  symptom outside the change before blaming the environment, and runs at sonnet when a scenario
  needs fixtures built; documentation captures assert state on the leased instance itself; a
  worker's brief spells out every git verb it never runs and that it writes only inside its own
  worktree.
- `git-toolkit` - **one plain git command per call, never a stash, one human gate.** Every git call
  a git agent makes is one `git -C <worktree> <subcommand>` with no chaining, assignment or `-c`
  override, with a single spelled-out editor exception for rebase; a dirty tree before an
  integration op is BLOCKED instead of stashed; the operator never edits file content beyond
  resolving a conflict to the stated intent, and an import-only conflict in a package
  `__init__.py` is resolved by union. The only operation a human confirms is a push or deletion
  that changes a protected branch without a pull request, or merging one; every other rewrite runs
  under its backup and tree-identity proof. Sign-off is added only when the repository requires it
  (a DCO check, a stated contributing rule or the brief), never inferred from trailers in history,
  and every git agent returns the final commit subject and names any message it rewrote.
  (`git-toolkit` 0.7.0 -> 0.8.0.)

## [7.7.0] - 2026-10-16

### Changed

- `odoo-ai-agents` - **haiku-first lifecycle: the plan is the authority and the main agent runs
  it.** A design session (`odoo-solution-architect`) writes the SRS, launches one read-only
  `odoo-impact-recon` at haiku and sets a build-tier hint per node; `odoo-planner` (sonnet) names
  the agent, mode and model of every node and copies a default tail - review R1 (haiku) then R2
  (sonnet) with R3 (opus) for specialist domains, acceptance in parallel, one merged fix round
  capped at three, i18n and docs behind `when:` conditions, integrate, monitor, merge. One
  `odoo-coder` owns each build node end to end (tests first, instance runs through the
  `odoo-local` tools, `impact-map.md`, commit) and is resumed by SendMessage for fixes. One
  `odoo-doc-writer` documents a module in three modes; one debugger handles an incident per tier.
  Coding guidelines are read by file type (`tests.md` per series); a module under edit is read
  from disk, the index answers for the rest; worktrees live under `$ODOO_AI_HOME/projects`.
- `odoo-ai-agents` - the `run-harness` driver skill, `odoo-backend-coder`, `odoo-review-scoper`
  and the six documentation agents are deleted; the orchestration lint keeps only rules that read
  a closed value; the test suite keeps runtime and structural tests only.
- `git-toolkit` - **the caller names the worktree location.** A mutation brief gives `worktree`
  (an exact absolute path) or `worktree_root` (a directory; `git-operator` creates
  `<worktree_root>/<branch-slug>` under it); the operator never picks a sibling of the repo or a
  temp dir, and a brief with neither field returns BLOCKED. The S9 example in the safety contract
  follows. (`git-toolkit` 0.6.9 -> 0.7.0.)

## [7.6.1] - 2026-10-11

### Fixed

- `odoo-ai-agents` - **doc images fit the page on the app stores.** Images in a module's RST
  docs rendered at their full file width (a screenshot captured at device pixel ratio 2 is
  2560 px wide), so the Documentation tab on apps.odoo.com scrolled sideways. Every image in any
  RST published on the internet now carries Bootstrap's `img-fluid` (plus `d-block mx-auto` for a
  block image) and a `:width:` in px equal to its intended display width, which both stores
  honour: large screenshots shrink to the column, small crops and icons keep their captured size.
  The reference gate rejects an image without the class or the width, a width above the file's
  pixel width, and options that stretch or do nothing on the stores (`%` widths, `w-100`,
  `:scale:`, `:height:`, `:align:`). Existing docs need one pass to add the class and width.

## [7.6.0] - 2026-10-11

### Changed

- `odoo-ai-agents`, `git-toolkit` - **every agent launch picks its model from one capability map
  by the kind of work, not by size.** haiku now takes finding and gathering work (code, OSM, git,
  GitHub, web lookups), instance build/serve/test and log watching, mechanical edits, and code
  whose scope and business rules are already stated; sonnet takes judgement - inferred-rule code,
  debugging, review, synthesis, coordination, git history rewrites and conflict resolution,
  translation (which must read context), customer-facing content; opus is kept for solution
  design, long complex plans, legal/accounting/regulatory and other deep specialist domains, and
  for the step after an evidenced sonnet failure. Context size is never a reason to raise a tier
  or split work, so the caps that did (the 120-requirement BRL cluster, the ~8-module review
  partition, the 40-intent-file rebase cap, size-based opus/fable escalations) are gone. Retiered
  defaults: instance operations, review/doc scoping, the installable prober, the feature
  cataloger, the doc planner, the git surveyor and GitHub operator run on haiku; the git pipeline
  lead runs on sonnet (opus for a port across major versions); the deep-survey skill runs on
  sonnet. The coding coordinator now runs at the tier its caller judges for the node instead of a
  sonnet floor.
- `odoo-ai-agents` - **the session's main agent learns the map at start-up.** The SessionStart
  orchestration digest tells it to pass `model` on every agent launch, plugin or built-in (an
  omitted model inherits the caller's), and points at the map by an absolute path.
- `odoo-ai-agents`, `git-toolkit` - **model rules live where the caller reads them.** An agent
  reads its own instructions only after it was launched, so agent bodies no longer carry rules
  about their own model; those rules sit in the shared map or in the skill that launches the
  agent. The documented resolution order now matches Claude Code (launch `model`, then the agent
  default, then `CLAUDE_CODE_SUBAGENT_MODEL`, then the caller's model).
- `odoo-ai-agents` - **execution plans state business results.** Every plan node carries a
  business objective (who is helped, which job gets done) and business-observable acceptance; a
  technical criterion from the design is restated as the outcome it serves, with a pointer back.
  Long, complex plans are planned on opus, small narrow ones on sonnet. The acceptance stage
  writes its independent oracle from the acceptance node's business objective and outcomes.

### Removed

- `odoo-ai-agents` - the human-confirmation gate for opus intent extraction in forward-port (the
  extraction tier is now haiku or sonnet), and the workflow lint rule that forbade haiku for
  evidence-backed feature verdicts.

## [7.5.0] - 2026-10-09

### Added

- `odoo-ai-agents` - **user guides are organized around the business roles that use the module.**
  A guide opens with the business process and who acts at each stage, then setup for the
  administrator (install, configure, assign access rights), then one chapter per role with that
  role's tasks in process order. The feature cataloger also writes `role-map.json` (each security
  group the module gates, its UI name, the job title of the person who holds it, what it can do,
  and the process stages with the role acting at each), scenarios are authored per role task
  including the administrator's setup, and the doc skill prepares the catalog and role map for every
  doc layer. A module with no security group of its own still gets a user role.
- `odoo-ai-agents` - **App Store landing pages are written for the buyer.** Before drafting copy,
  `odoo-content-draft` builds a buyer profile (target segments grounded in the module, the buying
  committee with its pains and desired outcomes, status quo, objections, messaging pillars). The
  target market is proposed from the module and confirmed once by the user, never guessed. The
  landing opens on the outcome for the segment, then the buyer's pains, outcomes, how the process
  runs across roles, key features and who it is for; its sections and markers are defined once in
  the template's Section Map, and a test keeps the skeleton, the copy drafter, the writer and the
  packaging workflow in agreement. Landings state only what the module supports.

### Fixed

- `odoo-ai-agents` - **doc images land where both app stores can serve them.** The root of
  `static/description/` holds only the icon, the store pages and the cover (`main_screenshot`,
  first in the manifest `images` and shown on the English landing); every other image a module
  ships lives directly in `static/description/assets/` under one naming rule
  (`<slug>[.<locale>].<ext>`). A user guide references an image as `assets/<file>` and the store
  page as `./assets/<file>`, forms the stores and Odoo's Apps view rewrite to the module's
  `static/description/`; the `../static/description/<file>` form the docs previously required
  renders as a broken image on the store's Documentation tab. The reference gate enforces the
  convention, accepts a public `https://` image such as a vendor logo and the vendor listing link
  `/apps/modules/browse?author=<vendor>`, rejects private host names and instance routes, and, run
  on a whole module, lists unreferenced images so the skill deletes them in the docs commit. Writers normalize off-convention image
  references in the files they write instead of following whatever layout the module already had.
- `odoo-ai-agents` - **module docs never land on a principal checkout.** Documenting a module
  straight from its repository checkout used to write and commit on whatever branch was checked out.
  The doc skill and the module-packaging workflow now create a docs worktree and branch at that
  checkout's HEAD once the plan is approved (asking once when the module has uncommitted changes),
  and use a worktree handed in by a run or a caller as is. The module-packaging workflow keeps its
  run files under the state root instead of cwd-relative `.odoo-ai/` paths and runs the generated
  walkthrough scenarios for a full role-based guide.

## [7.4.3] - 2026-10-07

### Fixed

- `odoo-ai-agents` - **hooks that add permissions at the same time no longer break the Claude
  settings file.** At session start the browser and state-root permission hooks both add rules to
  `settings.json` when they are missing, and Claude Code runs them in parallel. Each rewrote the
  file in place with no lock, so one could drop the other's rules or leave invalid JSON (a stray `}`
  at the end); Claude Code then loaded every plugin disabled. This hit every fresh cloud session,
  which starts without those rules. The settings writers (`config_merge.py` `json-merge`,
  `json-ensure-allow`, `json-prune-allow`, `mcp-server-set`, and the skill-listing budget step)
  now take an exclusive lock for the read-modify-write and publish the file atomically.

## [7.4.2] - 2026-10-04

### Fixed

- `odoo-ai-agents` - **an unfinished run continues on its own when the main session's turn ends.**
  `drive-continuation` sent its drive-to-done reminder as a `systemMessage`, which on `Stop` reaches
  no model (measured on Claude Code 2.1.288), so a run left at `NEEDS_NEXT` waited for the user to
  type "continue". The reminder now rides `additionalContext`, which the model reads in one more
  turn. It is given once per run and node, and stays silent while a dispatched agent - or, on an
  attended surface, a background shell or Monitor - will wake the session. A model that stays
  stopped on purpose (an L2 gate, a `BLOCKED` or `NEEDS_CONTEXT` run, a pause the user asked for)
  ends that turn by restating what it waits for, so a caller that reads only the last message still
  gets the pending question.
- `odoo-ai-agents` - **SubagentStop notes reach the subagent, and its report survives them.** The
  `enforce-grounding` notes and the `enforce-teardown` browser advisory were a `systemMessage`,
  which on `SubagentStop` reaches no model; they now go to the subagent as `additionalContext` (a
  grounding note is not sent once the report was handed back through `SubagentHandback`). The extra
  turn a note or a block buys ends on a message that replaces the report the caller receives, so
  every such note and every SubagentStop hard-block reason now tells the subagent to repeat its
  complete report, continuation block included - or, when it stopped only to wait for a teammate it
  launched, to keep waiting. On the main session's `Stop` the browser advisory stays a line for the
  user, since the main session often keeps a page open on purpose.
- `odoo-ai-agents` - **the SubagentStop hard gates check every stop.** The grounding-lie,
  instance-teardown and background-wait gates skipped any stop a hook had continued, so a report
  rewritten in the turn a note or block bought - claiming OSM grounding with no OSM call, dropping
  the forwarded `INSTANCE_HANDLE`, or ending on a running background command - reached the caller
  unchecked. They now check every stop, a continued one included: a block is given on every fresh
  stop - a first stop or a caller's resume - and at most once inside one hook-continued chain, so a
  block the subagent ignores cannot loop.
- `odoo-ai-agents` - **the grounding label has one form, and the gate reads only its value.**
  `enforce-grounding` took `grounded: osm` anywhere in any text the subagent ever wrote, in any
  case, as a claim, so a reviewer citing a test, an agent saying it made no such claim, a corrected
  earlier report and even the honest `grounded: OSM unavailable - ungrounded` were blocked as a lie,
  while labels spelled `Grounding:`, `grounding:` or `osm-indexed` were never checked.
  `osm-first-contract.md` now defines the label once: the one line of the report the caller
  receives, outside any code fence, `grounded: <value> - <explanation>`, where the value is the
  first word and one of `osm`, `hybrid`, `local-source`, `ungrounded`, `unknown`, or a
  `<key>=<n>` tally over them in any order. The gate blocks, with no OSM call, only `osm`,
  `hybrid` or a tally with an osm or hybrid count above zero; it never reads the explanation, so
  an honest value passes whatever its explanation says. A value outside the set claims nothing and
  earns a note with the exact form; the label quoted whole, mid-sentence, in a table, JSON or a
  fence is a mention. Every agent, skill, report and artifact template uses this form - honest
  labels read `grounded: ungrounded - OSM unavailable` or `grounded: local-source - not
  OSM-indexed` - and return blocks that carry it are sent as plain lines; `odoo-qa-planner` also
  states its label in its return.
- `odoo-ai-agents` - `permission-denied-teardown` also wrote its refused give-back advice to
  `additionalContext`, a field the harness does not read from a `PermissionDenied` hook. The advice
  is now a line for the user only; the dispatch gets it in the reason of the teardown gates, which
  fire while the lease is still live.
- `odoo-ai-agents` - the strand telemetry of `report-terminal-status` compared the continuation
  block's raw status, so a `NEEDS_CONTEXT(<field>)` refusal or a backticked status was logged as a
  stranded dispatch. It now compares the status by its key, as the teardown gates do.

### Removed

- `odoo-ai-agents` - the `parse-continuation` SubagentStop hook. Its run-continuation notice was a
  `systemMessage`, which reaches no model, and nothing a SubagentStop hook emits reaches the parent
  model; the caller reads `NEEDS_NEXT` from the continuation block of the subagent's report.
- `odoo-ai-agents` - the legacy bare `SUGGESTED_NEXT:` line. The fenced `continuation` block is the
  one channel the driver reads: no skill, agent or contract emits, documents or reads the bare
  line any more, and a status or next step written outside the block reaches no driver. The
  templates that showed a status outside the block - the early refusals of the diff comparator,
  the intent extractor and the git-rebase P3 gate, the feature cataloger's result block, and
  continuation shapes fenced as `yaml` - now show it inside a `continuation` block.

## [7.4.1] - 2026-10-03

### Added

- `odoo-ai-agents` - **`/odoo-ai-agents:odoo-setup` offers to raise the skill listing budget
  (step `35-skill-listing-budget`).** Claude Code shows the model every skill's description in one
  listing capped at a share of the context window (1% by default) and drops the descriptions of
  whatever does not fit; at the default on a 200k-token window its bundled skills plus the installed
  plugins' skills overflow it, so most skills reach the model by name only. The step measures the
  session's listing and, only when it overflows, asks before writing `skillListingBudgetFraction`
  to the user settings file, stating the tokens the raise adds per turn. It never writes project or
  local settings, never lowers a value, and is skipped with `ODOO_AI_NO_LISTING_BUDGET=1`. It uses
  the CLI's own debug-log measurement only when that line is newer than every settings file, plugin
  and skill file it depends on and was written by a session of this project; otherwise it counts the
  installed skill files plus the bundled skills' observed cost, so a re-run after a raise finds
  nothing to do.

### Changed

- `odoo-ai-agents` - **skill and command descriptions are rewritten by meaning, in English only, to
  fit the shared skill listing.** Each states what it does, its core trigger and a route-out only
  where a neighbour is genuinely confusable; trigger lists in other languages, paraphrases and
  examples are gone (the model maps the user's language to the English description). Each plugin of
  this repo has a fixed share of the listing, sized to leave room for the user's own skills and
  enforced by `test_skill_description_budget.py`.
- `odoo-ai-agents` - `/odoo-run-brl` is a user shortcut only (`disable-model-invocation`): it leaves
  the model's skill listing, and the model routes to the `odoo-brl` skill.
- `git-toolkit` - the `git-ops` description is English-only and fits the plugin's share of the
  listing: any git or GitHub task however casually asked, or a pasted PR/issue URL, and it defers to
  a domain front door (code review, rebase, forward-port) when one is installed.
- `odoo-semantic-mcp` - the `/odoo-semantic-mcp:connect` description is shortened to fit the
  plugin's share of the listing. (`odoo-semantic-mcp` 1.0.1 -> 1.0.2.)

### Fixed

- `odoo-ai-agents` - **the advisory hooks say each thing once per context window.** `detect-intent`
  and `remind-delegate` added the same text to the model's context on every prompt or tool call, and
  every copy stayed there; the Stop and SubagentStop advisories (`drive-continuation`, the browser
  advisory of `enforce-teardown`, the `enforce-grounding` notes and the `parse-continuation` nudge)
  repeated the same warning at every turn end or subagent stop. Each now checks the transcript
  since the last compaction (shared `hooks/advice-once.sh`) and emits only what is not already
  there; after a compaction, or when the text changes (another run node, another page left open),
  it is said again. Hard blocks are never deduplicated.
- `odoo-ai-agents` - `detect-intent` no longer classifies prompts the harness submits on its own (a
  background task's `<task-notification>`, another agent's peer message): they carry a subagent's
  report, not the user's intent or language, and earned the Odoo hints on most turns of any session
  that dispatched agents.
- `odoo-ai-agents` - **the lease gates finish well inside their timeouts on long transcripts.** The
  Stop/SubagentStop teardown hook, the unowned-lease-mutation deny and the live-lease handback deny
  parsed the whole transcript several times, once with a quadratic call/result join; on a long
  session or a dispatch of tens of MB they ran out their 8 s / 5 s timeouts, and a hook the harness
  cancels decides nothing, so a subagent could stop, or a lease it did not own could be released,
  without the gate. Each scan now reads only the lines that can hold its calls and their results
  (shared `hooks/transcript-lines.sh`), the Stop event reads only the browser lines (the lease and
  report checks run on SubagentStop only), and calls are paired with results by id lookup. The
  answers are unchanged.
- `odoo-ai-agents` - **run reminders follow the run this session last wrote.** The mid-run delegate
  reminder and the unfinished-run reminder fired for any `NEEDS_NEXT` run record in the state dir,
  so a run abandoned by another or long-dead session kept every later session "mid-run". A run is
  now this session's when the last write to its record came from one of the session's calls naming
  it (of several, the one written last is named); a stale record of another session stays silent,
  and when ownership cannot be told (no readable transcript) the reminders keep their earlier rule.
- `odoo-ai-agents` - **the delegate reminder makes no permission decision.** `remind-delegate`
  answered every reminder with `permissionDecision: "defer"`; interactive sessions ignore it, but a
  `claude -p` or SDK run stops at that tool call, so a headless run ended at its first heavy tool
  call mid-run. The reminder now carries context only and leaves the call to normal permission
  evaluation.
- `odoo-ai-agents` - `drive-continuation` named a run record without `run_id` as `'?'`; it is named
  by its `run-<id>.json` file.
- `odoo-ai-agents` - **agents hand their report back alone, after every other result is read.** The
  completion rule named `SubagentHandback` as the one tool call a turn may end on, which led agents
  to send it in the same message as their last command; a handback is written before that command's
  result exists, so callers received a placeholder or a verification claimed before its output was
  seen. The spawner completion contract and the worker brief now say the handback goes alone in its
  own message after every other result (teardown included) is read, and a test checks that every
  agent points at its plugin's return-path rule.
- `git-toolkit` - the same fix for the toolkit's agents: `snippets/completion-reporting.md` says the
  handback goes alone in its own message after every other result is read (a report sent beside its
  last command could not contain that command's result), and each agent's pointer to it says "alone"
  instead of the ambiguous "last". (`git-toolkit` 0.6.7 -> 0.6.8.)

## [7.4.0] - 2026-10-02

### Added

- `odoo-ai-agents` - **`instance_build` and `instance_serve` take a per-call `server_wide`
  `{exclude, include}`.** One call can drop or add server-wide modules without touching the catalog
  row, which stays the default; the core default is always first in the resulting `--load`.

### Changed

- `odoo-ai-agents` - **code first, then ONE `odoo-test-writer` per node proves the tests by
  breaking the rule.** Tests were authored before the code, and "red" was read as an ordering
  rule. Red now means sensitivity: a test must fail on its assertion when the business rule it
  guards is deliberately broken. `odoo-coder` runs the coders first, decides the test leg from the
  actual diff, then launches one test writer per node that writes or adjusts tests and proves them
  with a real break-check on the node's instance. The leg is stated as principles and left to the
  agents' judgment (free-form report, no record grammar, no closed no-test list).
  `snippets/test-sensitivity-contract.md` replaces the test-first, red-evidence and test-exemption
  contracts; the `RED_TEST_PATH`, `RED_MODE` and `TEST_EXEMPTION` brief keys are retired, and
  `odoo-coder` always hands `odoo-test-writer` the node's `INSTANCE_HANDLE` for its break-checks.
- `odoo-ai-agents` - **`test-behavior-contract.md` protects outcomes, not implementation.** A Form
  test simulates the user, a test never freezes a manifest, a name, a count or an i18n string, tests
  stay simple, and `odoo-test-writing` reads the test framework and searches the existing tests
  before it writes.
- `odoo-ai-agents` - `odoo-forward-port`, `odoo-git-rebase` and `odoo-modules-upgrade` adapt the
  code first and let the node's test leg adapt the tests; bucket (a) uses an absorption probe.
- `odoo-ai-agents` - **a node returns the commit range it made, and `run-harness` lands only the
  commits not yet landed.** The coordinator never runs below `sonnet`.
- `odoo-ai-agents` - **the spawner's R0 picks the move from the launch tool it holds.** Where the
  tool has a `run_in_background` parameter the coordinator launches with `false` (several in one
  message run concurrently) and does not end its turn while a teammate runs; elsewhere it launches
  and ends the turn to be woken.

### Fixed

- `odoo-ai-agents` - a nested spawner that ended its turn after an async launch was never woken in
  print mode, so the child's result went to the main session. The background-wait and teardown
  gates now also understand `Monitor` tasks and refuse an unattended subagent stop while a teammate
  it launched still runs.
- `odoo-ai-agents` - the coordinator source-write gate exempted `/tmp`; it no longer does.
- `odoo-ai-agents` - a build did not reliably find `odoo-bin`; it now looks in the lease's `odoo_root`.
- `odoo-ai-agents` - an `addons_path` override that drops the Odoo checkout's core addons is refused
  at lease acquire and by `instance_serve`.
- `odoo-ai-agents` - `instance_i18n_export` ran Odoo without the server-wide set its database was
  built with. It now applies the same `--load` as `instance_build` (core default + the lease's
  `server_wide_modules`) and takes the same `server_wide` adjustment; the `i18n export`
  subcommand gets the set in its config file.
- `odoo-ai-agents` - allocator receipts survive a trimmed pipe, and `--help` passes the lease gate.
- `odoo-ai-agents` - `ensure-ethos-import` no longer lets a `--plugin-dir` checkout replace a valid
  marketplace import.
- `odoo-ai-agents` - `docs/setup.md` and `05-prereq-check.sh` said the platform nesting cap is 5.
  Claude Code 2.1.288 defaults `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` to 3, counts the main
  conversation as depth 0, and drops the launch tool from an agent at depth 3. R0 move 1 now states
  the cap and how depth is counted, every other mention points there, and a test keeps it that way.
- `git-toolkit` - **a launcher collects a child's result by the launch tool it holds.**
  `snippets/git-nesting-protocol.md` said every launch is asynchronous and a dispatched launcher is
  always woken with its child's result. That is untrue where the launch tool has a
  `run_in_background` parameter: there a subagent that ends its turn is not woken, and the child's
  result goes to the main conversation. The new N0 rule branches on the launcher's own tool - with the parameter, launch
  with `run_in_background: false` (several in one message run concurrently) and never end the turn
  while a child runs; without it, launch and end the turn to be woken once per child. It adds the
  async-receipt rule and tells the main conversation to resume a nested launcher instead of acting
  on its child's result. `git-pipeline-lead` and the `git-ops` skill point at N0.
  (`git-toolkit` 0.6.6 -> 0.6.7.)

## [7.3.0] - 2026-10-01

## [7.2.0] - 2026-09-28

### Added

- `odoo-ai-agents` - **the build tools apply languages, demo data and server-wide modules
  themselves.** Agents used to splice `--load-language`, the demo flag and `--load` into
  `extra_args` by hand, the tool checked none of it, and every `INSTANCE_HANDLE` reported `demo` /
  `languages_loaded` as `null`. `instance_build` now takes `languages` (the tool always adds `en_US`
  and passes `--load-language` on every build) and `demo` (`on` / `off`); it passes `--load` = the
  series' core default read from the lease's Odoo checkout + the catalog row's
  `server_wide_modules` (no `--load` when the row declares none), and `instance_serve` serves the
  same set (`served_server_wide_modules`).
  `job_wait` reports `languages_loaded` / `languages_failed` and `warnings` - a module Odoo says
  must be loaded server-wide (with the catalog fix to make) or demo data that failed to install. The
  handle's `demo` and `languages_loaded` are read from the database itself (`facts_source`:
  `database`, else the build records of every lease on it), so a forwarded database reports what it
  really holds. New error codes: `SERVER_WIDE_CORE_UNKNOWN`, `ODOO_SOURCE_FACT_UNKNOWN`,
  `TEST_DB_HAS_DEMO`, `DATABASE_BUSY`.
- `odoo-ai-agents` - **`instance_i18n_export` exports translation files with Odoo's own exporter.**
  Per module the `.pot` first, then one `.po` per language, all from one database, with the export
  command line the lease's checkout declares (the server flag or the `i18n export` subcommand). It
  refuses a database where an exported module lacks its demo data (`I18N_EXPORT_NEEDS_DEMO`) or a
  language is not loaded (`I18N_LANGUAGE_NOT_LOADED`), and a module found in two addons directories
  (`MODULE_SHADOWED`). Files keep the name the module already uses and are written exactly as Odoo
  produced them, replaced only by a finished export; `job_wait` lists them in `exports`.
- `odoo-ai-agents` - **each catalog row declares its server-wide modules, confirmed by the
  operator.** `instances.toml` rows gain `server_wide_modules` - the deployment's `--load`
  additions; Odoo's core default is read from the checkout and never listed.
  `/odoo-ai-agents:odoo-setup` (AI-6, step `46-server-wide`) proposes the list from the addons' own
  code, Odoo Semantic and an optional probe build's log, then records only what the operator
  confirms, including modules detection cannot see.
  `/odoo-ai-agents:odoo-setup refresh [--version X.Y] [--profile P]` re-derives a declared row's venv
  facts and server-wide set without re-declaring it; catalog writes on an existing row go through one
  upserting writer (`config_merge.py toml-upsert-instance-keys`, string arrays included).
- `odoo-ai-agents` - **a subagent can no longer hand back its report while it holds a live lease.**
  `SubagentHandback` delivers the report to the caller the moment it runs, before SubagentStop, so
  the teardown gate there came after the caller already held a report whose lease was never given
  back. A third PreToolUse hard deny, `hooks/block-handback-with-live-lease.sh`, refuses the
  handback (a refused one delivers nothing) until each lease the subagent obtained is released,
  parked, or forwarded in the message's own `continuation` fence; it shares its check with the
  SubagentStop gate (`hooks/teardown-check.sh`).
- `odoo-ai-agents` - `scripts/lib/odoo_source_facts.py` reads a series' facts from an Odoo
  checkout's source text (never importing it): option spellings, the demo default, the core
  `--load` default, the port option keys, the core package, the export command line, the supported
  Python range, and the addons that declare themselves server-wide. Allocator verb `record-build`;
  `odoo_db.py` verbs `db-facts` and `i18n-state`.

### Changed

- `odoo-ai-agents` - behavior callers must know:
  - `instance_build` `demo` is required for op `init` and refused for `update` and `test`. A test
    build always runs the series default read from the checkout; where that default loads no demo,
    a test build on a database that holds demo data is refused (`TEST_DB_HAS_DEMO`) - build it on a
    fresh lease. `test_mode reuse` (`-u`) is the way to re-run the tests of installed modules on
    every series: on recent series `-i` skips an installed module and runs none of its tests.
  - `instance_build` `extra_args` also refuses `--load`, `--load-language`, `-l` / `--language`,
    `--with-demo` and `--without-demo` (and any accepted prefix or combined short flag of them).
  - `instance_serve` no longer takes `load_modules`; it always serves core default + the lease's
    declared set.
  - `catalog_read` rows and lease rows carry `server_wide_modules`; a lease keeps the set it was
    acquired with, so after a catalog change release the lease and acquire a new one. Lease rows
    also carry `built` (sticky demo, union of proven languages); older readers ignore both keys.
  - One build or export runs on a database at a time, across every lease on it: another is refused
    with `DATABASE_BUSY` naming the running job - `job_wait` it, then call again.
  - An Odoo the tools launch never reads the operator's `~/.odoorc`: it gets a generated config file
    through `-c` and `$ODOO_RC`, so a `without_demo`, `data_dir` or `db_*` there no longer changes a
    build. The database password comes only from `ODOO_PG_PASSWORD` or `~/.pgpass`.
  - `lease_park` parks a lease that was built and never served (nothing to stop); `NOT_RUNNING` now
    means the lease is already parked or orphaned.
  - `scripts/lib/odoo_port_keys.sh` is removed: port option keys, the demo flag spelling and the log
    namespace are read from the launcher's own checkout (`scripts/lib/odoo_cli_facts.sh`).
- `odoo-ai-agents` - **the Python a venv needs is read from the Odoo checkout.** `45-venv.sh`
  (`suggest`, `create-venv`, `record-env`) and step 40 read `MIN_PY_VERSION` / `MAX_PY_VERSION`,
  else `python_requires`, else Debian metadata, else a Python 2 launcher shebang;
  `odoo-python-matrix.json` answers only when no checkout is readable. `create-venv` warns when an
  explicit `--python` lies outside the range and, with pip, looks for an in-range interpreter rather
  than building with an out-of-range one. A series whose checkout declares Python 2 gets a Python
  2.7 venv built with `virtualenv` (neither uv nor `-m venv` can target Python 2; exit 3 when no
  Python 2.7 or suitable virtualenv is found).
- `odoo-ai-agents` - **the teardown gate is per lease.** A forwarded `INSTANCE_HANDLE` clears only
  the lease whose token it carries in the report's `continuation` fence; one handle no longer clears
  a second live lease.
- `odoo-ai-agents`, `git-toolkit` - **a report travels in `SubagentHandback` when the agent has it.**
  The return-path rule (`snippets/spawner-completion-contract.md` R3, and `git-toolkit`'s
  `snippets/completion-reporting.md`) now reads: with `SubagentHandback` in the toolset, call it once,
  LAST and after teardown, with the full report - `continuation` fence and every forwarded
  `INSTANCE_HANDLE` included - since only that message reaches the caller and a second call is
  refused; otherwise the report is the final text of the turn. Every hook that reads a subagent's
  report (teardown, continuation nudge, terminal-status telemetry, grounding) reads the handback
  message, else the final message, from the subagent's own transcript (`hooks/final-report.sh`).
  (`git-toolkit` 0.6.5 -> 0.6.6.)
- `odoo-ai-agents` - **translation keeps Odoo's export as Odoo wrote it.** Every export - `.pot`
  first, then each `.po` - comes from one build with demo data and every target language loaded,
  through `instance_i18n_export`. After an export only `msgstr` content may change: no rewrap,
  reorder, header or comment edit, and a missing `#. module:` comment is fixed at the source and
  re-exported, never added by hand. An empty `msgstr` is translated, and stays empty when the
  correct translation equals its `msgid`; the `msgid` is never written back into it (the old
  "restore the committed entry" step did exactly that).
- `odoo-ai-agents` - `odoo-acceptance` runs its Phase 2a automation tests on a fresh lease with the
  series default, never on its demo-carrying acceptance cluster; `odoo-forward-port` and
  `odoo-modules-upgrade` release their test instance once the last gate passes and let
  `odoo-acceptance` and `odoo-i18n` build their own instances.

### Fixed

- `odoo-ai-agents` - **a server-wide module left out of a build went unnoticed.** The `--load` set
  depended on an agent following a four-step lookup; a skipped step still built "successfully" with
  one warning line in the log. The set is now applied by the tools, and `job_wait` turns that log
  line into a warning naming the catalog row and the `refresh` call that fixes it.
- `odoo-ai-agents` - the caller of a subagent that handed back its report through
  `SubagentHandback` was refused (A4) when it released the lease the child handed up: that report
  arrives as a peer message, which `hooks/lease-correlation.sh` read as part of the brief. A peer
  message from a child the caller launched now counts as a hand-up.
- `odoo-ai-agents` - the continuation nudge, terminal-status telemetry and grounding gate read the
  whole session's transcript, crediting a parent's or sibling's text and OSM calls to whichever
  subagent stopped; they now read the subagent's own.
- `odoo-ai-agents` - the Python fallback table disagreed with the source on several series and had
  no entry for the newest; it is corrected and consulted only when no checkout is readable.
- `odoo-ai-agents` - setup did not recognise the oldest series' checkout (`openerp-server`,
  `__openerp__.py`, `openerp/release.py`); discovery, the prerequisite check and every launcher
  lookup (`_odoo_find_launcher`) now find it.
- `odoo-ai-agents` - prose claimed the newest series dropped `--load-language` (its source still
  declares it), and that `-i` on an installed module is a no-op.

## [7.1.0] - 2026-09-28

### Added

- `odoo-ai-agents` - **agents drive Odoo instances through typed tools instead of reading plugin
  source to learn a CLI.** A new bundled MCP server, `odoo-local` (stdlib-only, stdio), exposes
  `lease_acquire` / `lease_release` / `lease_park` / `lease_adopt` / `lease_list` / `lease_find` /
  `lease_gc`, `db_preflight`, `instance_build` + `job_wait` (long builds run detached and are waited
  on in bounded slices), `instance_serve` (derives the port conf keys from the series),
  `instance_status`, `server_info`, and the catalog, series and project-dir lookups. Every failure
  is a named error code with a remedy, not a traceback. `instance_build` `extra_args` cannot
  retarget the database, ports, addons path or config; `lease_find` / `lease_list` disclose a full
  token only to the run (and session) that owns it; a tool that can block runs on its own thread,
  so it never starves short calls. Protocol: `notifications/cancelled` (and stdin EOF) stops an
  in-flight `job_wait` early and suppresses the reply, while a release or drop still runs to
  completion; a null request id and any `tools/list` cursor are rejected; every tool carries
  `openWorldHint` / `destructiveHint` / `idempotentHint` annotations; on a too-old Python the
  server still negotiates the protocol and answers every call with `PYTHON_TOO_OLD`. It is Claude
  Code only; Codex and Gemini keep the allocator CLI as their fallback. Tool index and error codes:
  `docs/reference/INSTANCE-ALLOCATION-API.md`.
- `odoo-ai-agents` - `hooks/auto-approve-local.sh` auto-approves the `odoo-local` tools, except an
  applying `lease_gc` (`dry_run: false`), which always reaches the human prompt. The browser
  auto-approve hook never treats `odoo-local` as a browser server. The ownership, teardown and
  permission-denied hooks cover the MCP tools as well as the CLI.
- `odoo-ai-agents` - allocator verbs `adopt` (take over a lease of your own run from a new session)
  and `anchor`; `gc --scope all|dead-sessions|anchor` and `gc --dry-run`; `--format json` with named
  error codes on every verb.
- `odoo-ai-agents` - `50-instance-spinup.sh` prints `SERVE_STATE` / `SERVE_HTTP_PORT` /
  `SERVE_URL` / `SERVER_PID` / `SERVE_RESUMED` and `SHARED_LEASE_TOKEN` / `SHARED_LEASE_ERROR`;
  `55-instance-ops.sh` takes `--http-port` / `--gevent-port` / `--gevent-port-key`; the per-series
  port flag and conf key live in one place, `scripts/lib/odoo_port_keys.sh`.
- `odoo-ai-agents` - an eighth era boundary, the Python test install phase (phase decorators vs
  `@tagged`), in `snippets/odoo-era-boundaries.md`; the `odoo-code-review` scoper template carries
  `review_root`, `pr_meta` and `pr_changed_files` for a PR target.

### Changed

- `odoo-ai-agents` - **allocating an instance no longer cleans anything up.** `acquire` used to
  sweep the machine-wide lease registry, so one agent asking for an instance could stop and drop a
  database another agent or session was still using. It now reclaims nothing implicitly. A lease is
  anchored to the Claude Code session that acquired it and stays protected while that session is
  alive - no heartbeat or TTL to keep up. Only when ports run out does `acquire` free capacity, and
  then only the ports of provably dead leases; it never drops a database. Session end reclaims only
  the ending session's running leases (parked ones survive) plus leases whose owner is provably
  dead. The default lease TTL goes from 2h to 24h and the TTL arm never runs automatically - only an
  explicit `gc --scope all`. Release, gc and the capacity path stop and drop OUTSIDE the registry
  lock, so one slow drop no longer stalls every other session. A parked lease resumed from another
  session returns to park when that session ends, instead of being dropped.
- `odoo-ai-agents` - **after updating the plugin, restart every Claude Code session on the
  machine.** Each session keeps the allocator it started with, and an older one still sweeps the
  shared registry. New rows keep the shape an older allocator reads safely; the residual gaps are
  listed in `docs/reference/INSTANCE-ALLOCATION-RECLAIM.md` § 7.4.
- `odoo-ai-agents` - **the teardown and ownership gates judge only what the agent itself
  obtained.** The SubagentStop teardown gate read the whole session transcript and matched the
  shared run id, so a subagent was ordered to release its parent's and siblings' instances. It now
  reads the agent's own transcript and counts only leases it acquired or adopted; serving or
  resuming a handed-over lease is consumption, not ownership. The same correlation now gates
  mutations: a subagent may release, park or adopt only a lease it obtained or one a child handed
  back up to it, and a subagent's applying `gc` (no `--dry-run`) and `park --force` are refused.
- `odoo-ai-agents` - behavior callers must know: `allocator.py acquire` requires `--series` (exit 2
  `SERIES_REQUIRED`; it used to pick the first catalog row); `park` and `adopt` require `--run-id`
  and refuse a lease another run owns, as `release` already did; a `shared` render server is never a
  teardown exit for anyone (`lease_park` refuses it); and `check_orchestration.py` rule 18
  `[version-claim]` now flags every Odoo version range, a whole-span one included.
- `odoo-ai-agents` - agent and skill prose drives instances through the `odoo-local` tools, with the
  allocator CLI as the fallback.

### Fixed

- `odoo-ai-agents` - **instances built or served on the wrong target.** Serving a lease of a
  multi-profile series used the first catalog row's venv instead of the lease's; builds in test mode
  bound the default 8069 port instead of the lease's port; port probing counted TIME_WAIT ports as
  busy and reported a false pool exhaustion; a refused `shared` lease registration in
  `50-instance-spinup.sh` was swallowed, leaving an unleased server nobody could find - it is now
  reported.
- `odoo-ai-agents` - `odoo-forward-port`, `odoo-i18n` and `odoo-modules-upgrade` now release the
  instances they provision; every `run-tests` caller states its `GATE_ROLE`; raw `odoo-bin` test
  runs are routed through `odoo-instance`.

## [7.0.2] - 2026-09-17

### Changed

- `odoo-ai-agents` - **a skill that dispatches a specialist agent no longer teaches that agent its
  own trade.** A caller hands over outcome, scope, resolved inputs and boundaries; the agent owns
  its method. Before this, an agent received two copies of one rule - its own, and the caller's
  already-lossy paraphrase - and had to decide at runtime which governed, while the two drifted
  apart independently. The rule is stated once in `snippets/dispatch-brief.md` (a third rule beside
  the existing two) with a brevity budget, because an over-long brief is acted on before it is
  finished reading and the tail is where the boundaries and the return shape sit. The
  KEEP / MOVE / DELETE procedure and the two exemptions live in
  `docs/authoring-skills-and-agents.md`. Skill-side prose is down ~670 lines; rules a skill held the
  ONLY copy of were moved into the agent rather than deleted, and Odoo facts were re-grounded via
  OSM on the way instead of copied on faith.

### Fixed

- `odoo-ai-agents` - **seven callers delegated to an owner that did not exist.** The worst renamed
  the installable prober's `installable_false` field to `verdict` and inverted its sense, routing
  modules into the lint-only lane backwards - a silently wrong answer, not an error. The same file
  handled a `tentative` verdict the prober states it never returns. Also: `odoo-debug` claimed a
  conditional security-audit hand-off `odoo-backend-debugger` never carried; `odoo-planning` told
  the human the doc plan lands where `odoo-doc-planner` does not write it, and sent a brief with no
  `SHARE_DIR`/`ISOLATE_DIR`/`RUN_ID` for it to resolve one from; `odoo-solution-design` told the
  architect to ground against the frontend-fidelity contract in a file the architect never reads;
  `odoo-translator` self-checked for Doc-writer fields an i18n dispatch never sends; and
  `odoo-modules-upgrade` matched on a bare `DELETE` the comparator only ever returns as
  `DELETE-absorbed`.
- `odoo-ai-agents` - both coder agents cited `docs/reference/odoo-code-quality.md` without the
  plugin-root prefix. Each `cd`s into its node's worktree before writing, so the path never
  resolved there and the mandatory code-quality read was silently skipped.
- `odoo-ai-agents` - `odoo-gap-analysis` restated the effort-tier heuristic its analyzer owns, and
  the copies had drifted: the skill said `config -> S - M` where the agent's locked rule is
  `config -> S`. A caller reading only the skill over-estimated a config item on the exact axis
  that skill exists to protect.

### Added

- `odoo-ai-agents` - `check_orchestration.py` rule 19 `[brief-knowhow]`, the negative counterpart of
  rule 12 `[brief-fields]`, over the same two dispatch tiers (skill -> agent and agent -> agent) and
  over each skill's `references/` templates as well as its `SKILL.md`. Its deterministic half gates:
  a brief field whose value points at a document instead of carrying a resolved value, and a
  know-how heading family. Its prose-duplication half is permanently warn-only, because the same
  wording appears innocently when a contract requires both sides to carry a sentence verbatim -
  stated in the rule rather than hidden, so the gate's colour means what it says.
  `tests/test_brief_knowhow_guard.py` proves the detector goes red before green, and pins the shapes
  that must stay legal.
- `odoo-ai-agents` - every citation of `snippets/dispatch-brief.md` (49 files) now carries
  `§ Universal skeleton`, so a reader loads the section it needs instead of a 21KB contract.

### Fixed (guards that were themselves wrong)

- `odoo-ai-agents` - rule 3 `[design-system]` required every `stack: frontend` skill to cite the
  fidelity contract, which ORDERED the duplication this release removes. It now checks the contract
  is REACHED on the path, accepting an agent-side citation from a skill that only dispatches.
- `tests/test_dispatch_brief.py` pinned the literal heading "Two rules ...", so adding a third rule
  read as a regression. It now locates the section by its stable tail and asserts each rule.

## [7.0.1] - 2026-09-17

### Fixed

- `odoo-ai-agents` - **the `hr` self-access framework class was RENAMED at v19, not removed.** 7.0.0
  recorded it as gone because a grep for the old class name came back empty and the file listing that
  would have contradicted it was truncated - which is what a rename looks like from one angle. An
  agent targeting v19 would have read "removed", dropped the class from `--test-tags`, and silently
  stopped enforcing a convention Odoo's own `hr.employee` docstring still states there. The table now
  carries the per-series name and the fact that it moved.

### Changed

- `odoo-ai-agents` - **stopped naming individual framework-validation classes inside the untagged
  parity gate.** That gate is deliberately untagged, so every installed module's suite already runs -
  the `base` and `hr` framework classes included. Naming them there added no coverage and one name
  per class to re-verify against every series forever; it is the line that rotted twice. The
  convention files that merely cited a class as provenance now point at the rule's own source instead
  of at the test that happens to enforce it.
- `odoo-ai-agents` - the framework-class table states the criteria a class must meet to earn a row:
  a FRAMEWORK class, enforcing a convention this plugin teaches, that a module-scoped run SKIPS.
  Without a written boundary the list grows, and each entry is a new thing to keep true across
  twelve series. Odoo and Viindoo ship hundreds of thousands of tests; this is not a mirror of them.
- `odoo-ai-agents` - the upgrade ledger gains a `flip_gates` key. The phase text said to record the
  installable-flip verdicts in that file, but the schema had nowhere to put them, so they landed in
  free text that neither resume nor the PR gate reads.
- repo - `CLAUDE.md` said the pre-commit hook blocks hardcoded Odoo version ranges. It does not;
  `check_orchestration.py` rules 17 and 18 do. Two different guards were described as one, so a
  contributor could satisfy the hook and still trip CI.

## [7.0.0] - 2026-09-17

### Changed

- `odoo-ai-agents` - **the backend lint gate resolves its module set per series instead of naming
  it.** Viindoo's lint module is `test_pylint` on one side of a series boundary and
  `test_viin_pylint` on the other; tagging the retired name selects nothing, installs nothing, and
  the gate reports a clean pass having checked nothing. Membership now lives in one new snippet
  (`snippets/lint-gate-modules.md`) which also states the rule that makes this safe: a
  `check_module_exists` probe answers from the revision it indexed, so it can still report a
  renamed-away name as present - the SERIES picks the name and the probe only confirms the pinned
  profile carries it. Two names from one distribution in a single build is a defect, and a module
  that was tagged but whose tests never loaded makes the gate `tests-inconclusive`, never a pass.
- `odoo-ai-agents` - **the Viindoo server-wide `--load` set is per-series, and the core default it
  unions into is not monotonic.** The core default loses a module at v11 and gains one at v12 and
  again at v19, and the newest addition is one Odoo does NOT re-add when a `--load` omits it - so a
  set carried forward from another series is silently short by a module, with no error and no log
  line. `agents/odoo-instance-ops.md` now reads the whole resulting value from the pivots row per
  series, probes every member of that series' Viindoo set, and treats the set as atomic: all
  present unions it, none present leaves the series default alone, and a partially-present set is
  `NEEDS_CONTEXT` rather than a partial `--load`.
- `odoo-ai-agents` - **demo data is decided by the build's PURPOSE.** The default flips at v19, so
  an automation-test build there carries no demo and does not accept it, while translation,
  documentation, demo-recording and acceptance builds must ask for it. The upgrade pipeline's P5
  install + test gate and the Runbot-parity Gate 7 had prescribed `demo=on` unconditionally, which
  on v19 puts demo rows inside suites that count records: a correct test goes red and the repair
  that looks obvious is to weaken the test (#251). Both now take their shape from the
  automation-test row, and Gate 7 takes it from Runbot's own config where that is available, since
  deriving a parity gate from our own tables would make it agree with us rather than with CI.
- `odoo-ai-agents` - **the framework-validation classes named in `--test-tags` are now resolved per
  series, and spelled correctly.** They move in OPPOSITE directions - one appears partway through
  the indexed range, the other is removed before the end - so a gate naming the pair unconditionally
  is testing nothing on one side or the other. Worse, the tag grammar had been wrong everywhere:
  the class separator is a COLON, so the `module.Class` form every example used parsed as a METHOD
  name, matched nothing, and exited 0. The plugin's own syntax reference stated the grammar
  correctly while the examples beside it contradicted it; both the reference in the `odoo-instance`
  dispatch table and every example now agree, and the boundary section carries a copyable tag spec
  per class so nobody re-derives it from the dotted name.
- `odoo-ai-agents` - every restatement of the lint rule, and the `to_base` name-drops in the
  instance HARD-RULE lists, were replaced by pointers rather than updated in place. Each copy had
  already gone stale once; a pointer cannot.

### Added

- `odoo-ai-agents` - **Gate 7b, a demo-load check that is its own build** (#251). An
  installable-flip is the first time a module's `demo/` data is ever loaded, so a suite that runs
  demo-less proves nothing about it and broken demo XML would ship unnoticed - while the plugin
  separately requires every user-visible feature to ship demo data. Gate 7b installs with demo and
  runs NO tests; merging it into the suite is what produced the failure mode above.
- `odoo-ai-agents` - a rule that a durable test must build its own records and never reference a
  demo record, including when it is authored against a live demo-carrying instance where that
  record IS present and the test passes in front of the author. The file it leaves behind runs
  demo-less in the gate.

### Fixed

- `odoo-ai-agents` - the Runbot-parity framework-validation command carried `--test-tags` without
  `--test-enable`, so it installed the module and ran zero tests while exiting 0. `--test-tags` only
  FILTERS a run that is already enabled; it never turns one on.
- `odoo-ai-agents` - the upgrade pipeline's per-level test dispatch and the parity gate omitted
  `GATE_ROLE`, which `odoo-instance` refuses rather than defaults - the templates asked for a
  dispatch the contract they call would reject.
- `odoo-ai-agents` - the demo-load gate keyed its verdict on the install completing. A demo failure
  is downgraded to a warning and the install finishes green, so that gate would have passed on the
  breakage it exists to catch; it now reads the runner's failure signal, and checks first that the
  manifest still DECLARES demo, since a deleted `demo` key loads nothing and logs nothing.
- `odoo-ai-agents` - the copy-paste `odoo-bin` template in `agents/odoo-instance-ops.md` spelled
  the demo enable-flag with a value. It takes none, so the form fails at option parsing before the
  database is touched and the run produces no build at all - while the same file stated the correct
  form twice, a few hundred lines above (#252).
- `odoo-ai-agents` - the per-series `--load` defaults the plugin had been carrying were wrong on
  four of twelve series, and the claim that the core lint module is present on every series was
  wrong on two. Both are now read from the indexed checkouts and stamped with the date they were
  read.

### BREAKING

- `odoo-ai-agents` - the `odoo-instance` `demo` field loses its flat `off` default. An omitted
  value is DERIVED from the build's purpose, and REFUSED where the purpose does not resolve and the
  series defaults demo off - because both guesses are silently wrong there: one ships a truncated
  translation or documentation build, the other hands demo to a build that must not have it. Two
  further refusals are new: a partially-present server-wide set, and demo requested on an
  automation-test build.

## [6.0.0] - 2026-09-02

### Removed

- `odoo-ai-agents` - **`odoo-forward-port`'s `--one-shot` cherry-pick mode is gone.** A
  forward-port now has exactly ONE git shape: a no-ff no-commit merge of the range TIP, closed by
  ONE merge commit. `--one-shot` staged a whole-range cherry-pick instead, which mints fresh SHAs -
  so the merge-base never advanced, every future run re-encountered the same commits, and the same
  conflicts had to be re-resolved for as long as both branches lived. The mode's two justifications
  do not survive contact with the merge shape: a FROZEN source merges like any other, and a
  DELIBERATE SUB-RANGE is landed by passing that sub-range's TIP SHA as the source-ref, because a
  merge absorbs that commit and its ancestors and nothing else - the rest of the branch stays out
  while every SHA that does land is preserved and the merge-base advances to exactly that point.
  So nothing was lost, and the removal is a removal rather than a rename.
- `odoo-ai-agents` - with the mode went its whole second code path: the `CHERRY_PICK_HEAD` window
  state, the "in EITHER mode" branches through P5, P8, the Git-topology derivation and the
  crash-resume rule, the `Mode:` line in the plan template, and the `expected_mode` axis in the
  forward-port evals. A single shape with one described path is the point; leaving half of a
  removed mode behind is how a reader concludes it is still reachable.

### Fixed

- `odoo-ai-agents` - **the `--one-shot` NAME was itself a trap, and it is now closed at P0.** In
  ordinary use "one-shot" means "one run, not continuous" - which is what an orchestrator meant
  when it wrote `MODE: one-shot` into a forward-port brief. The skill read the same word as
  "cherry-pick the range, discard SHA", so a caller asking for the normal thing could get the one
  shape Hard rule 2 exists to prevent. P0 now states how those words are read (they name a
  cadence, never a git shape), the skill keeps "one-shot forward-port" as a routing TRIGGER so the
  phrase still reaches the right front door, and an eval pins that a request saying "one-shot"
  still gets the SHA-preserving merge.
- `odoo-ai-agents` - the cherry-pick ban was written as "per commit", which reads as permitting a
  staged whole-range cherry-pick - the exact loophole the removed mode used. It now reads "at ANY
  granularity", in the merge-absorption SSOT and in Hard rule 2.
- `odoo-ai-agents` - the orchestration SSOT still described the i18n step as reusing the P9 verify
  instance, which stopped being true when that step moved to `SELF_PROVISION` (a verify instance
  carries no demo data and cannot gain it after `-i`). Corrected at the SSOT so the generated
  orchestration map carries the current wiring.

## [5.5.1] - 2026-09-02

### Fixed

- `odoo-ai-agents` - **the i18n export instance is built WITH DEMO DATA, and one build serves the
  whole run.** The recipe told the v8-v16 path to install `--without-demo=all`, and the skill never
  passed `demo` to `odoo-instance` at all (whose own default is `off`), so every translation run
  exported from a demo-less database. That is not a smaller-but-valid catalog: Odoo's exporter
  reaches a module's records through `ir_model_data` filtered by MODULE ALONE - no demo predicate,
  no `noupdate` predicate anywhere on the export leg, read in every series from v8 to v19 - so a
  record's terms are in the catalog if and only if the record is in the database, and Odoo's own
  committed `.pot` files carry demo-defined terms in every one of those series. Worse than the
  missing terms: re-exporting a maintained `.po` from a demo-less build DROPS the demo-owned entries
  the committed file already holds, which then arrive at the diff-review as removals whose `msgid`
  is still plainly in source - the bucket most likely to be mis-ruled and "repaired" by deleting
  real human translation. New recipe key-truths KT4 (demo is mandatory, with the mechanism) and KT5
  (the `.pot` and every `.po` of a run come from ONE build, because a reconcile across two builds
  compares two different term inventories), a `BUILD_SHAPE` field on the `odoo-translator` brief
  that the leaf CORROBORATES and BLOCKs on, and Validation gate 6 that checks it before any exported
  file is trusted.
- `odoo-ai-agents` - **`odoo-forward-port` P9.5 no longer hands `odoo-i18n` the P9 verify instance.**
  That instance is built to run tests, not to export a catalog; the reuse read as an obvious economy
  and silently truncated every catalog a batch touched. It now passes `SELF_PROVISION` and refuses
  the reuse by name. `run-harness` and `odoo-modules-upgrade` state the same requirement at their own
  dispatch sites (the latter already built `demo: on` for the framework-validation gate - that
  coincidence is now written down as load-bearing so it is not optimised away).
- `odoo-ai-agents` - **`--without-demo` changed ARITY at v19, and the plugin recorded only one
  shape.** Up to v18 it is an ordinary string option, so a value is REQUIRED (`--without-demo=all`;
  a bare flag is a parse error) and it is only truthiness-tested at the consumption site - which is
  why `--without-demo=False` DISABLES demo, and why the help text's per-module promise does not
  hold. From v19 it is re-declared onto `dest="with_demo"` with an OPTIONAL, bool-typed value, so a
  bare `--without-demo` is the intended spelling and `=all` no longer parses as a module list.
  Recorded in the version-pivots SSOT and corrected in `odoo-instance-ops`.
- `odoo-ai-agents` - **`--load-language` was NOT removed at v19.** `odoo-instance-ops` said it was,
  contradicting the i18n recipe, which says the opposite and is right: the flag is still declared and
  `odoo/modules/loading.py` still splits its csv and loads each code; it is the export/import half
  that moved onto the `i18n` subcommand. A contract that disagrees with its own sibling is how a leaf
  ends up following whichever it read last.
- `odoo-ai-agents` - **`odoo-modules-upgrade` restated the `.po` adjudication as a two-bucket
  CORRECT-or-WRONG rule**, the exact shape the ARTEFACT bucket exists to prevent - it hard-BLOCKs a
  correct run on any module holding a deliberately-unlocalised term. The anti-drift guard could not
  see it because `upg-phase-detail.md` was missing from the consumer list it scans; the file is now
  in that list, and the test fails on the old wording.
- `odoo-ai-agents` - the identity rule's grounding no longer implies a narrow version range: the
  `trad != src` guard was read unchanged in every series this plugin serves, v8 through v19.

### Added

- `odoo-ai-agents` - **`snippets/test-behavior-contract.md` § Never assert TRANSLATED or DISPLAY
  text: a hard ban, with the substitute for every banned shape.** Labels, `string=`/`help=`,
  selection labels, exception WORDING, rendered UI strings, `.po` `msgstr`s, untranslated-entry
  counts and "translation coverage" are improved continuously by people who never see the test suite,
  so a test pinned to them fails on an IMPROVEMENT and its only cheap remedy is editing the
  expectation - which is itself banned. Assert the exception TYPE, the technical value, the
  `res_model`/`xml_id`, or the state instead. Two carve-outs keep the rule from over-correcting: a
  text LOCATOR (clicking by visible label where no stable handle exists) stays allowed, and DELETING
  an existing offending assertion is cleanup rather than loosening - while RELAXING one to keep it
  green stays banned. Carried by `odoo-test-writer`, `odoo-test-writing`, `odoo-code-reviewer` (a
  HIGH finding) and `acceptance-oracle-contract` (an expected result is never display text).
- `odoo-ai-agents` - **`snippets/i18n-mandate-contract.md` § Orchestrator obligations: what a CALLER
  must never instruct.** The orchestrator routes translation work without knowing how translation
  works, and the instructions it actually issues - "skip demo / reuse the test DB", "get the
  untranslated count to zero", "export just the `.pot`", "add a test that the translation is right" -
  each contradict a contract the leaf is bound by, and a leaf told two different things follows the
  brief. Four rows, each pointing at the SSOT that owns the fact rather than restating it, plus
  caller obligation 5 (hand over an export-shaped instance or none at all) and escape E7 for a
  demo-less handover.
- `odoo-ai-agents` - an `[i18n]` hint in the `detect-intent` hook, so the doctrine reaches the main
  agent at prompt time rather than waiting for it to open a snippet it has no reason to open. Fires
  on English and Vietnamese translation intent behind the same Odoo anchor every other Odoo-specific
  hint uses; silent on documentation, coding, and non-Odoo translation prompts.

## [5.5.0] - 2026-09-02

### Added

- `odoo-ai-agents` - `scripts/lib/require_python.sh`: one preflight that proves the interpreter runs
  AND imports what the caller actually needs, so a step reports the missing interpreter rather than a
  downstream symptom. Each caller names its own capability floor - `tomllib` for the catalog readers,
  `json` alone for the settings and gate steps - because refusing a host that a step would have
  served is the same defect inverted. `$ODOO_AI_PYTHON3` lets an operator name an interpreter without
  touching `PATH`.
- `odoo-ai-agents` - `odoo_ai_scratch_dir`: the ONE scratch destination, Tier-1 flat under the state
  root. Every scratch write in the plugin now routes through it; the existing stderr-suppressed call
  sites are deliberately left alone, because once the interpreter and the destination are known good
  their silence means what it always meant - no data, not no interpreter.
- `odoo-ai-agents` - `allocator.py`: `--allow-unowned`, the deliberate opt-out from naming an owner
  (refused from a dispatched agent the way `--force` is, because an agent that reaches for it has no
  run id and the correct move is to report that upward), plus `list --run-id` and `list --older-than`
  so auditing a run's own leases stops being an ad-hoc grep over a shared prefix.
- `test` - a third rule in the no-scratch guard for the shape the first two cannot see: a `mktemp`
  with no destination argument, `tempfile.*`, `--basetemp`, and `TMP=`/`TEMP=`. Its allowlist is
  empty on purpose - every site it found was moved, not excused.

- `odoo-ai-agents` - **`snippets/code-comment-contract.md`: what a comment or docstring in shipped
  source may say, declared once.** Default to no comment; write one only when the WHY is invisible
  in the code, and then state what the code SERVES rather than what it does, since a well-named
  identifier already says that. Bans outright the categories that address a reviewer instead of the
  next reader - attribution and self-defense ("this bug pre-existed", "not introduced by this
  change", "as requested in review"), process narration, provenance (ticket, date, author, "used by
  X"), before/after wording, commented-out code, and banner blocks - and sets a volume ceiling of
  one short line, never a multi-paragraph docstring. Docstrings survive only where they carry the
  contract a signature cannot: a `_compute_*` or `@api.constrains` method needs one only when the
  rule it enforces is not derivable from the code, and an override states WHY it exists, not that
  it is an override.
- `odoo-ai-agents` - **A comment may not point at anything the shipping repo does not contain.**
  A coder's brief hands it `DESIGN_DOC`, `SURVEY`, `RED_TEST_PATH`, `WORKLOG`, the run's state dirs
  and `WORKTREE_PATH` as authoritative inputs, so pointing a comment at one reads as helpful
  traceability - and every one of them is gitignored working state that will not exist for whoever
  opens the file next. Nothing caught it: the repo's own confidentiality hook scans THIS repo's
  commits, while a coder writes into the customer's. The contract now bans the whole class -
  a design doc, survey, worklog, review, QA oracle, plan or evidence file under the state dir, an
  absolute or worktree path, a run id, slug or instance handle - in any comment, docstring or
  `TODO`; state the reason itself, never where you read it. Graded MED in review, with the concrete
  strings to grep an added-comment diff for. Both debuggers now say their own report path is
  unshippable too, and `odoo-coding` warns that the paths it hands down are inputs, not citations.
- `odoo-ai-agents` - **The contract reaches the agents that write code.** It is wired into
  `odoo-backend-coder`, `odoo-frontend-coder` and `odoo-test-writer` (inline, not by path alone,
  plus a self-check item), into the `odoo-coding` per-node dispatch brief, into both debuggers'
  hand-off instructions so a proven root cause does not become a narrating comment in the fix, and
  into the `coding_guidelines` snippets catalog plus every per-version "By task" table - the
  read-before-write mandate forbids reading a file that table does not map, so absence there meant
  unreachable.

### Fixed

- `odoo-ai-agents` - **The two PreToolUse hard denies stopped reading text as execution.** Both
  split a command on `|| && ; | &` without first joining backslash-continued lines, so ONE command
  written across two physical lines became two segments - and that broke both directions at once. A
  lease release whose `--run-id` sat on the continuation line was refused from its rightful owner:
  in one real run that leaked an ephemeral database, and in another the agent rejoined the line and
  the guard's own remediation text became a working bypass. In the other direction a `--force` or
  `reap-orphans --yes` on the continuation line landed in a segment carrying no allocator token, so
  the override arm never looked at it. The same split silently disarmed the coordinator
  source-write detectors, whose end-anchored and verb-adjacent patterns cannot span a physical
  line: a two-line `cp`, `>` or `tee` into module source matched nothing at all. Segmentation now
  lives in one shared SSOT, joins continuations before splitting, is quote-aware, drops a data
  heredoc's body while keeping an interpreter's, and uses POSIX `awk` rather than GNU-only `sed`
  (on BSD/macOS the old splitter emitted a literal `n` and silently degraded both gates to
  whole-command matching). (#243, #244)
- `odoo-ai-agents` - **A bare `>` made every `2>&1` look like a file write.** The coordinator gate's
  interpreter detector accepted a redirect character as a write token, and its three tests are
  independent - so any command naming a `.py` path and carrying `2>&1` or `2>/dev/null` was refused,
  including `allocator.py --help` and a plain `pytest` run. That is the whole of the reported
  "non-determinism": the same command passed or died depending only on whether the caller had
  appended a redirect. Shell redirection is the redirect detector's job, and it alone carries the
  stream-redirect guard that tells `> file.py` from `2>&1`. (#244)
- `odoo-ai-agents` - **A quoted `;` let a real write walk through the source-write gate.**
  `python3 -c "import pathlib; pathlib.Path('<module>/models/sale.py').write_text('x')"` passed,
  because the separator inside the quoted argument split the command and the half carrying
  `write_text` no longer carried an interpreter token. The residual list had recorded quoted
  separators as a false-DENY nuisance; they are also a false-PASS bypass, and that is the half that
  mattered.
- `odoo-ai-agents` - **A gate that refuses reads defeats the split it protects.** An `open()` for
  READING counted as a write, so a coordinator could not verify what its workers produced and was
  left accepting their self-reports as evidence - the opposite of why the coordinator/worker split
  exists. A write token is now `.write(`, `write_text`, `writeFileSync`, `writeFile`, or an `open()`
  carrying an explicit write MODE.
- `odoo-ai-agents` - **The coordinator's batch barrier had no release.** It held until every worker
  returned one of four terminal statuses, and a worker whose final message asks a human to relay
  carries none - so it was neither terminal nor running, and the hold never cleared. Observed five
  times across two runs, each costing a manual relay. The STALL clause and the dead-dispatch clause
  both already existed, one level up each, and neither was restated where the barrier is defined.
  A relayed or pasted summary is now explicitly not a substitute for a return: if a worker could not
  deliver, the WORK is what needs re-dispatching. (#244)
- `odoo-ai-agents` - **A leaf was handed the rule without its reason.** The orchestration linter
  forbids a `role: leaf` body from citing the spawner contract, so all 24 leaves saw only the short
  form and never the passage that names, one by one, the three things a worker tries when a send
  fails - the inbound `from`, a directory lookup, and `main`. Every one was tried in the real runs,
  and `main` is the dangerous one because it does NOT fail: from a nested position it delivers to
  the root conversation, which is not waiting. The reason now sits where the leaf reads it. (#244)
- `odoo-ai-agents` - **A test run binds an HTTP port on every series from v8 to v19.**
  `--test-enable` forces `http_spawn()` regardless of `--no-http`/`--no-xmlrpc` AND of
  `--stop-after-init` - read from `odoo/service/server.py` (`openerp/` on v8-v9) in all twelve
  checkouts, three code shapes, one behaviour. The plugin advised `--ports 0` for test runs on the
  opposite premise, costing a full build and its lease whenever the default port was already taken,
  which on a plugin that deliberately runs concurrent ephemeral instances is normal operation. The
  discriminator is now named as `--test-enable`, not `--stop-after-init`, and the leased port is
  forwarded with the era-correct flag (`--xmlrpc-port` v8-v10, `--http-port` v11+, legacy aliases
  removed at v19). Genuine non-test `--stop-after-init` paths keep `--ports 0`. (#244)
- `odoo-ai-agents` - **The index and the tree under review can disagree, and nothing said so.** OSM
  indexes a repository at a BRANCH and reports no revision, so its copy cannot contain an unpushed
  commit, an uncommitted edit, or the change being reviewed - and an agent cannot ask which revision
  answered. The contract covered absence and deprecation and was silent on this third axis. In one
  review a method body differed between index and worktree and would have been raised as a false
  CRITICAL; a coverage audit returned a field name the diff had already renamed. When the target
  names a worktree, branch or diff, that tree is authoritative for a file's CONTENT; OSM's resolved
  structure stays PRIMARY. (#244)
- `odoo-ai-agents` - **An ownerless lease is invisible to everything that could reclaim it.**
  `run_id` is the ownership identity - what a release is authorised against, what the teardown gate
  correlates to, what a leak audit matches on - and the chain carrying it down had no link at the
  bottom: the dispatch skeleton had no `RUN_ID` field, the value rode inside a conditional
  `INSTANCE_HANDLE`, and the carve-out permitting a leaf to self-provision fires precisely when no
  handle was forwarded. A grandchild in that position minted its own id, and the run's audit caught
  it only because the invented string happened to share a prefix with the real one. `acquire` now
  refuses unless the caller declares an ownerless lease; the one production caller that legitimately
  takes one (a shared lease outliving its acquirer) declares it instead of inheriting it by
  omission. (#245)
- `odoo-ai-agents` - **The child-worktree prescription was unreachable, not unexplained.** Its
  rationale sat four hops away while the only concurrency question the plan agreement asked was
  file-scope disjointness - so an orchestrator whose nodes touched entirely disjoint FILES
  reasonably concluded the worktrees were ceremony and put two nodes in one tree. Files are not what
  a shared tree shares: one staging area and one HEAD are. An observed near-miss had a sibling stage
  five paths into the shared index during another node's commit, surviving only because the
  committing delegate scoped its commit to a pathspec. A sixth plan-agreement check now refuses two
  co-dispatched nodes in one `WORKTREE_PATH`. (#244)
- `odoo-ai-agents` - **A host without a usable `python3` was told the wrong thing.** Ten setup steps
  read the instance catalog or a settings file through `python3`, six of them with stderr
  suppressed, and nothing anywhere checked that the interpreter existed - so a broken one was
  indistinguishable from an empty result. Measured: with `python3` unresolvable, the local-auth step
  enumerated zero instances from a catalog declaring one and reported "nothing was proven", naming a
  cluster that was never consulted. The hosts this hits are ordinary - a version manager whose shim
  resolves to nothing, a container-only host with no system python, a python older than `tomllib`.
  Every step now preflights the interpreter it needs, and `describe` still runs on a host with none.
- `odoo-ai-agents` - **Seven scratch writes reached the ambient temp directory without naming it.**
  A bare `mktemp` spells neither the path nor the environment variable, so neither existing rule
  could see it - the guard said so itself, and its numbers had gone stale (it claimed four sites in
  two files, all cleaning up after themselves; there were seven across five, and two had no trap and
  a removal conditional on the preceding `cat`). One ran `npm install --prefix` into that directory,
  materialising a whole browser-MCP dependency tree; another was a SessionStart hook, so once per
  session. Where that directory is memory-backed and quota-limited, the combination exhausted it and
  every agent session on the host began failing on a two-byte write.
- `odoo-ai-agents` - **`worktree_root` said only where NOT to go.** Four copies described it as
  "outside the repo tree" and named no destination - the last place an agent could freely pick the
  ambient temp directory, where a checkout costs RAM and vanishes on reboot while its
  `.git/worktrees/<name>` registration survives, leaving a registered worktree with no tree.
- `test` - **The suite stopped asking the developer's machine whether Odoo is up.** The spin-up
  fixture stubbed docker and the interpreter but not `curl`, so the step probed the real
  `localhost:8069` and short-circuited with "already up" whenever anything answered - turning two
  cases red with a message about a cluster that was never consulted.
- `test` - **The suite now reaps the background server the spin-up tests start.** Two unreaped stubs
  were found alive 48 minutes after their run, each holding a 2.5 GB DELETED log file: once their
  temp tree was removed the PATH farm went with it, `sleep` stopped resolving, and
  `while : ; do sleep 1; done` became a hot loop writing an error line per iteration. On a
  memory-backed temp filesystem that was enough to take down every agent session on the host.
- `test` - **The harness stopped mistaking a version-manager shim for the interpreter.** A PATH farm
  built from the ambient PATH re-exposes the shim, which resolves nothing once that PATH is
  replaced; 57 tests failed this way on every local run while CI stayed green, and two of them hung
  in an exec loop until their subprocess timeout fired.

- `odoo-ai-agents` - **"Hand off to `odoo-coding`" told a hard leaf to use a primitive that does
  not exist.** `odoo-coding` is a SKILL, and no agent can hand work sideways to anything: the
  runtime gives a subagent exactly one outbound channel - the report it returns - and the caller
  relays it. Spawning is depth-filtered, so an agent may not even hold the launch tool; and an
  agent name is a blueprint, not an address (each launch is a distinct instance, and the only
  address that exists is the id a launch returned to its CALLER, pointing downward). Both debuggers
  and the reviewer now say what is actually possible: name the fix location, emit
  `next: odoo-coding` in the Continuation Contract, and let whichever caller launched this instance
  route it - with the coder's marching orders carried INSIDE the report so that caller can forward
  them. A plugin-wide sweep found the same class in the two coders, which told a leaf to return
  "to the `odoo-coder`" - a named blueprint on an unaddressed return path, and wrong outright for
  any agent more than one orchestrator dispatches. `tests/test_leaf_never_hands_off.py` guards both
  halves, data-driven over every agent declared `role: leaf`, with self-checks proving each
  detector can go red.
- `odoo-ai-agents` - **The only comment guidance in the plugin pushed one way: write more.** The
  reviewer graded "non-obvious logic without a docstring" as a maintainability defect with no
  counterweight anywhere for surplus, and the verbatim upstream guideline line "document your code
  (docstring on methods, simple comments for tricky parts of code)" read as a quota. The reviewer
  dimension now grades BOTH directions - MED for an attribution, narration, provenance or
  before/after comment and for a genuinely invisible load-bearing constraint, LOW for a comment
  that restates what the code already says - and explicitly does not raise a finding merely because
  a method lacks a docstring. The upstream extraction is untouched; the contract declares
  precedence over it as a permission, never a quota.
- `odoo-ai-agents` - **`snippets/artifact-voice.md` claimed code and docstrings but reached no
  agent that writes them.** It listed "code, docstrings" among the artifacts it governed while a
  single consumer, the intake router, referenced it - so no coder ever loaded it. It now owns prose
  artifacts only and hands source to the code-comment contract, leaving one owner per fact.

### Not changed - filed, and refuted against source

- **#244 item 5 (profile naming) is not a defect.** The instance catalog already declares
  series-suffixed profiles and the index registers only suffixed names, so passing the resolved
  value verbatim - which the instruction already mandates - is correct as written. Adding the
  proposed `<profile>_<major>` derivation would produce a doubled suffix.
- **#244 item 2 was diagnosed as an allocator block; the hook contains no allocator logic at all.**
  The trigger was the bare `>` above, which is also why the refusal appeared non-deterministic
  between two nodes.
- **#244 item 4's proposed rationale contradicts its own SSOT**, which forbids justifying the child
  worktree as a concurrency race. The real defect was reachability, plus a plan check that asked
  only about files.
- **#244 item 1 is refuted**: nothing in the plugin ever told a leaf to message its launcher, and the
  runtime makes upward addressing impossible. The defects were the barrier with no release and the
  reason withheld from the leaf.

## [5.4.1] - 2026-08-24

### Fixed

- `odoo-ai-agents` - **A translation equal to its source is stored EMPTY - the i18n reconcile now
  knows that, and stops fighting it.** Odoo's PO writer refuses to emit a translation identical to
  its source string: in `odoo/tools/translate.py`, `PoFileWriter.write_rows` takes the value only
  when `trad != src` and writes `''` for everything left unassigned - identical in v15, v16, v17,
  v18 and v19. It is the EXPORT leg that drops the entry, so no care taken in the `.po` file and no
  import-side fix preserves it. Every deliberately-unlocalised term (`ID`, `URL`, `AI`,
  `Access Token`, a protocol or vendor name) therefore returns from EVERY re-export as
  `msgstr ""`. The reconcile contract did not know this, and it broke in both directions. Its
  adjudication had exactly two buckets - CORRECT (`msgid` gone from source, accept) and WRONG
  (`msgid` still there but the translation vanished, **BLOCK**) - and a blanked identity entry
  satisfies WRONG on its face, so a correct run hard-BLOCKED on every module holding one. Past
  that, the blank looked exactly like a new term, so the translate phase picked it up as residual
  and overwrote a reviewed do-not-localise decision with an invented word. One measured module
  (Odoo 17) came back with 31 such blanks, all 31 identity, none a real loss.
- `odoo-ai-agents` - **A third adjudication bucket, ruled BEFORE WRONG.** `ARTEFACT` - the `msgid`
  still exists AND the committed `msgstr` equals it - restores the committed entry silently and is
  neither a block nor residual. The ordering is load-bearing and is stated as such: a third bucket
  checked last still blocks the run it exists to unblock. The `translation-report-<lang>.json`
  adjudication log and the translator's self-review checklist both carry the new bucket, so a run
  that re-translated an artefact is now visible rather than a private fact.

### Added

- `odoo-ai-agents` - **`snippets/po-entry-semantics.md`: what a `.po` entry MEANS, declared once.**
  The identity rule with its source grounding, the TWO origins of an empty `msgstr` (NEW vs
  ARTEFACT) and the test that separates them, the three adjudication buckets, the residual rule,
  `fuzzy`, placeholders, and `.pot`-is-a-template.
- `odoo-ai-agents` - **`snippets/translation-term-policy.md`: how a translator CHOOSES the wording,
  declared once.** The three glossary layers and their precedence, the `entity_lookup` call for a
  field's canonical label, the independent-regime guard, and the point that keeping the source
  wording IS a decision worth recording in the glossary.

### Changed

- `odoo-ai-agents` - **The translation conventions were being restated, not referenced.** The
  two-bucket adjudication rule stood in FIVE places (`i18n-recipe.md` twice, `odoo-translator.md`
  twice, `odoo-i18n/SKILL.md`), the glossary layers plus regime guard in three, placeholder
  integrity in four, `fuzzy` in two. Adding one convention to that shape means editing nine
  paragraphs and drifting them apart on the next edit. Each is now declared in exactly one of the
  two new SSOTs and cited everywhere else, along a boundary a reader can decide from: **the
  semantics file says what an entry MEANS, the policy file says which WORDS to use, and
  `i18n-recipe.md` keeps what you DO and in what ORDER.** `i18n-recipe.md` got smaller
  (20025 -> 19159 B) while gaining the new rules.
- `odoo-ai-agents` - **Both new snippets are held under the 4096 B `[card-budget]` default cap.**
  `po-entry-semantics.md` is cited by three consumer bodies (`odoo-i18n`, `odoo-modules-upgrade`,
  `odoo-translator`), so rule 13's >= 3-citer threshold is LIVE on it and the cap is enforced today;
  `translation-term-policy.md` has two and is held under the same cap so that a third citer inherits
  a green gate rather than a red one. `test_odoo_i18n.py` asserts both sizes directly, which is what
  caught this: an edit that grew the first file to 4156 B turned the gate red, and the count of
  citers had moved under it without anyone re-checking.

## [5.4.0] - 2026-08-24

### Changed

- `odoo-ai-agents` - **`odoo-solution-architect` is `role: spawner`: a designer may now source the
  grounding it was not handed.** Designing regularly needs a fact nobody supplied - an uncosted
  requirement list with no gap matrix on disk, what a module about to be extended already ships, an
  external question the index cannot answer. The agent was a declared HARD LEAF, so all three were
  closed to it: its body forbade launching any sub-agent and admitted the Skill tool only for
  "genuine leaf skills that spawn nothing" (which excludes `odoo-gap-analysis`, a spawner), the
  `odoo-solution-design` dispatch template ended with the literal line `Do NOT spawn subagents or
  invoke skills`, and `agents.<name>.role: leaf` in the registry armed `hooks/remind-delegate.sh` to
  warn the agent off at the call. All four are gone. The agent's new `§ Delegating for grounding`
  replaces them with ONE decidable test - **does it GROUND the design, or does it EXECUTE it?** -
  plus a lookup table from missing fact to the front door that supplies it
  (`odoo-gap-analysis`, `odoo-feature-check`, `odoo-override-finding`, `odoo-version-diff`,
  `odoo-deprecation-audit`, `odoo-frontend-design`, `odoo-doc-feature-map`,
  `odoo-customization-inventory`, and `WebSearch`/`WebFetch` for a bounded external question). That
  a front door fans out below the architect is now stated to be a sanctioned shape rather than a
  violation. Executors (`odoo-coding`, `odoo-code-review`, `odoo-acceptance`, `odoo-instance`,
  `run-harness`) stay out of bounds, and the two guarantees that mattered are unchanged and now
  machine-enforced: the TDD is never delegated, and `hooks/block-coordinator-code-write.sh` - which
  keys on exactly this role - refuses a production-source write from the agent's context rather than
  merely discouraging it. Round 1 gains the matching branch: with no `GAP_MATRIX`, look on disk
  first, then measure the scope, then record which of the three paths produced the matrix.
- `odoo-ai-agents` - **Three contradictions the promotion exposed, fixed at their source.** The
  agent body carried two overlapping Skill-tool paragraphs with different scopes (one "leaf skills
  only", one "use it for what the design task needs") - merged into one. `snippets/worker-brief.md`
  exempted the spawner tier by naming `odoo-coder` alone; it now reads the registry `role` instead,
  so a future promotion is covered by the same sentence. `snippets/dispatch-brief.md`'s
  `SPAWNER variant (odoo-coder only)` now says which spawner each self-check variant is for.

### Fixed

- `odoo-ai-agents` - **A rotten claim in `skills/odoo-solution-design/SKILL.md`.** It told readers
  the architect "runs its rounds using its restricted read-only tool allowlist". The agent carries
  no `tools:` allowlist and `tests/test_execute_agent_hardening.py` requires it to omit one, so the
  sentence had been false for as long as that test has passed. Replaced with the true statement.
- `odoo-ai-agents` - **A test that would fail on a correct tree.**
  `test_exactly_odoo_coder_cites_spawner_completion_contract` asserted the literal
  `citers == ["odoo-coder"]`, which held only while one spawner existed and said nothing about the
  invariant it guarded. It now asserts SET EQUALITY against the registry's
  `role: spawner|coordinator` set in both directions: no leaf carries a contract that cannot bind
  it, and no spawner is missing the one that does.

## [5.3.0] - 2026-08-23

### Added

- `odoo-ai-agents` - **`snippets/red-evidence-contract.md`: a RED is MEASURED or CONSTRUCTED, never
  asserted.** New SSOT declaring `RED_MODE` (`constructed` | `measured` | `toggle` | `exempt`) and
  the evidence each mode owes. It separates what red-before-green actually buys - INDEPENDENCE (the
  test author has not read the implementation, which the topology already delivers for free) and
  SENSITIVITY (the test can fail when the behavior is absent) - from the ritual that stood in for
  the second one. It names the failures that are NOT a red but a BROKEN MEASUREMENT (`KeyError` on
  a model, `Invalid field`, a missing external id, an `ImportError` or a file absent from
  `tests/__init__.py`, a ParseError or failed install/upgrade, a fixture error, **0 tests
  selected**, and on the JS side an unregistered component, an asset-bundle error or a tour
  selector that never appears), and it bans manufacturing one by naming a symbol known to be
  absent. It leads with the FREE proof - absence of a behavior can only produce the declared
  default, the unchanged input, or no exception, so an assertion outside that set is provably
  sensitive with no run at all - and bounds the rest: never provision an instance to colour a RED;
  with none held, `measured` degrades to `constructed` and `toggle` rides the integrated run that
  already happens. A per-change-type table says which RED each kind of work owes, including the
  three a new-behavior recipe gets wrong: a refactor has NO new red (the proof is the existing
  suite green before and after), a bug-fix test must reproduce the REPORTED symptom rather than
  the intended fix, and a behavior removal inverts the red.

### Changed

- `odoo-ai-agents` - **`RED_MODE` is now a produced, carried, verified and gated field, not prose.**
  `odoo-test-writer` declares it per authored file with its evidence and returns it;
  `snippets/dispatch-brief.md` documents it beside `RED_TEST_PATH`; `generator/skill_tool_deps.json`
  declares it REQUIRED inbound for both coder families, so the orchestration lint proves every
  dispatch fence emits it; `agents/odoo-coder.md` carries it in its coder fence, refuses an absent
  or evidence-free value exactly as it refuses an unresolved test path, and OWNS the runs - it is
  the only actor in the loop holding an instance, so a `measured` RED is one narrow
  `--test-tags /<module>:<Class>.<method>` run before the coder launches and a `toggle` RED runs
  after the integrated test goes green.
- `odoo-ai-agents` - both coders and `odoo-code-reviewer` now flag an INSENSITIVE assertion, the
  decidable form of the change-detector rule they already carried: an assertion the ABSENCE of the
  behavior would already satisfy (`assertFalse` on a field the change introduces, the field's own
  default, "no exception raised", an arch-string match, an empty DOM) cannot fail when the rule is
  wrong. For the reviewer it is a HIGH finding; for a coder it is flagged back, never "fixed".
- `odoo-ai-agents` - forward-port/rebase adapt mode is mapped onto the same modes: a RED-on-target
  that is a `KeyError`/`AttributeError`/`Invalid field` means the TRANSLATION is incomplete, not
  that the target lacks the behavior, so it is fixed and re-measured instead of being recorded -
  letting it stand misclassified the 4-outcome intent classification. The isolation branch is
  `constructed` and must name the value the raw target cannot produce.
- `odoo-ai-agents` - the acceptance oracle and the three standalone IDE instruction snippets
  (Cursor, GPT, Gemini) carry the same discrimination in one clause each: a scenario or test that
  fails because the screen, record or symbol it names does not exist yet never ran at all.

### Fixed

- `odoo-ai-agents` - **red-before-green was asserted and never measured, so the gate could not
  fire.** Three prescriptions, each defensible alone, composed into a ceremony: `odoo-coder`
  launches `odoo-test-writer` FIRST - before any model, field or external id the test will name
  exists on the tree; the writer is told not to run the suite inline (correct for context and
  instance economy, but it means the author never observes the failure it reports); and the RED
  confirmation was a fixed sentence to emit, `"RED - production code not yet written"`, with the
  authoring skill saying to *"state it's RED"* and to *"confirm by reasoning"* in coverage mode. The
  coordinator's only check on the returned test was that the FILE EXISTS. The visible symptom - a
  test authored against a model or field that does not exist, failing with `KeyError`, reported as
  a confirmed RED, costing a loop and tokens for no signal - was the contract executing exactly as
  written. `snippets/test-first-contract.md` also accepted *"the absent behavior"* as RED evidence,
  which is the loophole in one phrase; that clause is gone and every asserted-RED template is
  removed from the agent-facing corpus, with a test that fails if one returns.

## [5.2.0] - 2026-08-23

### Added

- `odoo-ai-agents` - **ETHOS principle 12: "Descriptions are Claims, Source is Truth".** Every agent
  is now bound to conclude nothing about behavior from text that DESCRIBES it - a docstring, an
  inline comment, a `# TODO`, a README, a manifest `summary`, a commit message, a PR body, a ticket,
  a prior report, a CRM note - until it is confirmed against the thing itself. The stance already
  existed, but ONLY inside `snippets/zero-trust-code-survey.md`, scoped to `odoo-deep-survey` and
  carrying an explicit *"Do NOT promote to ... any other skill"* header. So every other agent -
  reviewers, coders, debuggers, planners - had no rule against quoting a stale docstring as
  evidence. The principle states the mechanism (descriptive prose rots because NOTHING enforces it:
  no test fails and no build breaks when a sentence goes false), and ranks the three rot classes a
  measured single-module sweep actually found - a moved pointer, a CORRECT pointer attached to a
  false sentence, and a block asserting a live pass/fail status. The middle one is called out as
  WORSE than a broken pointer, because it resolves cleanly and therefore reads as freshly verified;
  that is why the rule is "confirm against source", not "check the reference resolves". It carries
  the WRITE side too - update or delete the describing prose in the SAME change that alters the
  behavior, since the drift exists precisely because someone did not - and it explicitly does NOT
  invert OSM-first: OSM's structural calls stay PRIMARY, only DESCRIPTIVE text (including OSM's own
  prose fields) is demoted to a claim.

### Changed

- `odoo-ai-agents` - **`snippets/zero-trust-code-survey.md` now defers to ETHOS instead of
  forbidding reuse.** Its header banned promoting the stance beyond `odoo-deep-survey`, which
  contradicts the new universal principle. It is now described as the SURVEY-SPECIFIC elaboration:
  ETHOS 12 owns the universal rule and the reasons prose rots; the snippet keeps only what a survey
  needs - the OSM claim-vs-structure split and the RESOLVED/UNRESOLVED finding verdict - and other
  skills cite ETHOS rather than copying that machinery. The existing scope gate
  (`test_zero_trust_scope_is_deep_survey_only`) is deliberately left ENFORCED and untouched: ETHOS
  is loaded into every session in every project, so it must not point at an Odoo-survey-specific
  snippet.

### Fixed

- `odoo-ai-agents` - **three stale principle citations in the ETHOS one-line summary.** It cited
  `(#8)` for "right audience" (that is principle 7; 8 is Test the Behavior), `(#10)` for
  "behavior-protecting tests" (that is 8; 10 is Completion Status), `(#7)` for "finish with
  evidence" (that is 10), and `(#9)` for "data-driven + SSOT + portable" (that is 11; 9 is How They
  Work Together). Each resolved to a real heading while naming the wrong principle - the
  resolving-but-false class principle 12 now warns about, found in the file that teaches it. The
  header count and both README mentions moved 11 -> 12, and
  `tests/test_ethos_source_over_description.py` now DERIVES the count from the headings and checks
  every `(#n)` in the summary against the real heading titles, so this class of drift cannot
  silently return.

## [5.1.8] - 2026-08-23

### Fixed

- `odoo-ai-agents` - **a `--test-enable` run is now scoped on BOTH sides, so `-i sale` stops testing
  the installed world.** Agents wrote `-i sale --test-enable` where `-i sale --test-enable
  --test-tags /sale` was meant, and `-u sale,account --test-enable` where `--test-tags
  /sale,/account` was meant. `-i`/`-u` names modules but does not bound the run: Odoo installs the
  whole dependency closure plus every `auto_install` match, and `--test-enable` runs the suite of
  everything the registry loaded - so a "one module" verification tested down to `base`, spending a
  runtime set by the closure rather than by the change, and deciding its verdict on suites the
  change never touched. The instructions caused it: `odoo-instance-ops` § Scope transparency said
  *"never auto-add `--test-tags` ... the caller did not ask for"*, its `run-tests` operation said
  *"Pass `--test-tags` only when test tags are provided"*, and `odoo-instance`'s `test_tags` field
  was documented as an optional method-level selector - so with no tags in the brief, every dispatch
  went out untagged BY CONTRACT. `ODOO-TESTING.md` then told the reader to *"let the suite run the
  full `post_install` set (do not narrow the tag to the cluster)"*, and `odoo-test-writing` told it
  to reach for `--skip-auto-install` instead - a flag that changes what is INSTALLED and can hide a
  real integration break. New SSOT `snippets/test-scope-contract.md` states the two-sided rule (the
  `-i`/`-u` list and the `--test-tags` selection are derived from ONE module set and must agree),
  the derivation default (no tags in the brief -> derive `/<m>` per module, never run untagged), the
  four cases where an untagged run IS correct, and the SCOPING-vs-SUPPRESSION test. `TEST_TAGS:
  full` is now the explicit way to ask for an untagged run, so a deliberate full sweep is
  distinguishable from a forgotten filter; `none`/omitted means NOT SUPPLIED and derives.
  `55-instance-ops.sh` emits `TEST_TAGS_USED=<tags|(untagged)>` beside the existing scope figures,
  and the agent reports `test_tags_used` + `test_tags_source` in its output block, so a forgotten
  filter is visible in the summary rather than silent. The blast-radius algorithm
  (`skills/_shared/regression-scope.md`) is unchanged and now states that its run-set feeds both
  sides. Untagged examples corrected across `INSTANCE-ALLOCATION-MODES.md`, `INSTANCE-LIFECYCLE.md`,
  `rb-phase-detail.md`, `upg-phase-detail.md` (which said `test_tags: (none - run all module tests
  for this level)`) and `fp-phase-detail.md` (which defaulted to *"no narrowing (run the full
  closure)"*); the Runbot Gate-7 parity run stays untagged and now says so as a named exemption.

### Changed

- `odoo-ai-agents` - **the suppression guard is preserved, not reverted.** The earlier fix for a
  per-module verdict decided by 63 auto-installed modules banned the executor from adding tags at
  all, which is what produced the untagged-by-default defect. The ban is now stated as the narrower
  rule it always meant: tags may never cover FEWER modules than `--modules` declared, and an
  unrequested `skip-auto-install` is still forbidden, because suppressing a module the caller DID
  declare manufactures a false green. Deriving tags that cover exactly the declared set is not
  suppression - the fan-out outside it was never in scope. `tests/test_instance_ops_hardening.py`
  now holds both ends, and `tests/test_test_scope_contract.py` adds a corpus guard that fails on any
  agent-facing `odoo-bin ... --test-enable` example that runs untagged with no stated exemption.
  Deliberate card-budget bumps: `snippets/test-scope-contract.md` (new hot contract) and
  `skills/_shared/regression-scope.md` (already over the default cap; crossed the 3-citer threshold
  through the new cross-references).

## [5.1.7] - 2026-08-22

## [5.1.6] - 2026-08-22

### Fixed

- `odoo-ai-agents` - **a forward-port run now lands ONE merge commit, not one per source commit.**
  `odoo-forward-port` P10 closed with *"More commits/batches remain -> LOOP to P5: each subsequent
  commit re-runs the full per-commit cycle"*, so a run over N source commits minted N merge commits
  and re-resolved every shared hunk once per commit instead of once per run. Hard rule 2 banned
  squash and cherry-pick but never banned the per-commit merge itself, and § P8's R2b paragraph
  asserted the wrong contract outright (*"produces N separate target merge commits, one per source
  SHA"*). The cherry-pick habit had its own source: `odoo-intake`'s collision-zones reference
  described the skill as a *"single-commit cherry-pick + adapt"*, which mints a fresh SHA, leaves
  the merge-base behind, and forces re-resolving the same conflict on every future run - the exact
  defect the merge contract exists to prevent. Replaced with an ABSORB-ALL contract: the RANGE is
  the git unit, never the commit. P5 opens ONE `--no-ff --no-commit` merge of the range TIP (every
  commit in the range enters the DAG as an ancestor, so every SHA is preserved and the merge-base
  advances in one step), P6-P9 work inside that one open window, and P10 closes it with ONE commit.
  Batches remain a human VERIFY/GATE choice taken at the P4 plan gate and now bound the
  merge-commit count - the commit count never does; the default single batch produces exactly one
  merge commit. `--one-shot` is likewise ONE staged whole-range `cherry-pick -n <first>^..<tip>`
  closed by one commit, and now states that it does not preserve SHA and is not repeatable. The
  per-commit SEMANTIC pipeline (P1 intent, P2 bucket, per-commit ADAPT tier, `merge-log.md` rows)
  is unchanged and is now explicitly separated from git topology, so per-commit reasoning can no
  longer be mistaken for a per-commit git operation.

### Changed

- `odoo-ai-agents` - **ambiguous and contradictory forward-port prose removed.** `absorb-all` was
  used six times and pointed at a `Two modes` section that never defined it; it is now the named
  contract with its own section, and is the ONE git shape both modes use. `odoo-intake` told the
  router in three places that forward-port is *"ONE commit same major"* while the row above it
  correctly said CROSS-major; all three now describe porting commits (one, or a whole range) up a
  major, absorbed by one merge. `workflow-harness.md` claimed forward-port gates at P0 with a
  per-commit `plan.md` - the gate is Plan Mode at P4 and the plan is module-first. P0 now records
  the range endpoints (`<src-first-SHA>` / `<src-tip-SHA>`) the single merge needs, an empty
  filtered range reports `DONE` instead of opening a merge window on nothing, and the
  checkpoint/resume section gained the open-window case: a crash during P6-P9 leaves `MERGE_HEAD`
  live and is resumed in place, never restarted commit-by-commit. `cherry-pick range` was corrected
  to `forwarded commit range` in `odoo-installable-prober` and the classify phase, and the stale
  "child worktrees left dangling by a crash" line was dropped (P8 has not created one since 5.0).

## [5.1.5] - 2026-08-22

### Changed

- `odoo-ai-agents` - **instance lease budgets doubled.** `DEFAULT_TTL_S` 3600 -> 7200, and
  `DEFAULT_REAP_MIN_AGE_S` / `DEFAULT_PARK_TTL_S` re-expressed as `24 * DEFAULT_TTL_S` so they
  track the TTL instead of restating an hour count (both therefore move 24h -> 48h). The TTL is
  the residual backstop for the case where liveness cannot be verified AT ALL - a different host,
  or no pid ever recorded - so a longer budget only delays reclaiming a lease nothing can prove
  dead; a same-host owner whose pid is verified alive is still never TTL-reaped, and a dead pid is
  still condemned immediately. Docs, the `SubagentStop` teardown hook and `odoo-instance` were
  swept to match. KNOWN RESIDUAL, not fixed here: the same sweep also rewrote the seconds-to-hours
  divisor in `reap-orphans`' candidate line (`age_h = age_s / 7200`), so that ONE printed figure
  now reports half the real age. It is display-only - `_reap_candidates` decides on `age_s` and is
  unaffected - but a human reading `age_h=` at the confirm step is reading half.

### Fixed

- `odoo-ai-agents` - **a teardown the harness refuses no longer leaks the lease.** A dispatched
  agent could ACQUIRE an instance but not give it back: the auto-mode classifier refused
  `allocator.py park` and `allocator.py release` before they ran. The agent did everything right
  from there - no retry, no reword, refusal quoted verbatim - and ended on a bare `BLOCKED`, which
  the `SubagentStop` teardown gate passed unconditionally, so a live ephemeral database and its
  lease outlived the run and were reclaimed by hand. Reported from two independent forward-port
  runs. The old pass-set conflated being unable to RELEASE with being unable to NAME A CATCHER;
  only the first can be taken away, and the second is text in the dispatch's own continuation
  fence - no tool, no permission, no live process - so requiring it traps nobody. The gate is now
  STATUS-BLIND: it reads the allocator ledger and the forwarded handle, never the status word, so
  `DONE`, `NEEDS_NEXT`, `BLOCKED`, `NEEDS_CONTEXT`, an out-of-enum value and a turn with no status
  are gated alike; when teardown is what failed the catcher is the dispatching caller, and the
  block message says so. A new `PermissionDenied` hook (`permission-denied-teardown.sh`,
  matcher-scoped to Bash) states those steps at the moment a give-back verb is refused; it grants
  no permission and never sets `retry`, because re-issuing a refused destructive call under a new
  spelling is itself a blocked action. `resource-teardown-contract.md` T0/T4, `odoo-instance-ops`,
  and one stale checklist line that still called `BLOCKED` an exemption were swept to match. The
  contract file sat exactly at its card budget, so its grandfather entry moves 12809 -> 13472 as a
  deliberate, visible bump. NOT fixable here: the standing remedy for the refusal itself is an
  `autoMode.environment` entry describing the allocator's ephemeral databases, and the classifier
  deliberately does not read a project's `.claude/settings.json` - only user or managed settings.
- `odoo-ai-agents` - **the eslint gate now lints with the pinned toolchain instead of whatever the
  OS ships.** `test_eslint` resolves its binary with a bare PATH lookup, so on a stock Debian box
  it got eslint 6.4.0 from 2019, which cannot parse a modern `web/tooling/_eslintrc.json`: it exits
  2 with `Environment key "es2022" is unknown` BEFORE reading a single JS file. Because the test is
  `@skipIf(eslint is None)`, a present-but-ancient binary does not skip - it FAILS, rendering the
  parse error as though it were a lint finding about the code. A repo could pin a correct eslint
  and still be linted by the 2019 one, since nothing put its `node_modules/.bin` ahead of
  `/usr/bin`. New `scripts/lib/lint_toolchain.sh` resolves the toolchain and is applied inside each
  odoo-bin launch subshell in `55-instance-ops.sh`, scoped to one invocation exactly like
  `PGPASSWORD`: it prepends the venv bin plus every repo-local `node_modules/.bin`, exports
  `REPO_TO_CHECK_QUALITY` when exactly one addons repo owns the modules under test, and logs what
  it resolved. A repo-local `node_modules` is accepted only at a GIT ROOT: the obvious
  entry-then-parent search (correct for `odoo-bin`, which does sit beside the addons dir) matched a
  stray install in the SHARED PARENT of every checkout on a real machine and would have put one
  unrelated eslint ahead of PATH for all of them - `.git` is the discriminator, not `package.json`.
  `50-instance-spinup.sh` is deliberately NOT wired: it passes no `--test-enable`, so no lint test
  runs on its path. The log states what was EXPORTED, never that the gate is configured, because
  some lint variants read only their config file and have no environment branch; the remedy it
  names is the instance's OWN generated `odoo.conf`, never the shared default, which would leak one
  run's lint target into every instance on the host. `odoo-code-quality.md` now records that
  `ODOO_SERIES` is REQUIRED on a run-integration branch, the one class where every detection step
  is designed to miss - three inference rescues were measured and all fail, with ancestry matching
  SIX wrong series at once on a forward-merged repo, and a guard keeps that negative result from
  being quietly undone.

## [5.1.4] - 2026-08-21

### Fixed

- `odoo-ai-agents` - **`allocator.py release` no longer treats an absent `--run-id` as ownership.**
  A dispatched agent given a purely documentary brief - no instance, no token, no execution asked
  for - ended its turn by releasing a live acceptance lease it had never acquired: it reasoned the
  lease looked orphaned (no `owner.pid`, no `parked_at`, "from an earlier phase of the same run")
  and cited the teardown contract's "finished with -> release", but never asked the one question
  that mattered - did I acquire this. `cmd_release`'s guard read
  `if owner_run and caller_run and owner_run != caller_run:`; the caller's empty `--run-id` made
  `caller_run` empty, the comparison short-circuited, and the release proceeded -
  `drop_on_release: true` then dropped the database: 113 modules plus demo data, full rebuild.
  `cmd_release` now matches the shape its sibling `cmd_assert_droppable` already used: whenever a
  lease records an `owner.run_id`, an empty caller run is refused ALONGSIDE every mismatched one,
  never exempted from them, and the refusal names the remedy - thread the `--run-id` your own
  `acquire` echoed as `ALLOC_RUN_ID` - and states plainly that holding the token is not ownership.
  `--force` still overrides, loudly. An UNOWNED lease (no `run_id` ever recorded) still releases on
  token possession alone; that is a deliberate non-import of the sibling's bare-name-drop arm, not
  a residual gap - `release` already requires the token, and refusing every pre-`run_id` lease here
  would leave it with no exit but `--force`. Four call sites (`agents/odoo-instance-ops.md`,
  `agents/odoo-qa-planner.md`, `scripts/setup-steps/55-instance-ops.sh`,
  `snippets/instance-resolution.md`) were swept to show `--run-id` as required BEFORE the guard
  tightened, so no rightful owner is stranded, and `snippets/resource-teardown-contract.md` T1 now
  opens with "did YOU acquire this lease? If not, NONE of the three exits is yours to run" -
  replacing the sentence the incident actually cited ("finished with -> release"). Two existing
  tests that had asserted the lenient behaviour as a requirement were rewritten to assert the
  opposite, with the superseded rule recorded in their docstrings so it is never silently
  reinstated. `allocator.py park` is deliberately UNCHANGED: it is one of the three exits the
  `SubagentStop` teardown gate accepts, so making it refusable too could deadlock a subagent whose
  stop is blocked while both of its exits refuse.

### Added

- `odoo-ai-agents` - **A new `PreToolUse` gate, `hooks/block-unowned-lease-mutation.sh`, denies a
  dispatched agent's own attempt to repeat the incident above before the allocator is ever called.**
  It refuses a SUBAGENT's `allocator.py release` that names no `--run-id` (nor its `--session`
  alias), and refuses `--force` / `--force-forget` on `release` or `--yes` on `reap-orphans` from a
  subagent - those overrides are a human's call, never a dispatch's way past a refusal. It is
  identity-free by design rather than a per-agent allow-list: the agent-role SSOT carries only
  `leaf` / `coordinator`, and the agents that legitimately drive the allocator sit on both sides of
  that line, so no role-keyed table could separate "may mutate a lease" from "may not" - this gate
  instead asserts the one property every legitimate caller can satisfy (name the owner), which also
  covers agents that do not exist yet. The incident itself now ships as a permanent regression test:
  pre-fix it exits 0 with the database recorded as dropped, post-fix it exits 1 with the lease kept.
  Residual gaps are stated, not papered over: the gate does not reach `park`, `resume`, `heartbeat`
  or `bind` on a lease the caller does not own (those verbs take no `--run-id` to check, and `park`
  in particular must stay reachable so a stop already refused a release still has an exit); a verb
  assembled inside a script the command only invokes, or computed at runtime, is invisible to it;
  and an invocation whose interpreter is not spelled literally (`"$PY" .../allocator.py release`)
  reads as unclassifiable and passes. The allocator's own refusal above is the layer that still
  holds if this one is ever bypassed.

### Known issues

- `odoo-ai-agents` - `tests/test_db_auth_preflight.py` probes a live PostgreSQL cluster and flakes
  depending on what is actually reachable on the host running the suite. Surfaced while verifying
  this branch, not introduced by it, and left unfixed here.
- `odoo-ai-agents` - `tests/test_ethos_content.py::test_no_banned_unicode_dashes` **fails on
  `master`**: its whole-tree scan walks `.claude/worktrees/*`, and a nested worktree's own copy of
  this same guard - which necessarily spells the four banned dash glyphs as its detection pattern
  and its RED-proof sample - is not covered by the allowlist entry, which is keyed on the un-nested
  path, so the detector flags its own literals. Surfaced while verifying this branch, not
  introduced by it, and left unfixed here.

## [5.1.3] - 2026-08-20

### Fixed

- `odoo-ai-agents` - **An isolated listening instance is now contracted as the TWO-LEG
  build-then-listen sequence it actually is.** No mechanism installs modules AND leaves the server
  listening: `55-instance-ops.sh init` always runs `--stop-after-init` (it builds the database and
  exits) and `50-instance-spinup.sh apply` carries no `-i`/`-u` (it listens and installs nothing).
  Nothing said so, so a caller that ran only the listening leg got a server on a database Odoo
  created EMPTY on the spot - the port answered HTTP 200 and every later test, QA and visual pass
  reported green against code nobody installed. `agents/odoo-instance-ops.md` operation 1 now owns
  both legs and the three invariants that must hold across the handoff (which allocator mode the
  acquire requests, that both legs name the SAME database, and that the lease survives between
  them), each of which fails while the readiness poll still passes - so a green probe proves none of
  them. `skills/odoo-acceptance` asks for that state in ONE dispatch instead of decomposing it, and
  the reference docs point at the owner rather than restating the commands.
- `odoo-ai-agents` - **`persist: exclusive-running` no longer reads as a promise of durability.**
  The skill-level name suggested a lasting instance while the allocator mode it maps onto
  (`ephemeral`) carries `drop_on_release: true`, so `release` - and `gc` - DROP that database by
  contract rather than by accident. `--mode exclusive-running` is not an allocator mode at all and
  exits 2 writing no lease, and `--exclusive` is a spin-up flag naming which instance to launch that
  never changes the lease. The mode the acquire must request, the release-time fate it carries, and
  the fact that no later command converts a throwaway into a durable database are now stated where a
  caller chooses the value, not discoverable only from the allocator source.
- `odoo-ai-agents` - **`allocator.py park` now REPORTS the release-time drop it deliberately does
  not change.** Park keeps the database, filestore and ports but leaves `drop_on_release` untouched,
  so a caller that parked in order to SAVE a database it had spent minutes building got exactly what
  it asked for now and lost it at the final release, with no signal in between. Park emits
  `ALLOC_DROP_ON_RELEASE` and, when it is true, says on stderr that `release` will still drop that
  database and that only the ACQUIRE decides the fate. Park's behaviour is unchanged by design:
  `drop_on_release` is written once, by `acquire`, and nothing mutates it afterwards, so naming the
  surviving value is the whole remedy. The teardown gate's park guidance now says the same thing.
- `odoo-ai-agents` - **`50-instance-spinup.sh` refuses a `--db-name` that disagrees with the
  database its own lease reserved, before anything is launched.** The script installs nothing, so
  launching a name the build leg never built makes Odoo create that database empty on the spot while
  the port still answers HTTP 200 - the false-green shape of the two-leg handoff. The lease named by
  `--alloc-token` records which database was reserved, so the disagreement is decidable there; only
  a POSITIVE read acts, leaving an unreadable lease to the single refusal it already had. The script
  also refuses `--run-id` on every path instead of accepting-and-ignoring it, with a message naming
  where ownership is actually recorded (`allocator.py acquire --run-id`, or `INST_RUN_ID` on the
  shared/declared path).
- `odoo-ai-agents` - **A dispatched agent can no longer end its turn on a background command whose
  result it never observed.** A dispatched agent is never woken for a background shell command, so
  an agent that backgrounded a long build and then stopped reported an outcome it had not seen:
  measured with the child's report reaching the root roughly 14 seconds BEFORE the backgrounded
  command completed, carrying only the line it had printed before stopping. The generic "you will be
  notified, do not poll" guidance never held for a dispatched agent, yet the runtime contracts
  overrode it for a single call and left every other background launch on the discarding path. A
  background result is now scoped to the turn that started it, and a `SubagentStop` gate refuses a
  background launch that no same-turn wait accompanies, so ending a turn on unobserved work is
  unreachable rather than discouraged. Agent children are deliberately untouched - they DO wake
  their launcher.
- `odoo-ai-agents` - **The diff-scoped lint no longer reports prose the change never touched.**
  `_added_lines_since` unioned two diffs in DIFFERENT coordinate systems - `base...HEAD`, whose line
  numbers are HEAD-relative, with `HEAD`, whose numbers are working-tree-relative - and the two
  agree only while the tree is clean. Once an uncommitted edit shifted a file, every HEAD-relative
  number kept pointing at its old position, which now held whatever content had moved down into it,
  and `[version-claim]` reported that content as newly added: measured as two STRICT findings
  against untouched, boundary-pointing prose on a branch whose pending edits were elsewhere in the
  same file. A single `git diff <base>` already spans both the committed branch work and the
  uncommitted edits, so nothing needs unioning; the committed range remains the fallback for an
  unreachable base.
- `odoo-ai-agents` - Two reference docs no longer carry a version fact they do not source, which let
  a reader act on a stale copy while the owning file said otherwise. `INSTANCE-ALLOCATION-MODES.md`
  illustrated the bootstrap-race `db_name` collision with one concrete series although the collision
  holds on every series, and now shows the `odoo_<series>` derivation the same section already uses.
  `INSTANCE-LIFECYCLE-BUILD-CONTRACT.md` restated which checkout layouts let a bare `import odoo`
  misreport a healthy venv, and now points at `commands/odoo-setup.md`, which owns that set, keeping
  only the requirement that the probe runs Odoo.

### Changed

- `odoo-ai-agents` - **`INSTANCE-ALLOCATION.md` and `INSTANCE-LIFECYCLE.md` are split into
  subject-owning parts, so a citer loads only the fact it needs.** Both sat over the `[ref-scope]`
  20480-byte threshold, so a citer that needed one fact paid to pull the whole file into context.
  Allocation is now REGISTRY, MODES, API, GUARDS and RECLAIM; lifecycle is BUILD-CONTRACT and
  TEARDOWN; each original stays behind as a short index over its parts, and every citer points at
  the part that owns the fact it needs. Content is preserved: section numbers and heading text are
  byte-identical to the originals and all 83 anchors resolve. Measured against this release's base:
  `[ref-scope]` findings 86 -> 76 in total, and 10 -> 0 naming either monolith.

## [5.1.2] - 2026-08-20

### Fixed

- `odoo-ai-agents` - **`scripts/verify-frontend.sh` no longer derives the target Odoo series from an
  addon's `__manifest__.py` `version`, which made the JS lint gate skip itself in silence.** The old
  resolver took the first two dotted components of any three-part manifest version, so a module
  declaring the short form `0.3.1` - the shape a large share of addons ship - produced the series
  `0.3`. No checkout can declare that series, so no `_eslintrc.json` resolved and the eslint oracle
  never executed. The run was neither a pass nor a fail: it printed `CANNOT-VERIFY`, blamed a
  toolchain that was installed and fine, and printed `Tier 2 static scan: no issues` directly
  underneath - a gate that had skipped itself while reading as clean. Series resolution now
  delegates to `scripts/lib/odoo_series.py`, the repo's series-derivation SSOT, which resolves only
  from evidence that IS the series (the core's own `release.py`, a series-named branch) and treats a
  manifest version as an unconfirmed hint; the gate quotes that hint in its refusal and names
  `ODOO_SERIES=<series>` as the remedy instead of linting against it.
- `odoo-ai-agents` - `verify-frontend.sh` reported its series provenance as `(from )` on every run.
  `TARGET_SERIES="$(_resolve_target_series)"` ran the resolver in a subshell, so every global it set
  - the provenance and the weak-evidence note - died unread with that subshell. The resolver now
  returns a status and assigns globals.
- `odoo-ai-agents` - `verify-frontend.sh` Tier 2 claimed a clean scan over an empty file set. The
  scan list was spliced as `("${OWL_FILES[@]:-}" "${SCSS_FILES[@]:-}")`, which contributes one empty
  string per empty source array, so the list was never length 0 and a Python-only change took the
  scan branch, scanned nothing, and reported itself clean. Its clean line was also gated on the
  GLOBAL counters, so a Tier-1 warning silenced it; it is now scoped to Tier 2's own delta and says
  so in its wording.

### Changed

- `odoo-ai-agents` - **`verify-frontend.sh` prints a per-tier gate ledger in every Summary**, PASS
  included: one row per tier reading `RAN` / `DID NOT RUN` / `n/a` / `not configured`. A tier that
  skips itself prints nothing while its siblings print their clean lines, so a skipped run reads as
  a clean one; the ledger makes non-participation legible instead of something a reader has to infer
  from silence. The `CANNOT-VERIFY` verdict now NAMES the gates that did not run
  (`RESULT: CANNOT-VERIFY (did NOT run: Tier 1 JS eslint oracle - DO NOT treat as pass)`) rather
  than asserting one fixed cause that is often not the real one, and a PASS that hides an unrun gate
  says so above the RESULT line. Consumer prose (`docs/reference/odoo-code-quality.md`,
  `skills/_shared/coding_guidelines/INDEX.md`, `snippets/read-before-write-contract.md`) updated in
  lockstep: exit 2 means "eslint did not run", not "the toolchain is missing", and the remedies
  differ.

## [5.1.1] - 2026-08-20

### Added

- `odoo-ai-agents` - **`run-harness` derives a co-dispatch batch instead of always dispatching one
  node per iteration.** The loop gained `admit_batch`, whose whole rule lives in
  `references/run-integration.md` § Batch admission (the SKILL.md pointer names it at the one place
  it is needed, so the re-entered runtime contract does not carry it on every node dispatch): the batch DEFAULTS to `[node]`, a batch of one is always correct, and a second member
  joins only when it is READY in its own right (admission never crosses a `depends_on` edge), is a
  SOURCE-writing `skill` node, has file scopes pairwise disjoint from every other member and its own
  worktree, auto-passes its gate tier, and fits both bounds. Nothing authors a batch: the plan schema
  carries no field that groups nodes, so this is a driver mechanism that leaves no trace in
  `run-<id>.json` beyond each member's own `status`. The binding bound is normally MEASURED machine
  headroom, not agent weight - a coding node self-provisions an ephemeral Odoo instance, so headroom
  is a CORRECTNESS bound: under memory pressure a watchdog fires, the reload loses its environment
  and the lease reaper drops a database out from under a suite that is still running, and the loss
  lands on a sibling rather than on the over-eager batch. Per-run isolated leases partition names and
  ports; they are not a memory allowance.

### Changed

- `odoo-ai-agents` - `run-harness` hard rule 2 now says what its `(a)-(d)` list governs. Those four
  conditions enumerate the reasons to end a turn AWAITING A HUMAN; they never governed ending a turn
  to RECEIVE a dispatched agent's report. That stop is not a pause and needs no human: every agent
  launch is asynchronous, so stopping is the only point at which a result can reach the driver, and
  the run resumes on the child's own completion.
- `odoo-ai-agents` - concurrency now ENDS at dispatch, and the loop says so where it matters. The
  admitted members launch in ONE message and the turn ends; the R1 barrier clears only when every
  member is terminal; and everything after that - reading each contract, cherry-picking a returned
  SHA onto the repo's `run-integration`, verify and checkpoint - walks the members STRICTLY one at a
  time, because two picks onto one branch race. The `integrate` land tail, every L1/L2 human gate,
  the terminal stages (which carry no `files-in-scope` precisely because they run over the aggregate
  diff) and `approach: odoo-instance` verification all stay one at a time, each for its own stated
  reason.
- `odoo-ai-agents` - the co-dispatch rule ships in the reference, not in the runtime contract, and
  `skills/run-harness/SKILL.md` was compacted (35,374B -> 30,467B) before its `[card-budget]` entry
  moved 28,851 -> 30,467. The file sat 32B under its cap, so the new rule could not be absorbed by
  prose alone; the rationale that could move (the admission clauses, the two bounds, the
  one-at-a-time list) moved, everything a test pins to the runtime contract stayed, and the recorded
  budget is the post-trim actual size the fixture's own convention requires.
- `odoo-ai-agents` - the dispatch guard in `tests/test_run_harness_hardrules.py` now protects the
  contract that is in force. It asserted "ONE node per iteration, never two dispatches in flight,
  nothing batches or groups nodes"; that is exactly what this release changes, so the guard was
  rewritten around what makes a batch of more than one SAFE - the default of `[node]`, admission
  never crossing a `depends_on` edge, pairwise-disjoint scopes each in their own worktree, an
  auto-passing tier, MEASURED machine headroom as a correctness bound - plus the serial tail
  (cherry-pick, verify, checkpoint) that concurrency must never reach. The "all parallel /
  maximum parallelism" misclaim sweep over every plugin file is unchanged.
- `odoo-ai-agents` - the child worktree in `references/run-integration.md` is justified by
  poison-containment INDEPENDENTLY of how units are dispatched, so it is never dropped because a
  step happens to dispatch serially; where units ARE dispatched together, one-tree-per-unit is a
  SECOND reason to keep it, never a replacement for the first. The 3-coding-node worked example is
  updated accordingly: the three are batch-admissible, sized to measured headroom, while the
  cherry-picks back onto `run-integration` stay strictly serial.

## [5.1.0] - 2026-08-19

4.25.2 banned a coordinator from launching a worker and ending its turn to wait for it, on the
reasoning that only the root conversation is ever resumed. That reasoning was never measured. It
has been now, and it is wrong: nested dispatch works at every depth. The ban is lifted, the
topology it flattened is restored, and a hook refusing what that ban was actually aimed at - a
coordinator authoring the source it should have routed - takes its place. The same correction runs
through the rest of the release: seven Odoo technical claims taken from memory instead of from the
index, a browser suite whose failures no counter had ever counted, and a just-built database
destroyed at every teardown because the exit that preserves one had not been built.

### Added

- `odoo-ai-agents` - **an instance can be PARKED and resumed instead of rebuilt.** An agent finished
  with a server but not with the DATABASE it had just spent minutes building had two exits and both
  destroyed work: `release` stops the server AND drops the database, while holding the lease leaks
  RAM and is hard-blocked by the teardown gate, so every dispatch rebuilt what the previous one had
  already built. `allocator.py park <token>` is the third exit - it stops the owner's process group
  through the same ownership gate `release` and `gc` use and only then clears the pid, so the memory
  is freed without ever stranding an unreclaimable server, while the database, filestore and port
  reservation are kept under a disk-scoped budget (`park_ttl_s`, default 24h) instead of the
  RAM-scoped lease TTL. `allocator.py resume <token> --pid <pid>` is the atomic compare-and-set back
  and refuses a lease that is not parked, so two agents racing to resume one instance cannot both
  win; `query --state parked` is how a returning agent finds what an earlier run suspended. The park
  stamp records the boot id, so a budget that merely elapsed while the host was off does not count as
  consumed - nobody resumes across a reboot, and a resumable database must survive one.
- `odoo-ai-agents` - `park-instance` and `resume-instance`: `odoo-instance` and `odoo-instance-ops`
  go from seven operations to nine, and a resume-before-you-build probe now runs FIRST for every
  listening `persist:` value, so a dispatch inherits the instance an earlier one suspended instead of
  building a second copy of it.
- `odoo-ai-agents` - `persist: exclusive-parked`, a fourth value in the `persist:` enum
  (`docs/reference/INSTANCE-ALLOCATION.md`), naming the same lease as `exclusive-running` after a
  park. A lease now has THREE teardown-satisfying exits - release, park, or a forwarded handle -
  and the teardown gate names all three, so an agent is no longer told that preserving a just-built
  database is impossible. The gate and the SessionEnd reaper both skip a lease carrying `parked_at`:
  its server is already stopped, so parking clears the gate exactly as releasing does.
- `odoo-ai-agents` - `hooks/block-coordinator-code-write.sh`. It denies a production-source write by
  an agent whose role in the agent-role SSOT is coordinator or spawner, reading the role from that
  data so a newly declared coordinator is covered with no edit to the hook, and it covers
  Bash-mediated writes - redirects, `tee`, `sed -i`, `git apply`, interpreter one-liners - because a
  gate that skipped Bash would look enforcing while the breach walked past it. A leaf writer is never
  touched, and a non-source artifact - worklog, findings, plan, design doc - passes for every role.
- `odoo-ai-agents` - `evals/frontdoor-boundary/`: a CI-exercised transcript grader that fails the
  build when an orchestrating context performs specialist work in its own turn. It is the detective
  half of a pair. The source-write deny above is preventive but resolves a role from a populated
  agent type, so it can only act on a dispatched agent; the grader covers what that hook structurally
  cannot reach - a front-door skill running in the MAIN context, where there is no agent type to key
  on at all, plus a dispatched coordinator's own inline breach. The graders are deterministic and run
  against hand-authored transcripts with no live model; each case is a RED/GREEN pair by construction,
  and the forbidden tool classes are read from each eval definition's own SSOT rather than restated in
  the test, so a definition and its guard cannot drift apart.
- `odoo-ai-agents` - `generator/skill_tool_deps.json` gained an `mcp_tool_callers` axis, and
  `gen_surface.py` renders it as a **Caller:** clause on the tool's bullet in the generated
  `## MCP tools` block. Without it that block - the section an agent re-reads mid-run to recall what
  it may call - licenses exactly the inline call a phase forbids. Naming a tool absent from
  `mcp_tools` is a hard generator error.
- `odoo-ai-agents` - `MODE: reconcile` on `odoo-solution-architect`: in master-child design, a
  contested symbol is now settled by a mandatory architect call that picks the winner, instead of by
  the orchestrating front door.
- **`snippets/odoo-era-boundaries.md` row 7 - core stylesheet language.** The axis no SSOT owned,
  which is why eleven files each invented a window and all eleven were wrong.
- **Two lints in `check_orchestration.py`.** `[gen-prose]` runs the version trigger over the
  generator's RENDERED output rather than its Python source (proven red on the real defect before
  the delete that clears it). `[version-claim]` is diff-scoped: tree-wide the same trigger leaves
  855 residual hits across 158 files, so it gates only the lines a change adds, and degrades to
  advisory when no merge base resolves. `orchestration-check` CI now checks out with
  `fetch-depth: 0` so that diff is computable.

### Changed

- `odoo-ai-agents`, `git-toolkit` - **nested agent dispatch is restored, and this entry SUPERSEDES
  three statements in [4.25.2] below.** That release stated (a) that a coordinator may no longer
  launch a worker and end its turn to wait for it, (b) that only the root conversation is ever
  resumed, and (c) that a PreToolUse hook now denies the spawn tool outright when the caller is
  itself a subagent. All three are withdrawn. What is true instead: a dispatched agent MAY launch its
  own children at any depth within the cap, the launcher IS woken with each child's result once it
  ends its turn, and parking to wait is correct at ANY depth - not only in the root conversation -
  provided the launcher really does stop and emits nothing after the send. Measured over an
  instrumented corpus of real runs: 295 nested launches, 211 resumed with the child's result, 0
  orphans. The ban rested on an inference nobody had measured; the deny hook that enforced it is
  deleted, `block-coordinator-code-write.sh` refuses the real risk instead, and the flattened
  topology - `odoo-coding` to `odoo-coder` to its teammates - is restored. The [4.25.2] section
  below is left exactly as written: it is a truthful record of what shipped, not of what is now
  correct. (`git-toolkit` 0.6.4 -> 0.6.5.)
- `odoo-ai-agents` - **eight front doors now dispatch the specialist decision instead of making it.**
  `odoo-forward-port` ran a conflict scan, raw OSM grounding and a pytest collection gate inline;
  `odoo-solution-design` settled contested symbols itself rather than dispatching the reconcile pass;
  `odoo-debug` screened an AccessError for leak or privilege escalation before deciding where it
  went. Each spent the orchestrator's context on work it does not own and returned a judgement from
  the context least equipped to make it. Every one of those steps now dispatches the agent that owns
  the verdict, and the front door keeps only what a router is for: scoping the request, choosing the
  leg, and recording what came back. Where the routing turns on a fact the report does not state, the
  skill asks the reporter rather than inferring it from a traceback.
- `odoo-ai-agents` - the spawner batch barrier states what it gates. It gates every step that
  CONSUMES THE BATCH AS A WHOLE - composing or returning a result, an integrated test, a commit, any
  synthesis over the batch. It does NOT gate reading each arrival to mark it terminal, and it does
  NOT gate launching a further child whose OWN prerequisites have already returned: holding a ready
  dependent launch back until an unrelated sibling finishes serializes work the barrier never asked
  to be serialized.

### Fixed

- `odoo-ai-agents` - **the JS lint gate stopped grading 17.0 sources against a 15.0 oracle.**
  `scripts/verify-frontend.sh` resolved `addons/web/tooling/_eslintrc.json` by scanning
  `$ODOO_GIT_BASE` for `odoo-bin` and taking whichever checkout `find` returned first, capped at
  five. That config is SERIES-SPECIFIC - 15.0 pins an es2019 parser and its own rule set - so on
  any machine holding more than one checkout (that is, every developer machine) a 17.0/18/19 run
  was linted by whatever series happened to sort first and reported blocking errors the real
  Runbot gate never raises. The resolver now derives the TARGET series first - `ODOO_SERIES`, the
  repo's own `odoo/release.py`, the nearest `__manifest__.py` version prefix, or a series-named
  branch - and selects the checkout that DECLARES that series in its own `odoo/release.py`, never
  by directory name (`odoo_17.0`, `odoo-17`, `17.0-wt` and a bare `odoo` all name the same thing).
  No checkout for the target series is CANNOT-VERIFY with the series it needed and the ones it
  found, never a borrowed config: an unrun gate is recoverable, a verdict from the wrong oracle
  sends someone to fix code that was correct. The `head -5` cap is gone (it could hide the only
  matching checkout) and the scan is sorted, so the choice no longer depends on directory order.

- **Seven wrong Odoo facts, each re-verified against the Odoo Semantic index before the
  replacement was written.** `--load-language` is `Status: stable` on every indexed series, so the
  "server-flag form is GONE at v19" split is deleted from the `odoo-i18n` recipe, skill and
  translator agent (only `--i18n-export` moved onto the `odoo-bin i18n` subcommand). Core `web`
  ships zero `.less` files at 8.0 and zero at 12.0, so all eleven committed LESS/SCSS era windows
  are deleted along with the CHANGELOG parenthetical that restated one. `web` carries 16 OWL
  components at 14.0 and none at 13.0, so the generator's "Odoo v14 is the grey zone (pre-OWL)"
  claim is deleted. `.svg` is in the accepted module-icon extension set well before 19.0, so
  `odoo-icon-design`'s v19 gate on `icon.svg` is deleted. The server registers
  `standard_viindoo_8` through `standard_viindoo_19`, so `odoo-brl`'s "17/18" parenthetical is
  deleted. Neither `odoo-forward-port` nor `odoo-solution-design` defines any file-count or
  module-count threshold, so `odoo-git-rebase`'s invented "> 3 files OR >= 2 modules" rule and its
  false attribution are deleted at all four sites.
- **`snippets/odoo-era-boundaries.md` row 2 rewritten before it was guarded.** Hoot becomes the
  DOMINANT JS test framework at 18.0; it does not replace QUnit, which keeps shipping (16 files at
  18.0, 4 at 19.0) and can still fail. Never series-gate a JS reader to one framework.
- **Row 1's argue-with-the-index narrative deleted.** A boundary row's evidence column cites calls
  and results; it does not litigate a wording bug in the server repo, narrate a re-grounding
  session, or quote verbatim the wrong claim it exists to correct - a quoted wrong claim is one the
  next reader can lift back out of context.
- `odoo-ai-agents` - **a build's browser-test failures are counted.** A `--test-enable` build runs a
  Python suite AND one or more browser suites, but the run verdict only ever counted the Python one,
  so a build that failed hundreds of Hoot or QUnit tests reported `failed: 1` behind a single Python
  wrapper failure - and the fix loop, reading that, sent the backend worker after a frontend defect.
  Counting is per LOGGER SCOPE rather than per file, because one build routinely drives several
  browser suites (desktop, mobile, any module shipping its own) and each publishes its own verdict.
  The figures stay in four separate fields - `JS_RUNS`, `JS_SCOPE`, `JS_FAILED_REPORTED`,
  `JS_FAILED_TESTS` - rather than folded into the Python counters, because the units genuinely
  differ: QUnit publishes failed ASSERTIONS while Hoot publishes failed TESTS, so a sum would be a
  number that means nothing. `JS_FAILED_REPORTED` keeps each run's own published figure and
  `JS_FAILED_TESTS` counts distinct failing test NAMES; neither derives from the other, so both are
  reported. Two traps are handled in the script rather than left to a reader's grep: Odoo prints the
  failing `browser_js(...)` source line inside its own traceback, so a run that FAILED contains the
  success string verbatim, and even a correctly prefixed success marker speaks only for its OWN
  scope. Absence stays distinct from zero throughout - a log with no scope line is `unscoped` with
  per-test names declared unavailable, and all four fields arrive EMPTY together when the log holds
  no JS marker, forwarded as null and never as 0.
- `odoo-ai-agents` - the module-icon manifest instruction no longer tells agents to refuse a key the
  server honours. It ordered them to decline the manifest `icon` key outside v19 on the grounds that
  icon lookup is PNG-hardcoded; Odoo in fact reads a module's own `icon` value first and
  auto-discovers the conventional PNG only when that value is empty. Both assets are now always
  emitted, the key is set only when the brief or a non-conventional asset path calls for it, and the
  series boundary is resolved from the indexed source at the single row that owns it instead of being
  restated as a version gate.
- `odoo-ai-agents` - **a resume race can no longer strand a server, and a discovery probe no longer
  offers a database that is gone.** `resume` returned one exit code for two opposite remedies: a
  lease that is not parked because it was never parked is the ordinary first launch (fall back to
  `bind`), while a lease that is not parked because a LIVE same-host server already holds it is the
  race the first caller won - and binding there takes the lease off the server that actually holds
  the database and port. The two now split, exit 3 and exit 6, and exit 6 tells its caller to STOP
  the server it just launched rather than bind over the winner. `query --state parked` additionally
  runs the pre-launch database probe, which is the only place it can run - `resume` needs a live pid
  to corroborate ownership, so it necessarily runs AFTER a launch - and skips a lease whose database
  is PROVABLY gone, naming `release`. "Could not look" is not "absent" and is still offered.
  Guarded by `tests/test_resume_never_strands_a_server.py`.
- `odoo-ai-agents` - the teardown contract's park exit no longer collides with the same-spelled
  dispatch discipline. "Park" names two different things in this plugin - parking a LEASE and a
  launcher parking to wait for a child - so the instance-lease exit now names its exact command and
  points at `context-handoff-protocol.md` for the other.
- `odoo-ai-agents` - `docs/reference/workflow-harness.md` listed only two of `odoo-coder`'s three
  workers. The topology block and the leaf-vs-spawn prose named `odoo-backend-coder` and
  `odoo-frontend-coder` and omitted `odoo-test-writer`, which contradicted both the restored topology
  and test-author independence. All three are named, and the ordering is explicit: the test writer is
  launched FIRST, its RED test is observed failing before either coder writes production source, and
  the test author is never the code author.
- `odoo-ai-agents` - a bounded-read allowlist hit is no longer read as permission to skip a dispatch
  a phase requires. `snippets/git-delegation.md` now states that a phase-specific narrower
  instruction beats the general inline permission - forward-port P6 routes the conflict-marker scan
  and the file list through git-ops in ONE dispatch, so `git diff --check` is not inline-OK there -
  and that a tree-recursive conflict-marker grep is on no allowlist in any phase.
- `odoo-ai-agents` - `odoo-test-writing`'s reported `Framework:` line no longer series-gates the JS
  framework. It is resolved from what `js_test_inspect` actually reports for the module, never from
  the series alone, because both frameworks ship and both run on the same series.

### Removed

- The seven hand-written `Consumers:` blocks in `snippets/`, plus the stale one in
  `odoo-era-boundaries.md`. A citer list is derivable, so storing it twice only let it drift - it
  had, in both directions. Each is replaced by the one-line `grep -rl` that re-derives it.
- `odoo-ai-agents` - `hooks/block-nested-background-spawn.sh` and its test, deleted with the ban they
  enforced (see the supersede note above).

## [5.0.0] - 2026-08-17

A plan used to be a batch of batches. `odoo-planner` grouped modules into waves, `run-harness` ran a
between-wave integration procedure with its own gate and its own cadence, and `odoo-coding` cut every
change into one dispatch per module. Nothing in Odoo asked for any of it: `-i`/`-u` take a
comma-separated module list in every series from 8.0 to 19.0, so a work unit spanning three modules
costs one database and one suite pass, not three. The grouping layer bought nothing and cost a
concept at every layer it touched. It is gone, and the plan's own `depends_on` edges carry the
ordering they always carried.

### Changed

- **BREAKING** `odoo-ai-agents` - the wave is gone. A plan is now a flat DAG of work NODES with
  `depends_on`, and `run-harness` takes any node whose dependencies are satisfied. The grouping layer
  between the plan and the node is deleted, not renamed: `approach_kind: wave`, the five-value wave
  `topology` enum, the Block 2W worktree dependency graph, the per-wave `cumulative_modules` field,
  the between-wave integration procedure, the between-wave auto-advance gate, and the wave-only L1
  tier carve-out are all removed. Dependency ORDER is unchanged everywhere it was real - Odoo cannot
  load a module before its declared dependencies in any series from 8.0 to 19.0 - and is expressed
  directly as `depends_on` edges and dependency-ordered install lists. `odoo-modules-upgrade`'s
  bottom-up install and `odoo-deep-survey`'s closure walk keep their behaviour and lose the word; the
  `n <= 1` single-unit collapse both pipelines rely on survives as its own section.

- **BREAKING** `odoo-ai-agents` - integration and regression verification are ordinary plan nodes.
  The planner decides where they sit and which modules each one runs; the driver keeps no
  between-node logic and no cadence. "Never open a PR on red" is now enforced by the driver, not by
  prose: `integrate` for a repository is READY only when a DONE `odoo-instance` node on its
  dependency path ran the suites of every module that repository's coding nodes touched, and a
  SKIPPED verification never satisfies it.

- **BREAKING** `odoo-ai-agents` - the plan leads and `run-harness` follows, checkably. The driver may
  compute only pure functions of plan fields and facts that exist only at runtime (worktree paths,
  SHAs, remote state, budget); where a computation disagrees with the plan it STOPS BLOCKED and
  routes back to `odoo-planning` instead of substituting its own value. `verify_plan_agreement` runs
  five such checks before every dispatch, each ending in that same route-back. The three-way
  `gate_tier` ownership gap is closed by deleting the field: a node's tier is a total function of the
  registry default for its skill, whether the node was in the approved plan, and whether the driver
  itself composed a fresh-database brief - the ephemeral ceiling that keeps unattended regression
  runs from becoming human gates. `odoo-planner` no longer authors a tier and intake Phase P no
  longer computes one.

- **BREAKING** `odoo-ai-agents` - `odoo-coding` dispatches ONE `odoo-coder` per work NODE, not per
  module. A node may span several modules or cover only part of one; the module is now a property of
  a node (its install, test-selection and dependency axis), not a unit of work. `odoo-coder`
  provisions ONE instance for the node's whole module set, runs ONE integrated test, and makes ONE
  commit. A test asserting on behaviour a later module in the node contributes must be tagged
  `post_install` on 12.0+, or use `@common.post_install(True)` with `@common.at_install(False)` on
  8.0-11.0, because every test class is `at_install` by default and fires as soon as its own module
  installs - a default test in module A cannot see module B. The module-coordination ledger keeps its
  per-module claim key and now claims a node's whole module list in ascending technical-name order,
  waiting rather than releasing on contention.

- `odoo-ai-agents` - renamed `skills/run-harness/references/wave-integration.md` to
  `references/run-integration.md`, `skills/_shared/cumulative-test-scope.md` to
  `regression-scope.md`, the ISOLATE directory `wave/<slug>/` to `integration/<slug>/`, the
  `GATE_ROLE` value `per-module-verify` to `node-verify`, and `odoo-modules-upgrade`'s
  `checkpoint.json` keys `waves:`/`wave:` to `levels:`/`level:`. Both state renames are migrated:
  `migrate_project_state.sh` moves a legacy `wave/` tree, and the upgrade skill reads a legacy
  `wave:` checkpoint key for one release. A `run-<id>.json` serialized before this release does not
  drive under it - the driver reports `NEEDS_CONTEXT` and asks for a re-plan rather than guessing.

- `odoo-ai-agents` - `run-harness/SKILL.md` is smaller than it was before the wave layer existed
  (28841B against 28851B), and the driver plus its reference shrank 7.6% together, because the
  procedures the deleted section carried moved into the on-demand reference while the decisions
  stayed in the always-loaded skill.

### Fixed

- `odoo-ai-agents` - a brief that names an external `WORKTREE_PATH` now also hands down the resolved
  `SHARE_DIR`/`ISOLATE_DIR`. The verification brief named a worktree without them, so a leaf
  re-resolving from its own cwd would have written its worklog into the wrong worktree.

- `odoo-ai-agents` - `run-harness` no longer resolves module names itself. The driver declares no MCP
  tools, and the planner has already resolved every name it authored; the dispatched skill resolves
  them again where the grounding already is, and a BLOCKED return routes back to `odoo-planning`.

- `odoo-ai-agents` - a stay-running Odoo spin-up no longer leaks its generated `odoo.conf`. It was
  minted fresh per invocation under `$TMPDIR`, and only the poll-timeout failure path ever deleted
  one, so a successful spin-up - the common case - left its file behind forever: `-c "$conf"` keeps
  it open for the server's whole lifetime, and "delete after launch" was never available. Measured on
  one long-running development machine, the pile passed 3,623 files, growing by roughly 360 a day.
  The conf now lives at a deterministic path keyed by the instance identity the allocator already
  treats as exclusive - `$ODOO_AI_HOME/conf/<db_name>-<port>.conf` - so re-spinning an instance
  overwrites its own file instead of adding to the pile, reclaimed by the same 14-day, lease-guarded
  sweep (`scripts/lib/state_reclaim.sh`) that already covered stale logs, now sourced by both
  `50-instance-spinup.sh` and `55-instance-ops.sh`. The contract that specified this file's shape
  (`docs/reference/INSTANCE-ALLOCATION.md` § 6.2) had mandated exactly the leaking shape, unguarded by
  any test; it now forbids per-invocation uniqueness for it.

- `odoo-ai-agents` - the test suite no longer rebuilds a session-level constant once per test. Three
  files each grew their own PATH-symlink-farm helper anchored to the per-test `tmp_path` fixture
  instead of something session-scoped, so a full run rebuilt the same farm from scratch dozens of
  times - measured at roughly 192,268 inodes per run, about 94% of them symlinks. A single
  session-scoped `path_farm` fixture in new `tests/conftest.py` now builds each distinct farm once per
  run, and a new `pytest.ini` bounds retention so a passing run keeps almost nothing. Measured on the
  three affected files: farm count fell from 74 to 2 per run, and total entries from 182,255 to 4,865.

- `odoo-ai-agents` - a PR-review worktree is created beside the checkout, in `.pr-worktrees/pr-<N>`,
  not under `/tmp`. A worktree under `/tmp` was silently orphaned by any `/tmp` wipe while its
  `.git/worktrees` registration survived, and because the isolated-state key hashes the worktree's own
  top-level path, every review also minted a fresh state-root tree nothing could ever reclaim.
  Measured on one host: 47 orphaned state trees and one stale registration. The new location is
  gitignored, so a review in progress can no longer make `make gen-check` judge the tree dirty.

- `odoo-ai-agents` - the worktree-isolation exemption in `skills/odoo-intake/SKILL.md` no longer names
  `/tmp` as an exempt destination; it states the criterion instead - nothing git-tracked to isolate. A
  new guard proves `TMPDIR` occurs zero times anywhere under the plugin, closing off the same prose
  pattern that let the conf leak's own contract stand unguarded for so long.

- `odoo-ai-agents` - a design-required change with no approved design artifact could reach a plan,
  and reach `run-harness`, because the ordering between design and planning was asserted nowhere and
  enforced nowhere: `skills/odoo-planning/SKILL.md` told the reader to route to
  `odoo-solution-design` first, but its own Continuation Contract enumerated no `next` value that
  named it - the route-back was unreachable prose - and its "No scope-preview gate" section listed a
  missing design as something to ask about, then dispatched both planners regardless. The shipped
  rule is directional only: design is never a precondition of planning, at any complexity level -
  planning is mandatory for all work and is never refused for a missing design; a design, if one
  exists, precedes the plan, which means a design is an input to a plan and never a node of one.
  `skills/odoo-planning/SKILL.md` § Design precedes planning now declares that order and enforces
  nothing itself, pointing at the three surfaces that do: the plan schema
  (`skills/odoo-intake/references/plan-mode-schema.md` - a node's `approach` may not be the design
  skill or agent, authored or materialized), the driver
  (`skills/run-harness/references/run-integration.md` - such a node gets no tier and is never
  dispatched, static or materialized, at any confidence), and the plan author
  (`agents/odoo-planner.md` - it may wire no node it writes to design). The mandatory-planning SSOT
  (`snippets/planning-gate-contract.md`) now cites all three by file and section instead of restating
  the rule, with room for the pointer found by cutting its own duplicated paragraphs rather than by
  raising a budget.

  Two related gaps in the driver's `next[]` admission surfaced while wiring that refusal in. An
  absent `confidence` on a suggested hop had no defined meaning - a hop an emitter scored not at all
  (`odoo-code-reviewer`'s `next: odoo-modules-upgrade` carried none) could be read as confident by
  accident - so absent, null, and non-numeric values now resolve to `0.0`, below the admission bar,
  and the hop always surfaces as a suggestion rather than auto-materializing into a plan no human
  saw. And a skill that yields waiting to re-enter on a design hop - `odoo-modules-upgrade` P2b is
  exactly this shape - would now wait forever, since the driver refuses that hop outright: such a
  node is set `BLOCKED` instead, naming the refused hop and `odoo-planning` as the owner who must
  amend the plan, while the rest of the run carries on. `odoo-code-reviewer`'s three previously
  unscored `next` hops now carry explicit confidences to match: `0.8` on a proven CRITICAL/HIGH
  finding, high enough that the driver materializes the fix as a real next node instead of only
  noting it; `0.4` on a missing-test hop, left for a human; and `0.3` on the deferred-upgrade hop,
  deliberately kept below the bar because that hop's own target yields on a design route-out and
  would otherwise walk straight into the stall just described.

  Guarded by `tests/test_design_precedes_planning.py`, `tests/test_ordering_enforcement_reachable.py`,
  `tests/test_no_design_precondition_survives.py` (a tree-wide sweep for the retired claim surviving
  anywhere else), and `tests/test_dynamic_node_admission.py`.

- `odoo-ai-agents` - `odoo-coding` and `odoo-data-migration` both recommended a design hand-off with
  `SUGGESTED_NEXT: odoo-solution-design` when standalone work arrived with no design, but
  `hooks/parse-continuation.sh` only reads that back-compat line while the fenced block's `status` is
  empty - and both skills always set one, so the recommendation was correct in direction and dead by
  construction: nothing ever advanced it. Both now carry the hop as a reachable in-block `next:`
  entry, a low-confidence advisory alongside the primary entry, which the Continuation Contract
  already sanctions. The entry is suppressed whenever an approved-plan signal is in scope: under a
  live run a missing design is plan drift that routes back to `odoo-planning`, not a design hop -
  emitting one there would be exactly the inversion the design-precedes-planning fix above closes.
  The same dead channel turned up in `skills/odoo-debug/SKILL.md`, offered there as an equal
  alternative to the in-block entry for a fix hand-off rather than a design one, in exactly the case
  where a status is always set; only the reachable channel is offered there now. Guarded by
  `tests/test_design_route_channel_reachable.py`, whose sweep is now unfiltered across both plugin
  trees instead of pre-filtered to files that mention the design skill - that filter was blind to the
  identical defect aimed at a different hop, and the unfiltered sweep still reports zero legitimate
  hits.

- `odoo-ai-agents` - the allocator could SIGTERM an unrelated process GROUP and never say so.
  `scripts/lib/allocator.py`'s `_stop_owner_group_if_local` signalled a lease's recorded pid once it
  was confirmed alive and on the same host, and the recycled-pid guard comparing `owner.pid_started`
  was opt-in: a lease row written before that fingerprint field existed - the registry is at schema
  version 2 - skipped the check entirely and the signal went out unverified. This was hit for real
  during this work: a seeded lease killed a live shell process group and an in-flight test run, with
  no message of any kind. The fix requires independent corroboration before signalling, through a
  three-rung ladder: a fingerprint match proves ownership, and a mismatch proves NON-ownership and
  stops the ladder there; otherwise the process's command line must name both an Odoo launcher and
  this lease's own database; otherwise a listener on one of the lease's own reserved ports must be
  that pid or its process group. Nothing proven means no signal, and both outcomes - signal and
  refusal - are now reported instead of silent; the lease row is reclaimed either way. Fingerprint
  backfill on heartbeat is gated the same way, stamping `owner.pid_started` only when ownership
  corroborates at that moment, so a recycled bystander can never be marked wrongly proven forever.
  Two documentation contracts had licensed the defect: `docs/reference/INSTANCE-LIFECYCLE.md` claimed
  a fingerprint mismatch causes the process to be stopped - the opposite of the rule - in two separate
  places, and two `docs/reference/INSTANCE-ALLOCATION.md` API-table rows made "alive and same host"
  the whole precondition for signalling. A runaway server launched by hand, with neither its database
  on its command line nor a listening leased port, can no longer be proven ours and is now reported
  rather than killed - a named process left running beats an unnamed process group destroyed, and the
  message names the pid to inspect.

  CI then caught what a workstation could not: the command-line and port rungs above each read the
  host through an instrument that fails differently in a CI runner or a plain container than on a
  developer machine. `ps -o args=` renders argv as a display column, and procps truncates it to 80
  characters wherever it cannot determine a screen width - a runner and a bare ubuntu container both
  qualify, a workstation usually does not - and the tokens that corroborate a lease (the launcher
  name, `-d <db>`, the conf basename) sit at the end of a long command line, so they were exactly the
  bytes cut away: a genuine runaway leased server was refused instead of reclaimed. `lsof`, `ss` and
  `fuser` are also absent from a plain ubuntu image, so the port rung could not even be evaluated
  there. Both rungs now read the kernel directly and keep the external tool only as a fallback: argv
  comes from `/proc/<pid>/cmdline`, split on NUL so a path containing a space cannot fake a `-d <db>`
  token boundary; ports come from `/proc/net/tcp{,6}` listening inodes, attributed through
  `/proc/<pid>/fd` scanned only across the recorded pid's own process group, so it never reads
  another user's descriptors. The `ps` fallback now passes `-ww` (unlimited width), guarded by a test
  that asserts the flag directly, because it is load-bearing only on a host with no `/proc` and a
  later cleanup could otherwise drop it and stay green on Linux while breaking every macOS host. A
  refusal now names the rung that went unevaluated rather than reporting a flat "not proven", since
  being unable to look and having looked without a match call for different fixes.

  Guarded by `tests/test_allocator_signal_ownership.py` in both directions - a bystander must survive
  and a genuine runaway must still be reclaimed, including regression cases staged under an
  80-column `ps` and a container with none of lsof/ss/fuser on PATH - and two pre-existing tests that
  had required the blind kill were adapted to preserve their real intent (teardown ordering; TTL
  still governing a fingerprint-less row) without loosening or skipping either.

- `odoo-ai-agents` - `db_name` keys three artifact-filename families (`<db>-<UTC-ts>.log`,
  `<db>-<UTC-ts>.findings.md`, `<db>-<port>.conf`) that `state_reclaim.sh`'s reclaim sweep and
  `50-instance-spinup.sh`'s spin-up both write and read, and nothing validated it before this. A `/`
  in the name put the generated conf outside the swept directory - the sweep only looks one level
  deep - where the reclaim sweep could never see it again, and a newline broke the sweep's
  line-oriented lease guard (a fixed-string match against a name with an embedded newline compares a
  fragment of it, never the whole name), letting the sweep delete a live instance's open conf.
  `50-instance-spinup.sh` now refuses an unusable `db_name` at the door, before any file is written,
  lease acquired, or database created, mirroring Odoo's own database-manager pattern
  (`addons/web/controllers/database.py` `DBNAME_PATTERN`, verified unchanged v9-v19) rather than
  inventing a class of its own. It refuses rather than sanitizes: slugging the name would make the
  artifact filename diverge from the real database name, and two distinct names could then slug to
  the same filename - trading an unreclaimable leak for a silent cross-instance collision, which is a
  regression, not a fix. `state_reclaim.sh`'s sweep also now skips any on-disk name outside that same
  shape, so a bad filename written before this gate existed cannot revive the newline hazard either.
  Guarded by `tests/test_db_name_validation.py`.

### Added

- `odoo-ai-agents` - an anti-regrowth guard suite (`tests/test_wave_layer_regrowth.py`) that fails if
  the grouping layer returns in any shape: the word itself outside a data allowlist with a named
  sense per entry, a new grouping-shaped field added to one side of the node schema only, a
  `gate_tier` written onto a node, a per-module `odoo-coder` dispatch claim anywhere in the tree, a
  purge that deletes the dependency-order mechanism along with the word, or a tier function that
  stops being total. Every guard normalises whitespace, strips markdown emphasis and fenced blocks,
  carries an explicit inversion-rejection clause, and was proven to fail against the pre-change text.

- `odoo-ai-agents` - `odoo-frontend-coder` gained an explicit view-design mandate: arrange fields,
  sections and actions by the business workflow and the order a user thinks, reviews and enters data
  - not by technical convenience or wherever an XPath happens to land - and, when extending a view,
  judge the final rendered result rather than only the inherited fragment. A technically-correct
  XPath that degrades usability is no longer treated as an acceptable outcome.

## [4.26.0] - 2026-08-16

Every session that ended printed `SessionEnd hook [...session-end-gc.sh] failed: Hook cancelled`. The
script never failed - it exits 0 unconditionally - so the message was the CLI aborting the hook, and
the abort was not cosmetic: it KILLED the reaper mid-run. The persisted candidate log was left 0
bytes on every session, which means the discovery half wired up in 4.24 had never once completed,
and a real multi-orphan crash - the case this backstop exists for, where gc spends up to 10s of
SIGTERM grace per orphan - had no chance of being reclaimed in the time actually granted.

### Fixed

- `odoo-ai-agents` - **the SessionEnd crash backstop no longer runs under a budget the CLI does not
  honour.** Measured on Claude Code 2.1.233: a SessionEnd hook is aborted roughly a second after the
  batch's other hooks finish, whatever `timeout` its registration declares (3 runs of 3; the same
  2.2s run completed cleanly once a slower sibling hook was added to the batch, so the budget is
  relative to hooks this plugin neither owns nor can see). `hooks/session-end-gc.sh` now has two
  roles: the hook role validates and spawns, returning in milliseconds, and a detached worker does
  the actual `gc` + list-only `reap-orphans` in its own session, so it outlives both the hook and
  the CLI. The candidate log now lands complete instead of truncated to zero.
- `odoo-ai-agents` - **the reaping's bounds are sized for the work instead of for a hook budget.**
  The previous inner bounds could not fit under the outer one they were documented as matching:
  25s (gc) + 15s (reap-orphans) against the 25s the registration granted the whole script, so a gc
  that actually used its bound guaranteed the rest was cut off. With the work detached, the worker's
  own bounds are the only real limit and are set for a multi-orphan reclaim; the hook's `timeout`
  drops to 10s because all it now bounds is one spawn.

## [4.25.2] - 2026-08-12

4.25.1 made the polling verdict and the run's own verdict agree on the two values it had been caught
getting wrong. It left the third unmapped. A run whose own verdict is `inconclusive` - a tag filter
that matched no test, or a suite whose every matched test was skipped - was still reported to a
polling caller as a successful build. That verdict exists precisely to REFUSE to claim a pass without
proof the suite ran, so reporting it as success overturned the refusal and handed back the same
false green this line of work exists to remove.

### Fixed

- `odoo-ai-agents` - **every verdict a run can publish is now mapped deliberately.** `passed` is a
  success, `failed` is a failure, `inconclusive` is its own terminal outcome that is neither, and an
  unrecognised value is a failure. An unknown verdict means the scanner has fallen behind the
  emitter, which is a defect - reporting it as benign is how this bug kept returning, so it fails
  loudly instead. `BUILD_RESULT=inconclusive` is final: never waited on again, never green.
- `odoo-ai-agents` - **a skip-only run can no longer be certified from its ran-marker.** Before the
  verdict line lands, a run whose every test was skipped publishes the era-correct "the suite ran"
  marker with a non-zero total and no failure anywhere, and the polling path certified success from
  it while the run's own path withheld one. The two paths now share a single definition of a skip
  marker, so a skip-blind path can no longer disagree with a skip-aware one.

- `odoo-ai-agents` - **a coder no longer writes nothing when the change cannot carry a test.** Both
  leaf coders refuse to write without a RED test, which is correct for a behaviour change and wrong
  for work that has no failing state by nature - a comment-only edit, a rename inside prose, pure
  formatting, a docs or translation-text change. There was no way for a caller to say so and no way
  for the leaf to accept it, so such a dispatch returned having produced nothing. A caller now
  declares the exemption by category and names what cannot go red; the leaf holds it VOID the moment
  the work needs an edit a runtime observes, so a behaviour change is still refused without a test
  even under a wrongly declared exemption. An exemption is never inferred from an absent or
  malformed field, and an unresolved test path is never laundered into one.
- `odoo-ai-agents` - **a refusal is now loud.** Any gate that stops a coder before it writes - the
  test gate, the brief self-check, any other precondition - must end in a terminal status naming the
  field that failed and the concrete referent that failed it. The final message is the only channel
  back to a launcher, so an almost-empty one was indistinguishable from success.
- `odoo-ai-agents` - the coordinator's forward list dropped `MODULE SCOPE`, `REQUEST` and
  `ODOO VERSION`; a coordinator following it literally handed a coder no module path, no request
  text and no version. The list is replaced by literal dispatch briefs carrying all three.
- `odoo-ai-agents` - **a worker can never reach the agent that launched it, and the contract now says
  so in terms a worker can act on.** Three things look like a way back up and none is: the sender
  label on an inbound message is an agent TYPE, not an address; no name-to-address lookup exists for
  a worker at any depth; and a send to the root conversation is ACCEPTED and delivered - to a
  conversation that is not waiting, while the launcher that is waiting stays parked. The contract
  previously listed that last one among the sends that fail, so a worker that tried it saw success
  and reasonably concluded the rule was wrong. A send that returns success is not evidence of a
  return path.
- `odoo-ai-agents`, `git-toolkit` - **a coordinator may no longer launch a worker and end its turn to
  wait for it.** Only the root conversation is ever resumed; below it, ending a turn to wait is a
  permanent stall with no error and no output. A dispatch whose result is needed must block. Five
  sites still instructed the opposite, including one whose branch could never have worked because
  the agents it governs are always dispatched.
- `odoo-ai-agents` - **the launch a nested coordinator must not make is now refused, not merely
  forbidden.** The rule above lived in prose and in tests that read prose, so a coordinator that
  ignored it still stalled. A PreToolUse hook now denies the spawn tool outright when the caller is
  itself a subagent and the launch would be backgrounded - which includes omitting the flag, because
  background is the tool's own default and omitting it is the common shape a check keyed on an
  explicit `true` would wave through. The refusal is actionable rather than a scolding: it names the
  blocking re-issue, states that several blocking launches in one message still run concurrently,
  and names the consequence being prevented. The root is never denied, no other tool is ever
  touched, and any payload the hook cannot read fails open.
- `odoo-ai-agents` - a caller can now recognise the stall: a result announcing that work was
  dispatched in the background and will be awaited carries no terminal status, and is to be read as
  STALLED - re-dispatched as a blocking launch or rolled up as blocked, never counted as done.
- `odoo-ai-agents` - **a dispatch that names a worktree now hands down the resolved state dirs.**
  The per-module coordinator's two worker briefs named a worktree but not `SHARE_DIR`/`ISOLATE_DIR`,
  so each worker resolved them itself - after changing into that worktree. The isolate root keys on
  the enclosing git toplevel, so coordinator and worker wrote to two different worklog trees and the
  read-back returned nothing, silently. The requirement existed only as unnumbered prose, which is
  why every brief that filled the numbered skeleton faithfully reproduced the omission; it is now
  part of the worktree field itself, and eleven further dispatch sites that had the same gap carry
  the resolved values too. A worker handed them substitutes them instead of resolving again. Two
  briefs also spelled the worktree key by a name nothing greps for.
- `odoo-ai-agents` - **a worker writes its decision log before every exit, not only a successful
  one.** A refusing worker is never resumed; its replacement is spawned cold and inherits exactly
  what is on disk. The partial edits survived, but the analysis behind the refusal did not - the
  append was gated on reaching green, and the one-line blocked reason carries none of it. Every
  terminal status now owes an entry, and a refusal records what was attempted, what was ruled out
  and why. The test author, which read the log and never wrote one, now writes one too.
- `odoo-ai-agents` - **a refusal no longer pre-empts the list of what it produced.** Both leaf coder
  templates hardcoded an empty list on the one status where partial work is most likely, and no
  caller was told to read it. A refusing worker now lists what it genuinely wrote, its log entry
  included, and the coordinator reads that list and the entry it names before composing the
  replacement's brief. An empty list stays correct when nothing was written.

### Added

- `odoo-ai-agents` - `PRIOR ATTEMPT` is registered as a Coder-family brief field: on a re-dispatch
  that supersedes a failed pass, what that pass returned or omitted plus the log entry it left. It
  existed at a single use site and was unknown to the family whose retry loop needs it, so every
  replacement re-derived what its predecessor had already ruled out.

- `odoo-ai-agents` - a structural guard: the verdict values the result parser can emit and the values
  the polling scanner explicitly maps are both read out of the source and required to be equal in
  both directions. Adding a verdict value without wiring it fails; leaving a mapping for a value
  nothing emits also fails. A fallthrough can no longer absorb a value nobody considered.
- `odoo-ai-agents` - the brief-field lint now walks agent-to-agent dispatch edges, not only
  skill-to-agent ones. The edge that actually carries the coder's test path was checked by nothing,
  while the rule reported four findings against a skill that does not dispatch that edge at all.

## [4.25.1] - 2026-08-12

4.25.0 was verified by driving the plugin against a live instance and a corpus of real run logs.
The database fixes held. What the same exercise showed is that the release shipped TWO functions
that both decide whether a run failed, from the same log, using different rules - so they could
return opposite verdicts for the same bytes. One keyed on the ERROR log-LEVEL column, which Odoo
writes for reasons that have nothing to do with the build, so it called a healthy run failed within
seconds of the first unrelated line; the other never matched the run's own verdict line, so a log
saying the tests failed was reported as a successful build. This release makes the two agree, and
gives a polling caller evidence that actually moves while a suite is running.

### Added

- `odoo-ai-agents` - `wait-log` now emits `BUILD_PROGRESS=markers:<n>|bytes:<m>` on every path.
  Both components are always present: the marker count is what the run itself published, the byte
  length is the fallback that keeps moving when a single long test publishes nothing. A reading is
  evidence of a stall only when BOTH components are unchanged, which is what makes a stopped run
  distinguishable from one still working. It is computed before any verdict branch and can never
  become an outcome.

### Fixed

- `odoo-ai-agents` - **the polling verdict and the run's own verdict can no longer contradict each
  other.** For a test run, terminal failure now means the run's own `TEST_RESULT=failed` line, or a
  hard abort proving the process died. A per-test failure, and the traceback that follows every one
  of them, are mid-run evidence: the suite keeps running past them and the harness appends the
  authoritative verdict when it finishes. Keying a scan on the ERROR log-level column is gone for
  both verbs. Grounded in the Odoo source across every supported series, and validated against a
  corpus of real run logs rather than authored ones.
- `odoo-ai-agents` - **a poller no longer reports a healthy long build as stopped.** The previous
  progress evidence was pinned to a line that never changes once tests start, so a run that had
  been working for many minutes looked identical to one that had died, and the stall rule the agent
  was told to trust was not evidence at all.
- `odoo-ai-agents` - **a log that does not declare its verb now resolves to the narrower test
  predicate.** The install predicate certifies success from a completion marker that lands before a
  test suite starts, and rules failure on a lone traceback: on a test log the first is a false pass
  and the second a false failure. Logs written before the verb stamp existed are the reachable case.
- `odoo-ai-agents` - **the failure counts and the findings file no longer contradict the verdict.**
  When the only failure signal is an aggregate line, the counts are read from it instead of being
  reported as zero, and a count no marker can measure is reported EMPTY, never `0`. The findings
  file is written from the verdict, so it can no longer state that nothing failed for a run that
  did. The agent is told what an EMPTY count means where it will read it.
- `odoo-ai-agents` - the agent and skill prose now state the verb distinction the harness enforces,
  so an agent reading only the instructions reaches the same conclusion the script does.

## [4.25.0] - 2026-08-11

4.24.2 was verified by driving the plugin against a live Odoo 17 instance. The ephemeral-isolation
fix held - but the same run showed a real `run-tests` still dying mid-build with a raw psycopg2
traceback, and a teardown that could not clean up after itself. The cause was not the fix: on a host
where PostgreSQL runs only in a container, nothing the plugin could reach was able to authenticate
as Odoo does, and nothing checked before launching. This release closes that, and makes the failure
an early refusal that names its own remedy instead of a crash.

### Added

- `odoo-ai-agents` - **passwordless local authentication as a setup step** (`48-db-local-auth.sh`,
  wired into `/odoo-ai-agents:odoo-setup` behind its own confirmation gate). It inserts one narrow,
  delimited rule into a LOCAL cluster's `pg_hba.conf` - the declared role only, a single address
  only - reloads, and proves the result by reconnecting the way Odoo does. `revert` removes it and
  restores the file byte for byte. Nothing is stored: the plugin now writes no credential anywhere.
  Which arm runs is decided by where the SERVER is, not by which client binaries this host happens
  to have: one container publishing the declared port is edited even on a host with `psql`
  installed; two publishers is refused and both are named; a genuinely native server is only
  ADVISED, never edited, and there is no flag that makes it sudo.
- `odoo-ai-agents` - `odoo_db.py preflight` and `allocator.py db-preflight`: one primitive that asks
  the question the build itself will face, over Odoo's own connection, and owns the refusal text so
  no caller re-words it.

### Fixed

- `odoo-ai-agents` - **a build no longer crashes when Odoo cannot reach the database.** Every build
  verb now refuses BEFORE opening a log and before launching `odoo-bin`, distinguishing three
  states: the cluster refused our credentials, the cluster never answered, and we could not tell.
  Only the first two refuse; an undeterminable state never blocks. Grounded in Odoo's own startup
  path, which opens a connection for every `-d` name before any module loads on every series 9
  through 19 - so authentication was always a precondition of every verb, never just of create.
- `odoo-ai-agents` - **a truncated `pg_hba.conf` could be committed while the step reported the file
  was intact.** Found in review, reproduced: a write bounded by a timeout kills the local client, but
  the process inside the container keeps its half-written file and commits it. The container side now
  counts the bytes it received and refuses the rename on a mismatch, and a failed write no longer
  asserts anything - it re-reads the file and reports which of four states it actually found.
- `odoo-ai-agents` - **a probe could outlive the bound meant to cut it off.** Signalling only the
  direct child left the real client running as a grandchild holding the output pipe: a 3-second
  bound measured 30 seconds, and the late output was still delivered alongside the timeout status.
  Bounded calls now signal the process group. Five orphaned probes from earlier runs were found
  alive on the development host, each burning a core for 22 hours.
- `odoo-ai-agents` - **an unrelated server error was reported as an authentication failure.** The
  classifier asked only whether a password could be resolved, so on a trust-auth host with no
  password file every unclassified error - too many connections, a cluster still starting, a missing
  database, out of memory - became "Odoo cannot authenticate" and blocked the build with a remedy
  that could not help. Measured against a live cluster: at connection time psycopg2 reports no
  SQLSTATE at all, even for a genuine password failure, so the classifier now requires positive
  evidence and names the server-reported causes it must not claim.
- `odoo-ai-agents` - the locale pin that keeps message matching stable was defeated by `LC_ALL`, so
  on a non-English host a real denial degraded to "could not tell" and the build proceeded.
- `odoo-ai-agents` - the setup step asked the Odoo role to reload the server, but that is
  superuser-only. On the ordinary developer cluster - a plain `LOGIN CREATEDB` role - the file was
  rewritten and the reload then failed, leaving the cluster permanently half-configured. The reload
  and the rule queries now run as a confirmed superuser, and the step refuses BEFORE editing when it
  cannot find one. "Not permitted" and "not available" are no longer reported as the same thing.
- `odoo-ai-agents` - a failed drop that never reached the server is retried over the declared client
  surface instead of being reported as a genuine failure, so an ephemeral lease on a container-only
  host can be released. A release that finds its database already gone now also removes the
  filestore, which neither reaper could have found afterwards.
- `odoo-ai-agents` - `release --force-forget` and the plain release path name their outcomes
  distinctly, so "abandoned" means a database really was left behind.
- `odoo-ai-agents` - refusals no longer name a remedy that cannot apply: a stopped cluster is told to
  start, not to reconfigure authentication; a managed or remote cluster is told about
  `ODOO_PG_PASSWORD`, which is the only thing that works there.
- `odoo-ai-agents` - the pg_hba rule builder refused the role `all` but accepted `+role` (every
  member of a role) and `@file` (every role named in a file), and accepted malformed IPv6 literals
  that would have made the whole file unparseable.
- `odoo-ai-agents` - the agent contract now covers all four acquire refusals rather than two, keeps
  the operational status enum and the continuation status enum from being confused for each other,
  states that an undeterminable state never blocks, and tells the agent to route the `pg_hba.conf`
  step through the human rather than invoking it itself.

### Changed

Two behaviour changes worth reading before upgrading:

- An acquire that succeeded before can now refuse, with exit `8` (the cluster refused our
  credentials) or `9` (the cluster never answered), for `--mode ephemeral` and `--mode exclusive`
  alike. Only a PROVEN refusal blocks; `--no-create`, `readonly` and `shared` are never gated. The
  remedy is named in the message.
- The plugin now edits a file it does not own, on a running server, when you ask it to. It is
  reversible, gated behind a confirmation, refuses when any published binding is not loopback,
  refuses when it cannot find a superuser to reload with, and backs up before replacing. A genuinely
  native server is only advised.

## [4.24.2] - 2026-08-10

4.24.1's two fixes were verified by actually driving the plugin against a live Odoo 17 instance.
The verification passed - and exposed five further defects, all one story: a throwaway instance was
not actually isolated, and nothing reliably noticed when a run finished or a resource was left
behind. Every fix here came out of that run, not out of a code read.

### Fixed

- `odoo-ai-agents` - **`--mode ephemeral` silently handed back the declared, long-lived database.**
  The CREATEDB probe shelled out to `psql`; on any host where Postgres runs only in a container
  there is no libpq client on PATH, so the probe always failed and the allocator quietly reassigned
  the request to `exclusive` mode on the shared database - the exact opposite of the isolation
  ephemeral exists to provide. The role genuinely had CREATEDB the whole time. The capability is now
  answered by a query over the connection Odoo itself resolves, so no client binary is involved, and
  an `ephemeral` request has exactly two outcomes: it succeeds as ephemeral, or it writes no lease
  and refuses with exit `6` (the role lacks CREATEDB) or `7` (the capability is undeterminable).
  Closes #212.
- `odoo-ai-agents` - **the replacement probe could hang forever.** It ran with no time bound, and
  Odoo's own connection layer sets no libpq timeout on any series, so a paused or firewalled cluster
  made `acquire` return nothing at all - no lease, no verdict, no exit code. Worse than the wrong
  answer it replaced. Every Postgres-touching probe is now wall-clock bounded under one policy, and
  "could not answer in time" is reported as undeterminable, never as a factual no.
- `odoo-ai-agents` - **a docker daemon error was recorded as a durable fact.** Detection discarded
  the exit status, so "I could not ask" and "no container publishes that port" were indistinguishable
  and both were written to the catalog as `tcp-only`. Running setup before starting the cluster
  poisoned the catalog until someone re-ran registration by hand. Ambiguity now refuses and writes
  nothing; a stopped-but-publishing container is named instead of silently misfiled.
- `odoo-ai-agents` - **the function whose only job was bounding a probe could spin forever.** A
  zero-padded timeout hit bash's octal parsing, the comparison never became true, and the loop ran
  unbounded with the child alive. The bound is now wall-clock based and a non-numeric bound refuses.
- `odoo-ai-agents` - **a failed raw database drop deleted the lease while the database survived**,
  creating an orphan that `reap-orphans` can never find, because it excludes any database a lease
  references. A lease whose environment predates this release is now re-resolved from the current
  catalog at release time, with `release --force-forget` as a documented, loud escape.
- `odoo-ai-agents` - **a value containing `"` or `\` made the host's instance catalog unparseable**,
  silently and with a success exit. Every consumer - allocator, all five setup steps, the teardown
  hook - then failed until a human repaired the file by hand. Values are escaped and the catalog is
  published atomically.
- `odoo-ai-agents` - **the instance agent stopped waiting and reported nothing.** A real blocking
  helper existed but the prose called it "preferred", never overrode the harness's own do-not-poll
  default, and the skill file dropped its name entirely - so the agent ended its turn on prose while
  the build had already finished, and a human had to read the log and feed the result back. The
  blocking foreground call is now mandatory and spelled out, and both files state it identically.
- `odoo-ai-agents` - **the wait could report success before the tests ran.** `Modules loaded.` is
  logged before post-install tests start, and the waiter scanned no test marker at all. Logs now
  identify the verb that wrote them and the waiter resolves the matching terminal signal.
- `odoo-ai-agents` - **the teardown gate only fired on a literal `status: DONE`.** An agent that
  ended its turn with no status at all sailed through and leaked a lease, which then blocked every
  concurrent acquire on that database until a one-hour TTL expired. The gate now blocks any turn end
  that neither reports a stopped run nor forwards a named handoff.
- `odoo-ai-agents` - **a per-module test verdict was decided by other modules' tests.** Odoo's
  auto-install fan-out pulled dozens of unrelated modules into a single-module verification. The run
  is deliberately NOT narrowed - suppressing tests manufactures a false green - but the scope is now
  reported: modules actually installed and tests actually run come back as facts, and a verdict
  decided outside the module under verification says so.
- `odoo-ai-agents` - a setting documented with a default that no code anywhere read has been removed.

### Changed

Three behaviour changes a patch label does not advertise on its own:

- `--mode ephemeral` acquires that succeeded before can now refuse. Exit `7` fires for an instance
  whose catalog entry predates this release on a source checkout, and for a container-run Odoo that
  declares no interpreter. The remedy is named in the message: `45-venv.sh record-env --series <X.Y>`.
  `--no-create` remains a probe-free escape.
- The teardown gate widened from `DONE` to every turn end except a `BLOCKED`/`NEEDS_CONTEXT` report
  or a forwarded `INSTANCE_HANDLE`. A subagent that used to end on a bare `NEEDS_NEXT`, or on no
  status, is now blocked while it still holds a live lease.
- `instances.toml` gains `db_run_mode`, `db_container` and `odoo_root`, written automatically at
  registration; `release` and `gc` can now legitimately fail and keep a lease where they previously
  always reported success.

## [4.24.1] - 2026-08-10

Two defects with one root cause: the plugin instructed executing agents to do things the platform
underneath them does not support, and then built contracts, prose, and guard tests on top of the
pretence. The instance harness ran Odoo at `--log-level=warn`, where a PASSING test run emits
nothing at all - so it could not tell "the suite passed" from "the suite never ran". Separately,
every dispatch brief carried a `CALLER_ID`/`REPLY_TO` reply address that no agent could ever obtain,
because the launch call has no `name` parameter and the agent roster never contains your launcher.
Both are fixed by deleting the impossible machinery rather than documenting around it, which is why
this release removes far more prose than it adds. It stays PATCH: the removed brief field never had
an obtainable value, so nothing that worked before stops working.

### Fixed

- `odoo-ai-agents` - **a passing Odoo test run is no longer invisible.** The build/test default is
  now `--log-level=info` (Odoo's own default on every series 8.0-19.0). The summary line
  `F failed, E error(s) of N tests` is emitted at INFO when a run passes with more than zero tests
  on every series through 19.0, so at `warn` a green run was silent and indistinguishable from a
  suite that never executed. `runbot` is not an alternative: it is a hard CLI failure on 8.0-13.0
  and still suppresses the passing line where it exists. `test` is not an alternative either - it
  has no `PSEUDOCONFIG_MAPPER` entry on any series and is provably a no-op synonym for `info`.
- `odoo-ai-agents` - **a test run that only had failures was reported GREEN on six of twelve
  supported series.** The result parser matched `failed`/`error` but never `failures`, so the
  8.0-13.0 wording `Module m: 2 failures, 0 errors` scored `passed`. Failure detection is now
  version-general, and a pass additionally REQUIRES a positive era-correct "tests ran" marker
  instead of being the fallthrough - a run that proves nothing now reports `inconclusive`.
- `odoo-ai-agents` - **the honest verdict was being discarded one layer up.** The `run-tests`
  contract derived its status from four counters and never read `TEST_RESULT=`, so a suite that
  never ran (all counters zero) resolved to `tests-passed` for every gate role. The ladder now
  reads `TEST_RESULT=` first and lets it outrank the counters.
- `odoo-ai-agents` - `--log-mode warn` is refused at the flag (exit 2). It suppresses the same INFO
  summary, so every green run under it parsed as `inconclusive`.
- `odoo-ai-agents` - install failure during a test run classifies as `failed`, not `inconclusive`,
  and is no longer masked by an otherwise-green ran marker.
- `odoo-ai-agents` - the log retention sweep is scoped by the existing lease registry, so it can
  never delete the log of a live instance; an unreadable registry sweeps nothing.
- `odoo-ai-agents` - a zero-padded series (`08.0`, `09.0`) no longer selects the wrong era. The
  all-digit check passed it through to bash arithmetic, which rejects `08` as invalid octal and
  silently fell through to the modern branch - wrong log namespace and wrong result marker for v8
  and v9.
- `odoo-ai-agents` - `Registry loaded` is gone as a progress marker. It does not exist before Odoo
  15.0; the replacement marker is present on all twelve series.

### Changed

- `odoo-ai-agents` - **an agent's final message is now the ONE return path to its launcher**, declared
  once in `snippets/spawner-completion-contract.md` R3. A child never messages its launcher; the only
  address anyone holds is a CHILD'S, captured from that child's own launch return; literal `main` is
  reserved for a background agent `main` itself launched, mid-run only. Every other file cross-
  references R3 instead of restating it.
- `odoo-ai-agents` - the universal dispatch-brief skeleton goes from 11 fields to 10: the reply-address
  field is retired, not renamed. Briefs that still carry one are malformed and the field is ignored.
- `git-toolkit` - `SendMessage` and `TaskUpdate` are no longer granted to the three leaf agents. A
  listed-but-ungranted tool made the model call it and error rather than cleanly fall back.

### Removed

- `odoo-ai-agents` - `snippets/agent-team-protocol.md` and its `references/` copy. Once the
  unobtainable addressing, the capability probe that could not succeed, and the duplicated rules were
  taken out, nothing implementable remained.
- `odoo-ai-agents` - the "Agent Team mode is active" self-check in all 26 agents. It inferred a mode
  purely from a messaging tool being present in the toolset, which is true on every ordinary run, so
  it fired as a false positive every time.

## [4.24.0] - 2026-08-07

Project identity used to be cached to a `context.md` file that nothing on any machine had ever
actually produced. It is now resolved per fact through an ordered, terminating ladder instead of
being cached at all - the declared instance catalog already carried the series and profile, so the
cache was shadowing a source of truth that already existed. This release removes a registered
skill and a cited snippet, which would normally be MAJOR, but the removed artifact had zero real
dependents, so nothing breaks in practice; it stays MINOR.

### Added

- `odoo-ai-agents` - `snippets/project-facts-resolution.md`: an ordered, terminating 5-rung
  precedence ladder for the four facts every Odoo task needs (series, OSM profile, module/addons
  scope, instance target) - the dispatch brief, then the declared instance catalog, then the
  checkout on disk, then the caller's own words, then one batched ask. Resolution is PER FACT: an
  unanswered fact keeps descending the ladder while a fact already answered by an earlier rung
  stays authoritative and is never re-asked.
- `odoo-ai-agents` - `scripts/lib/odoo_series.py detect`, a new derivation that reads the Odoo
  major series from a checkout via core `release.py` or a series-named git branch, falling back to
  an explicitly weak, unconfirmed manifest-version hint or an era range rather than ever guessing.
  Rung 3 of the resolution ladder above.
- `odoo-ai-agents` - `scripts/lib/instances_io.py locate`, a new subcommand that maps a repo path
  to its declared `[[instance]]` (longest covering `addons_path` entry wins, ties break to the
  highest series), plus `scripts/lib/resolve_instances.sh --path` so the ladder's rung 2 has one
  documented, runnable invocation instead of a source-then-call two-step.
- `odoo-ai-agents` - `tests/test_context_md_removed.py`, a whole-tree guard with two layers: the
  removed artifact names under any spelling, and the underlying MECHANISM (an instruction to read
  or persist project facts from a file under the state dir), so a re-introduction under a
  different filename is caught too.

### Changed

- `odoo-ai-agents` - **`scripts/lib/instances_io.py read` now emits `INST_SERIES` where it
  previously emitted `INST_VERSION`.** The catalog's own key has always been `series`; `read` and
  the new `locate` subcommand simply disagreed on what to call it on output, and `locate` needed
  the correct name from the start. This is a MINOR release, so semver alone will not warn anyone -
  if you `eval` this script's output and read `INST_VERSION`, you will now silently get an empty
  string; switch to `INST_SERIES`.
- `odoo-ai-agents` - `scripts/lib/instances_io.py read` and the new `locate` now distinguish a
  catalog that is present but unparseable TOML (new exit 3, with one stderr line naming the file)
  from a genuine "nothing declared here" miss (exit 1, silent). Previously a typo'd catalog was
  indistinguishable from no catalog at all.
- `odoo-ai-agents` - `snippets/upg-conventions.md` Convention 1 (no version bump on a code-level
  upgrade) is now a CORE rule applied on every distribution; it was gated to
  Viindoo-profile-only while the rule that invoked it declared itself CORE, so on any other profile
  it could never fire. Added the missing remedy: a manifest `version` that already carries a
  series prefix is CONVERTED to the short form by dropping the prefix - a conversion is not a bump.

### Fixed

- `odoo-ai-agents` - the Odoo series derived from a checkout was wrong on every indexed series: a
  short manifest `version` (`1.3`, `1.0.9`, `1.0.0`) was being read as the series, when it is
  always the addon's own version number. A manifest `version` is no longer treated as series
  evidence at all - `odoo_series.py detect` surfaces it only as an unconfirmed hint, because a
  code-level upgrade leaves it unbumped, so it can name an earlier series than the checkout.
- `odoo-ai-agents` - v8.0/v9.0 blindness across the plugin: the module descriptor is
  `__openerp__.py` before Odoo 10.0 and `__manifest__.py` from 10.0 on, and the core package
  directory (`openerp/` vs `odoo/`) flips at the same boundary. Discovery globs, descriptor reads,
  and descriptor writes now handle both. The write axis mattered most: writing a fresh
  `__manifest__.py` into a module that already has `__openerp__.py` creates a stub that silently
  shadows the real descriptor, dropping every model, view, and dependency it declares with no
  error.
- `odoo-ai-agents` - `scripts/lib/discover_odoo.sh` found no addon repos on a v8/v9 host (it
  globbed `__manifest__.py` only), so the instance catalog could never be populated from one.
- `odoo-ai-agents` - the `odoo-modules-upgrade` duplicate-module gate scanned at the wrong
  directory depth (`-maxdepth 1` against addons-path entries, where a descriptor actually sits at
  depth 2) and so always reported "no duplicates" without examining a single module. Also widened
  to glob both descriptor filenames, matching the v8/v9 fix above.

### Removed

- **`odoo-onboarding` skill and the `context.md` project-context artifact it produced, plus the
  `snippets/context-bootstrap.md` snippet that bootstrapped it.** Project facts (series, profile,
  module scope, instance target) are now resolved per fact through the ladder in
  `snippets/project-facts-resolution.md` instead of being cached to a file - the instance catalog
  already declared the series and profile, so the cache was shadowing an existing source of truth
  and could go stale against it. Skill count 52 -> 51.

## [4.23.0] - 2026-08-07

A live review of the SHIPPED 4.22.0 - the build actually loaded in a running session, not a working
tree - found that its fixes had landed but that everything which survived sat in a surface the sweep
had excluded from scope: YAML frontmatter, `commands/`, `docs/personas/`, the reference doc's worked
example, and a registry field the lint compared against itself. The previous release's lesson was
that prose alone cannot hold a rule; this one's is that a correct rule still fails if the sweep that
applies it misses where the rule is read. Each fix below therefore ships with a guard over the
surface it just corrected.

### Added

- `odoo-ai-agents` - four guards over surfaces nothing checked. No tier or vendor model-tier token in
  any frontmatter `description` - the existing tier guard scanned fenced template blocks and
  structurally could not see frontmatter, proven by importing its own extractor and showing it
  returns nothing for a description carrying all four tokens. Every gate-reply string in the whole
  tree, not only in `workflows/`, drawn from the two sets declared in `snippets/vocabulary.md` and
  parsed from that file rather than hardcoded. The terminal stage order stated in exactly one place,
  with the canonical stage list parsed from the owner's own block so adding a stage does not require
  editing the test. And a registry claim that a skill touches a live instance backed by evidence in
  the skill itself. Each is proven able to FAIL against the shipped release, not merely observed to
  pass.

### Fixed

- `odoo-ai-agents` - a resumed run could open a second pull request for the same repository. A node
  is marked running before it is dispatched, the resume path skipped only completed nodes, and no
  check for an already-open pull request existed anywhere - so the land step re-ran and asserted, as
  a fixed string, that its branch had never been pushed. A running node now means dispatched with an
  unknown outcome and is reconciled against observable state before anything is repeated, and the
  land step derives whether this is a first push instead of claiming it, updating an open pull
  request rather than opening another.
- `odoo-ai-agents` - the Vietnamese persona document still taught one squashed pull request per wave.
  Its English sibling had been corrected; no commit had ever touched `docs/personas/`, because the
  original survey classified that directory as human-facing and excluded it. For a Vietnamese-reading
  team it is the document actually consulted.
- `odoo-ai-agents` - a repository's id in the run file was defined circularly while the field beside
  it had a full resolution rule, so two ids naming one repository produced two pull requests and the
  audit called it correct. The id now derives from the normalized remote URL, making it a property of
  the repository rather than of a checkout, and two entries resolving to one id are one repository.
- `odoo-ai-agents` - `repo: null` let a lifecycle node sit outside every repository's readiness scope,
  so a pull request could open with acceptance and documentation never having run. It is now legal
  only for work that writes into no repository and gates no delivery, re-derived by both the plan
  serializer and the driver from one predicate.
- `odoo-ai-agents` - two skill descriptions still named vendor model tiers and internal gate tiers.
  A description is loaded into every session's skill listing, so these reached the model's context on
  every single run, and neither the release's sweep nor its guard covered frontmatter.
- `odoo-ai-agents` - twelve gate-reply strings outside `workflows/` still used retired keyword sets,
  including in the intake front door and in the reference doc's only complete worked example. One was
  a functional defect rather than a cosmetic one: a command asked for one reply set and branched on a
  word from another, so a user typing exactly what they had been asked hit no branch. The two options
  with no equivalent in the declared sets are now asked as their own questions instead of becoming
  extra keywords.
- `odoo-ai-agents` - the terminal stage order had one declared owner and nine restatements, several
  dropping translation and acceptance entirely, one of them printed on every plan. That disagreement
  is what defeated the two previous attempts at this rule, so the restatements now cite the owner.
  The worked example emitted a documentation node per module against a rule stated two files away;
  the dependencies settle it in the rule's favour.
- `odoo-ai-agents` - a skill that neither provisions nor drives an instance declared that it did, and
  therefore derived the top gate tier, stopping an otherwise automatic run to authorize writing a
  document. The lint could not see it: it compared the stored tier against its own derivation rather
  than against what the skill does. It can now contradict the registry, and ignores the generated
  tool block that would otherwise have vouched for the claim. Three orchestrators that push branches
  and open pull requests now declare that fact, so their top tier rests on the reason that justifies
  it. Entries whose correction would ADD a human gate are reported rather than flipped.
- `odoo-ai-agents` - the run auditor was walked through three times with constructed run files, each
  exiting clean. It audited a declaration rather than the act, so a node opening pull requests while
  declaring another kind was invisible; opening is now read from the pull-request URLs a node
  actually recorded, excluding a node that was handed one and a node that only watches one, with a
  disagreement between declaration and evidence reported in both directions. Its land-tail test
  matched substrings, so a node named after a merge exempted itself; it now matches the node kind
  exactly and never reads a free-text id. A run file it could not parse was certified clean;
  unreadable is now its own third verdict.

## [4.22.0] - 2026-08-06

Four user-reported defects, fixed by changing structure rather than restating rules. Two of them -
the pull request opening before the work finished, and one pull request per wave instead of one per
repository - had already been fixed twice in prose (4.17.1 and 4.20.0) and recurred both times,
most recently on 4.20.3. Each entry below names the structural property that permitted the
behaviour, because a rule stated more firmly a third time was predicted to fail the same way.

### Added

- `scripts/audit-run.py` - asserts over a finished run file what a test suite cannot see: one
  pull-request-opening node per repository, no pull request opened while substantive nodes are
  unfinished, no gate-tier token in any recorded continuation contract, and a human-gate count with
  a per-node breakdown. A green suite proves the shape of the text; it was green throughout both
  previous failed fixes. This is the only check that observes what a run actually did.
- `odoo-ai-agents` - the run file gains `repos[]` and a per-node `repo`, so "one pull request per
  REPOSITORY" is expressible for the first time. Previously the repo capability card was filled once
  per run, nodes carried no repo identity, and the rule could only be stated as "one PR per run" -
  which is wrong the moment a run touches two repositories, and a rule that is wrong for multi-repo
  runs invites improvisation in all of them. One `integrate` node is now keyed per repo, the driver
  resolves its readiness scope from the field instead of describing it, and a node belonging to no
  repository carries `repo: null` explicitly and sits outside every repo's readiness scope. The
  audit checks one landed PR per declared repo and scopes the after-PR rule per repo, so one
  repository's pull request no longer waits on another's unfinished work.
- `odoo-ai-agents` - the context-budget rule resolved its corpus by file BASENAME, and every skill
  file is named `SKILL.md`, so it structurally could not cap any skill - including `run-harness`, the
  most re-entered contract in the plugin, which nothing capped at all. An explicit budget entry is
  now itself an entry ticket and its file is measured wherever it lives. Nine caps that sat above
  their file's real size after trimming are tightened, so reclaimed space cannot silently regrow.
- `odoo-ai-agents` - the orchestration lint scanned `skills/`, `snippets/` and `agents/` only, so
  `docs/`, `commands/` and `workflows/` were invisible to EVERY rule in the file rather than to one
  of them. Those trees are now in scope, with the `docs/` subset derived from what agent-facing
  prose actually cites instead of a hardcoded list. Its provenance rule now covers the vocabulary
  that occurs in practice, with guards that keep Odoo domain-version history, a prospect's incumbent
  system, and operative back-compat instructions passing - a back-compat rule has a live reader, so
  deleting it breaks a consumer, while a note about what this plugin used to do costs context on
  every dispatch and can be read as current fact.

### Fixed

- `odoo-ai-agents` - the run driver loaded the run file once, outside its own loop, so after the
  first iteration every invariant the run depended on survived only in conversational context and
  decayed over a long run. The file is now re-read at the top of every iteration and is the live
  source of truth over anything the agent remembers. Three status mutations that were never
  persisted - two blocked paths and the finalize step - are now written, so a terminal status is
  visible to a resume.
- `odoo-ai-agents` - the terminal `integrate` node had no stated readiness precondition, so with
  `depends_on` under-specified the tie-break was plan authoring order and whether the pull request
  opened before or after the review, doc and acceptance nodes was decided by accident. The driver
  now re-derives the precondition rather than trusting `depends_on`: `integrate` for a repository is
  ready only when every node of that repository outside the land tail is done or skipped. The
  land-tail carve-out is stated as mandatory in the text, because the obvious simplification of it
  deadlocks every run against the monitor node.
- `odoo-ai-agents` - the only worked example plan in the repository placed a doc node inside a
  coding wave and omitted the `integrate` node entirely, so the sole artifact an executing agent
  imitates never showed the step that opens the pull request. The example now carries the terminal
  lifecycle wave in dependency order, the `integrate` node as the one-pull-request opener, a
  repository annotation on every node, and an explicit note locating a second repository's own
  `integrate` node - making one pull request per repository expressible, which it previously was not.
- `odoo-ai-agents` - terminal stage order was restated in five places that disagreed, and two peer
  orchestrators ordered the final code review after the pull request opened while a third ordered it
  before. There is now one Terminal stage order constant with a single owner, and the discriminator
  is stated with it: work that can force a code change runs before the pull request, and only work
  that must observe the opened pull request runs after it. Both inverted reviews read a worktree
  diff, never the pull request, so neither needed it to exist. No review stage was removed.
- `odoo-ai-agents` - the continuation contract carried a `risk_level` field holding a gate-tier
  token, and that block is appended to nearly every visible agent output, so users were shown
  internal tier codes on essentially every turn. No consumer read the field - the driver re-derives
  the tier and forces any unplanned node to the top tier regardless. It is removed rather than
  renamed. Gate prompts now read as plain language, model-tier names no longer appear in questions
  put to a user, and the Odoo Semantic acronym is expanded where a user must act on it.
- `odoo-ai-agents` - design and planning each imposed a scope-preview approval on top of the one
  intake already takes, asking the user to approve substantially the same thing twice; both are
  removed, following the pattern three sibling orchestrators already use. The genuine
  scope-decomposition question is kept. Fifty workflow gates that had invented their own reply
  keywords are normalized onto the two declared sets, and `yes` is retired as a gate reply
  everywhere, including in the mirroring rule that had contradicted the glossary. A chat-only skill
  that calls static tools only no longer declares that it touches an instance, so it stops gating as
  an irreversible action.
- `odoo-ai-agents` - changelog notes, provenance tags and references to files, scripts and agents
  that no longer exist are removed from agent-facing runtime files. The bulk sat in one reference
  loaded on every instance-provisioning dispatch, which still carried the section headings of the
  implementation plan it was written from.
- `odoo-ai-agents` - the coding gate showed the user a `model` column of vendor tier names, which
  say nothing to an Odoo consultant about depth or cost while the choice itself has a real price
  spread. The column now reads `depth` with `quick / standard / deep / deepest` and a one-line cost
  ordering; the raw tier is still recorded in the plan because it drives dispatch, and a fixed
  rendering map keeps the translation deterministic rather than improvised per run.
- `odoo-ai-agents` - a workflow gate reply meaning "show it in chat, do not write a file" had been
  folded onto `skip`, which means something else everywhere else in the plugin. Where the output
  goes is now asked as its own question after approval, so no gate keyword carries a second meaning
  and no third keyword set was introduced.

## [4.21.0] - 2026-08-06

### Added

- `odoo-ai-agents` - a new `SubagentStop` hook records each dispatched agent that stops carrying no
  terminal status, or that leaves a tool call unresolved, so the rate of silently-stopped agents is
  measurable instead of inferred. It fails open: if its dependencies or state directory are
  unavailable, it exits without affecting the session.

### Fixed

- `odoo-ai-agents` + `git-toolkit` - agents carried contradictory rules for whether they could launch
  a child and receive its result; some instructions produced an agent that ended its turn with no
  output and no error, indistinguishable from a normal finish. There is now one rule: an agent
  inspects its own launch capability and branches - no capability means it is at the nesting cap, so
  it works inline or returns; a blocking-launch switch means it launches blocking and gets the result
  in the same turn; no such switch means it launches async and ends its turn to be resumed, never
  polling. An agent must never end a turn with uncommitted work. A stale nesting-depth figure in the
  reference docs was corrected at the same time. Closes #204, #205.
- `git-toolkit` - the toolkit detected each repo's commit-message convention but never enforced it: a
  caller-supplied message reached `git commit` guarded only by a comment, and one skill hardcoded a
  third format of its own and passed it through as a literal. A supplied message is now validated
  against the detected convention, rewritten when the intent is recoverable, and refused when it is
  not; the sign-off is applied by the commit command itself and verified as a post-condition rather
  than assumed up front; and the skill that hardcoded its own format now requests a commit by naming
  the touched files and the business outcome, leaving the message to the toolkit.
- `odoo-ai-agents` - the plugin carried three incompatible status vocabularies and three different
  gate-reply keyword sets, mixed within single files, so an executing agent had to reconcile them at
  every handoff and every gate. One status value was
  emitted by several skills but recognized by neither the continuation parser nor the run loop, so a
  real caveat used to vanish with no signal at all. A single glossary now owns the
  continuation-status enum, both gate-reply keyword sets, and the operative meaning of terms that
  were overloaded across the plugin; consumers point at it instead of restating it.
- `odoo-ai-agents` - twenty-five agents that cannot launch anything were still citing the
  delegation-and-await contract that governs launching, regardless of whether they could spawn
  anything - pulling roughly 640,000 bytes of unusable guidance into cold contexts that could never
  act on it. The citation is now kept only on the coordinator that actually launches teammates, with
  the few clauses a leaf genuinely needed inlined into the brief contracts it already reads.
  Separately, five dispatch briefs sent field names that disagreed with what the receiving agent's
  contract required - in one case every concurrent worker was directed at the same output filename -
  so briefs now carry resolved values and real addresses in place of pointers a callee would
  otherwise have to go resolve itself, and each caller sends the field names its callee documents.
  The hottest shared contracts (`dispatch-brief`, `git-delegation`, `module-coordination-ledger`,
  `agent-team-protocol`, `worker-brief`, `spawner-completion`, `continuation-contract`,
  `worklog-contract`, `test-first-contract`, `instance-handle-contract`, `resource-teardown-contract`,
  `concurrency-guard`, `state-root-resolution`) keep their normative rules in the always-loaded
  snippet and move their rationale/explanation into a companion reference file executing agents are
  never pointed at.
- `odoo-ai-agents` - the SSOT generator's injector stopped regenerating at the first end marker, so a
  file carrying a second marker pair had that region frozen indefinitely and invisible to the
  idempotency check, since nothing was ever written there to diff; a second marker pair is now a loud
  error. In the tool registry, five live capabilities were undocumented, leaving three of them
  unreachable from anywhere in the plugin; several skills called tools their own registry entry
  omitted; two skills declared a far older minimum server version than the tools they actually use;
  and one skill claimed it made no tool calls while making seven. The dependency checker now also
  verifies that every tool named in hand-written prose is declared, ignores tools named only to
  forbid them, and fails by default rather than warning.
- `git-toolkit` - the safety contract required every mutation to run in a dedicated worktree and
  never touch the shared checkout, but gave no compliant way back once a shared checkout had already
  accrued uncommitted work - the only remedy read as a violation, so operators correctly refused it.
  A single narrowly-scoped restore path now exists, still behind the human-confirm gate and still
  requiring proof the work survives elsewhere before anything already in the shared checkout is
  discarded. Separately, the nesting protocol now runs a positional self-check before an agent's
  first mutation, instead of only noticing a drift back to the shared checkout after the fact.

### Changed

- `git-toolkit` bumped 0.6.1 -> 0.6.3 across two intermediate patch cuts (versions independently).

## [4.20.3] - 2026-08-04

### Fixed

- `odoo-ai-agents` - a lint gate could report a clean pass while none of its custom checkers had
  loaded. The whole checker sweep runs inside a single test method, so when the plugins fail to load
  that method still passes with nothing to assert: no failures, no errors, no skips, no warnings, and
  the run resolved to the one verdict that lets a caller proceed with nothing to address. Among the
  checkers silently absent is a SQL-injection check, so the gate was reporting safety it had never
  established. A pre-PR lint run now requires positive evidence in its own log that every installed
  lint-class module's checker set actually loaded; a shortfall, or a log that cannot confirm one, is
  no longer a pass. The containment loop that reacts to a failing pre-PR gate was reacting to only
  one of the non-passing verdicts, so the widened verdict would have slipped through the one gate
  that matters in an unattended run - that is fixed too.
- `odoo-ai-agents` - the git-rebase pipeline had the same shared-commit write race that was fixed in
  forward-port: above its batching threshold it dispatches one extractor per module, and a commit
  touching two modules had both extractors writing the identical intent record with no owner rule.
  Records are now namespaced per module and reconciled by a deterministic owner - the first module in
  the order recorded upstream, persisted so a resumed run cannot choose differently. The extractor's
  own slug fallback, which silently reconstructed the unsafe shape whenever a caller omitted the
  field, is gone: the field is required and its absence is refused. Because that reconciliation is a
  step that can fail to happen, it carries its own resume state, and the first phase that reads those
  records now refuses rather than proceeding when one is missing.
- `odoo-ai-agents` - the setup step that grants the state-root helper its permissions embedded the
  installed version's own directory in the rule, so every upgrade added a rule pair and removed
  nothing. Rules now converge on the current version. The prune is anchored to this plugin's own
  path, not merely to the script name, so a different plugin shipping an identically-named script
  keeps its rule; and when the installed path carries no version segment at all, pruning is skipped
  rather than guessed, because guessing there would widen the match to sibling plugins.

## [4.20.2] - 2026-08-04

### Fixed

Found by walking a three-level dispatch chain - a front-door skill, the per-module coordinator it
launches, and the three workers that coordinator launches - as the executing agents would read it,
with the plugin installed so every pointer resolved to the shipped contract. The previous release's
own gates were green throughout.

- `odoo-ai-agents` - a worker returning `NEEDS_CONTEXT` could hang its whole coordinator, and through
  it every caller above. The coordinator's wait released only on a two-state task-board vocabulary
  (`completed`/`blocked`) that its own cited contract never defined, and that no terminal status
  outside `DONE`/`BLOCKED` could ever reach - so a legally-emitted `NEEDS_CONTEXT` left a barrier that
  never lifted. The release condition is now defined once, against the four Continuation Contract
  terminal statuses, and never against a tool-native label: a `BLOCKED` or `NEEDS_CONTEXT` child is as
  terminal for barrier purposes as a `DONE` one, even where the task tool has no label for the
  distinction. Tool availability varies by context and by grant, so a contract must not depend on it.
- `odoo-ai-agents` - a coordinator that died mid-flight was not merely undetected; it was actively
  reported as healthy. The coordination ledger refreshed a liveness timestamp for every module the run
  believed it was building, and its lifecycle had no transition for a dispatch that returned no status
  at all, so a dead build kept advertising itself to other runs. The accounting now recognises that
  case rather than inventing a polling loop.
- `odoo-ai-agents` - an instance whose owner process was alive and healthy was destroyed once its
  lease TTL lapsed: process group killed, ephemeral database dropped, work in progress lost. Owner
  liveness could only condemn a lease, never protect it. Liveness is now authoritative - a same-host
  owner pid whose recorded process-start fingerprint still matches protects its lease regardless of
  TTL, and needs no heartbeat to survive. A dead pid, or one positively recycled onto another process,
  still condemns immediately. TTL now governs only the residual case where liveness cannot be verified
  at all, and its default is reduced accordingly. The same defect existed a second time, in the shell
  mirror of that check inside the teardown hook, and is fixed there too. The bias is stated in the
  code: an un-reaped orphan costs memory, a wrongly-reaped lease costs the owner's work.
- `odoo-ai-agents` - the deep-survey pointer reached the per-module coordinator and stopped there. The
  coordinator's own self-check demanded the field, but the enumeration it follows when briefing its
  workers named six fields and omitted it, so the grounding a human handed over never reached the
  agents that needed it - including the one that authors the failing test, which could not name the
  field at all.
- `odoo-ai-agents` - six sites in the forward-port pipeline described the per-module intent record
  with its path segments in the wrong order, contradicting the write path shipped in the same release.
  One of them was the crash-recovery instruction, so a resumed batch searched a directory shape that
  never existed and concluded there was no prior work. A guard now fails when one logical path is
  described two different ways anywhere in the tree; it deliberately does not decide which order is
  correct, because before this fix the wrong order was the majority.
- `odoo-ai-agents` - three guards were closed-class enumerations that passed their own tests while
  missing every phrasing outside the list. Each now keys on the property it is actually testing rather
  than on incidental vocabulary, and each was verified against constructed bypasses.
- `odoo-ai-agents` - a rule changed at its definition site left restatements behind in four further
  places, which then disagreed with it. All four are now pointers, and two guards fail when a
  restatement diverges from the source it cites.

## [4.20.1] - 2026-08-04

### Fixed

Every item below was found by exercising the plugin as an INSTALLED plugin, so `${CLAUDE_PLUGIN_ROOT}`
and the Skill tool resolved to the shipped contract rather than a working copy. All of it was present
while the full test suite, the schema validators and the generator idempotency check were green -
gate colour is not evidence that a runtime agent is driven to the right behaviour.

The dominant defect class was a mechanism that is fully described and never reached. It appeared
three times independently, and each instance is fixed at its wiring, not at its description:

- `odoo-ai-agents` - `scripts/lib/allocator.py reap-orphans` existed, was tested, and was called by
  nothing: the session-end hook ran only `gc`, which by its own documentation cannot see the class
  reap-orphans was written for. Its discovery half now runs from that hook and records candidates;
  the destructive half stays a deliberate human action, because an unattended crash-time sweep across
  a whole cluster is a worse risk than the leak it closes.
- `odoo-ai-agents` - the evidence-lifecycle contract named an owning file for each of its seventeen
  cleanup sweeps; two of those files contained no sweep. Both are now written at their owner sites,
  the table agrees with reality again, and a guard asserts that agreement so a row cannot claim
  coverage that does not exist.
- `odoo-ai-agents` - lint-class gates were removed from the coder agents but continued to gate every
  wave through instance provisioning, which unioned them into any test run. Provisioning now takes an
  explicit gate role, refuses rather than guesses when it is absent, and resolves to per-module
  verification at the front door, so an unstated caller can never drift back toward installing lint.

Also fixed:

- `odoo-ai-agents` - forward-port wrote one intent record per commit under a run-level slug, so a
  commit touching two modules had both modules' workers writing the same path with no owner and no
  merge rule. Records are now namespaced per module. The extractor's own slug fallback, which
  silently reconstructed the unsafe shape whenever a caller omitted the field, is gone: the field is
  required and its absence is refused.
- `odoo-ai-agents` - a failed forward-port module pass had no legal retry outside the resume-capable
  handoff tier, because a fresh dispatch was banned outright. The other tiers now have a named,
  non-concurrent superseding path.
- `odoo-ai-agents` - a dispatch brief could satisfy its own self-check while dropping the survey
  findings a human had handed over, because the survey pointer was named nowhere in the brief
  skeleton. It is registered now and verified by the coder-family self-checks. The caller identity
  field was classified as always-required in one file and as conditional in another; the
  contradiction is resolved, and five concrete dispatch templates that omitted it carry it.
- `odoo-ai-agents` - the four read-only analyst agents that returned in an ad hoc format now carry the
  same always-on completion report and the same ban on an unqualified "waiting" as every other agent.
- `odoo-ai-agents` - the recon tier rule and the scouting-persistence contract reached only a fraction
  of the sites they govern: one guard matched four of eighteen dispatch sites, another was a
  hardcoded file allowlist, and recon performed by invoking a leaf skill directly had no tier lever at
  all. The allowlist is replaced by a whole-tree structural scan, the two detectors share one verb
  alternation so phrasing cannot exempt a site from registration, and the leaf-skill path has a stated
  rule. A debug scout whose findings were persisted nowhere now writes them where a resumed session
  can read them back.
- `odoo-ai-agents` - `allocator.py` leaked a lease when a subcommand was invoked with the single-dash
  help flag; help is now intercepted before argument parsing for every subcommand and every spelling
  the parser accepts.
- `odoo-ai-agents` - five cross-references described the documentation language resolver by a tier
  count it no longer has, pointing readers at a tier that was removed precisely because it hardcoded a
  default locale. A guard now checks that a cited count agrees with its target heading. Self-referential
  tracker citations are out of the shipped tree, and the one hook whose file mode differed from its
  twelve siblings matches them.

## [4.20.0] - 2026-08-03

### Added

- `odoo-ai-agents` - the dispatch handoff contract is now binding on both sides. A brief is invalid
  without the paths to the design, the plan and the survey findings the callee needs, and without the
  caller's own return identity; `snippets/dispatch-brief.md` gains that field and the brief
  self-check verifies it. On finishing, an agent emits a three-part completion report, and an
  unqualified "waiting" is a forbidden outcome - an agent that must wait names what it waits on, who
  can unblock it, and what the caller does next. Previously a callee that finished had no addressee
  and could wait indefinitely, stalling every actor upstream that assumed work was still running.
  The existing work-ethos principles are CITED at the dispatch sites rather than restated.
- `odoo-ai-agents` - `snippets/git-delegation.md` § Base-branch resolution: a decidable algorithm
  that resolves a new worktree or branch's base from the version-named series branch, keyed off the
  run header's Odoo version, with a stated action for zero matches, several matches, a local branch
  behind its remote, a detached HEAD and a dirty tree. The domain-agnostic half - an explicit start
  point is mandatory for `worktree add`, `checkout -b`, `switch -c` and `branch`, because omitting it
  silently resolves to HEAD - lives once in `git-toolkit`'s safety contract and is pointed at, never
  restated.
- `odoo-ai-agents` - `scripts/lib/allocator.py reap-orphans`: a database-side sweep for the class the
  existing reclaim path cannot reach, an ephemeral-shaped database that no lease references at all.
  Its ownership predicate fails CLOSED on every axis (an unreachable cluster is skipped rather than
  assumed empty, an unmeasurable age is not assumed old enough, any leased name is left to the
  existing path), and the default is list-only - dropping requires an explicit opt-in.
- `odoo-ai-agents` - `skills/odoo-demo-recording` narrated evidence mode: per-step captions, a
  before/after badge and a verdict end-card, so a bug-evidence clip explains itself without a live
  narrator. Only capabilities verified against the recorders' real tool schemas are used; a recorder
  family that cannot inject script is excluded by name, and a missing frame assembler degrades to a
  stated non-fatal status instead of promising an output the tool surface cannot produce.
- `odoo-ai-agents` - `skills/odoo-forward-port` groups by MODULE first and by commit second within
  each module, with at most ONE worker per module across a run, named once and resumed by name for
  every later commit rather than re-dispatched cold. Determining intent commit by commit meant a
  module's commits were spread over as many workers as it had commits and no worker ever saw the
  module whole - a revert pair or two commits editing one file could land in different contexts.
  A view-topology check is added to the same pipeline so a re-implement never leaves an
  unconditional same-module inherit view stacked on the base view it could merge into.

### Fixed

- `odoo-ai-agents` - `allocator.py acquire` now REFUSES (exit 5) instead of silently defaulting the
  addons path to the catalog's principal checkout when the caller's cwd is a linked worktree of the
  same repository. It fingerprints the shape by git-common-dir (identical across a repo's worktrees)
  against `--show-toplevel` (per checkout). Every earlier round fixed a call path and left the
  DEFAULT guessing, with prose covering the gap - and prose does not refuse, so a build could load
  the principal checkout while reporting a green result for code it never compiled.
- `odoo-ai-agents` - a lease is now OWNED: `acquire` persists the caller's run id onto the lease row
  instead of only echoing it back. `assert-droppable` prints its refusal reason to stderr, a refused
  drop exits non-zero rather than reporting success, and `acquire --help` can no longer reserve a
  lease as a side effect of argument parsing.
- `odoo-ai-agents` - a recon or scouting dispatch that states no model tier inherits the CALLING
  context's model, which is why the highest-traffic recon phase ran at the caller's tier. Recon now
  states its tier explicitly, and `skills/_shared/concurrency-guard.md` records the inheritance
  mechanism itself so the rule applies at sites nobody has authored yet. Separately, every scout's
  findings are persisted PER AGENT and read back by a later phase; a parent-authored aggregate is a
  summary from the parent's own context, which is the caller-memory dependency the contract exists
  to remove. `snippets/scouting-persistence-contract.md` owns the consumer registry, and the guard
  fails when a recon site is unregistered rather than only when a known site regresses.
- `odoo-ai-agents` - `skills/run-harness` contradicted itself: one section mandated auto-advance with
  a closed exception list while another permitted stopping at any time, so pausing at every wave
  boundary was compliant with the text. The advance rule now lives in one place with four enumerated
  stop conditions, and `docs/reference/workflow-harness.md` points at it instead of restating a
  competing unbounded version. The underlying fact that hooks cannot coerce the main agent is kept;
  what is removed is the open-ended permission built on top of it.
- `odoo-ai-agents` - lint-class execution (`test_lint`, `test_pylint`, pylint-odoo, eslint, flake8,
  ruff, prettier) moves out of per-module and per-wave work into ONE pre-PR step, ordered after the
  i18n reconcile and the acceptance run so both land before the PR. Acceptance was previously wired
  to fire AFTER the PR was opened, and the i18n reconcile was absent from the drive-to-done loop
  entirely, so a run driven by the harness skipped translation. Static checks that are not
  CI-parity lint gates stay where they are.
- `odoo-ai-agents` - no hardcoded locale default remains. The defect spanned three layers: prose, the
  setup step that seeded the language registry, and two tests that asserted the hardcoded value MUST
  be present - so every previous attempt to fix it turned a test red and was reverted, with CI green
  throughout. The target language is now a required input with no built-in default, and its absence
  returns a needs-context outcome rather than a guess.
- `odoo-ai-agents` - agent-facing prose no longer points at things that do not resolve: a manifest
  filename written without its surrounding double underscores (no Odoo module contains that file),
  and an in-repo documentation path that resolves nowhere. Both are corrected at every occurrence
  rather than only where they were reported, and a guard scans the whole tree for the class.

## [4.19.0] - 2026-07-31

### Added

- `odoo-ai-agents` - `scripts/lib/resolve_project_dir.sh` and `scripts/lib/paths.py` accept an
  optional explicit root (`--root <abs-path>` on the CLI, a positional argument when sourced,
  `root=` in Python). Omitting it is byte-identical to the previous cwd-based behaviour. This removes
  the `cd`-wrapper fragility class for cross-worktree dispatch.
- `odoo-ai-agents` - new `snippets/scouting-persistence-contract.md`: a scouting phase writes its
  findings to a tier-correct file and the consuming phase READS them back, with a resume rule that
  skips a re-dispatch when a fresh artifact for the slug exists. Wired into intake Phase R and
  Phase 0, forward-port P0/P1, the code-review and doc-illustration scopers, and the rebase intake.
  Previously each of these produced findings that lived only in the orchestrator's context, so a
  resumed run re-scouted from zero.
- `odoo-ai-agents` - new `snippets/upg-conventions.md` § Convention 0: a major-series module upgrade
  is a CODE upgrade. It states the P4-time dispositions (no old-series compatibility, no migration
  script, no version bump; implement a recorded `reuse_candidates[]` target-core mechanism instead of
  a shim; a decidable vendor-currency trigger with an explicit cap AND an action rule). Both coder
  agents gain a one-line, byte-identical pointer naming their triggering brief, so a coder can no
  longer inherit only forward-port's opposite disposition.

### Fixed

- `odoo-ai-agents` - the addons_path separator (comma, matching Odoo's own `--addons-path`/
  `addons_path` syntax) now has a single source of truth: `scripts/lib/instances_io.py`'s
  `join_addons_path`/`split_addons_path` (Python) and `scripts/lib/resolve_instances.sh`'s
  `_addons_path_to_array` (bash). Every producer (`instances_io.py`, `allocator.py`) and shell
  consumer (`45-venv.sh`, `47-instance-reset.sh`, `50-instance-spinup.sh`, `55-instance-ops.sh`,
  `05-prereq-check.sh`) now goes through one of the two homes instead of hand-rolling a join/split,
  closing two live producer/consumer separator mismatches that only fire with a 2+-entry
  addons_path: `50-instance-spinup.sh`'s odoo-bin scan (setup path) and `55-instance-ops.sh`'s
  odoo-bin scan (the path every module init/update/test call goes through). A structural test
  (`test_addons_path_no_hardcoded_separator.py`) now fails on any new hardcoded separator outside
  the two SSOT homes, and a cross-language parity test proves the Python and bash sides agree on
  the same round trip.
- `odoo-ai-agents` - a per-module verification instance now loads the worktree the code was written
  in. `scripts/lib/allocator.py acquire` gains `--addons-path-override`, `odoo-instance` gains a
  `WORKTREE_PATH` input with a mechanical re-rooting rule, and the instance-handle contract gains a
  narrowly-worded worktree-addons carve-out plus a single addons-coverage assertion every consumer
  points at. Previously the instance loaded the CATALOG addons list (the principal checkout), so a
  per-module test could pass against code the instance never loaded. Also: the allocator now rejects
  an unknown flag instead of silently ignoring it, and a missing instance catalog produces a named
  diagnostic pointing at `/odoo-setup` instead of a silently-wrong project-local path.
- `odoo-ai-agents` - `snippets/state-root-resolution.md` gains ISOLATE rows for
  `recon/<slug>-<date>/` and `visual/current/<slug>/`, drops the visual-regression comparison set from
  the reusable-across-runs bucket (it is per-run by construction), and documents the resolver's new
  explicit-root form. A new guard asserts both rows land in the ISOLATE table, not the SHARE one.
- `odoo-ai-agents` - `odoo-visual-regression`'s state-B comparison set moves from the SHARE tier to
  per-run ISOLATE (`<ISOLATE_DIR>/visual/current/<slug>/`) and is deleted after the Round-4 verdict is
  recorded. Two concurrent runs comparing different builds previously wrote the same screenshot paths
  in a cross-run directory. Baselines stay SHARE (they are reused across runs). The legacy-state
  migration now dispatches `visual/baselines/`'s own children so a nested legacy `current/` is
  discarded with a printed line instead of riding into SHARE - the first `visual/` case that migration
  helper has ever had a test for.
- `odoo-ai-agents` - `upg-triage-table.md` no longer lists "a single manifest version bump" as an
  ADAPT scenario; three other files forbid what it permitted.
- `odoo-ai-agents` - wave topology gains a fifth value, `single`, declared at its one owner
  (`run-harness/references/wave-integration.md`). A wave that dispatches `n <= 1` modules now
  dispatches directly into the integration worktree instead of forking, cherry-picking and converging
  a child worktree for a single module. For `n >= 2` the child worktree is retained for
  poison-containment. An absent `topology` field still takes the fan-out path. A new guard asserts the
  value set has exactly one definer - three files previously restated it.
- `odoo-ai-agents` - fixed a stale count word left behind by the `single` topology value above:
  `wave-integration.md` (the enum owner) and `run-harness/SKILL.md` both said "the four topologies"
  right next to a five-value enumeration, an ambiguity a reader could not resolve (stale prose, or a
  deliberate exclusion, and if so, which value). Both now say explicitly that four of the five values
  describe multi-module ordering and `single` collapses the wave with no ordering to describe. A new
  guard computes the enumerated value count and asserts every count-word reference to
  "topolog(y|ies)" in either file agrees with it (or with count-1 when scoped to "multi-module"), so
  a future sixth value reddens this test instead of leaving a silent inconsistency.
- `odoo-ai-agents` - the OSM session pin is scoped per MCP session, so `odoo_version='auto'` can
  resolve to another actor's version if one shares that session. The ban is now enforced
  structurally: a new value-identity assertion
  rejects the sentinel in every example call, 43 instruction sites now pass a concrete-version
  placeholder, the guard's own docstring and failure messages no longer prescribe `'auto'`, three
  lexical evasions it demonstrably missed are covered, and the rule is extended to
  `set_active_profile` (whose surface description carried no concurrency warning at all). The four
  sites that quote the sentinel in order to forbid it are asserted to keep doing so.
- `odoo-ai-agents` - `docs/personas/dev.md` and `dev.vi.md` had drifted from the generated tool
  surface: the `test_base_classes` row dropped `SavepointCase` and "for the given version" (the clause
  that stops an agent recommending a base class on a series where it no longer exists), and the
  `test_coverage_audit` row dropped the whole-module framing and the "static reference coverage only,
  not runtime executed" caveat. All four cells are corrected, and a new guard
  (`tests/test_persona_docs_consistency.py`) computes the required identifiers and safety clauses from
  `generator/server-surface.json` so the mirrors cannot drift again, plus a Vietnamese-language guard
  against reintroducing the "pin once, then omit `odoo_version`" claim in a table row. The persona
  tables stay hand-maintained by design; translation wording is explicitly out of the guard's scope.
- `odoo-ai-agents` - `docs/personas/dev.md` and `dev.vi.md` each taught the exact pattern the OSM
  session-pin rule forbids, in a worked example rather than a table row: "no need to repeat the
  version on follow-up calls" / "khong can lap lai phien ban o cac loi goi tiep theo". A live example
  contradicting the rule stated one section earlier is the most persuasive kind of wrong prose, so
  both are rewritten to require the concrete version on every call. The same defect, in a different
  wording, was also found and fixed in `snippets/gemini-gem-instructions.md`'s hand-written bootstrap
  paragraph ("...instead of repeating it"). The persona-docs guard is widened from table rows to the
  whole file in both languages (a table row was only one syntactic shape prose can take, and scoping
  the earlier guard to that one shape is exactly how this evasion survived); the English-language
  evasion guard in `tests/test_agent_facing_guidance.py` gains a matching "repeat...version" pattern,
  since it already scans skills/snippets/agents/docs and is this repo's single home for English-only
  evasion detection - the Vietnamese counterpart stays in the persona-docs guard, so the rule is not
  duplicated across two files.
- `odoo-ai-agents` - `installable` is now resolved from the target clean-tip `__manifest__.py`
  everywhere, not from OSM. The Odoo Semantic index does not carry the manifest flag, but
  `module_inspect` SUCCEEDS, so the documented "OSM MISS" fallback branch never fired and the
  forward-port pipeline could classify a module against a value OSM never supplied. The prober's
  `manifest_path` becomes a REQUIRED orchestrator-produced input (a leaf cannot read a file at a ref
  under the bounded-read allowlist), its absence is a BLOCK rather than an `ungrounded` verdict, and
  the same inversion lands in forward-port's P2/P8/model-triage prose, both triage-table
  short-circuit gates, two snippets, the feature cataloger, the tool registry and the README. The
  prober's now-unreachable `UNKNOWN` target-state and `(tentative)` verdict branches are removed
  (the manifest read always resolves `True`/`False`/absent-key-as-`True`/absent-file-as-`ABSENT`, or
  BLOCKS - there is no remaining ambiguous case). The durable, cross-agent-readable field is
  `installable_false=yes|no`, written to `merge-log.md` by BOTH the orchestrator's direct
  resolution (categories 1-2) and the prober's verdict (category 3); the prober's internal
  `target_installable`/`target_grounding` values are never persisted and no other file parses them.
- `odoo-ai-agents` - `odoo-i18n` and `odoo-translator` now carry `WORKTREE_PATH`. `.po`/`.pot` files
  are git-tracked and `odoo-translator` is a separate agent context that does not inherit the caller's
  cwd, so a translation write previously landed in whatever checkout was ambient. The i18n recipe's
  "export against the adapted code" requirement now names its MECHANISM (pass `WORKTREE_PATH` through
  to `odoo-instance`, which re-roots the addons list via the existing `--addons-path-override`) plus a
  pointer to the addons-coverage assertion - without them the non-destructive diff-review had nothing
  to adjudicate and a worktree-only msgid was lost unseen. Also fixed: `odoo-translator.md` told the
  leaf to validate via `polib`, a library the rest of that same file (and several other places in the
  plugin) forbids and that is not in `requirements.txt` - a leaf told to use an absent library
  improvises. A new structural test (`test_git_tracked_writers_carry_worktree_path`) asserts every
  agent/skill that names a git-tracked write target in its frontmatter carries `WORKTREE_PATH`,
  against a shrink-only known-red allowlist.
- `odoo-ai-agents` - `odoo-i18n` P0's approval STOP is now foldable: when a caller dispatches it as a
  required step and supplies explicit target languages, an instance handle (or a worktree-addons
  self-provision), and a worktree, P0 returns its scope summary for the caller's own gate instead of
  opening a second human stop per invocation. Inside such an invocation the tier-5 `["vi_VN"]`
  language default is unreachable - it records `i18n: not-applicable` instead, so a mandated pass can
  never silently generate Vietnamese catalogs for a user who did not ask.
- `odoo-ai-agents` - the i18n reconcile is now MANDATORY, with an enumerated escape, declared ONCE in
  a new `snippets/i18n-mandate-contract.md` that both callers point at. `odoo-modules-upgrade` P5.7
  runs it for every SURVIVING module (KEEP / REWRITE / MERGE / SPLIT / RECONCILE) - only
  DELETE-absorbed and OBSOLETE skip - instead of auto-skipping when a content diff found no
  translatable token: the `.pot`/`.po` tooling changes across a major series regardless of whether a
  module's own strings did. `odoo-forward-port` splits the decision from the dispatch: 8e now
  COMPUTES and records two decidable conditions on the module's `merge-log.md` row (an 8-signal
  trigger over the already-materialized commit dumps, biased toward a HIT since a false negative
  ships a broken catalog and a false positive only costs one no-op reconcile; and
  `installable_false == no`, the same field forward-port's manifest-grounding fix already
  standardized on), and a new P9.5 DISPATCHES `odoo-i18n` after the P9 instance exists - 8e used to
  dispatch inline before any instance existed, risking a redundant second provision since `odoo-i18n`
  hard-BLOCKs without one. Six enumerated escapes, each recorded in `install-test.md` /
  `merge-log.md`, none silent. The mandate is NOT provisioning-free: each reconcile pass needs a
  fresh DB even when the P5/P9 server lease is reused.
- `odoo-ai-agents` - the plugin README's forward-port pipeline diagram and phase table now document
  the new P9.5 i18n-reconcile phase, and the P8/8e wording is corrected to match (8e COMPUTES the
  `i18n_due` signal; the `odoo-i18n` dispatch itself happens at P9.5) - the same earlier commit that
  added P9.5 to SKILL.md correctly updated the sibling modules-upgrade pipeline's README section but
  left forward-port's stale. A separate, older "12-phase" vs "13-phase" phase-count inconsistency
  in the README's top-of-file summary, found during the same sweep, is also reconciled. A new test,
  `tests/test_readme_phase_parity.py`, extracts each pipeline's phase anchors straight from its
  SKILL.md and asserts the README's matching section (both the mermaid diagram and the phase table)
  documents exactly that same set, so this class of drift cannot recur silently.
- `odoo-ai-agents` - `concurrency-guard.md`'s OSM pin-race section is renamed "OSM session-pin
  race" (covering both `set_active_version` and `set_active_profile`, per an earlier widening).
  Nine pointers left dangling by that earlier rename (a mix of quoted-no-keyword, bare-no-`.md`,
  and reversed-word-order phrasings, one of them in `docs/` where the old guard never looked) are
  corrected to the current name, along with two local section headings that had drifted to a
  stale term. The pointer guard in `tests/test_agent_facing_guidance.py` recognised only one
  syntactic shape and skipped `docs/` entirely - both defects are why the nine survived unnoticed.
  It now scans every markdown file in the plugin and recognises a stale reference regardless of
  phrasing or filename proximity, and reads the heading text dynamically so a future rename
  cannot silently leave pointers behind again.
- `odoo-ai-agents` - the same section's scope claim was itself wrong: it said the
  `set_active_version` / `set_active_profile` pins are scoped to the API key alone, so two
  independent sessions sharing a key would clobber each other - the server actually shares each
  pin per `(api_key_id, mcp_session_id)`, i.e. per MCP session; two independent sessions never
  interfere, and the real hazard is multiple actors (a parent plus any subagent it dispatches)
  sharing ONE session, confirmed empirically. Corrected the claim, reworded the `'auto'` ban's
  rationale to the decidable one (an agent can never prove at call time that it is its session's
  only actor), stated plainly that the ban is a policy stricter than the server's own contract
  (the server itself permits a single-actor session to reuse `'auto'` per ADR-0029), and noted the
  `set_active_profile` clobber is authz-safe (narrowing-only, fail-closed - it can only narrow a
  view, never widen or leak). `generator/server-surface.json`'s descriptions for both tools are
  corrected to state the same per-session scope (first sentence unchanged, so `make gen` produces
  no diff), and a new test binds the section's scope claim to that SSOT so the two cannot drift
  apart again.
- `odoo-ai-agents` - the instance-identity attach guard's `_identity_token` (`50-instance-spinup.sh`)
  hashed its addons_path argument RAW: the same PR's `instances_io.py` `_emit` unification from
  colon- to comma-joined addons_path (see above) silently changed every recorded token's input
  format too, so a machine that had already spun up an instance under the pre-upgrade checkout would
  see a false `COLLISION` on its next "already up" check for a real, unchanged, 2+-entry addons_path.
  `_identity_token` now canonicalizes its input (via `resolve_instances.sh`'s
  `_addons_path_to_array`) before hashing, so the same real addons_path always hashes to the same
  token regardless of which separator produced the string - this class of regression cannot recur. A
  new `_identity_token_legacy` reproduces the pre-fix raw-hash behavior, and `_identity_ok` now
  accepts either token, so a marker already on disk from before this fix is still recognised as the
  same instance instead of a false collision.
- `odoo-ai-agents` - `upg-phase-detail.md`'s P0 step (2) `profile_inspect` call referenced
  `<target_version>`, a variable step (4) - several steps later - is the first to bind; the earlier
  'auto'-sentinel-ban sweep mechanically substituted every `odoo_version='auto'` with a
  concrete-version placeholder without checking whether that variable was actually in scope at each
  call site. Fixed to reference `<inferred_series>`, the series step (1) already binds one line
  above. Every other placeholder the sweep introduced (44 occurrences across 14 files) was checked
  and confirmed resolvable at its point of use.
- `odoo-ai-agents` - the `SELF_PROVISION: worktree-addons` per-module worktree-addons carve-out field
  is load-bearing in `odoo-coder.md`'s own dispatch logic but was undeclared in
  `snippets/dispatch-brief.md` (the caller-side dispatch-brief SSOT) and unvalidated by
  `odoo-coder.md`'s own `## Brief self-check` (copied from that SSOT's SPAWNER template) - a caller
  reading only the SSOT would not know to emit the field, and a brief malformed by carrying both
  `INSTANCE_HANDLE` and `SELF_PROVISION: worktree-addons` would silently take the wrong branch
  instead of being caught. Both the SSOT and `odoo-coder.md` now declare/validate the field with the
  identical token.
- `odoo-ai-agents` - Convention 0 (`snippets/upg-conventions.md`) was declared but never actually
  reachable at the moment a real P4 dispatch fires: the only pointer to it lived in `SKILL.md`'s
  P2-phase aside, two phases upstream of the concrete `upg-phase-detail.md` P4 dispatch-brief
  template a coder actually receives, so a brief built strictly from that template never named the
  convention or the coder-disposition marker string (`upg-conventions.md`) the backend/frontend
  coder's own selector keys on - Convention 0(c)'s vendor-currency bias could never fire. The file's
  own gating banner also blanket-gated "the rules below" to Viindoo Standard/Internal profiles while
  a later line claimed Conv-0/3/4 were core and reachable via a "version INDEX By-task table" that
  does not carry Convention 0 for any profile. Fixed: the P4 brief template now cites Convention 0
  by literal path (satisfying both the citation and the disposition-selector marker in one field)
  and wires its vendor-currency pass as an actionable instruction step; the gating banner now scopes
  the Viindoo-only gate to Conventions 1-2 explicitly and states the real, already-unconditional
  reachability route for Convention 0 instead of the dead INDEX-table claim. Also fixed: P5's
  create-instance dispatch never named the addons path P5.7 depends on ("its addons path MUST cover
  WORKTREE_PATH") - it now passes `WORKTREE_PATH: <path>/upg-integration`, reusing the existing
  `odoo-instance` WORKTREE_PATH field and its `--addons-path-override` substitution mechanism (no
  second, bespoke mechanism introduced).
- `odoo-ai-agents` - a second PR #189 runtime review found the i18n mandate self-contradictory and
  two of its escapes unusable, plus a forward-port verify phase that could go GREEN against
  un-adapted code. `snippets/i18n-mandate-contract.md` (escape E3: "record + proceed") and
  `skills/odoo-i18n/SKILL.md`'s own gate ("any of three inputs missing, incl. TARGET LANGUAGES,
  falls back to a standalone STOP") gave opposite instructions for the same no-language case, and
  the SAME skill's own P0 tier text separately said the caller "MUST pass explicit TARGET
  LANGUAGES" - self-contradictory on top of the cross-file one. Resolved in one direction: a
  MANDATED invocation never opens a fresh interactive STOP for ANY reason. Missing WORKTREE_PATH or
  INSTANCE_HANDLE/SELF_PROVISION (the two hard preconditions) is a caller-contract violation that
  returns `status: BLOCKED` to the caller's own gate; TARGET LANGUAGES is best-effort only -
  `odoo-i18n`'s own P0 tiers 2-4 (registry / `.po`-filename inference / live instance query) still
  run against whatever the caller could NOT supply, and only once all four tiers are empty does
  escape E3 fire (record + proceed, translate nothing, never stop) - closing both the deadlock risk
  and the "silently skip a resolvable language" risk. Escape E2 ("no `i18n/` dir + zero
  translatable-delta signals") was unreachable for `odoo-modules-upgrade` because its only trigger
  table was headed "forward-port condition 1 only" and read a forward-port-only artifact path; the
  table now names a modules-upgrade scan target too (the module's own P4 adapt diff), and a new
  "Catalog-presence check" section defines - ONCE, mechanically - what "ships no `i18n/` directory"
  means (a `WORKTREE_PATH` disk read, never OSM, which does not index `.po`/`.pot` at all) so both
  flows evaluate E2 identically instead of guessing. Forward-port's P9 (RED-then-GREEN verify) named
  `WORKTREE_PATH` nowhere in the whole skill - only P9.5 (i18n) did, on the unbacked assumption that
  P9's instance already covered it - so P9 could go GREEN against the principal checkout instead of
  the adapted `fp-integration` worktree with no error raised (the SAME defect class `3d9928e`
  already fixed for `odoo-git-rebase`/`odoo-coding`/`odoo-coder`/`worker-brief`; forward-port was
  simply absent from that commit). P9 now passes `WORKTREE_PATH: <path>/fp-integration` to
  `odoo-instance` and re-roots the addons path before any verify command, making P9.5's addons-path
  claim - and the i18n mandate's stated dependency on it - actually true; this also closes a
  regression-hunt DEGRADES where P9.5 could reintroduce a per-invocation STOP for a module gaining
  its first-ever translatable string (zero source-side `.po` files to infer a language from) - it
  now omits TARGET LANGUAGES in that case and defers to `odoo-i18n`'s own tiers/E3. Finally,
  `fp-triage-table.md` Table 1's P0 short-circuit gate instructed reading a `manifest_path`
  described as "the value P2 resolved" - P2 runs strictly after P0, so this was unexecutable at the
  point it governs (confirmed via `git show ca80dce`, which replaced a self-contained, P0-executable
  check with this forward reference). Table 1 now cites the disk-read Discriminator
  `fp-installable-false.md` already defines, executable at P0 with no OSM claim; Table 2 (which
  governs P8, after P2) is untouched. 23 new tests across `tests/test_i18n_mandate_reconciliation.py`
  (new) and `tests/test_forward_port_hardening.py`, each proven red against the pre-fix text.
- `odoo-ai-agents` - a third PR #189 runtime review found that earlier fixes in this same PR left
  surviving siblings of the exact claims they removed, in files the fixing commits never touched,
  because three of the PR's own guard tests were scoped to the shape of the instance just fixed
  rather than the whole claim class. The "worktree already carries the dependency, so cross-wave
  addons-path resolution is structurally solved/impossible" conflation - the same one `3d9928e`
  rewrote out of `wave-integration.md` Example 3 - survived in `snippets/module-coordination-ledger.md`
  (both its scope note and decision-table case 4), `skills/run-harness/SKILL.md`'s own
  fork-module-worktrees step, and `skills/odoo-intake/references/plan-mode-schema.md`'s Block 2W edge
  description; all four sites now state the corrected relationship (the worktree CONTAINS the
  dependency's source by git-fork construction, but reaching the addons-path is a POLICY step -
  `WORKTREE_PATH` + `SELF_PROVISION: worktree-addons`, set by `odoo-coding` on every such dispatch -
  not a structural guarantee of the fork itself). `agents/odoo-doc-scoper.md`'s Hard-constraints
  section still framed `module_inspect`/`describe_module` as a usable fallback for an "ambiguous"
  `installable` state, a case Step 2's disk-read rule (two paragraphs earlier in the same file) never
  leaves open - the same OSM-does-not-carry-`installable` fact this PR established elsewhere
  (`ca80dce`), phrased differently enough to survive that commit's full-repo grep.
  `skills/odoo-intake/references/maintainers.md` still said "the 4 wave-batch topologies" after the
  enum grew to 5. `snippets/test-execution-handoff.md` and `agents/odoo-backend-coder.md` (two sites)
  still stated the pre-carve-out absolute ("a forwarded `INSTANCE_HANDLE` always wins, full stop")
  with no mention of the `SELF_PROVISION: worktree-addons` carve-out `test-execution-handoff.md`'s own
  named consumer `odoo-coder`/`odoo-backend-coder` is authorized to use, and
  `odoo-backend-coder.md`'s bounded `/test_lint` self-provision recipe omitted `WORKTREE_PATH` - the
  same worktree-correctness defect class `3d9928e` fixed at the sibling `odoo-coder.md` call site,
  left open here (net zero line delta on this always-loaded file: both edits lengthen existing lines,
  add none). Three guards are widened from the exact shape they were scoped to, to the whole class:
  the addons-path-structurally-solved guard now scans every file in the plugin for a 5-pattern family
  (was: one literal phrase in one file; pre-fix finding count against the whole tree: 5, across the 3
  files above); the OSM-resolves-`installable` guard now scans every markdown file in the plugin for a
  bare tool-name mention (not just call syntax) co-occurring with `installable` outside an explicit
  negation, chunked by markdown block/fence/sentence boundary to avoid both known false-positive
  shapes (was: forward-port files only, call-syntax only; pre-fix count: 1); the topology count-word
  guard now scans the whole plugin and accepts a digit token with up to 3 filler words before
  "topolog" (was: two hardcoded files, spelled-out number words only; pre-fix count: 1). 4 new/widened
  guard tests added, each proven red against the pre-fix text before being fixed green.
- `odoo-ai-agents` - a fourth PR #189 runtime review found the batch's remaining fixed-but-wrong
  claims. `odoo-visual-regression/SKILL.md`'s standalone `<slug>` derivation had no anti-collision
  component - two concurrent runs sharing the identical comparison intent still derived the
  identical slug and collided on `<ISOLATE_DIR>/visual/current/<slug>/`, the exact collision the
  PR's `702dabf` claimed to have closed. It now mints
  `<intent-slug>-<YYYYMMDD>-<4 random chars>`, reusing the SAME suffix mechanism
  `odoo-intake/references/phase-p-run-dag.md:43` already uses for its run id, rather than inventing a
  second one; the sibling `visual/qa/<slug>/`, `visual/debug/<slug>/`, and `visual/screenshots/<slug>/`
  subpaths share the same underlying weakness (no anti-collision suffix in their own slug generation)
  but are NOT fixed here - their own "generate one slug" instructions have no derivation algorithm at
  all to extend with a matching one-line suffix, so they are recorded, not patched, in this change.
  The comparison-set retention rule fired only "after the Round-4 verdict is recorded," leaking a
  failed/abandoned/interrupted run's directory forever; it now triggers before ANY terminal status
  (DONE/BLOCKED/NEEDS_CONTEXT/NEEDS_NEXT alike), backstopped by a 24h-TTL orphan sweep the next run
  performs at its own Round 0 for the crash case no terminal-status prose can reach. The
  `scouting-persistence-contract.md` staleness check told the reader to compare against "the
  recorded target ref," but the four-field `findings.md` schema it names had no ref field at all -
  the branch was unexecutable; the schema now carries a `target_ref:` header line (outside the
  capped finding-line count, so the declared 20-line/200-char cap is unaffected), and
  `odoo-intake/SKILL.md`'s writer and reader both name it. `odoo-modules-upgrade`'s Convention 0(c)
  told the agent to record a `vendor_api_checked:` value with one of six enumerated forms, but no
  P2/P4/P5 output schema reserved a field for it; `absorption/<module>.md`'s P2 output FORMAT now
  reserves the slot, and the P4 dispatch brief's step 0c (the actual write instruction) names the
  same field and file. Verified `agents/odoo-coder.md`'s "Brief self-check" already validates
  `SELF_PROVISION: worktree-addons` (landed earlier in this PR, `52225ad`) - no further action needed
  there. 14 new/widened guard tests added across 3 files (1 new file), each proven red against the
  pre-fix text (via a targeted stash of the source-only edits) before being fixed green.
- `odoo-ai-agents` - a fifth PR #189 runtime review (a read-only role-play as the executing
  run-harness agent) found three more pre-existing runtime-contract gaps in the between-wave
  integration loop. (1) The saga rollback (`skills/_shared/integration-loop.md`) was a literal
  `git reset --hard` of the run-integration branch - one of git-toolkit's 8 destructive
  human-confirm-gated ops - while `run-harness/SKILL.md` bills the entire between-wave advance as
  autonomous L1 drive-to-done with "NO per-wave stop" and no carve-out for the rollback, so a real
  mid-wave failure would BLOCK unexpectedly on a run the agent was told never stops. The rollback is
  now a worktree ABANDON + RE-FORK at the anchor SHA (never a live-tree `reset --hard`), with the
  reasoning stated inline: run-integration is a disposable, never-pushed, run-scoped branch, so
  nothing unique is discarded (the anchor SHA and every module's own commits stay reachable off
  their own branch) - the rollback therefore fires no destructive-confirm gate by construction, not
  by exemption, keeping the between-wave advance genuinely autonomous. No `git-toolkit/**` file was
  touched. (2) `wave-integration.md`'s `independent` topology was labeled "(all parallel)" /
  "Maximum parallelism", but the between-wave loop it describes dispatches modules SEQUENTIALLY (one
  blocking `Skill("odoo-coding", ...)` call at a time) - an identical "built in parallel" claim was
  also found in `plan-mode-schema.md`'s Block 2 template and worked example (a differently-shaped
  sibling of the same defect). Both are fixed: the label now states plainly what `independent` DOES
  mean (module build ORDER is unconstrained) versus what it does NOT mean (concurrent dispatch -
  only the intra-module work-item fan-out inside `odoo-coder` is real concurrency). (3)
  `topology: single`'s "already-provisioned JOB-tier integration worktree" was never created by a
  named step - `run-harness/SKILL.md`'s "Run start" only forked a branch, unlike sibling skills
  (`odoo-modules-upgrade`, `odoo-forward-port`) which each spell out an explicit
  "Create the JOB-tier integration worktree: invoke the `git-toolkit:git-ops` skill ... to add a
  worktree" step; Run start now carries the same explicit step, and `wave-integration.md` § Single
  points back at it. 11 new guard tests added (1 new file), each proven red against the pre-fix text
  (via a targeted stash of the source-only edits) before being fixed green.
- `odoo-ai-agents` - three more pre-existing runtime-contract gaps closed. (1) The run-scoped
  `visual/qa/<slug>/`, `visual/debug/<slug>/`, and `visual/screenshots/<slug>/` sibling subpaths
  (unlike `visual/current/<slug>/`, fixed earlier in this PR) had no collision-proof slug-derivation
  rule - `odoo-ui-review` had no slug instruction at all - so two concurrent same-intent runs could
  mint the identical slug and overwrite each other's evidence. New
  `snippets/visual-evidence-lifecycle-contract.md` states the
  `<intent-slug>-<YYYYMMDD>-<4 random chars>` derivation once (the same mechanism
  `phase-p-run-dag.md:43` and `odoo-visual-regression` already use); `odoo-acceptance`, `odoo-debug`,
  and `odoo-ui-review` (plus `odoo-ui-reviewer`) now cite it instead of restating or omitting the
  rule. (2) `ui-debug-session.workflow.yaml` promised each phase writes state so a multi-hour
  session can resume, but the `inspect` phase diagnosed from conversation context and never read
  back the `collect-symptom`/`reproduce` phases' own persisted artifacts - a session resumed in a
  fresh context would silently diagnose from nothing. `collect-symptom` now names its artifact
  explicitly (`.odoo-ai/debug/<slug>-symptom.md`) and `inspect`'s `nl_trigger` now instructs an
  explicit read-back of both prior artifacts from disk before diagnosing, making the resume promise
  true. (3) Neither state tier had any garbage collection - `visual/qa/`, `visual/debug/`, and
  `visual/screenshots/` evidence is deliberately RETAINED past its own run (it is the cited evidence
  behind a verdict/diagnosis/review) but nothing ever swept it, leaking one directory per run
  forever. `visual-evidence-lifecycle-contract.md` Clause 2 adds a 30-day (43200-minute) orphan
  sweep each owning skill runs at its own Phase/Round 0, BEFORE minting its own slug, scoped only to
  ISOLATE run-scoped evidence (never a SHARE reusable cache or a committed module deliverable) -
  the ordering and the mtime bound together mean the sweep can never touch a concurrent run's live
  directory. 12 new guard tests added (3 new files), each proven red against the pre-fix text before
  being fixed green.
- `odoo-ai-agents` - the prior GC fix covered only three `visual/` evidence subpaths; the state
  root's garbage-collection gap was repo-wide. `visual-evidence-lifecycle-contract.md` gains a
  Clause 3 that enumerates and classifies every Tier-2 ISOLATE subpath in
  `state-root-resolution.md`'s own table (exhaustive, cross-checked by a new structural test):
  eligible subpaths reuse one of the two existing bounds (a 24h crash-backstop when a subpath
  ALREADY self-deletes at its own terminal status - `wave/<slug>/`, `visual/<run_id>/<module>_staging/`
  - or a 30-day deliberate-retention bound otherwise); `recon/<slug>-<date>/` is excluded because a
  competing, already-tested contract (`scouting-persistence-contract.md`) already states "never
  delete" for it; `run-<id>.json` is excluded because it can legitimately sit untouched for an
  unbounded period while a run is merely paused at a human gate, not abandoned - mtime is not a
  reliable liveness signal there, so sweeping it risks destroying a still-resumable run's
  blackboard, a known gap recorded rather than papered over; `brainstorm/state.json` is marked
  not-applicable (a singleton file, not a per-run accumulating path); the SHARE tier is explicitly
  declared out of scope by design (a reusable cache's whole value is surviving across runs - a
  staleness check belongs to that cache's own contract, never a TTL delete here). `worklog/` and
  the 13 workflow `output_dir` trees are swept ONCE each, at the shared chokepoint every consumer
  already goes through (`worklog-contract.md`, `workflow-chaining/SKILL.md` Phase 0) rather than at
  every individual consumer; the nine remaining individually-owned subpaths
  (`git-rebase/`, `forward-port/`, `modules-upgrade/`, `coding/`, `reviews/`, `pr-monitoring/`,
  `i18n/`, `visual/videos/`, and `visual/<run_id>/<module>_staging/`) each gained their own sweep at
  their owning skill's Phase/Round 0, citing Clause 3 rather than restating it. Caught during
  implementation: a naive sweep of `visual/`'s own top level would have deleted the sibling
  `current/`/`qa/`/`debug/`/`screenshots/`/`videos/`/`baselines/`/`doc/` trees wholesale the moment
  their own directory mtime went stale - `odoo-doc-illustration`'s crash-backstop now explicitly
  excludes all seven by name so only an actual abandoned `<run_id>/` directory can match. 10 new
  guard tests added (1 new file), including a structural cross-file consistency check that reddens
  if a future ISOLATE subpath is added without a corresponding Clause 3 classification.
- `odoo-ai-agents` - closed the remaining 13-entry `WORKTREE_PATH` shrink-only allowlist in
  `test_dispatch_brief.py` (now empty): `odoo-icon-designer`/`odoo-icon-design`,
  `odoo-marketing-writer`/`odoo-user-doc-writer`/`odoo-doc-illustration`, `odoo-data-migration`,
  `odoo-test-writing`, and `odoo-onboarding` now receive an explicit `WORKTREE_PATH` from their
  dispatcher instead of inferring their write location from ambient cwd; `odoo-doc-illustration`
  also stops truncating its `INSTANCE_HANDLE` to `<db>:<port>` and forwards `addons_path` as
  `ADDONS_PATH` so `odoo-marketing-writer`/`odoo-user-doc-writer` can run the Addons coverage
  assertion (`instance-handle-contract.md`) before capturing. `odoo-installable-prober` and
  `odoo-qa-suite` needed no `WORKTREE_PATH` field (P2 predates worktree creation; the phase writes
  only a state-root test-case table, never the executable test files) and gained a citation instead;
  three more (`odoo-feature-cataloger`, `odoo-planner`, `odoo-doc-feature-map`) were frontmatter
  false-positives that write only under the state root and needed no change at all - each closed
  with a cited reason rather than a silent retention.
- `odoo-ai-agents` - `odoo-forward-port`'s P9 reference detail (`fp-phase-detail.md`) no longer
  mixes raw `allocator.py`/`odoo-bin` shell with the SKILL.md instruction to delegate to
  `odoo-instance`. The raw acquire/install/release recipe - and the sibling copy in
  `fp-merge-absorption.md`'s per-batch verify protocol, which both SKILL.md and fp-phase-detail.md
  point to as the "full protocol" - is replaced with the same `odoo-instance` dispatch-brief
  mechanism the sibling `odoo-modules-upgrade`/`odoo-git-rebase` pipelines already use, so an agent
  can no longer read two contradictory mechanisms for the same phase; only `odoo-instance-ops` (and
  the instance-touching HARD LEAVES named in `instance-handle-contract.md`) may call the allocator
  or `odoo-bin` directly. The P9 `WORKTREE_PATH` re-root added earlier in this PR now lands
  directly on the actual dispatch brief instead of sitting above dead raw-shell text that ignored
  it.
- `odoo-ai-agents` - `scripts/lib/resolve_project_dir.sh`'s `ODOO_AI_PROJECT_DIR`/
  `ODOO_AI_WORKTREE_DIR` override handling now strips ALL trailing slashes (matching `paths.py`'s
  `.rstrip("/")`), not just one (`${VAR%/}`) - an override ending in a doubled or tripled trailing
  slash previously resolved to a DIFFERENT state directory in the shell vs the Python resolver, and
  an override that was only slashes (e.g. `/`) crashed the shell path (`mkdir -p ''`) instead of
  canonicalizing to `/` like the Python side already did. New table-driven parity tests in
  `test_project_dir_resolution.py` cover none/single/double/triple trailing slashes and the
  all-slashes case for both override variables.
- `odoo-ai-agents` - replaced four substring assertions across `tests/`
  (`test_run_harness_wave_hardrules.py`, `test_worktree_graph.py`,
  `test_coder_coordinator_topology.py`, `test_spawner_completion_contract.py`) that named a
  cardinality rule ("exactly one PR", "one odoo-coder per module", "exactly one level") without
  protecting it - each was equally satisfied by policy-INVERTING prose (e.g. "one PR per wave",
  "more than one odoo-coder per module", "more than one level") because the checked phrase was a
  literal substring of its own inversion. Each now pairs a positive regex anchored on the actual
  cardinality claim with an explicit rejection of the known inversion phrase.
- `odoo-ai-agents` - `README.md`'s "Per-persona quick-start guides live in `docs/personas/`" read as
  a claim that all 9 persona buckets `odoo-intake` routes to have a guide there; only 5 do
  (`docs/personas/` is never Read by any skill/agent/snippet/command/workflow/hook at runtime -
  confirmed a curated, human-facing subset, not a routing dependency). Reworded to state it is a
  subset and point at `docs/setup.md`'s already-accurate enumeration. `tests/
  test_persona_docs_consistency.py` gains a structural divergence guard (`PERSONA_DOC_DOMAIN`, an
  explicit doc-name -> router-domain map): a persona doc added/removed without updating the map, a
  half-authored language pair, or a mapped domain the router (`workflows/_schema.md`'s 9-value
  `domain` enum) no longer recognizes now fails 3 new tests instead of drifting silently. The 4
  existing dev.md/dev.vi.md-only SSOT-consistency tests (enumerated-identifier survival, safety-clause
  survival, structural-parity, tool-still-exists) are widened to run over every persona pair, not
  just dev - 0 additional findings today (the other 4 personas use a bare-name tool-listing format
  the row scan does not match yet), but no longer blind to the same drift if they adopt it later.
- `odoo-ai-agents` - closed a second, previously-unfixed instance of the shell/Python trailing-slash
  divergence: `_home()` (`scripts/lib/paths.py`, `scripts/lib/allocator.py`) did not strip ANY
  trailing slash from `$ODOO_AI_HOME` before joining it with `projects/<repo-key>`, while
  `resolve_project_dir.sh`'s `_project_dir_home` stripped exactly one (`${ODOO_AI_HOME%/}`, then the
  caller's own `${home%/}` cancelled a second one) - measured, a bare `$ODOO_AI_HOME` (no explicit
  override) ending in a doubled or tripled trailing slash resolved to a DIFFERENT SHARE/ISOLATE
  directory string in the shell vs the Python resolver. `resolve_instances.sh`'s
  `_odoo_ai_global_instances`/`_odoo_ai_runtime_dir` had the matching single-strip gap (coincidentally
  non-diverging today only because of how they append the `instances.toml`/`runtime` suffix). All
  four call sites now fully normalise trailing slashes (all-slashes falls back to `/`), matching the
  override-handling fix already shipped. New table-driven parity tests in
  `test_project_dir_resolution.py` (`test_odoo_ai_home_trailing_slashes_normalise_identically_share`/
  `_isolate`) extend the existing none/single/double/triple-slash suffix table to the bare
  `$ODOO_AI_HOME` root, not just the explicit-override case.
- `odoo-ai-agents` - `README.md`'s `### Skills (53)` section header had drifted from the
  top-of-file blurb, the `Skills` table's own 52 rows, and the actual `skills/*/SKILL.md` count
  (52) - `skills/_shared/` is a shared resource library with no `SKILL.md` of its own, not a
  skill, but the header counted it as one. Fixed the header to 52. This is the fifth hand-fixed
  count-drift instance in this PR (after two topology values and the forward-port phase set), so
  instead of a sixth one-off fix, a new guard (`tests/test_readme_inventory_counts.py`) computes
  every top-level plugin inventory count README.md states as a number - skills, agents, commands,
  declarative workflows, persona buckets - straight from the filesystem (or, for persona buckets,
  from the README's own enumerating table, since no independent on-disk registry exists) and fails
  naming the exact claimed-vs-computed mismatch.
- `odoo-ai-agents` - the README count-drift bug had already escaped past the README:
  `snippets/continuation-contract.md`'s own header comment stated "pasting the block into 31
  SKILL.md + 4 agent files" - the real counts were 50 and 21, off by roughly 2x and 5x. Separately,
  `snippets/gemini-gem-instructions.md`, `snippets/openai-gpt-instructions.md`, and
  `snippets/jetbrains-mcp-config.md` each hardcoded "31 tools + 9 MCP Resources" OUTSIDE their own
  `<!-- BEGIN/END GENERATED TOOLS -->` markers - numerically correct today, but a count `make gen`
  never touches, unlike the generated section a few hundred lines below it in the same files. All
  four now describe scope by what makes a file a member (grep the literal snippet path) or point at
  the file's own generated section / `generator/server-surface.json` instead of restating a count.
  A new guard, `tests/test_agent_facing_inventory_counts.py`, extends the README-only check to every
  snippet/skill/agent/command/workflow file across all plugins so this class cannot resurface there
  unnoticed again.
- `odoo-ai-agents` - the "OSM session-pin race" false-scope claim - pins scoped to the API key
  alone, not the calling agent or session, when the server actually shares each pin per
  `(api_key_id, mcp_session_id)`, i.e. per MCP session - that `e107561` corrected in
  `concurrency-guard.md` had the SAME wrong wording surviving, unchanged, in 15 other files it
  never touched: 6 agents
  (`odoo-backend-debugger`, `odoo-instance-ops`, `odoo-intent-extractor`, `odoo-translator`,
  `odoo-ui-debugger`, `odoo-ui-reviewer`), 4 skill/reference files (`odoo-debug/SKILL.md`,
  `odoo-demo-recording/SKILL.md`, `odoo-visual-regression/SKILL.md`,
  `odoo-git-rebase`/`odoo-forward-port`'s `*-phase-detail.md`), 3 IDE snippets
  (`cursor-rules.md`, `gemini-gem-instructions.md`, `openai-gpt-instructions.md` - all hand-authored
  prose outside their `<!-- BEGIN/END GENERATED TOOLS -->` markers), and `docs/setup.md` plus BOTH
  `docs/personas/dev.md` and its Vietnamese mirror `dev.vi.md`. This is the SAME claim
  `CHANGELOG` already recorded fixing once before (#253, v2.6.0, "per API key" -> "per live MCP
  session") - it regressed a second time because every prior guard bound only the ONE file it was
  written against, not the claim itself. Most sites now POINT at
  `concurrency-guard.md`'s "OSM session-pin race" section instead of restating the scope (agent
  files shrank or held flat - no restatement grew); `docs/setup.md` and the two persona docs, whose
  audience is not Claude-Code-only, restate the correct `(api_key_id, mcp_session_id)` per-session
  scope instead of pointing at a Claude-plugin-internal file path. A new repo-wide guard,
  `tests/test_no_api_key_only_scope_claim_anywhere_in_repo` in
  `tests/test_agent_facing_guidance.py`, structurally matches the CLAIM (an "API key" token
  within a tight window of scope vocabulary - `per`/`scoped`/`keyed`/`alone`/`state`/`racy`/`pin`/
  Vietnamese `theo` - with no genuine session-scope proof, e.g. `mcp_session_id`/`MCP session`/
  `session-scoped`, within 300 characters either side) across every markdown file in the repo, not
  one file or one sentence, so this class cannot resurface unnoticed a third time. Proven red
  against the pre-fix tree first: 28 findings, one per site above (a table row or heading counts
  once per file it recurs in).

## [4.18.1] - 2026-07-28

### Fixed

- `odoo-ai-agents` - setup step `32-permissions-state-root` no longer emits a `Write(<path>)`
  permission rule; the `Edit(<path>)` rule it already writes covers every file-editing tool, Write
  included. Claude Code's file-permission layer matches path rules on `Edit(path)` ONLY, so the
  `Write(/$ODOO_AI_HOME/projects/**)` entry matched nothing while making the CLI warn at every
  launch ("Permission allow rule (`.claude/settings.json`): `Write(...)` is not matched by file
  permission checks - only `Edit(path)` rules are"). The warning was self-healing against the user:
  `hooks/ensure-state-root-permissions.sh` re-runs this step's `check` on every SessionStart, so
  deleting the offending entry by hand failed `check`, the hook re-applied it, and the warning came
  back on the next launch - the reported symptom being a hand-fix that "keeps reverting". The rule
  set drops from 5 to 4 (`Bash` x2 + `Read` + `Edit`); effective permission coverage is UNCHANGED,
  since `Edit(/$ODOO_AI_HOME/projects/**)` was already present and is the rule that actually binds.
  A regression test now fails the moment a `Write(` path rule reappears in the step's rule SSOT.
- `odoo-ai-agents` - `05-prereq-check.sh` (both the Python instance-list join and the bash `IFS`
  split) and `50-instance-spinup.sh`'s `IFS` split now use comma - the separator Odoo's own
  `--addons-path`/`addons_path` convention uses - instead of colon, so a 2+-entry addons_path
  resolves to its actual path list instead of being mis-split into bogus fragments.

## [4.18.0] - 2026-07-25

### Changed

- `odoo-ai-agents` - the advisory git-delegation reminder hook (`remind-delegate.sh`) no longer
  returns `permissionDecision: "allow"`; it now returns `"defer"` so the tool call falls through to
  normal permission evaluation while still attaching its reminder. The old value silently
  AUTO-APPROVED the exact git mutation the hook exists to discourage, defeating the repo's strongest
  stated boundary. BEHAVIOUR CHANGE: this INCREASES main-agent permission prompting mid-run - that
  is the correct behaviour (the hook was suppressing prompts it had no business suppressing). The
  new optional setup step below pre-allows the narrow state-root traffic that made up most of them.
- `odoo-ai-agents` - `odoo-planning` now calls `EnterPlanMode` AFTER both planners
  (`odoo-planner` + `odoo-doc-planner`) return and immediately before presenting the plan, instead
  of before dispatching them. Subagents inherit the caller's permission mode, so opening Plan Mode
  first blocked/prompted the planners' state-root writes on every run. The
  `planning-gate-contract.md` WHEN clause is amended accordingly: enter before the first
  git-TRACKED or otherwise irreversible effect and always before presenting, NOT before authoring a
  plan artifact that lives only under the state root. This reverses the timing half of a prior fix
  while preserving its other two invariants (exactly one enterer; no caller may pre-open). The three
  sibling orchestrators (`odoo-forward-port`, `odoo-git-rebase`, `odoo-modules-upgrade`) already used
  this shape and are unchanged.

### Added

- `odoo-ai-agents` - optional setup step `32-permissions-state-root` (and its SessionStart wrapper
  `ensure-state-root-permissions.sh`) that pre-allows exactly the narrow `~/.odoo-ai` state-root
  traffic executor agents need (the two `resolve_project_dir.sh` argument forms plus reads/writes
  under `projects/**`). It NEVER grants write access to `bin/`, `venvs/`, `node_tools/`,
  `setup-scripts/`, `runtime/`, or `instances.toml`, never writes `deny`/`ask`/
  `additionalDirectories`, and never touches `mcp__odoo-semantic` (owned by the connect command).
  It is honoured by `ODOO_AI_NO_AUTO_PERMS` and instructs a single restart, mirroring the browser
  permission step. Plugin-agent frontmatter cannot reduce prompting on its own: the build IGNORES
  `permissionMode`/`hooks`/`mcpServers` on plugin agents (contract docs corrected to say so).

### Fixed

- `odoo-ai-agents` - browser QA and debug evidence is no longer written into the executor's current
  working directory (where it created untracked files that were committed by accident).
  `odoo-qa-tester` and `odoo-ui-debugger` now write every screenshot/snapshot under
  `<ISOLATE_DIR>/visual/qa|debug/<slug>/` inside the `~/.odoo-ai` state root. Root cause was
  twofold: the capture instructions named no destination, and where they did the key was wrong - the
  chrome-devtools key is `filePath`, not `path`/`filename`, and its schema silently ignores unknown
  keys, so nothing was written and the agent improvised a cwd-relative name. `ISOLATE_DIR` is now
  threaded through all five dispatch paths; a three-bucket capture-destination rule keeps committed
  deliverables (`static/description/`, `doc/index.rst`) reachable only by an explicit copy; the
  refusal fallback fails closed (inline for chrome-devtools, BLOCK for playwright/pagecast).
- `odoo-ai-agents` - corrected the Odoo test base-class version windows (Fixes #177). `SavepointCase`
  exists v8-v16 (not "absent v8-v11"), had its class-level savepoint absorbed into `TransactionCase`
  at v15, and is REMOVED at v17 - so a surviving import on a v17+ target is BREAKING, not a warning.
  Adds the `TreeCase` (v11-v14), `HttpCaseCommon` (v14), `HttpSavepointCase` (v14-v16), and
  `Form`/`O2MForm` (v12+, relocated to `odoo/tests/form.py` at v17) windows. Retired the now-stale
  "distrust `test_base_classes`" directive: the OSM-server annotation bug it worked around was fixed
  upstream (`odoo-semantic-server#363`), and the tool is version-scoped and authoritative again. The
  facts now live once in `snippets/odoo-era-boundaries.md`; twelve inline restatements across skills
  and agents were replaced with cross-references.
- `odoo-ai-agents` - reconciled `odoo-planner`'s description, which claimed it "writes only the
  plan", against its own mandated worklog append, and removed a stale `plan_mode_active: true` on
  intake's single-module path that silently skipped the plan gate.

### Removed

- `odoo-ai-agents` - deleted a `SingleTransactionCase` deprecation warning that could never fire
  (the class is present and non-deprecated v8-v19), and the dead top-level `worklog/**` permission
  rules (the worklog lives under `projects/**` and is already covered).

## [4.17.1] - 2026-07-24

A zero-trust hardening sweep of the runtime instructions consumed by executor agents: 7 parallel
domain surveys, an independent adjudication pass, an adversarial solution review, and 4 post-change
reviews resolved 80+ verified defects across 100 files. Two of them change runtime behaviour - see
the first two Changed entries.

### Changed

- `odoo-ai-agents` - a multi-wave coding run now lands on ONE run-level `run-integration` branch:
  every wave cherry-picks onto it and AUTO-ADVANCES on a green cumulative close-gate, and the
  terminal `integrate` land-tail opens a SINGLE pull request once after the final wave. This
  replaces one squashed PR per wave, which produced N stacked PRs on unmerged bases and stopped for
  a human at every wave boundary. Hard rule 5 is reconciled accordingly: the branch push and PR
  open are part of drive-to-done, and the only L2 gate left in a coding run is the outward merge.
  There is still no auto-merge.
- `odoo-ai-agents` - browser exclusivity is now **one driver per MCP family** rather than a global
  single-flight. The previous rationale ("one shared Chromium regardless of family") was factually
  wrong: the six registered families are distinct processes with isolated profiles. Same-family
  exclusivity is retained; cross-family concurrency is bounded by the `concurrency-guard.md` pool
  cap plus an explicit RAM guardrail, since nothing actually enforces a browser RAM budget
  (`resource_limits.sh` caps `odoo-bin` only, not browsers).
- `odoo-ai-agents` - any DYNAMIC (unplanned) run node now gates at L2, not only source-writing
  ones; the static-node tie-break is the lowest node id.

### Fixed

- `odoo-ai-agents` - version boundaries re-grounded against the Odoo Semantic index (v8-v19):
  `patch()` is 3-arg at **v15/v16** and 2-arg only from **v17** - previously asserted as v16 in
  several files, which put the frontend coder and the code reviewer in direct conflict inside the
  same coding loop; `odoo.define()`, `web.Widget` and `AbstractField` are **not** removed at v16
  (loadable through v17, absent from the index by v18); `t-out` is v15+; the manifest `assets` dict
  is v15+; Hoot is v18+ and QUnit v17 and below; `check_access(operation)`.
- `odoo-ai-agents` - removed hardcoded vault folder paths from the sales skills in favour of an
  optional env-rooted, layout-agnostic read, and extended the pre-commit hook plus the
  confidentiality-scan CI job so that convention cannot return to a public repo.
- `odoo-ai-agents` - corrected the run-harness orchestration registry entry that still described
  the superseded per-wave landing model, and regenerated the orchestration map from it.
- `odoo-ai-agents` - collapsed facts that had drifted across files to one definition plus
  cross-references: the doc language resolver, the Med-tier acceptance depth, the browser pool cap,
  the MCP tool/resource counts in the IDE snippets, and the skill count in the Codex manifest.
- `odoo-ai-agents` - contract clarifications for executor agents: `WORKTREE_PATH` is load-bearing
  with no safe default, the coordination ledger root points at its SSOT instead of an inline git
  call, a stray `gate_tier` in a continuation block is now `risk_level`, `odoo-gap-analysis` routes
  buildable-but-trivial work onward instead of reporting DONE, and `odoo-acceptance` gains a
  bounded UNVERIFIED path distinct from its FAIL loop.
- `odoo-ai-agents` - guard tests retargeted to assert the new contracts rather than the old
  wording: the resource-teardown fingerprints now pin the per-family rule and go red if it is
  reverted, the agent-body convention test proves its own predicate can fail, and the wave-gate
  tests were tightened.

## [4.17.0] - 2026-07-21

### Added

- `odoo-ai-agents` - agent-role SSOT: every agent now declares a `leaf` or `coordinator` role in
  `skill_tool_deps.json`, backing a strict lint that fails an agent missing a role or missing its
  never-spawn self-declaration; a new advisory (non-blocking) leaf-guard nudge fires when a
  dispatched leaf reaches for `Agent`, a git-mutating `Bash` call, or `Skill(git-ops)`.
- `odoo-ai-agents` - `snippets/odoo-era-boundaries.md`, a new SSOT for Odoo version-era boundaries
  (legacy vs OWL-2 frontend, the `owl` 2.x library package rollout, the Hoot test framework, and
  the `SavepointCase` absorption point), consumed by the coding-guidelines index, the
  `odoo-coder`/architect read-before-write steps, forward-port, deprecation-audit, test-writing,
  risk-overview, and the UI-review era-detection step. A v8-v13 request now falls back to the
  14.0 baseline plus an OSM lookup at the call site instead of getting no guidance at all.
- The generator's spawn-truth and workflow lints - agent-role coverage, orchestrator-nl spawn
  detection, auto-skip-needs-`when:`, no-haiku-feature-verdict - and `check_workflows.py` are now
  enforced in CI (`make validate` runs both `--strict`; a dedicated workflows-check CI job was
  added), closing the gap where these checks existed but were warn-first or not run in CI at all.

### Changed

- `odoo-ai-agents` - corrected the `SavepointCase` era boundary to **v15** (`TransactionCase`
  absorbs the class-level savepoint there, not v16 as several docs previously stated) and the
  `owl` 2.x library package boundary to **v16**, across forward-port, deprecation-audit,
  test-writing, intent-extractor, the upgrade classification table, and risk-overview - all now
  citing the era-boundaries SSOT.
- `odoo-doc-illustration` now defaults the App Store landing layer to `TONE=marketing`, so a bare
  run pre-fetches marketing copy/catalog instead of hard-blocking on the marketing writer;
  `odoo-doc-walkthrough`'s scenario-capture mode gains the same walkthrough pre-fetch.
- `odoo-ai-agents` - reconciled producer/consumer handoff contracts across the upgrade, coding,
  and doc pipelines: `odoo-diff-comparator` now emits a per-module verdict (including `MIXED`)
  plus `whole_module_absorbed`/`absorbing_core_feature` flags, and `odoo-modules-upgrade` gates on
  that verdict instead of counting findings; `odoo-coder` now handles a `NEEDS_NEXT:
  odoo-instance` reply by self-provisioning inline and re-launching instead of stalling;
  per-module `doc_layer` now threads through `doc-plan.yaml` -> planner -> writer-launch (the
  run-level axis is the fallback, never the primary); dispatch briefs carry explicit
  `mode:`/`verify_mode:` keys.
- `odoo-ai-agents` - routing cleanup: duplicated natural-language triggers removed from
  `odoo-qa-suite`/`odoo-support-triage` (the owning workflows already carry them), several skills
  now name the `odoo-instance` skill front door instead of the raw `odoo-instance-ops` agent, and
  Out-of-Scope/handoff boundaries were corrected across forward-port, rebase, modules-upgrade,
  perf-audit, gap-analysis, and customization-inventory; command references in prose now carry a
  leading `/`.
- `git-toolkit` - the bounded-read allowlist is single-sourced in `git-delegation-decision.md`,
  with the `odoo-ai-agents` copy cross-referencing it instead of duplicating it; `bisect-run` is
  now classified as a reversible-write, distinct from the read-only `bisect-read`.
- `git-toolkit` - bumped to 0.6.0, formalizing this PR's git-toolkit changes.

### Fixed

- `odoo-ai-agents` - `detect-intent.sh` matched on unanchored substrings, so strings like
  "view-in-review" or "repo-in-report" could trip an unrelated domain bucket; matching is now
  word-boundary-anchored, and Odoo-specific hints are gated on an actual Odoo anchor.
- `odoo-ai-agents` - opt-in browser MCP families (playwright, pagecast, and their headed variants)
  were not auto-approved in-session because the permission matcher only recognized the
  fully-qualified tool name; it now also accepts the bare `mcp__<server>__` prefix.
- `odoo-ai-agents` - a conditional UI-review suggestion emitted via the deprecated
  `SUGGESTED_NEXT` field was silently dropped once a status block was present; it now goes
  through the fenced continuation `next:` array, which the parser actually reads.
- `odoo-ai-agents` - the `## MCP tools` generated-marker block was missing entirely from
  `odoo-i18n`, `odoo-qa-suite`, `odoo-test-writing`, and `odoo-icon-design`; the generator
  preflight now hard-fails when a registered, non-empty skill is missing the heading instead of
  leaving it silently unpopulated.
- `odoo-ai-agents` - `odoo-qa-suite` no longer claims, in its own body or the README, to launch
  the `odoo-test-writer` agent; it stays static/inline, matching actual behavior.
- `odoo-ai-agents` - dropped an orphan `budget.max_gate_l1_autopass` field from the
  workflow-harness schema documentation, and stale project-relative `.odoo-ai` narrative left
  over from the 4.16.0 state-root migration.
- `git-toolkit` - `github-operator` now hard-gates a merge to `main`/`master` on a green CI status
  instead of sourcing the gate from the nesting-protocol doc; `git-squash-push`'s human-confirm
  gate now sits before the destructive `reset --soft` step rather than only in front of the push.

## [4.16.0] - 2026-07-17

### Added

- Default `odoo-bin` memory + time caps on every scripted instance launch (init/update/test), version-general across Odoo v8-v19: a shell `ulimit -Sv` spine (the only guard that fires on v8-v11, where Odoo applies no RLIMIT_AS itself) plus `--limit-memory-hard` (which overrides Odoo's own 2.5 GiB default clamp on v12+). The cap defaults to `MemTotal x 0.5` floored at 4 GiB and is overridable via `ODOO_AI_LIMIT_MEMORY_HARD` (empty or `0` opts out). New `scripts/lib/resource_limits.sh` value resolver and `snippets/odoo-bin-resource-limits.md` policy SSOT; the long-running listener conf additionally carries `limit_memory_soft` + `limit_time_real`.
- Single namespaced `~/.odoo-ai/` state root with a two-axis model, replacing the per-project `./.odoo-ai/`: Tier-1 machine-global flat (lease registry, `instances.toml`, logs, `i18n.json`), Tier-2 SHARE-per-repo (`context.md`, designs, coordination, survey - converges across a repo's worktrees), and Tier-2 ISOLATE-per-worktree (run state, worklog, qa - distinct per worktree so the drive-to-done continuation hook's "one active run" invariant holds). New `scripts/lib/resolve_project_dir.sh` + `paths.py` resolver (shell/Python parity), `snippets/state-root-resolution.md` SSOT with the resolve-capture-substitute prose protocol and cross-worktree dispatch rule, and an idempotent, crash-safe SessionStart migration of any legacy project-local `.odoo-ai/`.

### Changed

- Every skill/agent/command now resolves its state paths through the resolve-capture-substitute protocol (resolve once via the resolver, substitute the captured absolute path) instead of a bare project-relative `.odoo-ai/` literal.
- Instance database names now carry a per-project discriminator (`odoo_<series>_<repo-key8>`), so two concurrent projects on the same Odoo series never share a database name in the machine-global catalog.

### Fixed

- Port-allocation boundary off-by-one: the allocator now reserves ALL catalog-declared ports when picking a pool, so a heavily loaded instance pool can no longer hand out the next instance's declared port to a concurrent session.
- Bootstrap-race where two never-migrated projects could both default to port 8069 and attach to the wrong Odoo server: fixed with eager catalog migration (distinct ports assigned up front) plus an instance-identity attach guard that fails closed rather than attaching to a foreign server.
- `--addons-path` was written colon-separated (PATH-style) into the allocator lease record; Odoo requires comma-separated addon directories, so the lease field is now comma-joined to match its sibling and Odoo's own expectation.

## [4.15.0] - 2026-07-17

### Added

- `odoo-ai-agents` - resource teardown before DONE: an execute-agent can no longer report DONE
  while a self-provisioned Odoo test instance or a browser page it opened is still alive, closing
  a RAM-leak source. The instance allocator now binds the server's process-group id (`server_pid`)
  onto the lease and launches the server under `setsid`, so release stops the whole process group
  (SIGTERM, then a bounded SIGKILL escalation) before dropping the database. Enforcement is two
  hooks: `enforce-teardown.sh` (SubagentStop) hard-blocks a DONE claim against a live
  self-provisioned lease and flags an open browser page as advisory, while `session-end-gc.sh`
  (SessionEnd) reclaims anything a crashed session left behind, with a 7200s TTL as the final
  backstop. The contract lives in one new SSOT, `snippets/resource-teardown-contract.md` (stages
  T0-T4), wired into the completion hub and every skill/agent that can open an instance or a
  browser page.

### Changed

- `odoo-ai-agents` - portability cleanup for the new resource-teardown eval assets: replaced
  machine-specific absolute paths with placeholders/module names so the eval set runs unmodified
  on any machine.

### Fixed

- `odoo-ai-agents` - the `test` verb no longer reports `TEST_RESULT=passed` when the run's only
  outcome was a SKIPPED test. It now counts skips, emits `TEST_SKIPPED`, lists the skipped test
  names in the findings file, and reports `TEST_RESULT=inconclusive` (`status:
  tests-inconclusive`) instead - a HOLD, not a pass. (#171)

## [4.14.0] - 2026-07-16

### Added

- `odoo-ai-agents` - deterministic instance readiness/completion detection (v8-v19): an `-i`/`-u` build keys off process exit plus a forced `Modules loaded.` completion marker (`--log-handler=<ns>.modules.loading:INFO`, `openerp` for v8-v9 / `odoo` for v10+) and a silent-skip failure-marker scan - exit 0 alone is not treated as proof of install; a listening instance detects readiness by a bounded HTTP poll of `/web/database/selector` (fallback `/web/login`), never by tailing a log left empty under `--log-level=warn`. The foreground and background (`wait-log`) completion checks share one SSOT marker set so they cannot diverge.

### Changed

- `git-toolkit` - bumped to 0.5.0, formalizing this PR's git-toolkit changes: `github-operator` inline PR-review fan-out recipe, and report-up-one-level (`git-pipeline-lead`/`git-operator`/`github-operator` report to the caller that dispatched them, never a hardcoded `main`).

## [4.13.0] - 2026-07-16

### Added

- `odoo-ai-agents` - `spawner-completion-contract.md` SSOT: a spawner that launches child agents
  blocks on a mechanical completion barrier, never reports DONE before its launched children
  finish, and reports up exactly one level to its launcher (`REPLY_TO`), never a hardcoded `main`.
- `odoo-ai-agents` - bounded architect peer reconciliation in `master-child-design-contract.md`:
  same-layer architects reconcile directly via lead-brokered `PEERS:` (2 round-trips), recording
  agreements in their own child TDD and escalating to the lead only on deadlock.
- `odoo-ai-agents` - instance `persist:` modes (`ephemeral` / `exclusive-running` / `shared-running`)
  with `run_id`-owned leases; an `exclusive-running` instance receives a unique allocator-issued
  port (never the shared `8069`) and the version-correct port flag resolved at runtime via OSM
  `cli_help` (v8-v19).

### Changed

- `odoo-ai-agents` - `odoo-code-review` PR mode now posts one inline comment per finding (every
  severity) with GitHub `suggestion` blocks via `git-toolkit:git-ops`, plus a separate verdict
  summary comment, instead of one consolidated comment.
- `odoo-ai-agents` - Plan Mode is entered by exactly one actor - the plan-authoring skill
  (`odoo-planning`), before it authors the plan; `odoo-intake` never enters Plan Mode.
- `git-toolkit` - `git-pipeline-lead`, `git-operator`, and `github-operator` report to the caller
  that dispatched them, never a hardcoded `main`, so a nested dispatch is not misdelivered.

### Fixed

- `odoo-ai-agents` - instance drop refuses a foreign or unowned-but-fresh lease without `--force`,
  preventing one session from dropping another session's live instance.

## [4.12.3] - 2026-07-14

## [4.12.2] - 2026-07-13

### Changed

- `odoo-ai-agents` - reinforce the domain-first framing across `odoo-backend-coder`,
  `odoo-code-reviewer`, and `odoo-solution-architect`: each now states explicitly that an Odoo
  change is typically a business-management problem, NOT a technical/engineering one (with
  engineering excluded from the owning-domain list). `odoo-modules-upgrade` P2 gains an explicit
  principle header - upgrading a module to a newer Odoo version is new-feature development, needing
  no backward compatibility with the prior version or the module itself, no migration script, and
  no version bump.

## [4.12.1] - 2026-07-11

## [4.12.0] - 2026-07-11

### Added

- `odoo-ai-agents` - `odoo-modules-upgrade` gains a MANDATORY P5.8 `odoo-acceptance` stage and
  `odoo-forward-port` gains a MANDATORY P12 `odoo-acceptance` stage - cluster-wide, narrow-escape
  only, so an upgrade or forward-port runs the same end-to-end acceptance rigor new-module
  development gets instead of stopping at install/test (upgrade) or verify-by-behavior
  (forward-port). Each stage computes its verify scope via `acceptance-scope.md` (the P1
  dependency graph for upgrades; OSM `impact_analysis` reverse-closure for forward-port), dispatches
  `odoo-acceptance` ONCE for the whole cluster/batch (never per module/commit), and its verdict - or
  the explicitly recorded narrow-escape - is presented alongside the human sign-off/merge decision
  so the upgrade or port is never marked DONE without it.

### Changed

- `odoo-ai-agents` - `odoo-intake` now ALWAYS delegates 3-block plan authoring to `odoo-planning`
  via the Skill tool, on both the Plan-Mode step and the trivial single-module `writes-files`
  path - intake never authors the plan inline. `odoo-planning` still emits the minimal
  `[code, review, integrate]` plan for a single-module change, so the trivial path stays lean; it
  is simply never hand-rolled by intake anymore.
- `git-toolkit` 0.3.1 -> 0.4.0 - every git agent gains the dispatch-brief `## Brief self-check` + N5/N6 delta
  via `git-nesting-protocol.md` (no cross-plugin dependency on `odoo-ai-agents`).

## [4.11.0] - 2026-07-11

### Added

- `odoo-ai-agents` - the agent dispatch-brief system: a caller-side `dispatch-brief.md` SSOT
  (10-field brief skeleton + role-family deltas) that every spawner skill now fills when composing
  a dispatch prompt, plus a graduated `## Brief self-check` (NEEDS_CONTEXT/BLOCKED) added to all 30
  agents so a leaf can push back on an incomplete brief instead of guessing.
- `odoo-ai-agents` - `odoo-code-reviewer` now self-escalates to `odoo-perf-audit` /
  `odoo-security-audit` / `odoo-deprecation-audit`, diff-scoped, when the reviewed diff crosses
  their trigger thresholds (access rules/controllers/raw SQL, high-volume model ops or a stored
  cross-relation `@api.depends`, or a deprecated-symbol count over threshold). Findings from the
  review and the escalated audits are merged via a new `review-severity-rubric.md`, with an
  ownership-transfer dedup rule so the same finding is never double-counted across the reviewer and
  an audit. The three audits gain an optional `SCOPE_FILES`/`CHANGED_SET` mode (default stays
  whole-module) so the diff-scoped escalation does not re-audit the whole module.

### Changed

- `git-toolkit` 0.3.0 -> 0.3.1 - neutral agent-launch terminology: prose no longer names one
  harness's spawn tool, using "launch an agent" / "agent-launch capability" instead, across
  `docs/architecture.md`, `skills/git-ops/SKILL.md`, `agents/git-operator.md`,
  `agents/git-pipeline-lead.md`, `snippets/git-model-tiers.md`, `snippets/git-nesting-protocol.md`.
  The two-level by-construction nesting rule is unchanged.

## [4.10.0] - 2026-07-10

### Fixed

- `odoo-ai-agents` - **dropping an Odoo instance database silently did nothing when Postgres was
  not on the ambient default port.** The database port is now threaded through `create`, `init`,
  `update`, `run-tests`, and `drop`, plus the `createdb` probe, and is carried in the instance
  registry, the lease record, and the instance handle. The port defaults to omitted - never a
  fabricated `5432` - so `PGPORT` and non-default clusters keep working. Unknown `--` flags are now
  rejected instead of silently swallowed, and every drop logs which cluster it actually hit and
  whether the database was removed or already absent. (#163)
- `odoo-ai-agents` - instance operations could not reliably locate the Odoo virtualenv and would
  fall back to guessing an interpreter. Setup now hard-gates a declared source-mode instance that
  has no working venv (opt out with `ODOO_AI_ALLOW_NO_VENV=1` for a loud warning instead), instance
  operations preflight the interpreter, and the resolution rules forbid using the system
  interpreter for anything that runs Odoo, its tests, or a migration.

### Added

- `odoo-ai-agents` - per-run ownership for Odoo instances. Each lease now records the owning run
  id, so a session can tell its own instances apart from another session's. Releasing a lease
  owned by a different run is refused unless forced; a leased database must be dropped through the
  ownership-checked release path, while a bare drop is reserved for unmanaged databases and is
  guarded by a new `assert-droppable` check. Lease tokens are redacted in listings by default
  (`--show-tokens` reveals them). The lease registry is stamped `schema_version: 2` and stays
  backward compatible with existing registries.
- `odoo-ai-agents` - a live task list is now created and maintained whenever execution of a
  multi-step plan begins, so progress is visible as work happens. It complements, and never
  replaces, the durable run state and the worklog.

### Changed

- `odoo-ai-agents` - the per-module coding coordinator (`odoo-coder`) now actively leads its
  workers: it tracks each work item, consumes every worker result, reacts to a worker blocked
  before integration within a bounded retry loop, then integrates, verifies, and commits.
- `odoo-ai-agents` - agent-facing instructions no longer name one harness's spawn tool; they say to
  launch an agent and let the runtime pick the mechanism.
- `odoo-ai-agents` - `odoo-coding` skill description optimized for triggering, measured against a
  27-case trigger eval (14 should-fire / 13 should-not, EN + VI, with adjacent-skill near-misses).
  The description now leads with the trigger condition ("Use when someone wants to build or change
  Odoo behavior and needs the code written") instead of an output boast, and hardens the DO-NOT
  routing with the two missing adjacent routes (`Planning/estimate -> odoo-planning`,
  `Hook point -> odoo-override-finding`) while preserving the sole-front-door / per-module
  `odoo-coder` dispatcher framing, the pushy "fire on ANY request even with no technical words"
  language, the full coverage list, and the Vietnamese triggers (1009 chars, under the 1024 cap).
  The checked-in trigger eval set grows 21 -> 27 cases and records the harness-isolation caveat
  (`--setting-sources project,local` to beat the installed plugin; precision is the high-confidence
  signal, recall is bare-env-depressed for a front-door orchestration skill).

### Removed

- `odoo-ai-agents` - the artificial agent-nesting depth cap and the rule forbidding a caller from
  launching the `odoo-instance-ops` agent directly. Provisioning may run inline in the caller's
  context or launch the agent; either way the instance hard rules apply. Only factual statements
  about the platform's own nesting limit remain. The `git-toolkit` separate by-construction
  nesting rule is unchanged.

## [4.9.1] - 2026-07-09

### Changed

- `odoo-ai-agents` - `odoo-intake` optimization pass: reconciled the fire/no-fire contract (a clear
  single-step match is deferred OR one-line-gated, never ungated - gate-before-execution has no
  exception); broadened routing row 6 so a lone capability question (incl. reported speech) hits
  `odoo-feature-check` instead of brainstorm; tightened the trigger description. Routing-classification
  eval 42/43 -> 43/43.
- `odoo-ai-agents` - `odoo-solution-design` optimization pass: description sharpened with the
  design-vs-`odoo-planning` (build order) and design-vs-`odoo-doc-walkthrough` (usage scenarios)
  near-misses; the `return_to` payload-mapping table moved to `references/return-to-payload.md`
  (progressive disclosure; SKILL body 450 -> 432 lines). Design-decision eval held at 24/24.

### Added

- `odoo-ai-agents` - `odoo-intake` routing rows 55-63 so every user-facing front-door skill is
  reachable (`odoo-perf-audit`, `odoo-security-audit`, `odoo-data-migration`, `odoo-customer-health`,
  `odoo-i18n`, `odoo-pricing-proposal`, `odoo-rfp-response`, `odoo-test-writing`, `odoo-instance`) plus
  collision-zones 18-21; refreshed the eval set 43 -> 54 with coverage + discriminator guards.
- `odoo-ai-agents` - `odoo-solution-design` gains an `evals/evals.json` (24 design-decision cases incl.
  adversarial) - the skill previously had none.

## [4.9.0] - 2026-07-08

### Added

- `odoo-ai-agents` - `odoo-deep-survey` gains a conditional, BOUNDED web-research phase and a
  zero-trust code-survey stance. Web research (Phase W) fires only when a decomposed sub-question has
  an external dimension (a third-party library/API, a standard, an ecosystem/version-landscape
  question) and is capped (at most a few haiku WebSearch fork workers + top reputable WebFetch each,
  one broad-then-targeted pass) - no loop, no adversarial N-vote harness, no dependency on the heavy
  built-in `deep-research` skill. Sources rank on an Odoo authority ladder (official source/docs/OSM/
  OCA > reputable blogs/library docs > low-trust forums) and every web claim is subordinate to
  OSM/source. A new `zero-trust-code-survey.md` snippet (scoped to deep-survey) makes descriptions
  (docstrings, comments, READMEs, prior reports, and OSM descriptive fields) CLAIMS to verify against
  the resolved source, never trusted as behavior - without inverting OSM-first (trust OSM structure,
  verify behavior). `web_findings` added to the survey synthesis schema.
- `odoo-ai-agents` - dedicated `odoo-test-writer` agent now OWNS all automation-test authoring
  (invoking the `odoo-test-writing` skill as its SSOT capability, INLINE, in its own context as a
  HARD LEAF). Every test-needing component LAUNCHES it for context isolation instead of invoking the
  skill inline or using a bespoke coder test-author mode: in the coding path the `odoo-coder`
  coordinator gains it as a THIRD teammate (`odoo-test-writer` + `odoo-backend-coder` +
  `odoo-frontend-coder`, test-first - the RED test authored FIRST, then the coders make it green;
  the coders no longer author tests), and `odoo-acceptance` (durable tour/HttpCase), `odoo-qa-suite`
  (runnable tests), `odoo-code-review` (coverage gate), `odoo-forward-port` / `odoo-git-rebase`
  (adapt-mode translation) launch it too. Tours are now reachable as a coding RED test (a full-stack
  work-item's failing test may be a tour/HttpCase); performance/load test authoring gains an explicit
  owner (`odoo-test-writing`, lightweight mode); and the false "`odoo-coding` does not route to
  `odoo-test-writing`" claim is fixed. Agent count 25 -> 26.
- `odoo-ai-agents` - module-primary decomposition (two-tier axis, SSOT reconciliation). The
  decomposition model is now MODULE-primary at every OUTER layer: `odoo-planning` / `odoo-planner` /
  plan-mode-schema / Phase P / `run-harness` plan, serialize, and iterate MODULES (the
  plan's Block 1 is a MODULE list; a coding RUN-DAG node is a wave of MODULES with
  `approach_kind: wave`; `run-harness` iterates the wave's modules and invokes `odoo-coding` per
  module). The
  WORK-ITEM is now an INTERNAL intra-module parallelization unit OWNED by `odoo-coder`: for its ONE
  module the coordinator splits the changes into 1..N disjoint-file-set WIs, runs INDEPENDENT WIs in
  PARALLEL and DEPENDENT WIs SEQUENTIALLY (backend before a frontend WI that binds it), and assigns
  each WI to `odoo-backend-coder` / `odoo-frontend-coder`. `skills/_shared/odoo-module-graph.md` now
  states this two-tier axis as SSOT. This closes the three latent WI-vs-module seams the prior
  investigation found: same-module split (impossible - outer unit is the module, one owner per
  module + worktree + integrated test + ledger entry), cross-wave WI cycle (impossible - a WI lives
  within one module), and the undefined RUN-DAG coding-node model (resolved - modules grouped into a
  RUN-DAG node with `approach_kind: wave`, preserving the Block 2 `Wave N` grouping run-harness
  already assumes).
- `odoo-ai-agents` - coder coordinator restructure (per-module coordinator). `odoo-coder` is
  the per-module COORDINATOR that `odoo-coding` launches for EVERY module (backend-only, frontend-only,
  or full-stack): it owns the module's internal WI breakdown, launches the new `agents/odoo-backend-coder`
  (backend hard-leaf writer, a verbatim split-out of the old backend coder incl. its `/test_lint`
  gate + dependency pre-flight) and `odoo-frontend-coder` (now instance-free: static
  `verify-frontend.sh` gate only) per WI (backend before frontend), owns the INTEGRATED whole-module
  instance test via `Skill(odoo-instance)` INLINE, and drives a bounded 3-iteration fix loop - then
  COMMITS the module itself by invoking `git-toolkit:git-ops` (Skill tool) and returns the SHA to
  the `odoo-coding` SKILL, which collects it and passes it up (`odoo-coding` no longer re-commits).
  The coordinator may launch MULTIPLE workers in parallel (one per independent WI - siblings at the
  same depth). Nested subagent dispatch (main -> odoo-coding -> odoo-coder coordinator ->
  backend/frontend worker) stays within the platform depth cap of 5, and coordinator<->worker
  `SendMessage` works without any experimental agent-teams
  flag. New setup version gate: Claude Code >= 2.1.172 (probed by `05-prereq-check.sh`; no
  experimental flag is set).
- `odoo-ai-agents` - front-door planning gate (SSOT). New `snippets/planning-gate-contract.md` makes
  the FRONT DOORS - `odoo-intake`, `odoo-brl`, and the `odoo-implement-feature` workflow - the single
  admission gate: each establishes an approved plan (routing non-trivial work through `odoo-planning`)
  BEFORE it dispatches any executor. Executors (`odoo-coding`, the `odoo-coder`/`odoo-frontend-coder`
  agents) are trusted pipeline stages: they consume plan inputs when handed them and
  never self-block for "no plan", which keeps them directly composable (e.g. review/debug autonomous
  fix loops, hotfixes). The snippet also owns the single gated migration carve-out (a front-door
  routing decision made by `odoo-solution-design`), the Plan-Mode enter/exit + `plan_mode_active`
  mechanics, and the drift-adherence rule (an executor handed a plan stops and re-plans if reality
  diverges). New guards: `tests/test_planning_ssot.py`, `tests/test_mandatory_plan_gate.py` (asserts
  front-door enforcement + executor silence), `tests/test_migration_carveout.py`,
  `tests/test_excision_no_duplication.py`.
- `odoo-ai-agents` - the `odoo-planning` plan artifact now carries a REQUIRED, human-legible ASCII
  module-dependency graph (`plan-mode-schema.md` Block 2): nodes marked `(NEW)`/`(existing)`, tagged
  with the execute-skill that builds each, grouped by wave, with `depends` direction rendered - so a
  human reviewing in Plan Mode sees build order + per-node skill at a glance. Data-derived from the
  design `dag_layers` / topological order, never hand-drawn. Guard: `tests/test_plan_mode_dep_graph.py`.
- `odoo-ai-agents` - cross-run / worktree module-coordination ledger. New
  `snippets/module-coordination-ledger.md` defines a shared, `git --git-common-dir`-rooted ledger
  (atomic `mkdir` claim, per-module status + heartbeat) so parallel runs and worktrees can tell an
  in-progress dependency from a genuinely-missing one; `odoo-coding` is the sole writer, the leaf
  coder stays ledger-unaware. Guards: `tests/test_dependency_preflight.py`,
  `tests/test_module_coordination_ledger.py`.
- `odoo-ai-agents` - `odoo-doc-illustration` now stages screenshots under a run/module-scoped path
  (`.odoo-ai/visual/<run_id>/<module>_staging/...`) with a skill-owned end-of-run cleanup, ending the
  cross-module screenshot clobber (GitHub #157). New `tests/test_doc_staging_scope.py`.
- `odoo-ai-agents` - `snippets/rst-validity-contract.md` plus a MANDATORY docutils self-verify render
  gate in `odoo-user-doc-writer` (renders each `doc/*.rst`, blocks on any docutils `system_message`),
  ending the invalid-RST output (GitHub #158). New `tests/test_rst_validity_contract.py`.
- `odoo-ai-agents` - opt-in browser-MCP wiring, with install separated from run. A new `odoo-setup`
  step wires the five opt-in browser families (playwright, pagecast, and the headed variants) into
  Claude at user scope on demand, with a documented `disabledMcpjsonServers` opt-out;
  `scripts/lib/browser-mcp-servers.sh` holds the pinned npx SSOT. New `tests/test_setup_wiring.py`.
- `odoo-ai-agents` - browser MCP packages are pre-installed on disk (not run). `odoo-setup`'s
  `20-browser-deps` step now caches all three pinned MCP packages plus the Playwright Chromium binary
  via `npm install --no-save --ignore-scripts` (disk cost only), so a later opt-in spawn has no
  download latency and zero idle RAM - install (disk, once) is kept strictly separate from
  register/run (RAM, only while a session using the server is open). Extended
  `tests/test_browser_deps_setup.py`.
- `odoo-ai-agents` - active build-monitoring so agents never idle-stall on a long build. The
  `odoo-instance-ops` agent gains an "Active-wait on long builds" HARD RULE (cross-referenced from
  create/init/update/run-tests): launch the `55-instance-ops.sh` build in the BACKGROUND, then poll
  `LOG_PATH` in a bounded loop with an allocator heartbeat until a TERMINAL marker appears - success
  (`Modules loaded.` / `Registry loaded` / exit 0 / `Initiating shutdown`) or failure (`Traceback`,
  ` CRITICAL `, ` ERROR `, `Failed to load registry`, `psycopg2.`, `ParseError`) - with the process
  exit code authoritative; on timeout it reports BLOCKED with the log preserved instead of hanging.
  A new deterministic `55-instance-ops.sh wait-log` verb (+ `_scan_build_markers` helper) makes the
  marker check reliable and testable; the running-server readiness probe stays on the HTTP-200 check
  in `50-instance-spinup.sh`. The `odoo-instance` skill relays the short form. New
  `tests/test_instance_ops_hardening.py`; extended `tests/test_instance_ops_script.py`.
- `odoo-ai-agents` - subagents can self-provision an Odoo instance UNDER the HARD RULES. The
  `odoo-instance` skill gains an INLINE LEAF-MODE: a dispatched leaf/subagent that lacks an
  `INSTANCE_HANDLE` now self-provisions by invoking `Skill(odoo-instance)` inline-mode - which runs
  the ops steps (allocator ephemeral lease + `en_US` union + Viindoo `to_base` + lint-module install
  + per-version `cli_help` grounding) INLINE in the caller's own context (no subagent spawned, zero
  added depth) - instead of a bare `scripts/lib/allocator.py` call that BYPASSED those HARD RULES.
  The skill stays the single owner of instance fan-out with two modes (dispatch mode for
  orchestrators; inline leaf-mode for leaves); HARD RULES stay single-sourced in the agent
  (cross-referenced, not duplicated). Consumers updated: `odoo-qa-tester`, `odoo-coding`,
  `snippets/instance-handle-contract.md`, `snippets/worker-brief.md` (leaf carve-out). A provided
  handle always wins. Retargeted `skills/odoo-instance/evals/evals.json`.
- `odoo-ai-agents` - closed a gap in the entry above: the `odoo-coder` / `odoo-frontend-coder`
  CODER agents were missed by the inline-leaf-mode sweep. Their own no-handle self-provisioning
  fallback (the backend lint gate's isolated instance; the frontend quick-smoke server) still
  called `scripts/lib/allocator.py acquire` directly, BYPASSING the same HARD RULES their own
  lint/smoke gate depends on - crucially the lint-module install union `/test_lint`+`/test_pylint`
  need to be INSTALLED, not merely tagged. Both agents' "Running odoo-bin" sections now
  self-provision via `Skill(odoo-instance)` inline-mode instead of the raw allocator call; the
  `odoo-coder` path derives its lint-gate verdict directly from the skill's returned
  `instance-ops` block. `snippets/instance-resolution.md` § Allocate now states up front that it
  is the low-level mechanism the skill uses INTERNALLY, not a recipe agents call directly.
  Extended `tests/test_instance_ops_hardening.py`.
- `odoo-ai-agents` - per-module acceptance criteria and test scenarios are now cleanly owned at
  DESIGN time, and `odoo-planner` no longer overclaims the independent QA oracle as a planning-time
  input. `odoo-solution-architect` §9 Acceptance Criteria is now MANDATORY one module-level AC block
  PER AFFECTED MODULE (one block per §1 per-module table row), with a new §9 INDEPENDENCE GUARD:
  `expected` values MUST be requirement-derived (hand-computed), NEVER phrased from OSM/code
  findings - mirroring the `odoo-qa-planner` code-read ban. §7 Test strategy's scenario table is now
  PARTITIONED PER MODULE even in single-mode multi-module TDDs (master-child already got this via
  per-module child TDDs). `odoo-planner` / `odoo-planning` now mark `QA_ORACLE` OPTIONAL and usually
  ABSENT at planning time (the oracle is authored later, at `odoo-acceptance` Phase 1, after coding)
  - at planning the plan only RESERVES the acceptance stage against the design's §9 Acceptance
  Criteria and wires the real oracle in when/if one already exists.
  `snippets/acceptance-oracle-contract.md` and `odoo-qa-planner` now cross-reference the §9
  INDEPENDENCE GUARD to make explicit that consuming `DESIGN_DOC` §9 does not violate oracle
  independence (the ban is on reading the implementation, not the requirement-derived design doc).
- `odoo-ai-agents` - the per-wave integration (fork-from-prior-integration per Block 2W, cherry-pick in module-DAG order,
  cross-cutting integrated review, cumulative regression close-gate, one squashed PR at the
  L2-squash-gate, and the saga rollback/resume) is now owned DIRECTLY by `run-harness` as its
  § Between-wave integration (completing decision R); there is no separate git-executor skill. A coding wave is a RUN-DAG
  node with `approach_kind: wave` that `run-harness` drives (it iterates the wave's modules, invokes
  `odoo-coding` per module - whose `odoo-coder` coordinator commits via `git-toolkit:git-ops` and
  returns the SHA - then cherry-picks + reviews + closes the wave). The `spawner-wave` spawn_class is
  removed from the generator SSOT (`skill_tool_deps.json` `_doc`, `check_orchestration.py`
  `VALID_SPAWN_CLASS` + `_derive_gate_tier`, `gen_surface.py` legend); the between-wave advance is L1
  (autonomous drive-to-done) while the squash/PR is the in-context L2-squash-gate and the downstream
  merge stays `odoo-pr-monitoring`'s L2 - all expressed as a run-harness NODE tier, not a registry
  field. The `wave-templates.md` knowledge (four topologies, saga/conflict-resolver pseudocode,
  cleanup checklist, execution-log + squash recipe) moved to
  `skills/run-harness/references/wave-integration.md`. Skill count 53 -> 52; the `test_wave_*` guards
  were retargeted/renamed to `test_run_harness_wave_*` (behavior preserved: between-wave advance L1,
  squash/merge human-gated, principal-branch-lock, cumulative close-gate anchor, per-module inline
  review). User routing is unchanged - a parallel/multi-module request still goes to `odoo-planning`.

### Changed

- `odoo-ai-agents` - `55-instance-ops.sh` init/update now default to `--log-level=warn` (quieter than
  Odoo's stock `info`), placed BEFORE `--extra` so a caller-supplied `--log-level` in `--extra` still
  overrides it; a caller ESCALATES to `info`/`debug` for deep debugging. The `test` verb keeps its
  `--log-level=test` default (the PASS/FAIL parser depends on it). Documented in the `odoo-instance`
  skill + `odoo-instance-ops` agent; extended `tests/test_instance_ops_script.py`.

- `odoo-ai-agents` - planning is now consolidated in `odoo-planning` as the single owner: the plan
  schema is re-owned in place, and the duplicated plan-mode / trivial-vs-full / plan-schema prose
  previously scattered across `odoo-intake`, its references, `odoo-planner`, `odoo-solution-design`,
  and `workflow-harness.md` is excised down to one-line pointers (each fact stated once). Planning is
  mandatory for all work - there is no trivial/inline bypass; the sole exception is the gated
  single-module migration carve-out. `odoo-implement-feature.workflow.yaml`'s trivial branch now
  routes `next: odoo-planning`.
- `odoo-ai-agents` - the specialist pipelines `odoo-forward-port`, `odoo-git-rebase`, and
  `odoo-modules-upgrade` now reuse the shared Plan-Mode gate (`snippets/planning-gate-contract.md`
  § Plan-Mode enter/exit) for their human-approval step instead of bespoke `EnterPlanMode`/
  `ExitPlanMode` prose; `odoo-intake` still routes to them by intent and does not double-gate. Their
  specialized plan content stays authored in-skill (a git-history / cluster-upgrade plan is not a
  module-build DAG, so it is NOT routed through `odoo-planning`), and the upgrade per-DELETE
  confirmation gate is preserved. The contract also states the `odoo-solution-design` ->
  `odoo-planning` ordering explicitly (planning is a downstream consumer of an approved design;
  trivial work skips design but still flows through planning). Guard: `tests/test_planning_ssot.py`.
- `odoo-ai-agents` - the build path is dependency-aware and crash-safe. `skills/_shared/odoo-module-graph.md`
  gains a NEW-module case (a module resolving to neither OSM nor disk sources its `depends` from the
  design `dag_layers`), and the `odoo-coder` agent runs a manifest-`depends` resolvability pre-flight
  before `odoo-bin -i/-u`, returning a clean `BLOCKED` instead of crashing on an unresolved dependency;
  the `odoo-coding` dispatch loop classifies in-progress-sibling vs genuinely-missing (consulting the
  ledger). Standalone self-derivation stays a normal path (no planning self-block; the gate is at the
  front door).
- `odoo-ai-agents` - `.mcp.json` now eager-starts a single pinned browser server
  (`chrome-devtools`, headless) instead of six `@latest` servers, cutting idle memory (GitHub #156);
  `scripts/lib/browser_prefixes.py` derives tool-allow prefixes from the full-family static SSOT so
  opt-in families keep their permissions. `odoo-doc-illustration` capture defaults to
  `chrome-devtools`; `odoo-demo-recording` / `odoo-produce-video` note pagecast as opt-in.
  `tests/test_browser_mcp.py` rewritten to protect the one-eager-server contract (the family
  invariants relocated to `tests/test_setup_wiring.py`, not deleted).

## [4.8.0] - 2026-07-06

### Added

- `odoo-ai-agents` + `git-toolkit` - universal git-ops delegation discipline. A Universal rule in
  `snippets/git-delegation.md` (mirrored in `CLAUDE.md`, kept in lockstep) binds EVERY actor - the
  main agent included - to route all git operations (stage, commit, push, branch, merge) through
  the `git-toolkit:git-ops` skill, which applies the DCO sign-off; a dispatched leaf worker never
  invokes git-ops (Nesting leaf-exclusion + `snippets/worker-brief.md` cross-reference). New
  `tests/test_git_delegation_boundary.py` guard scans the agent-facing docs (`CLAUDE.md`,
  `docs/authoring-skills-and-agents.md`) for a raw git command in a code span, with a carve-out for
  the confidentiality-hook `git config core.hooksPath` install.
- `odoo-ai-agents` - the coding path now always commits AND lands. `run-harness` Hard rule 6
  provisions a dedicated worktree before dispatching any source-tree-writing node; `odoo-coding`
  always commits via `git-toolkit:git-ops` and self-provisions a worktree when invoked standalone
  (the old "no WORKTREE_PATH -> make no commit" branch is removed); the `odoo-intake` inline
  micro-plan gains a terminal `integrate` land node (git-ops opens a PR -> `odoo-pr-monitoring`
  merges at gate-tier L2). `integrate` added
  to the `approach_kind` enum in `docs/reference/workflow-harness.md`. New
  `tests/test_coding_commit_ownership.py` guard.
- `odoo-ai-agents` - `odoo-icon-design` now verifies and commits its generated icon assets
  (`icon.png` / `icon.svg` / the manifest `icon` key) via `git-toolkit:git-ops`, self-provisioning
  a worktree when standalone (previously the assets were written but never committed);
  `odoo-icon-designer` (leaf) returns the file paths for the skill to commit.

### Fixed

- `odoo-ai-agents` - `scripts/lib/odoo_db.py` `_import_odoo()` now imports `<pkg>.tools` and
  `<pkg>.service.db` explicitly via the resolved package namespace, fixing an `AttributeError` on
  Odoo 19.0 (a bare `import odoo` no longer binds `odoo.tools`) that broke every through-Odoo
  database drop and left stale entries in `leases.json`; the fix also handles the v8/v9 `openerp`
  namespace and is covered by a red-before-green regression test. (#154)

## [4.7.0] - 2026-07-05

## [4.6.0] - 2026-07-04

## [4.5.0] - 2026-07-03

### Added

- `odoo-ai-agents` - new CORE snippet `snippets/access-groups-conventions.md`: the
  `ir.module.category` XML-id derivation algorithm (`base.module_category_<slug>` from the
  manifest `category` string) and the `implied_ids` privilege-ladder pattern that renders a
  permissions dropdown instead of orphan checkboxes (v8-v19, algorithmically stable). Wired into
  the coding-guidelines INDEX "Security" row across all 6 indexed series (14.0-19.0) + the
  top-level snippet catalog, `odoo-coder` (read-before-write list + a new self-review checklist
  line), `odoo-code-reviewer` D2 (a new "Access group hierarchy" lens), and `odoo-security-audit`
  (a new OSM round item).
- `odoo-ai-agents` - new gettext-placeholders convention (`snippets/odoo-version-pivots.md`): a
  multi-arg `_()`/`_lt()` call must use named `%(name)s` placeholders, never multiple positional
  `%s` - a hard `test_lint` failure (`gettext-placeholders`, E8505) from v18+, previously only a
  style preference on v14-v17. Wired into the coding-guidelines INDEX "Translations" row across
  all 6 series, `odoo-coder` (pivot-read list + checklist item), `odoo-code-reviewer` D5, and
  `odoo-backend-debugger` (a new diagnosis entry for the E8505 failure).
- `odoo-ai-agents` - `docs/reference/INSTANCE-ALLOCATION.md` gains **§6.2 Config-file isolation**:
  the agent-facing contract that every concurrent instance build is isolated by the allocator
  (unique DB name + private port pool + create-through-Odoo), and that neither instance-build path
  (`55-instance-ops.sh` CLI-flags-only, `50-instance-spinup.sh` unique-per-run temp `odoo.conf`)
  ever reads or writes a shared/default config file.
- `odoo-ai-agents` - `odoo-instance-ops` gains two data-driven HARD RULEs, both gated on a profile
  resolved-and-pinned via `check_module_exists`/`set_active_profile`/`profile_inspect` (never
  probed profile-less, to avoid falsely treating a vanilla-CE build as Viindoo): (1) union Viindoo
  `to_base` into the server-wide `--load` module list (never as an ordinary `-i` module) when the
  active profile carries it, with a local-source fallback for the v19 `cli_help` silent-default
  gap; (2) for any test-run build, install (not merely tag) `test_lint`/`test_pylint` from the same
  probe that appends their `--test-tags`. `skills/odoo-instance/SKILL.md` gains the `PROFILE`
  brief param that threads the resolved `viindoo_profile` through to the agent.
  `docs/reference/ODOO-TESTING.md` and `docs/reference/INSTANCE-LIFECYCLE.md` document the
  invariant (SSOT stays in `odoo-instance-ops.md`); the static lint-module version table in
  `ODOO-TESTING.md` is demoted to illustrative-only (the runtime probe is authoritative).
- `odoo-ai-agents` - `generator/skill_tool_deps.json`: `odoo-instance` + `odoo-instance-ops` gain
  `check_module_exists`, `profile_inspect`, and `set_active_profile` (min_server_version 0.6.0 ->
  0.13.1) to ground the two new HARD RULEs above; regenerated `## MCP tools` blocks.

### Fixed

- `odoo-ai-agents` - `odoo-planning` gains a **Plan Mode guard** keyed on a new
  `plan_mode_active` dispatch-brief flag (SSOT: `odoo-planning` § Plan Mode guard): when
  `odoo-intake` delegates 3-block plan authoring to `odoo-planning` while its own Plan Mode is
  still open, it now sets the flag so `odoo-planning` skips `EnterPlanMode` instead of
  double-entering (a harness error); the flag is defined and read only by `odoo-planning`, never
  inferred from `return_to`. Clarified that the on-the-fly execution task list is `run-harness`'s
  alone, created only when Agent Team mode (CHP) is on.

## [4.4.2] - 2026-07-03

### Changed

- `odoo-ai-agents` - **the i18n non-destructive core no longer uses `polib`.** `po.merge()` behavior varies by installed `polib` version (hard to control), so the merge-based reconcile is replaced by the "human" workflow: build a FRESH instance, LOAD `en_US` + the in-scope languages (so the existing `.po` populates the DB), RE-EXPORT (which reproduces the human translation), then RECONCILE by a **git-ops diff-review** - the skill delegates the diff of the re-export vs the committed `.po` to `git-toolkit:git-ops` (never runs git itself) and adjudicates every removed/changed `msgstr` as correct (term gone from source) or wrong (accidental loss -> BLOCK) before commit. Rewrote L2/L3 + validation gate 1 in the recipe SSOT, `odoo-translator` Round 2/4, `odoo-i18n` P3/P4, and the `odoo-modules-upgrade` P5.7 reconcile; the placeholder-integrity check is now per-entry (no full-file polib scan). Forward-port forwards translations by copying the source `.po` into the target `i18n/` before the load + re-export + diff-review (no polib lift). Trade-off noted in the recipe: the raw diff is export-format-noisy (header / reference-comment / reorder), so adjudication focuses on `msgid`/`msgstr` changes only.

### Fixed

- `odoo-ai-agents` - **`en_US` is now always loaded, and the `.pot` is always re-exported fresh** - two operational failure modes in the i18n + instance-build flows.
  - **`en_US` always active (i18n).** `odoo-i18n` P0 now unions `en_US` into the DB-activation set (`activation_languages = {"en_US"} union target_languages`) - none of its resolution tiers could produce it (Odoo ships no `en_US.po`), so a translation could run against a DB with only the target language loaded. The recipe SSOT gains **KT3** + `en_US` in every `--load-language` example; P4 + the `odoo-translator` reload precondition now require `en_US` too. Activation-only, never an `en_US.po` deliverable.
  - **`.pot` always fresh.** `odoo-i18n` P2 + the recipe now mandate re-exporting the `.pot` from the current code on every run (**new recipe gate 5**); reusing a committed/stale on-disk `.pot` silently under-merged new/renamed terms.
  - **Instance build guarantees `en_US`.** `odoo-instance` (`create` / `init` / `run-tests` fresh) now unions `en_US` into the activation set before dispatch, and `odoo-instance-ops` gains a HARD RULE to load it on every build even when the brief's `languages` is `none` (previously create/init never consumed `languages` at all). `INSTANCE-LIFECYCLE.md` documents the invariant. The two enforcement layers (instance build vs `odoo-i18n`'s own raw `odoo-bin` calls) are intentionally independent, not duplicates.
  - Forward-port's `odoo-i18n` dispatch brief now notes `TARGET LANGUAGES` is deliverable-only (`en_US` is unioned by `odoo-i18n` itself). Added `tests/test_odoo_instance_en_us.py` + `en_US`/`.pot`-freshness assertions to `tests/test_odoo_i18n.py`.

## [4.4.1] - 2026-07-03

### Changed

- `odoo-ai-agents` - **dispatched workers never run git, no exception.** Removed the
  "own-worktree add/commit/stash" carve-out for domain workers. The coders (`odoo-coder` /
  `odoo-frontend-coder`) and any other domain subagent now WRITE their files in the assigned
  worktree and RETURN the file list; they run zero git. The orchestrator that owns the worktree
  (`odoo-coding`) invokes the `git-toolkit:git-ops` skill to stage +
  commit that output and capture the SHA. Rationale: workers do not know the project's git/commit
  conventions, so git is delegated entirely to git-ops.
  - SSOT tightened: `snippets/git-delegation.md` (dropped the "Benign local writes" section) and
    `snippets/worker-brief.md` (no worker git at all - write files, return, orchestrator commits).
  - `odoo-coder.md` / `odoo-frontend-coder.md`: removed the own-worktree-commit exception and the
    blanket "git-ops for any git work" clause - the coder returns files, never commits.
  - `odoo-coding` (+ `wave-templates.md`, wave evals): the commit is now an
    `odoo-coding` -> git-ops step after the coders return, not a raw coder commit; the WI-SHA
    contract is preserved (odoo-coding obtains the SHA via git-ops).
  - `odoo-modules-upgrade` P4 (KEEP/REWRITE brief) no longer instructs the coder to commit; the
    commit is a git-ops step (matching the DELETE-absorbed branch). Scanner false-positives
    de-fanged in `odoo-icon-designer.md` and `odoo-git-rebase` phase-detail.
  - `tests/test_git_delegation_boundary.py`: `add` / `commit` / `stash` are no longer an inline
    allowance - they fail the boundary scan like any other mutation (red-before-green self-check
    flipped to match).

## [4.4.0] - 2026-07-02

### Changed

- `odoo-ai-agents` - applied the same optimize + sole-dispatcher + Sonnet-5-tier pass to the **i18n** and **instance** fronts.
  - **`odoo-i18n`**: added an explicit **sole-dispatcher** contract for `odoo-translator` (it was already the only caller in practice - this formalizes it and prevents drift) and named the `odoo-instance` skill as the way to acquire the required live instance (never the raw `odoo-instance-ops` agent). Fixed the P5 consistency-audit tier: was flat `opus`, now **sonnet default; opus ONLY when the terminology is domain/legal/regulatory** (e.g. accounting circulars) - never for module or language count alone (Sonnet-5 policy; P1/P3 already followed it). Description gains the "ONLY dispatcher" framing (971/1024). Added `skills/odoo-i18n/evals/evals.json`.
  - **`odoo-instance`**: added the durable `skills/odoo-instance/evals/evals.json` (the one item outstanding after the 4.3.0 pass, which had already added its sole-dispatcher contract, description clause, and orchestration SSOT fix). No model-tier table by design (instance-ops runs flat `sonnet`).
  - No reroute was needed on either front: `odoo-translator` and `odoo-instance-ops` had zero direct-dispatch bypasses - every caller already routes through the owning skill.

## [4.3.0] - 2026-07-02

### Changed

- `odoo-ai-agents` - optimized the `odoo-coding` skill and **centralized all Odoo coding fan-out** through it.
  - **Triggering description** broadened to cover the full coding surface (new model/field, computed/related/constraint/onchange, `create`/`write`/`unlink` override, access rights, migrations, OWL/JS widgets, SCSS/theme; English + Vietnamese) and hardened with an explicit **"DO NOT trigger for non-Odoo code"** negative, while keeping the `route-to` clauses. Under the 1024-char budget (1007).
  - **Sole-dispatcher contract (SSOT):** `odoo-coding` is now the ONLY component that computes the model tier and launches `odoo-coder` / `odoo-frontend-coder`. The remaining direct raw-coder dispatches were rerouted to **invoke the `odoo-coding` skill via the Skill tool** - `odoo-forward-port` (P8b adapt, Tier-C fallback, frontend-route), `odoo-modules-upgrade` (P4 adapt, dangling-reference sweep, OWL/QUnit routing), and `odoo-git-rebase` (P9 test-forward) - so `odoo-coding` owns the backend/frontend split, coder fan-out, model, and synthesis. Routing pointers (`odoo-icon-designer`, `odoo-planner`, the upgrade breaking-change catalog) and the orchestration SSOT (`generator/skill_tool_deps.json` -> regenerated `ORCHESTRATION-MAP.md`) were updated to match. `odoo-git-rebase` P8 was already on this pattern and served as the template.
  - **Model-tier policy (Sonnet 5, ~1M context):** raw size, file count, and blast radius alone no longer escalate to opus - a large single-domain module is Sonnet work. `opus` is now reserved for changes that reason across MULTIPLE hard business domains AND are entangled with many interacting modules (wide cross-module ripple / deep inheritance chain); `fable` stays the rare Custom-XL cross-module inheritance apex. README tier docs updated.
  - Added a durable triggering eval set at `skills/odoo-coding/evals/evals.json` (11 should-trigger incl. Vietnamese + 10 near-miss should-not-trigger). Triggering is guarded by the repo's test-enforced routing/disambiguation + description-budget tests (all green); the skill-creator automated trigger harness could not attribute triggering in the headless env (it keys on an ephemeral stub while the installed skill absorbs the query), so it was not used as the signal.
- `odoo-ai-agents` - extended the same sole-dispatcher discipline to the **testing** and **instance** fronts.
  - **`odoo-acceptance`** is now the declared ONLY dispatcher of `odoo-qa-planner` (oracle) + `odoo-qa-tester` (live executor). Removed the Out-of-Scope escape hatch that told callers to spawn `odoo-qa-planner` directly, and fixed the Phase-1 tier phrase so cluster width / scenario count alone no longer escalates the oracle model (Sonnet-5 policy: opus only for multi-hard-domain + heavy cross-module coupling). Live execution provisions via the `odoo-instance` skill, never the raw agent. Description updated to the "sole dispatcher" framing, under 1024 chars.
  - **`odoo-instance`** gained an explicit sole-dispatcher contract for `odoo-instance-ops` (formalizing behavior every phase-orchestrator already followed; deliberately NO model-tier table - instance-ops runs flat `sonnet`). Fixed the one-line orchestration SSOT drift where `odoo-modules-upgrade` listed the raw `odoo-instance-ops` agent instead of the `odoo-instance` skill (regenerated `ORCHESTRATION-MAP.md`).
  - Corrected stale docs that claimed `odoo-coding` dispatches `odoo-qa-planner` or authors its loop test via `odoo-test-writing` (`agents/odoo-qa-planner.md`, README, `odoo-test-writing` SKILL): in reality `odoo-coding` authors its own red test inline via a separate coder in TEST-AUTHOR MODE.
- `git-toolkit` 0.2.4 -> 0.3.0 - optimized the `git-ops` skill for **triggering coverage** and **delegation discipline**. The `description` now leads with the dispatcher contract ("it ROUTES and DISPATCHES ... it never runs the churn itself") and broadens the trigger surface to the common phrasings that were missing - `commit`/`stage`/`push`/`pull`/`clone`/`stash` - so plain "commit and push" reliably reaches the skill; kept under the 1024-char description budget. Added a **"Your job is to ROUTE and DISPATCH, not to execute"** directive to the skill body (INLINE bounded reads remain the sole exception; when in doubt, delegate) and listed `stage/commit/clone/init/stash` in the Step-1 REVERSIBLE-WRITE bucket + the SSOT `git-delegation-decision.md` SINGLE-DELEGATE examples so routing matches the broadened triggers. Behavior eval (5 routing scenarios x with/without the change) held at 100% correct dispatch with no over-delegation of trivial reads.

## [4.2.1] - 2026-07-02

### Changed

- Optimized the `description` (auto-triggering metadata) of 11 skills for triggering coverage and cross-skill routing, after a full routing audit of all 53 skills (the other 42 were already well-disambiguated and left untouched to avoid churn). All rewrites stay within the 1024-char cap, keep the `route to ...` / `DO NOT trigger` disambiguation contract, use ASCII hyphens, and add no trailing punctuation; no body, tool-surface, or workflow change. Fixes: restored Vietnamese diacritics on `odoo-rfp-response` and `odoo-pr-monitoring` (unaccented triggers under-fired for correctly-typed Vietnamese); added a missing Vietnamese trigger set to `odoo-brl` and the "where do I start / plan the whole thing" Vietnamese phrases to `odoo-intake` (also genericized a hardcoded version out of an intake example); added missing routing clauses so `odoo-code-review` defers dedicated performance/security deep-scans to `odoo-perf-audit` / `odoo-security-audit`, `odoo-perf-audit` defers runtime slowness to `odoo-debug` and holistic PR review to `odoo-code-review`, `odoo-qa-suite` and `odoo-test-writing` separate a non-executing test plan from runnable test files and live acceptance, `odoo-deprecation-audit` defers cluster rewrite / data-migration to `odoo-modules-upgrade` / `odoo-data-migration`, and `odoo-doc-illustration` / `odoo-doc-walkthrough` disambiguate the doc-tier (illustrated guide vs text scenarios vs feature catalog) plus add the Vietnamese "hướng dẫn sử dụng" trigger.

## [4.2.0] - 2026-07-01

### Changed

- Restructured the `odoo-code-reviewer` agent body into a reading-flow section order (Orientation -> Core principles -> Reading the brief -> workflow -> Verification gates -> Severity & scoring -> Output -> Review dimensions) and replaced the tech-layer failure-mode catalogue with 7 explicit **review dimensions** (D1 correctness/ORM, D2 security & access control, D3 performance & queries, D4 domain & business integrity, D5 conventions/version/maintainability, D6 frontend & view fidelity, D7 test quality). Absorbed Odoo-fit gaps from Anthropic's code-review lenses (secrets-in-code, `safe_eval`/unsafe deserialization, path-traversal/SSRF, concurrency/race, missing index + unbounded query, duplication/single-responsibility) and added a `### Summary` line to the review output format. Deduplicated the verdict/score rule and CI-gate mechanics to one SSOT each and dropped the redundant brief-inputs table. No tool-surface or contract change; all test-enforced invariants preserved.
- Renamed the required skill body section `## Persona` -> `## Role` across all 53 skills (+ `tests/test_skill_format.py`, `tests/test_odoo_i18n.py`, `docs/authoring-skills-and-agents.md`). A skill's `## Role` states the executor's operating role, audience, and scope - identity/persona/voice belongs in the dispatched agent's system prompt (`agents/*.md`), matching Anthropic/OpenAI/Google guidance and keeping persona in exactly one layer (SSOT). Reworded 6 skills whose section leaked first-person identity or voice (`odoo-pricing-proposal`, `odoo-customer-health`, `odoo-deal-followup`, `odoo-support-triage`, `odoo-discovery-summary`, `odoo-doc-walkthrough`) into role + audience + output-tone framing.

### Added

- Guard `test_skill_format.py::test_skill_role_declares_no_identity`: a skill's `## Role` must not declare an identity (`You are a/an/the ...`) - that phrasing is reserved for agent system prompts.

## [4.1.0] - 2026-06-30

### Added

- Module packaging & documentation suite: 3 skills (`odoo-icon-design`, `odoo-doc-feature-map`, `odoo-doc-walkthrough`), 4 agents (`odoo-icon-designer`, `odoo-feature-cataloger`, `odoo-doc-scoper`, `odoo-doc-scenarist`), and the `module-packaging` workflow - an end-to-end pipeline from feature catalog and usage walkthroughs to module icon, per-locale App-Store landing copy, scenario-driven screenshot capture, and manifest audit. Includes the `app-store-template.md` reference (sanitizer-safe Bootstrap-5 fragment, section map, image specs, manifest store-keys) for `odoo-doc-illustration`.
- Dependency-aware multi-module doc planning: `odoo-doc-planner` agent (branch-aware instance allocation, leaf-first incremental install, cross-cluster dedup); `odoo-planning` full-lifecycle 2-agent dispatch (code + doc/marketing); `module-packaging` per-cluster incremental provision-capture.

### Changed

- Split `odoo-doc-illustrator` into audience-pure agents `odoo-user-doc-writer` (end-user guide: walkthroughs, RST, i18n) and `odoo-marketing-writer` (landing copy: App Store index.html, sanitizer-safe Bootstrap-5); `odoo-doc-illustration` skill is the sole orchestrator (picks writer model, pre-fetches marketing copy, routes DOC LAYER); `odoo-instance-ops` reduced to a pure operator (provisions and drives the instance, no doc authoring).

## [4.0.2] - 2026-06-30

### Fixed

- Removed 2 stray agent entries (odoo-diff-comparator, odoo-review-scoper) from the orchestration SSOT (skill_tool_deps.json) - they are agents dispatched BY skills, not orchestrating skills; drops 2 misleading rows from ORCHESTRATION-MAP.md and clears the orchestration-check coverage findings (ORCH_STRICT now passes).

## [4.0.1] - 2026-06-30

### Added

- Agent Team mode completion-reporting (issue #139) - teammates push a structured completion report via `SendMessage` to the lead and to dependents when Agent Team mode is on, and the lead tracks teammates via the native task board (new snippet `snippets/agent-team-protocol.md`); silent fallback to cold-spawn behavior when off.
- `argument-hint` frontmatter on every skill (51) and command (9) - a double-quoted hint (e.g. `"[PR#|local|worktree:<path>]"`) shown in `/<name>` autocomplete to advertise the arguments each front door accepts, derived from each one's real input contract. A new guard (`tests/test_skill_format.py`: `test_skill_argument_hint` / `test_command_argument_hint`) makes the field mandatory and rejects an unquoted value (which YAML parses as a list, not a string). Documented in `docs/authoring-skills-and-agents.md`.

### Changed

- Git delegation in `odoo-ai-agents` now routes through the `git-toolkit:git-ops` skill: consumers invoke `git-ops` via the Skill tool instead of cold-spawning git-toolkit's specialist agents; the guard test (`tests/test_git_delegation_boundary.py`) enforces the new seam.
- `git-toolkit` 0.2.2 -> 0.2.3 - the 3 leaf agents can push a completion report in Agent Team mode (new snippet `snippets/agent-team-reporting.md`); still cannot fan out.
- `odoo-semantic-mcp` 1.0.0 -> 1.0.1 and `git-toolkit` 0.2.3 -> 0.2.4 - their shipped command/skill (`connect`, `git-ops`) gained an `argument-hint`.

## [4.0.0] - 2026-06-29

### Added

- New skill `odoo-planning` + agent `odoo-planner`: the EXECUTION-PLAN step between solution-design (HOW to build) and code (HOW to ship). The planner turns an approved technical design into a gate-able 3-block plan - a wave-batched module-DAG, the integration cadence, each module/stage wired to a SKILL, and the full lifecycle (code -> review -> doc -> PR -> monitor -> merge) - emitting effort / `est_agents` ESTIMATES only (the dispatched specialist skill owns the real model + count at runtime). This splits PLANNING out of the former monolithic wave so design, planning, and execution are three distinct gated concerns.
- New skill `odoo-pr-monitoring`: the post-PR lifecycle owner (a poller, NOT a blocking DAG node) - watches an opened PR's CI + review state and MERGES at the L2-merge-gate, routing ANY CI warning/error/fail through `odoo-debug` (root-cause first) then `odoo-coding` (the re-push stays human-gated). PR/CI reads, the merge, and post-merge cleanup are delegated to git-toolkit's specialist agents (routed through its `git-ops` front door).
- Real naming-morphology enforcement (`tests/test_naming_consistency.py`): the three-layer name rules (skill = capability noun; agent = actor noun; `odoo-` prefix unless allowlisted) were previously only CLAIMED in prose with no test behind them - which is how a `run-driver`-class offender (unprefixed AND actor-morphology used as a skill) slipped in. The rules are now test-enforced, with a red-before-green classifier self-check.

### Changed

- Orchestration split (planning separated from execution): the sequencer skill `run-driver` is renamed `run-harness` (the drive-to-done loop over the run-DAG).
- `check_orchestration.py` gate-tier derivation: a new `outward` flag (declared on `odoo-pr-monitoring` in `generator/skill_tool_deps.json`) makes an outward git merge/push a third L2 trigger alongside `instance_touching` and `spawner-wave`, so an outward-merging poller's correct `default_gate_tier=L2` no longer mis-warns as "should be L1".
- `git-toolkit` dependency-direction fix: genericized so the domain-agnostic provider library never names its consumer `odoo-ai-agents` (skills/agents/commands), with a new guard test `tests/test_git_toolkit_independence.py` that scans ONLY `plugins/git-toolkit/**` (the exact inverse of `test_git_delegation_boundary.py`; together a non-overlapping bidirectional guard). (`git-toolkit` 0.2.1 -> 0.2.2.)

### Removed

- **BREAKING:** the standalone slash command for user-invoked wave execution is removed. Wave execution is no longer user-invoked; it is now an internal step driven by `run-harness` after a plan is approved. This is the breaking change behind the major version bump.

## [3.34.0] - 2026-06-29

### Changed

- `odoo-instance` run-tests runner gains a `--mode fresh|reuse` flag (default `fresh` -> `-i`; `reuse` -> `-u`) so re-running tests against a database that already has the modules installed updates them instead of no-op'ing on `-i`, and a `--log-mode warn|info|debug|sql` flag to control Odoo log verbosity. The runner now returns structured findings - `TEST_FAILED` / `TEST_ERROR` / `TEST_WARNING` counts plus a `FINDINGS_PATH` file (failing-test names + traceback heads, with in-scope warnings listed separately) - so a caller can triage without re-parsing the raw log.
- SSOT (`scripts/setup-steps/55-instance-ops.sh`, `agents/odoo-instance-ops.md`, `skills/odoo-instance/SKILL.md`, `docs/reference/ODOO-TESTING.md`, `docs/reference/INSTANCE-LIFECYCLE.md`) and consumers (`snippets/test-execution-handoff.md`, `skills/odoo-test-writing`, `agents/odoo-coder`, `agents/odoo-code-reviewer`, and the `odoo-git-rebase` / `odoo-forward-port` / `odoo-modules-upgrade` run-tests references) updated to pass `mode` / `log_mode` and consume the findings.

## [3.33.1] - 2026-06-29

### Changed

- `odoo-code-review`: add `'field' in self._fields` to the runtime-presence-probing idiom list (pitfall #8), and add base-expose-overridable-hook guidance for the inversion case (a base model must not sniff `_fields` for a downstream-injected field) to the `field-presence-resolution` snippet.

## [3.33.0] - 2026-06-28

### Added

- New skill `odoo-acceptance`: end-to-end acceptance orchestrator (spawner-agent, instance-touching, L2 gate) that closes a change AND its blast-radius - maps the affected cluster (reverse `impact_analysis` closure -> risk-ranked verify-scope manifest), plans an INDEPENDENT oracle, EXECUTES it on a real running instance/UI across the cluster (CRUD + at least two roles + state transitions + search), and adjudicates PASS/FAIL/UNVERIFIED with evidence. Dispatches `odoo-qa-planner` (oracle) + `odoo-qa-tester` (live execute), runs a durable tour/HttpCase channel via `odoo-test-writing` + `odoo-instance`, and drives a bounded fix-loop via `odoo-debug` / `odoo-coding`.
- New agent `odoo-qa-planner`: independent acceptance-oracle author - turns a requirement/intent into an immutable `scenarios.md` (GWT, equivalence/boundary, negative paths, role/CRUD/state/search matrices, risk tier per scenario) and STRICTLY never reads the implementation to decide expected values.
- New agent `odoo-qa-tester`: live acceptance executor - drives the real Odoo UI across the affected cluster and rules each scenario PASS/FAIL/UNVERIFIED with screenshot / console / network evidence; browser-exclusive (serial), reads the oracle read-only, fixes nothing.
- New snippets: `acceptance-oracle-contract.md` (three-different-contexts anti-bias invariant: oracle author != code author != adjudicator), `acceptance-scope.md` (the blast-radius verify-scope manifest: reverse-closure -> risk rank -> `install_set`/`test_set`/`render_check_set`), and `test-execution-handoff.md` (writer != executor delegation, `INSTANCE_HANDLE` precedence, output-volume contract).

### Changed

- `odoo-qa-suite` re-scoped to STATIC-only release QA - a non-executing release test-plan, a pre-deploy checklist, and bug triage; the independent oracle and live execution/adjudication now route to `odoo-acceptance` (the `qa-suite` workflow, its evals, and the README row marked static/non-executing to match).
- `odoo-ui-review` / `odoo-ui-reviewer` expanded to ground a screen's structure before checking its render: `module_inspect(method='views')` now also surfaces WHICH view types an action exposes (form/list/kanban/pivot/graph/calendar/activity), and the render-check scope is widened to dependents (blast-radius) per `acceptance-scope.md`. Declares the previously-undeclared `impact_analysis` (Step 1b template/asset-bundle blast radius) and `find_examples` (view-type shape); `docs/odoo-ui-knowledge.md` gains a "grounding a screen's structure" section.
- `odoo-test-writing` expanded for tour/HttpCase + per-module JS-framework grounding: declares `test_base_classes` (base-class menu + `cr.commit()`-forbidden contract, incl. HttpCase), `find_test_examples` (test-only chunks, no production contamination), and `js_test_inspect` (QUnit vs Hoot mix + suite paths + tour registry). Server floor raised 0.13.1 -> 0.15.0 to cover the test-surface tools.
- Test-execution delegation retrofit (writer != executor; SSOT `snippets/test-execution-handoff.md`): `odoo-coder`, `odoo-frontend-coder`, and `odoo-code-reviewer` now reuse a passed `INSTANCE_HANDLE` for bounded lint-only runs and delegate any full module / cross-module suite (and browser tours / served-bundle JS) to `odoo-instance` instead of running heavy suites inline.
- Acceptance wired as an opt-in, L2 (human-gated) next step: `odoo-code-review` emits `next: odoo-acceptance` when a change's `render_check_set` reaches beyond the changed modules (dependents bind a changed symbol) or the UI dimension is left `DONE_WITH_CONCERNS`; the `odoo-implement-feature` workflow tail (DESIGN -> CODE -> REVIEW -> ACCEPTANCE) and `odoo-solution-design` route the gate through `run-driver`. Never auto-runs, auto-blocks, or auto-merges.
- `odoo-intake` routing updated: rows 34 / 47 and disambiguation row 13 distinguish `odoo-acceptance` (execute + adjudicate an oracle on a live instance/UI) from `qa-suite` (static test-plan/checklist doc, nothing run), `odoo-ui-review` (rate one rendered screen), and `odoo-code-review` (static source review).
- README artifact tables reconciled to the real surface (48 skills + 17 agents): added rows for `odoo-acceptance`, `odoo-qa-planner`, and `odoo-qa-tester`, plus the pre-existing-missing `odoo-forward-port` skill row and `odoo-gap-analyzer` agent row so the counts match `plugin.json`.

## [3.32.0] - 2026-06-28

### Added

- New agent `odoo-gap-analyzer`: the leaf worker that runs heavy gap analysis for one requirement cluster in its own context (keeping the main / team-leader context clean). OSM-first -> local-checkout 2-tier grounding (training-only grounding banned; rows that cannot be grounded are marked `grounded:unknown` / `BLOCKED`), and it writes a machine-readable findings file per cluster.
- SSOT for complexity -> model-tier selection added to `skills/_shared/concurrency-guard.md` (the haiku / sonnet / opus / fable principle); the gap-analysis agent, skill, and callers reference it instead of hardcoding a model.
- `docs/authoring-skills-and-agents.md` - in-repo skill/agent authoring guide (Anthropic conventions + repo rules); referenced from CLAUDE.md.

### Changed

- `odoo-gap-analysis` upgraded from an inline leaf into a spawner-agent orchestrator: it clusters requirements by functional area, fans out `odoo-gap-analyzer` workers (rolling-window, model chosen per cluster complexity), synthesizes and de-duplicates findings from disk, and emits a locked file-handoff artifact set under `.odoo-ai/gap-analysis/<slug>-<date>/` (`gap-report.md`, `gap-matrix.jsonl`, `gap-continuation-contract.json`).
- Wired the gap-analysis file-handoff into its downstream consumers: `odoo-solution-design` and `odoo-solution-architect` (new `GAP_MATRIX` input port), `odoo-pricing-proposal` and `odoo-rfp-response` (effort read from `gap-matrix.jsonl`), the `odoo-respond-bid` and `odoo-implement-feature` workflows (explicit file-path chaining), `odoo-brl` (seed / cross-check from `gap-matrix`), and `odoo-intake` (scope-first routing: gap before design).
- `odoo-ai-agents`: moved agent routing ("when to invoke") out of the 7 agent bodies into their `description` frontmatter, per Anthropic's subagent convention (the body is the agent's system prompt only); added a guard test (`tests/test_agent_body_convention.py`) and a CONTRIBUTING "Agent format" section so the split does not regress.
- `git-toolkit`: same agent-body convention applied to its 4 agents - routing now lives in `description`, the body is the system prompt. (`git-toolkit` 0.2.0 -> 0.2.1.)

## [3.31.2] - 2026-06-28

### Changed

- `git-toolkit` single-delegate model assignment: the three leaf agents now default to `model: sonnet` instead of `inherit`, so a single-delegate spawn no longer inherits the caller's model (often opus) for trivial git/github ops. New SSOT `snippets/git-model-tiers.md` maps each single-delegate op-class to a tier (haiku for mechanical reads, sonnet default, opus for destructive rewrites); the `git-ops` SINGLE-DELEGATE route now passes the Agent-tool `model` param + a `DISPATCH MODEL:` brief line and no longer relies on `inherit`. Inert inline model tokens stripped from one leaf agent's phase descriptions (an agent's own model is fixed at spawn; body prose cannot set it). (`git-toolkit` 0.1.2 -> 0.2.0.)
- `git-toolkit` `op=squash-push`: the squash-to-one + tree-identity + force-with-lease recipe is promoted into `snippets/git-squash-push.md` (composing the `git-safety-contract` S1/S6/S2 primitives) - removing an SSOT duplication.

## [3.31.1] - 2026-06-28

### Fixed

- `odoo-git-rebase` orchestration gaps (#115): P8 conflict resolution and review now dispatch the `odoo-coding` / `odoo-code-review` skills via the Skill tool instead of raw agents; reference the new `git-toolkit` S10 `rebase --continue` continue-driver; slug sanitization pinned; `rerere.autoupdate` set; a conflict-type taxonomy added; P8b symbol-survival + collection gate delegated (Explore / git-toolkit's read-only survey agent) with an explicit PASS/FAIL verdict; explicit pyflakes import-resolvability gate; `installable=False` guard; a shared `INSTANCE_HANDLE` (new `snippets/instance-handle-contract.md`) provisioned once via `odoo-instance` and forwarded downstream; run-tests verdict contract.
- `git-toolkit` conflict continue-driver (#115): new S10 step in `git-safety-contract` - never `--skip` on "no unmerged files" (only on an empty `--continue` patch); per-path resolution (UD/DD -> `git rm`, static add/add -> non-empty side, marker -> coder, rerere-resolved -> `git add`); `rerere.autoupdate` enabled. the local-mutation agent and the `conflict-resolution` reference cite S10 inline. (`git-toolkit` 0.1.1 -> 0.1.2.)
- Capability/gap pipeline guardrails (#121, client-side only): module-slug -> provider inference forbidden; per-claim provenance tags `[OSM-index]` / `[inferred]` with wording downgrade; absence-in-index transparency; new `snippets/ssot-extraction-contract.md` (verbatim extraction for SSOT source docs); recon-no-file-write guard in `odoo-intake`. Live-MCP cross-check intentionally out of scope (kept per PR #42).

## [3.31.0] - 2026-06-28

### Added

- `odoo-solution-design`: master-child design decomposition for large multi-module scope. `odoo-solution-architect` now supports four modes (`single` / `master` / `child` / `consistency`); `master` mode produces one master TDD (cross-module contracts, shared-symbol ownership, DAG layer order) then N child TDDs in `dag_layer` order under `.odoo-ai/designs/<master-slug>/`; machine-readable `index.yaml` is the routing SSOT for downstream consumers. Two-level design handoff (`DESIGN_DOC` = child spec, `MASTER_DESIGN_DOC` = hard-constraint master TDD) wired through `odoo-coding`, `odoo-code-review`, and `odoo-debug`. Contract SSOT: `snippets/master-child-design-contract.md`.
- `odoo-frontend-coder`: TDD-conformance gap fixed - agent now reads and enforces `MASTER_DESIGN_DOC` constraints in addition to the child `DESIGN_DOC` spec.

## [3.30.2] - 2026-06-28

### Changed

- Semantic-preserving compression of plugin runtime docs (agents / skills / commands / references /
  snippets / docs) across `odoo-ai-agents` and `git-toolkit` - terse prose, within-file dedup, and
  inline-copy -> existing-pointer trims. No `name`/`description` frontmatter and no behavior changed
  (verified: `make validate` + `make test` 946 passed, frontmatter byte-diff vs `master` empty,
  `make gen` idempotent). Per-plugin `COMPRESSION-REPORT.md` added. Realized ~2.6k token / ~0.76%
  reduction - the repo was already heavily SSOT-factored, so the safe headroom was small.

## [3.30.1] - 2026-06-27

### Added

- Forward-port conventions C1/C2/C3, folded into the existing merge-window SSOT `snippets/fp-merge-absorption.md` (no new snippet) (issue #126). **C1** - a forward-port never invents a `__manifest__.py` `version` bump; on conflict the target file's version wins. **C2** - a forwarded `migrations/<src-series>.a.b.c/` dir is retargeted to the target series (FULL form); the manifest is bumped only when the source version `<=` the target's current manifest (so the migration fires on already-deployed target DBs), grounded in Odoo `adapt_version`/`migration.py` (verified v17+v18); a legacy source-origin-only data fix keeps the source-series dir. **C3** - a bug pre-existing at the source series is carried faithfully forward and surfaced upstream (source-series issue), not inline-fixed; security/safety fixes go on the destination immediately. C1 and C2 are explicitly de-conflated, and a module made `installable` by a prior-series upgrade then forward-ported is re-set to `installable:False` when the target clean-tip was not yet upgraded. Same-series manifest-conflict analogue added to `odoo-git-rebase`. RED-before-green invariants in `tests/test_forward_port_hardening.py`.

### Changed

- `odoo-modules-upgrade` Rule A is now unconditional: a code-level upgrade never bumps the manifest `version`, never writes migration scripts (a genuine data-bearing case routes to `odoo-data-migration`), and restores `auto_install`/`application` only when an explicit `# TODO: Uncomment when upgrading` manifest breadcrumb (left by forward-port) directs - wiring forward-port and upgrade together.
- The backend code-quality gate is now Odoo's own lint test module - `test_lint` (v14+, renamed from `test_pylint` at v13) plus `test_pylint` on v16+ Viindoo profiles - run via `--test-tags` on an instance, instead of the OCA `pylint-odoo` package. `docs/reference/ODOO-TESTING.md` is the lint SSOT. Note: this requires a running instance (matching what Runbot runs); the previous fast no-DB static gate is removed.
- Consolidated `snippets/module-rename.md` into `snippets/upg-conventions.md` (net -1 snippet, no new files); its consumers repointed.

### Removed

- OCA support entirely, across skills/agents/snippets/scripts/docs - including `scripts/verify-backend.sh`, `scripts/odoo-pylintrc`, the per-series `lint` pins in `scripts/lib/odoo-python-matrix.json`, the OCA addons-path role in `scripts/lib/discover_odoo.sh`, and the `"OCA style violations"` `lint_check` routing keyword. Upgrade/manifest rules collapse to single Viindoo/Odoo conventions.

### Fixed

- The forward-port manifest version-bump gate no longer fires merely because a diff touches `migrations/` - the root-cause conflation of C1 (no bump) with C2 (migration-dir retarget) is removed from both `snippets/fp-installable-false.md` and `skills/odoo-forward-port/SKILL.md` (issue #126).

## [3.30.0] - 2026-06-27

### Added

- `git-toolkit` delegation: all git/GitHub operations in `odoo-ai-agents` now delegate to git-toolkit's specialist agents (routed through its `git-ops` front door) instead of running inline. New caller SSOT `plugins/odoo-ai-agents/snippets/git-delegation.md` documents the boundary and carve-outs; `git-toolkit` declared as an `odoo-ai-agents` dependency in `plugin.json`; boundary enforced by the new `tests/test_git_delegation_boundary.py`.

### Changed

- The three heavy pipelines (`odoo-git-rebase`, `odoo-forward-port`, `odoo-modules-upgrade`), `odoo-code-review`, and the read-only leaf agents (`odoo-diff-comparator`, `odoo-intent-extractor`, `odoo-installable-prober`, `odoo-review-scoper`) no longer execute git or `gh` CLI calls inline; they cold-spawn the appropriate `git-toolkit` agent. Bounded reads (e.g. `git log`, `git diff`) and a subagent's own-worktree `git add`/`commit`/`stash` are explicitly permitted to stay inline.

### Fixed

- `odoo-modules-upgrade` upgrade robustness (review R3 findings M2/M3/L1/L2/L3): RECONCILE new-mechanism detection now runs `suggest_pattern`/`find_examples` unconditionally for every KEEP feature so a new parallel core mechanism (new model/mixin/action on the same domain) is caught even when the feature's own API endpoint shows no `new` items; crash-safe checkpoint resume now uses explicit per-phase skip thresholds (P2 skips {absorbed..done}, P4 skips {adapted..done}, P4b skips {reviewed..done}, P5 skips {installed,done}) preventing a resume from overwriting already-adapted integration worktree work; commit consolidation base is now recorded from the git-ops converge step SHA instead of being re-discovered from an interleaved log; design-trigger condition list removed from `upg-phase-detail.md` P2b (SKILL.md § P2b is the SSOT; duplicate no longer drifts); DCO sign-off (`git commit -s`) made mandatory in the P4 coder brief for KEEP/REWRITE paths.
- `git-toolkit` safety contract gains S9 (worktree-always / principal-checkout-lock, mandatory for all delegated ops); git-toolkit's local-mutation agent now emits a `BLOCKED-CONFLICT` status with `conflicted_files` and `stopped_commit` fields to support the stateless conflict-resume loop at the orchestrator level.
- Hardcoded fork and upstream identifiers removed from `odoo-git-rebase`, `odoo-forward-port`, and `odoo-modules-upgrade` agent prose; these are now resolved at runtime via `git remote get-url origin`.

## [3.29.0] - 2026-06-26

### Added

- Context-Handoff Protocol (CHP), an opt-in 3-tier agent-dispatch optimization (issue #98). New SSOT `snippets/context-handoff-protocol.md`: Tier A `SendMessage`-resume of a previously-spawned worker (gated on a runtime capability probe: `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`, `SendMessage` tool present, target addressable, orchestrator is the team lead), Tier B `subagent_type: "fork"` for read-heavy fan-outs, and Tier C fresh-spawn + worklog as the always-correct SSOT fallback. The snippet codifies the fallback trigger matrix (silent/automatic/degraded-but-correct), async park-and-be-resumed semantics, the lead-is-address-authority contract, "no nested teams = roster only", a confidentiality guard (never frame a handoff payload as a "secret"), the worklog-as-SSOT invariant, and an invariant/cross-check-at-aggregation rule. Wired into `odoo-coding` + `odoo-code-review` (coder<->reviewer loop, Tier A), `odoo-forward-port` (P1 intent-extract fork + P8/P9 adapt Tier A), `odoo-deep-survey` and `odoo-brl` (read fan-out fork). New generator field `handoff: send-message | fork | fresh` in `generator/skill_tool_deps.json` (absent = `fresh`), a `[chp-tier-c-fallback]` lint in `generator/check_orchestration.py`, a `handoff` column in the generated `docs/reference/ORCHESTRATION-MAP.md`, and `tests/test_chp_hardening.py` (#98).

### Changed

- Removed obsolete "no Skill tool / no subagent / NL-dispatch only" prohibitions now that Claude Code supports multi-level agent nesting (depth cap 5; interior agents can spawn subagents; "no nested teams" = roster only) and self-manages resources (concurrency cap, rolling windows, queueing). Skills, agents, and commands may now dispatch via the Skill tool: `odoo-qa-suite`, `odoo-debug` (relabeled Orchestrator), `odoo-support-triage`, `workflow-chaining` (phase dispatch incl. spawner skills), the `odoo-coder` / `odoo-frontend-coder` / `odoo-solution-architect` agents (blanket Skill-tool bans dropped; execution-pipeline carve-outs kept as scope correctness, not nesting fear), the `odoo-run-brl` / `odoo-summarize-discovery` commands, and `docs/reference/workflow-harness.md` (fork-worker hard-rule narrowed to spawner-skills-only, internal inconsistency resolved). Genuine non-nesting/non-resource carve-outs preserved: the cherry-pick critical-section + principal-branch lock + human-confirm-merge, `odoo-brl` sequential-outer ordering for checkpoint/resume correctness, `odoo-intake` fresh-context run-driver dispatch, and browser-main-context constraints. `README.md` and `workflow-harness.md` updated to document the CHP model and the corrected nesting reality (#98).

## [3.28.0] - 2026-06-26

### Added

- `odoo-modules-upgrade` v8-v19 hardening (issue #117). New SSOT `snippets/odoo-version-pivots.md` - a version-pivot table for ORM/view/manifest/CLI/JS facts across v8-v19, verified against the on-disk codebase, that every version-specific statement cross-references instead of hardcoding a single source->target pair. New `snippets/upg-conventions.md` (profile-gated Viindoo conventions: no manifest `version` bump on code-level upgrade, no-data rename via `old_technical_name`, always-invisible view field XML comment from v18, `hr.employee` groups guard), `snippets/stored-write-survival.md` (`readonly=False` is not proof a written value survives a `@api.depends` recompute), and `references/runbot-parity-checklist.md` (version-keyed reproduction of the Runbot lint/test gates). New pipeline phase **P1d Transitive Symbol Survey** (grounds external-dependency symbols down to base/ORM/tools at the target version, emitting `blockers[]` consumed by the coder); new **RECONCILE** verdict (target-core data-divergence OR new-feature wire-in, routed to design); gated-on **P5.7** i18n reconcile phase; per-module commit consolidation as a supported capability. Pipeline-robustness gaps closed (worktree/base/`cluster_slug` definitions, MIXED routing, `installable:False->True` in the coder brief, demo version-range). Wired into `odoo-diff-comparator`, `odoo-solution-architect`, `odoo-code-reviewer`, `odoo-coder`, `odoo-instance-ops`, `odoo-ui-reviewer`, `odoo-doc-illustrator`, and `odoo-deprecation-audit` (#117).
- `snippets/python-naming-conventions.md` (issue #120): Rule A (no `l`/`O`/`i` single-letter variable names - pylint `C0104` blocks CI) applies to all distributions; Rule B (no arbitrary abbreviations) and Rule C (iterate `self` as `for r in self`, not `rec`) are Viindoo-profile-gated. Routed via the per-version INDEX "By task" Naming row + the snippets catalog, and wired with thin pointers into the coder/frontend-coder/reviewer/backend-debugger/ui-debugger agents and the `odoo-qa-suite` / `odoo-test-writing` skills (#120).
- `snippets/test-protection-contract.md` (issue #117 follow-on): a single source of truth for "what tests guard what" - for every model/view/method a change touches, use OSM to enumerate the protecting tests in three tiers (own-module, base/dependency, framework/lint gates `base.TestInvisibleField` / `hr.TestSelfAccessProfile` / `test_pylint` / `test_lint`); tiers (i)+(ii) are MUST-NOT-BREAK. `odoo-coder` and `odoo-frontend-coder` now run this pre-flight UNCONDITIONALLY (not dependent on a survey having run), and `odoo-deep-survey` cross-references the same snippet so survey and coder share one methodology (#117).

### Changed

- SSOT consolidation of the coding guidelines (issue #117 follow-on). New `snippets/orm-performance.md` (a stored compute aggregating a high-volume relation MUST use one grouped `_read_group`, never per-record `mapped()`), now loaded by the general `odoo-coder` together with `snippets/stored-write-survival.md` and the `odoo-version-pivots.md` pivot table - the general coder previously loaded none of them; `odoo-code-reviewer` and `odoo-solution-architect` now cross-reference the perf SSOT instead of restating it. The CORE always-invisible-field XML-comment rule (v18+) is surfaced for all distributions in the coding-guidelines catalog (previously reachable only via the Viindoo-profile-gated path), and `odoo-i18n` documents the `.po`/`.pot` `#. module:` comment requirement. Per-version coding-guidelines topic files (verbatim upstream RST mirrors) are left untouched (#117).
- Coding-guidelines reorganised so the INDEX is a true router (issue #117 follow-on). The root `coding_guidelines/INDEX.md` is now a pure catalog/router (rule content evicted to snippets); each per-version `<v>/INDEX.md` "By task" table maps a task to its topic file(s) + the relevant snippets + the `odoo-version-pivots.md` section, and the code/debug/review agents (`odoo-coder`, `odoo-frontend-coder`, `odoo-code-reviewer`, `odoo-backend-debugger`, `odoo-ui-debugger`, `odoo-solution-architect`) plus their skills now MUST read the version INDEX first and read ONLY the By-task-mapped files (token-aware; `read-before-write-contract.md` is the SSOT for the mandate). Two rules previously mis-gated as Viindoo - the always-invisible-field XML comment (v18+) and the `hr.employee` field-groups requirement (v16+) - are reclassified as Odoo CORE (test-enforced) and made reachable for all profiles; only the short-form/no-bump version policy and `old_technical_name` remain Viindoo-gated. New `snippets/xml-view-conventions.md` (#117).
- `odoo-deep-survey` digs to the root instead of stopping at the directly-touched modules (issue #117 follow-on): it walks the dependency closure from the nearest modules down to `base` (phased, one layer per wave), maps the tests that protect the surveyed scope (own-module + base/dependency tests + the framework-validation/lint gates `base.TestInvisibleField` / `hr.TestSelfAccessProfile` / `test_pylint` / `test_lint`, flagged as not-OSM-indexed), and surfaces prior art (`find_examples` / `suggest_pattern`) so downstream design/code agents reuse instead of reinventing. Adds entry-point, data-flow, layer, side-effect and tech-debt lenses, reinforces OSM-first grounding, and keeps `SKILL.md` lean (detail in `references/survey-lenses.md` + `references/synthesis-schema.md`) (#117).
- `odoo-code-review` now auto-runs UI review for view changes and partitions large reviews (issue #117 follow-on). `odoo-review-scoper` classifies each module's changed files and returns a per-module `needs_ui_review` flag (any view-layer change, or a Python field/method the OSM confirms is view-bound) plus the affected screens; the per-module reviewer runs `UI_REVIEW=delegated` (non-rendered + view-source correctness only) and a new Phase A.5 dispatches `odoo-ui-reviewer` on the affected screens when an instance is reachable (else DONE_WITH_CONCERNS, never a hard block) - on both the single- and multi-module paths. When the change is too large for one opus, synthesis partitions by business domain (one opus per domain -> `domain-<d>.md`, then a final cross-domain opus -> `_synthesis.md`). Every phase persists its artifact under `.odoo-ai/reviews/<slug>-<date>/` (#117).

### Fixed

- `scripts/verify-backend.sh` lint gate parity: prepend `--disable=all` so only the derived Viindoo whitelist runs (no OCA-default broad enables), strip `#`-commented lines before deriving enabled codes, downgrade `unknown-option-value` (W0012) version drift to a non-blocking WARN, and fail-closed (loud WARN, never a silent green) when the whitelist cannot be derived; per-series `pylint_odoo` pins in `scripts/lib/odoo-python-matrix.json`; protected by `tests/test_verify_backend_gate.py` (red-before-green). The P5 install gate now runs framework validation with demo data ON (Runbot parity), and `odoo-deprecation-audit` scans at the TARGET version against the module's own source (with `era-reference.md` rewritten as a v8-v19 range). A performance lens (a stored compute aggregating a relation on a high-volume model must use a grouped `_read_group`) and verification discipline (no APPROVE-via-simulation; pre-write value / recompute claims require runtime evidence) were added to `odoo-code-reviewer` and `odoo-solution-architect`; `odoo-instance-ops` demo-flag guidance corrected to the v8-v18 vs v19 split (#117).
- Coder model-tier no longer leaves large work on sonnet: the `odoo-coding` §5 tier table now escalates a single-stack work-item to opus on size/scope (net-new-or-changed >=~200 LOC, >=~5 files, or a large / high-blast-radius target module), the sonnet catch-all is capped below those thresholds (#117).
- Mandatory guideline-read enforcement, to stop agents shipping stale version constructs (e.g. `<tree>` on v18 where the guideline says `<list>`) when they skip the guidelines or lose them to context compaction. `read-before-write-contract.md` (SSOT) and every code/debug/review/architect agent now carry a unified `MANDATORY HARD RULE` (no line of a file type written before its By-task-mapped guideline + pivot section is read), a just-in-time pivot-row re-read immediately before writing each file type, and a `VERSION RULES APPLIED` sticky-note the coder emits before code and the reviewer verifies (mismatch = HIGH) so the rules survive compaction; coder/frontend-coder/reviewer gain a hard `MANDATORY READ GATE` checklist item (locked in by `tests/test_execute_agent_hardening.py`). Stale duplicated version-facts in agent/reference prose (`@odoo-module` "v16-v17", `@api.multi` "v13/v14", the tree/list history note, frozen era tables) are purged in favour of `odoo-version-pivots.md` pointers (#117).

## [3.27.0] - 2026-06-25

### Added

- Added `snippets/test-expected-log-contract.md` (SSOT): the expected-log contract for tests that legitimately emit a server/console WARNING/ERROR - an `assertLogs`-vs-`mute_logger` decision rule plus a 3-layer matrix (Python log / SQL constraint / JS-OWL), with the JS framework era split (v17 QUnit vs v18+ Hoot) resolved at runtime via `js_test_inspect` rather than hardcoded. Wired as a pointer (rule body stays in the snippet) into the coder/reviewer/debugger triad with distinct duties - coder wraps, reviewer flags a missing wrapper as HIGH, debugger treats a matching WARNING as expected noise: `odoo-test-writing`, `odoo-coder`, `odoo-frontend-coder`, `odoo-code-reviewer`, `odoo-debug`, `odoo-backend-debugger`, and `docs/reference/ODOO-TESTING.md` (#114).

### Fixed

- Fixed `scripts/verify-frontend.sh` reporting a false-green `PASS` for the JS lint gate. It now resolves `eslint`/`prettier` from the repo-pinned `node_modules/.bin` (git-worktree aware, with an `npx --no-install` last resort; global `command -v` resolution removed), runs the real Runbot oracle `eslint --no-eslintrc -c _eslintrc.json --resolve-plugins-relative-to MAIN_ROOT` (replacing standalone `prettier --check`) with a prettier version-pin pre-check, and emits a tri-state result - `PASS` (exit 0) / `FAIL` (exit 1) / `CANNOT-VERIFY` (exit 2). An unresolved toolchain or a v14 no-gate layout now emits `CANNOT-VERIFY` (a soft-stop the agent must not treat as a pass), never `PASS`. Consumer agents/skills/docs updated to honor `CANNOT-VERIFY` = not-clean (#112).

## [3.26.0] - 2026-06-25

### Added

- Added greenfield `__manifest__.py` authoring guidance (scaffold-first, preserve scaffold commented placeholders, short non-series-prefixed `version`) as a dedicated snippet (`new-module-manifest.md`) wired into `odoo-coder` (directive + checklist) and `odoo-code-reviewer` (MED convention finding); `odoo-frontend-coder` references it at the manifest-wiring step; `odoo-coding` skill brief updated.
- Added profile-gated module-rename guidance (`snippets/module-rename.md`): under a Viindoo Standard/Internal profile (OSM-detected), a renamed module's manifest must carry `old_technical_name` (Viindoo-internal tooling key, ignored by Odoo core loader, additive to OpenUpgrade DB-level rename); wired into `odoo-coder` (directive + checklist item) and `odoo-code-reviewer` (MED finding, explicitly non-applicable outside Viindoo distributions).

## [3.24.0] - 2026-06-22

## [3.23.0] - 2026-06-22

### Added

- **Universal Work Ethos auto-loaded into every agent.** A new `ODOO-AI-ETHOS.md` at the plugin
  root holds 11 cross-cutting work principles (completeness, root-cause analysis, SSOT,
  behavior-protecting tests, ASCII-hyphen output, and so on). A SessionStart hook
  (`ensure-ethos-import.sh`) idempotently writes a sentinel-bounded absolute `@import` of it into
  the user's global `~/.claude/CLAUDE.md`, so the principles load into the main agent and every
  custom sub-agent (built-in Plan/Explore agents skip CLAUDE.md by design). The hook is
  corruption-safe and self-healing, creates CLAUDE.md if missing, and preserves a symlinked
  CLAUDE.md. Opt out with `ODOO_AI_NO_ETHOS_IMPORT=1`; the principles then apply across all your
  Claude Code projects, not only Odoo work.

## [3.22.0] - 2026-06-22

### Fixed

- **`/odoo-setup` verifies Odoo by running `odoo-bin --version`, not `python -c "import odoo"`.**
  A source-only Odoo checkout is never pip-installed, so the old bare-import gate
  (`45-venv.sh`, `50-instance-spinup.sh`) false-negatived a healthy venv and refused to record
  the instance's `python` field; it also misread Odoo 19's namespace package as broken. The gate
  now runs the real entrypoint - which self-inserts its repo on `sys.path` - and fails loud when
  the core repo is absent, instead of editable-installing Odoo. (#104)
- **`/odoo-setup` AI-4 venv probe is v8-v19 safe and principle-based.** Series detection now runs
  `odoo-bin --version` / `import odoo.release` instead of inspecting `import odoo` /
  `site-packages/odoo` (a false-negative on namespace-package Odoo 19), and escalates an
  `unknown` result to the user instead of guessing. (#104)

### Added

- **Per-profile venv and instance recording.** `[[instance]]` blocks gain optional `profile` /
  `instance_key`; `45-venv.sh create-venv --profile <name>` builds an isolated
  `venvs/<series>-<profile>` venv and verifies every repo in the profile is present before
  recording the interpreter. `40-instance-profile.sh`, `50-instance-spinup.sh`,
  `instances_io.py`, and `allocator.py` (`--profile`) carry the profile through, so two profiles
  of the same series no longer collide on venv path, DB name, or instance identity. (#104)

## [3.21.0] - 2026-06-21

### Changed

- feat(odoo-ai-agents): forward-port pipeline reorder - intent-extract + 4-outcome classify + a conditional design step now run BEFORE the plan gate, so the plan is built from understood intent (not bucket guesses). New order: P0 recon (no stop) -> P1 intent extract -> P2 classify + installable-probe -> P3 design (conditional route-out) -> P4 plan gate -> P5 merge -> P6 symbol-survival -> P7 drift -> P8 adapt -> P9 verify -> P10 gate-merge -> P11 PR
- feat(odoo-ai-agents): forward-port plan gate moved into harness Plan Mode (EnterPlanMode / ExitPlanMode); plan.md is now a resume record, not the approval gate
- feat(odoo-ai-agents): odoo-intake skips its own Plan Mode when routing to odoo-forward-port (forward-port owns its P4 gate - no double Plan Mode)

### Added

- feat(odoo-ai-agents): installable:False category-3 - a module first made-installable at the source series but not yet upgraded for the target lands installable:False, decided by a TARGET CLEAN-TIP (pre-merge) discriminator
- feat(odoo-ai-agents): new read-only agent odoo-installable-prober - reads target clean-tip manifest + source git-history to drive the category-3 installable decision (delegated heavy git-history read)
- feat(odoo-ai-agents): conditional design route-out to odoo-solution-design for complex (bucket-(c)) modules via a return_to round-trip (design-only; returns to forward-port without dispatching a coder)

## [3.20.1] - 2026-06-21

- fix(odoo-ai-agents): odoo-doc-illustrator real-module smoke fixes - never drop existing on-disk doc locales (language list = tier-resolved UNION disk-detected locales, so a module already shipping bilingual docs keeps all of them); derive odoo_version from the parent dir series when the manifest version does not encode an Odoo series (Viindoo-style `0.2.2`); convention-detect now also scans `doc/` for bilingual RST

## [3.20.0] - 2026-06-21

- feat(odoo-ai-agents): new odoo-doc-illustrator agent - browser-driven visual documentation (capture screenshots into module static/description or cluster docs)
- feat(odoo-ai-agents): new odoo-doc-illustration thin skill dispatching odoo-doc-illustrator
- feat(odoo-ai-agents): wire odoo-doc-illustration into odoo-intake routing + collision-zones, and into odoo-content-draft / odoo-onboarding / odoo-capability-proof / odoo-feature-highlights continuation contracts
- feat(odoo-ai-agents): odoo-doc-illustrator real-module workflow - DOC LAYER appstore|userguide|both (App Store index.html + doc/index.rst), multilingual docs resolved from i18n.json default_languages, convention-detect from the target module, crop-default capture, [Hinh anh:] marker shared with odoo-content-draft

## [3.19.1] - 2026-06-21

### Fixed

- **Dropped non-portable `/code-review` and `/skill-creator` references.** These slash commands
  exist only on the maintainer's machine, so the `odoo-forward-port` pipeline that called
  them would fail for any other user of this public plugin. Odoo code review now routes to the
  bundled `odoo-code-review` skill (OSM-grounded, always available, auto-spawns its reviewer from the
  orchestrating context); both commands are removed from the WI-worker spawner-ban enumerations and
  the maintainer notes.
- **`odoo-intake` Phase R no longer mislabels read-only leaf skills as Agent-tool targets.**
  `odoo-feature-check` / `odoo-override-finding` are skills (not agentTypes), so they are invoked via
  the Skill tool; only `Explore` / anonymous recon agents are launched directly - resolving the
  contradiction with the skill's own dispatch-mechanism rule.

### Changed

- **Neutral subagent-launch language.** Now that nested subagents are supported, skills describe
  dispatching a specialist agent as "launch ... as a subagent" rather than prescribing "the Agent
  tool", letting the execute-agent choose the mechanism. Load-bearing technical facts (a skill name
  is not an agentType, so it must go through the Skill tool) are kept.

## [3.19.0] - 2026-06-21

### Fixed

- **forward-port P4.5 now scans production code, not only `tests/`.** The python-import and
  AST-pyflakes survival classes run over ALL merged-touched `.py` (production AND `tests/`), so a
  runtime `NameError` left in production code by a clean merge is caught statically before the slow
  P5 behavioral run instead of slipping through to a chance test path. (Closes #101)
- **forward-port P5 triages every red against a clean-tip baseline.** A red test - whether in an
  edited module or in a co-installed dependency pulled in by the install closure - must be proven
  against a clean target tip before it is called a regression; co-installed-dependency reds are
  almost always pre-existing.
- **odoo-code-review surfaces the lint gate in the verdict.** The `### Lint gate (pylint-odoo)` slot
  reports PASS / FAILED / SKIPPED; a soft-degraded (toolchain-absent) run reads SKIPPED and must not
  be reported as a clean Python pass - an unrun gate is not a green gate.
- **odoo-code-review Phase 0 detects a sibling git worktree.** When `WORKTREE_PATH` is supplied it
  diffs there (`git -C <path> diff`) instead of cwd, so changes living in an `odoo-forward-port`
  worktree are no longer silently reviewed as clean. `verify-backend.sh` gains `VERIFY_BACKEND_GIT_DIR`.
- **odoo-intake no longer double-gates a skill that owns a stronger gate.** When a routed skill opens
  with its own STOP plan gate (e.g. `odoo-forward-port` P0 per-commit plan), intake launches it
  directly instead of emitting a redundant soft-plan-gate.

### Added

- **forward-port symbol-survival class (g): ORM `create`/`write` dict-key field-literal scan.** Over
  all merged-touched `.py` (production call sites + test helpers), each dict key is cross-checked per
  field via `entity_lookup(kind='field')` to catch a renamed/removed field or a Many2one->Many2many
  type flip that pyflakes cannot see.
- **forward-port P5 optional `--test-tags` narrowing.** When the untagged closure suite is
  impractically large, the run may narrow to touched modules + their direct dependers - never to the
  edited module alone, which would hide a broken downstream-depender test.
- **odoo-onboarding persists a verify-environment cache** (`verify_python`, `addons_path`) into
  `.odoo-ai/context.md` so P5 / run / verify steps read it instead of re-discovering the interpreter
  and addons-path each time; the SSOT remains `~/.odoo-ai/instances.toml`.

## [3.18.0] - 2026-06-20

### Added

- **New `odoo-instance-ops` agent + `odoo-instance` skill** for end-to-end Odoo instance lifecycle
  (create, drop, init-modules, update-modules, run-tests, ensure-up, status) across all series v8+.
  Allocator B2 model: reserve-only acquire, Odoo create-on-init, through-Odoo drop via `odoo_db.py`
  and `55-instance-ops.sh`. Per-version CLI grounding via OSM `cli_help` with local-source fallback.
  Persistent logs at `${ODOO_AI_HOME:-$HOME/.odoo-ai}/logs/`; parseable output lines `LOG_PATH=`, `STATUS=`,
  `TEST_RESULT=` forwarded in the canonical `instance-ops` handoff block.

## [3.17.1] - 2026-06-20

### Added

- odoo-i18n: translate into a LIST of target languages in one run (default vi_VN) instead of a single hard-coded language. P0 resolves the language list by precedence (explicit args > ~/.odoo-ai/i18n.json default_languages > existing <lang>.po filenames > res.lang active=True > default vi_VN) and echoes the source before the approval STOP.
- odoo-i18n: add a machine-global language registry ~/.odoo-ai/i18n.json ({"default_languages":[...]}), seeded idempotently by the odoo-setup instance-profile step; documented in commands/odoo-setup.md and docs/setup.md.
- odoo-i18n: document a per-language loop order in the recipe (.pot exported once per module, language-agnostic; .po / glossary / validation per language) plus per-language artifact naming (glossary-tm-<lang>.json, translation-report-<lang>.json, consistency-audit-<lang>.md).
- odoo-i18n: fix the v19 i18n example filenames in the recipe so the export and import lines agree (-o and -w now both use <lang>.po).

## [3.17.0] - 2026-06-20

### Added

- **New `odoo-i18n` skill + `odoo-translator` agent (closes #76).** A dedicated spawner skill for
  Odoo translation work (`.pot`/`.po`) usable by any workflow - forward-port, new-module/feature
  development, bug-fix. Non-destructive recipe (SSOT `skills/odoo-i18n/references/i18n-recipe.md`):
  `polib` translation-memory merge (`po.merge(pot)`) that preserves existing `msgstr`, isolated-DB
  per-module export with `-i <module> --skip-auto-install` (Odoo >=17; isolated-DB-per-dependency-order
  for <17) to avoid auto-install noise, non-empty-`msgstr` regression via `polib` (not `grep`),
  placeholder-integrity check, and validation by Odoo `-u` reload (not `msgfmt`). Instance-mandatory
  (no no-DB workaround); consistency audit is advisory (safe for independent VN circular regimes).
- **`Terminology consistency` guidance** added to `coding_guidelines/{14..19}.0/python.md` - look up
  the canonical term (core+deps TM / `.odoo-ai/glossary.yml` / OSM `entity_lookup` field.string)
  before coining a new label.
- Invariant test gates `tests/test_forward_port_hardening.py` and `tests/test_odoo_i18n.py`.

### Changed

- **`odoo-forward-port` hardening (closes #90).** P3.5 symbol-survival now covers 6 auto-merge-silent
  blind-spots (test base-class signature drift, file-existence refs, dynamic `ref()`/xml_id, Python
  import survival, AST `pyflakes` scan, `installable`-flag transitions) and includes `tests/` files.
  New P4.5 pre-adapt drift scan with a "test files collect cleanly" acceptance gate. P5 verify adds
  `--skip-auto-install` + `--http-port`, per-module `Loading module` parse, transitive-deps breadth,
  and baseline-fail attribution. P7 review made mandatory for grafted engines (enumerate every code
  path, cross-check static-review bot, attribution diff vs `origin/<target>`). The destructive i18n
  re-export caveat is replaced by a dispatch to the new `odoo-i18n` skill. New `installable:False`
  lint-only lane (dormant modules get lint/syntax fixes only, no logic review). `odoo-coding` emits
  `SUGGESTED_NEXT: odoo-i18n` after new-module or translatable-string work.

### Fixed

- `odoo-backend-debugger` / `_shared/debug-method.md`: a `0 failed, N error(s)` test result (setUpClass
  crash) is no longer read as a pass - tests did not run; never conclude "transient" without a
  deterministic red->green toggle.

## [3.16.2] - 2026-06-20

### Fixed

- `/odoo-plan-upgrade` now routes through `/odoo-intake` Phase P so the workflow's `on_complete`
  design handoff (`needs_design == true` -> `odoo-solution-design`) auto-advances under the run-driver
  instead of degrading to a human suggestion when the command is run directly. Closes #93.
- `check_workflows.py` driver-required warning is now sentinel-aware: a command declaring the
  `engages-run-driver` marker clears the warning, while a command that dispatches a driver-required
  (`on_complete`) workflow directly still trips it. Added `tests/test_check_workflows_driver.py`
  (red-green: sentinel-less command warns, sentinel command clears, plus a real-repo regression guard).

## [3.16.1] - 2026-06-20

### Changed

- Merged the forward-port pipeline into a single skill: `odoo-run-forward-port` is renamed
  to `odoo-forward-port` and absorbs the former command shim (argument schema, when-to-use,
  examples). `/odoo-forward-port` now invokes the skill directly.

### Removed

- The `odoo-forward-port` command shim (`commands/odoo-forward-port.md`); its `/odoo-forward-port`
  entry point is preserved by the renamed skill of the same name.

## [3.16.0] - 2026-06-20

### Changed

- **Relax the subagent-orchestration model to match Claude Code's multi-level nesting**
  (subagents may now spawn subagents, hard cap depth 5). The plugin no longer enforces a
  self-imposed "flat depth-1" model: removed every depth label (`depth0-only`,
  `depth-2 ceiling`, "never invoke from inside a subagent", "main-agent-only") across
  skills, agents, commands, docs, hooks and the generated orchestration map/digest.
- Subagent launching is now described generically as "launch subagent" instead of
  prescribing the `Agent tool` by name; the architectural `Skill tool` vs `Agent tool`
  dispatch distinction (skills are loaded via the Skill tool, raw agents via the Agent
  tool) is kept as accurate documentation.
- Repurpose `snippets/nesting-guard.md` -> `snippets/worker-brief.md`: drop the depth/
  nesting guard, keep the non-depth worker rails (OSM grounding + worktree git-isolation).

### Removed

- The `depth_policy` orchestration field (plus its `check_orchestration.py` validator,
  the generated `ORCHESTRATION-MAP.md` column and the digest line) - it was a duplicate
  of `spawn_class`.
- The `disallowedTools` spawn/skill locks (`Agent`, `Task`, `Skill`) on all 8 agent
  bundles - agents inherit the full tool surface and the harness depth cap is the only net.
- The flat-depth test guards that protected the retired model (`test_agent_frontmatter`
  Agent-in-disallowed assert, `test_agent_depth_rule_guard`, `test_agent_skill_invocation_guard`,
  `test_wi_brief_nesting_rule_present`); the principal-branch-lock and human-confirm-merge
  wave guards are kept.

### Fixed

- Ground the forward-port frontend adapt leg against `odoo-frontend-fidelity.md`
  (closes a pre-existing `orchestration-check` design-system gap).

## [3.15.0] - 2026-06-19

### Added

- **OSM test surface in the tool generator** - register the 6 test-writing tools from
  odoo-semantic-server PR #323 (`find_test_examples`, `tests_covering`,
  `test_class_inspect`, `test_base_classes`, `test_coverage_audit`, `js_test_inspect`)
  and the 2 test resources (`odoo://{version}/test/{module}/{class_name}`,
  `odoo://{version}/testcoverage/{model}`) into `generator/server-surface.json`
  (`server_version` 0.13.1 -> 0.15.0, 25 -> 31 tools, 7 -> 9 resources).
- Declare the test tools in `generator/skill_tool_deps.json` for the auto-gen skills
  `odoo-solution-design`, `odoo-run-forward-port`, `odoo-debug` and
  `odoo-deprecation-audit`, bumping their `min_server_version` to 0.15.0; regenerate the
  `## MCP tools` blocks, snippets and orchestration map via `make gen`.

### Changed

- `suggest_pattern` gains an optional `category` parameter and `module_inspect` documents
  the `method='tests'` discriminator (metadata refresh from PR #323). The
  `module_inspect` description refresh propagates to every skill block that lists it.
- **Ground the test surface across the code/test skills and agents** - wire the OSM PR #323
  test tools into the existing grounding points so agents stop reinventing tests, picking
  the wrong base class, or emitting `cr.commit()` inside `TransactionCase`:
  - `odoo-test-writing`, `odoo-coding`, `odoo-qa-suite` - base-class selection via
    `test_base_classes` (carries the `cr.commit()` FORBIDDEN contract), coverage baseline
    via `tests_covering`/`test_coverage_audit`, test-only search via `find_test_examples`,
    helper inspection via `test_class_inspect`.
  - `odoo-coder`, `odoo-frontend-coder` - coverage pre-check before dispatching the
    test-author; a JS Test Grounding mini-protocol (`js_test_inspect` framework detection
    plus `find_test_examples` with `kind='js'`).
  - `odoo-code-review`, `odoo-debug`, `odoo-code-reviewer`, `odoo-backend-debugger` -
    evidence-ground the "missing test" finding and the regression-test spec instead of
    guessing; flag `cr.commit()` inside test code.
  - `odoo-solution-design`, `odoo-solution-architect` - §7 test strategy grounded in OSM.
  - `odoo-run-forward-port` - P3.5 test-survival check so a test referencing a symbol
    deleted on the target version is caught instead of silently auto-merged.
  - `odoo-deep-survey` maps test
    blast-radius; `odoo-intent-extractor` grounds test-class base chains;
    `odoo-deprecation-audit` detects deprecated test APIs (`SavepointCase`, QUnit -> Hoot).
- Wiring corrected against live OSM behavior: `find_test_examples` kind enum is
  `transaction|http|form|js` (no `python`); `SavepointCase` is a deprecated alias still
  present in v16+ (not a removal); `test_class_inspect` returns base chain + cursor
  contract, not setUpClass fixture contents; `test_coverage_audit` reports field-level gaps
  only; JS is QUnit on v17 and Hoot on v18+.
- `suggest_pattern(category='test')` is intentionally NOT wired: the server returns empty
  (test patterns not yet seeded) - tracked as a follow-up issue against odoo-semantic-server.

## [3.14.2] - 2026-06-19

### Added

- **Example-tool-call required-param gate** (`tests/test_agent_facing_guidance.py`) - new
  `test_example_tool_calls_pass_all_required_params` asserts every concrete example tool call in
  `skills/`, `agents/`, `snippets/`, `docs/` supplies ALL required params per
  `generator/server-surface.json` (not just valid param names). Uses slot-based positional coverage
  (a param is satisfied when named or when a positional fills its slot in the tool's canonical
  `example_call`), so tools that interleave an optional positional between required ones
  (`entity_lookup`, `profile_inspect`, `lint_check`, `cli_help`) are handled correctly. Ellipsis
  sketches (`...`/`…`) stay exempt. Closes the gap where an example missing a required param
  (e.g. `model_inspect` without `method=`) passed CI but was rejected by the OSM server at runtime.
- **Kind-conditional required-param gate** (`tests/test_agent_facing_guidance.py`) - new
  `test_example_tool_calls_pass_conditional_required_params` enforces `entity_lookup`'s kind-dispatched
  discriminators (ADR-0028): `kind='field'` needs `model=`+`field=`, `kind='method'` needs
  `model=`+`method_name=`, `kind='view'` needs `xmlid=`, `kind='module'`/`'pattern'` needs `name=`. Rules
  are data-driven from a new `conditional_required` map in `generator/server-surface.json`. Catches the
  class where an example is gate-clean on universal required params but uses the wrong/absent kind
  discriminator (e.g. `entity_lookup(kind='field', name=...)`), which the OSM server rejects at runtime.
  Pipe-alternation (`kind='a'|'b'`), placeholders, and `...` sketches are skipped/exempt.

### Fixed

- **21 example tool calls missing a required param** across 13 files - added the missing discriminator
  (`module_inspect` -> `name=`, `model_inspect` -> `model=`/`method=`) so copied examples are
  runtime-valid. Doc-only (examples in skills/agents/snippets/docs prose); no runtime behavior change.
- **`entity_lookup` kind-conditional discriminator examples** - fixed `entity_lookup(kind='field', ...,
  name=...)` -> `field=...` (OSM rejects `name=` for `kind='field'`) and converted illustrative/
  comparison-prose `entity_lookup(kind='method'/'field'/'view', ...)` shorthands to `...` sketches.
- **`lint_check` surface drift** (`generator/server-surface.json`) - moved `code` from `optional_params`
  to `required_params` to match the live OSM schema (`code` is required); regenerated the Cursor/OpenAI/
  Gemini tool-surface snippets accordingly. Strengthens the required-param gate for `lint_check`.

## [3.14.1] - 2026-06-19

### Added

- **Security Pitfalls coding-guideline doc** (`skills/_shared/coding_guidelines/<ver>/security.md`)
  for every supported series 14.0-19.0 - the secure-coding companion to `python.md`, extracted
  from the official Odoo `security.rst#security-pitfalls` (v14 from `reference/addons/`, v15-19
  from `reference/backend/`). Covers Unsafe Public Methods, Bypassing the ORM / SQL injection,
  domain injection (`Domain`, v19), Unescaped field content / `t-raw` XSS, `markupsafe.Markup`
  (v17+), Escaping vs Sanitizing, Evaluating content / `safe_eval`, and Accessing object
  attributes / `getattr`. Each file is self-contained per the per-version convention.

### Changed

- The six per-version `python.md` warnings that pointed at a non-existent "Security Pitfalls
  (reference/security/pitfalls)" section now resolve to the local `security.md` in the same
  directory - closing a 6-way dangling reference.
- `security.md` is wired into the mandatory read-before-write set: the Round-1 topic-file
  enumeration of `odoo-coder`, `odoo-frontend-coder`, `odoo-code-reviewer`, and
  `odoo-solution-architect`, the backend list in `snippets/read-before-write-contract.md`, and
  the "Table of contents" + "By task" rows of every `coding_guidelines/<ver>/INDEX.md`.

### Fixed

- Replaced the dangling `scripts/verify-guidelines.sh` reference (a script that never existed)
  in `coding_guidelines/INDEX.md` and `snippets/read-before-write-contract.md` with the real
  pre-push gates `scripts/verify-backend.sh` and `scripts/verify-frontend.sh`.
- Corrected upstream bugs in the v19 "Bypassing the ORM" code example (`x[x]` -> `x[0]`, added
  the missing closing bracket) carried into `19.0/security.md`, annotated inline.

### Tests

- `tests/test_execute_agent_hardening.py` gains a "B4" section asserting each `security.md`
  exists with a `# Security Pitfalls` heading, each `python.md` warning resolves locally (no
  `reference/security/pitfalls`), the four code agents + the contract snippet name `security.md`,
  the new docs are ASCII-hyphen-only, and `verify-guidelines.sh` is gone.

## [3.14.0] - 2026-06-18

### Added

- **`/odoo-forward-port` command** (`commands/odoo-forward-port.md`) - thin shim for
  continuous and one-shot forward-port workflows; accepts `<source-ref> <target-branch>
  [--scope] [--since] [--one-shot]` and resume-checks `checkpoint.json` before dispatching
  to the `odoo-run-forward-port` skill orchestrator.
- **`odoo-intent-extractor` agent** (`agents/odoo-intent-extractor.md`) - read-only
  per-commit intent extraction used in Phase 1 of the forward-port pipeline; model is
  `sonnet` by default with caller-level override at dispatch; `disallowedTools` blocks
  `Agent`, `Task`, and `Skill` to enforce the read-only contract.
- **`odoo-run-forward-port` skill** (`skills/odoo-run-forward-port/SKILL.md`) - 8-phase
  forward-port orchestrator (SSOT): P0 plan-gate, P1 parallel intent-extract, P2
  4-outcome classify, P3 merge --no-commit, P3.5 symbol-survival-check (autosilent-break
  gate), P4 test-first adapt (serial per commit), P5 per-batch verify, P6 merge-gate,
  P7 PR + review. Merge-keep-SHA protocol: outcome (a)/(d) commits merge without adapt
  diff; worktree isolation throughout.
- **Snippet `fp-intent-4outcome`** (`snippets/fp-intent-4outcome.md`) - SSOT 4-outcome
  classification table for forward-port commits (skip / 3-way+adapt / re-implement /
  skip-new-module).
- **Snippet `fp-symbol-survival-check`** (`snippets/fp-symbol-survival-check.md`) - SSOT
  Phase 3.5 autosilent-break gate: OSM-ground every symbol on the source side of
  conflicted + merge-clean-but-source-touched files; symbol absent in target forces bucket
  b/c/d, blocking silent field-break absorption.
- **Snippet `fp-merge-absorption`** (`snippets/fp-merge-absorption.md`) - merge-keep-SHA
  protocol and per-batch verify toggle; codifies the skip-code-still-merges rule (outcome
  a/d) and the RED-then-GREEN confirm-by-toggle gate for FP-delta tests.
- **Snippet `fp-installable-false`** (`snippets/fp-installable-false.md`) - new-module
  forward-port handling: set `installable: False`, comment out `auto_install` and
  `application`, run only lint; tracks the migration-rename gate
  (`installed < parse(dir)`).

### Changed

- **`odoo-test-writing`** gains a new `adapt` mode for forward-port test forwarding:
  translates API calls to the target version, strips source-snapshot assertions, and
  confirms RED-on-target before handing back to the adapt phase. Reference detail in
  `skills/odoo-test-writing/references/fp-adapt-mode.md`.
- **`odoo-version-diff`** gains a reference to the FP 4-outcome mapping
  (`snippets/fp-intent-4outcome.md`) so version-diff callers can bucket findings
  consistently with the forward-port pipeline.
- **`odoo-code-review`** gains pitfall #11 (test-coupled-to-src-API): flag tests that
  hard-code source-version field names or method signatures as HIGH when reviewing
  forward-ported code.
- **`snippets/test-first-contract`** gains a forward-port RED-on-target paragraph:
  a test that passes without modification on the target branch is not a forwarded test,
  it is a tautology - confirm RED before adapting.

## [3.13.0] - 2026-06-18

### Added

- **Concurrent Odoo instance allocator** (`plugins/odoo-ai-agents/scripts/lib/allocator.py`) - a
  deterministic, version-agnostic lease allocator so many subagents across many concurrent Claude
  Code sessions stop colliding on the single declared `db_name`/`http_port`. Each caller gets either
  an isolated **ephemeral** database (auto `createdb` on acquire, `dropdb` + filestore cleanup on
  release/GC; degrades to exclusive when the DB role lacks `CREATEDB`), an **exclusive** lease on the
  declared instance (single holder + pooled ports), or a lease-free **readonly** handle.
  Coordination is an atomic RMW under an `fcntl.flock`-guarded registry at
  `${ODOO_AI_HOME:-$HOME/.odoo-ai}/runtime/`; stale leases are reclaimed opportunistically at each
  acquire (dead-pid same-host + TTL). The allocator returns resource facts only (db, ports, token);
  consumers build the `odoo-bin` command and map ports to CLI flags via `cli_help` at runtime, so
  future Odoo CLI changes never touch the script. Subcommands `acquire`/`release`/`heartbeat`/`gc`/
  `list` emit shell-eval `ALLOC_*` lines. Design: `docs/reference/INSTANCE-ALLOCATION.md`; 12
  behavior tests in `tests/test_allocator.py` (the Postgres `createdb`/`dropdb` path skips when no
  local PG). Wired into the backend/frontend coders (DB-touching `odoo-bin` runs acquire an ephemeral
  DB, then release), the resolution snippets (`instance-resolution.md` "Allocate, don't just
  resolve"; `resolve_instances.sh` `_odoo_ai_runtime_dir` SSOT; `venv-resolution.md`),
  `skills/_shared/concurrency-guard.md`, `skills/odoo-coding/SKILL.md`, and
  `docs/reference/ODOO-TESTING.md`.
- **Shared live-render target wired into the allocator** - a new non-exclusive `shared` mode plus a
  `query --series` discovery subcommand let `scripts/setup-steps/50-instance-spinup.sh` register the
  spun-up server (its actual bound port + the live server pid; `created_db=false` so gc never drops
  the declared DB) and let `snippets/instance-resolution.md` discover that live port across sessions
  before falling back to the static `http_port`. The four visual consumers (`odoo-ui-reviewer` /
  `odoo-ui-debugger` / `odoo-visual-regression` / `odoo-demo-recording`) inherit it through the
  resolution snippet with no per-consumer edits; registration is best-effort and degrades to plain
  spin-up when the allocator is absent. A concurrent same-series start is benign (the loser loses the
  OS port bind and both sessions attach to the one live server).

### Changed

- **Engineering agents hardened and compacted** (`odoo-coder`, `odoo-solution-architect`,
  `odoo-frontend-coder`, `odoo-code-reviewer`). New normative guidance - Domain Knowledge
  Activation, Module Ownership / dependency-direction integrity (incl. the CE/EE bug-fixes-only
  policy), Code Quality Standards (flake8 / ESLint as functional requirements), solution/module
  Acceptance Criteria, and a per-module-vs-synthesis review mode - while the preloaded
  system-prompt token cost was reduced by tightening prose (agent bodies are rewrite-only, so no
  relocation). `odoo-coder`'s `disallowedTools` was narrowed to block only `Agent`, so it can invoke
  the `odoo-test-writing` skill for the test-first loop. `odoo-ui-debugger` / `odoo-ui-reviewer`
  gained a "headless by default, headed only on request" browser-mode section.
- **`odoo-code-reviewer` now reviews intent + domain + TDD conformance, and is compacted 299 -> 183
  lines.** It gained a Domain Knowledge Activation section, an intent / business-value lens, and a
  TDD-conformance step: when the dispatch brief carries `DESIGN_DOC: <path>` (wired through
  `skills/odoo-code-review`), the reviewer verifies the code against the design's Intent & Business
  Value (section 1) and Acceptance Criteria (section 9, solution + per-module) and emits a
  `### TDD Conformance` block - an unmet criterion or a code-vs-intent divergence is a HIGH/CRITICAL
  finding.
- **No more hardcoded `17.0` version default.** Across agents, personas, skills and snippets the
  example tool-calls now use a `<version>` placeholder, and the agents STOP and ask when the target
  Odoo version is ambiguous instead of silently assuming v17.
- **`odoo-coding` dispatch brief slimmed to run-specific params only** - the per-module procedure is
  stated once in the agent system prompt (SSOT). `tests/test_execute_agent_hardening.py` was
  repurposed from a brief-snapshot assert to a behavior assert.
- **Repo-wide ASCII-hyphen normalization** (em-/en-dash -> `-`) across docs, skills, agents,
  snippets, workflows and tests.

### Fixed

- **Profile-name correction** of an internal profile name to its standard profile in
  `generator/server-surface.json`, `hooks/detect-intent.sh`, `docs/reference/workflow-harness.md`
  and several skills/snippets.
- **Skill-name consistency** `odoo-test-writer` -> `odoo-test-writing` (skill directory rename plus
  all references in docs, agents, skills, snippets and tests).

## [3.12.0] - 2026-06-16

### Added

- **`/odoo-setup` runs an interactive checkbox menu when given no arguments** -
  `plugins/odoo-ai-agents/commands/odoo-setup.md`. You no longer need to remember any flag: type
  `/odoo-setup` and pick what to do from an `AskUserQuestion` multi-select (browser automation stack /
  declare + spin up a local instance / reset `instances.toml`). The filter arguments
  (`all`/`browser`/`runtime`/`permissions`/`instance`/`--reset`) remain as optional shortcuts.
- **New setup step `47-instance-reset.sh`** - backs up `instances.toml` then writes a clean file,
  dropping dead/legacy entries; `--hard` wipes all instances. Reset-only (`--reset` filter); its
  `check` is always-satisfied so the `all` loop never triggers it.
- **New library `scripts/lib/osm_repo_map.py`** - normalizes any git remote URL (SCP/SSH/HTTPS) to a
  single match key and builds SSH clone commands (`-b <branch> --no-single-branch`, `odoo<major>` dir).

### Changed

- **The `/odoo-setup` instance cluster is now OSM-grounded and propose-then-confirm** instead of
  auto-deciding. It asks the Odoo Semantic index for versions -> profiles -> repos, spawns a read-only
  scan to map each repo/venv to a local path, and confirms every mapping with the user before any file
  is written (5 confirm gates). When the index is unavailable it degrades to a user-declared mode.
  `addons_path` ordering is own-repos-first -> ancestor -> core-last (Odoo resolves modules
  first-wins), reorderable at the confirm gate. The hard rule "do not spawn a subagent" is replaced by
  "spawn a read-only scan only; all file mutations go through the deterministic step scripts".
- **Setup step `40-instance-profile.sh` no longer auto-discovers-and-writes.** `apply` requires a
  confirmed `ODOO_AI_PROFILE_SPEC` (validated upfront - no partial writes) and refuses to write
  without it.
- **Setup steps `45-venv.sh` / `50-instance-spinup.sh` hardened.** `45` records the `python` field only
  after `import odoo` succeeds and accepts multiple `--requirements`; `50` validates the interpreter
  and database reachability before launch and fails loudly instead of polling a doomed start.

## [3.11.5] - 2026-06-16

### Changed

- **`instances.toml` is now machine-global, resolvable from any working directory**
  (`plugins/odoo-ai-agents/scripts/lib/resolve_instances.sh`). Previously the setup steps wrote and
  read `<cwd>/.odoo-ai/instances.toml`, so an execute-agent running in a different repo could not
  discover an Odoo instance declared elsewhere - yet the declared instances are a property of the
  HOST, not the project. The instance profile now lives at the machine-global
  `~/.odoo-ai/instances.toml` (override with `ODOO_AI_HOME`, or an explicit full-path
  `ODOO_AI_INSTANCES`). Resolution is global-wins: `$ODOO_AI_INSTANCES` ->
  `${ODOO_AI_HOME:-$HOME/.odoo-ai}/instances.toml` -> a project-local `./.odoo-ai/instances.toml`
  (transitional fallback). Steps `40`/`45`/`50` share the new resolver; `40 apply` migrates an
  existing project-local file to the global path once (idempotent copy, never clobbers) and writes a
  defensive `~/.odoo-ai/.gitignore`. Every other `.odoo-ai/` artifact (`context.md`, `survey/`,
  `worklog/`, ...) stays project-scoped. The resolver is bash 3.2-safe (macOS) and covered by new
  tests in `tests/test_setup_instances.py`. Agent/skill/doc guidance updated; see the new
  `plugins/odoo-ai-agents/snippets/instance-resolution.md`.
- **Agents that RUN Odoo now have an interpreter-discovery pointer** - new
  `plugins/odoo-ai-agents/snippets/venv-resolution.md` documents how to resolve the venv `python`
  to run `odoo-bin` (scaffold / `--test-enable`) / tests / migrations: the matching instance's
  `python` field (via `instances_io.py read`) -> `$ODOO_PYTHON` -> system `python3` (last resort),
  the same chain `50-instance-spinup.sh` uses. Wired into `odoo-coding` (the `odoo-bin scaffold`
  step), `odoo-test-writing`, and `odoo-data-migration`. Also finishes the instance-resolution wiring
  in `odoo-demo-recording` (it now falls back to the machine-global `instances.toml` instead of
  immediately asking the human).

## [3.11.4] - 2026-06-16

### Fixed

- **Playwright browser deps now install correctly across the supported Ubuntu LTS line
  (22.04 / 24.04 / 26.04) and macOS 13+** (`plugins/odoo-ai-agents/scripts/setup-steps/20-browser-deps.sh`).
  Playwright is now pinned via `PLAYWRIGHT_PIN` (default `1.61.0`, the first release that supports
  Ubuntu 26.04 per microsoft/playwright#40117, and still valid on 22.04/24.04 and macOS). The
  previous unpinned `npx -y playwright install` resolved to whatever the local npx cache held (e.g.
  1.60.0), which cannot install Chromium on Ubuntu 26.04. The pinned Chromium build is shared by the
  `pagecast` server, so this covers pagecast too. A new CI matrix
  (`.github/workflows/validate.yml` -> `browser-deps`) runs the real install plus a headless
  Chromium launch on ubuntu-22.04, ubuntu-24.04, ubuntu-26.04 (public preview), and every macOS
  version GitHub still hosts a runner for - macos-14 / macos-15 / macos-26 (arm64) plus
  macos-15-intel (x86_64). (macos-13 is not used: GitHub retired that runner image on 2025-12-08,
  so any job pinned to it queues forever; the binary-only macOS path still works on macOS 13+.)

### Changed

- `20-browser-deps.sh apply` now also installs Chromium's shared system libraries on apt-based
  Linux: automatically via `playwright install-deps` when passwordless `sudo` is available,
  otherwise it prints the exact command to run (it never runs sudo silently). `check` now probes
  those libraries by real soname, so a host that has the browser binary cached but the libraries
  missing is correctly reported as not-ready instead of being skipped. macOS, Windows, and non-apt
  Linux keep the binary-only path unchanged.

## [3.11.3] - 2026-06-14

### Fixed

- **Killed the recurring `undefined is not an object (evaluating 'modules')` crash** that hit the main
  agent whenever it dispatched `odoo-coding` (and, by imitation, other tasks) through the Claude Code
  Workflow (JS) tool. Root cause: `odoo-coding/SKILL.md` shipped a JS Workflow script that destructured
  the `args` global with no guard, no invocation example, and a resume example that omitted `args` -
  so `args` arrived `undefined` (passed as a JSON string, omitted, or dropped on resume) and the script
  crashed on the first `args` access. The Workflow tool always needs a JS script and `args` is
  `undefined` when not provided, so the fragile path was removed rather than patched.

### Changed

- **`odoo-coding` now dispatches the coder agents via the Agent tool exclusively, in model-weighted
  batches** (SSOT `skills/_shared/concurrency-guard.md` Mode B), instead of a JS Workflow pipeline.
  Test-author isolation is
  preserved (two sequential Agent calls - no JS needed). Trade-off accepted: true rolling-window becomes
  a model-weighted batch barrier per round, and `resumeFromRunId` is gone (resume = re-dispatch the
  BLOCKED modules as fresh Agent calls).
- `docs/reference/workflow-harness.md`: added an invariant - this plugin does NOT use the Claude Code
  Workflow (JS) tool; all fan-out is Agent-tool / Skill-tool / `run-driver`. README, ORCHESTRATION-MAP
  (regenerated from `generator/skill_tool_deps.json`), `concurrency-guard.md`, and `wave/SKILL.md`
  updated to match.

### Removed

- The inline JS Workflow script and all "Workflow tool / rolling-window pipeline" dispatch guidance from
  `odoo-coding/SKILL.md` (~376 net lines). `tests/test_concurrency_guard_ssot.py`:
  `test_odoo_coding_passes_model_explicitly_on_both_paths` -> `test_odoo_coding_passes_model_explicitly`
  (a single dispatch path now).

## [3.11.2] - 2026-06-14

### Changed

- **Agents now get the FULL odoo-semantic surface, drift-proof.** Every `agents/*.md` drops its
  enumerated `mcp__odoo-semantic__*` `tools:` allowlist and instead omits `tools:` (inherit the full
  tool surface dynamically) + a minimal `disallowedTools` denylist. When the OSM server adds/renames a
  tool, agents pick it up automatically - no `server-surface.json` snapshot edit, no PR, no drift. The
  enumerated allowlist could never track the live server (the snapshot is hand-maintained), so this
  replaces it with dynamic inheritance. `disallowedTools` blocks only spawn (`Agent`/`Task`) on every
  agent, plus `Skill` on the 5 agents that must not invoke skills (kept for `odoo-frontend-coder` /
  `odoo-solution-architect`, which invoke `odoo-frontend-design`). Write/Edit are NOT blocked - every
  agent writes artifacts (worklog/report/design-doc/source).
- **Fixed a latent bug:** `odoo-backend-debugger`, `odoo-ui-debugger`, `odoo-ui-reviewer` instructed
  "APPEND your worklog" but lacked `Write` in their allowlist (could not actually write). Inheriting the
  full surface restores `Write`, so the worklog contract now works.
- **`odoo-code-reviewer`:** replaced the hard-coded 11-tool step-by-step OSM usage list with a general
  directive ("you have the full surface - pick whatever fits, no fixed tool list"); review logic,
  severity rules, and snippet wiring unchanged. Stale "tool allowlist above" guard prose in all agents
  updated (there is no allowlist anymore).
- `generator/skill_tool_deps.json`: dropped the vestigial `agents:` section (agents inherit, not
  enumerated). Tests updated to the new agent contract (`disallowedTools` carries the no-spawn guard;
  OSM is inherited).

## [3.11.1] - 2026-06-14

### Changed

- **Compressed all 41 SKILL.md bodies + 7 agent system-prompts to cut token-per-invoke.** Structure
  refactor (no behavior change): reference-only blocks (worked examples, output-format templates,
  lookup tables, the brl Phase-E deliverable templates, the wave Mode-B dispatch loop) were relocated
  to per-skill `references/` files behind a one-line `${CLAUDE_PLUGIN_ROOT}/...` pointer (progressive
  disclosure - loaded on demand, not every invocation), and verbose prose was tightened. Agents are
  rewrite-only (their body is a preloaded system prompt, so no relocation). Skill bodies -25.0%
  (645,872 -> 484,526 B), agent bodies -16.6% (160,026 -> 133,507 B); ~188 KB removed from the
  on-invoke load. Frontmatter/descriptions byte-identical (triggering unchanged); all generated tool
  blocks untouched; full `pytest tests/` green.
- **`odoo-intake`: added a "Your role - orchestrator, not implementer" section** at the top of the
  body - frames the main agent as the team leader that gets work done by invoking the right skill
  (Skill tool), launching an agent directly only when no skill fits, and owning orchestration +
  decisions rather than hand-implementing.

## [3.11.0] - 2026-06-13

### Added

- **`hooks/auto-approve-browser.sh` (PermissionRequest hook).** Auto-approves the plugin's own
  browser MCP tools in-session, closing the window where SessionStart-applied permissions only take
  effect after a restart (Claude Code finalizes permissions before SessionStart fires). Stays silent
  (pass-through) for any non-plugin tool; opt out with `ODOO_AI_NO_AUTO_PERMS=1`.
- **`scripts/bump-version.sh auto` + `make bump` / `make bump-dry`.** Deterministic version-bump
  classifier that makes the existing policy operational: a `feat:` commit or a newly added
  command/skill/agent file -> minor; fix/refactor/docs/chore -> patch; `type!:` or `BREAKING CHANGE:`
  footer -> major. A human may still name an explicit `X.Y.Z` (natural-language override). The commit
  range anchors on the last `VERSION` change, not the (stale) `v*` tags.

### Fixed

- **Browser MCP `-headed` tools no longer prompt on every call.** The permission allow-list is now
  DERIVED from `.mcp.json` (the single source of truth) and lists every server - all three `-headed`
  variants included - fixing a drift where only the 3 base servers were allow-listed. A permission
  rule `mcp__<server>` matches at the `mcp__<server>__` boundary, so it never covered the distinct
  `-headed` servers; each needs its own entry.

## [3.10.0] - 2026-06-13

### Added

- **Two-variant browser MCP servers (headless default + headed on request).** Each browser backend
  (chrome-devtools, playwright, pagecast) now ships TWO servers: a headless default (`<name>`, passes
  `--headless`) and a visible `<name>-headed` variant - 6 servers total. The AI agent selects the
  `-headed` variant only when the human asks to watch the browser; the choice is which tool it calls
  (NL/AI-driven), NOT an env var or on-disk flag. chrome-devtools + playwright also pass `--isolated`
  so concurrent Claude/Codex/Gemini sessions get a private profile (fixes the "browser already
  running, use --isolated" collision); the headless default makes the visual stack work on
  no-display/CI hosts out of the box.
- **`hooks/ensure-browser-permissions.sh` (SessionStart).** Self-applies the browser MCP tool
  permission prefixes to `~/.claude/settings.json` on every session (idempotent; no-op once present),
  so the visual-UI agents run without a per-tool approval prompt after any install/update. Opt out
  with `ODOO_AI_NO_AUTO_PERMS=1`.

### Changed

- **`odoo-ui-reviewer` / `odoo-ui-debugger` are now self-contained**: they grant the plugin's OWN
  browser prefix (`mcp__plugin_odoo-ai-agents_chrome-devtools__*`) plus its `-headed` variant,
  dropping the implicit dependency on the standalone `chrome-devtools-mcp` plugin. Both default to the
  headless variant and switch to `-headed` only when the dispatch brief carries `BROWSER MODE: headed`.
- **`30-permissions.sh`** allow-lists the plugin-namespaced own prefixes
  (`mcp__plugin_odoo-ai-agents_{chrome-devtools,playwright,pagecast}`), which match both the headless
  and `-headed` variants.

## [3.9.0] - (unreleased)

### Added

- **New opt-in `odoo-deep-survey` skill**: a read-only, multi-phase survey (broad haiku sweep ->
  narrow sonnet dives -> optional opus pass) that `odoo-intake` offers on large / open-ended jobs.
  When the user approves `deep-survey`, it writes a synthesis under `.odoo-ai/survey/` that
  re-informs a sharper Proposed Plan before any code is written (read-only; spawner-agent,
  depth0-only). Skill count 40 -> 41.
- **Two new grounding-contract SSOT snippets** loaded by reference (edit once, not per agent):
  `snippets/read-before-write-contract.md` (read the target version's coding guidelines BEFORE
  writing code and conform on the first pass, not patched against a checklist afterward) and
  `snippets/test-behavior-contract.md` (tests drive the REAL workflow via
  `action_confirm`/`button_validate`/`Form()`/`with_user()` and assert observable outcomes, never
  seeding the terminal state with `create({'state': ...})`).

### Changed

- **`odoo-intake` resolves the Odoo version up front**: it escalates to `odoo-onboarding` to pick
  version/profile when the version is unknown and OSM is reachable (inline-menu fallback), or asks
  for the version + repo path when OSM is down - making the recon and plan context-aware.
- **`odoo-intake` fast-paths review / PR-review and debug intents**: these route straight to
  `odoo-code-review` / `odoo-debug` with no Proposed-Plan block and no Plan Mode.
- **Autonomous fix loop**: on a CRITICAL/HIGH finding, `odoo-code-review` / `odoo-debug` now drive
  the fix on their own through `odoo-coding` and re-review to verify (review -> code -> review),
  bounded to 3 rounds then escalates.
- **Agent identity priming**: each agent is primed with its own identity at the start of its run.
- **Plugin-wide removal of private-vault citations**: the ETHOS and Iron-Law references that named
  a private vault are renamed to in-plugin concept names - Anti-rationalize gate, Root-cause-first
  rule, and Pre-wave gate - so the public plugin is self-contained.
- **Skill-conflict resolution consolidated**: the `odoo-coding` legacy-JS-vs-OWL paradigm rule
  (previously §4.4 of the routing matrix) now lives in the generated
  `docs/reference/ORCHESTRATION-MAP.md`, which also points to
  `skills/odoo-intake/references/collision-zones.md` for the full collision policy.

### Removed

- **`docs/reference/mcp-tool-routing.md` deleted** (was 437 lines, generator-managed): the
  static-vs-live guidance it carried is already injected by the MCP server and duplicated in every
  skill's `## MCP tools` block + the IDE snippets, and its tool/persona/param tables duplicated the
  live `tools/list` schema and per-agent tool whitelists. `gen_surface.py` no longer emits it.
- **Execute-agent noise stripped from skill bodies**: the `_Tool surface: server vX._` version stamp
  (28 skill `## MCP tools` blocks, both generated and manual) and the `## Notes for future
  maintainers` roadmap subsection in `odoo-onboarding` carried no signal for an executing agent and
  were removed. The IDE-adapter snippets keep their stamp (they target non-Claude clients).

## [3.8.0] - 2026-06-12

### Added

- **Execute-agent hardening across the design -> code -> review -> debug chain** (#68): six SSOT
  contracts that the relevant agents now load by reference (edit once, not per agent) -
  `snippets/worklog-contract.md` (append-only cross-agent decision log under
  `.odoo-ai/worklog/<run>/`), `snippets/odoo-platform-design-principles.md` (multi-company + branch
  v17+, generic-before-localization, standard app-menu shape), `snippets/bidirectional-impact.md`
  (upstream + downstream impact, direct + indirect), `snippets/demo-data-dynamic.md` (time-relative
  `relativedelta` demo data), `snippets/test-first-contract.md` (red-before-green), and
  `skills/_shared/odoo-module-graph.md` (the shared Odoo module DAG). The five coder / reviewer /
  debugger agents that lacked it gain the `mcp__odoo-semantic__impact_analysis` tool.
- **Test-first loop in `odoo-coding`**: a separate test-author writes a failing test before the
  code for non-trivial modules (the coder self-tests for trivial ones), feeding a bounded
  `code -> review+test -> code` loop; `odoo-code-review` gates test coverage and loops fixes back to
  `odoo-coding` / `odoo-test-writing`.
- **Module-aware wave batching**: Phase 0 computes the Odoo module DAG, auto-infers work-item `depends_on`
  from module dependencies, and warns on work-items that cross module boundaries.

### Changed

- `odoo-solution-architect` now surveys bidirectional impact, designs dynamic demo data, and checks
  the three platform design principles. The README gains a "Grounding contracts" table, and the
  ChatGPT / Gemini / Cursor instruction ports gain a self-contained Odoo Design Principles block.

### Fixed

- **`odoo-solution-architect` could ship designs that violated coding conventions and named
  non-existent fields / methods**, which every downstream coder then built on. It now reads the
  target version's `coding_guidelines/` like the coders do, and a HARD RULE separates EXISTING
  entities (must be OSM- or disk-verified, never named from memory) from PROPOSED additions (may be
  new, but follow naming conventions and are marked in the data-model / override tables).

## [3.7.0] - 2026-06-11

### Changed

- **Plugin renamed `odoo-semantic-skills` -> `odoo-ai-agents`** (display name "Odoo AI Agent Team"):
  end users should uninstall the old plugin and install the new one -
  `/plugin uninstall odoo-semantic-skills@viindoo-plugins` then
  `/plugin install odoo-ai-agents@viindoo-plugins`. The `odoo-semantic` MCP server and the
  `odoo-semantic-mcp` sibling plugin are **unchanged** - `mcp__odoo-semantic__*` tool references
  continue to work without modification.
- **Skill renamed `intake` -> `odoo-intake`**: the Odoo-specific front door now carries the
  standard `odoo-` prefix, consistent with every other Odoo skill. The bare `intake` namespace is
  reserved for a future domain-agnostic front door that may invoke `odoo-intake` when it detects
  Odoo intent. Update any `/intake` references to `/odoo-intake`.

## [3.6.0] - 2026-06-11

### Changed

- **wave Phase 2 rolling-window (Mode B) + fable escalation** (`odoo-semantic-skills`, #61):
  Wave Phase 2 migrates from cap-3 Agent-tool batching to the Mode B model-weighted budget
  (BUDGET=8, per `skills/_shared/concurrency-guard.md`); cherry-pick stays a serialized depth-0
  critical section and a dependent WI starts only after its dependency is cherry-picked
  (`cherry_picked[dep]` gate, dependent worktrees created lazily). `odoo-debug` Phase 2 and the
  wave end-of-wave review gain a **fable** escalation tier (human-confirm + automatic opus
  fallback) - fable fires only after an inconclusive opus pass, or for a large wave review
  (changed lines > ~1500 or N >= 8 WIs).
  - Deferred: the YAML `model_tier: fable` enum is intentionally NOT added (no consumer needs it;
    CI rejects it loudly). When the first consumer appears, change three places in one commit:
    `generator/check_workflows.py`, `tests/test_workflow_format.py`, `workflows/_schema.md`.

### Fixed

- **Docs/skills synced to server fixes** (`odoo-semantic-skills`, #62): `lint_check` guidance now
  describes the V0.5 hybrid matcher (deterministic `[pattern]` on security-rule classes like
  sql-injection, heuristic `[fuzzy]` elsewhere) instead of the old "fuzzy V0 / can miss SQL
  injection" framing - while keeping "hint, not the gate" (`verify-backend.sh` + `/test_lint`
  remain authoritative). ORM-tool timeout prose is softened to reflect the server-side query
  bound (the client `"timeout": 90000` is now a defensive backstop, not the sole protection).
  `resolve_orm_chain` documents depth-first inherited-field resolution.

## [3.5.0] - 2026-06-10

### Added

- **Rolling-window codegen dispatch + per-work-item model tiers** (`odoo-semantic-skills`,
  closes #59): `odoo-coding` replaces the fixed "fire 3, wait, fire 3" Agent-tool batching
  with a canonical **Workflow-tool pipeline** (per-module backend->frontend stages, dependency
  promises instead of wave barriers, plain-JS weighted semaphore) plus an Agent-tool
  weighted-batch fallback when the Workflow tool is unavailable. Phase 0 gains a deterministic
  4-tier model table (haiku / sonnet / opus / **fable**, sonnet default) sourced from the
  design-doc effort tier or file/LOC/override heuristics; the gate table and `plan.md` now
  record an explicit `model` per work-item, and every dispatch passes `model` explicitly
  (agent frontmatter is a floor only, mirroring `odoo-debug`).
- **Concurrency-guard SSOT** (`skills/_shared/concurrency-guard.md`): the OOM fan-out rule
  now lives in one place - Mode A (legacy cap-3 batching) and Mode B (model-weighted budget:
  haiku=1, sonnet=2, opus=4, fable=8; budget 8). The four fan-out skills (`odoo-coding`,
  `odoo-debug`, `odoo-code-review`, `workflow-chaining`) reference it instead of
  restating the numbers. Guarded by `tests/test_concurrency_guard_ssot.py`.
- **Claude Fable 5 integration** (`claude-fable-5`, tier above opus, 2x opus price):
  row 1 of the `odoo-coding` tier table (Custom-XL / >=3-module full-stack work, never a
  default, design-doc-first), and `odoo-solution-design` now passes an explicit
  `model: opus|fable` per dispatch (fable only for Custom-XL designs).
- **Coder agents** (`odoo-coder`, `odoo-frontend-coder`): documented the model
  floor/override convention and the shared-version invariant for concurrent runs;
  frontend-coder gains a Read-the-SKILL fallback for `odoo-frontend-design` when the Skill
  tool is unavailable under the Workflow harness.

## [3.4.1] - 2026-06-09

## [3.4.0] - 2026-06-08

### Added

- **Solution-design phase** (`odoo-semantic-skills`): new skill `odoo-solution-design` + agent
  `odoo-solution-architect` (opus, full read-only OSM surface) that turn a classified
  requirement / upgrade / migration / refactor goal into a gate-able Technical Design Document
  under `.odoo-ai/designs/` before any code is written, with a **human design-approval gate** that
  runs before Plan Mode (`design → approve → Plan Mode → code → review`). Wired into intake
  routing + the design-first rule, the `odoo-brl` / `odoo-data-migration` handoffs, and the
  `odoo-implement-feature` + `odoo-plan-upgrade` workflows.
- **`odoo-frontend-design`** skill: leaf, knowledge-only (no agent spawn) design-quality
  expertise that `odoo-solution-design` and `odoo-coding` load via the Skill tool, and the bar
  `odoo-ui-review` rates against.
- **`odoo-coding`** skill: the single full-stack coding front door (see Changed/Removed). Scopes
  the target module set, computes dependency order via OSM, and dispatches the backend then
  frontend coder agents in waves (≤3 concurrent) via the Agent tool, building to an approved
  design doc when present.

### Changed

- **`odoo-code-review` scaled to multi-module**: one module → single sonnet reviewer; many →
  per-module fan-out (≤3 concurrent) + an opus integration pass over the full dependency closure
  (forward via `module_inspect`, reverse via `impact_analysis`). Output persisted under
  `.odoo-ai/reviews/`.
- **`intake` slimmed via progressive disclosure** (793 → 551 lines): collision zones, Plan Mode
  schema, Phase P RUN-DAG, and maintainer notes moved to `skills/intake/references/`, loaded on
  demand; routing table + gating hot path kept inline.
- **Skill-tool invocation phrasing locked** to `` invoke skill `<name>` using skill tool ``.

### Removed

- **`odoo-backend-coding`** and **`odoo-frontend-coding`** skills - subsumed by the unified
  `odoo-coding` front door (the `odoo-coder` / `odoo-frontend-coder` agents are retained as its
  companions). Net skill count 39 → 40; agents 6 → 7.

## [3.3.0] - 2026-06-08

### Added

- **Per-version Odoo coding-guidelines SSOT** under
  `skills/_shared/coding_guidelines/<version>/` (14.0 through 19.0). Each version directory is
  self-contained (no cross-version deltas) and split into topic files
  (`module-structure`, `python`, `naming`, `model-ordering`, `xml`, `javascript`, `scss`) with a
  per-version `INDEX.md` and a root index. Content is extracted faithfully from the official
  `coding_guidelines.rst` of each branch.
- **Read-before-write wiring** in the engineering agents (`odoo-coder`, `odoo-code-reviewer`,
  `odoo-frontend-coder`, `odoo-backend-debugger`, `odoo-ui-debugger`) plus the three engineering
  SKILL.md briefs: after the Odoo version is resolved, the agent MUST read the matching
  `coding_guidelines/<version>/` files BEFORE writing code (correct on the first pass, not a
  post-hoc checklist). The reviewer cites the violated guideline by version file + section.

### Changed

- `hooks/enforce-grounding.sh` adds a non-blocking note when a subagent writes backend Python
  without reading a `coding_guidelines/<version>/` file (read-before-write reminder). Consistent
  with the plugin's "notes, not blocks, for non-provable gaps" philosophy.
- `generator/check_orchestration.py` now verifies the coding-guidelines root + per-version index
  files exist on disk (ref-target integrity).

## [3.2.0] - 2026-06-08

### Added

- **`odoo-debug` front-door skill** + two specialist agents (`odoo-backend-debugger`,
  `odoo-ui-debugger`). Routes a debugging request to the right specialist instead of forcing
  the caller to pick. This release also bumps the version so marketplace clients holding a
  cached `3.1.0` re-pull and actually receive the new skill/agents (they were invisible while
  the version string stayed put).

### Fixed

- `odoo-semantic-skills` manifest `description` (and the Codex `longDescription` + generated
  Gemini extension) said "28 skill personas" - a stale count. Corrected to "39 skills" to match
  the actual skill set and the README canon (39 skills + 4 agents + 9 commands).

## [3.1.0] - 2026-06-07

### Added

- **Plan-once, Drive-to-done orchestration.** `/intake` plans a multi-step job once, then
  `run-driver` (a depth-0 loop) drives it to `DONE` / `BLOCKED` / `NEEDS_CONTEXT` via a
  machine-readable Continuation Contract and an `.odoo-ai/run-<id>.json` blackboard. Adds an
  autonomy dial (`--auto` default / `--step` / `--plan`) and gate tiers L0/L1/L2 (L2 always
  stops for a human; the dial can never lower it), plus cross-workflow `on_complete`
  transitions. Three advisory hooks (`remind-delegate`, `drive-continuation`,
  `parse-continuation`) nudge but never hard-block the main agent.
- **7 new domain skills:** `odoo-test-writing`, `odoo-security-audit`, `odoo-data-migration`,
  `odoo-perf-audit`, `odoo-pricing-proposal`, `odoo-rfp-response`, `odoo-customer-health`.
- **`research-multiphase` workflow** - flexible-phase, multi-model-tier research dogfood.

### Changed

- **Per-plugin READMEs.** Split the shared root README into self-contained
  `odoo-semantic-skills` and `odoo-semantic-mcp` READMEs; the root README is now a monorepo
  landing page that links to both. Reworked the overview/commands mermaid diagrams for
  readability (vertical layout, fewer crossing edges).

## [3.0.0] - 2026-06-06

### Changed (BREAKING) - naming normalization across skills, agents, and commands

Names now encode **role** so an AI router (and a human) can tell the three layers apart even
when a name appears bare, without its `odoo-semantic-skills:` namespace: **skill** = a
capability noun (`-review`, `-analysis`, `-coding`), **agent** = an actor noun (`-er/-or`),
**command** = an imperative verb-object (`odoo-run-brl`). This removes three skill↔agent
name collisions and the agent-suffixed skills that were masquerading as executors. The full
convention is documented in `CONTRIBUTING.md` → "Naming convention: skill vs agent vs command".

**Migration (clean break, no aliases).** There is **no backward-compatibility shim** - invoking
an old name after updating to 3.0.0 fails with "not found"; use the new name (table below). To
defer migration, pin the plugin to `2.x`. The four **agent** names are unchanged. Skill
descriptions/trigger phrases are unchanged, so natural-language routing behaves identically -
only explicit slash commands and bare name references changed.

**Skills renamed (10):**

| Old | New |
|-----|-----|
| `odoo-coder` | `odoo-backend-coding` |
| `odoo-code-reviewer` | `odoo-code-review` |
| `odoo-ui-reviewer` | `odoo-ui-review` |
| `odoo-demo-recorder` | `odoo-demo-recording` |
| `odoo-objection-handler` | `odoo-objection-handling` |
| `odoo-override-finder` | `odoo-override-finding` |
| `odoo-discovery-summarize` | `odoo-discovery-summary` |
| `odoo-onboard` | `odoo-onboarding` |
| `odoo-ui-debug` | `odoo-ui-debugging` |
| `workflow-runner` | `workflow-chaining` |

**Commands renamed (9)** - `name:` now equals the filename (the invoked name); old `name:`
fields that never matched their file are corrected:

| Old command | New command |
|-------------|-------------|
| `/odoo-bid-respond` | `/odoo-respond-bid` |
| `/odoo-customer-followup-draft` | `/odoo-draft-followup` |
| `/odoo-discovery-quick` | `/odoo-summarize-discovery` |
| `/odoo-feature-positioning` | `/odoo-position-feature` |
| `/odoo-upgrade-plan-full` | `/odoo-plan-upgrade` |
| `/odoo-brl-run` | `/odoo-run-brl` |
| `/odoo-video-produce` | `/odoo-produce-video` |
| `/setup` | `/odoo-setup` |

The 4 agents (`odoo-coder`, `odoo-code-reviewer`, `odoo-ui-reviewer`, `odoo-frontend-coder`)
keep their names. SSOT `generator/skill_tool_deps.json`, the orchestration map, workflow files,
manifests, and docs were updated in lockstep; `make gen` output is regenerated.

## [2.8.0] - 2026-06-06

### Added

- **Local reproduction of the Odoo code-quality CI gate (issue #46) - multi-version aware, baked
  into the verify/test flow.** New `scripts/verify-backend.sh` is the backend sibling of
  `verify-frontend.sh`: it runs `pylint --load-plugins=pylint_odoo` on changed Python from an
  **isolated tools venv** (`$ODOO_AI_DIR/tools/pylint-<series>/`, never the instance venv), with
  pylint/astroid/pylint-odoo pinned per Odoo series in the extended
  `scripts/lib/odoo-python-matrix.json` (`lint` block; 16/17 → the verified-faithful
  pylint-odoo 8.0.22 · pylint 2.15.10 · astroid 2.13.5 combo, 18 → 9.x (pylint 3), 19 → 10.x
  (pylint 4, which pylint-odoo 10 hard-requires) - each pylint era-matched to its pylint-odoo major
  to avoid checker-plugin crashes). Always loads `pylint_odoo` so the
  `consider-merging-classes-inherited` pragma never reads as the `W0012` vanilla false signal, and
  **derives the enabled-code set from the deployment's own quality module** (`test_pylint`/`test_lint`)
  when present - no deployment-internal config is vendored. Graceful degradation (soft-warn, exit 0)
  when the toolchain/series/files are absent, with an opt-in `--provision` to build the pinned venv.
  Shipped fallback `scripts/odoo-pylintrc` (OCA defaults).
- **`/test_lint` mandate in the test-run SSOT.** `docs/reference/ODOO-TESTING.md` now documents the
  two-part gate (core `test_lint` + `pylint-odoo`) once; `odoo-qa-suite`, `odoo-deploy-checklist`,
  `INSTANCE-LIFECYCLE.md` and `osm-first-contract.md` inherit it via their existing pointers.
  `odoo-coder` (Round 4) and `odoo-code-reviewer` now run `verify-backend.sh`; `odoo-deploy-checklist`
  gains a Domain-6 pre-push parity item. New reference: `docs/reference/odoo-code-quality.md`.
- **Enforcement substrate - `SubagentStop` grounding hook (`hooks/enforce-grounding.sh`).** Turns the
  previously advisory OSM-first contract into a checkable invariant: it reads the worker's own
  transcript (assistant-authored content only) and **blocks once** (loop-safe via `stop_hook_active`)
  when an artifact claims `grounded: osm` but made zero `mcp__odoo-semantic__*` calls, asking the
  agent to actually verify or relabel honestly. Self-gates to Odoo-shaped subagents. Two softer
  gaps raise a **non-blocking note** (never a block - a block there only manufactures unverifiable
  `grounded: local-source` labels and false-blocks legit pure-Python/standalone work): backend
  code written with OSM reachable but the ORM validators skipped; and the **silent-skipper** -
  backend `.py` written with zero OSM calls and no grounding label at all (previously slipped
  through unnoticed). The `odoo-coder` Round-4 "skipped with reason noted" free bypass was
  tightened to require the standalone `grounded: local-source` label. Hook behavior is locked by
  `tests/test_enforce_grounding.py` (block / both notes / self-gate / honest-label / loop-guard).
- **Brand-agnostic brand-fidelity mechanism (no brand vendored).** Optional, consumer-driven via a
  new `brand_tokens_source` key in `.odoo-ai/context.md` (a JSON `token -> color` map). New
  `scripts/lib/color_delta.py` (stdlib CIEDE2000); `verify-frontend.sh` Tier 4 WARNs on hardcoded
  SCSS hex within ΔE of a declared brand token, and `odoo-ui-reviewer` Step 4b ΔE-diffs
  `getComputedStyle(:root)` against the map at runtime. Documented as Section G of
  `skills/_shared/odoo-frontend-fidelity.md`; mirrors the gate's "derive from the consumer
  environment, vendor nothing" principle so the public plugin stays brand-neutral.

## [2.7.1] - 2026-06-05

### Fixed

- **`detect-intent.sh` routed structure-lookup questions to the vault instead of the OSM index** -
  the UserPromptSubmit hook only surfaced the index hint for code-gen intents (domain
  `engineering|upgrade|visual-UI`) and worded it as "before generating or editing Odoo code", so a
  composition/lookup question ("which modules / repos does profile X contain") got no pointer to the
  index and the agent fell back to the vault - even though `profile_inspect` answers it directly.
  Added an `_is_lookup` intent probe (EN `module/repo/profile/version/inventory/composition` + VI
  `gồm / có gì / module nào / repo nào / những gì / có bao nhiêu`) that emits an `[OSM-lookup]` hint
  naming `profile_inspect` / `describe_module` / `model_inspect`, fired on Odoo/Viindoo anchor +
  lookup intent **independent of `_domain`** (so a general-domain Viindoo question still routes to
  the index). The hint is an in-context pointer that survives ToolSearch deferral of those tools.

## [2.7.0] - 2026-06-05

### Added

- **OSM server 0.13.1 surface sync (24 → 25 tools)** - mirror the new `profile_inspect` tool
  (`method=summary|repos|modules`: profile inheritance chain + repos + module inventory/count,
  ADR-0028) into `generator/server-surface.json` and wire it into the skills that answer
  "what's in this profile" questions: `odoo-onboard` (records module inventory into
  `.odoo-ai/context.md`), `odoo-customization-inventory`, `odoo-addon-diff`, `odoo-brl`,
  `odoo-risk-overview`, `odoo-competitive-brief`, `odoo-discovery-summarize`, `odoo-campaign-plan`.
- **Live version-gate (closes #40 Finding 2)** - `check_deps.py` now enforces the previously-dead
  `server_version_required` / per-skill `min_server_version` fields: each floor must cover the
  newest tool the skill/agent uses and stay ≤ the mirrored server version (semver compare).
- **OSM-maximization pass across skills + agents** - wired, at each phase, the OSM tool/resource
  that removes a concrete guessing step: `impact_analysis` (BRL Extension-M/L blast radius);
  `set_active_version` pins (ui-debug / visual-regression / demo-recorder / ui-reviewer - stop
  `odoo_version='auto'` resolving to latest-indexed); `module_inspect` scope numbers
  (feature-highlights / capability-proof / objection-handler / gap-analysis); `find_deprecated_usage`
  + `module_inspect(dependencies)` (customization-inventory upgrade-risk); `lookup_core_api` /
  `find_examples` / `api_version_diff` (override-finder); `set_active_profile` scoping
  (deprecation-audit); `cli_help` (deploy-checklist / qa-suite); `find_examples` (version-diff);
  agent tools `find_override_point` / `module_inspect` (coder), `entity_lookup` (frontend-coder),
  `find_examples` / `api_version_diff` / `find_style_override` / `resolve_stylesheet` (code-reviewer),
  `set_active_version` / `api_version_diff` (ui-reviewer). Added `odoo://` resource shortcuts where
  the entity id is already known.

### Fixed

- **#41 - skill examples pinned non-existent profile names** - replaced `viindoo-internal` (hyphen)
  and bare `odoo` with versioned names (`standard_viindoo_17`, `odoo_17`) across odoo-brl,
  odoo-gap-analysis, odoo-onboard, odoo-customization-inventory, odoo-addon-diff, evals, schema,
  workflow-harness, context-bootstrap; preserved the "read from `.odoo-ai/context.md` /
  `list_available_profiles`, never hard-code" guidance.
- **Tool descriptions resynced to 0.13.x behaviour** - `find_examples` documents the lexical
  fallback when the embedder is down (#264); `model_inspect` documents the `extenders` method +
  the real page caps (#262).

### Changed

- **Provenance stamp 0.11.1 → 0.13.1 (closes #40)** - `server_version` in the surface SSOT plus
  every hand-maintained "24 tools / v0.11.1" label (README, ROADMAP, setup.md, dev.md, snippet
  intros, MANUAL skill footers); generated surfaces regenerated via `make gen`.

## [2.6.0] - 2026-06-05

### Added

- **Agent-first grounding SSOT (PR #42)** - two new snippets the skills/agents reference by
  path: `snippets/disk-fallback-protocol.md` (three-tier grounding: OSM index → disk self-serve
  via Read/Grep/Bash/WebFetch → training-memory flagged `ungrounded`) and
  `snippets/context-bootstrap.md` (a mandatory Round 0 that reads `.odoo-ai/context.md` before
  asking the caller for version/profile/module list).
- **`odoo-frontend-coder` agent (PR #43)** - frontend coding is now an agent+skill bundle
  (mirrors `odoo-coder` / `odoo-code-reviewer`): a slim routing skill plus an isolated executor
  agent with a restricted tool allowlist (incl. `resolve_stylesheet` / `find_style_override`),
  so version-gating + multi-round MCP runs out of the main agent's context.

### Changed

- **Standalone-first fallback: paste-only → disk-grounded (PR #42)** - when OSM is unreachable
  a skill now reads the source itself (`find`/`grep`/`Read`, `WebFetch` upstream) instead of
  asking a human to paste code/fields/manifests; copy-pasteable output is the last resort
  (repo genuinely inaccessible). **This reverses the [2.5.0] decision to keep the fallback
  paste-only.** Visual skills return `BLOCKED(...)` when a browser/instance is unreachable
  rather than soliciting screenshots. `hooks/detect-intent.sh` recommends disk-grounded
  fallback accordingly.
- **Portability (PR #42)** - sales/visual flows no longer depend on the non-official live Odoo
  ERP MCP (`mcp__odoo__*`) or the claude.ai Gmail MCP; deal/CRM/email data comes from the
  invocation context and `.odoo-ai/context.md`, instance URL from `.odoo-ai/instances.toml`.
  Any live ERP/email integration is an optional bonus, never assumed.
- **Code skills self-author (PR #42)** - `odoo-coder` / `odoo-code-reviewer` /
  `odoo-frontend-coder` write and review code natively (boilerplate from `find_examples`
  templates, complex logic reasoned step by step, inline self-review) instead of delegating.
- **Model-tier (PR #42)** - `feature-positioning.workflow.yaml` feature-check / addon-diff
  `haiku` → `sonnet` (OSM synthesis, not simple lookup); `haiku` definition tightened in
  `_schema.md` / `workflow-harness.md` (never for write/synthesis phases). The
  `set_active_profile` example reads `viindoo_profile` from `.odoo-ai/context.md` instead of
  hard-coding `viindoo-internal`.
- **Frontend bundle + version portability (PR #43)** - the `odoo-frontend-coder` skill is
  renamed `odoo-frontend-coding` (the agent keeps the `odoo-frontend-coder` name); the
  wave / nesting-guard guidance is corrected so a depth-2 leaf worker never invokes a
  depth0-only bundle (it writes/reviews directly via OSM tools); hard-pinned `v8-v19` version
  ranges that only meant "all supported" are replaced with open phrasing ("any/all supported
  version", "v8+") while real era boundaries are kept; the README no longer tracks the plugin
  version.

### Removed

- **ollama-delegate (PR #42)** - removed all `mcp__ollama-delegate__*` delegation from the
  plugin and the `ollama_tools` field from every `generator/skill_tool_deps.json` entry (plus
  the `SKILL_OLLAMA_TOOLS` load and the "Ollama-delegate tools" render block in
  `generator/gen_surface.py`). The running agent generates/reviews code itself.

### Fixed

- **Session-pin scope wording (#253, follow-up to server #251/#252)** - corrected the
  `set_active_version` / `set_active_profile` sticky-context description from "per API key"
  to **per live MCP session** (single api-key/`_nosession` fallback for stdio/header-less,
  24h idle TTL, resets on server restart). Fixed at the SSOT
  (`generator/server-surface.json` tool description + `generator/gen_surface.py` legend) and
  regenerated via `make gen` (propagates to `mcp-tool-routing.md`, 12 SKILL.md, 3 snippets),
  plus the manual prose outside the generator (`docs/setup.md`, `docs/personas/dev.md`,
  `odoo-deploy-checklist`/`odoo-frontend-coder` SKILL.md, snippet intros, and the
  `odoo-brl` state-file `schema.md` re-bootstrap note). Prose-only - no tool-surface change
  (tool count stays 24), no client code change.

## [2.5.0] - 2026-06-03

### Added

- **Frontend fidelity (#37)** - make AI-authored Odoo OWL/JS + SCSS correct and lint-compliant
  by construction: an era-sectioned SSOT pitfall catalogue
  (`skills/_shared/odoo-frontend-fidelity.md`, v8-v19+), a write-time OWL grounding checklist
  plus a post-write verify gate (`scripts/verify-frontend.sh`, `scripts/rules/owl-pitfalls.txt`,
  `scripts/odoo-prettierrc.json`), and passing/broken `odoo-frontend-coder` examples.
- **Agent-facing guidance guard** (`tests/test_agent_facing_guidance.py`) - four checks keeping
  skills/snippets/agents/docs in sync with the server tool surface: no "omit/optional
  odoo_version" prose, no drifted parameter names, every named argument is a real parameter of
  its tool, and every example call to a version-required tool supplies `odoo_version`.

### Fixed

- Corrected AI-agent-facing tool guidance for the now-required `odoo_version`: removed
  "can omit / optional, default auto" prose, added `odoo_version='auto'` to ~166 example calls,
  and fixed drifted parameter names (`check_module_exists(module=)`→`name`,
  `find_deprecated_usage(scope=)` dropped, `lint_check(code_snippet=)`→`code`,
  `suggest_pattern(query=)`→`intent`, `lookup_core_api(symbol=)`→`name`,
  `api_version_diff(scope)`→`symbol`) across skills, the cursor/gemini/openai snippets, and
  agent definitions.
- **Tool-permission grants for file-authoring skills** - removed the `disallowed-tools: Write Edit`
  frontmatter block from the three skills whose own contract is to write deliverables to disk
  (`odoo-brl` → `.odoo-ai/brl/` rtm.csv/cost.json/dag/report.md, `odoo-qa-suite` →
  `.odoo-ai/qa/*.md`, `workflow-runner` → `output_dir` artifacts + checkpoints), which were previously blocked from delivering their output.
- Restored `odoo-coder` / `odoo-frontend-coder` to write/apply code directly (with a patch
  preview before applying), per the README's coder intent ("Coder - Write Odoo backend or
  frontend code", "fix writer … writes the override and shows a patch preview before
  applying") - undoing the v2.4.0 `disallowed-tools: Write Edit` drift that had reduced them
  to copy-paste-only. Removed the block from both skills, added `Write`/`Edit` to the
  `odoo-coder` agent's tool list, and reframed Phase 0 as a patch preview (not a write-block).
  The OSM-unreachable Standalone-first fallback stays paste-only.
- **AI-agent-consumer review follow-ups:**
  - Workflow-harness doc sync - `docs/reference/workflow-harness.md` no longer claims a
    platform-enforced `disallowed-tools: Write Edit` write-block (the gate is now behavioral
    Iron Law + Plan Mode; coders preview a patch then write). Updated the layer diagram,
    enforcement-stack table, and the mechanisms prose.
  - `set_active_version` 'auto'-needs-pin warning - clarified in `generator/server-surface.json`
    (the regeneration SSOT) that the tool needs a CONCRETE version (sentinels rejected), other
    calls reuse the pin via `odoo_version='auto'`, and `'auto'` is only safe AFTER a pin -
    without a pinned session it silently falls back to the latest indexed version. Regenerated
    all derived blocks.
  - Frontend gate hardening (`scripts/verify-frontend.sh` + `scripts/rules/owl-pitfalls.txt`):
    class-3 (`contenteditable`) now anchors on a quoted template attribute and only scans
    `.xml`/`.html`, so a JS CSS-selector string like `querySelector("[contenteditable=true]")`
    no longer hard-blocks; class-1 now also catches params-before-arrow (`(ev) => onSave(ev)`),
    PascalCase, and leading-underscore handlers while still ignoring `this.`/`props.` forms;
    portability fixes for macOS bash 3.2 (`mapfile`→read-loop, guarded empty-array expansion).
    Added a `class1_handlers.xml` fixture and a JS-selector case to the good fixture.
  - Agent-facing guard (`tests/test_agent_facing_guidance.py`) now matches the fully-qualified
    `mcp__<server>__tool(...)` call form (not just the bare name) and credits a positional
    toward `odoo_version` only when positionals reach its slot in the tool's canonical
    signature order - catching `suggest_pattern(...)`, `lint_check(code_chunk)`, and bare
    `cli_help(...)`/`lint_check(...)` calls that omitted the now-required version; fixed all
    the calls it newly caught.
  - Corrected the class-4 SCSS literal in `skills/_shared/odoo-frontend-fidelity.md` to the
    real Odoo source line `calc(#{map-get($spacers, 1 )} / 2)`
    (`calendar_renderer.scss:2`), replacing a fabricated `calc(#{map-get($spacers, 2)} * 2)`.

## [2.4.2] - 2026-06-02

### Build / CI

#### Added

- **`requirements.txt`** - single source of truth for test dependencies (`pytest` + `PyYAML`);
  previously undeclared, causing contributors to install deps ad-hoc and PyYAML-gated
  workflow tests to silently skip (~99 parametrized cases masked by the missing import).
- **`make setup`** - bootstraps `.venv` by probing for Python >= 3.12 (`python3.12` through
  `python`). All Makefile targets (`make test`, `make validate`, etc.) now run through
  `$(VENV)/bin/python` and auto-bootstrap the venv on first use if `make setup` was skipped.
- **Python 3.12+ prerequisite** documented in `README.md` (contributor section) and
  `CONTRIBUTING.md` (local development prerequisite).

#### Changed

- **CI `validate.yml` `schema` job** now runs `pip install -r requirements.txt` (was
  `pip install pytest`), ensuring PyYAML is present and the workflow-format test suite
  runs its full parametrized case set.

### odoo-semantic-skills

#### Changed

- Disambiguated the `odoo-semantic` name left over from the pre-split single
  plugin. Skill trigger phrases in `odoo-onboard` and `intake` now say
  `Odoo` (the onboarding skill bootstraps Odoo project context and installs no
  plugin), and standalone-fallback prose in `odoo-coder`, `odoo-code-reviewer`,
  `odoo-ui-reviewer`, `odoo-frontend-coder`, `odoo-onboard`, `upgrade-plan-full`,
  and `setup` now names `the odoo-semantic-mcp server` explicitly. Runtime
  identifiers (the MCP server id `odoo-semantic`, the `mcp__odoo-semantic__*`
  tool prefix, the brand `Odoo Semantic`, and the product URL) are unchanged.
- Compacted every specialist skill `description` under the 1024-character per-entry
  cap (28 skills; ~40,071 → ~27,051 chars, −32%). This eliminates skill-listing
  truncation - previously 28 descriptions exceeded the cap, forcing Claude to drop
  descriptions and degrade triggering. All `route to …` / `DO NOT trigger → …`
  disambiguation clauses, bilingual (EN+VN) triggers, version-resolution, and
  OSM-grounding signals are preserved; skill bodies, generated `## MCP tools` blocks,
  and output contracts are untouched. Validated against an isolated real-skill
  triggering eval (NEW vs OLD descriptions, flat aggregate). `intake` collision-zone
  guidance re-synced (`description matches` → `handles`).

#### Added

- `tests/test_skill_description_budget.py` (every skill description ≤ 1024 chars) and
  `tests/test_intake_quote_sync.py` (every skill/workflow the `intake` router names must
  exist) guardrails, locking in the description compaction above.
- `tests/test_naming_consistency.py` guardrail: fails if a bare `odoo-semantic`
  token reappears in the skill / command / trigger-phrase surface, allowlisting
  the server id, tool prefix, suffixed plugin names, and product URL.
- A naming-policy table in `CONTRIBUTING.md` documenting which form to use.
- A "First-time setup flow" table in `README.md` and `docs/setup.md` that
  distinguishes the three easily-confused setup steps: `/odoo-semantic-mcp:connect`
  (required, per machine), `/odoo-semantic-skills:setup` (optional visual stack,
  per machine), and the `odoo-onboard` skill (optional, per repo).

## [2.3.0] - 2026-05-31

### odoo-semantic-skills

#### Added

- **Git-wave orchestration** - depth-0 multi-subagent integration: integration branch +
  WI worktrees + cherry-pick + end-of-wave Opus review + PR + squash + tree-identity gate
  + human-confirm merge. Self-spawning, principal-branch-locked, auto-merge never allowed.
  Covers 1-WI minimal through ≥4-WI full plan-artifact (`.odoo-ai/wave/<slug>/plan.md`)
  with topology diagram and disjoint ownership map.

## [2.2.0] - 2026-05-31

### odoo-semantic-skills

#### Added

- **`intake` skill** - universal front door for all 9 persona buckets (CEO/strategist,
  consultant, sales AE, pre-sales, marketer, developer, QA, customer-success). Handles
  vague prompts via a 4-tier brainstorm-or-fast-path routing flow, proposes a plan gate
  before any execution skill fires, and is depth-0 only (never spawns subagents).
- **`odoo-brl` skill** - BRL engine for classifying and costing tens-to-thousands of
  business requirements: 4-way classification (CE/EE/Viindoo/Custom), deterministic cost
  lookup, dependency DAG with Kahn topological sort, and checkpoint/resume support for
  large jobs.
- **3 domain workflow YAMLs** - `bid-respond.workflow.yaml`, `discovery-pipeline.workflow.yaml`,
  and `feature-positioning.workflow.yaml` added as composition-runnable workflows using
  the `workflow-runner` skill as the execution harness.
- **Security hardening** - confidentiality guard expanded to cover 8 banned content groups
  across all skill/agent/command surface; intake hard-rule enforces depth-0 constraint.

#### Changed

- **Plugin command count corrected**: `commands` array now has 8 entries (added
  `odoo-brl-run.md` and `odoo-video-produce.md`); plugin.json description updated from
  "7 workflow commands" to "8 workflow commands".
- **Renamed `odoo-router` → `intake`**: the universal front-door skill was renamed for
  clarity; all cross-references updated.
- **VERSION bumped** from `2.1.0` to `2.2.0`, kept in sync with `plugin.json.version`.

## [2.1.0] - 2026-05-29

### Added
- **Visual UI testing stack** for the `odoo-semantic-skills` plugin - review, debug,
  regression-test, and record a *rendered* Odoo UI in a live browser (complementing the
  existing source-level skills). Four new skills:
  - `odoo-ui-reviewer` - five-lens verdict (aesthetics, functional correctness, runtime
    stability, accessibility, performance) on a rendered screen (slim; paired with the new
    `odoo-ui-reviewer` agent bundle).
  - `odoo-ui-debug` - root-cause a broken/misbehaving UI at runtime (console errors, failed
    requests, blank OWL renders, CSS that renders wrong) and point at the exact override point.
  - `odoo-visual-regression` - screenshot-baseline + diff between two Odoo states (before/after
    an upgrade, module install, theme change, or code edit) with blast-radius assessment.
  - `odoo-demo-recorder` - record an MP4/GIF screen-capture of a scripted Odoo click-path for a
    demo, sales walkthrough, or marketing clip.
- **`odoo-ui-reviewer` agent bundle** (`agents/odoo-ui-reviewer.md`, Sonnet) - drives the
  multi-step browser review with screenshot/console/Lighthouse evidence plus OSM source pointers.
- **Bundled browser MCP servers** (`.mcp.json`) - `chrome-devtools`, `playwright`, and
  `pagecast` (local stdio `npx` servers) load automatically when the plugin is installed,
  powering the visual stack.
- **`/odoo-semantic-skills:setup` command** - one-shot, idempotent, extensible setup for the
  visual workflow. Drives a registry of numbered step scripts (`scripts/setup-steps/`), each
  with a `describe | check | apply` contract: wires the 3 browser MCP servers across Claude
  Code / Codex CLI / Gemini CLI, installs browser dependencies (Node >= 20, Playwright
  Chromium, ffmpeg), auto-allows the browser tool permissions, discovers local Odoo repos into
  `.odoo-ai/instances.toml`, and optionally spins up a declared instance.
- **SessionStart hook** (`hooks/hooks.json` + `hooks/check-setup-deps.sh`) - read-only
  readiness probe that hints `/odoo-semantic-skills:setup` when visual-stack deps are missing;
  silent when everything is ready, never installs or blocks.
- **Shared setup utilities** (`scripts/lib/`) - `config_merge.py` (idempotent cross-runtime MCP
  config merge) and `discover_odoo.sh` (local Odoo instance discovery), reused by the
  setup-step scripts.

### Changed
- Plugin description + keywords bumped to reflect the visual stack - now **26 skill personas +
  3 specialist agents + 6 workflow commands** across engineering, sales, marketing, strategy,
  onboarding, and visual UI testing.
- Documentation counts corrected from `22 skills / 2 agents / 5 commands` to
  `26 skills / 3 agents / 6 commands` across `README.md` and `docs/setup.md`.
- **VERSION bumped** from `2.0.1` to `2.1.0`, kept in sync with the skills plugin's
  `plugin.json.version`.

## [2.0.1] - 2026-05-29

### Fixed
- **Broken docs anchor in `README.md`** - the MCP-resources link pointed at the stale
  `docs/setup.md#mcp-resources-7-uri-templates` fragment; corrected to the actual
  `plugins/odoo-semantic-skills/docs/setup.md#mcp-resources-odoo-uri-scheme-v05` heading.
- **Stylesheet resource URI template** corrected to
  `odoo://{version}/stylesheet/{module}/{file_path*}` (was missing the `{module}` segment
  and `*` wildcard), matching the server surface.
- **Module resource description** now notes the `license notice if restricted` line,
  aligning the README with the server surface.

### Changed
- **Server-surface reference bumped to v0.11.1** (from the v0.8 surface the changelog
  previously implied as current). The v0.11.1 surface keeps the 24-tool / 7-resource
  count and folds in the v0.9.1 `license_notice` output marker and the v0.10.0
  `module_inspect(method='dependencies')` capability, so the changelog no longer reads
  v0.8 as the live target.
- **README tested-build note** updated to Claude Code v2.1.156.

## [2.0.0] - 2026-05-29

### Changed
- **BREAKING:** Split the single `odoo-semantic` plugin into two: `odoo-semantic-skills`
  (22 skills + 2 agents + 5 workflow commands) and `odoo-semantic-mcp` (MCP server
  connection + `/odoo-semantic-mcp:connect`). Install either independently, or install
  `odoo-semantic-skills` to auto-pull `odoo-semantic-mcp` via the plugin dependency.
- Renamed the setup command `/odoo-semantic:connect` -> `/odoo-semantic-mcp:connect`.
- Relocated plugin content under `plugins/` (`plugins/odoo-semantic-skills/` and
  `plugins/odoo-semantic-mcp/`); updated `README.md` and `CONTRIBUTING.md` paths and
  per-client snippet/doc links accordingly.

### Migration
- Existing users: uninstall `odoo-semantic@viindoo-plugins`, then install
  `odoo-semantic-skills@viindoo-plugins` (pulls the MCP plugin), and re-run
  `/odoo-semantic-mcp:connect`. The MCP server name (`odoo-semantic`, tools
  `mcp__odoo-semantic__*`) is unchanged, and the marketplace name remains `viindoo-plugins`.

## [1.1.0] - 2026-05-28

### Changed
- **Full English rewrite of all top-level documentation** (`README.md`, `CHANGELOG.md`,
  `CONTRIBUTING.md`, `ROADMAP.md`, `BLOCKED_VERSIONS.md`, `CODE_OF_CONDUCT.md`,
  `NOTICE`, `VERSION`). No Vietnamese-language content remains in any public doc.
- **Neutralized Viindoo-specific framing** in `README.md`: "Viindoo CEO use case" ->
  "small-team founder use case"; "vs Viindoo" -> "vs your Odoo distribution"; Viindoo
  as legitimate project sponsor and trademark holder is retained throughout.
- **Replaced private server repository links** - all references to
  `github.com/Viindoo/odoo-semantic-server` replaced with the public hosted endpoint
  `https://odoo-semantic.viindoo.com/` or the sign-up page; self-host instructions
  redirect to post-registration server docs.
- **Fixed count claims** in `README.md`: "3 agents (2 + 1 deprecated)" corrected to
  "2 specialist agents" (deprecated agent removed from tree); "6 workflow commands"
  corrected to "5 workflow commands + 1 setup command (`/odoo-semantic:connect`)".
- **Added MCP resource URI templates section** to `README.md` documenting all 7
  `odoo://` resource templates and the 12 supported Odoo versions (v8.0 - v19.0).
- **VERSION bumped** from `1.0.0` to `1.1.0`.

No functional changes to skills, agents, or commands in this release.

## [1.0.0] - 2026-05-28

### Added
- 8 specialist personas: Engineer, Coder (agent+skill bundle), Code-Reviewer (agent+skill bundle), Pre-Sales Consultant, Sales AE, Marketer, Strategist, Onboarding/Concierge.
- 7 new skills: `odoo-frontend-coder` (merges legacy `odoo-js-coder` + `odoo-owl-coder` with v8-v19 internal version gate), `odoo-deal-followup`, `odoo-discovery-summarize`, `odoo-content-draft`, `odoo-campaign-plan`, `odoo-competitive-brief`, `odoo-deploy-checklist`.
- 2 new agent bundles in `agents/`: `odoo-coder` + `odoo-code-reviewer` (restricted-tool autonomy for code-write work).
- 5 slash command-recipes in `commands/`: `/odoo-bid-respond`, `/odoo-customer-followup-draft`, `/odoo-discovery-quick`, `/odoo-feature-positioning`, `/odoo-upgrade-plan-full` (replaces legacy `odoo-upgrade-planner` agent).
- `odoo-router` skill - silent disambiguation concierge with 21-row routing table + 4 collision-test cases.
- `odoo-onboard` skill - bootstrap Odoo project context to `.odoo-ai/context.md` (gitignored, portable markdown-bullet schema).
- SSOT generator (`generator/gen_surface.py`) - emits routing matrix + per-skill `## MCP tools` blocks + IDE snippets from `generator/server-surface.json`. Idempotent.
- Skill↔tool dependency map (`generator/skill_tool_deps.json`) + CI assertion (`generator/check_deps.py`) - fails if a skill/agent references a removed server tool.
- Confidentiality pre-commit hook + CI workflow - blocks vault paths and absolute `~/.` references in committed files.
- Multi-runtime smoke test checklist (`tests/smoke/runtime_parity.md`).
- README section "For the small-team Odoo founder" with use cases covering all 8 personas.
- `## Out of Scope` + `## Standalone-first fallback` sections in all 22 skills + 5 of 5 new commands (CI-enforced by `tests/test_skill_format.py`).
- Agent format tests (`test_agent_frontmatter`, `test_agent_depth_rule_guard`, `test_agent_skill_invocation_guard`) covering the 2 active specialist agents.

### Changed
- Plugin description + keywords updated to reflect post-refinement scope.
- 11 existing skills (`odoo-addon-diff`, `odoo-capability-proof`, `odoo-customization-inventory`, `odoo-deprecation-audit`, `odoo-feature-check`, `odoo-feature-highlights`, `odoo-gap-analysis`, `odoo-objection-handler`, `odoo-override-finder`, `odoo-risk-overview`, `odoo-version-diff`) gained `## Out of Scope` + `## Standalone-first fallback` sections.
- `odoo-coder` + `odoo-code-reviewer` skills slimmed (≤100 lines each) into agent+skill bundle pattern; execution detail moved to `agents/<name>.md`.
- `docs/reference/mcp-tool-routing.md` (442 lines) - fully generator-managed, no longer hand-maintained.

### Removed
- `skills/odoo-js-coder/` + `skills/odoo-owl-coder/` (merged into `odoo-frontend-coder`).
- Hardcoded `SKILL_TO_TOOLS` Python dict in generator - replaced by JSON SSOT in `skill_tool_deps.json`.

### Deprecated
- `agents/odoo-upgrade-planner.md` - kept in tree for git history but marked DEPRECATED; users should invoke `/odoo-upgrade-plan-full` slash command instead.

### Fixed
- Generator `description.split(".")[0]` clipping bug (truncated descriptions at inline periods like `@api.depends`, decimal version numbers).
- Confidentiality leak: 3 files referenced an absolute `~/.claude/plans/...` path - replaced with in-repo `docs/refinement-plan-2026-05-28.md`.
- 4 skills had redundant handwritten `## Additional tools (ollama-delegate)` section duplicating generator-managed content - removed.
- Agent bundle tools allowlist missing `set_active_version` - both `odoo-coder` and `odoo-code-reviewer` agents had this fixed (would have caused runtime denial of the first MCP call).
- Marker labels in 5 new B.2 skills renamed from `BEGIN GENERATED TOOLS` to honest `BEGIN MANUAL TOOLS - <name>` (since these skills are in `SKIP_SKILL_DIRS`).

### Refinement history (v0.8 → v1.0)

Plugin grew from a thin 24-tool OSM mirror into a 22-skill + 2-agent + 5-workflow-command
AI workforce toolkit organized around 8 specialist personas (Engineer, Coder,
Code-Reviewer, Pre-Sales, Sales AE, Marketer, Strategist, Onboarding-Concierge).

Delivered across 4 phases (Foundation → Specialists → Workflows → Polish) in
a multi-wave parallel orchestration using Sonnet subagents with disjoint file
ownership. Key engineering decisions: persona-as-skill-default with two
agent+skill bundles for restricted-tool autonomy; SSOT generator for tool surface;
skill-creator quality-gated router and onboard skills; depth-rule enforced at
every subagent prompt.

Detailed orchestration log retained internally.

### Migration notes
- Users invoking the legacy `odoo-upgrade-planner` agent should switch to `/odoo-upgrade-plan-full` slash command.
- `commands/discovery-summarize.md` was renamed to `commands/discovery-quick.md` (slash command is now `/odoo-discovery-quick` - the skill `odoo-discovery-summarize` retains its name for natural-language invocation).
- Custom modules using `odoo-js-coder` / `odoo-owl-coder` skill names should switch to `odoo-frontend-coder` (handles both legacy and OWL based on detected version).

### Deferred to v1.1.0
- AC-D6: router trigger optimization via `/skill-creator` Mode 5 + `run_loop.py`. The 20-query eval set is authored in `skills/odoo-router/evals/evals.json` (15 cases) + the 5 collision-test cases in `skills/odoo-router/SKILL.md`. Mode 5 requires the Claude Code subprocess API, which is CC-only; multi-runtime parity is verified manually via `tests/smoke/runtime_parity.md` for v1.0.0. Re-runnable in v1.1.0 after multi-runtime smoke is fully executed.
- AC-D8 CI version-sync test: VERSION ↔ plugin.json sync is currently manual. Add a CI assertion in v1.1.0 (e.g., `test_version_sync` in `tests/test_plugin_schema.py`).
- Confidentiality scan marker convention: PR #14 wave-2 removed the file-name allowlist entirely by moving the refinement plan to an internal planning document. v1.1.0 may adopt an opt-in HTML marker convention (e.g., `<!-- confidentiality-exempt: reason -->`) if any future public doc must legitimately reference an internal-only path - currently no such file exists, so defense-in-depth is restored without an allowlist.

## [0.8.0] - 2026-05-21

### Changed (server v0.9.1 surface alignment)
- **`license_notice` output marker** - `describe_module` and `module_inspect(method='summary')` (and the `odoo://{version}/module/{name}` resource) may now emit a `License notice:` line for license-restricted modules. OEEL-1 modules are skipped by default, so the notice is the intentional, non-silent marker that content is withheld - documented as such in the routing matrix so an AI client treats it as expected, not a missing-data bug to retry around.
- **`lint_check(language='xml')` clarified as corpus-level** - the server lints indexed views against the version-exact grammar at index time, exposing server-indexed XML lint findings. The `xml` mode returns those findings for a version and **ignores the `code` argument** (it is not a snippet check). Documented in the `lint_check` routing-matrix entry. No new tools - server tool surface remains 24.

### Changed (server v0.9.0 surface alignment)
- **`view_type` gains `'list'` value** (v18+ alias for `'tree'`) - documented in `view_type`
  arg descriptions for `model_inspect` and `module_inspect` across the routing matrix and all
  adapter snippets (Cursor, Gemini Gem, OpenAI Custom GPT).
- **`.less` stylesheet coverage** - `resolve_stylesheet` and `find_style_override` now cover
  CSS, SCSS, and LESS files. Updated routing matrix §2
  tool entries, legend, dev persona, and all adapter snippets to read "CSS/SCSS/LESS".

### Added (v0.8 server surface)
- **4 new ORM-validation tools** documented across all adapter snippets (Cursor, Gemini
  Gem, OpenAI Custom GPT), routing matrix §1 & §2, Appendix table, dev persona, and the
  `odoo-coder` / `odoo-code-reviewer` skills. Static checks against the indexed graph that
  let an AI client catch hallucinated field-paths, operators, dependencies, and relation
  targets *before* it emits a domain / `@api.depends` / relational field:
  - **`resolve_orm_chain(model, dotted_path, odoo_version)`** - walks a dotted field path
    (e.g. `partner_id.country_id.code`) hop by hop, returning the terminal field type or a
    `BROKEN` line naming the first unresolved hop.
  - **`validate_domain(model, domain, odoo_version)`** - validates each `(field_path,
    operator, value)` term of a search domain. Operator validity is **version-aware**:
    `parent_of` from v9, `any`/`not any` only from v17, v19 access-rights variants.
  - **`validate_depends(model, method, odoo_version)`** - validates a compute method's
    indexed `@api.depends('a.b', ...)` paths; flags depends on `id` and suggests the closest
    field name for typos. Era1 (v8/v9) surfaces a clear "no @api.depends" note.
  - **`validate_relation(model, field, target_model, odoo_version)`** - asserts a field is a
    many2one/one2many/many2many whose comodel is `target_model` (or a subtype via
    inheritance); reports the actual comodel on mismatch.

### Changed
- **Target server v0.8 tool surface (20 → 24 tools).** Mirrors server v0.8.0. `tools/list` now reports 24 tools. Version references across README,
  routing matrix, dev persona, snippets, and setup docs bumped v0.7 → v0.8.

### Dependencies
- The 4 ORM-validation tools require server **v0.8.0**. `validate_depends`
  additionally requires a server-side backfill operation (see server docs) - until it runs,
  `validate_depends` returns the "no @api.depends" note for methods indexed before the
  reindex. The backfill introduces no new MCP tools (surface stays 24), so this client
  release needs no tool changes for it; recommend landing this release alongside that
  reindex so `validate_depends` is fully functional on the live surface.

## [0.7.0] - 2026-05-21

### Added (v0.7 server surface)
- **2 new stylesheet tools** (`resolve_stylesheet`, `find_style_override`) added to all
  adapter snippets (Cursor, Gemini Gem, OpenAI Custom GPT), routing matrix §1 & §2,
  Appendix table, and dev persona. `resolve_stylesheet` enumerates a module's CSS/SCSS
  files; `find_style_override` does pgvector semantic search (with import-chain traversal) for
  selector/variable origin and overrides.
- **`from_module` filter** on `model_inspect` (method=`summary`/`fields`/`field`) and
  `entity_lookup` (kind=`model`/`field`) - restrict results to declarations from a
  specific module.
- **`kind` filter** on `model_inspect` (method=`fields`) - filter fields by type
  (e.g. `'many2one'`).
- **`view_type` filter** on `model_inspect` (method=`views`) and `module_inspect`
  (method=`views`) - filter by view type (e.g. `'form'`/`'tree'`).
- **`bound_model` filter** on `module_inspect` (method=`owl`) - restrict OWL components
  to those bound to a specific model.
- **`era` filter** on `module_inspect` (method=`js`) - filter JS patches by era
  (`era1`/`era2`/`era3`).
- **`noqa` support in `lint_check`** - inline `# noqa: RULE_ID` (or bare `# noqa`) in
  the `code` argument suppresses findings on that line. Documented in routing matrix,
  all three adapter snippets, and both affected skills (`odoo-coder`,
  `odoo-code-reviewer`).

### Changed (v0.6 migration - also part of this release)
- **Target server v0.6 tool surface.** The upstream server removed the 10
  deprecated flat tools (`resolve_model`, `resolve_field`, `resolve_method`,
  `resolve_view`, `list_fields`, `list_methods`, `list_views`, `list_owl_components`,
  `list_qweb_templates`, `list_js_patches`) per server ADR-0028. All client adapter
  snippets (Cursor, Gemini Gem, OpenAI Custom GPT), persona docs, and the routing
  matrix have been migrated to reference the 3 superset discriminator tools
  (`model_inspect`, `module_inspect`, `entity_lookup`) that replace them.
- **Removed `odoo-router` classifier agent.** The agent was redundant: Claude Code
  discovers available tools at runtime via the MCP `tools/list` call, and the 3
  superset discriminator tools (`model_inspect`, `module_inspect`, `entity_lookup`)
  handle entity-type routing server-side without a dedicated client-side classifier.
- **Replaced hardcoded tool counts with capability phrasing** across README, snippets,
  and persona docs so the count never drifts out of sync with the server again.
- **Fixed `module_inspect` arg name drift**: routing matrix and adapter snippets now
  consistently use `name` (required) instead of `module` for the module name parameter.

## [0.5.0] - 2026-05-21

### Added
- `BLOCKED_VERSIONS.md` kill-switch registry: add a short SHA to block automatic
  marketplace pin for known-bad commits; `pin-sha.yml` reads the table and skips
  the pin step (fail-soft - CI stays green) when the HEAD SHA matches.
- `commands/connect.md`: added missing `name: connect` frontmatter field to match
  agent/skill convention (`name:` before `description:`).
- Initial **public** release of the Odoo MCP Client as a standalone MIT-licensed
  repository, split out of the `odoo-semantic` monolith.
- 15 persona-specific skills (CEO, Developer, Consultant, Marketer, Sales).
- 2 orchestration agents (`odoo-router`, `odoo-upgrade-planner`).
- `/odoo-semantic:connect` command for one-step MCP server setup.
- Multi-client MCP config snippets (Cursor, ChatGPT Custom GPT, Gemini Gem).
- Per-persona quick-start guides under `docs/personas/`.

### Notes
- This client targeted the v0.5.0 server tool surface (28 tools + 7 MCP Resources).
  The 10 legacy `resolve_*` / `list_*` tools were deprecated and have since been
  removed in the server's v0.6 (see [0.6.0] above).

## [0.4.x] - 2026-04-15

- Pre-split history. The plugin shipped as `dist/odoo-semantic-plugin/` inside the
  monolith repository. Full server-side changes for this period are recorded in the
  server CHANGELOG (available after sign-up at https://odoo-semantic.viindoo.com/).

## [0.3.x] - 2026-03-01

- M7.5 persona-skill batch: the original 15-skill set and routing agents were
  introduced. See the
  server CHANGELOG (available after sign-up at https://odoo-semantic.viindoo.com/)
  for the detailed history.
