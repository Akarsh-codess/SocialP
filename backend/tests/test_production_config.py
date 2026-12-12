"""Production configuration, PostgreSQL URL normalization, and security header tests."""

from __future__ import annotations

import pytest

from app import create_app
from app.config import ProductionConfig, normalize_database_url


def test_normalize_database_url_converts_postgres_schemes():
    assert (
        normalize_database_url("postgres://user:pass@host:5432/socialp")
        == "postgresql+psycopg://user:pass@host:5432/socialp"
    )
    assert (
        normalize_database_url("postgresql://user:pass@host:5432/socialp")
        == "postgresql+psycopg://user:pass@host:5432/socialp"
    )
    assert (
        normalize_database_url("psql 'postgresql://user:pass@host:5432/socialp?sslmode=require'")
        == "postgresql+psycopg://user:pass@host:5432/socialp?sslmode=require"
    )
    assert (
        normalize_database_url('DATABASE_URL="postgresql://user:pass@host:5432/socialp"')
        == "postgresql+psycopg://user:pass@host:5432/socialp"
    )


def test_production_config_rejects_insecure_defaults(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "short")
    monkeypatch.setenv("DATABASE_URL", "sqlite:///prod.db")
    monkeypatch.setenv("OTP_DELIVERY_MODE", "dev_console")
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        ProductionConfig.validate()

    monkeypatch.setenv("SECRET_KEY", "a" * 48)
    with pytest.raises(RuntimeError, match="SQLite is forbidden"):
        ProductionConfig.validate()

    monkeypatch.setenv("DATABASE_URL", "not-a-valid-url")
    with pytest.raises(RuntimeError, match="could not be parsed"):
        ProductionConfig.validate()

    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@db.example.com:5432/socialp")
    with pytest.raises(RuntimeError, match="dev_console"):
        ProductionConfig.validate()

    monkeypatch.setenv("OTP_DELIVERY_MODE", "provider")
    monkeypatch.setenv("SESSION_COOKIE_SECURE", "true")
    monkeypatch.setenv("CORS_ORIGINS", "*")
    with pytest.raises(RuntimeError, match="Wildcard CORS_ORIGINS"):
        ProductionConfig.validate()


def test_production_app_factory_and_security_headers(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SECRET_KEY", "prod-test-secret-key-minimum-32-characters-long")
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@localhost:5432/socialp")
    monkeypatch.setenv("OTP_DELIVERY_MODE", "provider")
    monkeypatch.setenv("SESSION_COOKIE_SECURE", "true")
    monkeypatch.setenv("CORS_ORIGINS", "https://socialp.vercel.app")
    monkeypatch.setenv("TRUSTED_HOSTS", "api.socialp.example")
    monkeypatch.setenv("TRUST_PROXY_COUNT", "1")

    prod_app = create_app("production")
    assert prod_app.config["TRUSTED_HOSTS"] == ["api.socialp.example"]
    assert prod_app.config["SESSION_COOKIE_SECURE"] is True

    client = prod_app.test_client()
    # Untrusted Host header must be rejected
    bad_host = client.get("/api/v1/auth/me", headers={"Host": "evil.attacker.com"})
    assert bad_host.status_code == 400

    # Valid Host header returns security headers & no-store on auth routes
    ok_host = client.get("/api/v1/auth/me", headers={"Host": "api.socialp.example"})
    assert ok_host.status_code == 401
    assert ok_host.headers.get("Cache-Control") == "no-store"
    assert "Strict-Transport-Security" in ok_host.headers
    assert ok_host.headers.get("X-Content-Type-Options") == "nosniff"
