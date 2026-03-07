"""Integration tests for the notification lifecycle pipeline.

Requires Docker PostgreSQL (docker-compose up).
Uses rls_session_pair fixture for RLS-scoped testing.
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


def _insert_notification(session, user_id, title="Test", ntype="path_progress", status="delivered"):
    """Insert a notification record."""
    nid = str(uuid.uuid4())
    session.execute(
        text(
            "INSERT INTO notifications (id, user_id, notification_type, channel, "
            "title, body, delivery_status, created_at, updated_at) "
            "VALUES (:id, :uid, :ntype, 'in_app', :title, 'Body text', :status, now(), now())"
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


class TestNotificationPipeline:
    """Notification lifecycle integration tests."""

    def test_all_notification_types_delivered(self, rls_session_pair):
        """Create notifications for all 4 types, verify RLS visibility, mark read."""
        session_a, _, user_a_id, _ = rls_session_pair

        _insert_user(session_a, user_a_id)

        notification_types = [
            "path_progress",
            "recalculation_alert",
            "approval_threshold",
            "payment_reminder",
        ]

        nids = []
        for ntype in notification_types:
            nid = _insert_notification(
                session_a, user_a_id,
                title=f"Test {ntype}",
                ntype=ntype,
                status="delivered",
            )
            nids.append(nid)

        # Verify all 4 are visible under RLS
        count = session_a.execute(
            text("SELECT count(*) FROM notifications")
        ).scalar()
        assert count == 4, f"Expected 4 notifications, got {count}"

        # Mark each as read
        for nid in nids:
            session_a.execute(
                text(
                    "UPDATE notifications SET delivery_status = 'read', "
                    "read_at = now() WHERE id = :id"
                ),
                {"id": nid},
            )
        session_a.flush()

        # Verify all are read
        read_count = session_a.execute(
            text("SELECT count(*) FROM notifications WHERE delivery_status = 'read'")
        ).scalar()
        assert read_count == 4

    def test_preference_data_layer(self, rls_session_pair):
        """Insert preference with enabled=False, verify round-trip."""
        session_a, _, user_a_id, _ = rls_session_pair

        _insert_user(session_a, user_a_id)
        pid = _insert_preference(
            session_a, user_a_id,
            ntype="approval_threshold",
            channel="email",
            enabled=False,
        )

        row = session_a.execute(
            text(
                "SELECT notification_type, channel, enabled "
                "FROM notification_preferences WHERE id = :id"
            ),
            {"id": pid},
        ).fetchone()

        assert row is not None
        assert row[0] == "approval_threshold"
        assert row[1] == "email"
        assert row[2] is False

    def test_cross_user_isolation(self, rls_session_pair):
        """User A and User B notifications are fully isolated."""
        session_a, session_b, user_a_id, user_b_id = rls_session_pair

        _insert_user(session_a, user_a_id)
        _insert_user(session_b, user_b_id)

        _insert_notification(session_a, user_a_id, title="A's alert", ntype="path_progress")
        _insert_notification(session_b, user_b_id, title="B's alert", ntype="recalculation_alert")

        # User A sees only their own
        rows_a = session_a.execute(
            text("SELECT title FROM notifications")
        ).fetchall()
        assert len(rows_a) == 1
        assert rows_a[0][0] == "A's alert"

        # User B sees only their own
        rows_b = session_b.execute(
            text("SELECT title FROM notifications")
        ).fetchall()
        assert len(rows_b) == 1
        assert rows_b[0][0] == "B's alert"
