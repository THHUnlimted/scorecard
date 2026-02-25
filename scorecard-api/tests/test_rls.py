"""RLS tests — see tests/integration/ for comprehensive RLS testing.

The original smoke tests (test_user_a_cannot_see_user_b_disputes,
test_user_a_sees_own_disputes) were removed in Step 2g-patch because:

1. They were integration tests (require real PostgreSQL) misplaced in
   the unit test directory, causing persistent skips under SQLite.
2. Their coverage is fully superseded by:
   - tests/integration/test_rls_docker.py (raw SQL RLS isolation)
   - tests/integration/test_rls_comprehensive.py (ORM-level RLS for all 5 tables)

No test coverage was lost by this removal.
"""
