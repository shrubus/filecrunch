"""Base class template to create parsing strategies"""

import re
from abc import ABC, abstractmethod
from typing import Callable, Any
import logging

from pydantic import BaseModel
from billcruncher.core.utils import is_word_in_text
from billcruncher.core.models import BaseFields, MissingFieldException

from .exceptions import FieldParsingException, PostprocessException  # , ConverterException

type Converter = Callable[[str], Any]
type ConverterMap = dict[type, Converter | None]


logger = logging.getLogger(__name__)


class BaseBillParser(ABC):
    """Template for supplier/layout specific bill parsers."""

    supplier: str
    data_model: BaseModel
    is_credit: bool = False

    def __init__(self, pdf_text: str, pdf_path_str: str) -> None:
        self.pdf_text = pdf_text
        self.pdf_path_str = pdf_path_str
        self._data: BaseFields | None = None

    # ------------------------------------------------------------
    # Declarative interface for subclasses
    # ------------------------------------------------------------

    @property
    @abstractmethod
    def patterns(self) -> dict[str, str]:
        """Subclasses must define regex patterns for fields"""

    # ------------------------------------------------------------
    # Extraction helpers
    # ------------------------------------------------------------

    def extract(self, pattern: str) -> str | None:
        """Extract regex pattern from pdf text"""
        match = re.search(pattern, self.pdf_text, re.IGNORECASE)
        return match.group(1) if match else None

    # ------------------------------------------------------------
    # Main parsing workflow
    # ------------------------------------------------------------

    def postprocess(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        """
        Optional hook for supplier-specific adjustments after extraction and type conversion.
        Override in subclasses when a field's value depends on other parsed fields.
        """
        return raw_data

    def parse(self) -> BaseFields:
        """Extract all fields and return a populated data model"""
        if self._data is not None:
            return self._data

        raw_data: dict[str, Any] = {
            field: self.extract(pattern) for field, pattern in self.patterns.items()
        }

        raw_data["supplier"] = self.supplier
        raw_data["is_credit"] = self.is_credit
        try:
            raw_data = self.postprocess(raw_data)
        except PostprocessException as exc:
            raise FieldParsingException("Failed postprocessing raw data") from exc

        self._data = self.data_model(**raw_data)
        return self._data

    def is_layout_of(self) -> bool:
        """Check if this parser matches the PDF layout"""

        if not is_word_in_text(self.supplier, self.pdf_text):
            return False

        try:
            self.parse()
        except FieldParsingException as exc:
            logger.debug("Layout mismatch for %s: %s", self.pdf_path_str, exc)
            return False
        except MissingFieldException:
            return False

        return True
