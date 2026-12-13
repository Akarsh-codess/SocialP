"""Authentication, OTP verification, session management, and password recovery services."""

from __future__ import annotations

from datetime import timedelta

from flask import current_app
from sqlalchemy import desc

from app.extensions import db
from app.models.user import AuditEvent, OtpChallenge, User, UserProfile, UserSession
from app.services.delivery import DeliveryResult, OtpDeliveryService
from app.utils.security import (
    detect_contact_channel,
    ensure_utc,
    generate_otp_code,
    generate_random_token,
    hash_password,
    hmac_hash,
    issue_access_token,
    utcnow,
    verify_hmac_hash,
    verify_password,
)


class AuthServiceError(Exception):
    """Domain error mapped cleanly to standardized JSON API error responses."""

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        details: dict | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}


def record_audit_event(
    event_type: str,
    user_id: str | None = None,
    ip_address: str | None = None,
    details: dict | None = None,
) -> None:
    """Persist a security/activity audit log entry without sensitive fields."""
    event = AuditEvent(
        user_id=user_id,
        event_type=event_type,
        ip_address=ip_address,
        details=details or {},
    )
    db.session.add(event)


def _find_user_by_contact(channel: str, normalized_contact: str) -> User | None:
    if channel == "email":
        return User.query.filter_by(email=normalized_contact).first()
    return User.query.filter_by(mobile=normalized_contact).first()


def _create_otp_challenge(
    user_id: str | None,
    channel: str,
    contact: str,
    purpose: str,
) -> tuple[OtpChallenge, DeliveryResult]:
    now = utcnow()
    cooldown_sec = current_app.config["OTP_RESEND_COOLDOWN_SECONDS"]
    expiry_min = current_app.config["OTP_EXPIRY_MINUTES"]
    max_attempts = current_app.config["OTP_MAX_ATTEMPTS"]

    # Enforce resend cooldown on most recent active challenge
    latest = (
        OtpChallenge.query.filter_by(contact=contact, purpose=purpose, used_at=None)
        .order_by(desc(OtpChallenge.created_at))
        .first()
    )
    if latest is not None:
        resend_at = ensure_utc(latest.resend_available_at)
        if resend_at and now < resend_at:
            wait_seconds = max(1, int((resend_at - now).total_seconds()))
            raise AuthServiceError(
                code="OTP_RESEND_COOLDOWN",
                message=f"Please wait {wait_seconds} seconds before requesting another verification code.",
                status_code=429,
                details={"retry_after_seconds": wait_seconds},
            )
        # Invalidate prior unused challenges for the same contact & purpose
        OtpChallenge.query.filter_by(contact=contact, purpose=purpose, used_at=None).update(
            {"used_at": now}
        )

    raw_otp = generate_otp_code(6)
    otp_digest = hmac_hash(raw_otp, purpose=f"otp:{purpose}:{contact}")
    challenge = OtpChallenge(
        user_id=user_id,
        channel=channel,
        contact=contact,
        purpose=purpose,
        otp_hash=otp_digest,
        attempts=0,
        max_attempts=max_attempts,
        expires_at=now + timedelta(minutes=expiry_min),
        resend_available_at=now + timedelta(seconds=cooldown_sec),
    )
    db.session.add(challenge)
    delivery = OtpDeliveryService.send_otp(channel=channel, contact=contact, otp=raw_otp, purpose=purpose)
    if not delivery.delivered:
        db.session.rollback()
        raise AuthServiceError(
            code="OTP_DELIVERY_UNAVAILABLE",
            message="Verification code could not be delivered right now. Please try again later.",
            status_code=503,
            details={"delivery_mode": delivery.mode},
        )
    return challenge, delivery


def _verify_otp_challenge(contact: str, otp: str, purpose: str) -> OtpChallenge:
    now = utcnow()
    challenge = (
        OtpChallenge.query.filter_by(contact=contact, purpose=purpose, used_at=None)
        .order_by(desc(OtpChallenge.created_at))
        .first()
    )
    if challenge is None:
        raise AuthServiceError(
            code="OTP_INVALID",
            message="Invalid or expired verification code.",
            status_code=400,
        )

    expires_at = ensure_utc(challenge.expires_at)
    if expires_at is None or now > expires_at:
        raise AuthServiceError(
            code="OTP_EXPIRED",
            message="Verification code has expired. Please request a new code.",
            status_code=400,
        )

    if challenge.attempts >= challenge.max_attempts:
        raise AuthServiceError(
            code="OTP_ATTEMPTS_EXCEEDED",
            message="Too many failed attempts. Please request a new verification code.",
            status_code=429,
        )

    if not verify_hmac_hash(
        challenge.otp_hash,
        otp,
        purpose=f"otp:{purpose}:{contact}",
    ):
        challenge.attempts += 1
        db.session.commit()
        remaining = max(0, challenge.max_attempts - challenge.attempts)
        raise AuthServiceError(
            code="OTP_INVALID",
            message="Invalid verification code.",
            status_code=400,
            details={"attempts_remaining": remaining},
        )

    challenge.used_at = now
    return challenge


