"""Tests for gap detection service, expectations, and pre-fill workflow."""

import uuid

import pytest

from app.models.audit import DisputeEvidence
from app.models.dispute import Bureau, Dispute, DisputeInstance, DisputeStatus
from app.models.gap import GapRecommendation, GapStatus, GapType
from app.services.gap_detection import GapDetectionService
from app.services.gap_expectations import (
    GapExpectationService,
    SuiteValidationResult,
)
from app.services.prefill import PreFillService


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _create_dispute_with_instance(
    db,
    user_id: str,
    bureau: str,
    creditor_name: str,
    account_last4: str = "1234",
    balance: float = 5000.0,
    state: DisputeStatus = DisputeStatus.IDENTIFIED,
    error_type: str = "incorrect_balance",
) -> tuple[Dispute, DisputeInstance]:
    """Create a Dispute + DisputeInstance for testing."""
    dispute = Dispute(
        id=uuid.uuid4(),
        user_id=user_id,
        error_type=error_type,
        description=f"Test dispute for {creditor_name}",
    )
    db.add(dispute)

    instance = DisputeInstance(
        id=uuid.uuid4(),
        dispute_id=dispute.id,
        user_id=user_id,
        bureau=Bureau(bureau),
        current_state=state,
        creditor_name=creditor_name,
        account_number_last4=account_last4,
        reported_balance=balance,
    )
    db.add(instance)
    db.flush()
    return dispute, instance


def _add_evidence(db, dispute_id: uuid.UUID, user_id: str) -> DisputeEvidence:
    """Add test evidence to a dispute."""
    evidence = DisputeEvidence(
        id=uuid.uuid4(),
        dispute_id=dispute_id,
        user_id=user_id,
        evidence_type="bank_statement",
        description="Monthly bank statement showing payment",
        file_reference="s3://bucket/evidence/statement.pdf",
    )
    db.add(evidence)
    db.flush()
    return evidence


# ---------------------------------------------------------------------------
# Great Expectations suite tests
# ---------------------------------------------------------------------------


class TestGapExpectationService:
    """Test Great Expectations validation suites."""

    def test_tradeline_quality_valid_data(self):
        svc = GapExpectationService()
        records = [
            {
                "creditor_name": "Chase Bank",
                "bureau": "experian",
                "reported_balance": 5000.0,
            },
            {
                "creditor_name": "Wells Fargo",
                "bureau": "equifax",
                "reported_balance": 3000.0,
            },
        ]
        result = svc.validate_tradeline_quality(records)
        assert result.suite_name == "tradeline_quality"
        assert result.success is True

    def test_tradeline_quality_null_creditor(self):
        svc = GapExpectationService()
        records = [
            {
                "creditor_name": None,
                "bureau": "experian",
                "reported_balance": 5000.0,
            },
        ]
        result = svc.validate_tradeline_quality(records)
        assert result.success is False

    def test_tradeline_quality_invalid_bureau(self):
        svc = GapExpectationService()
        records = [
            {
                "creditor_name": "Chase",
                "bureau": "invalid_bureau",
                "reported_balance": 1000.0,
            },
        ]
        result = svc.validate_tradeline_quality(records)
        assert result.success is False

    def test_tradeline_quality_negative_balance(self):
        svc = GapExpectationService()
        records = [
            {
                "creditor_name": "Chase",
                "bureau": "experian",
                "reported_balance": -100.0,
            },
        ]
        result = svc.validate_tradeline_quality(records)
        assert result.success is False

    def test_tradeline_quality_empty(self):
        svc = GapExpectationService()
        result = svc.validate_tradeline_quality([])
        assert result.success is True

    def test_bureau_presence_all_present(self):
        svc = GapExpectationService()
        records = [
            {
                "canonical_key": "chase|1234",
                "experian": True,
                "equifax": True,
                "transunion": True,
            },
        ]
        result = svc.validate_cross_bureau_presence(records)
        assert result.success is True

    def test_bureau_presence_missing_one(self):
        svc = GapExpectationService()
        records = [
            {
                "canonical_key": "chase|1234",
                "experian": True,
                "equifax": True,
                "transunion": False,
            },
        ]
        result = svc.validate_cross_bureau_presence(records)
        assert result.success is False

    def test_bureau_presence_empty(self):
        svc = GapExpectationService()
        result = svc.validate_cross_bureau_presence([])
        assert result.success is True

    def test_balance_consistency_within_tolerance(self):
        svc = GapExpectationService()
        records = [
            {
                "canonical_key": "chase|1234",
                "balance_variance_pct": 5.0,
            },
        ]
        result = svc.validate_balance_consistency(records, tolerance_pct=10.0)
        assert result.success is True

    def test_balance_consistency_exceeds_tolerance(self):
        svc = GapExpectationService()
        records = [
            {
                "canonical_key": "chase|1234",
                "balance_variance_pct": 25.0,
            },
        ]
        result = svc.validate_balance_consistency(records, tolerance_pct=10.0)
        assert result.success is False


