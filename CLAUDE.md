# CLAUDE.md — Scorecard Project Instructions

Scorecard is a consumer fintech app for credit improvement: automated disputes, personalized multi-path credit building, and pre-approval matching with affiliate monetization. Target: 10K-user web app deployed on Vercel + Railway, with iOS transition planned for Phase 6.

---

## Project Structure

```
scorecard/                               ← GitHub repo root (C:/Users/micha/scorecard/)
├── CLAUDE.md                            ← You are here
├── README.md                            ← Project overview + quickstart
├── .gitignore                           ← Python, Node, env, IDE, Docker, test artifacts
├── .gitattributes                       ← Enforces LF line endings
├── docs/                                ← Specifications and reference
│   ├── ARCHITECTURE.md                  ← Stack, backend conventions, AI abstraction, deployment strategy
│   ├── AUTH_SECURITY.md                 ← Clerk config, MFA, sessions, SOC 2 readiness
│   ├── COMPLIANCE.md                    ← CROA provisions, prohibited actions, language filter
│   ├── COMPONENT_MAP.md                 ← Tool decisions: 16 dropped, 12 kept, 14 added
│   ├── CREDIT_INTELLIGENCE.md           ← Score simulation, paths, recalculation, diagnostics
│   ├── DATABASE.md                      ← PostgreSQL schema, RLS, audit logging, encryption, Alembic
│   ├── DESIGN_SYSTEM.md                 ← Design tokens, component specs, UI fidelity rules
│   ├── DISPUTE_ENGINE.md               ← Letter generation, state machine, bureau gap detection
│   ├── FEATURES.md                      ← Payment reminders, notifications, regulatory monitoring
│   ├── PHASES.md                        ← Development phases, acceptance criteria, current position
│   └── PRODUCTS.md                      ← Card/product criteria database, approval matching
├── scorecard-web/                       ← Next.js frontend (Clerk auth, dispute UI, React Query)
└── scorecard-api/                       ← FastAPI backend (dispute engine, letters, gap detection)
    └── data/                            ← Seed data files
        └── products_seed.json           ← 15 products, 5 issuers (Phase 4 prerequisite)
```

**GitHub repo:** `https://github.com/THHUnlimted/scorecard` (private)
**Current tag:** `v0.5.0` (Phase 5 complete)

## Read Before You Build

**Before every task**, read the guiding files in `docs/` relevant to that task. Do not assume context.

| If the task involves... | Read these files first |
|---|---|
| UI components, styling, animations | `docs/DESIGN_SYSTEM.md` + `docs/ARCHITECTURE.md` |
| Authentication, routes, middleware | `docs/AUTH_SECURITY.md` |
| FastAPI backend, API routes | `docs/ARCHITECTURE.md` + `docs/DATABASE.md` |
| Database schema, migrations | `docs/DATABASE.md` |
| Dispute letters, workflows, state machine | `docs/DISPUTE_ENGINE.md` + `docs/COMPLIANCE.md` |
| Score simulation, credit paths, diagnostics | `docs/CREDIT_INTELLIGENCE.md` |
| Credit diagnostic service | `docs/CREDIT_INTELLIGENCE.md` (§ 5) + `docs/COMPLIANCE.md` |
| Products API, card criteria, approval matching | `docs/PRODUCTS.md` + `docs/FEATURES.md` |
| Notifications, monitoring | `docs/FEATURES.md` |
| Tool/library selection | `docs/COMPONENT_MAP.md` |
| What to build next | `docs/PHASES.md` |

---

## Standing Rules

1. **All output goes to `scorecard-web/` or `scorecard-api/`.** No exceptions. Never leave generated files in the project root or temporary directories.
2. **The tech stack, design system, and regulatory constraints in the guiding files are non-negotiable** unless Mike explicitly changes them.
3. **Verify before declaring done.** Every step must pass its build/lint/test check. For Next.js work: `pnpm build` must pass. For FastAPI work: `pytest` must pass inside the Python 3.12 Docker container.
4. **Preserve visual fidelity.** The HTML prototype IS the spec. Componentize what exists, do not redesign.
5. **Update guiding files after every phase.** CLAUDE.md, `docs/PHASES.md`, and relevant domain files must reflect implementation decisions, discovered constraints, and lessons learned. The guiding files are the persistent memory of the project.
6. **Every error report finding that changes how future code should be written must be reflected in the relevant guiding file.** If the same issue is discovered twice, the guiding files failed.

