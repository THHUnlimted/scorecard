"""ClaudeDisputeService — Anthropic Claude implementation of CreditAIService.

Uses tool_use for structured output.  All prompts loaded from versioned
template files — no inline prompt strings.
"""

import json
import logging
from pathlib import Path

import anthropic
from pydantic import ValidationError

from app.config import settings
from app.schemas.ai import (
    AIUsageLog,
    DisputeLetterDraft,
    DisputeLetterRequest,
    LetterSection,
    RecipientInfo,
)
from app.services.ai.base import AIServiceError, CreditAIService

logger = logging.getLogger(__name__)

# Directory containing versioned prompt templates
PROMPTS_DIR = Path(__file__).resolve().parent.parent.parent / "ai" / "prompts" / "disputes" / "v1"

# Tool definition for structured output — schema matches DisputeLetterDraft
DISPUTE_LETTER_TOOL = {
    "name": "submit_dispute_letter_draft",
    "description": (
        "Submit a structured dispute letter draft with named sections, "
        "recipient info, legal citations, and a summary."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "letter_type": {
                "type": "string",
                "description": "The type of dispute letter",
            },
            "subject_line": {
                "type": "string",
                "description": "Subject line for the letter",
            },
            "sections": {
                "type": "array",
                "description": "Ordered sections of the letter body",
                "minItems": 2,
                "items": {
                    "type": "object",
                    "properties": {
                        "section_name": {
                            "type": "string",
                            "description": "Name of the section",
                        },
                        "content": {
                            "type": "string",
                            "description": "The text content of this section",
                        },
                    },
                    "required": ["section_name", "content"],
                },
            },
            "recipient_info": {
                "type": "object",
                "description": "Who the letter is addressed to",
                "properties": {
                    "name": {"type": "string", "description": "Recipient organization name"},
                    "department": {"type": "string", "description": "Department if applicable"},
                    "address": {"type": "string", "description": "Mailing address"},
                },
                "required": ["name"],
            },
            "legal_citations": {
                "type": "array",
                "description": "Legal statutes cited in the letter",
                "items": {"type": "string"},
            },
            "summary": {
                "type": "string",
                "description": "One-sentence summary of the dispute purpose",
            },
        },
        "required": [
            "letter_type",
            "subject_line",
            "sections",
            "recipient_info",
            "summary",
        ],
    },
}


def _load_prompt_template(letter_type: str) -> str:
    """Load a prompt template file for the given letter type.

    All prompts are stored as versioned files — never inline strings.
    """
    template_path = PROMPTS_DIR / f"{letter_type}.txt"
    if not template_path.exists():
        raise AIServiceError(
            f"Prompt template not found: {template_path}",
            error_code="PROMPT_TEMPLATE_MISSING",
        )
    return template_path.read_text(encoding="utf-8")


def _estimate_cost(input_tokens: int, output_tokens: int) -> float:
    """Estimate USD cost based on Claude Sonnet pricing.

    Prices as of 2025: $3/M input, $15/M output for Sonnet.
    """
    return (input_tokens * 3.0 / 1_000_000) + (output_tokens * 15.0 / 1_000_000)


