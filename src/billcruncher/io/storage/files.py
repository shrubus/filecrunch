"""
File type-specific implementations of BaseFileRepo.
"""

from .base import BaseFileRepo


class PdfFileRepo(BaseFileRepo):
    """
    PDF-based implementation of BaseFileRepo.

    Each file is named "<file_id>.pdf" under the designated
    `repo_root / name` data directory.
    """

    name: str = "repo"
    extension: str = "pdf"
