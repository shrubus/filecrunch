# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Define output data models (schemas). The base model should define fields that are very general and
common across all suppliers. The supplier specific schemas should extend the base model.
"""

from datetime import date
from typing import Self

from pydantic import BaseModel, model_validator, ConfigDict

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import ForeignKey

from filecrunch.io.storage import DataBaseSchema


class InvoiceModel(BaseModel):
    """Data model for extracted invoice fields. All fields are required"""

    model_config = ConfigDict(from_attributes=True, extra="ignore")

    supplier: str
    acc_id: str
    start: date
    end: date
    total: float
    is_credit: bool

    @model_validator(mode="after")
    def normalize_credit_total(self) -> Self:
        """Normalize credit notes to always have negative totals."""
        if self.is_credit:
            self.total = -abs(self.total) if self.total is not None else None
        return self


class InvoiceTable(DataBaseSchema):  # pylint: disable=too-few-public-methods
    """Database table schema for extracted fields defined in the data model"""

    __tablename__ = "invoice"

    fid: Mapped[str] = mapped_column(ForeignKey("file.fid"), primary_key=True)
    supplier: Mapped[str]
    acc_id: Mapped[str]
    start: Mapped[date]
    end: Mapped[date]
    total: Mapped[float]
    is_credit: Mapped[bool]

    def __repr__(self) -> str:
        return (
            f"InvoiceTable(fid={self.fid}, supplier={self.supplier}, "
            f"acc_id={self.acc_id}, start={self.start}, end={self.end},)"
        )
