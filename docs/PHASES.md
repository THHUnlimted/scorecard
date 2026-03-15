# Scorecard — Development Phases

> Source: Technical Specification v1.0, February 2026
> Scope: Phase timeline, deliverables, acceptance criteria, dependency chain
> Last updated: 2026-03-15 (5-post4 — score→recommendations wiring, onboarding multi-score, Clerk redirect fix, CI test fix)

---

## Phase 1: Foundation (Weeks 1–4)

| Deliverable | Acceptance Criteria | Status |
|---|---|---|
| Next.js project with TypeScript strict + Tailwind | `pnpm build` passes, strict mode enabled | ✅ Step 1 |
| Componentize HTML prototype into React | All design tokens preserved, visual fidelity verified against prototype | ⏭️ Skipped — Phase 2 built dispute UI directly |
| FastAPI backend with PostgreSQL + Redis on Railway | Health check endpoint responds, DB migrations run | ✅ Built during Phase 2 |
| Clerk authentication (email + MFA) | Sign-in/sign-up flow works, 2FA gate enforced, middleware protects routes | ✅ Step 1 (frontend), backend JWT verification deferred to Phase 3 |
| Core database schema | users, accounts, tradelines, scores tables with RLS enabled | ✅ Built during Phase 2 (dispute tables, not yet users/accounts/tradelines/scores) |
| CI/CD pipeline | Automated tests + linting run on every PR | ✅ GitHub Actions workflows (backend-tests, frontend-build, migration-check) |

**Notes:** Phase 2 was executed before Phase 1 was fully complete. The backend, database schema, and RLS infrastructure were built as part of Phase 2's dispute engine work. Phase 1 Step 2 (componentization) was skipped — the dispute UI was built directly in Phase 2 Step 2f. The GitHub repo was created pre-Phase 3 and tagged `v0.2.0`. CI/CD GitHub Actions workflows are the remaining Phase 1 deliverable, addressed in Phase 3 Step 3a.

---

## Phase 2: Dispute Engine (Weeks 5–8) — COMPLETE

| Deliverable | Acceptance Criteria | Status |
|---|---|---|
| AI abstraction layer + Claude API integration | `CreditAIService` interface with generate_dispute_letter() working | ✅ |
| Dispute letter generation (all 5 types) | Templates produce valid letters, compliance validation passes | ✅ |
| Dispute state machine with lifecycle tracking | All state transitions work, audit log records every change | ✅ |
| Bureau gap detection + cross-bureau filing | Gaps detected on resolution, pre-filling works | ✅ |
| Credit Builder timeline UI with real data | Matches prototype visual pattern, live data populates | ✅ |

**Completed:** Steps 2a, 2b, 2-patch, 2c, 2d, 2e, 2f, 2g, 2g-patch. Final state: 335 tests (313 pass + 2 xfail + 20 integration), pnpm build clean. Tagged `v0.2.0` on GitHub.

### What was built

**Backend (scorecard-api):**
- 19 API endpoints (disputes list, workflow state/transitions/history, letters validate/render/export/download, gaps list/detail/prefill/dismiss, health)
- 17-state dispute workflow engine with 24 transitions via `transitions` library
- AI letter generation via Claude API with tool_use for structured output, Pydantic validation, retry-with-context
- CROA compliance validation (deterministic YAML phrase lists, regex matching, compliance_status gates all user-facing output)
- Cross-bureau gap detection with thefuzz fuzzy matching (threshold 85), Great Expectations validation suites, pre-fill from successful disputes
- AES-256-GCM encryption on PII fields via EncryptedString SQLAlchemy TypeDecorator
- Row-level security on all 5 user-facing tables (disputes, dispute_instances, dispute_letters, dispute_evidence, gap_recommendations)
- Dual audit strategy: sqlalchemy-continuum for field mutations, dispute_state_transitions for workflow events
- Single error format on all endpoints: `{"error_code": "...", "message": "...", "correlation_id": "..."}`
- RLS context survives db.commit() via after_begin event listener (fixed in 2g-patch)
- Dialect-aware set_rls_user() — no-op on SQLite, enforced on PostgreSQL
- Dockerfile.test for Python 3.12 test container

