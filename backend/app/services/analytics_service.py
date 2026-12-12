"""Public growth metrics, bot-filtered visitor tracking, and Super Admin analytics service."""

from __future__ import annotations

import hashlib
import hmac
import math
import re
import threading
from datetime import timedelta

from flask import current_app
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.analytics import ApiRequestMetric, PageViewEvent, PublicStatsSnapshot
from app.models.user import AuditEvent, User
from app.services.cache_service import CacheService
from app.services.job_service import JobQueueService
from app.utils.pagination import paginate_query
from app.utils.security import utcnow

BOT_UA_PATTERN = re.compile(
    r"(bot|crawler|spider|slurp|bingpreview|facebookexternalhit|whatsapp|telegrambot|"
    r"headless|phantomjs|puppeteer|playwright|lighthouse|pagespeed|curl|wget|python-requests|"
    r"httpx|aiohttp|scrapy|ahrefs|semrush|mj12bot|dotbot|bytespider|gptbot|claudebot)",
    re.IGNORECASE,
)

PRIVATE_PATH_PREFIXES = ("/api", "/dashboard", "/onboarding", "/profile", "/super-admin")
_stats_recompute_lock = threading.Lock()


def is_bot_user_agent(user_agent: str | None) -> bool:
    """Return True if User-Agent matches known crawlers, bots, or CLI fetchers."""
    if not user_agent or not user_agent.strip():
        return True
    return bool(BOT_UA_PATTERN.search(user_agent))


def compute_daily_visitor_hash(visitor_token: str | None, user_agent: str | None) -> str:
    """
    Compute a daily-rotating HMAC-SHA256 visitor hash without storing IP addresses or PII.
    """
    secret = current_app.config["SECRET_KEY"].encode("utf-8")
    day_str = utcnow().strftime("%Y-%m-%d")
    basis = (visitor_token or "").strip() or f"ua:{(user_agent or 'unknown')[:120]}"
    payload = f"visitor:{day_str}:{basis}".encode("utf-8")
    return hmac.new(secret, payload, hashlib.sha256).hexdigest()


