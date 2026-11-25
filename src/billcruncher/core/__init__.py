"""
Public API surface for core layer: hashing, input reading, text normalization and search,
path sanitization
"""

# Domain utilities
from .hash import hash_file_content
from .input import extract_pdf_text, PdfReadingError
from .text import normalize_pdf_text, is_word_in_text, TextNormalizationError
from .path import sanitize_filesystem_name, FilesystemNameError

__all__ = [
    #
    # Exceptions (public)
    "TextNormalizationError",
    "FilesystemNameError",
    "PdfReadingError",
    #
    # Domain utilities
    "hash_file_content",
    "extract_pdf_text",
    "normalize_pdf_text",
    "is_word_in_text",
    "sanitize_filesystem_name",
]
