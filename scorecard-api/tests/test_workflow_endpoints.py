"""Tests for dispute workflow API endpoints.

Covers:
- GET /disputes/{instance_id}/state
- POST /disputes/{instance_id}/transition
- GET /disputes/{instance_id}/history
- Ownership verification via JWT
- Structured error responses
"""

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.audit import ActorType
from app.models.dispute import Bureau, Dispute, DisputeInstance, DisputeStatus
from tests.conftest import auth_headers_for


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _create_test_instance(
    db: Session,
    user_id: str = "user-001",
    initial_state: DisputeStatus = DisputeStatus.IDENTIFIED,
) -> DisputeInstance:
    dispute = Dispute(
        id=uuid.uuid4(),
        user_id=user_id,
        error_type="incorrect_balance",
        description="Test dispute",
    )
    db.add(dispute)
    db.flush()

    instance = DisputeInstance(
        id=uuid.uuid4(),
        dispute_id=dispute.id,
        user_id=user_id,
        bureau="experian",
        current_state=initial_state,
    )
    db.add(instance)
    db.commit()
    db.refresh(instance)
    return instance


@pytest.fixture()
def db():
    from app.database import get_engine, get_session_local
    from app.models.base import Base

    Base.metadata.create_all(get_engine())
    session = get_session_local()()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


# ---------------------------------------------------------------------------
# GET /disputes/{instance_id}/state
# ---------------------------------------------------------------------------


class TestGetDisputeState:
    def test_returns_current_state(self, client: TestClient, db: Session):
        instance = _create_test_instance(db)
        resp = client.get(
            f"/api/v1/disputes/{instance.id}/state",
            headers=auth_headers_for("user-001"),
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["current_state"] == "identified"
        assert data["instance_id"] == str(instance.id)
        assert "begin_evidence" in data["allowed_triggers"]
        assert "dismiss" in data["allowed_triggers"]
        assert "correlation_id" in data

    def test_nonexistent_instance_returns_404(self, client: TestClient):
        fake_id = uuid.uuid4()
        resp = client.get(
            f"/api/v1/disputes/{fake_id}/state",
            headers=auth_headers_for("user-001"),
        )
        assert resp.status_code == 404
        data = resp.json()
        assert data["error_code"] == "INSTANCE_NOT_FOUND"


# ---------------------------------------------------------------------------
# POST /disputes/{instance_id}/transition
# ---------------------------------------------------------------------------


class TestApplyTransition:
    def test_valid_transition_succeeds(self, client: TestClient, db: Session):
        instance = _create_test_instance(db)
        resp = client.post(
            f"/api/v1/disputes/{instance.id}/transition",
            json={
                "trigger": "begin_evidence",
                "actor_type": "user",
                "correlation_id": "trans-001",
            },
            headers=auth_headers_for("user-001"),
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["from_state"] == "identified"
        assert data["to_state"] == "evidence_gathering"
        assert data["current_state"] == "evidence_gathering"
        assert data["trigger"] == "begin_evidence"
        assert data["correlation_id"] == "trans-001"
        assert "transition_id" in data

    def test_invalid_transition_returns_422(
        self, client: TestClient, db: Session
    ):
        instance = _create_test_instance(db)
        resp = client.post(
            f"/api/v1/disputes/{instance.id}/transition",
            json={
                "trigger": "send_letter",
                "actor_type": "user",
                "correlation_id": "trans-002",
            },
            headers=auth_headers_for("user-001"),
        )
        assert resp.status_code == 422
        data = resp.json()
        assert data["error_code"] == "INVALID_TRANSITION"

    def test_nonexistent_instance_returns_404(self, client: TestClient):
        resp = client.post(
            f"/api/v1/disputes/{uuid.uuid4()}/transition",
            json={
                "trigger": "begin_evidence",
                "actor_type": "user",
                "correlation_id": "trans-003",
            },
            headers=auth_headers_for("user-001"),
        )
        assert resp.status_code == 404

    def test_wrong_owner_returns_403(self, client: TestClient, db: Session):
        instance = _create_test_instance(db, user_id="owner-001")
        resp = client.post(
            f"/api/v1/disputes/{instance.id}/transition",
            json={
                "trigger": "begin_evidence",
                "actor_type": "user",
                "correlation_id": "trans-004",
            },
            headers=auth_headers_for("intruder-999"),
        )
        assert resp.status_code == 403
        data = resp.json()
        assert data["error_code"] == "FORBIDDEN"

    def test_transition_returns_allowed_triggers(
        self, client: TestClient, db: Session
    ):
        instance = _create_test_instance(db)
        resp = client.post(
            f"/api/v1/disputes/{instance.id}/transition",
            json={
                "trigger": "begin_evidence",
                "actor_type": "user",
                "correlation_id": "trans-005",
            },
            headers=auth_headers_for("user-001"),
        )
        data = resp.json()
        assert "draft_letter" in data["allowed_triggers"]
        assert "abandon" in data["allowed_triggers"]

    def test_transition_with_metadata(self, client: TestClient, db: Session):
        instance = _create_test_instance(db)
        resp = client.post(
            f"/api/v1/disputes/{instance.id}/transition",
            json={
                "trigger": "begin_evidence",
                "actor_type": "user",
                "metadata": {"reason": "user uploaded docs"},
                "correlation_id": "trans-006",
            },
            headers=auth_headers_for("user-001"),
        )
        assert resp.status_code == 200


# ---------------------------------------------------------------------------
# GET /disputes/{instance_id}/history
# ---------------------------------------------------------------------------


class TestTransitionHistory:
    def test_empty_history(self, client: TestClient, db: Session):
        instance = _create_test_instance(db)
        resp = client.get(
            f"/api/v1/disputes/{instance.id}/history",
            headers=auth_headers_for("user-001"),
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["transitions"] == []
        assert data["instance_id"] == str(instance.id)

    def test_history_after_transitions(
        self, client: TestClient, db: Session
    ):
        instance = _create_test_instance(db)

        # Apply two transitions via API
        client.post(
            f"/api/v1/disputes/{instance.id}/transition",
            json={
                "trigger": "begin_evidence",
                "actor_type": "user",
                "correlation_id": "hist-001",
            },
            headers=auth_headers_for("user-001"),
        )
        client.post(
            f"/api/v1/disputes/{instance.id}/transition",
            json={
                "trigger": "draft_letter",
                "actor_type": "user",
                "correlation_id": "hist-002",
            },
            headers=auth_headers_for("user-001"),
        )

        resp = client.get(
            f"/api/v1/disputes/{instance.id}/history",
            headers=auth_headers_for("user-001"),
        )
        data = resp.json()
        assert len(data["transitions"]) == 2
        assert data["transitions"][0]["from_state"] == "identified"
        assert data["transitions"][0]["to_state"] == "evidence_gathering"
        assert data["transitions"][1]["from_state"] == "evidence_gathering"
        assert data["transitions"][1]["to_state"] == "letter_drafted"

    def test_nonexistent_instance_returns_404(self, client: TestClient):
        resp = client.get(
            f"/api/v1/disputes/{uuid.uuid4()}/history",
            headers=auth_headers_for("user-001"),
        )
        assert resp.status_code == 404