class ClaudeDisputeService(CreditAIService):
    """Claude-backed implementation of CreditAIService.

    Uses tool_use to force structured output matching DisputeLetterDraft.
    Includes timeout, retry on schema failure, and token logging.
    """

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        max_retries: int = 1,
        timeout: float = 60.0,
    ):
        self._api_key = api_key or settings.anthropic_api_key
        self._model = model or settings.anthropic_model
        self._max_retries = max_retries
        self._timeout = timeout
        self._client = anthropic.Anthropic(
            api_key=self._api_key,
            timeout=self._timeout,
        )

    async def generate_dispute_letter(
        self, request: DisputeLetterRequest
    ) -> DisputeLetterDraft:
        """Generate a dispute letter draft via Claude with structured output.

        On schema validation failure, retries once with error context
        appended as a corrective system message.  After exhausting retries,
        raises AIServiceError (never crashes).
        """
        prompt_template = _load_prompt_template(request.letter_type.value)
        user_message = self._build_user_message(request, prompt_template)

        last_error: Exception | None = None

        for attempt in range(1 + self._max_retries):
            try:
                messages = [{"role": "user", "content": user_message}]

                # On retry, append corrective context so the model can fix
                if attempt > 0 and last_error is not None:
                    messages.append({
                        "role": "assistant",
                        "content": "I'll try again with the corrected format.",
                    })
                    messages.append({
                        "role": "user",
                        "content": (
                            f"Your previous output failed validation with this error: "
                            f"{last_error}. Please output the data again, strictly "
                            f"matching the required schema."
                        ),
                    })

                response = self._client.messages.create(
                    model=self._model,
                    max_tokens=4096,
                    system=self._system_prompt(),
                    messages=messages,
                    tools=[DISPUTE_LETTER_TOOL],
                    tool_choice={"type": "tool", "name": "submit_dispute_letter_draft"},
                )

                # Log token usage
                usage_log = AIUsageLog(
                    model=self._model,
                    input_tokens=response.usage.input_tokens,
                    output_tokens=response.usage.output_tokens,
                    letter_type=request.letter_type.value,
                    correlation_id=request.correlation_id,
                    cost_estimate_usd=_estimate_cost(
                        response.usage.input_tokens,
                        response.usage.output_tokens,
                    ),
                )
                logger.info(
                    "AI usage [correlation_id=%s]: model=%s input=%d output=%d cost=$%.4f letter_type=%s attempt=%d",
                    usage_log.correlation_id,
                    usage_log.model,
                    usage_log.input_tokens,
                    usage_log.output_tokens,
                    usage_log.cost_estimate_usd or 0,
                    usage_log.letter_type,
                    attempt + 1,
                )

                # Extract tool_use block
                tool_use_block = next(
                    (b for b in response.content if b.type == "tool_use"),
                    None,
                )
                if tool_use_block is None:
                    raise AIServiceError(
                        "Claude did not return a tool_use block",
                        error_code="AI_NO_TOOL_USE",
                        correlation_id=request.correlation_id,
                        retries_attempted=attempt,
                    )

                # Validate against Pydantic schema — rejects malformed or
                # hallucinated fields before any downstream use
                draft = DisputeLetterDraft.model_validate(tool_use_block.input)
                return draft

            except ValidationError as e:
                last_error = e
                logger.warning(
                    "Schema validation failed [correlation_id=%s] attempt=%d: %s",
                    request.correlation_id,
                    attempt + 1,
                    str(e),
                )
                continue

            except anthropic.APITimeoutError:
                logger.error(
                    "Anthropic API timeout [correlation_id=%s] attempt=%d",
                    request.correlation_id,
                    attempt + 1,
                )
                last_error = AIServiceError(
                    "API request timed out",
                    error_code="AI_TIMEOUT",
                    correlation_id=request.correlation_id,
                    retries_attempted=attempt,
                )
                continue

            except anthropic.APIError as e:
                logger.error(
                    "Anthropic API error [correlation_id=%s] attempt=%d: %s",
                    request.correlation_id,
                    attempt + 1,
                    str(e),
                )
                last_error = AIServiceError(
                    f"API error: {e}",
                    error_code="AI_API_ERROR",
                    correlation_id=request.correlation_id,
                    retries_attempted=attempt,
                )
                continue

        # All retries exhausted — return structured error, never crash
        raise AIServiceError(
            f"Dispute letter generation failed after {1 + self._max_retries} attempts: {last_error}",
            error_code="AI_GENERATION_FAILED",
            correlation_id=request.correlation_id,
            retries_attempted=1 + self._max_retries,
        )

    def _system_prompt(self) -> str:
        """System-level instructions for all dispute letter generation."""
        return (
            "You are a credit dispute letter drafting assistant for a consumer "
            "fintech application. You draft dispute letters on behalf of consumers.\n\n"
            "STRICT RULES:\n"
            "- Never guarantee a specific outcome or score improvement.\n"
            "- Use 'could', 'may', 'estimated' instead of 'will', 'guaranteed', 'promised'.\n"
            "- Never recommend filing a dispute for an item the user knows is accurate.\n"
            "- Never misrepresent the user's identity.\n"
            "- Never threaten unauthorized legal action.\n"
            "- Never cite laws incorrectly.\n"
            "- Never make false claims.\n"
            "- All output must be structured JSON via the provided tool.\n"
            "- Each letter must have at least 2 named sections.\n"
            "- Include relevant legal citations (FCRA, FDCPA, etc.) where applicable.\n"
        )

    def _build_user_message(
        self, request: DisputeLetterRequest, prompt_template: str
    ) -> str:
        """Build the user message from the prompt template and request data."""
        evidence_text = ""
        if request.evidence_metadata:
            evidence_items = []
            for e in request.evidence_metadata:
                item = f"- Type: {e.evidence_type}"
                if e.date:
                    item += f", Date: {e.date}"
                item += f", Description: {e.description}"
                evidence_items.append(item)
            evidence_text = "\n".join(evidence_items)

        return prompt_template.format(
            letter_type=request.letter_type.value,
            bureau=request.bureau,
            creditor_name=request.creditor_name,
            account_number_last4=request.account_number_last4 or "N/A",
            error_type=request.error_type,
            error_description=request.error_description,
            evidence_metadata=evidence_text or "No evidence metadata provided.",
            user_name=request.user_name,
            user_address=request.user_address or "Address on file",
            additional_context=request.additional_context or "None.",
        )
