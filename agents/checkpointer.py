"""Checkpointer (CLAUDE.md 7.3): where a paused graph keeps its state, in PostgreSQL.

Does: store graph state in the application database, so a run paused for approval survives a
restart and can be resumed under the same `thread_id` by the API or the worker.
The synchronous saver runs in threads: psycopg's async mode does not work on the default Windows
event loop, and this works on every loop.
Must NOT: know about tickets or approvals; it only stores graph state.
"""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from langgraph.checkpoint.postgres import PostgresSaver


def connection_string(database_url: str) -> str:
    """The libpq form of the application's SQLAlchemy URL."""
    return database_url.replace("postgresql+asyncpg://", "postgresql://", 1)


class ThreadedPostgresSaver(PostgresSaver):
    async def aget_tuple(self, config):
        return await asyncio.to_thread(self.get_tuple, config)

    async def alist(self, config, *, filter=None, before=None, limit=None):
        rows = await asyncio.to_thread(
            lambda: list(self.list(config, filter=filter, before=before, limit=limit))
        )
        for row in rows:
            yield row

    async def aput(self, config, checkpoint, metadata, new_versions):
        return await asyncio.to_thread(self.put, config, checkpoint, metadata, new_versions)

    async def aput_writes(self, config, writes, task_id, task_path=""):
        await asyncio.to_thread(self.put_writes, config, writes, task_id, task_path)


@asynccontextmanager
async def open_checkpointer(database_url: str) -> AsyncIterator[PostgresSaver]:
    """Yield a saver on `database_url`; its connection is closed after the block."""
    manager = ThreadedPostgresSaver.from_conn_string(connection_string(database_url))
    saver = await asyncio.to_thread(manager.__enter__)
    try:
        await asyncio.to_thread(saver.setup)
        yield saver
    finally:
        await asyncio.to_thread(manager.__exit__, None, None, None)
