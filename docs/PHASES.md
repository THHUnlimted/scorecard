# Scorecard — Development Phases

> Source: Technical Specification v1.0, February 2026
> Scope: Phase timeline, deliverables, acceptance criteria, dependency chain
> Last updated: 2026-02-25 (post-repo initialization — GitHub live, v0.2.0 tagged, Clerk keys rotated)

---

## Phase 1: Foundation (Weeks 1–4)

| Deliverable | Acceptance Criteria | Status |
|---|---|---|
| Next.js project with TypeScript strict + Tailwind | `pnpm build` passes, strict mode enabled | ✅ Step 1 |
| Componentize HTML prototype into React | All design tokens preserved, visual fidelity verified against prototype | ⏭️ Skipped — Phase 2 built dispute UI directly |
| FastAPI backend with PostgreSQL + Redis on Railway | Health check endpoint responds, DB migrations run | ✅ Built during Phase 2 |
| Clerk authentication (email + MFA) | Sign-in/sign-up flow works, 2FA gate enforced, middleware protects routes | ✅ Step 1 (frontend), backend JWT verification deferred to Phase 3 |
| Core database schema | users, accounts, tradelines, scores tables with RLS enabled | ✅ Built during Phase 2 (dispute tables, not yet users/accounts/tradelines/scores) |
| CI/CD pipeline | Automated tests + linting run on every PR | ⏳ GitHub repo live — CI/CD workflows pending (Phase 3 Step 3a) |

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
- Design tokens configured in Tailwind (fonts not loaded — deferred to componentization)

### Phase 2 critical items for Phase 3

1. **Clerk JWT verification on FastAPI** — backend does NOT verify tokens. User identity comes from query parameters, which any client can fabricate. Two xfail tests in tests/test_auth_gap.py track this. Non-negotiable before any real user data.
2. **Deploy with `scorecard_app` database role** — the `scorecard` role is a superuser that bypasses ALL RLS. Production DATABASE_URL must use `scorecard_app`. One-line config, catastrophic if missed.
3. ~~**GitHub repo + CI/CD**~~ — ✅ Repo live at `github.com/molatunji3/scorecard` (private), tagged `v0.2.0`. Branch protection enabled (PRs required, force push blocked). **CI/CD workflows still needed** — addressed in Step 3a.

### Known technical debt

- 6 SQLite test workarounds documented in tests/SQLITE_DEBT.md
- Template limitation: in-app letter preview shows structured sections, DOCX/PDF downloads use flattened text
- Fonts (Playfair Display, Inter) referenced in Tailwind config but not loaded — deferred to componentization step
- No pagination on disputes list endpoint
- No rate limiting on any endpoint
- Clerk test keys rotated ✅. Redis credentials still pending rotation before deployment.

---

## Phase 3: Credit Building Intelligence (Weeks 9–12)

| Deliverable | Acceptance Criteria |
|---|---|
| Clerk JWT middleware + CI/CD setup | xfail auth tests pass, GitHub Actions runs tests on push |
| Score simulation engine (rule-based) | Per-model range estimates with confidence indicators and disclaimers |
| Path generation engine (Recommended/Faster/Risky) | Three distinct strategies generated per user profile |
| Path progress tracking + step sequencing | Timeline UI works, dependencies enforced, branching on failure |
| CROA compliance extended to paths + simulation | Existing compliance validator covers all AI-generated path/score content |
| Path recalculation triggers | Material changes detected, diff-based UI updates |

**Depends on:** Phase 2 complete ✅

### Proposed step breakdown

| Step | Scope | Key outputs |
|---|---|---|
| 3a | Clerk JWT middleware + CI/CD foundation | JWT verification middleware, xfail tests start passing, GitHub Actions workflows (pytest 3.12, pnpm build, alembic heads), enable "Require status checks" on main |
| 3b | Score simulation engine (rule-based) | `simulate_score_impact()` on CreditAIService, utilization curves, inquiry decay, account age heuristics, range output with confidence, mandatory disclaimers |
| 3c | Path data model + AI generation | `calculate_paths()` on CreditAIService, paths/path_steps/step_dependencies tables, three distinct path objects per profile, Pydantic validation |
| 3d | Path sequencing engine + dependency enforcement | Dependency chain enforcement, branching on failure, step verification (auto + manual), contingency paths |
| 3e | Path recalculation + triggers | Celery tasks on material changes (score ≥10pts, utilization ≥5pp, new account, dispute resolved), diff output, 24hr frequency cap |
| 3f | Web integration for paths + simulation | Path selection UI, progress tracking pages, simulation interface, Score Builder carousel, extends Credit Builder timeline |
| 3g | Test hardening + Phase 3 integration verification | Docker 3.12 container, compliance coverage for paths/simulation, integration tests, patch step if needed |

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

**Depends on:** Phase 3 complete (paths, simulation, compliance)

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
Phase 1: Foundation
  ✅ Step 1 — Next.js scaffold + Clerk auth + 2FA gate
  ⏭️ Step 2 — Componentize HTML prototype (skipped — dispute UI built in Phase 2)
  ✅ Step 3 — FastAPI backend (built during Phase 2)
  ✅ Step 4 — Core database schema with RLS (built during Phase 2)
  ⏳ Step 5 — CI/CD pipeline (GitHub repo live + branch protection, workflows pending Step 3a)

Phase 2: Dispute Engine — COMPLETE ✅
  ✅ Steps 2a–2g + patches — 335 tests, clean build
  Tagged v0.2.0 on GitHub

Phase 3: Credit Building Intelligence — NEXT
  ⬜ Step 3a — Clerk JWT + CI/CD workflows
  ⬜ Step 3b — Score simulation engine
  ⬜ Step 3c — Path data model + AI generation
  ⬜ Step 3d — Path sequencing + dependencies
  ⬜ Step 3e — Path recalculation + triggers
  ⬜ Step 3f — Web integration
  ⬜ Step 3g — Test hardening + integration verification
```
