"""Add encrypted account_number_last4 to dispute_instances.

Revision ID: 0002
Revises: 614812e2dda1
Create Date: 2026-02-24

This column stores PII (last 4 digits of account numbers) encrypted at
the application level using AES-256-GCM via the EncryptedString TypeDecorator.
The column type is VARCHAR(500) to accommodate the base64-encoded ciphertext
(nonce + AES-GCM tag + ciphertext is larger than the plaintext).
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic
revision = "0002"
down_revision = "614812e2dda1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "dispute_instances",
        sa.Column("account_number_last4", sa.String(500), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("dispute_instances", "account_number_last4")
