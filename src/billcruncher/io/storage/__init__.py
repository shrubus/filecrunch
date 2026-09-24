"""
Storage backend API.

This namespace exposes the repository abstractions and concrete storage
backends used by the IO layer. File repositories and data repositories
are organized under the `storage` package.
"""

from .base import BaseRepo
from .repo import JsonDataRepo, FileRepo

__all__ = [
    # repository templates
    "BaseRepo",
    # concrete implementations
    "JsonDataRepo",
    "FileRepo",
]
