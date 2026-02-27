"""Tests for credit score endpoints — /api/v1/scores."""

import pytest

from tests.conftest import auth_headers_for


class TestScoreEndpoints:
    """Tests for POST/GET/GET-latest /api/v1/scores."""

    def test_record_score(self, client):
        headers = auth_headers_for("user_score_create")
        resp = client.post(
            "/api/v1/scores",
            json={
                "bureau": "experian",
                "scoring_model": "fico_8",
                "score_value": 720,
                "source": "manual_entry",
            },
            headers=headers,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["bureau"] == "experian"
        assert data["scoring_model"] == "fico_8"
        assert data["score_value"] == 720
        assert data["user_id"] == "user_score_create"

    def test_list_scores(self, client):
        headers = auth_headers_for("user_score_list")
        for bureau in ["experian", "equifax"]:
            client.post(
                "/api/v1/scores",
                json={
                    "bureau": bureau,
                    "scoring_model": "fico_8",
                    "score_value": 700,
                    "source": "manual_entry",
                },
                headers=headers,
            )

        resp = client.get("/api/v1/scores", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 2

    def test_latest_scores(self, client):
        headers = auth_headers_for("user_score_latest")
        # Record multiple scores for same bureau/model
        client.post(
            "/api/v1/scores",
            json={
                "bureau": "experian",
                "scoring_model": "fico_8",
                "score_value": 680,
                "source": "manual_entry",
            },
            headers=headers,
        )
        client.post(
            "/api/v1/scores",
            json={
                "bureau": "experian",
                "scoring_model": "fico_8",
                "score_value": 710,
                "source": "manual_entry",
            },
            headers=headers,
        )
        # Different model
        client.post(
            "/api/v1/scores",
            json={
                "bureau": "equifax",
                "scoring_model": "vantage_3",
                "score_value": 695,
                "source": "manual_entry",
            },
            headers=headers,
        )

        resp = client.get("/api/v1/scores/latest", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        # Should get exactly 1 per (bureau, scoring_model) combination
        assert data["total"] == 2
        models = {s["scoring_model"] for s in data["scores"]}
        assert "fico_8" in models
        assert "vantage_3" in models

    def test_invalid_bureau(self, client):
        headers = auth_headers_for("user_score_invalid_bureau")
        resp = client.post(
            "/api/v1/scores",
            json={
                "bureau": "fake_bureau",
                "scoring_model": "fico_8",
                "score_value": 700,
                "source": "manual_entry",
            },
            headers=headers,
        )
        assert resp.status_code == 422

    def test_invalid_scoring_model(self, client):
        headers = auth_headers_for("user_score_invalid_model")
        resp = client.post(
            "/api/v1/scores",
            json={
                "bureau": "experian",
                "scoring_model": "fico_99",
                "score_value": 700,
                "source": "manual_entry",
            },
            headers=headers,
        )
        assert resp.status_code == 422

    def test_invalid_source(self, client):
        headers = auth_headers_for("user_score_invalid_source")
        resp = client.post(
            "/api/v1/scores",
            json={
                "bureau": "experian",
                "scoring_model": "fico_8",
                "score_value": 700,
                "source": "crystal_ball",
            },
            headers=headers,
        )
        assert resp.status_code == 422

    def test_score_value_range(self, client):
        headers = auth_headers_for("user_score_range")
        # Too low
        resp = client.post(
            "/api/v1/scores",
            json={
                "bureau": "experian",
                "scoring_model": "fico_8",
                "score_value": 100,
                "source": "manual_entry",
            },
            headers=headers,
        )
        assert resp.status_code == 422

        # Too high
        resp = client.post(
            "/api/v1/scores",
            json={
                "bureau": "experian",
                "scoring_model": "fico_8",
                "score_value": 900,
                "source": "manual_entry",
            },
            headers=headers,
        )
        assert resp.status_code == 422

    def test_auth_required(self, client):
        resp = client.get("/api/v1/scores")
        assert resp.status_code == 401

    def test_user_isolation(self, client):
        headers_a = auth_headers_for("score_iso_a")
        headers_b = auth_headers_for("score_iso_b")

        client.post(
            "/api/v1/scores",
            json={
                "bureau": "experian",
                "scoring_model": "fico_8",
                "score_value": 750,
                "source": "manual_entry",
            },
            headers=headers_a,
        )
        client.post(
            "/api/v1/scores",
            json={
                "bureau": "equifax",
                "scoring_model": "fico_8",
                "score_value": 680,
                "source": "manual_entry",
            },
            headers=headers_b,
        )

        resp_a = client.get("/api/v1/scores", headers=headers_a)
        resp_b = client.get("/api/v1/scores", headers=headers_b)

        assert resp_a.json()["total"] == 1
        assert resp_a.json()["scores"][0]["score_value"] == 750
        assert resp_b.json()["total"] == 1
        assert resp_b.json()["scores"][0]["score_value"] == 680
