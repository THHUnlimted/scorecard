# Scorecard — Architecture Reference

> Source: Technical Specification v1.0, February 2026
> Scope: Stack decisions, project structure, backend conventions, AI abstraction layer
> Last updated: 2026-03-19 (Tech Debt v1 — CORS catch-all, enum contracts, product auto-seed, Next.js 15)

---

## Technology Stack

| Layer | Technology | Rationale |
|---|---|---|
| Frontend | Next.js 15 (React 19, TypeScript strict) | Componentizes existing UI; React Native bridge for iOS |
| Backend | FastAPI (Python 3.12.x) | AI-native; async; auto-generated OpenAPI docs |
| Database | PostgreSQL 16 + Redis 7 | ACID relational integrity for credit data; caching layer |
| AI Layer | Anthropic Claude API (abstracted) | Structured output quality; swappable to self-hosted later |
| Hosting (Demo) | Vercel (frontend) + Railway (backend, DB, Redis) | Fast deploy; handles 10K users; Docker-ready for AWS |
| Hosting (Scale) | AWS ECS + RDS + ElastiCache | SOC 2 path; VPC isolation; fine-grained IAM |
| Authentication | Clerk | MFA from day one; compliance documentation |
| Version Control | GitHub (private) + `gh` CLI | Branch protection, PR workflow, tags at phase boundaries |
| iOS Transition | React Native | Phase 6: shares business logic with Next.js; 2-3 month port |

**Python version note:** Target runtime is 3.12.x. Dev machine runs 3.14. Code must not use 3.13+ features. Final test runs happen inside a Python 3.12 Docker container (`Dockerfile.test`). Great Expectations 0.18.22 works on 3.12 but not 3.14.

## Version Control

**Repo:** `https://github.com/THHUnlimted/scorecard` (private)
**Local:** `C:/Users/micha/scorecard/`
**Tool:** `gh` CLI (GitHub MCP write operations failed — `gh` is the standard for all repo operations)

**Branch strategy:** One branch per step (`phase-3/step-3a`, etc.), merged to `main` via PR. Tags at phase boundaries (`v0.2.0` = Phase 2, `v0.3.0` = Phase 3).

**Branch protection on `main`:** Restrict deletions, require PRs, block force pushes. Status checks required after CI/CD setup (Phase 3 Step 3a).

**Line endings:** `.gitattributes` enforces LF everywhere. The project runs in Docker/Linux containers — CRLF would break scripts and Dockerfiles.

## Frontend Architecture

**App Router structure.** Each major tab (Profile, Home, Auto, Cards, Loans) is a route group. Score Builder and Credit Builder are nested routes. Dispute pages under `(protected)/disputes/`. All components use TypeScript strict mode.

**Component library.** Extract every reusable UI element into a shared library with typed props: vortex cards, glassmorphism tabbar, bureau score strips, offer cards, factor gauges, progress dots, notification cards.

**State management.** Zustand for global state (user profile, active scores, dispute status). React Query v5 (TanStack Query) for all server state, caching, and background refetching. No Redux.

**Data fetching.** Typed API client (`src/lib/api-client.ts`) with all backend Pydantic schemas as TypeScript interfaces. React Query hooks in `src/hooks/use-disputes.ts` with query key factories for cache invalidation. Mutations invalidate related caches on success.

**Enum contract system (Tech Debt v1).** All API-facing enums are defined in three coordinated layers:
- **Backend models:** `(str, enum.Enum)` classes in `app/models/` (e.g. `Bureau`, `ScoringModel`, `AccountType`)
- **Backend schemas:** `@field_validator` on every Pydantic input schema calls `coerce_enum()` from `app/utils.py` — accepts enum name (`FICO_8`), value (`fico_8`), or case-insensitive variants (`Fico_8`). Validation errors return `VALIDATION_ERROR` (not per-field codes like `INVALID_BUREAU`).
- **Frontend types:** `src/lib/enums.ts` defines `as const` objects + union types for all enums. `api-client.ts` interfaces use these union types instead of `string`. Display name maps consolidated in `src/lib/format.ts`.

This replaced the previous pattern of inline `_VALID_*` sets in routers and `string`-typed frontend interfaces.

