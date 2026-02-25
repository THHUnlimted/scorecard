# Scorecard

Consumer fintech application for credit improvement: automated dispute filing, personalized multi-path credit building strategies, and pre-approval matching with affiliate monetization.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 14, TypeScript strict, Tailwind CSS, Clerk auth |
| Backend | FastAPI, Python 3.12, SQLAlchemy, Celery |
| Database | PostgreSQL 16, Redis 7 |
| AI | Anthropic Claude API (abstracted) |
| Testing | pytest (335 tests), pnpm build |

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
- [Architecture](docs/ARCHITECTURE.md) — Stack, conventions, AI abstraction
- [Phases](docs/PHASES.md) — Development timeline and current status
- [Database](docs/DATABASE.md) — Schema, RLS, encryption, Alembic
- [Dispute Engine](docs/DISPUTE_ENGINE.md) — Letters, state machine, gap detection
- [Credit Intelligence](docs/CREDIT_INTELLIGENCE.md) — Score simulation, paths
- [Design System](docs/DESIGN_SYSTEM.md) — Tokens, components, UI specs

## Current Status

**Phase 2 (Dispute Engine) — Complete.** Phase 3 (Credit Building Intelligence) is next.

See [CLAUDE.md](CLAUDE.md) for agent onboarding and [docs/PHASES.md](docs/PHASES.md) for full timeline.
