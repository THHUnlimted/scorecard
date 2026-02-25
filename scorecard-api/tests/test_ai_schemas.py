"""Tests for AI schema validation, retry behavior, and safe failure.

These tests validate:
1. DisputeLetterRequest and DisputeLetterDraft schema validation
2. Rejection of malformed / hallucinated outputs
3. The retry + safe failure contract of ClaudeDisputeService
4. Prompt template loading
5. Token usage logging
"""

import asyncio
from unittest.mock import MagicMock, patch, PropertyMock
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from app.schemas.ai import (
    AIUsageLog,
    DisputeLetterDraft,
    DisputeLetterRequest,
    EvidenceMetadata,
    LetterSection,
    RecipientInfo,
)
from app.models.letter import LetterType
from app.services.ai.base import AIServiceError, CreditAIService
from app.services.ai.claude import (
    ClaudeDisputeService,
    DISPUTE_LETTER_TOOL,
    _load_prompt_template,
    _estimate_cost,
)


# ── Schema validation tests ───────────────────────────────────────────


class TestDisputeLetterRequest:
    def test_valid_request(self):
        req = DisputeLetterRequest(
            letter_type=LetterType.BUREAU_DISPUTE,
            bureau="experian",
            creditor_name="Chase Bank",
            account_number_last4="1234",
            error_type="incorrect_balance",
            error_description="Balance reported as $5,000 but actual balance is $0",
            user_name="John Doe",
            correlation_id="test-123",
        )
        assert req.letter_type == LetterType.BUREAU_DISPUTE
        assert req.creditor_name == "Chase Bank"

    def test_request_with_evidence(self):
        req = DisputeLetterRequest(
            letter_type=LetterType.GOODWILL_ADJUSTMENT,
            bureau="equifax",
            creditor_name="Capital One",
            error_type="late_payment",
            error_description="Single late payment during medical emergency",
            user_name="Jane Smith",
            correlation_id="test-456",
            evidence_metadata=[
                EvidenceMetadata(
                    evidence_type="bank_statement",
                    date="2025-06-15",
                    description="Statement showing subsequent on-time payments",
                ),
            ],
        )
        assert len(req.evidence_metadata) == 1
        assert req.evidence_metadata[0].evidence_type == "bank_statement"

    def test_request_missing_required_fields(self):
        with pytest.raises(ValidationError):
            DisputeLetterRequest(
                letter_type=LetterType.BUREAU_DISPUTE,
                # missing bureau, creditor_name, error_type, etc.
            )


class TestDisputeLetterDraft:
    def test_valid_draft(self):
        draft = DisputeLetterDraft(
            letter_type="bureau_dispute",
            subject_line="Dispute of Inaccurate Balance",
            sections=[
                LetterSection(section_name="introduction", content="I am writing to dispute..."),
                LetterSection(section_name="legal_basis", content="Under FCRA Section 611..."),
            ],
            recipient_info=RecipientInfo(name="Experian"),
            legal_citations=["FCRA Section 611", "FCRA Section 623"],
            summary="Disputing incorrect balance on Chase account.",
        )
        assert len(draft.sections) == 2
        assert draft.recipient_info.name == "Experian"

    def test_draft_requires_minimum_sections(self):
        """Draft must have at least 2 sections."""
        with pytest.raises(ValidationError) as exc_info:
            DisputeLetterDraft(
                letter_type="bureau_dispute",
                subject_line="Test",
                sections=[
                    LetterSection(section_name="intro", content="Only one section"),
                ],
                recipient_info=RecipientInfo(name="Test"),
                summary="Test",
            )
        assert "sections" in str(exc_info.value)

    def test_draft_rejects_missing_subject(self):
        with pytest.raises(ValidationError):
            DisputeLetterDraft(
                letter_type="bureau_dispute",
                sections=[
                    LetterSection(section_name="a", content="x"),
                    LetterSection(section_name="b", content="y"),
                ],
                recipient_info=RecipientInfo(name="Test"),
                summary="Test",
                # missing subject_line
            )

    def test_draft_rejects_empty_section_content(self):
        with pytest.raises(ValidationError):
            LetterSection(section_name="intro", content="")

    def test_draft_allows_optional_legal_citations(self):
        draft = DisputeLetterDraft(
            letter_type="goodwill_adjustment",
            subject_line="Goodwill Request",
            sections=[
                LetterSection(section_name="intro", content="Hello"),
                LetterSection(section_name="request", content="Please consider"),
            ],
            recipient_info=RecipientInfo(name="Chase"),
            summary="Requesting goodwill adjustment",
        )
        assert draft.legal_citations == []


