"""
Public API surface for core utilities.

Only stable, high-level functions and exceptions are exposed here.
All other modules under `core` are internal implementation details.
"""

from .hash import hash_pdf
from .text import normalize_pdf_text, TextNormalizationError


__all__ = [
    "hash_pdf",
    "normalize_pdf_text",
    "TextNormalizationError",
]
