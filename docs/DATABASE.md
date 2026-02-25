# Scorecard — Database Design Guidelines

> Source: Technical Specification v1.0, February 2026
> Scope: PostgreSQL schema principles, row-level security, audit logging, encryption, migrations

---

## Core Principles

PostgreSQL is the system of record. Normalize to 3NF for transactional data (disputes, payments, account states). Selective denormalization for read-heavy views (dashboard aggregations, approval odds).

## Row-Level Security (RLS)

Enable RLS on **all user-facing tables**. A user must never access another user's credit data through any query path, including joins and aggregations. This is non-negotiable.

## Audit Logging

Every mutation to credit-sensitive data must produce an immutable audit record:
- Timestamp
- Actor (user ID or system process)
- Previous value
- New value

Use a dedicated audit table or PostgreSQL logical replication. Records are append-only.

**What triggers audit:** Score updates, dispute state changes, letter generations, path modifications, account data changes.

## Encryption

Layered encryption (these are additive, not alternatives):

| Layer | Method | Scope |
|---|---|---|
| Application-level | AES-256 | SSN fragments, full account numbers, bureau report data |
| Database-level | PostgreSQL TDE or RDS encryption | All data at rest |
| Transport | TLS 1.3 | All communications |

## Data Retention

Do not store data you do not need. After bureau report processing and tradeline extraction, purge raw reports after defined retention period. Define retention policies per data category. Enforce with automated deletion jobs.

## Migrations

Use **Alembic** for schema migrations. Every migration must be reversible. No raw SQL in application code.

## Key Domain Tables

Based on spec requirements, the schema must support:

- **users** — Clerk-synced user profiles, preferences, financial constraints
- **accounts/tradelines** — Per-bureau account records with normalization layer
- **scores** — Per-model, per-bureau score history with timestamps
- **disputes** — Full lifecycle state machine (see DISPUTE_ENGINE.md)
- **dispute_audit_log** — Immutable state transition history
- **letters** — Every version of every generated letter (draft vs sent)
- **paths** — Credit building paths with step sequences
- **path_steps** — Individual steps with dependencies, completion status, verification type
- **products** — Credit card/loan catalog with per-product approval criteria
- **notifications** — Multi-channel delivery tracking
- **regulatory_changes** — Monitored regulatory updates with impact classification

## Access Controls

RBAC for all internal tools. No engineer has unaudited access to production user credit data. Breakglass procedures for emergency access with mandatory post-incident review.

## Recommended Tools

| Tool | Purpose |
|---|---|
| `sqlalchemy-continuum` | Model versioning — tracks previous/new values on every change |
| `pgAudit` | Database-level audit logging for all SQL operations |
| Alembic | Reversible schema migrations |
