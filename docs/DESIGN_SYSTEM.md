# Scorecard — Design System Reference

> Source: Technical Specification v1.0, February 2026
> Scope: Design tokens, component specifications, UI fidelity requirements
> Last updated: 2026-03-16 (5.5 — Visual modernization)

---

## UI Fidelity Requirement

**Every screen, animation, and interaction pattern in the existing HTML prototype IS the specification.** Engineers must componentize what exists, not redesign. The glassmorphism tabbar, vortex card animations, bureau score strip, and Credit Builder timeline are all production-ready visual patterns.

## Canonical Design Tokens

| Token | Value | Usage |
|---|---|---|
| Primary Font (Display) | Playfair Display 400/700/800/900 | Headlines, score displays, card titles |
| Primary Font (Body) | Inter 300-700 | Body text, labels, navigation, buttons |
| Background | `#E8E8EA` / `#FFFFFF` | App shell and page backgrounds |
| Electric Blue | `#0040FF` / `#0055FF` / `#3366FF` | Primary actions, active states, CTA buttons |
| Navy | `#0A0A2E` | Dark data cards, chart backgrounds, vortex overlays |
| Amber/Gold | `#CC8800` / `#FFB870` | Warning states, tips, amber vortex cards |
| Card Radius | `22px` | All card components |
| Tabbar Style | Floating glassmorphism, 66px, `blur(28px)` | Bottom navigation |
| Vortex Cards | Radial gradients + fractal noise SVG overlay | Feature cards with animated pulse |

### z-index Scale

| Layer | z-index | Usage |
|-------|---------|-------|
| Base content | 0–10 | Page content, cards |
| Sticky headers | 40–50 | AppHeader (`z-40`) |
| Floating elements | 100–999 | Tooltips, dropdowns |
| Glassmorphism tabbar | 9990 | `tabbar.module.css` |
| Modal overlays | 10000 | AddScoreSheet, OutcomeSheet, any `fixed inset-0` overlay |
| Toast notifications | 10100 | Sonner toast container |

All new overlay components must use `style={{ zIndex: 10000 }}` or the appropriate layer value. Tailwind's built-in z-index utilities (`z-50` = 50) are NOT sufficient to clear the tabbar.

## Component Library Requirements

Each component must be isolated with typed props. Extract from the HTML prototype:

- **Vortex Cards** — Radial gradients with fractal noise SVG overlay, animated pulse
- **Glassmorphism Tabbar** — Floating, 66px height, backdrop-blur(28px), iridescent glow animation
- **Bureau Score Strips** — Per-bureau score display with model-specific labels
- **Offer Cards** — Credit card/product recommendation cards with approval odds
- **Factor Gauges** — Score Builder circular/semicircular gauges with approval spectrum
- **Progress Dots** — Filled/progress/empty dot system for timeline tracking
- **Notification Cards** — Green/yellow/blue icons with descriptive text
- **Credit Builder Timeline** — Expandable cards with vertical timeline, pulsing live indicator, step-by-step layout
- **Score Builder Carousel** — Factor cards (FICO Score, Annual Income, DTI, Credit Utilization) with per-product dynamic data
- **Approval Badge System** — Outstanding, Very Good, Good, Fair, Low Match badges

## Animation Specifications

- **Vortex pulse:** Keyframe animation on vortex card backgrounds
- **Iridescent tabbar glow:** CSS keyframe animation on tabbar element
- **Pulsing live indicator:** Green dot pulse on active Credit Builder timeline steps
- **Existing keyframe animations:** Port directly from HTML prototype, do not recreate

## Styling Rules

- Tailwind CSS with custom theme matching tokens above
- Complex animations: CSS modules or Framer Motion
- Color-only indicators (green/yellow/red utilization bars) must have text fallbacks
- All interactive elements require ARIA labels
- Score displays need screen reader alternatives

## Route Structure (Maps to Tabs)

```
/profile    → Profile tab
/home       → Home tab (dashboard)
/auto       → Auto tab (auto loan scores/offers)
/cards      → Cards tab (credit card offers)
/loans      → Loans tab (personal loan offers)
/cards/score-builder/:productId → Per-product Score Builder
/credit-builder → Credit Builder timeline
/disputes   → Disputes list (Phase 2)
/disputes/[instanceId] → Dispute detail (Phase 2)
```

---

## Implementation Notes (Phase 2)

### What was implemented
- **Design tokens in Tailwind:** `tailwind.config.ts` updated with all color tokens (electric-blue, navy, amber-gold, scorecard-bg), card radius (22px), font families (display: Playfair Display, body: Inter), and `pulse-live` animation keyframe
- **Global CSS:** Background set to `#E8E8EA`, dark mode media query removed (not in spec), default font set to Inter
- **Credit Builder Timeline:** Vertical connector lines, filled/progress/empty dot system (3 variants), pulsing live indicator for active disputes, expandable transition cards, chronological history. Implemented as React component with typed props.
- **UI Primitives:** `timeline-dot.tsx`, `loading-spinner.tsx` (with `role="status"`), `error-display.tsx` (ApiError-aware with correlation_id), `empty-state.tsx`
- **Dispute Components:** `dispute-timeline.tsx`, `dispute-actions.tsx`, `letter-review.tsx`, `gap-recommendations.tsx`, `fcra-deadline.tsx`
- **State display mapping:** All 17 dispute states mapped to UI labels, descriptions, dot variants, and terminal flags in `src/lib/dispute-states.ts`

### What was NOT implemented (deferred)
- ~~**Font loading:**~~ ✅ Resolved in Step 3f-infra. Inter (300–700) and Playfair Display (400/700/800/900) loaded via `next/font/google` with CSS variables (`--font-inter`, `--font-playfair`). Tailwind `fontFamily` updated to use CSS variables. Geist local fonts removed.
- **HTML prototype componentization:** The full component library (vortex cards, glassmorphism tabbar, bureau score strips, offer cards, factor gauges, approval badges) was not extracted from the HTML prototype. Phase 2 built dispute-specific components only. Phase 1 Step 2 (componentization) was skipped.
- **Score Builder Carousel:** Phase 3/4 scope
- **Vortex card animations, iridescent tabbar glow:** Not yet ported from HTML prototype
- **Full WCAG 2.1 AA audit:** ARIA labels on interactive elements and `role` attributes on status/alert components are present. Full audit deferred.

