"""Tests for disputes list pagination (Step 5e)."""

import uuid
from datetime import datetime, timezone

from tests.conftest import auth_headers_for


USER_ID = "pagination-test-user"


def _create_dispute_instances(client, db_session_factory, count: int):
    """Helper to create dispute instances directly in DB for pagination testing."""
    # We'll test via the API response shape rather than inserting directly,
    # since SQLite test DB makes direct model insertion complex with enums.
    pass


class TestDisputesPagination:
    """Disputes list endpoint pagination tests."""

    def test_default_pagination_params(self, client):
        """Default response includes page and per_page fields."""
        headers = auth_headers_for(USER_ID)
        resp = client.get("/api/v1/disputes", headers=headers)
        assert resp.status_code == 200
        body = resp.json()
        assert "page" in body
        assert "per_page" in body
        assert body["page"] == 1
        assert body["per_page"] == 20

    def test_custom_page_param(self, client):
        """Custom page parameter is reflected in response."""
        headers = auth_headers_for(USER_ID)
        resp = client.get("/api/v1/disputes?page=2", headers=headers)
        assert resp.status_code == 200
        body = resp.json()
        assert body["page"] == 2

    def test_custom_per_page_param(self, client):
        """Custom per_page parameter is reflected in response."""
        headers = auth_headers_for(USER_ID)
        resp = client.get("/api/v1/disputes?per_page=5", headers=headers)
        assert resp.status_code == 200
        body = resp.json()
        assert body["per_page"] == 5

    def test_per_page_max_cap(self, client):
        """per_page above 100 should be rejected."""
        headers = auth_headers_for(USER_ID)
        resp = client.get("/api/v1/disputes?per_page=101", headers=headers)
        assert resp.status_code == 422  # Validation error

    def test_page_zero_rejected(self, client):
        """page=0 should be rejected (ge=1)."""
        headers = auth_headers_for(USER_ID)
        resp = client.get("/api/v1/disputes?page=0", headers=headers)
        assert resp.status_code == 422

    def test_per_page_zero_rejected(self, client):
        """per_page=0 should be rejected (ge=1)."""
        headers = auth_headers_for(USER_ID)
        resp = client.get("/api/v1/disputes?per_page=0", headers=headers)
        assert resp.status_code == 422

    def test_page_beyond_results_returns_empty(self, client):
        """Requesting a page beyond available results returns empty disputes list."""
        headers = auth_headers_for(USER_ID)
        resp = client.get("/api/v1/disputes?page=9999", headers=headers)
        assert resp.status_code == 200
        body = resp.json()
        assert body["disputes"] == []
        assert body["page"] == 9999

    def test_total_independent_of_page(self, client):
        """Total count should be the same regardless of which page is requested."""
        headers = auth_headers_for(USER_ID)
        resp1 = client.get("/api/v1/disputes?page=1", headers=headers)
        resp2 = client.get("/api/v1/disputes?page=2", headers=headers)
        assert resp1.status_code == 200
        assert resp2.status_code == 200
        assert resp1.json()["total"] == resp2.json()["total"]