class TestEvidenceMetadata:
    def test_valid_evidence(self):
        e = EvidenceMetadata(
            evidence_type="payment_confirmation",
            date="2025-01-15",
            description="Proof of payment for January 2025",
        )
        assert e.evidence_type == "payment_confirmation"

    def test_evidence_date_optional(self):
        e = EvidenceMetadata(
            evidence_type="id_document",
            description="Government issued photo ID",
        )
        assert e.date is None


class TestAIUsageLog:
    def test_cost_estimation(self):
        cost = _estimate_cost(input_tokens=1000, output_tokens=500)
        expected = (1000 * 3.0 / 1_000_000) + (500 * 15.0 / 1_000_000)
        assert abs(cost - expected) < 0.0001

    def test_usage_log_creation(self):
        log = AIUsageLog(
            model="claude-sonnet-4-5-20250514",
            input_tokens=1500,
            output_tokens=800,
            letter_type="bureau_dispute",
            correlation_id="test-789",
            cost_estimate_usd=0.0165,
        )
        assert log.model == "claude-sonnet-4-5-20250514"
        assert log.timestamp is not None


# ── Prompt template tests ──────────────────────────────────────────────


class TestPromptTemplates:
    @pytest.mark.parametrize("letter_type", [lt.value for lt in LetterType])
    def test_prompt_template_exists(self, letter_type):
        """Every letter type must have a corresponding prompt template file."""
        template = _load_prompt_template(letter_type)
        assert len(template) > 100, f"Template for {letter_type} is suspiciously short"

    @pytest.mark.parametrize("letter_type", [lt.value for lt in LetterType])
    def test_prompt_template_has_placeholders(self, letter_type):
        """Each template must use the expected placeholder variables."""
        template = _load_prompt_template(letter_type)
        required_placeholders = [
            "{creditor_name}",
            "{error_type}",
            "{error_description}",
            "{user_name}",
        ]
        for ph in required_placeholders:
            assert ph in template, f"Template {letter_type} missing placeholder {ph}"

    def test_missing_template_raises_error(self):
        with pytest.raises(AIServiceError) as exc_info:
            _load_prompt_template("nonexistent_type")
        assert exc_info.value.error_code == "PROMPT_TEMPLATE_MISSING"


# ── Tool schema tests ─────────────────────────────────────────────────


class TestToolSchema:
    def test_tool_has_required_fields(self):
        schema = DISPUTE_LETTER_TOOL["input_schema"]
        required = schema["required"]
        assert "letter_type" in required
        assert "subject_line" in required
        assert "sections" in required
        assert "recipient_info" in required
        assert "summary" in required

    def test_sections_requires_min_items(self):
        sections_schema = DISPUTE_LETTER_TOOL["input_schema"]["properties"]["sections"]
        assert sections_schema["minItems"] == 2


# ── CreditAIService interface tests ───────────────────────────────────


class TestCreditAIServiceInterface:
    def test_cannot_instantiate_abstract_class(self):
        with pytest.raises(TypeError):
            CreditAIService()


# ── ClaudeDisputeService retry and failure tests ──────────────────────


def _make_mock_response(tool_input: dict, input_tokens=100, output_tokens=200):
    """Create a mock anthropic API response with a tool_use block."""
    tool_use_block = SimpleNamespace(
        type="tool_use",
        id="test-id",
        name="submit_dispute_letter_draft",
        input=tool_input,
    )
    usage = SimpleNamespace(input_tokens=input_tokens, output_tokens=output_tokens)
    return SimpleNamespace(
        content=[tool_use_block],
        stop_reason="tool_use",
        usage=usage,
    )


def _valid_tool_output():
    return {
        "letter_type": "bureau_dispute",
        "subject_line": "Dispute of Inaccurate Item",
        "sections": [
            {"section_name": "introduction", "content": "I am writing to dispute..."},
            {"section_name": "legal_basis", "content": "Under FCRA Section 611..."},
        ],
        "recipient_info": {"name": "Experian"},
        "legal_citations": ["FCRA Section 611"],
        "summary": "Disputing incorrect balance on account ending 1234.",
    }


