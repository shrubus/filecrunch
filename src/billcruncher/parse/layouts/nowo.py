"""
Supplier-LAYOUT dependent parsing STRATEGIES.
"""

import re
from typing import Any

import pandas as pd

from ..base import BaseBillParser, ConverterMap
from ..regex import pt
from ..exceptions import PostprocessException


########################################################
#### STANDARD REGEX PATTERNS


########################################################
#### PARSING STRATEGIES


class Nowo:  # pylint: disable=R0903
    """Nowo general configuration"""

    supplier = "Nowo"
    converters: ConverterMap = {float: pt.to_float, pd.Timestamp: pt.to_ddmmyyyy}


class NowoInvoiceV1(Nowo, BaseBillParser):
    """Parser for Nowo invoices"""

    @property
    def patterns(self) -> dict[str, str]:
        return {
            "acc_id": r"nº cliente nº contribuinte nº factura data\n(\d{8})\s\d{9}",
            "bill_breakdown": rf"detalhe([\s\S]*?)total € {pt.RE_NUMBER}",
            "total": rf"total € ({pt.RE_NUMBER})",
        }

    def postprocess(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        """Infer earlier start date and older end date."""

        table_block = raw_data.get("bill_breakdown")
        if table_block is None:
            raise PostprocessException("Unable to extract 'bill_breakdown'")
        del raw_data["bill_breakdown"]
        dates = re.findall(r"de (\d{2}/\d{2}/\d{2}) a (\d{2}/\d{2}/\d{2})", table_block)
        start_dates, end_dates = zip(*dates)
        raw_data["start"] = min({dt for d in start_dates if (dt := pt.to_ddmmyyyy(d))})
        raw_data["end"] = max({dt for d in end_dates if (dt := pt.to_ddmmyyyy(d))})
        return raw_data


class NowoInvoiceV1a(NowoInvoiceV1):
    """
    Fallback parser for NowoInvoiceV1: allows garbage between the acc_id anchor and its value
    """

    @property
    def patterns(self) -> dict[str, str]:
        return {
            **super().patterns,
            "acc_id": r"nº cliente nº contribuinte[\s\S]{1,200}?\n\s*(\d{8})(?!\d)",
        }


class NowoInvoiceV2(Nowo, BaseBillParser):
    """Parser for Nowo invoices"""

    @property
    def patterns(self) -> dict[str, str]:
        return {
            "acc_id": r"nº cliente nº contribuinte[\s\S]{1,200}?\n\s*(\d{8})(?!\d)",
            "invoice_date": rf"conta corrente efectuados\n({pt.RE_DDMMYYYY}) apos",
            "total": rf"factura actual € ({pt.RE_NUMBER})",
        }

    def postprocess(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        """Infer period from invoice date."""

        invoice_date = pt.to_ddmmyyyy(raw_data.get("invoice_date"))
        del raw_data["invoice_date"]
        if invoice_date is None:
            raise PostprocessException("Unable to extract 'invoice_date'")
        raw_data["start"] = invoice_date - pd.offsets.MonthBegin(1)
        raw_data["end"] = invoice_date - pd.offsets.MonthEnd(1)

        return raw_data


class NowoCreditNoteV2(NowoInvoiceV2, BaseBillParser):
    """Parser for Nowo credit notes"""

    is_credit = True

    @property
    def patterns(self) -> dict[str, str]:
        return {
            **super().patterns,
            "total": rf"saldo actual \(-\) € ({pt.RE_NUMBER})",
        }


class NowoInvoiceV2a(NowoInvoiceV2, BaseBillParser):
    """Parser for Nowo invoices"""

    @property
    def patterns(self) -> dict[str, str]:
        return {
            **super().patterns,
            "invoice_date": rf"conta corrente a data de\n({pt.RE_DDMMYYYY})",
            "total": rf"saldo actual € ({pt.RE_NUMBER})",
        }