**Frontend (scorecard-web):**
- Clerk auth with 2FA gate and protected route structure
- Typed API client with all backend Pydantic schemas as TypeScript interfaces
- React Query v5 provider with query key factories and cache invalidation
- Dispute pages: list, detail with parallel data fetching
- Credit Builder timeline: vertical connector, filled/progress/empty dots, pulsing live indicator, expandable cards
- Letter review: structured section preview, version selector, DOCX/PDF download links
- Gap recommendation cards: prefill and dismiss actions, priority display
- FCRA 30-day countdown with color-coded urgency
- Loading, error, and empty states on every data-fetching page
- Design tokens configured in Tailwind (fonts loaded in Step 3f-infra via `next/font/google`)

### Phase 2 critical items for Phase 3

1. ~~**Clerk JWT verification on FastAPI**~~ — ✅ Implemented in Step 3a. JWTAuthMiddleware validates all non-public requests. user_id comes from verified JWT sub claim. xfail tests removed.
2. **Deploy with `scorecard_app` database role** — the `scorecard` role is a superuser that bypasses ALL RLS. Production DATABASE_URL must use `scorecard_app`. One-line config, catastrophic if missed.
3. ~~**GitHub repo + CI/CD**~~ — ✅ Repo live at `github.com/THHUnlimted/scorecard` (private), tagged `v0.2.0`. Branch protection enabled. CI/CD workflows added in Step 3a (backend-tests, frontend-build, migration-check).

### Known technical debt

- 6 SQLite test workarounds documented in tests/SQLITE_DEBT.md
- Template limitation: in-app letter preview shows structured sections, DOCX/PDF downloads use flattened text
- ~~Fonts (Playfair Display, Inter)~~ ✅ Loaded via `next/font/google` in Step 3f-infra
- No pagination on disputes list endpoint
- No rate limiting on any endpoint
- Clerk test keys rotated ✅. Redis credentials still pending rotation before deployment.

---

## Phase 3: Credit Building Intelligence (Weeks 9–12)

| Deliverable | Acceptance Criteria | Status |
|---|---|---|
| Clerk JWT middleware + CI/CD setup | xfail auth tests pass, GitHub Actions runs tests on push | ✅ Step 3a |
| Score simulation engine (rule-based) | Per-model range estimates with confidence indicators and disclaimers | ✅ Step 3b |
| Path generation engine (Recommended/Faster/Risky) | Three distinct strategies generated per user profile | ✅ Step 3c |
| Path progress tracking + step sequencing | Timeline UI works, dependencies enforced, branching on failure | ✅ Step 3d |
| CROA compliance extended to paths + simulation | Existing compliance validator covers all AI-generated path/score content | ✅ Steps 3b + 3c |
| Path recalculation triggers | Material changes detected, diff-based UI updates | ✅ Step 3e |

**Depends on:** Phase 2 complete ✅

### Step breakdown

| Step | Scope | Status |
|---|---|---|
| 3a | Clerk JWT middleware + CI/CD foundation | ✅ PR #1 merged |
| 3b | Core user data model + score simulation engine | ✅ PR #3 merged |
| 3c | Path data model + AI generation | ✅ PR #4 merged |
| 3-patch | Stabilization (3a/3b/3c debt) | ✅ Folded into 3d pre-fixes |
| 3d | Path sequencing + dependency enforcement + pre-fixes | ✅ PR #5 merged |
| 3e | Path recalculation + triggers | ✅ PR #6 merged |
| 3f-infra | Frontend infrastructure (fonts, API client, hooks, stores) | ✅ PR #7 merged |
| 3f-pages | Web integration pages (paths, simulation, Score Builder) | ✅ PR #7 merged |
| 3f-patch | Frontend + integration stabilization | ✅ PR #7 merged |
| 3g | Test hardening + guiding file updates + v0.3.0 tag | ✅ PR #8 merged |

