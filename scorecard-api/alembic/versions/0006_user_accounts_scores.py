"""Step 3b: User profiles, credit accounts, scores, and score simulations.

Revision ID: 0006
Revises: 0005
Create Date: 2026-02-26

Creates:
  - users table (Clerk user_id PK) with RLS + continuum
  - accounts table with RLS + continuum
  - scores table (append-only: SELECT + INSERT only) with RLS
  - score_simulations table with RLS + continuum
  - Continuum version tables for users, accounts, score_simulations
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = "0006"
down_revision = "0005"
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
    """Create a continuum version table following the 614812e2dda1 pattern."""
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
    # 1. users table
    # ---------------------------------------------------------------
    op.create_table(
        "users",
        sa.Column("user_id", sa.String(255), primary_key=True),
        sa.Column("email", sa.String(500), nullable=True),
        sa.Column("display_name", sa.String(255), nullable=True),
        sa.Column("available_cash", sa.Float(), nullable=True),
        sa.Column("monthly_income", sa.Float(), nullable=True),
        sa.Column("preferences", postgresql.JSONB, nullable=True),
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
    _enable_rls("users")
    _grant_to_app_role("users")

    # users_version (continuum)
    _create_version_table(
        "users",
        [
            sa.Column("user_id", sa.String(255), autoincrement=False, nullable=False),
            sa.Column("email", sa.String(500), autoincrement=False, nullable=True),
            sa.Column("display_name", sa.String(255), autoincrement=False, nullable=True),
            sa.Column("available_cash", sa.Float(), autoincrement=False, nullable=True),
            sa.Column("monthly_income", sa.Float(), autoincrement=False, nullable=True),
            sa.Column("preferences", postgresql.JSONB, autoincrement=False, nullable=True),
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
            sa.PrimaryKeyConstraint("user_id", "transaction_id"),
        ],
    )

    # ---------------------------------------------------------------
    # 2. accounts table
    # ---------------------------------------------------------------
    op.create_table(
        "accounts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(255), nullable=False, index=True),
        sa.Column("creditor_name", sa.String(255), nullable=False),
        sa.Column("account_type", sa.String(50), nullable=False),
        sa.Column("account_number_last4", sa.String(500), nullable=True),
        sa.Column("current_balance", sa.Float(), nullable=True),
        sa.Column("credit_limit", sa.Float(), nullable=True),
        sa.Column("monthly_payment", sa.Float(), nullable=True),
        sa.Column("payment_status", sa.String(50), nullable=True),
        sa.Column("date_opened", sa.Date(), nullable=True),
        sa.Column("date_closed", sa.Date(), nullable=True),
        sa.Column("last_payment_date", sa.Date(), nullable=True),
        sa.Column("late_payments_30", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("late_payments_60", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("late_payments_90", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_authorized_user", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("bureau", sa.String(50), nullable=True),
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
    _enable_rls("accounts")
    _grant_to_app_role("accounts")

    # accounts_version (continuum)
    _create_version_table(
        "accounts",
        [
            sa.Column("id", sa.String(36), autoincrement=False, nullable=False),
            sa.Column("user_id", sa.String(255), autoincrement=False, nullable=True),
            sa.Column("creditor_name", sa.String(255), autoincrement=False, nullable=True),
            sa.Column("account_type", sa.String(50), autoincrement=False, nullable=True),
            sa.Column("account_number_last4", sa.String(500), autoincrement=False, nullable=True),
            sa.Column("current_balance", sa.Float(), autoincrement=False, nullable=True),
            sa.Column("credit_limit", sa.Float(), autoincrement=False, nullable=True),
            sa.Column("monthly_payment", sa.Float(), autoincrement=False, nullable=True),
            sa.Column("payment_status", sa.String(50), autoincrement=False, nullable=True),
            sa.Column("date_opened", sa.Date(), autoincrement=False, nullable=True),
            sa.Column("date_closed", sa.Date(), autoincrement=False, nullable=True),
            sa.Column("last_payment_date", sa.Date(), autoincrement=False, nullable=True),
            sa.Column("late_payments_30", sa.Integer(), autoincrement=False, nullable=True),
            sa.Column("late_payments_60", sa.Integer(), autoincrement=False, nullable=True),
            sa.Column("late_payments_90", sa.Integer(), autoincrement=False, nullable=True),
            sa.Column("is_authorized_user", sa.Boolean(), autoincrement=False, nullable=True),
            sa.Column("bureau", sa.String(50), autoincrement=False, nullable=True),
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
    # 3. scores table (append-only)
    # ---------------------------------------------------------------
    op.create_table(
        "scores",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(255), nullable=False, index=True),
        sa.Column("bureau", sa.String(50), nullable=False),
        sa.Column("scoring_model", sa.String(50), nullable=False),
        sa.Column("score_value", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(50), nullable=False),
        sa.Column("score_date", sa.DateTime(timezone=True), nullable=True),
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
    _enable_rls("scores")
    # Append-only: SELECT + INSERT only, no UPDATE or DELETE
    _grant_to_app_role("scores", privileges="SELECT, INSERT")

    # NO version table for scores — append-only, immutable

    # ---------------------------------------------------------------
    # 4. score_simulations table
    # ---------------------------------------------------------------
    op.create_table(
        "score_simulations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(255), nullable=False, index=True),
        sa.Column("action_type", sa.String(50), nullable=False),
        sa.Column("action_params", postgresql.JSONB, nullable=True),
        sa.Column("results", postgresql.JSONB, nullable=True),
        sa.Column("explanation_text", sa.Text(), nullable=True),
        sa.Column("disclaimer_text", sa.Text(), nullable=False),
        sa.Column("compliance_status", sa.String(50), nullable=False),
        sa.Column("confidence_level", sa.String(50), nullable=True),
        sa.Column("factors", postgresql.JSONB, nullable=True),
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
    _enable_rls("score_simulations")
    _grant_to_app_role("score_simulations")

    # score_simulations_version (continuum)
    _create_version_table(
        "score_simulations",
        [
            sa.Column("id", sa.String(36), autoincrement=False, nullable=False),
            sa.Column("user_id", sa.String(255), autoincrement=False, nullable=True),
            sa.Column("action_type", sa.String(50), autoincrement=False, nullable=True),
            sa.Column("action_params", postgresql.JSONB, autoincrement=False, nullable=True),
            sa.Column("results", postgresql.JSONB, autoincrement=False, nullable=True),
            sa.Column("explanation_text", sa.Text(), autoincrement=False, nullable=True),
            sa.Column("disclaimer_text", sa.Text(), autoincrement=False, nullable=True),
            sa.Column("compliance_status", sa.String(50), autoincrement=False, nullable=True),
            sa.Column("confidence_level", sa.String(50), autoincrement=False, nullable=True),
            sa.Column("factors", postgresql.JSONB, autoincrement=False, nullable=True),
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
    for vt in ("score_simulations_version", "accounts_version", "users_version"):
        op.drop_index(f"ix_{vt}_transaction_id", table_name=vt)
        op.drop_index(f"ix_{vt}_operation_type", table_name=vt)
        op.drop_index(f"ix_{vt}_end_transaction_id", table_name=vt)
        op.drop_table(vt)

    # Drop RLS policies, then tables
    for table in ("score_simulations", "scores", "accounts", "users"):
        op.execute(f"DROP POLICY IF EXISTS {table}_user_isolation ON {table}")
        op.drop_table(table)
