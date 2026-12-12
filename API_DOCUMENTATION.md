# SocialP API Documentation

Base URL (local development): `http://localhost:5000/api/v1`  
Response envelope:
```json
{
  "success": true,
  "data": {},
  "message": "Human-readable status"
}
```
Error envelope:
```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Human-readable error",
    "details": {}
  }
}
```

---

## Health & Readiness
- `GET /api/v1/health` — Liveness probe: returns service health, database connectivity, and active environment mode (no secrets).
- `GET /api/v1/ready` — Readiness probe: verifies database schema migrations, Redis/cache health, and object storage configuration.

## Public Growth Statistics (`/api/v1/public`)
- `GET /api/v1/public/stats` — Public read-only cached platform statistics (zero PII; distinguishes `total_unique_visitors_30d` from `total_page_views_30d`, includes reporting period & `last_updated`).
- `POST /api/v1/public/page-view` — Privacy-conscious, bot-filtered, 10-minute deduplicated public page-view collector (`path`, optional `visitor_token`; never stores IP addresses).

## Super Admin Growth Analytics (`/api/v1/admin`)
- `GET /api/v1/admin/analytics?page=1&per_page=15` — Protected by server-side `super_admin` RBAC. Returns registration totals & 14-day daily series, account type breakdown, MAU/traffic, cohort retention, API latency/errors (paginated), background job queue counts, and 7-day security indicators.

## Authentication (`/api/v1/auth`)
- `POST /api/v1/auth/register` — Register with `name`, `channel` (`"email"` | `"mobile"`), `contact`, and `password`. Creates unverified user and sends 5-minute single-use OTP.
- `POST /api/v1/auth/verify-otp` — Verify registration OTP (`contact`, `otp`, `purpose="register"`). Activates account and creates authenticated session/tokens.
- `POST /api/v1/auth/resend-otp` — Resend OTP with 60-second cooldown and rate limits.
- `POST /api/v1/auth/login` — Authenticate with `contact` (email or mobile) and `password`. Returns session token + HTTP-only cookie.
- `POST /api/v1/auth/logout` — Revokes current session.
- `POST /api/v1/auth/forgot-password` — Initiates OTP password reset (`contact`). Generic response to prevent account enumeration.
- `POST /api/v1/auth/reset-password` — Verifies reset OTP, updates Argon2id password hash, and revokes all existing user sessions.
- `GET /api/v1/auth/me` — Returns current authenticated user & active session info.
- `POST /api/v1/auth/refresh` — Rotates refresh token for web/mobile clients.

## Onboarding & Profiles (`/api/v1/users`)
- `GET /api/v1/users/profile` — Get current user's profile and onboarding preferences.
- `PUT /api/v1/users/profile` — Update profile details (username, bio, country, language, niche, skills, platforms, goals, privacy).
- `POST /api/v1/users/onboarding` — Complete onboarding (`account_type`, `niche`, `skills`, `platforms`, `interests`, `goals`, `business_category`).
- `GET /api/v1/users/username-available?username=...` — Check username availability.

## Dashboard & Personalised Feed (`/api/v1/dashboard`)
- `GET /api/v1/dashboard/overview` — Returns real account summary, connected platform count (0 until connected), AI credit balance, subscription tier, and cold-start/personalised recommendations based on user niche & interests.