Detailed step instructions maintained in prompt package outside the repo. See CLAUDE.md "Development Workflow" section for the process.

### Existing infrastructure Phase 3 extends (not rebuilds)

- **AI layer:** CreditAIService ABC already has `calculate_paths()` and `simulate_score_impact()` method stubs. ClaudeDisputeService pattern (tool_use, Pydantic validation, retry) reused for new implementations.
- **Compliance validator:** CROAComplianceValidator with YAML phrase lists. Phase 3 extends the prohibited phrases to cover path recommendations and score predictions ("will improve" → blocked, "may improve" → allowed).
- **Timeline UI:** Credit Builder timeline component, filled/progress/empty dots, expandable cards. Phase 3 reuses for path progress tracking.
- **Test infrastructure:** Dockerfile.test (Python 3.12), Docker Postgres integration tests, savepoint-per-test isolation, scorecard_app role for RLS tests.
- **RLS + encryption:** All patterns established. New tables follow existing conventions.
- **Version control:** GitHub repo with branch protection. Each step gets a branch (`phase-3/step-3a` etc.), merged via PR after CI passes.

### Deployment note

When deploying to Railway or any hosting provider, the `DATABASE_URL` environment variable must use the `scorecard_app` role connection string (e.g., `postgresql://scorecard_app:password@host:5432/scorecard`), NOT the `scorecard` superuser. The superuser bypasses all row-level security policies. This is a configuration setting, not a code change, but it must be verified during deployment setup.

---

## Phase 4: Diagnostic Intelligence & Product Matching (Weeks 13–16)

| Deliverable | Acceptance Criteria | Status |
|---|---|---|
| Products table + API (card criteria database) | CRUD endpoints, structured underwriting criteria per product, filtering by score/issuer/category | ✅ Step 4a |
| CreditDiagnosticService (factor breakdown engine) | 5-factor FICO breakdown from user profile, per-factor contribution estimates, CROA-safe statistical framing | ✅ Step 4b |
| Score Builder rebuild (diagnostic dashboard) | Factor breakdown cards, remediation estimates, recommended next action, replaces current gauge UI | ✅ Step 4c |
| Card Recommendations page (approval matching) | Consumes diagnostic + products data, ranked by approval odds, affiliate CTA | ✅ Step 4d |
| Notification infrastructure (Novu) | Multi-channel delivery (in-app, push, email), user preferences, path progress alerts | ✅ Step 4e |
| Outcome tracking + feedback loop | User reports approval/denial, feeds statistical outcome data for diagnostic framing | ✅ Step 4f |
| Test hardening + documentation + v0.4.0 tag | Guiding file updates, test reconciliation, phase boundary tag | ✅ Step 4g |

**Depends on:** Phase 3 complete ✅

### Step breakdown

| Step | Scope | Status |
|---|---|---|
| 4a | Products table + API: migration, model, CRUD endpoints, admin seeding | ✅ |
| 4b | CreditDiagnosticService: rule-based factor engine, statistical framing, compliance gating | ✅ |
| 4-patch | Stabilization: 4a/4b debt cleanup | ⏭️ Not needed |
| 4c | Score Builder rebuild: diagnostic dashboard frontend, factor breakdown cards | ✅ |
| 4d | Card Recommendations page: approval matching, replaces current Score Builder gauge | ✅ |
| 4e | Notification system: Novu integration, multi-channel, preference management | ✅ |
| 4f | Outcome tracking: approval/denial reporting, statistical data collection | ✅ |
| 4f-patch | Frontend outcome/notification UI | ⏭️ Deferred to Phase 5 |
| 4g | Test hardening + guiding file updates + v0.4.0 tag | ✅ |

Detailed step instructions maintained in prompt package outside the repo. See CLAUDE.md "Development Workflow" section for the process.

### Existing infrastructure Phase 4 extends (not rebuilds)

