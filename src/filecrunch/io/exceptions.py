"""
IO-related operational errors used across the I/O layer.
"""

from filecrunch.exceptions import FileCrunchError


class IoError(FileCrunchError):
    """Base class for IO-related operational errors."""
