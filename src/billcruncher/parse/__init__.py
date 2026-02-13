"""
Public API surface for the BillCruncher parsing subsystem.

This module exposes only the stable, high-level entry points and
semantic exceptions. All other modules under `parse` are internal
implementation details.
"""

from .parser import parse_bill
from .exceptions import ParsingException


__all__ = [
    "parse_bill",
    "ParsingException",
]
