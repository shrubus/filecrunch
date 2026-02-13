"""
Domain utility API for BillCruncher.

This namespace exposes stable helper functions used across the domain layer.
"""

from .hash import hash_pdf
from .text import is_word_in_text, normalize_pdf_text, TextNormalizationError
from .path import sanitize_filesystem_name, FilesystemNameError

__all__ = [
    "hash_pdf",
    "is_word_in_text",
    "normalize_pdf_text",
    "TextNormalizationError",
    "sanitize_filesystem_name",
    "FilesystemNameError",
]
