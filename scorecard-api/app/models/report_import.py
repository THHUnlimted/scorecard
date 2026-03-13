"""CreditReportImport model — tracks PDF credit report uploads and parse results.

Mutable: status transitions from processing → completed/failed/duplicate.
RLS enforced via user_id (UserOwnedMixin).
"""

import enum

from sqlalchemy import Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UserOwnedMixin, generate_uuid


class ImportStatus(str, enum.Enum):
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    DUPLICATE = "duplicate"


class CreditReportImport(Base, TimestampMixin, UserOwnedMixin):
    """Tracks a credit report PDF upload and its parsing results.

    Mutable — status transitions from processing → completed/failed/duplicate.
    RLS enforced via user_id (UserOwnedMixin).
    """

    __tablename__ = "credit_report_imports"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=generate_uuid
    )
    file_hash: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True
    )
    file_name: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    file_size_bytes: Mapped[int] = mapped_column(
        Integer, nullable=False
    )
    bureau: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="processing"
    )
    accounts_found: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    accounts_created: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    accounts_updated: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    scores_found: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    scores_created: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    error_message: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )
    raw_text: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )
    import_summary: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True
    )
    parse_warnings: Mapped[list | None] = mapped_column(
        JSONB, nullable=True
    )
