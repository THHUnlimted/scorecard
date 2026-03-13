"""Credit report imports tracking table.

Revision ID: 0014
Revises: 0013
Create Date: 2026-03-12

Creates:
  - credit_report_imports table (mutable) with RLS
  - Indexes on (user_id), (file_hash), (user_id, created_at DESC)
  - SELECT, INSERT, UPDATE grants to scorecard_app
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "credit_report_imports",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("user_id", sa.String(255), nullable=False),
        sa.Column("file_hash", sa.String(64), nullable=False),
        sa.Column("file_name", sa.String(255), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("bureau", sa.String(50), nullable=True),
        sa.Column(
            "status",
            sa.String(20),
            nullable=False,
            server_default="processing",
        ),
        sa.Column(
            "accounts_found",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
        sa.Column(
            "accounts_created",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
        sa.Column(
            "accounts_updated",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
        sa.Column(
            "scores_found",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
        sa.Column(
            "scores_created",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("raw_text", sa.Text(), nullable=True),
        sa.Column("import_summary", JSONB(), nullable=True),
        sa.Column("parse_warnings", JSONB(), nullable=True),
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
        "ix_credit_report_imports_user_id",
        "credit_report_imports",
        ["user_id"],
    )
    op.create_index(
        "ix_credit_report_imports_file_hash",
        "credit_report_imports",
        ["file_hash"],
    )
    op.execute(
        "CREATE INDEX ix_credit_report_imports_user_created "
        "ON credit_report_imports (user_id, created_at DESC)"
    )

    # RLS: user isolation
    op.execute("ALTER TABLE credit_report_imports ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE credit_report_imports FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY credit_report_imports_user_isolation
        ON credit_report_imports
        USING (user_id = current_setting('app.current_user_id', true))
        """
    )

    # Mutable: SELECT + INSERT + UPDATE (processing → completed/failed)
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'scorecard_app') THEN
                GRANT SELECT, INSERT, UPDATE ON credit_report_imports TO scorecard_app;
            END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    op.execute(
        "DROP POLICY IF EXISTS credit_report_imports_user_isolation "
        "ON credit_report_imports"
    )
    op.drop_index(
        "ix_credit_report_imports_user_created",
        table_name="credit_report_imports",
    )
    op.drop_index(
        "ix_credit_report_imports_file_hash",
        table_name="credit_report_imports",
    )
    op.drop_index(
        "ix_credit_report_imports_user_id",
        table_name="credit_report_imports",
    )
    op.drop_table("credit_report_imports")
