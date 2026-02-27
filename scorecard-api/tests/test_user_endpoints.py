"""Tests for user profile endpoints — /api/v1/users."""

import pytest

from tests.conftest import auth_headers_for


class TestUserProfile:
    """Tests for POST/GET /api/v1/users/profile."""

    def test_create_profile(self, client):
        headers = auth_headers_for("user_profile_create")
        resp = client.post(
            "/api/v1/users/profile",
            json={
                "email": "test@example.com",
                "display_name": "Test User",
                "available_cash": 5000.0,
                "monthly_income": 6000.0,
            },
            headers=headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["user_id"] == "user_profile_create"
        assert data["display_name"] == "Test User"
        assert data["available_cash"] == 5000.0
        assert data["monthly_income"] == 6000.0
        assert "created_at" in data

    def test_get_profile(self, client):
        headers = auth_headers_for("user_profile_get")
        # Create first
        client.post(
            "/api/v1/users/profile",
            json={"display_name": "Getter"},
            headers=headers,
        )
        # Then get
        resp = client.get("/api/v1/users/profile", headers=headers)
        assert resp.status_code == 200
        assert resp.json()["display_name"] == "Getter"

    def test_get_profile_not_found(self, client):
        headers = auth_headers_for("user_profile_nonexistent")
        resp = client.get("/api/v1/users/profile", headers=headers)
        assert resp.status_code == 404
        assert resp.json()["error_code"] == "USER_NOT_FOUND"

    def test_upsert_profile(self, client):
        headers = auth_headers_for("user_profile_upsert")
        # Create
        client.post(
            "/api/v1/users/profile",
            json={"display_name": "Original"},
            headers=headers,
        )
        # Upsert (update)
        resp = client.post(
            "/api/v1/users/profile",
            json={"display_name": "Updated", "available_cash": 10000.0},
            headers=headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["display_name"] == "Updated"
        assert data["available_cash"] == 10000.0

    def test_auth_required(self, client):
        resp = client.get("/api/v1/users/profile")
        assert resp.status_code == 401

    def test_user_isolation(self, client):
        headers_a = auth_headers_for("user_iso_a")
        headers_b = auth_headers_for("user_iso_b")

        client.post(
            "/api/v1/users/profile",
            json={"display_name": "User A"},
            headers=headers_a,
        )
        client.post(
            "/api/v1/users/profile",
            json={"display_name": "User B"},
            headers=headers_b,
        )

        resp_a = client.get("/api/v1/users/profile", headers=headers_a)
        resp_b = client.get("/api/v1/users/profile", headers=headers_b)

        assert resp_a.json()["display_name"] == "User A"
        assert resp_b.json()["display_name"] == "User B"

    def test_preferences_jsonb(self, client):
        headers = auth_headers_for("user_prefs")
        resp = client.post(
            "/api/v1/users/profile",
            json={
                "display_name": "Prefs User",
                "preferences": {"theme": "dark", "notifications": True},
            },
            headers=headers,
        )
        assert resp.status_code == 200
        assert resp.json()["preferences"]["theme"] == "dark"
