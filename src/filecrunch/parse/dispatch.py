# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""File parsing logic and internal layout-selection utilities."""

from pathlib import Path

from pydantic import BaseModel

from filecrunch.core.input import extract_pdf_text

from .base import BaseParser
from .exceptions import ParsingError


class MissingLayoutError(ParsingError):
    """Raised when no registered parser matches the file's layout."""


def _select_parser(
    parser_registry: list[type[BaseParser]],
    file_text: str,
    file_path: Path,
) -> BaseParser:
    """Return the parser whose layout matches the given file."""

    for ParserClass in parser_registry:  # pylint: disable=C0103
        parser: BaseParser = ParserClass(file_text, file_path)
        if parser.is_match():
            return parser
    raise MissingLayoutError(f"No layout for file: {file_path}")


def parse_file(parser_registry: list[type[BaseParser]], file_path: Path) -> BaseModel:
    """Extract text, select the appropriate parser, and parse the file.

    Parameters
    ----------
    parser_registry: list[type[BaseParser]]
        Parser classes to try against the extracted text.
    file_path: Path
        Path to the input file.

    Returns
    -------
    pydantic.BaseModel
        Parsed fields produced by the selected parser.
    """

    file_text = extract_pdf_text(file_path)
    parser = _select_parser(parser_registry, file_text, file_path)
    record = parser.parse()

    return record
