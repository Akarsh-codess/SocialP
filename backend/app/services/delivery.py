"""Email and SMS OTP delivery abstraction with fail-closed provider handling."""

from __future__ import annotations

import base64
import json
import logging
import os
import smtplib
import ssl
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from email.message import EmailMessage

from flask import current_app

logger = logging.getLogger("socialp.delivery")

# In-memory outbox used ONLY during automated pytest runs (TESTING=True)
_test_otp_outbox: list[dict[str, str]] = []


def get_test_otp_outbox() -> list[dict[str, str]]:
    """Return test OTP outbox entries (active only when TESTING=True)."""
    return _test_otp_outbox


def clear_test_otp_outbox() -> None:
    """Clear test OTP outbox between tests."""
    _test_otp_outbox.clear()


@dataclass
class DeliveryResult:
    delivered: bool
    mode: str
    detail: str


class OtpDeliveryService:
    """Dispatches verification OTPs via configured provider or dev-only fallback."""

    @staticmethod
    def _parse_smtp_port() -> int | None:
        raw_port = os.getenv("SMTP_PORT", "587").strip() or "587"
        try:
            port = int(raw_port)
        except ValueError:
            return None
        return port if 1 <= port <= 65535 else None

    @staticmethod
    def _validate_smtp_config() -> tuple[bool, str]:
        host = os.getenv("SMTP_HOST", "").strip()
        sender = os.getenv("EMAIL_FROM", "").strip()
        if not host or not sender:
            return False, "SMTP_HOST and EMAIL_FROM are required for SMTP OTP delivery."

        if OtpDeliveryService._parse_smtp_port() is None:
            return False, "SMTP_PORT must be a valid port between 1 and 65535."

        username = os.getenv("SMTP_USERNAME", "").strip()
        password = os.getenv("SMTP_PASSWORD", "").strip()
        if bool(username) != bool(password):
            return False, "Both SMTP_USERNAME and SMTP_PASSWORD must be provided together."

        require_auth_env = os.getenv("SMTP_REQUIRE_AUTH", "").strip().lower()
        allow_unauth = os.getenv("SMTP_ALLOW_UNAUTHENTICATED", "false").strip().lower() == "true"
        auth_expected = (require_auth_env == "true") or (
            current_app.config.get("APP_ENV") == "production"
            and not allow_unauth
            and require_auth_env != "false"
        )
        if auth_expected and (not username or not password):
            return False, "SMTP_USERNAME and SMTP_PASSWORD are required when SMTP authentication is expected."

        return True, "smtp"

    @staticmethod
    def is_channel_configured(channel: str) -> tuple[bool, str]:
        """Validate whether OTP delivery for the given channel is configured and ready."""
        mode = current_app.config.get("OTP_DELIVERY_MODE", "dev_console")

        if current_app.config.get("TESTING") and mode == "test_memory":
            return True, "test_memory"

        if mode == "dev_console":
            if current_app.config.get("APP_ENV") == "production":
                return False, "dev_console OTP delivery is forbidden in production."
            return True, "dev_console"

        if channel == "email":
            provider = (current_app.config.get("EMAIL_PROVIDER") or os.getenv("EMAIL_PROVIDER", "none")).lower()
            if provider == "smtp":
                return OtpDeliveryService._validate_smtp_config()
            if provider == "resend":
                api_key = os.getenv("RESEND_API_KEY", "").strip()
                sender = os.getenv("EMAIL_FROM", "").strip()
                if api_key and sender:
                    return True, "resend"
                return False, "RESEND_API_KEY and EMAIL_FROM are required for Resend OTP delivery."
            return False, "Email delivery provider credentials are not configured."

        if channel == "mobile":
            provider = (current_app.config.get("SMS_PROVIDER") or os.getenv("SMS_PROVIDER", "none")).lower()
            if provider == "twilio":
                sid = os.getenv("TWILIO_ACCOUNT_SID", "").strip()
                token = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
                sender = os.getenv("TWILIO_FROM_NUMBER", "").strip()
                if sid and token and sender:
                    return True, "twilio"
                return False, "TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, and TWILIO_FROM_NUMBER are required."
            return False, "SMS delivery provider credentials are not configured."

        return False, "Unsupported OTP delivery channel."

    @staticmethod
    def _send_smtp_email(contact: str, otp: str, purpose: str) -> DeliveryResult:
        host = os.getenv("SMTP_HOST", "").strip()
        port = OtpDeliveryService._parse_smtp_port()
        username = os.getenv("SMTP_USERNAME", "").strip()
        password = os.getenv("SMTP_PASSWORD", "").strip()
        sender = os.getenv("EMAIL_FROM", "").strip()

        if port is None:
            return DeliveryResult(
                delivered=False,
                mode="smtp_error",
                detail="Invalid SMTP_PORT configuration.",
            )

        msg = EmailMessage()
        msg["Subject"] = "Your SocialP verification code"
        msg["From"] = sender
        msg["To"] = contact
        purpose_text = "account verification" if purpose == "register" else "password recovery"
        msg.set_content(
            f"Your SocialP {purpose_text} code is: {otp}\n\n"
            "This code expires in 5 minutes and can only be used once."
        )

        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = True
        ssl_context.verify_mode = ssl.CERT_REQUIRED

        try:
            if port == 465:
                with smtplib.SMTP_SSL(host, port, timeout=10, context=ssl_context) as client:
                    client.ehlo()
                    if username and password:
                        client.login(username, password)
                    client.send_message(msg)
            else:
                with smtplib.SMTP(host, port, timeout=10) as client:
                    client.ehlo()
                    client.starttls(context=ssl_context)
                    client.ehlo()
                    if username and password:
                        client.login(username, password)
                    client.send_message(msg)
            return DeliveryResult(delivered=True, mode="smtp", detail="Verification email dispatched.")
        except (TimeoutError, smtplib.SMTPException, ssl.SSLError, OSError) as exc:
            logger.error("SMTP OTP delivery failed: %s", type(exc).__name__)
            return DeliveryResult(
                delivered=False,
                mode="smtp_error",
                detail="Email delivery provider failed or timed out.",
            )

    @staticmethod
    def _send_resend_email(contact: str, otp: str, purpose: str) -> DeliveryResult:
        api_key = os.getenv("RESEND_API_KEY", "").strip()
        sender = os.getenv("EMAIL_FROM", "").strip()
        purpose_text = "account verification" if purpose == "register" else "password recovery"
        payload = json.dumps(
            {
                "from": sender,
                "to": [contact],
                "subject": "Your SocialP verification code",
                "text": (
                    f"Your SocialP {purpose_text} code is: {otp}\n\n"
                    "This code expires in 5 minutes and can only be used once."
                ),
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            "https://api.resend.com/emails",
            data=payload,
            method="POST",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                if 200 <= resp.status < 300:
                    return DeliveryResult(delivered=True, mode="resend", detail="Verification email dispatched.")
            return DeliveryResult(delivered=False, mode="resend_error", detail="Email provider rejected request.")
        except (TimeoutError, urllib.error.HTTPError, urllib.error.URLError, OSError) as exc:
            logger.error("Resend OTP delivery failed: %s", type(exc).__name__)
            return DeliveryResult(
                delivered=False,
                mode="resend_error",
                detail="Email delivery provider failed or timed out.",
            )

    @staticmethod
    def _send_twilio_sms(contact: str, otp: str, purpose: str) -> DeliveryResult:
        sid = os.getenv("TWILIO_ACCOUNT_SID", "").strip()
        token = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
        sender = os.getenv("TWILIO_FROM_NUMBER", "").strip()
        purpose_text = "verification" if purpose == "register" else "password reset"
        form_data = urllib.parse.urlencode(
            {
                "From": sender,
                "To": contact,
                "Body": f"Your SocialP {purpose_text} code is {otp}. Expires in 5 minutes.",
            }
        ).encode("utf-8")
        creds = base64.b64encode(f"{sid}:{token}".encode("utf-8")).decode("ascii")
        req = urllib.request.Request(
            f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
            data=form_data,
            method="POST",
            headers={
                "Authorization": f"Basic {creds}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                if 200 <= resp.status < 300:
                    return DeliveryResult(delivered=True, mode="twilio", detail="Verification SMS dispatched.")
            return DeliveryResult(delivered=False, mode="twilio_error", detail="SMS provider rejected request.")
        except (TimeoutError, urllib.error.HTTPError, urllib.error.URLError, OSError) as exc:
            logger.error("Twilio SMS OTP delivery failed: %s", type(exc).__name__)
            return DeliveryResult(
                delivered=False,
                mode="twilio_error",
                detail="SMS delivery provider failed or timed out.",
            )

    @staticmethod
    def send_otp(channel: str, contact: str, otp: str, purpose: str) -> DeliveryResult:
        mode = current_app.config.get("OTP_DELIVERY_MODE", "dev_console")

        if current_app.config.get("TESTING") and mode == "test_memory":
            _test_otp_outbox.append(
                {
                    "channel": channel,
                    "contact": contact,
                    "otp": otp,
                    "purpose": purpose,
                }
            )
            return DeliveryResult(
                delivered=True,
                mode="test_memory",
                detail="Stored in isolated test outbox.",
            )

        if mode == "dev_console":
            if current_app.config.get("APP_ENV") == "production":
                raise RuntimeError("dev_console OTP delivery is forbidden in production.")
            # Development-only terminal output; never returned in API responses.
            print(
                f"[DEV-ONLY OTP] channel={channel} contact={contact} purpose={purpose} code={otp}",
                flush=True,
            )
            return DeliveryResult(
                delivered=True,
                mode="dev_console",
                detail="Development-only OTP written to backend console.",
            )

        configured, provider_or_reason = OtpDeliveryService.is_channel_configured(channel)
        if not configured:
            logger.error("OTP delivery blocked (unconfigured channel=%s): %s", channel, provider_or_reason)
            return DeliveryResult(
                delivered=False,
                mode="provider_unconfigured",
                detail=provider_or_reason,
            )

        if channel == "email":
            if provider_or_reason == "smtp":
                return OtpDeliveryService._send_smtp_email(contact, otp, purpose)
            if provider_or_reason == "resend":
                return OtpDeliveryService._send_resend_email(contact, otp, purpose)

        if channel == "mobile" and provider_or_reason == "twilio":
            return OtpDeliveryService._send_twilio_sms(contact, otp, purpose)

        return DeliveryResult(
            delivered=False,
            mode="provider_unconfigured",
            detail="OTP delivery provider is not configured.",
        )
