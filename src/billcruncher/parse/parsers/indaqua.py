"""
Supplier-LAYOUT dependent parsing STRATEGIES.

In the simplest form, a parsing strategies only requires configuring the dictionary PATTERNS,
mapping the mandatory fields to regex patterns for extracting each field value from bill
"""

from billcruncher.parse.base import BaseBillParser


class IndaquaParserV1(BaseBillParser):
    """Parser from Indaqua water bills: 2019 - 2020"""

    @property
    def PATTERNS(self) -> dict[str, str]:
        return {
            "account_number": r"N.º de Conta Contrato:\s*(\d+)",
            "period_start": r"Período de Faturação:\s*([\d-]+)",
            "period_end": r"Período de Faturação:\s*[\d-]+ a ([\d-]+)",
            "billing_total": r"Valor total a Pagar \(€\):\s*([\d\.,]+)",
        }
