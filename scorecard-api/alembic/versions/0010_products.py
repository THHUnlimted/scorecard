"""Add products table (credit card/loan catalog).

Revision ID: 0010
Revises: 0009
Create Date: 2026-03-03
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "products",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("issuer", sa.String(255), nullable=False),
        sa.Column("product_name", sa.String(255), nullable=False),
        sa.Column("product_type", sa.String(50), nullable=False),
        sa.Column("category", sa.String(50), nullable=False),
        sa.Column("data_confidence", sa.String(50), nullable=False),
        sa.Column("preferred_scoring_model", sa.String(50), nullable=True),
        sa.Column("preferred_bureau", sa.String(50), nullable=True),
        sa.Column("min_fico_score", sa.Integer(), nullable=True),
        sa.Column("min_income", sa.Integer(), nullable=True),
        sa.Column("max_utilization", sa.Float(), nullable=True),
        sa.Column("max_dti", sa.Float(), nullable=True),
        sa.Column("min_account_age_months", sa.Integer(), nullable=True),
        sa.Column("max_inquiries_12mo", sa.Integer(), nullable=True),
        sa.Column("special_requirements", postgresql.JSONB(), nullable=True),
        sa.Column("annual_fee", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("signup_bonus_description", sa.Text(), nullable=True),
        sa.Column("affiliate_url", sa.String(1000), nullable=True),
        sa.Column("affiliate_commission_cents", sa.Integer(), nullable=True),
        sa.Column(
            "is_active", sa.Boolean(), nullable=False, server_default="true"
        ),
        sa.Column(
            "last_verified_at", sa.DateTime(timezone=True), nullable=True
        ),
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
        sa.UniqueConstraint("issuer", "product_name", name="uq_products_issuer_name"),
    )

    op.create_index("ix_products_issuer", "products", ["issuer"])
    op.create_index("ix_products_category", "products", ["category"])
    op.create_index("ix_products_product_type", "products", ["product_type"])
    op.create_index("ix_products_is_active", "products", ["is_active"])

    # No RLS — products are shared data, not user-owned

    # Grant privileges if scorecard_app role exists
    op.execute(
        "DO $$ BEGIN "
        "IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'scorecard_app') THEN "
        "GRANT SELECT, INSERT, UPDATE, DELETE ON products TO scorecard_app; "
        "END IF; "
        "END $$"
    )


def downgrade() -> None:
    op.drop_index("ix_products_is_active", table_name="products")
    op.drop_index("ix_products_product_type", table_name="products")
    op.drop_index("ix_products_category", table_name="products")
    op.drop_index("ix_products_issuer", table_name="products")
    op.drop_table("products")
