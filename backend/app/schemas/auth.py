"""Pydantic request schemas for authentication and OTP flows."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.utils.security import EMAIL_REGEX, MOBILE_REGEX, normalize_email, normalize_mobile


def _validate_password_strength(password: str) -> str:
    if len(password) < 8 or len(password) > 128:
        raise ValueError("Password must be between 8 and 128 characters.")
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        raise ValueError("Password must include at least one letter and one number.")
    return password


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    channel: Literal["email", "mobile"]
    contact: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Name must be at least 2 characters.")
        return cleaned

    @field_validator("password")
    @classmethod
    def check_password(cls, v: str) -> str:
        return _validate_password_strength(v)

    @model_validator(mode="after")
    def validate_contact_for_channel(self) -> RegisterRequest:
        if self.channel == "email":
            norm = normalize_email(self.contact)
            if not EMAIL_REGEX.match(norm):
                raise ValueError("Please enter a valid email address.")
            self.contact = norm
        else:
            norm = normalize_mobile(self.contact)
            if not MOBILE_REGEX.match(norm):
                raise ValueError(
                    "Please enter a valid mobile number (e.g. +919876543210)."
                )
            self.contact = norm
        return self


class VerifyOtpRequest(BaseModel):
    contact: str = Field(..., min_length=3, max_length=255)
    otp: str = Field(..., pattern=r"^\d{6}$")
    purpose: Literal["register", "reset_password"] = "register"


class ResendOtpRequest(BaseModel):
    contact: str = Field(..., min_length=3, max_length=255)
    purpose: Literal["register", "reset_password"] = "register"


class LoginRequest(BaseModel):
    contact: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class ForgotPasswordRequest(BaseModel):
    contact: str = Field(..., min_length=3, max_length=255)


class ResetPasswordRequest(BaseModel):
    contact: str = Field(..., min_length=3, max_length=255)
    otp: str = Field(..., pattern=r"^\d{6}$")
    new_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def check_new_password(cls, v: str) -> str:
        return _validate_password_strength(v)


class RefreshTokenRequest(BaseModel):
    refresh_token: str | None = None
