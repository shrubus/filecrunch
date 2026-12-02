# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Supplier-LAYOUT dependent parsing STRATEGIES.
"""

from typing import Any, Annotated

import pandas as pd
from pydantic import BeforeValidator, BaseModel

from filecrunch.parse.base import BaseParser
from filecrunch.parse.regex import pt

from ..models import InvoiceModel

########################################################
#### STANDARD REGEX PATTERNS


########################################################
#### PARSING STRATEGIES


class VodafoneInvoiceModel(InvoiceModel):
    """Temporary model"""

    total: Annotated[float, BeforeValidator(pt.to_float)]


class Vodafone:  # pylint: disable=R0903
    """Supplier general configuration"""

    supplier = "Vodafone"
    data_model: type[BaseModel] = VodafoneInvoiceModel

    def postprocess(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        """Infer the year for start and end period dates based on bill_date."""

        bill_date = pt.to_ddmmyyyy(raw_data["bill_date"])
        del raw_data["bill_date"]
        if bill_date is None:
            return raw_data

        # --- START DATE
        start_dt = None
        raw_start = raw_data["start"]
        if raw_start is not None:
            start_dt = pt.to_dd_month_yyyy(f"{raw_start} {bill_date.year}")
        raw_data["start"] = start_dt.to_pydatetime() if start_dt else start_dt

        # --- END DATE
        raw_end = raw_data["end"]
        if raw_end is not None:
            end_dt = pt.to_dd_month_yyyy(f"{raw_end} {bill_date.year}")
            if start_dt and end_dt and end_dt < start_dt:
                end_dt = end_dt + pd.DateOffset(years=1)
            raw_data["end"] = end_dt.to_pydatetime() if end_dt else end_dt

        return raw_data


class VodafoneInvoiceV1(Vodafone, BaseParser):
    """Parser for vodafone internet bills"""

    @property
    def patterns(self) -> dict[str, str]:
        return {
            "acc_id": r"nº de conta\nft [\d/]+ \d{9} (\d{9})",
            "start": rf"periodo de faturacao:? ({pt.RE_DD_MONTH}) a {pt.RE_DD_MONTH}",
            "end": rf"periodo de faturacao:? {pt.RE_DD_MONTH} a ({pt.RE_DD_MONTH})",
            "bill_date": rf"data de emissao:? ({pt.RE_DDMMYYYY})",
            "total": rf"total da fatura com iva € ({pt.RE_NUMBER})\n",
        }


class VodafoneInvoiceV2(Vodafone, BaseParser):
    """Parser for vodafone internet bills"""

    @property
    def patterns(self) -> dict[str, str]:
        return {
            "acc_id": r"nº de conta\nft [\d/]+ \d{9} (\d{9})",
            "start": rf"periodo de faturacao:? ({pt.RE_DD_MONTH}) a {pt.RE_DD_MONTH}",
            "end": rf"periodo de faturacao:? {pt.RE_DD_MONTH} a ({pt.RE_DD_MONTH})",
            "bill_date": rf"data de emissao:? ({pt.RE_DDMMYYYY})",
            "total": rf"nao tem valor a pagamento € ({pt.RE_NUMBER})\n",
        }


class VodafoneInvoiceV3(Vodafone, BaseParser):
    """Parser for vodafone internet bills"""

    @property
    def patterns(self) -> dict[str, str]:
        return {
            "acc_id": r"nº de conta\nft [\d/]+ \d{9} (\d{9})",
            "start": rf"original fatura de:? ({pt.RE_DD_MONTH}) a {pt.RE_DD_MONTH}",
            "end": rf"original fatura de:? {pt.RE_DD_MONTH} a ({pt.RE_DD_MONTH})",
            "bill_date": rf"data de emissao:? ({pt.RE_DDMMYYYY})",
            "total": rf"total da fatura com iva € ({pt.RE_NUMBER})\n",
        }


class VodafoneCreditNote(Vodafone, BaseParser):
    """Parser for vodafone internet bills"""

    is_credit = True

    @property
    def patterns(self) -> dict[str, str]:
        return {
            "acc_id": r"nº de conta\nnc [\d/]+ \d{9} (\d{9})",
            "start": rf"nota de credito de ({pt.RE_DD_MONTH}) a {pt.RE_DD_MONTH}",
            "end": rf"nota de credito de {pt.RE_DD_MONTH} a ({pt.RE_DD_MONTH})",
            "bill_date": rf"data de emissao: ({pt.RE_DDMMYYYY})",
            "total": rf"total com iva € ({pt.RE_NUMBER})\n",
        }
