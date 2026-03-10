"""Tests for security headers middleware (Step 5e)."""

from tests.conftest import auth_headers_for


class TestSecurityHeaders:
    """Security headers should be present on all responses."""

    def test_hsts_header_on_health(self, client):
        """HSTS header present on health check response."""
        resp = client.get("/api/v1/health")
        assert resp.headers.get("Strict-Transport-Security") == "max-age=31536000; includeSubDomains"

    def test_x_content_type_options_header(self, client):
        """X-Content-Type-Options: nosniff present."""
        resp = client.get("/api/v1/health")
        assert resp.headers.get("X-Content-Type-Options") == "nosniff"

    def test_x_frame_options_header(self, client):
        """X-Frame-Options: DENY present."""
        resp = client.get("/api/v1/health")
        assert resp.headers.get("X-Frame-Options") == "DENY"

    def test_security_headers_on_authenticated_endpoint(self, client):
        """Security headers present on authenticated endpoints too."""
        headers = auth_headers_for("security-headers-user")
        resp = client.get("/api/v1/users/profile", headers=headers)
        assert resp.headers.get("Strict-Transport-Security") == "max-age=31536000; includeSubDomains"
        assert resp.headers.get("X-Content-Type-Options") == "nosniff"
        assert resp.headers.get("X-Frame-Options") == "DENY"

    def test_security_headers_on_404_response(self, client):
        """Security headers present on 404 responses for authenticated users."""
        headers = auth_headers_for("security-headers-404-user")
        resp = client.get("/api/v1/letters/00000000-0000-0000-0000-000000000000", headers=headers)
        assert resp.status_code == 404
        assert resp.headers.get("X-Content-Type-Options") == "nosniff"
        assert resp.headers.get("X-Frame-Options") == "DENY"

    def test_security_headers_on_401_response(self, client):
        """Security headers present on 401 responses (no auth header)."""
        resp = client.get("/api/v1/users/profile")
        assert resp.status_code == 401
        assert resp.headers.get("Strict-Transport-Security") == "max-age=31536000; includeSubDomains"
        assert resp.headers.get("X-Content-Type-Options") == "nosniff"
        assert resp.headers.get("X-Frame-Options") == "DENY"
