# Scorecard — Deployment Runbook

> Last updated: 2026-03-10 (Step 5f — Phase 5 complete)

---

## Architecture Overview

```
                    ┌──────────────┐
    Users ────────▸ │  Vercel CDN  │  (scorecard.credit)
                    │  Next.js 15  │
                    └──────┬───────┘
                           │ HTTPS
                    ┌──────▼───────────────────────────┐
                    │         Railway (Private)         │
                    │                                   │
                    │  ┌──────────┐  ┌──────────────┐  │
                    │  │ FastAPI  │  │ Celery Worker │  │
                    │  │  Server  │  │  (same image) │  │
                    │  └────┬─────┘  └───┬──────────┘  │
                    │       │            │              │
                    │  ┌────▼────┐  ┌────▼────┐        │
                    │  │Postgres │  │  Redis  │        │
                    │  │   16    │  │    7    │        │
                    │  └─────────┘  └─────────┘        │
                    └──────────────────────────────────┘
```

**Services:**
- **Vercel** — Next.js 15 frontend, auto-deploy from `main` branch
- **Railway API server** — FastAPI Docker container
- **Railway Celery worker** — Same Docker image, different CMD
- **Railway PostgreSQL 16** — Primary database
- **Railway Redis 7** — Celery broker + caching

---

## Railway Setup

### PostgreSQL 16

1. Provision PostgreSQL 16 service in Railway project
2. Run `scripts/setup_production_db.sql` to create database roles:
   - `scorecard` — superuser, for migrations only
   - `scorecard_app` — non-superuser, for application connections (RLS applies)
3. **CRITICAL:** `DATABASE_URL` for the API server and Celery worker must use `scorecard_app`. Superuser bypasses all RLS — every user would see every other user's data.

### Redis 7

1. Provision Redis 7 service in Railway project
2. Note the `REDIS_URL` from Railway's service variables
3. Used as Celery broker and caching layer

### API Server

1. Connect Railway to GitHub repo (`THHUnlimted/scorecard`)
2. Root directory: `scorecard-api`
3. Build command: Docker (uses `scorecard-api/Dockerfile`)
4. Start command: default from Dockerfile (`uvicorn app.main:app`)
5. Health check: `GET /api/v1/health` — returns `{"status": "healthy", "db": true, "redis": true}`
6. Set all environment variables (see table below)

### Celery Worker

1. Create a new Railway service from the same repo
2. Root directory: `scorecard-api`
3. Build command: Docker (same Dockerfile)
4. Start command override: `celery -A app.tasks.celery_app worker --loglevel=info --beat --concurrency=2`
5. Set `C_FORCE_ROOT=true` (Railway runs as root)
6. Same environment variables as API server (shares DATABASE_URL, REDIS_URL, etc.)

---

## Environment Variable Reference

| Variable | Service | Required | Description |
|---|---|---|---|
| `DATABASE_URL` | API, Worker | **Yes** | PostgreSQL connection string. **Must use `scorecard_app` role.** |
| `REDIS_URL` | API, Worker | **Yes** | Redis connection string for Celery broker + caching |
| `CLERK_ISSUER` | API, Worker | **Yes** | Clerk instance URL (e.g., `https://clerk.scorecard.credit`) |
| `CLERK_JWKS_URL` | API, Worker | **Yes** | Clerk JWKS endpoint for JWT verification |
| `FIELD_ENCRYPTION_KEY` | API, Worker | **Yes** | 256-bit AES key for PII field encryption. Must be fresh — not the test key. |
| `ADMIN_USER_IDS` | API | **Yes** | Comma-separated Clerk user IDs for admin access |
| `ALLOW_DEV_AUTH` | API, Worker | **Yes** | Set to `false` in production. Enables startup validation. |
| `ANTHROPIC_API_KEY` | API, Worker | **Yes** | Claude API key for AI features |
| `NOVU_API_KEY` | API | Optional | Novu notification service API key. Without it, notifications log-only. |
| `NOVU_APP_ID` | API | Optional | Novu application ID |
| `C_FORCE_ROOT` | Worker | **Yes** | Set to `true` — Railway runs as root |
| `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY` | Vercel | **Yes** | Clerk publishable key (`pk_live_`) |
| `CLERK_SECRET_KEY` | Vercel | **Yes** | Clerk secret key (`sk_live_`) |
| `NEXT_PUBLIC_API_BASE_URL` | Vercel | **Yes** | Railway API URL (e.g., `https://api-production-875f.up.railway.app`) |

---

## Alembic Migration Procedure

