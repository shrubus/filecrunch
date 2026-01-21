"""Utilities to extract text from bills' PDFs"""

from pathlib import Path

import pdfplumber

from billcruncher.core.text import normalize_pdf_text


class ExtractionError(Exception):
    """Raised when PDF text cannot be extracted."""


def extract_pdf_text(pdf_path: str | Path) -> str:
    """
    Extracts all text from bill pdf into a single string.
    Returns lower case string.
    """

    pdf_path = Path(pdf_path)

    if not pdf_path.is_file() or pdf_path.suffix.lower() != ".pdf":
        raise ExtractionError(f"Invalid PDF file: {pdf_path.absolute()}")

    try:
        with pdfplumber.open(pdf_path) as pdf:
            text = "\n".join(page.extract_text() or "" for page in pdf.pages).lower()
    except Exception as exc:
        raise ExtractionError(
            f"Failed to extract content from: {pdf_path.absolute()}"
        ) from exc

    if not text.strip():
        raise ExtractionError(f"No extractable text in: {pdf_path.absolute()}")

    return normalize_pdf_text(text)
