import json
import time
from typing import Any

import redis

from app.core.config import get_settings


settings = get_settings()

_memory_cache: dict[str, tuple[float, str]] = {}
_redis_client: redis.Redis | None = None


def get_redis() -> redis.Redis | None:
    global _redis_client
    if _redis_client is not None:
        return _redis_client
    try:
        client = redis.Redis.from_url(settings.redis_url, decode_responses=True, socket_connect_timeout=1)
        client.ping()
        _redis_client = client
        return _redis_client
    except redis.RedisError:
        return None


def cache_get(key: str) -> Any | None:
    client = get_redis()
    if client is not None:
        value = client.get(key)
        return json.loads(value) if value else None

    item = _memory_cache.get(key)
    if item is None:
        return None
    expires_at, payload = item
    if expires_at < time.time():
        _memory_cache.pop(key, None)
        return None
    return json.loads(payload)


def cache_set(key: str, value: Any, ttl_seconds: int | None = None) -> None:
    ttl = ttl_seconds or settings.cache_ttl_seconds
    payload = json.dumps(value, default=str)
    client = get_redis()
    if client is not None:
        client.setex(key, ttl, payload)
        return
    _memory_cache[key] = (time.time() + ttl, payload)


def increment_rate_limit(key: str, window_seconds: int) -> int:
    client = get_redis()
    if client is not None:
        pipe = client.pipeline()
        pipe.incr(key)
        pipe.expire(key, window_seconds, nx=True)
        count, _ = pipe.execute()
        return int(count)

    now = time.time()
    expires_at, count_text = _memory_cache.get(key, (now + window_seconds, "0"))
    if expires_at < now:
        expires_at = now + window_seconds
        count = 0
    else:
        count = int(count_text)
    count += 1
    _memory_cache[key] = (expires_at, str(count))
    return count
