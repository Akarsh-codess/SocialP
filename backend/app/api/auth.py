"""Authentication and OTP REST API endpoints."""

from __future__ import annotations

from urllib.parse import urlsplit

from flask import Blueprint, current_app, g, make_response, request
from pydantic import ValidationError

from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
    ResendOtpRequest,
    ResetPasswordRequest,
    VerifyOtpRequest,
)
from app.services.auth_service import (
    AuthServiceError,
    complete_password_reset,
    login_with_password,
    refresh_user_session,
    register_account,
    request_password_reset,
    resend_otp_code,
    revoke_session,
    verify_registration_otp,
)
from app.utils.auth_middleware import (
    ACCESS_COOKIE_NAME,
    CSRF_COOKIE_NAME,
    REFRESH_COOKIE_NAME,
    require_auth,
)
from app.utils.rate_limit import check_rate_limit, get_client_ip
from app.utils.responses import api_error, api_success
from app.utils.security import generate_random_token

auth_bp = Blueprint("auth", __name__, url_prefix="/api/v1/auth")


def _normalize_origin(raw_value: str | None, *, allow_trailing_slash: bool = False) -> str | None:
    """Strictly parse an HTTP(S) origin (scheme://host[:port]) without path, query, or userinfo."""
    if not raw_value or not isinstance(raw_value, str):
        return None
    candidate = raw_value.strip() if allow_trailing_slash else raw_value
    if not candidate or any(ch.isspace() for ch in candidate):
        return None
    try:
        parsed = urlsplit(candidate)
    except ValueError:
        return None
    scheme = parsed.scheme.lower()
    if scheme not in ("http", "https"):
        return None
    if not parsed.netloc or not parsed.hostname or parsed.username is not None or parsed.password is not None:
        return None
    if parsed.query or parsed.fragment:
        return None
    if allow_trailing_slash:
        if parsed.path not in ("", "/"):
            return None
    elif parsed.path != "":
        return None
    return f"{scheme}://{parsed.netloc.lower()}"


def _parse_json(schema_cls):
    raw = request.get_json(silent=True)
    if raw is None or not isinstance(raw, dict):
        raise ValueError("Invalid JSON request body.")
    return schema_cls.model_validate(raw)


def _attach_auth_cookies(
    response,
    access_token: str,
    refresh_token: str,
    csrf_token: str | None = None,
):
    secure = current_app.config.get("SESSION_COOKIE_SECURE", False)
    samesite = current_app.config.get("SESSION_COOKIE_SAMESITE", "Lax")
    domain = current_app.config.get("SESSION_COOKIE_DOMAIN")
    access_ttl = current_app.config["ACCESS_TOKEN_TTL_MINUTES"] * 60
    refresh_ttl = current_app.config["REFRESH_TOKEN_TTL_DAYS"] * 86400
    token_value = csrf_token or generate_random_token(24)

    response.set_cookie(
        ACCESS_COOKIE_NAME,
        access_token,
        max_age=access_ttl,
        httponly=True,
        secure=secure,
        samesite=samesite,
        domain=domain,
        path="/",
    )
    response.set_cookie(
        REFRESH_COOKIE_NAME,
        refresh_token,
        max_age=refresh_ttl,
        httponly=True,
        secure=secure,
        samesite=samesite,
        domain=domain,
        path="/api/v1/auth",
    )
    response.set_cookie(
        CSRF_COOKIE_NAME,
        token_value,
        max_age=refresh_ttl,
        httponly=False,
        secure=secure,
        samesite=samesite,
        domain=domain,
        path="/",
    )
    return token_value


def _clear_auth_cookies(response):
    domain = current_app.config.get("SESSION_COOKIE_DOMAIN")
    response.delete_cookie(ACCESS_COOKIE_NAME, domain=domain, path="/")
    response.delete_cookie(REFRESH_COOKIE_NAME, domain=domain, path="/api/v1/auth")
    response.delete_cookie(CSRF_COOKIE_NAME, domain=domain, path="/")


@auth_bp.post("/register")
def register():
    ip = get_client_ip()
    allowed, retry_after = check_rate_limit("auth_register", ip, limit=15, window_seconds=300)
    if not allowed:
        return api_error(
            "RATE_LIMITED",
            "Too many registration attempts. Please try again later.",
            429,
            {"retry_after_seconds": retry_after},
        )

    try:
        payload = _parse_json(RegisterRequest)
        result = register_account(
            name=payload.name,
            channel=payload.channel,
            contact=payload.contact,
            password=payload.password,
            ip_address=ip,
        )
        return api_success(
            data=result,
            message="Verification OTP sent to your selected channel.",
            status_code=201,
        )
    except ValidationError as exc:
        return api_error("VALIDATION_ERROR", exc.errors()[0]["msg"], 422, {"errors": exc.errors()})
    except ValueError as exc:
        return api_error("VALIDATION_ERROR", str(exc), 400)
    except AuthServiceError as exc:
        return api_error(exc.code, exc.message, exc.status_code, exc.details)


