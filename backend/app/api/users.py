"""Onboarding and user profile API endpoints."""

from __future__ import annotations

from datetime import timedelta

from flask import Blueprint, current_app, g, request
from pydantic import ValidationError

from app.extensions import db
from app.models.user import User, UserProfile
from app.schemas.user import OnboardingRequest, ProfileUpdateRequest
from app.services.auth_service import record_audit_event
from app.utils.auth_middleware import require_auth
from app.utils.rate_limit import check_rate_limit, get_client_ip
from app.utils.responses import api_error, api_success
from app.utils.security import RESERVED_USERNAMES, USERNAME_REGEX, ensure_utc, utcnow

users_bp = Blueprint("users", __name__, url_prefix="/api/v1/users")


def _apply_username_change(profile: UserProfile, new_username: str | None) -> tuple[bool, str | None]:
    if new_username is None or new_username == profile.username:
        return True, None

    existing = UserProfile.query.filter(
        UserProfile.username == new_username,
        UserProfile.user_id != profile.user_id,
    ).first()
    if existing is not None:
        return False, "That username is already taken."

    if profile.username and profile.username_changed_at:
        cooldown_days = current_app.config.get("USERNAME_CHANGE_COOLDOWN_DAYS", 14)
        next_allowed = ensure_utc(profile.username_changed_at) + timedelta(days=cooldown_days)
        if utcnow() < next_allowed:
            return False, f"Usernames can be changed once every {cooldown_days} days."

    profile.username = new_username
    profile.username_changed_at = utcnow()
    return True, None


@users_bp.get("/username-available")
def check_username_available():
    allowed, retry_after = check_rate_limit(
        "users_username_check", get_client_ip(), limit=60, window_seconds=60
    )
    if not allowed:
        return api_error(
            "RATE_LIMITED",
            "Too many username checks. Please try again shortly.",
            429,
            {"retry_after_seconds": retry_after},
        )
    raw = (request.args.get("username") or "").strip().lower()
    if not USERNAME_REGEX.match(raw):
        return api_success(
            data={"username": raw, "available": False, "reason": "Must be 3-30 lowercase alphanumeric or underscore characters."},
        )
    if raw in RESERVED_USERNAMES:
        return api_success(
            data={"username": raw, "available": False, "reason": "Reserved username."},
        )
    exists = UserProfile.query.filter_by(username=raw).first() is not None
    return api_success(
        data={"username": raw, "available": not exists, "reason": None if not exists else "Already taken."},
    )


@users_bp.get("/profile")
@require_auth
def get_profile():
    user: User = g.current_user
    return api_success(data={"user": user.to_public_dict()})


@users_bp.post("/onboarding")
@require_auth
def complete_onboarding():
    raw = request.get_json(silent=True)
    if not isinstance(raw, dict):
        return api_error("VALIDATION_ERROR", "Invalid JSON request body.", 400)

    try:
        payload = OnboardingRequest.model_validate(raw)
    except ValidationError as exc:
        return api_error("VALIDATION_ERROR", exc.errors()[0]["msg"], 422, {"errors": exc.errors()})

    user: User = g.current_user
    profile = user.profile
    if profile is None:
        profile = UserProfile(user_id=user.id)
        db.session.add(profile)

    ok, err_msg = _apply_username_change(profile, payload.username)
    if not ok:
        return api_error("USERNAME_UNAVAILABLE", err_msg or "Username unavailable.", 409)

    user.account_type = payload.account_type
    user.onboarding_completed = True
    profile.bio = payload.bio
    profile.country = payload.country
    profile.language = payload.language
    profile.niche = payload.niche
    profile.business_category = payload.business_category
    profile.skills = payload.skills
    profile.social_platforms = payload.social_platforms
    profile.interests = payload.interests
    profile.goals = payload.goals

    record_audit_event(
        event_type="user_onboarding_completed",
        user_id=user.id,
        ip_address=get_client_ip(),
        details={"account_type": payload.account_type, "niche": payload.niche},
    )
    db.session.commit()
    return api_success(
        data={"user": user.to_public_dict()},
        message="Onboarding completed.",
    )


@users_bp.put("/profile")
@require_auth
def update_profile():
    raw = request.get_json(silent=True)
    if not isinstance(raw, dict):
        return api_error("VALIDATION_ERROR", "Invalid JSON request body.", 400)

    try:
        payload = ProfileUpdateRequest.model_validate(raw)
    except ValidationError as exc:
        return api_error("VALIDATION_ERROR", exc.errors()[0]["msg"], 422, {"errors": exc.errors()})

    user: User = g.current_user
    profile = user.profile
    if profile is None:
        profile = UserProfile(user_id=user.id)
        db.session.add(profile)

    if payload.username is not None:
        ok, err_msg = _apply_username_change(profile, payload.username)
        if not ok:
            return api_error("USERNAME_UNAVAILABLE", err_msg or "Username unavailable.", 409)

    if payload.name is not None:
        user.name = payload.name
    if payload.account_type is not None:
        user.account_type = payload.account_type
    if payload.bio is not None:
        profile.bio = payload.bio
    if payload.country is not None:
        profile.country = payload.country
    if payload.language is not None:
        profile.language = payload.language
    if payload.niche is not None:
        profile.niche = payload.niche
    if payload.business_category is not None:
        profile.business_category = payload.business_category
    if payload.skills is not None:
        profile.skills = payload.skills
    if payload.social_platforms is not None:
        profile.social_platforms = payload.social_platforms
    if payload.interests is not None:
        profile.interests = payload.interests
    if payload.goals is not None:
        profile.goals = payload.goals
    if payload.is_public is not None:
        profile.is_public = payload.is_public

    db.session.commit()
    return api_success(
        data={"user": user.to_public_dict()},
        message="Profile updated successfully.",
    )
