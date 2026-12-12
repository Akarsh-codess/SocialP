"""Pydantic request schemas for onboarding and user profile management."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.utils.security import RESERVED_USERNAMES, USERNAME_REGEX

AccountType = Literal["creator", "freelancer", "business", "agency", "general"]


def _clean_tag_list(values: list[str], max_items: int = 20) -> list[str]:
    cleaned: list[str] = []
    seen: set[str] = set()
    for item in values[:max_items]:
        text = item.strip()
        if text and text.lower() not in seen:
            seen.add(text.lower())
            cleaned.append(text[:60])
    return cleaned


def _validate_username_value(v: str | None) -> str | None:
    if v is None:
        return None
    cleaned = v.strip().lower()
    if not cleaned:
        return None
    if not USERNAME_REGEX.match(cleaned):
        raise ValueError(
            "Username must be 3-30 characters using lowercase letters, numbers, or underscores."
        )
    if cleaned in RESERVED_USERNAMES:
        raise ValueError("This username is reserved and cannot be used.")
    return cleaned


class OnboardingRequest(BaseModel):
    account_type: AccountType
    username: str | None = Field(default=None, max_length=40)
    bio: str | None = Field(default=None, max_length=500)
    country: str | None = Field(default=None, max_length=80)
    language: str = Field(default="en", max_length=40)
    niche: str | None = Field(default=None, max_length=100)
    business_category: str | None = Field(default=None, max_length=100)
    skills: list[str] = Field(default_factory=list)
    social_platforms: list[str] = Field(default_factory=list)
    interests: list[str] = Field(default_factory=list)
    goals: list[str] = Field(default_factory=list)

    @field_validator("username")
    @classmethod
    def check_username(cls, v: str | None) -> str | None:
        return _validate_username_value(v)

    @field_validator("skills", "social_platforms", "interests", "goals")
    @classmethod
    def clean_lists(cls, v: list[str]) -> list[str]:
        return _clean_tag_list(v)


class ProfileUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    account_type: AccountType | None = None
    username: str | None = Field(default=None, max_length=40)
    bio: str | None = Field(default=None, max_length=500)
    country: str | None = Field(default=None, max_length=80)
    language: str | None = Field(default=None, max_length=40)
    niche: str | None = Field(default=None, max_length=100)
    business_category: str | None = Field(default=None, max_length=100)
    skills: list[str] | None = None
    social_platforms: list[str] | None = None
    interests: list[str] | None = None
    goals: list[str] | None = None
    is_public: bool | None = None

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Name must be at least 2 characters.")
        return cleaned

    @field_validator("username")
    @classmethod
    def check_username(cls, v: str | None) -> str | None:
        return _validate_username_value(v)

    @field_validator("skills", "social_platforms", "interests", "goals")
    @classmethod
    def clean_lists(cls, v: list[str] | None) -> list[str] | None:
        if v is None:
            return None
        return _clean_tag_list(v)
