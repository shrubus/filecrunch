"""
Semantic exceptions raised during field interpretation in the parsing layer.
"""

import pandas as pd


class FieldParsingException(Exception):
    """Raised when a field value cannot be parsed."""

    def __init__(self, field: str):
        self.field = field
        super().__init__(f"Failed to parse field: '{field}'")


class ConverterException(Exception):
    """Raised when a string value cannot be converted to a suitable type."""

    def __init__(self, value: str, target_type: type):
        super().__init__(f"Failed to convert {value} to {target_type}")
        self.value = value
        self.target_type = target_type


class DateConverterException(ConverterException):
    """Raised when a string date cannot be converted to a pandas.Timestamp."""

    def __init__(self, value: str):
        super().__init__(value, pd.Timestamp)


class NumberConverterException(ConverterException):
    """Raised when a string number cannot be converted to a python float."""

    def __init__(self, value: str):
        super().__init__(value, float)


class PostprocessException(Exception):
    """Raised when values cannot postprocessed into suitable fields from extracted raw data."""