@auth_bp.post("/verify-otp")
def verify_otp():
    ip = get_client_ip()
    allowed, retry_after = check_rate_limit("auth_verify_otp", ip, limit=20, window_seconds=300)
    if not allowed:
        return api_error(
            "RATE_LIMITED",
            "Too many verification attempts. Please try again later.",
            429,
            {"retry_after_seconds": retry_after},
        )

    try:
        payload = _parse_json(VerifyOtpRequest)
        if payload.purpose != "register":
            return api_error("VALIDATION_ERROR", "Use /reset-password to complete password recovery.", 400)
        result = verify_registration_otp(
            raw_contact=payload.contact,
            otp=payload.otp,
            user_agent=request.headers.get("User-Agent"),
            ip_address=ip,
        )
        csrf_token = generate_random_token(24)
        body, status = api_success(
            data={
                "user": result["user"],
                "access_token": result["access_token"],
                "refresh_token": result["refresh_token"],
                "expires_in_seconds": result["expires_in_seconds"],
                "csrf_token": csrf_token,
            },
            message="Account verified and authenticated.",
            status_code=200,
        )
        resp = make_response(body, status)
        _attach_auth_cookies(
            resp,
            result["access_token"],
            result["refresh_token"],
            csrf_token=csrf_token,
        )
        return resp
    except ValidationError as exc:
        return api_error("VALIDATION_ERROR", exc.errors()[0]["msg"], 422, {"errors": exc.errors()})
    except ValueError as exc:
        return api_error("VALIDATION_ERROR", str(exc), 400)
    except AuthServiceError as exc:
        return api_error(exc.code, exc.message, exc.status_code, exc.details)


@auth_bp.post("/resend-otp")
def resend_otp():
    ip = get_client_ip()
    allowed, retry_after = check_rate_limit("auth_resend_otp", ip, limit=10, window_seconds=300)
    if not allowed:
        return api_error(
            "RATE_LIMITED",
            "Too many OTP resend requests. Please wait before trying again.",
            429,
            {"retry_after_seconds": retry_after},
        )

    try:
        payload = _parse_json(ResendOtpRequest)
        result = resend_otp_code(
            raw_contact=payload.contact,
            purpose=payload.purpose,
            ip_address=ip,
        )
        return api_success(data=result, message="Verification code sent if eligible.")
    except ValidationError as exc:
        return api_error("VALIDATION_ERROR", exc.errors()[0]["msg"], 422, {"errors": exc.errors()})
    except ValueError as exc:
        return api_error("VALIDATION_ERROR", str(exc), 400)
    except AuthServiceError as exc:
        return api_error(exc.code, exc.message, exc.status_code, exc.details)


@auth_bp.post("/login")
def login():
    ip = get_client_ip()
    allowed, retry_after = check_rate_limit("auth_login", ip, limit=20, window_seconds=300)
    if not allowed:
        return api_error(
            "RATE_LIMITED",
            "Too many login attempts. Please wait and try again.",
            429,
            {"retry_after_seconds": retry_after},
        )

    try:
        payload = _parse_json(LoginRequest)
        result = login_with_password(
            raw_contact=payload.contact,
            password=payload.password,
            user_agent=request.headers.get("User-Agent"),
            ip_address=ip,
        )
        csrf_token = generate_random_token(24)
        body, status = api_success(
            data={
                "user": result["user"],
                "access_token": result["access_token"],
                "refresh_token": result["refresh_token"],
                "expires_in_seconds": result["expires_in_seconds"],
                "csrf_token": csrf_token,
            },
            message="Logged in successfully.",
        )
        resp = make_response(body, status)
        _attach_auth_cookies(
            resp,
            result["access_token"],
            result["refresh_token"],
            csrf_token=csrf_token,
        )
        return resp
    except ValidationError as exc:
        return api_error("VALIDATION_ERROR", exc.errors()[0]["msg"], 422, {"errors": exc.errors()})
    except ValueError as exc:
        return api_error("VALIDATION_ERROR", str(exc), 400)
    except AuthServiceError as exc:
        return api_error(exc.code, exc.message, exc.status_code, exc.details)