---

## Development Workflow

### Prompt Package Paradigm

Each phase has a **prompt package** — a document containing one self-contained prompt per step. The prompt package lives **outside the repo** (e.g., `C:/Users/micha/scorecard-prompts/`) and is never committed. It is Mike's working document that evolves (v1→v2→v3) as error reports come in after each step.

**How it works:**
1. Mike opens a Claude Code session
2. Mike pastes **one step's prompt** (the content between the markdown fences for that step only)
3. Claude Code reads the `docs/` files referenced in that prompt's "Context files" section
4. Claude Code builds that step
5. Mike reviews the output, writes an error report, patches the prompt package for the next step

**Why it works this way:**
- The guiding files in `docs/` carry the persistent context (what was built, conventions, constraints)
- The prompt package carries the ephemeral step instructions (what to build next, specific pre-fixes)
- Claude Code never sees all steps at once — it gets exactly one set of unambiguous instructions
- `docs/PHASES.md` has a lightweight step table (scope only, no detailed instructions) to avoid conflicting with the prompt

**If you're a Claude Code session reading this without a step prompt:** You have everything you need in the `docs/` files to understand the project, run tests, fix bugs, and answer questions. You should NOT try to execute a full phase step without a prompt — wait for Mike to paste one.

### Error Report → Guiding File Flow

After each step's error report:
1. Mike asks: "Which guiding files need updating based on these findings?"
2. Edits are made to the relevant `docs/` files **before** writing the next step's prompt
3. The next step's prompt gains a "Pre-fix" block with numbered issues from the error report
4. This breaks the rediscovery cycle — no issue should be found twice

### Patch Step Cadence

Patch steps are scheduled after every 3 implementation steps:
- 3a → 3b → 3c → **3-patch** → 3d → 3e → 3f → **3f-patch** → 3g
- Tight scope: numbered issue list with success criteria and diagnostic fallbacks
- No new features — harden, fix, verify integration

---

## Environment Assumptions

These are known constraints and lessons from previous build steps. Follow them to avoid repeating resolved issues.

