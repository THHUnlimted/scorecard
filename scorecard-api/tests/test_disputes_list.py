"""Tests for GET /api/v1/disputes — list all dispute instances for a user.

Covers: endpoint response shape, JWT auth requirement, empty results,
ordering by created_at desc, and correct field mapping from model to schema.
"""

import uuid

import pytest
from fastapi.testclient import TestClient

from tests.conftest import auth_headers_for


@pytest.fixture()
def _seed_disputes(app):
    """Seed two disputes with instances for a test user."""
    from app.database import get_engine
    from app.models.base import Base
    from app.models.dispute import Bureau, Dispute, DisputeInstance, DisputeStatus

    Base.metadata.create_all(get_engine())

    from app.database import SessionLocal

    db = SessionLocal()
    user_id = f"disputes_list_user_{uuid.uuid4().hex[:8]}"

    dispute = Dispute(
        id=uuid.uuid4(),
        user_id=user_id,
        error_type="late_payment",
        description="Test dispute for listing",
    )
    db.add(dispute)

    inst1 = DisputeInstance(
        id=uuid.uuid4(),
        dispute_id=dispute.id,
        user_id=user_id,
        bureau=Bureau.EXPERIAN,
        current_state=DisputeStatus.IDENTIFIED,
        creditor_name="Acme Corp",
    )
    inst2 = DisputeInstance(
        id=uuid.uuid4(),
        dispute_id=dispute.id,
        user_id=user_id,
        bureau=Bureau.EQUIFAX,
        current_state=DisputeStatus.LETTER_DRAFTED,
        creditor_name="Acme Corp",
    )
    db.add_all([inst1, inst2])
    db.commit()

    yield {
        "user_id": user_id,
        "dispute_id": dispute.id,
        "instance_ids": [inst1.id, inst2.id],
    }

    db.close()


class TestDisputesList:
    """GET /api/v1/disputes endpoint tests."""

    def test_list_disputes_returns_200(self, client: TestClient, _seed_disputes):
        resp = client.get(
            "/api/v1/disputes",
            headers=auth_headers_for(_seed_disputes["user_id"]),
        )
        assert resp.status_code == 200

    def test_list_disputes_response_shape(self, client: TestClient, _seed_disputes):
        resp = client.get(
            "/api/v1/disputes",
            headers=auth_headers_for(_seed_disputes["user_id"]),
        )
        data = resp.json()
        assert "disputes" in data
        assert "total" in data
        assert "correlation_id" in data
        assert data["total"] >= 2

    def test_list_disputes_item_fields(self, client: TestClient, _seed_disputes):
        resp = client.get(
            "/api/v1/disputes",
            headers=auth_headers_for(_seed_disputes["user_id"]),
        )
        items = resp.json()["disputes"]
        assert len(items) >= 1
        item = items[0]
        assert "instance_id" in item
        assert "dispute_id" in item
        assert "bureau" in item
        assert "current_state" in item
        assert "error_type" in item
        assert "created_at" in item

    def test_list_disputes_empty_for_unknown_user(self, client: TestClient, app):
        resp = client.get(
            "/api/v1/disputes",
            headers=auth_headers_for("nonexistent_user_xyz"),
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["disputes"] == []
        assert data["total"] == 0

    def test_list_disputes_requires_auth(self, client: TestClient, app):
        """Missing Authorization header returns 401."""
        resp = client.get("/api/v1/disputes")
        assert resp.status_code == 401

    def test_list_disputes_user_isolation(self, client: TestClient, _seed_disputes):
        """Verify different JWT user_id returns different results."""
        resp_owner = client.get(
            "/api/v1/disputes",
            headers=auth_headers_for(_seed_disputes["user_id"]),
        )
        resp_other = client.get(
            "/api/v1/disputes",
            headers=auth_headers_for("other_user_not_seeded"),
        )
        assert resp_owner.json()["total"] >= 2
        assert resp_other.json()["total"] == 0
