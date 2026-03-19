"""Tests for product auto-seed service."""

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from app.models.product import Product
from app.services.product_seed import SEED_FILE, seed_products
from tests.conftest import auth_headers_for


# ---------------------------------------------------------------------------
# Unit tests for seed_products()
# ---------------------------------------------------------------------------


class TestSeedProducts:
    """Tests for the seed_products() service function."""

    def test_empty_table_triggers_seed(self, app, client):
        """When the products table is empty, seed_products creates rows."""
        from app.database import get_session_local

        SessionLocal = get_session_local()
        db = SessionLocal()
        try:
            # Ensure table is empty
            db.query(Product).delete()
            db.commit()

            result = seed_products(db)
            assert result.total > 0
            assert result.created > 0
            assert result.errors == []

            # Verify products actually exist in DB
            count = db.query(Product).count()
            assert count == result.created
        finally:
            db.close()

    def test_non_empty_table_skips(self, app, client):
        """When products exist and force=False, seed is skipped."""
        from app.database import get_session_local

        SessionLocal = get_session_local()
        db = SessionLocal()
        try:
            # Ensure at least one product exists
            if db.query(Product).count() == 0:
                seed_products(db)

            result = seed_products(db, force=False)
            assert result.total == 0
            assert result.created == 0
            assert result.updated == 0
        finally:
            db.close()

    def test_force_upserts_regardless(self, app, client):
        """When force=True, seed runs even when products exist."""
        from app.database import get_session_local

        SessionLocal = get_session_local()
        db = SessionLocal()
        try:
            # Ensure products exist
            if db.query(Product).count() == 0:
                seed_products(db)

            result = seed_products(db, force=True)
            assert result.total > 0
            # All rows are updates (since they already existed)
            assert result.updated > 0
        finally:
            db.close()

    def test_seed_file_missing_is_non_fatal(self, app, client):
        """When the seed file is missing, return errors but don't crash."""
        from app.database import get_session_local

        SessionLocal = get_session_local()
        db = SessionLocal()
        try:
            db.query(Product).delete()
            db.commit()

            with patch("app.services.product_seed.SEED_FILE", Path("/nonexistent/file.json")):
                result = seed_products(db)

            assert result.total == 0
            assert len(result.errors) > 0
            assert "not found" in result.errors[0]
        finally:
            db.close()


# ---------------------------------------------------------------------------
# Admin endpoint integration test
# ---------------------------------------------------------------------------


class TestAdminSeedEndpoint:
    """Tests for the admin seed endpoint using the refactored service."""

    ADMIN_HEADERS = auth_headers_for("admin_user_1")

    def test_admin_seed_with_force(self, client):
        """Admin can seed with force=true to upsert."""
        resp = client.post(
            "/api/v1/admin/products/seed?force=true",
            headers=self.ADMIN_HEADERS,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] > 0

    def test_admin_seed_default_skip(self, client):
        """Default seed skips when products exist."""
        # Ensure products exist first
        client.post(
            "/api/v1/admin/products/seed?force=true",
            headers=self.ADMIN_HEADERS,
        )

        resp = client.post(
            "/api/v1/admin/products/seed",
            headers=self.ADMIN_HEADERS,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 0
