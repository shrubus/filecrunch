"""Module to define BillParserFactory"""

from billcruncher.parse.registry import PARSER_REGISTRY
from billcruncher.parse.base import BaseBillParser


class MissingLayoutException(ValueError):
    """Exception raised if required fields are None"""


class BillParserFactory:  # pylint: disable=R0903
    """Defines the rules to find the appropriate parser for a given bill"""

    @staticmethod
    def get_parser(pdf_text: str) -> BaseBillParser:
        """Defines the rules to find the appropriate parser knowing the bill pdf text"""

        for BillParserClass in PARSER_REGISTRY:  # pylint: disable=C0103
            bill_parser: BaseBillParser = BillParserClass()
            if bill_parser.is_layout_of(pdf_text):
                return bill_parser
        raise MissingLayoutException("Unknown supplier/layout")
