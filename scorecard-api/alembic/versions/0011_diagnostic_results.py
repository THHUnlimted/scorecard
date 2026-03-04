"""Step 4b: diagnostic_results table (5-factor FICO breakdown).

Revision ID: 0011
Revises: 0010
Create Date: 2026-03-04

Creates:
  - diagnostic_results table (append-only) with RLS
  - Index on (user_id, generated_at DESC) for cache lookups
  - SELECT + INSERT grants to scorecard_app (no UPDATE — append-only)
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "diagnostic_results",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("user_id", sa.String(255), nullable=False),
        sa.Column("report_data", postgresql.JSONB(), nullable=False),
        sa.Column("overall_score_potential", sa.Integer(), nullable=True),
        sa.Column("primary_drag_factor", sa.String(50), nullable=False),
        sa.Column("staleness_trigger", sa.String(50), nullable=True),
        sa.Column(
            "generated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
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

    # Index for user_id + generated_at DESC (cache lookup pattern)
    op.create_index(
        "ix_diagnostic_results_user_id",
        "diagnostic_results",
        ["user_id"],
    )
    op.execute(
        "CREATE INDEX ix_diagnostic_results_user_generated "
        "ON diagnostic_results (user_id, generated_at DESC)"
    )

    # RLS: user isolation
    op.execute("ALTER TABLE diagnostic_results ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE diagnostic_results FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY diagnostic_results_user_isolation
        ON diagnostic_results
        USING (user_id = current_setting('app.current_user_id', true))
        """
    )

    # Append-only: SELECT + INSERT only (diagnostics are never mutated)
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'scorecard_app') THEN
                GRANT SELECT, INSERT ON diagnostic_results TO scorecard_app;
            END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    op.execute(
        "DROP POLICY IF EXISTS diagnostic_results_user_isolation "
        "ON diagnostic_results"
    )
    op.drop_index(
        "ix_diagnostic_results_user_generated",
        table_name="diagnostic_results",
    )
    op.drop_index(
        "ix_diagnostic_results_user_id",
        table_name="diagnostic_results",
    )
    op.drop_table("diagnostic_results")
