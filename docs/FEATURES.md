# Scorecard — Feature Modules

> Source: Technical Specification v1.0, February 2026
> Scope: Payment reminders, notifications, regulatory monitoring
> Last updated: 2026-03-14 (5-post2 — L1–L9 bug fixes, TransUnion bureau detection fix)

---

## 1. Payment Reminders & Habit Building

Payment history is the **highest-impact credit factor** across all FICO models.

### Statement Close Date Awareness

The most valuable reminder is not "your payment is due in 5 days" but: **"Your statement closes in 3 days and your balance is $4,200 on a $12,000 limit (35%). Paying $1,200 before close will report 25% utilization instead of 35%."**

This requires knowing or estimating each card's statement close date, not just the due date.

### Guidelines

- **Multi-channel delivery.** In-app, push, email, optionally SMS. User-configurable preferences. Critical reminders (payment due tomorrow, overdue) escalate across channels if not acknowledged.
- **Intelligent scheduling.** Time reminders based on demonstrated behavior. User pays 3 days before due date → remind 5 days before. User pays on the day → remind 3 days before.
- **Path integration.** If active path includes "make 6 consecutive on-time payments," the reminder becomes "Payment 4 of 6 toward your on-time payment goal. Keep going."
- **Graceful degradation.** No linked accounts? Allow manual entry of due dates and statement close dates. Reduced precision is better than no value.

### Recommended Tools

| Tool | Action | Purpose |
|---|---|---|
| Novu | KEEP | Open-source notification infra: multi-channel, templates, preferences, delivery tracking |
| Celery Beat | KEEP | Already in stack for recurring reminder jobs |
| ~~APScheduler~~ | DROP | Redundant with Celery Beat |
| ~~ntfy~~ | DROP | Redundant with Novu |

**Infrastructure note:** Celery Beat is already running in the stack (Phase 2 — FCRA dispute timers). Adding reminder schedules is additive configuration, not new infrastructure.

---

## 2. Pre-Approval Matching

> **Moved to `docs/PRODUCTS.md`** — The Products API, approval matching logic, and card recommendations page now have their own guiding file. This section is retained as a brief cross-reference.

Matches users with financial products where approval odds are highest. **Primary revenue mechanism** via affiliate commissions. Detailed product data model, matching algorithm, scoring-model-aware logic, and affiliate transparency rules are in `docs/PRODUCTS.md`.

**Phase 4 implementation:** Step 4a (Products table + API) ✅ → Step 4d (Card Recommendations page) ✅ → Step 4f (Outcome tracking).

---

## 3. Regulatory Change Monitoring

Credit scoring rules, bureau policies, and regulations change. This system tracks changes and proactively alerts users and the team.

### Guidelines

- **Feed-based monitoring.** Subscribe to CFPB, FTC, state AG feeds. Parse daily for changes affecting credit scoring, dispute processes, data furnishing rules, consumer rights.
- **Impact classification.** High-impact (FICO model weighting change → path recalculation). Low-impact (bureau dispute acknowledgment format → internal process update only).
- **User-facing alerts.** High-impact changes → notification cards (green/yellow/blue icons) with plain-language explanations. Example: "Starting April 2026, medical collections under $500 will no longer appear on credit reports."
- **Strategy invalidation.** If a change renders a credit building strategy invalid, flag affected users' active paths for recalculation.
- **Human review loop.** Regulatory changes are too consequential for pure automation. Flag for human review before any user-facing action. Incorrect interpretation = liability exposure.

### Recommended Tools

| Tool | Action | Purpose |
|---|---|---|
| changedetection.io | KEEP | Web page change detection, point at CFPB/FTC/state AG pages |
| RSSHub | KEEP | Unified RSS feeds from multiple regulatory agencies |
| CFPB data API | ADD | Structured data at data.consumerfinance.gov, more reliable than scraping |

---

## Phase 3 → Phase 4 Context

Phase 3 built the infrastructure these features depend on:
- **Score Builder carousel** is operational — per-product approval odds, factor cards, tip cards
- **Simulation engine** provides rule-based score impact estimates with compliance-gated explanations
- **Path generation + recalculation** can trigger re-evaluation when credit profile changes
- **Step workflow** tracks user progress through credit improvement actions with auto-verification

