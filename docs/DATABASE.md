# Scorecard — Database Design Guidelines

> Source: Technical Specification v1.0, February 2026
> Scope: PostgreSQL schema principles, row-level security, audit logging, encryption, migrations
> Last updated: 2026-02-25 (Phase 2 implementation notes added, repo initialized)

---

## Core Principles

PostgreSQL is the system of record. Normalize to 3NF for transactional data (disputes, payments, account states). Selective denormalization for read-heavy views (dashboard aggregations, approval odds).

## Row-Level Security (RLS)

Enable RLS on **all user-facing tables**. A user must never access another user's credit data through any query path, including joins and aggregations. This is non-negotiable.

### RLS Implementation Notes (Phase 2)

**Database roles:** Two roles exist with critically different behavior:
- **`scorecard`** — superuser (`rolsuper=true, rolbypassrls=true`). PostgreSQL superusers bypass ALL RLS policies, even with `FORCE ROW LEVEL SECURITY` enabled. Use only for schema migrations and admin. **Never for application connections.**
- **`scorecard_app`** — non-superuser. RLS policies apply. All application connections (production, test, development) must use this role.

**If production `DATABASE_URL` uses the `scorecard` superuser, every user can see every other user's data. This is PostgreSQL by design and cannot be overridden.**

**RLS context mechanism:** User identity is set per-transaction via `SET LOCAL app.current_user_id = :uid`. RLS policies filter rows based on this variable. The `set_rls_user(db, user_id)` function in `app/database.py` handles this.

**Transaction-scoped context (critical):** `SET LOCAL` is cleared when a transaction commits. After `db.commit()`, any subsequent query runs without RLS filtering — a data leakage bug. This is fixed by an `after_begin` SQLAlchemy event listener in `app/database.py` that automatically re-sets the RLS context at the start of every new transaction within a session. Do not rely on a single `set_rls_user()` call surviving across commits.

**Dialect-aware behavior:** `set_rls_user()` is a no-op on non-PostgreSQL backends (SQLite). Unit tests running on SQLite never exercise RLS. RLS is verified exclusively by integration tests against Docker Postgres using the `scorecard_app` role.

**Tables with RLS enabled (Phase 2):** disputes, dispute_instances, dispute_letters, dispute_evidence, gap_recommendations. All verified by 9 dedicated RLS integration tests covering isolation, joins, and aggregates.

## Audit Logging

Every mutation to credit-sensitive data must produce an immutable audit record:
- Timestamp
- Actor (user ID or system process)
- Previous value
- New value

Records are append-only.

**What triggers audit:** Score updates, dispute state changes, letter generations, path modifications, account data changes.

### Audit Implementation (Phase 2)

Two complementary systems, not alternatives:

- **sqlalchemy-continuum:** Tracks field-level mutations — what changed, previous value, new value. Automatic on all models with `__versioned__` attribute. Creates `*_version` shadow tables. Covers: dispute fields, letter content changes, evidence metadata changes.
- **dispute_state_transitions:** Tracks workflow events — state A → state B, actor, timestamp, metadata dict. Append-only table. Covers: all 24 state machine transitions with trigger name and associated data.

These have **no overlap:** continuum tracks data changes, the transitions table tracks workflow events. Both are required. The boundary is documented in `tests/test_audit_boundary.py`.

## Encryption

Layered encryption (these are additive, not alternatives):

| Layer | Method | Scope |
|---|---|---|
| Application-level | AES-256-GCM | SSN fragments, full account numbers, bureau report data |
| Database-level | PostgreSQL TDE or RDS encryption | All data at rest |
| Transport | TLS 1.3 | All communications |

### Encryption Implementation (Phase 2)

- **EncryptionService** class in `app/services/encryption.py` — AES-256-GCM with unique nonce per encryption
- **EncryptedString** SQLAlchemy TypeDecorator — transparently encrypts on `bind_processor` (write), decrypts on `result_processor` (read). Drop-in replacement for `String` column type.
- **Key source:** `FIELD_ENCRYPTION_KEY` environment variable
- **Encrypted fields:** `account_number_last4` on disputes, `sender_name`, `sender_address`, `recipient_address` on letter drafts
- **Verification:** Each encryption produces unique ciphertext (GCM nonce ensures this). Verified by 4 integration tests against Docker Postgres.
- **NULL handling:** NULL values pass through without encryption/decryption

## Data Retention

Do not store data you do not need. After bureau report processing and tradeline extraction, purge raw reports after defined retention period. Define retention policies per data category. Enforce with automated deletion jobs.

## Migrations

Use **Alembic** for schema migrations. Every migration must be reversible. No raw SQL in application code.

### Migration Status (Phase 2)

5 migrations, single head. Chain: `0001 → 614812e2dda1 → [0002, 0003] → 0005 (merge)`. Verify single head with `alembic heads` before adding new migrations. If multiple heads exist, create a merge migration before proceeding.

## Key Domain Tables

### Built (Phase 2)
- **disputes** — Parent dispute records with creditor, error type, user ownership. RLS enabled.
- **dispute_instances** — Per-bureau state machine instances linked to parent dispute. Tracks current_state, bureau, response_due_at. RLS enabled.
- **dispute_letters** — Every version of every generated letter with compliance_status gating. Stores structured sections (JSON) and file paths (docx_path, pdf_path). PII fields encrypted. RLS enabled.
- **dispute_evidence** — Evidence metadata (type, date, relevance). AI receives metadata only, never raw files. RLS enabled.
- **dispute_state_transitions** — Append-only workflow audit trail. Actor, from/to states, trigger, metadata, timestamp.
- **gap_recommendations** — Cross-bureau gap detection results with priority scoring and dismissal tracking. RLS enabled.

### Not yet built (Phase 3+)
- **users** — Clerk-synced user profiles, preferences, financial constraints
- **accounts/tradelines** — Per-bureau account records with normalization layer
- **scores** — Per-model, per-bureau score history with timestamps
- **paths** — Credit building paths with step sequences (Phase 3)
- **path_steps** — Individual steps with dependencies, completion status, verification type (Phase 3)
- **products** — Credit card/loan catalog with per-product approval criteria (Phase 4)
- **notifications** — Multi-channel delivery tracking (Phase 4)
- **regulatory_changes** — Monitored regulatory updates with impact classification (Phase 4)

## Access Controls

RBAC for all internal tools. No engineer has unaudited access to production user credit data. Breakglass procedures for emergency access with mandatory post-incident review.

## Recommended Tools

| Tool | Purpose | Status |
|---|---|---|
| `sqlalchemy-continuum` | Model versioning — tracks previous/new values on every change | ✅ In use (Phase 2) |
| `pgAudit` | Database-level audit logging for all SQL operations | ⬜ Not yet configured |
| Alembic | Reversible schema migrations | ✅ In use (Phase 2) |
