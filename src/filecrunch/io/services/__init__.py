# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Public API surface for IO services.
"""

# Exceptions (public)
from ..config import ConfigError
from .user_home import UserHomeDirError

# Core services
from .app_paths import AppPathsService
from .user_home import UserHomeService

__all__ = [
    # Exceptions (public)
    "ConfigError",
    "UserHomeDirError",
    # Core services
    "AppPathsService",
    "UserHomeService",
]
