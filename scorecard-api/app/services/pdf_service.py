"""PDF conversion service via Gotenberg.

Converts DOCX documents to PDF by posting to Gotenberg's LibreOffice
conversion endpoint.  Gotenberg runs as a Docker container:
    docker run --rm -p 3001:3000 gotenberg/gotenberg:8
"""

import logging
from pathlib import Path

import httpx

logger = logging.getLogger(__name__)

GOTENBERG_TIMEOUT = 30.0


class GotenbergError(Exception):
    """Raised when Gotenberg conversion fails."""

    def __init__(self, message: str, status_code: int | None = None):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class GotenbergPdfService:
    """Converts DOCX documents to PDF via Gotenberg HTTP API."""

    def __init__(self, gotenberg_url: str) -> None:
        self._url = gotenberg_url.rstrip("/")
        self._convert_endpoint = f"{self._url}/forms/libreoffice/convert"

    def convert_docx_to_pdf(self, docx_path: str, pdf_path: str) -> None:
        """Convert a DOCX file to PDF and write result to pdf_path.

        Raises:
            FileNotFoundError: If the DOCX source file does not exist.
            GotenbergError: On conversion failure, timeout, or connection error.
        """
        docx_file = Path(docx_path)
        if not docx_file.exists():
            raise FileNotFoundError(f"DOCX file not found: {docx_path}")

        try:
            with open(docx_path, "rb") as f:
                response = httpx.post(
                    self._convert_endpoint,
                    files={
                        "files": (
                            docx_file.name,
                            f,
                            "application/vnd.openxmlformats-officedocument"
                            ".wordprocessingml.document",
                        )
                    },
                    timeout=GOTENBERG_TIMEOUT,
                )

            if response.status_code != 200:
                raise GotenbergError(
                    f"Gotenberg returned {response.status_code}: {response.text}",
                    status_code=response.status_code,
                )

            pdf_file = Path(pdf_path)
            pdf_file.parent.mkdir(parents=True, exist_ok=True)
            pdf_file.write_bytes(response.content)

            logger.info("PDF converted: %s -> %s", docx_path, pdf_path)

        except httpx.TimeoutException as exc:
            raise GotenbergError(
                f"Gotenberg timed out after {GOTENBERG_TIMEOUT}s"
            ) from exc
        except httpx.ConnectError as exc:
            raise GotenbergError(
                f"Cannot connect to Gotenberg at {self._url}"
            ) from exc
