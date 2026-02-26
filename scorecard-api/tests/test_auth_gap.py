"""Auth verification tests — confirms JWT middleware rejects unauthenticated requests.

Previously marked xfail because Clerk JWT verification was not implemented.
Now that JWTAuthMiddleware is in place (Step 3a), these tests pass —
unauthenticated requests receive 401 as expected.
"""

from fastapi.testclient import TestClient


class TestAuthVerification:
    """Verify that requests without valid JWT are rejected."""

    def test_disputes_list_rejects_unauthenticated(self, client: TestClient, app):
        """GET /api/v1/disputes without Authorization header must return 401."""
        resp = client.get("/api/v1/disputes")
        assert resp.status_code == 401, (
            f"Expected 401 for missing JWT, got {resp.status_code}."
        )
        data = resp.json()
        assert data["error_code"] == "UNAUTHORIZED"
        assert "correlation_id" in data

    def test_gaps_list_rejects_unauthenticated(self, client: TestClient, app):
        """GET /api/v1/gaps without Authorization header must return 401."""
        resp = client.get("/api/v1/gaps")
        assert resp.status_code == 401, (
            f"Expected 401 for missing JWT, got {resp.status_code}."
        )
        data = resp.json()
        assert data["error_code"] == "UNAUTHORIZED"
