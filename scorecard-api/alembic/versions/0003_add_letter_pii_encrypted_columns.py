"""Add encrypted PII columns to dispute_letters.

Step 2c: sender_name, sender_address, recipient_address are stored
encrypted at rest using AES-256-GCM via EncryptedString TypeDecorator.

Revision ID: 0003
Revises: 614812e2dda1
Create Date: 2026-02-24
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = "0003"
down_revision = "614812e2dda1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # PII columns — stored as VARCHAR to hold base64-encoded AES-256-GCM ciphertext
    op.add_column(
        "dispute_letters",
        sa.Column("sender_name", sa.String(500), nullable=True),
    )
    op.add_column(
        "dispute_letters",
        sa.Column("sender_address", sa.String(1000), nullable=True),
    )
    op.add_column(
        "dispute_letters",
        sa.Column("recipient_address", sa.String(1000), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("dispute_letters", "recipient_address")
    op.drop_column("dispute_letters", "sender_address")
    op.drop_column("dispute_letters", "sender_name")
