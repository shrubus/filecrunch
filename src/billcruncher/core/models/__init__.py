"""
Domain model API for BillCruncher.

This namespace exposes the core domain entities and exceptions.
"""

from .schema import BaseFields, MissingFieldException

__all__ = [
    "BaseFields",
    "MissingFieldException",
]
