"""Authentication & RBAC decorators supporting both HTTP-only cookies and Bearer tokens."""

from __future__ import annotations

from functools import wraps
from typing import Callable

from flask import current_app, g, request

from app.extensions import db
from app.models.user import User, UserSession
from app.utils.responses import api_error
from app.utils.security import decode_access_token, ensure_utc, utcnow

ACCESS_COOKIE_NAME = "socialp_access_token"
REFRESH_COOKIE_NAME = "socialp_refresh_token"
CSRF_COOKIE_NAME = "socialp_csrf_token"


def _extract_access_token() -> tuple[str | None, bool]:
    """Extract JWT from Authorization: Bearer header (mobile/API) or HTTP-only cookie (web)."""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header[7:].strip(), False
    cookie_token = request.cookies.get(ACCESS_COOKIE_NAME)
    if cookie_token:
        return cookie_token, True
    return None, False


def _verify_csrf_for_cookie_request() -> bool:
    """Enforce double-submit CSRF check for state-changing requests authenticated via cookie."""
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return True
    if current_app.config.get("TESTING") and request.headers.get("X-Skip-CSRF-Test") == "1":
        return True
    csrf_cookie = request.cookies.get(CSRF_COOKIE_NAME)
    csrf_header = request.headers.get("X-CSRF-Token")
    return bool(csrf_cookie and csrf_header and csrf_cookie == csrf_header)


def require_auth(fn: Callable) -> Callable:
    """Authenticate current request and verify server-side session is active."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        token, via_cookie = _extract_access_token()
        if not token:
            return api_error("UNAUTHORIZED", "Authentication required.", 401)

        if via_cookie and not _verify_csrf_for_cookie_request():
            return api_error("CSRF_FAILED", "Invalid or missing CSRF token.", 403)

        payload = decode_access_token(token)
        if not payload:
            return api_error("INVALID_TOKEN", "Invalid or expired access token.", 401)

        user_id = payload.get("sub")
        session_id = payload.get("sid")
        if not user_id or not session_id:
            return api_error("INVALID_TOKEN", "Malformed access token.", 401)

        session = db.session.get(UserSession, session_id)
        now = utcnow()
        if (
            session is None
            or session.user_id != user_id
            or session.revoked_at is not None
            or (ensure_utc(session.expires_at) is not None and now >= ensure_utc(session.expires_at))
        ):
            return api_error("SESSION_REVOKED", "Session is no longer active. Please log in again.", 401)

        user = db.session.get(User, user_id)
        if user is None or not user.is_active or not user.is_verified:
            return api_error("ACCOUNT_UNAVAILABLE", "Account is disabled or unverified.", 403)

        g.current_user = user
        g.current_session = session
        return fn(*args, **kwargs)

    return wrapper


def require_role(*allowed_roles: str) -> Callable:
    """Enforce server-side role authorization."""

    def decorator(fn: Callable) -> Callable:
        @wraps(fn)
        @require_auth
        def wrapper(*args, **kwargs):
            user: User = g.current_user
            if user.role not in allowed_roles:
                return api_error(
                    "FORBIDDEN",
                    "You do not have permission to access this resource.",
                    403,
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator
