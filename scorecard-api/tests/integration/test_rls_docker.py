"""Docker-based RLS integration tests.

Prove that Row-Level Security blocks cross-user access at the real
PostgreSQL database level — not mocked, not SQLite.

Run with: docker-compose up -d && alembic upgrade head && pytest tests/integration/
"""

import uuid

from sqlalchemy import text


class TestRLSDisputeIsolation:
    """Verify RLS on the disputes table with real PostgreSQL."""

    def test_user_b_cannot_read_user_a_disputes(self, rls_session_pair):
        """Insert as User A, query as User B → zero rows."""
        session_a, session_b, user_a_id, user_b_id = rls_session_pair

        dispute_id = str(uuid.uuid4())
        session_a.execute(
            text(
                "INSERT INTO disputes (id, user_id, error_type, created_at, updated_at) "
                "VALUES (:id, :uid, 'test_error', now(), now())"
            ),
            {"id": dispute_id, "uid": user_a_id},
        )
        session_a.flush()

        count = session_b.execute(text("SELECT count(*) FROM disputes")).scalar()
        assert count == 0, f"User B saw {count} disputes belonging to User A"

    def test_user_a_reads_own_disputes(self, rls_session_pair):
        """Insert as User A, query as User A → at least one row."""
        session_a, _, user_a_id, _ = rls_session_pair

        dispute_id = str(uuid.uuid4())
        session_a.execute(
            text(
                "INSERT INTO disputes (id, user_id, error_type, created_at, updated_at) "
                "VALUES (:id, :uid, 'test_error', now(), now())"
            ),
            {"id": dispute_id, "uid": user_a_id},
        )
        session_a.flush()

        count = session_a.execute(text("SELECT count(*) FROM disputes")).scalar()
        assert count >= 1, "User A should see their own disputes"


class TestRLSDisputeInstanceIsolation:
    """Verify RLS on dispute_instances with real PostgreSQL."""

    def test_user_b_cannot_read_user_a_instances(self, rls_session_pair):
        """Insert dispute + instance as User A, query instances as User B → zero."""
        session_a, session_b, user_a_id, user_b_id = rls_session_pair

        dispute_id = str(uuid.uuid4())
        instance_id = str(uuid.uuid4())

        session_a.execute(
            text(
                "INSERT INTO disputes (id, user_id, error_type, created_at, updated_at) "
                "VALUES (:id, :uid, 'test', now(), now())"
            ),
            {"id": dispute_id, "uid": user_a_id},
        )
        session_a.execute(
            text(
                "INSERT INTO dispute_instances "
                "(id, dispute_id, user_id, bureau, current_state, created_at, updated_at) "
                "VALUES (:id, :did, :uid, 'experian', 'identified', now(), now())"
            ),
            {"id": instance_id, "did": dispute_id, "uid": user_a_id},
        )
        session_a.flush()

        count = session_b.execute(
            text("SELECT count(*) FROM dispute_instances")
        ).scalar()
        assert count == 0, f"User B saw {count} instances belonging to User A"


class TestRLSJoinIsolation:
    """Verify RLS blocks cross-user access through JOINs."""

    def test_join_disputes_instances_respects_rls(self, rls_session_pair):
        """User B cannot see User A's data even through a JOIN path."""
        session_a, session_b, user_a_id, user_b_id = rls_session_pair

        dispute_id = str(uuid.uuid4())
        instance_id = str(uuid.uuid4())

        session_a.execute(
            text(
                "INSERT INTO disputes (id, user_id, error_type, created_at, updated_at) "
                "VALUES (:id, :uid, 'test', now(), now())"
            ),
            {"id": dispute_id, "uid": user_a_id},
        )
        session_a.execute(
            text(
                "INSERT INTO dispute_instances "
                "(id, dispute_id, user_id, bureau, current_state, created_at, updated_at) "
                "VALUES (:id, :did, :uid, 'experian', 'identified', now(), now())"
            ),
            {"id": instance_id, "did": dispute_id, "uid": user_a_id},
        )
        session_a.flush()

        count = session_b.execute(
            text(
                "SELECT count(*) FROM disputes d "
                "JOIN dispute_instances di ON di.dispute_id = d.id"
            )
        ).scalar()
        assert count == 0, "User B should not see User A's data through JOINs"


class TestRLSAggregationIsolation:
    """Verify RLS blocks cross-user data in aggregate queries."""

    def test_aggregate_query_respects_rls(self, rls_session_pair):
        """SUM/COUNT aggregations must not leak cross-user data."""
        session_a, session_b, user_a_id, user_b_id = rls_session_pair

        for _ in range(3):
            session_a.execute(
                text(
                    "INSERT INTO disputes (id, user_id, error_type, created_at, updated_at) "
                    "VALUES (:id, :uid, 'test', now(), now())"
                ),
                {"id": str(uuid.uuid4()), "uid": user_a_id},
            )
        session_a.flush()

        count_b = session_b.execute(text("SELECT count(*) FROM disputes")).scalar()
        assert count_b == 0, "User B's aggregate must not include User A's rows"
