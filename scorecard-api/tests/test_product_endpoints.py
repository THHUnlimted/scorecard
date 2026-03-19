"""Tests for product catalog endpoints (Step 4a).

Covers public list/detail endpoints, admin CRUD, seed import,
and the Product model + enums.
"""

import pytest

from tests.conftest import auth_headers_for
from tests.helpers import assert_error_response

# Admin user IDs configured in conftest.py: admin_user_1, admin_user_2
ADMIN_HEADERS = auth_headers_for("admin_user_1")
USER_HEADERS = auth_headers_for("regular_user_1")


def _create_product(client, overrides=None, headers=None):
    """Helper to create a product via admin endpoint."""
    payload = {
        "issuer": "TestBank",
        "product_name": "Test Card",
        "product_type": "credit_card",
        "category": "cash_back",
        "data_confidence": "community",
        "annual_fee": 0,
    }
    if overrides:
        payload.update(overrides)
    return client.post(
        "/api/v1/admin/products",
        json=payload,
        headers=headers or ADMIN_HEADERS,
    )


# ---------------------------------------------------------------------------
# Public endpoints
# ---------------------------------------------------------------------------


class TestProductPublicEndpoints:
    """Tests for GET /api/v1/products and GET /api/v1/products/{id}."""

    def test_list_empty(self, client):
        resp = client.get("/api/v1/products", headers=USER_HEADERS)
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data["products"], list)
        assert isinstance(data["total"], int)

    def test_list_with_data(self, client):
        # Create a product as admin
        _create_product(client)
        resp = client.get("/api/v1/products", headers=USER_HEADERS)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] >= 1
        assert len(data["products"]) >= 1

    def test_list_filter_by_issuer(self, client):
        _create_product(client, {"issuer": "FilterBank", "product_name": "Filter Card"})
        resp = client.get("/api/v1/products?issuer=FilterBank", headers=USER_HEADERS)
        assert resp.status_code == 200
        data = resp.json()
        assert all(p["issuer"] == "FilterBank" for p in data["products"])

    def test_list_filter_by_category(self, client):
        _create_product(client, {"issuer": "CatBank", "product_name": "Travel Card", "category": "travel"})
        resp = client.get("/api/v1/products?category=travel", headers=USER_HEADERS)
        assert resp.status_code == 200
        data = resp.json()
        assert all(p["category"] == "travel" for p in data["products"])

    def test_list_filter_by_product_type(self, client):
        _create_product(client, {"issuer": "TypeBank", "product_name": "Secured Card", "product_type": "secured_card"})
        resp = client.get("/api/v1/products?product_type=secured_card", headers=USER_HEADERS)
        assert resp.status_code == 200
        data = resp.json()
        assert all(p["product_type"] == "secured_card" for p in data["products"])

    def test_list_filter_by_min_score(self, client):
        _create_product(client, {"issuer": "ScoreBank", "product_name": "High Card", "min_fico_score": 750})
        _create_product(client, {"issuer": "ScoreBank", "product_name": "Low Card", "min_fico_score": 600})
        resp = client.get("/api/v1/products?min_score=650", headers=USER_HEADERS)
        assert resp.status_code == 200
        data = resp.json()
        # Should include products with min_fico_score <= 650 or NULL
        for p in data["products"]:
            assert p["min_fico_score"] is None or p["min_fico_score"] <= 650

    def test_list_pagination(self, client):
        resp = client.get("/api/v1/products?limit=2&offset=0", headers=USER_HEADERS)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["products"]) <= 2

    def test_list_excludes_inactive(self, client):
        create_resp = _create_product(client, {"issuer": "InactiveBank", "product_name": "Dead Card"})
        product_id = create_resp.json()["id"]
        # Soft-delete it
        client.delete(f"/api/v1/admin/products/{product_id}", headers=ADMIN_HEADERS)
        # Should not appear in public list
        resp = client.get("/api/v1/products?issuer=InactiveBank", headers=USER_HEADERS)
        assert resp.status_code == 200
        ids = [p["id"] for p in resp.json()["products"]]
        assert product_id not in ids

    def test_list_no_affiliate_data(self, client):
        _create_product(client, {
            "issuer": "AffBank",
            "product_name": "Aff Card",
            "affiliate_url": "https://example.com/aff",
            "affiliate_commission_cents": 5000,
        })
        resp = client.get("/api/v1/products?issuer=AffBank", headers=USER_HEADERS)
        assert resp.status_code == 200
        for p in resp.json()["products"]:
            assert "affiliate_url" not in p
            assert "affiliate_commission_cents" not in p

    def test_get_detail_happy_path(self, client):
        create_resp = _create_product(client, {"issuer": "DetailBank", "product_name": "Detail Card"})
        product_id = create_resp.json()["id"]
        resp = client.get(f"/api/v1/products/{product_id}", headers=USER_HEADERS)
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == product_id
        assert data["issuer"] == "DetailBank"

    def test_get_detail_not_found(self, client):
        resp = client.get("/api/v1/products/nonexistent-id", headers=USER_HEADERS)
        assert_error_response(resp, 404, "PRODUCT_NOT_FOUND")

    def test_get_detail_inactive_returns_404(self, client):
        create_resp = _create_product(client, {"issuer": "InactiveDetail", "product_name": "Gone Card"})
        product_id = create_resp.json()["id"]
        client.delete(f"/api/v1/admin/products/{product_id}", headers=ADMIN_HEADERS)
        resp = client.get(f"/api/v1/products/{product_id}", headers=USER_HEADERS)
        assert_error_response(resp, 404, "PRODUCT_NOT_FOUND")

    def test_get_detail_no_affiliate_data(self, client):
        create_resp = _create_product(client, {
            "issuer": "AffDetailBank",
            "product_name": "AffDetail Card",
            "affiliate_url": "https://example.com/aff2",
            "affiliate_commission_cents": 3000,
        })
        product_id = create_resp.json()["id"]
        resp = client.get(f"/api/v1/products/{product_id}", headers=USER_HEADERS)
        assert resp.status_code == 200
        data = resp.json()
        assert "affiliate_url" not in data
        assert "affiliate_commission_cents" not in data

    def test_requires_auth(self, client):
        resp = client.get("/api/v1/products")
        assert resp.status_code == 401


