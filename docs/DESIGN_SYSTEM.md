# Scorecard — Design System Reference

> Source: Technical Specification v1.0, February 2026
> Scope: Design tokens, component specifications, UI fidelity requirements
> Last updated: 2026-02-27 (Step 3f-patch — test framework, stabilization fixes)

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
- **Approval Badge System** — Outstanding, Very Good, Good, Fair badges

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
- **approval-badge.tsx** — Outstanding/VeryGood/Good/Fair badge with color coding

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
