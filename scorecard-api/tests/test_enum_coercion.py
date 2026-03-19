"""Tests for enum coercion utility and schema-level validators.

Verifies that both NAME and VALUE forms are accepted for all enum fields,
and that invalid values produce clear errors.
"""

import pytest
from pydantic import ValidationError

from app.models.account import AccountType, PaymentStatus
from app.models.base import Bureau
from app.models.notification import NotificationChannel, NotificationType
from app.models.outcome import OutcomeStatus
from app.models.product import DataConfidence, ProductCategory, ProductType
from app.models.score import ScoringModel, ScoreSource
from app.utils import coerce_enum


# ---------------------------------------------------------------------------
# coerce_enum unit tests
# ---------------------------------------------------------------------------


class TestCoerceEnum:
    """Parameterized tests for coerce_enum()."""

    @pytest.mark.parametrize(
        "input_val,expected",
        [
            ("experian", "experian"),         # exact value
            ("EXPERIAN", "experian"),          # exact name
            ("Experian", "experian"),          # case-insensitive
            ("equifax", "equifax"),
            ("EQUIFAX", "equifax"),
            (Bureau.TRANSUNION, "transunion"), # enum member
        ],
    )
    def test_bureau_coercion(self, input_val, expected):
        assert coerce_enum(input_val, Bureau) == expected

    @pytest.mark.parametrize(
        "input_val,expected",
        [
            ("fico_8", "fico_8"),              # exact value
            ("FICO_8", "fico_8"),              # exact name
            ("Fico_8", "fico_8"),              # case-insensitive
            ("vantage_3", "vantage_3"),
            ("VANTAGE_3", "vantage_3"),
        ],
    )
    def test_scoring_model_coercion(self, input_val, expected):
        assert coerce_enum(input_val, ScoringModel) == expected

    @pytest.mark.parametrize(
        "input_val,expected",
        [
            ("credit_card", "credit_card"),    # exact value
            ("CREDIT_CARD", "credit_card"),     # exact name
            ("Credit_Card", "credit_card"),     # case-insensitive
            ("mortgage", "mortgage"),
            ("MORTGAGE", "mortgage"),
        ],
    )
    def test_account_type_coercion(self, input_val, expected):
        assert coerce_enum(input_val, AccountType) == expected

    def test_none_returns_none(self):
        assert coerce_enum(None, Bureau) is None

    def test_invalid_value_raises(self):
        with pytest.raises(ValueError, match="Invalid value 'bogus'"):
            coerce_enum("bogus", Bureau)

    def test_invalid_value_shows_valid_options(self):
        with pytest.raises(ValueError, match="equifax"):
            coerce_enum("invalid", Bureau)


# ---------------------------------------------------------------------------
# Schema-level validation tests
# ---------------------------------------------------------------------------


class TestScoreSchemaValidation:
    """ScoreCreate accepts both name and value forms."""

    def test_accepts_values(self):
        from app.schemas.scores import ScoreCreate

        s = ScoreCreate(
            bureau="experian",
            scoring_model="fico_8",
            score_value=750,
            source="manual_entry",
        )
        assert s.bureau == "experian"
        assert s.scoring_model == "fico_8"
        assert s.source == "manual_entry"

    def test_accepts_names(self):
        from app.schemas.scores import ScoreCreate

        s = ScoreCreate(
            bureau="EXPERIAN",
            scoring_model="FICO_8",
            score_value=750,
            source="MANUAL_ENTRY",
        )
        assert s.bureau == "experian"
        assert s.scoring_model == "fico_8"
        assert s.source == "manual_entry"

    def test_rejects_invalid(self):
        from app.schemas.scores import ScoreCreate

        with pytest.raises(ValidationError):
            ScoreCreate(
                bureau="invalid_bureau",
                scoring_model="fico_8",
                score_value=750,
                source="manual_entry",
            )