### Next.js / Clerk (Frontend)
- pnpm is the package manager (install globally if missing: `npm install -g pnpm`)
- All pages using `auth()` or `currentUser()` must use `export const dynamic = "force-dynamic"` to prevent Clerk prerender errors
- ClerkProvider in root layout is conditional — skipped during static prerender when no valid `pk_` key exists
- Real Clerk keys go in `.env.local` (gitignored). Placeholders in `.env` (committable). Template in `.env.example`
- `@clerk/nextjs` pinned to `^6.12.0` (currently installed at 6.38.2)
- `/_not-found` always statically prerenders — root layout must handle missing Clerk keys gracefully
- `NEXT_PUBLIC_API_BASE_URL` is **required** — build-time error if missing (no localhost fallback). Set in `.env.local` for dev, Vercel dashboard for production
- Affiliate URLs validated to `https://` before `window.open()` — non-HTTPS blocked in `useApplyProduct()`
- React Query v5 provider configured with staleTime: 60s, retry: 1, refetchOnWindowFocus: false
- Typed API client in `src/lib/api-client.ts` — all backend schemas have TypeScript equivalents
- In components with 50+ lines of JSX, use per-field selectors (`useStore(s => s.field)`) and `getState()` for actions. Never subscribe to the full store with `const store = useStore()`.
- Clerk `<SignIn>` / `<SignUp>` must use `fallbackRedirectUrl` (not `forceRedirectUrl`). `forceRedirectUrl` unconditionally overrides all redirects, breaking page retention on refresh/navigation.
- When wiping test user data from the database, also clear `scorecard-onboarding` from the browser's `localStorage` — the persisted `onboardingComplete: true` flag will otherwise bypass OnboardingGuard while the profile API returns 404.
- Fonts loaded via `next/font/google`: Inter (body) + Playfair Display (headings) with CSS variables
- `useReducedMotion()` hook in `src/hooks/use-reduced-motion.ts` — use for any component with animations. Do not inline `matchMedia` checks.
- `useGsapContext(ref)` hook in `src/hooks/use-gsap-context.ts` — use for any GSAP-animated component. Handles plugin registration, `gsap.context()` lifecycle, cleanup, and reduced-motion guard. Do not call `gsap.registerPlugin()` directly in components.
- Next.js 15 upgrade deferred to Phase 6 — running 14.2.35 (latest 14.x). Security advisories only fixed in 15.5.10+.
- Onboarding `goalType` is `string[]` (multi-select) stored via `toggleGoal()` in Zustand. Backend still receives `goal_type` (first selected) for backwards compat.
- **Design mode** (`src/lib/design-mode/`) is gitignored — local-only dev tool for UI iteration without Clerk/backend. Not deployed to production. To activate: (1) set `NEXT_PUBLIC_DESIGN_MODE=true` in `scorecard-web/.env.local`, (2) add the webpack alias block in `next.config.mjs` that swaps `@clerk/nextjs` and `@clerk/nextjs/server` to `./src/lib/design-mode/mock-clerk-server.ts` when the env var is set, (3) run `pnpm dev`. The webpack alias must be removed before committing — it is for local use only. The `tsconfig.json` excludes `src/lib/design-mode` so TypeScript ignores mock files during `pnpm build`.
- **Next.js 14 `params` are plain objects, not Promises.** Do NOT use `use(params)` or `params: Promise<{}>` — that's a Next.js 15 pattern. Use `const { id } = params;` directly.
- **Enum display formatting:** Use shared formatters from `src/lib/format.ts` — `formatScoringModel()` for scoring models (e.g., `fico_8` → `FICO® 8`), `formatEnumLabel()` for generic snake_case values (e.g., `cash_back` → `Cash Back`), `formatBureau()` for bureau names. Never use inline `.replace(/_/g, " ")` — always use the shared formatters.
- **API client `skipAuth`:** Only use `skipAuth: true` on truly public endpoints. Most product endpoints require JWT auth — do not set `skipAuth: true` on authenticated endpoints or the request will 401 and redirect to sign-in.
- Modal/sheet overlays must use `style={{ zIndex: 10000 }}` or higher — the glassmorphism tabbar uses `z-index: 9990` in `tabbar.module.css`. Standard Tailwind `z-50` (z-index: 50) is insufficient.
- Backend enum values for scores: `scoring_model` accepts `fico_2`, `fico_4`, `fico_5`, `fico_8`, `fico_auto_8`, `fico_bankcard_8`, `vantage_3`, `vantage_4`. `source` accepts `manual_entry`, `credit_report_import`, `monitoring_service`. `bureau` accepts `transunion`, `equifax`, `experian`. Frontend components must send these exact values, not display names.
- Do not run `pnpm build` while the dev server (`pnpm dev`) is running — they share the `.next` directory and the production build will corrupt the dev server's cache, requiring a full `rm -rf .next` and restart.

### FastAPI / Python (Backend)
- Target runtime: **Python 3.12.x** (enforced in Docker test container)
- Dev machine runs 3.14 — **do not use Python 3.13+ features** (code must run on 3.12)
- `Dockerfile.test` exists for running tests in 3.12: `docker build -f Dockerfile.test -t scorecard-test:3.12 .`
- `Dockerfile` (production) exists for Railway deployment: `python:3.12-slim`, Celery worker uses same image with CMD override
- `pip install` requires `--break-system-packages` flag
- Great Expectations 0.18.22 works on 3.12 but NOT on 3.14 (uses removed `ast.Str`)
- `pyproject.toml` has `requires-python = ">=3.12"` — upper bound enforced by Docker, not pip
- `ALLOW_DEV_AUTH=true` (default) gates startup validation — set to `false` in production to enforce DB role + issuer checks
- `pdfplumber` and `python-multipart` added in `pyproject.toml` for credit report parsing (Phase 6 preview)
- Credit report parser uses regex against pdfplumber-extracted text — format-fragile by design, treat as disposable v1. Plan ML-based extraction or bureau API integration by Phase 7.
- All `datetime.now()` calls in the codebase must use `datetime.now(tz=datetime.timezone.utc)` — naive datetimes cause mismatches with `DateTime(timezone=True)` columns

