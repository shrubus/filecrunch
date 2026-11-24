"""
IO-related operational errors used across the I/O layer.
"""

from billcruncher.exceptions import BillCruncherError


class IoError(BillCruncherError):
    """Base class for IO-related operational errors."""
