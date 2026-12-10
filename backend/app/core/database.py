"""Async engine, session factory and schema migration. Imports models, never agents/."""

import uuid
from collections.abc import AsyncIterator
from contextvars import ContextVar
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import event, inspect, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import DEMO_TENANT_ID, Base

_engines: dict[str, AsyncEngine] = {}

MIGRATIONS = Path(__file__).resolve().parents[3] / "database" / "alembic"
MIGRATION_LOCK = 724_001  # any fixed number: one process migrates at a time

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


class TenantSession(Session):
    """Application sessions run under row-level security (migration 0002)."""


@event.listens_for(TenantSession, "after_begin")
def _restrict(session, transaction, connection) -> None:
    # SET LOCAL ends with the transaction, so migrations on the same pool keep the owner's rights.
    connection.exec_driver_sql("SET LOCAL ROLE cognidesk_rls")


def _make_engine(url: str) -> AsyncEngine:
    engine = create_async_engine(url)
    event.listen(engine.sync_engine, "begin", set_tenant)
    return engine


def get_engine(url: str | None = None) -> AsyncEngine:
    url = url or get_settings().database_url
    if url not in _engines:
        _engines[url] = _make_engine(url)
    return _engines[url]


def get_sessionmaker(engine: AsyncEngine | None = None) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(
        engine or get_engine(), expire_on_commit=False, sync_session_class=TenantSession
    )


async def get_session() -> AsyncIterator[AsyncSession]:
    async with get_sessionmaker()() as session:
        yield session


def _migrate(connection) -> None:
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS).replace("%", "%%"))
    config.attributes["connection"] = connection
    tables = set(inspect(connection).get_table_names())
    if "tickets" in tables and "alembic_version" not in tables:
        # Built before Alembic: add any missing table, then record it as the first version.
        Base.metadata.create_all(connection)
        command.stamp(config, "0001")
    command.upgrade(config, "head")


async def create_tables(engine: AsyncEngine | None = None) -> None:
    """Bring the database to the latest Alembic version, creating the tables if it is empty."""
    engine = engine or get_engine()
    async with engine.begin() as conn:
        # The backend and the worker start together; the lock makes the second one wait.
        await conn.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": MIGRATION_LOCK})
        await conn.run_sync(_migrate)


async def dispose_engine() -> None:
    engines = list(_engines.values())
    _engines.clear()
    for engine in engines:
        await engine.dispose()
