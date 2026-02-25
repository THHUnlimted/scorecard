"""Comprehensive RLS tests against real Docker PostgreSQL.

Verifies user A cannot access user B's data through any query path including
joins and aggregation, across all Phase 2 tables:
- disputes
- dispute_instances
- dispute_letters
- dispute_evidence
- gap_recommendations
"""

import uuid

import pytest
from sqlalchemy import func, text


class TestRLSDisputeIsolation:
    """RLS on disputes table — user A cannot see user B's disputes."""

    def test_user_a_cannot_see_user_b_disputes(self, rls_session_pair):
        session_a, session_b, user_a, user_b = rls_session_pair
        from app.models.dispute import Dispute

        # User A creates a dispute
        d = Dispute(id=uuid.uuid4(), user_id=user_a, error_type="balance")
        session_a.add(d)
        session_a.flush()

        # User B cannot see it
        results = session_b.query(Dispute).all()
        user_a_disputes = [r for r in results if r.user_id == user_a]
        assert len(user_a_disputes) == 0

    def test_user_sees_own_disputes(self, rls_session_pair):
        session_a, _, user_a, _ = rls_session_pair
        from app.models.dispute import Dispute

        d = Dispute(id=uuid.uuid4(), user_id=user_a, error_type="late_payment")
        session_a.add(d)
        session_a.flush()

        results = session_a.query(Dispute).filter(Dispute.user_id == user_a).all()
        assert len(results) >= 1


class TestRLSInstanceIsolation:
    """RLS on dispute_instances table."""

    def test_cross_user_instance_isolation(self, rls_session_pair):
        session_a, session_b, user_a, user_b = rls_session_pair
        from app.models.dispute import Bureau, Dispute, DisputeInstance, DisputeStatus

        d = Dispute(id=uuid.uuid4(), user_id=user_a, error_type="wrong_balance")
        session_a.add(d)
        session_a.flush()

        inst = DisputeInstance(
            id=uuid.uuid4(),
            dispute_id=d.id,
            user_id=user_a,
            bureau=Bureau.EXPERIAN,
            current_state=DisputeStatus.IDENTIFIED,
        )
        session_a.add(inst)
        session_a.flush()

        # User B should not see this instance
        b_instances = session_b.query(DisputeInstance).all()
        a_owned = [i for i in b_instances if i.user_id == user_a]
        assert len(a_owned) == 0


class TestRLSLetterIsolation:
    """RLS on dispute_letters table."""

    def test_cross_user_letter_isolation(self, rls_session_pair):
        session_a, session_b, user_a, user_b = rls_session_pair
        from app.models.dispute import Bureau, Dispute, DisputeInstance, DisputeStatus
        from app.models.letter import DisputeLetter, LetterStatus, LetterType

        d = Dispute(id=uuid.uuid4(), user_id=user_a, error_type="account_closed")
        session_a.add(d)
        session_a.flush()

        inst = DisputeInstance(
            id=uuid.uuid4(),
            dispute_id=d.id,
            user_id=user_a,
            bureau=Bureau.EQUIFAX,
            current_state=DisputeStatus.LETTER_DRAFTED,
        )
        session_a.add(inst)
        session_a.flush()

        letter = DisputeLetter(
            id=uuid.uuid4(),
            instance_id=inst.id,
            user_id=user_a,
            letter_type=LetterType.BUREAU_DISPUTE,
            version=1,
            status=LetterStatus.DRAFT,
        )
        session_a.add(letter)
        session_a.flush()

        # User B cannot see user A's letters
        b_letters = session_b.query(DisputeLetter).all()
        a_owned = [l for l in b_letters if l.user_id == user_a]
        assert len(a_owned) == 0