Phase 4 builds on this foundation:
- **Payment reminders** leverage accounts data (statement close dates, due dates) + Celery Beat (already running for FCRA timers)
- **Notification system** (Novu) provides multi-channel delivery for reminders, path progress alerts, and approval threshold crossings — ✅ Built in Step 4e
- **Regulatory monitoring** leverages path recalculation triggers for strategy invalidation when rules change
- **Products API** (`docs/PRODUCTS.md`) provides the card criteria database for diagnostic contextualization and card recommendations — ✅ Built in Step 4a
- **CreditDiagnosticService** (`docs/CREDIT_INTELLIGENCE.md` § 5) provides the analytical layer for personalized factor breakdown — ✅ Built in Step 4b
- **Diagnostic Dashboard** at `/credit-builder/diagnostic` — frontend visualization of diagnostic data with 5-factor carousel, next action CTA, mock data fallback — ✅ Built in Step 4c
- **Card Recommendations** at `/cards/recommendations` — personalized product matching with ApprovalMatchingService, FTC-compliant advertiser disclosure, category filtering, affiliate apply CTA — ✅ Built in Step 4d
- **Notification System** — NovuNotificationService with graceful degradation (log-only when no API key), 5 notification types, 3 channels, user preferences, step completion hooks, recalculation triggers, approval threshold daily checks, payment reminder stub — ✅ Built in Step 4e

- **Outcome Reporting UI** — OutcomeSheet modal triggered after product application, outcome status badges on ProductCards, React Query hooks for outcomes CRUD — ✅ Built in Step 5a
- **Notification Badge + Dropdown** — Bell icon with unread count in credit-builder nav, 5-item dropdown with mark-read and timeAgo — ✅ Built in Step 5a

- **Rate Limiting** — slowapi middleware with 3 tiers (default 60/min, AI 10/min, admin 30/min), health exempt — ✅ Built in Step 5e

- **Score Sources page** (`/scores/sources`) — 6 external score providers with URLs, bureau coverage, free/paid badges, FICO 8 recommendation callout. Links verified dates. — ✅ Built in Step 5h
- **Full Notifications page** (`/notifications`) — Tab filtering (All, Path Progress, Score Alerts, Threshold, Reminders), date-grouped items (Today/Yesterday/This Week/Earlier), load more pagination. — ✅ Built in Step 5h
- **Notification Preferences page** (`/notifications/preferences`) — Type-level and channel-level toggles with optimistic updates via React Query cache. — ✅ Built in Step 5h
- **Bureau dispute filing resources** — Collapsible section on disputes list with 3 bureau online portals + mailing addresses. Per-dispute contextual "How to File" card with bureau-specific portal link. — ✅ Built in Step 5h
- **Score Check Reminder** — Weekly countdown card on Score Sources page. 3 states: blue countdown (upcoming), amber (overdue), green checkmark (just checked). Calculates from latest score date. — ✅ Built in Step 5i-fixes
- **Glassmorphism Tabbar** — Floating 66px glass nav bar with `backdrop-filter: blur(28px)`, iridescent glow animation, 5 tabs (Profile/Home/Auto/Cards/Loans). Self-hides during onboarding. — ✅ Built in Step 5i-tabbar
- **AppHeader** — Sticky top header with `backdrop-filter: blur(20px)`, dynamic title per route, NotificationBadge. — ✅ Built in Step 5i-tabbar
- **VortexCard** — 4 gradient variants (blue/amber/purple/navy) with fractal noise SVG overlay and pulse animation. — ✅ Built in Step 5i-tabbar

- **Score → Recommendations invalidation chain** — `useCreateScore` and `useUploadReport` mutations now invalidate `productKeys.recommendations()`, so scores added from any page (home, onboarding, card recommendations) or PDF uploads automatically refresh card recommendations without clearing static product list/detail caches — ✅ Built in 5-post4
- **Onboarding multi-score + PDF upload** — Onboarding score slide supports adding multiple manual scores (add/remove list) and uploading multiple credit report PDFs. At least one score or one report required to continue. All scores submitted in parallel on final submit. — ✅ Built in 5-post4
- **Recommendations inline score adder** — Card Recommendations page has a collapsible "Update Your Score" panel with score/model/bureau inputs. Submitting a score auto-refreshes recommendations via the invalidation chain. — ✅ Built in 5-post4

**Note:** Payment reminders are stubbed in Step 4e (requires due_date on accounts, Phase 6). Regulatory monitoring is not built — deferred to Phase 6+. Outcome tracking backend complete (Step 4f), frontend complete (Step 5a). Notification badge/dropdown complete (Step 5a). Full notifications page + preferences UI built in Step 5h. Score sources, dispute filing resources, and score check reminder built in Steps 5h/5i. Glassmorphism tabbar, AppHeader, and VortexCard built in Step 5i-tabbar. Reusable score components (BureauScoreStrip, CreditFactorRow, UtilizationMeter) built in Step 5j-shared. Rate limiting active (Step 5e) — slowapi: 60/min default, 10/min AI, 30/min admin, health exempt. Tagged v0.5.0.
