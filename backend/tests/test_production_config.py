"""Production configuration, PostgreSQL URL normalization, and security header tests."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from app import create_app
from app.config import ProductionConfig, normalize_database_url
from app.services.auth_service import AuthServiceError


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

    monkeypatch.setenv("CORS_ORIGINS", "https://social-p.vercel.app")
    monkeypatch.setenv("TRUSTED_HOSTS", "*")
    with pytest.raises(RuntimeError, match="Wildcard TRUSTED_HOSTS"):
        ProductionConfig.validate()


def test_production_app_factory_and_security_headers(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SECRET_KEY", "prod-test-secret-key-minimum-32-characters-long")
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@localhost:5432/socialp")
    monkeypatch.setenv("OTP_DELIVERY_MODE", "provider")
    monkeypatch.setenv("SESSION_COOKIE_SECURE", "true")
    monkeypatch.setenv("FRONTEND_URL", "https://social-p.vercel.app")
    monkeypatch.setenv("CORS_ORIGINS", "https://social-p.vercel.app")
    monkeypatch.setenv("TRUSTED_HOSTS", "socialp.onrender.com")
    monkeypatch.setenv("TRUST_PROXY_COUNT", "1")

    prod_app = create_app("production")
    assert prod_app.config["TRUSTED_HOSTS"] == ["socialp.onrender.com"]
    assert prod_app.config["SESSION_COOKIE_SECURE"] is True

    client = prod_app.test_client()
    # Untrusted Host header must be rejected even if X-Forwarded-Host pretends to be trusted
    bad_host = client.get(
        "/api/v1/auth/me",
        headers={"Host": "evil.attacker.com", "X-Forwarded-Host": "socialp.onrender.com"},
    )
    assert bad_host.status_code == 400

    # Direct Render request succeeds against TRUSTED_HOSTS, and spoofed X-Forwarded-Host is ignored (x_host=0)
    ok_direct = client.get(
        "/api/v1/auth/me",
        headers={"Host": "socialp.onrender.com", "X-Forwarded-Host": "evil.attacker.com"},
    )
    assert ok_direct.status_code == 401
    assert ok_direct.headers.get("Cache-Control") == "no-store"
    assert "Strict-Transport-Security" in ok_direct.headers
    assert ok_direct.headers.get("X-Content-Type-Options") == "nosniff"

    # Vercel rewrite forwards Host: socialp.onrender.com + X-Forwarded-Host: social-p.vercel.app;
    # ignoring X-Forwarded-Host lets TRUSTED_HOSTS=socialp.onrender.com accept both direct and proxied calls
    ok_proxied = client.get(
        "/api/v1/auth/me",
        headers={"Host": "socialp.onrender.com", "X-Forwarded-Host": "social-p.vercel.app"},
    )
    assert ok_proxied.status_code == 401

    # Production cookie refresh requires valid Origin matching CORS_ORIGINS/FRONTEND_URL
    prod_client = prod_app.test_client(use_cookies=False)
    cookie_headers = {
        "Host": "socialp.onrender.com",
        "X-Forwarded-Proto": "https",
        "Cookie": "socialp_refresh_token=dummy-refresh",
    }
    missing_origin = prod_client.post(
        "/api/v1/auth/refresh",
        headers=cookie_headers,
    )
    assert missing_origin.status_code == 403
    assert missing_origin.get_json()["error"]["code"] == "FORBIDDEN_ORIGIN"

    spoofed_origin = prod_client.post(
        "/api/v1/auth/refresh",
        headers={**cookie_headers, "Origin": "https://social-p.vercel.app.evil.com"},
    )
    assert spoofed_origin.status_code == 403
    assert spoofed_origin.get_json()["error"]["code"] == "FORBIDDEN_ORIGIN"

    # Trusted Vercel proxy origin + direct Render same-origin pass Origin validation before session lookup
    with patch(
        "app.api.auth.refresh_user_session",
        side_effect=AuthServiceError("INVALID_SESSION", "Session is invalid or has been revoked.", 401),
    ):
        vercel_origin = prod_client.post(
            "/api/v1/auth/refresh",
            headers={**cookie_headers, "Origin": "https://social-p.vercel.app"},
        )
        assert vercel_origin.status_code == 401
        assert vercel_origin.get_json()["error"]["code"] == "INVALID_SESSION"

        same_origin_render = prod_client.post(
            "/api/v1/auth/refresh",
            headers={**cookie_headers, "Origin": "https://socialp.onrender.com"},
        )
        assert same_origin_render.status_code == 401
        assert same_origin_render.get_json()["error"]["code"] == "INVALID_SESSION"
