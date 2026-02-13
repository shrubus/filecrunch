"""Utilities to extract text from bills' PDFs"""

from pathlib import Path

import pdfplumber

from billcruncher.core.utils import normalize_pdf_text

from .exceptions import ParsingException


class PdfReadingError(ParsingException):
    """Raised when PDF text cannot be extracted."""


def extract_pdf_text(pdf_path: str | Path, pdf_path_str: str) -> str:
    """
    Extracts all text from bill pdf into a single string.
    Returns lower case string.
    """

    pdf_path = Path(pdf_path)

    if not pdf_path.is_file() or pdf_path.suffix.lower() != ".pdf":
        raise PdfReadingError(f"Invalid PDF file: {pdf_path_str}")

    try:
        with pdfplumber.open(pdf_path) as pdf:
            text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    except Exception as exc:
        raise PdfReadingError(
            f"Failed to extract content from: {pdf_path_str}"
        ) from exc

    if not text.strip():
        raise PdfReadingError(f"No extractable text in: {pdf_path_str}")

    return normalize_pdf_text(text)
