# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""PDF-specific input adapter."""

from pathlib import Path

import pdfplumber

from filecrunch.exceptions import FileCrunchError

from .text import normalize_text


class InputReadingError(FileCrunchError):
    """Raised when file text cannot be extracted."""


def extract_pdf_text(pdf_path: Path) -> str:
    """
    Extract all text from a PDF file into a single string.
    Returns lower case string.
    """

    if not pdf_path.is_file() or pdf_path.suffix.lower() != ".pdf":
        raise InputReadingError(f"Invalid PDF file: {pdf_path}")

    try:
        with pdfplumber.open(pdf_path) as pdf:
            text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    except Exception as exc:
        raise InputReadingError(f"Failed to extract content from: {pdf_path}") from exc

    if not text.strip():
        raise InputReadingError(f"No extractable text in: {pdf_path}")

    return normalize_text(text)
