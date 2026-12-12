"""Phase 2.5 tests: readiness, public stats, bot filtering, deduplication, admin analytics, pagination, and jobs."""

from __future__ import annotations

from app.extensions import db
from app.models.analytics import ApiRequestMetric
from app.models.user import User
from app.services.analytics_service import get_public_stats
from app.services.cache_service import CacheService
from app.services.delivery import get_test_otp_outbox
from app.services.job_service import JobQueueService
from app.utils.pagination import paginate_query


def _create_verified_user(client, name: str, email: str, account_type: str = "creator") -> tuple[str, User]:
    client.post(
        "/api/v1/auth/register",
        json={"name": name, "channel": "email", "contact": email, "password": "Password123"},
    )
    otp = [x for x in get_test_otp_outbox() if x["contact"] == email][-1]["otp"]
    verify = client.post("/api/v1/auth/verify-otp", json={"contact": email, "otp": otp})
    token = verify.get_json()["data"]["access_token"]
    client.post(
        "/api/v1/users/onboarding",
        headers={"Authorization": f"Bearer {token}"},
        json={"account_type": account_type, "niche": "Aviation"},
    )
    user = User.query.filter_by(email=email).first()
    return token, user


def test_readiness_and_api_noindex_header(client):
    res = client.get("/api/v1/ready")
    assert res.status_code == 200
    assert res.headers.get("X-Robots-Tag") == "noindex, nofollow"
    body = res.get_json()["data"]
    assert body["status"] == "ready"
    assert body["database"] == "ok"
    assert body["cache"]["status"] == "ok"


def test_public_stats_empty_and_privacy_safe(client):
    CacheService.clear_local()
    res = client.get("/api/v1/public/stats")
    assert res.status_code == 200
    data = res.get_json()["data"]
    assert data["total_registered_users"] == 0
    assert data["total_verified_users"] == 0
    assert data["monthly_active_users_30d"] == 0
    assert data["total_unique_visitors_30d"] == 0
    assert data["total_page_views_30d"] == 0
    assert data["completed_marketplace_projects"] == 0
    assert data["has_real_activity"] is False
    assert "last_updated" in data
    serialized = str(data).lower()
    assert "email" not in serialized
    assert "password" not in serialized


def test_page_view_bot_filtering_dedup_and_distinct_metrics(client):
    CacheService.clear_local()
    # Bot User-Agent must be filtered
    bot_res = client.post(
        "/api/v1/public/page-view",
        headers={"User-Agent": "Mozilla/5.0 (compatible; Googlebot/2.1)"},
        json={"path": "/features", "visitor_token": "bot-1"},
    )
    assert bot_res.status_code == 200
    assert bot_res.get_json()["data"]["recorded"] is False
    assert bot_res.get_json()["data"]["reason"] == "bot_filtered"

    # Private routes must never be counted
    priv_res = client.post(
        "/api/v1/public/page-view",
        headers={"User-Agent": "Mozilla/5.0 Chrome/130.0"},
        json={"path": "/dashboard", "visitor_token": "v1"},
    )
    assert priv_res.get_json()["data"]["recorded"] is False

    # Visitor 1 visits "/" twice rapidly -> second is deduplicated
    v1_first = client.post(
        "/api/v1/public/page-view",
        headers={"User-Agent": "Mozilla/5.0 Chrome/130.0"},
        json={"path": "/", "visitor_token": "visitor-one"},
    )
    v1_dup = client.post(
        "/api/v1/public/page-view",
        headers={"User-Agent": "Mozilla/5.0 Chrome/130.0"},
        json={"path": "/", "visitor_token": "visitor-one"},
    )
    assert v1_first.get_json()["data"]["recorded"] is True
    assert v1_dup.get_json()["data"]["reason"] == "deduplicated"

    # Visitor 1 also visits "/features" -> still 1 unique visitor, now 2 page views
    v1_feat = client.post(
        "/api/v1/public/page-view",
        headers={"User-Agent": "Mozilla/5.0 Chrome/130.0"},
        json={"path": "/features", "visitor_token": "visitor-one"},
    )
    assert v1_feat.get_json()["data"]["recorded"] is True

    # Visitor 2 visits "/" -> 2 unique visitors, 3 page views
    v2_home = client.post(
        "/api/v1/public/page-view",
        headers={"User-Agent": "Mozilla/5.0 Firefox/131.0"},
        json={"path": "/", "visitor_token": "visitor-two"},
    )
    assert v2_home.get_json()["data"]["recorded"] is True

    stats = get_public_stats(force_refresh=True)
    assert stats["total_unique_visitors_30d"] == 2
    assert stats["total_page_views_30d"] == 3


