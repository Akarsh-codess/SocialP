"""Distributed Redis-compatible rate limiter with database fallback."""

from __future__ import annotations

from datetime import timedelta

from flask import request

from app.extensions import db
from app.models.user import RateLimitBucket
from app.services.cache_service import CacheService
from app.utils.security import ensure_utc, utcnow


def get_client_ip() -> str:
    """
    Resolve client IP from request.remote_addr.
    When TRUST_PROXY_COUNT > 0 in production, Werkzeug ProxyFix safely sets remote_addr.
    """
    return request.remote_addr or "unknown"


def check_rate_limit(
    scope: str,
    identifier: str,
    limit: int,
    window_seconds: int,
) -> tuple[bool, int]:
    """
    Increment rate limit counter for (scope, identifier).
    Uses Redis atomic INCR+EXPIRE when REDIS_URL is configured; otherwise DB bucket.
    Returns (allowed: bool, retry_after_seconds: int).
    """
    key = f"rl:{scope}:{identifier}"
    redis_result = CacheService.incr_with_ttl(key, window_seconds)
    if redis_result is not None:
        count, ttl = redis_result
        if count > limit:
            return False, ttl
        return True, 0

    now = utcnow()
    bucket = db.session.get(RateLimitBucket, key)

    if bucket is None:
        bucket = RateLimitBucket(
            key=key,
            count=1,
            window_expires_at=now + timedelta(seconds=window_seconds),
        )
        db.session.add(bucket)
        db.session.commit()
        return True, 0

    expires_at = ensure_utc(bucket.window_expires_at)
    if expires_at is None or now >= expires_at:
        bucket.count = 1
        bucket.window_expires_at = now + timedelta(seconds=window_seconds)
        db.session.commit()
        return True, 0

    if bucket.count >= limit:
        retry_after = max(1, int((expires_at - now).total_seconds()))
        return False, retry_after

    bucket.count += 1
    db.session.commit()
    return True, 0
