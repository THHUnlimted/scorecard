"""Tests for gap recommendation API endpoints."""

import uuid

import pytest
from fastapi.testclient import TestClient

from app.models.audit import DisputeEvidence
from app.models.dispute import Bureau, Dispute, DisputeInstance, DisputeStatus
from app.models.gap import GapRecommendation, GapStatus, GapType
from tests.conftest import auth_headers_for


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _create_test_gap(
    db,
    user_id: str,
    source_bureau: str = "experian",
    target_bureau: str = "equifax",
    creditor_name: str = "Chase Bank",
    status: GapStatus = GapStatus.PENDING,
) -> tuple[DisputeInstance, GapRecommendation]:
    """Create a dispute instance and a gap recommendation for testing."""
    dispute = Dispute(
        id=uuid.uuid4(),
        user_id=user_id,
        error_type="incorrect_balance",
        description="Test",
    )
    db.add(dispute)

    instance = DisputeInstance(
        id=uuid.uuid4(),
        dispute_id=dispute.id,
        user_id=user_id,
        bureau=Bureau(source_bureau),
        current_state=DisputeStatus.RESOLVED_SUCCESS,
        creditor_name=creditor_name,
        reported_balance=5000.0,
    )
    db.add(instance)

    gap = GapRecommendation(
        id=uuid.uuid4(),
        user_id=user_id,
        source_instance_id=instance.id,
        source_bureau=source_bureau,
        target_bureau=target_bureau,
        creditor_name=creditor_name,
        gap_type=GapType.MISSING_AT_BUREAU,
        match_score=0.0,
        priority_score=0.8,
        status=status,
    )
    db.add(gap)
    db.flush()

    return instance, gap


@pytest.fixture()
def test_db(app):
    """Yield a DB session."""
    from app.database import get_engine
    from app.models.base import Base

    Base.metadata.create_all(get_engine())

    from app.database import SessionLocal

    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


# ---------------------------------------------------------------------------
# Endpoint tests
# ---------------------------------------------------------------------------


class TestListGaps:
    """Test GET /api/v1/gaps endpoint."""

    def test_list_gaps_returns_user_gaps(self, client, test_db):
        user_id = f"test-{uuid.uuid4()}"
        _create_test_gap(test_db, user_id, target_bureau="equifax")
        _create_test_gap(test_db, user_id, target_bureau="transunion")
        test_db.commit()

        resp = client.get(
            "/api/v1/gaps",
            headers=auth_headers_for(user_id),
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 2

    def test_list_gaps_filter_by_status(self, client, test_db):
        user_id = f"test-{uuid.uuid4()}"
        _create_test_gap(test_db, user_id, status=GapStatus.PENDING)
        _create_test_gap(
            test_db, user_id,
            target_bureau="transunion",
            status=GapStatus.DISMISSED,
        )
        test_db.commit()

        resp = client.get(
            "/api/v1/gaps",
            params={"status": "pending"},
            headers=auth_headers_for(user_id),
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert data["recommendations"][0]["status"] == "pending"

    def test_list_gaps_empty(self, client):
        user_id = f"nonexistent-{uuid.uuid4()}"
        resp = client.get(
            "/api/v1/gaps",
            headers=auth_headers_for(user_id),
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 0

    def test_list_gaps_requires_auth(self, client):
        """Missing Authorization header returns 401."""
        resp = client.get("/api/v1/gaps")
        assert resp.status_code == 401


class TestGetGap:
    """Test GET /api/v1/gaps/{gap_id} endpoint."""

    def test_get_gap_by_id(self, client, test_db):
        user_id = f"test-{uuid.uuid4()}"
        _, gap = _create_test_gap(test_db, user_id)
        test_db.commit()

        resp = client.get(
            f"/api/v1/gaps/{gap.id}",
            headers=auth_headers_for(user_id),
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == str(gap.id)
        assert data["creditor_name"] == "Chase Bank"

    def test_get_gap_not_found(self, client):
        resp = client.get(
            f"/api/v1/gaps/{uuid.uuid4()}",
            headers=auth_headers_for("test"),
        )
        assert resp.status_code == 404


class TestPreFill:
    """Test POST /api/v1/gaps/prefill endpoint."""

    def test_prefill_creates_dispute(self, client, test_db):
        user_id = f"test-{uuid.uuid4()}"
        instance, gap = _create_test_gap(test_db, user_id)

        # Add evidence to source dispute
        evidence = DisputeEvidence(
            id=uuid.uuid4(),
            dispute_id=instance.dispute_id,
            user_id=user_id,
            evidence_type="bank_statement",
            description="Payment proof",
            file_reference="s3://bucket/stmt.pdf",
        )
        test_db.add(evidence)
        test_db.commit()

        resp = client.post(
            "/api/v1/gaps/prefill",
            json={
                "gap_recommendation_id": str(gap.id),
            },
            headers=auth_headers_for(user_id),
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["bureau"] == "equifax"
        assert data["creditor_name"] == "Chase Bank"
        assert data["cloned_evidence_count"] == 1
        assert data["source_gap_id"] == str(gap.id)

    def test_prefill_forbidden_wrong_user(self, client, test_db):
        user_id = f"test-{uuid.uuid4()}"
        _, gap = _create_test_gap(test_db, user_id)
        test_db.commit()

        resp = client.post(
            "/api/v1/gaps/prefill",
            json={
                "gap_recommendation_id": str(gap.id),
            },
            headers=auth_headers_for("wrong-user"),
        )
        assert resp.status_code == 403

    def test_prefill_not_found(self, client):
        resp = client.post(
            "/api/v1/gaps/prefill",
            json={
                "gap_recommendation_id": str(uuid.uuid4()),
            },
            headers=auth_headers_for("test-user"),
        )
        assert resp.status_code == 404

    def test_prefill_already_prefilled(self, client, test_db):
        user_id = f"test-{uuid.uuid4()}"
        _, gap = _create_test_gap(
            test_db, user_id, status=GapStatus.PREFILLED
        )
        test_db.commit()

        resp = client.post(
            "/api/v1/gaps/prefill",
            json={
                "gap_recommendation_id": str(gap.id),
            },
            headers=auth_headers_for(user_id),
        )
        assert resp.status_code == 422


class TestDismissGap:
    """Test PATCH /api/v1/gaps/{gap_id}/dismiss endpoint."""

    def test_dismiss_gap(self, client, test_db):
        user_id = f"test-{uuid.uuid4()}"
        _, gap = _create_test_gap(test_db, user_id)
        test_db.commit()

        resp = client.patch(
            f"/api/v1/gaps/{gap.id}/dismiss",
            headers=auth_headers_for(user_id),
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "dismissed"

    def test_dismiss_forbidden_wrong_user(self, client, test_db):
        user_id = f"test-{uuid.uuid4()}"
        _, gap = _create_test_gap(test_db, user_id)
        test_db.commit()

        resp = client.patch(
            f"/api/v1/gaps/{gap.id}/dismiss",
            headers=auth_headers_for("wrong-user"),
        )
        assert resp.status_code == 403

    def test_dismiss_not_found(self, client):
        resp = client.patch(
            f"/api/v1/gaps/{uuid.uuid4()}/dismiss",
            headers=auth_headers_for("test"),
        )
        assert resp.status_code == 404
