# Scorecard — Development Phases

> Source: Technical Specification v1.0, February 2026
> Scope: Phase timeline, deliverables, acceptance criteria, dependency chain

---

## Phase 1: Foundation (Weeks 1–4)

| Deliverable | Acceptance Criteria |
|---|---|
| Next.js project with TypeScript strict + Tailwind | `pnpm build` passes, strict mode enabled |
| Componentize HTML prototype into React | All design tokens preserved, visual fidelity verified against prototype |
| FastAPI backend with PostgreSQL + Redis on Railway | Health check endpoint responds, DB migrations run |
| Clerk authentication (email + MFA) | Sign-in/sign-up flow works, 2FA gate enforced, middleware protects routes |
| Core database schema | users, accounts, tradelines, scores tables with RLS enabled |
| CI/CD pipeline | Automated tests + linting run on every PR |

**Status:** Step 1 (auth scaffold) complete. Step 2 (componentization) next.

---

## Phase 2: Dispute Engine (Weeks 5–8)

| Deliverable | Acceptance Criteria |
|---|---|
| AI abstraction layer + Claude API integration | `CreditAIService` interface with generate_dispute_letter() working |
| Dispute letter generation (all 5 types) | Templates produce valid letters, compliance validation passes |
| Dispute state machine with lifecycle tracking | All state transitions work, audit log records every change |
| Bureau gap detection + cross-bureau filing | Gaps detected on resolution, pre-filling works |
| Credit Builder timeline UI with real data | Matches prototype visual pattern, live data populates |

**Depends on:** Phase 1 complete (auth, schema, component library)

---

## Phase 3: Credit Building Intelligence (Weeks 9–12)

| Deliverable | Acceptance Criteria |
|---|---|
| Path generation engine (Recommended/Faster/Risky) | Three distinct strategies generated per user profile |
| Path progress tracking + step sequencing | Timeline UI works, dependencies enforced, branching on failure |
| CROA compliance guardrails + language filtering | Prohibited phrases blocked, guarantee language filtered, all tests pass |
| Score simulation with range-based predictions | Per-model estimates with confidence indicators and disclaimers |
| Path recalculation triggers | Material changes detected, diff-based UI updates |

**Depends on:** Phase 2 complete (AI layer, dispute engine, timeline UI)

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
  ⬜ Step 2 — Componentize HTML prototype
  ⬜ Step 3 — FastAPI backend + PostgreSQL + Redis
  ⬜ Step 4 — Core database schema
  ⬜ Step 5 — CI/CD pipeline
```
