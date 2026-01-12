"""
Supplier-LAYOUT dependent parsing STRATEGIES.
"""

from billcruncher.parse.base import BaseBillParser


########################################################
#### STANDARD REGEX PATTERNS


########################################################
#### PARSING STRATEGIES


class IndaquaMixin:

    supplier = "Indaqua"

    # regex constructores
    re_date = r"\d{2}[-/.]\d{2}[-/.]\d{4}"
    re_num = r"(?:\d{1,3}(?:[ .]\d{3})+|\d+),\d+"
    re_acc_id = r"\d+"

    # date_format = "%d%m%Y"


class IndaquaParserV1(IndaquaMixin, BaseBillParser):
    """Parser for Indaqua water bills: 2019 - 2020"""

    @property
    def patterns(self):
        return {
            "account_number": rf"n.º de conta contrato: ({self.re_acc_id})",
            "period_start": rf"período de faturação: ({self.re_date})",
            "period_end": rf"período de faturação: {self.re_date} a ({self.re_date})",
            "billing_total": rf"valor total a pagar \(€\):\s*({self.re_num})",
        }


class IndaquaParserV2(IndaquaMixin, BaseBillParser):
    """Parser for Indaqua water bills: 2021 - present"""

    @property
    def patterns(self):
        return {
            "account_number": rf"n.º de conta contrato: ({self.re_acc_id})",
            "period_start": rf"período de faturação: ({self.re_date})",
            "period_end": rf"período de faturação: {self.re_date} a ({self.re_date})",
            "billing_total": rf"conta: \d+ valor: ({self.re_num})€",
        }
