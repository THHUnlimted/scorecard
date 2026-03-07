"""Integration tests for notifications + notification_preferences RLS isolation.

Requires Docker PostgreSQL (docker-compose up).
Uses rls_session_pair fixture for cross-user isolation testing.
"""

import json
import uuid
from datetime import datetime, timezone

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


def _insert_notification(
    session, user_id, title="Test", ntype="path_progress", status="delivered"
):
    """Insert a notification record."""
    nid = str(uuid.uuid4())
    session.execute(
        text(
            "INSERT INTO notifications (id, user_id, notification_type, channel, "
            "title, body, delivery_status, created_at, updated_at) "
            "VALUES (:id, :uid, :ntype, 'in_app', :title, 'Body', :status, now(), now())"
        ),
        {"id": nid, "uid": user_id, "ntype": ntype, "title": title, "status": status},
    )
    session.flush()
    return nid


def _insert_preference(session, user_id, ntype="path_progress", channel="in_app", enabled=True):
    """Insert a notification preference record."""
    pid = str(uuid.uuid4())
    session.execute(
        text(
            "INSERT INTO notification_preferences "
            "(id, user_id, notification_type, channel, enabled, created_at, updated_at) "
            "VALUES (:id, :uid, :ntype, :channel, :enabled, now(), now())"
        ),
        {"id": pid, "uid": user_id, "ntype": ntype, "channel": channel, "enabled": enabled},
    )
    session.flush()
    return pid


class TestNotificationsRLS:
    """Integration tests for notifications RLS policies."""

    def test_user_a_notifications_invisible_to_user_b(self, rls_session_pair):
        session_a, session_b, user_a_id, user_b_id = rls_session_pair

        _insert_user(session_a, user_a_id)
        _insert_notification(session_a, user_a_id, title="A's notification")

        # User B should NOT see User A's notifications
        count = session_b.execute(
            text("SELECT count(*) FROM notifications")
        ).scalar()
        assert count == 0, f"User B saw {count} notifications belonging to User A"

    def test_user_a_preferences_invisible_to_user_b(self, rls_session_pair):
        session_a, session_b, user_a_id, user_b_id = rls_session_pair

        _insert_user(session_a, user_a_id)
        _insert_preference(session_a, user_a_id, enabled=False)

        # User B should NOT see User A's preferences
        count = session_b.execute(
            text("SELECT count(*) FROM notification_preferences")
        ).scalar()
        assert count == 0, f"User B saw {count} preferences belonging to User A"

    def test_preference_unique_constraint(self, rls_session_pair):
        """Unique constraint on (user_id, notification_type, channel) is enforced."""
        session_a, _, user_a_id, _ = rls_session_pair

        _insert_user(session_a, user_a_id)
        _insert_preference(session_a, user_a_id, ntype="path_progress", channel="email")

        # Second insert with same combo should fail
        with pytest.raises(Exception):
            _insert_preference(session_a, user_a_id, ntype="path_progress", channel="email")

    def test_notification_update_allowed(self, rls_session_pair):
        """Verify scorecard_app can UPDATE notifications (mark as read)."""
        session_a, _, user_a_id, _ = rls_session_pair

        _insert_user(session_a, user_a_id)
        nid = _insert_notification(session_a, user_a_id, status="delivered")

        session_a.execute(
            text(
                "UPDATE notifications SET delivery_status = 'read', "
                "read_at = now() WHERE id = :id"
            ),
            {"id": nid},
        )
        session_a.flush()

        row = session_a.execute(
            text("SELECT delivery_status, read_at FROM notifications WHERE id = :id"),
            {"id": nid},
        ).fetchone()

        assert row[0] == "read"
        assert row[1] is not None

    def test_full_lifecycle(self, rls_session_pair):
        """Create -> deliver -> read -> verify status chain."""
        session_a, _, user_a_id, _ = rls_session_pair

        _insert_user(session_a, user_a_id)

        # Create with pending status
        nid = _insert_notification(session_a, user_a_id, status="pending")

        # Update to delivered
        session_a.execute(
            text(
                "UPDATE notifications SET delivery_status = 'delivered', "
                "delivered_at = now() WHERE id = :id"
            ),
            {"id": nid},
        )
        session_a.flush()

        row = session_a.execute(
            text("SELECT delivery_status FROM notifications WHERE id = :id"),
            {"id": nid},
        ).fetchone()
        assert row[0] == "delivered"

        # Update to read
        session_a.execute(
            text(
                "UPDATE notifications SET delivery_status = 'read', "
                "read_at = now() WHERE id = :id"
            ),
            {"id": nid},
        )
        session_a.flush()

        row = session_a.execute(
            text("SELECT delivery_status, read_at FROM notifications WHERE id = :id"),
            {"id": nid},
        ).fetchone()
        assert row[0] == "read"
        assert row[1] is not None