### Database Roles
- **`scorecard`** — superuser, for schema migrations and admin only. **NEVER use for application connections** (bypasses all RLS policies — this is PostgreSQL by design, cannot be overridden)
- **`scorecard_app`** — non-superuser, for all application and test connections. RLS policies apply.
- Production `DATABASE_URL` must use `scorecard_app`. If it uses `scorecard`, every user can see every other user's data.
- The RLS context (`SET LOCAL app.current_user_id`) is transaction-scoped. After `db.commit()`, it's cleared. The `after_begin` event listener in `app/database.py` automatically re-sets it.
- **`get_authed_db()`** in `app/dependencies.py` is the centralized RLS dependency — all routers use it. It combines `get_current_user_id()` + `get_db()` + `set_rls_user()` into one. Do not call `set_rls_user()` manually in endpoints.
- `set_rls_user()` is dialect-aware: no-op on SQLite, enforced on PostgreSQL.

### JWT Authentication (Implemented in Step 3a)
- `JWTAuthMiddleware` in `app/middleware/auth.py` validates Clerk JWTs at the middleware level — a forgotten decorator cannot bypass auth
- `get_current_user_id()` dependency extracts verified user_id from `request.state.user_id` (set by middleware)
- All 65 endpoints use JWT `sub` claim for user identity — `user_id` query params and `actor_id` body fields removed
- JWKS keys cached for 1 hour via `PyJWKClient(cache_jwk_set=True, lifespan=3600)`
- Tests use `MockJWKSClient` + RSA key pair in `conftest.py` — call `auth_headers_for(user_id)` in all endpoint tests
- Public paths exempt from auth: `/api/v1/health`, `/api/v1/docs`, `/api/v1/openapi.json`
- Frontend `AuthTokenProvider` component registers Clerk's `getToken()` so all API requests include `Authorization: Bearer <JWT>` automatically

### Rate Limiting
- All endpoints have a default rate limit of 60/min via slowapi
- AI endpoints (simulation, path generation, diagnostic refresh) have 10/min limit
- Admin endpoints have 30/min limit
- File upload endpoints (report import) have 5/min limit
- Health endpoint is exempt via `@limiter.exempt` decorator
- All endpoints exempt from rate limiting must use `@limiter.exempt` decorator — new public or webhook endpoints need this or they get the 60/min default
- All endpoints must have explicit rate limit decorators (`@limiter.limit()` or `@limiter.exempt`) — relying on the implicit 60/min default is not acceptable
- Rate limit middleware is in `app/middleware/rate_limit.py`