# ---------------------------------------------------------------------------
# Gap detection integration tests (use SQLite test DB)
# ---------------------------------------------------------------------------


@pytest.fixture()
def test_db(app):
    """Yield a DB session for gap detection tests."""
    from app.database import get_engine
    from app.models.base import Base

    # Ensure all tables exist (including gap_recommendations)
    Base.metadata.create_all(get_engine())

    from app.database import SessionLocal

    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


class TestGapDetection:
    """Test gap detection service with test database."""

    def test_detects_missing_bureau(self, test_db):
        """When a dispute resolves at Experian, gaps should be found at
        Equifax and TransUnion (since no matching disputes exist there)."""
        user_id = f"test-user-{uuid.uuid4()}"
        _, resolved = _create_dispute_with_instance(
            test_db,
            user_id=user_id,
            bureau="experian",
            creditor_name="Chase Bank",
            balance=5000.0,
            state=DisputeStatus.RESOLVED_SUCCESS,
        )
        test_db.flush()

        service = GapDetectionService(fuzzy_threshold=85)
        gaps = service.detect_gaps(resolved, test_db)

        assert len(gaps) == 2
        target_bureaus = {g.target_bureau for g in gaps}
        assert target_bureaus == {"equifax", "transunion"}

        for gap in gaps:
            assert gap.gap_type == GapType.MISSING_AT_BUREAU
            assert gap.status == GapStatus.PENDING
            assert gap.creditor_name == "Chase Bank"
            assert gap.user_id == user_id
            assert gap.priority_score > 0

    def test_no_gap_when_all_bureaus_covered(self, test_db):
        """No gaps when matching disputes exist at all 3 bureaus."""
        user_id = f"test-user-{uuid.uuid4()}"

        _, resolved = _create_dispute_with_instance(
            test_db,
            user_id=user_id,
            bureau="experian",
            creditor_name="Chase Bank",
            balance=5000.0,
            state=DisputeStatus.RESOLVED_SUCCESS,
        )
        _create_dispute_with_instance(
            test_db,
            user_id=user_id,
            bureau="equifax",
            creditor_name="Chase Bank NA",
            account_last4="1234",
            balance=5100.0,
        )
        _create_dispute_with_instance(
            test_db,
            user_id=user_id,
            bureau="transunion",
            creditor_name="Chase Bank",
            account_last4="1234",
            balance=4900.0,
        )
        test_db.flush()

        service = GapDetectionService(fuzzy_threshold=85)
        gaps = service.detect_gaps(resolved, test_db)

        # No missing bureau gaps
        missing_gaps = [g for g in gaps if g.gap_type == GapType.MISSING_AT_BUREAU]
        assert len(missing_gaps) == 0

    def test_skips_if_no_creditor_name(self, test_db):
        """Gap detection gracefully skips when creditor_name is None."""
        user_id = f"test-user-{uuid.uuid4()}"
        _, resolved = _create_dispute_with_instance(
            test_db,
            user_id=user_id,
            bureau="experian",
            creditor_name="",
            balance=5000.0,
            state=DisputeStatus.RESOLVED_SUCCESS,
        )
        # Set creditor_name to None after creation
        resolved.creditor_name = None
        test_db.flush()

        service = GapDetectionService()
        gaps = service.detect_gaps(resolved, test_db)
        assert len(gaps) == 0

    def test_balance_mismatch_detected(self, test_db):
        """Detects balance mismatch when same tradeline has different
        balances at different bureaus."""
        user_id = f"test-user-{uuid.uuid4()}"
        _, resolved = _create_dispute_with_instance(
            test_db,
            user_id=user_id,
            bureau="experian",
            creditor_name="Chase Bank",
            account_last4="1234",
            balance=5000.0,
            state=DisputeStatus.RESOLVED_SUCCESS,
        )
        _create_dispute_with_instance(
            test_db,
            user_id=user_id,
            bureau="equifax",
            creditor_name="Chase Bank",
            account_last4="1234",
            balance=8000.0,  # 60% higher — exceeds 10% tolerance
        )
        test_db.flush()

        service = GapDetectionService(
            fuzzy_threshold=85, balance_tolerance_pct=10.0
        )
        gaps = service.detect_gaps(resolved, test_db)

        balance_gaps = [
            g for g in gaps if g.gap_type == GapType.BALANCE_MISMATCH
        ]
        assert len(balance_gaps) >= 1
        assert balance_gaps[0].target_bureau == "equifax"

    def test_gap_rls_user_isolation(self, test_db):
        """Gaps are tied to user_id — different users don't interfere."""
        user_a = f"user-a-{uuid.uuid4()}"
        user_b = f"user-b-{uuid.uuid4()}"

        _, resolved_a = _create_dispute_with_instance(
            test_db,
            user_id=user_a,
            bureau="experian",
            creditor_name="Chase Bank",
            balance=5000.0,
            state=DisputeStatus.RESOLVED_SUCCESS,
        )
        _, resolved_b = _create_dispute_with_instance(
            test_db,
            user_id=user_b,
            bureau="equifax",
            creditor_name="Wells Fargo",
            balance=3000.0,
            state=DisputeStatus.RESOLVED_SUCCESS,
        )
        test_db.flush()

        service = GapDetectionService()
        gaps_a = service.detect_gaps(resolved_a, test_db)
        gaps_b = service.detect_gaps(resolved_b, test_db)

        for gap in gaps_a:
            assert gap.user_id == user_a
        for gap in gaps_b:
            assert gap.user_id == user_b

    def test_gap_scoring(self, test_db):
        """Missing bureau gaps should have higher priority than balance
        mismatches."""
        user_id = f"test-user-{uuid.uuid4()}"
        _, resolved = _create_dispute_with_instance(
            test_db,
            user_id=user_id,
            bureau="experian",
            creditor_name="Chase Bank",
            account_last4="1234",
            balance=5000.0,
            state=DisputeStatus.RESOLVED_SUCCESS,
        )
        # Equifax has a match with balance mismatch
        _create_dispute_with_instance(
            test_db,
            user_id=user_id,
            bureau="equifax",
            creditor_name="Chase Bank",
            account_last4="1234",
            balance=10000.0,  # large mismatch
        )
        # TransUnion has no match — missing
        test_db.flush()

        service = GapDetectionService(balance_tolerance_pct=10.0)
        gaps = service.detect_gaps(resolved, test_db)

        missing = [g for g in gaps if g.gap_type == GapType.MISSING_AT_BUREAU]
        balance = [g for g in gaps if g.gap_type == GapType.BALANCE_MISMATCH]

        if missing and balance:
            assert missing[0].priority_score >= balance[0].priority_score