Migrations must run as the `scorecard` superuser (owns the schema), not `scorecard_app`.

```bash
# Connect to Railway Postgres as superuser
# Option 1: Railway CLI
railway connect postgres

# Option 2: Direct connection (get superuser URL from Railway dashboard)
export DATABASE_URL="postgresql://scorecard:PASSWORD@HOST:PORT/railway"

# Run migrations
cd scorecard-api
alembic upgrade head

# Verify single head
alembic heads
# Expected: 0013 (head)

# Verify current revision
alembic current
```

**After migration:** Verify the `scorecard_app` role can access new tables:
```sql
-- As scorecard_app
SELECT count(*) FROM new_table;
```

---

## Rollback Procedures

### Application Rollback (Railway)

1. Open Railway dashboard → project → API server service
2. Click **Deployments** tab
3. Find the previous successful deployment
4. Click **Redeploy** on that deployment
5. Verify health check passes: `GET /api/v1/health`

### Database Rollback (Alembic)

```bash
# Roll back one migration
alembic downgrade -1

# Roll back to specific revision
alembic downgrade <revision_id>

# Verify current state
alembic current
```

**WARNING:** Some migrations are not fully reversible (e.g., data migrations, enum additions). Always test rollback in staging first.

### Frontend Rollback (Vercel)

1. Open Vercel dashboard → project → Deployments
2. Click the three-dot menu on the previous deployment
3. Click **Promote to Production**
4. Instant rollback — no rebuild needed

---

## Monitoring Checklist

### Health Endpoint

```bash
# Check API health
curl https://api-production-875f.up.railway.app/api/v1/health
# Expected: {"status": "healthy", "db": true, "redis": true}
```

- `"degraded"` status means DB or Redis is unreachable but API is still running
- Always returns HTTP 200 (standard composite health pattern)

### Product Auto-Seed

On startup, if the products table is empty, `seed_products()` loads `data/products_seed.json` (15 products). Admin re-seed: `POST /api/v1/admin/products/seed?force=true`.

### Railway Logs

1. Railway dashboard → service → **Logs** tab
2. Filter by severity: look for `ERROR` and `WARNING` entries
3. Structured logs include `correlation_id` for request tracing

### Key Metrics to Monitor

- **API response times** — Railway dashboard metrics
- **Error rates** — look for 5xx responses in logs
- **Rate limiting** — 429 responses logged with user identity
- **Celery task failures** — check worker logs for task exceptions
- **Database connections** — monitor connection pool usage

---

## Incident Response

### API Down

1. Check Railway dashboard for deployment status
2. Check health endpoint: `GET /api/v1/health`
3. If health returns `"degraded"` — check DB/Redis connectivity
4. If no response — check Railway service logs for startup errors
5. If startup validation failed — check `ALLOW_DEV_AUTH`, `DATABASE_URL` role, `CLERK_ISSUER`
6. Rollback: redeploy previous Railway deployment

### Frontend Down

1. Check Vercel dashboard for deployment status
2. Verify `NEXT_PUBLIC_API_BASE_URL` points to correct Railway URL
3. Rollback: promote previous Vercel deployment (instant)

### Database Issues

1. Check Railway PostgreSQL service status
2. Verify connection as `scorecard_app` role
3. Check for long-running queries: `SELECT * FROM pg_stat_activity WHERE state = 'active';`
4. If migration issue: rollback with `alembic downgrade -1`

---

## Celery Worker Notes

- Uses same Docker image as API server, different CMD
- `--concurrency=2` — appropriate for Railway's resource allocation
- `--beat` flag enables Celery Beat scheduler (auto-verification every 6h, approval threshold checks daily at 08:00 UTC)
- `C_FORCE_ROOT=true` required because Railway runs containers as root
- Worker shares all environment variables with API server
- Payment reminders task is currently stubbed (requires due_date on accounts)

---

## Known Limitations

- **Railway CLI write timeouts:** `railway up` may timeout on large deploys. Use the Railway dashboard for manual deploys as fallback.
- **Vercel CLI preview env vars:** `vercel env pull` doesn't always sync. Use Vercel dashboard to verify/set environment variables.
- Running Next.js 15.5.13 with React 19 (upgraded in Tech Debt v1).
- **Novu graceful degradation:** If `NOVU_API_KEY` is not set, notifications are logged but not delivered. In-app notifications still work (stored in DB).

---

## Production URLs

| Service | URL |
|---|---|
| Frontend | `https://scorecard.credit` |
| Backend API | `https://api-production-875f.up.railway.app` |
| Health Check | `https://api-production-875f.up.railway.app/api/v1/health` |
