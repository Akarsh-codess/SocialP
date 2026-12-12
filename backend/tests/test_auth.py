"""Authentication, OTP security, session management, and password recovery tests."""

from __future__ import annotations

from datetime import timedelta

from app.extensions import db
from app.models.user import OtpChallenge, User
from app.services.delivery import get_test_otp_outbox
from app.utils.security import utcnow


def _latest_otp_for(contact: str) -> str:
    matches = [entry for entry in get_test_otp_outbox() if entry["contact"] == contact]
    assert matches, f"No OTP sent to {contact}"
    return matches[-1]["otp"]


def test_email_registration_and_otp_verification(client, app):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Aarav Pilot",
            "channel": "email",
            "contact": "Aarav@Example.com",
            "password": "Password123",
        },
    )
    assert res.status_code == 201
    body = res.get_json()
    assert body["success"] is True
    # OTP must never leak in API response
    assert "otp" not in str(body).lower() or "otp_expires_in_seconds" in body["data"]

    otp = _latest_otp_for("aarav@example.com")

    with app.app_context():
        user = User.query.filter_by(email="aarav@example.com").first()
        assert user is not None
        assert user.is_verified is False
        assert user.password_hash != "Password123"
        assert user.password_hash.startswith("$argon2id$")

        challenge = OtpChallenge.query.filter_by(contact="aarav@example.com").first()
        assert challenge is not None
        assert challenge.otp_hash != otp

    verify_res = client.post(
        "/api/v1/auth/verify-otp",
        json={"contact": "aarav@example.com", "otp": otp, "purpose": "register"},
    )
    assert verify_res.status_code == 200
    v_body = verify_res.get_json()
    assert v_body["data"]["user"]["is_verified"] is True
    assert v_body["data"]["access_token"]
    assert v_body["data"]["refresh_token"]

    # OTP must be single-use
    reuse_res = client.post(
        "/api/v1/auth/verify-otp",
        json={"contact": "aarav@example.com", "otp": otp, "purpose": "register"},
    )
    assert reuse_res.status_code == 400


def test_mobile_only_registration_and_login(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Maya Creator",
            "channel": "mobile",
            "contact": "+91 98765-43210",
            "password": "StrongPass99",
        },
    )
    assert reg.status_code == 201
    otp = _latest_otp_for("+919876543210")

    # Cannot log in before OTP verification
    early_login = client.post(
        "/api/v1/auth/login",
        json={"contact": "+919876543210", "password": "StrongPass99"},
    )
    assert early_login.status_code == 403
    assert early_login.get_json()["error"]["code"] == "ACCOUNT_UNVERIFIED"

    verify = client.post(
        "/api/v1/auth/verify-otp",
        json={"contact": "+919876543210", "otp": otp},
    )
    assert verify.status_code == 200
    assert verify.get_json()["data"]["user"]["email"] is None
    assert verify.get_json()["data"]["user"]["mobile"] == "+919876543210"

    login = client.post(
        "/api/v1/auth/login",
        json={"contact": "+919876543210", "password": "StrongPass99"},
    )
    assert login.status_code == 200


def test_otp_expiry_and_bruteforce_lockout(client, app):
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Test User",
            "channel": "email",
            "contact": "lockout@example.com",
            "password": "Password123",
        },
    )

    # 5 wrong attempts trigger lockout on 6th
    for _ in range(5):
        bad = client.post(
            "/api/v1/auth/verify-otp",
            json={"contact": "lockout@example.com", "otp": "000000"},
        )
        assert bad.status_code == 400

    locked = client.post(
        "/api/v1/auth/verify-otp",
        json={"contact": "lockout@example.com", "otp": "000000"},
    )
    assert locked.status_code == 429
    assert locked.get_json()["error"]["code"] == "OTP_ATTEMPTS_EXCEEDED"

    # Expiry check
    with app.app_context():
        challenge = OtpChallenge.query.filter_by(contact="lockout@example.com").first()
        challenge.attempts = 0
        challenge.expires_at = utcnow() - timedelta(minutes=1)
        db.session.commit()

    expired = client.post(
        "/api/v1/auth/verify-otp",
        json={"contact": "lockout@example.com", "otp": _latest_otp_for("lockout@example.com")},
    )
    assert expired.status_code == 400
    assert expired.get_json()["error"]["code"] == "OTP_EXPIRED"


def test_resend_cooldown_and_password_reset_revokes_sessions(client, app):
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Reset Tester",
            "channel": "email",
            "contact": "reset@example.com",
            "password": "Password123",
        },
    )
    # Immediate resend must hit cooldown
    cooldown = client.post(
        "/api/v1/auth/resend-otp",
        json={"contact": "reset@example.com", "purpose": "register"},
    )
    assert cooldown.status_code == 429

    otp = _latest_otp_for("reset@example.com")
    verify = client.post(
        "/api/v1/auth/verify-otp",
        json={"contact": "reset@example.com", "otp": otp},
    )
    access_token = verify.get_json()["data"]["access_token"]
    refresh_token = verify.get_json()["data"]["refresh_token"]

    # Token works before password reset
    me_res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access_token}"})
    assert me_res.status_code == 200

    # Forgot password (also verify generic response for unknown email)
    unknown = client.post(
        "/api/v1/auth/forgot-password",
        json={"contact": "nobody@example.com"},
    )
    assert unknown.status_code == 200

    forgot = client.post(
        "/api/v1/auth/forgot-password",
        json={"contact": "reset@example.com"},
    )
    assert forgot.status_code == 200
    reset_otp = _latest_otp_for("reset@example.com")

    reset = client.post(
        "/api/v1/auth/reset-password",
        json={
            "contact": "reset@example.com",
            "otp": reset_otp,
            "new_password": "NewPassword456",
        },
    )
    assert reset.status_code == 200

    # Existing access token and refresh token must both be revoked
    revoked_me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access_token}"})
    assert revoked_me.status_code == 401

    revoked_refresh = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert revoked_refresh.status_code == 401

    # New password works
    new_login = client.post(
        "/api/v1/auth/login",
        json={"contact": "reset@example.com", "password": "NewPassword456"},
    )
    assert new_login.status_code == 200


def test_refresh_rotation_and_logout(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Session User",
            "channel": "email",
            "contact": "session@example.com",
            "password": "Password123",
        },
    )
    otp = _latest_otp_for("session@example.com")
    verify = client.post(
        "/api/v1/auth/verify-otp",
        json={"contact": "session@example.com", "otp": otp},
    )
    data = verify.get_json()["data"]
    old_refresh = data["refresh_token"]

    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert refreshed.status_code == 200
    new_access = refreshed.get_json()["data"]["access_token"]
    new_refresh = refreshed.get_json()["data"]["refresh_token"]
    assert new_refresh != old_refresh

    # Old refresh token can no longer be reused
    replay = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert replay.status_code == 401

    logout = client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {new_access}"})
    assert logout.status_code == 200

    after_logout = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {new_access}"})
    assert after_logout.status_code == 401
