"""Automated tests covering QA remediation fixes (Auth/CSRF, OTP fail-closed, Cascades, Rate-limit, Pruning)."""

from __future__ import annotations

import smtplib
import urllib.error
from datetime import timedelta
from unittest.mock import MagicMock, patch

from sqlalchemy import text

from app.extensions import db
from app.models.analytics import ApiRequestMetric, PageViewEvent
from app.models.user import AuditEvent, OtpChallenge, User, UserProfile, UserSession
from app.services.analytics_service import prune_old_telemetry
from app.services.delivery import get_test_otp_outbox
from app.utils.security import utcnow


def test_cross_origin_refresh_csrf_rehydration_and_origin_guard(client, app):
    # Register & verify
    client.post(
        "/api/v1/auth/register",
        json={"name": "Reload Tester", "channel": "email", "contact": "reload@example.com", "password": "Password123"},
    )
    otp = [x for x in get_test_otp_outbox() if x["contact"] == "reload@example.com"][-1]["otp"]
    verify = client.post("/api/v1/auth/verify-otp", json={"contact": "reload@example.com", "otp": otp})
    assert verify.status_code == 200
    assert verify.get_json()["data"]["csrf_token"]

    # Cookie refresh from untrusted Origin is blocked
    bad_origin = client.post("/api/v1/auth/refresh", headers={"Origin": "https://evil.example.com"})
    assert bad_origin.status_code == 403
    assert bad_origin.get_json()["error"]["code"] == "FORBIDDEN_ORIGIN"

    # Cookie refresh from allowed origin rotates tokens and returns fresh access + csrf tokens
    good_refresh = client.post("/api/v1/auth/refresh", headers={"Origin": "http://localhost:5173"})
    assert good_refresh.status_code == 200
    r_data = good_refresh.get_json()["data"]
    assert r_data["access_token"]
    assert r_data["csrf_token"]

    # Using returned Bearer token + CSRF works cleanly without needing document.cookie
    upd = client.put(
        "/api/v1/users/profile",
        headers={
            "Authorization": f"Bearer {r_data['access_token']}",
            "X-CSRF-Token": r_data["csrf_token"],
        },
        json={"bio": "Updated after reload"},
    )
    assert upd.status_code == 200
    assert upd.get_json()["data"]["user"]["profile"]["bio"] == "Updated after reload"


def test_otp_delivery_fail_closed_unconfigured_and_provider_errors(client, app, monkeypatch):
    monkeypatch.setenv("OTP_DELIVERY_MODE", "provider")
    monkeypatch.setenv("EMAIL_PROVIDER", "none")
    monkeypatch.setenv("SMS_PROVIDER", "none")
    app.config["OTP_DELIVERY_MODE"] = "provider"
    app.config["EMAIL_PROVIDER"] = "none"
    app.config["SMS_PROVIDER"] = "none"

    # Unconfigured email registration must fail closed with 503 and NOT create user
    reg = client.post(
        "/api/v1/auth/register",
        json={"name": "Fail Closed", "channel": "email", "contact": "fail@example.com", "password": "Password123"},
    )
    assert reg.status_code == 503
    assert reg.get_json()["error"]["code"] == "OTP_DELIVERY_UNAVAILABLE"
    assert User.query.filter_by(email="fail@example.com").first() is None

    # Resend and forgot-password also fail closed with 503 for any contact (anti-enumeration)
    assert client.post("/api/v1/auth/resend-otp", json={"contact": "nobody@example.com"}).status_code == 503
    assert client.post("/api/v1/auth/forgot-password", json={"contact": "nobody@example.com"}).status_code == 503

    # Configure SMTP and test timeout -> 503 and rollback
    app.config["EMAIL_PROVIDER"] = "smtp"
    monkeypatch.setenv("EMAIL_PROVIDER", "smtp")
    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("EMAIL_FROM", "noreply@example.com")

    with patch("app.services.delivery.smtplib.SMTP", side_effect=TimeoutError("SMTP timed out")):
        timeout_reg = client.post(
            "/api/v1/auth/register",
            json={"name": "Timeout User", "channel": "email", "contact": "timeout@example.com", "password": "Password123"},
        )
    assert timeout_reg.status_code == 503
    assert User.query.filter_by(email="timeout@example.com").first() is None

    # Mocked SMTP success -> 201 Created
    mock_smtp = MagicMock()
    mock_smtp.__enter__.return_value = mock_smtp
    with patch("app.services.delivery.smtplib.SMTP", return_value=mock_smtp):
        ok_reg = client.post(
            "/api/v1/auth/register",
            json={"name": "SMTP Ok", "channel": "email", "contact": "smtpok@example.com", "password": "Password123"},
        )
    assert ok_reg.status_code == 201
    assert ok_reg.get_json()["data"]["delivery_mode"] == "smtp"
    assert mock_smtp.send_message.called

    # Mocked Twilio HTTP failure -> 503
    app.config["SMS_PROVIDER"] = "twilio"
    monkeypatch.setenv("SMS_PROVIDER", "twilio")
    monkeypatch.setenv("TWILIO_ACCOUNT_SID", "AC123")
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", "tok123")
    monkeypatch.setenv("TWILIO_FROM_NUMBER", "+15005550006")
    with patch("app.services.delivery.urllib.request.urlopen", side_effect=urllib.error.URLError("down")):
        sms_fail = client.post(
            "/api/v1/auth/register",
            json={"name": "SMS Fail", "channel": "mobile", "contact": "+919876543211", "password": "Password123"},
        )
    assert sms_fail.status_code == 503


