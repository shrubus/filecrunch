# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Public API surface for the IO layer.
"""

from .config import ConfigError
from .data_sample import load_data_sample
from .exceptions import IoError
from .filesystem import (
    IoPathModeError,
    IoPermissionError,
    PathMode,
    project_directories,
    temporarily_writable,
)
from .services import AppPathsService, UserHomeDirError, UserHomeService
from .storage import DataBaseSchema, DataRepo, FileRepo, StorageError, setup_database

__all__ = [
    # filesystem
    "PathMode",
    "load_data_sample",
    "project_directories",
    "temporarily_writable",
    # services
    "AppPathsService",
    "UserHomeService",
    # storage
    "DataBaseSchema",
    "setup_database",
    "DataRepo",
    "FileRepo",
    # exceptions
    "IoError",
    "IoPermissionError",
    "IoPathModeError",
    "UserHomeDirError",
    "StorageError",
    "ConfigError",
]
