"""
Supplier-LAYOUT dependent parsing STRATEGIES.
"""

import pandas as pd

from billcruncher.parse.base import BaseBillParser, ConverterMap
from billcruncher.parse.regex import pt


########################################################
#### STANDARD REGEX PATTERNS


########################################################
#### PARSING STRATEGIES


class Indaqua:  # pylint: disable=R0903
    """Supplier general configuration"""

    supplier = "Indaqua"
    converters: ConverterMap = {float: pt.to_float, pd.Timestamp: pt.to_ddmmyyyy}


class IndaquaInvoiceV1(Indaqua, BaseBillParser):
    """Parser for Indaqua water bills: 2019 - 2020"""

    @property
    def patterns(self) -> dict[str, str]:
        return {
            "acc_id": r"n.º de conta contrato: (\d+)",
            "start": rf"periodo de faturacao: ({pt.RE_DDMMYYYY}) a {pt.RE_DDMMYYYY}",
            "end": rf"periodo de faturacao: {pt.RE_DDMMYYYY} a ({pt.RE_DDMMYYYY})",
            "total": rf"valor total a pagar \(€\):\s*({pt.RE_NUMBER})",
        }


class IndaquaInvoiceV2(Indaqua, BaseBillParser):
    """Parser for Indaqua water bills: 2021 - present"""

    @property
    def patterns(self) -> dict[str, str]:
        return {
            "acc_id": r"n.º de conta contrato: (\d+)",
            "start": rf"periodo de faturacao: ({pt.RE_DDMMYYYY}) a {pt.RE_DDMMYYYY}",
            "end": rf"periodo de faturacao: {pt.RE_DDMMYYYY} a ({pt.RE_DDMMYYYY})",
            "total": rf"conta: \d+ valor: ({pt.RE_NUMBER})€",
        }
