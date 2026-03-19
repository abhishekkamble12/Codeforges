"""Redis cache service for skill normalization and session state."""

import json
import asyncio
from typing import Any

import redis.asyncio as aioredis

from core.config import get_settings
from core.logging import get_logger
from core.exceptions import CacheError

logger = get_logger("redis_service")

_pool: aioredis.Redis | None = None


async def get_redis() -> aioredis.Redis:
    """Return a singleton async Redis connection."""
    global _pool
    if _pool is None:
        settings = get_settings()
        _pool = aioredis.from_url(
            settings.REDIS_URL, decode_responses=True, encoding="utf-8"
        )
    return _pool


async def cache_get(key: str) -> Any | None:
    """Retrieve a cached value by key.

    Args:
        key: Cache key.

    Returns:
        Deserialized value or None if missing/expired.
    """
    try:
        client = await get_redis()
        raw = await client.get(key)
        if raw is None:
            return None
        return json.loads(raw)
    except Exception as exc:
        logger.warning(f"Redis GET failed for {key}: {exc}")
        return None


async def cache_set(key: str, value: Any, ttl: int | None = None) -> None:
    """Store a value in the cache with optional TTL.

    Args:
        key: Cache key.
        value: Value to serialize and store.
        ttl: Time-to-live in seconds (defaults to config value).
    """
    settings = get_settings()
    ttl = ttl or settings.REDIS_TTL_SECONDS
    try:
        client = await get_redis()
        await client.setex(key, ttl, json.dumps(value, default=str))
    except Exception as exc:
        logger.warning(f"Redis SET failed for {key}: {exc}")


async def cache_delete(key: str) -> None:
    """Delete a key from the cache.

    Args:
        key: Cache key to remove.
    """
    try:
        client = await get_redis()
        await client.delete(key)
    except Exception as exc:
        logger.warning(f"Redis DELETE failed for {key}: {exc}")


async def store_session_state(session_id: str, data: dict) -> None:
    """Store pipeline session state in Redis.

    Args:
        session_id: Unique session identifier.
        data: Session state dictionary.
    """
    await cache_set(f"session:{session_id}", data, ttl=86400)


async def get_session_state(session_id: str) -> dict | None:
    """Retrieve pipeline session state.

    Args:
        session_id: Session identifier.

    Returns:
        Session state dict or None.
    """
    return await cache_get(f"session:{session_id}")


async def check_health() -> dict[str, Any]:
    """Verify Redis connectivity with a PING."""
    try:
        client = await get_redis()
        await client.ping()
        return {"status": "healthy"}
    except Exception:
        return {"status": "unhealthy"}


async def close() -> None:
    """Close the Redis connection pool."""
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None
