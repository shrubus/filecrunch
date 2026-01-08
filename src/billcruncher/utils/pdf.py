"""Utilities to extract text, parse, and visualize bills' PDFs"""

from pathlib import Path

import pdfplumber


def extract_pdf_text(pdf_path: str | Path) -> str:
    """
    Extracts all text from bill pdf into a single string.
    Returns lower case string.
    """

    pdf_path = Path(pdf_path)
    if not pdf_path.is_file() or pdf_path.suffix != ".pdf":
        return ""
    with pdfplumber.open(pdf_path) as pdf:
        text = [page.extract_text() or "" for page in pdf.pages]
    return "\n".join(text).lower()
