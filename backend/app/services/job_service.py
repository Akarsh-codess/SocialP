"""Background job queue service separating expensive work from web HTTP handlers."""

from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import func

from app.extensions import db
from app.models.analytics import BackgroundJob
from app.utils.security import utcnow


class JobQueueService:
    """Enqueue, claim, retry, and summarize asynchronous background jobs."""

    @staticmethod
    def enqueue(
        job_type: str,
        payload: dict | None = None,
        scheduled_for: datetime | None = None,
        max_attempts: int = 3,
    ) -> BackgroundJob:
        job = BackgroundJob(
            job_type=job_type,
            status="queued",
            payload=payload or {},
            max_attempts=max_attempts,
            scheduled_for=scheduled_for or utcnow(),
        )
        db.session.add(job)
        db.session.commit()
        return job

    @staticmethod
    def claim_next_job(job_type: str | None = None) -> BackgroundJob | None:
        now = utcnow()
        query = BackgroundJob.query.filter(
            BackgroundJob.status == "queued",
            BackgroundJob.scheduled_for <= now,
        )
        if job_type:
            query = query.filter(BackgroundJob.job_type == job_type)
        job = query.order_by(BackgroundJob.scheduled_for.asc()).first()
        if job is None:
            return None
        job.status = "running"
        job.attempts += 1
        job.started_at = now
        db.session.commit()
        return job

    @staticmethod
    def mark_succeeded(job: BackgroundJob) -> None:
        job.status = "succeeded"
        job.finished_at = utcnow()
        db.session.commit()

    @staticmethod
    def mark_failed(job: BackgroundJob, error_message: str, backoff_seconds: int = 60) -> None:
        now = utcnow()
        job.last_error = error_message[:1000]
        if job.attempts >= job.max_attempts:
            job.status = "dead_letter"
            job.finished_at = now
        else:
            job.status = "queued"
            job.scheduled_for = now + timedelta(seconds=backoff_seconds * job.attempts)
        db.session.commit()

    @staticmethod
    def queue_summary() -> dict[str, int]:
        rows = (
            db.session.query(BackgroundJob.status, func.count(BackgroundJob.id))
            .group_by(BackgroundJob.status)
            .all()
        )
        counts = {"queued": 0, "running": 0, "succeeded": 0, "failed": 0, "dead_letter": 0}
        for status, count in rows:
            counts[str(status)] = int(count)
        return counts