@auth_bp.post("/forgot-password")
def forgot_password():
    ip = get_client_ip()
    allowed, retry_after = check_rate_limit("auth_forgot_pw", ip, limit=10, window_seconds=300)
    if not allowed:
        return api_error(
            "RATE_LIMITED",
            "Too many password recovery requests. Please wait.",
            429,
            {"retry_after_seconds": retry_after},
        )

    try:
        payload = _parse_json(ForgotPasswordRequest)
        result = request_password_reset(raw_contact=payload.contact, ip_address=ip)
        return api_success(
            data=result,
            message="If an account matches that contact, a verification code has been sent.",
        )
    except ValidationError as exc:
        return api_error("VALIDATION_ERROR", exc.errors()[0]["msg"], 422, {"errors": exc.errors()})
    except ValueError as exc:
        return api_error("VALIDATION_ERROR", str(exc), 400)
    except AuthServiceError as exc:
        return api_error(exc.code, exc.message, exc.status_code, exc.details)


@auth_bp.post("/reset-password")
def reset_password():
    ip = get_client_ip()
    allowed, retry_after = check_rate_limit("auth_reset_pw", ip, limit=10, window_seconds=300)
    if not allowed:
        return api_error(
            "RATE_LIMITED",
            "Too many password reset attempts. Please wait.",
            429,
            {"retry_after_seconds": retry_after},
        )

    try:
        payload = _parse_json(ResetPasswordRequest)
        complete_password_reset(
            raw_contact=payload.contact,
            otp=payload.otp,
            new_password=payload.new_password,
            ip_address=ip,
        )
        body, status = api_success(
            data={"sessions_revoked": True},
            message="Password updated successfully. Please log in with your new password.",
        )
        resp = make_response(body, status)
        _clear_auth_cookies(resp)
        return resp
    except ValidationError as exc:
        return api_error("VALIDATION_ERROR", exc.errors()[0]["msg"], 422, {"errors": exc.errors()})
    except ValueError as exc:
        return api_error("VALIDATION_ERROR", str(exc), 400)
    except AuthServiceError as exc:
        return api_error(exc.code, exc.message, exc.status_code, exc.details)


@auth_bp.post("/refresh")
def refresh():
    raw_refresh = None
    via_cookie = False
    body_json = request.get_json(silent=True) or {}
    if isinstance(body_json, dict) and body_json.get("refresh_token"):
        parsed = RefreshTokenRequest.model_validate(body_json)
        raw_refresh = parsed.refresh_token
    else:
        raw_refresh = request.cookies.get(REFRESH_COOKIE_NAME)
        via_cookie = bool(raw_refresh)

    if not raw_refresh:
        return api_error("INVALID_SESSION", "Refresh token is required.", 401)

    if via_cookie:
        origin = _normalize_origin(request.headers.get("Origin"), allow_trailing_slash=False)
        if not origin:
            return api_error("FORBIDDEN_ORIGIN", "Valid Origin header is required.", 403)

        allowed_origins: set[str] = set()
        for configured in current_app.config.get("CORS_ORIGINS", []):
            normalized = _normalize_origin(configured, allow_trailing_slash=True)
            if normalized:
                allowed_origins.add(normalized)

        frontend_origin = _normalize_origin(
            current_app.config.get("FRONTEND_URL"), allow_trailing_slash=True
        )
        if frontend_origin:
            allowed_origins.add(frontend_origin)

        # Permit same-origin host_url only when host is trusted (or non-production dev/test).
        if current_app.config.get("TRUSTED_HOSTS") or current_app.config.get("APP_ENV") != "production":
            host_origin = _normalize_origin(request.host_url, allow_trailing_slash=True)
            if host_origin:
                allowed_origins.add(host_origin)

        if origin not in allowed_origins:
            return api_error("FORBIDDEN_ORIGIN", "Cross-origin refresh rejected.", 403)

    try:
        result = refresh_user_session(
            raw_refresh_token=raw_refresh,
            user_agent=request.headers.get("User-Agent"),
            ip_address=get_client_ip(),
        )
        csrf_token = generate_random_token(24)
        body, status = api_success(
            data={
                "user": result["user"],
                "access_token": result["access_token"],
                "refresh_token": result["refresh_token"],
                "expires_in_seconds": result["expires_in_seconds"],
                "csrf_token": csrf_token,
            },
            message="Session refreshed.",
        )
        resp = make_response(body, status)
        _attach_auth_cookies(
            resp,
            result["access_token"],
            result["refresh_token"],
            csrf_token=csrf_token,
        )
        return resp
    except AuthServiceError as exc:
        return api_error(exc.code, exc.message, exc.status_code, exc.details)


@auth_bp.post("/logout")
@require_auth
def logout():
    revoke_session(
        session_id=g.current_session.id,
        user_id=g.current_user.id,
        ip_address=get_client_ip(),
    )
    body, status = api_success(data={}, message="Logged out successfully.")
    resp = make_response(body, status)
    _clear_auth_cookies(resp)
    return resp


@auth_bp.get("/me")
@require_auth
def me():
    return api_success(
        data={
            "user": g.current_user.to_public_dict(),
            "session_id": g.current_session.id,
        },
        message="Authenticated session active.",
    )
