"""
Define output data models (schemas). The base model should define fields that are very general and
common across all suppliers. The supplier specific schemas should extend the base model.
"""

from datetime import datetime
from typing import Self

from pydantic import BaseModel, model_validator, ConfigDict


class InvoiceModel(BaseModel):
    """Data model for extracted invoice fields. All fields are required"""

    model_config = ConfigDict(from_attributes=True, extra="ignore")

    supplier: str
    acc_id: str
    start: datetime
    end: datetime
    total: float
    is_credit: bool

    @model_validator(mode="after")
    def normalize_credit_total(self) -> Self:
        """Normalize credit notes to always have negative totals."""
        if self.is_credit:
            self.total = -abs(self.total) if self.total is not None else None
        return self
