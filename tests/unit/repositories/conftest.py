import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.core.database import create_tables, dispose_engine, get_engine
from app.models.entities import DEMO_TENANT_ID, Tenant
from tests.pg import new_database

OTHER_TENANT_ID = "00000000-0000-4000-8000-000000000002"


@pytest.fixture
async def engine(tmp_path):
    eng = get_engine(new_database())
    await create_tables(eng)
    yield eng
    await dispose_engine()


@pytest.fixture
async def session(engine):
    # The owner connection, without row-level security, so these tests prove the repository
    # filter on its own. tests/unit/test_row_level_security.py proves the database boundary.
    async with async_sessionmaker(engine, expire_on_commit=False)() as s:
        yield s


@pytest.fixture
async def tenants(session):
    session.add(Tenant(id=DEMO_TENANT_ID, name="Demo"))
    session.add(Tenant(id=OTHER_TENANT_ID, name="Other"))
    await session.commit()
    return DEMO_TENANT_ID, OTHER_TENANT_ID
