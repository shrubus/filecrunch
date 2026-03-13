"""
Public API surface for IO utilities.

This module exposes filesystem primitives, and storage abstractions.
"""

# Exceptions (public)
from .exceptions import FilesystemError

# Filesystem primitives
from .fs_permissions import PathMode, initialize_dir, remove_io_tree, temporarily_writable

# Configuration
from .config import read_config, write_config

__all__ = [
    # Filesystem primitives
    "PathMode",
    "initialize_dir",
    "remove_io_tree",
    "temporarily_writable",
    # Configuration
    "read_config",
    "write_config",
]
