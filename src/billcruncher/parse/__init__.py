"""
Public API surface for the BillCruncher parsing subsystem.

This module exposes only the stable, high-level entry points and
semantic exceptions. All other modules under `parse` are internal
implementation details.
"""

from .base import BaseParser
from .dispatch import parse_file
from .registry import load_layouts
from .exceptions import ParsingError

__all__ = [
    "BaseParser",
    "parse_file",
    "load_layouts",
    "ParsingError",
]
