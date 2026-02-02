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


class Digi:  # pylint: disable=R0903
    """Supplier general configuration"""

    supplier = "Digi"
    converters: ConverterMap = {float: pt.to_float_dot, pd.Timestamp: pt.to_ddmmyyyy}


class DigiInvoiceV1(Digi, BaseBillParser):
    """Parser for Digi (mobile phone)"""

    @property
    def patterns(self) -> dict[str, str]:
        return {
            "acc_id": r"\nnº contrato (\d+)\n",
            "start": rf"\nperiodo de faturacao ({pt.RE_DDMMYYYY}) a {pt.RE_DDMMYYYY}\ndata de",
            "end": rf"\nperiodo de faturacao {pt.RE_DDMMYYYY} a ({pt.RE_DDMMYYYY})\ndata de",
            "total": rf"preco final,\n({pt.RE_NUMBER_DOT}) €",
        }
