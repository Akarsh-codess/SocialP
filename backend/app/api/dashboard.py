"""Dashboard overview and personalised cold-start feed endpoint."""

from __future__ import annotations

from flask import Blueprint, g

from app.services.dashboard_service import get_dashboard_overview
from app.utils.auth_middleware import require_auth
from app.utils.responses import api_success

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/v1/dashboard")


@dashboard_bp.get("/overview")
@require_auth
def overview():
    data = get_dashboard_overview(g.current_user)
    return api_success(data=data, message="Dashboard overview loaded.")
