"""
Semantic exceptions raised during field interpretation in the parsing layer.
"""

import pandas as pd

from billcruncher import BillCruncherError


class ParsingException(BillCruncherError):
    """Raised when a bill cannot be parsed"""


class FieldParsingException(ParsingException):
    """Raised when a field value cannot be parsed."""

    def __init__(self, field: str | None = None):
        super().__init__()
        self.field = field

    def __str__(self) -> str:
        if self.field:
            return f"Failed to parse field: '{self.field}'"
        return "Failed to parse field"


class ConverterException(FieldParsingException):
    """Raised when a string value cannot be converted to a suitable type."""

    def __init__(self, value: str, target_type: type):
        super().__init__()
        self.value = value
        self.target_type = target_type

    def __str__(self) -> str:
        return f"Failed to convert {self.value} to {self.target_type}"


class DateConverterException(ConverterException):
    """Raised when a string date cannot be converted to a pandas.Timestamp."""

    def __init__(self, value: str):
        super().__init__(value, pd.Timestamp)


class NumberConverterException(ConverterException):
    """Raised when a string number cannot be converted to a python float."""

    def __init__(self, value: str):
        super().__init__(value, float)


class PostprocessException(FieldParsingException):
    """Raised when values cannot postprocessed into suitable fields from extracted raw data."""

    def __init__(self, msg: str):
        super().__init__()
        self.msg = msg

    def __str__(self) -> str:
        return self.msg
