"""The Supabase public roles cannot touch this application's tables (migration 0004)."""

import psycopg
import pytest
from sqlalchemy import text

from app.core.database import create_tables, dispose_engine, get_engine
from tests.pg import ADMIN_URL, new_database, sync_url


@pytest.fixture
async def engine():
    url = new_database()
    # What Supabase does: both roles exist and get access to every table made in `public`.
    # The roles belong to the whole server and are harmless (no login), so they are left in place.
    with psycopg.connect(ADMIN_URL, autocommit=True) as conn:
        for role in ("anon", "authenticated"):
            conn.execute(
                f"DO $$ BEGIN CREATE ROLE {role} NOLOGIN; "
                "EXCEPTION WHEN duplicate_object OR unique_violation THEN NULL; END $$"
            )
    with psycopg.connect(sync_url(url), autocommit=True) as conn:
        conn.execute(
            "ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO anon, authenticated"
        )
    engine = get_engine(url)
    yield engine
    await dispose_engine()


async def _can_select(engine, role: str, table: str) -> bool:
    async with engine.connect() as conn:
        result = await conn.execute(
            text("SELECT has_table_privilege(:role, :table, 'SELECT')"),
            {"role": role, "table": f"public.{table}"},
        )
        return result.scalar_one()


@pytest.mark.parametrize("role", ["anon", "authenticated"])
async def test_the_public_roles_lose_access_to_existing_and_later_tables(engine, role):
    await create_tables(engine)
    # A table made after the migration, as the checkpointer and vector store do at startup.
    async with engine.begin() as conn:
        await conn.execute(text("CREATE TABLE knowledge_vectors_probe (id int)"))

    assert not await _can_select(engine, role, "tickets")
    assert not await _can_select(engine, role, "knowledge_vectors_probe")


async def test_the_application_role_keeps_its_access(engine):
    await create_tables(engine)

    assert await _can_select(engine, "cognidesk_rls", "tickets")
