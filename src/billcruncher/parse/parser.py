"""Bill parsing logic and internal layout-selection utilities."""

from pathlib import Path

from pydantic import BaseModel

from billcruncher.core.input import extract_pdf_text

from .base import BaseParser
from .exceptions import ParsingError


class MissingLayoutError(ParsingError):
    """Raised when no registered parser matches the bill's layout."""


def _select_parser(
    parser_registry: list[type[BaseParser]],
    pdf_text: str,
    pdf_path: Path,
) -> BaseParser:
    """Return the parser whose layout matches the given bill."""

    for ParserClass in parser_registry:  # pylint: disable=C0103
        parser: BaseParser = ParserClass(pdf_text, pdf_path)
        if parser.is_match():
            return parser
    raise MissingLayoutError(f"No layout for bill: {pdf_path}")


def parse_file(parser_registry: list[type[BaseParser]], pdf_path: Path) -> BaseModel:
    """Extract text, select the appropriate parser, and parse the bill.

    Parameters
    ----------
    pdf_path: Path
        Path to the bill PDF.

    Returns
    -------
    pydantic.BaseModel
        Parsed bill fields produced by the selected parser.
    """

    pdf_text = extract_pdf_text(pdf_path)
    parser = _select_parser(parser_registry, pdf_text, pdf_path)
    bill_info = parser.parse()

    return bill_info
