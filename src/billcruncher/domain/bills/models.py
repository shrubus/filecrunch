"""
Define output data models (schemas). The base model should define fields that are very general and
common across all suppliers. The supplier specific schemas should extend the base model.
"""

from datetime import datetime
from typing import Self, Any

from pydantic import BaseModel, model_validator


class InvoiceModel(BaseModel):
    """Schema definition for extracted base fields. All fields are required"""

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

    def to_json(self) -> dict[str, str | float | bool]:
        "Temporary: remove after building real database"
        return self.model_dump(mode="json")

    @classmethod
    def from_json(cls, payload: dict[str, Any]) -> Self:
        "Temporary: remove after building real database"
        return cls(**payload)
