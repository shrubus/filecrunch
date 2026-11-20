"""
Base exception types for BillCruncher.
"""


class BillCruncherError(Exception):
    """Base class for all BillCruncher-specific exceptions."""


class UsageError(BillCruncherError):
    """Base class for expected failures caused by invalid command invocation or user args."""
