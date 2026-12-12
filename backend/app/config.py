"""Application configuration classes loaded dynamically from environment variables."""

from __future__ import annotations

import os
import secrets
from pathlib import Path

from sqlalchemy.engine import make_url

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent


def normalize_database_url(raw_url: str) -> str:
    """Normalize PostgreSQL URLs for SQLAlchemy 2 + psycopg v3."""
    url = raw_url.strip()
    if url.startswith("DATABASE_URL="):
        url = url[len("DATABASE_URL=") :].strip()
    if url.startswith("psql "):
        url = url[len("psql ") :].strip()
    if (url.startswith('"') and url.endswith('"')) or (
        url.startswith("'") and url.endswith("'")
    ):
        url = url[1:-1].strip()
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


class BaseConfig:
    """Shared base configuration for SocialP API."""

    SQLALCHEMY_TRACK_MODIFICATIONS: bool = False
    SQLALCHEMY_ENGINE_OPTIONS: dict = {"pool_pre_ping": True}
    TESTING: bool = False
    DEBUG: bool = False

    @classmethod
    def to_mapping(cls) -> dict:
        return {
            "APP_ENV": os.getenv("APP_ENV", "development"),
            "SECRET_KEY": os.getenv("SECRET_KEY") or secrets.token_hex(32),
            "SQLALCHEMY_TRACK_MODIFICATIONS": cls.SQLALCHEMY_TRACK_MODIFICATIONS,
            "SQLALCHEMY_ENGINE_OPTIONS": cls.SQLALCHEMY_ENGINE_OPTIONS,
            "FRONTEND_URL": os.getenv("FRONTEND_URL", "http://localhost:5173"),
            "CORS_ORIGINS": _split_csv(
                os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
            ),
            "TRUSTED_HOSTS": _split_csv(os.getenv("TRUSTED_HOSTS", "")),
            "TRUST_PROXY_COUNT": int(os.getenv("TRUST_PROXY_COUNT", "0")),
            "ACCESS_TOKEN_TTL_MINUTES": int(os.getenv("ACCESS_TOKEN_TTL_MINUTES", "60")),
            "REFRESH_TOKEN_TTL_DAYS": int(os.getenv("REFRESH_TOKEN_TTL_DAYS", "14")),
            "SESSION_COOKIE_SECURE": (
                os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"
            ),
            "SESSION_COOKIE_SAMESITE": os.getenv("SESSION_COOKIE_SAMESITE", "Lax"),
            "SESSION_COOKIE_DOMAIN": os.getenv("SESSION_COOKIE_DOMAIN", "").strip() or None,
            "OTP_DELIVERY_MODE": os.getenv("OTP_DELIVERY_MODE", "dev_console"),
            "OTP_EXPIRY_MINUTES": int(os.getenv("OTP_EXPIRY_MINUTES", "5")),
            "OTP_RESEND_COOLDOWN_SECONDS": int(
                os.getenv("OTP_RESEND_COOLDOWN_SECONDS", "60")
            ),
            "OTP_MAX_ATTEMPTS": int(os.getenv("OTP_MAX_ATTEMPTS", "5")),
            "USERNAME_CHANGE_COOLDOWN_DAYS": int(
                os.getenv("USERNAME_CHANGE_COOLDOWN_DAYS", "14")
            ),
            "EMAIL_PROVIDER": os.getenv("EMAIL_PROVIDER", "none"),
            "SMS_PROVIDER": os.getenv("SMS_PROVIDER", "none"),
            "REDIS_URL": os.getenv("REDIS_URL", "").strip(),
            "STATS_CACHE_TTL_SECONDS": int(os.getenv("STATS_CACHE_TTL_SECONDS", "60")),
            "STORAGE_BACKEND": os.getenv("STORAGE_BACKEND", "local"),
            "CDN_BASE_URL": os.getenv("CDN_BASE_URL", "").strip(),
            "LOG_LEVEL": os.getenv("LOG_LEVEL", "INFO"),
            "METRICS_SAMPLE_RATE": float(os.getenv("METRICS_SAMPLE_RATE", "0.2")),
            "METRICS_SLOW_MS": float(os.getenv("METRICS_SLOW_MS", "250")),
            "TESTING": cls.TESTING,
            "DEBUG": cls.DEBUG,
        }


class DevelopmentConfig(BaseConfig):
    """Local development configuration (SQLite default, PostgreSQL supported)."""

    DEBUG: bool = True

    @classmethod
    def to_mapping(cls) -> dict:
        cfg = super().to_mapping()
        default_sqlite = f"sqlite:///{(BASE_DIR / 'instance' / 'socialp_dev.db').as_posix()}"
        cfg["SQLALCHEMY_DATABASE_URI"] = normalize_database_url(
            os.getenv("DATABASE_URL", default_sqlite)
        )
        return cfg


