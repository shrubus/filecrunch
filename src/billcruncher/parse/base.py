"""Base class template to create parsing strategies"""

import re
from abc import ABC, abstractmethod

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
    def time_format(self) -> str:
        """Subclasses must define a supplier name"""

    @property
    @abstractmethod
    def patterns(self) -> dict[str, str]:
        """Subclasses must define a list with patterns of fields to be extracted"""

    @property
    def data_model(self) -> type[BaseFields]:
        """Subclasses may define a subclass of BaseFields to expand the output data model"""
        return BaseFields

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
            field: self.extract(pat, pdf_text) for field, pat in self.patterns.items()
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
