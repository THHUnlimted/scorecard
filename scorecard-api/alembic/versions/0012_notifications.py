"""Step 4e: notifications + notification_preferences tables.

Revision ID: 0012
Revises: 0011
Create Date: 2026-03-06

Creates:
  - notifications table (mutable) with RLS
  - notification_preferences table with RLS
  - Indexes on (user_id, created_at DESC), (user_id, delivery_status)
  - SELECT, INSERT, UPDATE grants to scorecard_app
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # --- notifications table ---
    op.create_table(
        "notifications",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("user_id", sa.String(255), nullable=False),
        sa.Column("notification_type", sa.String(50), nullable=False),
        sa.Column("channel", sa.String(20), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column(
            "delivery_status",
            sa.String(20),
            nullable=False,
            server_default="pending",
        ),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("metadata", postgresql.JSONB(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_notifications_user_id",
        "notifications",
        ["user_id"],
    )
    op.execute(
        "CREATE INDEX ix_notifications_user_created "
        "ON notifications (user_id, created_at DESC)"
    )
    op.create_index(
        "ix_notifications_user_status",
        "notifications",
        ["user_id", "delivery_status"],
    )

    # RLS: user isolation
    op.execute("ALTER TABLE notifications ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE notifications FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY notifications_user_isolation
        ON notifications
        USING (user_id = current_setting('app.current_user_id', true))
        """
    )

    # Mutable: SELECT + INSERT + UPDATE (status updates)
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'scorecard_app') THEN
                GRANT SELECT, INSERT, UPDATE ON notifications TO scorecard_app;
            END IF;
        END
        $$;
        """
    )

    # --- notification_preferences table ---
    op.create_table(
        "notification_preferences",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("user_id", sa.String(255), nullable=False),
        sa.Column("notification_type", sa.String(50), nullable=False),
        sa.Column("channel", sa.String(20), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "notification_type",
            "channel",
            name="uq_notification_preferences_user_type_channel",
        ),
    )

    op.create_index(
        "ix_notification_preferences_user_id",
        "notification_preferences",
        ["user_id"],
    )

    # RLS: user isolation
    op.execute(
        "ALTER TABLE notification_preferences ENABLE ROW LEVEL SECURITY"
    )
    op.execute(
        "ALTER TABLE notification_preferences FORCE ROW LEVEL SECURITY"
    )
    op.execute(
        """
        CREATE POLICY notification_preferences_user_isolation
        ON notification_preferences
        USING (user_id = current_setting('app.current_user_id', true))
        """
    )

    # Mutable: SELECT + INSERT + UPDATE (toggle preferences)
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'scorecard_app') THEN
                GRANT SELECT, INSERT, UPDATE ON notification_preferences TO scorecard_app;
            END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    # notification_preferences
    op.execute(
        "DROP POLICY IF EXISTS notification_preferences_user_isolation "
        "ON notification_preferences"
    )
    op.drop_index(
        "ix_notification_preferences_user_id",
        table_name="notification_preferences",
    )
    op.drop_table("notification_preferences")

    # notifications
    op.execute(
        "DROP POLICY IF EXISTS notifications_user_isolation "
        "ON notifications"
    )
    op.drop_index(
        "ix_notifications_user_status",
        table_name="notifications",
    )
    op.drop_index(
        "ix_notifications_user_created",
        table_name="notifications",
    )
    op.drop_index(
        "ix_notifications_user_id",
        table_name="notifications",
    )
    op.drop_table("notifications")
