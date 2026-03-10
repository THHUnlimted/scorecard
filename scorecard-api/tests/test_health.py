"""Tests for the /api/v1/health endpoint."""


def test_health_returns_200(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200


def test_health_contains_correlation_id(client):
    response = client.get("/api/v1/health")
    data = response.json()
    assert "correlation_id" in data
    assert len(data["correlation_id"]) > 0


def test_health_status_ok(client):
    response = client.get("/api/v1/health")
    data = response.json()
    assert data["status"] in ("healthy", "degraded")


def test_health_returns_version(client):
    response = client.get("/api/v1/health")
    data = response.json()
    assert data["version"] == "0.1.0"


def test_health_correlation_id_header(client):
    response = client.get("/api/v1/health")
    assert "X-Correlation-ID" in response.headers


def test_health_accepts_custom_correlation_id(client):
    custom_id = "test-correlation-123"
    response = client.get(
        "/api/v1/health",
        headers={"X-Correlation-ID": custom_id},
    )
    data = response.json()
    assert data["correlation_id"] == custom_id
    assert response.headers["X-Correlation-ID"] == custom_id


def test_health_returns_db_check(client):
    response = client.get("/api/v1/health")
    data = response.json()
    assert "db" in data
    assert isinstance(data["db"], bool)


def test_health_returns_redis_check(client):
    response = client.get("/api/v1/health")
    data = response.json()
    assert "redis" in data
    assert isinstance(data["redis"], bool)


def test_health_db_is_true(client):
    """SQLite is always available in the test env."""
    response = client.get("/api/v1/health")
    data = response.json()
    assert data["db"] is True
