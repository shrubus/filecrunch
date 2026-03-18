"""
Public API surface for IO utilities.

This module exposes filesystem primitives, and storage abstractions.
"""

# Exceptions (public)
from .exceptions import FilesystemError

# Filesystem permission policy
from .fs_permissions import PathMode

# Filesystem primitives
from .fs_permissions import project_directories, temporarily_writable

# Configuration
from .config import read_config, write_config

__all__ = [
    # Exceptions
    "FilesystemError",
    # Filesystem permission policy
    "PathMode",
    # Filesystem primitives
    "project_directories",
    "temporarily_writable",
    # Configuration
    "read_config",
    "write_config",
]