class TestingConfig(BaseConfig):
    """Isolated automated test configuration."""

    TESTING: bool = True

    @classmethod
    def to_mapping(cls) -> dict:
        cfg = super().to_mapping()
        cfg.update(
            {
                "APP_ENV": "testing",
                "SECRET_KEY": "test-secret-key-do-not-use-in-production-32chars",
                "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
                "OTP_DELIVERY_MODE": "test_memory",
                "OTP_RESEND_COOLDOWN_SECONDS": 60,
                "SESSION_COOKIE_SECURE": False,
                "SESSION_COOKIE_SAMESITE": "Lax",
                "SESSION_COOKIE_DOMAIN": None,
                "TRUST_PROXY_COUNT": 0,
                "TRUSTED_HOSTS": [],
                "METRICS_SAMPLE_RATE": 1.0,
            }
        )
        return cfg


class ProductionConfig(BaseConfig):
    """Production configuration requiring PostgreSQL, HTTPS cookies, and explicit secrets."""

    DEBUG: bool = False

    @classmethod
    def to_mapping(cls) -> dict:
        cfg = super().to_mapping()
        cfg["APP_ENV"] = "production"
        cfg["DEBUG"] = False
        cfg["SQLALCHEMY_DATABASE_URI"] = normalize_database_url(
            os.getenv("DATABASE_URL", "")
        )
        cfg["SESSION_COOKIE_SECURE"] = (
            os.getenv("SESSION_COOKIE_SECURE", "true").lower() == "true"
        )
        cfg["OTP_DELIVERY_MODE"] = os.getenv("OTP_DELIVERY_MODE", "provider")
        cfg["TRUST_PROXY_COUNT"] = int(os.getenv("TRUST_PROXY_COUNT", "1"))
        cfg["SQLALCHEMY_ENGINE_OPTIONS"] = {
            "pool_pre_ping": True,
            "pool_size": int(os.getenv("DB_POOL_SIZE", "5")),
            "max_overflow": int(os.getenv("DB_MAX_OVERFLOW", "10")),
        }
        return cfg

    @classmethod
    def validate(cls, cfg: dict | None = None) -> None:
        resolved = cfg or cls.to_mapping()
        secret_key = os.getenv("SECRET_KEY", "")
        if not secret_key or len(secret_key) < 32 or "replace-with" in secret_key:
            raise RuntimeError("A strong SECRET_KEY (32+ chars) must be set in production.")

        db_uri = resolved.get("SQLALCHEMY_DATABASE_URI", "")
        if not db_uri:
            raise RuntimeError("DATABASE_URL must be set in production.")
        if db_uri.startswith("sqlite"):
            raise RuntimeError("SQLite is forbidden in production; configure PostgreSQL DATABASE_URL.")
        try:
            parsed_url = make_url(db_uri)
        except Exception as exc:
            raise RuntimeError(
                "DATABASE_URL is invalid and could not be parsed. "
                "Expected format: postgresql://user:password@host/dbname?sslmode=require"
            ) from exc
        if parsed_url.get_backend_name() != "postgresql" or not parsed_url.host or not parsed_url.database:
            raise RuntimeError(
                "DATABASE_URL must be a valid PostgreSQL connection URL including host and database name."
            )

        if resolved.get("OTP_DELIVERY_MODE") == "dev_console":
            raise RuntimeError("OTP_DELIVERY_MODE=dev_console is forbidden in production.")

        if not resolved.get("SESSION_COOKIE_SECURE"):
            raise RuntimeError("SESSION_COOKIE_SECURE must be true in production over HTTPS.")

        samesite = str(resolved.get("SESSION_COOKIE_SAMESITE", "Lax"))
        if samesite.lower() == "none" and not resolved.get("SESSION_COOKIE_SECURE"):
            raise RuntimeError("SameSite=None cookies require SESSION_COOKIE_SECURE=true.")

        cors_origins = resolved.get("CORS_ORIGINS", [])
        if "*" in cors_origins:
            raise RuntimeError("Wildcard CORS_ORIGINS='*' is forbidden with credentialed requests.")

        trusted_hosts = resolved.get("TRUSTED_HOSTS", [])
        if "*" in trusted_hosts:
            raise RuntimeError("Wildcard TRUSTED_HOSTS='*' is not permitted.")


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
