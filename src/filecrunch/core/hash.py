"""Utilities for hashing file content."""

import hashlib
from pathlib import Path


def hash_file_content(file: str | Path) -> str:
    """Return the SHA-256 hex digest of a file's content."""
    with open(file, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()
