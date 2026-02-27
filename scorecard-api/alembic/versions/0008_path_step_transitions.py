"""Add path_step_transitions table and ai_cost_estimate to score_simulations.

Revision ID: 0008
Revises: 0007
Create Date: 2026-02-27
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # --- path_step_transitions (append-only audit table) ---
    op.create_table(
        "path_step_transitions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("step_id", sa.String(36), sa.ForeignKey("path_steps.id"), nullable=False),
        sa.Column("user_id", sa.String(255), nullable=False),
        sa.Column("from_status", sa.String(50), nullable=False),
        sa.Column("to_status", sa.String(50), nullable=False),
        sa.Column("trigger", sa.String(100), nullable=False),
        sa.Column("actor_type", sa.String(50), nullable=False),
        sa.Column("actor_id", sa.String(255), nullable=False),
        sa.Column("metadata", postgresql.JSONB(), server_default="{}"),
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
        "ix_path_step_transitions_step_created",
        "path_step_transitions",
        ["step_id", "created_at"],
    )

    # RLS for path_step_transitions
    op.execute("ALTER TABLE path_step_transitions ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE path_step_transitions FORCE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY path_step_transitions_user_isolation "
        "ON path_step_transitions "
        "USING (user_id = current_setting('app.current_user_id', true))"
    )

    # Grant privileges if scorecard_app role exists
    op.execute(
        "DO $$ BEGIN "
        "IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'scorecard_app') THEN "
        "GRANT SELECT, INSERT ON path_step_transitions TO scorecard_app; "
        "END IF; "
        "END $$"
    )

    # --- Add ai_cost_estimate to score_simulations ---
    op.add_column(
        "score_simulations",
        sa.Column("ai_cost_estimate", sa.Float(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("score_simulations", "ai_cost_estimate")

    op.execute("DROP POLICY IF EXISTS path_step_transitions_user_isolation ON path_step_transitions")
    op.execute("ALTER TABLE path_step_transitions DISABLE ROW LEVEL SECURITY")

    op.drop_index("ix_path_step_transitions_step_created", table_name="path_step_transitions")
    op.drop_table("path_step_transitions")
