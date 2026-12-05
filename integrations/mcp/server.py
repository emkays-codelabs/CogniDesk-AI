"""Read-only MCP server (P6-5). Exposes five read tools and nothing else.

MCP is optional. The CogniDesk AI app and its LangGraph workflow never import this package and keep
working when it is not running. The server is its own process, started with `make mcp` (stdio).

Every call, in order: re-check the token, check the role for the tool, apply the rate limit,
bind the server's tenant, run the tool through `ToolRegistry.execute` (timeout, never-raise,
policy), write an audit row, and return either the data or a short, safe error. The registry is
built by `build_read_registry`, which cannot contain a write tool; write tools stay in-process
behind approval (ADR-0004, ADR-0009: write-capable MCP is not decided).

Inputs are bounded by explicit schemas below. Nothing here accepts a tenant from the client.
"""

import logging
import sys
import time
from typing import Annotated, Any, Literal

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from app.core.database import current_tenant
from app.repositories.audit import AuditLogRepository
from app.tools.context import ToolContext, build_context
from app.tools.factory import READ_TOOL_NAMES, build_read_registry
from app.tools.read_tools import build_read_tools
from integrations.mcp.security import (
    TOOL_MIN_ROLE,
    McpAuthError,
    McpIdentity,
    RateLimiter,
    identity_from_env,
    is_allowed,
    rate_limit_from_env,
    recheck,
)

logger = logging.getLogger("cognidesk.mcp")

RecordId = Annotated[
    str,
    Field(
        min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$", description="A CogniDesk AI id."
    ),
]

_SAFE_ERRORS = {
    "timeout": "The tool took too long and was stopped.",
    "unknown_tool": "That tool is not available.",
    "prohibited": "That tool is not available.",
    "approval_required": "That tool is not available.",
}


def _safe_error(raw: str | None) -> str:
    """Map a registry error to a message that cannot leak a stack trace, SQL or a path."""
    text = raw or ""
    if text in _SAFE_ERRORS:
        return _SAFE_ERRORS[text]
    if text.startswith("LookupError"):
        return "No matching record was found."
    return "The tool failed. The details are in the server log."


def build_server(
    ctx: ToolContext,
    identity: McpIdentity,
    limiter: RateLimiter | None = None,
) -> MCPServer:
    if set(TOOL_MIN_ROLE) != set(READ_TOOL_NAMES):
        raise RuntimeError("TOOL_MIN_ROLE must name exactly the read tools")
    registry = build_read_registry(ctx)
    limiter = limiter or RateLimiter(rate_limit_from_env())
    docs = {fn.__name__: (fn.__doc__ or "").strip() for fn in build_read_tools(ctx)}

    async def audit(tool: str, outcome: str, ms: int, arg_names: list[str]) -> None:
        # Best effort: a failed audit write is logged and never changes the tool's result.
        try:
            async with ctx.session_factory() as session:
                await AuditLogRepository(session).append(
                    actor=identity.actor,
                    actor_type="mcp",
                    action=f"MCP {tool}"[:200],
                    resource_type="mcp_tool",
                    resource_id=tool[:64],
                    details={"outcome": outcome, "duration_ms": ms, "arguments": arg_names},
                )
                await session.commit()
        except Exception as exc:
            logger.error("mcp audit write failed: %s", type(exc).__name__)

    async def invoke(tool: str, **kwargs: Any) -> Any:
        # Bind the server's own tenant for the whole call, audit write included, then restore it.
        reset = current_tenant.set(identity.tenant)
        try:
            return await run_checked(tool, **kwargs)
        finally:
            current_tenant.reset(reset)

    async def run_checked(tool: str, **kwargs: Any) -> Any:
        started = time.monotonic()
        names = sorted(kwargs)  # the argument names only: values can hold a customer's words

        def done(outcome: str) -> int:
            return int((time.monotonic() - started) * 1000)

        try:
            current = recheck(identity)
        except McpAuthError as exc:
            await audit(tool, "denied:auth", done("denied"), names)
            raise ToolError(str(exc)) from None
        if not is_allowed(current, tool):
            await audit(tool, "denied:role", done("denied"), names)
            raise ToolError("Your token is not allowed to call this tool.")
        if not limiter.allow():
            await audit(tool, "denied:rate_limit", done("denied"), names)
            raise ToolError("Too many requests. Wait a minute and try again.")
        result = await registry.execute(tool, kwargs)
        if not result.ok:
            logger.error("mcp tool %s failed: %s", tool, (result.error or "")[:300])
            await audit(tool, "error", done("error"), names)
            raise ToolError(_safe_error(result.error))
        await audit(tool, "ok", done("ok"), names)
        return result.data

    server = MCPServer("cognidesk-readonly")

    async def get_customer(customer_id: RecordId) -> Any:
        return await invoke("get_customer", customer_id=customer_id)

    async def get_subscription(customer_id: RecordId) -> Any:
        return await invoke("get_subscription", customer_id=customer_id)

    async def get_ticket_history(
        customer_id: RecordId,
        exclude_ticket_id: Annotated[
            RecordId | None, Field(description="A ticket id to leave out.")
        ] = None,
        limit: Annotated[int, Field(ge=1, le=25, description="How many tickets, 1 to 25.")] = 10,
    ) -> Any:
        return await invoke(
            "get_ticket_history",
            customer_id=customer_id,
            exclude_ticket_id=exclude_ticket_id,
            limit=limit,
        )

    async def search_docs(
        query: Annotated[
            str, Field(min_length=1, max_length=1000, description="What to look for.")
        ],
        top_k: Annotated[int, Field(ge=1, le=20, description="How many results, 1 to 20.")] = 5,
        mode: Literal["hybrid", "semantic", "keyword"] = "hybrid",
    ) -> Any:
        return await invoke("search_docs", query=query, top_k=top_k, mode=mode)

    async def check_service_status(
        service: Annotated[
            str | None,
            Field(
                max_length=64,
                pattern=r"^[A-Za-z0-9 ._-]+$",
                description="One service, such as sso.",
            ),
        ] = None,
    ) -> Any:
        return await invoke("check_service_status", service=service)

    for fn in (
        get_customer,
        get_subscription,
        get_ticket_history,
        search_docs,
        check_service_status,
    ):
        server.add_tool(fn, name=fn.__name__, description=docs[fn.__name__])
    return server


def main() -> None:
    try:
        identity = identity_from_env()
    except McpAuthError as exc:
        # stdout carries the protocol, so the reason goes to stderr, without a traceback.
        print(f"cognidesk-mcp: {exc}", file=sys.stderr)
        raise SystemExit(2) from None
    current_tenant.set(identity.tenant)
    build_server(build_context(), identity).run("stdio")


if __name__ == "__main__":
    main()
