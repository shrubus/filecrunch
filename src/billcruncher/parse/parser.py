"""Bill parsing logic and internal layout-selection utilities."""

from pathlib import Path
from pydantic import BaseModel

from .pdf_extract import extract_pdf_text
from .base import BaseBillParser
from .exceptions import ParsingException


class MissingLayoutException(ParsingException):
    """Raised when no registered parser matches the bill's layout."""


def _select_layout_parser(
    parser_registry: list[type[BaseBillParser]],
    pdf_text: str,
    pdf_path_str: str,
) -> BaseBillParser:
    """Return the parser whose layout matches the given bill."""

    for BillParserClass in parser_registry:  # pylint: disable=C0103
        bill_parser: BaseBillParser = BillParserClass(pdf_text, pdf_path_str)
        if bill_parser.is_layout_of():
            return bill_parser
    raise MissingLayoutException(f"No layout for bill{pdf_path_str}")


def parse_file(parser_registry: list[type[BaseBillParser]], pdf_path: Path, src: Path) -> BaseModel:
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
    parser = _select_layout_parser(parser_registry, pdf_text, pdf_path_str)
    bill_info = parser.parse()

    return bill_info
