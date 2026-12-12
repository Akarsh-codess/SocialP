"""Consistent API response envelopes for web and future mobile clients."""

from __future__ import annotations

from typing import Any
from flask import jsonify


def api_success(data: Any = None, message: str = "OK", status_code: int = 200):
    """Return a standardized success JSON response."""
    payload = {
        "success": True,
        "data": data if data is not None else {},
        "message": message,
    }
    return jsonify(payload), status_code


def api_error(
    code: str,
    message: str,
    status_code: int = 400,
    details: dict[str, Any] | None = None,
):
    """Return a standardized error JSON response."""
    payload = {
        "success": False,
        "error": {
            "code": code,
            "message": message,
            "details": details or {},
        },
    }
    return jsonify(payload), status_code
