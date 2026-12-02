# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Public API surface for the FileCrunch parsing subsystem.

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
