"""Credit report imports security hardening.

Revision ID: 0015
Revises: 0014
Create Date: 2026-03-14

Changes:
  - Drop raw_text column (PII — unencrypted credit report text)
  - Recreate RLS policy with explicit WITH CHECK clause
  - Add DELETE grant to scorecard_app (cleanup of stuck/failed imports)
"""

from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── Drop raw_text column (PII) ───────────────────────────────────
    op.drop_column("credit_report_imports", "raw_text")

    # ── Recreate RLS policy with explicit WITH CHECK ─────────────────
    op.execute(
        "DROP POLICY IF EXISTS credit_report_imports_user_isolation "
        "ON credit_report_imports"
    )
    op.execute(
        """
        CREATE POLICY credit_report_imports_user_isolation
        ON credit_report_imports
        USING (user_id = current_setting('app.current_user_id', true))
        WITH CHECK (user_id = current_setting('app.current_user_id', true))
        """
    )

    # ── Add DELETE grant ─────────────────────────────────────────────
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'scorecard_app') THEN
                GRANT DELETE ON credit_report_imports TO scorecard_app;
            END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    # ── Revoke DELETE grant ──────────────────────────────────────────
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'scorecard_app') THEN
                REVOKE DELETE ON credit_report_imports FROM scorecard_app;
            END IF;
        END
        $$;
        """
    )

    # ── Recreate RLS policy without WITH CHECK (USING-only) ──────────
    op.execute(
        "DROP POLICY IF EXISTS credit_report_imports_user_isolation "
        "ON credit_report_imports"
    )
    op.execute(
        """
        CREATE POLICY credit_report_imports_user_isolation
        ON credit_report_imports
        USING (user_id = current_setting('app.current_user_id', true))
        """
    )

    # ── Add raw_text column back (nullable) ──────────────────────────
    import sqlalchemy as sa
    op.add_column(
        "credit_report_imports",
        sa.Column("raw_text", sa.Text(), nullable=True),
    )
