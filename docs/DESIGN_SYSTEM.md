# Scorecard — Design System Reference

> Source: Technical Specification v1.0, February 2026
> Scope: Design tokens, component specifications, UI fidelity requirements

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
```