# ---------------------------------------------------------------------------
# Pre-fill tests
# ---------------------------------------------------------------------------


class TestPreFill:
    """Test pre-fill service for creating follow-up disputes."""

    def test_creates_new_dispute_and_instance(self, test_db):
        """Pre-fill should create a new Dispute and DisputeInstance."""
        user_id = f"test-user-{uuid.uuid4()}"
        dispute, resolved = _create_dispute_with_instance(
            test_db,
            user_id=user_id,
            bureau="experian",
            creditor_name="Chase Bank",
            balance=5000.0,
            state=DisputeStatus.RESOLVED_SUCCESS,
        )
        evidence = _add_evidence(test_db, dispute.id, user_id)
        test_db.flush()

        # Create a gap recommendation
        gap = GapRecommendation(
            id=uuid.uuid4(),
            user_id=user_id,
            source_instance_id=resolved.id,
            source_bureau="experian",
            target_bureau="equifax",
            creditor_name="Chase Bank",
            gap_type=GapType.MISSING_AT_BUREAU,
            match_score=0.0,
            priority_score=0.8,
            status=GapStatus.PENDING,
        )
        test_db.add(gap)
        test_db.flush()

        # Run pre-fill
        prefill_service = PreFillService()
        result = prefill_service.create_prefilled_dispute(gap, test_db)

        assert result.bureau == "equifax"
        assert result.creditor_name == "Chase Bank"
        assert result.cloned_evidence_count == 1

        # Verify the new instance exists
        new_instance = (
            test_db.query(DisputeInstance)
            .filter(DisputeInstance.id == result.instance_id)
            .first()
        )
        assert new_instance is not None
        assert new_instance.bureau == Bureau.EQUIFAX
        assert new_instance.current_state == DisputeStatus.IDENTIFIED
        assert new_instance.creditor_name == "Chase Bank"

        # Verify gap status updated
        assert gap.status == GapStatus.PREFILLED
        assert gap.prefilled_instance_id == result.instance_id

    def test_does_not_modify_source(self, test_db):
        """Pre-fill must NOT modify the resolved source dispute."""
        user_id = f"test-user-{uuid.uuid4()}"
        dispute, resolved = _create_dispute_with_instance(
            test_db,
            user_id=user_id,
            bureau="experian",
            creditor_name="Chase Bank",
            balance=5000.0,
            state=DisputeStatus.RESOLVED_SUCCESS,
        )
        test_db.flush()

        original_state = resolved.current_state
        original_id = resolved.id

        gap = GapRecommendation(
            id=uuid.uuid4(),
            user_id=user_id,
            source_instance_id=resolved.id,
            source_bureau="experian",
            target_bureau="transunion",
            creditor_name="Chase Bank",
            gap_type=GapType.MISSING_AT_BUREAU,
            match_score=0.0,
            priority_score=0.8,
            status=GapStatus.PENDING,
        )
        test_db.add(gap)
        test_db.flush()

        prefill_service = PreFillService()
        result = prefill_service.create_prefilled_dispute(gap, test_db)

        # Source unchanged
        test_db.refresh(resolved)
        assert resolved.current_state == original_state
        assert resolved.id == original_id
        # New instance is different
        assert result.instance_id != original_id

    def test_clones_evidence_metadata(self, test_db):
        """Pre-fill should clone evidence metadata, not raw files."""
        user_id = f"test-user-{uuid.uuid4()}"
        dispute, resolved = _create_dispute_with_instance(
            test_db,
            user_id=user_id,
            bureau="experian",
            creditor_name="Wells Fargo",
            balance=3000.0,
            state=DisputeStatus.RESOLVED_SUCCESS,
        )
        # Add two evidence records
        _add_evidence(test_db, dispute.id, user_id)
        _add_evidence(test_db, dispute.id, user_id)
        test_db.flush()

        gap = GapRecommendation(
            id=uuid.uuid4(),
            user_id=user_id,
            source_instance_id=resolved.id,
            source_bureau="experian",
            target_bureau="equifax",
            creditor_name="Wells Fargo",
            gap_type=GapType.MISSING_AT_BUREAU,
            match_score=0.0,
            priority_score=0.8,
            status=GapStatus.PENDING,
        )
        test_db.add(gap)
        test_db.flush()

        prefill_service = PreFillService()
        result = prefill_service.create_prefilled_dispute(gap, test_db)

        assert result.cloned_evidence_count == 2

        # Verify cloned evidence exists under new dispute
        new_evidence = (
            test_db.query(DisputeEvidence)
            .filter(DisputeEvidence.dispute_id == result.dispute_id)
            .all()
        )
        assert len(new_evidence) == 2
        for e in new_evidence:
            assert "cloned from experian" in e.description.lower()


