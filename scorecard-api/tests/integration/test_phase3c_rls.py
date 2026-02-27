"""RLS integration tests for Phase 3c tables (credit_paths, path_steps).

Run with: docker-compose up -d && alembic upgrade head && pytest tests/integration/
"""

import uuid

from sqlalchemy import text


class TestRLSCreditPathsIsolation:
    """Verify RLS on the credit_paths table."""

    def test_user_b_cannot_read_user_a_paths(self, rls_session_pair):
        session_a, session_b, user_a_id, user_b_id = rls_session_pair

        path_id = str(uuid.uuid4())
        group_id = str(uuid.uuid4())
        session_a.execute(
            text(
                "INSERT INTO credit_paths "
                "(id, user_id, goal_type, strategy, title, description, "
                "estimated_timeline_days, estimated_score_impact_low, estimated_score_impact_high, "
                "status, compliance_status, generation_group_id, created_at, updated_at) "
                "VALUES (:id, :uid, 'general_improvement', 'recommended', 'Test Path', 'Description', "
                "90, 20, 50, 'active', 'compliance_passed', :gid, now(), now())"
            ),
            {"id": path_id, "uid": user_a_id, "gid": group_id},
        )
        session_a.flush()

        count = session_b.execute(text("SELECT count(*) FROM credit_paths")).scalar()
        assert count == 0, f"User B saw {count} paths belonging to User A"

    def test_user_a_reads_own_paths(self, rls_session_pair):
        session_a, _, user_a_id, _ = rls_session_pair

        path_id = str(uuid.uuid4())
        group_id = str(uuid.uuid4())
        session_a.execute(
            text(
                "INSERT INTO credit_paths "
                "(id, user_id, goal_type, strategy, title, description, "
                "estimated_timeline_days, estimated_score_impact_low, estimated_score_impact_high, "
                "status, compliance_status, generation_group_id, created_at, updated_at) "
                "VALUES (:id, :uid, 'general_improvement', 'recommended', 'Test Path', 'Description', "
                "90, 20, 50, 'active', 'compliance_passed', :gid, now(), now())"
            ),
            {"id": path_id, "uid": user_a_id, "gid": group_id},
        )
        session_a.flush()

        count = session_a.execute(text("SELECT count(*) FROM credit_paths")).scalar()
        assert count >= 1


class TestRLSPathStepsIsolation:
    """Verify RLS on the path_steps table."""

    def test_user_b_cannot_read_user_a_steps(self, rls_session_pair):
        session_a, session_b, user_a_id, user_b_id = rls_session_pair

        path_id = str(uuid.uuid4())
        step_id = str(uuid.uuid4())
        group_id = str(uuid.uuid4())

        # Create path first
        session_a.execute(
            text(
                "INSERT INTO credit_paths "
                "(id, user_id, goal_type, strategy, title, description, "
                "estimated_timeline_days, estimated_score_impact_low, estimated_score_impact_high, "
                "status, compliance_status, generation_group_id, created_at, updated_at) "
                "VALUES (:id, :uid, 'general_improvement', 'recommended', 'Test Path', 'Description', "
                "90, 20, 50, 'active', 'compliance_passed', :gid, now(), now())"
            ),
            {"id": path_id, "uid": user_a_id, "gid": group_id},
        )
        session_a.flush()

        # Create step
        session_a.execute(
            text(
                "INSERT INTO path_steps "
                "(id, user_id, path_id, step_order, title, description, action_type, "
                "estimated_duration_days, estimated_score_impact_low, estimated_score_impact_high, "
                "status, compliance_status, created_at, updated_at) "
                "VALUES (:id, :uid, :pid, 1, 'Test Step', 'Step description', 'pay_down_balance', "
                "30, 10, 20, 'pending', 'compliance_passed', now(), now())"
            ),
            {"id": step_id, "uid": user_a_id, "pid": path_id},
        )
        session_a.flush()

        count = session_b.execute(text("SELECT count(*) FROM path_steps")).scalar()
        assert count == 0

    def test_user_a_reads_own_steps(self, rls_session_pair):
        session_a, _, user_a_id, _ = rls_session_pair

        path_id = str(uuid.uuid4())
        step_id = str(uuid.uuid4())
        group_id = str(uuid.uuid4())

        session_a.execute(
            text(
                "INSERT INTO credit_paths "
                "(id, user_id, goal_type, strategy, title, description, "
                "estimated_timeline_days, estimated_score_impact_low, estimated_score_impact_high, "
                "status, compliance_status, generation_group_id, created_at, updated_at) "
                "VALUES (:id, :uid, 'general_improvement', 'recommended', 'Test Path', 'Description', "
                "90, 20, 50, 'active', 'compliance_passed', :gid, now(), now())"
            ),
            {"id": path_id, "uid": user_a_id, "gid": group_id},
        )
        session_a.flush()

        session_a.execute(
            text(
                "INSERT INTO path_steps "
                "(id, user_id, path_id, step_order, title, description, action_type, "
                "estimated_duration_days, estimated_score_impact_low, estimated_score_impact_high, "
                "status, compliance_status, created_at, updated_at) "
                "VALUES (:id, :uid, :pid, 1, 'Test Step', 'Step description', 'pay_down_balance', "
                "30, 10, 20, 'pending', 'compliance_passed', now(), now())"
            ),
            {"id": step_id, "uid": user_a_id, "pid": path_id},
        )
        session_a.flush()

        count = session_a.execute(text("SELECT count(*) FROM path_steps")).scalar()
        assert count >= 1
