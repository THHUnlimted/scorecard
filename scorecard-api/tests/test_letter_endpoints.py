"""Tests for letter API endpoints.

Tests the /api/v1/letters/* routes including compliance validation,
compliance_status gating, and structured error responses.

Uses the session-scoped client from conftest.py (env vars already set).
All endpoints require JWT auth via middleware.
"""

import pytest
from fastapi.testclient import TestClient

from tests.conftest import auth_headers_for

_AUTH = auth_headers_for("letter-test-user")


def _valid_draft(compliance_status: str = "unvalidated") -> dict:
    return {
        "letter_type": "bureau_dispute",
        "subject_line": "Dispute of inaccurate account reporting",
        "sections": [
            {
                "section_name": "introduction",
                "content": "I am writing to dispute an inaccuracy on my credit report. "
                "This error may be affecting my credit profile.",
            },
            {
                "section_name": "legal_basis",
                "content": "Under FCRA Section 611, you are required to investigate "
                "this dispute within 30 days of receipt.",
            },
        ],
        "recipient_info": {
            "name": "Experian",
            "department": "Consumer Disputes",
            "address": "P.O. Box 4500, Allen, TX 75013",
        },
        "legal_citations": ["FCRA Section 611"],
        "summary": "Request to investigate inaccurate account reporting",
        "compliance_status": compliance_status,
    }


def _noncompliant_draft() -> dict:
    return {
        "letter_type": "bureau_dispute",
        "subject_line": "Guaranteed Credit Repair",
        "sections": [
            {
                "section_name": "introduction",
                "content": "We guarantee this will fix your credit.",
            },
            {"section_name": "closing", "content": "Thank you."},
        ],
        "recipient_info": {"name": "Experian"},
        "legal_citations": [],
        "summary": "Credit repair guaranteed results",
        "compliance_status": "unvalidated",
    }


# ------------------------------------------------------------------
# POST /api/v1/letters/validate
# ------------------------------------------------------------------


class TestValidateEndpoint:
    def test_compliant_draft_returns_passed(self, client: TestClient):
        resp = client.post(
            "/api/v1/letters/validate",
            json={
                "draft": _valid_draft(),
                "correlation_id": "test-001",
            },
            headers=_AUTH,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["draft"]["compliance_status"] == "passed"
        assert data["compliance_result"]["passed"] is True
        assert data["compliance_result"]["violations"] == []
        assert data["correlation_id"] == "test-001"

    def test_noncompliant_draft_returns_failed(self, client: TestClient):
        resp = client.post(
            "/api/v1/letters/validate",
            json={
                "draft": _noncompliant_draft(),
                "correlation_id": "test-002",
            },
            headers=_AUTH,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["draft"]["compliance_status"] == "failed"
        assert data["compliance_result"]["passed"] is False
        assert len(data["compliance_result"]["violations"]) > 0

    def test_validate_includes_correlation_id(self, client: TestClient):
        resp = client.post(
            "/api/v1/letters/validate",
            json={
                "draft": _valid_draft(),
                "correlation_id": "corr-abc-123",
            },
            headers=_AUTH,
        )
        assert resp.json()["correlation_id"] == "corr-abc-123"

    def test_validate_missing_draft_returns_422(self, client: TestClient):
        resp = client.post(
            "/api/v1/letters/validate",
            json={"correlation_id": "test"},
            headers=_AUTH,
        )
        assert resp.status_code == 422


# ------------------------------------------------------------------
# POST /api/v1/letters/render — compliance gating
# ------------------------------------------------------------------


class TestRenderEndpointGating:
    def test_render_rejects_unvalidated_draft(self, client: TestClient):
        resp = client.post(
            "/api/v1/letters/render",
            json={
                "instance_id": "00000000-0000-0000-0000-000000000001",
                "draft": _valid_draft("unvalidated"),
                "request_context": {
                    "letter_type": "bureau_dispute",
                    "bureau": "experian",
                    "creditor_name": "Chase",
                    "error_type": "balance",
                    "error_description": "Wrong balance",
                    "user_name": "Jane Doe",
                    "correlation_id": "test-003",
                },
                "correlation_id": "test-003",
            },
            headers=_AUTH,
        )
        assert resp.status_code == 422
        data = resp.json()
        assert data["error_code"] == "COMPLIANCE_NOT_PASSED"

    def test_render_rejects_failed_draft(self, client: TestClient):
        resp = client.post(
            "/api/v1/letters/render",
            json={
                "instance_id": "00000000-0000-0000-0000-000000000001",
                "draft": _valid_draft("failed"),
                "request_context": {
                    "letter_type": "bureau_dispute",
                    "bureau": "experian",
                    "creditor_name": "Chase",
                    "error_type": "balance",
                    "error_description": "Wrong balance",
                    "user_name": "Jane Doe",
                    "correlation_id": "test-004",
                },
                "correlation_id": "test-004",
            },
            headers=_AUTH,
        )
        assert resp.status_code == 422
        data = resp.json()
        assert data["error_code"] == "COMPLIANCE_NOT_PASSED"

    def test_render_includes_correlation_id_in_error(
        self, client: TestClient
    ):
        resp = client.post(
            "/api/v1/letters/render",
            headers={**_AUTH, "X-Correlation-ID": "test-005"},
            json={
                "instance_id": "00000000-0000-0000-0000-000000000001",
                "draft": _valid_draft("unvalidated"),
                "request_context": {
                    "letter_type": "bureau_dispute",
                    "bureau": "experian",
                    "creditor_name": "Chase",
                    "error_type": "balance",
                    "error_description": "Wrong",
                    "user_name": "Jane",
                    "correlation_id": "test-005",
                },
                "correlation_id": "test-005",
            },
        )
        assert resp.json()["correlation_id"] == "test-005"


# ------------------------------------------------------------------
# GET /api/v1/letters/{letter_id} — compliance content gating
# ------------------------------------------------------------------


class TestGetLetterGating:
    def test_nonexistent_letter_returns_404(self, client: TestClient):
        resp = client.get(
            "/api/v1/letters/00000000-0000-0000-0000-000000000099",
            headers=_AUTH,
        )
        assert resp.status_code == 404
        data = resp.json()
        assert data["error_code"] == "LETTER_NOT_FOUND"


# ------------------------------------------------------------------
# GET /api/v1/instances/{instance_id}/letters — version list
# ------------------------------------------------------------------


class TestVersionListEndpoint:
    def test_empty_instance_returns_empty_list(self, client: TestClient):
        resp = client.get(
            "/api/v1/instances/00000000-0000-0000-0000-000000000001/letters",
            headers=_AUTH,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["letters"] == []
        assert data["instance_id"] == "00000000-0000-0000-0000-000000000001"


# ------------------------------------------------------------------
# POST /api/v1/letters/{letter_id}/export-pdf — compliance gating
# ------------------------------------------------------------------


class TestExportPdfGating:
    def test_nonexistent_letter_returns_404(self, client: TestClient):
        resp = client.post(
            "/api/v1/letters/00000000-0000-0000-0000-000000000099/export-pdf",
            json={"correlation_id": "test-006"},
            headers=_AUTH,
        )
        assert resp.status_code == 404
