# Scorecard — Database Design Guidelines

> Source: Technical Specification v1.0, February 2026
> Scope: PostgreSQL schema principles, row-level security, audit logging, encryption, migrations
> Last updated: 2026-03-10 (Step 5f — Phase 5 complete, no schema changes in Phase 5, tagged v0.5.0)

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

**Tables with RLS enabled (Step 3b):** users, accounts, scores, score_simulations. Verified by 8 dedicated RLS integration tests in `tests/integration/test_phase3b_rls.py`.

**Tables with RLS enabled (Step 3c):** credit_paths, path_steps. Verified by 4 dedicated RLS integration tests in `tests/integration/test_phase3c_rls.py`.

**Tables with RLS enabled (Step 3d):** path_step_transitions. Append-only audit trail for step workflow state transitions. Verified by 2 RLS integration tests in `tests/integration/test_phase3d_rls.py`.

**Tables with RLS enabled (Step 3e):** path_recalculations. Verified by 2 RLS integration tests in `tests/integration/test_phase3d_rls.py`.

**Tables with RLS enabled (Step 4b):** diagnostic_results. Verified by 5 RLS integration tests in `tests/integration/test_diagnostic_rls.py`.

**Tables with RLS enabled (Step 4e):** notifications, notification_preferences. SELECT + INSERT + UPDATE grants to `scorecard_app` (mutable — status updates, preference toggles). Verified by 5 RLS integration tests in `tests/integration/test_notifications_rls.py`.

**Tables with RLS enabled (Step 4f):** product_outcomes. SELECT + INSERT + UPDATE grants to `scorecard_app` (mutable — outcome transitions from pending → approved/denied). Verified by 5 RLS integration tests in `tests/integration/test_outcomes_rls.py`.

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

### Encryption Rules for Credit Report Data (Post-5-post1)

- **`credit_report_imports.raw_text`** — MUST use `EncryptedString` if retained. Contains full extracted credit report text with SSNs, account numbers, addresses, employer names. Preferred approach: remove the column entirely — storing raw credit report text has no clear product benefit and maximizes regulatory exposure.
- **JSONB columns storing per-account credit data** (e.g., `import_summary`) must NOT contain PII. Use aggregate counts only (e.g., `{"accounts_found": 5, "scores_found": 3, "bureau": "equifax"}`). Never store `creditor_name`, `account_number`, `balance`, or any other per-account details in unencrypted JSONB.
- **Rule of thumb:** Any new column that stores credit report content — raw text, parsed fields, or summaries — must either use `EncryptedString` or be designed to exclude PII entirely. This applies to all future migrations.

## Data Retention

Do not store data you do not need. After bureau report processing and tradeline extraction, purge raw reports after defined retention period. Define retention policies per data category. Enforce with automated deletion jobs.

## Migrations

Use **Alembic** for schema migrations. Every migration must be reversible. No raw SQL in application code.

### Migration Status (through Phase 4)

14 migrations, single head at `0014`. Chain: `0001 → 614812e2dda1 → [0002, 0003] → 0005 (merge) → 0006 → 0007 → 0008 → 0009 → 0010 → 0011 → 0012 → 0013 → 0014`. Verify single head with `alembic heads` before adding new migrations. If multiple heads exist, create a merge migration before proceeding.

## Key Domain Tables

### Built (Phase 2)
- **disputes** — Parent dispute records with creditor, error type, user ownership. RLS enabled.
- **dispute_instances** — Per-bureau state machine instances linked to parent dispute. Tracks current_state, bureau, response_due_at. RLS enabled.
- **dispute_letters** — Every version of every generated letter with compliance_status gating. Stores structured sections (JSON) and file paths (docx_path, pdf_path). PII fields encrypted. RLS enabled.
- **dispute_evidence** — Evidence metadata (type, date, relevance). AI receives metadata only, never raw files. RLS enabled.
- **dispute_state_transitions** — Append-only workflow audit trail. Actor, from/to states, trigger, metadata, timestamp.
- **gap_recommendations** — Cross-bureau gap detection results with priority scoring and dismissal tracking. RLS enabled.