---

## Implementation Notes (Step 3f-infra)

### Fonts
- **Inter** loaded via `next/font/google` with weights 300–700, CSS variable `--font-inter`
- **Playfair Display** loaded via `next/font/google` with weights 400/700/800/900, CSS variable `--font-playfair`
- Tailwind `fontFamily.display` and `fontFamily.body` reference CSS variables for proper font loading
- Geist local fonts (`GeistVF.woff`, `GeistMonoVF.woff`) removed

### Shared Timeline
- `src/components/shared/timeline/` — reusable timeline primitives extracted from dispute-specific code
- Components: `TimelineDot`, `TimelineConnector`, `TimelineItem`, `TimelineContainer`
- Types: `DotVariant`, `TimelineItemData`
- `dispute-timeline.tsx` refactored to use shared components (no visual changes)
- `src/components/ui/timeline-dot.tsx` preserved as re-export for backward compatibility

### React Query Hooks
- 6 new hook files: `use-users.ts`, `use-accounts.ts`, `use-scores.ts`, `use-simulation.ts`, `use-paths.ts`, `use-recalculations.ts`
- Key factories follow established pattern from `use-disputes.ts`
- All mutations use toast.success/toast.error pattern with ApiError-aware messaging

### Zustand Stores
- `use-path-store.ts` — tracks `activePathId` for path detail navigation
- `use-simulation-store.ts` — tracks simulation form state (`selectedAction`, `selectedAccounts`)

### API Client
- 23 new TypeScript interfaces matching backend Pydantic schemas
- 6 new API namespaces: `users`, `accounts`, `scores`, `simulation`, `paths`, `recalculations`
- All endpoints use existing `request<T>()` helper with automatic auth headers

---

## Implementation Notes (Step 3f-pages)

### Credit Builder Components (`src/components/credit-builder/`)
- **progress-bar.tsx** — Horizontal progress bar with percent label, used on path detail
- **recalculation-banner.tsx** — Dismissible amber banner showing path update diffs, localStorage persistence
- **step-card.tsx** — Individual step card for timeline, shows action type/duration/impact, "next available" ring highlight
- **step-actions.tsx** — Action buttons per step status (Start, Complete, Report Issue, etc.)
- **step-verification.tsx** — Verification type display with auto-verification note
- **step-contingencies.tsx** — Failed step contingency options with Apply buttons
- **score-range-bar.tsx** — Per-model horizontal range bar (current score, estimated range, change indicator)
- **simulation-disclaimer.tsx** — CROA-compliant disclaimer: min 14px, non-collapsible, high contrast amber background
- **action-params-form.tsx** — Dynamic form fields per simulation action type

### Score Builder Components (`src/components/score-builder/`)
- **hero-card.tsx** — Vortex background gradient hero with approval badge and "View Offer" CTA
- **score-goal.tsx** — Current→target score strip with gradient progress bar
- **factor-carousel.tsx** — Horizontal scroll carousel with snap, dot navigation (pill-style active)
- **factor-card.tsx** — Individual factor with status badge, gauge, percentile bar
- **factor-gauge.tsx** — Horizontal track (red→yellow→green gradient), pin indicator, dashed approval zone
- **percentile-bar.tsx** — 10-block percentile indicator with descriptive text
- **tip-card.tsx** — Amber gradient tip card (last in carousel)
- **approval-badge.tsx** — Outstanding/Very Good/Good/Fair/Low Match badge with color coding

### Helpers
- **`src/lib/path-helpers.ts`** — Strategy display (label, color, icon), step status display (dot variant, color), action type labels, verification labels
- **`src/lib/score-builder-data.ts`** — Static mock data for 2 products (Capital One Venture, Chase Sapphire Preferred) with factors, thresholds, percentiles

### Pages Built
- **Path Selection** (`/credit-builder/paths`) — 3 strategy cards, activate button, Zustand-managed active path
- **Path Detail** (`/credit-builder/paths/[pathId]`) — Progress bar, recalculation banner, step timeline with shared TimelineContainer/TimelineItem
- **Step Detail** (`/credit-builder/paths/[pathId]/steps/[stepId]`) — Instructions, dependencies, action buttons, verification, contingencies
- **Simulation** (`/credit-builder/simulate`) — Action selector, account selector, range bars, disclaimer, history
- **Score Builder** (`/cards/score-builder/[productId]`) — Hero card, score goal strip, factor carousel

### Navigation
- Credit Builder layout (`src/app/(protected)/credit-builder/layout.tsx`) with Paths/Simulate nav
- Path Selection → Path Detail → Step Detail with back links
- All inter-page navigation uses Next.js `<Link>` and `useRouter`

### Patterns
- `ui/timeline-dot.tsx` re-export stub deleted; disputes page imports from `@/components/shared/timeline` directly
- All pages follow existing pattern: loading spinner, error display with retry, empty state
- Dynamic `[params]` use `use(params)` hook per Next.js 14 convention

---

## Implementation Notes (Step 3f-patch)

### Frontend Test Framework
- **Vitest** + **@testing-library/react** + **jsdom** for component testing
- Config: `vitest.config.ts` with `@vitejs/plugin-react` for JSX transform, `@` path alias
- Setup: `src/test/setup.tsx` — jest-dom matchers, next/navigation mock, next/link mock
- Utils: `src/test/test-utils.tsx` — `renderWithProviders()` with QueryClientProvider
- Scripts: `pnpm test` (watch), `pnpm test:run` (CI)
- **74 tests** across 21 files: 9 credit-builder, 8 score-builder, 2 store, 2 page smoke tests

