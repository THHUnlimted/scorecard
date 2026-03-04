"""Concrete ComplianceValidator implementation.

Deterministic compliance validation using YAML-configured phrase lists
and regex patterns.  No AI judgment — pure code gates per COMPLIANCE.md.

Fulfills the ComplianceValidator ABC from base.py (Step 2-patch).
"""

import re
from pathlib import Path
from typing import Union

import yaml

from app.schemas.ai import DisputeLetterDraft
from app.services.compliance.base import ComplianceResult, ComplianceValidator, ContentType

_DEFAULT_CONFIG_PATH = Path(__file__).parent / "prohibited_phrases.yaml"


class CROAComplianceValidator(ComplianceValidator):
    """CROA-compliant dispute letter validator.

    Scans letter drafts for:
      1. Guarantee language  — outcome promises prohibited by CROA
      2. Prohibited phrases  — credit repair terminology, CPN fraud, etc.
      3. Prohibited actions   — disputing known-accurate items, identity fraud, etc.

    Configuration is loaded from a YAML file — not hardcoded in application code.
    Every prohibited phrase category is independently testable with pytest.
    """

    def __init__(self, config_path: Union[str, Path, None] = None) -> None:
        if config_path is None:
            config_path = _DEFAULT_CONFIG_PATH
        self._config_path = Path(config_path)
        self._config = self._load_config()
        self._compiled_patterns: dict[str, list[re.Pattern[str]]] = (
            self._compile_patterns()
        )

    def _load_config(self) -> dict:
        with open(self._config_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)

    def _compile_patterns(self) -> dict[str, list[re.Pattern[str]]]:
        """Pre-compile all regex patterns for performance."""
        compiled: dict[str, list[re.Pattern[str]]] = {}
        for category in ("guarantee_language", "prohibited_actions", "simulation_language", "diagnostic_language"):
            patterns = self._config.get(category, {}).get("patterns", [])
            compiled[category] = [
                re.compile(p, re.IGNORECASE) for p in patterns
            ]
        return compiled

    # ------------------------------------------------------------------
    # Public interface (fulfils ComplianceValidator ABC)
    # ------------------------------------------------------------------

    def validate_draft(self, draft: DisputeLetterDraft) -> ComplianceResult:
        """Validate a dispute letter draft against all compliance rules.

        Returns ComplianceResult with passed=True only when zero violations
        are found across all categories.
        """
        violations: list[str] = []

        text_content = self._extract_text(draft)

        # 1. Guarantee language — phrases
        violations.extend(
            self._check_phrases(
                text_content,
                "guarantee_language",
                "Guarantee language violation",
            )
        )

        # 2. Guarantee language — regex patterns
        violations.extend(
            self._check_patterns(
                text_content,
                "guarantee_language",
                "Guarantee language pattern violation",
            )
        )

        # 3. Prohibited phrases
        violations.extend(
            self._check_phrases(
                text_content,
                "prohibited_phrases",
                "Prohibited phrase",
            )
        )

        # 4. Prohibited action references — regex patterns
        violations.extend(
            self._check_patterns(
                text_content,
                "prohibited_actions",
                "Prohibited action reference",
            )
        )

        passed = len(violations) == 0
        return ComplianceResult(passed=passed, violations=violations)

    def validate_text(self, text: str, content_type: ContentType) -> ComplianceResult:
        """Validate free-form text against compliance rules.

        Routes to the appropriate rule set based on content_type.
        """
        violations: list[str] = []

        if content_type == ContentType.SIMULATION_LANGUAGE:
            # Check simulation-specific language
            violations.extend(
                self._check_phrases(text, "simulation_language", "Simulation language violation")
            )
            violations.extend(
                self._check_patterns(text, "simulation_language", "Simulation language pattern violation")
            )
            # Also check guarantee language (applies to all content types)
            violations.extend(
                self._check_phrases(text, "guarantee_language", "Guarantee language violation")
            )
            violations.extend(
                self._check_patterns(text, "guarantee_language", "Guarantee language pattern violation")
            )
        elif content_type == ContentType.PATH_RECOMMENDATION:
            # Path recommendations use same rules as simulation language
            violations.extend(
                self._check_phrases(text, "simulation_language", "Simulation language violation")
            )
            violations.extend(
                self._check_patterns(text, "simulation_language", "Simulation language pattern violation")
            )
            violations.extend(
                self._check_phrases(text, "guarantee_language", "Guarantee language violation")
            )
            violations.extend(
                self._check_patterns(text, "guarantee_language", "Guarantee language pattern violation")
            )
        elif content_type == ContentType.DIAGNOSTIC_LANGUAGE:
            # Diagnostic-specific language
            violations.extend(
                self._check_phrases(text, "diagnostic_language", "Diagnostic language violation")
            )
            violations.extend(
                self._check_patterns(text, "diagnostic_language", "Diagnostic language pattern violation")
            )
            # Superset: simulation language
            violations.extend(
                self._check_phrases(text, "simulation_language", "Simulation language violation")
            )
            violations.extend(
                self._check_patterns(text, "simulation_language", "Simulation language pattern violation")
            )
            # Superset: guarantee language
            violations.extend(
                self._check_phrases(text, "guarantee_language", "Guarantee language violation")
            )
            violations.extend(
                self._check_patterns(text, "guarantee_language", "Guarantee language pattern violation")
            )
        elif content_type == ContentType.DISPUTE_LETTER:
            # Same checks as validate_draft but on raw text
            violations.extend(
                self._check_phrases(text, "guarantee_language", "Guarantee language violation")
            )
            violations.extend(
                self._check_patterns(text, "guarantee_language", "Guarantee language pattern violation")
            )
            violations.extend(
                self._check_phrases(text, "prohibited_phrases", "Prohibited phrase")
            )
            violations.extend(
                self._check_patterns(text, "prohibited_actions", "Prohibited action reference")
            )

        return ComplianceResult(passed=len(violations) == 0, violations=violations)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _extract_text(draft: DisputeLetterDraft) -> str:
        """Collect all scannable text from a draft into a single string."""
        parts = [draft.subject_line, draft.summary]
        for section in draft.sections:
            parts.append(section.content)
        return "\n".join(parts)

    def _check_phrases(
        self, text: str, category: str, prefix: str
    ) -> list[str]:
        """Case-insensitive substring check for prohibited phrases."""
        violations: list[str] = []
        phrases = self._config.get(category, {}).get("phrases", [])
        text_lower = text.lower()
        for phrase in phrases:
            if phrase.lower() in text_lower:
                violations.append(
                    f"{prefix}: '{phrase}' found in letter content"
                )
        return violations

    def _check_patterns(
        self, text: str, category: str, prefix: str
    ) -> list[str]:
        """Regex pattern matching for context-dependent violations."""
        violations: list[str] = []
        patterns = self._compiled_patterns.get(category, [])
        for pattern in patterns:
            match = pattern.search(text)
            if match:
                violations.append(
                    f"{prefix}: matched '{match.group()}' in letter content"
                )
        return violations
