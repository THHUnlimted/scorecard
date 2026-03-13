"""Credit report PDF parser package.

Parses credit reports from Equifax, TransUnion, and Experian into
structured Account/Score data using regex and pattern matching.
No AI tokens consumed during parsing.
"""

from app.services.report_parser.models import (
    ParsedAccount,
    ParsedInquiry,
    ParsedReport,
    ParsedScore,
)
from app.services.report_parser.bureau_detection import detect_bureau
from app.services.report_parser.base_parser import BaseBureauParser
from app.services.report_parser.equifax_parser import EquifaxParser
from app.services.report_parser.transunion_parser import TransUnionParser
from app.services.report_parser.experian_parser import ExperianParser

__all__ = [
    "ParsedAccount",
    "ParsedInquiry",
    "ParsedReport",
    "ParsedScore",
    "detect_bureau",
    "BaseBureauParser",
    "EquifaxParser",
    "TransUnionParser",
    "ExperianParser",
    "parse_credit_report",
]


def parse_credit_report(text: str, bureau: str | None = None) -> ParsedReport:
    """Parse a credit report text into structured data.

    Args:
        text: Extracted text from a credit report PDF.
        bureau: Optional bureau override. If None, auto-detected from text.

    Returns:
        ParsedReport with accounts, scores, and inquiries.

    Raises:
        ValueError: If bureau cannot be detected or is unsupported.
    """
    if bureau is None:
        bureau = detect_bureau(text)
    if bureau is None:
        raise ValueError(
            "Could not detect which bureau this report is from. "
            "Please ensure you are uploading a credit report PDF from "
            "Equifax, TransUnion, or Experian."
        )

    parser_map = {
        "equifax": EquifaxParser,
        "transunion": TransUnionParser,
        "experian": ExperianParser,
    }

    parser_cls = parser_map.get(bureau)
    if parser_cls is None:
        raise ValueError(f"Unsupported bureau: {bureau}")

    parser = parser_cls()
    return parser.parse(text)
