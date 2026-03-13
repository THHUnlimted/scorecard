"""SQLAlchemy ORM models — import all models here so Alembic can discover them."""

from app.models.base import Base, Bureau  # noqa: F401
from app.models.dispute import Dispute, DisputeInstance, DisputeStatus  # noqa: F401
from app.models.letter import DisputeLetter, LetterStatus, LetterType  # noqa: F401
from app.models.audit import DisputeEvidence, DisputeStateTransition  # noqa: F401
from app.models.gap import GapRecommendation, GapStatus, GapType  # noqa: F401
from app.models.user import User  # noqa: F401
from app.models.account import Account, AccountType, PaymentStatus  # noqa: F401
from app.models.score import (  # noqa: F401
    ComplianceStatus,
    ConfidenceLevel,
    Score,
    ScoreSimulation,
    ScoringModel,
    ScoreSource,
    SimulationActionType,
)
from app.models.path import (  # noqa: F401
    CreditPath,
    GoalType,
    PathRecalculation,
    PathStatus,
    PathStep,
    PathStepTransition,
    PathStrategy,
    RecalculationStatus,
    StepStatus,
    TriggerType,
    VerificationType,
)
from app.models.product import (  # noqa: F401
    DataConfidence,
    Product,
    ProductCategory,
    ProductType,
)
from app.models.diagnostic import (  # noqa: F401
    DiagnosticFactor,
    DiagnosticResult,
    FactorStatus,
    StalenessTrigger,
)
from app.models.notification import (  # noqa: F401
    DeliveryStatus,
    Notification,
    NotificationChannel,
    NotificationPreference,
    NotificationType,
)
from app.models.outcome import (  # noqa: F401
    OutcomeStatus,
    ProductOutcome,
)
from app.models.report_import import (  # noqa: F401
    CreditReportImport,
    ImportStatus,
)