### Built (Step 3b)
- **users** — User profiles keyed by Clerk JWT `sub` claim (PK = `user_id`, NOT UUID). Columns: `user_id` (PK, String 255), `email` (EncryptedString — AES-256-GCM), `display_name`, `available_cash`, `monthly_income`, `preferences` (JSONB), timestamps. RLS enabled. Continuum versioned. Does NOT use UserOwnedMixin because `user_id` IS the PK — RLS filters on `user_id` directly.
- **accounts** — Credit account/tradeline records. UUID PK. Columns: `id`, `user_id`, `creditor_name`, `account_type` (8 types: credit_card, auto_loan, mortgage, student_loan, personal_loan, home_equity, collection, other), `account_number_last4` (EncryptedString), `current_balance`, `credit_limit`, `monthly_payment`, `payment_status` (10 statuses), `date_opened`, `date_closed`, `last_payment_date`, `late_payments_30/60/90`, `is_authorized_user`, `bureau`, timestamps. RLS via UserOwnedMixin. Continuum versioned.
- **scores** — Append-only credit score records. UUID PK. Columns: `id`, `user_id`, `bureau`, `scoring_model` (8 models: fico_8, fico_auto_8, fico_bankcard_8, fico_2, fico_4, fico_5, vantage_3, vantage_4), `score_value` (int), `source` (manual_entry, credit_report_import, monitoring_service), `score_date`, timestamps. RLS via UserOwnedMixin. **No continuum versioning** — scores are immutable. DB GRANT restricts `scorecard_app` to SELECT + INSERT only (no UPDATE/DELETE).
- **score_simulations** — Simulation result records. UUID PK. Columns: `id`, `user_id`, `action_type` (6 types: pay_down_balance, open_account, close_account, dispute_item, become_authorized_user, request_credit_limit_increase), `action_params` (JSONB), `results` (JSONB — per-model score ranges), `explanation_text` (AI-generated, nullable), `disclaimer_text` (required), `compliance_status` (compliance_passed, compliance_failed, pending_review), `confidence_level` (high, medium, low), `factors` (JSONB), timestamps. RLS via UserOwnedMixin. Continuum versioned. Failed compliance simulations are stored for audit but return HTTP 422.
- **Encryption (Step 3b):** `email` on users, `account_number_last4` on accounts. Verified by 2 integration tests in `tests/integration/test_phase3b_encryption.py`.

### Built (Step 3c)
- **credit_paths** — AI-generated credit improvement paths. UUID PK. Columns: `id`, `user_id`, `goal_type` (mortgage_readiness, general_improvement, card_approval), `strategy` (recommended, faster, risky), `title`, `description`, `estimated_timeline_days`, `estimated_score_impact_low/high`, `tradeoffs`, `status` (active, completed, abandoned), `financial_constraints` (JSONB), `compliance_status`, `ai_model_used`, `ai_cost_estimate`, `generation_group_id`, timestamps. RLS via UserOwnedMixin. Continuum versioned. Three paths generated per request, linked by generation_group_id.
- **path_steps** — Individual steps within credit paths. UUID PK. Columns: `id`, `user_id`, `path_id` (FK → credit_paths.id), `step_order`, `title`, `description`, `action_type`, `action_params` (JSONB), `estimated_duration_days`, `estimated_score_impact_low/high`, `depends_on` (JSONB list of step IDs — DAG), `status` (pending, in_progress, completed, skipped, failed), `verification_type` (self_reported, score_check, account_update, document_upload), `verification_notes`, `completed_at`, `compliance_status`, timestamps. RLS via UserOwnedMixin. Continuum versioned. Step dependencies validated via Kahn's algorithm (cycle detection).

