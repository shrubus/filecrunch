"""
Public API surface for IO utilities.

This module exposes the stable, high-level IO functions and exceptions
used by the rest of the application. All other modules under `io` are
internal implementation details.
"""

# Exceptions (public)
from .exceptions import FilesystemError
from .user_home_dir import UserHomeDirException

# State root directory management
from .state_root import StateRootPaths, initialize_state_root_paths, reset_state_root

# Filesystem permissions
from .fs_permissions import PathMode, temporarily_writable, initialize_dir

# Configuration
from .config import read_config, write_config

# Repositories
from .db.base import BaseBillRepo
from .db.json import JsonBillRepo
from .db.pdf import PdfBillRepo

# User directory management
from .user_home_dir import UserHomeService, write_bill_to_user_home_dir


__all__ = [
    #
    # Exceptions (public)
    "FilesystemError",
    "UserHomeDirException",
    #
    # State root directory management
    "StateRootPaths",
    "initialize_state_root_paths",
    "reset_state_root",
    #
    # # Filesystem permissions management
    "PathMode",  # enums
    "initialize_dir",
    "temporarily_writable",  # context manager
    #
    # Configuration
    "read_config",
    "write_config",
    #
    # Repositories
    "BaseBillRepo",  # typing
    "JsonBillRepo",
    "PdfBillRepo",
    #
    # User directory management
    "UserHomeService",
    "write_bill_to_user_home_dir",
]
