"""Initial Phase 2 schema with RLS policies and pgAudit.

Revision ID: 0001
Revises: None
Create Date: 2026-02-24

Creates core Phase 2 tables:
  - disputes
  - dispute_instances
  - dispute_letters
  - dispute_state_transitions
  - dispute_evidence
  - sqlalchemy-continuum version tables

Enables:
  - Row-Level Security on all user-facing tables
  - pgAudit extension for database-level audit logging
  - Application role for RLS enforcement
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Tables that store user credit data and require RLS
RLS_TABLES = [
    "disputes",
    "dispute_instances",
    "dispute_letters",
    "dispute_evidence",
]


def upgrade() -> None:
    # ── pgAudit extension ──────────────────────────────────────────────
    # Requires shared_preload_libraries = 'pgaudit' in postgresql.conf
    # (handled by Dockerfile.postgres).  Server-level pgaudit.log is set
    # in the Docker CMD to 'write,ddl', auditing all write operations
    # and DDL across all tables.  No per-table configuration needed.
    # Conditional: pgaudit is not available on vanilla Postgres (e.g. GitHub Actions).
    conn = op.get_bind()
    result = conn.execute(sa.text(
        "SELECT 1 FROM pg_available_extensions WHERE name = 'pgaudit'"
    ))
    if result.fetchone():
        op.execute("CREATE EXTENSION IF NOT EXISTS pgaudit")

    # ── Application role for RLS ───────────────────────────────────────
    # The app connects as this role; RLS policies filter by user_id.
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'scorecard_app') THEN
                CREATE ROLE scorecard_app LOGIN;
            END IF;
        END
        $$
    """)
    # Grant usage to the app role on the public schema
    op.execute("GRANT USAGE ON SCHEMA public TO scorecard_app")

    # ── Disputes ───────────────────────────────────────────────────────
    op.create_table(
        "disputes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", sa.String(255), nullable=False, index=True),
        sa.Column("tradeline_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("bureau", sa.String(20), nullable=True),
        sa.Column("error_type", sa.String(255), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # ── Dispute instances (per-bureau state machine) ───────────────────
    op.create_table(
        "dispute_instances",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("dispute_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("disputes.id"), nullable=False),
        sa.Column("user_id", sa.String(255), nullable=False, index=True),
        sa.Column("bureau", sa.String(20), nullable=False),
        sa.Column("current_state", sa.String(50), nullable=False, server_default="identified"),
        sa.Column("response_due_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # ── Dispute letters ────────────────────────────────────────────────
    op.create_table(
        "dispute_letters",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("instance_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("dispute_instances.id"), nullable=False),
        sa.Column("user_id", sa.String(255), nullable=False, index=True),
        sa.Column("letter_type", sa.String(50), nullable=False),
        sa.Column("version", sa.Integer, nullable=False, server_default="1"),
        sa.Column("content", postgresql.JSONB, nullable=True),
        sa.Column("docx_path", sa.String(500), nullable=True),
        sa.Column("pdf_path", sa.String(500), nullable=True),
        sa.Column("status", sa.String(30), nullable=False, server_default="draft"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # ── Dispute state transitions (append-only audit trail) ────────────
    op.create_table(
        "dispute_state_transitions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("instance_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("dispute_instances.id"), nullable=False, index=True),
        sa.Column("from_state", sa.String(50), nullable=False),
        sa.Column("to_state", sa.String(50), nullable=False),
        sa.Column("trigger", sa.String(100), nullable=False),
        sa.Column("actor_type", sa.String(20), nullable=False),
        sa.Column("actor_id", sa.String(255), nullable=False),
        sa.Column("metadata", postgresql.JSONB, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # ── Dispute evidence metadata ──────────────────────────────────────
    op.create_table(
        "dispute_evidence",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("dispute_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("disputes.id"), nullable=False),
        sa.Column("user_id", sa.String(255), nullable=False, index=True),
        sa.Column("evidence_type", sa.String(100), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("file_reference", sa.String(500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # ── Enable RLS on all user-facing tables ───────────────────────────
    # RLS ensures a user can only access their own rows.  The policy
    # checks user_id against the session variable set by the application.
    for table in RLS_TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        # Policy: user can only see/modify rows where user_id matches
        op.execute(f"""
            CREATE POLICY {table}_user_isolation ON {table}
            USING (user_id = current_setting('app.current_user_id', true))
            WITH CHECK (user_id = current_setting('app.current_user_id', true))
        """)

    # Grant table access to the application role
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO scorecard_app")
    op.execute("GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO scorecard_app")

    # ── Protect append-only transition log from UPDATE/DELETE ──────────
    # Revoke UPDATE and DELETE on the transition log to enforce immutability.
    # The superuser/owner can still modify if needed for breakglass.
    op.execute("REVOKE UPDATE, DELETE ON dispute_state_transitions FROM scorecard_app")

    # pgAudit logging is configured at the server level (write + ddl)
    # via Dockerfile.postgres CMD flags.  All DML on these tables is
    # automatically captured without per-table configuration.


def downgrade() -> None:
    for table in RLS_TABLES:
        op.execute(f"DROP POLICY IF EXISTS {table}_user_isolation ON {table}")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")

    op.drop_table("dispute_evidence")
    op.drop_table("dispute_state_transitions")
    op.drop_table("dispute_letters")
    op.drop_table("dispute_instances")
    op.drop_table("disputes")

    op.execute("DROP EXTENSION IF EXISTS pgaudit")
