"""Utility to hash pdf file content"""

import hashlib
from pathlib import Path


def hash_pdf(file: str | Path) -> str:
    """Hash pdf file content using the SHA256 algorithm"""
    with open(file, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()