### Stabilization Fixes
- **Contingency callback**: `StepActions.onFailed` now receives `ContingencyOption[]` directly from mutation response (no closure read)
- **Zustand persist**: `usePathStore` wrapped with `persist` middleware, key `scorecard-active-path`
- **Score Builder disclaimer**: `SimulationDisclaimer` added at top of Score Builder page for sample data warning
- **Phantom endpoints**: 6 `client.put("/api/v1/users/me", ...)` calls in backend tests fixed to `client.post("/api/v1/users/profile", ...)`
- **localStorage TODO**: Phase 4 cleanup note added to `recalculation-banner.tsx`

### Deferred Items (Phase 4+)
- Vortex animations (3D effects mentioned in early design spec — not implemented)
- WCAG audit (accessibility checks deferred — basic aria-labels in place)
- `pnpm test` added to CI (`frontend-build.yml`) in Step 3g

---

## Phase 4 UI Specifications (Planned)

**Visual reference:** Updated HTML prototype (`scorecard-app-phase4.html`) covers the diagnostic dashboard and card recommendations layouts. The Phase 4 prototype extends the original — same design tokens, same glassmorphism patterns, new screens for diagnostic factor cards and product listings.

### Score Builder Rebuild (Step 4c)

The current Score Builder page (`/cards/score-builder/[productId]`) is a per-product approval gauge with static mock data. Phase 4 transforms it into the **diagnostic dashboard** — the front door to the credit improvement journey.

**New layout:**

```
┌─────────────────────────────────────────┐
│  Current Score → Target Score           │
│  [720] ━━━━━━━━━━━━━━━● [780]          │
│  Estimated timeline: 4 months           │
│  (from active path)                     │
├─────────────────────────────────────────┤
│                                         │
│  Factor Breakdown (5 cards)             │
│  ┌──────────┐ ┌──────────┐ ┌────────┐  │
│  │ Payment  │ │ Utiliz.  │ │ Age    │  │
│  │ History  │ │ ●●●○○    │ │ ●●●●○  │  │
│  │ -12 pts  │ │ -45 pts  │ │ -8 pts │  │
│  │ CRITICAL │ │ CRITICAL │ │ GOOD   │  │
│  └──────────┘ └──────────┘ └────────┘  │
│  [Credit Mix] [Inquiries]    ← scroll  │
│                                         │
│  Each card shows:                       │
│  - Factor name + weight (e.g., 35%)     │
│  - Status badge (good/attention/critical)│
│  - Estimated point impact               │
│  - Top negative item                    │
│  - "Fix this" CTA → links to path step │
│                                         │
├─────────────────────────────────────────┤
│  Recommended Next Action                │
│  "Pay $1,200 on Chase Freedom before    │
│   March 15 statement close"             │
│  [Simulate Impact] [Go to Step]         │
└─────────────────────────────────────────┘
```

**Component reuse:** Factor cards reuse the existing `factor-card.tsx` and `factor-carousel.tsx` components from Phase 3. The hero section reuses `score-goal.tsx`. New components needed: `diagnostic-factor-card.tsx` (extends factor-card with impact estimate + negative items), `next-action-card.tsx`.

**Data source:** Live data from `GET /api/v1/diagnostic` replaces the static `score-builder-data.ts` mock. React Query hook: `useDiagnostic()`.

**Mock data migration (decided):** Option A — rename `score-builder-data.ts` to `score-builder-data.mock.ts` and keep as fallback in `useDiagnostic()` for onboarding (no profile yet), demo mode, and API error states. Remove after onboarding flow is finalized.

**Color coding for factor status:**
- Good → Electric Blue badge
- Needs Attention → Amber/Gold badge
- Critical → Red badge (new token needed: `#FF4444` or similar)

### Card Recommendations Page (Step 4d)

New page at `/cards/recommendations` — replaces the current Score Builder's per-product approval gauge as the primary monetization surface.

**Layout:**

```
┌─────────────────────────────────────────┐
│  Advertiser Disclosure                  │
│  "Offers from our partners"             │
├─────────────────────────────────────────┤
│  Filter: [All] [Travel] [Cash Back] ... │
│  Sort: [Best Match ▼]                   │
├─────────────────────────────────────────┤
│  ┌─────────────────────────────────────┐│
│  │ Capital One Venture X               ││
│  │ [Outstanding] badge                 ││
│  │ 92% match · $395/yr · 2X miles     ││
│  │ Your score: 740 (need: 700+) ✓     ││
│  │ [View Details] [Apply →]           ││
│  └─────────────────────────────────────┘│
│  ┌─────────────────────────────────────┐│
│  │ Chase Sapphire Preferred            ││
│  │ [Very Good] badge                   ││
│  │ 78% match · $95/yr · 3X dining     ││
│  │ ...                                 ││
│  └─────────────────────────────────────┘│
└─────────────────────────────────────────┘
```

**Component reuse:** `approval-badge.tsx` (extended with "Low Match" level). New components: `product-card.tsx`, `product-filter-bar.tsx`, `advertiser-disclosure.tsx`. `product-detail-modal.tsx` deferred — Details link goes to existing Score Builder page.

**Per-product detail view:** Clicking "View Details" opens the existing Score Builder factor view (`/cards/score-builder/[productId]`) — now populated with live product criteria from the Products API instead of static mock data.

**Affiliate CTA:** "Apply" button links to `affiliate_url` from the products record. Must be clearly labeled as partner offer per FTC guidelines.

### Route Updates (Phase 4)

```
/cards/recommendations          → Card Recommendations (NEW — replaces Score Builder as entry point)
/cards/score-builder/:productId → Per-product Score Builder (EXISTING — now uses live data)
/credit-builder/diagnostic      → Diagnostic Dashboard (NEW — Score Builder rebuild)
/credit-builder/paths           → Path Selection (existing)
/credit-builder/simulate        → Simulation (existing)
```

