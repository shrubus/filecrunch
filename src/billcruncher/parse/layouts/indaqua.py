"""
Supplier-LAYOUT dependent parsing STRATEGIES.
"""

from billcruncher.parse.base import BaseBillParser


########################################################
#### STANDARD REGEX PATTERNS


########################################################
#### PARSING STRATEGIES


class IndaquaParserV1(BaseBillParser):
    """Parser for Indaqua water bills: 2019 - 2020"""

    supplier = "Indaqua"
    re_acc_num = r"\d+"

    @property
    def patterns(self):
        return {
            "account_number": r"n.º de conta contrato: (\d+)",
            "period_start": rf"período de faturação: ({self.re_date})",
            "period_end": rf"período de faturação: {self.re_date} a ({self.re_date})",
            "billing_total": rf"valor total a pagar \(€\):\s*({self.re_float})",
        }


class IndaquaParserV2(BaseBillParser):
    """Parser for Indaqua water bills: 2021 - present"""

    supplier = "Indaqua"
    re_acc_num = r"\d+"

    @property
    def patterns(self):
        return {
            "account_number": r"n.º de conta contrato: (\d+)",
            "period_start": rf"período de faturação: ({self.re_date})",
            "period_end": rf"período de faturação: {self.re_date} a ({self.re_date})",
            "billing_total": rf"conta: \d+ valor: ({self.re_float})€",
        }