def _make_request():
    return DisputeLetterRequest(
        letter_type=LetterType.BUREAU_DISPUTE,
        bureau="experian",
        creditor_name="Chase Bank",
        account_number_last4="1234",
        error_type="incorrect_balance",
        error_description="Balance reported incorrectly",
        user_name="John Doe",
        correlation_id="test-retry-123",
    )


class TestClaudeDisputeServiceRetry:
    def test_successful_generation(self):
        """Valid tool output should parse into DisputeLetterDraft."""
        service = ClaudeDisputeService(api_key="test-key", model="test-model")
        mock_response = _make_mock_response(_valid_tool_output())

        with patch.object(service._client.messages, "create", return_value=mock_response):
            result = asyncio.run(
                service.generate_dispute_letter(_make_request())
            )

        assert isinstance(result, DisputeLetterDraft)
        assert result.letter_type == "bureau_dispute"
        assert len(result.sections) == 2

    def test_retries_on_schema_failure_then_succeeds(self):
        """First attempt has invalid output, second succeeds."""
        service = ClaudeDisputeService(api_key="test-key", model="test-model", max_retries=1)

        invalid_output = {"letter_type": "bureau_dispute"}  # missing required fields
        valid_output = _valid_tool_output()

        call_count = 0

        def mock_create(**kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return _make_mock_response(invalid_output)
            return _make_mock_response(valid_output)

        with patch.object(service._client.messages, "create", side_effect=mock_create):
            result = asyncio.run(
                service.generate_dispute_letter(_make_request())
            )

        assert isinstance(result, DisputeLetterDraft)
        assert call_count == 2

    def test_raises_after_exhausting_retries(self):
        """Should raise AIServiceError after all retries fail."""
        service = ClaudeDisputeService(api_key="test-key", model="test-model", max_retries=1)

        invalid_output = {"letter_type": "bureau_dispute"}  # always invalid

        with patch.object(
            service._client.messages,
            "create",
            return_value=_make_mock_response(invalid_output),
        ):
            with pytest.raises(AIServiceError) as exc_info:
                asyncio.run(
                    service.generate_dispute_letter(_make_request())
                )

        assert exc_info.value.error_code == "AI_GENERATION_FAILED"
        assert exc_info.value.retries_attempted == 2

    def test_handles_no_tool_use_block(self):
        """If Claude returns no tool_use block, should raise."""
        service = ClaudeDisputeService(api_key="test-key", model="test-model", max_retries=0)

        text_block = SimpleNamespace(type="text", text="Sorry I cannot help")
        usage = SimpleNamespace(input_tokens=50, output_tokens=20)
        response = SimpleNamespace(
            content=[text_block],
            stop_reason="end_turn",
            usage=usage,
        )

        with patch.object(service._client.messages, "create", return_value=response):
            with pytest.raises(AIServiceError) as exc_info:
                asyncio.run(
                    service.generate_dispute_letter(_make_request())
                )

        assert "tool_use" in str(exc_info.value)

    def test_handles_api_timeout(self):
        """API timeout should be caught and retried."""
        import anthropic

        service = ClaudeDisputeService(api_key="test-key", model="test-model", max_retries=1)

        call_count = 0

        def mock_create(**kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise anthropic.APITimeoutError(request=MagicMock())
            return _make_mock_response(_valid_tool_output())

        with patch.object(service._client.messages, "create", side_effect=mock_create):
            result = asyncio.run(
                service.generate_dispute_letter(_make_request())
            )

        assert isinstance(result, DisputeLetterDraft)
        assert call_count == 2

    def test_token_usage_logged(self, caplog):
        """Token usage should be logged for every API call."""
        import logging

        service = ClaudeDisputeService(api_key="test-key", model="test-model")
        mock_response = _make_mock_response(_valid_tool_output(), input_tokens=500, output_tokens=300)

        with caplog.at_level(logging.INFO, logger="app.services.ai.claude"):
            with patch.object(service._client.messages, "create", return_value=mock_response):
                asyncio.run(
                    service.generate_dispute_letter(_make_request())
                )

        assert any("AI usage" in msg for msg in caplog.messages)
        assert any("input=500" in msg for msg in caplog.messages)
        assert any("output=300" in msg for msg in caplog.messages)
