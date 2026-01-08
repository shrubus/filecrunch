"""Module to define BillParserFactory"""

from billcruncher.parse.layouts.indaqua import IndaquaParserV1, IndaquaParserV2
from billcruncher.parse.base import BaseBillParser


class BillParserFactory:  # pylint: disable=R0903
    """Defines the rules to find the appropriate parser for a given bill"""

    @staticmethod
    def get_parser(pdf_text: str) -> BaseBillParser:
        """Defines the rules to find the appropriate parser knowing the bill pdf text"""

        for Parser in [IndaquaParserV1, IndaquaParserV2]:
            parser: BaseBillParser = Parser()
            if parser.is_layout(pdf_text):
                return parser
        raise ValueError("Unknown supplier/layout")
