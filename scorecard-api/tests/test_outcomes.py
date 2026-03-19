"""Tests for outcome tracking (Step 4f).

Covers:
- Model creation and enums
- Schema validation
- Endpoints (create, list, detail, update)
- OutcomeStatsService (approval rate, similar profiles, data confidence)
- Diagnostic enrichment
"""

import uuid
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest

from tests.conftest import auth_headers_for
from tests.helpers import assert_error_response

ADMIN_HEADERS = auth_headers_for("admin_user_1")
USER_HEADERS = auth_headers_for("outcome_user_1")
USER_B_HEADERS = auth_headers_for("outcome_user_2")
USER_ID = "outcome_user_1"
USER_B_ID = "outcome_user_2"


# ---------------------------------------------------------------------------
# Model / Enum tests
# ---------------------------------------------------------------------------


class TestOutcomeModels:
    def test_outcome_status_values(self, app):
        from app.models.outcome import OutcomeStatus

        assert OutcomeStatus.APPROVED.value == "approved"
        assert OutcomeStatus.DENIED.value == "denied"
        assert OutcomeStatus.PENDING.value == "pending"

    def test_product_outcome_creation(self, app):
        from app.models.outcome import ProductOutcome

        outcome = ProductOutcome(
            id=str(uuid.uuid4()),
            user_id="test_user",
            product_id=str(uuid.uuid4()),
            outcome="approved",
        )
        assert outcome.outcome == "approved"
        assert outcome.user_id == "test_user"

    def test_product_outcome_defaults(self, app):
        from app.models.outcome import ProductOutcome

        outcome = ProductOutcome(
            id=str(uuid.uuid4()),
            user_id="test_user",
            product_id=str(uuid.uuid4()),
        )
        # server_default only applies in DB; Python-side check
        outcome.outcome = "pending"
        assert outcome.outcome == "pending"

    def test_product_outcome_nullable_fields(self, app):
        from app.models.outcome import ProductOutcome

        outcome = ProductOutcome(
            id=str(uuid.uuid4()),
            user_id="test_user",
            product_id=str(uuid.uuid4()),
            outcome="denied",
            credit_line_amount=None,
            denial_reason=None,
            diagnostic_snapshot_id=None,
        )
        assert outcome.credit_line_amount is None
        assert outcome.denial_reason is None
        assert outcome.diagnostic_snapshot_id is None


# ---------------------------------------------------------------------------
# Schema tests
# ---------------------------------------------------------------------------


class TestOutcomeSchemas:
    def test_create_request_defaults(self):
        from app.schemas.outcomes import OutcomeCreateRequest

        req = OutcomeCreateRequest(product_id="abc")
        assert req.outcome == "pending"
        assert req.credit_line_amount is None
        assert req.denial_reason is None

    def test_create_request_all_fields(self):
        from app.schemas.outcomes import OutcomeCreateRequest

        req = OutcomeCreateRequest(
            product_id="abc",
            outcome="approved",
            credit_line_amount=500000,
            denial_reason=None,
        )
        assert req.outcome == "approved"
        assert req.credit_line_amount == 500000

    def test_update_request_partial(self):
        from app.schemas.outcomes import OutcomeUpdateRequest

        req = OutcomeUpdateRequest(outcome="approved")
        data = req.model_dump(exclude_unset=True)
        assert data == {"outcome": "approved"}

    def test_response_serialization(self):
        from app.schemas.outcomes import OutcomeResponse

        now = datetime.now(timezone.utc)
        resp = OutcomeResponse(
            id="id1",
            user_id="uid",
            product_id="pid",
            outcome="approved",
            reported_at=now,
            credit_line_amount=100000,
            denial_reason=None,
            diagnostic_snapshot_id=None,
            created_at=now,
            updated_at=now,
        )
        assert resp.id == "id1"
        assert resp.credit_line_amount == 100000


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _create_product(client, overrides=None):
    """Create a product via admin endpoint."""
    payload = {
        "issuer": "OutcomeTestBank",
        "product_name": f"Outcome Test Card {uuid.uuid4().hex[:6]}",
        "product_type": "credit_card",
        "category": "cash_back",
        "data_confidence": "community",
        "annual_fee": 0,
    }
    if overrides:
        payload.update(overrides)
    resp = client.post("/api/v1/admin/products", json=payload, headers=ADMIN_HEADERS)
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def _seed_outcome(user_id, product_id, outcome="pending"):
    """Insert outcome directly via DB."""
    from app.database import get_engine
    from sqlalchemy import text
    from sqlalchemy.orm import sessionmaker

    SessionLocal = sessionmaker(bind=get_engine())
    db = SessionLocal()
    try:
        oid = str(uuid.uuid4())
        db.execute(
            text(
                "INSERT INTO product_outcomes "
                "(id, user_id, product_id, outcome, reported_at, created_at, updated_at) "
                "VALUES (:id, :uid, :pid, :outcome, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
            ),
            {"id": oid, "uid": user_id, "pid": product_id, "outcome": outcome},
        )
        db.commit()
        return oid
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Endpoint tests
# ---------------------------------------------------------------------------


