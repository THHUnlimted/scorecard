"""Step 3c: Credit improvement paths and path steps.

Revision ID: 0007
Revises: 0006
Create Date: 2026-02-26

Creates:
  - credit_paths table with RLS + continuum
  - path_steps table with FK to credit_paths, RLS + continuum
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def _enable_rls(table_name: str, policy_name: str | None = None) -> None:
    """Enable RLS + FORCE + user isolation policy on a table."""
    policy = policy_name or f"{table_name}_user_isolation"
    op.execute(f"ALTER TABLE {table_name} ENABLE ROW LEVEL SECURITY")
    op.execute(f"ALTER TABLE {table_name} FORCE ROW LEVEL SECURITY")
    op.execute(
        f"""
        CREATE POLICY {policy}
        ON {table_name}
        USING (user_id = current_setting('app.current_user_id', true))
        """
    )


def _grant_to_app_role(table_name: str, privileges: str = "SELECT, INSERT, UPDATE") -> None:
    """Grant privileges to scorecard_app role with IF EXISTS guard."""
    op.execute(
        f"""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'scorecard_app') THEN
                GRANT {privileges} ON {table_name} TO scorecard_app;
            END IF;
        END
        $$;
        """
    )


def _create_version_table(
    table_name: str,
    columns: list[sa.Column],
) -> None:
    """Create a continuum version table following the 0006 pattern."""
    version_table = f"{table_name}_version"
    all_columns = columns + [
        sa.Column("transaction_id", sa.BigInteger(), autoincrement=False, nullable=False),
        sa.Column("end_transaction_id", sa.BigInteger(), nullable=True),
        sa.Column("operation_type", sa.SmallInteger(), nullable=False),
    ]
    op.create_table(version_table, *all_columns)
    # Standard continuum indexes
    op.create_index(
        f"ix_{version_table}_end_transaction_id",
        version_table, ["end_transaction_id"],
    )
    op.create_index(
        f"ix_{version_table}_operation_type",
        version_table, ["operation_type"],
    )
    op.create_index(
        f"ix_{version_table}_transaction_id",
        version_table, ["transaction_id"],
    )


def upgrade() -> None:
    # ---------------------------------------------------------------
    # 1. credit_paths table
    # ---------------------------------------------------------------
    op.create_table(
        "credit_paths",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(255), nullable=False, index=True),
        sa.Column("goal_type", sa.String(50), nullable=False),
        sa.Column("strategy", sa.String(50), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("estimated_timeline_days", sa.Integer(), nullable=False),
        sa.Column("estimated_score_impact_low", sa.Integer(), nullable=False),
        sa.Column("estimated_score_impact_high", sa.Integer(), nullable=False),
        sa.Column("tradeoffs", sa.Text(), nullable=True),
        sa.Column("status", sa.String(50), nullable=False),
        sa.Column("financial_constraints", postgresql.JSONB, nullable=True),
        sa.Column("compliance_status", sa.String(50), nullable=False),
        sa.Column("ai_model_used", sa.String(100), nullable=True),
        sa.Column("ai_cost_estimate", sa.Float(), nullable=True),
        sa.Column("generation_group_id", sa.String(36), nullable=False),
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
    _enable_rls("credit_paths")
    _grant_to_app_role("credit_paths")

    # credit_paths_version (continuum)
    _create_version_table(
        "credit_paths",
        [
            sa.Column("id", sa.String(36), autoincrement=False, nullable=False),
            sa.Column("user_id", sa.String(255), autoincrement=False, nullable=True),
            sa.Column("goal_type", sa.String(50), autoincrement=False, nullable=True),
            sa.Column("strategy", sa.String(50), autoincrement=False, nullable=True),
            sa.Column("title", sa.String(255), autoincrement=False, nullable=True),
            sa.Column("description", sa.Text(), autoincrement=False, nullable=True),
            sa.Column("estimated_timeline_days", sa.Integer(), autoincrement=False, nullable=True),
            sa.Column("estimated_score_impact_low", sa.Integer(), autoincrement=False, nullable=True),
            sa.Column("estimated_score_impact_high", sa.Integer(), autoincrement=False, nullable=True),
            sa.Column("tradeoffs", sa.Text(), autoincrement=False, nullable=True),
            sa.Column("status", sa.String(50), autoincrement=False, nullable=True),
            sa.Column("financial_constraints", postgresql.JSONB, autoincrement=False, nullable=True),
            sa.Column("compliance_status", sa.String(50), autoincrement=False, nullable=True),
            sa.Column("ai_model_used", sa.String(100), autoincrement=False, nullable=True),
            sa.Column("ai_cost_estimate", sa.Float(), autoincrement=False, nullable=True),
            sa.Column("generation_group_id", sa.String(36), autoincrement=False, nullable=True),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("now()"),
                autoincrement=False,
                nullable=True,
            ),
            sa.Column(
                "updated_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("now()"),
                autoincrement=False,
                nullable=True,
            ),
            sa.PrimaryKeyConstraint("id", "transaction_id"),
        ],
    )

    # ---------------------------------------------------------------
    # 2. path_steps table
    # ---------------------------------------------------------------
    op.create_table(
        "path_steps",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(255), nullable=False, index=True),
        sa.Column("path_id", sa.String(36), sa.ForeignKey("credit_paths.id"), nullable=False),
        sa.Column("step_order", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("action_type", sa.String(100), nullable=False),
        sa.Column("action_params", postgresql.JSONB, nullable=True),
        sa.Column("estimated_duration_days", sa.Integer(), nullable=False),
        sa.Column("estimated_score_impact_low", sa.Integer(), nullable=False),
        sa.Column("estimated_score_impact_high", sa.Integer(), nullable=False),
        sa.Column("depends_on", postgresql.JSONB, nullable=True),
        sa.Column("status", sa.String(50), nullable=False),
        sa.Column("verification_type", sa.String(50), nullable=True),
        sa.Column("verification_notes", sa.Text(), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("compliance_status", sa.String(50), nullable=False),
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
    _enable_rls("path_steps")
    _grant_to_app_role("path_steps")

    # path_steps_version (continuum)
    _create_version_table(
        "path_steps",
        [
            sa.Column("id", sa.String(36), autoincrement=False, nullable=False),
            sa.Column("user_id", sa.String(255), autoincrement=False, nullable=True),
            sa.Column("path_id", sa.String(36), autoincrement=False, nullable=True),
            sa.Column("step_order", sa.Integer(), autoincrement=False, nullable=True),
            sa.Column("title", sa.String(255), autoincrement=False, nullable=True),
            sa.Column("description", sa.Text(), autoincrement=False, nullable=True),
            sa.Column("action_type", sa.String(100), autoincrement=False, nullable=True),
            sa.Column("action_params", postgresql.JSONB, autoincrement=False, nullable=True),
            sa.Column("estimated_duration_days", sa.Integer(), autoincrement=False, nullable=True),
            sa.Column("estimated_score_impact_low", sa.Integer(), autoincrement=False, nullable=True),
            sa.Column("estimated_score_impact_high", sa.Integer(), autoincrement=False, nullable=True),
            sa.Column("depends_on", postgresql.JSONB, autoincrement=False, nullable=True),
            sa.Column("status", sa.String(50), autoincrement=False, nullable=True),
            sa.Column("verification_type", sa.String(50), autoincrement=False, nullable=True),
            sa.Column("verification_notes", sa.Text(), autoincrement=False, nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), autoincrement=False, nullable=True),
            sa.Column("compliance_status", sa.String(50), autoincrement=False, nullable=True),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("now()"),
                autoincrement=False,
                nullable=True,
            ),
            sa.Column(
                "updated_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("now()"),
                autoincrement=False,
                nullable=True,
            ),
            sa.PrimaryKeyConstraint("id", "transaction_id"),
        ],
    )


def downgrade() -> None:
    # Drop version tables first (no FK dependencies)
    for vt in ("path_steps_version", "credit_paths_version"):
        op.drop_index(f"ix_{vt}_transaction_id", table_name=vt)
        op.drop_index(f"ix_{vt}_operation_type", table_name=vt)
        op.drop_index(f"ix_{vt}_end_transaction_id", table_name=vt)
        op.drop_table(vt)

    # Drop RLS policies, then tables (path_steps first due to FK)
    for table in ("path_steps", "credit_paths"):
        op.execute(f"DROP POLICY IF EXISTS {table}_user_isolation ON {table}")
        op.drop_table(table)
