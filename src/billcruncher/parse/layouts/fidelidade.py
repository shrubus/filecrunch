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


class Fidelidade:  # pylint: disable=R0903
    """Supplier general configuration"""

    supplier = "Fidelidade"
    converters: ConverterMap = {float: pt.to_float, pd.Timestamp: pt.to_dd_month_yyyy}


class FidelidadeInvoiceV1(Fidelidade, BaseBillParser):
    """Parser for fidelidade (insurance)"""

    @property
    def patterns(self) -> dict[str, str]:
        return {
            "acc_id": r"cliente nº apolice nº tipo de movimento\n\d{10} (\w+) acta",
            "start": rf"de ({pt.RE_DD_MONTH_YYYY}) a {pt.RE_DD_MONTH_YYYY}, renovavel",
            "end": rf"de {pt.RE_DD_MONTH_YYYY} a ({pt.RE_DD_MONTH_YYYY}), renovavel",
            "total": rf"premio total anual ({pt.RE_NUMBER}) €",
        }


class FidelidadeInvoiceV2(Fidelidade, BaseBillParser):
    """Parser for fidelidade (insurance)"""

    converters: ConverterMap = {float: pt.to_float, pd.Timestamp: pt.to_yyyymmdd}

    @property
    def patterns(self) -> dict[str, str]:
        return {
            "acc_id": r"\napolice[: ]?([a-z]{2}\d{8})",
            "start": rf"\nperiodo do recibo[: ]?({pt.RE_YYYYMMDD}) a {pt.RE_YYYYMMDD}",
            "end": rf"\nperiodo do recibo[: ]?{pt.RE_YYYYMMDD} a ({pt.RE_YYYYMMDD})",
            "total": rf"\n({pt.RE_NUMBER})\npremio comercial:\n",
        }


class FidelidadeInvoiceV3(Fidelidade, BaseBillParser):
    """Parser for fidelidade (insurance)"""

    converters: ConverterMap = {float: pt.to_float, pd.Timestamp: pt.to_yyyymmdd}

    @property
    def patterns(self) -> dict[str, str]:
        return {
            "acc_id": r"\napolice[: ]?([a-z]{2}\d{8})",
            "start": rf"\nperiodo do recibo[: ]?({pt.RE_YYYYMMDD}) a {pt.RE_YYYYMMDD}",
            "end": rf"\nperiodo do recibo[: ]?{pt.RE_YYYYMMDD} a ({pt.RE_YYYYMMDD})",
            "total": rf"nif.+total ({pt.RE_NUMBER})",
        }