### Testing
- Unit tests: `pytest tests/ --ignore=tests/integration` (SQLite, no Docker needed)
- Integration tests: `pytest tests/integration/` (Docker Postgres + Redis required, connect as `scorecard_app`)
- Full test run in 3.12 container: `docker run --rm --network=host scorecard-test:3.12 pytest tests/ --ignore=tests/integration -v`
- Test count: 1063 backend pass + 1 xfail, 60 integration, 267 frontend (post-5-post1, 63 test files)
- Dependency overrides in tests must use `client.app` (test fixture's app instance), not `from app.main import app` (module singleton) — these are different instances
- When asserting mutation `.mutate()` call arguments in tests, use `expect.objectContaining` for the options argument — per-call `onSuccess`/`onError` callbacks are commonly added later and break strict equality assertions
- Test the initial/default state of Zustand stores in component tests, not just populated states. The `!= null` vs `!== null` distinction on optional fields is a common source of bugs when initial state is `undefined`.
- Zustand stores with `persist` middleware capture `window.localStorage` at module definition time. Component tests that transitively import a persisted store must mock the store via `vi.mock(...)` — do not import the real store. Standalone store tests use `beforeAll(async () => import(...))` to defer import after localStorage is mocked.
- `window.matchMedia` is not available in jsdom. Global mock in `src/test/setup.tsx` returns `matches: false` by default. Components using `useReducedMotion()` hook are covered automatically.
- Prefer `data-testid` attributes over Tailwind class-based selectors for test stability — utility classes are not semantic and cause false matches on nested elements.
- SQLite debt: `tests/SQLITE_DEBT.md` (6 documented workarounds)
- All endpoint tests use `auth_headers_for(user_id)` from `tests/conftest.py` for JWT auth

### CI/CD (GitHub Actions — Implemented in Step 3a)
- `.github/workflows/backend-tests.yml` — Python 3.12, Postgres 16, Redis 7; runs unit + integration tests on scorecard-api changes
- `.github/workflows/frontend-build.yml` — Node 20, pnpm 9; type check + Vitest + build on scorecard-web changes
- `.github/workflows/migration-check.yml` — Verifies single Alembic head + migrations run clean on model changes
- **Repository secrets needed:** `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY` (for frontend build)
- Path-scoped triggers: each workflow only runs when its project's files change

### General
- TypeScript strict mode is enabled and must stay enabled
- Tailwind CSS with custom theme matching design tokens in `docs/DESIGN_SYSTEM.md`
- No raw SQL in application code — use Alembic for migrations, SQLAlchemy for queries
- Every AI-generated user-facing string must pass through the compliance language filter (see `docs/COMPLIANCE.md`)
- Single error format on all API endpoints: `{"error_code": "...", "message": "...", "correlation_id": "..."}`
- Dual state machine pattern: dispute workflow uses `transitions` library (in-memory state); step workflow uses dictionary-based state machine (DB-loaded steps). Both produce append-only transition audit trails.
- `AIGenerationResult` dataclass (in `app/services/ai/claude_credit.py`): all AI service methods return this — wraps data + cost_estimate + input_tokens + output_tokens.

### Local Development Environment (Windows)
- Canonical working directory: `C:/Users/micha/scorecard/` (the git repo)
- The old `Deliverables/` directory at `~/.claude/projects/Scorecard/` is archived — do not write code there
- GitHub CLI (`gh`) installed at `C:\Program Files\GitHub CLI\gh.exe` — authenticated as `THHUnlimted`
- Line endings: `.gitattributes` enforces LF everywhere. Windows CRLF warnings are cosmetic.
- Docker Compose stack in `scorecard-api/`: PostgreSQL 16, Redis 7, Gotenberg 8
- Production frontend: `https://scorecard.credit` (Vercel)
- Production backend: `https://api-production-875f.up.railway.app` (Railway)
- Deployment runbook: `docs/DEPLOYMENT.md`
- Branch strategy: `phase-3/step-3a` through `phase-3/step-3g`, merge to `main` after CI passes
- Branch protection on `main`: require PRs, block force pushes, restrict deletions. Status checks added after Step 3a CI/CD setup.

---

## Backend Structure (As Built — Phase 5)

```
scorecard-api/
├── app/
│   ├── ai/                  # AI abstraction layer
│   │   ├── prompts/         # Versioned prompt templates (disputes/v1, simulation/v1, paths/v1)
│   │   └── services/        # CreditAIService ABC → ClaudeDisputeService, ClaudeCreditService
│   ├── models/              # SQLAlchemy models with RLS, continuum versioning
│   ├── middleware/           # Auth (JWT), correlation ID, rate limiting, security headers, error handlers
│   │   ├── auth.py           # JWTAuthMiddleware + get_current_user_id
│   │   ├── rate_limit.py     # slowapi limiter (60/min default, 10/min AI, 30/min admin)
│   │   └── security_headers.py # HSTS, X-Content-Type-Options, X-Frame-Options
│   ├── routers/             # FastAPI route modules (13 routers)
│   │   ├── products.py      # Product catalog (public + admin endpoints)
│   │   ├── diagnostic.py    # Credit diagnostic endpoints
│   │   ├── notifications.py # Notification endpoints
│   │   ├── outcomes.py      # Outcome tracking endpoints
│   │   └── report_import.py # Credit report PDF upload/list/detail
│   ├── schemas/             # Pydantic v2 request/response models
│   ├── services/            # Business logic
│   │   ├── credit_diagnostic.py  # 5-factor FICO diagnostic engine
│   │   ├── approval_matching.py  # Product recommendation scoring
│   │   ├── notification_service.py # Novu-backed notifications
│   │   ├── outcome_stats.py      # Cross-user outcome aggregation
│   │   └── report_parser/       # Credit report PDF parsing (bureau-specific, v1)
│   ├── tasks/               # Celery background tasks
│   │   └── notifications.py # send, approval thresholds, payment reminders (stub)
│   ├── dependencies.py      # get_authed_db, get_admin_user_id
│   └── database.py          # Session management, RLS context, after_begin listener
├── alembic/                 # Alembic (14 migrations, single head at 0014)
├── data/                    # Seed data (products_seed.json)
├── tests/
│   ├── integration/         # Docker Postgres tests (RLS, encryption, pipeline, E2E)
│   ├── test_*.py            # Unit tests (SQLite)
│   ├── SQLITE_DEBT.md       # 6 documented SQLite workarounds
│   └── TEST_INVENTORY.md    # Complete test reconciliation (1034 total)
├── Dockerfile.test          # Python 3.12 test container
└── pyproject.toml           # Dependencies, requires-python >= 3.12
```

### API Endpoints (65 total)
- Health: `GET /api/v1/health`
- Disputes: `GET /api/v1/disputes` (list by user)
- Workflow: `GET /disputes/{id}/state`, `POST /disputes/{id}/transition`, `GET /disputes/{id}/history`
- Letters: `POST /letters/validate`, `POST /letters/render`, `POST /letters/{id}/export-pdf`, `GET /letters/{id}`, `GET /letters/instances/{id}/letters`, `GET /letters/{id}/download/docx`, `GET /letters/{id}/download/pdf`
- Gaps: `GET /gaps`, `GET /gaps/{id}`, `POST /gaps/prefill`, `PATCH /gaps/{id}/dismiss`
- Users: `POST /users/profile` (upsert), `GET /users/profile`
- Accounts: `POST /accounts`, `GET /accounts`, `PUT /accounts/{id}`
- Scores: `POST /scores`, `GET /scores`, `GET /scores/latest`
- Simulation: `POST /simulation/estimate`, `GET /simulation/history`
- Paths: `POST /paths/generate`, `GET /paths`, `GET /paths/{id}`, `GET /paths/{id}/steps`, `PATCH /paths/{id}/steps/{stepId}`
- Step Workflow: `POST /paths/{id}/steps/{stepId}/start`, `POST .../complete`, `POST .../fail`, `GET /paths/{id}/progress`, `POST .../contingency`
- Recalculation: `GET /paths/recalculations`, `GET /paths/recalculations/{id}`, `POST /paths/recalculate`
- Products: `GET /products`, `GET /products/{id}` (public, filtered)
- Products Admin: `POST /admin/products`, `PUT /admin/products/{id}`, `DELETE /admin/products/{id}`, `POST /admin/products/seed`
- Diagnostic: `GET /diagnostic`, `GET /diagnostic/history`, `POST /diagnostic/refresh`
- Recommendations: `GET /products/recommendations`, `POST /products/{id}/apply`
- Notifications: `GET /notifications`, `GET /notifications/unread-count`, `GET /notifications/preferences`, `PUT /notifications/preferences`, `PATCH /notifications/{id}/read`
- Outcomes: `POST /outcomes`, `GET /outcomes`, `GET /outcomes/{id}`, `PATCH /outcomes/{id}`
- Report Import: `POST /reports/upload` (5/min rate limit), `GET /reports` (list), `GET /reports/{import_id}` (detail)

### AI Abstraction Methods
- `generate_dispute_letter()` — implemented in ClaudeDisputeService
- `calculate_paths()` — returns `AIGenerationResult` dataclass (data + cost_estimate + input_tokens + output_tokens)
- `explain_simulation()` — returns `AIGenerationResult` dataclass with explanation + cost/token data
- `generate_guidance()` — stub on CreditAIService ABC (Phase 4: optional natural language diagnostic summaries)

---

## Version Control & GitHub

**Repo:** `https://github.com/THHUnlimted/scorecard` (private)

**Use the `gh` CLI for all GitHub operations** — committing, pushing, creating PRs, creating branches. The GitHub MCP server's write operations failed during repo initialization (token scope issue). Read operations are untested. Until the MCP is verified, `gh` is the standard tool.

```bash
# Common operations
gh pr create --title "Step 3a: Clerk JWT + CI/CD" --body "..."
gh pr list
gh pr merge <number>
```

**Branch strategy:** One branch per step, merge to `main` via PR after CI passes.
```
main
├── phase-4/step-4a
├── phase-4/step-4b
├── ...
└── phase-4/patch
```

**Tags:** `v0.2.0` = Phase 2 complete. `v0.3.0` = Phase 3 complete. `v0.4.0` = Phase 4 complete. `v0.5.0` = Phase 5 complete (current).

**Branch protection on `main`:**
- ✅ Restrict deletions
- ✅ Require PR before merging
- ✅ Block force pushes
- ⏳ Require status checks to pass (CI workflows created in Step 3a — enable after first successful PR merge)

---

## MCP Servers

Use these when available in the session:

| Server | Use For | Status |
|---|---|---|
| **PostgreSQL** | Direct DB queries during development/debugging | ✅ Active — `crystaldba/postgres-mcp` via Docker, connects as superuser (`scorecard`). Requires Docker Compose running. |
| **Redis** | Inspect Celery broker state, queue debugging | ✅ Active — `redis-mcp-server` via uvx, `redis://localhost:6379/0` |
| **Context7** | Looking up current Next.js, Clerk, FastAPI, and library APIs instead of relying on training data | Available |
| **Agent Browser** | End-to-end testing of auth flows and UI in a real browser session | Available |
| **Sequential Thinking** | Breaking down complex multi-step tasks before executing | Available |
| ~~**GitHub**~~ | ~~Committing code, creating PRs, reading repo state~~ | **❌ Failed — use `gh` CLI instead** |

**Prefer Context7 over training data** for any API usage questions (Clerk methods, Next.js App Router patterns, FastAPI decorators). Training data may be outdated.

---

## Current Position

See `docs/PHASES.md` for full detail. Summary:

```
Phase 1: Foundation — COMPLETE
  ✅ Step 1 — Next.js scaffold + Clerk auth + 2FA gate
  ⏭️ Step 2 — Componentize HTML prototype (skipped — dispute UI built in Phase 2)
  ✅ Step 3 — FastAPI backend (built during Phase 2)
  ✅ Step 4 — Core database schema with RLS (built during Phase 2)
  ✅ Step 5 — CI/CD pipeline (GitHub Actions workflows + branch protection)

Phase 2: Dispute Engine — COMPLETE
  ✅ Steps 2a–2g + patches — 335 tests, clean build
  Tagged v0.2.0 on GitHub

Phase 3: Credit Building Intelligence — COMPLETE
  ✅ Step 3a — Clerk JWT + CI/CD workflows
  ✅ Step 3b — User data model + score simulation
  ✅ Step 3c — Path data model + AI generation
  ✅ 3-patch — Stabilization (folded into 3d pre-fixes)
  ✅ Step 3d — Path sequencing + dependencies (migration 0008)
  ✅ Step 3e — Path recalculation + triggers (migration 0009)
  ✅ Step 3f — Web integration (3f-infra + 3f-pages + 3f-patch)
  ✅ Step 3g — Test hardening + documentation + v0.3.0 tag
  Tagged v0.3.0

Phase 4: Diagnostic Intelligence & Product Matching — COMPLETE ✅
  ✅ Step 4a — Products table + API (678 tests, migration 0010)
  ✅ Step 4b — CreditDiagnosticService (758 tests, migration 0011)
  ✅ Step 4c — Diagnostic dashboard frontend (105 frontend tests)
  ✅ Step 4d — Card Recommendations page (804 backend, 122 frontend)
  ✅ Step 4e — Notification system (839 tests, migration 0012)
  ✅ Step 4f — Outcome tracking + feedback loop (872 tests, migration 0013)
  ⏭️ 4f-patch — Frontend outcome/notification UI (deferred to Phase 5)
  ✅ Step 4g — Test hardening + documentation + v0.4.0 tag
  Tagged v0.4.0

Phase 5: Deployment & Production Readiness — COMPLETE ✅
  ✅ Step 5a — Outcome/notification UI (deferred 4f-patch)
  ✅ Step 5b — User onboarding flow (5-slide wizard, routing guard)
  ✅ Step 5c Part 1 — Railway backend deployment (Dockerfile, health checks, startup validation)
  ✅ Step 5d — Vercel frontend wiring (security fixes, env var hardening)
  ✅ Step 5e — Production hardening (rate limiting, security headers, pagination, path stripping)
  ✅ Step 5f — Test hardening + deployment runbook + v0.5.0 tag (907+1x backend, 60 integ, 167 frontend)
  Tagged v0.5.0

Phase 6: iOS Transition
```
