"""
IO-related operational errors used across the I/O layer.
"""

from billcruncher import BillCruncherError


class IoError(BillCruncherError):
    """Base class for IO-related operational errors."""
