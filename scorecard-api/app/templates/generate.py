"""Generate canonical DOCX templates for the five dispute letter types.

Templates contain Jinja2 variable placeholders ({{ var }}) that docform
fills at render time.  No loops or conditionals — the LetterService
pre-formats section content before passing it to the template.

Call generate_all_templates() to create or overwrite all templates.
"""

from pathlib import Path

from docx import Document
from docx.shared import Pt

TEMPLATE_DIR = Path(__file__).parent / "disputes"


def _add_text(doc: Document, text: str, bold: bool = False, size: int = 11) -> None:
    """Add a paragraph with styled text."""
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = bold
    run.font.size = Pt(size)
    run.font.name = "Times New Roman"


def _build_standard_letter(
    doc: Document,
    *,
    has_legal_citations: bool = True,
    closing_note: str = "",
) -> None:
    """Build the standard letter body structure.

    All templates share this structure:
      date -> addresses -> subject -> body -> optional legal citations -> closing
    """
    # Date
    _add_text(doc, "{{ date }}")
    doc.add_paragraph()

    # Sender
    _add_text(doc, "{{ user_name }}")
    _add_text(doc, "{{ user_address }}")
    doc.add_paragraph()

    # Recipient
    _add_text(doc, "{{ recipient_name }}")
    _add_text(doc, "{{ recipient_department }}")
    _add_text(doc, "{{ recipient_address }}")
    doc.add_paragraph()

    # Subject
    _add_text(doc, "Re: {{ subject_line }}", bold=True)
    doc.add_paragraph()

    # Salutation
    _add_text(doc, "Dear {{ recipient_name }},")
    doc.add_paragraph()

    # Body — pre-formatted sections from LetterService
    _add_text(doc, "{{ body_content }}")
    doc.add_paragraph()

    # Account reference
    _add_text(
        doc,
        "Account Reference: {{ creditor_name }} "
        "ending in {{ account_number_last4 }}",
    )
    doc.add_paragraph()

    # Legal citations (optional)
    if has_legal_citations:
        _add_text(doc, "Legal References: {{ legal_citations_text }}", size=10)
        doc.add_paragraph()

    # Optional closing note
    if closing_note:
        _add_text(doc, closing_note)
        doc.add_paragraph()

    # Closing
    _add_text(doc, "Sincerely,")
    doc.add_paragraph()
    _add_text(doc, "{{ user_name }}")


def generate_bureau_dispute() -> None:
    """Bureau dispute — formal, FCRA-citing."""
    doc = Document()
    _build_standard_letter(doc, has_legal_citations=True)
    doc.save(str(TEMPLATE_DIR / "bureau_dispute.docx"))


def generate_goodwill_adjustment() -> None:
    """Goodwill adjustment — conciliatory, appreciative."""
    doc = Document()
    _build_standard_letter(doc, has_legal_citations=False)
    doc.save(str(TEMPLATE_DIR / "goodwill_adjustment.docx"))


def generate_cfpb_complaint() -> None:
    """CFPB complaint — factual, assertive."""
    doc = Document()

    # CFPB has a slightly different header
    _add_text(doc, "{{ date }}")
    doc.add_paragraph()
    _add_text(doc, "{{ user_name }}")
    _add_text(doc, "{{ user_address }}")
    doc.add_paragraph()

    _add_text(doc, "Consumer Financial Protection Bureau", bold=True, size=14)
    _add_text(doc, "{{ recipient_address }}")
    doc.add_paragraph()

    _add_text(doc, "Re: {{ subject_line }}", bold=True)
    doc.add_paragraph()

    _add_text(doc, "{{ body_content }}")
    doc.add_paragraph()

    _add_text(
        doc,
        "Company: {{ creditor_name }} | "
        "Account ending in: {{ account_number_last4 }}",
    )
    doc.add_paragraph()

    _add_text(doc, "Legal References: {{ legal_citations_text }}", size=10)
    doc.add_paragraph()

    _add_text(doc, "Sincerely,")
    doc.add_paragraph()
    _add_text(doc, "{{ user_name }}")

    doc.save(str(TEMPLATE_DIR / "cfpb_complaint.docx"))


def generate_adverse_action_response() -> None:
    """Adverse action response — formal, rights-citing."""
    doc = Document()
    _build_standard_letter(doc, has_legal_citations=True)
    doc.save(str(TEMPLATE_DIR / "adverse_action_response.docx"))


def generate_pay_for_delete() -> None:
    """Pay-for-delete — professional, negotiating."""
    doc = Document()
    _build_standard_letter(
        doc,
        has_legal_citations=False,
        closing_note=(
            "This proposal is contingent upon receipt of a written agreement "
            "to delete the referenced tradeline upon satisfaction of the "
            "terms above."
        ),
    )
    doc.save(str(TEMPLATE_DIR / "pay_for_delete.docx"))


def generate_all_templates() -> list[str]:
    """Generate all five canonical DOCX templates.

    Returns list of generated file paths.
    """
    TEMPLATE_DIR.mkdir(parents=True, exist_ok=True)

    generators = [
        generate_bureau_dispute,
        generate_goodwill_adjustment,
        generate_cfpb_complaint,
        generate_adverse_action_response,
        generate_pay_for_delete,
    ]

    paths = []
    for gen in generators:
        gen()
        name = gen.__name__.replace("generate_", "") + ".docx"
        paths.append(str(TEMPLATE_DIR / name))

    return paths


if __name__ == "__main__":
    generated = generate_all_templates()
    for p in generated:
        print(f"Generated: {p}")
