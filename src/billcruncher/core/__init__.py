"""
Public API surface for core layer: hashing, text normalization and search, path sanitization
"""

# Domain utilities
from .hash import gen_id
from .text import normalize_pdf_text, is_word_in_text, TextNormalizationError
from .path import sanitize_filesystem_name, FilesystemNameError

__all__ = [
    #
    # Exceptions (public)
    "TextNormalizationError",
    "FilesystemNameError",
    #
    # Domain utilities
    "gen_id",
    "normalize_pdf_text",
    "is_word_in_text",
    "sanitize_filesystem_name",
]
