# Test Suite — scorecard-api

## Running Tests

```bash
# Unit tests (SQLite, fast)
pytest tests/ --ignore=tests/integration -x -q

# Integration tests (requires Docker Postgres)
docker compose up -d
alembic upgrade head
pytest tests/integration/ -v

# All tests
pytest tests/ -x -q
```

## Mock Target Reference

When mocking services in tests, always mock at the **definition site** (where the
import happens inside the module under test), not where the class/function is defined.

### Backend — Definition-Site Mocking

| Service | Mock Target | Used In |
|---|---|---|
| `recalculate_path_task` | `app.tasks.path_recalculation.recalculate_path_task` | `test_recalculation.py` |
| `recalculate_path_task.delay` (in routers) | `app.routers.scores.recalculate_path_task` | `test_recalculation.py` |
| `StepWorkflowService` | `app.services.step_workflow.StepWorkflowService` | `test_recalculation.py` |
| `ClaudeCreditService` | `app.services.path_generation.ClaudeCreditService` | `test_recalculation.py`, `test_full_journey.py` |
| `get_session_local` (lazy import in Celery tasks) | `app.tasks.step_verification.get_session_local` | `test_step_verification.py` |
| `send_notification_task` | `app.tasks.notifications.send_notification_task` | `test_notifications.py` |
| `check_approval_thresholds_task` | `app.tasks.notifications.check_approval_thresholds_task` | `test_notifications.py` |
| `get_session_local` (in notification tasks) | `app.tasks.notifications.get_session_local` | `test_notifications.py` |

### Celery Task Testing Pattern

Celery tasks use lazy `from app.database import get_session_local` inside the task
body. To test:

1. **Direct helper testing** — call `_check_score_criteria` / `_check_account_criteria`
   with a real test DB session.
2. **Full task testing** — mock `get_session_local` at the task module's import site
   (`app.tasks.step_verification.get_session_local`) to return the test session factory.
3. **Task dispatch testing** — mock `task.delay` to verify tasks are dispatched by
   endpoints/triggers without actually running the task.

### Frontend — Vitest Patterns

| Pattern | Usage |
|---|---|
| `vi.mock()` for hooks | Mock React Query hooks (e.g., `usePaths`, `useSimulation`) |
| `await import()` for Zustand stores | Persisted stores need dynamic import after `localStorage` is mocked |
| Explicit `localStorage` mock | jsdom does not persist `localStorage` between tests — mock with `vi.stubGlobal` |
| `@testing-library/react` `render` | Use `test-utils.tsx` wrapper for providers (QueryClient, etc.) |

## Dependency Override Convention

Dependency overrides must use `client.app` (the test fixture's app instance), not
`from app.main import app` (module singleton). These are different instances — the
TestClient creates its own app, and overrides on the module singleton have no effect
on the test client's app.

```python
# Correct
client.app.dependency_overrides[get_db] = lambda: test_db

# Wrong — overrides a different app instance
from app.main import app
app.dependency_overrides[get_db] = lambda: test_db
```

## Phase 4 Test Patterns

### `get_session_local()()` double-call mock pattern

Celery tasks use `from app.database import get_session_local` inside the task body,
then call `get_session_local()` to get a factory, then call the factory to get a session.
To mock this in tests:

```python
mock_factory = MagicMock(return_value=mock_session)
with patch("app.tasks.notifications.get_session_local", return_value=mock_factory):
    task_function()
```

### `_make_*` helper conventions

Phase 4 unit tests use `_make_account()`, `_make_score()` etc. helper functions
that create `MagicMock` objects with correct attributes for pure-function service tests.
These avoid touching the database — the services operate on attribute access only.

### Session-scoped SQLite: don't assume empty tables

SQLite `test.db` persists between runs. If a test asserts `len(results) == 0`,
it may fail if prior runs left data. Use explicit filtering by `user_id` instead
of querying all rows. See `test_list_empty` fix (commit 9e07ffc).

### SQLAlchemy Enum name vs value in integration tests

When inserting via raw SQL into PostgreSQL, use the enum **name** (uppercase),
not the enum **value** (lowercase). SQLAlchemy `Enum(PythonEnum)` stores by name:
- Correct: `'CREDIT_CARD'`, `'FICO_8'`, `'MANUAL_ENTRY'`
- Wrong: `'credit_card'`, `'fico_8'`, `'manual_entry'`

Use `CAST(:param AS jsonb)` instead of `:param::jsonb` for JSONB casts in raw SQL
(psycopg2 interprets `::` as parameter binding syntax).

### Integration tests that call committing services

Services like `generate_diagnostic()` call `db.commit()` internally. The
`rls_session_pair` fixture uses `SET LOCAL` which is cleared on commit. For tests
that call committing services, use a custom fixture with `set_rls_user()` from
`app.database` which installs an `after_begin` listener to survive commits.

## Test File Index

| File | Category | Tests | Covers |
|---|---|---|---|
| `test_compliance_validator.py` | Unit | 83+ | CROA compliance — prohibited phrases, patterns, all ContentTypes |
| `test_compliance_simulation.py` | Unit | 15 | Simulation language compliance |
| `test_compliance_paths.py` | Unit | 6 | Path recommendation compliance |
| `test_score_simulation.py` | Unit | ~50 | Score simulation engine, multi-model divergence |
| `test_path_generation_service.py` | Unit | 19 | Path generation, DAG validation, strategy types |
| `test_step_workflow.py` | Unit | ~18 | Step state machine, dependencies, carry-over |
| `test_step_endpoints.py` | Unit | ~15 | Step HTTP endpoints, dependency enforcement |
| `test_step_verification.py` | Unit | ~18 | Auto-verification Celery task |
| `test_recalculation.py` | Unit | ~30 | Recalculation endpoints, triggers, Celery task |
| `test_full_journey.py` | Unit | 2 | End-to-end user lifecycle |
| `integration/test_phase3d_rls.py` | Integration | 4 | RLS for path_step_transitions, path_recalculations |
| `integration/test_phase3c_rls.py` | Integration | 4 | RLS for credit_paths, path_steps |
| `integration/test_phase3b_rls.py` | Integration | ~8 | RLS for Phase 2/3b tables |
| `integration/test_phase3b_encryption.py` | Integration | 2 | Field encryption at rest |
| `integration/test_diagnostic_rls.py` | Integration | 5 | RLS for diagnostic_results, JSONB structure |
| `integration/test_notifications_rls.py` | Integration | 5 | RLS for notifications + preferences, lifecycle |
| `integration/test_outcomes_rls.py` | Integration | 5 | RLS for product_outcomes, FK constraints |
| `integration/test_phase4_pipeline.py` | Integration | 3 | Full Phase 4: diagnostic -> recs -> outcomes |
| `integration/test_notification_pipeline.py` | Integration | 3 | Notification lifecycle: all types, isolation |
| `integration/test_cross_phase_journey.py` | Integration | 1 | Phase 2-4 journey: dispute -> diagnostic -> outcome |
| `test_diagnostic.py` | Unit | 60 | CreditDiagnosticService: 5 assessors, caching |
| `test_compliance_diagnostic.py` | Unit | 19 | DIAGNOSTIC_LANGUAGE compliance checks |
| `test_approval_matching.py` | Unit | 46 | Score fallback, criteria, special requirements |
| `test_product_endpoints.py` | Unit | 43 | Product CRUD, admin guard, seed |
| `test_notifications.py` | Unit | 35 | Notification endpoints, Novu service, tasks |
| `test_outcomes.py` | Unit | 33 | Outcome endpoints, stats service, enrichment |
