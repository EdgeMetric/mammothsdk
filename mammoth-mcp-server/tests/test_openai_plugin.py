"""The package uploaded to OpenAI's plugin portal keeps to its limits."""

import json
import re
from pathlib import Path
from unittest.mock import patch

from mammoth_mcp_server.config import MCP_RESOURCE_URL
from mammoth_mcp_server.server import mcp_server, register_tools

from .helpers import run

PLUGIN = Path(__file__).parents[1] / "openai-plugin"
MAX_SHORT_FIELD = 30
MAX_LONG_DESCRIPTION = 4000
MAX_STARTER_PROMPTS = 3
MAX_STARTER_PROMPT = 128


def interface() -> dict[str, object]:
    manifest = json.loads((PLUGIN / "plugin.json").read_text())
    return manifest["extensions"]["com.openai"]["interface"]


def test_the_listing_fits_the_portals_limits() -> None:
    listing = interface()

    assert len(listing["displayName"]) <= MAX_SHORT_FIELD
    assert len(listing["shortDescription"]) <= MAX_SHORT_FIELD
    assert len(listing["longDescription"]) <= MAX_LONG_DESCRIPTION
    assert len(listing["defaultPrompt"]) <= MAX_STARTER_PROMPTS
    assert all(len(prompt) <= MAX_STARTER_PROMPT for prompt in listing["defaultPrompt"])


def test_the_images_the_listing_names_are_in_the_package() -> None:
    listing = interface()

    assert (PLUGIN / listing["logo"]).is_file()
    assert (PLUGIN / listing["composerIcon"]).is_file()


def test_the_package_points_at_this_server() -> None:
    servers = json.loads((PLUGIN / "mcp.json").read_text())["mcpServers"]

    assert [server["url"] for server in servers.values()] == [MCP_RESOURCE_URL]


def test_the_skill_points_agents_to_the_setup_playbook() -> None:
    skill = (PLUGIN / "skills" / "mammoth-analytics" / "SKILL.md").read_text()

    assert "https://mammoth.io/SKILL.md" in skill


def test_the_skill_teaches_the_tools_added_for_agents_and_they_exist() -> None:
    skill = (PLUGIN / "skills" / "mammoth-analytics" / "SKILL.md").read_text()
    taught = {"whoami", "usage_get", "load_sample", "query_sql", "download_view"}
    register_tools()
    with patch("mammoth_cli.manifest.loader.server_status", return_value="served"):
        offered = {tool.name for tool in run(mcp_server.list_tools())}

    assert taught <= set(re.findall(r"`([a-z_]+)`", skill))
    assert taught <= offered
    assert "confirmed" in skill and "goes_with_them" in skill
    assert "parquet" in skill and "data-lake" in skill
