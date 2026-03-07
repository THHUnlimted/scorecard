"""Integration tests for product_outcomes RLS isolation.

Requires Docker PostgreSQL (docker-compose up).
Uses rls_session_pair fixture for cross-user isolation testing.
"""

import uuid

import pytest
from sqlalchemy import text


def _insert_user(session, user_id):
    """Insert a minimal user record."""
    session.execute(
        text(
            "INSERT INTO users (user_id, created_at, updated_at) "
            "VALUES (:uid, now(), now()) ON CONFLICT (user_id) DO NOTHING"
        ),
        {"uid": user_id},
    )
    session.flush()


def _insert_product(session, product_id=None):
    """Insert a minimal product record (no RLS on products)."""
    pid = product_id or str(uuid.uuid4())
    session.execute(
        text(
            "INSERT INTO products (id, issuer, product_name, product_type, category, "
            "data_confidence, annual_fee, is_active, created_at, updated_at) "
            "VALUES (:id, 'TestBank', :name, 'credit_card', 'cash_back', "
            "'community', 0, true, now(), now()) "
            "ON CONFLICT DO NOTHING"
        ),
        {"id": pid, "name": f"RLS Test Card {pid[:8]}"},
    )
    session.flush()
    return pid


def _insert_outcome(session, user_id, product_id, outcome="pending"):
    """Insert a product outcome record."""
    oid = str(uuid.uuid4())
    session.execute(
        text(
            "INSERT INTO product_outcomes "
            "(id, user_id, product_id, outcome, reported_at, created_at, updated_at) "
            "VALUES (:id, :uid, :pid, :outcome, now(), now(), now())"
        ),
        {"id": oid, "uid": user_id, "pid": product_id, "outcome": outcome},
    )
    session.flush()
    return oid


class TestOutcomesRLS:
    """Integration tests for product_outcomes RLS policies."""

    def test_user_a_outcomes_invisible_to_user_b(self, rls_session_pair):
        session_a, session_b, user_a_id, user_b_id = rls_session_pair

        _insert_user(session_a, user_a_id)
        product_id = _insert_product(session_a)
        _insert_outcome(session_a, user_a_id, product_id, "approved")

        # User B should NOT see User A's outcomes
        count = session_b.execute(
            text("SELECT count(*) FROM product_outcomes")
        ).scalar()
        assert count == 0, f"User B saw {count} outcomes belonging to User A"

    def test_insert_grant_works(self, rls_session_pair):
        """Verify scorecard_app can INSERT into product_outcomes."""
        session_a, _, user_a_id, _ = rls_session_pair

        _insert_user(session_a, user_a_id)
        product_id = _insert_product(session_a)
        oid = _insert_outcome(session_a, user_a_id, product_id, "pending")

        row = session_a.execute(
            text("SELECT outcome FROM product_outcomes WHERE id = :id"),
            {"id": oid},
        ).fetchone()
        assert row is not None
        assert row[0] == "pending"

    def test_update_grant_works(self, rls_session_pair):
        """Verify scorecard_app can UPDATE product_outcomes (pending -> approved)."""
        session_a, _, user_a_id, _ = rls_session_pair

        _insert_user(session_a, user_a_id)
        product_id = _insert_product(session_a)
        oid = _insert_outcome(session_a, user_a_id, product_id, "pending")

        session_a.execute(
            text(
                "UPDATE product_outcomes SET outcome = 'approved', "
                "credit_line_amount = 500000 WHERE id = :id"
            ),
            {"id": oid},
        )
        session_a.flush()

        row = session_a.execute(
            text("SELECT outcome, credit_line_amount FROM product_outcomes WHERE id = :id"),
            {"id": oid},
        ).fetchone()
        assert row[0] == "approved"
        assert row[1] == 500000

    def test_fk_product_id_constraint(self, rls_session_pair):
        """FK constraint: product_id must reference an existing product."""
        session_a, _, user_a_id, _ = rls_session_pair

        _insert_user(session_a, user_a_id)

        with pytest.raises(Exception):
            _insert_outcome(session_a, user_a_id, "nonexistent-product-id", "pending")

    def test_fk_diagnostic_snapshot_valid_or_null(self, rls_session_pair):
        """FK constraint: diagnostic_snapshot_id must be valid or null."""
        session_a, _, user_a_id, _ = rls_session_pair

        _insert_user(session_a, user_a_id)
        product_id = _insert_product(session_a)

        # Null is fine
        oid = str(uuid.uuid4())
        session_a.execute(
            text(
                "INSERT INTO product_outcomes "
                "(id, user_id, product_id, outcome, diagnostic_snapshot_id, "
                "reported_at, created_at, updated_at) "
                "VALUES (:id, :uid, :pid, 'pending', NULL, now(), now(), now())"
            ),
            {"id": oid, "uid": user_a_id, "pid": product_id},
        )
        session_a.flush()

        # Invalid reference should fail
        with pytest.raises(Exception):
            bad_oid = str(uuid.uuid4())
            session_a.execute(
                text(
                    "INSERT INTO product_outcomes "
                    "(id, user_id, product_id, outcome, diagnostic_snapshot_id, "
                    "reported_at, created_at, updated_at) "
                    "VALUES (:id, :uid, :pid, 'pending', 'invalid-diag-id', now(), now(), now())"
                ),
                {"id": bad_oid, "uid": user_a_id, "pid": product_id},
            )
            session_a.flush()
