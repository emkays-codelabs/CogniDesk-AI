"""The cloud Redis needs a token and TLS: the app must accept a `rediss://:token@host` address."""

import redis.asyncio as aioredis
from redis.asyncio.connection import SSLConnection

from app.core.config import Settings, redact_url
from app.core.readiness import _check_redis

URL = "rediss://:s3cr3t-token@cache.example.amazonaws.com:6379/0"


def test_a_rediss_address_makes_a_tls_connection_that_sends_the_token():
    client = aioredis.from_url(URL, decode_responses=True)

    pool = client.connection_pool
    assert pool.connection_class is SSLConnection
    assert pool.connection_kwargs["password"] == "s3cr3t-token"
    assert pool.connection_kwargs["host"] == "cache.example.amazonaws.com"


def test_the_token_never_appears_in_a_redacted_address():
    assert "s3cr3t-token" not in redact_url(URL)


def test_readiness_accepts_a_rediss_address():
    settings = Settings(redis_url=URL)

    assert _check_redis(settings).status == "ok"
