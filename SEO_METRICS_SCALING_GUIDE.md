# SocialP SEO, Public Metrics & Scalability Guide

## 1. Technical SEO Strategy (React + Vite + Vercel)

### Rendering Architecture Choice: Build-Time Prerendering (SSG)
- **Why Build-Time Prerendering (`scripts/seo-build.mjs`) over Full SSR Migration:** Keeps the clean, low-cost static Vite + Vercel deployment without requiring a Node SSR server or rewriting existing client routes, while outputting complete semantic HTML, unique `<title>`, `<meta name="description">`, canonical URLs, Open Graph, Twitter cards, and Schema.org JSON-LD directly into `dist/<route>/index.html`.
- **Indexable Public Pages (8 routes):** `/`, `/features`, `/for-creators`, `/for-businesses`, `/marketplace`, `/pricing`, `/community`, `/resources`.
- **Protected / Non-Indexable Routes:** `/login`, `/signup`, `/forgot-password`, `/onboarding`, `/dashboard`, `/profile`, `/super-admin/analytics` carry `<meta name="robots" content="noindex, nofollow">` and are disallowed in `robots.txt`.
- **API Indexing Prevention:** All `/api/*` Flask responses emit `X-Robots-Tag: noindex, nofollow`.
- **404 Handling:** Unknown paths render `<NotFoundPage />` with `noindex, follow` (avoiding soft-404 redirects to `/`).

### Search Console & Analytics Setup
1. Deploy the production frontend and verify `https://<domain>/sitemap.xml` and `https://<domain>/robots.txt`.
2. Add the property in **Google Search Console** (DNS TXT or HTML verification) and **Bing Webmaster Tools**, then submit `https://<domain>/sitemap.xml`.
3. Set `VITE_SITE_URL=https://<your-production-domain>` in Vercel environment variables before building so canonical URLs, Open Graph URLs, `sitemap.xml`, and `robots.txt` use the exact production domain.

### Sustainable Content SEO Pillar Strategy
- Publish original, high-utility guides under `/resources` targeting real creator & business workflows (short-form workflows, YouTube SEO intent, hiring briefs, campaign attribution) — never thin, spun, or keyword-stuffed pages.

---

## 2. Public & Admin Metrics Definitions

| Metric | Exact Definition | Privacy & Anti-Inflation Controls |
| --- | --- | --- |
| **Registered Users** | `COUNT(users.id)` | Aggregated count only; no emails/phones exposed |
| **Verified Users** | `COUNT(users.id WHERE is_verified = true)` | Updated from live database |
| **Monthly Active Users (30d)** | Distinct active users with `last_login_at` or qualifying `AuditEvent` in last 30 days | Computed via indexed SQL query |
| **Unique Visitors (30d)** | Distinct daily-salted `visitor_hash` values in `page_view_events` (`is_bot = false`, trailing 30 days) | No raw IP stored; HMAC-SHA256 daily rotation; consent-gated |
| **Page Views (30d)** | Count of valid non-bot `page_view_events` in trailing 30 days | 10-minute deduplication window per `(visitor_hash, path)`; bot UA filtering |
| **Registered Creators / Businesses** | Users grouped by `account_type` (`creator`, `business`+`agency`) | Real onboarding selections only |
| **Completed Marketplace Projects** | Completed engagements in SocialP Hire | Explicitly `0` until Phase 7 launches |

---

## 3. Scalability & Horizontal Scaling Guide

### Stateless & Multi-Instance Readiness
- **Stateless Web Workers:** JWT + DB-backed `UserSession` + optional `REDIS_URL` allow running multiple Gunicorn workers or multiple backend instances behind a load balancer.
- **Distributed Cache & Rate Limiting:** Configure `REDIS_URL` to switch `CacheService` (60s TTL public stats cache) and `check_rate_limit` from single-node memory / SQL bucket fallback to atomic Redis operations.
- **Background Jobs (`background_jobs` table):** Expensive work (AI generation, video processing, analytics aggregation, scheduled publishing) is queued via `JobQueueService` with retry backoff and `dead_letter` handling instead of blocking HTTP workers.
- **Object Storage + CDN:** Configure `STORAGE_BACKEND=s3` + `CDN_BASE_URL` (Cloudflare R2 or AWS S3) before enabling user media uploads in Phase 3. Never persist large user media on ephemeral app disk.

### Database Indexes, Backups & Capacity Triggers
- **Indexed Columns:** Composite indexes on `users(is_verified, created_at)`, `users(account_type, created_at)`, `user_sessions(user_id, revoked_at)`, `audit_events(event_type, created_at)`, `page_view_events(created_at, is_bot)`, `page_view_events(path, created_at)`, `background_jobs(status, scheduled_for)`, and `api_request_metrics(created_at, status_code)`.
- **Pagination:** All list endpoints (such as `/api/v1/admin/analytics` error logs) use `paginate_query(..., max_per_page=50)`.
- **Backups:** Enable automated daily PostgreSQL snapshots + point-in-time recovery (PITR) on managed PostgreSQL and periodically test `pg_restore` into a staging database.
- **Scaling Triggers:**
  1. **0–1,000 MAU (Low-cost launch):** 1 persistent Python instance (2–4 Gunicorn workers) + managed PostgreSQL starter + Vercel free/pro static CDN (`REDIS_URL` optional).
  2. **1,000–10,000 MAU:** Enable `REDIS_URL` (for rate limiting & stats/feed caching), move background job consumer to a dedicated worker process, and configure PostgreSQL read/connection pooling.
  3. **10,000+ MAU:** Horizontally scale stateless API instances behind TLS load balancer, partition/archive `api_request_metrics` and `page_view_events` older than 90 days, and add dedicated worker autoscaling.

### Local Load Testing
Run staged concurrency against a local running backend (`python run.py`):
```bash
python backend/scripts/load_test.py --base-url http://127.0.0.1:5000 --stages 5,20,50 --requests-per-stage 60
```
