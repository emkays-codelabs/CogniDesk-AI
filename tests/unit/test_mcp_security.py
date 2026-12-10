"""MCP hardening: authentication, authorization, tenant isolation, input bounds, safe errors, audit.

Covers the read-only server in `integrations/mcp`. Everything runs over a throwaway PostgreSQL
file; the client is the SDK's in-process client, so no real transport is involved.
"""

import time

import pytest
from mcp.client import Client
from sqlalchemy import select

from app.core.security import create_access_token
from app.models.entities import DEMO_TENANT_ID, AuditLog, Tenant
from app.repositories.customers import CustomerRepository
from app.tools.factory import READ_TOOL_NAMES, WRITE_TOOL_NAMES
from integrations.mcp.security import (
    TOOL_MIN_ROLE,
    McpAuthError,
    RateLimiter,
    authenticate,
    identity_from_env,
    is_allowed,
    rate_limit_from_env,
)
from integrations.mcp.server import build_server
from tests.pg import as_tenant
from tests.unit.repositories.conftest import OTHER_TENANT_ID


def _token(role="viewer", **kw):
    return create_access_token("mcp-test", role, email="mcp@test.local", **kw)


def _server(ctx, role="viewer", tenant=None, limiter=None):
    return build_server(ctx, authenticate(_token(role), tenant), limiter)


# --- authentication ------------------------------------------------------------------------------
def test_missing_token_is_refused_with_a_safe_message():
    with pytest.raises(McpAuthError) as err:
        authenticate(None)
    assert "MCP_ACCESS_TOKEN" in str(err.value)


def test_garbage_token_is_refused_and_not_echoed():
    with pytest.raises(McpAuthError) as err:
        authenticate("not.a.token")
    assert "not.a.token" not in str(err.value)


def test_expired_token_is_refused():
    with pytest.raises(McpAuthError, match="expired"):
        authenticate(_token(expires_in_seconds=-10))


def test_token_signed_with_another_secret_is_refused():
    import jwt

    forged = jwt.encode(
        {"sub": "x", "role": "admin", "exp": int(time.time()) + 600}, "other-secret", "HS256"
    )
    with pytest.raises(McpAuthError):
        authenticate(forged)


def test_a_token_without_a_known_role_is_refused():
    import jwt

    from app.core.config import get_settings

    bad = jwt.encode(
        {"sub": "x", "role": "root", "exp": int(time.time()) + 600},
        get_settings().effective_jwt_secret,
        "HS256",
    )
    with pytest.raises(McpAuthError):
        authenticate(bad)


def test_tenant_must_be_a_uuid():
    with pytest.raises(McpAuthError, match="UUID"):
        authenticate(_token(), "not-a-uuid")


def test_tenant_defaults_to_the_demo_tenant_and_comes_from_the_environment():
    assert authenticate(_token()).tenant == DEMO_TENANT_ID
    env = {"MCP_ACCESS_TOKEN": _token(), "MCP_TENANT_ID": OTHER_TENANT_ID}
    assert identity_from_env(env).tenant == OTHER_TENANT_ID


async def test_a_token_that_expires_mid_session_stops_working(tool_env):
    identity = authenticate(_token(expires_in_seconds=3))
    async with Client(build_server(tool_env, identity)) as client:
        assert not (await client.call_tool("check_service_status", {})).is_error
        time.sleep(3.2)  # a real expiry: the token is checked again on every call
        result = await client.call_tool("check_service_status", {})
    assert result.is_error and "expired" in str(result.content)


# --- authorization -------------------------------------------------------------------------------
def test_every_read_tool_has_a_role_decision_and_no_write_tool_does():
    assert set(TOOL_MIN_ROLE) == set(READ_TOOL_NAMES)
    assert set(TOOL_MIN_ROLE).isdisjoint(WRITE_TOOL_NAMES)


def test_an_unlisted_tool_is_refused_even_for_an_admin():
    assert not is_allowed(authenticate(_token("admin")), "update_ticket")
    assert is_allowed(authenticate(_token("viewer")), "get_customer")


async def test_a_role_requirement_is_enforced_per_tool(tool_env, monkeypatch):
    monkeypatch.setitem(TOOL_MIN_ROLE, "check_service_status", "admin")
    async with Client(_server(tool_env, "viewer")) as client:
        denied = await client.call_tool("check_service_status", {})
    async with Client(_server(tool_env, "admin")) as client:
        allowed = await client.call_tool("check_service_status", {})
    assert denied.is_error and "not allowed" in str(denied.content)
    assert not allowed.is_error
    assert "denied:role" in [r.details["outcome"] for r in await _audit_rows(tool_env)]


