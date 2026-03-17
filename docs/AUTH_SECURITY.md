# Scorecard — Authentication & Security

> Source: Technical Specification v1.0, February 2026
> Scope: Clerk configuration, MFA requirements, session management, security framework, SOC 2 readiness
> Last updated: 2026-03-14 (Fix 5-post1 — PII column dropped, import_summary stripped to aggregates)

---

## Authentication (Clerk)

- **MFA mandatory** for all users from day one. Not optional for an app accessing credit data.
- **Methods:** Google OAuth + email OTP for sign-in. TOTP + backup codes for 2FA (no SMS).
- **Middleware-level route protection:** `createRouteMatcher` + `auth.protect()` in Next.js middleware.
- **2FA gate:** Server-side check of `user.twoFactorEnabled` in `(protected)/layout.tsx`. Redirect to `/setup-2fa` if false.

### Route Classification

**Public routes:** `/`, `/pricing`, `/legal/*`, `/sign-in/*`, `/sign-up/*`

**Protected routes:** Everything else, including `/home` and `/api/*`

**2FA setup:** `/setup-2fa` is outside `(protected)` route group to prevent redirect loops.

## Session Management

- Active sessions expire after **30 minutes of inactivity**
- Sensitive operations require **step-up authentication:**
  - Viewing full account numbers
  - Initiating disputes
  - Generating letters
- Track devices for each user. New device logins trigger additional verification and user notification.

## Security Framework

### Data Protection
- TLS 1.3 for all communications
- AES-256-GCM application-level encryption for PII fields (see DATABASE.md for implementation details)
- Database-level encryption at rest (PostgreSQL TDE or RDS encryption)
- Minimal data retention with automated purge jobs

### Access Controls
- RBAC for all internal tools
- No unaudited engineer access to production credit data
- Breakglass procedures with mandatory post-incident review

### SOC 2 Readiness
Architecture must support SOC 2 certification via **configuration changes, not architectural changes**. This means from day one:
- Audit logging active
- Access controls enforced
- Encryption at all layers
- Change management processes in place

---

## Backend Authentication Status

### Current State (Post-Step 3a) — IMPLEMENTED

Backend JWT verification is **fully implemented** as of Step 3a:

**How it works now:**
1. Frontend authenticates user via Clerk, gets session JWT via `useAuth().getToken()`
2. `AuthTokenProvider` component registers the token getter on app mount
3. API client (`src/lib/api-client.ts`) automatically attaches `Authorization: Bearer <JWT>` to all requests
4. `JWTAuthMiddleware` (middleware-level, not dependency-level) validates every request before route handlers run
5. Verified `user_id` extracted from JWT `sub` claim → stored in `request.state.user_id`
6. `get_current_user_id()` FastAPI dependency provides the verified user_id to each endpoint
7. Endpoints call `set_rls_user(db, user_id)` with the **verified** user_id from JWT

**Security properties:**
- A forgotten dependency decorator cannot bypass auth — middleware runs before any route handler
- `user_id` query parameters removed from all 19 endpoints — no attacker-controlled identity
- `actor_id` body fields removed from transition/prefill requests — actor identity comes from JWT
- 401 responses use standard error format: `{"error_code": "UNAUTHORIZED", "message": "...", "correlation_id": "..."}`
- Public paths exempted: `/api/v1/health`, `/api/v1/docs`, `/api/v1/openapi.json`, `/docs`, `/openapi.json`, `/redoc`

### JWKS Caching Strategy

- PyJWT `PyJWKClient` with `cache_jwk_set=True, lifespan=3600` (1-hour cache TTL)
- Module-level singleton, replaceable via `set_jwks_client()` for testing
- Tests use `MockJWKSClient` with a session-scoped RSA key pair — no external Clerk calls during tests
- First request initializes the JWKS client lazily (no startup penalty)

### Test Coverage

- `tests/test_auth_gap.py` — previously xfail, now passes (401 on missing auth)
- `tests/test_jwt_middleware.py` — 15 tests covering valid JWT, expired JWT, missing auth, malformed token, wrong signing key, public paths, structured error format
- All existing endpoint tests updated with `auth_headers_for()` helper

---

## Credential Management

### Current Keys (Dev/Test Environment)
- Clerk keys stored in `scorecard-web/.env.local` (gitignored, never committed)
- Redis Cloud credentials in `scorecard-api/.env` (gitignored)
- Database passwords are local Docker defaults (`scorecard_dev`, `scorecard_app_dev`) — acceptable for local development
- `ANTHROPIC_API_KEY` in `scorecard-api/.env` (gitignored)
- `ENCRYPTION_KEY` for AES-256-GCM in `scorecard-api/.env` (gitignored)
- `NOVU_API_KEY` placeholder in `scorecard-api/.env.example` (Phase 4 Step 4e — actual key in `.env` when configured)

### Credential Rotation Status
- **Clerk keys:** ✅ Rotated (2026-02-25) — new `sk_test_` key active in `.env.local`
- **Redis Cloud:** Still pending rotation before deployment
- **Database passwords:** Local Docker defaults, no rotation needed (not used in production)
- **CI/CD secrets** (Phase 3 Step 3a): GitHub Actions will need its own `CLERK_SECRET_KEY` and `ANTHROPIC_API_KEY` as repository secrets — use fresh keys, not the local dev keys

