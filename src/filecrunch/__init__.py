"""
FileCrunch: a Python library for working with files.

This package exposes a stable public API at the top level.
"""

from .exceptions import FileCrunchError, UsageError

__all__ = [
    "FileCrunchError",
    "UsageError",
]
