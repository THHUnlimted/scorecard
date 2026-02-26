# Scorecard — Authentication & Security

> Source: Technical Specification v1.0, February 2026
> Scope: Clerk configuration, MFA requirements, session management, security framework, SOC 2 readiness
> Last updated: 2026-02-25 (post-repo initialization — credential rotation status updated)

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

### Current State (Post-Phase 2) — CRITICAL GAP

The **frontend** authenticates users via Clerk (MFA enforced, 2FA gate, protected routes). The **backend** does NOT verify Clerk tokens.

**How it works now:**
1. Frontend authenticates user via Clerk, gets `user.id` from `useUser()` hook
2. Frontend passes `user_id` as a query parameter to all API calls
3. Backend accepts the `user_id` parameter without verification
4. Backend calls `set_rls_user(db, user_id)` with the unverified ID
5. RLS filters data by whatever user_id was passed

**The vulnerability:** Any client (Postman, curl, browser devtools) can send any `user_id` and access that user's data. RLS provides defense-in-depth (it filters correctly by the passed ID), but the ID itself is attacker-controlled.

**Tracking:** Two `xfail(strict=True)` tests in `tests/test_auth_gap.py` document this vulnerability. They attempt requests with fabricated user IDs and assert rejection — currently they correctly xfail (the backend accepts fabricated IDs). When JWT verification is implemented, these tests will start passing, and `strict=True` will break the build, prompting removal of the xfail marker.

### Required Fix (Phase 3 Step 3a) — Non-Negotiable Before User-Facing Deployment

1. **Frontend:** Add `Authorization: Bearer <session_token>` header to all API requests via Clerk's `useAuth().getToken()`
2. **Backend:** Add FastAPI middleware that verifies the Clerk JWT, extracts `user_id` from the token's `sub` claim
3. **Backend:** Pass the verified `user_id` to `get_db()` dependency and `set_rls_user()` — replace all query parameter `user_id` usage
4. **Backend:** Remove `user_id` query parameters from all endpoint signatures
5. **Test:** The two xfail tests in `test_auth_gap.py` must start passing (fabricated user_id rejected with 401/403)

This is the **#1 priority for Phase 3.** Without this, the system is CROA non-compliant — consumer financial data is accessible without authentication.

---

## Credential Management

### Current Keys (Dev/Test Environment)
- Clerk keys stored in `scorecard-web/.env.local` (gitignored, never committed)
- Redis Cloud credentials in `scorecard-api/.env` (gitignored)
- Database passwords are local Docker defaults (`scorecard_dev`, `scorecard_app_dev`) — acceptable for local development
- `ANTHROPIC_API_KEY` in `scorecard-api/.env` (gitignored)
- `ENCRYPTION_KEY` for AES-256-GCM in `scorecard-api/.env` (gitignored)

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

### From Phase 2 (Backend)
- No Clerk SDK is installed on the backend yet — JWT verification will require `pyjwt` or Clerk's Python SDK
- The `get_db()` dependency in `app/database.py` manages RLS context via `after_begin` event listener — the JWT middleware should extract the verified user_id and pass it through the dependency injection chain
- All 19 API endpoints currently accept `user_id` as a query/body parameter — these must all be updated when JWT verification is added
- The `actor_id` field on state transitions should also come from the verified JWT, not from the request body
