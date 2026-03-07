# SQLite Test Workarounds — Technical Debt Inventory

This document inventories all SQLite-specific workarounds in the test suite,
accumulated during Steps 2a–2f. Each workaround exists because unit tests run
against SQLite for speed, but PostgreSQL is the production database.

## Workaround 1: JSONB → JSON Compilation

- **File:** `tests/conftest.py` (lines 21–27)
- **Step introduced:** 2c
- **Description:** Registers a `@compiles(JSONB, "sqlite")` hook that emits
  `JSON` instead of `JSONB` for SQLite. Without this, `CREATE TABLE` fails
  because SQLite has no `JSONB` type.
- **Docker Postgres equivalent:** Remove the compiler hook — PostgreSQL handles
  `JSONB` natively.

## Workaround 2: Module-Level Environment Variable Injection

- **File:** `tests/conftest.py` (lines 10–17)
- **Step introduced:** 2c
- **Description:** Sets `DATABASE_URL`, `REDIS_URL`, and
  `FIELD_ENCRYPTION_KEY` via `os.environ` before any app code is imported.
  This forces the lazy engine to bind to SQLite instead of the default
  PostgreSQL connection string.
- **Docker Postgres equivalent:** Set `DATABASE_URL` to the Docker Postgres
  connection string. `FIELD_ENCRYPTION_KEY` injection is still needed (not
  SQLite-specific).

## Workaround 3: UUID Hex Format Mismatch

- **File:** Various test files (raw SQL queries)
- **Step introduced:** 2c
- **Description:** PostgreSQL UUID columns store hyphenated UUIDs
  (`a1b2c3d4-...`), while SQLite stores them as 32-character hex strings
  (`a1b2c3d4...`) when using `UUID(as_uuid=True)`. Tests using raw SQL
  `SELECT` must use `.hex` format for SQLite but `.str` format for Postgres.
  ORM-level queries abstract this away.
- **Docker Postgres equivalent:** Use standard UUID string format in raw
  queries — PostgreSQL handles both formats transparently.

## Workaround 4: Timezone-Naive Datetimes

- **File:** `tests/test_workflow.py` (timer/escalation tests)
- **Step introduced:** 2d
- **Description:** SQLite returns `datetime` objects without timezone info
  (timezone-naive), while PostgreSQL returns timezone-aware datetimes when
  columns use `DateTime(timezone=True)`. Tests that compare datetimes must
  manually attach `timezone.utc` to SQLite results or use
  `datetime.replace(tzinfo=None)` before comparison.
- **Docker Postgres equivalent:** No workaround needed — PostgreSQL returns
  timezone-aware datetimes natively.

## Workaround 5: No RLS Enforcement

- **Files:** `tests/conftest.py` (`db_session` fixture), `tests/test_rls.py`
- **Step introduced:** All steps (SQLite has no Row-Level Security concept)
- **Description:** RLS policies (`CREATE POLICY ... ON disputes ...`) exist
  only in PostgreSQL. SQLite `db_session` fixture skips RLS tests with
  `pytest.skip("Requires PostgreSQL")`. This means unit tests never verify
  cross-user data isolation at the database level.
- **Docker Postgres equivalent:** Run RLS tests against real PostgreSQL with
  `SET LOCAL app.current_user_id` — already implemented in
  `tests/integration/conftest.py`.

## Workaround 6: Stale test.db After Schema Changes

- **File:** `tests/conftest.py` (session-scoped app fixture)
- **Step introduced:** 2e
- **Description:** The `test.db` SQLite file persists between test runs. When
  schema changes are made (new columns, new tables), the existing `test.db`
  may have stale schema causing `OperationalError: no such column`. Fix:
  manually delete `test.db` before re-running tests.
- **Docker Postgres equivalent:** Not an issue — Alembic migrations apply
  schema changes incrementally. Test fixtures can use `CREATE ALL` on a
  fresh database per session or use savepoint isolation.

---

## Migration Path to Docker Postgres

To eliminate all SQLite workarounds:

1. **Replace SQLite engine** with a Docker Postgres test database
   (use `docker-compose.yml` service or `testcontainers` library)
2. **Remove JSONB compiler hack** — Postgres handles JSONB natively
3. **Remove env var injection for DATABASE_URL** — point to Docker Postgres
4. **Use standard UUID format** in raw SQL queries
5. **Remove timezone normalization** — Postgres returns timezone-aware
6. **Enable RLS tests by default** — no more `pytest.skip`
7. **Use Alembic migrations** or `Base.metadata.create_all` against Postgres

**Tradeoff:** Docker Postgres tests are slower (~2–5s startup) vs SQLite
(instant). Consider keeping SQLite for fast unit tests that don't touch
RLS/encryption/JSONB, and using Docker Postgres only for integration tests
that verify production-critical behavior.

---

## Phase 3 Evaluation (Step 3g)

**Recommendation: Keep SQLite for unit tests.** No migration to Docker Postgres
for the unit test suite at this time.

### Rationale

- **Speed:** 607+ unit tests run in ~10s on SQLite vs ~30-60s estimated on
  Docker Postgres. Fast feedback loops matter more as the test count grows.
- **Workaround count:** 6 workarounds total, all non-blocking and well-documented.
  No new workarounds were needed in Phase 3 (Steps 3a–3f).
- **Defensive code only:** The timezone normalization in `recalculation.py` is
  defensive — it handles both timezone-aware and naive datetimes, which is correct
  behavior for production code regardless of test backend.
- **Integration coverage:** RLS, encryption, and JSONB behavior are already verified
  against Docker Postgres in `tests/integration/`. This provides confidence that
  production-critical Postgres features work correctly.
- **No false positives:** No test failures have been caused by SQLite/Postgres
  divergence since the workarounds were introduced.

### Re-evaluate Triggers

Re-evaluate this decision if:
- Workaround count grows beyond 8
- A SQLite/Postgres behavioral difference causes a production bug
- Test suite exceeds 1000 unit tests (speed delta becomes more significant)
- New features require Postgres-specific capabilities in unit tests (e.g., CTEs,
  window functions in application code that tests need to exercise)

---

## Phase 4 Evaluation (Step 4g)

**Recommendation: Keep SQLite for unit tests.** No changes to the strategy.

### Rationale

- **Workaround count: 6 (unchanged).** Phase 4 added 4 new tables (products,
  diagnostic_results, notifications/preferences, product_outcomes) and 236 new
  unit tests, but required no new SQLite workarounds.
- **Speed:** 872+ unit tests run in ~22s on SQLite. Docker Postgres estimated at
  60-90s for this count. Fast feedback loops remain critical.
- **Integration coverage:** 7 new Phase 4 integration tests verify RLS, JSONB
  structure, cross-user isolation, and full pipeline behavior against real Postgres.
  Total integration tests: 60.
- **Enum name quirk:** SQLAlchemy `Enum(PythonEnum)` stores by enum **name** (uppercase)
  on Postgres, but the enum **value** (lowercase) on SQLite. This is transparent when
  using ORM for both reads and writes (unit tests), but matters for raw SQL inserts
  in integration tests. Documented in `tests/README.md` Phase 4 patterns section.
- **No false positives:** No test failures caused by SQLite/Postgres divergence in
  Phase 4.

### Re-evaluate Triggers for Phase 5

- Test count approaching 1000 (currently 872)
- If Phase 5 iOS/React Native layer adds Postgres-specific query patterns
- If notification scheduling or payment reminders require CTEs or window functions
