"""Redis-compatible cache abstraction with zero-cost in-memory fallback."""

from __future__ import annotations

import json
import threading
import time
from typing import Any

from flask import current_app


class _InMemoryCache:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._store: dict[str, tuple[float | None, str]] = {}

    def get(self, key: str) -> str | None:
        now = time.monotonic()
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            expires_at, value = entry
            if expires_at is not None and now >= expires_at:
                del self._store[key]
                return None
            return value

    def set(self, key: str, value: str, ttl_seconds: int | None = None) -> None:
        expires_at = (time.monotonic() + ttl_seconds) if ttl_seconds else None
        with self._lock:
            self._store[key] = (expires_at, value)

    def delete(self, key: str) -> None:
        with self._lock:
            self._store.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()


_memory_cache = _InMemoryCache()
_redis_clients: dict[str, Any] = {}


def _get_redis_client():
    redis_url = (current_app.config.get("REDIS_URL") or "").strip()
    if not redis_url:
        return None
    if redis_url in _redis_clients:
        return _redis_clients[redis_url]
    try:
        import redis

        client = redis.Redis.from_url(
            redis_url,
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
        _redis_clients[redis_url] = client
        return client
    except Exception:
        return None


class CacheService:
    """Stateless cache helper compatible with Redis in production and memory locally."""

    @staticmethod
    def get_json(key: str) -> Any | None:
        client = _get_redis_client()
        raw: str | None = None
        if client is not None:
            try:
                raw = client.get(key)
            except Exception:
                raw = None
        if raw is None:
            raw = _memory_cache.get(key)
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except Exception:
            return None

    @staticmethod
    def set_json(key: str, value: Any, ttl_seconds: int = 60) -> None:
        encoded = json.dumps(value)
        client = _get_redis_client()
        if client is not None:
            try:
                client.setex(key, ttl_seconds, encoded)
                return
            except Exception:
                pass
        _memory_cache.set(key, encoded, ttl_seconds=ttl_seconds)

    @staticmethod
    def delete(key: str) -> None:
        client = _get_redis_client()
        if client is not None:
            try:
                client.delete(key)
            except Exception:
                pass
        _memory_cache.delete(key)

    @staticmethod
    def clear_local() -> None:
        _memory_cache.clear()

    @staticmethod
    def incr_with_ttl(key: str, window_seconds: int) -> tuple[int, int] | None:
        """Atomic Redis rate-limit increment if Redis is configured; None if unavailable."""
        client = _get_redis_client()
        if client is None:
            return None
        try:
            pipe = client.pipeline()
            pipe.incr(key)
            pipe.ttl(key)
            count, ttl = pipe.execute()
            if ttl is None or ttl < 0:
                client.expire(key, window_seconds)
                ttl = window_seconds
            return int(count), max(1, int(ttl))
        except Exception:
            return None

    @staticmethod
    def check_health() -> dict[str, str]:
        redis_url = (current_app.config.get("REDIS_URL") or "").strip()
        if not redis_url:
            return {"backend": "memory_fallback", "status": "ok"}
        client = _get_redis_client()
        if client is None:
            return {"backend": "redis", "status": "unavailable"}
        try:
            client.ping()
            return {"backend": "redis", "status": "ok"}
        except Exception:
            return {"backend": "redis", "status": "error"}
