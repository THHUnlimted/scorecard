"""Add path_recalculations table and last_recalculation_at to users.

Revision ID: 0009
Revises: 0008
Create Date: 2026-02-27
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # --- path_recalculations table ---
    op.create_table(
        "path_recalculations",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("user_id", sa.String(255), nullable=False),
        sa.Column("trigger_type", sa.String(50), nullable=False),
        sa.Column("trigger_data", postgresql.JSONB(), nullable=True),
        sa.Column(
            "old_path_id",
            sa.String(36),
            sa.ForeignKey("credit_paths.id"),
            nullable=True,
        ),
        sa.Column(
            "new_path_id",
            sa.String(36),
            sa.ForeignKey("credit_paths.id"),
            nullable=True,
        ),
        sa.Column("diff_summary", postgresql.JSONB(), nullable=True),
        sa.Column("status", sa.String(50), nullable=False, server_default="pending"),
        sa.Column("error_message", sa.Text(), nullable=True),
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
        "ix_path_recalculations_user_created",
        "path_recalculations",
        ["user_id", "created_at"],
    )
    op.create_index(
        "ix_path_recalculations_user_status",
        "path_recalculations",
        ["user_id", "status"],
    )

    # RLS for path_recalculations
    op.execute("ALTER TABLE path_recalculations ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE path_recalculations FORCE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY path_recalculations_user_isolation "
        "ON path_recalculations "
        "USING (user_id = current_setting('app.current_user_id', true))"
    )

    # Grant privileges if scorecard_app role exists
    op.execute(
        "DO $$ BEGIN "
        "IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'scorecard_app') THEN "
        "GRANT SELECT, INSERT, UPDATE ON path_recalculations TO scorecard_app; "
        "END IF; "
        "END $$"
    )

    # --- Add last_recalculation_at to users ---
    op.add_column(
        "users",
        sa.Column("last_recalculation_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("users", "last_recalculation_at")

    op.execute(
        "DROP POLICY IF EXISTS path_recalculations_user_isolation ON path_recalculations"
    )
    op.execute("ALTER TABLE path_recalculations DISABLE ROW LEVEL SECURITY")

    op.drop_index("ix_path_recalculations_user_status", table_name="path_recalculations")
    op.drop_index("ix_path_recalculations_user_created", table_name="path_recalculations")
    op.drop_table("path_recalculations")
