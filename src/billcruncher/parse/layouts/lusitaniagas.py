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


class LusitaniaGas:  # pylint: disable=R0903
    """Supplier general configuration"""

    supplier = "lusitaniagas"
    converters: ConverterMap = {float: pt.to_float, pd.Timestamp: pt.to_yyyymmdd}


class LusitaniaGasParserV1(LusitaniaGas, BaseBillParser):
    """Parser for LusitaniaGas water bills: 2022? - ?"""

    @property
    def patterns(self) -> dict[str, str]:
        return {
            "acc_id": r"nº id. contrato:(nc\d+)\nleituras",
            "start": rf"\nperiodo facturado: ({pt.RE_YYYYMMDD}) a {pt.RE_YYYYMMDD}\n",
            "end": rf"\nperiodo facturado: {pt.RE_YYYYMMDD} a ({pt.RE_YYYYMMDD})\n",
            "total": rf"\nvalor a pagar: ({pt.RE_NUMBER}) €\n.+?\ndata limite",
        }


class LusitaniagasCreditNoteV1(LusitaniaGas, BaseBillParser):
    """Parser for Lusitaniagas credit notes"""

    is_credit = True

    @property
    def patterns(self) -> dict[str, str]:
        return {
            "acc_id": r"nº id. contrato:(nc\d+)\nleituras",
            "start": rf"\nperiodo facturado: ({pt.RE_YYYYMMDD}) a {pt.RE_YYYYMMDD} ",
            "end": rf"\nperiodo facturado: {pt.RE_YYYYMMDD} a ({pt.RE_YYYYMMDD}) ",
            "total": rf"\nvalor a creditar: ({pt.RE_NUMBER}) €\nperiodo facturado",
        }
