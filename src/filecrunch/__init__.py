# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
FileCrunch: a Python library for working with files.

This package exposes a stable public API at the top level.
"""

from .exceptions import FileCrunchError, UsageError

__all__ = [
    "FileCrunchError",
    "UsageError",
]
