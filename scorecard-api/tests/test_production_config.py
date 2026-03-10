"""Tests for _validate_production_config() startup validation."""

from unittest.mock import patch

import pytest


def _make_settings(**overrides):
    """Create a mock settings object with defaults."""
    defaults = {
        "database_url": "postgresql://scorecard_app:pw@localhost:5432/scorecard",
        "clerk_issuer": "https://test.clerk.accounts.dev",
        "allow_dev_auth": True,
    }
    defaults.update(overrides)

    class FakeSettings:
        pass

    s = FakeSettings()
    for k, v in defaults.items():
        setattr(s, k, v)
    return s


class TestSuperuserUrlValidation:
    def test_superuser_url_blocks_in_production(self):
        settings = _make_settings(
            database_url="postgresql://scorecard:pw@localhost:5432/scorecard",
            allow_dev_auth=False,
        )
        with patch("app.main.settings", settings):
            from app.main import _validate_production_config

            with pytest.raises(RuntimeError, match="scorecard_app"):
                _validate_production_config()

    def test_superuser_url_warns_in_dev(self):
        settings = _make_settings(
            database_url="postgresql://scorecard:pw@localhost:5432/scorecard",
            allow_dev_auth=True,
        )
        with patch("app.main.settings", settings):
            from app.main import _validate_production_config

            # Should not raise — just warns
            _validate_production_config()

    def test_railway_postgres_superuser_blocks_in_production(self):
        settings = _make_settings(
            database_url="postgresql://postgres:pw@host.railway.internal:5432/railway",
            allow_dev_auth=False,
        )
        with patch("app.main.settings", settings):
            from app.main import _validate_production_config

            with pytest.raises(RuntimeError, match="scorecard_app"):
                _validate_production_config()

    def test_app_role_url_passes_in_production(self):
        settings = _make_settings(
            database_url="postgresql://scorecard_app:pw@localhost:5432/scorecard",
            allow_dev_auth=False,
        )
        with patch("app.main.settings", settings):
            from app.main import _validate_production_config

            _validate_production_config()


class TestClerkIssuerValidation:
    def test_blank_issuer_blocks_in_production(self):
        settings = _make_settings(
            clerk_issuer="",
            allow_dev_auth=False,
        )
        with patch("app.main.settings", settings):
            from app.main import _validate_production_config

            with pytest.raises(RuntimeError, match="CLERK_ISSUER"):
                _validate_production_config()

    def test_blank_issuer_warns_in_dev(self):
        settings = _make_settings(
            clerk_issuer="",
            allow_dev_auth=True,
        )
        with patch("app.main.settings", settings):
            from app.main import _validate_production_config

            # Should not raise — just warns
            _validate_production_config()
