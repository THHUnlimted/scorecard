"""Tests for rate limiting middleware (Step 5e)."""

import pytest
from unittest.mock import patch

from tests.conftest import auth_headers_for


@pytest.fixture(scope="module")
def rl_client():
    """Create a fresh app + client with rate limiting active.

    slowapi attaches limits via app.state.limiter, so we need the app
    created with the limiter registered (which create_app() does).
    """
    from app.main import create_app
    from app.middleware.auth import set_jwks_client
    from tests.conftest import MockJWKSClient
    from fastapi.testclient import TestClient
    from app.database import get_engine
    from app.models.base import Base

    application = create_app()
    set_jwks_client(MockJWKSClient())

    Base.metadata.drop_all(get_engine())
    Base.metadata.create_all(get_engine())

    with TestClient(application) as c:
        yield c


class TestRateLimiting:
    """Rate limiting middleware tests."""

    def test_health_check_exempt_from_rate_limit(self, rl_client):
        """Health check endpoint should not be rate limited."""
        # Hit health check many times — should never get 429
        for _ in range(70):
            resp = rl_client.get("/api/v1/health")
            assert resp.status_code != 429

    def test_rate_limit_returns_429_format(self, rl_client):
        """When rate limit is exceeded, response uses standard error format."""
        headers = auth_headers_for("rate-limit-test-user-format")
        # The default limit is 60/minute. Hit an endpoint 61 times.
        # Use a low-cost endpoint (user profile GET returns 404 but still counts).
        last_resp = None
        for i in range(65):
            last_resp = rl_client.get(
                "/api/v1/users/profile", headers=headers
            )
            if last_resp.status_code == 429:
                break

        # We should have hit the limit
        assert last_resp is not None
        assert last_resp.status_code == 429
        body = last_resp.json()
        assert body["error_code"] == "RATE_LIMIT_EXCEEDED"
        assert "message" in body

    def test_rate_limit_retry_after_header(self, rl_client):
        """429 response should include Retry-After header."""
        headers = auth_headers_for("rate-limit-test-user-retry")
        last_resp = None
        for i in range(65):
            last_resp = rl_client.get(
                "/api/v1/users/profile", headers=headers
            )
            if last_resp.status_code == 429:
                break

        assert last_resp is not None
        assert last_resp.status_code == 429
        # slowapi sets Retry-After header
        assert "Retry-After" in last_resp.headers or "retry-after" in last_resp.headers

    def test_ai_endpoint_has_stricter_limit(self, rl_client):
        """AI endpoints (simulation) should have 10/minute limit."""
        headers = auth_headers_for("rate-limit-ai-user")
        # Hit simulation estimate endpoint 11+ times with a valid body shape.
        # The endpoint may return errors (no user profile) but rate limit applies.
        last_resp = None
        for i in range(15):
            last_resp = rl_client.post(
                "/api/v1/simulation/estimate",
                headers=headers,
                json={
                    "action_type": "pay_down_balance",
                    "action_params": {"account_id": "fake", "amount": 100},
                },
            )
            if last_resp.status_code == 429:
                break

        assert last_resp is not None
        assert last_resp.status_code == 429, (
            f"Expected 429 after 15 requests to AI endpoint, got {last_resp.status_code}"
        )

    def test_different_users_have_separate_limits(self, rl_client):
        """Rate limits are per-user, not global."""
        headers_a = auth_headers_for("rate-limit-user-a")
        headers_b = auth_headers_for("rate-limit-user-b")

        # User A makes many requests
        for _ in range(50):
            rl_client.get("/api/v1/users/profile", headers=headers_a)

        # User B should still be fine
        resp = rl_client.get("/api/v1/users/profile", headers=headers_b)
        assert resp.status_code != 429
