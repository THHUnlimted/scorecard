"""Integration tests for the Phase 4 pipeline: diagnostic -> recommendations -> outcomes.

Requires Docker PostgreSQL (docker-compose up).
Tests that call services which commit (generate_diagnostic) use set_rls_user()
for commit-surviving RLS context. Simple tests use rls_session_pair.
"""

import json
import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import text


def _insert_user(session, user_id):
    """Insert a minimal user record."""
    session.execute(
        text(
            "INSERT INTO users (user_id, created_at, updated_at) "
            "VALUES (:uid, now(), now()) ON CONFLICT (user_id) DO NOTHING"
        ),
        {"uid": user_id},
    )
    session.flush()


def _insert_account(
    session, user_id, creditor_name="Test Card", account_type="CREDIT_CARD",
    current_balance=3000, credit_limit=10000, date_opened=None,
):
    """Insert an account with realistic underwriting data.

    Note: account_type uses SQLAlchemy Enum() which stores by enum NAME (uppercase).
    """
    acct_id = str(uuid.uuid4())
    opened = date_opened or "2022-01-15"
    session.execute(
        text(
            "INSERT INTO accounts (id, user_id, creditor_name, account_type, "
            "current_balance, credit_limit, date_opened, "
            "late_payments_30, late_payments_60, late_payments_90, is_authorized_user, "
            "created_at, updated_at) "
            "VALUES (:id, :uid, :name, :atype, :balance, :limit, :opened, "
            "0, 0, 0, false, now(), now())"
        ),
        {
            "id": acct_id, "uid": user_id, "name": creditor_name,
            "atype": account_type, "balance": current_balance,
            "limit": credit_limit, "opened": opened,
        },
    )
    session.flush()
    return acct_id


def _insert_score(session, user_id, score_value=720, model="FICO_8", bureau="experian"):
    """Insert a score record.

    Note: scoring_model and source use SQLAlchemy Enum() (uppercase names).
    bureau is String(50) (lowercase OK).
    """
    score_id = str(uuid.uuid4())
    session.execute(
        text(
            "INSERT INTO scores (id, user_id, bureau, scoring_model, score_value, "
            "source, created_at, updated_at) "
            "VALUES (:id, :uid, :bureau, :model, :val, 'MANUAL_ENTRY', now(), now())"
        ),
        {"id": score_id, "uid": user_id, "bureau": bureau, "model": model, "val": score_value},
    )
    session.flush()
    return score_id


def _insert_product(
    session, issuer="TestBank", product_name=None, min_score=None,
    preferred_model=None, category="CASH_BACK", product_type="CREDIT_CARD",
    max_utilization=None, special_requirements=None,
):
    """Insert a product record (no RLS on products table).

    Note: product_type, category, data_confidence, preferred_scoring_model
    use SQLAlchemy Enum() which stores by enum NAME (uppercase).
    Product name defaults to unique value to avoid unique constraint collisions.
    """
    pid = str(uuid.uuid4())
    if product_name is None:
        product_name = f"Test Card {pid[:8]}"
    params = {
        "id": pid, "issuer": issuer, "name": product_name,
        "ptype": product_type, "category": category,
        "min_score": min_score, "pref_model": preferred_model,
        "max_util": max_utilization,
        "special_req": json.dumps(special_requirements) if special_requirements else None,
    }
    session.execute(
        text(
            "INSERT INTO products (id, issuer, product_name, product_type, category, "
            "data_confidence, annual_fee, is_active, min_fico_score, preferred_scoring_model, "
            "max_utilization, special_requirements, created_at, updated_at) "
            "VALUES (:id, :issuer, :name, :ptype, :category, 'COMMUNITY', 0, true, "
            ":min_score, :pref_model, :max_util, CAST(:special_req AS jsonb), now(), now())"
        ),
        params,
    )
    session.flush()
    return pid


def _insert_outcome(session, user_id, product_id, outcome="approved", diag_id=None):
    """Insert a product outcome record."""
    oid = str(uuid.uuid4())
    session.execute(
        text(
            "INSERT INTO product_outcomes "
            "(id, user_id, product_id, outcome, diagnostic_snapshot_id, "
            "reported_at, created_at, updated_at) "
            "VALUES (:id, :uid, :pid, :outcome, :diag_id, now(), now(), now())"
        ),
        {"id": oid, "uid": user_id, "pid": product_id, "outcome": outcome, "diag_id": diag_id},
    )
    session.flush()
    return oid


