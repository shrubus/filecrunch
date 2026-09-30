"""Bill parsing logic and internal layout-selection utilities."""

from pathlib import Path

from pydantic import BaseModel

from .pdf_extract import extract_pdf_text
from .base import BaseParser
from .exceptions import ParsingException


class MissingLayoutException(ParsingException):
    """Raised when no registered parser matches the bill's layout."""


def _select_parser(
    parser_registry: list[type[BaseParser]],
    pdf_text: str,
    pdf_path_str: str,
) -> BaseParser:
    """Return the parser whose layout matches the given bill."""

    for ParserClass in parser_registry:  # pylint: disable=C0103
        parser: BaseParser = ParserClass(pdf_text, pdf_path_str)
        if parser.is_match():
            return parser
    raise MissingLayoutException(f"No layout for bill{pdf_path_str}")


def parse_file(parser_registry: list[type[BaseParser]], pdf_path: Path, src: Path) -> BaseModel:
    """Extract text, select the appropriate parser, and parse the bill.

    Parameters
    ----------
    pdf_path: Path
        Absolute path to the bill PDF.
    src: Path
        Root of the user's bill workspace; used to compute a relative
        path string for error messages and parser heuristics.

    Returns
    -------
    pydantic.BaseModel
        Parsed bill fields produced by the selected parser.
    """
    pdf_path_str = str(pdf_path.relative_to(src))

    pdf_text = extract_pdf_text(pdf_path, pdf_path_str)
    parser = _select_parser(parser_registry, pdf_text, pdf_path_str)
    bill_info = parser.parse()

    return bill_info
