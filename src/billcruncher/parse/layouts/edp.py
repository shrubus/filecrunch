"""
Supplier-LAYOUT dependent parsing STRATEGIES.
"""

from typing import Any
import pandas as pd

from billcruncher.parse.base import BaseBillParser, ConverterMap
from billcruncher.parse.exceptions import DateConverterException
from billcruncher.parse.regex import pt

########################################################
#### STANDARD REGEX PATTERNS


########################################################
#### PARSING STRATEGIES


class EDP:  # pylint: disable=R0903
    """EDP general configuration"""

    supplier = "EDP"
    converters: ConverterMap = {float: pt.to_float, pd.Timestamp: pt.to_yyyymmdd}

    START_DATE = rf"(?:{pt.RE_DD_MONTH_YYYY}|{pt.RE_DD_MONTH})"
    END_DATE = rf"{pt.RE_DD_MONTH_YYYY}"

    def postprocess(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        """Infer the year for start dates based on end period dates, if not provided."""

        start_dt, end_dt = self._infer_year(raw_data["start"], raw_data["end"])
        raw_data["start"], raw_data["end"] = start_dt, end_dt

        return raw_data

    def _infer_year(self, start: str, end: str) -> tuple[pd.Timestamp | None, ...]:
        """Infer the year for start dates based on end period dates, if not provided."""

        end_dt = pt.to_dd_month_yyyy(end)
        start_dt = None

        try:
            start_dt = pt.to_dd_month_yyyy(start)
        except DateConverterException:
            if end_dt is not None:
                start_dt = pt.to_dd_month_yyyy(f"{start} {end_dt.year}")

        if start_dt and end_dt and start_dt > end_dt:
            start_dt = start_dt - pd.DateOffset(years=1)

        return start_dt, end_dt


class EDPInvoiceV1(EDP, BaseBillParser):
    """Parser for EDP invoices"""

    @property
    def patterns(self) -> dict[str, str]:
        return {
            "acc_id": r"codigo de contrato .+?\n(\d{12})",
            "start": rf"periodo de faturacao: ({self.START_DATE}) a {self.END_DATE}",
            "end": rf"periodo de faturacao: {self.START_DATE} a ({self.END_DATE})",
            "total": rf"a pagar\?\n({pt.RE_NUMBER}) €",
        }


class EDPCreditNoteV1(EDPInvoiceV1):
    """Parser for EDP credit notes"""

    is_credit = True

    @property
    def patterns(self) -> dict[str, str]:
        return {
            **super().patterns,
            "total": rf"valor: ({pt.RE_NUMBER}) €\natualizacao de contas",
        }


class EDPInvoiceV2(EDP, BaseBillParser):
    """Parser for EDP invoices"""

    @property
    def patterns(self) -> dict[str, str]:
        return {
            "acc_id": r"([A-Za-z]{2}\s+\d{4}(?:\s+\d{3}){4}\s+[A-Za-z]{2})",
            "start": rf"periodo de faturacao: ({self.START_DATE}) a {self.END_DATE}",
            "end": rf"periodo de faturacao: {self.START_DATE} a ({self.END_DATE})",
            "total": rf"a pagar\?(?: a)?\n(?:b\s)?({pt.RE_NUMBER}) €",
        }


class EDPCreditNoteV2(EDPInvoiceV2):
    """Parser for EDP credit notes"""

    is_credit = True

    @property
    def patterns(self) -> dict[str, str]:
        return {
            **super().patterns,
            "total": rf"a receber\?(?: a)?\n(?:b\s)?({pt.RE_NUMBER}) €",
        }


class EDPInvoiceV3(EDP, BaseBillParser):
    """Parser for EDP invoices"""

    @property
    def patterns(self) -> dict[str, str]:
        return {
            "acc_id": r"([A-Za-z]{2}\s+\d{4}(?:\s+\d{3}){4}\s+[A-Za-z]{2})",
            "start_electric": rf"faturacao eletricidade: ({self.START_DATE}) a {self.END_DATE}",
            "end_electric": rf"faturacao eletricidade: {self.START_DATE} a ({self.END_DATE})",
            "start_gas_nat": rf"faturacao gas natural: ({self.START_DATE}) a {self.END_DATE}",
            "end_gas_nat": rf"faturacao gas natural: {self.START_DATE} a ({self.END_DATE})",
            "total": rf"a pagar\?.*?\n({pt.RE_NUMBER}) €",
        }

    def postprocess(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        """Choose the start/end dates that correspond to the largest period."""

        raw_periods = [
            (raw_data.get("start_electric"), raw_data.get("end_electric")),
            (raw_data.get("start_gas_nat"), raw_data.get("end_gas_nat")),
        ]

        periods_dt = []
        for start_raw, end_raw in raw_periods:
            if start_raw and end_raw:
                periods_dt.append(self._infer_year(start_raw, end_raw))

        start_dates, end_dates = zip(*periods_dt)
        raw_data["start"] = min(start_dates)
        raw_data["end"] = max(end_dates)

        for key in ("start_electric", "end_electric", "start_gas_nat", "end_gas_nat"):
            raw_data.pop(key, None)

        return raw_data
