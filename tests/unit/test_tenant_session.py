"""D1: every transaction carries `SET LOCAL app.tenant_id`, so row-level security can bind."""

import uuid

import pytest
from sqlalchemy import event

from app.core import database
from app.models.entities import DEMO_TENANT_ID


class FakeConnection:
    def __init__(self):
        self.statements: list[str] = []

    def exec_driver_sql(self, statement: str):
        self.statements.append(statement)


def test_a_postgres_transaction_sets_the_tenant_locally():
    conn = FakeConnection()

    database.set_tenant(conn)

    assert conn.statements == [f"SET LOCAL app.tenant_id = '{DEMO_TENANT_ID}'"]


def test_the_tenant_comes_from_the_request_context_not_from_a_query():
    other = str(uuid.uuid4())
    conn = FakeConnection()

    token = database.current_tenant.set(other)
    try:
        database.set_tenant(conn)
    finally:
        database.current_tenant.reset(token)

    assert conn.statements == [f"SET LOCAL app.tenant_id = '{other}'"]


def test_a_value_that_is_not_a_uuid_is_refused_rather_than_interpolated():
    conn = FakeConnection()

    token = database.current_tenant.set("x'; DROP TABLE tickets; --")
    try:
        with pytest.raises(ValueError):
            database.set_tenant(conn)
    finally:
        database.current_tenant.reset(token)

    assert conn.statements == []


def test_the_hook_is_registered_on_the_engine():
    pg = database._make_engine("postgresql+asyncpg://u:p@localhost:5432/cognidesk")

    assert event.contains(pg.sync_engine, "begin", database.set_tenant)
