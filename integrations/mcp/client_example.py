"""Example MCP client: starts the read-only server over stdio, lists its tools and calls one.

Run from the repository root, after `make seed`:
    PYTHONPATH=backend uv run python -m integrations.mcp.client_example

It signs a short-lived viewer token with your own JWT secret and hands it to the server through
`MCP_ACCESS_TOKEN`, which is what Claude Desktop does with a token from `scripts/mcp_token.py`.
"""

import asyncio
import os
import sys

from mcp.client import Client
from mcp.client.stdio import StdioServerParameters

from app.core.security import create_access_token


async def main() -> None:
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "integrations.mcp.server"],
        env={
            **os.environ,
            "PYTHONPATH": "backend",
            "MCP_ACCESS_TOKEN": create_access_token(
                "mcp-example", "viewer", expires_in_seconds=600
            ),
        },
    )
    async with Client(params) as client:
        listed = await client.list_tools()
        for tool in listed.tools:
            print(f"{tool.name}: {(tool.description or '').splitlines()[0]}")
        result = await client.call_tool("check_service_status", {})
        print(result.content)


if __name__ == "__main__":
    asyncio.run(main())