class TestRLSEvidenceIsolation:
    """RLS on dispute_evidence table."""

    def test_cross_user_evidence_isolation(self, rls_session_pair):
        session_a, session_b, user_a, user_b = rls_session_pair
        from app.models.audit import DisputeEvidence
        from app.models.dispute import Dispute

        d = Dispute(id=uuid.uuid4(), user_id=user_a, error_type="identity_theft")
        session_a.add(d)
        session_a.flush()

        evidence = DisputeEvidence(
            id=uuid.uuid4(),
            dispute_id=d.id,
            user_id=user_a,
            evidence_type="bank_statement",
            description="Test evidence",
        )
        session_a.add(evidence)
        session_a.flush()

        b_evidence = session_b.query(DisputeEvidence).all()
        a_owned = [e for e in b_evidence if e.user_id == user_a]
        assert len(a_owned) == 0


class TestRLSGapIsolation:
    """RLS on gap_recommendations table."""

    def test_cross_user_gap_isolation(self, rls_session_pair):
        session_a, session_b, user_a, user_b = rls_session_pair
        from app.models.dispute import Bureau, Dispute, DisputeInstance, DisputeStatus
        from app.models.gap import GapRecommendation, GapStatus, GapType

        d = Dispute(id=uuid.uuid4(), user_id=user_a, error_type="late_payment")
        session_a.add(d)
        session_a.flush()

        inst = DisputeInstance(
            id=uuid.uuid4(),
            dispute_id=d.id,
            user_id=user_a,
            bureau=Bureau.EXPERIAN,
            current_state=DisputeStatus.RESOLVED_SUCCESS,
            creditor_name="Gap Corp",
        )
        session_a.add(inst)
        session_a.flush()

        gap = GapRecommendation(
            id=uuid.uuid4(),
            user_id=user_a,
            source_instance_id=inst.id,
            source_bureau="experian",
            target_bureau="equifax",
            creditor_name="Gap Corp",
            gap_type=GapType.MISSING_AT_BUREAU,
            match_score=0.0,
            priority_score=0.8,
            status=GapStatus.PENDING,
        )
        session_a.add(gap)
        session_a.flush()

        # User B cannot see user A's gap recommendations
        b_gaps = session_b.query(GapRecommendation).all()
        a_owned = [g for g in b_gaps if g.user_id == user_a]
        assert len(a_owned) == 0

    def test_gap_visible_to_owner(self, rls_session_pair):
        session_a, _, user_a, _ = rls_session_pair
        from app.models.dispute import Bureau, Dispute, DisputeInstance, DisputeStatus
        from app.models.gap import GapRecommendation, GapStatus, GapType

        d = Dispute(id=uuid.uuid4(), user_id=user_a, error_type="wrong_balance")
        session_a.add(d)
        session_a.flush()

        inst = DisputeInstance(
            id=uuid.uuid4(),
            dispute_id=d.id,
            user_id=user_a,
            bureau=Bureau.TRANSUNION,
            current_state=DisputeStatus.RESOLVED_SUCCESS,
            creditor_name="Own Corp",
        )
        session_a.add(inst)
        session_a.flush()

        gap = GapRecommendation(
            id=uuid.uuid4(),
            user_id=user_a,
            source_instance_id=inst.id,
            source_bureau="transunion",
            target_bureau="experian",
            creditor_name="Own Corp",
            gap_type=GapType.MISSING_AT_BUREAU,
            match_score=0.0,
            priority_score=0.8,
            status=GapStatus.PENDING,
        )
        session_a.add(gap)
        session_a.flush()

        own_gaps = session_a.query(GapRecommendation).filter(
            GapRecommendation.user_id == user_a
        ).all()
        assert len(own_gaps) >= 1


