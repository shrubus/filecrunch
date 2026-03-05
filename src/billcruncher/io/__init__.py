"""
Public API surface for IO utilities.

This module exposes the stable, high-level IO functions and exceptions
used by the rest of the application. All other modules under `io` are
internal implementation details.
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

# Repositories
from .db.base import BaseBillRepo
from .db.json import JsonBillRepo
from .db.pdf import PdfBillRepo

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
    # Repositories
    "BaseBillRepo",
    "JsonBillRepo",
    "PdfBillRepo",
]
