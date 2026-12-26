"""A test asks the operating system about a process through `tests/conftest.py`
(`process_alive`, `process_running`, `process_command_line`): they read what every supported
system has, so the answer a test gets on Linux is the one it gets on macOS.

The Linux process filesystem exists on Linux only. A test helper that reads it and falls back
elsewhere runs its fallback on no developer machine: the first run of that branch is the macOS
job, after the push.

`LINUX_ONLY` records the test files whose subject is a Linux facility itself, each with what it
does on a system without one. Another file naming that filesystem fails here: use the shared
helpers; where the subject really is Linux-only, the test skips on a system without the facility
and the file is recorded.
"""
from __future__ import annotations

import re
from pathlib import Path

TESTS = Path(__file__).resolve().parent
PROCFS = re.compile("/pr" + r"oc(?![\w-])")  # the path, never a longer word such as a process name

LINUX_ONLY = {
    "test_allocator_signal_ownership.py": "the port-holder reader; skips where it cannot be read",
    "test_docs_site_build_compare.py": "a stand-in reader keyed on the path, and the macOS case",
    "test_image_sheet.py": "peak memory of a child process; no figure without it",
    "test_memory_admission.py": "control groups; needs a systemd user scope",
    "test_memory_capped_launch.py": "control groups; needs a systemd user scope",
    "test_odoo_local_mcp_catalog.py": "a forged same-boot fingerprint; skips without the scheme",
    "test_odoo_media_mcp.py": "the server's working directory, checked where it can be read",
    "test_resource_limits.py": "the kernel's out-of-memory score; skipif",
    "test_session_anchor.py": "the Linux reader of the session anchor; guarded by LINUX_PROC",
}


def test_only_the_recorded_test_files_name_the_linux_process_filesystem():
    found = {path.name for path in TESTS.glob("*.py") if PROCFS.search(path.read_text(encoding="utf-8"))}
    assert found == set(LINUX_ONLY)
