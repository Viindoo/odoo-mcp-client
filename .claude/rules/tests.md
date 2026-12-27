---
paths:
  - "tests/**"
---

# Tests

- A test protects a rule. It fails when the rule is broken in the code: prove a new or changed
  test by breaking the rule in a scratch copy and watching it fail.
- Assert what the code decides - an exit code, an error code, a field, a path, a count. A message
  is asserted only where it is the only signal the code gives.
- `make test` distributes by file: a module-scoped fixture is built once per file, and a fixed
  port belongs to one file. One CI job locally: `make test-run TEST_PART=parallel TEST_SHARD=1/2`
  or `TEST_PART=serial`; `TEST_WORKERS=<n|auto>` sets the workers of the parallel pass.
- A test that is reliable only on an unloaded machine - it asserts a time bound, or drives a real
  browser with long waits - is listed in `SERIAL_TESTS` in `tests/conftest.py` and nowhere else;
  it runs alone after the parallel pass.
- During a session `python3` on PATH is the interpreter that runs pytest, so a script or hook
  under test runs on it; a test that builds its own PATH names its own. The suite's default
  state root is an empty throwaway directory, so a developer's shared interpreter never runs it.
- The suite runs on Linux and on macOS. Ask the system about a process through `process_alive`,
  `process_running` and `process_command_line` of `tests/conftest.py`. `/proc` is named only by a
  test whose subject is a Linux facility; it skips, or leaves that one check out, where the
  facility is absent, and is recorded in `tests/test_linux_only_reads.py`.
- A helper several files need has one definition: in `tests/conftest.py`, in a helper module
  beside it, or in the first file of a family whose other files import it.