### React Query Hooks (Built)
- `useDiagnostic()` — ✅ Step 4c
- `useDiagnosticHistory()` — ✅ Step 4c
- `useProducts(filters)` — ✅ Step 4c
- `useProductRecommendations(filters?)` — ✅ Step 4d (422→empty fallback, 5min staleTime)
- `useApplyProduct()` — ✅ Step 4d (mutation, opens URL in new tab)

### React Query Hooks (Deferred to Phase 5 — 4f-patch skipped)
- `useNotifications()` — list + unread count
- `useNotificationPreferences()` — preference management
- `useOutcomes()` — outcome list + reporting
- `useOutcomeDetail(id)` — individual outcome detail

### Zustand Store (Built)
- `use-diagnostic-store.ts` — ✅ Step 4c (no persist, tracks selectedFactor + lastRefreshAt)

---

## Implementation Notes (Step 4c)

### Mock Data Migration
- `score-builder-data.ts` renamed → `score-builder-data.mock.ts` (contents unchanged, 5 imports updated)
- New `diagnostic-data.mock.ts` — full 5-factor mock `DiagnosticReportResponse` with `user_id: "mock"` sentinel for detection
- `MOCK_DATA_DISCLAIMER` string exported for reuse

### API Client Extensions
- 6 diagnostic interfaces: `SpecificItemResponse`, `FactorAssessmentResponse`, `DiagnosticReportResponse`, `DiagnosticHistoryResponse`, `DiagnosticRefreshResponse`
- 3 product interfaces: `ProductResponse` (22 fields), `ProductListResponse`, `ProductFilters`
- 2 new API namespaces: `diagnostic` (get, history, refresh), `products` (list, getDetail)
- Products endpoints use `skipAuth: true` (public, no RLS)

### React Query Hooks (Built)
- `use-diagnostic.ts` — `useDiagnostic()` (422→mock fallback, 5min staleTime), `useDiagnosticHistory(page)`, `useDiagnosticRefresh()` (handles 429 REFRESH_RATE_LIMITED)
- `use-products.ts` — `useProducts(filters?)`, `useProduct(id)`

### Zustand Store (Built)
- `use-diagnostic-store.ts` — NO persist middleware. State: `selectedFactor`, `lastRefreshAt`

### Diagnostic Components (`src/components/diagnostic/`)
- **diagnostic-header.tsx** — Current score + potential, dual-segment progress bar (solid current + translucent potential), formatted timestamps, Refresh button with loading state, `SimulationDisclaimer` when isMockData
- **diagnostic-factor-card.tsx** — `<button>` root (keyboard accessible), status badge with hex colors (good: `#d4edda`/`#155724`, needs_attention: `#fff3cd`/`#856404`, critical: `#f8d7da`/`#721c24`), factor name + weight %, impact range in `font-display font-black text-2xl`, 5-dot indicator, first specific_item, "Fix this →" CTA, statistical framing italic, selected border state
- **next-action-card.tsx** — Amber-gold border card, "Next Step" badge, action text, "Simulate Impact" + conditional "Go to Step" CTAs, hidden when no action

### Dashboard Page
- Route: `/credit-builder/diagnostic`
- Hooks: `useDiagnostic()`, `useLatestScores()`, `useDiagnosticRefresh()`, `usePathStore()`, `useDiagnosticStore()`
- Layout: loading skeleton (3 pulse cards) → error display → header + factor carousel (inline scroll snap + dot nav, primary_drag_factor sorted first) + next action card + "See cards" placeholder link
- Mock detection: `report.user_id === "mock"`

### Navigation
- Credit Builder layout updated: `Diagnostic | Paths | Simulate` (Diagnostic added as first link)

### Tests (36 new, 105 total)
- 10 diagnostic-factor-card tests (status badges, hex colors, impact range, specific items, empty handling, selection, click)
- 5 next-action-card tests (action text, simulate link, conditional Go to Step, empty render)
- 7 diagnostic-header tests (score display, progress bar, timestamps, disclaimer toggle, refresh)
- 6 page tests (loading skeleton, error state, 5 factor cards, mock disclaimer, next action, "see cards" link)
- 3 store tests (initial state, selectedFactor, lastRefreshAt)

---

## Implementation Notes (Step 4d)

### Recommendation Components (`src/components/recommendations/`)
- **advertiser-disclosure.tsx** — FTC-required collapsible disclosure banner. Amber/gold accent, starts expanded, toggles via useState. Always rendered at top of recommendations page.
- **product-filter-bar.tsx** — Category tabs (All, Travel, Cash Back, Balance Transfer, Secured, Student, Business, Rewards) with horizontal scroll snap + sort dropdown (Best Match, Lowest Fee, Highest Bonus). Props: selectedCategory, onCategoryChange, sortBy, onSortChange.
- **product-card.tsx** — `<article>` root. Gradient hero (deep-navy→electric-blue) with issuer + product name + ApprovalBadge + match percentage. Highlights row (annual fee in dollars from cents, signup bonus, category). Criteria checklist (pass=checkmark, fail=X, unknown=warning, not_applicable filtered out) with user_value vs threshold. Special requirements. Two CTAs: Apply (calls useApplyProduct) and Details (Link to `/cards/score-builder/${product.id}`).

### ApprovalBadge Extension
- Added "Low Match" level to union type and `bg-red-400 text-white` to badgeStyles

### Recommendations Page (`/cards/recommendations`)
- Route: `src/app/(protected)/cards/recommendations/page.tsx`
- Hooks: `useProductRecommendations(filters?)`, `useApplyProduct()`
- Layout: AdvertiserDisclosure → ProductFilterBar → product grid
- Client-side sort: Best Match (likelihood desc), Lowest Fee (annual_fee asc), Highest Bonus (signup_bonus null-last)
- States: loading (3 skeleton cards), error (ErrorDisplay + retry), empty no-scores (CTA to add credit info), empty filtered (try different category)
- Category filter state drives `useProductRecommendations({ category })` refetch

