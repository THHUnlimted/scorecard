# Scorecard

Consumer fintech application for credit improvement: automated dispute filing, personalized multi-path credit building strategies, and pre-approval matching with affiliate monetization.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 14, TypeScript strict, Tailwind CSS, Clerk auth |
| Backend | FastAPI, Python 3.12, SQLAlchemy, Celery |
| Database | PostgreSQL 16, Redis 7 |
| AI | Anthropic Claude API (abstracted) |
| Hosting | Vercel (frontend) + Railway (backend, DB, Redis) |
| Testing | pytest (933 tests), Vitest, pnpm build |

## Quick Start

### Frontend
```bash
cd scorecard-web
pnpm install
cp .env.local.example .env.local  # Add your Clerk keys
pnpm dev
```

### Backend
```bash
cd scorecard-api
docker compose up -d  # PostgreSQL 16, Redis 7, Gotenberg 8
pip install -e ".[dev]"
alembic upgrade head
pytest
```

### Run tests in target runtime
```bash
cd scorecard-api
docker build -f Dockerfile.test -t scorecard-test:3.12 .
docker run --rm --network=host scorecard-test:3.12 pytest tests/ --ignore=tests/integration -v
```

## Documentation

All specifications live in [`docs/`](docs/):
- [Architecture](docs/ARCHITECTURE.md) — Stack, conventions, AI abstraction, deployment strategy
- [Phases](docs/PHASES.md) — Development timeline and current status
- [Database](docs/DATABASE.md) — Schema, RLS, encryption, Alembic
- [Dispute Engine](docs/DISPUTE_ENGINE.md) — Letters, state machine, gap detection
- [Credit Intelligence](docs/CREDIT_INTELLIGENCE.md) — Score simulation, paths, diagnostics
- [Products](docs/PRODUCTS.md) — Card criteria database, approval matching
- [Design System](docs/DESIGN_SYSTEM.md) — Tokens, components, UI specs
- [Features](docs/FEATURES.md) — Notifications, payment reminders, monitoring
- [Auth & Security](docs/AUTH_SECURITY.md) — Clerk, MFA, sessions, SOC 2 readiness
- [Compliance](docs/COMPLIANCE.md) — CROA provisions, language filter

## Current Status

**Phase 4 (Diagnostic Intelligence & Product Matching) — Complete.** Tagged v0.4.0. Phase 5 (Deployment & Production Readiness) is next.

62 API endpoints, 872 backend + 60 integration + 122 frontend = 933 total tests.

See [CLAUDE.md](CLAUDE.md) for agent onboarding and [docs/PHASES.md](docs/PHASES.md) for full timeline.
