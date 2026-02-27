"""ClaudeCreditService — Claude AI for score simulation explanations.

Follows ClaudeDisputeService pattern: tool_use, retry, cost tracking.
Graceful degradation: if Claude fails, simulation returns numbers with
explanation_text=None.
"""

import json
import logging
from pathlib import Path

import anthropic

from app.config import settings
from app.services.ai.base import AIServiceError

logger = logging.getLogger(__name__)

PROMPTS_DIR = (
    Path(__file__).resolve().parent.parent.parent
    / "ai"
    / "prompts"
    / "simulation"
    / "v1"
)

EXPLAIN_TOOL = {
    "name": "submit_explanation",
    "description": "Submit a plain-language explanation of score simulation results.",
    "input_schema": {
        "type": "object",
        "properties": {
            "explanation": {
                "type": "string",
                "description": "2-4 sentence explanation of the simulation results in plain language",
            },
        },
        "required": ["explanation"],
    },
}


def _load_explain_template() -> str:
    template_path = PROMPTS_DIR / "explain_impact.txt"
    if not template_path.exists():
        raise AIServiceError(
            f"Prompt template not found: {template_path}",
            error_code="PROMPT_TEMPLATE_MISSING",
        )
    return template_path.read_text(encoding="utf-8")


def _estimate_cost(input_tokens: int, output_tokens: int) -> float:
    """Estimate USD cost based on Claude Sonnet pricing."""
    return (input_tokens * 3.0 / 1_000_000) + (output_tokens * 15.0 / 1_000_000)


class ClaudeCreditService:
    """Claude-backed service for generating simulation explanations.

    Uses tool_use for structured output.  Includes retry on schema failure
    and graceful degradation (returns None on failure, never crashes).
    """

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        max_retries: int = 1,
        timeout: float = 30.0,
    ):
        self._api_key = api_key or settings.anthropic_api_key
        self._model = model or settings.anthropic_model
        self._max_retries = max_retries
        self._timeout = timeout
        self._client = anthropic.Anthropic(
            api_key=self._api_key,
            timeout=self._timeout,
        )

    def explain_simulation(
        self,
        action_type: str,
        action_params: dict,
        score_ranges: list[dict],
        factors: list[str],
        confidence: str,
    ) -> str | None:
        """Generate a plain-language explanation of simulation results.

        Returns None on failure (graceful degradation — the simulation
        still returns computed numbers without explanation).
        """
        try:
            template = _load_explain_template()
            user_message = template.format(
                action_type=action_type,
                action_params=json.dumps(action_params, indent=2),
                score_ranges=json.dumps(score_ranges, indent=2),
                factors="\n".join(f"- {f}" for f in factors),
                confidence=confidence,
            )
        except Exception as e:
            logger.warning("Failed to build prompt for simulation explanation: %s", e)
            return None

        last_error: Exception | None = None
        for attempt in range(1 + self._max_retries):
            try:
                messages = [{"role": "user", "content": user_message}]

                if attempt > 0 and last_error is not None:
                    messages.append({
                        "role": "assistant",
                        "content": "I'll try again with the correct format.",
                    })
                    messages.append({
                        "role": "user",
                        "content": f"Previous error: {last_error}. Please try again.",
                    })

                response = self._client.messages.create(
                    model=self._model,
                    max_tokens=512,
                    system=(
                        "You are a consumer credit education assistant. "
                        "Use hedging language (could, may, estimated). "
                        "Never guarantee outcomes. Output via the provided tool."
                    ),
                    messages=messages,
                    tools=[EXPLAIN_TOOL],
                    tool_choice={"type": "tool", "name": "submit_explanation"},
                )

                logger.info(
                    "AI usage [simulation_explain]: model=%s input=%d output=%d cost=$%.4f attempt=%d",
                    self._model,
                    response.usage.input_tokens,
                    response.usage.output_tokens,
                    _estimate_cost(response.usage.input_tokens, response.usage.output_tokens),
                    attempt + 1,
                )

                tool_use_block = next(
                    (b for b in response.content if b.type == "tool_use"),
                    None,
                )
                if tool_use_block is None:
                    last_error = AIServiceError("No tool_use block in response")
                    continue

                explanation = tool_use_block.input.get("explanation")
                if not explanation:
                    last_error = AIServiceError("Empty explanation in tool_use")
                    continue

                return explanation

            except anthropic.APITimeoutError:
                logger.warning("Simulation explain timeout, attempt %d", attempt + 1)
                last_error = AIServiceError("API timeout")
                continue
            except anthropic.APIError as e:
                logger.warning("Simulation explain API error, attempt %d: %s", attempt + 1, e)
                last_error = AIServiceError(f"API error: {e}")
                continue
            except Exception as e:
                logger.warning("Simulation explain unexpected error, attempt %d: %s", attempt + 1, e)
                last_error = e
                continue

        # Graceful degradation — return None, never crash
        logger.error(
            "Simulation explanation failed after %d attempts: %s",
            1 + self._max_retries,
            last_error,
        )
        return None
