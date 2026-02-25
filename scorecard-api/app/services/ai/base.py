"""CreditAIService — abstract interface for all AI interactions.

This is the only AI entrypoint used by the rest of the backend.
Business logic calls this interface; the implementation details
(model provider, prompt format, retry strategy) are hidden behind it.
"""

from abc import ABC, abstractmethod

from app.schemas.ai import DisputeLetterDraft, DisputeLetterRequest


class CreditAIService(ABC):
    """Abstract base class for AI-powered credit operations.

    All methods accept structured input objects and return structured
    output objects.  The underlying model provider is a configuration
    choice swappable without changing business logic.
    """

    @abstractmethod
    async def generate_dispute_letter(
        self, request: DisputeLetterRequest
    ) -> DisputeLetterDraft:
        """Generate a structured dispute letter draft.

        Args:
            request: Validated letter request with all necessary context.

        Returns:
            A Pydantic-validated DisputeLetterDraft with ordered sections.

        Raises:
            AIServiceError: If generation fails after retries.
        """
        ...


class AIServiceError(Exception):
    """Raised when the AI service fails after exhausting retries."""

    def __init__(
        self,
        message: str,
        error_code: str = "AI_SERVICE_ERROR",
        correlation_id: str = "",
        retries_attempted: int = 0,
    ):
        super().__init__(message)
        self.error_code = error_code
        self.correlation_id = correlation_id
        self.retries_attempted = retries_attempted
