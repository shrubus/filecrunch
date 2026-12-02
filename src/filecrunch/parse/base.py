# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""Base class template to create parsing strategies"""

import re
from pathlib import Path
from abc import ABC, abstractmethod
from typing import Callable, Any
import logging

from pydantic import BaseModel, ValidationError
from filecrunch.core.text import is_word_in_text

from .exceptions import FieldParsingError, PostprocessError  # , ConverterError

type Converter = Callable[[str], Any]
type ConverterMap = dict[type, Converter | None]


logger = logging.getLogger(__name__)


class BaseParser(ABC):
    """Template for source/layout specific file parsers."""

    supplier: str
    data_model: type[BaseModel]
    is_credit: bool = False

    def __init__(self, file_text: str, file_path: Path) -> None:
        self.file_text = file_text
        self.file_path = file_path
        self._data: BaseModel | None = None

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
        """Extract regex pattern from file text."""
        match = re.search(pattern, self.file_text, re.IGNORECASE)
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

    def parse(self) -> BaseModel:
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
        except PostprocessError as exc:
            raise FieldParsingError("Failed postprocessing raw data") from exc

        self._data = self.data_model(**raw_data)
        return self._data

    def is_match(self) -> bool:
        """Check if this parser matches the file layout."""

        if not is_word_in_text(self.supplier, self.file_text):
            return False

        try:
            self.parse()
        except FieldParsingError as exc:
            logger.debug("Layout mismatch for %s: %s", self.file_path, exc)
            return False
        except ValidationError:
            return False

        return True
