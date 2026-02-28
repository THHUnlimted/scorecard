# Scorecard — Component Map (Tool Decisions)

> Source: Open Source Component Map Review, February 2026
> Scope: Consolidated tool decisions — what to use, what to drop, what to add
> Last updated: 2026-02-25 (post-repo initialization — version control tools added)

---

## Summary: 16 Dropped · 12 Retained · 14 Added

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
| | SHAP | KEEP | Explainability for predictions | ⬜ Phase 3 |
| | scikit-learn | KEEP | For later regression model | ⬜ Phase 3+ |
| | LightGBM/XGBoost | ADD | Nonlinear feature interactions | ⬜ Phase 3+ |
| | FICO factor research | ADD | Rule-based foundation for demo phase | ⬜ Phase 3 |
| **Credit Paths** | OPA | DROP | K8s admission control, not business rules | — |
| | Cerbos | DROP | Authorization engine, wrong category | — |
| | OpenFisca | DROP | Heavy rules-as-code, overkill | — |
| | json-rules-engine | KEEP | Pattern reference for rules-as-data | ⬜ Reference only |
| | durable-rules | ADD | Lightweight Python rule engine | ⬜ Phase 3 |
| | Pydantic + YAML | ADD | Rules as versioned config with pytest | ✅ In use (compliance YAML) |
| **Progress Tracking** | Habitica | DROP | Too large, domain mismatch | — |
| | Temporal | DROP | Still overkill | — |
| | XState | KEEP | Step sequence visualization | ⬜ Not yet used |
| | Celery Beat | ADD | Scheduled checks, reminders, streaks | ✅ In use (FCRA timers) |
| | Task dependency patterns | ADD | Study Linear/Todoist models | ⬜ Phase 3 |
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
| | GitHub Actions | ADD | CI/CD — pytest in 3.12, pnpm build, alembic heads | ⬜ Phase 3 Step 3a |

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

### Planned (Phase 4+)
**Python backend:** scikit-learn, LightGBM/XGBoost (trained model), pandas (structured comparison)

**Infrastructure:** Novu (notifications), pgAudit (DB audit), changedetection.io, RSSHub

**Frontend:** XState (state machine visualization)

### References only (not direct deps)
json-rules-engine, moov-io/metro2, Prefect, OWASP ASVS/Cheat Sheets, CFPB templates/API, Credit Karma/NerdWallet patterns, task dependency patterns
