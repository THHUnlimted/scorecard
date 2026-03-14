"""Mapping from bureau-specific terminology to Account/PaymentStatus enum values.

Bureau reports use varied terminology for the same concepts. This module
provides a canonical mapping.
"""

import re

# ─── Account Type Mapping ─────────────────────────────────────────────

# Each key is a regex pattern (case-insensitive) that maps to an AccountType value
_ACCOUNT_TYPE_PATTERNS: list[tuple[re.Pattern, str]] = [
    # Credit cards / revolving
    (re.compile(r"(?:credit\s*card|bank\s*card|revolving|charge\s*card)", re.IGNORECASE), "credit_card"),
    # Auto loans
    (re.compile(r"(?:auto(?:mobile)?\s*loan|auto\s*finance|vehicle\s*loan|car\s*loan)", re.IGNORECASE), "auto_loan"),
    # Mortgage
    (re.compile(r"(?:mortgage|real\s*estate|home\s*loan|conventional\s*real)", re.IGNORECASE), "mortgage"),
    # Student loans
    (re.compile(r"(?:student\s*loan|education(?:\s*loan)?|federal\s*student)", re.IGNORECASE), "student_loan"),
    # Personal loans
    (re.compile(r"(?:personal\s*loan|unsecured\s*loan|installment\s*loan|signature\s*loan)", re.IGNORECASE), "personal_loan"),
    # Home equity
    (re.compile(r"(?:home\s*equity|heloc|home\s*equity\s*line)", re.IGNORECASE), "home_equity"),
    # Collections
    (re.compile(r"(?:collection|collections|debt\s*buyer|collection\s*agency)", re.IGNORECASE), "collection"),
]


def map_account_type(raw_type: str) -> str:
    """Map a bureau-reported account type to an AccountType enum value.

    Args:
        raw_type: Raw account type string from the credit report.

    Returns:
        AccountType enum value string (e.g., "credit_card", "auto_loan").
    """
    raw_type = raw_type.strip()
    for pattern, account_type in _ACCOUNT_TYPE_PATTERNS:
        if pattern.search(raw_type):
            return account_type

    # Common shorthand checks
    raw_lower = raw_type.lower()
    if raw_lower in ("revolving", "rev"):
        return "credit_card"
    if raw_lower in ("installment", "inst"):
        return "personal_loan"
    if raw_lower in ("open", "line of credit"):
        return "other"

    return "other"


# ─── Payment Status Mapping ──────────────────────────────────────────

_PAYMENT_STATUS_PATTERNS: list[tuple[re.Pattern, str]] = [
    # Current / good standing
    (re.compile(r"(?:current|pays?\s*as\s*agreed|paid\s*as\s*agreed|open/never\s*late|never\s*late|^ok$)", re.IGNORECASE), "current"),
    # Charge-off (check before collection — charge-off is more specific)
    (re.compile(r"(?:charge[\s-]*off|charged[\s-]*off|profit\s*and\s*loss)", re.IGNORECASE), "charge_off"),
    # Collection
    (re.compile(r"(?:collection|sent\s*to\s*collections|placed\s*for\s*collection)", re.IGNORECASE), "collection"),
    # Late payments — ordered from most to least severe
    (re.compile(r"180\+?\s*days?\s*(?:late|past\s*due)", re.IGNORECASE), "late_180"),
    (re.compile(r"150\s*days?\s*(?:late|past\s*due)", re.IGNORECASE), "late_150"),
    (re.compile(r"120\s*days?\s*(?:late|past\s*due)", re.IGNORECASE), "late_120"),
    (re.compile(r"90\s*days?\s*(?:late|past\s*due)", re.IGNORECASE), "late_90"),
    (re.compile(r"60\s*days?\s*(?:late|past\s*due)", re.IGNORECASE), "late_60"),
    (re.compile(r"30\s*days?\s*(?:late|past\s*due)", re.IGNORECASE), "late_30"),
    # Closed
    (re.compile(r"(?:closed|account\s*closed|paid\s*and\s*closed|transferred)", re.IGNORECASE), "closed"),
]


def map_payment_status(raw_status: str) -> str:
    """Map a bureau-reported payment status to a PaymentStatus enum value.

    Args:
        raw_status: Raw status string from the credit report.

    Returns:
        PaymentStatus enum value string (e.g., "current", "late_30").
    """
    raw_status = raw_status.strip()
    for pattern, status in _PAYMENT_STATUS_PATTERNS:
        if pattern.search(raw_status):
            return status

    return "current"  # Default to current if unrecognized


