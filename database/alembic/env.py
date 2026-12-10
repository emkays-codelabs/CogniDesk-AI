"""Alembic environment. The models in backend/app/models are the source of the schema."""

import asyncio

from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import get_settings
from app.core.database import asyncpg_url
from app.models.entities import Base

# Tables other components create and own, so autogenerate must leave them alone.
NOT_OURS = {
    "knowledge_vectors",  # rag/vector_store.py
    "checkpoints",  # LangGraph checkpointer
    "checkpoint_blobs",
    "checkpoint_writes",
    "checkpoint_migrations",
}


def include_name(name, type_, parent_names) -> bool:
    return not (type_ == "table" and name in NOT_OURS)


def run(connection) -> None:
    context.configure(
        connection=connection, target_metadata=Base.metadata, include_name=include_name
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_from_command_line() -> None:
    engine = create_async_engine(asyncpg_url(get_settings().database_url))
    async with engine.begin() as connection:
        await connection.run_sync(run)
    await engine.dispose()


# The application passes its own connection; the command line has none.
if context.config.attributes.get("connection") is not None:
    run(context.config.attributes["connection"])
else:
    asyncio.run(run_from_command_line())
