# SocialP Deployment Guide (Phase 2)

## 1. Production Architecture
- **Frontend:** Vercel (`frontend/` root directory, `npm run build`, output `dist/`, configured via [frontend/vercel.json](file:///c:/SocialP/frontend/vercel.json))
- **Backend API:** Persistent Python hosting (e.g., Render, Railway, Fly.io, or Linux VPS running Gunicorn via [backend/Procfile](file:///c:/SocialP/backend/Procfile) and [backend/gunicorn.conf.py](file:///c:/SocialP/backend/gunicorn.conf.py))
- **Database:** Managed PostgreSQL (SQLite is strictly blocked in `ProductionConfig`)
- **Object Storage (Phase 3+):** S3-compatible bucket (Cloudflare R2 / AWS S3) — never store permanent uploads on ephemeral app disk

---

## 2. Environment Variable Reference

### Backend Hosting Environment Variables (Render / Railway / VPS)
| Variable | Required | Production Value / Example | Notes |
| --- | --- | --- | --- |
| `APP_ENV` | Yes | `production` | Enables `ProductionConfig.validate()` |
| `SECRET_KEY` | Yes | 64-char random hex | Used for JWT signing & HMAC OTP/refresh hashing |
| `TOKEN_ENCRYPTION_KEY` | Yes (Phase 3+) | Fernet base64 key | Used to encrypt social OAuth tokens at rest |
| `DATABASE_URL` | Yes | `postgresql+psycopg://user:pass@host:5432/socialp?sslmode=require` | `postgres://` and `postgresql://` auto-normalize to `postgresql+psycopg://` |
| `FRONTEND_URL` | Yes | `https://your-app.vercel.app` | Primary frontend origin |
| `CORS_ORIGINS` | Yes | `https://your-app.vercel.app` | Comma-separated exact HTTPS origins (`*` is rejected) |
| `TRUSTED_HOSTS` | Recommended | `your-api-host.onrender.com` | Comma-separated allowed `Host` headers |
| `TRUST_PROXY_COUNT` | Yes behind proxy | `1` | Enables Werkzeug `ProxyFix` for accurate IP & HTTPS detection |
| `SESSION_COOKIE_SECURE` | Yes | `true` | Mandatory in production |
| `SESSION_COOKIE_SAMESITE` | Yes | `None` (cross-domain) or `Lax` (same-site) | `None` required when Vercel & backend use different domains |
| `SESSION_COOKIE_DOMAIN` | Optional | Leave empty unless sharing subdomains | e.g., `.yourdomain.com` |
| `OTP_DELIVERY_MODE` | Yes | `provider` | `dev_console` is blocked in production |
| `EMAIL_PROVIDER` / `SMS_PROVIDER` | Before live OTP | `smtp` / `twilio` etc. | Keep `none` until provider credentials are supplied |
| `PAYMENT_MODE` | Yes | `sandbox` | Do not switch to live until merchant KYC is approved |

### Frontend Environment Variables (Vercel Project Settings)
| Variable | Required | Production Value / Example | Notes |
| --- | --- | --- | --- |
| `VITE_API_BASE_URL` | Yes | `https://your-api-host.onrender.com/api/v1` | Public URL only; **never** place backend secrets in `VITE_*` variables |
| `VITE_SITE_URL` | Yes (SEO) | `https://your-app.vercel.app` | Used by `scripts/seo-build.mjs` for canonical URLs, `sitemap.xml`, and `robots.txt` |

See also [SEO_METRICS_SCALING_GUIDE.md](file:///c:/SocialP/SEO_METRICS_SCALING_GUIDE.md) for Google Search Console setup, metric definitions, Redis/worker scaling triggers, and load testing.

---

## 3. Proxy, CORS, CSRF, and Session Strategy
1. **Reverse Proxy & Trusted Hosts:** When `TRUST_PROXY_COUNT=1`, Flask wraps the WSGI app in `ProxyFix` so `request.remote_addr` (used by rate limiting) and `request.is_secure` reflect the TLS-terminating proxy safely instead of trusting arbitrary raw `X-Forwarded-For` headers.
2. **CORS & Cookies:** `CORS` enables `supports_credentials=True` only for explicit origins listed in `CORS_ORIGINS`. Auth cookies use `HttpOnly`, `Secure`, and configurable `SameSite`.
3. **Cross-Origin Auth Continuity:** Because `document.cookie` on `*.vercel.app` cannot read a CSRF cookie set on a separate backend domain (`*.onrender.com`), the frontend holds the short-lived `access_token` in JS memory (never `localStorage`) and automatically refreshes via `/api/v1/auth/refresh`. Same-origin setups (Vite proxy or custom subdomains) also enforce double-submit CSRF via `X-CSRF-Token`.
4. **Security Headers:** All responses include `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, `Content-Security-Policy`, and `Strict-Transport-Security` (in production/HTTPS). Auth endpoints set `Cache-Control: no-store`.

---

## 4. Step-by-Step Manual Account Setup (Requires Owner Authorization)

### Step A — GitHub Repository Connection (Completed)
- Remote `origin` is connected to `https://github.com/Akarsh-codess/SocialP.git` (`main` branch).
- Always keep `.env`, `*.db`, and real credentials out of Git (`git status` must never show secrets).

### Step B — Provision Neon PostgreSQL & Deploy Backend
1. Provision a managed PostgreSQL database (Neon project `winter-butterfly-33522668` configured in local git-ignored `.env`).
2. **Note on Local Port 5432 TLS:** If running `flask --app run.py db upgrade` from a local Windows network fails with `SSL SYSCALL error: Connection reset by peer (0x00002746/10054)` while port `443` succeeds, your local ISP, router, VPN, or antivirus SSL scanner is resetting outbound PostgreSQL TLS on port `5432`. Either test from an unrestricted network / disable local SSL inspection for port `5432`, or run `flask --app run.py db upgrade` during the backend host build/release phase.
3. Create a persistent Python Web Service pointing to the `backend` directory (or use [render.yaml](file:///c:/SocialP/render.yaml)):
   - **Build Command:** `pip install -r requirements.txt && flask --app run.py db upgrade`
   - **Start Command:** `gunicorn --config gunicorn.conf.py wsgi:app`
   - **Health Check Path:** `/api/v1/health`
4. Set all required backend environment variables (`APP_ENV=production`, `SECRET_KEY`, `DATABASE_URL`, `OTP_DELIVERY_MODE=provider`, `SESSION_COOKIE_SECURE=true`, `SESSION_COOKIE_SAMESITE=None`, `TRUST_PROXY_COUNT=1`, `CORS_ORIGINS`, `TRUSTED_HOSTS`).

### Step C — Deploy Frontend on Vercel
1. In Vercel, import your GitHub repository.
2. Set **Root Directory** to `frontend`.
3. Confirm Framework Preset is **Vite**, Build Command is `npm run build`, and Output Directory is `dist` ([frontend/vercel.json](file:///c:/SocialP/frontend/vercel.json) is preconfigured).
4. Add `VITE_API_BASE_URL` pointing to your deployed backend URL (`https://<backend-host>/api/v1`).
5. Deploy, then update `FRONTEND_URL` and `CORS_ORIGINS` on the backend to match the exact live Vercel URL (`https://<project>.vercel.app`).

### Step D — Live Verification Checklist (Before Marking Live)
- [ ] `GET https://<backend-host>/api/v1/health` returns `200` with `"database": "ok"` and `"environment": "production"`
- [ ] Opening `https://<vercel-domain>/` loads the SocialP landing page without console/CORS errors
- [ ] Client-side routes (`/features`, `/login`, `/signup`) reload cleanly via Vercel SPA rewrite without 404
- [ ] Auth endpoints return `Cache-Control: no-store` and `Strict-Transport-Security`
