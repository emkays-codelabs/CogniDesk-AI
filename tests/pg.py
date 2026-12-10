"""Test databases on the throwaway Postgres from docker-compose.test.yml."""

import os
import uuid
from contextlib import contextmanager

import psycopg

ADMIN_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql://cognidesk:cognidesk-test@127.0.0.1:55432/cognidesk"
)
REDIS_URL = os.environ.get("TEST_REDIS_URL", "redis://127.0.0.1:56379/0")

_created: list[str] = []


def new_database() -> str:
    """Create an empty database and return its application URL."""
    name = f"t_{uuid.uuid4().hex}"
    try:
        with psycopg.connect(ADMIN_URL, autocommit=True, connect_timeout=5) as conn:
            conn.execute(f'CREATE DATABASE "{name}"')
    except psycopg.OperationalError as exc:
        raise RuntimeError("test Postgres is not running: run `make test-services`") from exc
    _created.append(name)
    base = ADMIN_URL.rsplit("/", 1)[0]
    return f"{base.replace('postgresql://', 'postgresql+asyncpg://', 1)}/{name}"


@contextmanager
def as_tenant(tenant: str):
    """Run database work as `tenant`: row-level security refuses another tenant's rows."""
    from app.core.database import current_tenant

    token = current_tenant.set(tenant)
    try:
        yield
    finally:
        current_tenant.reset(token)


def sync_url(database_url: str) -> str:
    return database_url.replace("postgresql+asyncpg://", "postgresql://", 1)


def drop_databases() -> None:
    with psycopg.connect(ADMIN_URL, autocommit=True) as conn:
        while _created:
            conn.execute(f'DROP DATABASE IF EXISTS "{_created.pop()}" WITH (FORCE)')
