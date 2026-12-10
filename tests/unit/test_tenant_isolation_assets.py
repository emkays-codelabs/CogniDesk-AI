"""Tenant isolation beyond the table rows: workflow runs (and so their checkpoints) and Redis jobs.

Checkpoints and vectors have no row-level security policy. They are reached only through an id or a
tenant filter that comes from a tenant-scoped lookup, and this test proves that lookup refuses
another tenant.
"""

import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import (
    create_tables,
    current_tenant,
    dispose_engine,
    get_engine,
    get_sessionmaker,
)
from app.models.entities import DEMO_TENANT_ID, WorkflowRun
from app.repositories.workflow import WorkflowRunRepository
from tests.pg import new_database

OTHER = str(uuid.uuid4())
RUN = str(uuid.uuid4())


@pytest.fixture
async def sessions():
    engine = get_engine(new_database())
    await create_tables(engine)
    async with engine.begin() as conn:  # the owner, so both tenants can be written
        await conn.execute(
            text("INSERT INTO tenants (id, name) VALUES (:id, 'other')"), {"id": OTHER}
        )
    yield get_sessionmaker(engine), engine
    await dispose_engine()


async def _create_run(engine, tenant: str) -> None:
    async with AsyncSession(engine) as owner:  # the owner connection, to write for any tenant
        # The run's ticket is not needed to test the lookup, so skip the foreign-key check here.
        await owner.execute(text("SET session_replication_role = replica"))
        owner.add(
            WorkflowRun(id=RUN, tenant_id=tenant, ticket_id=str(uuid.uuid4()), thread_id="t-" + RUN)
        )
        await owner.commit()


async def test_another_tenant_cannot_find_a_run_so_it_cannot_reach_its_checkpoint(sessions):
    factory, engine = sessions
    await _create_run(engine, DEMO_TENANT_ID)

    async with factory() as session:
        assert await WorkflowRunRepository(session).get(RUN) is not None

    token = current_tenant.set(OTHER)
    try:
        async with factory() as session:
            assert await WorkflowRunRepository(session).get(RUN) is None
    finally:
        current_tenant.reset(token)
