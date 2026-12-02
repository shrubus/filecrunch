# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
IO-related operational errors used across the I/O layer.
"""

from filecrunch.exceptions import FileCrunchError


class IoError(FileCrunchError):
    """Base class for IO-related operational errors."""
