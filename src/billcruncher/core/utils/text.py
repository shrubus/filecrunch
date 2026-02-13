"""Utilities to normalize input text from: pdf, CLI user inputs, search queries, ..."""

import unicodedata
import re

from billcruncher import BillCruncherError


class TextNormalizationError(BillCruncherError):
    """Raised when PDF text cannot be normalized."""


def normalize_pdf_text(text: str) -> str:
    """Normalize pdf text consistently across the system."""

    normalized_text = strip_accents(text).lower()
    if not normalized_text:
        raise TextNormalizationError("Not able to normalize text")
    return normalized_text


def is_word_in_text(word: str | None, text: str | None) -> bool:
    """Return True if `word` appears as a standalone token in `text`."""
    if not word or not text:
        return False
    pattern = re.compile(rf"\b{re.escape(word)}\b", flags=re.IGNORECASE)
    return bool(pattern.search(text))


# ------------------------------------------------------------
# Text normalization helpers
# ------------------------------------------------------------


def replace_non_breaking_spaces(text: str) -> str:
    """Replace non-breaking spaces by a standard space"""
    return text.replace("\u00a0", " ")


def make_unicode_compatible(text: str) -> str:
    """Unicode compatibility normalization"""
    return unicodedata.normalize("NFKC", text)


def strip_accents(text: str) -> str:
    """Normalize characters with accents. Examples: á -> a; ã -> a; ç -> c"""
    return "".join(
        c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn"
    )


def collapse_whitespace(text: str) -> str:
    """convert consecutive whitespace characters into a single space"""
    return " ".join(text.split())