def test_sqlite_fk_pragma_user_cascade_rate_limit_and_pruning(client, app):
    # SQLite PRAGMA foreign_keys must be enabled
    fk_val = db.session.execute(text("PRAGMA foreign_keys")).scalar()
    assert fk_val == 1

    # Register & verify a user, creating profile, session, otp, audit
    client.post(
        "/api/v1/auth/register",
        json={"name": "Cascade User", "channel": "email", "contact": "cascade@example.com", "password": "Password123"},
    )
    otp = [x for x in get_test_otp_outbox() if x["contact"] == "cascade@example.com"][-1]["otp"]
    res = client.post("/api/v1/auth/verify-otp", json={"contact": "cascade@example.com", "otp": otp})
    uid = res.get_json()["data"]["user"]["id"]

    user = db.session.get(User, uid)
    db.session.delete(user)
    db.session.commit()

    assert UserProfile.query.filter_by(user_id=uid).first() is None
    assert UserSession.query.filter_by(user_id=uid).first() is None
    assert OtpChallenge.query.filter_by(user_id=uid).first() is None
    # Audit events persist with user_id set to NULL
    assert AuditEvent.query.filter(AuditEvent.event_type == "auth_account_verified", AuditEvent.user_id.is_(None)).count() >= 1

    # Rate limit on /username-available (limit=60 per 60s)
    hit_429 = False
    for i in range(65):
        r = client.get(f"/api/v1/users/username-available?username=user_{i}")
        if r.status_code == 429:
            hit_429 = True
            break
    assert hit_429

    # Telemetry pruning removes expired metrics & views while retaining recent ones
    old_time = utcnow() - timedelta(days=100)
    db.session.add(ApiRequestMetric(endpoint="/old", method="GET", status_code=200, latency_ms=1.0, created_at=old_time))
    db.session.add(ApiRequestMetric(endpoint="/new", method="GET", status_code=200, latency_ms=1.0, created_at=utcnow()))
    db.session.add(PageViewEvent(path="/", visitor_hash="h1", dedupe_key="d_old", is_bot=False, created_at=old_time))
    db.session.add(PageViewEvent(path="/", visitor_hash="h2", dedupe_key="d_new", is_bot=False, created_at=utcnow()))
    db.session.commit()

    pruned = prune_old_telemetry(metrics_days=30, page_views_days=90)
    assert pruned["deleted_api_metrics"] >= 1
    assert pruned["deleted_page_views"] == 1
    assert PageViewEvent.query.filter_by(dedupe_key="d_new").first() is not None
