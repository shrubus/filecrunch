"""
Public API surface for the BillCruncher domain layer.

This module exposes only the stable, high-level domain concepts:
- Domain models (BaseFields and related exceptions)
- Domain utilities (hashing, text normalization, path sanitization)

All other modules under `core` are internal implementation details.
"""

# Exceptions (public)
from .models.schema import MissingFieldException
from .utils import TextNormalizationError, FilesystemNameError

# Domain models
from .models.schema import BaseFields

# Domain utilities
from .utils.hash import hash_pdf
from .utils.text import normalize_pdf_text
from .utils.path import sanitize_filesystem_name

__all__ = [
    #
    # Exceptions (public)
    "MissingFieldException",
    "TextNormalizationError",
    "FilesystemNameError",
    #
    # Domain models
    "BaseFields",
    #
    # Domain utilities
    "hash_pdf",
    "normalize_pdf_text",
    "TextNormalizationError",
    "sanitize_filesystem_name",
    "FilesystemNameError",
]
