"""
Base exception types for BillCruncher.

Defines `BillCruncherError`, the root of the package-wide exception
hierarchy from which all BillCruncher-specific errors inherit.
"""


class BillCruncherError(Exception):
    """Base class for all BillCruncher-specific exceptions."""
