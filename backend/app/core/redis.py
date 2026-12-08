from functools import lru_cache

import redis.asyncio as aioredis

from app.core.config import get_settings


@lru_cache
def get_redis() -> aioredis.Redis:
    """The shared async Redis client for REDIS_URL.

    Cached per process; tests call `get_redis.cache_clear()` to get a new client.
    """
    return aioredis.from_url(get_settings().redis_url, decode_responses=True)
