# SocialP Security Checklist

## Phase 1 Baseline Controls
- [x] Password hashing with Argon2id (`argon2-cffi`) — never plaintext
- [x] OTPs cryptographically hashed at rest (HMAC-SHA256 with server secret), never stored in plaintext
- [x] OTP expiry enforced at 5 minutes; strictly single-use
- [x] OTP resend cooldown (60s) and max verification attempt lockout (5 attempts)
- [x] Generic responses on forgot-password/login to reduce account enumeration
- [x] Password reset revokes all active user sessions immediately
- [x] Rate limiting on auth/OTP endpoints
- [x] Server-side Pydantic input validation on all request payloads
- [x] Strict resource ownership checks bound to authenticated server session/token
- [x] HTTP-only cookies + CSRF double-submit / Bearer token support for mobile APIs
- [x] Secure security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, CSP baseline)
- [x] Secrets isolated in `.env`, excluded via `.gitignore`, never exposed to frontend or logs
- [x] Phase 2: `ProductionConfig.validate()` blocks SQLite, weak/missing `SECRET_KEY`, `dev_console` OTP, insecure cookies, and wildcard CORS
- [x] Phase 2: `ProxyFix` + `TRUSTED_HOSTS` + `Strict-Transport-Security` + `Cache-Control: no-store` on auth endpoints
- [x] Phase 2: Vercel SPA security headers configured in `frontend/vercel.json`
- [x] Phase 2.5: `X-Robots-Tag: noindex, nofollow` on `/api/*` and `noindex, nofollow` on private/admin SPA routes
- [x] Phase 2.5: Privacy-conscious visitor analytics (daily HMAC-SHA256 hash, zero raw IPs/PII stored, opt-in consent banner, bot filtering, deduplication)
- [x] Phase 2.5: Server-side `@require_role("super_admin")` enforced on `/api/v1/admin/analytics`

## Upcoming Phase Controls
- [ ] Phase 3: OAuth CSRF `state` verification + Fernet/AES-GCM encrypted social tokens at rest
- [ ] Phase 9: SSRF protection (block loopback/private CIDRs, redirect validation, MIME/size checks)
- [ ] Phase 10: Telegram webhook secret verification + single-use user-bound hashed codes
- [ ] Phase 11: Server-side Super Admin RBAC + immutable security audit log
