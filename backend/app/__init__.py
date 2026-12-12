"""SocialP Flask Application Factory."""

from __future__ import annotations

import json
import logging
import os
import time
import uuid
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, g, request
from flask_cors import CORS
from werkzeug.middleware.proxy_fix import ProxyFix

from app.api import ALL_BLUEPRINTS
from app.config import CONFIG_MAP, PROJECT_ROOT, ProductionConfig
from app.extensions import db, migrate
from app.utils.responses import api_error

logger = logging.getLogger("socialp.api")


def create_app(config_name: str | None = None) -> Flask:
    """Create and configure the SocialP Flask application instance."""
    selected_env = config_name or os.getenv("APP_ENV", "development")
    if selected_env != "testing":
        env_file = PROJECT_ROOT / ".env"
        if env_file.exists():
            load_dotenv(env_file)
        if config_name is None:
            selected_env = os.getenv("APP_ENV", "development")
    config_cls = CONFIG_MAP.get(selected_env, CONFIG_MAP["development"])
    config_mapping = config_cls.to_mapping()

    if selected_env == "production":
        ProductionConfig.validate(config_mapping)

    app = Flask(__name__)
    app.config.from_mapping(config_mapping)

    if config_mapping.get("TRUSTED_HOSTS"):
        app.config["TRUSTED_HOSTS"] = config_mapping["TRUSTED_HOSTS"]

    proxy_count = int(config_mapping.get("TRUST_PROXY_COUNT", 0))
    if proxy_count > 0:
        app.wsgi_app = ProxyFix(  # type: ignore[assignment]
            app.wsgi_app,
            x_for=proxy_count,
            x_proto=proxy_count,
            x_host=proxy_count,
            x_prefix=proxy_count,
        )

    # Ensure local instance directory exists for SQLite in development
    if str(app.config.get("SQLALCHEMY_DATABASE_URI", "")).startswith("sqlite:///"):
        instance_dir = Path(app.root_path).parent / "instance"
        instance_dir.mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)

    # Import models so Alembic detects all tables
    from app import models  # noqa: F401

    CORS(
        app,
        origins=app.config["CORS_ORIGINS"],
        supports_credentials=True,
        allow_headers=["Content-Type", "Authorization", "X-CSRF-Token"],
        methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    )

    for bp in ALL_BLUEPRINTS:
        app.register_blueprint(bp)

    @app.before_request
    def start_request_timer():
        g.request_started_at = time.perf_counter()
        g.request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())

    @app.after_request
    def apply_security_headers_and_telemetry(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        response.headers.setdefault(
            "Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'"
        )
        if request.path.startswith("/api/"):
            response.headers.setdefault("X-Robots-Tag", "noindex, nofollow")
        if getattr(g, "request_id", None):
            response.headers.setdefault("X-Request-ID", g.request_id)
        if app.config.get("APP_ENV") == "production" or request.is_secure:
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        if request.path.startswith("/api/v1/auth"):
            response.headers["Cache-Control"] = "no-store"

        # Record lightweight non-PII API request latency & error metric
        started = getattr(g, "request_started_at", None)
        if started is not None and request.path.startswith("/api/v1/"):
            latency_ms = (time.perf_counter() - started) * 1000.0
            if not request.path.startswith(("/api/v1/health", "/api/v1/ready")):
                try:
                    from app.models.analytics import ApiRequestMetric

                    db.session.add(
                        ApiRequestMetric(
                            endpoint=request.path[:120],
                            method=request.method[:10],
                            status_code=response.status_code,
                            latency_ms=latency_ms,
                        )
                    )
                    db.session.commit()
                except Exception:
                    db.session.rollback()

            if not app.config.get("TESTING"):
                logger.info(
                    json.dumps(
                        {
                            "event": "http_request",
                            "request_id": getattr(g, "request_id", None),
                            "method": request.method,
                            "path": request.path,
                            "status": response.status_code,
                            "latency_ms": round(latency_ms, 2),
                        }
                    )
                )
        return response

    @app.errorhandler(404)
    def handle_not_found(_err):
        return api_error("NOT_FOUND", "Requested endpoint was not found.", 404)

    @app.errorhandler(405)
    def handle_method_not_allowed(_err):
        return api_error("METHOD_NOT_ALLOWED", "HTTP method not allowed.", 405)

    @app.errorhandler(500)
    def handle_internal_error(_err):
        return api_error("INTERNAL_ERROR", "An unexpected server error occurred.", 500)

    return app