class TestRLSJoinAndAggregate:
    """RLS enforcement on JOIN and aggregate queries."""

    def test_join_disputes_instances_rls(self, rls_session_pair):
        """JOIN query between disputes and instances should respect RLS."""
        session_a, session_b, user_a, user_b = rls_session_pair
        from app.models.dispute import Bureau, Dispute, DisputeInstance, DisputeStatus

        d = Dispute(id=uuid.uuid4(), user_id=user_a, error_type="collections")
        session_a.add(d)
        session_a.flush()

        inst = DisputeInstance(
            id=uuid.uuid4(),
            dispute_id=d.id,
            user_id=user_a,
            bureau=Bureau.EXPERIAN,
            current_state=DisputeStatus.IDENTIFIED,
        )
        session_a.add(inst)
        session_a.flush()

        # User B does a JOIN query
        joined = (
            session_b.query(DisputeInstance)
            .join(Dispute, DisputeInstance.dispute_id == Dispute.id)
            .all()
        )
        a_owned = [i for i in joined if i.user_id == user_a]
        assert len(a_owned) == 0

    def test_aggregate_count_rls(self, rls_session_pair):
        """COUNT aggregate should not include other users' rows."""
        session_a, session_b, user_a, user_b = rls_session_pair
        from app.models.dispute import Dispute

        d = Dispute(id=uuid.uuid4(), user_id=user_a, error_type="fraud")
        session_a.add(d)
        session_a.flush()

        # User B's count should not include user A's disputes
        count_b = session_b.query(func.count(Dispute.id)).filter(
            Dispute.user_id == user_a
        ).scalar()
        assert count_b == 0


class TestRLSContextSurvivesCommit:
    """Verify RLS context is re-applied after db.commit().

    This tests the fix for the data leakage bug where SET LOCAL
    was lost after commit, allowing subsequent queries to bypass RLS.
    Uses set_rls_user() which registers an after_begin listener.
    """

    def test_rls_context_survives_commit(self, docker_app_engine, docker_engine):
        """Create data, commit, then query — RLS context must survive."""
        from sqlalchemy.orm import sessionmaker
        from app.database import set_rls_user
        from app.models.dispute import Bureau, Dispute, DisputeInstance, DisputeStatus

        app_factory = sessionmaker(bind=docker_app_engine, autocommit=False, autoflush=False)

        user_a_id = f"rls_commit_a_{uuid.uuid4().hex[:8]}"
        user_b_id = f"rls_commit_b_{uuid.uuid4().hex[:8]}"

        dispute_id = uuid.uuid4()
        instance_id = uuid.uuid4()

        # Session A: create dispute, commit, then query
        session_a = app_factory()
        try:
            set_rls_user(session_a, user_a_id)

            dispute = Dispute(
                id=dispute_id,
                user_id=user_a_id,
                error_type="rls_commit_test",
            )
            session_a.add(dispute)

            instance = DisputeInstance(
                id=instance_id,
                dispute_id=dispute_id,
                user_id=user_a_id,
                bureau=Bureau.EXPERIAN,
                current_state=DisputeStatus.IDENTIFIED,
                creditor_name="RLS Commit Test Corp",
            )
            session_a.add(instance)

            # Step 1: Commit (ends the transaction, clearing SET LOCAL)
            session_a.commit()

            # Step 2: Query after commit — RLS context must survive
            fetched = session_a.query(DisputeInstance).filter(
                DisputeInstance.id == instance_id
            ).first()
            assert fetched is not None, (
                "User A cannot see own data after commit — RLS context lost"
            )
            assert fetched.user_id == user_a_id

            # Step 3: Verify via raw SQL that the RLS context is set
            rls_user = session_a.execute(
                text("SELECT current_setting('app.current_user_id', true)")
            ).scalar()
            assert rls_user == user_a_id, (
                f"RLS context should be '{user_a_id}' but got '{rls_user}'"
            )

        finally:
            session_a.close()

        # Session B: verify cross-user isolation after commit
        session_b = app_factory()
        try:
            set_rls_user(session_b, user_b_id)

            # User B should not see User A's dispute instance
            visible = session_b.query(DisputeInstance).filter(
                DisputeInstance.id == instance_id
            ).first()
            assert visible is None, (
                "User B can see User A's data — RLS isolation broken"
            )

        finally:
            session_b.close()

        # Cleanup: use superuser engine (bypasses RLS) to delete test data
        su_factory = sessionmaker(bind=docker_engine, autocommit=False, autoflush=False)
        cleanup = su_factory()
        try:
            cleanup.execute(
                text("DELETE FROM dispute_instances WHERE id = :id"),
                {"id": str(instance_id)},
            )
            cleanup.execute(
                text("DELETE FROM disputes WHERE id = :id"),
                {"id": str(dispute_id)},
            )
            cleanup.commit()
        finally:
            cleanup.close()
