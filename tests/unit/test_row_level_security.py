"""Migration 0002: an application session sees only its own tenant, even without a filter."""

import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.core.database import (
    create_tables,
    current_tenant,
    dispose_engine,
    get_engine,
    get_sessionmaker,
)
from app.models.entities import DEMO_TENANT_ID, Base
from tests.pg import new_database

OTHER = str(uuid.uuid4())


@pytest.fixture
async def sessions():
    engine = get_engine(new_database())
    await create_tables(engine)
    async with engine.begin() as conn:  # the owner, so both tenants can be written
        for tenant, name in ((DEMO_TENANT_ID, "demo"), (OTHER, "other")):
            await conn.execute(
                text("INSERT INTO tenants (id, name) VALUES (:id, :name)"),
                {"id": tenant, "name": name},
            )
    yield get_sessionmaker(engine)
    await dispose_engine()


async def _names(sessions) -> list[str]:
    async with sessions() as session:
        return list((await session.execute(text("SELECT name FROM tenants"))).scalars())


async def test_a_query_with_no_filter_returns_only_the_current_tenant(sessions):
    assert await _names(sessions) == ["demo"]

    token = current_tenant.set(OTHER)
    try:
        assert await _names(sessions) == ["other"]
    finally:
        current_tenant.reset(token)


async def test_writing_another_tenants_row_is_refused(sessions):
    async with sessions() as session:
        with pytest.raises(DBAPIError, match="row-level security"):
            await session.execute(
                text("INSERT INTO tenants (id, name) VALUES (:id, 'third')"),
                {"id": str(uuid.uuid4())},
            )


async def test_every_tenant_table_has_a_policy(sessions):
    async with sessions() as session:
        rows = await session.execute(text("SELECT tablename FROM pg_policies"))
        protected = set(rows.scalars())

    expected = {n for n, t in Base.metadata.tables.items() if "tenant_id" in t.columns}
    assert expected | {"tenants"} <= protected
