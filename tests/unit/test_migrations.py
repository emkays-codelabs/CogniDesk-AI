"""Alembic builds the schema the models describe, and adopts a database made before it."""

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import inspect, text

from app.core.database import create_tables, dispose_engine, get_engine
from app.models.entities import Base
from tests.pg import new_database


@pytest.fixture
async def engine():
    engine = get_engine(new_database())
    yield engine
    await dispose_engine()


def _differences(connection) -> list:
    return compare_metadata(MigrationContext.configure(connection), Base.metadata)


def _version(connection) -> str:
    return connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()


async def test_the_migrations_match_the_models(engine):
    await create_tables(engine)

    async with engine.connect() as conn:
        differences = await conn.run_sync(_differences)

    assert differences == [], 'models changed: run `make migration m="..."`'


async def test_running_them_twice_changes_nothing(engine):
    await create_tables(engine)
    await create_tables(engine)

    async with engine.connect() as conn:
        assert await conn.run_sync(_version)


async def test_a_database_made_before_alembic_is_adopted_and_keeps_its_rows(engine):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.execute(text("INSERT INTO tenants (id, name) VALUES ('t-1', 'Existing tenant')"))

    await create_tables(engine)

    async with engine.connect() as conn:
        assert await conn.run_sync(_version)
        assert (await conn.execute(text("SELECT count(*) FROM tenants"))).scalar_one() == 1
        assert "tickets" in await conn.run_sync(lambda c: inspect(c).get_table_names())
