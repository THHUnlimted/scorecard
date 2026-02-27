# Test Inventory — Scorecard API

Generated: Step 3c
Python: 3.12.12
Pytest: 8.4.2

## Unit Tests (tests/)

| Test file | def test_ | Collected | Added in step | Notes |
|---|---|---|---|---|
| test_ai_paths.py | 7 | 7 | 3c | AI path generation, tool schema, retry, degradation |
| test_ai_schemas.py | 24 | 32 | 2a | +8 from parametrize (5 letter types × 2 checks) |
| test_audit_boundary.py | 7 | 7 | 2d | Audit logging boundary tests |
| test_auth_gap.py | 2 | 2 | 2g/3a | 1 xfail (auth gap for disputes removed in 3a), 1 xfail remaining |
| test_compliance_paths.py | 6 | 6 | 3c | PATH_RECOMMENDATION compliance checks |
| test_compliance_status.py | 8 | 8 | 2c | Compliance status model tests |
| test_compliance_validator.py | 30 | 62 | 2c | +32 from parametrize (prohibited phrases, FCRA sections) |
| test_disputes_list.py | 6 | 6 | 2g | Disputes list endpoint tests |
| test_encryption.py | 11 | 11 | 2d | Field-level encryption tests |
| test_errors.py | 2 | 2 | 2b | Structured error response tests |
| test_gap_detection.py | 22 | 21 | 2e | 1 parametrized test yields fewer than def count |
| test_gap_endpoints.py | 14 | 13 | 2e | Gap API endpoint tests |
| test_ge_codepath.py | 5 | 5 | 2e/2g-patch | 4 mock tests (2e) + 1 real GE test (2g-patch) |
| test_health.py | 6 | 6 | 2a | Health endpoint tests |
| test_hook_failure.py | 3 | 3 | 2e | Workflow hook failure handling |
| test_jwt_middleware.py | 15 | 15 | 3a | JWT auth middleware tests |
| test_letter_download.py | 11 | 11 | 2c | Letter download endpoint tests |
| test_letter_encryption.py | 5 | 5 | 2d | Letter PII encryption tests |
| test_letter_endpoints.py | 10 | 10 | 2c | Letter generation endpoint tests |
| test_letter_service.py | 18 | 22 | 2c | +4 from parametrize (letter types) |
| test_normalization.py | 28 | 28 | 2e | Tradeline normalization tests |
| test_path_endpoints.py | 14 | 14 | 3c | Path generation, list, get, step updates |
| test_path_models.py | 13 | 13 | 3c | Model instantiation, enums, versioned, mixins |
| test_path_service.py | 16 | 16 | 3c | DAG validation, financial constraints, step order |
| test_pdf_service.py | 6 | 6 | 2c | PDF export service tests |
| test_rls.py | 0 | 0 | 2a/2g-patch | Empty — integration tests superseded these |
| test_score_endpoints.py | 4 | 4 | 3b | Score recording, listing, latest |
| test_simulation_endpoints.py | 7 | 7 | 3b | Simulation estimate + history |
| test_user_endpoints.py | 6 | 6 | 3b | User profile CRUD |
| test_account_endpoints.py | 8 | 8 | 3b | Account CRUD endpoints |
| test_workflow.py | 44 | 44 | 2d | Dispute state machine tests |
| test_workflow_endpoints.py | 11 | 11 | 2d | Workflow API endpoint tests |
| **Unit total** | | **505** | | 504 pass + 1 xfail |

## Integration Tests (tests/integration/)

| Test file | def test_ | Collected | Added in step | Notes |
|---|---|---|---|---|
| test_e2e.py | 1 | 1 | 2g | Full dispute lifecycle E2E |
| test_encryption_docker.py | 4 | 4 | 2g | PII encryption against real Postgres |
| test_phase3b_rls.py | 8 | 8 | 3b | RLS for users, accounts, scores, score_simulations |
| test_phase3c_rls.py | 4 | 4 | 3c | RLS for credit_paths, path_steps |
| test_rls_comprehensive.py | 10 | 10 | 2g/2g-patch | ORM-level RLS for all 5 tables |
| test_rls_docker.py | 5 | 5 | 2g | Raw SQL RLS isolation tests |
| **Integration total** | **32** | **32** | | Requires Docker Postgres |

## Grand Total: 537 tests (505 unit + 32 integration)

## Test Helpers (tests/)

| File | Description | Added in step |
|---|---|---|
| helpers.py | `assert_error_response()` for structured error checking | 3c |
| conftest.py | `auth_headers_for()`, `create_test_token()`, `MockJWKSClient` | 3a |

## xfailed Tests

| Test | Reason |
|---|---|
| test_auth_gap.py::test_gaps_list_rejects_fabricated_user_id | Auth gap test — 1 remaining xfail |

## Removed Tests (with justification)

| Test | Original file | Reason for removal |
|---|---|---|
| test_user_a_cannot_see_user_b_disputes | test_rls.py | Superseded by test_rls_docker.py |
| test_user_a_sees_own_disputes | test_rls.py | Superseded by test_rls_comprehensive.py |
