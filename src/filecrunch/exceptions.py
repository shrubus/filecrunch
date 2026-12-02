# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Base exception types for FileCrunch.
"""


class FileCrunchError(Exception):
    """Base class for all FileCrunch-specific exceptions."""


class UsageError(FileCrunchError):
    """Base class for expected failures caused by invalid command invocation or user args."""
