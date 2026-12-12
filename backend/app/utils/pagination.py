"""Reusable SQLAlchemy query pagination helper to prevent full-table memory loads."""

from __future__ import annotations

import math
from typing import Callable, TypeVar

T = TypeVar("T")


def paginate_query(
    query,
    page: int = 1,
    per_page: int = 20,
    max_per_page: int = 50,
    serializer: Callable[[T], dict] | None = None,
) -> dict:
    """Safely paginate an ordered SQLAlchemy query with clamped page sizes."""
    safe_page = max(1, int(page))
    safe_per_page = min(max_per_page, max(1, int(per_page)))
    total = int(query.count())
    pages = max(1, math.ceil(total / safe_per_page)) if total else 0
    rows = query.limit(safe_per_page).offset((safe_page - 1) * safe_per_page).all()
    items = [serializer(row) for row in rows] if serializer else rows

    return {
        "items": items,
        "pagination": {
            "page": safe_page,
            "per_page": safe_per_page,
            "total": total,
            "pages": pages,
            "has_next": safe_page < pages,
            "has_prev": safe_page > 1,
        },
    }
