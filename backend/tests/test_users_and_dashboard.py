"""Onboarding, profile permissions, CSRF, and personalised dashboard tests."""

from __future__ import annotations

from app.services.delivery import get_test_otp_outbox


def _register_and_verify(client, name: str, email: str, password: str = "Password123") -> tuple[str, dict]:
    client.post(
        "/api/v1/auth/register",
        json={"name": name, "channel": "email", "contact": email, "password": password},
    )
    otp = [x for x in get_test_otp_outbox() if x["contact"] == email][-1]["otp"]
    res = client.post("/api/v1/auth/verify-otp", json={"contact": email, "otp": otp})
    assert res.status_code == 200
    data = res.get_json()["data"]
    return data["access_token"], data["user"]


def test_onboarding_and_personalised_aviation_feed(client):
    token, _ = _register_and_verify(client, "Captain Sky", "sky@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Reserved username blocked
    reserved = client.get("/api/v1/users/username-available?username=superadmin")
    assert reserved.get_json()["data"]["available"] is False

    # Valid username available
    avail = client.get("/api/v1/users/username-available?username=captain_sky")
    assert avail.get_json()["data"]["available"] is True

    onboard = client.post(
        "/api/v1/users/onboarding",
        headers=headers,
        json={
            "account_type": "creator",
            "username": "captain_sky",
            "bio": "Commercial aviation & flight deck vlogs.",
            "country": "India",
            "language": "en",
            "niche": "Aviation",
            "skills": ["Video Editing", "Storytelling"],
            "social_platforms": ["YouTube", "Instagram"],
            "interests": ["Cockpit tours", "Aircraft engineering"],
            "goals": ["Grow YouTube channel"],
        },
    )
    assert onboard.status_code == 200
    user = onboard.get_json()["data"]["user"]
    assert user["onboarding_completed"] is True
    assert user["account_type"] == "creator"
    assert user["profile"]["username"] == "captain_sky"

    # Username cooldown prevents immediate rename
    rename = client.put(
        "/api/v1/users/profile",
        headers=headers,
        json={"username": "captain_sky_two"},
    )
    assert rename.status_code == 409

    # Dashboard returns real 0 metrics + aviation-tailored cold-start feed
    dash = client.get("/api/v1/dashboard/overview", headers=headers)
    assert dash.status_code == 200
    d_data = dash.get_json()["data"]
    assert d_data["metrics"]["connected_accounts_count"] == 0
    assert d_data["metrics"]["analytics_status"]["available"] is False
    feed_text = " ".join(item["title"] + " " + item["description"] for item in d_data["personalised_feed"]).lower()
    assert "aviation" in feed_text


def test_cookie_csrf_protection_and_auth_required(client):
    # Unauthenticated profile access rejected
    unauth = client.get("/api/v1/users/profile")
    assert unauth.status_code == 401

    _register_and_verify(client, "Cookie Tester", "cookie@example.com")
    # Cookies were set on client by verify-otp. Clear Bearer header and test cookie CSRF
    no_csrf = client.put("/api/v1/users/profile", json={"bio": "Bypass attempt"})
    assert no_csrf.status_code == 403
    assert no_csrf.get_json()["error"]["code"] == "CSRF_FAILED"

    csrf_cookie = client.get_cookie("socialp_csrf_token")
    assert csrf_cookie is not None
    with_csrf = client.put(
        "/api/v1/users/profile",
        headers={"X-CSRF-Token": csrf_cookie.value},
        json={"bio": "Verified CSRF update"},
    )
    assert with_csrf.status_code == 200
    assert with_csrf.get_json()["data"]["user"]["profile"]["bio"] == "Verified CSRF update"
