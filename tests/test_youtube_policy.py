"""What YouTube's API policies require of the plugin, and the claim behind its privacy statement: the
statement and its links live in one place (youtube_config) and reach the public README and the setup
conversation, the YouTube code talks to Google only, and the publish gate of `video-produce` shows
the certification the tool returns. The wording of the README and of the workflow is free.
"""
from __future__ import annotations

import re
import shlex
import subprocess
import sys
import urllib.parse
from pathlib import Path

from odoo_local_mcp_harness import MEDIA_SERVER, McpClient, hermetic_env

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "odoo-ai-agents"
LIB = PLUGIN / "scripts" / "lib"
STEP = PLUGIN / "scripts" / "setup-steps" / "75-youtube.sh"
README = (PLUGIN / "README.md").read_text(encoding="utf-8")
sys.path.insert(0, str(LIB))
import youtube_config  # noqa: E402

LINKS = {
    "https://www.youtube.com/t/terms", "http://www.google.com/policies/privacy",
}
GOOGLE_HOSTS = ("googleapis.com", "google.com", "youtube.com", "youtu.be", "127.0.0.1")
# The name the API policies require a client to use when it says what it is built on.
SERVICE = "YouTube API Services"
# Where a Google account withdraws the access it granted.
REVOCATION_PAGE = "https://security.google.com/settings/security/permissions"
URL_RE = r"https?://[^\s\"')>\]]+"


def _is_google(url):
    host = urllib.parse.urlparse(url).hostname or ""
    return any(host == h or host.endswith("." + h) for h in GOOGLE_HOSTS)


def _readme_section():
    """The one README section that names the API service."""
    found = [part for part in re.split(r"(?m)^(?=##+ )", README) if SERVICE in " ".join(part.split())]
    assert len(found) == 1, "%d README sections name %s" % (len(found), SERVICE)
    return found[0]


def test_the_policy_links_are_the_platform_policies_every_operator_is_bound_by():
    assert {url for _name, url in youtube_config.POLICY_LINKS} == LINKS
    assert SERVICE in youtube_config.POLICY_STATEMENT


def test_the_readme_links_every_policy_where_it_names_the_api_service():
    """An operator reads the policies they are bound by beside the statement that the plugin uses the
    service. The operator can be anyone, so no other party's policy stands in for theirs."""
    section = _readme_section()
    urls = re.findall(URL_RE, section)
    assert {url for _name, url in youtube_config.POLICY_LINKS} <= set(urls), urls
    assert [url for url in urls if not _is_google(url)] == []
    assert "viindoo" not in section.lower()


def test_the_readme_links_the_page_that_revokes_the_plugins_access():
    """The API policies require a client to say how access to the account is withdrawn."""
    assert REVOCATION_PAGE in re.findall(URL_RE, _readme_section())


def test_the_setup_conversation_is_given_the_same_statement_and_links(tmp_path):
    """The operator is told before configuring anything, from the same source the README follows."""
    out = subprocess.run(["bash", str(STEP), "propose"], capture_output=True, text=True, timeout=60,
                         env={"PATH": "/usr/bin:/bin", "ODOO_AI_HOME": str(tmp_path)}).stdout
    notice = [shlex.split(line)[0] for line in out.splitlines() if line.startswith("NOTICE=")]
    assert len(notice) == 1
    assert youtube_config.POLICY_STATEMENT in notice[0]
    for url in LINKS:
        assert url in notice[0], url


def test_the_youtube_code_sends_nothing_to_viindoo_and_reaches_google_hosts_only():
    """The statement says the data goes to Google, never to the plugin's authors: every address the
    YouTube code names is Google's."""
    files = [LIB / "youtube_upload.py", LIB / "youtube_oauth.py",
             PLUGIN / "scripts" / "mcp" / "odoo_media" / "tools_youtube.py"]
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert "viindoo" not in text.lower(), path
        for url in re.findall(URL_RE, text):
            assert _is_google(url), (path.name, url)


def test_the_publish_gate_shows_the_certification_the_tool_returns(tmp_path):
    """YouTube requires its upload certification where the person confirms an upload: the publish
    phase names the field `youtube_check` always returns it in."""
    with McpClient(hermetic_env(tmp_path / "home"), tmp_path, server=MEDIA_SERVER) as client:
        client.initialize()
        tools = {tool["name"]: tool for tool in client.request("tools/list")["result"]["tools"]}
    success, _error = tools["youtube_check"]["outputSchema"]["anyOf"]
    assert "upload_notice" in success["required"]
    text = (PLUGIN / "workflows" / "video-produce.workflow.yaml").read_text(encoding="utf-8")
    publish = text[text.index("  - id: publish"):].split("\n  - id: ")[0]
    assert re.search(r"\bupload_notice\b", publish)
