"""
Public API surface for IO filesystem primitives.
"""

# Exceptions (public)
from .exceptions import IoError

# Filesystem permission policy
from .filesystem import PathMode

# Filesystem primitives
from .filesystem import project_directories, temporarily_writable

__all__ = [
    # Exceptions
    "IoError",
    # Filesystem permission policy
    "PathMode",
    # Filesystem primitives
    "project_directories",
    "temporarily_writable",
]