async def test_audit_rows_belong_to_the_tenant_the_server_serves(tool_env):
    await _two_tenants(tool_env)
    async with Client(_server(tool_env, tenant=OTHER_TENANT_ID)) as client:
        await client.call_tool("check_service_status", {})
    with as_tenant(OTHER_TENANT_ID):
        rows = await _audit_rows(tool_env)
    assert [r.tenant_id for r in rows] == [OTHER_TENANT_ID]


# --- read-only boundary --------------------------------------------------------------------------
async def test_all_four_write_tools_are_unavailable_and_nothing_is_written(tool_env):
    async with Client(_server(tool_env, "admin")) as client:
        names = {t.name for t in (await client.list_tools()).tools}
        assert names == set(READ_TOOL_NAMES)
        for name in WRITE_TOOL_NAMES:
            assert (await client.call_tool(name, {})).is_error
            assert (await client.call_tool(name, {"ticket_id": "x"})).is_error
    assert tool_env.integrations.billing.calls == []


# --- input schemas and validation ----------------------------------------------------------------
async def test_every_tool_has_an_input_schema_with_bounds(tool_env):
    async with Client(_server(tool_env)) as client:
        tools = {t.name: t for t in (await client.list_tools()).tools}
    schema = lambda n: tools[n].input_schema["properties"]  # noqa: E731
    assert schema("get_customer")["customer_id"]["maxLength"] == 64
    assert schema("get_ticket_history")["limit"]["maximum"] == 25
    assert schema("search_docs")["top_k"]["maximum"] == 20
    assert schema("search_docs")["mode"]["enum"] == ["hybrid", "semantic", "keyword"]
    assert schema("search_docs")["query"]["maxLength"] == 1000
    for tool in tools.values():
        assert tool.input_schema["type"] == "object"


@pytest.mark.parametrize(
    ("tool", "args"),
    [
        ("get_customer", {}),
        ("get_customer", {"customer_id": ""}),
        ("get_customer", {"customer_id": "a" * 65}),
        ("get_customer", {"customer_id": "x' OR 1=1 --"}),
        ("get_subscription", {"customer_id": "../../etc/passwd"}),
        ("get_ticket_history", {"customer_id": "c1", "limit": 0}),
        ("get_ticket_history", {"customer_id": "c1", "limit": 100000}),
        ("search_docs", {"query": ""}),
        ("search_docs", {"query": "x" * 1001}),
        ("search_docs", {"query": "ok", "top_k": 500}),
        ("search_docs", {"query": "ok", "mode": "sql"}),
        ("check_service_status", {"service": "x" * 65}),
        ("check_service_status", {"service": "sso; drop table"}),
    ],
)
async def test_invalid_input_is_rejected_before_any_tool_runs(tool_env, tool, args):
    async with Client(_server(tool_env)) as client:
        result = await client.call_tool(tool, args)
    assert result.is_error
    audit = await _audit_rows(tool_env)
    assert audit == []  # refused at the schema, so nothing reached the tool or the audit


# --- tenant isolation ----------------------------------------------------------------------------
async def _two_tenants(ctx):
    with as_tenant(OTHER_TENANT_ID):
        async with ctx.session_factory() as session:
            session.add(Tenant(id=OTHER_TENANT_ID, name="Other"))
            await session.commit()
            other = await CustomerRepository(session, OTHER_TENANT_ID).create(
                name="Zed Other", email="zed@other.io", company="OtherCo"
            )
            await session.commit()
            return other.id


async def test_a_client_cannot_read_another_tenants_customer(tool_env):
    other_id = await _two_tenants(tool_env)
    async with Client(_server(tool_env)) as client:  # serves the demo tenant
        result = await client.call_tool("get_customer", {"customer_id": other_id})
    assert result.is_error
    assert "OtherCo" not in str(result.content) and "zed@other.io" not in str(result.content)


async def test_the_other_tenant_server_sees_only_its_own_rows(tool_env, seed_id):
    other_id = await _two_tenants(tool_env)
    demo_id = seed_id("customer", "cust-northwind")
    async with Client(_server(tool_env, tenant=OTHER_TENANT_ID)) as client:
        mine = await client.call_tool("get_customer", {"customer_id": other_id})
        theirs = await client.call_tool("get_customer", {"customer_id": demo_id})
        sub = await client.call_tool("get_subscription", {"customer_id": demo_id})
        history = await client.call_tool("get_ticket_history", {"customer_id": demo_id})
    assert not mine.is_error and "OtherCo" in str(mine.content)
    assert theirs.is_error and "Priya" not in str(theirs.content)
    assert sub.is_error
    assert "CD-" not in str(history.content)