**Styling.** Tailwind CSS with custom theme matching design tokens. CSS modules or Framer Motion for complex animations (vortex pulse, iridescent tabbar glow). Existing keyframe animations port directly.

**Accessibility.** WCAG 2.1 AA from day one. ARIA labels on all interactive elements. Screen reader alternatives for score displays. Text fallbacks for color-only indicators.

## Backend Architecture

### Middleware Stack (through Tech Debt v1)

Request processing order (outermost → innermost):

1. **CORSMiddleware** — Standard CORS handling. Origins logged on startup. Must be outermost.
2. **CORSSafeExceptionMiddleware** (`app/middleware/errors.py`) — Raw ASGI middleware that catches any exception propagating from inner middleware and returns a structured JSON 500 *before* CORS headers are applied. Without this, a middleware crash produces a bare 500 that CORSMiddleware never processes, so the browser rejects it as a CORS error.
3. **CorrelationIDMiddleware** — Generates/extracts `X-Correlation-ID` header for request tracing
4. **JWTAuthMiddleware** (`app/middleware/auth.py`) — Validates Clerk JWT on all non-public paths. Extracts `sub` claim → `request.state.user_id`. Public path exemptions: `/api/v1/health`, `/api/v1/docs`, `/api/v1/openapi.json`, `/docs`, `/openapi.json`, `/redoc`
5. **SecurityHeadersMiddleware** (`app/middleware/security_headers.py`) — Adds HSTS, X-Content-Type-Options: nosniff, X-Frame-Options: DENY to all responses. Note: 401 responses from JWTAuthMiddleware also include these headers directly (because SecurityHeadersMiddleware's `call_next` never reaches the route on short-circuit).
6. **RateLimitMiddleware** (`app/middleware/rate_limit.py`) — slowapi: 60/min default, 10/min AI endpoints (simulation, path gen, diagnostic refresh), 30/min admin. Health exempt via `@limiter.exempt`. Rate limit key: JWT user_id or client IP.

**Error handling guarantee:** Every HTTP response — whether from a route, middleware exception, or validation error — is structured JSON with `error_code`, `message`, and `correlation_id`. The `CORSSafeExceptionMiddleware` + `register_exception_handlers()` combination ensures this invariant holds even when exceptions originate inside the middleware stack.

JWKS caching: `PyJWKClient(cache_jwk_set=True, lifespan=3600)` — 1-hour TTL. Keys refreshed automatically on cache miss.

`get_current_user_id()` FastAPI dependency reads from `request.state.user_id` set by the middleware. All endpoints use this — no user_id query params.

**Modular monolith.** Each feature area (disputes, credit building, approvals, monitoring) gets its own router module with dedicated service and repository layers. Easy extraction to microservices later without premature complexity.

**API versioning.** Prefix all routes with `/api/v1/`. Non-negotiable for fintech — breaking changes disrupt partner integrations and mobile clients.

**Request validation.** Pydantic v2 models for all request/response schemas. Explicit type constraints, length limits, and regex patterns on all credit data fields.

**Background tasks.** Celery with Redis broker for async operations: dispute letter generation, score recalculation, regulatory feed parsing, notification scheduling. Never block the API response cycle.

**Error handling.** All endpoints return errors in a single consistent format:
```json
{"error_code": "string", "message": "string", "correlation_id": "uuid"}
```
No endpoint may return a different error shape. The global exception handler in `app/middleware/errors.py` enforces this (`register_exception_handlers()`), and `CORSSafeExceptionMiddleware` extends the guarantee to middleware-level exceptions. Pydantic validation errors use `error_code: "VALIDATION_ERROR"` with details in `detail.errors[]`. The `_sanitize_errors()` helper ensures Pydantic v2 error dicts are always JSON-serializable (raw `ValueError` objects in `ctx.error` are converted to strings). All routers use `raise HTTPException(...)` — never direct `JSONResponse` for errors.

### Backend Structure (As Built — Phase 2)

```
scorecard-api/
├── app/
│   ├── ai/                      # AI abstraction layer
│   │   ├── prompts/             # Versioned prompt templates
│   │   │   ├── disputes/v1/    # Dispute letter prompts
│   │   │   ├── simulation/v1/  # Score simulation explanation prompts
│   │   │   └── paths/v1/       # Credit path generation prompts
│   │   └── services/            # CreditAIService ABC → ClaudeDisputeService, ClaudeCreditService
│   ├── models/                  # SQLAlchemy models (RLS, continuum versioning)
│   ├── routers/                 # FastAPI route modules
│   │   ├── health.py            # GET /api/v1/health
│   │   ├── workflow.py          # Disputes list, state, transitions, history
│   │   ├── letters.py           # Letter CRUD, validation, render, export, download
│   │   ├── gaps.py              # Gap recommendations, prefill, dismiss
│   │   ├── users.py             # User profile create/update (upsert), get
│   │   ├── accounts.py          # Credit account CRUD
│   │   ├── scores.py            # Score recording (append-only), list, latest
│   │   ├── simulation.py        # Score simulation estimate, history
│   │   ├── paths.py             # Credit path generation, list, get, step updates
│   │   ├── products.py          # ✅ Step 4a: Product catalog (public list/detail + admin CRUD/seed)
│   │   ├── diagnostic.py        # ✅ Step 4b: Credit diagnostic, history, refresh
│   │   ├── notifications.py     # ✅ Step 4e: Notification list, unread-count, preferences, mark-read
│   │   └── report_import.py     # 5-post1: Credit report PDF upload, list, detail
│   ├── schemas/                 # Pydantic v2 request/response models
│   ├── services/                # Business logic
│   │   ├── workflow.py          # State machine (transitions library, 17 states, 24 transitions)
│   │   ├── letter_service.py    # Letter generation, docxtpl, Gotenberg PDF
│   │   ├── gap_detection.py     # Cross-bureau matching, thefuzz, Great Expectations
│   │   ├── encryption.py        # AES-256-GCM EncryptionService
│   │   ├── compliance/          # CROAComplianceValidator (refactored to package)
│   │   │   ├── base.py          # ComplianceValidator ABC, ContentType enum, ComplianceResult
│   │   │   └── validator.py     # CROAComplianceValidator (YAML phrase lists, simulation_language)
│   │   ├── score_simulation.py  # Rule-based simulation engine (8 models, 6 action handlers)
│   │   ├── path_service.py     # DAG validation (Kahn's algorithm), financial constraints, step order
│   │   ├── step_workflow.py    # Step state machine (6 transitions, dependency resolution, contingency)
│   │   ├── path_generation.py # Extracted path generation logic (callable from HTTP + Celery)
│   │   ├── recalculation.py   # Change detection, path diff computation, identity matching
│   │   ├── credit_diagnostic.py # ✅ Step 4b: Factor breakdown engine (5 FICO categories)
│   │   ├── approval_matching.py # ✅ Step 4d: Product matching + approval likelihood scoring
│   │   ├── notification_service.py # ✅ Step 4e: Novu-backed notification service (graceful degradation)
│   │   ├── outcome_stats.py    # ✅ Step 4f: Cross-user outcome aggregation (approval rates, similar profiles)
│   │   ├── product_seed.py    # Tech Debt v1: Product catalog seeding (startup auto-seed + admin endpoint)
│   │   ├── report_parser/      # 5-post1: Credit report PDF parsing (bureau-specific regex, disposable v1)
│   │   │   ├── import_service.py  # Orchestration: PDF → text → parse → dedup → DB write
│   │   │   ├── base_parser.py     # ABC with shared date/dollar/last4 parsing
│   │   │   ├── equifax_parser.py  # Equifax-specific patterns
│   │   │   ├── transunion_parser.py # TransUnion-specific (char dedup)
│   │   │   ├── experian_parser.py # Experian-specific patterns
│   │   │   ├── bureau_detection.py # Regex-based bureau identification
│   │   │   ├── account_type_mapping.py # Type/status/model mapping
│   │   │   └── models.py         # ParsedAccount, ParsedScore, ParsedInquiry, ParsedReport
│   │   └── ai/
│   │       ├── base.py          # AIServiceError, CreditAIService ABC
│   │       ├── claude.py        # ClaudeDisputeService (dispute letter generation)
│   │       └── claude_credit.py # ClaudeCreditService (simulation explanations + path generation)
│   ├── dependencies.py          # get_authed_db — centralized RLS context FastAPI dependency
│   ├── utils.py                 # Shared utilities (enum_val, coerce_enum)
│   ├── tasks/                   # Celery background tasks
│   │   ├── celery_app.py        # Celery app configuration (Redis broker)
│   │   ├── step_verification.py # Auto-verification task (every 6h via Beat)
│   │   ├── path_recalculation.py # Recalculation task (triggered by score/utilization change)
│   │   └── notifications.py     # ✅ Step 4e: send, approval thresholds (daily), payment reminders (stub)
│   └── database.py              # Session management, RLS context, after_begin listener
├── migrations/                  # Alembic (15 migrations, single head at 0015)
├── data/                        # Seed data files
│   └── products_seed.json       # 15 products, 5 issuers (Phase 4 prerequisite)
├── tests/
│   ├── integration/             # Docker Postgres (RLS, encryption, E2E lifecycle)
│   ├── test_*.py                # Unit tests (SQLite)
│   ├── helpers.py               # assert_error_response() test utility
│   ├── README.md                # Mock target reference, running tests
│   ├── SQLITE_DEBT.md           # 6 documented SQLite workarounds
│   └── TEST_INVENTORY.md        # Complete test reconciliation (933 total)
├── Dockerfile.test              # Python 3.12 test container
└── pyproject.toml               # requires-python >= 3.12
```

**Dual state machine pattern.** Dispute workflow uses `transitions` library (in-memory state). Step workflow uses dictionary-based state machine (DB-loaded steps). Both produce append-only transition audit trails (`dispute_state_transitions` and `path_step_transitions`).

**`get_authed_db()` pattern.** All 8 user-scoped routers use `get_authed_db()` from `app/dependencies.py` as a single FastAPI dependency that combines `get_current_user_id()` + `get_db()` + `set_rls_user()`. Endpoints never call `set_rls_user()` directly.

**`get_admin_user_id()` guard (Step 4a).** Admin endpoints use `get_admin_user_id()` from `app/dependencies.py`. Chains to `get_current_user_id`, checks membership in `ADMIN_USER_IDS` env var (comma-separated Clerk user IDs), raises 403 if not admin. Full RBAC is Phase 6+. Products router uses `get_db()` directly (no RLS on products table — shared data).

### API Endpoints (65 total — through 5-post1)

| Group | Endpoint | Method | Added |
|---|---|---|---|
| Health | `/api/v1/health` | GET | Phase 2 |
| Disputes | `/api/v1/disputes` | GET (list by user) | Phase 2 |
| Workflow | `/api/v1/disputes/{id}/state` | GET | Phase 2 |
| | `/api/v1/disputes/{id}/transition` | POST | Phase 2 |
| | `/api/v1/disputes/{id}/history` | GET | Phase 2 |
| Letters | `/api/v1/letters/validate` | POST | Phase 2 |
| | `/api/v1/letters/render` | POST | Phase 2 |
| | `/api/v1/letters/{id}` | GET | Phase 2 |
| | `/api/v1/letters/instances/{id}/letters` | GET | Phase 2 |
| | `/api/v1/letters/{id}/export-pdf` | POST | Phase 2 |
| | `/api/v1/letters/{id}/download/docx` | GET | Phase 2 |
| | `/api/v1/letters/{id}/download/pdf` | GET | Phase 2 |
| Gaps | `/api/v1/gaps` | GET (list) | Phase 2 |
| | `/api/v1/gaps/{id}` | GET (detail) | Phase 2 |
| | `/api/v1/gaps/prefill` | POST | Phase 2 |
| | `/api/v1/gaps/{id}/dismiss` | PATCH | Phase 2 |
| Users | `/api/v1/users/profile` | POST (upsert) | Step 3b |
| | `/api/v1/users/profile` | GET | Step 3b |
| Accounts | `/api/v1/accounts` | POST (create) | Step 3b |
| | `/api/v1/accounts` | GET (list) | Step 3b |
| | `/api/v1/accounts/{id}` | PUT (update) | Step 3b |
| Scores | `/api/v1/scores` | POST (record, append-only) | Step 3b |
| | `/api/v1/scores` | GET (list) | Step 3b |
| | `/api/v1/scores/latest` | GET (latest per bureau/model) | Step 3b |
| Simulation | `/api/v1/simulation/estimate` | POST (run simulation) | Step 3b |
| | `/api/v1/simulation/history` | GET | Step 3b |
| Paths | `/api/v1/paths/generate` | POST (generate 3 paths) | Step 3c |
| | `/api/v1/paths` | GET (list, filter by status/goal) | Step 3c |
| | `/api/v1/paths/{id}` | GET (detail with steps) | Step 3c |
| | `/api/v1/paths/{id}/steps` | GET (list steps) | Step 3c |
| | `/api/v1/paths/{id}/steps/{stepId}` | PATCH (update step status) | Step 3c |
| Step Workflow | `/api/v1/paths/{id}/steps/{stepId}/start` | POST (start step) | Step 3d |
| | `/api/v1/paths/{id}/steps/{stepId}/complete` | POST (complete step) | Step 3d |
| | `/api/v1/paths/{id}/steps/{stepId}/fail` | POST (fail step + contingencies) | Step 3d |
| | `/api/v1/paths/{id}/progress` | GET (path progress summary) | Step 3d |
| | `/api/v1/paths/{id}/steps/{stepId}/contingency` | POST (apply contingency) | Step 3d |
| Recalculations | `/api/v1/paths/recalculations` | GET (list, filter by trigger/status) | Step 3e |
| | `/api/v1/paths/recalculations/{id}` | GET (detail) | Step 3e |
| | `/api/v1/paths/recalculate` | POST (manual trigger, 202) | Step 3e |
| Products | `/api/v1/products` | GET (list active, filter by issuer/category/type/min_score) | Step 4a |
| | `/api/v1/products/{id}` | GET (detail, active only) | Step 4a |
| Products Admin | `/api/v1/admin/products` | POST (create, admin only) | Step 4a |
| | `/api/v1/admin/products/{id}` | PUT (update, admin only) | Step 4a |
| | `/api/v1/admin/products/{id}` | DELETE (soft-delete, admin only) | Step 4a |
| | `/api/v1/admin/products/seed` | POST (bulk import from seed file, admin only) | Step 4a |
| Diagnostic | `/api/v1/diagnostic` | GET (current 5-factor breakdown, cached) | Step 4b |
| | `/api/v1/diagnostic/history` | GET (paginated historical diagnostics) | Step 4b |
| | `/api/v1/diagnostic/refresh` | POST (force regeneration, 1/hr rate limit) | Step 4b |
| Recommendations | `/api/v1/products/recommendations` | GET (personalized, approval matching) | Step 4d |
| | `/api/v1/products/{id}/apply` | POST (affiliate click, structured log) | Step 4d |
| Notifications | `/api/v1/notifications` | GET (list, filter by type/status, paginated) | Step 4e |
| | `/api/v1/notifications/unread-count` | GET (count non-read) | Step 4e |
| | `/api/v1/notifications/preferences` | GET (list preferences) | Step 4e |
| | `/api/v1/notifications/preferences` | PUT (bulk upsert) | Step 4e |
| | `/api/v1/notifications/{id}/read` | PATCH (mark as read) | Step 4e |
| Outcomes | `/api/v1/outcomes` | POST (report outcome, 201) | Step 4f |
| | `/api/v1/outcomes` | GET (list, paginated) | Step 4f |
| | `/api/v1/outcomes/{id}` | GET (detail) | Step 4f |
| | `/api/v1/outcomes/{id}` | PATCH (update pending outcome) | Step 4f |
| Report Import | `/api/v1/reports/upload` | POST (PDF upload, 5/min) | 5-post1 |
| | `/api/v1/reports` | GET (list imports) | 5-post1 |
| | `/api/v1/reports/{import_id}` | GET (import detail) | 5-post1 |

**Routing guard (Step 5b):** `OnboardingGuard` wraps all `(protected)` layout children. New users without a profile are redirected to `/onboarding`. Two-signal check: `useUserProfile()` API call (authoritative) + `onboardingComplete` localStorage flag (fast-path UX optimization). The guard is a client component imported into the server layout via standard Next.js composition. **Important:** When wiping user data from the database, `scorecard-onboarding` must also be cleared from `localStorage` — otherwise `onboardingComplete: true` persists and the guard skips onboarding, but the profile API returns 404 (broken state).

**Frontend hooks (through Step 5a):**

| Hook File | Hooks | Added |
|---|---|---|
| `use-disputes.ts` | useDisputes, useDisputeState, useTransitionHistory, useTransition | Phase 2 |
| `use-users.ts` | useUserProfile, useCreateProfile | Step 3f-infra |
| `use-accounts.ts` | useAccounts, useCreateAccount, useUpdateAccount | Step 3f-infra |
| `use-scores.ts` | useScores, useLatestScores, useCreateScore | Step 3f-infra (updated 5-post4: invalidates productKeys.recommendations()) |
| `use-simulation.ts` | useSimulationHistory, useRunSimulation | Step 3f-infra |
| `use-paths.ts` | usePaths, usePath, usePathProgress, useGeneratePaths, step workflow hooks | Step 3f-infra |
| `use-recalculations.ts` | useRecalculations, useRecalculation, useTriggerRecalculation | Step 3f-infra |
| `use-diagnostic.ts` | useDiagnostic, useDiagnosticHistory, useDiagnosticRefresh | Step 4c |
| `use-products.ts` | useProducts, useProduct, useProductRecommendations, useApplyProduct | Step 4c/4d |
| `use-outcomes.ts` | useOutcomes, useOutcome, useReportOutcome, useUpdateOutcome | Step 5a |
| `use-notifications.ts` | useNotifications, useUnreadCount, useMarkRead | Step 5a |
| `use-report-import.ts` | useReportImports, useReportImport, useUploadReport | 5-post1 (updated 5-post4: invalidates productKeys.recommendations()) |

**API client namespaces (through 5-post1):** `disputes`, `letters`, `gaps`, `users`, `accounts`, `scores`, `simulation`, `paths`, `recalculations`, `diagnostic`, `products`, `outcomes`, `notifications`, `reports`

**Frontend routes (through Step 5a):**

| Route | Page | Added |
|---|---|---|
| `/credit-builder/diagnostic` | Diagnostic Dashboard — 5-factor breakdown, carousel, next action CTA | Step 4c |
| `/cards/recommendations` | Card Recommendations — product list, outcome sheet, outcome badges | Step 4d/5a |
| `/credit-builder/paths` | Path Selection — 3 strategy cards | Step 3f-pages |
| `/credit-builder/paths/[pathId]` | Path Detail — progress bar, step timeline | Step 3f-pages |
| `/credit-builder/paths/[pathId]/steps/[stepId]` | Step Detail — actions, verification, contingencies | Step 3f-pages |
| `/credit-builder/simulate` | Simulation — action selector, range bars | Step 3f-pages |
| `/cards/score-builder/[productId]` | Per-product Score Builder — hero, gauge carousel | Step 3f-pages |
| `/onboarding` | Onboarding wizard — 5-slide score/accounts/goal collection | Step 5b |
| `/disputes` | Dispute list | Phase 2 |
| `/disputes/[instanceId]` | Dispute detail | Phase 2 |

## AI Abstraction Layer

All AI interactions pass through a unified service interface decoupling business logic from any model provider.

**Interface contract.** `CreditAIService` abstract class with methods:
- `generate_dispute_letter()` — ✅ Implemented (Phase 2)
- `simulate_score_impact()` — ✅ Non-abstract stub; concrete in ClaudeCreditService (Step 3b)
- `calculate_paths()` — ✅ Non-abstract stub; concrete in ClaudeCreditService (Step 3c)
- `generate_guidance()` — stub (Phase 4: optional natural language diagnostic summaries)

**Phase 4 note:** CreditDiagnosticService is rule-based and does NOT go through the AI abstraction layer for MVP. It's pure computation from account/score data + known FICO factor curves. Claude integration is optional (for generating natural language summaries) and degrades gracefully — the diagnostic produces structured data regardless.

Each method accepts structured input objects and returns structured output objects. The underlying model is a configuration choice.

**Prompt management.** All prompts stored as versioned templates in `app/ai/prompts/`, not inline. Each prompt has a version number. Prompt changes go through code review.

**Output validation.** Every AI response validated against a Pydantic schema before use. Catch malformed JSON, hallucinated field names, out-of-range values. Retry with context on failure (retry includes the error message so the model can self-correct).

**Structured output.** Claude API `tool_use` feature used for structured output — more reliable than asking for JSON in the response body. The model calls a "tool" whose input schema matches the desired Pydantic model.

**Cost tracking.** Log token usage per request per feature. Informs economic viability at scale and identifies prompt optimization targets.

## Deployment Strategy (Phase 5)

**Demo tier (10K users).** Vercel (frontend) + Railway (backend, DB, Redis, Celery workers). Docker-ready for AWS migration when scaling beyond demo.

**Vercel.** Next.js app with automatic deploys from `main`. Project `scorecard` under team `scorecard1`, root directory `scorecard-web`. Production URL: `https://scorecard.credit`. Environment variables: `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY`, `CLERK_SECRET_KEY`, `NEXT_PUBLIC_API_BASE_URL` (pointing to Railway backend). Clerk production keys (`sk_live_`, `pk_live_`). Node.js 20.x. Ignored build step: `git diff --quiet HEAD^ HEAD -- scorecard-web/` (skips API-only changes). GitHub repo connected for auto-deploy.

**`NEXT_PUBLIC_API_BASE_URL` is mandatory** — no localhost fallback. The API client (`src/lib/api-client.ts`) throws at module load if the env var is missing. This prevents credential exfiltration: without this guard, a missing env var in production would silently send Clerk JWTs to `localhost`. Set in `.env.local` for dev, in Vercel dashboard for production.

**Affiliate URL validation.** `useApplyProduct()` in `src/hooks/use-products.ts` validates that affiliate URLs use `https://` before calling `window.open()`. Non-HTTPS or malformed URLs are blocked and logged to console. This prevents open-redirect/phishing if hostile product URLs enter the database.

**Railway production URL:** `https://api-production-875f.up.railway.app`

**Railway.** FastAPI backend as Docker container (`scorecard-api/Dockerfile`). Separate services for: API server, Celery worker (same image, CMD override: `celery -A app.tasks.celery_app worker --loglevel=info --beat --concurrency=2`), PostgreSQL 16, Redis 7. `DATABASE_URL` must use `scorecard_app` role — superuser bypasses all RLS. Celery worker requires `C_FORCE_ROOT=true` (Railway runs as root). See `docs/DEPLOYMENT.md` for full setup.

**Product auto-seed.** On startup, if the products table is empty, `seed_products()` from `app/services/product_seed.py` loads `data/products_seed.json` (15 products). Non-fatal — failure is logged but doesn't prevent startup. The admin endpoint `POST /api/v1/admin/products/seed?force=true` can force a re-seed at any time.

**Production startup validation.** `_validate_production_config()` in `app/main.py` runs on lifespan startup. When `ALLOW_DEV_AUTH=false`: raises `RuntimeError` if `DATABASE_URL` uses superuser role or `CLERK_ISSUER` is blank. When `ALLOW_DEV_AUTH=true` (local dev default): logs warnings instead.

**Health check.** `GET /api/v1/health` now checks DB (`SELECT 1`) and Redis (`PING`) connectivity. Returns `status: "healthy"` if both pass, `"degraded"` otherwise. Always returns 200 (standard composite health pattern). Response includes `db: bool` and `redis: bool` fields.

**Production hardening.** Rate limiting on all public-facing endpoints via slowapi: 60/min default, 10/min AI endpoints, health exempt. Pagination on disputes list endpoint (page/per_page query params, max 100). Security headers middleware: HSTS, X-Content-Type-Options, X-Frame-Options on all responses. Redis credentials rotated from Docker defaults. Fresh `FIELD_ENCRYPTION_KEY` (not the test key). `ADMIN_USER_IDS` set to production Clerk user IDs.

**Environment separation.** Dev (local Docker Compose), staging (Railway preview), production (Railway main). GitHub Actions CI/CD with repository secrets for each environment.

**API contract as bridge.** FastAPI backend serves web and mobile identically. OpenAPI spec becomes the contract React Native codes against in Phase 6. No backend changes for iOS launch.

**Business logic in the API, not the frontend.** Score simulation, path generation, dispute workflows, compliance validation — all backend. Frontend is a rendering layer. This is critical for the Phase 6 iOS transition — all business logic is already server-side.

### File Upload Endpoints (Post-5-post1)

- Validate file content by **magic bytes**, not `Content-Type` header (client-controlled and untrustworthy). For PDFs, check `%PDF-` at byte offset 0.
- Read uploaded files in chunks or set ASGI body size limits to prevent memory exhaustion from oversized uploads. Never `await file.read()` the entire file before checking size.
- PDF uploads must check page count (limit: 200 pages) and apply extraction timeout (30s) to defend against PDF bombs.
- All error messages returned to clients must be generic — log full exception details server-side only. Never include `type(e).__name__` or `str(e)` in client-facing error responses.
- File upload endpoints must use explicit `@limiter.limit()` decorators (e.g., `5/minute` for uploads). Associated GET endpoints need explicit decorators too — either `@limiter.limit()` or `@limiter.exempt`.
- **Filename sanitization:** Always `os.path.basename()` and truncate to 255 chars before DB storage. Never trust client-supplied filenames.
- **Parser error logging:** All bureau parsers log `logger.warning("Skipping unparseable account section", exc_info=True)` instead of silent `except Exception: continue`. Enables debugging when accounts are silently dropped.
- **Bureau detection patterns:** Must be tested against real PDF text extraction, not synthetic strings. TransUnion reports from annualcreditreport.com use `"Personal Credit Report for:"` header and `"provided to TransUnion"` prose — not `transunion.com` or `Trans Union LLC`.
- **Payment history extraction pitfalls:** Bureau reports embed symbol legends, footnotes, and metadata tables adjacent to payment history grids. The Equifax legend ("Paid on Time 30 30 Days Past Due 60 60 Days Past Due …") appears on the line immediately after the last year row — year-line regexes must use `[ \t]+` (not `\s+`) to avoid crossing newlines into legend text. The `extract_payment_symbols()` function in `account_type_mapping.py` strips date patterns and dollar amounts before searching for late-payment indicators; all bureau parsers must use it instead of raw `re.findall`. Stop markers for section truncation must be case-insensitive.
- **TransUnion section splitting:** All-caps field values like `CREDIT CARD` and `STUDENT LOAN` appear inside account blocks and collide with the creditor-name detection heuristic. The account number regex must accept alphanumeric characters (`[0-9A-Za-z*]+\*+[0-9A-Za-z*]*`) and the alternate section-split pattern must limit the gap between the creditor name and "Account Information" to at most 2 lines.
- **Same-bureau re-import semantics:** `_update_account()` in `import_service.py` replaces late payment counts when the incoming report is from the same bureau as the existing record (enabling parser-fix corrections), but uses `max()` for cross-bureau merges. The most recently uploaded report from a given bureau is treated as authoritative.
- **Cross-bureau creditor aliases:** `_CREDITOR_ALIASES` in `normalization.py` maps known servicer name variations (e.g., MOHELA → Missouri Higher Education Loan, WFBNA → Wells Fargo Card Serv) to canonical names. This table requires manual maintenance as new variations are encountered.

## Public Route Group

The `(public)` route group serves unauthenticated pages without the protected layout (no tabbar, header, or OnboardingGuard). Routes:

- `/` — Landing page (server component, `force-dynamic`, redirects authenticated users to `/home`, renders `<LandingPage />` client component)

The landing page uses GSAP 3 (`gsap` package) for scroll-triggered animations. All animated components use the `useGsapContext(ref, setup, onReducedMotion?)` hook from `src/hooks/use-gsap-context.ts`, which manages `gsap.context()` lifecycle, `ScrollTrigger` registration, cleanup, and `prefers-reduced-motion` guard via the `useReducedMotion()` hook. Components do not call `gsap.registerPlugin()` directly.

## iOS Transition Strategy (Phase 6)

**Component mapping.** Maintain a correspondence map between React (web) and React Native (iOS). Same prop interfaces, native implementations for glassmorphism tabbar, vortex cards, and gauges.

**Phased rollout.** v1: Capacitor wrapper around web app → App Store immediately. v2: Native React Native replaces wrapper.

**iOS-specific:** Apple App Store scrutiny on financial apps (all disclosures, terms, privacy links required). APNs integration for push notifications via backend provider abstraction. Face ID/Touch ID as MFA factors via Clerk.
