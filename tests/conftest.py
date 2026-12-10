"""Offline test harness (F14): no outside network, no API key, throwaway data.

Needs the local Postgres and Redis of docker-compose.test.yml (`make test-services`).

The environment is fixed at import time, before any test module imports `app`, so settings and
the app factory always see the offline profile, even if a developer has real keys exported.
"""

import ipaddress
import os
import socket
import tempfile
from collections.abc import Iterator
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
import redis
from sqlalchemy.ext import asyncio as sa_asyncio
from sqlalchemy.pool import NullPool

from tests.pg import REDIS_URL, drop_databases, drop_since, mark, new_database

if TYPE_CHECKING:
    from fastapi.testclient import TestClient

_DATA_DIR = Path(tempfile.mkdtemp(prefix="cognidesk-tests-"))

OFFLINE_ENV = {
    "DEMO_MODE": "true",
    "ENVIRONMENT": "test",
    "LLM_PROVIDER": "fake",
    "VECTOR_STORE": "memory",
    "REDIS_URL": REDIS_URL,
    "DATABASE_URL": new_database(),
    "DOCUMENT_STORAGE_PATH": str(_DATA_DIR / "documents"),
    # Blank every credential so a key exported in the developer's shell cannot reach a test.
    "LLM_API_KEY": "",
    "LANGCHAIN_API_KEY": "",
    "LANGCHAIN_TRACING_V2": "false",
}
# The git-ignored .env of a developer who runs the app on Euron must not leak into a test.
_BLANKED = {
    "LLM_MODEL": "",
    "LLM_BASE_URL": "",
    "LLM_MODEL_FAST": "",
    "LLM_MODEL_SMART": "",
    "LLM_MODEL_REASONING": "",
    "EMBEDDING_PROVIDER": "fake",
    "EMBEDDING_MODEL": "",
    "EMBEDDING_BASE_URL": "",
    "EMBEDDING_DIMENSIONS": "384",
}
os.environ.update(OFFLINE_ENV | _BLANKED)

# Tests run several event loops, and a pooled asyncpg connection belongs to one: do not pool.
_create_engine = sa_asyncio.create_async_engine
sa_asyncio.create_async_engine = lambda url, **kw: _create_engine(url, poolclass=NullPool, **kw)

from app.core.config import get_settings  # noqa: E402  (must follow the environment setup above)

_LOCAL_NAMES = {"", "localhost", "127.0.0.1", "::1"}


def _is_local(host: object) -> bool:
    """Loopback only: local servers and the event loop's own socket pair must keep working."""
    if host is None or isinstance(host, int):
        return True
    text = host.decode() if isinstance(host, bytes) else str(host)
    if text in _LOCAL_NAMES:
        return True
    try:
        return ipaddress.ip_address(text).is_loopback
    except ValueError:
        return False


@pytest.fixture(scope="session", autouse=True)
def _block_outside_network() -> Iterator[None]:
    """Turn any attempt to reach a non-local host into an immediate, explicit failure."""
    real_getaddrinfo = socket.getaddrinfo
    real_connect = socket.socket.connect
    real_connect_ex = socket.socket.connect_ex

    def blocked(host: object) -> RuntimeError:
        return RuntimeError(f"network access is disabled in tests (tried to reach {host!r})")

    def getaddrinfo(host, *args, **kwargs):
        if not _is_local(host):
            raise blocked(host)
        return real_getaddrinfo(host, *args, **kwargs)

    def connect(self, address):
        if isinstance(address, tuple) and not _is_local(address[0]):
            raise blocked(address[0])
        return real_connect(self, address)

    def connect_ex(self, address):
        if isinstance(address, tuple) and not _is_local(address[0]):
            raise blocked(address[0])
        return real_connect_ex(self, address)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(socket, "getaddrinfo", getaddrinfo)
        patch.setattr(socket.socket, "connect", connect)
        patch.setattr(socket.socket, "connect_ex", connect_ex)
        yield


@pytest.fixture(autouse=True)
def _fresh_settings() -> Iterator[None]:
    """get_settings() is cached; clear it around every test so env changes are always seen."""
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture(autouse=True)
def _fresh_redis() -> Iterator[None]:
    """Each test gets an empty Redis, so rate-limit counters never leak between tests."""
    from app.core.redis import get_redis

    with redis.Redis.from_url(REDIS_URL) as server:
        server.flushdb()
    get_redis.cache_clear()
    yield
    get_redis.cache_clear()


@pytest.fixture(autouse=True)
def _drop_this_tests_databases() -> Iterator[None]:
    """Drop the private databases a test made once it ends (every one is function scoped)."""
    point = mark()
    yield
    drop_since(point)


@pytest.fixture(scope="session", autouse=True)
def _drop_test_databases() -> Iterator[None]:
    yield
    drop_databases()


@pytest.fixture
def client() -> "Iterator[TestClient]":
    """A test client for the real app. The app is imported here so it sees the offline profile."""
    from fastapi.testclient import TestClient

    import app.main as app_main  # a broken import must fail every API test loudly, never skip it

    # raise_server_exceptions=False so a crashing route returns its real 500 response.
    with TestClient(app_main.create_app(), raise_server_exceptions=False) as test_client:
        yield test_client


def _headers_for(role: str, email: str) -> dict[str, str]:
    from app.core.security import create_access_token

    return {"Authorization": f"Bearer {create_access_token(role, role, email=email)}"}


@pytest.fixture
def agent_headers() -> dict[str, str]:
    return _headers_for("agent", "sam.agent@cognidesk.demo")


@pytest.fixture
def admin_headers() -> dict[str, str]:
    return _headers_for("admin", "admin@cognidesk.demo")


@pytest.fixture
def viewer_headers() -> dict[str, str]:
    return _headers_for("viewer", "vic.viewer@cognidesk.demo")
