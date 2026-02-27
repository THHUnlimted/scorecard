"""Tests for credit account endpoints — /api/v1/accounts."""

import pytest

from tests.conftest import auth_headers_for


class TestAccountEndpoints:
    """Tests for POST/GET/PUT /api/v1/accounts."""

    def test_create_account(self, client):
        headers = auth_headers_for("user_acct_create")
        resp = client.post(
            "/api/v1/accounts",
            json={
                "creditor_name": "Chase",
                "account_type": "credit_card",
                "current_balance": 2500.0,
                "credit_limit": 10000.0,
                "payment_status": "current",
            },
            headers=headers,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["creditor_name"] == "Chase"
        assert data["account_type"] == "credit_card"
        assert data["current_balance"] == 2500.0
        assert data["user_id"] == "user_acct_create"
        assert "id" in data

    def test_list_accounts(self, client):
        headers = auth_headers_for("user_acct_list_unique")
        # Create two accounts
        client.post(
            "/api/v1/accounts",
            json={"creditor_name": "Chase", "account_type": "credit_card"},
            headers=headers,
        )
        client.post(
            "/api/v1/accounts",
            json={"creditor_name": "Ford", "account_type": "auto_loan"},
            headers=headers,
        )

        resp = client.get("/api/v1/accounts", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] >= 2
        creditor_names = [a["creditor_name"] for a in data["accounts"]]
        assert "Chase" in creditor_names
        assert "Ford" in creditor_names

    def test_update_account(self, client):
        headers = auth_headers_for("user_acct_update")
        # Create
        create_resp = client.post(
            "/api/v1/accounts",
            json={
                "creditor_name": "Citi",
                "account_type": "credit_card",
                "current_balance": 3000.0,
            },
            headers=headers,
        )
        account_id = create_resp.json()["id"]

        # Update
        resp = client.put(
            f"/api/v1/accounts/{account_id}",
            json={"current_balance": 1500.0, "payment_status": "current"},
            headers=headers,
        )
        assert resp.status_code == 200
        assert resp.json()["current_balance"] == 1500.0

    def test_update_nonexistent_account(self, client):
        headers = auth_headers_for("user_acct_update_404")
        resp = client.put(
            "/api/v1/accounts/nonexistent-id",
            json={"current_balance": 100},
            headers=headers,
        )
        assert resp.status_code == 404

    def test_invalid_account_type(self, client):
        headers = auth_headers_for("user_acct_invalid_type")
        resp = client.post(
            "/api/v1/accounts",
            json={"creditor_name": "Test", "account_type": "rocket_ship"},
            headers=headers,
        )
        assert resp.status_code == 422

    def test_invalid_payment_status(self, client):
        headers = auth_headers_for("user_acct_invalid_status")
        resp = client.post(
            "/api/v1/accounts",
            json={
                "creditor_name": "Test",
                "account_type": "credit_card",
                "payment_status": "super_late",
            },
            headers=headers,
        )
        assert resp.status_code == 422

    def test_auth_required(self, client):
        resp = client.get("/api/v1/accounts")
        assert resp.status_code == 401

    def test_user_isolation(self, client):
        headers_a = auth_headers_for("acct_iso_a")
        headers_b = auth_headers_for("acct_iso_b")

        client.post(
            "/api/v1/accounts",
            json={"creditor_name": "Bank A", "account_type": "credit_card"},
            headers=headers_a,
        )
        client.post(
            "/api/v1/accounts",
            json={"creditor_name": "Bank B", "account_type": "auto_loan"},
            headers=headers_b,
        )

        resp_a = client.get("/api/v1/accounts", headers=headers_a)
        resp_b = client.get("/api/v1/accounts", headers=headers_b)

        names_a = [a["creditor_name"] for a in resp_a.json()["accounts"]]
        names_b = [a["creditor_name"] for a in resp_b.json()["accounts"]]

        assert "Bank A" in names_a
        assert "Bank B" not in names_a
        assert "Bank B" in names_b
        assert "Bank A" not in names_b

    def test_account_with_dates(self, client):
        headers = auth_headers_for("user_acct_dates")
        resp = client.post(
            "/api/v1/accounts",
            json={
                "creditor_name": "Wells Fargo",
                "account_type": "mortgage",
                "date_opened": "2020-06-15",
                "current_balance": 250000.0,
                "credit_limit": 300000.0,
            },
            headers=headers,
        )
        assert resp.status_code == 201
        assert resp.json()["date_opened"] == "2020-06-15"

    def test_account_number_last4(self, client):
        headers = auth_headers_for("user_acct_last4")
        resp = client.post(
            "/api/v1/accounts",
            json={
                "creditor_name": "Amex",
                "account_type": "credit_card",
                "account_number_last4": "4567",
            },
            headers=headers,
        )
        assert resp.status_code == 201
        # Encrypted at rest but returned decrypted in response
        assert resp.json()["account_number_last4"] == "4567"

    def test_late_payment_counts(self, client):
        headers = auth_headers_for("user_acct_lates")
        resp = client.post(
            "/api/v1/accounts",
            json={
                "creditor_name": "Discover",
                "account_type": "credit_card",
                "late_payments_30": 2,
                "late_payments_60": 1,
                "late_payments_90": 0,
            },
            headers=headers,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["late_payments_30"] == 2
        assert data["late_payments_60"] == 1
        assert data["late_payments_90"] == 0
