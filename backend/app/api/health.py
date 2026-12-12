"""Health liveness and readiness check blueprint."""

from __future__ import annotations

from flask import Blueprint, current_app
from sqlalchemy import inspect, text

from app.extensions import db
from app.services.cache_service import CacheService
from app.services.storage_service import StorageService
from app.utils.responses import api_error, api_success

health_bp = Blueprint("health", __name__, url_prefix="/api/v1")


@health_bp.get("/health")
def health_check():
    """Liveness check verifying API process and basic DB connectivity."""
    try:
        db.session.execute(text("SELECT 1"))
        db_status = "ok"
    except Exception:
        return api_error("DB_UNAVAILABLE", "Database connection failed.", 503)

    return api_success(
        data={
            "service": "socialp-api",
            "status": "healthy",
            "database": db_status,
            "environment": current_app.config.get("APP_ENV", "development"),
        },
        message="SocialP API is healthy.",
    )


@health_bp.get("/ready")
def readiness_check():
    """Readiness probe verifying database schema, cache/Redis, and storage backend."""
    try:
        db.session.execute(text("SELECT 1"))
        tables = set(inspect(db.engine).get_table_names())
        required_tables = {"users", "user_profiles", "public_stats_snapshots", "background_jobs"}
        missing_tables = sorted(required_tables - tables)
        if missing_tables:
            return api_error(
                "SCHEMA_NOT_READY",
                "Database migrations have not been applied.",
                503,
                {"missing_tables": missing_tables},
            )
    except Exception:
        return api_error("DB_UNAVAILABLE", "Database connection failed.", 503)

    cache_health = CacheService.check_health()
    if cache_health["status"] == "error":
        return api_error(
            "CACHE_UNAVAILABLE",
            "Configured Redis backend is unreachable.",
            503,
            {"cache": cache_health},
        )

    return api_success(
        data={
            "service": "socialp-api",
            "status": "ready",
            "database": "ok",
            "cache": cache_health,
            "storage": StorageService.describe_backend(),
            "environment": current_app.config.get("APP_ENV", "development"),
        },
        message="SocialP API is ready for traffic.",
    )
