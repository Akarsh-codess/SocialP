"""Analytics, public growth snapshots, API telemetry, and background job models."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, Index, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.extensions import db


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class PageViewEvent(db.Model):
    """Privacy-conscious page view & visitor deduplication event (no raw IP or PII)."""

    __tablename__ = "page_view_events"
    __table_args__ = (
        Index("ix_page_views_created_bot", "created_at", "is_bot"),
        Index("ix_page_views_path_created", "path", "created_at"),
        Index("ix_page_views_visitor_created", "visitor_hash", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    path: Mapped[str] = mapped_column(String(255), nullable=False)
    visitor_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    dedupe_key: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    is_bot: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)


class PublicStatsSnapshot(db.Model):
    """Cached periodic aggregate snapshot powering the public homepage & stats endpoint."""

    __tablename__ = "public_stats_snapshots"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default="global")
    total_registered_users: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_verified_users: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    monthly_active_users_30d: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_unique_visitors_30d: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_page_views_30d: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    registered_creators: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    registered_businesses: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed_marketplace_projects: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    reporting_period_label: Mapped[str] = mapped_column(
        String(64), default="Trailing 30 days (activity & traffic) / All-time (accounts)", nullable=False
    )
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)


class BackgroundJob(db.Model):
    """Persistent background job queue table separating expensive work from HTTP requests."""

    __tablename__ = "background_jobs"
    __table_args__ = (
        Index("ix_bg_jobs_status_scheduled", "status", "scheduled_for"),
        Index("ix_bg_jobs_type_created", "job_type", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    job_type: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="queued", nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    scheduled_for: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "job_type": self.job_type,
            "status": self.status,
            "attempts": self.attempts,
            "max_attempts": self.max_attempts,
            "last_error": self.last_error,
            "scheduled_for": self.scheduled_for.isoformat() if self.scheduled_for else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
        }


class ApiRequestMetric(db.Model):
    """Lightweight API latency and HTTP status telemetry (no PII stored)."""

    __tablename__ = "api_request_metrics"
    __table_args__ = (
        Index("ix_api_metrics_created_status", "created_at", "status_code"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    endpoint: Mapped[str] = mapped_column(String(120), nullable=False)
    method: Mapped[str] = mapped_column(String(10), nullable=False)
    status_code: Mapped[int] = mapped_column(Integer, nullable=False)
    latency_ms: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "endpoint": self.endpoint,
            "method": self.method,
            "status_code": self.status_code,
            "latency_ms": round(self.latency_ms, 2),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
