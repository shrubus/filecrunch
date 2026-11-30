"""
Base exception types for FileCrunch.
"""


class FileCrunchError(Exception):
    """Base class for all FileCrunch-specific exceptions."""


class UsageError(FileCrunchError):
    """Base class for expected failures caused by invalid command invocation or user args."""
