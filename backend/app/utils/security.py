"""Cryptographic, password hashing, token, and contact normalization helpers."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from flask import current_app

# Argon2id is the default type in argon2-cffi >= 21.2
_password_hasher = PasswordHasher(
    time_cost=2,
    memory_cost=65536,
    parallelism=2,
    hash_len=32,
    salt_len=16,
)

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MOBILE_REGEX = re.compile(r"^\+?[1-9]\d{7,14}$")
USERNAME_REGEX = re.compile(r"^[a-z0-9_]{3,30}$")

RESERVED_USERNAMES = {
    "admin",
    "superadmin",
    "super-admin",
    "support",
    "help",
    "socialp",
    "official",
    "system",
    "root",
    "api",
    "auth",
    "login",
    "signup",
    "register",
    "dashboard",
    "marketplace",
    "hire",
    "community",
    "pricing",
    "features",
    "media-downloader",
    "moderator",
    "security",
}


def utcnow() -> datetime:
    """Return timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


def ensure_utc(dt: datetime | None) -> datetime | None:
    """Normalize naive SQLite datetimes to UTC-aware datetimes."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def hash_password(password: str) -> str:
    """Hash a password using Argon2id."""
    return _password_hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """Verify a password against an Argon2id hash."""
    try:
        return _password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def generate_otp_code(length: int = 6) -> str:
    """Generate a cryptographically random numeric OTP."""
    upper = 10**length
    return f"{secrets.randbelow(upper):0{length}d}"


def hmac_hash(value: str, purpose: str = "") -> str:
    """Hash sensitive short-lived secrets (OTP, refresh tokens) using HMAC-SHA256."""
    secret = current_app.config["SECRET_KEY"].encode("utf-8")
    payload = f"{purpose}:{value}".encode("utf-8")
    return hmac.new(secret, payload, hashlib.sha256).hexdigest()


def verify_hmac_hash(expected_hash: str, candidate: str, purpose: str = "") -> bool:
    """Constant-time verification of an HMAC-SHA256 hash."""
    candidate_hash = hmac_hash(candidate, purpose=purpose)
    return hmac.compare_digest(expected_hash, candidate_hash)


def generate_random_token(nbytes: int = 32) -> str:
    """Generate a URL-safe cryptographically random token."""
    return secrets.token_urlsafe(nbytes)


def issue_access_token(user_id: str, session_id: str, role: str) -> str:
    """Issue a signed JWT access token bound to a server-side session."""
    now = utcnow()
    ttl_minutes = current_app.config["ACCESS_TOKEN_TTL_MINUTES"]
    payload: dict[str, Any] = {
        "sub": user_id,
        "sid": session_id,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=ttl_minutes)).timestamp()),
        "type": "access",
    }
    return jwt.encode(payload, current_app.config["SECRET_KEY"], algorithm="HS256")


def decode_access_token(token: str) -> dict[str, Any] | None:
    """Decode and validate a signed JWT access token."""
    try:
        payload = jwt.decode(
            token,
            current_app.config["SECRET_KEY"],
            algorithms=["HS256"],
        )
        if payload.get("type") != "access":
            return None
        return payload
    except jwt.PyJWTError:
        return None


def normalize_email(email: str) -> str:
    """Normalize an email address to lowercase stripped form."""
    return email.strip().lower()


def normalize_mobile(mobile: str) -> str:
    """Strip whitespace, hyphens, and parentheses from mobile numbers."""
    cleaned = re.sub(r"[\s\-()]", "", mobile.strip())
    if cleaned.startswith("00"):
        cleaned = "+" + cleaned[2:]
    return cleaned


def detect_contact_channel(contact: str) -> tuple[str, str] | tuple[None, None]:
    """Detect whether contact is email or mobile and return (channel, normalized)."""
    stripped = contact.strip()
    if "@" in stripped:
        norm = normalize_email(stripped)
        if EMAIL_REGEX.match(norm):
            return "email", norm
        return None, None
    norm_mobile = normalize_mobile(stripped)
    if MOBILE_REGEX.match(norm_mobile):
        return "mobile", norm_mobile
    return None, None
