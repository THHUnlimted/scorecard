# Test Inventory — Scorecard API

Generated: Step 2g-patch
Python: 3.12.12
Pytest: 8.4.2

## Unit Tests (tests/)

| Test file | def test_ | Collected | Added in step | Notes |
|---|---|---|---|---|
| test_ai_schemas.py | 24 | 32 | 2a | +8 from parametrize (5 letter types × 2 checks) |
| test_audit_boundary.py | 7 | 7 | 2d | Audit logging boundary tests |
| test_auth_gap.py | 2 | 2 | 2g | 2 xfail: Clerk JWT not yet implemented |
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
| test_letter_download.py | 11 | 11 | 2c | Letter download endpoint tests |
| test_letter_encryption.py | 5 | 5 | 2d | Letter PII encryption tests |
| test_letter_endpoints.py | 10 | 10 | 2c | Letter generation endpoint tests |
| test_letter_service.py | 18 | 22 | 2c | +4 from parametrize (letter types) |
| test_normalization.py | 28 | 28 | 2e | Tradeline normalization tests |
| test_pdf_service.py | 6 | 6 | 2c | PDF export service tests |
| test_rls.py | 0 | 0 | 2a/2g-patch | Originally 2 tests (2a); removed in 2g-patch — see below |
| test_workflow.py | 44 | 44 | 2d | Dispute state machine tests |
| test_workflow_endpoints.py | 11 | 11 | 2d | Workflow API endpoint tests |
| **Unit total** | **272** | **315** | | 313 pass + 2 xfail |

## Integration Tests (tests/integration/)

| Test file | def test_ | Collected | Added in step | Notes |
|---|---|---|---|---|
| test_e2e.py | 1 | 1 | 2g | Full dispute lifecycle E2E |
| test_encryption_docker.py | 4 | 4 | 2g | PII encryption against real Postgres |
| test_rls_comprehensive.py | 10 | 10 | 2g/2g-patch | ORM-level RLS for all 5 tables + commit-survives test (2g-patch) |
| test_rls_docker.py | 5 | 5 | 2g | Raw SQL RLS isolation tests |
| **Integration total** | **20** | **20** | | Requires Docker Postgres |

## Grand Total: 335 tests (315 unit + 20 integration)

## 42 → 34 Discrepancy Explanation

Step 2a+2b reported **42 tests**. Step 2-patch reported **34 originals + 25 new = 59**.

The discrepancy is explained by **parametrized test expansion**:

- Step 2a created `test_ai_schemas.py` with 24 `def test_` functions, but pytest collects **32** due to `@pytest.mark.parametrize` on template tests (5 letter types × 2 = 10 parametrized cases from 2 functions).
- The **42 count** from Step 2a+2b was the pytest-collected count (with parametrize expansion): 32 from ai_schemas + 6 from health + 2 from errors + 2 from rls = 42.
- The **34 count** from Step 2-patch was the `def test_` function count (without parametrize expansion): 24 from ai_schemas + 6 from health + 2 from errors + 2 from rls = 34.
- Both counts refer to the same tests — the discrepancy is a counting methodology difference (pytest collected vs. function definitions), not dropped tests.

**No tests were silently dropped.** The coverage from all original tests remains intact.

## Removed Tests (with justification)

| Test | Original file | Reason for removal |
|---|---|---|
| test_user_a_cannot_see_user_b_disputes | test_rls.py | Superseded by test_rls_docker.py::TestRLSDisputeIsolation::test_user_b_cannot_read_user_a_disputes |
| test_user_a_sees_own_disputes | test_rls.py | Superseded by test_rls_comprehensive.py::TestRLSDisputeIsolation::test_user_sees_own_disputes |

Both were integration tests (require PostgreSQL) misplaced in the unit test directory, causing persistent skips under SQLite. Their coverage is fully provided by the integration test suite.

## xfailed Tests

| Test | Reason |
|---|---|
| test_auth_gap.py::test_disputes_list_rejects_fabricated_user_id | Clerk JWT verification not yet implemented (Step 3 scope) |
| test_auth_gap.py::test_gaps_list_rejects_fabricated_user_id | Clerk JWT verification not yet implemented (Step 3 scope) |
