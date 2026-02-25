# Scorecard — Component Map (Tool Decisions)

> Source: Open Source Component Map Review, February 2026
> Scope: Consolidated tool decisions — what to use, what to drop, what to add

---

## Summary: 16 Dropped · 12 Retained · 14 Added

---

## Master Decision Table

| Component | Tool | Action | Reason |
|---|---|---|---|
| **Dispute Letters** | docassemble | DROP | Full framework, redundant with FastAPI + Next.js |
| | docxtpl | KEEP | Right-weight Python docx templating |
| | WeasyPrint | DROP | Painful system deps for Docker containers |
| | Gotenberg | ADD | Containerized doc conversion, zero dep headaches |
| | python-docx | ADD | Granular document control alongside docxtpl |
| | CFPB letter templates | ADD | Basis for template structure |
| **Dispute Workflow** | Temporal | DROP | Enterprise scale, wrong for 10K users |
| | XState | KEEP | State machine visualization |
| | transitions (Python) | KEEP | Backend state machine, source of truth |
| | sqlalchemy-continuum | KEEP | Model versioning, tracks all changes |
| | pgAudit | KEEP | Database-level audit logging |
| **Bureau Gaps** | DataComPy | DROP | Dev tool, not production comparison |
| | data-diff | DROP | Compares DB tables, not credit data |
| | Great Expectations | KEEP | Data quality expectation suites |
| | moov-io/metro2 | KEEP | Metro 2 format reference |
| | thefuzz | ADD | Fuzzy creditor name matching |
| | pandas | ADD | Structured comparison with domain rules |
| **Score Simulation** | scorecardpy | DROP | Lender risk scoring, wrong problem |
| | OptBinning | DROP | Lender risk scoring, wrong problem |
| | SHAP | KEEP | Explainability for predictions |
| | scikit-learn | KEEP | For later regression model |
| | LightGBM/XGBoost | ADD | Nonlinear feature interactions |
| | FICO factor research | ADD | Rule-based foundation for demo phase |
| **Credit Paths** | OPA | DROP | K8s admission control, not business rules |
| | Cerbos | DROP | Authorization engine, wrong category |
| | OpenFisca | DROP | Heavy rules-as-code, overkill |
| | json-rules-engine | KEEP | Pattern reference for rules-as-data |
| | durable-rules | ADD | Lightweight Python rule engine |
| | Pydantic + YAML | ADD | Rules as versioned config with pytest |
| **Progress Tracking** | Habitica | DROP | Too large, domain mismatch |
| | Temporal | DROP | Still overkill |
| | XState | KEEP | Step sequence visualization |
| | Celery Beat | ADD | Scheduled checks, reminders, streaks |
| | Task dependency patterns | ADD | Study Linear/Todoist models |
| **CROA Guardrails** | OPA | DROP | Wrong tool for compliance rules |
| | OWASP ASVS | KEEP | Security verification standard |
| | OWASP Cheat Sheets | KEEP | Security implementation patterns |
| | Pydantic + pytest | ADD | Custom compliance test suite |
| **Recalculation** | Temporal | DROP | Third appearance, same verdict |
| | Prefect | KEEP | Pattern reference for idempotent tasks |
| | Celery | ADD | Already in stack, trigger via events |
| **Reminders** | Novu | KEEP | Multi-channel notification platform |
| | APScheduler | DROP | Redundant with Celery Beat |
| | ntfy | DROP | Redundant with Novu |
| | Celery Beat | KEEP | Recurring reminder jobs |
| **Pre-Approval** | SuiteCRM | DROP | CRM, wrong abstraction |
| | Frappe CRM | DROP | CRM, same mismatch |
| | PostgreSQL matching | ADD | SQL queries with scoring logic |
| | Credit Karma/NerdWallet | ADD | Study public patterns for data model |
| | Meilisearch | ADD | Faceted search if catalog grows |
| **Regulatory** | changedetection.io | KEEP | Web page change monitoring |
| | RSSHub | KEEP | Unified RSS feeds |
| | CFPB data API | ADD | Structured federal regulatory data |

---

## Retained Stack (What You're Actually Using)

**Python backend:** transitions, docxtpl, python-docx, Great Expectations, thefuzz, pandas, durable-rules, Pydantic, Celery/Beat, sqlalchemy-continuum, scikit-learn (later), SHAP (later), LightGBM (later)

**Infrastructure:** Gotenberg (Docker), Novu, pgAudit, changedetection.io, RSSHub

**Frontend/Design:** XState (visualization + frontend state)

**References only (not direct deps):** json-rules-engine, moov-io/metro2, Prefect, OWASP ASVS/Cheat Sheets, CFPB templates/API, Credit Karma/NerdWallet patterns, task dependency patterns