class TestPhase4Pipeline:
    """Full Phase 4 pipeline integration tests."""

    @pytest.fixture()
    def pipeline_session(self, docker_app_engine):
        """App-role session with set_rls_user() for commit-surviving RLS context.

        generate_diagnostic() calls db.commit(), which clears SET LOCAL.
        set_rls_user() installs an after_begin listener that re-applies the
        RLS context after every commit.
        """
        from sqlalchemy.orm import sessionmaker

        factory = sessionmaker(bind=docker_app_engine, autocommit=False, autoflush=False)
        session = factory()
        yield session
        session.rollback()
        session.close()

    def test_full_phase4_pipeline(self, pipeline_session):
        """Diagnostic -> recommendations -> outcome reporting -> stats."""
        from app.database import set_rls_user

        user_a_id = f"pipeline_user_{uuid.uuid4().hex[:8]}"
        db = pipeline_session
        set_rls_user(db, user_a_id)

        # Setup: user + accounts + score
        _insert_user(db, user_a_id)
        _insert_account(db, user_a_id, "Chase Freedom", "CREDIT_CARD", 3000, 10000)
        _insert_account(db, user_a_id, "Auto Loan", "AUTO_LOAN", 15000, 0)
        _insert_score(db, user_a_id, 720)

        # Seed 2 products: one qualifying (min_score=680), one not (min_score=780)
        qualifying_pid = _insert_product(
            db, issuer="TestBank",
            min_score=680, category="CASH_BACK",
        )
        non_qualifying_pid = _insert_product(
            db, issuer="PremiumBank",
            min_score=780, category="TRAVEL",
        )

        # Generate diagnostic via service (commits internally)
        from app.services.credit_diagnostic import generate_diagnostic

        report = generate_diagnostic(user_id=user_a_id, db=db)
        assert len(report.factors) == 5
        assert report.primary_drag_factor is not None
        assert report.overall_score_potential > 0

        # Get recommendations via service
        from app.services.approval_matching import get_recommendations

        recs = get_recommendations(user_id=user_a_id, db=db)
        assert recs is not None, "get_recommendations returned None — user/scores not found"
        assert len(recs) >= 1

        # Qualifying product should rank above non-qualifying
        rec_product_ids = [r.product.id for r in recs]
        assert qualifying_pid in rec_product_ids
        # Non-qualifying (score 720 < 780) should be filtered out
        assert non_qualifying_pid not in rec_product_ids

        # Report an outcome
        _insert_outcome(db, user_a_id, qualifying_pid, "approved")

        # Verify stats
        from app.services.outcome_stats import OutcomeStatsService

        stats = OutcomeStatsService.get_product_approval_rate(qualifying_pid, db=db)
        assert stats.total_outcomes == 1
        assert stats.approved_count == 1
        assert stats.approval_rate == 1.0

    def test_score_fallback_chain(self, rls_session_pair):
        """Product prefers fico_bankcard_8, user only has fico_8 -> fallback with penalty."""
        session_a, _, user_a_id, _ = rls_session_pair

        _insert_user(session_a, user_a_id)
        _insert_account(session_a, user_a_id, "Card A", "CREDIT_CARD", 1000, 10000)
        _insert_score(session_a, user_a_id, 750, model="FICO_8", bureau="experian")

        # Product prefers fico_bankcard_8 which user doesn't have
        pid = _insert_product(
            session_a, issuer="BankcardIssuer",
            min_score=680, preferred_model="FICO_BANKCARD_8",
        )

        from app.services.approval_matching import get_recommendations

        recs = get_recommendations(user_id=user_a_id, db=session_a)
        assert recs is not None
        assert len(recs) >= 1

        # Find the matching product
        match = next((r for r in recs if r.product.id == pid), None)
        assert match is not None
        # Fallback was used (score used should have penalty applied)
        assert match.approval.was_fallback is True

    def test_hard_fail_filter(self, rls_session_pair):
        """Product with min_fico_score=750, user score 680 -> excluded."""
        session_a, _, user_a_id, _ = rls_session_pair

        _insert_user(session_a, user_a_id)
        _insert_account(session_a, user_a_id)
        _insert_score(session_a, user_a_id, 680)

        pid = _insert_product(
            session_a, issuer="HighBar",
            min_score=750,
        )

        from app.services.approval_matching import get_recommendations

        recs = get_recommendations(user_id=user_a_id, db=session_a)
        # 680 is more than 50 pts below 750 -> hard fail, excluded
        if recs:
            rec_ids = [r.product.id for r in recs]
            assert pid not in rec_ids