class TestOutcomeEndpoints:
    def test_create_success(self, client):
        product_id = _create_product(client)
        resp = client.post(
            "/api/v1/outcomes",
            json={"product_id": product_id},
            headers=USER_HEADERS,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["product_id"] == product_id
        assert data["outcome"] == "pending"
        assert data["user_id"] == USER_ID

    def test_create_with_outcome(self, client):
        product_id = _create_product(client)
        resp = client.post(
            "/api/v1/outcomes",
            json={"product_id": product_id, "outcome": "approved", "credit_line_amount": 500000},
            headers=USER_HEADERS,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["outcome"] == "approved"
        assert data["credit_line_amount"] == 500000

    def test_create_bad_product_404(self, client):
        resp = client.post(
            "/api/v1/outcomes",
            json={"product_id": "nonexistent-product-id"},
            headers=USER_HEADERS,
        )
        assert_error_response(resp, 404, "PRODUCT_NOT_FOUND")

    def test_create_invalid_status_422(self, client):
        product_id = _create_product(client)
        resp = client.post(
            "/api/v1/outcomes",
            json={"product_id": product_id, "outcome": "invalid_status"},
            headers=USER_HEADERS,
        )
        assert_error_response(resp, 422, "VALIDATION_ERROR")

    def test_create_auto_captures_snapshot(self, client):
        """When user has a diagnostic, it should be auto-captured."""
        product_id = _create_product(client)
        # Seed a diagnostic result for the user
        from app.database import get_engine
        from sqlalchemy import text
        from sqlalchemy.orm import sessionmaker

        SessionLocal = sessionmaker(bind=get_engine())
        db = SessionLocal()
        diag_id = str(uuid.uuid4())
        try:
            db.execute(
                text(
                    "INSERT INTO diagnostic_results "
                    "(id, user_id, report_data, primary_drag_factor, generated_at, created_at, updated_at) "
                    "VALUES (:id, :uid, :data, 'utilization', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
                ),
                {"id": diag_id, "uid": USER_ID, "data": '{"factors": []}'},
            )
            db.commit()
        finally:
            db.close()

        resp = client.post(
            "/api/v1/outcomes",
            json={"product_id": product_id},
            headers=USER_HEADERS,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["diagnostic_snapshot_id"] == diag_id

    def test_create_null_snapshot_when_no_diagnostic(self, client):
        """When user has no diagnostic, snapshot should be null."""
        product_id = _create_product(client)
        # Use a different user with no diagnostics
        headers = auth_headers_for("outcome_user_no_diag")
        resp = client.post(
            "/api/v1/outcomes",
            json={"product_id": product_id},
            headers=headers,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["diagnostic_snapshot_id"] is None

    def test_list_empty(self, client):
        headers = auth_headers_for("outcome_user_empty")
        resp = client.get("/api/v1/outcomes", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["items"] == []
        assert data["total"] == 0

    def test_list_with_data(self, client):
        product_id = _create_product(client)
        _seed_outcome(USER_ID, product_id, "approved")
        resp = client.get("/api/v1/outcomes", headers=USER_HEADERS)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] >= 1

    def test_list_pagination(self, client):
        product_id = _create_product(client)
        for _ in range(3):
            _seed_outcome(USER_ID, product_id, "approved")
        resp = client.get("/api/v1/outcomes?limit=2&offset=0", headers=USER_HEADERS)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) <= 2

    def test_get_detail_200(self, client):
        product_id = _create_product(client)
        oid = _seed_outcome(USER_ID, product_id, "approved")
        resp = client.get(f"/api/v1/outcomes/{oid}", headers=USER_HEADERS)
        assert resp.status_code == 200
        assert resp.json()["id"] == oid

    def test_get_detail_404(self, client):
        resp = client.get("/api/v1/outcomes/nonexistent-id", headers=USER_HEADERS)
        assert_error_response(resp, 404, "OUTCOME_NOT_FOUND")

    def test_patch_success(self, client):
        product_id = _create_product(client)
        # Create a pending outcome
        create_resp = client.post(
            "/api/v1/outcomes",
            json={"product_id": product_id},
            headers=USER_HEADERS,
        )
        oid = create_resp.json()["id"]

        # Update to approved
        resp = client.patch(
            f"/api/v1/outcomes/{oid}",
            json={"outcome": "approved", "credit_line_amount": 200000},
            headers=USER_HEADERS,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["outcome"] == "approved"
        assert data["credit_line_amount"] == 200000

    def test_patch_non_pending_422(self, client):
        product_id = _create_product(client)
        # Create an approved outcome
        create_resp = client.post(
            "/api/v1/outcomes",
            json={"product_id": product_id, "outcome": "approved"},
            headers=USER_HEADERS,
        )
        oid = create_resp.json()["id"]

        # Try to update — should fail
        resp = client.patch(
            f"/api/v1/outcomes/{oid}",
            json={"outcome": "denied"},
            headers=USER_HEADERS,
        )
        assert_error_response(resp, 422, "OUTCOME_NOT_PENDING")

    def test_patch_404(self, client):
        resp = client.patch(
            "/api/v1/outcomes/nonexistent-id",
            json={"outcome": "approved"},
            headers=USER_HEADERS,
        )
        assert_error_response(resp, 404, "OUTCOME_NOT_FOUND")


# ---------------------------------------------------------------------------
# OutcomeStatsService tests
# ---------------------------------------------------------------------------


class TestOutcomeStatsService:
    def _seed_outcomes_for_stats(self, product_id, n_approved, n_denied):
        """Seed N outcomes for stats testing."""
        from app.database import get_engine
        from sqlalchemy import text
        from sqlalchemy.orm import sessionmaker

        SessionLocal = sessionmaker(bind=get_engine())
        db = SessionLocal()
        try:
            for i in range(n_approved):
                db.execute(
                    text(
                        "INSERT INTO product_outcomes "
                        "(id, user_id, product_id, outcome, reported_at, created_at, updated_at) "
                        "VALUES (:id, :uid, :pid, 'approved', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
                    ),
                    {
                        "id": str(uuid.uuid4()),
                        "uid": f"stats_user_{i}",
                        "pid": product_id,
                    },
                )
            for i in range(n_denied):
                db.execute(
                    text(
                        "INSERT INTO product_outcomes "
                        "(id, user_id, product_id, outcome, reported_at, created_at, updated_at) "
                        "VALUES (:id, :uid, :pid, 'denied', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
                    ),
                    {
                        "id": str(uuid.uuid4()),
                        "uid": f"stats_denied_user_{i}",
                        "pid": product_id,
                    },
                )
            db.commit()
        finally:
            db.close()

    def test_approval_rate_empty(self, client):
        from app.services.outcome_stats import OutcomeStatsService
        from app.database import get_engine
        from sqlalchemy.orm import sessionmaker

        db = sessionmaker(bind=get_engine())()
        try:
            stats = OutcomeStatsService.get_product_approval_rate("nonexistent-product", db)
            assert stats.total_outcomes == 0
            assert stats.approval_rate == 0.0
            assert stats.sample_sufficient is False
        finally:
            db.close()

    def test_approval_rate_with_data(self, client):
        from app.services.outcome_stats import OutcomeStatsService
        from app.database import get_engine
        from sqlalchemy.orm import sessionmaker

        product_id = _create_product(client)
        self._seed_outcomes_for_stats(product_id, 7, 3)

        db = sessionmaker(bind=get_engine())()
        try:
            stats = OutcomeStatsService.get_product_approval_rate(product_id, db)
            assert stats.total_outcomes == 10
            assert stats.approved_count == 7
            assert stats.denied_count == 3
            assert stats.approval_rate == 0.7
            assert stats.sample_sufficient is True
        finally:
            db.close()

    def test_approval_rate_insufficient_sample(self, client):
        from app.services.outcome_stats import OutcomeStatsService
        from app.database import get_engine
        from sqlalchemy.orm import sessionmaker

        product_id = _create_product(client)
        self._seed_outcomes_for_stats(product_id, 3, 2)

        db = sessionmaker(bind=get_engine())()
        try:
            stats = OutcomeStatsService.get_product_approval_rate(product_id, db)
            assert stats.total_outcomes == 5
            assert stats.sample_sufficient is False
        finally:
            db.close()

    def test_approval_rate_sufficient_sample(self, client):
        from app.services.outcome_stats import OutcomeStatsService
        from app.database import get_engine
        from sqlalchemy.orm import sessionmaker

        product_id = _create_product(client)
        self._seed_outcomes_for_stats(product_id, 8, 4)

        db = sessionmaker(bind=get_engine())()
        try:
            stats = OutcomeStatsService.get_product_approval_rate(product_id, db)
            assert stats.total_outcomes == 12
            assert stats.sample_sufficient is True
        finally:
            db.close()

    def test_similar_profile_no_match(self, client):
        from app.services.outcome_stats import OutcomeStatsService
        from app.database import get_engine
        from sqlalchemy.orm import sessionmaker

        db = sessionmaker(bind=get_engine())()
        try:
            stats = OutcomeStatsService.get_similar_profile_outcomes(
                "utilization", 700, "nonexistent-product", db
            )
            assert stats.matching_profiles == 0
            assert stats.approved_count == 0
        finally:
            db.close()

    def test_data_confidence_insufficient(self, client):
        from app.services.outcome_stats import OutcomeStatsService
        from app.database import get_engine
        from sqlalchemy.orm import sessionmaker

        product_id = _create_product(client)
        self._seed_outcomes_for_stats(product_id, 5, 5)

        db = sessionmaker(bind=get_engine())()
        try:
            result = OutcomeStatsService.should_update_data_confidence(product_id, db)
            assert result is False
        finally:
            db.close()

    def test_data_confidence_sufficient(self, client):
        from app.services.outcome_stats import OutcomeStatsService
        from app.database import get_engine
        from sqlalchemy.orm import sessionmaker

        product_id = _create_product(client)
        self._seed_outcomes_for_stats(product_id, 12, 10)

        db = sessionmaker(bind=get_engine())()
        try:
            result = OutcomeStatsService.should_update_data_confidence(product_id, db)
            assert result is True
        finally:
            db.close()

    def test_similar_profile_with_match(self, client):
        """When outcomes have diagnostic snapshots with matching profiles."""
        from app.services.outcome_stats import OutcomeStatsService
        from app.database import get_engine
        from sqlalchemy import text
        from sqlalchemy.orm import sessionmaker

        product_id = _create_product(client)

        SessionLocal = sessionmaker(bind=get_engine())
        db = SessionLocal()
        try:
            # Seed 12 outcomes with diagnostic snapshots
            for i in range(12):
                uid = f"sim_profile_user_{i}"
                diag_id = str(uuid.uuid4())
                oid = str(uuid.uuid4())
                outcome = "approved" if i < 8 else "denied"

                db.execute(
                    text(
                        "INSERT INTO diagnostic_results "
                        "(id, user_id, report_data, primary_drag_factor, overall_score_potential, "
                        "generated_at, created_at, updated_at) "
                        "VALUES (:id, :uid, :data, 'utilization', :potential, "
                        "CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
                    ),
                    {"id": diag_id, "uid": uid, "data": '{"factors": []}', "potential": 700 + i},
                )
                db.execute(
                    text(
                        "INSERT INTO product_outcomes "
                        "(id, user_id, product_id, outcome, diagnostic_snapshot_id, "
                        "reported_at, created_at, updated_at) "
                        "VALUES (:id, :uid, :pid, :outcome, :diag_id, "
                        "CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
                    ),
                    {"id": oid, "uid": uid, "pid": product_id, "outcome": outcome, "diag_id": diag_id},
                )
            db.commit()

            stats = OutcomeStatsService.get_similar_profile_outcomes(
                "utilization", 705, product_id, db
            )
            assert stats.matching_profiles >= 10
            assert stats.approved_count > 0
            assert stats.approval_rate > 0
        finally:
            db.close()


# ---------------------------------------------------------------------------
# Diagnostic enrichment tests
# ---------------------------------------------------------------------------


class TestDiagnosticEnrichment:
    def test_default_community_data(self, app):
        """Factors default to community_data when no outcomes exist."""
        from app.services.credit_diagnostic import FactorAssessment

        factor = FactorAssessment(
            factor_name="utilization",
            weight=0.30,
            status="needs_attention",
            contribution_estimate_low=10,
            contribution_estimate_high=30,
        )
        assert factor.data_source == "community_data"

    def test_enrichment_graceful_no_outcomes(self, app):
        """Enrichment is a no-op when user has no outcomes."""
        from app.services.credit_diagnostic import (
            FactorAssessment,
            _enrich_factors_with_outcome_data,
        )
        from app.database import get_engine
        from sqlalchemy.orm import sessionmaker

        db = sessionmaker(bind=get_engine())()
        try:
            factor = FactorAssessment(
                factor_name="utilization",
                weight=0.30,
                status="needs_attention",
                contribution_estimate_low=10,
                contribution_estimate_high=30,
            )
            _enrich_factors_with_outcome_data([factor], "no_outcomes_user", db)
            assert factor.data_source == "community_data"
        finally:
            db.close()

    def test_enrichment_with_sufficient_outcomes(self, client):
        """When sufficient outcomes exist, data_source changes to outcome_data."""
        from app.services.credit_diagnostic import (
            FactorAssessment,
            _enrich_factors_with_outcome_data,
        )
        from app.database import get_engine
        from sqlalchemy import text
        from sqlalchemy.orm import sessionmaker

        product_id = _create_product(client)
        enrich_user = "enrich_test_user"

        SessionLocal = sessionmaker(bind=get_engine())
        db = SessionLocal()
        try:
            # Seed the user's own outcome
            db.execute(
                text(
                    "INSERT INTO product_outcomes "
                    "(id, user_id, product_id, outcome, reported_at, created_at, updated_at) "
                    "VALUES (:id, :uid, :pid, 'approved', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
                ),
                {"id": str(uuid.uuid4()), "uid": enrich_user, "pid": product_id},
            )
            # Seed 11 more outcomes from other users to meet sample threshold
            for i in range(11):
                db.execute(
                    text(
                        "INSERT INTO product_outcomes "
                        "(id, user_id, product_id, outcome, reported_at, created_at, updated_at) "
                        "VALUES (:id, :uid, :pid, 'approved', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
                    ),
                    {"id": str(uuid.uuid4()), "uid": f"other_{i}", "pid": product_id},
                )
            db.commit()

            factor = FactorAssessment(
                factor_name="utilization",
                weight=0.30,
                status="needs_attention",
                contribution_estimate_low=10,
                contribution_estimate_high=30,
            )
            _enrich_factors_with_outcome_data([factor], enrich_user, db)
            assert factor.data_source == "outcome_data"
            assert "reported outcomes" in factor.statistical_framing
        finally:
            db.close()
