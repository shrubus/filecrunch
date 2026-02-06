"""
Supplier-LAYOUT dependent parsing STRATEGIES.
"""

import re
from typing import Any

import pandas as pd

from ..base import ConverterMap, BaseBillParser
from ..regex import pt
from ..exceptions import PostprocessException, DateConverterException

########################################################
#### STANDARD REGEX PATTERNS


########################################################
#### PARSING STRATEGIES


class Repsol:  # pylint: disable=R0903
    """Repsol general configuration"""

    supplier = "Repsol"
    converters: ConverterMap = {float: pt.to_float, pd.Timestamp: pt.to_yyyymmdd}


class RepsolInvoiceV1(Repsol, BaseBillParser):
    """Parser for Repsol invoices"""

    @property
    def patterns(self) -> dict[str, str]:
        return {
            "acc_id": r"cliente / conta: (\d{5} / \d{3})",
            "bill_breakdown": rf"descricao explicacao de valores ([\S\s]*?)total {pt.RE_NUMBER}€",
            "end": rf"data fim periodo tarifa\n({pt.RE_YYYYMMDD})",
            "total": rf"total sem iva {pt.RE_NUMBER}€\ntotal ({pt.RE_NUMBER})€",
        }

    def postprocess(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        """Infer earlier start date and older end date."""

        table_block = raw_data.get("bill_breakdown")
        if table_block is None:
            raise PostprocessException("Unable to extract 'bill_breakdown'")
        del raw_data["bill_breakdown"]

        dates = re.findall(r"(\d{2}/\d{2}) a (\d{2}/\d{2})", table_block)
        start_dates, end_dates = zip(*dates)

        end: str = raw_data["end"]
        period_end_dt = pt.to_yyyymmdd(end)
        try:
            start_dt = min(
                {dt for d in start_dates if (dt := self._infer_year(d, end))}
            )
            end_dt = max({dt for d in end_dates if (dt := self._infer_year(d, end))})
        except DateConverterException as exc:
            raise PostprocessException(
                "Unable to infer year from 'bill_breakdown'"
            ) from exc

        if end_dt != period_end_dt:
            raise PostprocessException(
                f"Conflicting end dates ({str(end_dt.date())} != {end})"
            )

        raw_data["start"] = start_dt
        raw_data["end"] = end_dt

        return raw_data

    def _infer_year(self, date: str, end: str) -> pd.Timestamp | None:
        """Infer the year for dates without year based on a later date with year."""

        m = re.search(r"(\d{2})/(\d{2})", date)
        if m is None:
            return None
        day, month = map(int, m.groups())

        end_dt = pt.to_yyyymmdd(end)
        if end_dt is None:
            return None

        try:
            dt = pd.Timestamp(year=end_dt.year, month=month, day=day)
        except ValueError as exc:
            raise DateConverterException("Invalid day/month in date") from exc

        # If the inferred date is after the end date, roll back a year
        if dt > end_dt:
            dt = dt - pd.DateOffset(years=1)

        return dt


# class RepsolCreditNoteV1(Repsol, BaseBillParser):
#     """Parser for Repsol credit notes"""

#     is_credit = True

#     @property
#     def patterns(self) -> dict[str, str]:
#         return {
#             "acc_id": r"",
#             "start": rf"({pt.RE_DDMMYYYY}) a {pt.RE_DDMMYYYY}",
#             "end": rf"{pt.RE_DDMMYYYY} a ({pt.RE_DDMMYYYY})",
#             "total": rf"({pt.RE_NUMBER})",
#         }