---

## Build-Time Notes

### From Phase 1 Step 1 (Frontend)
- Pages using `auth()` or `currentUser()` require `export const dynamic = "force-dynamic"` to prevent Clerk prerender errors
- ClerkProvider conditional in root layout — skipped during static prerender when no valid `pk_` key exists
- Real Clerk keys in `.env.local` (gitignored), placeholders in `.env` (committable)
- `@clerk/nextjs@^6.12.0` — currently installed at 6.38.2

### From Phase 2 → Phase 3 (Backend Auth)
- `pyjwt[crypto]>=2.9.0` installed for JWKS verification (lighter than full Clerk Python SDK)
- `JWTAuthMiddleware` in `app/middleware/auth.py` validates tokens at middleware level
- `get_current_user_id()` dependency in `app/middleware/auth.py` provides verified user_id to endpoints
- All 62 endpoints use JWT `sub` claim for user identity — no query/body user_id parameters remain
- `actor_id` on transitions and prefill requests comes from JWT, not request body

### Clerk Redirect Behavior (Fixed in 5-post4)

**Problem:** `<SignIn>` and `<SignUp>` components used `forceRedirectUrl="/home"`, which always overrode the saved redirect URL. This caused all navigation to redirect to `/home` after any Clerk interaction — clicking links or refreshing would send users to `/home` instead of retaining their current page.

**Fix:** Changed to `fallbackRedirectUrl="/home"` on both `<SignIn>` and `<SignUp>` components. Added `signInFallbackRedirectUrl="/home"` and `signUpFallbackRedirectUrl="/home"` to `<ClerkProvider>` in the root layout.

**Rule:** Always use `fallbackRedirectUrl` (not `forceRedirectUrl`) for post-auth redirects. `fallbackRedirectUrl` only applies when Clerk has no saved redirect URL (e.g., user navigated directly to sign-in). `forceRedirectUrl` unconditionally overrides all redirects and should only be used when the destination must always be the same regardless of where the user came from.

### From Step 3f (Frontend Auth)
- `AuthTokenProvider` component in `scorecard-web/src/components/auth/` registers Clerk's `getToken()` so all API requests include `Authorization: Bearer <JWT>` automatically
- Blob-based authenticated downloads for DOCX/PDF (fetch with auth headers, create blob URL, trigger download)

### Admin Guard (Step 4a)

Products admin endpoints use `get_admin_user_id()` from `app/dependencies.py`:
- Chains to `get_current_user_id()` (JWT verification first)
- Checks if user_id is in `ADMIN_USER_IDS` env var (comma-separated Clerk user IDs)
- Raises 403 `FORBIDDEN` if not in the list
- Full RBAC is Phase 6+ — this is a simple allowlist guard

**Protected endpoints:** POST/PUT/DELETE `/api/v1/admin/products/*` and POST `/api/v1/admin/products/seed`

### Production Security Checklist
- [ ] `ALLOW_DEV_AUTH=false` set in production environment
- [ ] `DATABASE_URL` must use `scorecard_app` role (NOT superuser `scorecard`)
- [ ] `FIELD_ENCRYPTION_KEY` set to a fresh 256-bit key (not the test key)
- [ ] `ADMIN_USER_IDS` set to production Clerk user IDs for admin access
- [ ] Redis credentials rotated from Docker defaults
- [ ] Clerk `sk_test_` replaced with `sk_live_` keys
- [ ] `CLERK_ISSUER` set to production Clerk instance URL
- [ ] GitHub Actions secrets configured (`CLERK_SECRET_KEY`, `ANTHROPIC_API_KEY`)
- [ ] `NOVU_API_KEY` set to production key (Phase 4 Step 4e)
- [ ] TLS 1.3 enforced on all external connections
- [x] Rate limiting configured on public-facing endpoints (slowapi — 60/min default, 10/min AI, health exempt)

### Security Headers (Step 5e/5f)

Backend (`SecurityHeadersMiddleware` in `app/middleware/security_headers.py`):
- `Strict-Transport-Security: max-age=31536000; includeSubDomains`
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`

**401 responses:** Security headers are also added directly in `_unauthorized_response()` in `app/middleware/auth.py`. This is necessary because when JWTAuthMiddleware short-circuits with a 401, SecurityHeadersMiddleware's `call_next` never reaches the route — the 401 response would bypass security headers entirely. Fixed in Step 5f pre-fix.

Frontend (`next.config.mjs` headers):
- `X-Frame-Options: DENY`
- `X-Content-Type-Options: nosniff`
- `Referrer-Policy: strict-origin-when-cross-origin`
- `Content-Security-Policy` (self + Clerk + Google Fonts + Railway API)

### Production Startup Validation (Step 5c)

`_validate_production_config()` in `app/main.py` enforces critical security invariants on startup:

1. **DATABASE_URL role check:** If the URL contains `://scorecard:` (superuser), the app refuses to start when `ALLOW_DEV_AUTH=false`. Superuser bypasses all RLS policies — production must use `scorecard_app`.

2. **CLERK_ISSUER check:** If blank, the app refuses to start when `ALLOW_DEV_AUTH=false`. JWT verification without an issuer allows tokens from any Clerk instance.

In local dev (`ALLOW_DEV_AUTH=true`, the default), both checks log warnings instead of blocking startup.