### Built (Step 3d)
- **path_step_transitions** — Append-only audit trail for step workflow state machine transitions. UUID PK. Columns: `id`, `step_id` (FK → path_steps.id), `user_id`, `from_status`, `to_status`, `trigger` (start, complete, fail, skip, unlock), `actor_type` (user, system), `actor_id`, `metadata` (JSONB), `created_at`. RLS enabled. **No continuum versioning** — append-only by design (INSERT only). Index on `(step_id, created_at)`. Follows same pattern as `dispute_state_transitions`. System-only triggers (unlock) enforce actor_type=system at the service layer.
- **score_simulations.ai_cost_estimate** — New Float column added to track AI generation cost per simulation.

### Built (Step 3e)
- **path_recalculations** — Tracks path recalculation events triggered by credit profile changes. String PK (`generate_uuid`). Columns: `id`, `user_id`, `trigger_type` (manual, score_change, utilization_change, new_account), `trigger_data` (JSONB, nullable), `old_path_id` (FK → credit_paths.id, nullable), `new_path_id` (FK → credit_paths.id, nullable), `diff_summary` (JSONB, nullable — contains `summary`, `added_steps`, `removed_steps`, `modified_steps`, `preserved_steps`), `status` (pending, completed, failed, skipped), `error_message` (Text, nullable), timestamps. RLS via UserOwnedMixin. Indexes: `(user_id, created_at)`, `(user_id, status)`.
- **users.last_recalculation_at** — DateTime(timezone=True) column for 24-hour recalculation frequency cap enforcement. Compared against current time in both HTTP endpoint and Celery task.
- **credit_paths.status** — Added `SUPERSEDED` to PathStatus enum. Old paths are marked SUPERSEDED when replaced by recalculation. Enum values: active, completed, abandoned, **superseded**.

### Built (Step 4a)
- **products** — Credit card/loan catalog with per-product underwriting criteria. UUID PK (`generate_uuid`). Columns: `id`, `issuer` (String 255, indexed), `product_name` (String 255), `product_type` (credit_card, personal_loan, auto_loan, secured_card), `category` (travel, cash_back, balance_transfer, student, business, secured, rewards), `data_confidence` (verified, community, estimated), `preferred_scoring_model` (nullable, reuses ScoringModel enum), `preferred_bureau` (String 50, nullable), `min_fico_score` (nullable), `min_income` (nullable), `max_utilization` (nullable), `max_dti` (nullable), `min_account_age_months` (nullable), `max_inquiries_12mo` (nullable), `special_requirements` (JSONB, nullable), `annual_fee` (Integer, cents, default 0), `signup_bonus_description` (Text, nullable), `affiliate_url` (EncryptedString 1000, nullable), `affiliate_commission_cents` (Integer, nullable), `is_active` (Boolean, default true), `last_verified_at` (DateTime, nullable), timestamps. **No RLS** — products are shared data, not user-owned. **No continuum versioning** — manual audit via `last_verified_at`. Unique constraint on `(issuer, product_name)`. Indexes: issuer, category, product_type, is_active. GRANT SELECT/INSERT/UPDATE/DELETE to `scorecard_app`. Admin endpoints gated by `ADMIN_USER_IDS` env-var guard (full RBAC is Phase 6+). Public responses exclude `affiliate_url` and `affiliate_commission_cents` (FTC compliance).

### Built (Step 4b)
- **diagnostic_results** — Cached CreditDiagnosticService output per user. UUID PK (`generate_uuid`). Columns: `id`, `user_id`, `report_data` (JSONB — full 5-factor breakdown with contribution estimates, specific items, remediation estimates, status per factor), `overall_score_potential` (integer, nullable), `primary_drag_factor` (String 50), `staleness_trigger` (String 50, nullable — score_change, utilization_change, new_account, dispute_resolved, manual, initial), `generated_at`, `expires_at`, timestamps. RLS via UserOwnedMixin. **No continuum versioning** — append-only (diagnostics created, never mutated). Index on `(user_id, generated_at DESC)`. GRANT SELECT, INSERT to `scorecard_app` (no UPDATE/DELETE). Migration: 0011.

