"""Base class template to create parsing strategies"""

import re
from abc import ABC, abstractmethod

import pandas as pd

from billcruncher.parse.schema import BaseFields, MissingFieldException


class BaseBillParser(ABC):
    """Template for supplier/layout specific bill parsers."""

    def __init__(self) -> None:
        self._data: BaseFields | None = None

    @property
    @abstractmethod
    def supplier(self) -> str:
        """Subclasses must define a supplier name"""

    @property
    @abstractmethod
    def patterns(self) -> dict[str, str]:
        """Subclasses must define a list with patterns of fields to be extracted"""

    @property
    def data_model(self) -> type[BaseFields]:
        """Subclasses may define a subclass of BaseFields to expand the output data model"""
        return BaseFields

    @property
    def dayfirst(self) -> bool:
        """Change how datetime strings are parsed by pandas.to_datetime"""
        return True

    @property
    def yearfirst(self) -> bool:
        """Change how datetime strings are parsed by pandas.to_datetime"""
        return False

    @staticmethod
    def extract(pattern: dict[str, str], pdf_text: str) -> str | None:
        """Extract regex pattern from pdf text"""
        match = re.search(pattern, pdf_text)
        return match.group(1) if match else None

    def parse(self, pdf_text: str) -> BaseFields:
        """Template method to extract fields"""
        if self._data is not None:
            return self._data

        raw_data = {
            field: self.cast_value(field, self.extract(pat, pdf_text))
            for field, pat in self.patterns.items()
        }
        self._data = self.data_model(**raw_data)
        return self._data

    def is_layout_of(self, pdf_text: str) -> bool:
        """Verifies the Parser is the correct layout for the bill PDF file"""
        if self.supplier.lower() not in pdf_text.lower():
            return False
        try:
            self.parse(pdf_text)
        except MissingFieldException:
            return False
        return True

    def cast_value(self, field: str, value: str | None) -> object:
        """Cast extracted string into the type declared in the data model."""
        if value is None:
            return None

        target_type = self.data_model.__annotations__.get(field)

        if target_type is str:
            return value

        if target_type is float:
            return float(value.replace(",", "."))

        if target_type is pd.Timestamp:
            return pd.to_datetime(
                value,
                dayfirst=self.dayfirst,
                yearfirst=self.yearfirst,
            )

        try:
            return target_type(value)
        except Exception:  # pylint: disable=W0718
            pass

        return value
