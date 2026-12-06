"""Print a CogniDesk AI access token for the read-only MCP server.

    PYTHONPATH=backend uv run python scripts/mcp_token.py [--days 30] [--role viewer]

The token is signed with the JWT secret from your own environment (`JWT_SECRET`, or the Supabase
secret when set), so run it where that secret is available. Put the output in `MCP_ACCESS_TOKEN` in
your Claude Desktop configuration. It is a secret: never commit it. Demo sign-in tokens last eight
hours; this one lasts up to 90 days so a desktop client does not stop working overnight.
"""

import argparse

from app.core.security import ROLE_RANK, create_access_token

MAX_DAYS = 90


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--role", default="viewer", choices=sorted(ROLE_RANK))
    args = parser.parse_args()
    days = max(1, min(args.days, MAX_DAYS))
    print(
        create_access_token(
            "mcp-client",
            args.role,
            email="mcp-client@cognidesk.local",
            expires_in_seconds=days * 86400,
        )
    )


if __name__ == "__main__":
    main()
