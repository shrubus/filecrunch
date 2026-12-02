# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Parsing strategies for the fake-utility-bills sample (Demo dataset).
"""

from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator

from filecrunch.parse.base import BaseParser
from filecrunch.parse.regex import pt

from .. import InvoiceModel


class SampleInvoiceModel(InvoiceModel):
    """Invoice model for the shared fake-utility-bills layout."""

    total: Annotated[float, BeforeValidator(pt.to_float)]


class SampleBillLayout:
    """Shared parsing strategy for all fictional sample suppliers."""

    data_model: type[BaseModel] = SampleInvoiceModel
    display_supplier: str | None = None

    @property
    def patterns(self) -> dict[str, str]:  # pylint: disable=C0116
        return {
            "acc_id": r"cliente n\.º (\d{8})",
            "start": rf"periodo:?\s*({pt.RE_DDMMYYYY})\s+a\s+{pt.RE_DDMMYYYY}",
            "end": rf"periodo:?\s*{pt.RE_DDMMYYYY}\s+a\s+({pt.RE_DDMMYYYY})",
            "total": rf"\btotal ({pt.RE_NUMBER})\s*€",
        }

    def postprocess(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        """Convert day-first period dates and preserve the display supplier."""
        for field in ("start", "end"):
            value = raw_data.get(field)
            if value is not None:
                date = pt.to_ddmmyyyy(value)
                raw_data[field] = date.to_pydatetime() if date is not None else None
        if self.display_supplier:
            raw_data["supplier"] = self.display_supplier
        return raw_data


class VoltValeEnergia(SampleBillLayout, BaseParser):
    """Parser for fictional VoltVale Energia bills."""

    supplier = "VoltVale Energia"


class AguasDoVale(SampleBillLayout, BaseParser):
    """Parser for fictional Águas do Vale bills."""

    supplier = "Aguas do Vale"
    display_supplier = "Águas do Vale"


class FibraNet(SampleBillLayout, BaseParser):
    """Parser for fictional FibraNet bills."""

    supplier = "FibraNet"


class MoviTel(SampleBillLayout, BaseParser):
    """Parser for fictional MoviTel bills."""

    supplier = "MoviTel"


class SegurProtege(SampleBillLayout, BaseParser):
    """Parser for fictional SegurProtege bills."""

    supplier = "SegurProtege"


class SolarVale(SampleBillLayout, BaseParser):
    """Parser for fictional SolarVale bills."""

    supplier = "SolarVale"
