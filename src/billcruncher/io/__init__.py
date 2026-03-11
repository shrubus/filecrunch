"""
Public API surface for IO utilities.

This module exposes the stable IO services, filesystem primitives,
and storage abstractions used by application composition roots.
"""

# Exceptions (public)
from .state_root import StateRootError
from .user_home_dir import UserHomeDirException
from .exceptions import FilesystemError

# Core services
from .state_root import StateRootPaths, StateRootService
from .user_home_dir import UserHomeService, write_bill_to_user_home_dir

# Filesystem primitives
from .fs_permissions import PathMode, initialize_dir, remove_io_tree, temporarily_writable

# Configuration
from .config import read_config, write_config

__all__ = [
    # Exceptions (public)
    "StateRootError",
    "UserHomeDirException",
    "FilesystemError",
    # Core services
    "StateRootPaths",
    "StateRootService",
    "UserHomeService",
    "write_bill_to_user_home_dir",
    # Filesystem primitives
    "PathMode",
    "initialize_dir",
    "remove_io_tree",
    "temporarily_writable",
    # Configuration
    "read_config",
    "write_config",
]
