"""JWT middleware tests — validates authentication behaviour.

Covers:
- Valid JWT accepted (200)
- Expired JWT rejected (401)
- Missing Authorization header (401)
- Malformed token (401)
- Public paths exempt from auth
- Wrong signing key rejected (401)
"""

import time

import jwt as pyjwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from tests.conftest import (
    _TEST_PRIVATE_KEY,
    auth_headers_for,
    create_test_token,
)


class TestValidJWT:
    """Verify that a valid JWT grants access."""

    def test_valid_token_accepted_on_disputes(self, client: TestClient, app):
        resp = client.get(
            "/api/v1/disputes",
            headers=auth_headers_for("jwt-test-user"),
        )
        assert resp.status_code == 200

    def test_valid_token_accepted_on_gaps(self, client: TestClient, app):
        resp = client.get(
            "/api/v1/gaps",
            headers=auth_headers_for("jwt-test-user"),
        )
        assert resp.status_code == 200

    def test_user_id_extracted_from_sub_claim(self, client: TestClient, app):
        """The sub claim becomes the user_id in request.state."""
        resp = client.get(
            "/api/v1/disputes",
            headers=auth_headers_for("specific-user-id-123"),
        )
        assert resp.status_code == 200
        # Empty disputes list for this user proves the sub was extracted
        data = resp.json()
        assert data["total"] == 0


class TestExpiredJWT:
    """Verify that an expired JWT is rejected."""

    def test_expired_token_returns_401(self, client: TestClient, app):
        token = create_test_token("jwt-test-user", expired=True)
        resp = client.get(
            "/api/v1/disputes",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 401
        data = resp.json()
        assert data["error_code"] == "UNAUTHORIZED"
        assert "expired" in data["message"].lower()

    def test_expired_token_includes_correlation_id(self, client: TestClient, app):
        token = create_test_token("jwt-test-user", expired=True)
        resp = client.get(
            "/api/v1/disputes",
            headers={"Authorization": f"Bearer {token}"},
        )
        data = resp.json()
        assert "correlation_id" in data


class TestMissingAuth:
    """Verify that missing Authorization header is rejected."""

    def test_no_auth_header_returns_401(self, client: TestClient, app):
        resp = client.get("/api/v1/disputes")
        assert resp.status_code == 401
        data = resp.json()
        assert data["error_code"] == "UNAUTHORIZED"

    def test_empty_auth_header_returns_401(self, client: TestClient, app):
        resp = client.get(
            "/api/v1/disputes",
            headers={"Authorization": ""},
        )
        assert resp.status_code == 401

    def test_non_bearer_scheme_returns_401(self, client: TestClient, app):
        resp = client.get(
            "/api/v1/disputes",
            headers={"Authorization": "Basic dXNlcjpwYXNz"},
        )
        assert resp.status_code == 401


class TestMalformedToken:
    """Verify that malformed tokens are rejected."""

    def test_garbage_token_returns_401(self, client: TestClient, app):
        resp = client.get(
            "/api/v1/disputes",
            headers={"Authorization": "Bearer not-a-real-jwt"},
        )
        assert resp.status_code == 401
        data = resp.json()
        assert data["error_code"] == "UNAUTHORIZED"

    def test_truncated_jwt_returns_401(self, client: TestClient, app):
        token = create_test_token("jwt-test-user")
        truncated = token[:20]
        resp = client.get(
            "/api/v1/disputes",
            headers={"Authorization": f"Bearer {truncated}"},
        )
        assert resp.status_code == 401

    def test_wrong_signing_key_returns_401(self, client: TestClient, app):
        """Token signed with a different RSA key must be rejected."""
        wrong_key = rsa.generate_private_key(
            public_exponent=65537, key_size=2048
        )
        now = int(time.time())
        token = pyjwt.encode(
            {"sub": "attacker", "iss": "https://test.clerk.accounts.dev",
             "iat": now, "exp": now + 3600},
            wrong_key,
            algorithm="RS256",
            headers={"kid": "wrong-key-id"},
        )
        resp = client.get(
            "/api/v1/disputes",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 401


class TestPublicPaths:
    """Verify that public paths do not require auth."""

    def test_health_no_auth_required(self, client: TestClient, app):
        resp = client.get("/api/v1/health")
        assert resp.status_code == 200

    def test_docs_no_auth_required(self, client: TestClient):
        resp = client.get("/api/v1/docs")
        # docs endpoint returns 200 (HTML page)
        assert resp.status_code == 200

    def test_openapi_no_auth_required(self, client: TestClient):
        resp = client.get("/api/v1/openapi.json")
        assert resp.status_code == 200


class TestStructuredErrorFormat:
    """Verify 401 responses follow the standard error format."""

    def test_401_has_error_code(self, client: TestClient, app):
        resp = client.get("/api/v1/disputes")
        data = resp.json()
        assert "error_code" in data
        assert data["error_code"] == "UNAUTHORIZED"

    def test_401_has_message(self, client: TestClient, app):
        resp = client.get("/api/v1/disputes")
        data = resp.json()
        assert "message" in data
        assert len(data["message"]) > 0

    def test_401_has_correlation_id(self, client: TestClient, app):
        resp = client.get("/api/v1/disputes")
        data = resp.json()
        assert "correlation_id" in data