def record_page_view(
    path: str,
    visitor_token: str | None,
    user_agent: str | None,
) -> dict:
    """Record a deduplicated, bot-filtered public page view without storing PII or raw IPs."""
    cleaned_path = (path or "/").split("?")[0].strip()[:255] or "/"
    if not cleaned_path.startswith("/"):
        cleaned_path = "/" + cleaned_path

    if cleaned_path.startswith(PRIVATE_PATH_PREFIXES):
        return {"recorded": False, "reason": "private_path_excluded"}

    if is_bot_user_agent(user_agent):
        return {"recorded": False, "reason": "bot_filtered"}

    now = utcnow()
    visitor_hash = compute_daily_visitor_hash(visitor_token, user_agent)
    # 10-minute deduplication window per (visitor_hash, path)
    bucket_10m = int(now.timestamp() // 600)
    dedupe_key = hashlib.sha256(
        f"{visitor_hash}:{cleaned_path}:{bucket_10m}".encode("utf-8")
    ).hexdigest()

    existing = PageViewEvent.query.filter_by(dedupe_key=dedupe_key).first()
    if existing is not None:
        return {"recorded": False, "reason": "deduplicated"}

    event = PageViewEvent(
        path=cleaned_path,
        visitor_hash=visitor_hash,
        dedupe_key=dedupe_key,
        is_bot=False,
        created_at=now,
    )
    db.session.add(event)
    db.session.commit()
    return {"recorded": True, "path": cleaned_path}


def recompute_public_stats_snapshot() -> dict:
    """Compute real public platform metrics from indexed SQL queries and persist snapshot."""
    now = utcnow()
    since_30d = now - timedelta(days=30)

    total_registered = int(db.session.query(func.count(User.id)).scalar() or 0)
    total_verified = int(
        db.session.query(func.count(User.id)).filter(User.is_verified.is_(True)).scalar() or 0
    )

    # MAU = distinct verified/active users who logged in or generated an audit activity in last 30d
    active_audit_subq = (
        db.session.query(AuditEvent.user_id)
        .filter(AuditEvent.user_id.is_not(None), AuditEvent.created_at >= since_30d)
    )
    mau_30d = int(
        db.session.query(func.count(func.distinct(User.id)))
        .filter(
            User.is_active.is_(True),
            (User.last_login_at >= since_30d) | (User.id.in_(active_audit_subq)),
        )
        .scalar()
        or 0
    )

    unique_visitors_30d = int(
        db.session.query(func.count(func.distinct(PageViewEvent.visitor_hash)))
        .filter(PageViewEvent.is_bot.is_(False), PageViewEvent.created_at >= since_30d)
        .scalar()
        or 0
    )
    page_views_30d = int(
        db.session.query(func.count(PageViewEvent.id))
        .filter(PageViewEvent.is_bot.is_(False), PageViewEvent.created_at >= since_30d)
        .scalar()
        or 0
    )

    registered_creators = int(
        db.session.query(func.count(User.id))
        .filter(User.account_type == "creator")
        .scalar()
        or 0
    )
    registered_businesses = int(
        db.session.query(func.count(User.id))
        .filter(User.account_type.in_(["business", "agency"]))
        .scalar()
        or 0
    )

    # Marketplace launches in Phase 7; always report real 0 until operational
    completed_marketplace_projects = 0

    snapshot = db.session.get(PublicStatsSnapshot, "global")
    if snapshot is None:
        snapshot = PublicStatsSnapshot(id="global")
        db.session.add(snapshot)

    snapshot.total_registered_users = total_registered
    snapshot.total_verified_users = total_verified
    snapshot.monthly_active_users_30d = mau_30d
    snapshot.total_unique_visitors_30d = unique_visitors_30d
    snapshot.total_page_views_30d = page_views_30d
    snapshot.registered_creators = registered_creators
    snapshot.registered_businesses = registered_businesses
    snapshot.completed_marketplace_projects = completed_marketplace_projects
    snapshot.computed_at = now
    try:
        db.session.commit()
    except IntegrityError:
        # Another worker inserted the singleton row concurrently; rollback and refresh
        db.session.rollback()
        existing_snapshot = db.session.get(PublicStatsSnapshot, "global")
        if existing_snapshot is not None:
            existing_snapshot.total_registered_users = total_registered
            existing_snapshot.total_verified_users = total_verified
            existing_snapshot.monthly_active_users_30d = mau_30d
            existing_snapshot.total_unique_visitors_30d = unique_visitors_30d
            existing_snapshot.total_page_views_30d = page_views_30d
            existing_snapshot.registered_creators = registered_creators
            existing_snapshot.registered_businesses = registered_businesses
            existing_snapshot.completed_marketplace_projects = completed_marketplace_projects
            existing_snapshot.computed_at = now
            db.session.commit()

    payload = {
        "total_registered_users": total_registered,
        "total_verified_users": total_verified,
        "monthly_active_users_30d": mau_30d,
        "total_unique_visitors_30d": unique_visitors_30d,
        "total_page_views_30d": page_views_30d,
        "registered_creators": registered_creators,
        "registered_businesses": registered_businesses,
        "completed_marketplace_projects": completed_marketplace_projects,
        "reporting_period": {
            "accounts": "All-time verified database count",
            "activity_and_traffic": "Trailing 30 days",
        },
        "last_updated": now.isoformat(),
        "source": "live_aggregated_database",
        "has_real_activity": (total_registered > 0 or page_views_30d > 0),
        "definitions": {
            "registered_users": "Actual user accounts stored in SocialP database.",
            "verified_users": "Accounts that completed OTP contact verification.",
            "monthly_active_users_30d": "Distinct users with login or platform activity in the last 30 days.",
            "unique_visitors_30d": "Deduplicated anonymized human visitors in the last 30 days (bots filtered).",
            "page_views_30d": "Valid non-bot, deduplicated page-view events in the last 30 days (not unique people).",
            "completed_marketplace_projects": "Completed SocialP Hire engagements (operational in Phase 7).",
        },
    }
    ttl = int(current_app.config.get("STATS_CACHE_TTL_SECONDS", 60))
    CacheService.set_json("public_stats_v1", payload, ttl_seconds=ttl)
    return payload


def get_public_stats(force_refresh: bool = False) -> dict:
    """Return cached public platform statistics without exposing any PII."""
    if not force_refresh:
        cached = CacheService.get_json("public_stats_v1")
        if cached is not None:
            return cached
    with _stats_recompute_lock:
        if not force_refresh:
            cached = CacheService.get_json("public_stats_v1")
            if cached is not None:
                return cached
        return recompute_public_stats_snapshot()


def get_admin_growth_analytics(page: int = 1, per_page: int = 15) -> dict:
    """Return real platform-wide growth, traffic, retention, job, and API error metrics for Super Admin."""
    now = utcnow()
    since_24h = now - timedelta(hours=24)
    since_7d = now - timedelta(days=7)
    since_14d = now - timedelta(days=14)
    since_30d = now - timedelta(days=30)

    public_stats = recompute_public_stats_snapshot()

    regs_24h = int(
        db.session.query(func.count(User.id)).filter(User.created_at >= since_24h).scalar() or 0
    )
    regs_7d = int(
        db.session.query(func.count(User.id)).filter(User.created_at >= since_7d).scalar() or 0
    )
    regs_30d = int(
        db.session.query(func.count(User.id)).filter(User.created_at >= since_30d).scalar() or 0
    )

    # Daily registration counts for trailing 14 days (bounded query)
    recent_reg_rows = (
        db.session.query(User.created_at)
        .filter(User.created_at >= since_14d)
        .all()
    )
    daily_counts: dict[str, int] = {}
    for offset in range(13, -1, -1):
        day_key = (now - timedelta(days=offset)).strftime("%Y-%m-%d")
        daily_counts[day_key] = 0
    for (created_dt,) in recent_reg_rows:
        if created_dt is not None:
            day_key = created_dt.strftime("%Y-%m-%d")
            if day_key in daily_counts:
                daily_counts[day_key] += 1

    account_breakdown_rows = (
        db.session.query(User.account_type, func.count(User.id))
        .group_by(User.account_type)
        .all()
    )
    account_breakdown = {
        (acct_type or "unassigned"): int(cnt) for acct_type, cnt in account_breakdown_rows
    }

    # Cohort retention: users created between 7 and 30 days ago who logged in >= 24h after signup
    cohort_rows = (
        db.session.query(User.created_at, User.last_login_at)
        .filter(User.created_at <= since_7d, User.created_at >= since_30d)
        .all()
    )
    cohort_size = len(cohort_rows)
    retained_count = 0
    for created_dt, login_dt in cohort_rows:
        if created_dt and login_dt and (login_dt - created_dt) >= timedelta(hours=24):
            retained_count += 1
    retention_rate_pct = (
        round((retained_count / cohort_size) * 100.0, 2) if cohort_size > 0 else None
    )

    # Top visited public paths (30d)
    top_paths_rows = (
        db.session.query(PageViewEvent.path, func.count(PageViewEvent.id).label("views"))
        .filter(PageViewEvent.is_bot.is_(False), PageViewEvent.created_at >= since_30d)
        .group_by(PageViewEvent.path)
        .order_by(func.count(PageViewEvent.id).desc())
        .limit(10)
        .all()
    )
    top_paths = [{"path": p, "page_views": int(v)} for p, v in top_paths_rows]

    # AI credits ledger summary
    total_ai_credits = int(db.session.query(func.sum(User.ai_credits_balance)).scalar() or 0)

    # API request latency & error summary (24h)
    total_api_24h = int(
        db.session.query(func.count(ApiRequestMetric.id))
        .filter(ApiRequestMetric.created_at >= since_24h)
        .scalar()
        or 0
    )
    err_4xx_24h = int(
        db.session.query(func.count(ApiRequestMetric.id))
        .filter(
            ApiRequestMetric.created_at >= since_24h,
            ApiRequestMetric.status_code >= 400,
            ApiRequestMetric.status_code < 500,
        )
        .scalar()
        or 0
    )
    err_5xx_24h = int(
        db.session.query(func.count(ApiRequestMetric.id))
        .filter(
            ApiRequestMetric.created_at >= since_24h,
            ApiRequestMetric.status_code >= 500,
        )
        .scalar()
        or 0
    )
    avg_latency = db.session.query(func.avg(ApiRequestMetric.latency_ms)).filter(
        ApiRequestMetric.created_at >= since_24h
    ).scalar()

    recent_latencies = [
        val
        for (val,) in db.session.query(ApiRequestMetric.latency_ms)
        .filter(ApiRequestMetric.created_at >= since_24h)
        .order_by(ApiRequestMetric.latency_ms.asc())
        .limit(5000)
        .all()
    ]
    p95_latency = None
    if recent_latencies:
        idx = min(len(recent_latencies) - 1, math.ceil(0.95 * len(recent_latencies)) - 1)
        p95_latency = round(float(recent_latencies[idx]), 2)

    recent_errors_page = paginate_query(
        ApiRequestMetric.query.filter(ApiRequestMetric.status_code >= 400).order_by(
            ApiRequestMetric.created_at.desc()
        ),
        page=page,
        per_page=per_page,
        max_per_page=50,
        serializer=lambda row: row.to_dict(),
    )

    # Suspicious & security event indicators (7d)
    failed_logins_7d = int(
        db.session.query(func.count(AuditEvent.id))
        .filter(AuditEvent.event_type == "auth_login_failed", AuditEvent.created_at >= since_7d)
        .scalar()
        or 0
    )
    otp_resends_7d = int(
        db.session.query(func.count(AuditEvent.id))
        .filter(AuditEvent.event_type == "auth_otp_resent", AuditEvent.created_at >= since_7d)
        .scalar()
        or 0
    )

    return {
        "generated_at": now.isoformat(),
        "registrations": {
            "total": public_stats["total_registered_users"],
            "verified": public_stats["total_verified_users"],
            "last_24h": regs_24h,
            "last_7d": regs_7d,
            "last_30d": regs_30d,
            "daily_series_14d": [
                {"date": date_str, "count": cnt} for date_str, cnt in daily_counts.items()
            ],
            "account_type_breakdown": account_breakdown,
        },
        "traffic_and_engagement": {
            "monthly_active_users_30d": public_stats["monthly_active_users_30d"],
            "unique_visitors_30d": public_stats["total_unique_visitors_30d"],
            "page_views_30d": public_stats["total_page_views_30d"],
            "top_paths_30d": top_paths,
        },
        "retention": {
            "cohort_window": "7-30 days ago",
            "cohort_eligible_users": cohort_size,
            "retained_users": retained_count,
            "retention_rate_pct": retention_rate_pct,
            "note": (
                "Insufficient cohort data yet."
                if cohort_size == 0
                else "Users active >= 24h after registration."
            ),
        },
        "marketplace": {
            "completed_projects": 0,
            "status": "Operational in Phase 7",
        },
        "ai_and_resources": {
            "total_ai_credits_allocated": total_ai_credits,
            "ai_generations_count": 0,
            "status": "AI Studio operational in Phase 4",
        },
        "api_performance_24h": {
            "total_requests": total_api_24h,
            "error_4xx_count": err_4xx_24h,
            "error_5xx_count": err_5xx_24h,
            "avg_latency_ms": round(float(avg_latency), 2) if avg_latency is not None else 0.0,
            "p95_latency_ms": p95_latency if p95_latency is not None else 0.0,
            "recent_errors": recent_errors_page,
        },
        "background_jobs": JobQueueService.queue_summary(),
        "security_indicators_7d": {
            "failed_logins": failed_logins_7d,
            "otp_resends": otp_resends_7d,
        },
    }


def prune_old_telemetry(metrics_days: int = 30, page_views_days: int = 90) -> dict[str, int]:
    """Delete expired telemetry rows beyond retention windows without touching user accounts."""
    now = utcnow()
    metrics_cutoff = now - timedelta(days=max(1, int(metrics_days)))
    views_cutoff = now - timedelta(days=max(7, int(page_views_days)))

    deleted_metrics = int(
        ApiRequestMetric.query.filter(ApiRequestMetric.created_at < metrics_cutoff).delete(
            synchronize_session=False
        )
        or 0
    )
    deleted_views = int(
        PageViewEvent.query.filter(PageViewEvent.created_at < views_cutoff).delete(
            synchronize_session=False
        )
        or 0
    )
    db.session.commit()
    return {
        "deleted_api_metrics": deleted_metrics,
        "deleted_page_views": deleted_views,
    }
