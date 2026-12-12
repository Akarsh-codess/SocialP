"""API blueprints package."""

from app.api.analytics import admin_bp, public_bp
from app.api.auth import auth_bp
from app.api.dashboard import dashboard_bp
from app.api.health import health_bp
from app.api.users import users_bp

ALL_BLUEPRINTS = [health_bp, auth_bp, users_bp, dashboard_bp, public_bp, admin_bp]
