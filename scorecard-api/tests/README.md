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
