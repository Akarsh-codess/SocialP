# SocialP — Implementation Roadmap

## Architecture Overview

SocialP is structured as a decoupled, API-first monorepo so web and future iOS/Android clients share the exact same REST APIs:

```text
SocialP/
├── backend/                  # Python Flask REST API (API-first)
│   ├── app/
│   │   ├── __init__.py       # App factory, extensions, security headers, CORS, blueprints
│   │   ├── config.py         # Environment-based configuration (dev / test / prod)
│   │   ├── extensions.py     # SQLAlchemy, Alembic/Migrate, Limiter, etc.
│   │   ├── models/           # SQLAlchemy ORM models
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   ├── api/              # Modular Flask blueprints (/api/v1/...)
│   │   ├── services/         # Business logic, OTP, auth, AI, media, payments
│   │   ├── jobs/             # Background job runner & task definitions
│   │   └── utils/            # Security, validators, crypto, rate limiting
│   ├── migrations/           # Alembic database migrations
│   ├── tests/                # Pytest suite (auth, security, permissions, API)
│   ├── requirements.txt
│   └── run.py
├── frontend/                 # React + Vite + TypeScript + Tailwind CSS
│   ├── src/
│   │   ├── components/       # Unified design system & reusable UI
│   │   ├── layouts/          # Public & authenticated responsive layouts
│   │   ├── pages/            # Landing, Auth, Onboarding, Dashboard, Modules
│   │   ├── hooks/            # TanStack Query hooks & auth/theme context
│   │   ├── lib/              # API client, validators, formatters
│   │   └── types/            # Shared TypeScript interfaces
│   ├── package.json
│   └── vite.config.ts
├── PROJECT_STATUS.md
├── IMPLEMENTATION_ROADMAP.md
├── API_DOCUMENTATION.md
├── DEPLOYMENT_GUIDE.md
├── SECURITY_CHECKLIST.md
├── .env.example
└── .gitignore
```

---

## Phased Delivery Plan

### Phase 1 — Working Public Foundation (Current)
- Initialize Git repository and safe `.gitignore` / `.env.example`.
- Flask app factory with modular blueprints, SQLAlchemy + Alembic migrations (SQLite local, PostgreSQL-ready), Pydantic validation, and Argon2id password hashing.
- Registration via **email OR mobile number** (never requiring both), 5-minute single-use hashed OTP verification with resend cooldown, brute-force lockouts, and dev-only delivery provider clearly flagged.
- Login, session/token management (suitable for web cookies & future mobile bearer tokens), OTP-based password recovery (revoking all prior sessions), and account logout.
- Onboarding flow (account type: Creator, Freelancer, Business, Agency, General User; niche, skills, platforms, goals) and personalised cold-start dashboard feed.
- User profile viewing/updating and basic Creator Dashboard.
- React + Vite + TypeScript + Tailwind CSS design system (light & dark mode, accessible navigation, public landing pages: Home, Features, For Creators, For Businesses, Marketplace, Pricing, Community, Login, Sign Up).
- Automated backend pytest suite + frontend build/typecheck/tests.

### Phase 2 — Deployment Foundation & Phase 2.5 (SEO, Scalability & Growth Metrics)
- GitHub remote preparation, Vercel frontend config (`vercel.json`), backend WSGI/Gunicorn + Procfile/Render/Railway config, PostgreSQL connection & migration check, CORS & HTTPS verification.
- Phase 2.5: Build-time prerendering (`scripts/seo-build.mjs`), Schema.org JSON-LD, `sitemap.xml`, `robots.txt`, `/resources`, proper `404` page, Redis-compatible cache & rate limiting, `BackgroundJob` queue, `/api/v1/ready`, public growth metrics (`/api/v1/public/stats`), and Super Admin growth analytics (`/api/v1/admin/analytics`).

### Phase 3 — Social Media Management Core
- OAuth state verification & encrypted token storage (Fernet/AES-GCM).
- Platform adapters (Instagram, YouTube, Facebook, X) with explicit capability & format checks (Reel/Short vs Feed/Community post).
- Media uploads, drafts, content calendar, independent per-platform previews and publishing job tracking.

### Phase 4 — AI Content Studio
- Provider-independent AI service layer (OpenAI, Gemini, Anthropic, Ollama).
- Honest error reporting (no fabricated AI outputs when unconfigured), caption/hook/hashtag/title/script/calendar generation, credit ledger.

### Phase 5 — Creator Growth Intelligence & Analytics
- Pandas/NumPy analytics pipelines, Matplotlib/frontend charts, explicit data source & timestamp labels, YouTube keyword/SEO tools, competitor tracking (public/authorized only).

### Phase 6 — Community & Social Network
- Public/private profiles, username reservation & cooldown, posts, likes, comments, replies, mentions, notifications, discussion groups, block/report/moderation.

### Phase 7 — SocialP Hire (Freelance Marketplace)
- Freelancer profiles & portfolios, job creation, filtering, applications, shortlisting, business-freelancer messaging, project tracking, post-completion reviews.

### Phase 8 — Business Campaign Manager, Brand Collabs & Teams
- Multi-brand workspaces, RBAC team permissions, campaign planning, creator discovery & media kits, clearly disclosed sponsored placements.

### Phase 9 — Media Downloader & Importer
- `/media-downloader` with strict SSRF protection, provider capability registry, authorized-only import into Media Library, expiry cleanup.

### Phase 10 — Subscriptions, Telegram Stars & INR Payments
- Plan entitlements, AI credit ledger, Telegram Bot webhook + XTR Stars invoices + single-use user-bound anti-reselling hashed codes, Razorpay/Cashfree sandbox.

### Phase 11 — Super Admin Control Center (`/super-admin`)
- Server-side owner/super-admin RBAC, user suspension/ban, custom/lifetime plan grants, audit logs, moderation queue, revenue records.

### Phase 12 — Final Security, SEO & Release
- Full regression tests, XML sitemap, robots.txt, Open Graph/JSON-LD, security verification, production deployment check.