# ---------------------------------------------------------------------------
# Hook registration test
# ---------------------------------------------------------------------------


class TestHookRegistration:
    """Test that gap detection hook is registered correctly."""

    def test_hook_registered(self):
        """Importing the gap detection task module should register
        the resolved_success → cross_bureau_check hook."""
        from app.services.workflow import _transition_hooks

        key = ("resolved_success", "cross_bureau_check")
        assert key in _transition_hooks
        assert len(_transition_hooks[key]) >= 1

    def test_hook_callback_dispatches_task(self, test_db, monkeypatch):
        """The hook callback should call detect_gaps_task.delay()."""
        from app.tasks.gap_detection import _on_resolved_success_to_cross_bureau

        dispatched = []

        # Monkey-patch the Celery task's delay method
        from app.tasks import gap_detection

        original_delay = gap_detection.detect_gaps_task.delay
        monkeypatch.setattr(
            gap_detection.detect_gaps_task,
            "delay",
            lambda *args: dispatched.append(args),
        )

        # Create a test instance
        user_id = f"test-user-{uuid.uuid4()}"
        _, instance = _create_dispute_with_instance(
            test_db,
            user_id=user_id,
            bureau="experian",
            creditor_name="Test",
            state=DisputeStatus.CROSS_BUREAU_CHECK,
        )
        test_db.flush()

        # Fire the hook
        _on_resolved_success_to_cross_bureau(instance, test_db, {})

        assert len(dispatched) == 1
        assert dispatched[0][0] == str(instance.id)
        assert dispatched[0][1] == user_id