# ---------------------------------------------------------------------------
# Admin endpoints
# ---------------------------------------------------------------------------


class TestProductAdminEndpoints:
    """Tests for POST/PUT/DELETE /api/v1/admin/products."""

    def test_create_happy_path(self, client):
        resp = _create_product(client, {"issuer": "AdminCreate", "product_name": "Admin Card"})
        assert resp.status_code == 201
        data = resp.json()
        assert data["issuer"] == "AdminCreate"
        assert data["product_name"] == "Admin Card"
        assert data["product_type"] == "credit_card"
        assert "id" in data

    def test_create_minimal(self, client):
        """Create with only required fields."""
        resp = client.post(
            "/api/v1/admin/products",
            json={
                "issuer": "MinimalBank",
                "product_name": "Minimal Card",
                "product_type": "credit_card",
                "category": "cash_back",
                "data_confidence": "estimated",
            },
            headers=ADMIN_HEADERS,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["annual_fee"] == 0
        assert data["min_fico_score"] is None

    def test_create_with_affiliate_data(self, client):
        resp = _create_product(client, {
            "issuer": "AffCreate",
            "product_name": "AffCreate Card",
            "affiliate_url": "https://example.com/aff-create",
            "affiliate_commission_cents": 7500,
        })
        assert resp.status_code == 201
        data = resp.json()
        # Admin response includes affiliate fields
        assert data["affiliate_url"] == "https://example.com/aff-create"
        assert data["affiliate_commission_cents"] == 7500

    def test_create_invalid_product_type(self, client):
        resp = _create_product(client, {
            "issuer": "BadType",
            "product_name": "BadType Card",
            "product_type": "invalid_type",
        })
        assert_error_response(resp, 422, "VALIDATION_ERROR")

    def test_create_invalid_category(self, client):
        resp = _create_product(client, {
            "issuer": "BadCat",
            "product_name": "BadCat Card",
            "category": "invalid_cat",
        })
        assert_error_response(resp, 422, "VALIDATION_ERROR")

    def test_create_invalid_data_confidence(self, client):
        resp = _create_product(client, {
            "issuer": "BadConf",
            "product_name": "BadConf Card",
            "data_confidence": "invalid_conf",
        })
        assert_error_response(resp, 422, "VALIDATION_ERROR")

    def test_create_invalid_scoring_model(self, client):
        resp = _create_product(client, {
            "issuer": "BadModel",
            "product_name": "BadModel Card",
            "preferred_scoring_model": "invalid_model",
        })
        assert_error_response(resp, 422, "VALIDATION_ERROR")

    def test_create_invalid_bureau(self, client):
        resp = _create_product(client, {
            "issuer": "BadBureau",
            "product_name": "BadBureau Card",
            "preferred_bureau": "invalid_bureau",
        })
        assert_error_response(resp, 422, "VALIDATION_ERROR")

    def test_create_non_admin_forbidden(self, client):
        resp = _create_product(client, {
            "issuer": "Forbidden",
            "product_name": "Forbidden Card",
        }, headers=USER_HEADERS)
        assert_error_response(resp, 403, "FORBIDDEN")

    def test_create_duplicate_returns_409(self, client):
        _create_product(client, {"issuer": "DupBank", "product_name": "Dup Card"})
        resp = _create_product(client, {"issuer": "DupBank", "product_name": "Dup Card"})
        assert_error_response(resp, 409, "PRODUCT_ALREADY_EXISTS")

    def test_update_happy_path(self, client):
        create_resp = _create_product(client, {"issuer": "UpdBank", "product_name": "Upd Card"})
        product_id = create_resp.json()["id"]
        resp = client.put(
            f"/api/v1/admin/products/{product_id}",
            json={"annual_fee": 9500},
            headers=ADMIN_HEADERS,
        )
        assert resp.status_code == 200
        assert resp.json()["annual_fee"] == 9500

    def test_update_partial(self, client):
        """Partial update only modifies specified fields."""
        create_resp = _create_product(client, {
            "issuer": "PartialBank",
            "product_name": "Partial Card",
            "min_fico_score": 700,
        })
        product_id = create_resp.json()["id"]
        resp = client.put(
            f"/api/v1/admin/products/{product_id}",
            json={"min_fico_score": 650},
            headers=ADMIN_HEADERS,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["min_fico_score"] == 650
        assert data["issuer"] == "PartialBank"  # unchanged

    def test_update_not_found(self, client):
        resp = client.put(
            "/api/v1/admin/products/nonexistent-id",
            json={"annual_fee": 100},
            headers=ADMIN_HEADERS,
        )
        assert_error_response(resp, 404, "PRODUCT_NOT_FOUND")

    def test_update_non_admin_forbidden(self, client):
        create_resp = _create_product(client, {"issuer": "ForbidUpd", "product_name": "ForbidUpd Card"})
        product_id = create_resp.json()["id"]
        resp = client.put(
            f"/api/v1/admin/products/{product_id}",
            json={"annual_fee": 100},
            headers=USER_HEADERS,
        )
        assert_error_response(resp, 403, "FORBIDDEN")

    def test_soft_delete(self, client):
        create_resp = _create_product(client, {"issuer": "DelBank", "product_name": "Del Card"})
        product_id = create_resp.json()["id"]
        resp = client.delete(f"/api/v1/admin/products/{product_id}", headers=ADMIN_HEADERS)
        assert resp.status_code == 204
        # Verify inactive via public endpoint
        resp = client.get(f"/api/v1/products/{product_id}", headers=USER_HEADERS)
        assert resp.status_code == 404

    def test_delete_not_found(self, client):
        resp = client.delete("/api/v1/admin/products/nonexistent-id", headers=ADMIN_HEADERS)
        assert_error_response(resp, 404, "PRODUCT_NOT_FOUND")

    def test_delete_non_admin_forbidden(self, client):
        create_resp = _create_product(client, {"issuer": "ForbidDel", "product_name": "ForbidDel Card"})
        product_id = create_resp.json()["id"]
        resp = client.delete(f"/api/v1/admin/products/{product_id}", headers=USER_HEADERS)
        assert_error_response(resp, 403, "FORBIDDEN")

    def test_admin_response_includes_affiliate_fields(self, client):
        create_resp = _create_product(client, {
            "issuer": "AdminAff",
            "product_name": "AdminAff Card",
            "affiliate_url": "https://example.com/admin-aff",
            "affiliate_commission_cents": 2500,
        })
        assert create_resp.status_code == 201
        data = create_resp.json()
        assert "affiliate_url" in data
        assert "affiliate_commission_cents" in data
        assert data["affiliate_url"] == "https://example.com/admin-aff"
        assert data["affiliate_commission_cents"] == 2500


# ---------------------------------------------------------------------------
# Seed endpoint
# ---------------------------------------------------------------------------


class TestProductSeedEndpoint:
    """Tests for POST /api/v1/admin/products/seed."""

    def test_seed_creates_products(self, client):
        resp = client.post("/api/v1/admin/products/seed?force=true", headers=ADMIN_HEADERS)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 15
        assert data["errors"] == []
        assert data["created"] + data["updated"] == 15

    def test_seed_upsert_second_run(self, client):
        """Running seed twice should update (not create duplicates)."""
        resp = client.post("/api/v1/admin/products/seed?force=true", headers=ADMIN_HEADERS)
        assert resp.status_code == 200
        data = resp.json()
        # Second run — all should be updates
        assert data["updated"] == 15
        assert data["created"] == 0

    def test_seed_non_admin_forbidden(self, client):
        resp = client.post("/api/v1/admin/products/seed", headers=USER_HEADERS)
        assert_error_response(resp, 403, "FORBIDDEN")

    def test_seed_returns_correct_counts(self, client):
        resp = client.post("/api/v1/admin/products/seed", headers=ADMIN_HEADERS)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == data["created"] + data["updated"]
        assert isinstance(data["errors"], list)

    def test_seeded_products_visible_in_list(self, client):
        """After seeding, all 15 products should appear in the public list."""
        client.post("/api/v1/admin/products/seed", headers=ADMIN_HEADERS)
        resp = client.get("/api/v1/products?limit=100", headers=USER_HEADERS)
        assert resp.status_code == 200
        data = resp.json()
        # At least 15 from seed (plus any created by other tests)
        assert data["total"] >= 15


# ---------------------------------------------------------------------------
# Model + enum tests
# ---------------------------------------------------------------------------


class TestProductModel:
    """Tests for Product model and related enums."""

    def test_product_type_values(self):
        from app.models.product import ProductType

        values = {e.value for e in ProductType}
        assert values == {"credit_card", "personal_loan", "auto_loan", "secured_card"}

    def test_product_category_values(self):
        from app.models.product import ProductCategory

        values = {e.value for e in ProductCategory}
        assert values == {"travel", "cash_back", "balance_transfer", "student", "business", "secured", "rewards"}

    def test_data_confidence_values(self):
        from app.models.product import DataConfidence

        values = {e.value for e in DataConfidence}
        assert values == {"verified", "community", "estimated"}

    def test_product_creation_with_defaults(self, client):
        """Product created with defaults has correct field values."""
        resp = _create_product(client, {"issuer": "DefaultBank", "product_name": "Default Card"})
        assert resp.status_code == 201
        data = resp.json()
        assert data["annual_fee"] == 0
        assert data["is_active"] is True
        assert data["min_fico_score"] is None
        assert data["special_requirements"] is None

    def test_product_nullable_criteria(self, client):
        """All criteria fields can be null."""
        resp = _create_product(client, {
            "issuer": "NullBank",
            "product_name": "Null Card",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["min_fico_score"] is None
        assert data["min_income"] is None
        assert data["max_utilization"] is None
        assert data["max_dti"] is None
        assert data["min_account_age_months"] is None
        assert data["max_inquiries_12mo"] is None

    def test_product_with_all_criteria(self, client):
        """Product with all criteria fields set."""
        resp = _create_product(client, {
            "issuer": "FullBank",
            "product_name": "Full Card",
            "min_fico_score": 720,
            "min_income": 50000,
            "max_utilization": 0.30,
            "max_dti": 0.45,
            "min_account_age_months": 24,
            "max_inquiries_12mo": 3,
            "preferred_scoring_model": "fico_8",
            "preferred_bureau": "experian",
            "special_requirements": {"chase_5_24": True},
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["min_fico_score"] == 720
        assert data["preferred_scoring_model"] == "fico_8"
        assert data["preferred_bureau"] == "experian"
        assert data["special_requirements"]["chase_5_24"] is True
