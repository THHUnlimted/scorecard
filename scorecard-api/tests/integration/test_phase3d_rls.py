"""RLS integration tests for Phase 3d/3e tables (path_step_transitions, path_recalculations).

Run with: docker-compose up -d && alembic upgrade head && pytest tests/integration/
"""

import uuid

from sqlalchemy import text


def _insert_path_and_step(session, user_id):
    """Insert a credit_path and path_step, returning (path_id, step_id)."""
    path_id = str(uuid.uuid4())
    step_id = str(uuid.uuid4())
    group_id = str(uuid.uuid4())

    session.execute(
        text(
            "INSERT INTO credit_paths "
            "(id, user_id, goal_type, strategy, title, description, "
            "estimated_timeline_days, estimated_score_impact_low, estimated_score_impact_high, "
            "status, compliance_status, generation_group_id, created_at, updated_at) "
            "VALUES (:id, :uid, 'general_improvement', 'recommended', 'Test Path', 'Description', "
            "90, 20, 50, 'active', 'compliance_passed', :gid, now(), now())"
        ),
        {"id": path_id, "uid": user_id, "gid": group_id},
    )
    session.execute(
        text(
            "INSERT INTO path_steps "
            "(id, user_id, path_id, step_order, title, description, action_type, "
            "estimated_duration_days, estimated_score_impact_low, estimated_score_impact_high, "
            "status, compliance_status, created_at, updated_at) "
            "VALUES (:id, :uid, :pid, 1, 'Test Step', 'Step desc', 'pay_down_balance', "
            "30, 10, 20, 'in_progress', 'compliance_passed', now(), now())"
        ),
        {"id": step_id, "uid": user_id, "pid": path_id},
    )
    session.flush()
    return path_id, step_id


class TestRLSPathStepTransitionsIsolation:
    """Verify RLS on the path_step_transitions table."""

    def test_user_b_cannot_read_user_a_transitions(self, rls_session_pair):
        session_a, session_b, user_a_id, user_b_id = rls_session_pair

        _, step_id = _insert_path_and_step(session_a, user_a_id)
        transition_id = str(uuid.uuid4())

        session_a.execute(
            text(
                "INSERT INTO path_step_transitions "
                "(id, step_id, user_id, from_status, to_status, trigger, "
                "actor_type, actor_id, created_at, updated_at) "
                "VALUES (:id, :sid, :uid, 'available', 'in_progress', 'start', "
                "'user', :uid, now(), now())"
            ),
            {"id": transition_id, "sid": step_id, "uid": user_a_id},
        )
        session_a.flush()

        count = session_b.execute(
            text("SELECT count(*) FROM path_step_transitions")
        ).scalar()
        assert count == 0, f"User B saw {count} transitions belonging to User A"

    def test_user_a_reads_own_transitions(self, rls_session_pair):
        session_a, _, user_a_id, _ = rls_session_pair

        _, step_id = _insert_path_and_step(session_a, user_a_id)
        transition_id = str(uuid.uuid4())

        session_a.execute(
            text(
                "INSERT INTO path_step_transitions "
                "(id, step_id, user_id, from_status, to_status, trigger, "
                "actor_type, actor_id, created_at, updated_at) "
                "VALUES (:id, :sid, :uid, 'available', 'in_progress', 'start', "
                "'user', :uid, now(), now())"
            ),
            {"id": transition_id, "sid": step_id, "uid": user_a_id},
        )
        session_a.flush()

        count = session_a.execute(
            text("SELECT count(*) FROM path_step_transitions")
        ).scalar()
        assert count >= 1


class TestRLSPathRecalculationsIsolation:
    """Verify RLS on the path_recalculations table."""

    def test_user_b_cannot_read_user_a_recalculations(self, rls_session_pair):
        session_a, session_b, user_a_id, user_b_id = rls_session_pair

        recalc_id = str(uuid.uuid4())
        session_a.execute(
            text(
                "INSERT INTO path_recalculations "
                "(id, user_id, trigger_type, status, created_at, updated_at) "
                "VALUES (:id, :uid, 'manual', 'completed', now(), now())"
            ),
            {"id": recalc_id, "uid": user_a_id},
        )
        session_a.flush()

        count = session_b.execute(
            text("SELECT count(*) FROM path_recalculations")
        ).scalar()
        assert count == 0, f"User B saw {count} recalculations belonging to User A"

    def test_user_a_reads_own_recalculations(self, rls_session_pair):
        session_a, _, user_a_id, _ = rls_session_pair

        recalc_id = str(uuid.uuid4())
        session_a.execute(
            text(
                "INSERT INTO path_recalculations "
                "(id, user_id, trigger_type, status, created_at, updated_at) "
                "VALUES (:id, :uid, 'manual', 'completed', now(), now())"
            ),
            {"id": recalc_id, "uid": user_a_id},
        )
        session_a.flush()

        count = session_a.execute(
            text("SELECT count(*) FROM path_recalculations")
        ).scalar()
        assert count >= 1