### Tests (17 new, 122 total)
- 3 advertiser-disclosure tests (header text, expanded default, toggle collapse)
- 4 product-filter-bar tests (all tabs, active highlight, category click, sort change)
- 5 product-card tests (name+issuer, badge level, criteria checklist, apply handler, fee display)
- 5 page tests (render with recs, loading skeleton, empty no-scores CTA, filter interaction, apply mutation)

---

## Implementation Notes (Step 5a)

### Outcome Reporting UI
- **OutcomeSheet** (`src/components/recommendations/outcome-sheet.tsx`) — Post-apply modal overlay. Three outcome state buttons (Approved/Denied/Pending) with toggle highlighting. Conditional fields: dollar credit line input (approved, multiplied by 100 for cents), denial reason text input (denied). Submit via `useReportOutcome()`, "Skip for now" closes without API call. Parent owns mount/unmount — no `isOpen` prop.
- **ProductCard outcome pill** — Colored status pill below ApprovalBadge when `existingOutcome` prop provided: approved (green-100/green-800), denied (red-100/red-800), pending (amber-100/amber-800). `outcomeBadge()` helper in product-card.tsx.
- **Recommendations page** — Fetches `useOutcomes()` on mount, builds `Map<product_id, OutcomeResponse>` lookup. `handleApply()` wraps `applyMutation.mutate()` with per-call `onSuccess` to show OutcomeSheet after URL opens.

### Notification Badge + Dropdown
- **NotificationBadge** (`src/components/notifications/notification-badge.tsx`) — Bell SVG icon button with red dot showing unread count. Count capped at "9+" for >9. Click toggles NotificationDropdown. Click-outside handler via containerRef + document mousedown useEffect. Uses `useUnreadCount()` (30s staleTime).
- **NotificationDropdown** (`src/components/notifications/notification-dropdown.tsx`) — Zero-prop component. Absolutely positioned below badge (w-80, rounded-card, shadow-lg). Fetches `useNotifications({ limit: 5 })`. Each item: truncated title + body, `timeAgo()` timestamp (from `src/lib/format.ts`), unread blue dot (`bg-electric-blue`). Click marks as read. Empty state: "No notifications yet".
- **Credit Builder layout** — Now a client component (`"use client"`) with NotificationBadge right-aligned in nav via `ml-auto` wrapper.

### Pre-fix: localStorage Cleanup
- **recalculation-banner.tsx** — Removed localStorage persistence (TODO from Phase 3). Banner now uses `useState(false)` — visible by default, dismissed per session only. No `useEffect`, no `storageKey`, no `localStorage` calls.

### React Query Hooks (Built)
- `useOutcomes(page?, perPage?)` — ✅ Step 5a (converts page to offset)
- `useOutcome(id)` — ✅ Step 5a (enabled: !!id)
- `useReportOutcome()` — ✅ Step 5a (invalidates outcomes + recommendations, toast)
- `useUpdateOutcome()` — ✅ Step 5a (invalidates outcomes, toast)
- `useNotifications(filters?)` — ✅ Step 5a
- `useUnreadCount()` — ✅ Step 5a (30s staleTime)
- `useMarkRead()` — ✅ Step 5a (invalidates unreadCount + list)

### Shared Utilities
- `timeAgo()` extracted to `src/lib/format.ts` alongside `formatDate()` — returns "just now" / "Xm" / "Xh" / "Xd"

### Deferred (Phase 5+)
- Full notification list page (`/notifications` route)
- Notification preferences UI
- Outcome list page / detail view

---

## Implementation Notes (Step 5b)

### Onboarding Wizard Visual System
- **Background:** `bg-[#04040E]` — near-black, distinct from the main app `#E8E8EA` background
- **Ambient orbs:** 3 absolutely-positioned divs with radial gradients (blue, purple, indigo), `blur-[80px]`, CSS `@keyframes drift` animations (slow positional drift, 20-30s durations)
- **Slide container:** `max-w-[400px] w-full` centered, 70vh height with conditional slide rendering
- **Frosted glass inputs:** `bg-white/[0.08] border border-white/[0.15] backdrop-blur-sm rounded-xl text-white placeholder:text-white/40`
- **Selected cards:** `border-blue-500/60 bg-blue-600/15` — consistent across source cards, goal cards
- **Typography:** `font-display` (Playfair Display) for headlines ("Scorecard", "All Set"), `font-sans` (Inter) for body/labels
- **Progress bar:** 4-segment horizontal bar with filled (blue-500), active (blue-500/50), and empty (white/10) states
- **Score preview ring:** Radial gradient circle with "760" centered, used on welcome slide as visual anchor
- **Buttons:** Primary CTA `bg-blue-600 hover:bg-blue-700`, secondary `bg-white/[0.08] hover:bg-white/[0.12]`

### Onboarding Components
- **OnboardingGuard** (`src/components/onboarding/onboarding-guard.tsx`) — Client routing guard wrapping `(protected)` layout. Checks `useUserProfile()` + `onboardingComplete` store flag. Shows `LoadingSpinner` while resolving. Uses `useEffect` + `router.replace("/onboarding")` (not render-time redirect — `redirect()` is server-only).
- **OnboardingPage** (`src/app/(protected)/onboarding/page.tsx`) — 5-slide wizard: Welcome → Score → Accounts → Goal → Confirmation. Sequential API submission on final slide: `createProfile` → `createScore` → `Promise.all(createAccount)` → `completeOnboarding` → `router.push`.

### Zustand Store
- `use-onboarding-store.ts` — persist middleware with `partialize`: only `onboardingComplete` survives page refresh. `setScoreSource` auto-populates `scoringModel`/`bureau` from `SCORE_SOURCES` lookup. `completeOnboarding` resets wizard state + sets flag.

### Constants Module
- `src/lib/score-sources.ts` — `SCORE_SOURCES` (6 entries with locked/unlocked model/bureau), `SCORING_MODELS` (6), `BUREAUS` (3), `GOAL_TYPES` (3), `ACCOUNT_TYPES` (8)

