"""Bureau detection from credit report text.

Uses regex patterns to identify which credit bureau generated the report.
"""

import re


# Patterns ordered by specificity — most unique identifiers first
_EQUIFAX_PATTERNS = [
    re.compile(r"Equifax\s+Credit\s+Report", re.IGNORECASE),
    re.compile(r"Equifax\s+Information\s+Services", re.IGNORECASE),
    re.compile(r"equifax\.com", re.IGNORECASE),
    re.compile(r"Equifax\s+Credit\s+Score", re.IGNORECASE),
]

_TRANSUNION_PATTERNS = [
    re.compile(r"transunion\.com", re.IGNORECASE),
    re.compile(r"TU(?:CONSUMER|CJMWEB)", re.IGNORECASE),
    re.compile(r"Trans\s*Union\s+LLC", re.IGNORECASE),
    re.compile(r"TransUnion\s+Credit\s+Report", re.IGNORECASE),
    re.compile(r"Personal\s+Credit\s+Report\s+for:", re.IGNORECASE),
    re.compile(r"provided\s+to\s+TransUnion", re.IGNORECASE),
]

_EXPERIAN_PATTERNS = [
    re.compile(r"experian\.com", re.IGNORECASE),
    re.compile(r"usa\.experian\.com", re.IGNORECASE),
    re.compile(r"Experian\s+Credit\s+Report", re.IGNORECASE),
    re.compile(r"Experian\s+Information\s+Solutions", re.IGNORECASE),
]


def detect_bureau(text: str) -> str | None:
    """Detect which bureau generated the credit report.

    Args:
        text: Extracted text from a PDF credit report.

    Returns:
        One of "equifax", "transunion", "experian", or None if
        the bureau cannot be determined.

    Raises:
        ValueError: If multiple bureaus are detected in the same report.
    """
    matches: set[str] = set()

    for pattern in _EQUIFAX_PATTERNS:
        if pattern.search(text):
            matches.add("equifax")
            break

    for pattern in _TRANSUNION_PATTERNS:
        if pattern.search(text):
            matches.add("transunion")
            break

    for pattern in _EXPERIAN_PATTERNS:
        if pattern.search(text):
            matches.add("experian")
            break

    if len(matches) > 1:
        raise ValueError(
            f"Multiple bureaus detected in the same report: {sorted(matches)}. "
            "Please upload individual bureau reports separately."
        )

    return matches.pop() if matches else None
