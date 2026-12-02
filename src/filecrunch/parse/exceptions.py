# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Semantic exceptions raised during field interpretation in the parsing layer.
"""

import pandas as pd

from filecrunch.exceptions import FileCrunchError


class ParsingError(FileCrunchError):
    """Raised when a file cannot be parsed"""


class FieldParsingError(ParsingError):
    """Raised when a field value cannot be parsed."""

    def __init__(self, field: str | None = None):
        super().__init__()
        self.field = field

    def __str__(self) -> str:
        if self.field:
            return f"Failed to parse field: '{self.field}'"
        return "Failed to parse field"


class ConverterError(FieldParsingError):
    """Raised when a string value cannot be converted to a suitable type."""

    def __init__(self, value: str, target_type: type):
        super().__init__()
        self.value = value
        self.target_type = target_type

    def __str__(self) -> str:
        return f"Failed to convert {self.value} to {self.target_type}"


class DateConverterError(ConverterError):
    """Raised when a string date cannot be converted to a pandas.Timestamp."""

    def __init__(self, value: str):
        super().__init__(value, pd.Timestamp)


class NumberConverterError(ConverterError):
    """Raised when a string number cannot be converted to a python float."""

    def __init__(self, value: str):
        super().__init__(value, float)


class PostprocessError(FieldParsingError):
    """Raised when values cannot be postprocessed into suitable fields from extracted raw data."""

    def __init__(self, msg: str):
        super().__init__()
        self.msg = msg

    def __str__(self) -> str:
        return self.msg
