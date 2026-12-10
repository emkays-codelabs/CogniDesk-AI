"""N2: fixed-window rate limit per client, backed by Redis."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.redis import get_redis
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.request_id import HEADER, RequestIdMiddleware


class Clock:
    def __init__(self, now: float = 1_000_000.0) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now


def _client(limit: int, clock: Clock, hops: int = 0) -> TestClient:
    app = FastAPI()

    @app.get("/ping")
    async def ping() -> dict[str, str]:
        return {"ok": "yes"}

    @app.get("/health/live")
    async def live() -> dict[str, str]:
        return {"status": "ok"}

    app.add_middleware(RateLimitMiddleware, limit=limit, clock=clock, trusted_proxy_hops=hops)
    app.add_middleware(RequestIdMiddleware)
    return TestClient(app)


@pytest.fixture
def build():
    """Clients held open, so each keeps one event loop for its Redis connection."""
    opened: list[TestClient] = []

    def make(limit: int, clock: Clock, hops: int = 0) -> TestClient:
        opened.append(_client(limit, clock, hops).__enter__())
        return opened[-1]

    yield make
    for client in opened:
        client.__exit__(None, None, None)


def test_request_after_the_limit_is_429_with_retry_after_and_request_id(build):
    c = build(2, Clock())
    assert c.get("/ping").status_code == 200
    assert c.get("/ping").status_code == 200
    blocked = c.get("/ping", headers={HEADER: "abc-123"})
    assert blocked.status_code == 429
    assert blocked.json() == {"detail": "Too many requests"}
    assert 1 <= int(blocked.headers["Retry-After"]) <= 60
    assert blocked.headers[HEADER] == "abc-123"


def test_limit_resets_in_the_next_window(build):
    clock = Clock(1_000_020.0)
    c = build(1, clock)
    assert c.get("/ping").status_code == 200
    assert c.get("/ping").status_code == 429
    clock.now += 60
    assert c.get("/ping").status_code == 200


def test_clients_are_counted_separately(build):
    c = build(1, Clock())
    assert c.get("/ping", headers={"X-Forwarded-For": "1.1.1.1"}).status_code == 200
    # The limiter keys on the socket peer, not a spoofable header, so this is the same client.
    assert c.get("/ping", headers={"X-Forwarded-For": "2.2.2.2"}).status_code == 429


def test_health_probes_are_exempt(build):
    c = build(1, Clock())
    for _ in range(5):
        assert c.get("/health/live").status_code == 200
    assert c.get("/ping").status_code == 200


def test_redis_outage_fails_open(build, monkeypatch: pytest.MonkeyPatch):
    class Broken:
        async def incr(self, *_a):
            raise ConnectionError("down")

    monkeypatch.setattr("app.middleware.rate_limit.get_redis", lambda: Broken())
    c = build(1, Clock())
    assert c.get("/ping").status_code == 200
    assert c.get("/ping").status_code == 200


def test_app_enforces_the_configured_limit(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "2")
    from app.main import create_app

    with TestClient(create_app()) as c:
        codes = [c.get("/api/v1/auth/me").status_code for _ in range(3)]
        assert codes[:2] == [401, 401]
        assert codes[2] == 429
        # CORS is outermost, so even a 429 carries the CORS and request-id headers.
        r = c.get("/api/v1/auth/me", headers={"Origin": "http://localhost:3000"})
        assert r.status_code == 429
        assert r.headers["access-control-allow-origin"] == "http://localhost:3000"
        assert HEADER in r.headers
        assert c.get("/health/live").status_code == 200


def test_the_redis_client_is_cached():
    first = get_redis()
    assert get_redis() is first
    assert type(first).__module__.startswith("redis")


def test_behind_a_load_balancer_each_real_client_gets_its_own_budget(build):
    client = build(1, Clock(), hops=1)

    # The caller forges the left side; the load balancer appends the real address on the right.
    first = client.get("/ping", headers={"X-Forwarded-For": "6.6.6.6, 203.0.113.7"})
    second = client.get("/ping", headers={"X-Forwarded-For": "7.7.7.7, 203.0.113.7"})
    other = client.get("/ping", headers={"X-Forwarded-For": "7.7.7.7, 198.51.100.9"})

    assert first.status_code == 200
    assert second.status_code == 429  # same real client, a different forged prefix
    assert other.status_code == 200  # a different real client


def test_the_header_is_ignored_when_no_proxy_is_trusted(build):
    client = build(1, Clock())

    first = client.get("/ping", headers={"X-Forwarded-For": "1.1.1.1"})
    second = client.get("/ping", headers={"X-Forwarded-For": "2.2.2.2"})

    assert first.status_code == 200
    assert second.status_code == 429  # a forged header does not buy a fresh budget