# ─── Payment History Symbol Counting ─────────────────────────────────

# Symbols that indicate late payments in payment history grids
_LATE_30_SYMBOLS = {"30", "1"}  # "1" = 30 days late in some bureau formats
_LATE_60_SYMBOLS = {"60", "2"}
_LATE_90_PLUS_SYMBOLS = {"90", "120", "150", "180", "3", "4", "5", "6", "CO", "CL"}

# Symbols indicating on-time / not applicable
_OK_SYMBOLS = {"OK", "C", "0", "-", "*", "X", "✓", "✔"}


def count_late_payments(
    payment_history: list[str],
) -> tuple[int, int, int]:
    """Count 30/60/90+ day late payments from a payment history symbol list.

    Args:
        payment_history: List of payment status symbols from the report's
            month-by-month history grid (e.g., ["OK", "OK", "30", "60", "OK"]).

    Returns:
        Tuple of (late_30_count, late_60_count, late_90_plus_count).
    """
    late_30 = 0
    late_60 = 0
    late_90 = 0

    for symbol in payment_history:
        s = symbol.strip().upper()
        if s in _LATE_30_SYMBOLS:
            late_30 += 1
        elif s in _LATE_60_SYMBOLS:
            late_60 += 1
        elif s in _LATE_90_PLUS_SYMBOLS:
            late_90 += 1
        # OK symbols and empty strings are ignored

    return late_30, late_60, late_90


# ─── Payment History Symbol Extraction ─────────────────────────────

# Patterns that produce false-positive matches in payment grids.
# Dates (01/30/2025, Jan 30) and dollar amounts ($30) contain numbers
# that look like 30/60/90-day-late indicators but are not.
_FALSE_POSITIVE_PATTERNS = [
    re.compile(r'\d{1,2}/\d{1,2}/\d{4}'),                  # MM/DD/YYYY
    re.compile(r'\d{1,2}/\d{1,2}'),                          # MM/DD
    re.compile(r'\d{1,2}/\d{4}'),                             # MM/YYYY
    re.compile(                                               # Mon DD, January 30
        r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?[ \t]+\d{1,2}\b',
        re.IGNORECASE,
    ),
    re.compile(r'\$\s*[\d,]+\.?\d*'),                         # $30, $1,530.00
]

_PAYMENT_SYMBOL_RE = re.compile(r'\b(30|60|90|120|150|180|CO)\b')


def extract_payment_symbols(text: str) -> list[str]:
    """Extract late-payment symbols from text, filtering dates and amounts.

    Strips date patterns (MM/DD/YYYY, Mon DD) and dollar amounts ($30)
    before searching, so that "30" in "Jan 30" or "$30" is not
    misinterpreted as a 30-day-late indicator.

    Returns a list of symbol strings suitable for ``count_late_payments()``.
    """
    cleaned = text
    for pattern in _FALSE_POSITIVE_PATTERNS:
        cleaned = pattern.sub(' ', cleaned)
    return _PAYMENT_SYMBOL_RE.findall(cleaned)


# ─── Scoring Model Mapping ───────────────────────────────────────────

def map_scoring_model(raw_model: str, bureau: str) -> str:
    """Map a bureau-reported scoring model to a ScoringModel enum value.

    Args:
        raw_model: Raw scoring model string from the report.
        bureau: The bureau name for context.

    Returns:
        ScoringModel enum value string.
    """
    raw_lower = raw_model.lower()

    if "vantage" in raw_lower:
        if "4" in raw_lower:
            return "vantage_4"
        return "vantage_3"

    if "fico" in raw_lower:
        if "auto" in raw_lower:
            return "fico_auto_8"
        if "bankcard" in raw_lower:
            return "fico_bankcard_8"
        # Try to detect FICO version
        for version in ["2", "4", "5", "8"]:
            if version in raw_lower:
                return f"fico_{version}"
        return "fico_8"  # Default FICO version

    # Bureau-specific defaults when model isn't specified
    if bureau == "equifax":
        return "fico_8"
    if bureau == "transunion":
        return "vantage_3"
    if bureau == "experian":
        return "fico_8"

    return "fico_8"
