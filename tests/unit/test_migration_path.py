"""One controlled migration path: services only verify; `python -m app.migrate` migrates."""

import os
import pathlib
import subprocess
import sys

import pytest

from app.core.config import get_settings
from app.core.database import (
    SchemaNotCurrent,
    create_tables,
    dispose_engine,
    ensure_schema,
    get_engine,
    verify_schema,
)
from tests.pg import new_database, sync_url

BACKEND = pathlib.Path(__file__).resolve().parents[2] / "backend"


@pytest.fixture
async def fresh():
    url = new_database()
    yield url
    await dispose_engine()


async def test_an_unmigrated_database_is_refused_without_being_changed(fresh):
    engine = get_engine(fresh)

    with pytest.raises(SchemaNotCurrent, match="no migrations"):
        await verify_schema(engine)

    import psycopg

    with psycopg.connect(sync_url(fresh)) as conn:
        tables = conn.execute(
            "SELECT count(*) FROM pg_tables WHERE schemaname = 'public'"
        ).fetchone()
    assert tables[0] == 0, "verifying must not create anything"


async def test_a_database_at_head_passes(fresh):
    engine = get_engine(fresh)
    await create_tables(engine)

    assert await verify_schema(engine) == "0004"


async def test_a_database_behind_this_build_is_refused(fresh):
    engine = get_engine(fresh)
    await create_tables(engine)
    import psycopg

    with psycopg.connect(sync_url(fresh), autocommit=True) as conn:
        conn.execute("UPDATE alembic_version SET version_num = '0003'")

    with pytest.raises(SchemaNotCurrent, match="0003"):
        await verify_schema(engine)


async def test_a_database_ahead_of_this_build_is_allowed_for_a_rollback(fresh):
    engine = get_engine(fresh)
    await create_tables(engine)
    import psycopg

    with psycopg.connect(sync_url(fresh), autocommit=True) as conn:
        conn.execute("UPDATE alembic_version SET version_num = '9999'")

    assert await verify_schema(engine) == "9999"


async def test_ensure_schema_follows_the_setting(fresh, monkeypatch):
    engine = get_engine(fresh)
    monkeypatch.setenv("RUN_MIGRATIONS", "false")
    get_settings.cache_clear()
    try:
        with pytest.raises(SchemaNotCurrent):
            await ensure_schema(engine)
        monkeypatch.setenv("RUN_MIGRATIONS", "true")
        get_settings.cache_clear()
        await ensure_schema(engine)
        assert await verify_schema(engine) == "0004"
    finally:
        get_settings.cache_clear()


def test_the_migrate_command_migrates_and_reports_the_revision():
    url = new_database()

    run = subprocess.run(
        [sys.executable, "-m", "app.migrate"],
        capture_output=True,
        text=True,
        cwd=BACKEND,
        env={**os.environ, "DATABASE_URL": url},
    )

    assert run.returncode == 0, run.stderr
    assert "revision 0004" in run.stdout
    assert "cognidesk-test" not in run.stdout, "the password is never printed"