---

## Implementation Notes (Step 5h — Tier 1 Frontend Fixes)

### Score Sources Page
- `src/lib/score-source-details.ts` — 6 score source entries: Capital One, Chase, Discover, Experian, AmEx, Credit Karma. Fields: name, url, urlFreshnessDate, type (free/paid), bureau, scoringModel, features[]
- `src/app/(protected)/scores/sources/page.tsx` — Score sources list page with FICO 8 recommendation callout, organized by free/paid sections, external links with freshness dates

### Dispute Filing UX
- `src/lib/bureau-resources.ts` — 3 bureau dispute portals (Equifax, Experian, TransUnion) + `getBureauResource()` lookup by name
- `src/components/disputes/filing-resources.tsx` — Collapsible filing resources section with 3 bureau cards (portal URL, phone, address)
- `src/components/disputes/how-to-file-card.tsx` — Per-dispute 3-step filing instructions with bureau-specific portal link

### Full Notifications Page
- `src/lib/notification-helpers.ts` — `groupByDate()` (Today/Yesterday/Older), `getNotificationTypeColor()`, `getNotificationTypeLabel()`
- `src/components/notifications/notification-item.tsx` — Notification row with type icon circle + unread blue dot
- `src/components/notifications/notification-skeleton.tsx` — 4-row pulsing loading skeleton
- `src/app/(protected)/notifications/page.tsx` — Full page: tab pills (All/Unread), date-grouped sections, load more

### Notification Preferences Page
- `src/components/notifications/preference-toggle.tsx` — Accessible toggle switch (`role="switch"`, `aria-checked`)
- `src/app/(protected)/notifications/preferences/page.tsx` — Type toggles + channel toggles with optimistic updates

### Modified Existing Files
- `src/hooks/use-notifications.ts` — Extended with `useNotificationPreferences()`, `useUpdatePreferences()` (optimistic)
- `src/lib/api-client.ts` — Extended with preference interfaces + API methods
- `src/components/notifications/notification-dropdown.tsx` — Added "View All Notifications" footer link
- `src/app/(protected)/credit-builder/layout.tsx` — Added "Sources" nav link
- `src/app/(protected)/onboarding/page.tsx` — Added "Where do I find my score?" link
- `src/app/(protected)/disputes/page.tsx` — Added `<FilingResources />` section
- `src/app/(protected)/disputes/[instanceId]/page.tsx` — Added `<HowToFileCard />` after letter review

### Tests (34 new, 203 total)
- 8 test files covering score sources, filing resources, how-to-file, notification helpers, notification item, preference toggle, notifications page, preferences page

---

## Implementation Notes (Step 5i-tabbar)

### GlassmorphismTabbar (`src/components/navigation/glassmorphism-tabbar.tsx`)
- Fixed-bottom floating glass nav bar, 66px height, 33px border-radius, 88% width (max 385px)
- `backdrop-filter: blur(28px)`, `rgba(255,255,255,0.50)` background with iridescent gradient border
- Iridescent glow: `::before` pseudo-element with `@keyframes iridescent` (6s hue-rotate cycle)
- 5 tabs: Profile (`/profile`), Home (`/home`), Auto (`/auto`), Cards (`/cards/recommendations`), Loans (`/loans`)
- SVG icons from prototype, stroke→fill active transition via CSS module
- Active tab detection: `usePathname()` + `pathname.startsWith(route)`
- Self-hides during onboarding (`!onboardingComplete` or `/onboarding` route)
- CSS module: `src/styles/tabbar.module.css`
- `z-index: 9990`

### AppHeader (`src/components/navigation/app-header.tsx`)
- Sticky top header, `backdrop-filter: blur(20px)`, `rgba(255,255,255,0.92)` background
- Left: dynamic title from `HEADER_TITLES` map (longest-prefix-match by pathname)
- Right: `NotificationBadge` component (moved from credit-builder layout)
- Titles: Profile/Home→"Scorecard", Auto→"Auto Center", Cards→"Offers", Loans→"Credit Report", Credit Builder→"Credit Builder", etc.
- Self-hides during onboarding

### VortexCard (`src/components/ui/vortex-card.tsx`)
- 4 gradient variants: `blue` (8s pulse), `amber` (10s pulse), `purple` (9s pulse), `navy` (static)
- Fractal noise SVG overlay via `::after` pseudo-elements (feTurbulence data URI)
- `@keyframes vpulse` animation on blue/amber/purple variants
- Press feedback: `active:scale(0.98)` via CSS transition
- Children render above gradient via relative z-index
- CSS module: `src/styles/vortex.module.css`
- Optional `onClick` prop adds `role="button"` + keyboard support

### Layout Changes
- **Protected layout** (`src/app/(protected)/layout.tsx`): Now renders `<AppHeader />` + `<div className="pb-24">{children}</div>` + `<GlassmorphismTabbar />` inside `<OnboardingGuard>`
- **Credit-builder layout** (`src/app/(protected)/credit-builder/layout.tsx`): Stripped breadcrumb nav + NotificationBadge. Now simple pass-through with `min-h-screen bg-scorecard-bg`.

### Placeholder Pages
- `/profile` — "Profile coming soon"
- `/auto` — "Auto loan scores and offers coming soon"
- `/loans` — "Personal loan offers coming soon"

### Tests (14 new, 217 total)
- 4 glassmorphism-tabbar tests (5 labels, active highlight, href values, hidden during onboarding)
- 6 app-header tests (4 route titles, notification badge, hidden during onboarding)
- 4 vortex-card tests (children render, variant class, custom className, onClick)

---

## Step 5j-profile — Profile Dashboard

### Profile Section Components

All section components receive data as **props** (page wires hooks → props). Located in `src/components/profile/`.

