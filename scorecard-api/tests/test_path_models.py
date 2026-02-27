"""Unit tests for CreditPath and PathStep ORM models."""

from app.models.path import (
    CreditPath,
    GoalType,
    PathStatus,
    PathStep,
    PathStrategy,
    StepStatus,
    VerificationType,
)
from app.models.base import generate_uuid


class TestPathEnums:
    """Verify enum values are correct."""

    def test_goal_type_values(self):
        assert GoalType.MORTGAGE_READINESS.value == "mortgage_readiness"
        assert GoalType.GENERAL_IMPROVEMENT.value == "general_improvement"
        assert GoalType.CARD_APPROVAL.value == "card_approval"

    def test_path_strategy_values(self):
        assert PathStrategy.RECOMMENDED.value == "recommended"
        assert PathStrategy.FASTER.value == "faster"
        assert PathStrategy.RISKY.value == "risky"

    def test_path_status_values(self):
        assert PathStatus.ACTIVE.value == "active"
        assert PathStatus.COMPLETED.value == "completed"
        assert PathStatus.ABANDONED.value == "abandoned"

    def test_step_status_values(self):
        assert StepStatus.PENDING.value == "pending"
        assert StepStatus.IN_PROGRESS.value == "in_progress"
        assert StepStatus.COMPLETED.value == "completed"
        assert StepStatus.SKIPPED.value == "skipped"
        assert StepStatus.FAILED.value == "failed"

    def test_verification_type_values(self):
        assert VerificationType.SELF_REPORTED.value == "self_reported"
        assert VerificationType.SCORE_CHECK.value == "score_check"
        assert VerificationType.ACCOUNT_UPDATE.value == "account_update"
        assert VerificationType.DOCUMENT_UPLOAD.value == "document_upload"


class TestCreditPathModel:
    """Verify CreditPath model configuration."""

    def test_tablename(self):
        assert CreditPath.__tablename__ == "credit_paths"

    def test_versioned(self):
        assert hasattr(CreditPath, "__versioned__")
        assert CreditPath.__versioned__ == {}

    def test_has_user_id_column(self):
        """UserOwnedMixin should add user_id."""
        assert hasattr(CreditPath, "user_id")

    def test_has_timestamp_columns(self):
        """TimestampMixin should add created_at and updated_at."""
        assert hasattr(CreditPath, "created_at")
        assert hasattr(CreditPath, "updated_at")

    def test_has_steps_relationship(self):
        assert hasattr(CreditPath, "steps")


class TestPathStepModel:
    """Verify PathStep model configuration."""

    def test_tablename(self):
        assert PathStep.__tablename__ == "path_steps"

    def test_versioned(self):
        assert hasattr(PathStep, "__versioned__")
        assert PathStep.__versioned__ == {}

    def test_has_user_id_column(self):
        assert hasattr(PathStep, "user_id")

    def test_has_timestamp_columns(self):
        assert hasattr(PathStep, "created_at")
        assert hasattr(PathStep, "updated_at")

    def test_has_path_relationship(self):
        assert hasattr(PathStep, "path")

    def test_has_path_id_column(self):
        assert hasattr(PathStep, "path_id")


class TestGenerateUUID:
    """Verify UUID generation."""

    def test_generates_unique_ids(self):
        ids = {generate_uuid() for _ in range(100)}
        assert len(ids) == 100

    def test_returns_string(self):
        uid = generate_uuid()
        assert isinstance(uid, str)
        assert len(uid) == 36
