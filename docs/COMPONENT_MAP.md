# Scorecard — Component Map (Tool Decisions)

> Source: Open Source Component Map Review, February 2026
> Scope: Consolidated tool decisions — what to use, what to drop, what to add
> Last updated: 2026-03-10 (Step 5h — Tier 1 Frontend Fixes)

---

## Summary: 17 Dropped · 12 Retained · 16 Added

---

## Master Decision Table

| Component | Tool | Action | Reason | Status |
|---|---|---|---|---|
| **Dispute Letters** | docassemble | DROP | Full framework, redundant with FastAPI + Next.js | — |
| | docxtpl | KEEP | Right-weight Python docx templating | ✅ In use |
| | WeasyPrint | DROP | Painful system deps for Docker containers | — |
| | Gotenberg | ADD | Containerized doc conversion, zero dep headaches | ✅ In use (Docker) |
| | python-docx | ADD | Granular document control alongside docxtpl | ✅ In use |
| | CFPB letter templates | ADD | Basis for template structure | ✅ Referenced |
| **Dispute Workflow** | Temporal | DROP | Enterprise scale, wrong for 10K users | — |
| | XState | KEEP | State machine visualization | ⬜ Not yet used |
| | transitions (Python) | KEEP | Backend state machine, source of truth | ✅ In use (17 states, 24 transitions) |
| | sqlalchemy-continuum | KEEP | Model versioning, tracks all changes | ✅ In use |
| | pgAudit | KEEP | Database-level audit logging | ⬜ Not yet configured |
| **Bureau Gaps** | DataComPy | DROP | Dev tool, not production comparison | — |
| | data-diff | DROP | Compares DB tables, not credit data | — |
| | Great Expectations | KEEP | Data quality expectation suites | ✅ In use (3.12 only, manual fallback on 3.14) |
| | moov-io/metro2 | KEEP | Metro 2 format reference | ⬜ Reference only |
| | thefuzz | ADD | Fuzzy creditor name matching | ✅ In use (threshold 85) |
| | pandas | ADD | Structured comparison with domain rules | ⬜ Not yet needed |
| **Score Simulation** | scorecardpy | DROP | Lender risk scoring, wrong problem | — |
| | OptBinning | DROP | Lender risk scoring, wrong problem | — |
| | SHAP | KEEP | Explainability for predictions | ⬜ Phase 6+ (rule-based approach used instead) |
| | scikit-learn | KEEP | For later regression model | ⬜ Phase 6+ |
| | LightGBM/XGBoost | ADD | Nonlinear feature interactions | ⬜ Phase 6+ |
| | FICO factor research | ADD | Rule-based foundation for demo phase | ✅ In use (Phase 3 simulation engine) |
| **Credit Paths** | OPA | DROP | K8s admission control, not business rules | — |
| | Cerbos | DROP | Authorization engine, wrong category | — |
| | OpenFisca | DROP | Heavy rules-as-code, overkill | — |
| | json-rules-engine | KEEP | Pattern reference for rules-as-data | ⬜ Reference only |
| | durable-rules | DROP | Not used — Python dict state machine + DAG validation chosen instead | — |
| | Pydantic + YAML | ADD | Rules as versioned config with pytest | ✅ In use (compliance YAML) |
| **Progress Tracking** | Habitica | DROP | Too large, domain mismatch | — |
| | Temporal | DROP | Still overkill | — |
| | XState | KEEP | Step sequence visualization | ⬜ Phase 4+ |
| | Celery Beat | ADD | Scheduled checks, reminders, streaks | ✅ In use (FCRA timers + auto-verification) |
| | Task dependency patterns | ADD | Study Linear/Todoist models | ✅ Applied (DAG validation, Kahn's algorithm) |
| **CROA Guardrails** | OPA | DROP | Wrong tool for compliance rules | — |
| | OWASP ASVS | KEEP | Security verification standard | ⬜ Checklist reference |
| | OWASP Cheat Sheets | KEEP | Security implementation patterns | ⬜ Reference |
| | Pydantic + pytest | ADD | Custom compliance test suite | ✅ In use |
| **Recalculation** | Temporal | DROP | Third appearance, same verdict | — |
| | Prefect | KEEP | Pattern reference for idempotent tasks | ⬜ Reference only |
| | Celery | ADD | Already in stack, trigger via events | ✅ In use (gap detection) |
| **Reminders** | Novu | KEEP | Multi-channel notification platform | ⬜ Phase 4 |
| | APScheduler | DROP | Redundant with Celery Beat | — |
| | ntfy | DROP | Redundant with Novu | — |
| | Celery Beat | KEEP | Recurring reminder jobs | ✅ In use (FCRA timers) |
| **Pre-Approval** | SuiteCRM | DROP | CRM, wrong abstraction | — |
| | Frappe CRM | DROP | CRM, same mismatch | — |
| | PostgreSQL matching | ADD | SQL queries with scoring logic | ⬜ Phase 4 |
| | Credit Karma/NerdWallet | ADD | Study public patterns for data model | ⬜ Reference only |
| | Meilisearch | ADD | Faceted search if catalog grows | ⬜ Phase 4 (if needed) |
| **Regulatory** | changedetection.io | KEEP | Web page change monitoring | ⬜ Phase 4 |
| | RSSHub | KEEP | Unified RSS feeds | ⬜ Phase 4 |
| | CFPB data API | ADD | Structured federal regulatory data | ⬜ Phase 4 |
| **Version Control** | GitHub MCP | DROP | Write operations failed (token scope issue) — unreliable | ❌ Failed |
| | `gh` CLI | ADD | All GitHub operations: commits, PRs, branches, tags | ✅ In use |
| | GitHub Actions | ADD | CI/CD — pytest in 3.12, pnpm build, alembic heads | ✅ In use (3 workflows) |

---

## Retained Stack (What You're Actually Using)

### Active (Phase 2)
**Python backend:** transitions, docxtpl, python-docx, Great Expectations (3.12 only), thefuzz, Pydantic, Celery/Beat, sqlalchemy-continuum

**Infrastructure:** Gotenberg (Docker), Redis (Celery broker), PostgreSQL 16 (Docker)

**Frontend:** React Query v5, Clerk

**DevOps:** `gh` CLI (GitHub operations), Docker Compose (Postgres + Redis + Gotenberg), Dockerfile.test (Python 3.12)

### Built (Phase 3) ✅
**Python backend:** Celery Beat (auto-verification scheduling), Pydantic + YAML (compliance validation), rule-based simulation engine (FICO factor research applied)

**DevOps:** GitHub Actions (3 CI/CD workflows: backend-tests, frontend-build, migration-check)

**Frontend:** Vitest + @testing-library/react (component testing), Zustand (state management with persist)

**Clarification:** durable-rules was **not used** — the path engine uses Python + dictionary-based state machine + DAG validation (Kahn's algorithm). SHAP was deferred — simulation engine uses rule-based approach instead.

### Built (Step 4a–4c) ✅
**Python backend:** Products table + admin API (Step 4a), CreditDiagnosticService with 5 FICO assessors + caching + staleness detection (Step 4b)

**Frontend (Step 4c):**
- `src/components/diagnostic/` — 3 new components: `diagnostic-header.tsx`, `diagnostic-factor-card.tsx`, `next-action-card.tsx`
- `src/hooks/use-diagnostic.ts` — React Query hooks with 422→mock fallback
- `src/hooks/use-products.ts` — React Query hooks for products API
- `src/stores/use-diagnostic-store.ts` — Zustand store (no persist)
- `src/lib/diagnostic-data.mock.ts` — Mock 5-factor report
- `src/lib/score-builder-data.mock.ts` — Renamed from `score-builder-data.ts`
- `src/lib/api-client.ts` — 10 new interfaces, 2 new API namespaces (diagnostic, products)
- Dashboard page at `/credit-builder/diagnostic`
- Navigation: Diagnostic | Paths | Simulate

### Built (Step 4d) ✅
**Python backend:** ApprovalMatchingService (`app/services/approval_matching.py`) — pure-function approval matching with score fallback chain, 5 criterion evaluators, special requirements, 46 backend tests

**Frontend (Step 4d):**
- `src/components/recommendations/` — 3 new components: `advertiser-disclosure.tsx`, `product-filter-bar.tsx`, `product-card.tsx`
- `src/hooks/use-products.ts` — extended with `useProductRecommendations()`, `useApplyProduct()`
- `src/lib/api-client.ts` — 6 new interfaces, 2 new API methods (recommendations, apply)
- `src/components/score-builder/approval-badge.tsx` — added "Low Match" level
- Recommendations page at `/cards/recommendations`
- 17 new frontend tests (3 advertiser-disclosure, 4 product-filter-bar, 5 product-card, 5 page)

### Built (Step 5a) ✅
**Frontend (Step 5a):**
- `src/components/recommendations/outcome-sheet.tsx` — Post-apply modal: 3 outcome buttons, conditional fields, mutation submit
- `src/components/notifications/notification-badge.tsx` — Bell icon with red unread dot (9+ cap), click-outside dropdown toggle
- `src/components/notifications/notification-dropdown.tsx` — 5-item notification list, timeAgo, mark-read, unread blue dot
- `src/hooks/use-outcomes.ts` — React Query hooks for outcomes CRUD (list, detail, report, update)
- `src/hooks/use-notifications.ts` — React Query hooks for notifications (list, unread count, mark read)
- `src/lib/format.ts` — Extended with `timeAgo()` shared utility
- `src/lib/api-client.ts` — 8 new interfaces + 2 API namespaces (outcomes, notifications)
- `src/components/recommendations/product-card.tsx` — Extended with outcome status pill badge
- `src/app/(protected)/credit-builder/layout.tsx` — Now client component with NotificationBadge in nav

### Built (Step 5b) ✅
**Frontend (Step 5b):**
- `src/lib/score-sources.ts` — Constants: `SCORE_SOURCES` (6 entries), `SCORING_MODELS` (6), `BUREAUS` (3), `GOAL_TYPES` (3), `ACCOUNT_TYPES` (8)
- `src/stores/use-onboarding-store.ts` — Zustand persist store (partialize: only `onboardingComplete`), `setScoreSource` auto-populates model/bureau
- `src/components/onboarding/onboarding-guard.tsx` — Client routing guard: profile API check + localStorage flag, `useEffect` redirect
- `src/app/(protected)/onboarding/page.tsx` — 5-slide wizard: Welcome, Score, Accounts, Goal, Confirmation. Dark UI (`bg-[#04040E]`), ambient orbs, frosted glass inputs
- `src/app/(protected)/layout.tsx` — Modified: wrapped children in `<OnboardingGuard>`
- `src/lib/diagnostic-data.mock.ts` — Modified: shortened disclaimer text
- `src/components/diagnostic/diagnostic-header.tsx` — Modified: uses `MOCK_DATA_DISCLAIMER` constant

### Built (Step 5c–5e) ✅
**Python backend:** slowapi rate limiting (3 tiers: 60/min default, 10/min AI, 30/min admin), SecurityHeadersMiddleware (HSTS, X-Content-Type-Options, X-Frame-Options), production startup validation

**Infrastructure:** Railway deployment (API server + Celery worker + PostgreSQL 16 + Redis 7), Vercel deployment (Next.js auto-deploy from main)

**Frontend (Step 5b):**
- `src/components/onboarding/onboarding-guard.tsx` — Client routing guard
- `src/app/(protected)/onboarding/page.tsx` — 5-slide wizard

### Built (Step 5h — Tier 1 Frontend Fixes) ✅
**Frontend (Step 5h):**
- `src/lib/score-source-details.ts` — 6 score source entries with URLs, types, bureaus, free/paid
- `src/app/(protected)/scores/sources/page.tsx` — Score sources page with FICO 8 recommendation callout
- `src/lib/bureau-resources.ts` — 3 bureau dispute portals + `getBureauResource()` lookup
- `src/components/disputes/filing-resources.tsx` — Collapsible filing resources section (3 bureau cards)
- `src/components/disputes/how-to-file-card.tsx` — Per-dispute 3-step filing instructions with bureau portal link
- `src/lib/notification-helpers.ts` — `groupByDate()`, `getNotificationTypeColor()`, `getNotificationTypeLabel()`
- `src/components/notifications/notification-item.tsx` — Notification row with type icon circle + unread dot
- `src/components/notifications/notification-skeleton.tsx` — 4-row pulsing loading skeleton
- `src/components/notifications/preference-toggle.tsx` — Accessible toggle switch (`role="switch"`, `aria-checked`)
- `src/app/(protected)/notifications/page.tsx` — Full notifications page: tab pills, date-grouped sections, load more
- `src/app/(protected)/notifications/preferences/page.tsx` — Notification preferences: type toggles + channel toggles with optimistic updates
- `src/hooks/use-notifications.ts` — Extended with `useNotificationPreferences()`, `useUpdatePreferences()` (optimistic)
- `src/lib/api-client.ts` — Extended with 3 preference types + 2 API methods (`getPreferences`, `updatePreferences`)
- `src/components/notifications/notification-dropdown.tsx` — Extended with "View All Notifications" footer link
- `src/app/(protected)/credit-builder/layout.tsx` — Added "Sources" nav link
- `src/app/(protected)/onboarding/page.tsx` — Added "Where do I find my score?" link
- `src/app/(protected)/disputes/page.tsx` — Added `<FilingResources />` section
- `src/app/(protected)/disputes/[instanceId]/page.tsx` — Added `<HowToFileCard />` after letter review
- 34 new frontend tests (8 test files), 203 total frontend tests (46 test files)

### Built (Step 5i-tabbar) ✅
**Frontend (Step 5i-tabbar):**
- `src/components/navigation/glassmorphism-tabbar.tsx` — Floating glass tab bar: 66px, blur(28px), iridescent glow, 5 tabs (Profile/Home/Auto/Cards/Loans)
- `src/components/navigation/app-header.tsx` — Sticky header: blur(20px), dynamic title by route, NotificationBadge
- `src/components/ui/vortex-card.tsx` — 4 gradient variants (blue/amber/purple/navy), fractal noise overlay, pulse animation
- `src/styles/tabbar.module.css` — Glass tabbar + iridescent glow keyframes
- `src/styles/vortex.module.css` — Vortex card gradients + vpulse keyframes
- `src/app/(protected)/profile/page.tsx` — Placeholder page
- `src/app/(protected)/auto/page.tsx` — Placeholder page
- `src/app/(protected)/loans/page.tsx` — Placeholder page
- `src/app/(protected)/layout.tsx` — Modified: AppHeader + pb-24 wrapper + GlassmorphismTabbar inside OnboardingGuard
- `src/app/(protected)/credit-builder/layout.tsx` — Stripped: breadcrumb nav + NotificationBadge removed (now in AppHeader)
- 14 new frontend tests (3 test files), 217 total frontend tests (49 test files)

### Built (Step 5j-profile)
**Frontend (Step 5j-profile):**
- `src/components/profile/credit-builder-summary.tsx` — Active disputes + path steps, 3-dot progress, chevron nav
- `src/components/profile/diagnostic-vortex.tsx` — VortexCard blue, score→potential arrow, click to diagnostic
- `src/components/profile/credit-factors-section.tsx` — 5 CreditFactorRow, status→grade + weight→impact mapping
- `src/components/profile/utilization-section.tsx` — Overall + per-card UtilizationMeter, expert tip
- `src/components/profile/recent-alerts-section.tsx` — 3 most recent notifications, icon color mapping
- `src/app/(protected)/profile/page.tsx` — Replaced placeholder, 6 hooks → 5 section components
- 8 new tests (6 files), 237 total frontend tests (58 files)

### Built (Step 5j-home)
**Frontend (Step 5j-home):**
- `src/components/home/action-cards.tsx` — 4 VortexCards: Score Boost (blue), Risk Reduction (amber), Identity Protection (purple), Upcoming Payment (navy)
- `src/components/home/credit-manager-chips.tsx` — Horizontal scrollable chip row with navigation + toast actions
- `src/components/home/opportunity-cards.tsx` — 2 blue VortexCards with cross-navigation (auto, diagnostic)
- `src/components/home/debt-summary.tsx` — Debt payoff card with account grouping by type + UtilizationMeter
- `src/components/home/index.ts` — Barrel exports
- `src/app/(protected)/home/page.tsx` — Replaced server placeholder with client dashboard: BureauScoreStrip + ActionCards + CreditManagerChips + OpportunityCards + DebtSummary
- `src/test/test-utils.tsx` — Added `mockQueryResult<T>()` generic test helper
- `src/app/(protected)/profile/__tests__/page.test.tsx` — Refactored to use `mockQueryResult()`
- 20 new tests (4 files), 257 total frontend tests (62 files)

### Planned (Phase 6+)
**Infrastructure:** pgAudit (DB audit)

### Planned (Phase 6+)
**Python backend:** scikit-learn, LightGBM/XGBoost (trained prediction model), pandas (structured comparison), SHAP (explainability)

**Infrastructure:** changedetection.io, RSSHub (regulatory monitoring)

**Frontend:** XState (state machine visualization)

### Shared Hooks (app-wide, not landing-specific)
- `src/hooks/use-reduced-motion.ts` — `useReducedMotion()` boolean hook with `matchMedia` change listener. Use for any animated component.
- `src/hooks/use-gsap-context.ts` — `useGsapContext(ref, setup, onReducedMotion?)` manages GSAP context lifecycle, `ScrollTrigger` registration, and reduced-motion guard. Use for any GSAP-animated component instead of manual `gsap.context()` + `useEffect`.

### Landing Page (18 new components + 2 shared hooks)
**Frontend (GSAP 3):** gsap (ScrollTrigger, ScrollToPlugin)

**Components (`src/components/landing/`):**
- `curved-section.tsx` — Shared section wrapper (light/dark/gray, responsive radius)
- `floating-credit-card.tsx` — forwardRef card (light/dark/blue variants)
- `gauge-ring.tsx` — SVG circle gauge with gradient stroke (`useId()` for unique gradient)
- `combo-score.tsx` — Digit roller strips (0-9, staggered animation)
- `simulator-phone.tsx` — Phone frame with auto-scrolling screens
- `feature-checklist.tsx` — Reusable checkmark list (light/dark variants)
- `landing-constants.ts` — `SECTION_IDS` enum for nav/section coordination
- `landing-nav.tsx` — Sticky glassmorphism nav with mobile menu
- `landing-hero.tsx` — Full-viewport hero with parallax cards
- `landing-diagnostic.tsx` — Diagnostic section with gauge + factor badges
- `landing-simulator.tsx` — Simulator section with phone + floating chips
- `landing-disputes.tsx` — Dispute cards with fan animation
- `landing-cards.tsx` — Credit card recommendations with scanlines
- `landing-stats.tsx` — 4 animated counters
- `landing-cta.tsx` — CTA section with floating decorative rectangles
- `landing-footer.tsx` — Static black footer
- `landing-page.tsx` — Client orchestrator (central plugin registration)

**Utilities:** `src/lib/scroll-utils.ts` (GSAP ScrollToPlugin helper)

**Tests:** 18 new (290 total across 69 test files)

### References only (not direct deps)
json-rules-engine, moov-io/metro2, Prefect, OWASP ASVS/Cheat Sheets, CFPB templates/API, Credit Karma/NerdWallet patterns, task dependency patterns
