"""RLS integration tests for Phase 3b tables (users, accounts, scores, score_simulations).

Run with: docker-compose up -d && alembic upgrade head && pytest tests/integration/
"""

import uuid

from sqlalchemy import text


class TestRLSUsersIsolation:
    """Verify RLS on the users table."""

    def test_user_b_cannot_read_user_a_profile(self, rls_session_pair):
        session_a, session_b, user_a_id, user_b_id = rls_session_pair

        session_a.execute(
            text(
                "INSERT INTO users (user_id, display_name, created_at, updated_at) "
                "VALUES (:uid, 'User A Profile', now(), now())"
            ),
            {"uid": user_a_id},
        )
        session_a.flush()

        count = session_b.execute(text("SELECT count(*) FROM users")).scalar()
        assert count == 0, f"User B saw {count} users belonging to User A"

    def test_user_a_reads_own_profile(self, rls_session_pair):
        session_a, _, user_a_id, _ = rls_session_pair

        session_a.execute(
            text(
                "INSERT INTO users (user_id, display_name, created_at, updated_at) "
                "VALUES (:uid, 'User A Profile', now(), now())"
            ),
            {"uid": user_a_id},
        )
        session_a.flush()

        count = session_a.execute(text("SELECT count(*) FROM users")).scalar()
        assert count >= 1


class TestRLSAccountsIsolation:
    """Verify RLS on the accounts table."""

    def test_user_b_cannot_read_user_a_accounts(self, rls_session_pair):
        session_a, session_b, user_a_id, user_b_id = rls_session_pair

        acct_id = str(uuid.uuid4())
        session_a.execute(
            text(
                "INSERT INTO accounts (id, user_id, creditor_name, account_type, created_at, updated_at) "
                "VALUES (:id, :uid, 'Chase', 'credit_card', now(), now())"
            ),
            {"id": acct_id, "uid": user_a_id},
        )
        session_a.flush()

        count = session_b.execute(text("SELECT count(*) FROM accounts")).scalar()
        assert count == 0

    def test_user_a_reads_own_accounts(self, rls_session_pair):
        session_a, _, user_a_id, _ = rls_session_pair

        acct_id = str(uuid.uuid4())
        session_a.execute(
            text(
                "INSERT INTO accounts (id, user_id, creditor_name, account_type, created_at, updated_at) "
                "VALUES (:id, :uid, 'Chase', 'credit_card', now(), now())"
            ),
            {"id": acct_id, "uid": user_a_id},
        )
        session_a.flush()

        count = session_a.execute(text("SELECT count(*) FROM accounts")).scalar()
        assert count >= 1


class TestRLSScoresIsolation:
    """Verify RLS on the scores table (append-only)."""

    def test_user_b_cannot_read_user_a_scores(self, rls_session_pair):
        session_a, session_b, user_a_id, user_b_id = rls_session_pair

        score_id = str(uuid.uuid4())
        session_a.execute(
            text(
                "INSERT INTO scores (id, user_id, bureau, scoring_model, score_value, source, created_at, updated_at) "
                "VALUES (:id, :uid, 'experian', 'fico_8', 720, 'manual_entry', now(), now())"
            ),
            {"id": score_id, "uid": user_a_id},
        )
        session_a.flush()

        count = session_b.execute(text("SELECT count(*) FROM scores")).scalar()
        assert count == 0

    def test_user_a_reads_own_scores(self, rls_session_pair):
        session_a, _, user_a_id, _ = rls_session_pair

        score_id = str(uuid.uuid4())
        session_a.execute(
            text(
                "INSERT INTO scores (id, user_id, bureau, scoring_model, score_value, source, created_at, updated_at) "
                "VALUES (:id, :uid, 'experian', 'fico_8', 720, 'manual_entry', now(), now())"
            ),
            {"id": score_id, "uid": user_a_id},
        )
        session_a.flush()

        count = session_a.execute(text("SELECT count(*) FROM scores")).scalar()
        assert count >= 1


class TestRLSScoreSimulationsIsolation:
    """Verify RLS on the score_simulations table."""

    def test_user_b_cannot_read_user_a_simulations(self, rls_session_pair):
        session_a, session_b, user_a_id, user_b_id = rls_session_pair

        sim_id = str(uuid.uuid4())
        session_a.execute(
            text(
                "INSERT INTO score_simulations "
                "(id, user_id, action_type, disclaimer_text, compliance_status, created_at, updated_at) "
                "VALUES (:id, :uid, 'pay_down_balance', 'test disclaimer', 'compliance_passed', now(), now())"
            ),
            {"id": sim_id, "uid": user_a_id},
        )
        session_a.flush()

        count = session_b.execute(text("SELECT count(*) FROM score_simulations")).scalar()
        assert count == 0

    def test_user_a_reads_own_simulations(self, rls_session_pair):
        session_a, _, user_a_id, _ = rls_session_pair

        sim_id = str(uuid.uuid4())
        session_a.execute(
            text(
                "INSERT INTO score_simulations "
                "(id, user_id, action_type, disclaimer_text, compliance_status, created_at, updated_at) "
                "VALUES (:id, :uid, 'pay_down_balance', 'test disclaimer', 'compliance_passed', now(), now())"
            ),
            {"id": sim_id, "uid": user_a_id},
        )
        session_a.flush()

        count = session_a.execute(text("SELECT count(*) FROM score_simulations")).scalar()
        assert count >= 1
