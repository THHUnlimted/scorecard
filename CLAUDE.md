# CLAUDE.md — Scorecard Project Instructions

Scorecard is a consumer fintech app for credit improvement: automated disputes, personalized multi-path credit building, and pre-approval matching with affiliate monetization. Target: 10K-user web demo with iOS transition path.

---

## Project Structure

```
scorecard/                               ← GitHub repo root (C:/Users/micha/scorecard/)
├── CLAUDE.md                            ← You are here
├── README.md                            ← Project overview + quickstart
├── .gitignore                           ← Python, Node, env, IDE, Docker, test artifacts
├── .gitattributes                       ← Enforces LF line endings
├── docs/                                ← Specifications and reference
│   ├── ARCHITECTURE.md                  ← Stack, backend conventions, AI abstraction, iOS strategy
│   ├── AUTH_SECURITY.md                 ← Clerk config, MFA, sessions, SOC 2 readiness
│   ├── COMPLIANCE.md                    ← CROA provisions, prohibited actions, language filter
│   ├── COMPONENT_MAP.md                 ← Tool decisions: 16 dropped, 12 kept, 14 added
│   ├── CREDIT_INTELLIGENCE.md           ← Score simulation, paths, progress tracking, recalculation
│   ├── DATABASE.md                      ← PostgreSQL schema, RLS, audit logging, encryption, Alembic
│   ├── DESIGN_SYSTEM.md                 ← Design tokens, component specs, UI fidelity rules
│   ├── DISPUTE_ENGINE.md               ← Letter generation, state machine, bureau gap detection
│   ├── FEATURES.md                      ← Payment reminders, pre-approval matching, regulatory monitoring
│   └── PHASES.md                        ← Development phases, acceptance criteria, current position
├── scorecard-web/                       ← Next.js frontend (Clerk auth, dispute UI, React Query)
└── scorecard-api/                       ← FastAPI backend (dispute engine, letters, gap detection)
```

**GitHub repo:** `https://github.com/molatunji3/scorecard` (private)
**Current tag:** `v0.2.0` (Phase 2 complete)

## Read Before You Build

**Before every task**, read the guiding files in `docs/` relevant to that task. Do not assume context.

| If the task involves... | Read these files first |
|---|---|
| UI components, styling, animations | `docs/DESIGN_SYSTEM.md` + `docs/ARCHITECTURE.md` |
| Authentication, routes, middleware | `docs/AUTH_SECURITY.md` |
| FastAPI backend, API routes | `docs/ARCHITECTURE.md` + `docs/DATABASE.md` |
| Database schema, migrations | `docs/DATABASE.md` |
| Dispute letters, workflows, state machine | `docs/DISPUTE_ENGINE.md` + `docs/COMPLIANCE.md` |
| Score simulation, credit paths | `docs/CREDIT_INTELLIGENCE.md` |
| Notifications, matching, monitoring | `docs/FEATURES.md` |
| Tool/library selection | `docs/COMPONENT_MAP.md` |
| What to build next | `docs/PHASES.md` |

---

## Standing Rules

1. **All output goes to `scorecard-web/` or `scorecard-api/`.** No exceptions. Never leave generated files in the project root or temporary directories.
2. **The tech stack, design system, and regulatory constraints in the guiding files are non-negotiable** unless Mike explicitly changes them.
3. **Verify before declaring done.** Every step must pass its build/lint/test check. For Next.js work: `pnpm build` must pass. For FastAPI work: `pytest` must pass inside the Python 3.12 Docker container.
4. **Preserve visual fidelity.** The HTML prototype IS the spec. Componentize what exists, do not redesign.
5. **Update guiding files after every phase.** CLAUDE.md, `docs/PHASES.md`, and relevant domain files must reflect implementation decisions, discovered constraints, and lessons learned. The guiding files are the persistent memory of the project.
6. **Every error report finding that changes how future code should be written must be reflected in the relevant guiding file.** If the same issue is discovered twice, the guiding files failed.

---

## Environment Assumptions

These are known constraints and lessons from previous build steps. Follow them to avoid repeating resolved issues.

### Next.js / Clerk (Frontend)
- pnpm is the package manager (install globally if missing: `npm install -g pnpm`)
- All pages using `auth()` or `currentUser()` must use `export const dynamic = "force-dynamic"` to prevent Clerk prerender errors
- ClerkProvider in root layout is conditional — skipped during static prerender when no valid `pk_` key exists
- Real Clerk keys go in `.env.local` (gitignored). Placeholders in `.env` (committable). Template in `.env.local.example`
- `@clerk/nextjs` pinned to `^6.12.0` (currently installed at 6.38.2)
- `/_not-found` always statically prerenders — root layout must handle missing Clerk keys gracefully
- React Query v5 provider configured with staleTime: 60s, retry: 1, refetchOnWindowFocus: false
- Typed API client in `src/lib/api-client.ts` — all backend schemas have TypeScript equivalents
- Design tokens in Tailwind config but fonts (Playfair Display, Inter) not yet loaded via next/font