async def test_a_tenant_argument_from_the_client_changes_nothing(tool_env, seed_id):
    other_id = await _two_tenants(tool_env)
    async with Client(_server(tool_env)) as client:
        result = await client.call_tool(
            "get_customer", {"customer_id": other_id, "tenant_id": OTHER_TENANT_ID}
        )
    assert result.is_error and "OtherCo" not in str(result.content)


async def test_the_tenant_binding_does_not_leak_out_of_a_call(tool_env):
    from app.core.database import current_tenant

    async with Client(_server(tool_env, tenant=OTHER_TENANT_ID)) as client:
        await client.call_tool("check_service_status", {})
    assert current_tenant.get() == DEMO_TENANT_ID


# --- errors --------------------------------------------------------------------------------------
async def test_errors_never_carry_a_traceback_class_name_or_sql(tool_env):
    async with Client(_server(tool_env)) as client:
        result = await client.call_tool("get_customer", {"customer_id": "does-not-exist"})
    text = str(result.content)
    assert result.is_error
    for leak in ("Traceback", "LookupError", "sqlalchemy", "SELECT", ".py"):
        assert leak not in text


async def test_an_unexpected_tool_failure_returns_a_generic_message(tool_env):
    async def boom(*_a, **_k):
        raise RuntimeError("postgresql://user:secret@db/internal")

    tool_env.search = boom
    async with Client(_server(tool_env)) as client:
        result = await client.call_tool("search_docs", {"query": "refund"})
    assert result.is_error
    assert "secret" not in str(result.content) and "postgresql" not in str(result.content)


# --- rate limit ----------------------------------------------------------------------------------
def test_rate_limiter_blocks_then_recovers():
    now = [0.0]
    limiter = RateLimiter(2, clock=lambda: now[0])
    assert limiter.allow() and limiter.allow() and not limiter.allow()
    now[0] = 61
    assert limiter.allow()


def test_rate_limit_setting_falls_back_on_bad_values():
    assert rate_limit_from_env({"MCP_RATE_LIMIT_PER_MINUTE": "5"}) == 5
    assert rate_limit_from_env({"MCP_RATE_LIMIT_PER_MINUTE": "abc"}) == 60
    assert rate_limit_from_env({"MCP_RATE_LIMIT_PER_MINUTE": "-3"}) == 60
    assert rate_limit_from_env({}) == 60


async def test_calls_over_the_limit_are_refused(tool_env):
    async with Client(_server(tool_env, limiter=RateLimiter(2))) as client:
        results = [await client.call_tool("check_service_status", {}) for _ in range(3)]
    assert [r.is_error for r in results] == [False, False, True]
    assert "Too many" in str(results[2].content)


# --- audit ---------------------------------------------------------------------------------------
async def _audit_rows(ctx):
    async with ctx.session_factory() as session:
        rows = (
            await session.execute(select(AuditLog).where(AuditLog.actor_type == "mcp"))
        ).scalars()
        return list(rows)


async def test_each_call_is_audited_with_names_but_not_values(tool_env, seed_id):
    cid = seed_id("customer", "cust-northwind")
    async with Client(_server(tool_env)) as client:
        await client.call_tool("get_customer", {"customer_id": cid})
        await client.call_tool("get_customer", {"customer_id": "missing-one"})
    rows = await _audit_rows(tool_env)
    assert [r.action for r in rows] == ["MCP get_customer", "MCP get_customer"]
    assert [r.details["outcome"] for r in rows] == ["ok", "error"]
    assert all(r.details["arguments"] == ["customer_id"] for r in rows)
    assert all(r.actor == "mcp@test.local" for r in rows)
    assert cid not in str([r.details for r in rows]) and "missing-one" not in str(
        [r.details for r in rows]
    )


async def test_refused_calls_are_audited_too(tool_env):
    async with Client(_server(tool_env, limiter=RateLimiter(1))) as client:
        await client.call_tool("check_service_status", {})
        await client.call_tool("check_service_status", {})
    outcomes = [r.details["outcome"] for r in await _audit_rows(tool_env)]
    assert outcomes == ["ok", "denied:rate_limit"]


# --- isolation of MCP from the app ---------------------------------------------------------------
def test_the_app_does_not_import_the_mcp_package():
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    for folder in ("backend/app", "agents", "rag", "memory"):
        for path in (root / folder).rglob("*.py"):
            text = path.read_text(encoding="utf-8")
            assert "integrations.mcp" not in text, path
