# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Public API surface for core layer: hashing, input reading, text normalization and search,
path sanitization
"""

# Domain utilities
from .hash import hash_file_content
from .input import extract_pdf_text, InputReadingError
from .text import normalize_text, is_word_in_text, TextNormalizationError
from .path import sanitize_filesystem_name, FilesystemNameError

__all__ = [
    #
    # Exceptions (public)
    "TextNormalizationError",
    "FilesystemNameError",
    "InputReadingError",
    #
    # Domain utilities
    "hash_file_content",
    "extract_pdf_text",
    "normalize_text",
    "is_word_in_text",
    "sanitize_filesystem_name",
]
