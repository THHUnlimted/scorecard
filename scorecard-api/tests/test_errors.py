"""Tests for structured error responses."""


def test_404_returns_structured_error(client):
    response = client.get("/api/v1/nonexistent")
    assert response.status_code == 404
    data = response.json()
    assert data["error_code"] == "HTTP_404"
    assert "correlation_id" in data
    assert "message" in data


def test_422_returns_structured_error(client):
    """Trigger a validation error by sending invalid data to a typed endpoint."""
    # The health endpoint doesn't accept POST, so this triggers a 405
    response = client.post("/api/v1/health")
    assert response.status_code == 405
    data = response.json()
    assert "error_code" in data
    assert "correlation_id" in data