| Component | Props | Description |
|-----------|-------|-------------|
| `CreditBuilderSummary` | `disputes: DisputeListItem[], pathSteps: StepResponse[], isLoading` | Up to 3 items with 3-dot progress indicator, type badges (Dispute/Goodwill Letter/Tip) |
| `DiagnosticVortex` | `currentScore: number\|null, scorePotential: number\|null, isLoading` | VortexCard blue, score→potential arrow, click to /credit-builder/diagnostic |
| `CreditFactorsSection` | `factors: FactorAssessmentResponse[], isLoading` | 5 CreditFactorRow, statusToGrade + weightToImpact pure-function mapping |
| `UtilizationSection` | `accounts: AccountResponse[], isLoading` | Overall + per-card UtilizationMeter, filters credit_card accounts only |
| `RecentAlertsSection` | `notifications: NotificationResponse[], isLoading` | Notification cards with icon color mapping, unread left-border highlight |

### Data Mapping Functions (inline in components)

- `statusToGrade(status)`: `"good"` → `"A"`, `"needs_attention"` → `"C"`, `"critical"` → `"F"`
- `weightToImpact(weight)`: `≥0.3` → `"high"`, `≥0.15` → `"medium"`, `<0.15` → `"low"`
- Display name map: `payment_history`→"Payment History", `credit_utilization`→"Credit Usage", `credit_age`→"Credit Age", `credit_mix`→"Account Mix", `inquiries`→"Credit Inquiries"
- Dispute progress: identified/evidence_gathering → 1 dot, letter_generated/sent/response_pending → 2, resolved_* → 3
- Step progress: available → 0, in_progress → 1, completed → 3

