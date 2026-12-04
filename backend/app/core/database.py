"""Async engine, session factory and table creation. Imports models, never agents/."""

import uuid
from collections.abc import AsyncIterator
from contextvars import ContextVar
from pathlib import Path

from sqlalchemy import event
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import get_settings
from app.models.entities import DEMO_TENANT_ID, Base

_engines: dict[str, AsyncEngine] = {}

# The tenant every transaction runs as. v1 has one tenant, so this stays at the default; a later
# request-scoped tenant sets it from the verified token, never from a query or a body (D1).
current_tenant: ContextVar[str] = ContextVar("current_tenant", default=DEMO_TENANT_ID)


def set_tenant(conn) -> None:
    """Bind the transaction to its tenant so the Postgres row-level security policies can apply.

    `SET LOCAL` lasts for this transaction only, so a pooled connection never carries one request's
    tenant into the next. The value is parsed as a UUID first because SET cannot take a bound
    parameter, and a value that is not a UUID must never reach the statement text.
    """
    tenant = str(uuid.UUID(current_tenant.get()))
    conn.exec_driver_sql(f"SET LOCAL app.tenant_id = '{tenant}'")


def _make_engine(url: str) -> AsyncEngine:
    parsed = make_url(url)
    is_sqlite = parsed.get_backend_name() == "sqlite"
    if is_sqlite and parsed.database and parsed.database != ":memory:":
        # SQLite will not create the directory itself.
        Path(parsed.database).parent.mkdir(parents=True, exist_ok=True)
    engine = create_async_engine(url)
    if parsed.get_backend_name() == "postgresql":
        event.listen(engine.sync_engine, "begin", set_tenant)
    if is_sqlite:

        @event.listens_for(engine.sync_engine, "connect")
        def _foreign_keys_on(dbapi_conn, _record) -> None:
            # SQLite ignores foreign keys unless asked; Postgres would catch the bugs it hides.
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


def get_engine(url: str | None = None) -> AsyncEngine:
    url = url or get_settings().database_url
    if url not in _engines:
        _engines[url] = _make_engine(url)
    return _engines[url]


def get_sessionmaker(engine: AsyncEngine | None = None) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine or get_engine(), expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with get_sessionmaker()() as session:
        yield session


async def create_tables(engine: AsyncEngine | None = None) -> None:
    engine = engine or get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def dispose_engine() -> None:
    engines = list(_engines.values())
    _engines.clear()
    for engine in engines:
        await engine.dispose()