def test_admin_analytics_rbac_and_pagination(client, app):
    CacheService.clear_local()
    # Unauthenticated rejected
    assert client.get("/api/v1/admin/analytics").status_code == 401

    user_token, normal_user = _create_verified_user(client, "Creator One", "c1@example.com", "creator")
    _create_verified_user(client, "Biz One", "b1@example.com", "business")

    # Regular user forbidden
    forbidden = client.get(
        "/api/v1/admin/analytics",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert forbidden.status_code == 403

    # Promote to super_admin server-side and generate a new token via login
    with app.app_context():
        u = db.session.get(User, normal_user.id)
        u.role = "super_admin"
        for i in range(15):
            db.session.add(
                ApiRequestMetric(
                    endpoint=f"/api/v1/test/{i}",
                    method="GET",
                    status_code=500,
                    latency_ms=12.5 + i,
                )
            )
        db.session.commit()

    admin_login = client.post(
        "/api/v1/auth/login",
        json={"contact": "c1@example.com", "password": "Password123"},
    )
    admin_token = admin_login.get_json()["data"]["access_token"]

    res = client.get(
        "/api/v1/admin/analytics?page=2&per_page=5",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res.status_code == 200
    data = res.get_json()["data"]
    assert data["registrations"]["total"] == 2
    assert data["registrations"]["verified"] == 2
    assert data["registrations"]["account_type_breakdown"]["creator"] == 1
    assert data["registrations"]["account_type_breakdown"]["business"] == 1
    assert data["retention"]["retention_rate_pct"] is None
    assert data["marketplace"]["completed_projects"] == 0
    assert len(data["api_performance_24h"]["recent_errors"]["items"]) == 5
    assert data["api_performance_24h"]["recent_errors"]["pagination"]["page"] == 2
    assert data["api_performance_24h"]["recent_errors"]["pagination"]["has_prev"] is True


def test_background_job_queue_and_pagination_clamping(app):
    with app.app_context():
        job = JobQueueService.enqueue("ai_caption_batch", {"post_id": "p1"}, max_attempts=2)
        assert job.status == "queued"

        claimed = JobQueueService.claim_next_job("ai_caption_batch")
        assert claimed is not None
        assert claimed.status == "running"
        assert claimed.attempts == 1

        JobQueueService.mark_failed(claimed, "Temporary timeout", backoff_seconds=0)
        assert claimed.status == "queued"

        claimed_again = JobQueueService.claim_next_job("ai_caption_batch")
        assert claimed_again is not None
        JobQueueService.mark_failed(claimed_again, "Permanent failure", backoff_seconds=0)
        assert claimed_again.status == "dead_letter"

        job2 = JobQueueService.enqueue("stats_refresh")
        c2 = JobQueueService.claim_next_job("stats_refresh")
        JobQueueService.mark_succeeded(c2)
        summary = JobQueueService.queue_summary()
        assert summary["dead_letter"] == 1
        assert summary["succeeded"] == 1

        # Pagination clamps per_page <= 50
        for i in range(60):
            db.session.add(
                ApiRequestMetric(endpoint="/api/v1/ping", method="GET", status_code=200, latency_ms=1.0)
            )
        db.session.commit()
        paged = paginate_query(ApiRequestMetric.query, page=1, per_page=200, max_per_page=50)
        assert len(paged["items"]) == 50
        assert paged["pagination"]["per_page"] == 50
        assert paged["pagination"]["total"] == 60
