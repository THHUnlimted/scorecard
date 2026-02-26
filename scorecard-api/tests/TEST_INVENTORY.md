# Test Inventory — Scorecard API

Generated: Step 3b (pre-fix phase)
Python: 3.12.12
Pytest: 8.4.2

## Unit Tests (tests/)

| Test file | def test_ | Collected | Added in step | Notes |
|---|---|---|---|---|
| test_ai_schemas.py | 24 | 32 | 2a | +8 from parametrize (5 letter types × 2 checks) |
| test_audit_boundary.py | 7 | 7 | 2d | Audit logging boundary tests |
| test_auth_gap.py | 2 | 2 | 2g/3a | 1 xfail (auth gap for disputes removed in 3a), 1 xfail remaining |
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
| test_jwt_middleware.py | 15 | 15 | 3a | JWT auth middleware tests (valid, expired, missing, tampered, public paths) |
| test_letter_download.py | 11 | 11 | 2c | Letter download endpoint tests |
| test_letter_encryption.py | 5 | 5 | 2d | Letter PII encryption tests |
| test_letter_endpoints.py | 10 | 10 | 2c | Letter generation endpoint tests |
| test_letter_service.py | 18 | 22 | 2c | +4 from parametrize (letter types) |
| test_normalization.py | 28 | 28 | 2e | Tradeline normalization tests |
| test_pdf_service.py | 6 | 6 | 2c | PDF export service tests |
| test_rls.py | 0 | 0 | 2a/2g-patch | Empty — integration tests superseded these |
| test_workflow.py | 44 | 44 | 2d | Dispute state machine tests |
| test_workflow_endpoints.py | 11 | 11 | 2d | Workflow API endpoint tests |
| **Unit total** | | **331** | | 331 pass + 1 xfail |

## Integration Tests (tests/integration/)

| Test file | def test_ | Collected | Added in step | Notes |
|---|---|---|---|---|
| test_e2e.py | 1 | 1 | 2g | Full dispute lifecycle E2E |
| test_encryption_docker.py | 4 | 4 | 2g | PII encryption against real Postgres |
| test_rls_comprehensive.py | 10 | 10 | 2g/2g-patch | ORM-level RLS for all 5 tables + commit-survives test (2g-patch) |
| test_rls_docker.py | 5 | 5 | 2g | Raw SQL RLS isolation tests |
| **Integration total** | **20** | **20** | | Requires Docker Postgres |

## Grand Total: 352 tests (332 unit + 20 integration)

## Auth Test Infrastructure (Step 3a)

- `MockJWKSClient`: Test replacement for PyJWKClient — returns test RSA public key
- `auth_headers_for(user_id)`: Returns Authorization headers with a valid test JWT
- `create_test_token(user_id, expired=False)`: Creates a JWT signed with the test private key
- RSA key pair generated once per test session in `conftest.py`
- All endpoint tests use `auth_headers_for()` — no test can bypass JWT auth

## xfailed Tests

| Test | Reason |
|---|---|
| test_auth_gap.py::test_gaps_list_rejects_fabricated_user_id | Auth gap test — 1 remaining xfail |

## Removed Tests (with justification)

| Test | Original file | Reason for removal |
|---|---|---|
| test_user_a_cannot_see_user_b_disputes | test_rls.py | Superseded by test_rls_docker.py |
| test_user_a_sees_own_disputes | test_rls.py | Superseded by test_rls_comprehensive.py |
