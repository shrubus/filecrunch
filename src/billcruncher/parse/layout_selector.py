"""Module to define BillParserFactory"""

from billcruncher.parse.registry import load_layouts
from billcruncher.parse.base import BaseBillParser


class MissingLayoutException(ValueError):
    """Exception raised if required fields are None"""


class BillParserFactory:  # pylint: disable=R0903
    """Defines the rules to find the appropriate parser for a given bill"""

    @staticmethod
    def get_parser(pdf_text: str, pdf_path: str) -> BaseBillParser:
        """Defines the rules to find the appropriate parser knowing the bill pdf text"""
        parser_registry = load_layouts()
        for BillParserClass in parser_registry:  # pylint: disable=C0103
            bill_parser: BaseBillParser = BillParserClass(pdf_text, pdf_path)
            if bill_parser.is_layout_of():
                return bill_parser
        raise MissingLayoutException("Unknown supplier/layout")