class TestAccountSchemaValidation:
    """AccountCreate/AccountUpdate accept both name and value forms."""

    def test_create_accepts_names(self):
        from app.schemas.accounts import AccountCreate

        a = AccountCreate(
            creditor_name="Chase",
            account_type="CREDIT_CARD",
            payment_status="CURRENT",
            bureau="EXPERIAN",
        )
        assert a.account_type == "credit_card"
        assert a.payment_status == "current"
        assert a.bureau == "experian"

    def test_update_accepts_names(self):
        from app.schemas.accounts import AccountUpdate

        a = AccountUpdate(
            account_type="MORTGAGE",
            payment_status="LATE_30",
        )
        assert a.account_type == "mortgage"
        assert a.payment_status == "late_30"

    def test_create_rejects_invalid(self):
        from app.schemas.accounts import AccountCreate

        with pytest.raises(ValidationError):
            AccountCreate(
                creditor_name="Chase",
                account_type="not_real",
            )


class TestProductSchemaValidation:
    """ProductCreate/ProductUpdate accept both name and value forms."""

    def test_create_accepts_names(self):
        from app.schemas.products import ProductCreate

        p = ProductCreate(
            issuer="Chase",
            product_name="Test Card",
            product_type="CREDIT_CARD",
            category="TRAVEL",
            data_confidence="VERIFIED",
            preferred_scoring_model="FICO_8",
            preferred_bureau="EXPERIAN",
        )
        assert p.product_type == "credit_card"
        assert p.category == "travel"
        assert p.data_confidence == "verified"
        assert p.preferred_scoring_model == "fico_8"
        assert p.preferred_bureau == "experian"

    def test_update_accepts_names(self):
        from app.schemas.products import ProductUpdate

        p = ProductUpdate(
            product_type="SECURED_CARD",
            category="CASH_BACK",
        )
        assert p.product_type == "secured_card"
        assert p.category == "cash_back"

    def test_update_none_fields_ok(self):
        from app.schemas.products import ProductUpdate

        p = ProductUpdate()
        assert p.product_type is None

    def test_create_rejects_invalid(self):
        from app.schemas.products import ProductCreate

        with pytest.raises(ValidationError):
            ProductCreate(
                issuer="Chase",
                product_name="Test",
                product_type="bad_type",
                category="travel",
                data_confidence="verified",
            )


class TestOutcomeSchemaValidation:
    """OutcomeCreateRequest/OutcomeUpdateRequest accept both name and value forms."""

    def test_create_accepts_name(self):
        from app.schemas.outcomes import OutcomeCreateRequest

        o = OutcomeCreateRequest(product_id="p1", outcome="APPROVED")
        assert o.outcome == "approved"

    def test_create_accepts_value(self):
        from app.schemas.outcomes import OutcomeCreateRequest

        o = OutcomeCreateRequest(product_id="p1", outcome="pending")
        assert o.outcome == "pending"

    def test_update_accepts_name(self):
        from app.schemas.outcomes import OutcomeUpdateRequest

        o = OutcomeUpdateRequest(outcome="DENIED")
        assert o.outcome == "denied"

    def test_create_rejects_invalid(self):
        from app.schemas.outcomes import OutcomeCreateRequest

        with pytest.raises(ValidationError):
            OutcomeCreateRequest(product_id="p1", outcome="invalid")


class TestNotificationSchemaValidation:
    """PreferenceItem accepts both name and value forms."""

    def test_accepts_names(self):
        from app.schemas.notifications import PreferenceItem

        p = PreferenceItem(
            notification_type="PATH_PROGRESS",
            channel="IN_APP",
            enabled=True,
        )
        assert p.notification_type == "path_progress"
        assert p.channel == "in_app"

    def test_accepts_values(self):
        from app.schemas.notifications import PreferenceItem

        p = PreferenceItem(
            notification_type="payment_reminder",
            channel="email",
            enabled=False,
        )
        assert p.notification_type == "payment_reminder"
        assert p.channel == "email"

    def test_rejects_invalid(self):
        from app.schemas.notifications import PreferenceItem

        with pytest.raises(ValidationError):
            PreferenceItem(
                notification_type="not_a_type",
                channel="email",
                enabled=True,
            )
