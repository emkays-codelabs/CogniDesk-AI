"""Who is calling the MCP server, which tenant it serves, and how fast it may be called.

The server speaks stdio, so there is no network request to authenticate. The client (Claude Desktop)
launches the process and hands it an access token through `MCP_ACCESS_TOKEN`. The token is checked
with the same code the HTTP API uses (`decode_token`), and again on every call so that an expired
token stops working without a restart.

The tenant is NOT taken from the client. It comes from `MCP_TENANT_ID` in the server's own
environment (the demo tenant when unset), is validated as a UUID, and is bound once for the process.
A tool call carries no tenant argument at all.

Must NOT: import the FastAPI app, reach a write tool, or log a token.
"""

import os
import time
import uuid
from collections import deque
from dataclasses import dataclass

import jwt

from app.core.config import Settings, get_settings
from app.core.security import ROLE_RANK, Principal, decode_token
from app.models.entities import DEMO_TENANT_ID

# The lowest role allowed to call each tool. All five are reads, so a viewer may call them; a name
# that is not listed here is refused, so a tool added to the server without a decision is closed.
TOOL_MIN_ROLE: dict[str, str] = {
    "get_customer": "viewer",
    "get_subscription": "viewer",
    "get_ticket_history": "viewer",
    "search_docs": "viewer",
    "check_service_status": "viewer",
}

DEFAULT_RATE_LIMIT_PER_MINUTE = 60
TOKEN_ENV = "MCP_ACCESS_TOKEN"
TENANT_ENV = "MCP_TENANT_ID"
RATE_ENV = "MCP_RATE_LIMIT_PER_MINUTE"


class McpAuthError(Exception):
    """Raised with a message that is safe to show: it never contains the token or the secret."""


@dataclass(frozen=True)
class McpIdentity:
    principal: Principal
    tenant: str
    token: str = ""

    @property
    def actor(self) -> str:
        return (self.principal.email or self.principal.sub)[:120]


def authenticate(
    token: str | None, tenant: str | None = None, settings: Settings | None = None
) -> McpIdentity:
    """Validate the token and the tenant. Raises `McpAuthError` with a safe message."""
    if not token:
        raise McpAuthError(f"{TOKEN_ENV} is not set. Create a token with scripts/mcp_token.py.")
    try:
        principal = decode_token(token.strip(), settings or get_settings())
    except jwt.ExpiredSignatureError:
        raise McpAuthError("The MCP access token has expired. Create a new one.") from None
    except jwt.InvalidTokenError:
        raise McpAuthError("The MCP access token is not valid for this CogniDesk AI.") from None
    try:
        tenant = str(uuid.UUID(tenant or DEMO_TENANT_ID))
    except ValueError:
        raise McpAuthError(f"{TENANT_ENV} must be a UUID.") from None
    return McpIdentity(principal=principal, tenant=tenant, token=token.strip())


def identity_from_env(env: dict[str, str] | None = None) -> McpIdentity:
    source = os.environ if env is None else env
    return authenticate(source.get(TOKEN_ENV), source.get(TENANT_ENV))


def recheck(identity: McpIdentity, settings: Settings | None = None) -> McpIdentity:
    """Validate the stored token again, so an expiry during a long session takes effect."""
    return authenticate(identity.token, identity.tenant, settings)


def is_allowed(identity: McpIdentity, tool: str) -> bool:
    needed = TOOL_MIN_ROLE.get(tool)
    return needed is not None and ROLE_RANK[identity.principal.role] >= ROLE_RANK[needed]


def rate_limit_from_env(env: dict[str, str] | None = None) -> int:
    raw = (os.environ if env is None else env).get(RATE_ENV)
    try:
        value = int(raw) if raw else DEFAULT_RATE_LIMIT_PER_MINUTE
    except ValueError:
        return DEFAULT_RATE_LIMIT_PER_MINUTE
    return value if value > 0 else DEFAULT_RATE_LIMIT_PER_MINUTE


class RateLimiter:
    """A sliding one-minute window held in this process (one client, one process)."""

    def __init__(self, per_minute: int, clock=time.monotonic) -> None:
        self.per_minute = per_minute
        self._clock = clock
        self._hits: deque[float] = deque()

    def allow(self) -> bool:
        now = self._clock()
        while self._hits and now - self._hits[0] >= 60:
            self._hits.popleft()
        if len(self._hits) >= self.per_minute:
            return False
        self._hits.append(now)
        return True
