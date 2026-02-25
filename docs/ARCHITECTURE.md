# Scorecard — Architecture Reference

> Source: Technical Specification v1.0, February 2026
> Scope: Stack decisions, project structure, backend conventions, AI abstraction layer

---

## Technology Stack

| Layer | Technology | Rationale |
|---|---|---|
| Frontend | Next.js 14+ (React, TypeScript) | Componentizes existing UI; React Native bridge for iOS |
| Backend | FastAPI (Python 3.11+) | AI-native; async; auto-generated OpenAPI docs |
| Database | PostgreSQL 16 + Redis 7 | ACID relational integrity for credit data; caching layer |
| AI Layer | Anthropic Claude API (abstracted) | Structured output quality; swappable to self-hosted later |
| Hosting (Demo) | Vercel (frontend) + Railway (backend, DB, Redis) | Fast deploy; handles 10K users; Docker-ready for AWS |
| Hosting (Scale) | AWS ECS + RDS + ElastiCache | SOC 2 path; VPC isolation; fine-grained IAM |
| Authentication | Clerk | MFA from day one; compliance documentation |
| iOS Transition | React Native | Shares business logic with Next.js; 2-3 month port |

## Frontend Architecture

**App Router structure.** Each major tab (Profile, Home, Auto, Cards, Loans) is a route group. Score Builder and Credit Builder are nested routes. All components use TypeScript strict mode.

**Component library.** Extract every reusable UI element into a shared library with typed props: vortex cards, glassmorphism tabbar, bureau score strips, offer cards, factor gauges, progress dots, notification cards.

**State management.** Zustand for global state (user profile, active scores, dispute status). React Query (TanStack Query) for all server state, caching, and background refetching. No Redux.

**Styling.** Tailwind CSS with custom theme matching design tokens. CSS modules or Framer Motion for complex animations (vortex pulse, iridescent tabbar glow). Existing keyframe animations port directly.

**Accessibility.** WCAG 2.1 AA from day one. ARIA labels on all interactive elements. Screen reader alternatives for score displays. Text fallbacks for color-only indicators.

## Backend Architecture

**Modular monolith.** Each feature area (disputes, credit building, approvals, monitoring) gets its own router module with dedicated service and repository layers. Easy extraction to microservices later without premature complexity.

**API versioning.** Prefix all routes with `/api/v1/`. Non-negotiable for fintech — breaking changes disrupt partner integrations and mobile clients.

**Request validation.** Pydantic v2 models for all request/response schemas. Explicit type constraints, length limits, and regex patterns on all credit data fields.

**Background tasks.** Celery with Redis broker for async operations: dispute letter generation, score recalculation, regulatory feed parsing, notification scheduling. Never block the API response cycle.

**Error handling.** Structured error responses with error codes, human-readable messages, and correlation IDs. Financial operations never return generic 500 errors.

## AI Abstraction Layer

All AI interactions pass through a unified service interface decoupling business logic from any model provider.

**Interface contract.** Define `CreditAIService` abstract class with methods:
- `generate_dispute_letter()`
- `calculate_paths()`
- `simulate_score_impact()`
- `generate_guidance()`

Each method accepts structured input objects and returns structured output objects. The underlying model is a configuration choice.

**Prompt management.** All prompts stored as versioned templates in a dedicated directory, not inline. Each prompt has a version number, changelog, and test cases. Prompt changes go through code review.

**Output validation.** Every AI response validated against a Pydantic schema before use. Catch malformed JSON, hallucinated field names, out-of-range values. Retry or fall back gracefully.

**Cost tracking.** Log token usage per request per feature. Informs economic viability at scale and identifies prompt optimization targets.

## iOS Transition Strategy

**API contract as bridge.** FastAPI backend serves web and mobile identically. OpenAPI spec becomes the contract React Native codes against. No backend changes for iOS launch.

**Business logic in the API, not the frontend.** Score simulation, path generation, dispute workflows, compliance validation — all backend. Frontend is a rendering layer.

**Component mapping.** Maintain a correspondence map between React (web) and React Native (iOS). Same prop interfaces, native implementations for glassmorphism tabbar, vortex cards, and gauges.

**Phased rollout.** v1: Capacitor wrapper around web app → App Store immediately. v2: Native React Native replaces wrapper.

**iOS-specific:** Apple App Store scrutiny on financial apps (all disclosures, terms, privacy links required). APNs integration for push notifications via backend provider abstraction. Face ID/Touch ID as MFA factors via Clerk.