def create_user_session(
    user: User,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> dict:
    """Create a persistent session and return JWT access + raw refresh tokens."""
    now = utcnow()
    raw_refresh = generate_random_token(48)
    refresh_digest = hmac_hash(raw_refresh, purpose="refresh_token")
    ttl_days = current_app.config["REFRESH_TOKEN_TTL_DAYS"]

    session = UserSession(
        user_id=user.id,
        refresh_token_hash=refresh_digest,
        user_agent=(user_agent or "")[:255] or None,
        ip_address=ip_address,
        expires_at=now + timedelta(days=ttl_days),
        last_used_at=now,
    )
    db.session.add(session)
    db.session.flush()

    access_token = issue_access_token(
        user_id=user.id,
        session_id=session.id,
        role=user.role,
    )
    return {
        "session": session,
        "access_token": access_token,
        "refresh_token": raw_refresh,
        "expires_in_seconds": current_app.config["ACCESS_TOKEN_TTL_MINUTES"] * 60,
    }


def register_account(
    name: str,
    channel: str,
    contact: str,
    password: str,
    ip_address: str | None = None,
) -> dict:
    """Register a user via email OR mobile and send a 5-minute verification OTP."""
    configured, _ = OtpDeliveryService.is_channel_configured(channel)
    if not configured:
        raise AuthServiceError(
            code="OTP_DELIVERY_UNAVAILABLE",
            message="Verification code delivery is currently unavailable for this channel.",
            status_code=503,
            details={"delivery_mode": "provider_unconfigured"},
        )

    existing = _find_user_by_contact(channel, contact)
    if existing is not None:
        if existing.is_verified:
            raise AuthServiceError(
                code="REGISTRATION_UNAVAILABLE",
                message="Unable to complete registration. If you already have an account, please log in or reset your password.",
                status_code=409,
            )
        # Unverified account may retry registration and receive a fresh OTP (respecting cooldown)
        existing.name = name
        existing.password_hash = hash_password(password)
        user = existing
    else:
        user = User(
            name=name,
            email=contact if channel == "email" else None,
            mobile=contact if channel == "mobile" else None,
            password_hash=hash_password(password),
            is_verified=False,
            is_active=True,
            role="user",
            subscription_tier="free",
            ai_credits_balance=25,
        )
        db.session.add(user)
        db.session.flush()
        db.session.add(UserProfile(user_id=user.id))

    challenge, delivery = _create_otp_challenge(
        user_id=user.id,
        channel=channel,
        contact=contact,
        purpose="register",
    )
    record_audit_event(
        event_type="auth_register_otp_sent",
        user_id=user.id,
        ip_address=ip_address,
        details={"channel": channel, "delivery_mode": delivery.mode},
    )
    db.session.commit()

    return {
        "channel": channel,
        "contact": contact,
        "otp_expires_in_seconds": current_app.config["OTP_EXPIRY_MINUTES"] * 60,
        "resend_cooldown_seconds": current_app.config["OTP_RESEND_COOLDOWN_SECONDS"],
        "delivery_mode": delivery.mode,
        "delivery_detail": delivery.detail,
        "challenge_id": challenge.id,
    }


def verify_registration_otp(
    raw_contact: str,
    otp: str,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> dict:
    """Verify registration OTP, activate account, and issue authenticated session."""
    channel, contact = detect_contact_channel(raw_contact)
    if not channel or not contact:
        raise AuthServiceError(
            code="INVALID_CONTACT",
            message="Please enter a valid email address or mobile number.",
            status_code=400,
        )

    challenge = _verify_otp_challenge(contact=contact, otp=otp, purpose="register")
    user = _find_user_by_contact(channel, contact)
    if user is None:
        raise AuthServiceError(
            code="OTP_INVALID",
            message="Invalid or expired verification code.",
            status_code=400,
        )

    user.is_verified = True
    user.last_login_at = utcnow()
    if user.profile is None:
        db.session.add(UserProfile(user_id=user.id))

    session_bundle = create_user_session(user, user_agent=user_agent, ip_address=ip_address)
    record_audit_event(
        event_type="auth_account_verified",
        user_id=user.id,
        ip_address=ip_address,
        details={"channel": channel, "challenge_id": challenge.id},
    )
    db.session.commit()
    return {
        "user": user.to_public_dict(),
        **session_bundle,
    }


def resend_otp_code(
    raw_contact: str,
    purpose: str,
    ip_address: str | None = None,
) -> dict:
    """Resend OTP after enforcing cooldown and rate limits."""
    channel, contact = detect_contact_channel(raw_contact)
    if not channel or not contact:
        raise AuthServiceError(
            code="INVALID_CONTACT",
            message="Please enter a valid email address or mobile number.",
            status_code=400,
        )

    configured, _ = OtpDeliveryService.is_channel_configured(channel)
    if not configured:
        raise AuthServiceError(
            code="OTP_DELIVERY_UNAVAILABLE",
            message="Verification code delivery is currently unavailable for this channel.",
            status_code=503,
            details={"delivery_mode": "provider_unconfigured"},
        )

    user = _find_user_by_contact(channel, contact)
    if user is None or (purpose == "register" and user.is_verified) or (purpose == "reset_password" and not user.is_verified):
        # Generic response to reduce enumeration
        return {
            "channel": channel,
            "contact": contact,
            "otp_expires_in_seconds": current_app.config["OTP_EXPIRY_MINUTES"] * 60,
            "resend_cooldown_seconds": current_app.config["OTP_RESEND_COOLDOWN_SECONDS"],
            "delivery_mode": current_app.config.get("OTP_DELIVERY_MODE", "dev_console"),
        }

    _, delivery = _create_otp_challenge(
        user_id=user.id,
        channel=channel,
        contact=contact,
        purpose=purpose,
    )
    record_audit_event(
        event_type="auth_otp_resent",
        user_id=user.id,
        ip_address=ip_address,
        details={"channel": channel, "purpose": purpose},
    )
    db.session.commit()

    return {
        "channel": channel,
        "contact": contact,
        "otp_expires_in_seconds": current_app.config["OTP_EXPIRY_MINUTES"] * 60,
        "resend_cooldown_seconds": current_app.config["OTP_RESEND_COOLDOWN_SECONDS"],
        "delivery_mode": delivery.mode,
    }


def login_with_password(
    raw_contact: str,
    password: str,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> dict:
    """Authenticate an active, verified account by email or mobile + password."""
    channel, contact = detect_contact_channel(raw_contact)
    if not channel or not contact:
        raise AuthServiceError(
            code="INVALID_CREDENTIALS",
            message="Invalid login credentials.",
            status_code=401,
        )

    user = _find_user_by_contact(channel, contact)
    if user is None or not verify_password(user.password_hash, password):
        record_audit_event(
            event_type="auth_login_failed",
            user_id=user.id if user else None,
            ip_address=ip_address,
            details={"channel": channel},
        )
        db.session.commit()
        raise AuthServiceError(
            code="INVALID_CREDENTIALS",
            message="Invalid login credentials.",
            status_code=401,
        )

    if not user.is_active:
        raise AuthServiceError(
            code="ACCOUNT_DISABLED",
            message="This account is currently disabled. Please contact support.",
            status_code=403,
        )

    if not user.is_verified:
        raise AuthServiceError(
            code="ACCOUNT_UNVERIFIED",
            message="Please verify your email or mobile number before logging in.",
            status_code=403,
            details={"requires_verification": True, "contact": contact, "channel": channel},
        )

    user.last_login_at = utcnow()
    session_bundle = create_user_session(user, user_agent=user_agent, ip_address=ip_address)
    record_audit_event(
        event_type="auth_login_success",
        user_id=user.id,
        ip_address=ip_address,
        details={"channel": channel, "session_id": session_bundle["session"].id},
    )
    db.session.commit()
    return {
        "user": user.to_public_dict(),
        **session_bundle,
    }


def request_password_reset(raw_contact: str, ip_address: str | None = None) -> dict:
    """Send password reset OTP if account exists, returning a generic response."""
    channel, contact = detect_contact_channel(raw_contact)
    if not channel or not contact:
        raise AuthServiceError(
            code="INVALID_CONTACT",
            message="Please enter a valid email address or mobile number.",
            status_code=400,
        )

    configured, _ = OtpDeliveryService.is_channel_configured(channel)
    if not configured:
        raise AuthServiceError(
            code="OTP_DELIVERY_UNAVAILABLE",
            message="Verification code delivery is currently unavailable for this channel.",
            status_code=503,
            details={"delivery_mode": "provider_unconfigured"},
        )

    user = _find_user_by_contact(channel, contact)
    delivery_mode = current_app.config.get("OTP_DELIVERY_MODE", "dev_console")

    if user is not None and user.is_verified and user.is_active:
        _, delivery = _create_otp_challenge(
            user_id=user.id,
            channel=channel,
            contact=contact,
            purpose="reset_password",
        )
        delivery_mode = delivery.mode
        record_audit_event(
            event_type="auth_password_reset_requested",
            user_id=user.id,
            ip_address=ip_address,
            details={"channel": channel},
        )
        db.session.commit()

    return {
        "contact": contact,
        "channel": channel,
        "delivery_mode": delivery_mode,
        "otp_expires_in_seconds": current_app.config["OTP_EXPIRY_MINUTES"] * 60,
    }


def complete_password_reset(
    raw_contact: str,
    otp: str,
    new_password: str,
    ip_address: str | None = None,
) -> None:
    """Verify reset OTP, update password hash, and revoke ALL existing sessions."""
    channel, contact = detect_contact_channel(raw_contact)
    if not channel or not contact:
        raise AuthServiceError(
            code="INVALID_CONTACT",
            message="Please enter a valid email address or mobile number.",
            status_code=400,
        )

    challenge = _verify_otp_challenge(contact=contact, otp=otp, purpose="reset_password")
    user = _find_user_by_contact(channel, contact)
    if user is None:
        raise AuthServiceError(
            code="OTP_INVALID",
            message="Invalid or expired verification code.",
            status_code=400,
        )

    now = utcnow()
    user.password_hash = hash_password(new_password)
    # Revoke every active session upon password reset
    UserSession.query.filter_by(user_id=user.id, revoked_at=None).update({"revoked_at": now})
    record_audit_event(
        event_type="auth_password_reset_completed",
        user_id=user.id,
        ip_address=ip_address,
        details={"challenge_id": challenge.id, "all_sessions_revoked": True},
    )
    db.session.commit()


def refresh_user_session(
    raw_refresh_token: str,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> dict:
    """Rotate refresh token and issue a fresh JWT access token."""
    now = utcnow()
    digest = hmac_hash(raw_refresh_token, purpose="refresh_token")
    session = UserSession.query.filter_by(refresh_token_hash=digest).first()
    if session is None or session.revoked_at is not None:
        raise AuthServiceError(
            code="INVALID_SESSION",
            message="Session is invalid or has been revoked.",
            status_code=401,
        )

    expires_at = ensure_utc(session.expires_at)
    if expires_at is None or now >= expires_at:
        session.revoked_at = now
        db.session.commit()
        raise AuthServiceError(
            code="SESSION_EXPIRED",
            message="Session has expired. Please log in again.",
            status_code=401,
        )

    user = db.session.get(User, session.user_id)
    if user is None or not user.is_active:
        raise AuthServiceError(
            code="ACCOUNT_DISABLED",
            message="Account unavailable.",
            status_code=403,
        )

    # Rotate refresh token
    new_raw_refresh = generate_random_token(48)
    session.refresh_token_hash = hmac_hash(new_raw_refresh, purpose="refresh_token")
    session.last_used_at = now
    session.expires_at = now + timedelta(days=current_app.config["REFRESH_TOKEN_TTL_DAYS"])
    if user_agent:
        session.user_agent = user_agent[:255]
    if ip_address:
        session.ip_address = ip_address

    access_token = issue_access_token(
        user_id=user.id,
        session_id=session.id,
        role=user.role,
    )
    db.session.commit()
    return {
        "user": user.to_public_dict(),
        "session": session,
        "access_token": access_token,
        "refresh_token": new_raw_refresh,
        "expires_in_seconds": current_app.config["ACCESS_TOKEN_TTL_MINUTES"] * 60,
    }


def revoke_session(session_id: str, user_id: str, ip_address: str | None = None) -> None:
    """Revoke a specific session belonging to the user."""
    session = UserSession.query.filter_by(id=session_id, user_id=user_id).first()
    if session and session.revoked_at is None:
        session.revoked_at = utcnow()
        record_audit_event(
            event_type="auth_logout",
            user_id=user_id,
            ip_address=ip_address,
            details={"session_id": session_id},
        )
        db.session.commit()
