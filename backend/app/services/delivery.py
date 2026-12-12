"""Email and SMS OTP delivery abstraction with safe dev-only fallback."""

from __future__ import annotations

import logging
from dataclasses import dataclass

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

        # Provider mode (SMTP / SMS gateway) — requires real credentials
        if channel == "email":
            provider = current_app.config.get("EMAIL_PROVIDER", "none")
            if provider == "none":
                logger.error("EMAIL_PROVIDER is not configured for production OTP delivery.")
                return DeliveryResult(
                    delivered=False,
                    mode="provider_unconfigured",
                    detail="Email delivery provider credentials are not configured.",
                )
            # Hook for SMTP / Resend / SendGrid integration
            return DeliveryResult(
                delivered=False,
                mode="provider_unconfigured",
                detail="Email provider integration requires live credentials.",
            )

        provider = current_app.config.get("SMS_PROVIDER", "none")
        if provider == "none":
            logger.error("SMS_PROVIDER is not configured for production OTP delivery.")
            return DeliveryResult(
                delivered=False,
                mode="provider_unconfigured",
                detail="SMS delivery provider credentials are not configured.",
            )
        return DeliveryResult(
            delivered=False,
            mode="provider_unconfigured",
            detail="SMS provider integration requires live credentials.",
        )
