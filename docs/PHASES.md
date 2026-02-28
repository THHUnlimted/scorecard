# Scorecard — Development Phases

> Source: Technical Specification v1.0, February 2026
> Scope: Phase timeline, deliverables, acceptance criteria, dependency chain
> Last updated: 2026-02-27 (Step 3g complete — test hardening, documentation, v0.3.0)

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

## Phase 4: Maintenance & Matching (Weeks 13–16)

| Deliverable | Acceptance Criteria |
|---|---|
| Payment reminder system | Statement close date awareness, multi-channel delivery |
| Pre-approval matching engine | Score-model-aware matching, per-product Score Builder |
| Regulatory change monitoring | Feed parsing, impact classification, human review queue |
| Notification infrastructure | In-app, push, email working via Novu |
| Performance testing | 10K concurrent user load test passes |

**Depends on:** Phase 3 complete ✅

---

## Phase 5: iOS Transition (Weeks 17–24)

| Deliverable | Acceptance Criteria |
|---|---|
| Capacitor-wrapped web app → App Store (v1) | App Store review passes, all disclosures present |
| React Native development | Component mapping from web, native implementations |
| Biometric auth + APNs | Face ID/Touch ID as MFA, push notifications via APNs |
| Native React Native app (v2) | Replaces Capacitor wrapper, full feature parity |

**Depends on:** Phase 4 complete (all features working on web)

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

Phase 4: Maintenance & Matching — NEXT
```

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

### Known technical debt (entering Phase 4)

- 6 SQLite test workarounds (documented in tests/SQLITE_DEBT.md — evaluated in 3g, keeping SQLite)
- No pagination on disputes list endpoint
- No rate limiting on any endpoint
- Redis credentials still pending rotation before deployment
- Template limitation: in-app letter preview shows structured sections, DOCX/PDF downloads use flattened text
- localStorage cleanup TODO on recalculation-banner.tsx
- Deferred: vortex animations, WCAG audit (see DESIGN_SYSTEM.md)
