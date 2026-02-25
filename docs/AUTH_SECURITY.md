# Scorecard — Authentication & Security

> Source: Technical Specification v1.0, February 2026
> Scope: Clerk configuration, MFA requirements, session management, security framework, SOC 2 readiness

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
- AES-256 application-level encryption for SSN fragments, account numbers, bureau report data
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

## Build-Time Notes (from Step 1)

- Pages using `auth()` or `currentUser()` require `export const dynamic = "force-dynamic"` to prevent Clerk prerender errors
- ClerkProvider conditional in root layout — skipped during static prerender when no valid `pk_` key exists
- Real Clerk keys in `.env.local` (gitignored), placeholders in `.env` (committable)
- `@clerk/nextjs@^6.12.0` — currently installed at 6.38.2
