"""
Public export surface for I/O service classes and exceptions used by application
composition roots.
"""

# Exceptions (public)
from .user_home import UserHomeDirError

# Core services
from .app_paths import AppPathsService
from .user_home import UserHomeService

__all__ = [
    # Exceptions (public)
    "UserHomeDirError",
    # Core services
    "AppPathsService",
    "UserHomeService",
]
