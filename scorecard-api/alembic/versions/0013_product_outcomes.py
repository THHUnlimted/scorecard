"""Step 4f: product_outcomes table.

Revision ID: 0013
Revises: 0012
Create Date: 2026-03-06

Creates:
  - product_outcomes table (mutable) with RLS
  - FKs to products.id and diagnostic_results.id
  - Indexes on (user_id), (user_id, created_at DESC), (product_id, outcome)
  - SELECT, INSERT, UPDATE grants to scorecard_app
"""

from alembic import op
import sqlalchemy as sa

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "product_outcomes",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("user_id", sa.String(255), nullable=False),
        sa.Column("product_id", sa.String(36), nullable=False),
        sa.Column(
            "outcome",
            sa.String(20),
            nullable=False,
            server_default="pending",
        ),
        sa.Column(
            "reported_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("credit_line_amount", sa.Integer(), nullable=True),
        sa.Column("denial_reason", sa.String(500), nullable=True),
        sa.Column("diagnostic_snapshot_id", sa.String(36), nullable=True),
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
        sa.ForeignKeyConstraint(
            ["product_id"], ["products.id"], name="fk_product_outcomes_product_id"
        ),
        sa.ForeignKeyConstraint(
            ["diagnostic_snapshot_id"],
            ["diagnostic_results.id"],
            name="fk_product_outcomes_diagnostic_snapshot_id",
        ),
    )

    op.create_index(
        "ix_product_outcomes_user_id",
        "product_outcomes",
        ["user_id"],
    )
    op.execute(
        "CREATE INDEX ix_product_outcomes_user_created "
        "ON product_outcomes (user_id, created_at DESC)"
    )
    op.create_index(
        "ix_product_outcomes_product_outcome",
        "product_outcomes",
        ["product_id", "outcome"],
    )

    # RLS: user isolation
    op.execute("ALTER TABLE product_outcomes ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE product_outcomes FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY product_outcomes_user_isolation
        ON product_outcomes
        USING (user_id = current_setting('app.current_user_id', true))
        """
    )

    # Mutable: SELECT + INSERT + UPDATE (pending → approved/denied)
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'scorecard_app') THEN
                GRANT SELECT, INSERT, UPDATE ON product_outcomes TO scorecard_app;
            END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    op.execute(
        "DROP POLICY IF EXISTS product_outcomes_user_isolation "
        "ON product_outcomes"
    )
    op.drop_index(
        "ix_product_outcomes_product_outcome",
        table_name="product_outcomes",
    )
    op.drop_index(
        "ix_product_outcomes_user_created",
        table_name="product_outcomes",
    )
    op.drop_index(
        "ix_product_outcomes_user_id",
        table_name="product_outcomes",
    )
    op.drop_table("product_outcomes")
