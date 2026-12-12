"""Public growth statistics and Super Admin analytics REST endpoints."""

from __future__ import annotations

from flask import Blueprint, request
from pydantic import BaseModel, Field, ValidationError

from app.services.analytics_service import (
    get_admin_growth_analytics,
    get_public_stats,
    record_page_view,
)
from app.utils.auth_middleware import require_role
from app.utils.rate_limit import check_rate_limit, get_client_ip
from app.utils.responses import api_error, api_success

public_bp = Blueprint("public_stats", __name__, url_prefix="/api/v1/public")
admin_bp = Blueprint("admin_analytics", __name__, url_prefix="/api/v1/admin")


class PageViewRequest(BaseModel):
    path: str = Field(..., min_length=1, max_length=255)
    visitor_token: str | None = Field(default=None, max_length=128)


@public_bp.get("/stats")
def public_stats():
    """Public read-only aggregated growth statistics (zero PII)."""
    data = get_public_stats()
    return api_success(data=data, message="Public platform statistics loaded.")


@public_bp.post("/page-view")
def track_page_view():
    """Privacy-conscious, bot-filtered, deduplicated page-view collector."""
    ip = get_client_ip()
    allowed, retry_after = check_rate_limit("public_pageview", ip, limit=120, window_seconds=60)
    if not allowed:
        return api_error(
            "RATE_LIMITED",
            "Too many page-view events.",
            429,
            {"retry_after_seconds": retry_after},
        )

    raw = request.get_json(silent=True)
    if not isinstance(raw, dict):
        return api_error("VALIDATION_ERROR", "Invalid JSON payload.", 400)

    try:
        payload = PageViewRequest.model_validate(raw)
    except ValidationError as exc:
        return api_error("VALIDATION_ERROR", exc.errors()[0]["msg"], 422)

    result = record_page_view(
        path=payload.path,
        visitor_token=payload.visitor_token,
        user_agent=request.headers.get("User-Agent"),
    )
    return api_success(data=result, message="Page view processed.")


@admin_bp.get("/analytics")
@require_role("super_admin")
def admin_analytics():
    """Super Admin growth, retention, API latency, job queue, and security analytics."""
    page = request.args.get("page", default=1, type=int) or 1
    per_page = request.args.get("per_page", default=15, type=int) or 15
    data = get_admin_growth_analytics(page=page, per_page=per_page)
    return api_success(data=data, message="Admin growth analytics loaded.")
