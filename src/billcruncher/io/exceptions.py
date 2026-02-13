"""
Filesystem-related operational errors used across the I/O layer.
"""

from billcruncher import BillCruncherError


class FilesystemError(BillCruncherError):
    """Base class for filesystem-related operational errors."""
