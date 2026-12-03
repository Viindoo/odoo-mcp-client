"""The YouTube API Services statement the public README and the setup conversation make, and the
claims behind it, kept true: the links live in one place (youtube_config.POLICY_LINKS), the YouTube
code talks to Google only, and the publish gate of `video-produce` shows the upload certification.
"""
from __future__ import annotations

import re
import shlex
import subprocess
import sys
import urllib.parse
from pathlib import Path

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


def _readme_section():
    start = README.index("### YouTube publishing: your data and the policies")
    return README[start:README.index("\n## ", start)]


def test_the_policy_links_are_the_platform_policies_every_operator_is_bound_by():
    assert {url for _name, url in youtube_config.POLICY_LINKS} == LINKS


def test_the_readme_states_the_data_flow_and_links_every_policy():
    section = _readme_section()
    assert "uses YouTube API Services" in section
    assert "the plugin's authors receive none of it" in section and "your AI assistant's provider" in section
    for url in LINKS:
        assert url in section, url
    assert "consent screen links to are yours" in re.sub(r"\s+", " ", section)
    assert "viindoo" not in section.lower()   # the operator can be anyone: no vendor's policy stands in for theirs


def test_the_readme_says_how_to_disconnect_and_what_that_does_not_do():
    section = _readme_section()
    flat = re.sub(r"\s+", " ", section)
    assert "nothing is deleted on YouTube" in flat and "Every channel authorized with that Google account" in flat
    assert "https://security.google.com/settings/security/permissions" in section


def test_the_setup_conversation_is_given_the_same_statement_and_links(tmp_path):
    out = subprocess.run(["bash", str(STEP), "propose"], capture_output=True, text=True, timeout=60,
                         env={"PATH": "/usr/bin:/bin", "ODOO_AI_HOME": str(tmp_path)}).stdout
    notice = [shlex.split(line)[0] for line in out.splitlines() if line.startswith("NOTICE=")]
    assert len(notice) == 1
    assert youtube_config.POLICY_STATEMENT in notice[0]
    for url in LINKS:
        assert url in notice[0], url


def test_the_youtube_code_sends_nothing_to_viindoo_and_reaches_google_hosts_only():
    """The README says the data goes to Google only; every address the YouTube code names is Google's."""
    files = [LIB / "youtube_upload.py", LIB / "youtube_oauth.py",
             PLUGIN / "scripts" / "mcp" / "odoo_media" / "tools_youtube.py"]
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert "viindoo" not in text.lower(), path
        for url in re.findall(r"https?://[^\s\"')>]+", text):
            host = urllib.parse.urlparse(url).hostname or ""
            assert any(host == h or host.endswith("." + h) for h in GOOGLE_HOSTS), (path.name, url)


def test_the_publish_gate_is_one_question_that_shows_the_certification():
    """The person answers once: the notice rides in the existing gate, made for kids is never asked,
    and texts are checked for every language before that gate."""
    text = (PLUGIN / "workflows" / "video-produce.workflow.yaml").read_text(encoding="utf-8")
    publish = text[text.index("  - id: publish"):]
    gate = re.sub(r"\s*\n\s*#\s*", " ", publish[:publish.index("`pr`")])
    assert "upload_notice" in gate and "word for word" in gate
    assert "ONE question" in gate and "nothing is asked about made for kids" in gate
    assert "`dry_run` true for EVERY language" in gate and "corrected by you in its source" in gate
    assert "asked even when the run has no `listen` line" in gate