- **Score Builder components:** Hero card, factor carousel, factor gauge, approval badge — Phase 3 built the component library. Phase 4 replaces the static mock data with live diagnostic data.
- **Simulation engine:** Diagnostic tells users which action to simulate first. Simulation page unchanged.
- **Path generation + recalculation:** Diagnostic output becomes enriched context for `ClaudeCreditService.calculate_paths()`. Path engine itself unchanged.
- **Compliance validator:** Extend with `ContentType.DIAGNOSTIC_LANGUAGE` content type. Same gating pattern.
- **Celery Beat:** Already running for FCRA timers and auto-verification. Add notification scheduling.
- **React Query + Zustand:** Frontend data layer established. Add diagnostic hooks and stores.
- **Typed API client:** Add diagnostic + products + notifications namespaces.

### Phase 4 architectural notes

**Score Builder page becomes:**
- Top: Current score + target score + estimated timeline (from active path)
- Middle: Factor breakdown cards (5 FICO categories) — current impact, specific items, estimated gain. This is the diagnostic visualization.
- Bottom: Recommended next action (from active path's next available step) + "Simulate" CTA + link to full path detail

**Card approval matching (current Score Builder)** moves to a separate Card Recommendations page — consumes diagnostic data to show cards the user is likely approved for. This is the primary affiliate monetization surface.

**Products API** is a prerequisite for both the diagnostic (products reference data informs factor thresholds) and card recommendations (the catalog to match against).

### Known technical debt (entering Phase 4)

- 6 SQLite test workarounds (documented in tests/SQLITE_DEBT.md — evaluated in 3g, keeping SQLite)
- No pagination on disputes list endpoint
- No rate limiting on any endpoint
- Redis credentials still pending rotation before deployment
- Template limitation: in-app letter preview shows structured sections, DOCX/PDF downloads use flattened text
- localStorage cleanup TODO on recalculation-banner.tsx
- Deferred: vortex animations, WCAG audit (see DESIGN_SYSTEM.md)

---

## Phase 5: Deployment & Production Readiness (Weeks 17–20) — COMPLETE ✅

| Deliverable | Acceptance Criteria |
|---|---|
| Deferred frontend UI (4f-patch) | Outcome reporting UI, notification badge/bell, React Query hooks, API client extensions all functional | ✅ Step 5a |
| User onboarding flow | New users guided through credit profile entry; mock data removed from Score Builder after onboarding completes | ✅ Step 5b |
| Railway backend deployment | FastAPI + PostgreSQL 16 + Redis on Railway; `scorecard_app` role verified; Celery workers running; all 62 endpoints accessible | ✅ Step 5c |
| Vercel frontend deployment | Next.js app on Vercel; Clerk production keys (`sk_live_`); `NEXT_PUBLIC_API_BASE_URL` pointing to Railway | ✅ Step 5d |
| Production hardening | Rate limiting on all public endpoints; pagination on disputes list; security headers; path stripping | ✅ Step 5e |
| Production security checklist | All items in AUTH_SECURITY.md checklist verified green | ✅ Step 5e |
| Environment configuration | Separate dev/staging/production env configs; GitHub Actions secrets for CI/CD | ✅ Step 5d |
| Test hardening + documentation + v0.5.0 tag | Guiding file updates, deployment runbook, phase boundary tag | ✅ Step 5f |

**Completed:** Steps 5a–5f. Final state: 907 backend pass + 1 xfail + 60 integration + 167 frontend = 1,034 total tests. Tagged `v0.5.0` on GitHub.

**Depends on:** Phase 4 complete ✅

### Step breakdown

| Step | Scope | Status |
|---|---|---|
| 5a | Outcome/notification UI (deferred 4f-patch): OutcomeSheet, NotificationBadge/Dropdown, React Query hooks | ✅ |
| 5b | User onboarding: 5-slide wizard, OnboardingGuard routing, Zustand persist store | ✅ |
| 5c | Railway backend deployment: Dockerfile, health checks (DB+Redis), production startup validation | ✅ |
| 5d | Vercel frontend wiring: security fixes (affiliate URL validation, API base URL guard), env var hardening | ✅ |
| 5e | Production hardening: slowapi rate limiting (3 tiers), SecurityHeadersMiddleware, disputes pagination, letter path stripping | ✅ |
| 5f | Test hardening + deployment runbook + documentation updates + v0.5.0 tag | ✅ |

Detailed step instructions maintained in prompt package outside the repo. See CLAUDE.md "Development Workflow" section for the process.

### Why deployment before iOS

The web app has never been deployed. All development through Phases 1–4 has been local (Docker Compose). Before any mobile transition, the web app needs to be live, production-hardened, and serving real users. This validates the full stack end-to-end in a production environment, surfaces deployment-specific issues (CORS, environment config, credential management, Celery worker orchestration), and establishes the onboarding flow that removes mock data dependencies.

### Known technical debt (entering Phase 5 — resolved)

- 6 SQLite test workarounds (documented in tests/SQLITE_DEBT.md — evaluated in 4g, keeping SQLite)
- ~~No pagination on disputes list endpoint~~ → ✅ Step 5e (page/per_page query params, max 100)
- ~~No rate limiting on any endpoint~~ → ✅ Step 5e (slowapi: 60/min default, 10/min AI, 30/min admin)
- Redis credentials still pending rotation before deployment
- Template limitation: in-app letter preview shows structured sections, DOCX/PDF downloads use flattened text
- ~~localStorage cleanup TODO on recalculation-banner.tsx~~ → ✅ Step 5a (useState(false) only)
- Deferred: vortex animations, WCAG audit (see DESIGN_SYSTEM.md)
- ~~Deferred: outcome/notification frontend UI (4f-patch skipped)~~ → ✅ Step 5a
- Payment reminders stubbed (requires due_date on accounts)
- Regulatory monitoring not built (Phase 6+)

### Post-Phase 5 maintenance

| Fix | Scope | Date |
|---|---|---|
| 5-post1 | Credit report imports: PDF upload endpoint, parser pipeline, security hardening, migration 0014–0015 | 2026-03-14 |
| 5-post2 | L1–L9 bug fixes: parser logging, date regex hardening, filename sanitization, API client dedup, next/image, TransUnion bureau detection fix | 2026-03-14 |
| 5-post3 | Recommendations page fixes: encrypted email crash fix, real product seeding, Score Builder rewired from mock→API, underscore formatting cleanup, special requirements display | 2026-03-14 |
| 5-post4 | Score→recommendations wiring, onboarding multi-score + PDF upload, recommendations inline score adder, Clerk redirect fix | 2026-03-15 |

### 5-post4 — What was changed

**Score → Recommendations wiring:**
- `useCreateScore` (`use-scores.ts`) now invalidates `productKeys.recommendations()` on success — any score added from any page triggers recommendation refresh (narrowed from `productKeys.all` to avoid invalidating static product list/detail caches)
- `useUploadReport` (`use-report-import.ts`) now invalidates `productKeys.recommendations()` on success — PDF imports trigger recommendation refresh

**Onboarding multi-score + PDF upload:**
- Onboarding score slide (slide 1) redesigned: users can add multiple manual scores via "+ Add Score" button with remove capability
- PDF upload zone added to score slide — multiple PDFs can be uploaded during onboarding
- `canContinueFromScore = addedScores.length > 0 || reportResults.length > 0` — at least one score or report required
- `handleSubmit` creates all manual scores and accounts in a single `Promise.all` (scores and accounts are independent — both depend on profile, not each other)
- Confirmation slide (slide 4) shows "X manual + Y imported" summary

**Recommendations inline score adder:**
- Card Recommendations page (`/cards/recommendations`) now has a collapsible "Update Your Score" panel
- 3-column form: Score input (300–850), Scoring Model select, Bureau select
- "Save Score & Refresh" button with loading state — uses `useCreateScore` which auto-invalidates recommendations

**Clerk redirect fix:**
- `<SignIn>` and `<SignUp>` components changed from `forceRedirectUrl="/home"` to `fallbackRedirectUrl="/home"`
- `ClerkProvider` in root layout updated with `signInFallbackRedirectUrl` and `signUpFallbackRedirectUrl`
- Fix: `forceRedirectUrl` always overrode the saved redirect URL, causing all navigation to redirect to `/home` after any Clerk interaction

**CI test fix:**
- 3 onboarding tests (`page.test.tsx`) updated for multi-score flow: tests now click "+ Add Score" to populate component-local `addedScores` state before asserting Continue is enabled, checking confirmation summary, or verifying API calls on submit
- Added `setState` to mock Zustand store (needed by `handleAddManualScore` which calls `useOnboardingStore.setState()` to reset the form)
- Tests 2 and 3 use `rerender()` to switch from slide 1→4 while preserving `useState` state across re-renders

### Known technical debt (entering Phase 6)

- 6 SQLite test workarounds (documented in tests/SQLITE_DEBT.md — stable, not causing issues)
- Template limitation: in-app letter preview shows structured sections, DOCX/PDF downloads use flattened text
- Payment reminders stubbed (requires due_date on accounts model)
- Regulatory monitoring not built (changedetection.io, RSSHub planned)
- Next.js 15 upgrade deferred — running 14.2.35 (security advisories only fixed in 15.5.10+)
- Deferred: vortex animations, WCAG audit (see DESIGN_SYSTEM.md)
- Full notification list page and preferences UI not built
- Full RBAC system (currently simple ADMIN_USER_IDS allowlist)

### Deployment architecture

**Demo tier (10K users):**
- **Frontend:** Vercel (Next.js) — automatic deploys from `main` branch
- **Backend:** Railway (FastAPI) — Docker container, auto-deploy from `main`
- **Database:** Railway PostgreSQL 16 — `scorecard_app` role for application connections, `scorecard` superuser for migrations only
- **Cache/Broker:** Railway Redis 7 — Celery broker + caching layer
- **Workers:** Railway Celery worker service — same Docker image, different entrypoint
- **Critical:** `DATABASE_URL` must use `scorecard_app` role. Superuser bypasses all RLS.

### Production credential checklist

- [ ] `DATABASE_URL` → `scorecard_app` connection string (NOT superuser)
- [ ] `FIELD_ENCRYPTION_KEY` → fresh 256-bit key (not test key)
- [ ] `ADMIN_USER_IDS` → production Clerk user IDs
- [ ] Redis credentials rotated from Docker defaults
- [ ] Clerk `sk_test_` → `sk_live_` keys
- [ ] `NOVU_API_KEY` → production key
- [ ] `ANTHROPIC_API_KEY` → production key with billing
- [ ] GitHub Actions secrets configured
- [ ] TLS 1.3 enforced on all external connections

---

## Phase 6: iOS Transition (Weeks 21–28)

| Deliverable | Acceptance Criteria |
|---|---|
| Capacitor-wrapped web app → App Store (v1) | App Store review passes, all disclosures present |
| React Native development | Component mapping from web, native implementations |
| Biometric auth + APNs | Face ID/Touch ID as MFA, push notifications via APNs |
| Native React Native app (v2) | Replaces Capacitor wrapper, full feature parity |

**Depends on:** Phase 5 complete (web app live and production-hardened)

---

## Current Position

```
Phase 1: Foundation — COMPLETE ✅
  ✅ Step 1 — Next.js scaffold + Clerk auth + 2FA gate
  ⏭️ Step 2 — Componentize HTML prototype (skipped — dispute UI built in Phase 2)
  ✅ Step 3 — FastAPI backend (built during Phase 2)
  ✅ Step 4 — Core database schema with RLS (built during Phase 2)
  ✅ Step 5 — CI/CD pipeline (GitHub Actions workflows + branch protection)

Phase 2: Dispute Engine — COMPLETE ✅
  ✅ Steps 2a–2g + patches — 335 tests, clean build
  Tagged v0.2.0 on GitHub

Phase 3: Credit Building Intelligence — COMPLETE ✅
  ✅ Step 3a — Clerk JWT + CI/CD workflows
  ✅ Step 3b — User data model + score simulation (434 tests, migration 0006)
  ✅ Step 3c — Path data model + AI generation (505 tests, migration 0007)
  ✅ 3-patch — Stabilization (folded into 3d pre-fixes)
  ✅ Step 3d — Path sequencing + dependencies (531 tests, migration 0008)
  ✅ Step 3e — Path recalculation + triggers (607 tests, migration 0009)
  ✅ Step 3f-infra — Frontend infrastructure (fonts, API client, hooks, stores) — PR #7
  ✅ Step 3f-pages — Web integration pages (5 pages, 17 components, path-helpers, score-builder-data) — PR #7
  ✅ 3f-patch — Stabilization (69 frontend tests, phantom endpoint fix, Zustand persist, disclaimer) — PR #7
  ✅ Step 3g — Test hardening + documentation + v0.3.0 tag (635+1x backend, 38 integ, 74 frontend)
  Tagged v0.3.0

Phase 4: Diagnostic Intelligence & Product Matching — COMPLETE ✅
  ✅ Step 4a — Products table + API (678 backend tests, migration 0010)
  ✅ Step 4b — CreditDiagnosticService (758 backend tests, migration 0011)
  ✅ Step 4c — Diagnostic dashboard frontend (105 frontend tests, /credit-builder/diagnostic)
  ✅ Step 4d — Card Recommendations page (804 backend tests, 122 frontend tests, /cards/recommendations)
  ✅ Step 4e — Notification system (839 backend tests, migration 0012)
  ✅ Step 4f — Outcome tracking + feedback loop (872 backend tests, migration 0013)
  ⏭️ 4f-patch — Frontend outcome/notification UI (deferred to Phase 5)
  ✅ Step 4g — Test hardening + documentation + v0.4.0 tag (872+1x backend, 60 integ, 122 frontend)
  Tagged v0.4.0

Phase 5: Deployment & Production Readiness — COMPLETE ✅
  ✅ Step 5a — Outcome/notification UI (907 backend + 145 frontend tests)
  ✅ Step 5b — User onboarding flow (5-slide wizard, 167 frontend tests)
  ✅ Step 5c — Railway backend deployment (Dockerfile, health checks, startup validation)
  ✅ Step 5d — Vercel frontend wiring (security fixes, env var hardening)
  ✅ Step 5e — Production hardening (rate limiting, security headers, pagination, path stripping)
  ✅ Step 5f — Test hardening + deployment runbook + v0.5.0 tag (907+1x backend, 60 integ, 167 frontend)
  Tagged v0.5.0

Phase 6: iOS Transition
```

### Phase 5 — What was built

**Backend (scorecard-api):**
- Production Dockerfile: Python 3.12-slim, Celery worker uses same image with CMD override
- Health check: composite DB + Redis check (`GET /api/v1/health`)
- Production startup validation: blocks superuser DATABASE_URL and blank CLERK_ISSUER when `ALLOW_DEV_AUTH=false`
- Rate limiting: slowapi with 3 tiers (60/min default, 10/min AI, 30/min admin), health exempt
- SecurityHeadersMiddleware: HSTS, X-Content-Type-Options, X-Frame-Options on all responses (including 401s)
- Disputes list pagination: page/per_page query params (default 20, max 100), total count header
- Letter API path stripping: docx_path/pdf_path → has_docx/has_pdf booleans (security)
- 35 new backend tests (Steps 5c–5f), 907 total + 1 xfail

**Frontend (scorecard-web):**
- OutcomeSheet modal: post-apply outcome reporting (approved/denied/pending), conditional fields
- NotificationBadge + NotificationDropdown: bell icon with unread count, 5-item dropdown, mark-read
- ProductCard outcome status badges (approved/denied/pending pills)
- Onboarding wizard: 5-slide flow (Welcome, Score, Accounts, Goal, Confirmation), dark UI with ambient orbs
- OnboardingGuard: client routing guard wrapping protected layout
- Affiliate URL validation: HTTPS-only in `useApplyProduct()`
- `NEXT_PUBLIC_API_BASE_URL` mandatory guard (no localhost fallback)
- Security headers in next.config.mjs: X-Frame-Options, CSP, Referrer-Policy, X-Content-Type-Options
- localStorage debt removed from recalculation-banner (useState only)
- 45 new frontend tests (Steps 5a–5b), 167 total (38 test files)

**Infrastructure:**
- Railway deployment: API server + Celery worker + PostgreSQL 16 + Redis 7
- Vercel deployment: auto-deploy from main, Clerk production keys
- Deployment runbook: `docs/DEPLOYMENT.md`
- 907 backend unit tests + 1 xfail, 60 integration tests, 167 frontend tests

### Phase 4 — What was built

**Backend (scorecard-api):**
- 62 API endpoints (+20 from Phase 3's 42)
- CreditDiagnosticService: 5 pure-function FICO factor assessors, caching, staleness detection
- ApprovalMatchingService: score fallback chain, 5 criterion evaluators, special requirements (Chase 5/24), match classification
- NovuNotificationService: multi-channel delivery (in-app, push, email), graceful degradation, user preferences
- OutcomeStatsService: cross-user outcome aggregation, approval rates, data confidence recommendations
- 3 Celery tasks: send_notification, check_approval_thresholds (daily), check_payment_reminders (stub)
- 4 Alembic migrations (0010–0013), single head at 0013
- Compliance extended: DIAGNOSTIC_LANGUAGE content type (superset of simulation + guarantee rules)
- Admin guard: `get_admin_user_id()` with `ADMIN_USER_IDS` env var

**Frontend (scorecard-web):**
- 2 new pages: Diagnostic Dashboard, Card Recommendations
- 6 new components: diagnostic-header, diagnostic-factor-card, next-action-card, advertiser-disclosure, product-filter-bar, product-card
- 2 new hooks: useDiagnostic, useProductRecommendations
- 1 new store: useDiagnosticStore
- ApprovalBadge extended with "Low Match" level

**Deferred to Phase 5:**
- Outcome reporting UI components
- Notification badge/bell component
- use-outcomes.ts and use-notifications.ts React Query hooks
- API client extensions for outcomes/notifications

**Infrastructure:**
- 872 backend unit tests + 1 xfail, 60 integration tests, 122 frontend tests
- All 3 CI workflows passing

### Phase 3 — What was built

**Backend (scorecard-api):**
- 42 API endpoints (+23 from Phase 2's 19)
- Score simulation engine: rule-based per-model range estimates, multi-model divergence detection, compliance-gated explanations
- Credit path generation: 3 strategies (recommended/faster/risky), Claude AI integration, DAG validation
- Step workflow engine: 7 states, 6 transitions, dependency resolution, contingency branching, cross-path carry-over
- Path recalculation: score change (10pt) and utilization change (5pp) triggers, Celery task, diff pipeline, 24h frequency cap
- Auto-verification Celery task (every 6h) for score_check and account_update steps
- `get_authed_db()` centralized RLS dependency across all 8 routers
- `AIGenerationResult` dataclass for all AI service methods
- 9 Alembic migrations (single head at 0009)
- Compliance extended: PATH_RECOMMENDATION and SIMULATION_LANGUAGE content types

**Frontend (scorecard-web):**
- 5 pages: Path Selection, Path Detail, Step Detail, Simulation, Score Builder
- 17 credit-builder + score-builder components
- Inter + Playfair Display fonts via next/font/google
- Typed API client (23 TS interfaces, 6 namespaces), React Query hooks with key factories
- Zustand stores (path, simulation) with persist middleware
- AuthTokenProvider for authenticated API requests
- Vitest + Testing Library test framework

**Infrastructure:**
- 3 CI/CD workflows (backend-tests, frontend-build with Vitest, migration-check)
- JWT auth on all endpoints via JWTAuthMiddleware
- 635 backend unit tests + 1 xfail, 38 integration tests, 74 frontend tests
