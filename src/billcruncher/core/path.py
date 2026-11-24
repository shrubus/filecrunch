"""Utilities to sanitize arbitrary text into safe, cross-platform filesystem names."""

import re
import unicodedata

from billcruncher.exceptions import BillCruncherError

# Windows forbidden characters + null byte
_INVALID_CHARS = r'<>:"/\\|?*\0'
_INVALID_RE = re.compile(f"[{re.escape(_INVALID_CHARS)}]")


class FilesystemNameError(BillCruncherError):
    """Raised when a name cannot be sanitized into a valid filesystem-safe string."""


def sanitize_filesystem_name(
    text: str, replace_spaces: bool = False, remove_spaces: bool = False
) -> str:
    """Return a filesystem-safe version of `text` or raise if impossible."""
    original = text

    # Unicode normalization
    text = unicodedata.normalize("NFKC", text)

    # Replace non-breaking spaces
    text = text.replace("\u00a0", " ")

    # Remove forbidden characters
    text = _INVALID_RE.sub("", text)

    # Remove control characters
    text = "".join(ch for ch in text if ch.isprintable())

    # Collapse whitespace
    text = " ".join(text.split())

    if replace_spaces:
        text = text.replace(" ", "_")

    if remove_spaces:
        text = "".join(text.split())

    # Windows forbids trailing dots and spaces
    text = text.rstrip(" .")

    if not text:
        raise FilesystemNameError(f"Cannot sanitize name: {repr(original)}")

    return text
