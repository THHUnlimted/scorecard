"""Tests for structured error responses."""

from tests.conftest import auth_headers_for


def test_404_returns_structured_error(client):
    response = client.get(
        "/api/v1/nonexistent",
        headers=auth_headers_for("error-test-user"),
    )
    assert response.status_code == 404
    data = response.json()
    assert data["error_code"] == "HTTP_404"
    assert "correlation_id" in data
    assert "message" in data


def test_405_returns_structured_error(client):
    """Trigger a 405 by sending POST to the health endpoint (public path)."""
    response = client.post("/api/v1/health")
    assert response.status_code == 405
    data = response.json()
    assert "error_code" in data
    assert "correlation_id" in data
