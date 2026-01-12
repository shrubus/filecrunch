"""Base class template to create parsing strategies"""

import re
from abc import ABC, abstractmethod


class BaseBillParser(ABC):
    """Template for supplier/layout specific bill parsers."""

    def __init__(self) -> None:
        self._data: dict[str, str | None] | None = None

    # Required schema for ALL suppliers/layouts
    REQUIRED_FIELDS = {
        "account_number",
        "period_start",
        "period_end",
        "billing_total",
    }

    @property
    @abstractmethod
    def supplier(self) -> str:
        """Subclasses must define a supplier name"""

    @property
    @abstractmethod
    def patterns(self) -> dict[str, str]:  # pylint: disable=C0103
        """Subclasses must define a dictionary that maps fields to regex patterns"""

    @staticmethod
    def extract_field(pattern: str, pdf_text: str) -> str | None:
        """Extract regex pattern from pdf text"""
        match = re.search(pattern.lower(), pdf_text.lower())
        return match.group(1) if match else None

    def normalize(self, data: dict[str, str | None]) -> dict[str, str | None]:
        """Template method: to normalize data"""
        data["period_start"] = re.sub("[./]", "-", data["period_start"])
        data["period_end"] = re.sub("[./]", "-", data["period_end"])
        data["billing_total"] = data["billing_total"].replace(",", ".")
        data["supplier"] = self.supplier
        return data

    def parse(self, pdf_text: str) -> dict[str, str | None]:
        """Template method: extract all fields in PATTERNS."""
        if self._data is not None:
            return self._data

        self._enforce_required_fields()
        patterns = self.patterns
        self._data = {
            field: self.extract_field(pattern, pdf_text)
            for field, pattern in patterns.items()
        }
        if self.is_layout_of(pdf_text=pdf_text):
            self._data = self.normalize(self._data)
        return self._data

    def is_layout_of(self, pdf_text: str) -> bool:
        """Verifies the Parser is the correct layout for the bill PDF file"""
        if self.supplier.lower() not in pdf_text.lower():
            return False
        data = self.parse(pdf_text)
        return all(data.values())

    def _enforce_required_fields(self) -> None:
        """Ensure the strategy defines all required fields."""
        patterns = self.patterns
        missing = [f for f in self.REQUIRED_FIELDS if f not in patterns]
        if missing:
            raise ValueError(
                f"{self.__class__.__name__} missing patterns for: {missing}"
            )