### FastAPI / Python (Backend)
- Target runtime: **Python 3.12.x** (enforced in Docker test container)
- Dev machine runs 3.14 — **do not use Python 3.13+ features** (code must run on 3.12)
- `Dockerfile.test` exists for running tests in 3.12: `docker build -f Dockerfile.test -t scorecard-test:3.12 .`
- `pip install` requires `--break-system-packages` flag
- Great Expectations 0.18.22 works on 3.12 but NOT on 3.14 (uses removed `ast.Str`)
- `pyproject.toml` has `requires-python = ">=3.12"` — upper bound enforced by Docker, not pip

### Database Roles
- **`scorecard`** — superuser, for schema migrations and admin only. **NEVER use for application connections** (bypasses all RLS policies — this is PostgreSQL by design, cannot be overridden)
- **`scorecard_app`** — non-superuser, for all application and test connections. RLS policies apply.
- Production `DATABASE_URL` must use `scorecard_app`. If it uses `scorecard`, every user can see every other user's data.
- The RLS context (`SET LOCAL app.current_user_id`) is transaction-scoped. After `db.commit()`, it's cleared. The `after_begin` event listener in `app/database.py` automatically re-sets it. Do not call `set_rls_user()` manually in endpoints — it's handled by the `get_db()` dependency.
- `set_rls_user()` is dialect-aware: no-op on SQLite, enforced on PostgreSQL.

### Known Security Gap (Pre-Phase 3)
- Backend does **NOT** verify Clerk JWT tokens. User identity comes from `user_id` query parameters, which any client can fabricate.
- RLS filters by the passed user_id, but the user_id itself is unverified — attacker-controlled.
- Two xfail tests in `tests/test_auth_gap.py` document this gap (`strict=True` — will break build when auth is implemented).
- **Phase 3 Step 3a must implement Clerk JWT verification middleware** before any user-facing deployment. This is non-negotiable for CROA compliance.

### Testing
- Unit tests: `pytest tests/ --ignore=tests/integration` (SQLite, no Docker needed)
- Integration tests: `pytest tests/integration/` (Docker Postgres + Redis required, connect as `scorecard_app`)
- Full test run in 3.12 container: `docker run --rm --network=host scorecard-test:3.12 pytest tests/ --ignore=tests/integration -v`
- Test inventory: `tests/TEST_INVENTORY.md` (335 total: 313 pass + 2 xfail + 20 integration)
- SQLite debt: `tests/SQLITE_DEBT.md` (6 documented workarounds)
- xfail tests: auth gap (2 tests) — intentional, must not be removed until JWT verification is implemented

### General
- TypeScript strict mode is enabled and must stay enabled
- Tailwind CSS with custom theme matching design tokens in `docs/DESIGN_SYSTEM.md`
- No raw SQL in application code — use Alembic for migrations, SQLAlchemy for queries
- Every AI-generated user-facing string must pass through the compliance language filter (see `docs/COMPLIANCE.md`)
- Single error format on all API endpoints: `{"error_code": "...", "message": "...", "correlation_id": "..."}`

### Local Development Environment (Windows)
- Canonical working directory: `C:/Users/micha/scorecard/` (the git repo)
- The old `Deliverables/` directory at `~/.claude/projects/Scorecard/` is archived — do not write code there
- GitHub CLI (`gh`) installed at `C:\Program Files\GitHub CLI\gh.exe` — authenticated as `molatunji3`
- Line endings: `.gitattributes` enforces LF everywhere. Windows CRLF warnings are cosmetic.
- Docker Compose stack in `scorecard-api/`: PostgreSQL 16, Redis 7, Gotenberg 8
- Branch strategy: `phase-3/step-3a` through `phase-3/step-3g`, merge to `main` after CI passes
- Branch protection on `main`: require PRs, block force pushes, restrict deletions. Status checks added after Step 3a CI/CD setup.

---

## Backend Structure (As Built — Phase 2)