### CSS Specs
- Type badges: 10px uppercase tracking-[1px], Dispute `#3380FF`, Goodwill `#22AA55`, Tip `#CC8800`
- ProgressDots: 3 × 11px circles + 2.5px connecting lines; filled `#22AA44`, progress `#DDAA00` pulse, empty border-[#ccc]
- Section titles: `font-display font-[800] text-[24px]`
- Cards: `bg-white rounded-[18px] shadow-sm border border-black/[0.04]`
- Notification unread: `border-l-[3px] border-l-electric-blue bg-[#f0f4ff]`
- Utilization percentage colors: ≤30% `#88CC44`, ≤50% `#DDAA00`, >50% `#DD4444`

### Tests (8 new, 237 total)
- 1 credit-builder-summary test (dispute + step items with progress dots)
- 1 credit-factors-section test (status→grade mapping, 5 rows)
- 1 utilization-section test (overall computation, credit_card filter)
- 1 recent-alerts-section test (titles + timeAgo)
- 1 diagnostic-vortex test (score arrow)
- 3 page tests (all sections rendered, loading skeletons, empty states)

---

## Step 5j-home — Home Dashboard

### Home Section Components

All section components receive data as **props** (page wires hooks → props). Located in `src/components/home/`.

| Component | Props | Description |
|-----------|-------|-------------|
| `ActionCards` | `topStepDescription, pathProgress, worstFactor, criticalFactorCount, isLoading` | 4 VortexCards: Score Boost (blue, data-driven), Risk Reduction (amber, data-driven), Identity Protection (purple, static placeholder), Upcoming Payment (navy, static placeholder) |
| `CreditManagerChips` | none (static) | Horizontal scrollable chip row: Calendar, Goals, Simulator, Upgrade. Goals→diagnostic, Simulator→paths, others→toast |
| `OpportunityCards` | none (static) | 2 blue VortexCards: Saving Opportunity→/auto, Grade Increase→/diagnostic |
| `DebtSummary` | `accounts: AccountResponse[], isLoading` | White card with total debt, accounts grouped by type with per-group UtilizationMeter, "Build My Payoff Plan" CTA |

### Test Helper

- `mockQueryResult<T>()` added to `src/test/test-utils.tsx` — generic React Query mock factory eliminating `as unknown as ReturnType<>` boilerplate
- Profile page test (`src/app/(protected)/profile/__tests__/page.test.tsx`) refactored to use new helper

### CSS Specs
- Section headings: `font-display font-[800]`, "Take action today" at 34px, "Debt Payoff Planner" at 20px
- VortexCard labels: `text-[10px] font-bold uppercase tracking-[1.5px] text-white/70`
- VortexCard descriptions: `text-[15px] font-semibold text-white`
- Debt card: `bg-white rounded-[18px] shadow-sm border border-black/[0.04] p-5`
- Chip style: `px-4 py-2 rounded-[20px] text-[13px] font-medium border-[1.5px]`
- Active chip: `bg-black text-white border-black`
- Progress bar: `h-[5px] rounded-full bg-white/20` track, `bg-white` fill

### Tests (20 new, 257 total)
- 5 action-cards tests (4 cards rendered, loading skeletons, navigation, toast on placeholder, null data)
- 6 debt-summary tests (total sum, grouping, UtilizationMeter, empty state, loading, CTA toast)
- 5 credit-manager-chips tests (4 chips, Goals→diagnostic, Simulator→paths, Calendar→toast, Upgrade→toast)
- 4 page tests (all sections rendered, loading skeletons, empty states, active path progress)

---

## Landing Page

### Design Tokens (added to tailwind.config.ts)
- `cyan-accent: "#00D4FF"` — gradient endpoints, accent highlights
- `gray-1/2/3: "#F5F5F7"/"#E8E8EA"/"#D1D1D6"` — section backgrounds
- `section/section-md/section-sm: "40px"/"32px"/"28px"` — responsive curved section radius

### Curved Sections
Shared `CurvedSection` component extracts repeated pattern: `mx-3 rounded-[40px] overflow-hidden shadow-lg -mt-5`. Three variants: `light` (white), `dark` (navy), `gray` (gray-1). Responsive radius: 40px desktop → 32px md → 28px sm.

### GSAP Inventory
All animations use GSAP 3 (`gsap` npm package):
- **ScrollTrigger**: reveal on scroll (`start: "top 88%"`), parallax (`scrub: 1-2`)
- **ScrollToPlugin**: smooth scroll to section IDs via `scrollToSection()` helper
- **Safety pattern**: `useGsapContext(ref, setup, onReducedMotion?)` hook manages `gsap.context()` lifecycle, `ScrollTrigger` registration, cleanup, and reduced-motion guard. Components do NOT call `gsap.registerPlugin()` directly — central registration in `landing-page.tsx` and `use-gsap-context.ts`.
- **Reduced motion**: `useReducedMotion()` hook (shared, app-wide) wraps `matchMedia` with change listener. `useGsapContext` consumes it internally. No inline `matchMedia` checks in components.

### Shared Hooks (app-wide, in `src/hooks/`)
- **useReducedMotion**: returns boolean, listens for runtime OS preference changes
- **useGsapContext**: `(ref, setup, onReducedMotion?) → void` — scoped GSAP context with automatic cleanup

### Reusable Components
- **GaugeRing**: SVG circle gauge with gradient stroke, CSS `stroke-dashoffset` transition, `useId()` for unique gradient. Props: `percentage`, `triggered`, `size`, `strokeWidth`
- **ComboScore**: Digit roller (0-9 strips per digit), CSS `translateY`, staggered 200ms delay, `DIGIT_HEIGHT_PX` constant. Props: `digits[]`, `triggered`
- **FloatingCreditCard**: `forwardRef` card with variant (light/dark/blue), consolidated variant style record (card/dot/pill/label). Props: `variant`, `score`, `label`, `className`
- **SimulatorPhone**: Phone frame with notch, 5 scrolling screens, GSAP yoyo auto-scroll, scoped context + stale ref cleanup
- **FeatureChecklist**: Checkmark bullet list with light/dark variants, used in 4 sections. Props: `items[]`, `variant`
- **SECTION_IDS**: Constants object in `landing-constants.ts` — coordinates nav links with section `id` attributes

### Section Components (8 sections)
1. **LandingHero**: Full-viewport, 6 floating cards with parallax, staggered fade-in, 2 CTAs
2. **LandingDiagnostic**: GaugeRing + ComboScore + 5 factor badges with sin/cos parallax
3. **LandingSimulator**: SimulatorPhone + 6 floating data chips, ScrollTrigger starts auto-scroll
4. **LandingDisputes**: 3 dispute cards with fan animation (rotation + y offset, scrub 1)
5. **LandingCards**: 5 credit cards with scanlines, brand names, match tags, parallax scrub 2
6. **LandingStats**: 4 animated counters (GSAP proxy `{v:0}` → target, once)
7. **LandingCTA**: 4 floating rectangles with parallax, "Start Building" → `/sign-up`
8. **LandingFooter**: Static black footer, `rounded-t-[40px]`, logo + 4 links + disclaimer

### Navigation
- **LandingNav**: Sticky glassmorphism nav, rAF-throttled hide-on-scroll, `SECTION_IDS` constants, 4 section links, Log In → `/sign-in`, Get Started → `scrollToSection('cta')`, mobile menu with `aria-expanded`

### Tests (18 new, 290 total)
- 5 landing-nav tests (section links, Log In href, Get Started, mobile aria, menu closed)
- 4 landing-hero tests (headings, subtitle, CTAs, 6 floating cards)
- 3 landing-diagnostic tests (heading, gauge SVG circles, 5 factor badges)
- 2 combo-score tests (digit strip count, 0-9 spans per strip)
- 4 landing-page tests (section IDs, nav, footer, hero)

---

## Implementation Notes (5.5 — Visual Modernization)

### Vortex Card Redesign
- **Old:** Complex CSS with SVG `feTurbulence` noise textures in `::after` pseudo-elements, `@keyframes vpulse` animation (8–10s pulse cycles), double pseudo-element stacking (`::before` gradient + `::after` noise). ~128 lines.
- **New:** Clean dark gradients (`linear-gradient(135deg, ...)`) with subtle radial glow via single `::after` pseudo-element. ~98 lines. No animations, no noise textures.
- Variants: blue (`#0F172A→#1E3A5F`), amber (`#1C1108→#3D2408`), purple (`#1A0B2E→#2D1B4E`), navy (`#0A0A1A→#111827`)
- CSS module: `src/styles/vortex.module.css`

### Bureau Score Strip — SVG Arc Gauge
- Parametric SVG arc: 240° sweep (150°→390°), radius 82, center (100,100), viewBox `0 0 200 170`
- Score-to-arc ratio: `(score - 300) / 550` clamped to [0,1]
- Tier colors: ≥740 green (`#22C55E`), ≥670 blue (`#3B82F6`), ≥580 amber (`#F59E0B`), <580 red (`#EF4444`)
- Tier labels: Excellent, Good, Fair, Poor — displayed as pill badge overlaid on arc center
- Tab bar: pill segmented control (`bg-[#f0f0f0] rounded-full`) replacing underline tabs
- Empty state: dashed circle with SVG plus icon, `data-testid="add-score-{bureau}"`
- Component: `src/components/scores/bureau-score-strip.tsx`

### Action Card Labels
- Changed from ALL CAPS (`"POTENTIAL SCORE BOOST"`) to Title Case (`"Score Boost"`)
- Per-variant accent colors: blue→`text-blue-400`, amber→`text-amber-400`, purple→`text-violet-400`, navy→`text-indigo-400`
- Chevron arrow added to all cards (circular `bg-white/10`, SVG chevron)
- Progress format: `"3/5"` (no "actions" suffix)

### CSS Spec Updates
- VortexCard labels: `text-[11px] font-semibold uppercase tracking-[1.5px]` with per-variant accent color (was: `text-[10px] font-bold uppercase tracking-[1.5px] text-white/70`)
- VortexCard descriptions: `text-[16px] font-semibold text-white` (was: `text-[15px]`)
- Chevron indicators: `w-8 h-8 rounded-full bg-white/10` with SVG path chevron — used in ActionCards, DiagnosticVortex, CreditBuilderSummary empty state
