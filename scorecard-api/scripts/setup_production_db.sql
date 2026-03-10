-- Scorecard Production Database Setup
-- Run this against the Railway PostgreSQL instance as the superuser.
--
-- Creates the scorecard_app role with limited privileges (subject to RLS).
-- The superuser role should ONLY be used for schema migrations (Alembic).

-- Idempotent role creation
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'scorecard_app') THEN
        CREATE ROLE scorecard_app WITH LOGIN PASSWORD 'CHANGE_ME';
    END IF;
END
$$;

-- Grant schema access
GRANT USAGE ON SCHEMA public TO scorecard_app;

-- Grant DML on all existing tables and sequences
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO scorecard_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO scorecard_app;

-- Auto-grant on future tables (so Alembic migrations don't break access)
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO scorecard_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO scorecard_app;

-- ============================================================
-- Verification queries (uncomment to run manually)
-- ============================================================

-- Check that scorecard_app is NOT a superuser:
-- SELECT rolname, rolsuper FROM pg_roles WHERE rolname = 'scorecard_app';

-- Check that RLS is enabled on user-scoped tables:
-- SELECT tablename, rowsecurity FROM pg_tables
--     WHERE schemaname = 'public' AND rowsecurity = true;

-- Test data isolation (connect as scorecard_app, then):
-- SET LOCAL app.current_user_id = 'test_user_1';
-- SELECT * FROM users;  -- should only see test_user_1's data
