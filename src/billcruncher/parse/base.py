"""Base class template to create parsing strategies"""

import re
from abc import ABC, abstractmethod


class BaseBillParser(ABC):
    """Template for supplier/layout specific bill parsers."""

    # Required schema for ALL suppliers/layouts
    REQUIRED_FIELDS = {
        "account_number",
        "period_start",
        "period_end",
        "billing_total",
    }

    @property
    @abstractmethod
    def PATTERNS(self) -> dict[str, str]:  # pylint: disable=C0103
        """Subclasses must define a dictionary that maps fields to regex patterns"""

    @staticmethod
    def extract_field(pattern: str, pdf_text: str) -> str | None:
        """Extract regex pattern from pdf text"""
        match = re.search(pattern, pdf_text)
        return match.group(1) if match else None

    def parse(self, pdf_text: str) -> dict[str, str | None]:
        """Template method: extract all fields in PATTERNS."""
        self._enforce_required_fields()
        return {
            field: self.extract_field(pattern, pdf_text)
            for field, pattern in self.PATTERNS.items()
        }

    def _enforce_required_fields(self) -> None:
        """Ensure the strategy defines all required fields."""
        missing = [f for f in self.REQUIRED_FIELDS if f not in self.PATTERNS]
        if missing:
            raise ValueError(
                f"{self.__class__.__name__} missing patterns for: {missing}"
            )
