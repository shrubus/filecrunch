"""
Public API surface for the IO layer.
"""

from .config import ConfigError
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
