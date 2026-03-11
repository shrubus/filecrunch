"""
Storage backend API.

This namespace exposes the repository abstractions and concrete storage
backends used by the IO layer. File repositories and data repositories
are organized under the `storage` package.
"""

from .base import BaseRepo, BaseDataRepo, BaseFileRepo
from .database import JsonDataRepo
from .files import PdfFileRepo

__all__ = [
    # repository templates
    "BaseRepo",
    "BaseDataRepo",
    "BaseFileRepo",
    # concrete implementations
    "JsonDataRepo",
    "PdfFileRepo",
]
