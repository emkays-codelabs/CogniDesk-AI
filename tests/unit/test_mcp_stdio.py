"""The MCP server as a real process over stdio, the way Claude Desktop starts it."""

import os
import subprocess
import sys
from pathlib import Path

from mcp.client import Client
from mcp.client.stdio import StdioServerParameters

from app.core.security import create_access_token
from app.tools.factory import READ_TOOL_NAMES

ROOT = Path(__file__).resolve().parents[2]


def _env(**extra):
    return {**os.environ, "PYTHONPATH": "backend", **extra}


def test_the_server_refuses_to_start_without_a_token_and_says_why():
    env = _env()
    env.pop("MCP_ACCESS_TOKEN", None)
    done = subprocess.run(
        [sys.executable, "-m", "integrations.mcp.server"],
        cwd=ROOT, env=env, capture_output=True, text=True, timeout=60,
    )  # fmt: skip
    assert done.returncode == 2
    assert "MCP_ACCESS_TOKEN" in done.stderr and "Traceback" not in done.stderr
    assert done.stdout == ""  # stdout is the protocol channel and must stay clean


def test_the_server_refuses_a_bad_token_without_printing_it():
    done = subprocess.run(
        [sys.executable, "-m", "integrations.mcp.server"],
        cwd=ROOT,
        env=_env(MCP_ACCESS_TOKEN="abc.def.ghi"),
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert done.returncode == 2 and "abc.def.ghi" not in done.stderr + done.stdout


async def test_a_real_stdio_client_lists_and_calls_the_read_tools(tool_env):
    url = tool_env.session_factory.kw["bind"].url
    database_url = url.render_as_string(hide_password=False)
    token = create_access_token("mcp-stdio-test", "viewer", expires_in_seconds=300)
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "integrations.mcp.server"],
        cwd=str(ROOT),
        env=_env(MCP_ACCESS_TOKEN=token, DATABASE_URL=database_url),
    )
    async with Client(params) as client:
        listed = await client.list_tools()
        assert {t.name for t in listed.tools} == set(READ_TOOL_NAMES)
        status = await client.call_tool("check_service_status", {})
        assert not status.is_error
        bad = await client.call_tool("get_ticket_history", {"customer_id": "c1", "limit": 9999})
        assert bad.is_error
