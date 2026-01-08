"""
Supplier-LAYOUT dependent parsing STRATEGIES.
"""

from billcruncher.parse.base import BaseBillParser


###################################################################################################
#### STANDARD REGEX PATTERNS

DATE = r"\d{2}[-/.]\d{2}[-/.]\d{4}"
VALUE = r"(?:\d{1,3}(?:[ .]\d{3})+|\d+),\d+"
ACC_ID = r"\d+"


###################################################################################################
#### PARSING STRATEGIES


class IndaquaParserV1(BaseBillParser):
    """Parser for Indaqua water bills: 2019 - 2020"""

    @property
    def supplier(self) -> str:
        return "Indaqua"

    @property
    def PATTERNS(self) -> dict[str, str]:
        return {
            "account_number": rf"n.º de conta contrato: ({ACC_ID})",
            "period_start": rf"período de faturação: ({DATE})",
            "period_end": rf"período de faturação: {DATE} a ({DATE})",
            "billing_total": rf"valor total a pagar \(€\):\s*({VALUE})",
        }


class IndaquaParserV2(BaseBillParser):
    """Parser for Indaqua water bills: 2021 - present"""

    @property
    def supplier(self) -> str:
        return "Indaqua"

    @property
    def PATTERNS(self) -> dict[str, str]:
        return {
            "account_number": rf"n.º de conta contrato: ({ACC_ID})",
            "period_start": rf"período de faturação: ({DATE})",
            "period_end": rf"período de faturação: {DATE} a ({DATE})",
            "billing_total": rf"conta: \d+ valor: ({VALUE})€",
        }