```
scorecard-api/
├── app/
│   ├── ai/                  # AI abstraction layer
│   │   ├── prompts/         # Versioned prompt templates (app/ai/prompts/disputes/v1/)
│   │   └── services/        # CreditAIService ABC → ClaudeDisputeService
│   ├── models/              # SQLAlchemy models with RLS, continuum versioning
│   ├── routers/             # FastAPI route modules (workflow, letters, gaps, health)
│   ├── schemas/             # Pydantic v2 request/response models
│   ├── services/            # Business logic (workflow, letters, gap_detection, encryption, compliance)
│   └── database.py          # Session management, RLS context, after_begin listener
├── migrations/              # Alembic (5 migrations, single head)
├── tests/
│   ├── integration/         # Docker Postgres tests (RLS, encryption, E2E lifecycle)
│   ├── test_*.py            # Unit tests (SQLite)
│   ├── SQLITE_DEBT.md       # 6 documented SQLite workarounds
│   └── TEST_INVENTORY.md    # Complete test reconciliation
├── Dockerfile.test          # Python 3.12 test container
└── pyproject.toml           # Dependencies, requires-python >= 3.12
```

### API Endpoints (19 total)
- Health: `GET /api/v1/health`
- Disputes: `GET /api/v1/disputes` (list by user)
- Workflow: `GET /disputes/{id}/state`, `POST /disputes/{id}/transition`, `GET /disputes/{id}/history`
- Letters: `POST /letters/validate`, `POST /letters/render`, `POST /letters/{id}/export-pdf`, `GET /letters/{id}`, `GET /letters/instances/{id}/letters`, `GET /letters/{id}/download/docx`, `GET /letters/{id}/download/pdf`
- Gaps: `GET /gaps`, `GET /gaps/{id}`, `POST /gaps/prefill`, `PATCH /gaps/{id}/dismiss`

### Existing AI Abstraction Methods
- `generate_dispute_letter()` — implemented in ClaudeDisputeService
- `calculate_paths()` — stub on CreditAIService ABC (Phase 3)
- `simulate_score_impact()` — stub on CreditAIService ABC (Phase 3)
- `generate_guidance()` — stub on CreditAIService ABC (Phase 3+)

---

## Version Control & GitHub

**Repo:** `https://github.com/molatunji3/scorecard` (private)

**Use the `gh` CLI for all GitHub operations** — committing, pushing, creating PRs, creating branches. The GitHub MCP server's write operations failed during repo initialization (token scope issue). Read operations are untested. Until the MCP is verified, `gh` is the standard tool.

```bash
# Common operations
gh pr create --title "Step 3a: Clerk JWT + CI/CD" --body "..."
gh pr list
gh pr merge <number>
```

**Branch strategy:** One branch per step, merge to `main` via PR after CI passes.
```
main
├── phase-3/step-3a
├── phase-3/step-3b
├── ...
└── phase-3/patch
```

**Tags:** `v0.2.0` = Phase 2 complete. `v0.3.0` = Phase 3 complete.

**Branch protection on `main`:**
- ✅ Restrict deletions
- ✅ Require PR before merging
- ✅ Block force pushes
- ⬜ Require status checks to pass (enable after Step 3a CI/CD)

---

## MCP Servers

Use these when available in the session:

| Server | Use For | Status |
|---|---|---|
| **PostgreSQL** | Direct DB queries during development/debugging | ✅ Active — `crystaldba/postgres-mcp` via Docker, connects as superuser (`scorecard`). Requires Docker Compose running. |
| **Redis** | Inspect Celery broker state, queue debugging | ✅ Active — `redis-mcp-server` via uvx, `redis://localhost:6379/0` |
| **Context7** | Looking up current Next.js, Clerk, FastAPI, and library APIs instead of relying on training data | Available |
| **Agent Browser** | End-to-end testing of auth flows and UI in a real browser session | Available |
| **Sequential Thinking** | Breaking down complex multi-step tasks before executing | Available |
| ~~**GitHub**~~ | ~~Committing code, creating PRs, reading repo state~~ | **❌ Failed — use `gh` CLI instead** |

**Prefer Context7 over training data** for any API usage questions (Clerk methods, Next.js App Router patterns, FastAPI decorators). Training data may be outdated.

---

## Current Position

See `docs/PHASES.md` for full detail. Summary:

```
Phase 1: Foundation
  ✅ Step 1 — Next.js scaffold + Clerk auth + 2FA gate
  ⏭️ Step 2 — Componentize HTML prototype (skipped — dispute UI built in Phase 2)
  ✅ Step 3 — FastAPI backend (built during Phase 2)
  ✅ Step 4 — Core database schema with RLS (built during Phase 2)
  ⏳ Step 5 — CI/CD pipeline (GitHub repo live + branch protection, workflows pending Step 3a)

Phase 2: Dispute Engine — COMPLETE
  ✅ Steps 2a–2g + patches — 335 tests, clean build
  Tagged v0.2.0 on GitHub

Phase 3: Credit Building Intelligence — NEXT
```
