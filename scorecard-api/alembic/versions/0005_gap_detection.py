"""Step 2e: Gap recommendations table and tradeline fields.

Revision ID: 0005
Revises: 0002, 0003
Create Date: 2026-02-24

Creates:
  - gap_recommendations table with RLS
  - Adds creditor_name, reported_balance columns to dispute_instances
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = "0005"
down_revision = ("0002", "0003")
branch_labels = None
depends_on = None


def upgrade() -> None:
    # --- Add tradeline fields to dispute_instances ---
    op.add_column(
        "dispute_instances",
        sa.Column("creditor_name", sa.String(255), nullable=True),
    )
    op.add_column(
        "dispute_instances",
        sa.Column("reported_balance", sa.Float(), nullable=True),
    )

    # --- Create gap_recommendations table ---
    op.create_table(
        "gap_recommendations",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
        ),
        sa.Column("user_id", sa.String(255), nullable=False, index=True),
        sa.Column(
            "source_instance_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("dispute_instances.id"),
            nullable=False,
            index=True,
        ),
        sa.Column("source_bureau", sa.String(50), nullable=False),
        sa.Column("target_bureau", sa.String(50), nullable=False),
        sa.Column("creditor_name", sa.String(255), nullable=False),
        sa.Column("account_number_suffix", sa.String(50), nullable=True),
        sa.Column("gap_type", sa.String(50), nullable=False),
        sa.Column("match_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("priority_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(50), nullable=False, server_default="pending"),
        sa.Column(
            "prefilled_instance_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("dispute_instances.id"),
            nullable=True,
        ),
        sa.Column("metadata", postgresql.JSONB, nullable=True),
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
    )

    # --- RLS on gap_recommendations ---
    # Enable RLS
    op.execute("ALTER TABLE gap_recommendations ENABLE ROW LEVEL SECURITY")

    # Create RLS policy
    op.execute(
        """
        CREATE POLICY gap_recommendations_user_isolation
        ON gap_recommendations
        USING (user_id = current_setting('app.current_user_id', true))
        """
    )

    # Grant permissions to application role
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'scorecard_app') THEN
                GRANT SELECT, INSERT, UPDATE ON gap_recommendations TO scorecard_app;
            END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    # Drop RLS policy
    op.execute(
        "DROP POLICY IF EXISTS gap_recommendations_user_isolation "
        "ON gap_recommendations"
    )

    # Drop table
    op.drop_table("gap_recommendations")

    # Remove columns from dispute_instances
    op.drop_column("dispute_instances", "reported_balance")
    op.drop_column("dispute_instances", "creditor_name")