### Built (Step 4e)
- **notifications** — Multi-channel delivery tracking. UUID PK (`generate_uuid`). Columns: `id`, `user_id`, `notification_type` (path_progress, recalculation_alert, payment_reminder, approval_threshold, regulatory_change), `channel` (in_app, push, email), `title`, `body`, `delivery_status` (pending, delivered, failed, read), `delivered_at`, `read_at`, `metadata` (JSONB), timestamps. RLS via UserOwnedMixin. Mutable — delivery_status and read_at updated after creation. Indexes on `(user_id, created_at DESC)`, `(user_id, delivery_status)`. GRANT SELECT, INSERT, UPDATE to `scorecard_app`. Migration: 0012.
- **notification_preferences** — Per-user channel preferences. UUID PK (`generate_uuid`). Columns: `id`, `user_id`, `notification_type`, `channel`, `enabled` (boolean, default true), timestamps. RLS via UserOwnedMixin. Unique constraint on `(user_id, notification_type, channel)`. GRANT SELECT, INSERT, UPDATE to `scorecard_app`. Migration: 0012.

### Built (Step 4f)
- **product_outcomes** — User-reported approval/denial outcomes for statistical data collection. UUID PK (`generate_uuid`). Columns: `id`, `user_id`, `product_id` (FK → products.id), `outcome` (approved, denied, pending; server_default "pending"), `reported_at`, `credit_line_amount` (Integer, nullable — cents if approved), `denial_reason` (String 500, nullable — user-reported), `diagnostic_snapshot_id` (FK → diagnostic_results.id, nullable — auto-captured at outcome creation), timestamps. RLS via UserOwnedMixin. Mutable — outcome transitions from pending → approved/denied. Indexes on `(user_id)`, `(user_id, created_at DESC)`, `(product_id, outcome)`. GRANT SELECT, INSERT, UPDATE to `scorecard_app`. Feeds into OutcomeStatsService for statistical outcome framing in CreditDiagnosticService. Migration: 0013.

### Built (Phase 6 preview — 5-post1)
- **credit_report_imports** — PDF credit report upload tracking. UUID PK (`generate_uuid`). Columns: `id`, `user_id`, `bureau` (String 50, nullable), `file_hash` (String 64 — SHA-256 for dedup), `raw_text` (Text, nullable — **COMPLIANCE BLOCKER: must encrypt or remove before production**), `import_summary` (JSONB, nullable — **must contain only aggregate counts, no PII**), `accounts_created` (Integer, default 0), `scores_created` (Integer, default 0), `status` (PROCESSING, COMPLETED, FAILED, DUPLICATE), `error_message` (Text, nullable), timestamps. RLS via UserOwnedMixin. **Known issues (5-post1 error report):** (1) Missing DELETE grant — `scorecard_app` can only SELECT/INSERT/UPDATE; (2) RLS policy missing `WITH CHECK` clause — inserts not restricted to authenticated user at DB level; (3) `raw_text` stores PII unencrypted. Migration: 0014. All three issues are production blockers.

### Not yet built (Phase 6+)
- **regulatory_changes** — Monitored regulatory updates with impact classification

## Access Controls

RBAC for all internal tools. No engineer has unaudited access to production user credit data. Breakglass procedures for emergency access with mandatory post-incident review.

## Recommended Tools

| Tool | Purpose | Status |
|---|---|---|
| `sqlalchemy-continuum` | Model versioning — tracks previous/new values on every change | ✅ In use (Phase 2) |
| `pgAudit` | Database-level audit logging for all SQL operations | ⬜ Not yet configured |
| Alembic | Reversible schema migrations | ✅ In use (Phase 2) |
