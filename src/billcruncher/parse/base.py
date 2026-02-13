"""Base class template to create parsing strategies"""

import re
from abc import ABC, abstractmethod
from typing import Callable, Any
import logging

import pandas as pd
from pydantic import validate_call

from billcruncher.core.utils import is_word_in_text
from billcruncher.core.models import BaseFields, MissingFieldException

from .exceptions import FieldParsingException, ConverterException, PostprocessException


type Converter = Callable[[str], Any]
type ConverterMap = dict[type, Converter | None]


logger = logging.getLogger(__name__)


@validate_call
def _build_fields(data_model: type[BaseFields], **kwargs: Any) -> BaseFields:
    return data_model(**kwargs)


class BaseBillParser(ABC):
    """Template for supplier/layout specific bill parsers."""

    # Subclasses may override this to inject type-specific converters
    converters: ConverterMap = {
        float: None,
        pd.Timestamp: None,
    }

    def __init__(self, pdf_text: str, pdf_path_str: str) -> None:
        self.pdf_text = pdf_text
        self.pdf_path_str = pdf_path_str
        self._data: BaseFields | None = None

        # Enforce float and datetime converters in subclasses:
        missing = [t for t, fn in self.converters.items() if fn is None]
        if missing:
            raise NotImplementedError(
                f"{self.__class__.__name__} must define converters for: {missing}"
            )

    # ------------------------------------------------------------
    # Declarative interface for subclasses
    # ------------------------------------------------------------

    @property
    @abstractmethod
    def supplier(self) -> str:
        """Subclasses must define a supplier name"""

    @property
    def is_credit(self) -> bool:
        """Subclasses may change field is_credit to True"""
        return False

    @property
    @abstractmethod
    def patterns(self) -> dict[str, str]:
        """Subclasses must define regex patterns for fields"""

    @property
    def data_model(self) -> type[BaseFields]:
        """Subclasses may override to extend the output schema"""
        return BaseFields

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

        cast_data = {
            field: self.cast_value(field, value) for field, value in raw_data.items()
        }

        self._data = _build_fields(self.data_model, **cast_data)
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

    # ------------------------------------------------------------
    # Type casting with injected converters
    # ------------------------------------------------------------

    def cast_value(self, field: str, value: str | None) -> Any:
        """Cast extracted string into the type declared in the data model."""
        if value is None:
            return value

        target_type = self.data_model.__annotations__.get(field)

        # string bypass
        if target_type is str:
            return value

        # Subclass-provided converter takes priority
        if target_type in self.converters:
            fn = self.converters[target_type]
            if fn is not None:  # silence mypy
                try:
                    return fn(value)
                except ConverterException as exc:
                    raise FieldParsingException(field) from exc

        # Generic fallback
        if isinstance(target_type, type):  # silence mypy
            try:
                return target_type(value)
            except Exception as exc:
                raise FieldParsingException(field) from exc

        # Explicit fallback to silence pylint
        return value
