"""FR-27: an admin can erase everything remembered about one customer, and only that customer."""

import asyncio

import pytest

from app.core.database import get_sessionmaker
from app.repositories.memory import CustomerMemoryRepository
from app.schemas.common import MemoryType

pytestmark = pytest.mark.filterwarnings("ignore:The HMAC key:UserWarning")

CUSTOMERS = "/api/v1/customers"


@pytest.fixture(autouse=True)
def _private_database(fresh_db):
    """Erasing and seeding notes must not leak into the session's shared database."""


def _customer_id(client, headers, name) -> str:
    return client.get(CUSTOMERS, headers=headers, params={"search": name}).json()["items"][0]["id"]


def _seed_notes(customer_id: str, count: int) -> None:
    async def add():
        async with get_sessionmaker()() as session:
            repo = CustomerMemoryRepository(session)
            for n in range(count):
                await repo.add(
                    customer_id=customer_id,
                    memory_type=MemoryType.note,
                    content=f"erasure test note {n}",
                    confidence=0.9,
                )
            await session.commit()

    asyncio.run(add())


def test_an_admin_erases_one_customers_memory_and_no_one_elses(
    client, admin_headers, agent_headers
):
    target = _customer_id(client, agent_headers, "Priya Raman")
    other = _customer_id(client, agent_headers, "Marcus Webb")
    _seed_notes(target, 12)  # more than the 10 notes a recall returns: erasure must not stop there
    _seed_notes(other, 1)

    done = client.delete(f"{CUSTOMERS}/{target}/memory", headers=admin_headers)

    assert done.status_code == 200, done.text
    assert done.json()["customer_id"] == target
    assert done.json()["rows"] >= 12
    assert client.get(f"{CUSTOMERS}/{target}", headers=agent_headers).json()["memory"] == []
    assert client.get(f"{CUSTOMERS}/{other}", headers=agent_headers).json()["memory"] != []
    # Erasing again is not an error: there is simply nothing left.
    assert client.delete(f"{CUSTOMERS}/{target}/memory", headers=admin_headers).json()["rows"] == 0


def test_only_an_admin_may_erase_memory(client, agent_headers, viewer_headers):
    target = _customer_id(client, agent_headers, "Priya Raman")

    assert client.delete(f"{CUSTOMERS}/{target}/memory", headers=agent_headers).status_code == 403
    assert client.delete(f"{CUSTOMERS}/{target}/memory", headers=viewer_headers).status_code == 403


def test_erasing_the_memory_of_an_unknown_customer_is_a_404(client, admin_headers):
    assert client.delete(f"{CUSTOMERS}/nope/memory", headers=admin_headers).status_code == 404


def test_the_erasure_is_written_to_the_audit_log(client, admin_headers, agent_headers):
    target = _customer_id(client, agent_headers, "Priya Raman")

    client.delete(f"{CUSTOMERS}/{target}/memory", headers=admin_headers)

    entries = client.get("/api/v1/audit", headers=admin_headers).json()
    items = entries["items"] if isinstance(entries, dict) else entries
    assert any(e["action"] == f"DELETE {CUSTOMERS}/{target}/memory" for e in items)
